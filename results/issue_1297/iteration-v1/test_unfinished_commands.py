"""Every command respects a bundle that an unfinished beat holds (issue #1297; stdlib unittest).

A driver that dies in the middle of a gate run leaves a record beside its bundle, and the bundle
reads HELD (#1294, `test_unfinished_gate_run`). Up to the accept each command asked that record;
the ones after it did not: `publish`, merge mode, `revert`, `cleanup`, `split`, `revalidate` and
`try` acted on what a row had planted, or wrote over the record. Here a gate run is really killed
(SIGKILL) again, and every command is a new process, a merge attempt too:

  (a) each refuses a held bundle in one line that names the files and the record, and changes
      neither the bundle nor anything on the host; `record` commits it under no circumstances;
  (b) `pdca flow` drives nothing when a bundle that it was named is held, and goes on without one
      that it only came across;
  (c) a dependent of a held bundle waits, and its line names the record;
  (d) in a run and outside one, the scans over the bundle root leave a held bundle out, and the
      base guards refuse while there is one;
  (e) a command that refuses, fails on the host or finds nothing to do leaves the record, which
      shows what a row that outlived its driver writes next;
  (f) one that goes on removes a record that holds nothing, right before its first write, and
      where that cannot be it stops before the host is touched;
  (g) `publish` and `revert` record a step on the host that is done, whatever became of the bundle
      meanwhile, and say so;
  (i) `pdca status` and `pdca waves` show a held bundle and read nothing of it;
  (j) the record of a gate run that is still going is left alone.

The host is a script named `gh`, and a local git origin. The instance, the scripts and the driver
are those of `test_unfinished_gate_run` (`_Case`). As there, only what exists without the change
is imported, so without it these fail on their own assertions.

Run from the template root:  PYTHONPATH=src python -m unittest tests.test_unfinished_commands
"""

from __future__ import annotations

import contextlib
import io
import json
import shlex
import shutil
import subprocess as sp
from pathlib import Path

from pdca_harness import act, cleanup, flow, hold, leaves, publish, state
from pdca_harness import record as recording
from pdca_harness.config import Config
from tests.test_unfinished_gate_run import (_ROOT, _Case, _plants, _tick, _tree, _write, FORGED,
                                            FORGED_PATCH, PATCH, RECORDS, SINGLE)

#: The texts `publish` wants, so that it drafts none and corrects none.
TEXTS = {"commit-msg.txt": "fix: f\n\nFixes #7\n", "pr-description.md": "## Summary\n\nFixes #7\n"}
#: One with a link after the closing keyword, which it corrects before it opens a PR.
LINKED = {**TEXTS, "pr-description.md": "## Summary\n\nFixes [#7](https://x.example/7)\n"}
PR = "https://github.com/org/repo/pull/1"
#: What `publish` leaves of a PR, and one that merge mode has marked as its own already.
PUBLISHED = {"pr_url": PR, "repo": "org/repo", "base": "main", "branch": "fix/7-hold"}
MARKED = {**PUBLISHED, "merge_eligible": True}
#: An instance whose tracker is on GitHub, so that `gh` is asked, and what `pdca try` launches.
TRACKER = '[tracker]\nsystem = "github"\nurl = "https://github.com/org/repo"'
TRY = '[manual_test]\ncmd = \': > "$TEST_MARKS/tried"\''
#: A brief whose fix goes onto the branch of a PR there is, and no PR of its own.
ONTO = "- **Onto branch:** origin/theirs\n"
#: Merge mode, on the checks that the host itself requires.
MERGES = 'wave_mode = "merge"\nmerge_requires = "required"\n'
#: Each `gh` command that changes something on the host.
CHANGES = ("pr create", "pr edit", "pr ready", "pr merge", "pr close", "issue create",
           "issue close")

#: One attempt of a merge-mode run to merge the PR of the bundle named, or its plan of one.
MERGE = """
import sys
from pdca_harness import merge
from pdca_harness.config import Config
merge._sleep = lambda secs: None
cfg = Config.load()
sys.exit(merge.merge_wave(cfg, [cfg.bundle(sys.argv[1])], dry_run="--dry-run" in sys.argv))
"""

#: A gate run over the bundle at a path, with no drive claim: an archived one has none.
GATES = """
import sys
from pathlib import Path
from pdca_harness import gates
from pdca_harness.config import Config
gates.run_gates(Path(sys.argv[1]), Config.load())
"""

#: `pdca` over bundle 7, but the first time it comes to the function ``at``, a gate run over that
#: bundle is killed (one on which the drive claim does not tell, as from another host). ``then``
#: is what happens next.
KILLED_MEANWHILE = """
import os, subprocess, sys, time
from pathlib import Path
from pdca_harness import cli, flow, publish
does, marks = {at}, Path(os.environ["TEST_MARKS"])

def _first(*args, **kw):
    {at} = does
    other = subprocess.Popen([sys.executable, "-c", {gates!r}, "results/issue_7"])
    while not (marks / "ready").exists() and other.poll() is None:
        time.sleep(0.02)
    other.kill()
    other.wait()
    (marks / "go").touch()
    while (marks / "ready").exists() and not (marks / "done").exists():
        time.sleep(0.02)
    lock = next(Path("results/.unfinished-beats").glob("*.lock"))
    {then}
    return does(*args, **kw)

{at} = _first
sys.exit(cli.main(sys.argv[1:]))
"""


def _published(**rec: object) -> dict[str, str]:
    return {"publish.json": json.dumps({**PUBLISHED, **rec})}


def _proposal() -> str:
    """What `split --accept` makes two children from."""
    child = "<!-- pdca:child child-{0} -->\n- **Slug:** s{0}\n<!-- pdca:end child-{0} -->\n"
    return "<!-- pdca:split-proposal v1 -->\n" + child.format(1) + child.format(2)


class _Commands(_Case):
    """The host, and what a command did there."""

    def _afresh(self) -> None:
        """The host too is as it was: its `gh` was asked nothing, and its repo is at the base."""
        super()._afresh()
        for name in ("gh", "moved", "tried"):
            (self.out / name).unlink(missing_ok=True)
        base = self._target("rev-list", "--max-parents=0", "main").strip()
        self._target("checkout", "-qfB", "main", base)
        self._target("push", "-qf", "origin", "main")
        for b in self._pushed():
            if b != "main":
                self._target("push", "-q", "origin", f":{b}")
        self._target("fetch", "-qp", "origin")

    def _target(self, *args: str) -> str:
        """The host's `git`, not the driver's, in the target's checkout."""
        return sp.run(["git", "-C", str(self.primary), *args], check=True, capture_output=True,
                      text=True).stdout

    def _merged(self) -> None:
        """What bundle 7 changed is in the base by now, so that a revert has something to undo."""
        (self.primary / "f").write_text("fixed\n", encoding="utf-8")
        self._target("commit", "-qam", "fix")
        self._target("push", "-q", "origin", "main")

    def _host(self, *, pr: str = "OPEN", issue: str = "OPEN", base: str = "main",
              at: dict[str, str] | None = None) -> None:
        """A `gh` for which the PR is in state ``pr``, on ``base`` until it is edited, a review
        keeps it from merging, and the issue is in state ``issue``. At a command, by its first two
        words, it first does the shell that ``at`` has for it. It notes them all."""
        out = shlex.quote(str(self.out))
        view = {"state": pr, "headRefOid": "1" * 40, "baseRefName": "BASE",
                "isCrossRepository": False, "mergeStateStatus": "BLOCKED",
                "reviewDecision": "CHANGES_REQUESTED", "latestReviews": [], "url": PR}
        arms = "".join(f'"{verb}") {does}\n;;\n' for verb, does in (at or {}).items())
        (self.bin / "gh").write_text(
            f'#!/bin/sh\necho "$*" >> {out}/gh\ncase "$1 $2" in\n{arms}esac\n'
            f'case "$1 $2" in\n"pr view") b={shlex.quote(base)}; [ -e {out}/moved ] && b=main\n'
            f'  echo {shlex.quote(json.dumps(view))} | sed "s|BASE|$b|";;\n'
            f'"pr edit") : > {out}/moved;;\n"pr create") echo {PR};;\n"pr merge") exit 1;;\n'
            f'"issue view") echo \'{{"state": "{issue}", "stateReason": "COMPLETED"}}\';;\n'
            f'"issue create") echo "https://github.com/org/repo/issues/$((70 + $(grep -c '
            f'"^issue create" {out}/gh)))";;\nesac\n', encoding="utf-8")
        (self.bin / "gh").chmod(0o755)

    def _their_pr(self) -> str:
        """The PR that :data:`ONTO` is about, on the host: what `gh` is to do when asked for it."""
        self._target("push", "-q", "origin", "main:theirs")
        self._target("fetch", "-q", "origin")
        pr = {"url": PR, "number": 1, "headRefName": "theirs",
              "headRepositoryOwner": {"login": self.origin.parent.name}}
        return f"echo {shlex.quote(json.dumps([pr]))}"

    def _git_at(self, verb: str, does: str) -> None:
        """A `git` that at its ``verb`` first does ``does``."""
        self._git(f'case " $* " in *" {verb} "*)\n{does}\n;; esac')

    def _asked(self) -> list[str]:
        """Each `gh` command there was, by its arguments."""
        log = self.out / "gh"
        return log.read_text(encoding="utf-8").splitlines() if log.exists() else []

    def _on_host(self) -> list[str]:
        """What changed there: each `gh` command that did, by its first two words, and each branch
        that was pushed."""
        return [*(v for line in self._asked() if (v := " ".join(line.split()[:2])) in CHANGES),
                *(b for b in self._pushed() if b != "main")]

    def _run(self, *args: str) -> sp.CompletedProcess:
        """``args`` as `pdca` takes them, or a merge attempt."""
        return self._pdca(*args[1:], code=MERGE) if args[0] == "merge" else self._pdca(*args)

    def _said(self, got: sp.CompletedProcess, d: Path) -> list[str]:
        """Each line that says ``d`` is held. (`cleanup` prints its own to stdout, as the row it
        has for that bundle.)"""
        return [ln for ln in (got.stdout + got.stderr).splitlines()
                if f"{d.name} is held — " in ln]

    def _names_it(self, line: str, *names: str) -> None:
        """``line`` names each of ``names`` and the one record there is."""
        for name in (*names, str(self._record())):
            self.assertIn(json.dumps(name), line)

    def _outlived(self, d: Path, plants: dict[str, str], *, driver: str = "",
                  extra: str = "") -> contextlib.AbstractContextManager[None]:
        """A gate run over ``d`` that is killed; its row goes on after the block, and then plants
        ``plants``."""
        self._configure(row=self._script(waits=True, after=_plants(d, plants)), driver=driver,
                        extra=extra)
        return self._orphaned("gates", d.name.removeprefix("issue_"))


class HeldIsRefused(_Commands):
    """(a), (i): what a held bundle, whose files read COMPLETE, is not given to."""

    #: Each command on bundle 7; every one of them does something where it is not held.
    COMMANDS = (("publish", "7"), ("publish", "7", "--dry-run"), ("revert", "7"),
                ("revalidate", "7"), ("split", "7"), ("split", "7", "--accept"),
                ("split", "7", "--accept", "--ids", "71,72"), ("try", "7"), ("cleanup", "7"),
                ("cleanup", "7", "--apply"), ("waves", "7"), ("merge", "7"))

    def _held_with(self, files: dict[str, str]) -> Path:
        """:meth:`_held_bundle` in which ``files`` were before the run."""
        d = self._bundle(built=True, brief="- **Depends on:** 99\n")
        _write(d, files)
        self._configure(row=self._script(_plants(d, FORGED), waits=True))
        self._killed("gates", "7")
        self._configure(driver=MERGES, extra=f"{TRACKER}\n\n{TRY}")
        return d

    def test_each_command_refuses_in_one_line_and_changes_nothing(self) -> None:
        d = self._held_with({**TEXTS, **_published(), "split-proposal.md": _proposal()})
        self._host()
        before = _tree(self.results)
        for args in self.COMMANDS:
            with self.subTest(command=" ".join(args)):
                got = self._run(*args)
                said = self._said(got, d)
                self.assertEqual((got.returncode, len(said)), (1, 1), got.stdout + got.stderr)
                self._names_it(said[0], *FORGED)
                self.assertEqual((_tree(self.results), self._on_host(), self._ran()),
                                 (before, [], False), got.stderr)
                self.assertFalse((self.out / "tried").exists())

    def test_the_same_commands_act_on_it_once_the_record_is_deleted(self) -> None:
        """So the test above would notice one that does not refuse."""
        d = self._held_with({**TEXTS, **_published(), "split-proposal.md": _proposal()})
        self._host()
        before = _tree(d)
        self._record().unlink()
        for args in (("publish", "7"), ("revert", "7"), ("revalidate", "7"), ("try", "7"),
                     ("cleanup", "7", "--apply"), ("merge", "7")):
            with self.subTest(command=" ".join(args)):
                self.assertEqual(self._reads(), state.COMPLETE)
                if args[0] == "cleanup":
                    self._host(pr="MERGED")
                self._run(*args)
                self.assertTrue(self._on_host() or (self.out / "tried").exists()
                                or _tree(d) != before, "it did nothing")
                self.assertEqual(self._on_host() == [], args[0] in ("revalidate", "try"))
                self._afresh()
                self._bundle(built=True, brief="- **Depends on:** 99\n")
                _write(d, {n: b.decode() for n, b in before.items() if b is not None})
                self._host()

    def test_a_cleanup_of_all_goes_on_without_it_and_does_not_fail(self) -> None:
        d = self._held_with(_published())
        other = self._bundle("8", built=True)
        _write(other, {**FORGED, **_published()})
        self._host(pr="MERGED")
        before = _tree(d)
        for args, closed in (((), []), (("--apply",), ["issue close"])):
            with self.subTest(args=args):
                got = self._pdca("cleanup", *args)
                said = self._said(got, d)
                self.assertEqual((got.returncode, len(said)), (0, 1), got.stdout + got.stderr)
                self._names_it(said[0], *FORGED)
                self.assertIn("issue_8 [COMPLETE", got.stdout)
                self.assertEqual((self._on_host(), _tree(d)), (closed, before))

    def test_no_record_of_results_takes_it_in(self) -> None:
        d = self._held_with(_published())
        _write(self._bundle("8", built=True), FORGED)
        self._configure(extra='[records]\nmode = "commit"')
        for a in (("init", "-q"), ("config", "user.email", "t@example.com"),
                  ("config", "user.name", "T")):
            sp.run(["git", "-C", str(self.root), *a], check=True)

        def committed() -> set[str]:
            got = sp.run(["git", "-C", str(self.root), "ls-files", "results"], check=True,
                         capture_output=True, text=True)
            return {Path(p).parts[1] for p in got.stdout.splitlines()}

        before = _tree(d)
        got = self._pdca("record", "7")
        self.assertEqual((got.returncode, committed()), (0, set()), got.stderr)
        line = next((ln for ln in got.stderr.splitlines() if "excluded" in ln), "")
        self.assertIn(f"issue_7 is {state.HELD}", line)
        self._names_it(line)
        got = self._pdca("record")
        self.assertEqual((got.returncode, committed()), (0, {"issue_8"}), got.stderr)
        self.assertNotIn("issue_7", got.stderr)
        self.assertEqual((self._reads(), _tree(d)), (state.HELD, before))

    def test_status_and_waves_show_it_and_read_nothing_of_it(self) -> None:
        d = self._held_with({**_published(), "gates-pending.json": "{}\n"})
        self.assertRegex(self._pdca("status").stdout, rf"(?m)^{state.HELD} +issue_7$")
        self._bundle("8", target="")
        before = _tree(d)
        got = self._pdca("waves", "7", "8")
        self.assertEqual((got.returncode, len(self._said(got, d))), (1, 1), got.stderr)
        self.assertEqual(got.stdout, "")
        got = self._pdca("waves")                        # else its edge to 99 would refuse this
        self.assertEqual((got.returncode, got.stderr), (0, ""))
        self.assertEqual(got.stdout.split("wave 0:")[1].split(), ["8"], got.stdout)
        shutil.move(d / "brief.md", self.out)            # nor is a brief what makes it listed
        self.assertEqual(self._pdca("waves", "7").returncode, 1)
        shutil.move(self.out / "brief.md", d)
        self.assertEqual(_tree(d), before)


class NamedOrNot(_Commands):
    """(b), (c): a `flow` that is given a held bundle by name, and one that comes across it."""

    def test_a_flow_that_was_named_it_drives_nothing(self) -> None:
        d, other = self._held_bundle(), self._bundle("8", target="")
        briefs = self.tmp / "briefs"
        briefs.mkdir()
        shutil.copyfile(other / "brief.md", briefs / "9.md")
        before = _tree(self.results)
        for args in (("7", "8"), ("8", "7"), ("7",),
                     ("9", "7", "--from-briefs", str(briefs))):
            with self.subTest(flow=args):
                got = self._pdca("flow", *args)
                said = self._said(got, d)
                self.assertEqual((got.returncode, len(said)), (1, 1), got.stderr)
                self._names_it(said[0], *FORGED)
                self.assertIn("No bundle was driven", said[0])
                self.assertEqual((_tree(self.results), self._ran()), (before, False))
        with contextlib.redirect_stderr(io.StringIO()) as said:    # nor a caller of its own
            got = flow.flow_ids(Config.load(self.root), ["8", "7"])
        self.assertEqual(got, {"8": state.PLANNED, "7": state.HELD}, said.getvalue())
        self.assertEqual(_tree(self.results), before)
        got = self._pdca(code=SINGLE)
        self.assertEqual((got.stdout.strip(), len(self._said(got, d))), (state.HELD, 1),
                         got.stderr)

    def test_a_batch_goes_on_without_it_and_its_partners_are_driven(self) -> None:
        d = self._held_bundle()
        self._bundle("8", target="")
        self._bundle("10", target="", brief="- **Conflicts with:** 7\n")
        self._configure()
        before = _tree(d)
        got = self._pdca("flow", "--from-csv", "none.csv")
        said = self._said(got, d)
        self.assertEqual((got.returncode, len(said)), (0, 1), got.stderr)     # nor fails for it
        self._names_it(said[0], *FORGED)
        self.assertEqual([self._reads(i) for i in ("7", "8", "10")],
                         [state.HELD, state.COMPLETE, state.COMPLETE], got.stderr)
        self.assertEqual(_tree(d), before)

    def test_a_dependent_waits_and_its_line_names_the_record(self) -> None:
        d = self._held_bundle()
        dependent = self._bundle("9", target="", brief="- **Depends on:** 7\n")
        self._bundle("8", target="")
        before = _tree(d), _tree(dependent)
        for args, driver, rc in ((("9",), 'wave_mode = "none"\n', 1), (("9",), "", 2),
                                 (("--from-csv", "none.csv"), "", None)):
            with self.subTest(flow=args, driver=driver):
                self._configure(driver=driver)
                got = self._pdca("flow", *args)
                if rc is not None:
                    self.assertEqual(got.returncode, rc, got.stderr)
                self.assertEqual((_tree(d), _tree(dependent)), before, got.stderr)
                lines = [ln for ln in got.stderr.splitlines()
                         if "issue_9" in ln and "(held by the record" in ln]
                self.assertTrue(lines, got.stderr)
                self._names_it(lines[0])
                self.assertEqual("prerequisite(s) not ready" in lines[0], rc == 1, lines[0])
        self.assertEqual(self._reads("8"), state.COMPLETE)            # the rest of that batch

    def test_a_split_parent_s_held_child_is_not_adopted(self) -> None:
        d = self._held_bundle()
        self._bundle("8", target="")
        _write(self._bundle("500", target=""), {
            "close-disposition": "split\n", **FORGED,
            "split-lineage.json": json.dumps({"version": 1, "children": ["7", "8"]})})
        self._configure()
        before = _tree(d)
        got = self._pdca("flow", "500")
        self.assertEqual(self._reads("8"), state.COMPLETE, got.stderr)
        said = self._said(got, d)
        self.assertEqual(len(said), 1, got.stderr)
        self._names_it(said[0], *FORGED)
        self.assertIn("As a child of issue_500 it was NOT adopted", said[0])
        end = next((ln for ln in got.stderr.splitlines() if "did not drive all" in ln), "")
        self.assertIn("— 7 (held by", end)               # in flight, and only that one
        self.assertIn("`pdca flow 7`", end)
        self._names_it(end)
        self.assertEqual((self._reads("7"), _tree(d)), (state.HELD, before))

    def test_a_run_that_stops_at_one_for_its_record_fails(self) -> None:
        """One that is on no PR yet only makes a run exit 3 (`cli._RC_HELD`), and this one says
        more: nothing publishes it before it is released, or nothing says what it holds by now.
        What depends on it is not built."""
        planted = {"patch.diff": FORGED_PATCH}
        for how, plants, at, then, pushed, reads in (
                ("held before the push", planted, "publish.publish", "", "", state.HELD),
                ("held after it", {}, "publish.publish", "", "after", state.HELD),
                ("held once it is published", planted, "flow._warn_stranded_split_children", "",
                 "long before", state.HELD),
                ("its record cannot go", {}, "publish.publish", "lock.unlink(); lock.mkdir()", "",
                 state.COMPLETE)):
            with self.subTest(how=how):
                self._afresh()
                d = self._reach(state.AWAITING_SIGNOFF)
                _write(d, {**TEXTS, "signoff-decision": "accept\n"})
                _tick(d)
                ids = ["7"]
                if pushed != "long before":
                    ids += ["8"]
                    self._bundle("8", brief="- **Depends on:** 7\n")
                self._configure(row=self._script(waits=True, after=_plants(d, plants)),
                                publisher=self._script())
                self._host()
                if pushed == "after":
                    self._git_at("push", _plants(d, planted))
                got = self._pdca("flow", *ids, code=KILLED_MEANWHILE.format(
                    gates=GATES, at=at, then=then or "pass"))
                self.assertEqual((got.returncode, self._reads()), (1, reads), got.stderr)
                self.assertEqual((d / "publish.json").exists(), bool(pushed), got.stderr)
                self.assertNotIn("run `pdca publish", got.stderr)      # which would refuse too
                stopped = [ln for ln in got.stderr.splitlines()
                           if "publish stopped for the record" in ln]
                if pushed == "long before":
                    self.assertEqual(stopped, [])
                    continue
                self.assertIn(f"{pushed or 'before'} its branch was pushed", "".join(stopped),
                              got.stderr)
                self.assertEqual(self._reads("8"), state.PLANNED)
                line = next(ln for ln in got.stderr.splitlines() if "integration fold" in ln)
                self.assertIn("is held by now (held by the record" if reads == state.HELD else
                              "pushed no branch this run", line)

    def test_a_run_whose_bundle_is_held_meanwhile_says_how_to_go_on(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(waits=True, after=_plants(d, FORGED)))
        got = self._pdca("flow", "7", "--no-publish", code=KILLED_MEANWHILE.format(
            gates=GATES, at="flow._build_all", then="pass"))
        self.assertEqual((got.returncode, self._reads()), (1, state.HELD), got.stderr)
        self.assertIn("issue_7 [HELD]", got.stderr)
        line = next(ln for ln in got.stderr.splitlines() if "issue_7 [HELD]" in ln)
        self.assertIn(json.dumps(str(self._record())), line)
        self.assertIn("release it, then resume with `pdca flow 7`", line)

    def test_nor_does_the_library_s_flow_say_that_nothing_was_published(self) -> None:
        d = self._clean_leftover(state.COMPLETE, TEXTS)
        self._configure(publisher=self._script())
        self._host()
        self._git_at("push", _plants(d, {"patch.diff": FORGED_PATCH}))
        got = self._pdca(code="from pdca_harness import flow\nfrom pdca_harness.config import "
                              "Config\nflow.flow(Config.load(), '7')")
        self.assertIn("the push is done", got.stderr)
        self.assertNotIn("NOT published", got.stderr)


class ScansAndGuards(_Commands):
    """(d): whoever reads the bundles under the root without a command that names one."""

    def _ways(self, asks):
        """What ``asks`` answers outside a run, and in one."""
        cfg, inside = Config.load(self.root), []
        yield "outside a run", asks(cfg)
        hold.scoped(lambda cfg: inside.append(asks(cfg)) or {})(cfg)
        yield "in a run", inside[0]

    def test_a_scan_over_the_root_leaves_it_out(self) -> None:
        d = self._held_bundle()
        other = self._bundle("8", built=True)
        _write(other, FORGED)

        def asks(cfg: Config) -> dict:
            row = cleanup._plan_bundle(cfg, d, issue_side=True, repo="org/repo", by="",
                                       today="2026-01-01")
            return {"unheld": [p.name for p in hold.unheld([d, other])],
                    "Act": [p.name for p in act.frozen_bundles(cfg)],
                    "records": [p.name for p in recording.select(cfg)],
                    "Plan": sorted(Path(p).name for p in leaves._brief_snapshot(cfg)),
                    "targets": [(d / "brief.md") in leaves._known_targets(cfg)],
                    "cleanup": (row.local, row.apply)}

        for where, got in self._ways(asks):
            with self.subTest(where=where):
                self.assertEqual(got.pop("targets"), [False])
                plan = got.pop("Plan")
                self.assertEqual(got, {"unheld": ["issue_8"], "Act": ["issue_8"],
                                       "records": ["issue_8"], "cleanup": (state.HELD, [])})
                self.assertNotIn("issue_7", plan)
                self.assertIn("issue_8", plan)

    def test_the_schedule_of_a_run_is_the_run_s_own(self) -> None:
        both, said = [self._held_bundle(), self._bundle("8", built=True)], []

        def asks(cfg: Config) -> dict:
            hold.schedule(drive=both, waves=[both])
            said.append([p.name for p in hold.scheduled()])
            return {}

        hold.scoped(asks)(Config.load(self.root))
        self.assertEqual(said, [["issue_7", "issue_8"]])

    def test_the_base_guards_refuse_while_there_is_one(self) -> None:
        """Its record can say that it produced the branch, and is no evidence. An archived bundle
        counts, also under a root that has the archive's name itself."""
        for root, archived in (("results", False), ("results", True), ("completed", False),
                               ("completed", True)):
            at = f'[paths]\nbundle_root = "{root}"'
            for mode, guard in (("merge", publish.merge_base_refusal),
                                ("none", publish.none_base_refusal)):
                with self.subTest(root=root, archived=archived, mode=mode):
                    self._afresh()
                    self.results = self.root / root
                    self.results.mkdir(exist_ok=True)
                    d = self._bundle(built=True)
                    if archived:
                        (self.results / "completed").mkdir()
                        d = d.rename(self.results / "completed" / "issue_7")
                    self._configure(row=self._script(_plants(d, FORGED), waits=True), extra=at)
                    self._killed(str(d), code=GATES)
                    other = self._bundle("8", built=True, target="org/repo @ feature")
                    _write(other, FORGED)
                    self._configure(driver=f'wave_mode = "{mode}"\n', extra=at)
                    record = next(self.root.rglob(f"{RECORDS}/*.json"))
                    for where, refusal in self._ways(lambda cfg: guard(cfg, other)):
                        self.assertIn("issue_7", refusal, where)
                        self.assertIn(json.dumps(str(record)), refusal, where)
                        self.assertNotIn("this run holds", refusal.lower(), where)
                    if archived and not _ROOT:           # nor is one hidden by a shut archive
                        d.parent.chmod(0)
                        refusal = guard(Config.load(self.root), other)
                        d.parent.chmod(0o755)
                        self.assertIn("issue_7 (held by what is recorded in "
                                      f"{json.dumps(str(record.parent))}: ", refusal)
                    record.unlink()
                    for where, refusal in self._ways(lambda cfg: guard(cfg, other)):
                        self.assertEqual(refusal, "", where)

    def test_one_that_the_run_holds_too_is_named_once_for_the_run_s_own_cause(self) -> None:
        d = self._held_bundle()
        other = self._bundle("8", built=True, target="org/repo @ feature")
        self._configure(driver='wave_mode = "merge"\n')
        said = []

        def asks(cfg: Config) -> dict:
            hold.named(other, [d / "brief.md"])          # as a Do does that finds it changed
            said.append(publish.merge_base_refusal(cfg, other))
            return {}

        with contextlib.redirect_stderr(io.StringIO()):
            hold.scoped(asks)(Config.load(self.root))
        self.assertIn("this run holds", said[0])
        self.assertEqual((said[0].count("issue_7"), said[0].count(RECORDS)), (1, 0), said[0])


class RefusingDoesNotRelease(_Commands):
    """(e): the row outlives the driver, and only the record shows what it writes later."""

    def _leave_the_record(self, d: Path, *commands: tuple[str, ...]) -> None:
        """None of ``commands`` takes ``d`` for held, changes it, or takes its record away or
        writes it again."""
        record = self._record()
        before, kept = _tree(d), (record.read_bytes(), record.stat().st_mtime_ns)
        for args in commands:
            with self.subTest(command=" ".join(args)):
                got = self._run(*args)
                self.assertNotIn("Traceback", got.stderr)
                self.assertEqual(self._said(got, d), [])
                self.assertEqual(_tree(d), before, got.stderr)
                self.assertEqual([record], self._records(), got.stderr)
                self.assertEqual(record.read_bytes(), kept[0], got.stderr)

    def test_a_command_that_refuses_an_unfinished_bundle_leaves_it(self) -> None:
        d = self._bundle(built=True)
        self._host(issue="CLOSED")
        with self._outlived(d, FORGED, extra=TRACKER):
            self._leave_the_record(
                d, ("publish", "7"), ("publish", "7", "--dry-run"), ("revert", "7"),
                ("revalidate", "7"), ("split", "7", "--accept"),
                ("split", "7", "--accept", "--ids", "71,72"), ("try", "7"), ("cleanup", "7"),
                ("cleanup", "7", "--apply"), ("record", "7"), ("merge", "7"), ("waves", "7"),
                ("init-issue", "7", "--from-brief", str(d / "brief.md")))
        self._assert_held(d, *FORGED, by=("publish",))

    def test_so_does_one_that_the_host_refuses(self) -> None:
        for pr, commands, tried in (
                ("OPEN", (("publish", "7"), ("revert", "7"), ("split", "7", "--accept"),
                          ("cleanup", "7", "--apply"), ("merge", "7")),
                 ["pr close", "issue create", "pr ready"]),
                ("MERGED", (("revert", "7"), ("cleanup", "7", "--apply")), ["issue close"])):
            with self.subTest(the_pr_is=pr):
                self._afresh()
                d = self._reach(state.COMPLETE)
                _write(d, {**TEXTS, "publish.json": json.dumps(MARKED),
                           "split-proposal.md": _proposal()})
                self._host(pr=pr, at=dict.fromkeys(CHANGES, "exit 1"))
                with self._outlived(d, {"patch.diff": FORGED_PATCH}, driver=MERGES,
                                    extra=TRACKER):
                    if pr == "MERGED":
                        self._merged()
                    self._git_at("push", f": > {shlex.quote(str(self.out))}/pushes; exit 1")
                    self._leave_the_record(d, *commands)
                    self.assertEqual(self._on_host(), tried)
                    self.assertTrue((self.out / "pushes").exists(), "no push was tried")
                    (self.out / "pushes").unlink()
                self._assert_held(d, "patch.diff", by=("publish",))

    def test_so_does_one_that_finds_nothing_to_do(self) -> None:
        d = self._reach(state.COMPLETE)
        _write(d, {**TEXTS, **_published()})
        self._host(pr="MERGED", issue="CLOSED")
        with self._outlived(d, {"patch.diff": FORGED_PATCH}, driver=MERGES,
                            extra=f'{TRACKER}\n\n{TRY}\n\n[records]\nmode = "commit"'):
            self._leave_the_record(
                d, ("merge", "7"), ("cleanup", "7", "--apply"), ("cleanup",), ("try", "7"),
                ("publish", "7", "--dry-run"), ("revert", "7", "--dry-run"),
                ("record", "7", "--dry-run"))
            self.assertTrue((self.out / "tried").exists())
            for pr, args in (("CLOSED", ("revert", "7")), ("OPEN", ("merge", "7", "--dry-run"))):
                self._host(pr=pr)
                self._leave_the_record(d, args)
            self.assertEqual(self._on_host(), [])
        self._assert_held(d, "patch.diff", by=("publish",))

    def test_what_is_planted_meanwhile_is_seen_before_the_host_is_touched(self) -> None:
        """Each asked before it had begun; the row writes while it is at work."""
        late = {"tracker-comment.md": "planted\n"}
        for args, at, tried in (
                (("publish", "7"), "git commit", []), (("revert", "7"), "pr view", []),
                (("split", "7", "--accept"), "issue view", []),
                (("cleanup", "7", "--apply"), "issue view", []), (("merge", "7"), "pr view", []),
                (("merge", "7"), "pr edit", ["pr edit"]),
                (("merge", "7"), "pr ready", ["pr ready", "pr ready"])):
            with self.subTest(command=" ".join(args), at=at):
                self._afresh()
                base = "line" if at == "pr edit" else "main"
                d = self._clean_leftover(state.COMPLETE, {
                    **TEXTS, "publish.json": json.dumps({**MARKED, "base": base}),
                    "split-proposal.md": _proposal()})
                self._configure(driver=MERGES, extra=TRACKER)
                plants = _plants(d, late)
                self._host(pr="MERGED" if args[0] == "cleanup" else "OPEN", base=base,
                           at={at: plants})
                if at == "git commit":
                    self._git_at("commit", plants)
                got = self._run(*args)
                self.assertEqual((got.returncode, self._on_host()), (1, tried), got.stderr)
                self.assertTrue(self._said(got, d), got.stderr)
                self.assertEqual((self._reads(), len(self._records())), (state.HELD, 1))
                self.assertEqual(any("--undo" in a for a in self._asked()),
                                 at == "pr ready")       # which goes back to a draft
                if at == "pr edit":                      # and the next attempt records that base
                    (d / "tracker-comment.md").unlink()
                    self._host()
                    self._run(*args)
                    self.assertEqual(json.loads((d / "publish.json").read_bytes())["base"], "main")

    def test_so_is_what_is_planted_before_a_push_onto_the_branch_of_a_pr(self) -> None:
        theirs = self._their_pr()
        d = self._clean_leftover(state.COMPLETE, TEXTS, brief=ONTO)
        self._host(at={"pr list": theirs})
        there = self._target("ls-remote", "origin")
        self._git_at("commit", _plants(d, {"tracker-comment.md": "planted\n"}))
        got = self._pdca("publish", "7")
        self.assertEqual((got.returncode, len(self._said(got, d))), (1, 1), got.stderr)
        self.assertEqual(self._target("ls-remote", "origin"), there, got.stderr)
        self.assertEqual((self._reads(), (d / "publish.json").exists()), (state.HELD, False))
        (d / "tracker-comment.md").unlink()              # released, it is pushed there
        (self.bin / "git").unlink()
        got = self._pdca("publish", "7")
        self.assertEqual((got.returncode, self._records()), (0, []), got.stderr)
        self.assertNotEqual(self._target("ls-remote", "origin"), there)

    def test_the_gate_runs_of_the_host_leave_it_too(self) -> None:
        """What the checks of the host say is no evidence, so it is written beside the record."""
        d = self._reach(state.COMPLETE)
        _write(d, TEXTS)
        with self._outlived(d, {"patch.diff": FORGED_PATCH},
                            extra='[[gates.host_ci]]\ncmd = "exit 1"'):
            record = self._record()
            kept = record.read_bytes()
            got = self._pdca("publish", "7")
            self.assertEqual((got.returncode, self._pushed()), (1, ["main"]), got.stderr)
            self.assertTrue((d / "host-ci.json").exists(), got.stderr)
            self.assertEqual(record.read_bytes(), kept)
            self.assertEqual(self._reads(), state.COMPLETE)
        self._assert_held(d, "patch.diff", by=("publish",))


class GoingOnSettlesFirst(_Commands):
    """(f): one that writes takes a record that holds nothing away first, or it does not begin."""

    def _each(self):
        """Each command that goes on to write, and what for: the state it starts from, files, what
        the host says, the state it leaves, and whether it touches the host."""
        notes = json.dumps({"title": "t"})
        resolved = json.dumps({"title": "t", "resolved": {"github_state": "CLOSED"}})
        done, base = state.COMPLETE, {**PUBLISHED, "merge_eligible": True, "base": "line"}
        return (
            ("a push", done, TEXTS, ("publish", "7"), {}, done, True),
            ("its texts first", done, {}, ("publish", "7"), {}, done, True),
            ("a corrected text first", done, LINKED, ("publish", "7"), {}, done, True),
            ("a PR withdrawn", done, _published(), ("revert", "7"), {}, done, True),
            ("a stamp", done, {}, ("revalidate", "7"), {}, done, False),
            ("a proposal", state.AWAITING_SIGNOFF, {}, ("split", "7"), {},
             state.AWAITING_SIGNOFF, False),
            ("issues and children", state.PLANNED, {"split-proposal.md": _proposal()},
             ("split", "7", "--accept"), {}, state.BUILT, True),
            ("a discontinue", state.AWAITING_SIGNOFF, {}, ("cleanup", "7", "--apply"),
             {"issue": "CLOSED"}, state.DISCONTINUED, False),
            ("a tracker's word", state.UNPLANNED, {"notes.json": notes},
             ("cleanup", "7", "--apply"), {"issue": "CLOSED"}, state.RESOLVED, False),
            ("that word taken back", state.RESOLVED, {"notes.json": resolved},
             ("cleanup", "7", "--apply"), {}, state.UNPLANNED, False),
            ("the mark of a merge", done, _published(), ("merge", "7"), {}, done, True),
            ("its base", done, {"publish.json": json.dumps(base)}, ("merge", "7"),
             {"base": "line"}, done, True),
            ("its remarks", done, {"publish.json": json.dumps(MARKED)}, ("merge", "7"), {}, done,
             True),
            ("no remarks any more", done, {"publish.json": json.dumps(MARKED),
                                           "merge-remarks.json": "{}\n"}, ("merge", "7"), {},
             done, True))

    def _leftover(self, was: str, files: dict[str, str]) -> Path:
        if was not in (state.UNPLANNED, state.RESOLVED):
            return self._clean_leftover(was, files)
        d = self.results / "issue_7"                     # a tracker item with no brief yet
        d.mkdir()
        _write(d, files)
        self._configure(row=self._script(waits=True))
        self._killed("gates", "7")
        self.assertEqual((self._reads(), len(self._records())), (was, 1))
        return d

    def test_the_record_goes_before_what_a_command_writes(self) -> None:
        for writes, was, files, args, says, reads, there in self._each():
            with self.subTest(writes=writes, command=" ".join(args)):
                self._afresh()
                d = self._leftover(was, files)
                self._configure(driver=MERGES, extra=TRACKER)
                self._host(**says)
                before, got = _tree(d), self._run(*args)
                self.assertNotIn("Traceback", got.stderr)
                self.assertEqual(self._said(got, d), [])
                self.assertNotEqual(_tree(d), before, f"it wrote nothing: {got.stderr}")
                self.assertEqual((self._reads(), self._records()), (reads, []), got.stderr)
                self.assertEqual(bool(self._on_host()), there, got.stderr)

    def test_one_whose_record_cannot_go_stops_before_the_host_is_touched(self) -> None:
        for writes, was, files, args, says, _, _ in self._each():
            with self.subTest(writes=writes, command=" ".join(args)):
                self._afresh()
                d = self._leftover(was, files)
                self._configure(driver=MERGES, extra=TRACKER)
                self._host(**says)
                self._unlockable("7")
                before, record = _tree(d), self._record()
                kept, got = record.read_bytes(), self._run(*args)
                self.assertEqual(got.returncode, 1, got.stderr)
                self.assertNotIn("Traceback", got.stderr)
                self.assertEqual(self._on_host(), [], got.stderr)
                self.assertEqual((_tree(d), self._reads(), record.read_bytes()),
                                 (before, was, kept), got.stderr)
                self.assertIn(json.dumps(str(record)), got.stderr)

    def test_a_revert_pr_is_opened_and_recorded(self) -> None:
        for stuck in (False, True):
            with self.subTest(the_record_cannot_go=stuck):
                self._afresh()
                d = self._clean_leftover(state.COMPLETE, _published())
                self._merged()
                self._host(pr="MERGED")
                if stuck:
                    self._unlockable("7")
                got = self._pdca("revert", "7")
                self.assertEqual((got.returncode, (d / "revert.json").exists()),
                                 (int(stuck), not stuck), got.stderr)
                self.assertEqual(self._on_host(), [] if stuck else ["pr create", "revert/7"])
                self.assertEqual((self._reads(), len(self._records())),
                                 (state.COMPLETE, int(stuck)))

    def test_a_bundle_the_driver_makes_where_one_was_starts_fresh(self) -> None:
        briefs = self.tmp / "briefs"
        briefs.mkdir()
        _write(briefs, {"7.md": "- **Slug:** again\n- **Test file:** x\n"})
        for iid, args, reads in (
                ("7", ("init-issue", "7", "--from-brief", str(briefs / "7.md")), state.PLANNED),
                ("7", ("flow", "7", "--from-briefs", str(briefs), "--no-publish"),
                 state.COMPLETE),
                ("BATCH1", ("flow", "--from-csv", "none.csv", "--no-publish"),
                 state.COMPLETE)):                       # an id the stub of a batch Plan picks
            for stuck in (False, True):
                with self.subTest(command=" ".join(args), the_record_cannot_go=stuck):
                    self._afresh()
                    d = self._held_bundle(iid)
                    self._configure()
                    self.assertEqual(self._reads(iid), state.HELD)
                    shutil.rmtree(d)
                    self.assertEqual(self._reads(iid), state.UNPLANNED)     # it holds nothing now
                    if stuck:
                        self._unlockable(iid)
                    got = self._pdca(*args)
                    if stuck:
                        self.assertEqual((got.returncode, d.exists()), (1, False), got.stderr)
                        self.assertIn(json.dumps(str(self._record())), got.stderr)
                        continue
                    self.assertEqual((got.returncode, self._reads(iid), self._records()),
                                     (0, reads, []), got.stderr)

    def test_so_do_the_children_that_a_split_makes(self) -> None:
        for how in ("whole", "torn", "cannot go"):
            with self.subTest(the_record_left_there=how):
                self._afresh()
                d = self._held_bundle()
                self.assertEqual(self._reads(), state.HELD)
                shutil.rmtree(d)
                if how == "torn":
                    self._record().write_text("not one that can be read", encoding="utf-8")
                parent = self._bundle("500")
                _write(parent, {"split-proposal.md": _proposal()})
                if how == "cannot go":
                    self._unlockable("7")
                before = _tree(parent)
                got = self._pdca("split", "500", "--accept", "--ids", "7,8")
                if how == "cannot go":
                    self.assertEqual((got.returncode, _tree(parent)), (1, before), got.stderr)
                    self.assertEqual((d.exists(), (self.results / "issue_8").exists()),
                                     (False, False))
                    self.assertIn(json.dumps(str(self._record())), got.stderr)
                    continue
                self.assertEqual((got.returncode, self._reads(), self._reads("8")),
                                 (0, state.PLANNED, state.PLANNED), got.stderr)
                self.assertEqual(self._records(), [])

    def test_a_held_one_moved_away_holds_nothing_and_one_made_there_by_hand_is_held(self) -> None:
        d = self._held_bundle()
        d.rename(self.tmp / "elsewhere")
        self.assertEqual((self._reads(), len(self._records())), (state.UNPLANNED, 1))
        self._bundle(target="")
        self._assert_held(d, "brief.md", by=("publish",))
        self._record().unlink()
        self.assertEqual(self._reads(), state.PLANNED)


class AfterTheStep(_Commands):
    """(g), and a split whose first issue is filed: what is done on the host is not lost."""

    def test_publish_and_revert_record_a_step_that_is_done_and_say_so(self) -> None:
        for args, name, at, pr, done in (
                (("publish", "7"), "publish.json", "pr create", "OPEN", "the push is done"),
                (("publish", "7"), "publish.json", "git push", "OPEN", "the push is done"),
                (("revert", "7"), "revert.json", "pr close", "OPEN",
                 "the withdrawal of the PR is done"),
                (("revert", "7"), "revert.json", "pr create", "MERGED",
                 "the revert PR is done")):
            for how in ("planted", "its record cannot go"):
                for brief in ("", ONTO) if at == "git push" else ("",):
                    with self.subTest(command=args[0], at=at, how=how, onto=bool(brief)):
                        self._afresh()
                        self._step(args, name, at, pr, done, how, brief)

    def _step(self, args: tuple[str, ...], name: str, at: str, pr: str, done: str, how: str,
              brief: str) -> None:
        theirs = self._their_pr() if brief else ""
        d = self._clean_leftover(state.COMPLETE, {**TEXTS, **(
            _published() if args[0] == "revert" else {})}, brief=brief)
        if pr == "MERGED":
            self._merged()
        record = self._record()
        lock = shlex.quote(str(record.with_suffix(".lock")))
        does = (_plants(d, {"patch.diff": FORGED_PATCH}) if how == "planted" else
                f"rm {lock}\nmkdir {lock}\n")
        self._host(pr=pr, at={at: does, "pr list": theirs or ":"})
        if at == "git push":
            self._git_at("push", does)
        got = self._pdca(*args)
        self.assertEqual(got.returncode, 1, got.stderr)
        self.assertTrue(self._on_host(), got.stderr)
        self.assertTrue((d / name).exists(), got.stdout + got.stderr)
        self.assertEqual(json.loads((d / name).read_bytes()).get(
            "reverts" if args[0] == "revert" else "pr_url"), PR, got.stderr)
        line = next((ln for ln in got.stderr.splitlines() if done in ln), "")
        self.assertIn(f'"{name}" is the driver\'s own record of it', line, got.stderr)
        self.assertIn(json.dumps(str(record)), line)
        self.assertNotIn("goes no further", got.stderr)
        self.assertEqual((self._reads(), self._records()),
                         (state.HELD if how == "planted" or name == "publish.json" else
                          state.COMPLETE, [record]))
        if how == "planted":                             # and it stays on the way out
            self.assertIn('"patch.diff"', line)
            _write(d, {"patch.diff": PATCH})
            record.unlink()
            self.assertEqual((self._reads(), (d / name).exists()), (state.COMPLETE, True))

    def test_publish_writes_its_own_record_over_one_that_was_planted(self) -> None:
        d = self._clean_leftover(state.COMPLETE, TEXTS)
        self._host()
        self._git_at("push", _plants(d, {"publish.json": '{"pr_url": "https://x.example/9"}\n'}))
        got = self._pdca("publish", "7")
        self.assertEqual(json.loads((d / "publish.json").read_bytes())["pr_url"], PR, got.stderr)
        self.assertEqual((got.returncode, self._reads(), got.stderr.count("the push is done")),
                         (1, state.HELD, 1), got.stderr)
        line = next(ln for ln in got.stderr.splitlines() if "the push is done" in ln)
        self.assertIn('"publish.json" had changed before this was written', line)
        self.assertIn(f"Delete {json.dumps(str(self._record()))}", line)     # the only way out

    def test_a_split_whose_parent_is_held_once_an_issue_is_filed(self) -> None:
        d = self._clean_leftover(state.PLANNED, {"split-proposal.md": _proposal()})
        self._configure(extra=TRACKER)
        self._host(at={"issue create": _plants(d, {"SUMMARY.md": "planted\n"})})
        got = self._pdca("split", "7", "--accept")
        self.assertEqual((got.returncode, self._on_host()), (1, ["issue create"] * 2),
                         got.stderr)
        self.assertEqual(len(self._said(got, d)), 1, got.stderr)
        self.assertIn("#71, #72", got.stderr)
        self.assertIn("split 7 --accept --ids 71,72", got.stderr)
        self.assertEqual(sorted(p.name for p in self.results.glob("issue_*")), ["issue_7"])
        self.assertFalse((d / "close-disposition").exists())
        self.assertEqual((self._reads(), len(self._records())), (state.HELD, 1))
        (d / "SUMMARY.md").unlink()                      # released, that command goes on
        got = self._pdca("split", "7", "--accept", "--ids", "71,72")
        self.assertEqual((got.returncode, self._reads("71"), self._reads("72"), self._records()),
                         (0, state.PLANNED, state.PLANNED, []), got.stderr)


class ALiveRunIsLeftAlone(_Commands):
    """(j): what is still going holds nothing, and its record is its own."""

    def test_no_command_removes_or_rewrites_the_record_of_a_live_run(self) -> None:
        d = self._reach(state.COMPLETE)
        files = {**TEXTS, **_published(), "split-proposal.md": _proposal()}
        _write(d, files)
        self._configure(row=self._script(waits=True), driver=MERGES,
                        extra=f'{TRACKER}\n\n{TRY}\n\n[records]\nmode = "commit"')
        self._host()
        with self._live("gates", "7") as run:
            record = self._record()
            was = record.stat()
            kept = record.read_bytes(), was.st_ino, was.st_mtime_ns
            for args, acts in (
                    (("publish", "7"), True), (("revert", "7"), True), (("merge", "7"), True),
                    (("revalidate", "7"), True), (("cleanup", "7", "--apply"), True),
                    (("cleanup",), False), (("record", "7", "--dry-run"), False),
                    (("split", "7"), False), (("split", "7", "--accept"), True),
                    (("try", "7"), False), (("waves", "7"), False), (("status", "7"), False),
                    (("flow", "7", "--no-publish"), False)):
                with self.subTest(command=" ".join(args)):
                    (self.out / "gh").unlink(missing_ok=True)
                    self._host(pr="MERGED" if args[0] == "cleanup" else "OPEN")
                    before, got = _tree(d), self._run(*args)
                    self.assertEqual(self._said(got, d), [])
                    now = record.stat()
                    self.assertEqual((record.read_bytes(), now.st_ino, now.st_mtime_ns), kept,
                                     got.stderr)
                    self.assertEqual(_tree(d) != before or "issue close" in self._on_host(),
                                     acts, got.stderr)   # as with no gate run beside it
            self.assertIsNone(run.poll(), "that run was over before the commands were")

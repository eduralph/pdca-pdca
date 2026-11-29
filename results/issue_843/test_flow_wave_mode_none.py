"""`[driver].wave_mode = "none"`: nothing happens at a wave boundary (#843).

`"stack"` folds each wave onto a pushed integration line and `"merge"` readies and merges PRs
nobody has looked at. `"none"` does neither: each accepted bundle gets a draft PR against its
real target base, as in a single-bundle run. No line is created or pushed, nothing is folded,
readied or merged, finished ids are not carried (#646) and no bundle gets a base of its own
(#727). Waves still set the build order, a `Conflicts with` pair included, and the later
member of such a pair is built on the plain base. A batch that declares a dependency is
refused up front (`pdca flow <ids>`, `pdca waves`) or held (the `--from-csv` sweep, split
adoption), since nothing puts a prerequisite's work on its dependent's base. A leftover
`stack-base` marker is ignored by every reader that takes the config. An accepted bundle that
no PR holds the accepted work of is held `"no-pr"` (exit 3) by the run and by the same
command re-run, with `pdca publish <id>` as the step and no `rm -rf` hint. A record counts
only for the target the brief names now (a PR into its repo @ base, or a commit on its
`Onto branch`; a `Stacks on` bundle's base is #844's and not compared). A record with no
patch digest is trusted on a re-run, with one note, while the run that accepted the bundle
holds it whenever its own publish pushed nothing. Under `"none"` only, a failed
`gh pr create` records the branch's open PR into the same base, never one into another
base. Both record writers put the patch digest on the record, the `Onto branch` one
included, which is what holds an iterated `Onto branch` bundle and what
`merged.merged_into` checks in every mode.

The flow cases drive the real CLI (`cli.main`, which runs `flow.flow_ids`) over the
`StackFoldGit` fixture of tests/test_integrate_stack_bases.py — a bare `origin` and a primary
checkout, real git — loaded by path as tests/test_flow_same_wave_conflict.py does. The
`Config` is the fixture's, built directly (`Config.load` is patched to return it), so a run
under `"none"` starts even where the loader would refuse the value. Do/Check/sign-off are
stubbed (`flow._drive_wave` writes the patch and the two publish texts and accepts, and
records the `same_wave` check it was handed); publish is the real one with the publisher in
`command` mode; `gh` is a stub in front of `subprocess.run` that answers only the `--json`
fields it is asked for, as `gh` does; everything else runs for real.

Only modules are imported (never a symbol the change adds), so with the production change
reverted these cases still load and run — and fail on their assertions.
    cd template && PYTHONPATH=src python3 -m unittest tests.test_flow_wave_mode_none
"""

from __future__ import annotations

import dataclasses
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import (cli, config, drift, flow, gates, integrate, merged, publish, state,
                          worktree)

_SPEC = importlib.util.spec_from_file_location(
    "stack_bases_fixture", Path(__file__).with_name("test_integrate_stack_bases.py"))
sb = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(sb)

TODAY = "2026-11-10"
OLD_LINE = "pdca-integration/main-rold"     # an earlier stack-mode run's line, left behind
# What runs the flow must never reach under "none" (#646, #727, the fold).
_SPIED = ("_carry_finished", "_base_plans", "_bundle_bases", "_fold_lines")
# A bundle-scoped verifier row recording the three base exports, as tests/test_verify_base.py.
_ECHO_BASES = {
    "id": "C4", "tier": "C4", "label": "record bases", "scope": "bundle", "gating": True,
    "cmd": ('printf "%s\\n%s\\n%s\\n" "${PDCA_BASE-UNSET}" "${PDCA_VERIFY_BASE-UNSET}" '
            '"${PDCA_BRIEF_BASE-UNSET}" > "$PDCA_BUNDLE/bases.txt"'),
}


#: What `gh pr create` says when it fails for some reason other than an existing PR.
_CREATE_FAILED = "pull request create failed: GraphQL: Something went wrong (createPullRequest)"


def _already_exists(branch: str, base: str, url: str) -> str:
    """What `gh pr create` says when the head already has an open PR into that base."""
    return f'a pull request for branch "{branch}" into branch "{base}" already exists:\n{url}\n'


def _sha(d: Path) -> str:
    return hashlib.sha256((d / "patch.diff").read_bytes()).hexdigest()


def _only(fields: list[str], full: dict) -> dict:
    """``full`` cut down to the ``--json`` fields asked for, as `gh` answers."""
    return {k: v for k, v in full.items() if k in fields}


class _NoneRun(unittest.TestCase):
    """The fixture, the stubs and the drivers shared by the cases below."""

    MODE = "none"

    def setUp(self) -> None:
        self.fx = sb.StackFoldGit()           # real git: bare origin + primary checkout
        self.fx.setUp()
        self.addCleanup(self.fx.tearDown)
        self.cfg = self.fx.cfg
        self.cfg.publisher = dataclasses.replace(self.cfg.publisher, mode="command")
        self.cfg.fix_branch_pattern = "fix/{id}"
        self.cfg.wave_mode = self.MODE        # set directly, never through Config.load
        self.changes: dict[str, dict[str, str]] = {}   # id → the files its build adds
        self.built: list[str] = []                     # bundle names, in build order
        self.marker_at_build: dict[str, bool] = {}     # bundle → had a stack-base file
        self.same_waves: list = []            # the `same_wave` each `_drive_wave` was handed
        self.gh_calls: list[list[str]] = []
        # The owner of origin, as publish computes it for a PR's head: what the host reports
        # as `headRepositoryOwner` for a PR from a branch pushed there.
        self.owner = publish._fork_owner(self.fx.primary) or "org"
        self.create_fails: dict[str, str] = {}  # id → stderr of its failed `gh pr create`
        self.create_raises: set[str] = set()  # ids whose `gh pr create` raises (no gh)
        self.list_raises = False              # `gh pr list` raises (no gh)
        self.open_prs: dict[str, tuple[str, str]] = {}   # branch → (URL, base) of its open PR
        self.merged_prs: dict[str, str] = {}  # PR URL → the head commit it merged with
        self.texts_fail: set[str] = set()     # bundles whose publish texts fail draft/T4
        self._real_run = subprocess.run

    # -- fixture ---------------------------------------------------------------------------

    def _plan(self, iid: str, files: dict[str, str] | None = None, *, extra: str = "",
              target: bool = True) -> Path:
        """A briefed (PLANNED) bundle whose build adds ``files`` (none: a close/no-fix)."""
        d = self.cfg.bundle(iid)
        if target:
            sb._brief(d, extra=extra)
        else:
            d.mkdir(parents=True, exist_ok=True)
            (d / "brief.md").write_text(f"- **Slug:** {iid.lower()}\n{extra}",
                                        encoding="utf-8")
        self.changes[iid] = dict(files or {})
        return d

    def _finished(self, iid: str, *, archived: bool = False) -> Path:
        """A COMPLETE bundle outside the run (archived to ``completed/`` if asked)."""
        d = (self.cfg.bundle_root / "completed" / f"issue_{iid}") if archived \
            else self.cfg.bundle(iid)
        sb._brief(d)
        (d / "patch.diff").write_text(sb._new_file_patch(f"{iid}.txt", iid), encoding="utf-8")
        sb._accept(d)
        return d

    def _earlier_attempt(self, iid: str, *, digest: bool) -> Path:
        """An earlier attempt of ``iid``: its branch on origin, its draft PR, its record
        (with the digest of its own patch when ``digest``). The bundle is then rebuilt by the
        run (an iterate keeps the record)."""
        d = self.fx._publish(iid, {f"{iid}.txt": "earlier attempt\n"})
        if digest:
            rec = json.loads((d / "publish.json").read_text(encoding="utf-8"))
            rec["patch_digest"] = _sha(d)
            (d / "publish.json").write_text(json.dumps(rec), encoding="utf-8")
        self.changes[iid] = {f"{iid}.txt": "accepted rebuild"}
        return d

    def _iterate(self, iid: str, files: dict[str, str]) -> None:
        """Send accepted bundle ``iid`` back before Do, as an iterate does, keeping its
        publish record; the next run builds ``files``."""
        d = self.cfg.bundle(iid)
        for name in ("patch.diff", "check-gates.json", "SUMMARY.md"):
            (d / name).unlink()
        self.assertEqual(state.state(d), state.PLANNED)
        self.changes[iid] = dict(files)

    def _onto_branch(self, iid: str) -> Path:
        """A briefed bundle whose brief puts its fix on the open PR of ``feature/x`` (a
        branch someone else pushed): an `Onto branch` commit, no new PR."""
        self.fx._push_from_human({"x.txt": "x\n"}, to="feature/x")
        self.open_prs["feature/x"] = ("https://example.test/pr/x", "main")
        return self._plan(iid, {f"{iid}.txt": iid},
                          extra="- **Onto branch:** origin/feature/x\n")

    # -- stubs -----------------------------------------------------------------------------

    def _gh(self, args, *a, **kw):
        """`gh`, answered: `pr create` opens a PR unless told to fail or raise; `pr list`
        answers from ``open_prs`` and `pr view` from ``merged_prs``, each with only the
        `--json` fields asked for; anything else succeeds with nothing to say. Every other
        command runs for real."""
        if not (isinstance(args, list) and args[:1] == ["gh"]):
            return self._real_run(args, *a, **kw)
        self.gh_calls.append(list(args))
        if args[:3] == ["gh", "pr", "create"]:
            branch = args[args.index("--head") + 1].partition(":")[2]
            iid = branch.removeprefix("fix/")
            if iid in self.create_raises:
                raise FileNotFoundError(2, "No such file or directory", "gh")
            if iid in self.create_fails:
                return subprocess.CompletedProcess(args, 1, "", self.create_fails[iid])
            return subprocess.CompletedProcess(args, 0, f"https://example.test/pull/{iid}\n", "")
        if args[:3] == ["gh", "pr", "list"]:
            if self.list_raises:
                raise FileNotFoundError(2, "No such file or directory", "gh")
            branch = args[args.index("--head") + 1]
            fields = args[args.index("--json") + 1].split(",")
            prs = []
            if branch in self.open_prs:
                url, base = self.open_prs[branch]
                prs = [_only(fields, {"url": url, "number": 7, "headRefName": branch,
                                      "headRepositoryOwner": {"login": self.owner},
                                      "baseRefName": base})]
            return subprocess.CompletedProcess(args, 0, json.dumps(prs), "")
        if args[:3] == ["gh", "pr", "view"] and args[3] in self.merged_prs:
            fields = args[args.index("--json") + 1].split(",")
            return subprocess.CompletedProcess(args, 0, json.dumps(_only(fields, {
                "state": "MERGED", "headRefOid": self.merged_prs[args[3]],
                "mergeCommit": None})), "")
        return subprocess.CompletedProcess(args, 0, "{}", "")

    def _drive_wave(self, cfg, wave: list[Path], **kw) -> int:
        """Build and accept each bundle: its patch (empty for a close/no-fix) and its two
        publish texts. Records whether it was built with a stack-base marker, and the
        same-wave accept check (#782) the run handed sign-off for the wave."""
        self.same_waves.append(kw.get("same_wave"))
        for d in wave:
            iid = d.name.removeprefix("issue_")
            self.built.append(d.name)
            self.marker_at_build[d.name] = (d / publish.STACK_BASE_FILE).exists()
            (d / "patch.diff").write_text(
                "".join(sb._new_file_patch(n, t) for n, t in self.changes[iid].items()),
                encoding="utf-8")
            (d / publish.COMMIT_MSG).write_text(f"Fix {iid}\n\nFixes #1\n", encoding="utf-8")
            (d / publish.PR_BODY).write_text(f"Fixes {iid}.\n", encoding="utf-8")
            sb._accept(d)
        return 1

    # -- drivers ---------------------------------------------------------------------------

    def _cli(self, *argv: str, csv_plan: bool = False) -> int:
        """``pdca <argv>`` through the real CLI, on the fixture's ``Config``; sets ``rc``,
        ``out`` and ``err``, and ``spies`` (the flow functions "none" must not reach)."""
        out, err = io.StringIO(), io.StringIO()
        with ExitStack() as st:
            st.enter_context(mock.patch.object(config.Config, "load", return_value=self.cfg))
            st.enter_context(mock.patch.object(subprocess, "run", self._gh))
            st.enter_context(mock.patch.object(flow, "_drive_wave", self._drive_wave))
            st.enter_context(mock.patch.object(
                publish, "draft_texts", lambda _cfg, d, **_k: d.name not in self.texts_fail))
            if csv_plan:   # the --from-csv Plan session: nothing new to brief
                st.enter_context(mock.patch.object(flow.leaves, "do_plan_batch"))
            self.spies = {n: st.enter_context(mock.patch.object(flow, n,
                                                                wraps=getattr(flow, n)))
                          for n in _SPIED}
            st.enter_context(redirect_stdout(out))
            st.enter_context(redirect_stderr(err))
            self.lines_before = self._lines_on_origin()
            self.rc = cli.main(list(argv))
        self.out, self.err = out.getvalue(), err.getvalue()
        self.assertNotIn("Traceback", self.err)
        return self.rc

    def _flow(self, *ids: str, publish_on: bool = True) -> int:
        return self._cli("flow", *ids, "--no-act", *([] if publish_on else ["--no-publish"]))

    # -- helpers ---------------------------------------------------------------------------

    def _lines_on_origin(self) -> list[str]:
        """Every integration line on origin, each with its tip."""
        return sb._git(self.fx.origin, "for-each-ref", "--format=%(refname) %(objectname)",
                       "refs/heads/pdca-integration/").splitlines()

    def _creates(self) -> list[list[str]]:
        return [c for c in self.gh_calls if c[:3] == ["gh", "pr", "create"]]

    def _lists(self) -> list[list[str]]:
        return [c for c in self.gh_calls if c[:3] == ["gh", "pr", "list"]]

    def _rec(self, iid: str) -> dict:
        return json.loads((self.cfg.bundle(iid) / "publish.json").read_text(encoding="utf-8"))

    def _parent(self, branch: str) -> str:
        return sb._git(self.fx.origin, "rev-parse", f"refs/heads/{branch}^").strip()

    def _nothing_at_the_boundary(self) -> None:
        """No integration line created or moved on origin by the last run, no ready / merge,
        none of the stack-mode steps reached."""
        self.assertEqual(self._lines_on_origin(), self.lines_before, self.err)
        for verb in ("ready", "merge"):
            self.assertFalse([c for c in self.gh_calls if c[:3] == ["gh", "pr", verb]],
                             self.gh_calls)
        for name, spy in self.spies.items():
            self.assertEqual(spy.call_count, 0, f"{name} ran under wave_mode = none")

    def _held_no_pr(self, iid: str) -> None:
        """The run held ``iid`` "no-pr": exit 3, its hold line naming `pdca publish <iid>`,
        and no `rm -rf` hint for it (a sibling's COMPLETE hint may still say one)."""
        self.assertEqual(self.rc, 3, self.err)
        line = [x for x in self.err.splitlines()
                if x.startswith(f"flow: issue_{iid} ") and "no PR holds" in x]
        self.assertEqual(len(line), 1, self.err)
        self.assertIn(f"`pdca publish {iid}`", line[0])
        self.assertIn(f"pdca publish {iid}", self.err)
        self.assertNotIn(f"rm -rf {self.cfg.bundle(iid)}", self.err)


class WaveModeNoneFlow(_NoneRun):

    # -- (a) independent bundles: a PR each against the base, nothing at the boundary -------

    def test_independent_bundles_each_get_a_pr_against_the_base_and_nothing_else(self):
        a = self._plan("A", {"a.txt": "a"})
        c = self._plan("C", {"c.txt": "c"})
        self.assertEqual(self._flow("A", "C"), 0, self.err)

        self._nothing_at_the_boundary()
        creates = self._creates()
        self.assertEqual(len(creates), 2, self.gh_calls)
        for cmd in creates:
            self.assertEqual(cmd[cmd.index("--base") + 1], "main", cmd)
        main = self.fx._tip("main")
        for iid, d in (("A", a), ("C", c)):
            self.assertEqual(state.state(d), state.COMPLETE)
            self.assertFalse((d / publish.STACK_BASE_FILE).exists(), iid)
            rec = self._rec(iid)
            self.assertEqual(rec["pr_url"], f"https://example.test/pull/{iid}")
            self.assertEqual(rec["base"], "main")
            self.assertEqual(rec["patch_digest"], _sha(d))
            self.assertEqual(self._parent(f"fix/{iid}"), main, iid)

    def test_a_conflicts_with_pair_is_ordered_and_the_later_member_built_on_the_base(self):
        a = self._plan("A", {"a.txt": "a"})
        c = self._plan("C", {"c.txt": "c"}, extra="- **Conflicts with:** A\n")
        # An earlier stack-mode run's marker, left in a bundle of this one.
        line_tip = self.fx._push_from_human({"line.txt": "line\n"}, to=OLD_LINE)
        publish.write_stack_base(c, OLD_LINE, line_tip)
        self.assertEqual(self._flow("A", "C"), 0, self.err)

        self.assertEqual(self.built, ["issue_A", "issue_C"])     # still two waves, in order
        # No same-wave accept check (#782) on the non-final wave: it guards a fold, and no
        # fold runs, so it would refuse accepts for nothing.
        self.assertEqual(self.same_waves, [None, None])
        self._nothing_at_the_boundary()
        self.assertFalse(self.marker_at_build["issue_C"], self.err)  # built on the plain base
        self.assertFalse(self.fx._has(integrate.integration_branch(self.cfg, "main",
                                                                   ["A", "C"])))
        main = self.fx._tip("main")
        self.assertEqual(self._parent("fix/C"), main)
        self.assertFalse(self.fx._ancestor(self.fx._tip("fix/A"), self.fx._tip("fix/C")))
        self.assertFalse(self.fx._ancestor(line_tip, self.fx._tip("fix/C")))
        for cmd in self._creates():
            self.assertEqual(cmd[cmd.index("--base") + 1], "main", cmd)
        for d in (a, c):
            self.assertFalse((d / publish.STACK_BASE_FILE).exists(), d.name)

    # -- (c) a declared dependency is refused before anything is built ----------------------

    def test_any_declared_dependency_refuses_the_run_before_anything_is_built(self):
        self._finished("P")                    # COMPLETE, active, outside the run
        self._finished("R", archived=True)     # COMPLETE, archived to completed/
        cases = (
            (["A", "B"], "B", "- **Depends on:** A\n", "`Depends on: A`"),
            (["E"], "E", "- **Depends on (merged):** R\n", "`Depends on (merged): R`"),
            (["F"], "F", "- **Stacks on:** P\n", "`Stacks on: P`"),
            (["G", "H"], "H", "- **Stacks on:** G\n", "`Stacks on: G`"),
        )
        for ids, who, field, edge in cases:
            with self.subTest(edge=edge):
                for iid in ids:
                    self._plan(iid, {f"{iid}.txt": iid}, extra=field if iid == who else "")
                self.built.clear()
                self.gh_calls.clear()
                self.assertEqual(self._flow(*ids), 2, self.err)
                self.assertIn(f"issue_{who} declares {edge}", self.err)
                self.assertIn('"stack"', self.err)
                self.assertIn('"merge"', self.err)
                self.assertIn("no bundle was built", self.err)
                self.assertEqual(self.built, [])
                self.assertEqual(self.gh_calls, [])
                for iid in ids:
                    self.assertEqual(state.state(self.cfg.bundle(iid)), state.PLANNED)

    def test_the_sweep_and_split_adoption_hold_a_bundle_that_declares_a_dependency(self):
        self._finished("P")
        a = self._plan("A", {"a.txt": "a"})
        b = self._plan("B", {"b.txt": "b"}, extra="- **Depends on:** A\n")
        q = self._plan("Q", {"q.txt": "q"}, extra="- **Depends on:** P\n")
        csv = self.fx.tmp / "export.csv"
        csv.write_text("id\n", encoding="utf-8")
        # Split adoption re-levels through the same tolerant path (`flow._reschedule`).
        err = io.StringIO()
        with redirect_stderr(err):
            waves_left = flow._reschedule(self.cfg, [a, b, q])
        self.assertEqual(waves_left, [[a]], err.getvalue())
        # The --from-csv sweep: B and Q held and named, A driven; exit by the sweep's rule.
        self.assertEqual(self._cli("flow", "--from-csv", str(csv), "--no-act", csv_plan=True),
                         0, self.err)
        for iid, edge in (("B", "`Depends on: A`"), ("Q", "`Depends on: P`")):
            held = [x for x in self.err.splitlines()
                    if x.startswith(f"flow: issue_{iid} held this run")]
            self.assertEqual(len(held), 1, self.err)
            self.assertIn(edge, held[0])
            self.assertIn('"stack"', held[0])
            self.assertIn('"merge"', held[0])
            self.assertEqual(state.state(self.cfg.bundle(iid)), state.PLANNED)
        self.assertEqual(self.built, ["issue_A"])
        self.assertEqual(state.state(a), state.COMPLETE)
        self._nothing_at_the_boundary()

    # -- (e) no PR of the accepted work: exit 3, again on a re-run, with `pdca publish` -----

    def test_a_failed_pr_create_holds_the_bundle_in_the_run_and_every_re_run(self):
        self._plan("A", {"a.txt": "a"})
        self._plan("C", {"c.txt": "c"})
        self.create_fails["A"] = _CREATE_FAILED
        self._flow("A", "C")
        self._held_no_pr("A")
        self.assertEqual(self._rec("A")["pr_url"], "")
        self.assertEqual(self._rec("C")["pr_url"], "https://example.test/pull/C")
        self._nothing_at_the_boundary()
        # The same command re-run, the id alone, and the id beside a new one.
        self._flow("A", "C")
        self._held_no_pr("A")
        self._flow("A")
        self._held_no_pr("A")
        self.assertNotIn("rm -rf", self.err)       # the id alone: no destroy hint at all
        self._plan("D", {"d.txt": "d"})
        self._flow("A", "D")
        self._held_no_pr("A")
        self.assertEqual(state.state(self.cfg.bundle("D")), state.COMPLETE)

    def test_an_iterated_bundle_whose_rebuild_was_not_published_is_held(self):
        # The old PR still holds the rejected attempt (its digest); the accepted rebuild's
        # texts fail, so nothing publishes it.
        self._earlier_attempt("A", digest=True)
        self.texts_fail.add("issue_A")
        self._flow("A")
        self._held_no_pr("A")
        self.assertEqual(self._creates(), [])
        self.assertNotEqual(self._rec("A")["patch_digest"], _sha(self.cfg.bundle("A")))
        self.texts_fail.clear()
        self._flow("A")
        self._held_no_pr("A")

    def test_an_onto_branch_commit_records_its_digest_and_an_iterate_of_it_is_held(self):
        # An `Onto branch` brief publishes under "none" as in any mode: a commit on the
        # open PR's branch, no new PR. Its record carries the digest like a new PR's does,
        # so once the bundle is rebuilt and that rebuild is not published, the PR holds the
        # older attempt and the bundle is held.
        p = self._onto_branch("P")
        self.assertEqual(self._flow("P"), 0, self.err)
        self.assertEqual(self._creates(), [])
        self.assertEqual(self.fx._show("refs/heads/feature/x", "P.txt"), "P\n")
        rec = self._rec("P")
        self.assertEqual((rec["mode"], rec["branch"], rec["pr_url"]),
                         ("stacked", "feature/x", "https://example.test/pr/x"))
        self.assertEqual(rec["patch_digest"], _sha(p))
        self.assertNotIn("no PR holds", self.err)
        self._iterate("P", {"P.txt": "P, rebuilt"})
        self.texts_fail.add("issue_P")
        self._flow("P")
        self._held_no_pr("P")
        self.texts_fail.clear()
        self._flow("P")                              # the same command re-run
        self._held_no_pr("P")

    def test_a_record_with_no_digest_is_trusted_with_one_note(self):
        # A record written before publish recorded a digest: trusted, said once on stderr.
        a = self._finished("A")
        (a / "publish.json").write_text(json.dumps({
            "mode": "new-pr", "branch": "fix/A", "pr_url": "https://example.test/pr/A",
            "base": "main", "repo": "org/repo"}), encoding="utf-8")
        self._plan("B", {"b.txt": "b"})
        for ids in (["A"], ["A", "B"]):
            with self.subTest(ids=ids):
                self.assertEqual(self._flow(*ids), 0, self.err)
                notes = [x for x in self.err.splitlines()
                         if x.startswith("flow: note — issue_A")]
                self.assertEqual(len(notes), 1, self.err)
                self.assertIn("https://example.test/pr/A", notes[0])
                self.assertIn("cannot be confirmed", notes[0])
                self.assertNotIn("no PR holds", self.err)
                self.assertIn(f"rm -rf {a}", self.err)   # not held: its COMPLETE hint stands

    def test_a_rebuild_whose_publish_pushed_nothing_is_held_whatever_its_old_record_says(self):
        # The run that accepts a bundle knows whether its own publish pushed: when it did
        # not, the PR on the earlier attempt's record does not hold the accepted rebuild,
        # even though that record has no digest to compare and a re-run, which has only the
        # record, trusts it (the case above). Two ways a publish stops before its push: A's
        # texts fail, and B's patch no longer applies to the base.
        self._earlier_attempt("A", digest=False)
        self._earlier_attempt("B", digest=False)
        self.texts_fail.add("issue_A")
        self.fx._push_from_human({"B.txt": "on main since\n"}, to="main")
        self._flow("A", "B")
        self.assertIn("flow: issue_A — publish texts not ready", self.err)
        self.assertIn("patch may not apply", self.err)
        self.assertIn("flow: issue_B is COMPLETE but publish did not complete", self.err)
        for iid in ("A", "B"):
            self._held_no_pr(iid)
            (line,) = [x for x in self.err.splitlines()
                       if x.startswith(f"flow: issue_{iid} ") and "no PR holds" in x]
            self.assertIn("pushed no branch this run", line)
            rec = self._rec(iid)                  # the earlier attempt's record, unchanged
            self.assertEqual(rec["pr_url"], f"https://example.test/pr/{iid}")
            self.assertNotIn("patch_digest", rec)
            # ... whose PR still holds the earlier attempt, not the accepted rebuild.
            self.assertEqual(self.fx._show(f"refs/heads/fix/{iid}", f"{iid}.txt"),
                             "earlier attempt\n")
        self.assertNotIn("counts as published", self.err)
        self.assertEqual(self._creates(), [])

    def test_a_retargeted_bundle_is_held_on_every_re_run_until_published_to_its_new_base(self):
        # A's PR into main is on its record. A is iterated, its brief retargeted to develop,
        # and rebuilt to the same patch.diff, whose texts then fail: the run holds it, since
        # its publish pushed nothing. The same command re-run has only the record, whose
        # digest matches the patch; but its PR is into main, so no PR against the target
        # holds the work, and the re-run holds A too, until `pdca publish A` opens one.
        self.fx._push_from_human({"develop.txt": "develop\n"}, to="develop")
        a = self._plan("A", {"a.txt": "a"})
        self.assertEqual(self._flow("A"), 0, self.err)
        rec = self._rec("A")
        self.assertEqual((rec["base"], rec["pr_url"]), ("main", "https://example.test/pull/A"))
        self._iterate("A", {"a.txt": "a"})                  # the same change, rebuilt
        bp = a / "brief.md"
        bp.write_text(bp.read_text(encoding="utf-8").replace("@ main", "@ develop"),
                      encoding="utf-8")
        self.texts_fail.add("issue_A")
        self._flow("A")
        self._held_no_pr("A")                                # the run: nothing pushed
        self.assertEqual(self._rec("A"), rec)                # the record, untouched ...
        self.assertEqual(rec["patch_digest"], _sha(a))       # ... holds this very patch
        self.texts_fail.clear()
        self._plan("D", {"d.txt": "d"})
        for ids in (["A"], ["A", "D"]):          # the same command re-run, then with a new id
            with self.subTest(ids=ids):
                self._flow(*ids)
                self._held_no_pr("A")
                (line,) = [x for x in self.err.splitlines()
                           if x.startswith("flow: issue_A ") and "no PR holds" in x]
                self.assertIn("https://example.test/pull/A was published to org/repo @ main",
                              line)
                self.assertIn("its brief now targets org/repo @ develop", line)
                self.assertNotIn("counts as published", self.err)
        # The step the line names ends the hold: a new PR, into develop.
        self.gh_calls.clear()
        self.assertEqual(self._cli("publish", "A"), 0, self.err)
        (cmd,) = self._creates()
        self.assertEqual(cmd[cmd.index("--base") + 1], "develop")
        self.assertEqual(self._rec("A")["base"], "develop")
        self.assertEqual(self._parent("fix/A"), self.fx._tip("develop"))
        self.assertEqual(self._flow("A"), 0, self.err)
        self.assertNotIn("no PR holds", self.err)

    def test_a_re_run_counts_a_record_only_for_the_target_its_brief_names_now(self):
        # A publish now records one of two shapes: a PR into the brief's repo @ base, or, for
        # an `Onto branch` brief, a commit on that branch. A record of another shape or for
        # another target is an earlier attempt's, whatever patch its PR holds: every record
        # here carries the digest of the patch the bundle holds now (one carries none, which
        # is trusted only for the brief's own target), so only its target can hold it.
        onto = "- **Onto branch:** origin/feature/{}\n"

        def pr(repo: str, base: str) -> dict:
            return {"mode": "new-pr", "repo": repo, "base": base}

        def commit_on(branch: str) -> dict:
            return {"mode": "stacked", "repo": "org/repo", "base": f"origin/feature/{branch}"}

        here = "org/repo @ main"
        on_x, on_y = ("`Onto branch` origin/feature/x in org/repo",
                      "`Onto branch` origin/feature/y in org/repo")
        cases = (   # brief base, brief extra, record, digest?, held for (record's, brief's)
            ("develop", "", pr("org/repo", "main"), True, (here, "org/repo @ develop")),
            ("develop", "", pr("org/repo", "main"), False, (here, "org/repo @ develop")),
            ("main", "", pr("org/old", "main"), True, ("org/old @ main", here)),
            ("main", "", commit_on("x"), True, (on_x, here)),
            ("main", onto.format("x"), pr("org/repo", "main"), True, (here, on_x)),
            ("main", onto.format("y"), commit_on("x"), True, (on_x, on_y)),
            ("main", "", pr("org/repo", "main"), True, None),   # its own target: counts
            ("main", "", pr("org/repo", "main"), False, None),  # ... with the note
            ("main", onto.format("x"), commit_on("x"), True, None),
        )
        for n, (base, extra, shape, digest, held) in enumerate(cases):
            iid = f"T{n}"
            with self.subTest(case=iid, base=base, extra=extra, record=shape, digest=digest):
                d = self._finished(iid)
                bp = d / "brief.md"
                bp.write_text(bp.read_text(encoding="utf-8").replace("@ main", f"@ {base}")
                              + extra, encoding="utf-8")
                url = f"https://example.test/pr/{iid}"
                rec = {**shape, "branch": f"fix/{iid}", "pr_url": url}
                if digest:
                    rec["patch_digest"] = _sha(d)
                (d / "publish.json").write_text(json.dumps(rec), encoding="utf-8")
                self._flow(iid)
                if held is None:
                    self.assertEqual(self.rc, 0, self.err)
                    self.assertNotIn("no PR holds", self.err)
                    self.assertEqual("cannot be confirmed" in self.err, not digest, self.err)
                    continue
                self._held_no_pr(iid)
                (line,) = [x for x in self.err.splitlines()
                           if x.startswith(f"flow: issue_{iid} ") and "no PR holds" in x]
                self.assertIn(f"{url} was published to {held[0]}, but its brief now targets "
                              f"{held[1]}", line)
                self.assertNotIn("counts as published", self.err)

    def test_a_finished_stacks_on_bundle_is_not_held_for_its_parent_s_base(self):
        # (guard) `Stacks on` under "none" is #844's. A "none" run refuses to build such a
        # bundle, but a finished one is re-checked like any other. `pdca publish` opens its PR
        # into the parent's branch, in this mode too (`publish.publish`'s `pr_base`), so a
        # re-run that held it for not targeting the brief's base would hold it with no way
        # out: only its digest is checked.
        p = self.fx._publish("P", {"P.txt": "P\n"})          # fix/P on origin, and its record
        sb._accept(p)
        s = self._plan("S", {"S.txt": "S"}, extra="- **Stacks on:** P\n")
        self._drive_wave(self.cfg, [s])                       # built and accepted
        self.assertEqual(self._cli("publish", "S"), 0, self.err)
        (cmd,) = self._creates()
        self.assertEqual(cmd[cmd.index("--base") + 1], "fix/P")
        rec = self._rec("S")
        self.assertEqual((rec["mode"], rec["base"], rec["patch_digest"]),
                         ("stacked-pr", "fix/P", _sha(s)))
        self.assertEqual(self._flow("S"), 0, self.err)
        self.assertNotIn("no PR holds", self.err)
        # Its digest is still checked: a rebuild that never reached that PR is held.
        (s / "patch.diff").write_text(sb._new_file_patch("S.txt", "S, rebuilt"),
                                      encoding="utf-8")
        self._flow("S")
        self._held_no_pr("S")

    def test_a_close_and_a_bundle_with_no_target_are_no_pr_holds(self):
        # (e2) guard: neither owes a PR.
        self._plan("X")                                        # close/no-fix: empty patch
        self._plan("Y", {"y.txt": "y"}, target=False)          # no `Repo + branch target`
        self._plan("Z", {"z.txt": "z"})
        self.assertEqual(self._flow("X", "Y", "Z"), 0, self.err)
        self.assertNotIn("no PR holds", self.err)
        self.assertEqual(self._flow("X", "Y", "Z"), 0, self.err)
        self.assertNotIn("no PR holds", self.err)

    def test_a_csv_sweep_re_run_does_not_see_a_complete_bundle(self):
        # (e3) guard: the re-check is the named-ids command's; the sweep never reaches one.
        # A is left COMPLETE with no PR (the named-ids case above holds it there).
        self._plan("A", {"a.txt": "a"})
        self.create_fails["A"] = _CREATE_FAILED
        self._flow("A")
        self.assertEqual(state.state(self.cfg.bundle("A")), state.COMPLETE)
        self.assertEqual(self._rec("A")["pr_url"], "")
        csv = self.fx.tmp / "export.csv"
        csv.write_text("id\n", encoding="utf-8")
        self.assertEqual(self._cli("flow", "--from-csv", str(csv), "--no-act", csv_plan=True),
                         0, self.err)
        self.assertIn("nothing to do", self.err)

    def test_a_dry_run_asks_no_host_and_reports_no_missing_pr(self):
        # (h) guard: --no-publish, and a stubbed publisher.
        self._plan("A", {"a.txt": "a"})
        self.assertEqual(self._flow("A", publish_on=False), 0, self.err)
        self.assertEqual(self._flow("A", publish_on=False), 0, self.err)
        self.cfg.publisher = dataclasses.replace(self.cfg.publisher, mode="stub")
        self._plan("B", {"b.txt": "b"})
        self.assertEqual(self._flow("B"), 0, self.err)
        self.assertEqual(self._flow("A", "B"), 0, self.err)
        self.assertEqual(self.gh_calls, [])
        self.assertNotIn("no PR holds", self.err)
        self.assertFalse((self.cfg.bundle("A") / "publish.json").exists())

    # -- (f) a refused `gh pr create` and the branch's open PR ------------------------------

    def test_the_branch_s_open_pr_is_recorded_when_pr_create_is_refused(self):
        d = self._earlier_attempt("A", digest=False)
        url = "https://example.test/pr/A"
        self.create_fails["A"] = _already_exists("fix/A", "main", url)
        self.open_prs["fix/A"] = (url, "main")
        self.assertEqual(self._flow("A"), 0, self.err)
        rec = self._rec("A")
        self.assertEqual((rec["pr_url"], rec["base"]), (url, "main"))
        self.assertEqual(rec["patch_digest"], _sha(d))
        self.assertIn('"fix/A" into branch "main" already exists', self.err)   # gh's words
        self.assertNotIn("no draft PR was opened", self.err)
        self.assertNotIn("did not complete", self.err)
        named = [x for x in self.err.splitlines() if url in x and "holds the pushed work" in x]
        self.assertEqual(len(named), 1, self.err)
        self.assertIn("fix/A", named[0])
        # What that PR shows now: the accepted rebuild, pushed to its branch.
        self.assertEqual(self.fx._show("refs/heads/fix/A", "A.txt"), "accepted rebuild\n")
        # A direct `pdca publish A` of it exits 0 too.
        self.assertEqual(self._cli("publish", "A"), 0, self.err)
        self.assertEqual(self._rec("A")["pr_url"], url)

    def test_an_open_pr_into_another_base_is_not_taken(self):
        # A's earlier attempt left its PR fix/A → main open; the brief now targets develop.
        # The host allows a second PR from that head into develop, so `gh pr create` fails
        # only for another reason (a transient error); the open PR into main does not hold
        # a change for develop and is not recorded as A's.
        self.fx._push_from_human({"develop.txt": "develop\n"}, to="develop")
        d = self._earlier_attempt("A", digest=False)
        bp = d / "brief.md"
        bp.write_text(bp.read_text(encoding="utf-8").replace("@ main", "@ develop"),
                      encoding="utf-8")
        self.open_prs["fix/A"] = ("https://example.test/pr/A", "main")
        self.create_fails["A"] = "HTTP 502: Bad Gateway (https://api.github.com/graphql)"
        self._flow("A")
        self._held_no_pr("A")
        (cmd,) = self._creates()
        self.assertEqual(cmd[cmd.index("--base") + 1], "develop")
        self.assertEqual(len(self._lists()), 1, self.gh_calls)      # the look-up ran ...
        rec = self._rec("A")
        self.assertEqual((rec["pr_url"], rec["base"]), ("", "develop"))   # ... found nothing
        self.assertIn("HTTP 502: Bad Gateway", self.err)                 # gh's words
        self.assertIn("no draft PR was opened", self.err)
        self.assertNotIn("holds the pushed work", self.err)
        self.assertEqual(self._parent("fix/A"), self.fx._tip("develop"))
        # Once a PR into develop is open on the branch, publish records that one.
        self.open_prs["fix/A"] = ("https://example.test/pr/A-develop", "develop")
        self.create_fails["A"] = _already_exists("fix/A", "develop",
                                                 "https://example.test/pr/A-develop")
        self.assertEqual(self._cli("publish", "A"), 0, self.err)
        rec = self._rec("A")
        self.assertEqual((rec["pr_url"], rec["base"]),
                         ("https://example.test/pr/A-develop", "develop"))

    def test_no_open_pr_for_the_branch_keeps_the_failure_and_the_hold(self):
        self._earlier_attempt("A", digest=False)
        self.create_fails["A"] = _CREATE_FAILED       # and `gh pr list` finds nothing
        self._flow("A")
        self._held_no_pr("A")
        self.assertEqual(self._rec("A")["pr_url"], "")
        self.assertIn(_CREATE_FAILED, self.err)
        self.assertIn("no draft PR was opened", self.err)
        self.assertTrue(self._lists())
        self.assertEqual(self._cli("publish", "A"), 1, self.err)

    def test_gh_missing_still_records_the_pushed_branch(self):
        self._earlier_attempt("A", digest=False)
        self.create_raises.add("A")
        self.list_raises = True
        self._flow("A")
        self._held_no_pr("A")
        rec = self._rec("A")
        self.assertEqual(rec["pr_url"], "")
        self.assertEqual(rec["branch"], "fix/A")
        self.assertIn("no draft PR was opened", self.err)
        self.assertEqual(self._cli("publish", "A"), 1, self.err)


class WaveModeStackKeepsARefusedPrCreate(_NoneRun):
    """(f) is "none"-only: under "stack" a refused `gh pr create` records "" and returns 1,
    whatever PR the branch has open, and no look-up runs (guard)."""

    MODE = "stack"

    def test_a_refused_pr_create_records_no_pr_and_fails(self):
        self._earlier_attempt("A", digest=False)
        self.create_fails["A"] = _already_exists("fix/A", "main", "https://example.test/pr/A")
        self.open_prs["fix/A"] = ("https://example.test/pr/A", "main")
        self.assertEqual(self._flow("A"), 0, self.err)    # stack: no "no-pr" hold
        self.assertEqual(self._rec("A")["pr_url"], "")
        self.assertIn("no draft PR was opened", self.err)
        self.assertFalse(self._lists())
        self.assertNotIn("no PR holds", self.err)


class OntoBranchDigestInStackMode(_NoneRun):
    """The digest on an `Onto branch` record (#843) in a mode other than "none": neither
    publish's `Onto branch` writer nor `merged.merged_into` reads the mode. A dependent with
    no target of its own takes a merged `Onto branch` commit as its prerequisite's work only
    while the bundle still holds the patch that commit carries; a rebuild makes it an older
    attempt, as it already does for a new PR's record (#865)."""

    MODE = "stack"

    def test_a_merged_onto_branch_commit_counts_only_for_the_patch_it_carries(self):
        p = self._onto_branch("P")
        self._drive_wave(self.cfg, [p])                    # built and accepted
        self.assertEqual(self._cli("publish", "P"), 0, self.err)
        rec = self._rec("P")
        self.assertEqual(rec["mode"], "stacked")
        self.assertEqual(rec["patch_digest"], _sha(p))
        self.merged_prs["https://example.test/pr/x"] = self.fx._tip("feature/x")
        err = io.StringIO()
        with mock.patch.object(subprocess, "run", self._gh), redirect_stderr(err):
            self.assertTrue(merged.merged_into(self.cfg, "P", "", ""), err.getvalue())
            (p / "patch.diff").write_text(sb._new_file_patch("P.txt", "P, rebuilt"),
                                          encoding="utf-8")
            self.assertFalse(merged.merged_into(self.cfg, "P", "", ""))
        line = [x for x in err.getvalue().splitlines() if x.startswith("merged: P's PR")]
        self.assertEqual(len(line), 1, err.getvalue())
        self.assertIn("an older attempt", line[0])


class WaveModeNoneMarker(_NoneRun):
    """(d) A leftover `stack-base` marker is ignored under "none" by every reader that takes
    the config; the `Stacks on` fallback is not."""

    def setUp(self) -> None:
        super().setUp()
        env = mock.patch.dict(os.environ)       # the outer gate may export these (#474)
        env.start()
        self.addCleanup(env.stop)
        for var in ("PDCA_BASE", "PDCA_VERIFY_BASE", "PDCA_BRIEF_BASE"):
            os.environ.pop(var, None)
        self.line_tip = self.fx._push_from_human({"line.txt": "line\n"}, to=OLD_LINE)

    def _accepted_with_marker(self, iid: str, *, extra: str = "") -> Path:
        d = self._plan(iid, {f"{iid}.txt": iid}, extra=extra)
        self._drive_wave(self.cfg, [d])
        publish.write_stack_base(d, OLD_LINE, self.line_tip)
        return d

    def test_publish_cuts_from_and_targets_the_base(self):
        d = self._accepted_with_marker("A")
        self.assertEqual(self._cli("publish", "A"), 0, self.err)
        (cmd,) = self._creates()
        self.assertEqual(cmd[cmd.index("--base") + 1], "main")
        main = self.fx._tip("main")
        self.assertEqual(self._parent("fix/A"), main)
        self.assertFalse(self.fx._ancestor(self.line_tip, self.fx._tip("fix/A")))
        rec = self._rec("A")
        self.assertEqual((rec["mode"], rec["base"], rec["cut_from"]), ("new-pr", "main", main))
        self.assertEqual(rec["patch_digest"], _sha(d))

    def test_the_worktree_verify_and_drift_bases_are_the_target_base(self):
        d = self._accepted_with_marker("A")
        self.assertEqual(worktree._target(d, self.cfg)[1], "origin/main")
        self.assertEqual(drift._resolve_base(self.cfg, d, "main"),
                         ("origin", "main", "origin/main"))
        with redirect_stderr(io.StringIO()):
            gates._run_one(_ECHO_BASES, cfg=self.cfg, cwd=self.cfg.root, bundle=d)
        self.assertEqual((d / "bases.txt").read_text(encoding="utf-8").splitlines(),
                         ["UNSET", "UNSET", "origin/main"])
        # Only the marker is ignored: the file is still there, as written.
        self.assertEqual(publish.read_stack_base(d), OLD_LINE)

    def test_a_stacks_on_bundle_keeps_its_parent_branch(self):
        p = self._finished("P")
        (p / "publish.json").write_text(json.dumps({"mode": "new-pr", "branch": "fix/P",
                                                    "pr_url": "u", "base": "main"}),
                                        encoding="utf-8")
        s = self._accepted_with_marker("S", extra="- **Stacks on:** P\n")
        self.assertEqual(worktree._target(s, self.cfg)[1], "origin/fix/P")
        self.assertEqual(drift._resolve_base(self.cfg, s, "main"),
                         ("origin", "fix/P", "origin/fix/P"))


class WaveModeNoneWaves(_NoneRun):
    """(c3) and (g): `pdca waves` under "none"."""

    def test_the_summary_says_none_mode_and_no_carry(self):
        self._plan("A", {"a.txt": "a"})
        self._plan("C", {"c.txt": "c"}, extra="- **Conflicts with:** A\n")
        self.assertEqual(self._cli("waves", "A", "C"), 0, self.err)
        self.assertIn("none mode", self.out)
        self.assertNotIn("each wave builds on the prior's accepted work", self.out)
        self.assertIn("wave 0: A", self.out)
        self.assertIn("wave 1: C", self.out)

    def test_a_declared_dependency_is_unschedulable(self):
        self._plan("A", {"a.txt": "a"})
        self._plan("B", {"b.txt": "b"}, extra="- **Depends on:** A\n")
        self.assertEqual(self._cli("waves", "A", "B"), 1, self.err)
        line = [x for x in self.err.splitlines() if x.startswith("unschedulable:")]
        self.assertEqual(len(line), 1, self.err)
        self.assertIn("issue_B declares `Depends on: A`", line[0])
        self.assertIn('"stack"', line[0])
        self.assertIn('"merge"', line[0])


class WaveModeNoneConfig(unittest.TestCase):
    """(b) The real loader accepts "none" silently; an unknown value is still refused."""

    def _load(self, value: str) -> tuple[config.Config, str]:
        err = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pdca.toml").write_text(
                f'[paths]\nbundle_root = "results"\n\n[driver]\nwave_mode = {value}\n',
                encoding="utf-8")
            with redirect_stderr(err):
                cfg = config.Config.load(root)
        return cfg, err.getvalue()

    def test_none_is_accepted(self):
        cfg, err = self._load('"none"')
        self.assertEqual(cfg.wave_mode, "none")
        self.assertEqual(err, "")

    def test_an_unknown_value_still_raises_naming_all_three(self):
        with self.assertRaises(ValueError) as cm:
            self._load('"bogus"')
        message = str(cm.exception)
        self.assertIn("'bogus'", message)
        self.assertIn("stack | merge | none", message)


if __name__ == "__main__":
    unittest.main()

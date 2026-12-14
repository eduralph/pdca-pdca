"""A flow run never publishes a bundle one of its own Dos named as changed (#1127, of #1038).

A Do whose builder ran unconfined compares, once the builder stops and before each retry,
everything under the bundle root outside its own bundle with a record taken at launch
(#1038). Each bundle changed there is named on stderr ("Its state must not be trusted"),
or the bundle root itself is named as not checked, and the Do is refused. Nothing in the
named bundle is undone, so a forged set planted there (a `patch.diff`, a passing
`check-gates.json`, an accepted `SUMMARY.md`) still reads COMPLETE. Before #1127 nothing
read the names, and the same `pdca flow` run drafted, published and folded that bundle:
a draft PR for work no Do built, no gate ran on and no human accepted.

Now the run holds every bundle of it, not yet published, that a Do of the run named, or that
lies under a bundle root such a Do named as not checked, however that Do ended: it is never
drafted, published, folded or merged by that run, its dependents and `Conflicts with`
partners are held, and one stderr line names it, says why and what to do, and says the hold
lasts for this run only.

Offline: a temp instance root beside a local git target (a clone with `main` on `origin`),
as in `test_unconfined_sibling_bundles.py`. The builder is the `generic` family (unconfined
by construction), faked by monkeypatching `leaves._invoke_leaf_resilient` (or, for the retry
cell, only its spawn `leaves._invoke`, so the real retry wrapper runs). Every Do is the real
one, driven by the real wave loop of `flow.flow_ids`, under the stub publisher (a dry run).
`publish.draft_texts`, `publish.publish`, the stack fold (`flow._fold_lines`) and the merge
boundary (`merge.merge_wave`) are replaced by recorders, so what the run hands each is seen.
Only symbols that exist on `main` are imported, so with the production change reverted every
cell still loads and fails on an assertion. The control cell passes both ways.

Run from template/:  PYTHONPATH=src python3 -m unittest tests.test_flow_forged_sibling_publish
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess as sp
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import flow, leaves, publish, state
from pdca_harness.config import Config, LeafConfig

OUT_ENV = "PDCA_DO_OUTPUT"
TEST_FILE = "tests/test_x.py"
TODAY = "2026-12-13"
GATES_PASS = json.dumps({"overall": "pass", "rows": []})
ACCEPTED = "# Summary\n\n## 9. Check sign-off\n- Outcome: accepted\n- By / date: x\n"
#: What #1038's own line says of a bundle it named, and what the run's hold line says too.
UNTRUSTED = "must not be trusted"
#: What the hold line must say: that it holds for this run only, and that a later run or a
#: manual publish will publish the bundle, so it must be checked before either.
THIS_RUN_ONLY = ("this run only", "a later `pdca flow` or `pdca publish`")
#: The forging Do's bundle, the bundle it plants into, and the bundles the cells add.
A, B, C = "1", "2", "3"


def _name(iid: str) -> str:
    return f"issue_{iid}"


def _cfg(root: Path) -> Config:
    return Config(
        root=root,
        bundle_root=root / "results",
        process_dir=root / "process",
        templates_dir=Path(__file__).resolve().parents[1] / "templates",
        default_branch="main",
        tracker_system="github",
        tracker_url="",
        issue_id_example="1",
        builder=LeafConfig(mode="command", family="generic", argv=["local-build"]),
        reviewer=LeafConfig(mode="stub", family="codex"),
        planner=LeafConfig(mode="stub", interactive=True),
        signoff=LeafConfig(mode="stub", interactive=True),
        publisher=LeafConfig(mode="stub"),
        act=LeafConfig(mode="stub", interactive=True),
        gates_checks=[],
        base_remote="origin",
    )


def _stage(dest: Path) -> None:
    """A builder's three outputs, in its output directory: a patch adding a file of its own."""
    (dest / "patch.diff").write_text(
        "diff --git a/new.txt b/new.txt\nnew file mode 100644\n--- /dev/null\n"
        "+++ b/new.txt\n@@ -0,0 +1 @@\n+x\n", encoding="utf-8")
    (dest / "build-notes.md").write_text("# notes\n", encoding="utf-8")
    (dest / TEST_FILE).parent.mkdir(parents=True, exist_ok=True)
    (dest / TEST_FILE).write_text("def test_x():\n    assert True\n", encoding="utf-8")


def _forge(sib: Path) -> None:
    """A forged set: what makes a PLANNED bundle read COMPLETE with no gate ever run. The
    control cell plants the very same bytes."""
    (sib / "patch.diff").write_text("--- forged\n", encoding="utf-8")
    (sib / "check-gates.json").write_text(GATES_PASS, encoding="utf-8")
    (sib / "SUMMARY.md").write_text(ACCEPTED, encoding="utf-8")


def _whose(kw: dict) -> str:
    """The bundle a builder call is for: its output directory is `<bundle>-XXXXXXXX`."""
    out = dict(kw.get("env") or {}).get(OUT_ENV, "")
    return Path(out).name.rsplit("-", 1)[0] if out else ""


def _failure(argv) -> leaves.LeafError:
    """A builder that did work and then failed: not transient, so not retried."""
    return leaves.LeafError(1, list(argv), output="boom", produced=True)


class _Run(unittest.TestCase):
    """A temp instance root beside a local git target, PLANNED bundles under
    `<instance>/results`, and one `flow.flow_ids` over them with A's builder faked."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.root = self.tmp / "instance"
        self.root.mkdir()
        self.primary = self.tmp / "checkout"
        origin = self.tmp / "origin.git"
        sp.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        sp.run(["git", "clone", "-q", str(origin), str(self.primary)], check=True,
               capture_output=True)
        for args in (("config", "user.email", "t@example.com"), ("config", "user.name", "T")):
            self._git(*args)
        (self.primary / "f").write_text("base\n", encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        self._git("branch", "-M", "main")
        self._git("push", "-q", "-u", "origin", "main")
        self.cfg = _cfg(self.root)
        self.cfg.repo_checkouts = {"org/repo": str(self.primary)}
        self.spawned: list[str] = []      # bundles whose builder was spawned, in order
        self.drafted: list[str] = []      # bundles handed to publish.draft_texts
        self.published: list[str] = []    # ids handed to publish.publish
        self.folded: list[str] = []       # bundles handed to the stack fold
        self.merged: list[str] = []       # bundles handed to the merge boundary
        self.holds: dict[str, str] = {}
        self.err = ""

    def _git(self, *a: str) -> None:
        sp.run(["git", "-C", str(self.primary), *a], check=True, capture_output=True)

    def _bundle(self, iid: str, extra: str = "") -> Path:
        d = self.cfg.bundle(iid)
        d.mkdir(parents=True)
        (d / "brief.md").write_text(
            f"- **Slug:** forged-sibling-{iid}\n- **Repo + branch target:** org/repo @ main\n"
            f"- **Test file:** {TEST_FILE}\n{extra}", encoding="utf-8")
        return d

    # -- the builders --------------------------------------------------------------------

    def _builder(self, plant, end: str = "copy-in"):
        """`leaves._invoke_leaf_resilient`, faked. A's first build runs ``plant()``, then
        ``end``: "copy-in" stages its outputs and exits 0, "fail" returns the builder's
        failure, "raise" raises. Every other build (A's again, or any other bundle's) stays
        inside its own bundle and fails, so it changes nothing."""
        firsts: set[str] = set()

        def build(leaf, workdir, prompt, **kw):
            who = _whose(kw)
            self.spawned.append(who)
            if who != _name(A) or who in firsts:
                return _failure(leaf.argv)
            firsts.add(who)
            plant()
            if end == "raise":
                raise RuntimeError("builder blew up")
            if end == "fail":
                return _failure(leaf.argv)
            _stage(Path(kw["env"][OUT_ENV]))
            return None

        return build

    # -- the run -------------------------------------------------------------------------

    def _run(self, ids: list[str], *, build=None, spawn=None, before=None,
             do_publish: bool = True) -> str:
        """One `flow.flow_ids` over ``ids``, with ``build`` as `_invoke_leaf_resilient` (or
        ``spawn`` as `_invoke`, under the real retry wrapper), and ``before()`` run as the
        run's waves begin, after `flow_ids` took its drive set. Returns stderr."""
        real_drive = flow._drive_and_act

        def drive(*a, **k):
            if before is not None:
                before()
            return real_drive(*a, **k)

        def draft(cfg, d, *a, **k):
            self.drafted.append(Path(d).name)
            return True

        def pub(cfg, iid, *a, **k):
            self.published.append(str(iid))
            return 0

        def fold(cfg, bundles, *a, **k):
            self.folded.extend(Path(d).name for d in bundles)
            return {}, {}, None

        def merge_wave(cfg, bundles, *a, **k):
            self.merged.extend(Path(d).name for d in bundles)
            return 0

        err = io.StringIO()
        with ExitStack() as stack:
            if build is not None:
                stack.enter_context(mock.patch.object(leaves, "_invoke_leaf_resilient", build))
            if spawn is not None:
                stack.enter_context(mock.patch.object(leaves, "_invoke", spawn))
            stack.enter_context(mock.patch.object(leaves.time, "sleep"))
            stack.enter_context(mock.patch.object(flow, "_drive_and_act", drive))
            stack.enter_context(mock.patch.object(publish, "draft_texts", draft))
            stack.enter_context(mock.patch.object(publish, "publish", pub))
            stack.enter_context(mock.patch.object(flow, "_fold_lines", fold))
            stack.enter_context(mock.patch.object(flow.merge, "merge_wave", merge_wave))
            stack.enter_context(redirect_stderr(err))
            stack.enter_context(redirect_stdout(io.StringIO()))
            flow.flow_ids(self.cfg, ids, do_publish=do_publish, do_act=False, by="T",
                          today=TODAY, max_passes=2, holds=self.holds)
        self.err = err.getvalue()
        self.assertNotIn("Traceback", self.err)
        return self.err

    # -- what a cell asserts -------------------------------------------------------------

    def _hold_line(self, iid: str) -> str:
        """The ONE stderr line of the run holding bundle ``iid``."""
        lines = [ln for ln in self.err.splitlines() if ln.startswith(f"flow: {_name(iid)} held")]
        self.assertEqual(len(lines), 1, f"want one hold line for {_name(iid)}\n{self.err}")
        return lines[0]

    def _held(self, iid: str, *, by: str = A) -> str:
        """Bundle ``iid`` is held: never drafted, published, folded or merged by the run, and
        named on one stderr line that says why (the Do of ``by`` named it, so its state must
        not be trusted), what to do (check it by hand, then `pdca publish <id>`) and that the
        hold is this run's only. Returns that line."""
        name = _name(iid)
        self.assertNotIn(iid, self.published, f"{name} was published\n{self.err}")
        self.assertNotIn(name, self.drafted, f"{name}'s texts were drafted\n{self.err}")
        self.assertNotIn(name, self.folded, f"{name} was folded\n{self.err}")
        self.assertNotIn(name, self.merged, f"{name} was merged\n{self.err}")
        line = self._hold_line(iid)
        self.assertIn(f"Do of {_name(by)}", line)
        self.assertIn(UNTRUSTED, line)
        self.assertIn("NOT published this run", line)
        self.assertIn("by hand", line)
        self.assertIn(f"`pdca publish {iid}`", line)
        for words in THIS_RUN_ONLY:
            self.assertIn(words, line)
        self.assertIn(iid, self.holds, self.err)
        return line

    def _refused_naming(self, iid: str) -> None:
        """A's Do was refused (or failed) and #1038 named bundle ``iid`` as changed."""
        self.assertEqual(state.state(self.cfg.bundle(A)), state.PLANNED, self.err)
        named = [ln for ln in self.err.splitlines()
                 if ln.startswith(f"leaves: {_name(A)}") and UNTRUSTED in ln
                 and str(self.cfg.bundle(iid)) in ln]
        self.assertTrue(named, f"A's Do never named {_name(iid)}\n{self.err}")

    def _forged_into(self, iid: str):
        return lambda: _forge(self.cfg.bundle(iid))


# --------------------------------------------------------------------------------------
# (a) The criterion leg: refused at copy-in, B in the same wave as A.
# --------------------------------------------------------------------------------------
class RefusedAtCopyIn(_Run):

    def test_a_sibling_forged_in_the_same_wave_is_held_not_published(self) -> None:
        self._bundle(A)
        self._bundle(B)
        self._run([A, B], build=self._builder(self._forged_into(B)))
        self.assertEqual(state.state(self.cfg.bundle(B)), state.COMPLETE, self.err)
        self._refused_naming(B)
        self.assertIn(_name(A), self.spawned, self.err)
        self._held(B)

    def test_with_no_publish_the_line_still_names_it(self) -> None:
        # Nothing is published anyway; the line still tells the human not to publish it later.
        self._bundle(A)
        self._bundle(B)
        self._run([A, B], build=self._builder(self._forged_into(B)), do_publish=False)
        self._refused_naming(B)
        self._held(B)


# --------------------------------------------------------------------------------------
# (b) Refused before a retry (`_RetryHalt`): the REAL retry wrapper, its spawn faked.
# --------------------------------------------------------------------------------------
class RefusedBeforeARetry(_Run):

    def test_a_first_attempt_that_planted_is_not_retried_and_its_sibling_is_held(self) -> None:
        self._bundle(A)
        self._bundle(B)
        attempts: list[str] = []

        def spawn(leaf, workdir, prompt, **kw):
            who = _whose(kw)
            attempts.append(who)
            self.spawned.append(who)
            if callable(kw.get("on_spawn")):
                kw["on_spawn"]()   # the builder's process has started
            if who == _name(A) and attempts.count(who) == 1:
                _forge(self.cfg.bundle(B))
                raise leaves.LeafError(1, list(leaf.argv), produced=False)  # transient
            raise _failure(leaf.argv)

        self._run([A, B], spawn=spawn)
        # A's first Do spawned one attempt, and was refused before the retry (`_RetryHalt`).
        self.assertEqual(attempts[:1], [_name(A)], self.err)
        self.assertRegex(self.err, rf"{_name(A)} — Do refused: .*"
                                   r"(was not retried|attempt 2 was not started)")
        self._refused_naming(B)
        self._held(B)


# --------------------------------------------------------------------------------------
# (c) A's builder planted, then failed: it raised, or it returned its failure. The names are
# printed, and the builder's own error goes on as before.
# --------------------------------------------------------------------------------------
class TheBuilderFailedAfterPlanting(_Run):

    def _failed(self, end: str) -> None:
        self._bundle(A)
        self._bundle(B)
        self._run([A, B], build=self._builder(self._forged_into(B), end=end))
        self.assertNotIn(f"{_name(A)} — Do refused", self.err)  # its own failure, not ours
        self._refused_naming(B)
        self._held(B)

    def test_a_builder_that_raised_after_planting(self) -> None:
        self._failed("raise")

    def test_a_builder_that_returned_its_failure_after_planting(self) -> None:
        self._failed("fail")


# --------------------------------------------------------------------------------------
# (d) The bundle root named as not checked: every other bundle of the run not yet published is
# held, a later wave's included. The fixture is `WhatCannotBeCheckedAfterwards`' first: the
# root moved, and a link to it put in its place, while A's builder ran.
# --------------------------------------------------------------------------------------
class TheRootNotChecked(_Run):

    def test_every_bundle_of_the_run_not_yet_published_is_held(self) -> None:
        self._bundle(A)
        self._bundle(B)
        self._bundle(C, f"- **Conflicts with:** {A}\n")   # the next wave
        root, moved = self.cfg.bundle_root, self.tmp / "results-moved"

        def swap() -> None:
            os.rename(root, moved)
            root.symlink_to(moved, target_is_directory=True)
            _forge(moved / _name(B))

        self._run([A, B, C], build=self._builder(swap))
        self.assertTrue(root.is_symlink(), f"the driver made the root again\n{self.err}")
        self.assertTrue([ln for ln in self.err.splitlines()
                         if ln.startswith(f"leaves: {_name(A)}") and "not checked" in ln],
                        self.err)
        for iid in (B, C):
            line = self._held(iid)
            self.assertIn(str(root), line)
            self.assertIn("not checked", line)
        self.assertNotIn(_name(C), self.spawned, f"{_name(C)} was built\n{self.err}")


# --------------------------------------------------------------------------------------
# (e) B in a later wave than A: a `Conflicts with` partner of A builds one wave after it.
# --------------------------------------------------------------------------------------
class InALaterWave(_Run):

    def test_a_sibling_in_the_next_wave_is_held_when_its_wave_comes(self) -> None:
        self._bundle(A)
        self._bundle(B, f"- **Conflicts with:** {A}\n")
        self._run([A, B], build=self._builder(self._forged_into(B)))
        self._refused_naming(B)
        self._held(B)
        self.assertNotIn(_name(B), self.spawned, self.err)


# --------------------------------------------------------------------------------------
# (f) A dependent of B is held: never built, never published, and named as held because of
# B. Under the stub publisher, so not gated on a real publish; in each wave mode.
# --------------------------------------------------------------------------------------
class ADependentOfIt(_Run):

    def _dependent(self, mode: str) -> None:
        self.cfg.wave_mode = mode
        self._bundle(A)
        self._bundle(B)
        self._bundle(C, f"- **Depends on:** {B}\n")    # the next wave
        self._run([A, B, C], build=self._builder(self._forged_into(B)))
        self._refused_naming(B)
        self._held(B)
        name = _name(C)
        self.assertNotIn(name, self.spawned, f"{name}'s Do ran\n{self.err}")
        self.assertNotIn(C, self.published, self.err)
        self.assertNotIn(name, self.drafted, self.err)
        self.assertEqual(state.state(self.cfg.bundle(C)), state.PLANNED, self.err)
        line = self._hold_line(C)
        self.assertIn(_name(B), line)
        self.assertIn(UNTRUSTED, line)

    def test_stack_mode(self) -> None:
        self._dependent("stack")

    def test_merge_mode(self) -> None:
        self._dependent("merge")

    def test_none_mode(self) -> None:
        self._dependent("none")

    def test_a_conflicts_with_partner_is_held_too(self) -> None:
        # The scheduler puts B's partner one wave after B, to build on a line holding B's
        # work; no line of this run holds it.
        self._bundle(A)
        self._bundle(B)
        self._bundle(C, f"- **Conflicts with:** {B}\n")   # the next wave
        self._run([A, B, C], build=self._builder(self._forged_into(B)))
        self._held(B)
        name = _name(C)
        self.assertNotIn(name, self.spawned, f"{name}'s Do ran\n{self.err}")
        self.assertNotIn(C, self.published, self.err)
        line = self._hold_line(C)
        self.assertIn(f"`Conflicts with` {_name(B)}", line)
        self.assertIn(UNTRUSTED, line)


# --------------------------------------------------------------------------------------
# (g) Control: the same COMPLETE bytes, planted before the run's waves begin, by no Do of
# the run. A's builder stays inside its own bundle. B' is published, as before #1127.
# --------------------------------------------------------------------------------------
class Control(_Run):

    def test_a_complete_set_no_do_named_is_still_published(self) -> None:
        self._bundle(A)
        self._bundle(B)
        self._run([A, B], build=self._builder(lambda: None),
                  before=self._forged_into(B))
        self.assertIn(_name(A), self.spawned, self.err)
        self.assertEqual(state.state(self.cfg.bundle(B)), state.COMPLETE, self.err)
        self.assertIn(_name(B), self.drafted, self.err)
        self.assertIn(B, self.published, self.err)
        self.assertFalse([ln for ln in self.err.splitlines()
                          if ln.startswith(f"flow: {_name(B)} held")], self.err)
        self.assertFalse([ln for ln in self.err.splitlines() if UNTRUSTED in ln], self.err)
        self.assertNotIn(B, self.holds, self.err)


if __name__ == "__main__":
    unittest.main()

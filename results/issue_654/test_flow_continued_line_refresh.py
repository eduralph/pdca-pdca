"""A re-issued stack run brings the line it continues up to date with the base (#654).

A re-issued run's carry (#646) continues the line an earlier run left on origin. That line
keeps the base it was cut from, so its dependents build on an old base, and one whose
prerequisite merged into the base after the line was cut is held (#655). Here the carry first
merges the current ``<base_remote>/<base>`` into the line: one signed-off merge commit on top,
in the fold's one push and under the carry's re-gate, with nothing deleted and nothing forced.

A base that conflicts with the line, that would lose a bundle's work (#623), that costs a
bundle its place on the line, or that origin will not take, is dropped with one warning, unless
a carried branch brought the base in anyway, and the carry goes on with the line as found: no
dependent is held for that alone.

A line that took the base in once does so again on the next re-run. What it has only from the
base is not work a bundle put on it, so when the base reverts its own change the line takes
that revert in too, by the next merge of the base or with a branch cut from the base. A
bundle's own commits stay protected however they reached the line, and work no known bundle
brought stays protected when it came in through a branch, a fast-forward of that branch into
the base included. A squash merge puts a new commit on the base, so its revert is the base's.

These cases drive ``flow._drive_and_act`` against real git: the ``StackFoldGit`` fixture of
tests/test_integrate_stack_bases.py (a bare ``origin``, a primary checkout and a scratch clone
that plays the maintainer), loaded by path and used as a helper object, as
tests/test_flow_merged_prereq_on_line.py does. The build and sign-off leaves are stubbed,
``flow._publish_bundle`` is the fixture's ``_publish``, and ``gh`` is answered by a stub in
front of ``subprocess.run``. The publisher is NOT a stub (a stub turns every fold into a
dry-run), except in the one case that checks what a dry-run prints.

Only modules are imported (never a symbol the change adds), so with the production change
reverted these cases still load and run — and fail on their assertions.
    cd template && PYTHONPATH=src python3 -m unittest tests.test_flow_continued_line_refresh
"""

from __future__ import annotations

import dataclasses
import importlib.util
import io
import json
import subprocess
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import flow, gates, integrate, publish, state

_SPEC = importlib.util.spec_from_file_location(
    "stack_bases_fixture", Path(__file__).with_name("test_integrate_stack_bases.py"))
sb = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(sb)

TODAY = "2026-10-14"
ON_LINE = "- **Depends on:** W\n- **Stacks on:** W\n"   # a seam: built on the run's line (#727)
NEEDS_P = "- **Depends on (merged):** P\n"
BATCH = ["W", "D"]


class ContinuedLineRefresh(unittest.TestCase):

    def setUp(self) -> None:
        self.fx = sb.StackFoldGit()          # the fixture's real-git setUp/tearDown and helpers
        self.fx.setUp()
        self.addCleanup(self.fx.tearDown)
        self.cfg = self.fx.cfg
        self.cfg.publisher = dataclasses.replace(self.cfg.publisher, mode="command")
        self.gh: dict[str, str] = {}          # PR state by id
        self.merge_oid: dict[str, str] = {}   # id → the commit its PR merge put on main
        self.seen: dict[str, tuple[str, str]] = {}   # bundle → (stack base, recorded tip)
        self.pr_head: dict[str, str] = {}     # id → the PR head, once its branch is gone
        self._real_run = subprocess.run

    # -- fixture ---------------------------------------------------------------------------

    def _finished(self, iid: str, files: dict[str, str]) -> Path:
        """``iid`` finished in an earlier run: accepted, published, its PR OPEN."""
        d = self.cfg.bundle(iid)
        sb._brief(d)
        sb._accept(d)
        self.fx._publish(iid, files)
        self.assertEqual(state.state(d), state.COMPLETE)
        self.gh[iid] = "OPEN"
        return d

    def _planned(self, iid: str, extra: str = "") -> Path:
        d = self.cfg.bundle(iid)
        sb._brief(d, extra=extra)
        return d

    def _earlier_run(self, finished: list[Path], batch: list[str]) -> str:
        """An earlier run of ``batch`` left its line on origin, carrying ``finished``."""
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            integrate.fold(self.cfg, finished, folded_this_run={}, batch=batch)
        self.line = integrate.integration_branch(self.cfg, "main", batch)
        return self.fx._tip(self.line)

    def _merge(self, iid: str) -> None:
        """The maintainer merges ``iid``'s PR into main with a merge commit."""
        self.fx._merge_pr(iid)
        self.gh[iid], self.merge_oid[iid] = "MERGED", self.fx._tip("main")

    def _base_moves(self, files: dict[str, str]) -> str:
        """Someone else's change lands on main after the line was cut."""
        self.fx._push_from_human(files, to="main")
        return self.fx._tip("main")

    # -- stubs -----------------------------------------------------------------------------

    def _gh_stub(self, args, *a, **kw):
        """``gh pr view <url> --json <fields>`` answered from ``self.gh`` / ``merge_oid``:
        the PR head is the branch's tip on origin. Everything else runs for real."""
        if not (isinstance(args, list) and args[:1] == ["gh"]):
            return self._real_run(args, *a, **kw)
        iid = str(args[3]).rsplit("/", 1)[-1]
        head = self.pr_head.get(iid) or (self.fx._tip(f"fix/{iid}")
                                         if self.fx._has(f"fix/{iid}") else "")
        oid = self.merge_oid.get(iid)
        out = json.dumps({"state": self.gh.get(iid, "OPEN"), "headRefOid": head,
                          "mergeCommit": {"oid": oid} if oid else None})
        return subprocess.CompletedProcess(args, 0, out, "")

    def _drive_wave(self, cfg, wave: list[Path], **_kw) -> int:
        """Build and accept each bundle, recording what it was built on."""
        for d in wave:
            self.seen[d.name] = (publish.read_stack_base(d), publish.read_stack_base_tip(d))
            (d / "patch.diff").write_text(sb._new_file_patch(f"{d.name}.txt", d.name),
                                          encoding="utf-8")
            sb._accept(d)
        return 1

    def _publish_bundle(self, cfg, d: Path, **_kw) -> bool:
        """What publish does: cut the PR branch from the recorded line tip (else the base),
        push it, record it."""
        tip, line = publish.read_stack_base_tip(d), publish.read_stack_base(d)
        self.fx._publish(d.name.removeprefix("issue_"), {f"{d.name}.txt": d.name + "\n"},
                         cut_from=tip or (f"origin/{line}" if line else "origin/main"))
        return True

    def _run(self, drive: list[Path], batch: list[str], *, regate=None, carry_view=None,
             after_first_fold=None) -> None:
        """One re-issued run: drive ``drive`` with the run asked for ``batch``. Every `git
        push` it makes through the fold is recorded in ``self.pushes``. ``after_first_fold``
        runs once, after the run's first fold."""
        self.line = integrate.integration_branch(self.cfg, "main", batch)
        self.seen = {}
        self.pushes: list[list[str]] = []
        real_git = integrate._git
        real_fold = integrate.fold
        after = [after_first_fold] if after_first_fold else []

        def spy(repo: Path, *args: str) -> int:
            if args[:1] == ("push",):
                self.pushes.append(list(args))
            return real_git(repo, *args)

        def fold(*a, **kw):
            out = real_fold(*a, **kw)
            if after:
                after.pop()()
            return out

        err, out = io.StringIO(), io.StringIO()
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(subprocess, "run", self._gh_stub))
            stack.enter_context(mock.patch.object(flow, "_drive_wave", self._drive_wave))
            stack.enter_context(mock.patch.object(flow, "_publish_bundle",
                                                  self._publish_bundle))
            stack.enter_context(mock.patch.object(publish, "draft_texts",
                                                  lambda *a, **k: True))
            stack.enter_context(mock.patch.object(integrate, "_git", spy))
            stack.enter_context(mock.patch.object(integrate, "fold", fold))
            if regate is not None:
                stack.enter_context(mock.patch.object(gates, "run_integration", regate))
            if carry_view is not None:
                stack.enter_context(mock.patch.object(integrate, "carry_view", carry_view))
            stack.enter_context(redirect_stdout(out))
            stack.enter_context(redirect_stderr(err))
            self.results = flow._drive_and_act(self.cfg, drive, do_publish=True,
                                               do_act=False, by="T", today=TODAY,
                                               batch=batch)
        self.err, self.out = err.getvalue(), out.getvalue()
        self.assertNotIn("Traceback", self.err)

    # -- assertions ------------------------------------------------------------------------

    def _built_on_line(self, name: str = "issue_D") -> str:
        """``name`` was built on the run's line; returns the tip it was built on."""
        self.assertIn(name, self.seen, self.err)
        base, tip = self.seen[name]
        self.assertEqual(base, self.line, self.err)
        self.assertTrue(tip, self.err)
        self.assertEqual(self.results[name.removeprefix("issue_")], state.COMPLETE, self.err)
        return tip

    def _warnings(self) -> list[str]:
        return [x for x in self.err.splitlines() if "dropped the merge of origin/main" in x]

    def _hold_655(self, name: str = "issue_D") -> list[str]:
        return [x for x in self.err.splitlines() if f"{name} held" in x and "merged into" in x]

    def _has_file(self, rev: str, path: str) -> bool:
        return sb._run(self.fx.origin, "cat-file", "-e", f"{rev}:{path}").returncode == 0

    def _fast_forward_main(self, iid: str) -> str:
        """``iid``'s PR reaches main by a fast-forward: its head is then on main's first-parent
        chain, and a line's merge of its branch looks like a merge of main. Returns the head."""
        head = self.fx._tip(f"fix/{iid}")
        sb._git(self.fx.origin, "update-ref", "refs/heads/main", head)
        self.gh[iid], self.merge_oid[iid], self.pr_head[iid] = "MERGED", head, head
        return head

    def _refuse_pushes_to_the_line(self, line: str, *, holding: str = "") -> None:
        """Origin refuses a push to ``line``: only one whose tip has commit ``holding``, when
        given, as a host does for a token that may not push what that commit changed."""
        test = f'git merge-base --is-ancestor {holding} "$new"' if holding else "true"
        hook = self.fx.origin / "hooks" / "pre-receive"
        hook.write_text('#!/bin/sh\nwhile read -r old new ref; do\n'
                        f'  if [ "$ref" = "refs/heads/{line}" ] && {test}; then\n'
                        '    echo "refused" >&2; exit 1\n  fi\ndone\n', encoding="utf-8")
        hook.chmod(0o755)

    # -- (i): the main case ------------------------------------------------------------------

    def _p_merges_after_the_line_was_cut(self) -> tuple[Path, str]:
        """W is finished and on the line an earlier run left; P's PR then merged into main;
        D needs both. Returns D and the line's tip."""
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._finished("P", {"p.txt": "p\n"})
        old = self._earlier_run([w], BATCH)
        self._merge("P")
        self.assertFalse(self.fx._ancestor(self.merge_oid["P"], old))
        return self._planned("D", ON_LINE + NEEDS_P), old

    def test_a_re_run_builds_the_dependent_on_the_line_brought_up_to_date(self):
        d, old = self._p_merges_after_the_line_was_cut()
        self._run([d], BATCH)
        self.assertIn("carried issue_W", self.err)
        self.assertEqual(self._hold_655(), [], self.err)
        self.assertNotIn(f"delete {self.line} on origin, then re-run", self.err)
        tip = self._built_on_line()
        self.assertNotEqual(tip, old)
        self.assertTrue(self.fx._ancestor(self.fx._tip("main"), tip))    # today's base
        self.assertTrue(self.fx._ancestor(old, tip))                     # fold history kept
        self.assertEqual(self.results["D"], state.COMPLETE)

    def test_the_refresh_is_one_signed_off_merge_on_top_pushed_without_force(self):
        d, old = self._p_merges_after_the_line_was_cut()
        main = self.fx._tip("main")
        self._run([d], BATCH)
        tip = self._built_on_line()
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{tip}^1").strip(), old)
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{tip}^2").strip(), main)
        self.assertIn("Signed-off-by:", sb._git(self.fx.origin, "log", "-1", "--format=%B", tip))
        to_line = [p for p in self.pushes if self.line in p]
        self.assertTrue(to_line, self.err)
        self.assertFalse([p for p in to_line if "--force" in p], to_line)

    def test_a_commit_subject_that_is_not_utf_8_does_not_stop_the_refresh(self):
        # The refresh reads the subject of the commit the line left main at, and an old project
        # has such subjects in its history. `git commit` would repair one, so it is built raw.
        # The fold's worktree exists by then: `git worktree add` prints the tip's subject, which
        # the fold's own git helper cannot decode (no part of the refresh).
        self._earlier_run([self._finished("X", {"x.txt": "x\n"})], ["X"])
        origin = self.fx.origin
        tip = self.fx._tip("main")
        tree = sb._git(origin, "rev-parse", f"{tip}^{{tree}}").strip()
        who = "Tester <t@example.com> 1700000000 +0000"
        raw = (f"tree {tree}\nparent {tip}\nauthor {who}\ncommitter {who}\n\n".encode()
               + "caf\xe9 on main\n".encode("latin-1"))
        made = subprocess.run(["git", "-C", str(origin), "hash-object", "-t", "commit", "-w",
                               "--stdin"], input=raw, capture_output=True, check=True)
        sb._git(origin, "update-ref", "refs/heads/main", made.stdout.decode().strip())
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        old = self._earlier_run([w], BATCH)
        main = self._base_moves({"other.txt": "other\n"})
        self._run([self._planned("D", ON_LINE)], BATCH)
        self.assertEqual(self._warnings(), [], self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(main, tip))
        self.assertTrue(self.fx._ancestor(old, tip))

    def test_a_dependent_with_no_hold_also_builds_on_todays_base(self):
        # The original complaint: nothing held, but the dependent built on an old main.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        old = self._earlier_run([w], BATCH)
        main = self._base_moves({"other.txt": "other\n"})
        d = self._planned("D", ON_LINE)
        self._run([d], BATCH)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(main, tip))
        self.assertTrue(self.fx._ancestor(old, tip))

    # -- (ii): a base that will not merge, or would undo work -------------------------------

    def test_a_refresh_that_conflicts_is_dropped_and_the_carry_goes_on(self):
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        old = self._earlier_run([w], BATCH)
        self._base_moves({"issue_W.txt": "main's\n"})
        d = self._planned("D", ON_LINE)
        self._run([d], BATCH)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        for part in (self.line, "origin/main", "issue_W.txt",
                     "update the conflicting PR's branch from origin/main"):
            self.assertIn(part, warned[0])
        self.assertEqual(self._built_on_line(), old)        # built on the line as found
        self.assertFalse(self.fx._ancestor(self.fx._tip("main"), self.seen["issue_D"][1]))
        self.assertIn("carried issue_W", self.err)

    def test_a_failed_refresh_leaves_the_tip_on_origin_where_it_was(self):
        # D is the last wave, and no fold runs after it, so the tip is the carry's own.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        old = self._earlier_run([w], BATCH)
        self._base_moves({"issue_W.txt": "main's\n"})
        self._run([self._planned("D", ON_LINE)], BATCH)
        self.assertEqual(len(self._warnings()), 1, self.err)
        self.assertEqual(self.fx._tip(self.line), old)

    def test_a_failed_refresh_holds_only_the_dependent_655_would_hold(self):
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._finished("P", {"p.txt": "p\n"})
        batch = ["W", "D", "E"]
        old = self._earlier_run([w], batch)
        self._merge("P")
        self._base_moves({"issue_W.txt": "main's\n"})
        d = self._planned("D", ON_LINE + NEEDS_P)
        e = self._planned("E", ON_LINE)
        self._run([d, e], batch)
        self.assertEqual(len(self._warnings()), 1, self.err)
        self.assertEqual(self._built_on_line("issue_E"), old)    # no #655 edge: it builds
        self.assertNotIn("issue_D", self.seen, self.err)
        self.assertEqual(self.results["D"], state.PLANNED)
        held = self._hold_655()
        self.assertEqual(len(held), 1, self.err)
        for part in ("does not have that merge", f"the carry merges main into {self.line}",
                     "If the carry warns that it dropped that merge",
                     "update the conflicting PR's branch from main",
                     f"delete {self.line} on origin, then re-run"):
            self.assertIn(part, held[0])

    def test_a_base_that_would_undo_a_bundles_work_is_not_taken_in(self):
        # #623: main merged W's PR and then reverted it. Git merges that without a conflict,
        # and the line would lose W's file. The line keeps it, and D still builds.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        old = self._earlier_run([w], BATCH)
        self._merge("W")
        h = self.fx.human
        sb._git(h, "revert", "--no-edit", "-m", "1", "HEAD")
        sb._git(h, "push", "-q", "origin", "main")
        d = self._planned("D", ON_LINE)
        self._run([d], BATCH)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        for part in (self.line, "origin/main", "issue_W.txt", "issue_W"):
            self.assertIn(part, warned[0])
        self.assertEqual(self._built_on_line(), old)
        self.assertEqual(self.fx._show(self.fx._tip(self.line), "issue_W.txt"), "issue_W\n")

    def test_a_branch_only_the_refresh_conflicts_with_is_still_carried(self):
        # The base merges onto the line, but not with Q on it. Q merges onto the line as found,
        # so today D builds: the refresh goes, not Q, and no dependent is held for it.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._finished("Q", {"q.txt": "q\n"})
        batch = ["W", "Q", "D", "E"]
        old = self._earlier_run([w], batch)
        self._base_moves({"q.txt": "main's\n"})
        d = self._planned("D", "- **Depends on:** W, Q\n- **Stacks on:** W\n")
        self._run([d], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        for part in (self.line, "origin/main", "issue_Q", "q.txt"):
            self.assertIn(part, warned[0])
        self.assertIn("carried issue_W, issue_Q", self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(old, tip))
        self.assertTrue(self.fx._ancestor(self.fx._tip("fix/Q"), tip))
        self.assertFalse(self.fx._ancestor(self.fx._tip("main"), tip))
        self.assertEqual(self.fx._show(tip, "q.txt"), "q\n")
        # The warning's way out, followed: the line holds Q's old head, so the refresh still
        # conflicts, but Q's updated branch brings main in. So no warning, and nothing deleted.
        self.assertIn("update that branch from origin/main", warned[0])
        h = self.fx.human
        sb._git(h, "fetch", "-q", "origin")
        sb._git(h, "checkout", "-q", "-B", "fix/Q", "origin/fix/Q")
        sb._git(h, "merge", "-q", "--no-edit", "-X", "ours", "origin/main")
        sb._git(h, "push", "-q", "origin", "fix/Q")
        self._run([self._planned("E", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        tip = self._built_on_line("issue_E")
        self.assertTrue(self.fx._ancestor(self.fx._tip("main"), tip))
        self.assertTrue(self.fx._ancestor(self.fx._tip("fix/Q"), tip))

    def test_a_branch_that_conflicts_either_way_keeps_the_refresh_and_is_held(self):
        # Q conflicts with W on the line whatever the base does. The refresh did not cost it,
        # so the line still takes the base in, and only Q (and what needs it) waits.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._finished("Q", {"issue_W.txt": "issue_Q\n"})
        batch = ["W", "Q", "D"]
        old = self._earlier_run([w], batch)
        main = self._base_moves({"other.txt": "other\n"})
        d = self._planned("D", ON_LINE)
        self._run([d], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertIn("issue_Q (finished in an earlier run) is not carried", self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(main, tip))
        self.assertTrue(self.fx._ancestor(old, tip))
        self.assertFalse(self.fx._ancestor(self.fx._tip("fix/Q"), tip))

    def test_a_predecessor_that_conflicts_on_the_line_as_found_hides_no_cost(self):
        # R's PR merged, and main settled x.txt W's way: on the refreshed line R is there
        # already and S conflicts. On the line as found R conflicts and S merges, and D, which
        # needs S and not R, builds. So what counts is what each line carries, not whether all
        # that the refreshed line took also merges onto the line as found.
        self._finished("R", {"x.txt": "r\n"})
        w = self._finished("W", {"x.txt": "w\n"})
        self._finished("S", {"q.txt": "s\n"})
        batch = ["R", "W", "S", "D"]
        old = self._earlier_run([w], batch)
        self._merge("R")
        self._base_moves({"x.txt": "w\n", "q.txt": "main's\n"})
        self._run([self._planned("D", "- **Depends on:** W, S\n- **Stacks on:** W\n")], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        for part in (self.line, "origin/main", "issue_S", "q.txt", "update that branch"):
            self.assertIn(part, warned[0])
        self.assertIn("carried issue_W, issue_S", self.err)
        self.assertIn("issue_R (finished in an earlier run) is not carried", self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(old, tip))
        self.assertTrue(self.fx._ancestor(self.fx._tip("fix/S"), tip))
        self.assertFalse(self.fx._ancestor(self.fx._tip("main"), tip))
        self.assertEqual(self.fx._show(tip, "q.txt"), "s\n")

    def test_a_refreshed_line_that_carries_all_the_other_would_stays(self):
        # Compared, not just tried: R conflicts on the line as found and is there already on
        # the refreshed line, and Q conflicts on both. The line as found carries nothing the
        # refreshed line does not, so the refresh stays, with one merge of main on top.
        self._finished("R", {"x.txt": "r\n"})
        w = self._finished("W", {"x.txt": "w\n"})
        self._finished("Q", {"x.txt": "q\n"})
        batch = ["R", "W", "Q", "D"]
        old = self._earlier_run([w], batch)
        self._merge("R")
        main = self._base_moves({"x.txt": "w\n"})
        self._run([self._planned("D", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertIn("carried issue_R, issue_W", self.err)
        self.assertIn("issue_Q (finished in an earlier run) is not carried", self.err)
        tip = self._built_on_line()
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{tip}^1").strip(), old)
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{tip}^2").strip(), main)

    def test_a_fold_that_starts_the_line_again_keeps_the_refresh(self):
        # X's branch is gone with its PR still open, so X is skipped; Y, merged before it, holds
        # X's work, so the fold takes Y off and starts the line again (#672). It starts from
        # the refreshed line: the base is not lost, and no second merge of it is made.
        self._finished("X", {"x.txt": "x\n"})
        d_y = self.fx._publish("Y", {"y.txt": "y\n"}, cut_from="origin/fix/X")
        sb._accept(d_y)
        self.gh["Y"] = "OPEN"
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        batch = ["Y", "X", "W", "D"]
        old = self._earlier_run([w], batch)
        main = self._base_moves({"other.txt": "other\n"})
        self.pr_head["X"] = self.fx._tip("fix/X")
        self.fx._delete("fix/X")
        d = self._planned("D", ON_LINE)
        self._run([d], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertIn("issue_X (finished in an earlier run) is not carried", self.err)
        self.assertIn("issue_Y (finished in an earlier run) is not carried", self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(main, tip))
        self.assertTrue(self.fx._ancestor(old, tip))
        self.assertFalse(self.fx._ancestor(self.pr_head["X"], tip))
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{tip}^1").strip(), old)

    def test_a_push_origin_refuses_with_the_base_in_it_falls_back_to_the_line_as_found(self):
        # A rule on origin refuses the base's new commit (a token without GitHub's `workflow`
        # permission, say), not the line. W is carried as today and D builds, on the line as found.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        old = self._earlier_run([w], BATCH)
        main = self._base_moves({"other.txt": "other\n"})
        self._refuse_pushes_to_the_line(self.line, holding=main)
        self._run([self._planned("D", ON_LINE)], BATCH)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        for part in (self.line, "origin/main", "origin refused the push"):
            self.assertIn(part, warned[0])
        self.assertIn("carried issue_W", self.err)
        self.assertNotIn("was merged up to", self.err)
        self.assertEqual(self._built_on_line(), old)
        self.assertEqual(self.fx._tip(self.line), old)

    def test_a_refused_push_folds_again_with_each_bundle_judged_on_the_line_as_found(self):
        # Q's records from the refused attempt do not survive it: it merges onto the line as
        # found, on the fold's own push, and R, which conflicts with W, is still left out.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._finished("Q", {"q.txt": "q\n"})
        self._finished("R", {"issue_W.txt": "issue_R\n"})
        batch = ["W", "Q", "R", "D"]
        old = self._earlier_run([w], batch)
        main = self._base_moves({"other.txt": "other\n"})
        self._refuse_pushes_to_the_line(self.line, holding=main)
        self._run([self._planned("D", "- **Depends on:** W, Q\n- **Stacks on:** W\n")], batch)
        self.assertEqual(len(self._warnings()), 1, self.err)
        self.assertIn("carried issue_W, issue_Q", self.err)
        self.assertIn("issue_R (finished in an earlier run) is not carried", self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(old, tip))
        self.assertTrue(self.fx._ancestor(self.fx._tip("fix/Q"), tip))
        self.assertFalse(self.fx._ancestor(main, tip))
        self.assertEqual(self.fx._tip(self.line), tip)

    def test_a_line_origin_will_not_take_at_all_is_the_folds_usual_stop(self):
        # Without the refresh it is refused too, so the refresh was not why: no warning about
        # one, the carried ids are held with the fold's own error, and nothing moved.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._finished("Q", {"q.txt": "q\n"})
        batch = ["W", "Q", "D"]
        old = self._earlier_run([w], batch)
        self._base_moves({"other.txt": "other\n"})
        self._refuse_pushes_to_the_line(self.line)
        self._run([self._planned("D", "- **Depends on:** W, Q\n- **Stacks on:** W\n")], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertIn(f"could not push {self.line} to origin", self.err)
        self.assertNotIn("issue_D", self.seen, self.err)
        self.assertEqual(self.fx._tip(self.line), old)

    def test_a_refused_push_says_nothing_when_the_line_as_found_carries_nothing(self):
        # R is on the refreshed line through main, so that attempt has a line to push, and origin
        # refuses it. On the line as found R conflicts and W's branch is gone, so no line is
        # pushed and none is used: there is no "carry goes on" to warn about.
        w = self._finished("W", {"x.txt": "w\n"})
        self._finished("R", {"x.txt": "r\n"})
        batch = ["W", "R", "D"]
        old = self._earlier_run([w], batch)
        self._merge("R")
        main = self._base_moves({"x.txt": "w\n"})
        self.pr_head["W"] = self.fx._tip("fix/W")
        self.fx._delete("fix/W")
        self._refuse_pushes_to_the_line(self.line, holding=main)
        self._run([self._planned("D", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertIn("issue_W (finished in an earlier run) is not carried", self.err)
        self.assertIn("issue_R (finished in an earlier run) is not carried", self.err)
        self.assertNotIn("issue_D", self.seen, self.err)
        self.assertEqual(self.fx._tip(self.line), old)

    def test_with_every_bundle_skipped_a_dropped_refresh_says_nothing(self):
        # Main conflicts with W, and W's branch is gone with its PR still open, so W is skipped.
        # No line is pushed and none is used, so "the carry goes on" would not be true.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        old = self._earlier_run([w], BATCH)
        self._base_moves({"issue_W.txt": "main's\n"})
        self.pr_head["W"] = self.fx._tip("fix/W")
        self.fx._delete("fix/W")
        self._run([self._planned("D", ON_LINE)], BATCH)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertIn("issue_W (finished in an earlier run) is not carried", self.err)
        self.assertNotIn("issue_D", self.seen, self.err)
        self.assertEqual(self.fx._tip(self.line), old)

    # -- (iii): the re-gate covers the refresh -----------------------------------------------

    def test_a_red_regate_after_a_refresh_holds_the_carried_ids(self):
        self.cfg.regate_between_waves = True
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._earlier_run([w], BATCH)
        main = self._base_moves({"other.txt": "other\n"})

        def regate(cfg, wt, *, hold_lock=True):              # red for a line holding the new base
            red = sb._run(wt, "merge-base", "--is-ancestor", main, "HEAD").returncode == 0
            return {"overall": "fail" if red else "pass"}

        d = self._planned("D", ON_LINE)
        self._run([d], BATCH, regate=regate)
        self.assertIn(f"the re-gate of {self.line} carrying it is red", self.err)
        self.assertNotIn("issue_D", self.seen, self.err)
        self.assertEqual(self.results["D"], state.PLANNED)

    # -- (iv): nothing to do ----------------------------------------------------------------

    def test_a_line_that_already_has_the_base_gets_no_new_commit(self):
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        old = self._earlier_run([w], BATCH)
        d = self._planned("D", ON_LINE)
        self._run([d], BATCH)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertEqual(self._built_on_line(), old)
        self.assertEqual(self.fx._tip(self.line), old)
        self.assertNotIn("was merged up to", self.err)

    # -- a line that took the base in before ------------------------------------------------

    def _refreshed_once(self, batch: list[str]) -> tuple[str, str]:
        """W is on the line an earlier run left. Someone else's change, other.txt, then landed
        on main, and a re-run of ``batch`` took it in and built D. Returns the line's tip and
        that change's commit."""
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._earlier_run([w], batch)
        change = self._base_moves({"other.txt": "other\n"})
        self._run([self._planned("D", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(change, tip))
        self.assertEqual(self.fx._tip(self.line), tip)
        return tip, change

    def test_a_second_refresh_takes_in_the_bases_revert_of_its_own_change(self):
        # No bundle made other.txt's change: the line has it from main, so main may take it
        # back. Judged against where the line left main, it looks like the line's own work.
        batch = ["W", "D", "E"]
        first, change = self._refreshed_once(batch)
        revert = self.fx._revert_on_main(change)
        self._run([self._planned("E", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        tip = self._built_on_line("issue_E")
        self.assertTrue(self.fx._ancestor(first, tip))
        self.assertTrue(self.fx._ancestor(revert, tip))
        self.assertFalse(self._has_file(tip, "other.txt"))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")

    def test_a_dependent_on_a_later_merge_builds_after_the_base_reverts_its_own_change(self):
        # Before: every re-run dropped the refresh for other.txt, so #655 held E on each one,
        # until main restored the file or someone deleted the line by hand.
        batch = ["W", "D", "E"]
        self._finished("P", {"p.txt": "p\n"})
        first, change = self._refreshed_once(batch)
        self.fx._revert_on_main(change)
        self._merge("P")
        self._run([self._planned("E", ON_LINE + NEEDS_P)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertEqual(self._hold_655("issue_E"), [], self.err)
        tip = self._built_on_line("issue_E")
        self.assertTrue(self.fx._ancestor(first, tip))
        self.assertTrue(self.fx._ancestor(self.merge_oid["P"], tip))

    def test_a_branch_cut_after_the_bases_revert_is_still_carried(self):
        # Q was cut from main after the revert, so its branch brings the revert. No bundle's
        # work goes with it, so neither the refresh nor Q's own merge is refused.
        batch = ["W", "D", "Q", "E"]
        _first, change = self._refreshed_once(batch)
        self.fx._revert_on_main(change)
        self._finished("Q", {"q.txt": "q\n"})
        self._run([self._planned("E", "- **Depends on:** Q\n- **Stacks on:** Q\n")], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertNotIn("issue_Q (finished in an earlier run) is not carried", self.err)
        tip = self._built_on_line("issue_E")
        self.assertTrue(self.fx._ancestor(self.fx._tip("fix/Q"), tip))

    def test_a_branch_that_brings_the_bases_revert_is_carried_when_the_refresh_is_dropped(self):
        # Main's newest change conflicts with W, so this refresh is dropped and the line stays
        # as found, other.txt on it. Q's branch, cut before that change, brings main's revert
        # of other.txt: its merge must be kept, or a bundle that builds today is held.
        batch = ["W", "D", "Q", "E"]
        first, change = self._refreshed_once(batch)
        self.fx._revert_on_main(change)
        self._finished("Q", {"q.txt": "q\n"})
        self._base_moves({"issue_W.txt": "main's\n"})
        self._run([self._planned("E", "- **Depends on:** Q\n- **Stacks on:** Q\n")], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        self.assertIn("issue_W.txt", warned[0])
        self.assertNotIn("other.txt", warned[0])
        self.assertNotIn("issue_Q (finished in an earlier run) is not carried", self.err)
        tip = self._built_on_line("issue_E")
        self.assertTrue(self.fx._ancestor(first, tip))
        self.assertTrue(self.fx._ancestor(self.fx._tip("fix/Q"), tip))
        self.assertFalse(self.fx._ancestor(self.fx._tip("main"), tip))
        self.assertFalse(self._has_file(tip, "other.txt"))

    def test_a_branch_that_brought_the_base_in_is_not_the_lines_own_work_either(self):
        # No refresh at all, and the same mistake without one. Z, cut from main after a
        # change, brought it onto the line; main reverted it; Q, cut from main after that,
        # brings the revert. Only main ever made that change.
        batch = ["W", "Z", "Q", "D"]
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        t1 = self._earlier_run([w], batch)
        change = self._base_moves({"other.txt": "other\n"})
        z = self._finished("Z", {"z.txt": "z\n"})
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            integrate.fold(self.cfg, [w, z], folded_this_run={sb.TARGET: t1}, batch=batch)
        t2 = self.fx._tip(self.line)
        self.assertTrue(self._has_file(t2, "other.txt"))
        self.fx._revert_on_main(change)
        q = self._finished("Q", {"q.txt": "q\n"})
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            integrate.fold(self.cfg, [w, z, q], folded_this_run={sb.TARGET: t2}, batch=batch)
        tip = self.fx._tip(self.line)
        self.assertTrue(self.fx._ancestor(self.fx._tip("fix/Q"), tip))
        self.assertFalse(self._has_file(tip, "other.txt"))

    def test_a_branch_that_conflicts_with_a_base_the_line_took_in_earlier_is_told_to_update(
            self):
        # Q was cut before main's change and finished after the line took that change in. It
        # conflicts with the line now, as its PR does with main, and no refresh is in play to
        # give up: the line stays, and Q's own line says to update Q's branch from main.
        batch = ["W", "D", "Q", "E"]
        before = self.fx._tip("main")
        first, _change = self._refreshed_once(batch)
        q = self.cfg.bundle("Q")
        sb._brief(q)
        sb._accept(q)
        self.fx._publish("Q", {"other.txt": "q's\n"}, cut_from=before)
        self._run([self._planned("E", "- **Depends on:** Q\n- **Stacks on:** Q\n")], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertIn("issue_Q (finished in an earlier run) is not carried", self.err)
        self.assertIn("update issue_Q's branch from origin/main", self.err)
        self.assertNotIn("issue_E", self.seen, self.err)
        self.assertTrue(self.fx._ancestor(first, self.fx._tip(self.line)))

    # -- ... and what stays protected --------------------------------------------------------

    def test_a_second_refresh_still_refuses_to_undo_a_bundles_work(self):
        # W is on the line by its own merge, and main took W's PR in: the first refresh brings
        # that merge. Main then reverts it, so the second refresh would remove W's file. W's
        # commits are on main too, so reaching main says nothing about whose work it is. Once
        # main has W's work back, the refresh goes through, as the warning says.
        batch = ["W", "D", "E", "F"]
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._earlier_run([w], batch)
        self._merge("W")
        self._run([self._planned("D", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        first = self._built_on_line()
        self.assertTrue(self.fx._ancestor(self.merge_oid["W"], first))
        revert = self.fx._revert_on_main("-m", "1", self.merge_oid["W"])
        self._run([self._planned("E", ON_LINE)], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        for part in (self.line, "origin/main", "issue_W's work", "issue_W.txt (issue_W)",
                     "get it back into origin/main"):
            self.assertIn(part, warned[0])
        tip = self._built_on_line("issue_E")
        self.assertTrue(self.fx._ancestor(first, tip))
        self.assertFalse(self.fx._ancestor(revert, tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")
        back = self.fx._revert_on_main(revert)
        self._run([self._planned("F", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        tip = self._built_on_line("issue_F")
        self.assertTrue(self.fx._ancestor(back, tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")

    def test_a_bundles_work_that_reached_the_line_only_through_the_base_is_protected(self):
        # Z's PR merged into main and the first refresh brought it: no fold ever merged Z's
        # branch. It is still Z's work, and Z is of the batch, so main's revert is refused.
        batch = ["W", "Z", "D", "E"]
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._finished("Z", {"z.txt": "z\n"})
        self._earlier_run([w], batch)
        self._merge("Z")
        self._run([self._planned("D", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertTrue(self._has_file(self._built_on_line(), "z.txt"))
        self.fx._revert_on_main("-m", "1", self.merge_oid["Z"])
        self._run([self._planned("E", ON_LINE)], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        for part in ("issue_Z's work", "z.txt (issue_Z)"):
            self.assertIn(part, warned[0])
        self.assertEqual(self.fx._show(self._built_on_line("issue_E"), "z.txt"), "z\n")

    def test_a_bundles_work_fast_forwarded_into_the_base_is_protected(self):
        # W's PR reached main by a fast-forward, so W's commit is on main's first-parent chain
        # and the line's merge of W's branch looks like a merge of main. It is still W's work,
        # so main's revert of it is refused, and D builds on a line that has it.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        old = self._earlier_run([w], BATCH)
        head = self.fx._tip("fix/W")
        sb._git(self.fx.origin, "update-ref", "refs/heads/main", head)
        self.gh["W"], self.merge_oid["W"] = "MERGED", head
        self.fx._revert_on_main(head)
        self._run([self._planned("D", ON_LINE)], BATCH)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        self.assertIn("issue_W.txt", warned[0])
        self.assertEqual(self._built_on_line(), old)
        self.assertEqual(self.fx._show(old, "issue_W.txt"), "issue_W\n")

    def test_a_bundles_work_fast_forwarded_into_the_base_is_protected_once_its_branch_moved(self):
        # As above, with a fixup pushed to W's branch afterwards: its tip is off main's chain,
        # and the line's own merge of W is what still says W's head is W's.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        old = self._earlier_run([w], BATCH)
        head = self._fast_forward_main("W")
        self.fx._revert_on_main(head)
        fixup = self.fx._push_from_human({"fixup.txt": "fixup\n"}, to="fix/W", off=head)
        self._run([self._planned("D", ON_LINE)], BATCH)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        for part in ("issue_W's work", "issue_W.txt (issue_W)"):
            self.assertIn(part, warned[0])
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(old, tip))
        self.assertTrue(self.fx._ancestor(fixup, tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")

    def _d_cut_from_the_line(self, batch: list[str], *on_line: Path) -> str:
        """W is on the line an earlier run left, and D, cut from W's merge there, merged into
        main with a merge commit, which main then reverted. That revert takes W's work off main
        too, and the line's commits below the tip are on main. ``on_line``: what else the line
        carries, folded after W. Returns the revert."""
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        l1 = self._earlier_run([w], batch)
        if on_line:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                integrate.fold(self.cfg, [w, *on_line], folded_this_run={sb.TARGET: l1},
                               batch=batch)
        d = self.cfg.bundle("D")
        sb._brief(d)
        sb._accept(d)
        self.fx._publish("D", {"issue_D.txt": "issue_D\n"}, cut_from=l1)
        self._merge("D")
        self.assertTrue(self.fx._ancestor(l1, self.fx._tip("main")))
        return self.fx._revert_on_main("-m", "1", self.merge_oid["D"])

    def test_a_refresh_does_not_take_back_work_a_merged_stack_pr_put_on_the_base(self):
        batch = ["W", "D", "E"]
        revert = self._d_cut_from_the_line(batch)
        self._run([self._planned("E", ON_LINE)], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        for part in (self.line, "issue_W's work", "issue_W.txt (issue_W)", "a revert on"):
            self.assertIn(part, warned[0])
        self.assertIn("carried issue_W, issue_D", self.err)
        tip = self._built_on_line("issue_E")
        self.assertFalse(self.fx._ancestor(revert, tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")

    def test_a_refresh_does_not_take_it_back_when_the_stack_pr_is_no_bundle_of_the_batch(self):
        # The fold knows nothing of D, so only the line's own history shows the work is W's.
        batch = ["W", "E"]
        revert = self._d_cut_from_the_line(batch)
        self._run([self._planned("E", ON_LINE)], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        self.assertIn("issue_W.txt (issue_W)", warned[0])
        self.assertIn("carried issue_W ", self.err)
        tip = self._built_on_line("issue_E")
        self.assertFalse(self.fx._ancestor(revert, tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")

    def test_a_refresh_does_not_take_it_back_when_the_line_moved_on_either(self):
        # Y is on the line above where D was cut, so only the line's lower commits are on main.
        batch = ["W", "Y", "D", "E"]
        y = self._finished("Y", {"y.txt": "y\n"})
        revert = self._d_cut_from_the_line(batch, y)
        self._run([self._planned("E", ON_LINE)], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        self.assertIn("issue_W.txt (issue_W)", warned[0])
        tip = self._built_on_line("issue_E")
        self.assertFalse(self.fx._ancestor(revert, tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")
        self.assertEqual(self.fx._show(tip, "y.txt"), "y\n")

    def test_a_refresh_does_not_take_back_work_of_a_stack_landed_by_a_fast_forward(self):
        # D's PR reached main by a fast-forward, so W's merge on the line is on main's
        # first-parent chain. Main then reverts that merge.
        batch = ["W", "D", "E"]
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        l1 = self._earlier_run([w], batch)
        d = self.cfg.bundle("D")
        sb._brief(d)
        sb._accept(d)
        self.fx._publish("D", {"issue_D.txt": "issue_D\n"}, cut_from=l1)
        self._fast_forward_main("D")
        revert = self.fx._revert_on_main("-m", "1", l1)
        self._run([self._planned("E", ON_LINE)], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        self.assertIn("issue_W.txt (issue_W)", warned[0])
        tip = self._built_on_line("issue_E")
        self.assertFalse(self.fx._ancestor(revert, tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")

    def test_a_refresh_stays_when_a_merged_stack_pr_still_has_that_work(self):
        # The same line and the same merge, with no revert: W's file is on main as on the line.
        batch = ["W", "D", "E"]
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        l1 = self._earlier_run([w], batch)
        d = self.cfg.bundle("D")
        sb._brief(d)
        sb._accept(d)
        self.fx._publish("D", {"issue_D.txt": "issue_D\n"}, cut_from=l1)
        self._merge("D")
        self._run([self._planned("E", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        tip = self._built_on_line("issue_E")
        self.assertTrue(self.fx._ancestor(self.fx._tip("main"), tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")

    def test_a_branch_the_base_merged_and_reverted_is_not_lost_to_the_refresh(self):
        # W was never on the line. Main merged W's PR and reverted it, so main has W's head: once
        # the line takes main in, git counts W as merged and its merge brings nothing back. W is
        # carried with its work, as today, and the refresh goes.
        x = self._finished("X", {"x.txt": "x\n"})
        self._finished("W", {"issue_W.txt": "issue_W\n"})
        batch = ["X", "W", "D"]
        old = self._earlier_run([x], batch)
        self._merge("W")
        revert = self.fx._revert_on_main("-m", "1", self.merge_oid["W"])
        self._run([self._planned("D", "- **Depends on:** W, X\n- **Stacks on:** W\n")], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        for part in (self.line, "origin/main", "keep issue_W's work off",
                     "issue_W.txt (issue_W)", "get it back into origin/main"):
            self.assertIn(part, warned[0])
        self.assertIn("carried issue_X, issue_W", self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(old, tip))
        self.assertFalse(self.fx._ancestor(revert, tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")
        self.assertEqual(self.fx._show(tip, "x.txt"), "x\n")

    def test_a_branch_the_base_reverted_is_not_lost_once_it_moved_on_either(self):
        # W's tip is not on main now, but its first commit is, reverted. Merged after main, the
        # tip would bring the fixup alone.
        x = self._finished("X", {"x.txt": "x\n"})
        self._finished("W", {"issue_W.txt": "issue_W\n"})
        batch = ["X", "W", "D"]
        self._earlier_run([x], batch)
        self.pr_head["W"] = self.fx._tip("fix/W")
        self._merge("W")
        revert = self.fx._revert_on_main("-m", "1", self.merge_oid["W"])
        fixup = self.fx._push_from_human({"fixup.txt": "fixup\n"}, to="fix/W",
                                         off=self.pr_head["W"])
        self._run([self._planned("D", "- **Depends on:** W, X\n- **Stacks on:** W\n")], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        self.assertIn("issue_W.txt (issue_W)", warned[0])
        tip = self._built_on_line()
        self.assertFalse(self.fx._ancestor(revert, tip))
        self.assertTrue(self.fx._ancestor(fixup, tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")

    def test_a_branch_the_base_reverted_that_conflicts_on_the_line_stays_held_as_today(self):
        # W conflicts with X on the line as found, so today W waits and so does D. Once the line
        # takes main in, git counts W as merged, and D would build with none of W's work.
        x = self._finished("X", {"x.txt": "x\n"})
        self._finished("W", {"x.txt": "w\n"})
        batch = ["X", "W", "D"]
        old = self._earlier_run([x], batch)
        self._merge("W")
        self.fx._revert_on_main("-m", "1", self.merge_oid["W"])
        self._run([self._planned("D", "- **Depends on:** W, X\n- **Stacks on:** W\n")], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        self.assertIn("keep issue_W's work off", warned[0])
        self.assertIn("issue_W (finished in an earlier run) is not carried", self.err)
        self.assertNotIn("issue_D", self.seen, self.err)
        self.assertEqual(self.results["D"], state.PLANNED)
        self.assertEqual(self.fx._tip(self.line), old)

    def test_a_branch_fast_forwarded_and_reverted_is_not_lost_though_never_on_the_line(self):
        # W's head is on main's own chain, reverted there, and the line has no merge of W's to
        # read. Its tip says whose commit that is.
        x = self._finished("X", {"x.txt": "x\n"})
        self._finished("W", {"issue_W.txt": "issue_W\n"})
        batch = ["X", "W", "D"]
        self._earlier_run([x], batch)
        self.fx._revert_on_main(self._fast_forward_main("W"))
        self._run([self._planned("D", "- **Depends on:** W, X\n- **Stacks on:** W\n")], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        self.assertIn("issue_W.txt (issue_W)", warned[0])
        self.assertEqual(self.fx._show(self._built_on_line(), "issue_W.txt"), "issue_W\n")

    def test_a_branch_fast_forwarded_and_reverted_is_not_lost_once_it_moved_on(self):
        # The same with a fixup pushed after: only the PR's head still says whose commit it is.
        x = self._finished("X", {"x.txt": "x\n"})
        self._finished("W", {"issue_W.txt": "issue_W\n"})
        batch = ["X", "W", "D"]
        self._earlier_run([x], batch)
        head = self._fast_forward_main("W")
        self.fx._revert_on_main(head)
        fixup = self.fx._push_from_human({"fixup.txt": "fixup\n"}, to="fix/W", off=head)
        self._run([self._planned("D", "- **Depends on:** W, X\n- **Stacks on:** W\n")], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        self.assertIn("issue_W.txt (issue_W)", warned[0])
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(fixup, tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")

    def test_a_branch_that_took_back_its_own_commit_is_not_judged_for_it(self):
        # W added a file and removed it again, and main has all of W. The first commit's change
        # is not on main, but it is not on W's branch either: main took nothing back.
        x = self._finished("X", {"x.txt": "x\n"})
        self._finished("W", {"gone.txt": "gone\n"})
        h = self.fx.human
        sb._git(h, "fetch", "-q", "origin")
        sb._git(h, "checkout", "-q", "-B", "scratch", "origin/fix/W")
        sb._git(h, "rm", "-q", "gone.txt")
        (h / "issue_W.txt").write_text("issue_W\n", encoding="utf-8")
        sb._git(h, "add", "--all")
        sb._git(h, "commit", "-q", "-s", "-m", "W changes its mind")
        sb._git(h, "push", "-q", "origin", "HEAD:refs/heads/fix/W")
        batch = ["X", "W", "D"]
        self._earlier_run([x], batch)
        self._merge("W")
        self._run([self._planned("D", "- **Depends on:** W, X\n- **Stacks on:** W\n")], batch)
        self.assertEqual(self._warnings(), [], self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(self.fx._tip("main"), tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")

    def test_a_merged_branch_the_base_did_not_revert_stays_with_the_refresh(self):
        # Main has W's head and W's work: nothing to lose, so the line takes main in, and W is
        # on the line through main.
        x = self._finished("X", {"x.txt": "x\n"})
        self._finished("W", {"issue_W.txt": "issue_W\n"})
        batch = ["X", "W", "D"]
        self._earlier_run([x], batch)
        self._merge("W")
        self._run([self._planned("D", "- **Depends on:** W, X\n- **Stacks on:** W\n")], batch)
        self.assertEqual(self._warnings(), [], self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(self.fx._tip("main"), tip))
        self.assertEqual(self.fx._show(tip, "issue_W.txt"), "issue_W\n")

    def test_a_squash_merged_bundles_change_is_the_bases_to_undo(self):
        # A squash puts a new commit on main that is no bundle's, and the line never held Z's
        # own commits, so the line has that change only from main. Nothing of the line's goes.
        batch = ["W", "Z", "D", "E"]
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._finished("Z", {"z.txt": "z\n"})
        self._earlier_run([w], batch)
        squash = self._base_moves({"z.txt": "z\n"})
        self.gh["Z"], self.merge_oid["Z"] = "MERGED", squash
        self._run([self._planned("D", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertTrue(self._has_file(self._built_on_line(), "z.txt"))
        self.fx._revert_on_main(squash)
        self._run([self._planned("E", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertFalse(self._has_file(self._built_on_line("issue_E"), "z.txt"))

    def test_a_merge_of_the_base_made_by_hand_counts_as_the_lines_own(self):
        # Only the carry's own merge of the base is told from a branch's. One made by hand may
        # hold anything: a revert of what it brought is refused, as it always was, and the
        # warning names the path. The line stays as found, and D builds.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._earlier_run([w], BATCH)
        change = self._base_moves({"other.txt": "other\n"})
        h = self.fx.human
        sb._git(h, "fetch", "-q", "origin")
        sb._git(h, "checkout", "-q", "-B", "scratch", f"origin/{self.line}")
        sb._git(h, "merge", "-q", "--no-edit", "origin/main")
        sb._git(h, "push", "-q", "origin", f"HEAD:refs/heads/{self.line}")
        found = self.fx._tip(self.line)
        self.fx._revert_on_main(change)
        self._run([self._planned("D", ON_LINE)], BATCH)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        self.assertIn("other.txt", warned[0])
        self.assertEqual(self._built_on_line(), found)

    # -- ... inside a file the line also changed in other ways --------------------------------

    def _shared(self, **edits: str) -> dict[str, str]:
        """shared.txt, thirty lines long, with line ``n<i>`` replaced by the text given, far
        enough apart for git to tell each change from the others."""
        lines = [f"line {i}\n" for i in range(30)]
        for key, text in edits.items():
            lines[int(key.removeprefix("n"))] = text + "\n"
        return {"shared.txt": "".join(lines)}

    def _w_and_x_share_a_file(self, batch: list[str]) -> str:
        """W and X each changed a part of shared.txt, and an earlier run left both on the line.
        Returns the line's tip."""
        self._base_moves(self._shared())
        w = self._finished("W", self._shared(n3="W's line"))
        x = self._finished("X", self._shared(n25="X's line"))
        return self._earlier_run([w, x], batch)

    def test_a_refresh_does_not_take_back_a_bundles_change_inside_a_file(self):
        # Main merged W's PR and reverted it. The file still differs from where the line left
        # main, for X's change, so it never looks "back to how it was". W's line would still go.
        batch = ["W", "X", "D"]
        old = self._w_and_x_share_a_file(batch)
        self._merge("W")
        revert = self.fx._revert_on_main("-m", "1", self.merge_oid["W"])
        self._run([self._planned("D", ON_LINE)], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        for part in (self.line, "issue_W's work", "shared.txt (issue_W)", "a revert on"):
            self.assertIn(part, warned[0])
        tip = self._built_on_line()
        self.assertEqual(tip, old)
        self.assertFalse(self.fx._ancestor(revert, tip))
        self.assertEqual(self.fx._show(tip, "shared.txt"),
                         self._shared(n3="W's line", n25="X's line")["shared.txt"])

    def test_a_refresh_does_not_take_back_a_change_a_line_or_two_from_another(self):
        # One unchanged line between W's change and X's: git merges the revert cleanly, and with
        # git's usual three lines of context W's patch would not apply either way.
        self._base_moves(self._shared())
        w = self._finished("W", self._shared(n3="W's line"))
        x = self._finished("X", self._shared(n5="X's line"))
        batch = ["W", "X", "D"]
        old = self._earlier_run([w, x], batch)
        self._merge("W")
        self.fx._revert_on_main("-m", "1", self.merge_oid["W"])
        self._run([self._planned("D", ON_LINE)], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        self.assertIn("shared.txt (issue_W)", warned[0])
        self.assertEqual(self._built_on_line(), old)
        self.assertEqual(self.fx._show(old, "shared.txt"),
                         self._shared(n3="W's line", n5="X's line")["shared.txt"])

    def test_a_branch_the_base_reverted_is_not_lost_inside_a_file_either(self):
        # W was never on the line, and X, which is, changed the same file. Merged after main's
        # revert, W's branch would bring nothing back.
        self._base_moves(self._shared())
        x = self._finished("X", self._shared(n25="X's line"))
        self._finished("W", self._shared(n3="W's line"))
        batch = ["X", "W", "D"]
        self._earlier_run([x], batch)
        self._merge("W")
        self.fx._revert_on_main("-m", "1", self.merge_oid["W"])
        self._run([self._planned("D", "- **Depends on:** W, X\n- **Stacks on:** W\n")], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        for part in ("keep issue_W's work off", "shared.txt"):
            self.assertIn(part, warned[0])
        self.assertEqual(self.fx._show(self._built_on_line(), "shared.txt"),
                         self._shared(n3="W's line", n25="X's line")["shared.txt"])

    def test_a_base_that_edits_another_part_of_a_file_is_taken_in(self):
        batch = ["W", "X", "D"]
        old = self._w_and_x_share_a_file(batch)
        main = self._base_moves(self._shared(n14="main's line"))
        self._run([self._planned("D", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(old, tip))
        self.assertTrue(self.fx._ancestor(main, tip))
        self.assertEqual(self.fx._show(tip, "shared.txt"), self._shared(
            n3="W's line", n14="main's line", n25="X's line")["shared.txt"])

    def test_a_base_that_goes_on_to_edit_a_bundles_line_is_taken_in(self):
        # Main merged W's PR and then edited W's line: nothing to patch back, so no revert.
        batch = ["W", "X", "D"]
        old = self._w_and_x_share_a_file(batch)
        self._merge("W")
        main = self._base_moves(self._shared(n3="main's line"))
        self._run([self._planned("D", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(old, tip))
        self.assertTrue(self.fx._ancestor(main, tip))
        self.assertEqual(self.fx._show(tip, "shared.txt"),
                         self._shared(n3="main's line", n25="X's line")["shared.txt"])

    def test_a_base_that_reverts_its_own_change_inside_a_file_is_taken_in(self):
        # The file changed on the line for W, and main took back only what main put there.
        batch = ["W", "D", "E"]
        self._base_moves(self._shared())
        w = self._finished("W", self._shared(n3="W's line"))
        self._earlier_run([w], batch)
        change = self._base_moves(self._shared(n14="main's line"))
        self._run([self._planned("D", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.fx._revert_on_main(change)
        self._run([self._planned("E", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertEqual(self.fx._show(self._built_on_line("issue_E"), "shared.txt"),
                         self._shared(n3="W's line")["shared.txt"])

    def test_a_patch_that_also_applies_to_the_line_as_found_says_nothing(self):
        # A repeated block: W's patch finds the second copy, on the line as on the merged tree,
        # though W's line is there. That is no revert, so the base is taken in.
        block = "".join(f"same {i}\n" for i in range(7))
        tail = "".join(f"tail {i}\n" for i in range(9))
        self._base_moves({"blocks.txt": block + "first\n" + block + "second\n" + tail})
        w = self._finished("W", {"blocks.txt": block.replace("same 3\n", "same 3\nW's\n", 1)
                                 + "first\n" + block + "second\n" + tail})
        old = self._earlier_run([w], BATCH)
        main = self._base_moves({"blocks.txt": block + "first\n" + block + "second\n"
                                 + tail.replace("tail 8\n", "main's\n")})
        self._run([self._planned("D", ON_LINE)], BATCH)
        self.assertEqual(self._warnings(), [], self.err)
        tip = self._built_on_line()
        self.assertTrue(self.fx._ancestor(old, tip))
        self.assertTrue(self.fx._ancestor(main, tip))
        self.assertIn("W's", self.fx._show(tip, "blocks.txt"))

    def test_a_wave_fold_keeps_its_limit_inside_a_file(self):
        # Only the refresh looks inside a file. A branch that brings the same revert is folded
        # as before: the limit of #673, so it holds nothing it did not hold before.
        batch = ["W", "X", "Q"]
        old = self._w_and_x_share_a_file(batch)
        self._merge("W")
        self.fx._revert_on_main("-m", "1", self.merge_oid["W"])
        w, x = self.cfg.bundle("W"), self.cfg.bundle("X")
        q = self._finished("Q", {"q.txt": "q\n"})
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            integrate.fold(self.cfg, [w, x, q], folded_this_run={sb.TARGET: old}, batch=batch)
        self.assertEqual(self.fx._show(self.fx._tip(self.line), "shared.txt"),
                         self._shared(n25="X's line")["shared.txt"])

    def test_a_merge_for_a_gone_branch_keeps_its_limit_inside_a_file(self):
        # The fold's other merge of the base, for a merged bundle whose branch is gone. It holds
        # nothing it did not hold before: the limit of #623, documented.
        batch = ["W", "X", "Z"]
        old = self._w_and_x_share_a_file(batch)
        z = self._finished("Z", {"z.txt": "z\n"})
        self.pr_head["Z"] = self.fx._tip("fix/Z")
        self._merge("Z")
        self.fx._delete("fix/Z")
        self._merge("W")
        self.fx._revert_on_main("-m", "1", self.merge_oid["W"])
        w, x = self.cfg.bundle("W"), self.cfg.bundle("X")
        with mock.patch.object(subprocess, "run", self._gh_stub), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            integrate.fold(self.cfg, [w, x, z], folded_this_run={sb.TARGET: old}, batch=batch)
        tip = self.fx._tip(self.line)
        self.assertTrue(self.fx._ancestor(self.fx._tip("main"), tip))
        self.assertEqual(self.fx._show(tip, "shared.txt"),
                         self._shared(n25="X's line")["shared.txt"])

    # -- ... and a change main and a bundle both made ------------------------------------------

    def test_a_bundles_own_copy_of_the_bases_change_is_protected(self):
        # Q makes the same change a stranger makes on main, so git reads the line's content as
        # the stranger's, past Q's commit. It is Q's change too: main's revert would remove it.
        batch = ["W", "Q", "D", "E"]
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._finished("Q", {"other.txt": "other\n"})
        self._earlier_run([w], batch)
        change = self._base_moves({"other.txt": "other\n"})
        self._run([self._planned("D", ON_LINE)], batch)
        self.assertEqual(self._warnings(), [], self.err)
        self.assertTrue(self.fx._ancestor(self.fx._tip("fix/Q"), self._built_on_line()))
        self.fx._revert_on_main(change)
        self._run([self._planned("E", ON_LINE)], batch)
        warned = self._warnings()
        self.assertEqual(len(warned), 1, self.err)
        self.assertIn("other.txt", warned[0])
        self.assertEqual(self.fx._show(self._built_on_line("issue_E"), "other.txt"), "other\n")

    def test_work_no_known_bundle_brought_through_a_branch_is_protected(self):
        # A direct caller's fold of Q alone, with no batch: A's branch was folded earlier and no
        # bundle here names it. Its commit came in through a branch, not through main's chain,
        # so main's revert, which Q's branch brings, is still refused.
        a = self._finished("A", {"a.txt": "a\n"})
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            integrate.fold(self.cfg, [a], folded_this_run={})
        t1 = self.fx._tip(sb.LINE)
        self._merge("A")
        self.fx._revert_on_main("-m", "1", self.merge_oid["A"])
        q = self._finished("Q", {"q.txt": "q\n"})
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                self.assertRaises(integrate.IntegrationError) as ctx:
            integrate.fold(self.cfg, [q], folded_this_run={sb.TARGET: t1})
        for part in ("merging issue_Q's branch", "folded work", "a.txt"):
            self.assertIn(part, str(ctx.exception))
        self.assertEqual(self.fx._tip(sb.LINE), t1)

    def test_work_a_branch_brought_stays_protected_when_it_was_fast_forwarded(self):
        # The same fold, with A's PR fast-forwarded into main: A's commit is on main's chain, so
        # only the line's own merge of A's branch can still say it came through a branch. A
        # wave fold that refused this before the refresh existed refuses it still.
        a = self._finished("A", {"a.txt": "a\n"})
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            integrate.fold(self.cfg, [a], folded_this_run={})
        t1 = self.fx._tip(sb.LINE)
        self.fx._revert_on_main(self._fast_forward_main("A"))
        q = self._finished("Q", {"q.txt": "q\n"})
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                self.assertRaises(integrate.IntegrationError) as ctx:
            integrate.fold(self.cfg, [q], folded_this_run={sb.TARGET: t1})
        for part in ("merging issue_Q's branch", "folded work", "a.txt"):
            self.assertIn(part, str(ctx.exception))
        self.assertEqual(self.fx._tip(sb.LINE), t1)

    # -- where it does not run ---------------------------------------------------------------

    def test_a_fold_between_waves_does_not_refresh(self):
        # Only the carry takes the base in. Main moves after wave 0's fold; wave 1's fold
        # continues the line without it, so wave 2 builds on the base the run started from.
        w = self._planned("W")
        x = self._planned("X", ON_LINE)
        z = self._planned("Z", "- **Depends on:** X\n- **Stacks on:** X\n")
        moved: list[str] = []
        self._run([w, x, z], ["W", "X", "Z"],
                  after_first_fold=lambda: moved.append(
                      self._base_moves({"other.txt": "other\n"})))
        tip = self._built_on_line("issue_Z")
        self.assertTrue(moved, self.err)
        self.assertFalse(self.fx._ancestor(moved[0], tip))
        self.assertTrue(self.fx._ancestor(self.fx._tip("fix/X"), tip))

    def test_a_wave_fold_keeps_its_limit_below_the_cut_point(self):
        # Only the refresh judges from where the line's chain left main (it merges main on every
        # re-run). A fold of a branch that brings the same revert is as it was: the documented
        # limit of #673 (docs/07-crosscutting.md), so it holds nothing it did not hold before.
        batch = ["W", "D", "Q"]
        self._d_cut_from_the_line(batch)
        w, q = self.cfg.bundle("W"), self._finished("Q", {"q.txt": "q\n"})
        tip = self.fx._tip(self.line)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            integrate.fold(self.cfg, [w, q], folded_this_run={sb.TARGET: tip}, batch=batch)
        self.assertFalse(self._has_file(self.fx._tip(self.line), "issue_W.txt"))

    def test_with_no_clean_id_no_fold_runs_and_the_line_is_left_alone(self):
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        old = self._earlier_run([w], BATCH)
        self._base_moves({"other.txt": "other\n"})
        self.gh["W"] = "CLOSED"
        d = self._planned("D", ON_LINE)
        self._run([d], BATCH)
        self.assertEqual(self.fx._tip(self.line), old)
        self.assertNotIn("issue_D", self.seen, self.err)

    def test_a_foreign_commit_on_the_line_still_holds_and_nothing_is_merged_in(self):
        # A base merge cannot clear a foreign commit, so deleting the line stays the advice.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._earlier_run([w], BATCH)
        line = integrate.integration_branch(self.cfg, "main", BATCH)
        foreign = self.fx._push_from_human({"stray.txt": "stray\n"}, to=line, off=f"origin/{line}")
        self._base_moves({"other.txt": "other\n"})
        d = self._planned("D", ON_LINE)
        self._run([d], BATCH)
        self.assertEqual(self.fx._tip(line), foreign)
        self.assertIn(f"delete {line} on origin", self.err)
        self.assertNotIn("issue_D", self.seen, self.err)

    def test_a_line_that_moved_after_the_carry_read_it_is_refused_not_refreshed(self):
        # The fold's guard runs on the tip the carry read, before anything merges.
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        self._earlier_run([w], BATCH)
        line = integrate.integration_branch(self.cfg, "main", BATCH)
        self._base_moves({"other.txt": "other\n"})
        real_view = integrate.carry_view
        moved: list[str] = []

        def carry_view(*a, **kw):
            out = real_view(*a, **kw)
            moved.append(self.fx._push_from_human({"late.txt": "late\n"}, to=line,
                                                  off=f"origin/{line}"))
            return out

        d = self._planned("D", ON_LINE)
        self._run([d], BATCH, carry_view=carry_view)
        self.assertEqual(self.fx._tip(line), moved[0])
        self.assertIn("another run of the same batch", self.err)
        self.assertNotIn("issue_D", self.seen, self.err)

    def test_a_dry_run_says_the_base_would_be_merged_into_the_line(self):
        self.cfg.publisher = dataclasses.replace(self.cfg.publisher, mode="stub")
        w = self._finished("W", {"issue_W.txt": "issue_W\n"})
        old = self._earlier_run([w], BATCH)
        self._base_moves({"other.txt": "other\n"})
        d = self._planned("D", ON_LINE)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            flow._carry_finished(self.cfg, [d], [w], batch=BATCH, integ={}, folded_tips={},
                                 held=set())
        self.assertIn(f"merge origin/main into {self.line}", out.getvalue())
        self.assertEqual(self.fx._tip(self.line), old)


if __name__ == "__main__":
    unittest.main()

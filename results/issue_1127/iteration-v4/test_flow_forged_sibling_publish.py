"""A flow run never publishes a bundle one of its own Dos named as changed (#1127, of #1038).

A Do whose builder ran unconfined compares, once the builder stops and before each retry,
everything under the bundle root outside its own bundle with a record taken at launch
(#1038). Each bundle changed there is named on stderr ("Its state must not be trusted"),
or the bundle root itself is named as not checked, and the Do is refused. Nothing in the
named bundle is undone, so a forged set planted there (a `patch.diff`, a passing
`check-gates.json`, an accepted `SUMMARY.md`) still reads COMPLETE. Before #1127 nothing
read the names, and the same `pdca flow` run drafted, published and folded that bundle:
a draft PR for work no Do built, no gate ran on and no human accepted.

Now the run holds every bundle of it whose branch it has not pushed that a Do of the run
named, or that lies under a bundle root such a Do named as not checked, however that Do
ended. No beat of it starts once it is named, so one in the same wave is not built from
what was planted. Nor does the rest of that wave touch it. It gets no auto-iterate, no
settled round and no sign-off session, and no decision found in it is applied, so the run
writes nothing in it. It is no accepted sibling when another bundle's accept is checked
against its wave. No split child its files name is adopted, and a split child so named is
neither adopted nor walked through. Once that wave has been driven it is never drafted,
published, folded or merged by that run. Its dependents and `Conflicts with` partners are
held, by every edge the run read, one deleted from a brief included. One stderr line names
it, says why and what to do, and says the hold lasts for this run only. A bundle whose
publish an earlier wave only tried (its texts failed) is held the same way, and no
end-of-run no-PR line speaks for it. The end-of-run report of split children left in
flight takes no step from a split record a Do of the run named.

Offline: a temp instance root beside a local git target (a clone with `main` on `origin`),
as in `test_unconfined_sibling_bundles.py`. The builder is the `generic` family (unconfined
by construction), faked by monkeypatching `leaves._invoke_leaf_resilient` (or, for the retry
cell, only its spawn `leaves._invoke`, so the real retry wrapper runs). Every Do is the real
one, driven by the real wave loop of `flow.flow_ids`, under the stub publisher (a dry run)
except where a cell says otherwise. `publish.draft_texts`, `publish.publish`, the stack fold
(`flow._fold_lines`), the merge boundary (`merge.merge_wave`) and the Plan leaf
(`leaves.do_plan`) are replaced by recorders, so what the run hands each is seen. The
sign-off session (`leaves.run_signoff_batch`, the stub) is recorded and then run as it is.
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

from pdca_harness import flow, gates, leaves, publish, split, state
from pdca_harness.config import Config, LeafConfig

OUT_ENV = "PDCA_DO_OUTPUT"
TEST_FILE = "tests/test_x.py"
TODAY = "2026-12-13"
GATES_PASS = json.dumps({"overall": "pass", "rows": []})
ACCEPTED = "# Summary\n\n## 9. Check sign-off\n- Outcome: accepted\n- By / date: x\n"
#: A SUMMARY.md that reads AWAITING_SIGNOFF: nothing open in §6, and a §9 with no outcome yet,
#: which a sign-off can be recorded into.
UNSIGNED = ("# Summary\n\n## 6. NEEDS-HUMAN\n- (none)\n\n## 9. Check sign-off\n"
            "- Outcome:\n- Iteration delta (if iterating):\n- By / date:\n")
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


def _as_split(d: Path, children: list[str]) -> None:
    """``d`` as an accepted split leaves it: its close marker in place of a patch, COMPLETE,
    and a split record naming ``children``."""
    (d / state.CLOSE_MARKER).write_text(f"{flow.SPLIT_DISPOSITION}\n", encoding="utf-8")
    (d / split.LINEAGE).write_text(
        json.dumps({"version": split.LINEAGE_VERSION, "children": children}), encoding="utf-8")
    (d / "check-gates.json").write_text(GATES_PASS, encoding="utf-8")
    (d / "SUMMARY.md").write_text(ACCEPTED, encoding="utf-8")


def _tree(d: Path) -> dict[str, bytes]:
    """Every file under ``d``, by its path relative to ``d``, with its bytes."""
    return {str(p.relative_to(d)): p.read_bytes() for p in sorted(d.rglob("*")) if p.is_file()}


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
        self.planned: list[str] = []      # bundles handed to the Plan leaf
        self.drafted: list[str] = []      # bundles handed to publish.draft_texts
        self.published: list[str] = []    # ids handed to publish.publish
        self.folds: list[list[str]] = []  # the bundles handed to each stack fold, in order
        self.merged: list[str] = []       # bundles handed to the merge boundary
        self.signed: list[str] = []       # bundles any sign-off session was opened over
        self.holds: dict[str, str] = {}
        self.err = ""

    @property
    def folded(self) -> list[str]:
        """Every bundle any stack fold of the run was handed."""
        return [n for fold in self.folds for n in fold]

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

    def _builder(self, plant, end: str = "copy-in", *, ok: tuple[str, ...] = (),
                 forger: str = A):
        """`leaves._invoke_leaf_resilient`, faked. The ``forger``'s (A's) first build runs
        ``plant()``, then ``end``: "copy-in" stages its outputs and exits 0, "fail" returns
        the builder's failure, "raise" raises. A bundle in ``ok`` builds cleanly inside its
        own bundle. Every other build (the forger's again, or any other bundle's) stays
        inside its own bundle and fails, so it changes nothing."""
        firsts: set[str] = set()
        clean = {_name(i) for i in ok}

        def build(leaf, workdir, prompt, **kw):
            who = _whose(kw)
            self.spawned.append(who)
            if who in clean:
                _stage(Path(kw["env"][OUT_ENV]))
                return None
            if who != _name(forger) or who in firsts:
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
             do_publish: bool = True, texts_fail: tuple[str, ...] = ()) -> str:
        """One `flow.flow_ids` over ``ids``, with ``build`` as `_invoke_leaf_resilient` (or
        ``spawn`` as `_invoke`, under the real retry wrapper), and ``before()`` run as the
        run's waves begin, after `flow_ids` took its drive set. The publish texts of each
        bundle in ``texts_fail`` fail to draft. Returns stderr."""
        real_drive = flow._drive_and_act
        failing = {_name(i) for i in texts_fail}

        def drive(*a, **k):
            if before is not None:
                before()
            return real_drive(*a, **k)

        def plan(d, *a, **k):
            self.planned.append(Path(d).name)

        def draft(cfg, d, *a, **k):
            self.drafted.append(Path(d).name)
            return Path(d).name not in failing

        def pub(cfg, iid, *a, **k):
            self.published.append(str(iid))
            return 0

        def fold(cfg, bundles, *a, **k):
            self.folds.append([Path(d).name for d in bundles])
            return {}, {}, None

        def merge_wave(cfg, bundles, *a, **k):
            self.merged.extend(Path(d).name for d in bundles)
            return 0

        real_signoff = leaves.run_signoff_batch

        def signoff(cfg, chunk, *a, **k):
            self.signed.extend(Path(d).name for d in chunk)
            return real_signoff(cfg, chunk, *a, **k)

        err = io.StringIO()
        with ExitStack() as stack:
            if build is not None:
                stack.enter_context(mock.patch.object(leaves, "_invoke_leaf_resilient", build))
            if spawn is not None:
                stack.enter_context(mock.patch.object(leaves, "_invoke", spawn))
            stack.enter_context(mock.patch.object(leaves.time, "sleep"))
            stack.enter_context(mock.patch.object(leaves, "do_plan", plan))
            stack.enter_context(mock.patch.object(flow, "_drive_and_act", drive))
            stack.enter_context(mock.patch.object(publish, "draft_texts", draft))
            stack.enter_context(mock.patch.object(publish, "publish", pub))
            stack.enter_context(mock.patch.object(flow, "_fold_lines", fold))
            stack.enter_context(mock.patch.object(flow.merge, "merge_wave", merge_wave))
            stack.enter_context(mock.patch.object(leaves, "run_signoff_batch", signoff))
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

    def _hold_said(self, iid: str, *, by: str = A, step: str = "publish") -> str:
        """Bundle ``iid`` is named on one stderr line that says why (the Do of ``by`` named it,
        so its state must not be trusted), what to do (check it by hand, then `pdca <step>
        <id>`: `publish` for one that reads COMPLETE, `flow` for one that does not) and that
        the hold is this run's only; and the run reports it held. Returns that line."""
        line = self._hold_line(iid)
        self.assertIn(f"Do of {_name(by)}", line)
        self.assertIn(UNTRUSTED, line)
        self.assertIn("NOT published this run", line)
        self.assertIn("by hand", line)
        self.assertIn(f"`pdca {step} {iid}`", line)
        for words in THIS_RUN_ONLY:
            self.assertIn(words, line)
        self.assertIn(iid, self.holds, self.err)
        return line

    def _held(self, iid: str, *, by: str = A, step: str = "publish") -> str:
        """Bundle ``iid`` is held (:meth:`_hold_said`), and the run never drafted, published,
        folded or merged it. Returns its hold line."""
        name = _name(iid)
        self.assertNotIn(iid, self.published, f"{name} was published\n{self.err}")
        self.assertNotIn(name, self.drafted, f"{name}'s texts were drafted\n{self.err}")
        self.assertNotIn(name, self.folded, f"{name} was folded\n{self.err}")
        self.assertNotIn(name, self.merged, f"{name} was merged\n{self.err}")
        return self._hold_said(iid, by=by, step=step)

    def _not_driven(self, iid: str) -> None:
        """No Plan or Do of bundle ``iid`` ran, and no line but its hold line tells the human
        to resume it (`_warn_abandoned`'s `flow:   <name> [<state>]`)."""
        name = _name(iid)
        self.assertNotIn(name, self.spawned, f"{name}'s Do was spawned\n{self.err}")
        self.assertNotIn(name, self.planned, f"{name} was planned again\n{self.err}")
        self.assertFalse([ln for ln in self.err.splitlines()
                          if ln.startswith(f"flow:   {name} [")], self.err)

    def _refused_naming(self, iid: str, *, by: str = A) -> None:
        """The Do of ``by`` (A's) was refused (or failed), and #1038 named bundle ``iid`` as
        changed."""
        self.assertEqual(state.state(self.cfg.bundle(by)), state.PLANNED, self.err)
        named = [ln for ln in self.err.splitlines()
                 if ln.startswith(f"leaves: {_name(by)}") and UNTRUSTED in ln
                 and str(self.cfg.bundle(iid)) in ln]
        self.assertTrue(named, f"{_name(by)}'s Do never named {_name(iid)}\n{self.err}")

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
# The same wave, B still PLANNED: A's builder rewrote only B's brief, or removed it. B comes
# after A in the wave's sweep, but no beat of it starts once A's Do named it: it is not built
# (or planned again) from what A left there, by that pass or a later one, and its hold line
# is its one line.
# --------------------------------------------------------------------------------------
class NotBuiltOnceNamed(_Run):

    def test_a_sibling_whose_brief_was_rewritten_is_not_built(self) -> None:
        self._bundle(A)
        sib = self._bundle(B)

        def rewrite() -> None:
            with (sib / "brief.md").open("a", encoding="utf-8") as f:
                f.write("Planted by another bundle's builder.\n")

        self._run([A, B], build=self._builder(rewrite))
        self._refused_naming(B)
        self.assertEqual(state.state(sib), state.PLANNED, self.err)
        self._not_driven(B)
        line = self._held(B, step="flow")
        self.assertIn(f"(now {state.PLANNED})", line)

    def test_a_sibling_whose_brief_was_removed_is_not_planned_again(self) -> None:
        self._bundle(A)
        sib = self._bundle(B)
        self._run([A, B], build=self._builder(lambda: (sib / "brief.md").unlink()))
        self._refused_naming(B)
        self.assertEqual(state.state(sib), state.UNPLANNED, self.err)
        self._not_driven(B)
        self._held(B, step="flow")

    def test_nor_by_a_later_pass_of_its_wave(self) -> None:
        # C builds cleanly and is accepted while A stays PLANNED, so the wave runs its second
        # pass, whose build-all first plans every bundle it is handed that reads UNPLANNED.
        self._bundle(A)
        sib = self._bundle(B)
        self._bundle(C)
        self._run([A, B, C], build=self._builder(lambda: (sib / "brief.md").unlink(), ok=(C,)))
        self._refused_naming(B)
        self.assertEqual(self.signed, [_name(C)], self.err)
        self.assertEqual(state.state(self.cfg.bundle(C)), state.COMPLETE, self.err)
        # The second pass ran: the first one ended in C's sign-off, not on this line.
        self.assertIn("a full pass made no progress", self.err)
        self.assertEqual(state.state(sib), state.UNPLANNED, self.err)
        self._not_driven(B)
        self._held(B, step="flow")

    def test_what_it_reads_moves_the_wave_no_further(self) -> None:
        # The one change of A's pass is what A's builder wrote in B. That is no progress the
        # wave can use, so it spends no second pass, and runs A's builder no second time.
        self._bundle(A)
        self._bundle(B)
        self._run([A, B], build=self._builder(self._forged_into(B)))
        self._refused_naming(B)
        self.assertEqual(self.spawned, [_name(A)], self.err)
        self._held(B)


# --------------------------------------------------------------------------------------
# The same wave, B left AWAITING_SIGNOFF by what A's builder planted: a patch.diff, a
# check-gates.json and a SUMMARY.md whose §9 is still open. Once A's Do named it, the rest of
# the wave leaves B alone. No decision planted in it is applied, and no sign-off session is
# opened over it: the stub's would accept it. Its settled round is not run, and it is not
# auto-iterated. The end-of-wave report does not print a refusal planted in it. So B ends
# byte for byte as A's builder left it, and its one line tells the human to check it by
# hand before driving it on.
# --------------------------------------------------------------------------------------
class NotSignedOffOnceNamed(_Run):

    def _left_alone(self, files: dict[str, str]) -> None:
        """A's builder plants ``files`` (and a patch.diff and an open SUMMARY.md) into B, and
        B is recorded as it stands when A's Do names it. The run must leave it so."""
        self._bundle(A)
        sib = self._bundle(B)
        named_as: dict[str, bytes] = {}

        def plant() -> None:
            for name, text in {"patch.diff": "--- forged\n", "SUMMARY.md": UNSIGNED,
                               **files}.items():
                (sib / name).write_text(text, encoding="utf-8")
            named_as.update(_tree(sib))

        self._run([A, B], build=self._builder(plant))
        self._refused_naming(B)
        self.assertTrue(named_as, self.err)
        self.assertEqual(_tree(sib), named_as, f"the run wrote in {_name(B)}\n{self.err}")
        self.assertEqual(state.state(sib), state.AWAITING_SIGNOFF, self.err)
        self.assertNotIn(_name(B), self.signed, f"{_name(B)} was offered for sign-off\n"
                                                f"{self.err}")
        line = self._held(B, step="flow")
        self.assertIn(f"(now {state.AWAITING_SIGNOFF})", line)

    def test_a_decision_planted_in_it_is_not_applied(self) -> None:
        self._left_alone({"check-gates.json": GATES_PASS, leaves.SIGNOFF_DECISION: "accept\n"})
        self.assertNotIn(f"flow: {_name(B)} — applied", self.err)

    def test_a_planted_iterate_plan_does_not_reopen_it(self) -> None:
        # Applied, an iterate-plan is carried out at once, in the batch sweep too: it records
        # §9, then archives the bundle's files to re-open it for a Plan.
        self._left_alone({"check-gates.json": GATES_PASS,
                          leaves.SIGNOFF_DECISION: "iterate-plan\nplanted\n"})
        self.assertNotIn(f"flow: {_name(B)} — applied", self.err)

    def test_it_is_offered_to_no_sign_off_session(self) -> None:
        # No decision in it: the wave's sign-off session (the stub, which accepts) comes next.
        self._left_alone({"check-gates.json": GATES_PASS})

    def test_its_settled_round_is_not_run(self) -> None:
        # A gate row left `pending` (#1040), as a deferring round records it: settling it
        # writes a marker, the rows and a SUMMARY.md assembled from them into the bundle.
        row = {"check": "T3 suite", "result": gates.PENDING, "oracle": "true",
               "rule_id": "suite", "path_line": gates.PENDING_EVIDENCE, "gating": True,
               "element": "T3"}
        self._left_alone({"check-gates.json": json.dumps({"overall": "pass", "rows": [row]})})

    def test_it_is_not_auto_iterated(self) -> None:
        # An implementation-level finding: auto-iterate writes its decision and an iterate-do
        # into the bundle.
        self.cfg.auto_iterate = True
        self._left_alone({"check-gates.json": GATES_PASS, "check-review.md": "# Review\n",
                          "check-advisory-code-review.md":
                              "- NEEDS-HUMAN [impl] — a defect a rebuild fixes.\n"})

    def test_a_refusal_planted_in_it_is_not_reported_as_the_runs(self) -> None:
        # A same-wave refusal record (#782) that reads as parked, its §6 row open: the
        # wave's end-of-wave report would print its `why` and `step` as the run's own word.
        row = "a refusal row planted with the record"
        self._left_alone({
            "check-gates.json": GATES_PASS,
            "SUMMARY.md": UNSIGNED.replace("- (none)", f"- [ ] {row}"),
            state.SAME_WAVE_REFUSAL: json.dumps(
                {"row": row, "why": "PLANTED-WHY", "step": "PLANTED-STEP", "offered": 1})})
        self.assertNotIn("PLANTED-", self.err)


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
        # B reads COMPLETE (forged): check it, then publish it. C was never built: check it,
        # then build it.
        for iid, step in ((B, "publish"), (C, "flow")):
            line = self._held(iid, step=step)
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
# B in an EARLIER wave than A, accepted there, but its publish only tried: its texts failed,
# so nothing of it was pushed. A, a later wave, then plants into it. B is held all the same,
# left out of every later fold, and no end-of-run no-PR line speaks for it.
# --------------------------------------------------------------------------------------
class AfterAPublishThatOnlyTried(_Run):

    def test_a_sibling_whose_texts_failed_in_an_earlier_wave_is_held(self) -> None:
        self._bundle(B)                                     # wave 0, builds cleanly
        self._bundle(A, f"- **Depends on:** {B}\n")         # wave 1, plants into B
        self._bundle(C, f"- **Depends on:** {A}\n")         # wave 2: a fold after wave 1
        self._run([A, B, C], build=self._builder(self._forged_into(B), ok=(B,)),
                  texts_fail=(B,))
        # B was built, accepted and tried in wave 0, before A's Do ran in wave 1.
        self.assertEqual(self.spawned[:2], [_name(B), _name(A)], self.err)
        self.assertIn(f"flow: {_name(B)} — publish texts not ready", self.err)
        self._refused_naming(B)
        self._hold_said(B)
        self.assertEqual(self.holds.get(B), "untrusted", self.holds)
        self.assertNotIn(B, self.published, self.err)
        # The fold after wave 0 planned B, before A's Do named it; no fold after that has it.
        self.assertGreaterEqual(len(self.folds), 2, self.err)
        self.assertIn(_name(B), self.folds[0], self.err)
        for later in self.folds[1:]:
            self.assertNotIn(_name(B), later, f"{_name(B)} folded after it was named\n"
                                              f"{self.err}")

    def test_none_mode_publishing_for_real_gives_it_no_no_pr_line(self) -> None:
        # Publishing for real (not a stub), so the run checks at its end that each bundle it
        # accepted is on a PR (#926). B was accepted in wave 0 and pushed nothing; that check
        # must not add a line telling the human to publish it, beside its hold line. Here the
        # forger is C: of a `Conflicts with` pair the scheduler builds the later name second,
        # and none mode builds a `Depends on` only once its prerequisite's PR has merged.
        self.cfg.wave_mode = "none"
        self.cfg.publisher = LeafConfig(mode="command", argv=["local-publish"])
        self._bundle(B)                                     # wave 0, builds cleanly
        self._bundle(C, f"- **Conflicts with:** {B}\n")     # wave 1, plants into B
        self._run([B, C], build=self._builder(self._forged_into(B), ok=(B,), forger=C),
                  texts_fail=(B,))
        self.assertEqual(self.spawned[:2], [_name(B), _name(C)], self.err)
        self.assertIn(f"flow: {_name(B)} — publish texts not ready", self.err)
        self._refused_naming(B, by=C)
        self._hold_said(B, by=C)
        self.assertEqual(self.holds.get(B), "untrusted", self.holds)
        self.assertNotIn(B, self.published, self.err)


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

    def test_a_dependent_of_one_with_nothing_to_publish(self) -> None:
        # A's builder rewrote only B's brief: B reads PLANNED, so it has nothing to publish.
        # C's line gives no `pdca publish` for it: B's own line gives its step.
        self._bundle(A)
        sib = self._bundle(B)
        self._bundle(C, f"- **Depends on:** {B}\n")    # the next wave

        def rewrite() -> None:
            with (sib / "brief.md").open("a", encoding="utf-8") as f:
                f.write("Planted by another bundle's builder.\n")

        self._run([A, B, C], build=self._builder(rewrite))
        self._refused_naming(B)
        self._held(B, step="flow")
        name = _name(C)
        self.assertNotIn(name, self.spawned, f"{name}'s Do ran\n{self.err}")
        self.assertNotIn(C, self.published, self.err)
        line = self._hold_line(C)
        self.assertIn(_name(B), line)
        self.assertIn(UNTRUSTED, line)
        self.assertNotIn("pdca publish", line)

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

    def test_a_partner_whose_edge_the_builder_deleted_is_held_too(self) -> None:
        # B's own brief declares the edge, so the scheduler puts C one wave after B. A's
        # builder deletes that line: the live briefs no longer tie C to B, but the edge the
        # run set its waves by still does.
        edge = f"- **Conflicts with:** {C}\n"
        self._bundle(A)
        sib = self._bundle(B, edge)
        self._bundle(C)                                    # the next wave, by B's edge
        brief_md = sib / "brief.md"
        text = brief_md.read_text(encoding="utf-8")

        def delete_edge() -> None:
            brief_md.write_text(text.replace(edge, ""), encoding="utf-8")

        self._run([A, B, C], build=self._builder(delete_edge))
        self._refused_naming(B)
        self.assertNotIn(edge, brief_md.read_text(encoding="utf-8"))
        self._held(B, step="flow")
        name = _name(C)
        self.assertNotIn(name, self.spawned, f"{name}'s Do ran\n{self.err}")
        self.assertNotIn(C, self.published, self.err)
        self.assertEqual(state.state(self.cfg.bundle(C)), state.PLANNED, self.err)
        line = self._hold_line(C)
        self.assertIn(f"`Conflicts with` {_name(B)}", line)
        self.assertIn(UNTRUSTED, line)
        # B reads PLANNED: it has nothing to publish, so C's line gives no `pdca publish` for
        # it. B's own line gives its step.
        self.assertNotIn("pdca publish", line)


# --------------------------------------------------------------------------------------
# A's builder makes B read as an accepted split: COMPLETE, with a `split` close marker and a
# split record naming bundle 4, which waits PLANNED outside the run. No child is adopted on
# the say-so of B's files: 4 is not driven, so this run neither builds nor publishes it.
# --------------------------------------------------------------------------------------
class NoChildAdoptedFromIt(_Run):

    def test_a_split_record_planted_in_it_adopts_nothing(self) -> None:
        child = "4"
        self._bundle(A)
        sib = self._bundle(B)
        self._bundle(child)          # not in the run: only the planted record names it

        def as_split() -> None:
            _forge(sib)
            (sib / state.CLOSE_MARKER).write_text(f"{flow.SPLIT_DISPOSITION}\n",
                                                  encoding="utf-8")
            (sib / split.LINEAGE).write_text(
                json.dumps({"version": split.LINEAGE_VERSION, "children": [child]}),
                encoding="utf-8")

        self._run([A, B], build=self._builder(as_split))
        self._refused_naming(B)
        self.assertEqual(state.state(sib), state.COMPLETE, self.err)
        self._held(B)
        self.assertNotIn(_name(child), self.spawned, f"{_name(child)} was driven\n{self.err}")
        self.assertNotIn("adopted children", self.err)
        self.assertEqual(state.state(self.cfg.bundle(child)), state.PLANNED, self.err)
        # Nor does the end-of-run report of split children left in flight send the human to
        # drive what that record names.
        self.assertNotIn("left in-flight", self.err)
        self.assertNotIn(f"pdca flow {child}", self.err)

    def test_a_seed_parent_it_named_sends_no_one_to_its_children(self) -> None:
        # P was split before the run, its child 6 already finished: an id of the run, so a
        # seed, examined (nothing to adopt) before any Do. A's builder then adds 8, which
        # waits PLANNED outside the run, to P's split record. P is no bundle the run drives,
        # so nothing holds it; the end-of-run report must still not read that record.
        parent, done, planted = "5", "6", "8"
        self._bundle(A)
        p = self._bundle(parent)
        _forge(self._bundle(done))
        _as_split(p, [done])
        self._bundle(planted)

        def add_child() -> None:
            (p / split.LINEAGE).write_text(
                json.dumps({"version": split.LINEAGE_VERSION, "children": [done, planted]}),
                encoding="utf-8")

        self._run([A, parent], build=self._builder(add_child))
        self._refused_naming(parent)
        self.assertNotIn(_name(planted), self.spawned, self.err)
        self.assertEqual(state.state(self.cfg.bundle(planted)), state.PLANNED, self.err)
        self.assertNotIn("left in-flight", self.err)
        self.assertNotIn(f"pdca flow {planted}", self.err)


# --------------------------------------------------------------------------------------
# A split CHILD named: P, a bundle of the run, splits while the run holds it (from another
# shell, say), into 6. A's builder makes 6 read as a split of its own, its record naming 7,
# which waits PLANNED outside the run. 6 is not adopted and not walked through, so 7 is not
# adopted either; the run writes nothing in 6, and gives no step for 7. 6 is named on stderr
# where it is left out and in the end-of-run report, each time to be checked by hand first.
# --------------------------------------------------------------------------------------
class NoChildAdoptedThatItNamed(_Run):

    def test_a_named_child_is_not_adopted_or_walked_through(self) -> None:
        parent, child, grandchild = "5", "6", "7"
        self._bundle(A)
        p = self._bundle(parent)
        kid = self._bundle(child)            # PLANNED, as a split leaves its child
        self._bundle(grandchild)             # not in the run: only a planted record names it
        left_as: dict[str, bytes] = {}

        def forge_split() -> None:
            _as_split(kid, [grandchild])
            left_as.update(_tree(kid))

        self._run([A, parent], build=self._builder(forge_split),
                  before=lambda: _as_split(p, [child]))
        self._refused_naming(child)
        self.assertEqual(_tree(kid), left_as, f"the run wrote in {_name(child)}\n{self.err}")
        for iid in (child, grandchild):
            name = _name(iid)
            self.assertNotIn(name, self.spawned, f"{name} was driven\n{self.err}")
            self.assertNotIn(name, self.planned, f"{name} was planned\n{self.err}")
            self.assertNotIn(iid, self.published, f"{name} was published\n{self.err}")
        self.assertEqual(state.state(self.cfg.bundle(grandchild)), state.PLANNED, self.err)
        self.assertNotIn("adopted children", self.err)
        # Nothing the run printed names 7: no adoption, and no step to drive it.
        self.assertNotIn(_name(grandchild), self.err)
        self.assertNotIn(f"pdca flow {grandchild}", self.err)
        self.assertNotIn("left in-flight", self.err)
        # 6 is named where adoption leaves it out, and again at the end of the run.
        for start in (f"flow: {_name(child)} — child of {_name(parent)} NOT adopted",
                      f"flow: {_name(parent)} split; this run did not drive its child "
                      f"{_name(child)}"):
            lines = [ln for ln in self.err.splitlines() if ln.startswith(start)]
            self.assertEqual(len(lines), 1, f"want one line `{start}`\n{self.err}")
            self.assertIn(f"Do of {_name(A)}", lines[0])
            self.assertIn(UNTRUSTED, lines[0])
            self.assertIn("by hand", lines[0])


# --------------------------------------------------------------------------------------
# A named bundle has no say in another bundle's accept. Stack mode, publishing for real, in
# a wave the fold runs after (4 `Conflicts with` A, so it is the next wave): an accept is
# refused when its change would conflict with an accepted bundle of its wave (#782). A's
# builder plants into B a patch that adds the file D's own patch adds, and makes B read
# COMPLETE. D, built cleanly, is accepted all the same, with no same-wave row: B is no
# accepted sibling.
# --------------------------------------------------------------------------------------
class NoSayInAnAccept(_Run):

    def test_it_refuses_no_accept_of_its_wave(self) -> None:
        D, E = C, "4"
        self.cfg.publisher = LeafConfig(mode="command", argv=["local-publish"])
        self._bundle(A)
        sib = self._bundle(B)
        d = self._bundle(D)
        self._bundle(E, f"- **Conflicts with:** {A}\n")

        def plant() -> None:
            (sib / "patch.diff").write_text(
                "diff --git a/new.txt b/new.txt\nnew file mode 100644\n--- /dev/null\n"
                "+++ b/new.txt\n@@ -0,0 +1 @@\n+y\n", encoding="utf-8")
            (sib / "check-gates.json").write_text(GATES_PASS, encoding="utf-8")
            (sib / "SUMMARY.md").write_text(ACCEPTED, encoding="utf-8")

        self._run([A, B, D, E], build=self._builder(plant, ok=(D,)))
        self._refused_naming(B)
        self._held(B)
        self.assertEqual(state.state(d), state.COMPLETE, self.err)
        self.assertIn(D, self.published, self.err)
        self.assertNotIn(f"flow: {_name(D)} — cannot accept", self.err)
        self.assertNotIn("same-wave", (d / "SUMMARY.md").read_text(encoding="utf-8"))
        self.assertFalse((d / state.SAME_WAVE_REFUSAL).exists(), self.err)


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

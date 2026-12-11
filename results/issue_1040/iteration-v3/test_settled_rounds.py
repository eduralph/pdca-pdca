"""Settled-round gate rows (issue #1040; stdlib unittest, offline).

A ``[[gates.checks]]`` row may declare ``rounds = "settled"``. Inside a flow that may
auto-iterate, a Check records it ``pending`` instead of running it on a round the loop
rebuilds, and the round the loop hands to the human runs it exactly once, on that round's
own tree, before that round's SUMMARY is final. Until it has run, accept is refused, and
ticking §6 does not waive that.

Driven through the entry points the product uses: ``flow._drive_wave`` (the path
``pdca flow <id>`` takes through ``flow.flow_ids``), ``flow.flow`` (the single-bundle loop),
``driver.run_issue`` (``pdca run``), and ``flow.accept_blockers`` / ``cli._signoff`` /
``flow._apply_decision`` (the accept paths). Stub leaves; the gate rows are real shell
commands that count their own runs in a file.

New production names are reached as module attributes at call time, never imported at module
top, and the new result, schedule and marker are spelled as literals (``"pending"``,
``"settled"``, ``"check-settle.inprogress"``): with the production change reverted, an import
error would read as "the module never loaded" (run-verify's 77), not as the red leg.
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import subprocess as sp
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from pdca_harness import (assemble, autoiterate, cli, drive_claim, driver, flow, gates, leaves,
                          queue, signoff, state, worktree)
from pdca_harness.config import Config, LeafConfig

TODAY = "2026-12-11"
PENDING = "pending"                    # the new gate result
MARKER = "check-settle.inprogress"     # the settled round's resume marker, named by the brief
SETTLED_ID = "T3-slow"
_CLEAN_REVIEW = "All advisory items PASS.\n"
_AGENTS = Path(__file__).resolve().parents[1] / "agents"

# Red until two rounds are archived, green from round 3. Keyed on the round, not on the
# number of invocations, so #371's confirm re-run of a red gating row cannot shift it.
_RED_UNTIL_ROUND_3 = 'test -d "$PDCA_BUNDLE/iteration-v2"'


def _config(root: Path) -> Config:
    cfg = Config(
        root=root,
        bundle_root=root / "results",
        process_dir=root / "process",
        templates_dir=root / "templates",
        default_branch="main",
        tracker_system="github",
        tracker_url="",
        issue_id_example="#1",
        builder=LeafConfig(mode="stub", family="claude"),
        reviewer=LeafConfig(mode="stub", family="codex"),
        planner=LeafConfig(mode="stub", family="claude", interactive=True),
        signoff=LeafConfig(mode="stub", family="claude", interactive=True),
        publisher=LeafConfig(mode="stub", family="claude", interactive=True),
        act=LeafConfig(mode="stub", family="claude", interactive=True),
        auto_iterate=True,
        max_auto_iters=3,
        base_remote="origin",
        # Hermetic: an absent toy target, so the gates run in place (no worktree).
        repo_checkouts={"example-org/example-repo": str(root / "example-repo")},
    )
    # The size backstop off, as test_autoiterate.py:619 does: at 2 rounds it would stop the
    # loop for a different reason than the one under test.
    cfg.size_signal = {"rounds": 0}
    return cfg


def _gating(cmd: str) -> dict:
    return {"id": "C4-verify", "tier": "C4", "label": "verify", "scope": "bundle",
            "gating": True, "cmd": cmd}


def _settled(counter: Path, *, tail: str = "", rounds: str = "settled", gating: bool = False,
             rid: str = SETTLED_ID, tier: str = "T3") -> dict:
    """A row that appends one line to ``counter`` per run, then runs ``tail``."""
    return {"id": rid, "tier": tier, "label": "slow suite", "scope": "bundle",
            "gating": gating, "rounds": rounds, "cmd": f'echo run >> "{counter}"{tail}'}


def _count(p: Path) -> int:
    return len(p.read_text(encoding="utf-8").splitlines()) if p.exists() else 0


def _json(p: Path) -> dict | None:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _text(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p.exists() else ""


def _row(record: dict | None, rid: str) -> dict:
    rows = [r for r in (record or {}).get("rows", []) if r.get("rule_id") == rid]
    assert len(rows) == 1, f"expected one {rid} row, got {rows}"
    return rows[0]


def _pending(d: Path) -> list[str]:
    """The rule ids ``d``'s check-gates.json records ``pending``."""
    return [r.get("rule_id") for r in (_json(d / "check-gates.json") or {}).get("rows", [])
            if r.get("result") == PENDING]


def _section6(d: Path) -> str:
    """The §6 assembly wrote: the section under the LAST `## 6. NEEDS-HUMAN` heading."""
    return _text(d / "SUMMARY.md").rsplit("## 6. NEEDS-HUMAN", 1)[-1].split("\n## ", 1)[0]


def _tick_all(d: Path) -> None:
    summ = d / "SUMMARY.md"
    summ.write_text(summ.read_text(encoding="utf-8").replace("- [ ]", "- [x]"),
                    encoding="utf-8")


@contextlib.contextmanager
def _quiet():
    with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
        yield


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cfg = _config(self.tmp)
        self.counter = self.tmp / "settled.count"
        self.reviews: list[int] = []     # the settled row's run count, at each review
        self.offered: list[dict] = []    # what each sign-off session was handed

    def _bundle(self, iid: str, brief_body: str = "- **Slug:** settled\n") -> Path:
        d = self.cfg.bundle(iid)
        d.mkdir(parents=True)
        (d / "brief.md").write_text(brief_body, encoding="utf-8")
        self.assertEqual(state.state(d), state.PLANNED)
        return d

    def _review(self, d: Path, cfg: Config) -> None:
        self.reviews.append(_count(self.counter))
        (d / "check-review.md").write_text(_CLEAN_REVIEW, encoding="utf-8")

    def _accept(self, d: Path) -> None:
        """A human at sign-off: what they were handed is kept; they clear §6 and accept."""
        self.offered.append({"name": d.name, "gates": _json(d / "check-gates.json"),
                             "summary": _text(d / "SUMMARY.md")})
        _tick_all(d)
        (d / leaves.SIGNOFF_DECISION).write_text("accept\n", encoding="utf-8")

    def _signoff_batch(self, cfg: Config, bundles: list[Path]) -> None:
        for b in bundles:
            self._accept(b)

    def _signoff_one(self, d: Path, cfg: Config) -> None:
        self._accept(d)

    def _wave(self, d: Path, *, max_passes: int = 8, review=None) -> str:
        """Drive ``d`` as `pdca flow <id>` does (``flow._drive_wave``); return its stderr."""
        buf = io.StringIO()
        with mock.patch.object(leaves, "run_review", review or self._review), \
             mock.patch.object(leaves, "run_signoff_batch", self._signoff_batch), \
             redirect_stderr(buf), redirect_stdout(io.StringIO()):
            flow._drive_wave(self.cfg, [d], by="t", today=TODAY, max_passes=max_passes)
        return buf.getvalue()

    def _single(self, iid: str) -> str:
        """Drive the single-bundle loop, ``flow.flow``; return its stderr."""
        buf = io.StringIO()
        with mock.patch.object(leaves, "run_review", self._review), \
             mock.patch.object(leaves, "run_signoff", self._signoff_one), \
             redirect_stderr(buf), redirect_stdout(io.StringIO()):
            flow.flow(self.cfg, iid, today=TODAY, do_publish=False)
        return buf.getvalue()

    def _pdca_run(self, d: Path) -> str:
        """``pdca run <id>``: ``driver.run_issue`` outside any flow; return the final state."""
        with mock.patch.object(leaves, "run_review", self._review), _quiet():
            return driver.run_issue(d, self.cfg)

    def _stopped_in_pass_b(self, iid: str, *, tail: str = "") -> Path:
        """A bundle a wave left with its settled round cut short WHILE ITS ROW RAN (a ^C in
        the slow row): AWAITING_SIGNOFF, the row still ``pending``, the marker present."""
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter, tail=tail)]
        d = self._bundle(iid)
        real = gates._run_one

        def run_one(chk, *a, **kw):
            if chk.get("id") == SETTLED_ID:
                raise KeyboardInterrupt
            return real(chk, *a, **kw)

        with mock.patch.object(gates, "_run_one", run_one), \
             self.assertRaises(KeyboardInterrupt):
            self._wave(d)
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)
        self.assertTrue((d / MARKER).exists(), "no settled-round marker")
        self.assertEqual(_pending(d), [SETTLED_ID])
        return d

    def _stopped_after_the_splice(self, iid: str) -> Path:
        """A bundle whose settled round died AFTER its row ran and was spliced in, before
        SUMMARY.md was re-assembled: AWAITING_SIGNOFF, no row pending, the marker present."""
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter)]
        d = self._bundle(iid)
        real = driver._size_backstop

        def backstop(dd: Path, cfg: Config) -> None:
            if _count(self.counter) >= 1:      # Pass B's re-measure: its row has run
                raise KeyboardInterrupt
            real(dd, cfg)

        with mock.patch.object(driver, "_size_backstop", backstop), \
             self.assertRaises(KeyboardInterrupt):
            self._wave(d)
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)
        self.assertTrue((d / MARKER).exists(), "no settled-round marker")
        return d


class SettledRowRunsOncePerHandover(_Base):
    """The success criterion: a gating row red on rounds 1 and 2 and green on round 3,
    beside an advisory row declared ``rounds = "settled"``."""

    def _scenario(self, iid: str) -> Path:
        self.cfg.gates_checks = [_gating(_RED_UNTIL_ROUND_3), _settled(self.counter)]
        return self._bundle(iid)

    def _assert_one_run_on_the_round_handed_over(self, d: Path) -> None:
        self.assertEqual(autoiterate.count(d), 2)         # it auto-iterated twice …
        self.assertEqual(_count(self.counter), 1)         # (a) … and the row ran once
        # (b) each rebuilt round recorded it pending, with a reason: never pass, never the
        # #401 `deferred`.
        for n in (1, 2):
            row = _row(_json(d / f"iteration-v{n}" / "check-gates.json"), SETTLED_ID)
            self.assertEqual(row["result"], PENDING, f"iteration-v{n}")
            self.assertTrue(row["path_line"].strip(), f"iteration-v{n}: no reason given")
        # (c) what the human was handed holds no pending row, in the record or the SUMMARY.
        self.assertEqual([o["name"] for o in self.offered], [d.name])
        handed = self.offered[0]
        self.assertEqual([r["rule_id"] for r in handed["gates"]["rows"]
                          if r["result"] == PENDING], [])
        self.assertEqual(_row(handed["gates"], SETTLED_ID)["result"], "pass")
        self.assertNotIn(f": {PENDING} —", handed["summary"])
        self.assertNotIn("NEVER RAN", handed["summary"])
        self.assertEqual(self.reviews, [0, 0, 0])         # a green settled row: no re-review
        self.assertFalse((d / MARKER).exists())
        self.assertEqual(state.state(d), state.COMPLETE)  # …and it could be accepted

    def test_a_the_wave_runs_the_settled_row_once_on_the_round_handed_over(self) -> None:
        d = self._scenario("WAVE")
        self._wave(d)
        self._assert_one_run_on_the_round_handed_over(d)

    def test_a_prime_the_single_bundle_loop_runs_it_once_too(self) -> None:
        # Rounds 2 and 3 are Checked inside `_apply_decision → driver.run_issue`, so a
        # deferral set only around the first Check reads 3 here.
        d = self._scenario("SINGLE")
        self._single("SINGLE")
        self._assert_one_run_on_the_round_handed_over(d)


class PdcaRunNeverDefers(_Base):
    def test_e_run_issue_with_auto_iterate_on_runs_the_row_in_the_check_itself(self) -> None:
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter)]
        self.assertTrue(self.cfg.auto_iterate)   # as [driver].auto_iterate would set it
        d = self._bundle("RUN")
        self.assertEqual(self._pdca_run(d), state.AWAITING_SIGNOFF)
        self.assertEqual(_count(self.counter), 1)
        self.assertEqual(_pending(d), [])
        self.assertFalse((d / MARKER).exists())
        # The row had already run when the reviewer read the record: it was not deferred and
        # then settled by the backstop, which would also leave the counter at 1.
        self.assertEqual(self.reviews, [1])


class Rollup(unittest.TestCase):
    @staticmethod
    def _rows(*specs: tuple[str, str, bool]) -> list[dict]:
        return [{"check": f"{tier} row", "result": result, "oracle": "o",
                 "rule_id": f"{tier}-{i}", "path_line": "", "gating": gating, "element": tier}
                for i, (tier, result, gating) in enumerate(specs)]

    def test_f_a_gating_pending_row_rolls_up_as_unverifiable(self) -> None:
        out = gates._finalize(self._rows(("C4", "pass", True), ("T3", PENDING, True)),
                              name="x", write_to=None)
        self.assertEqual(out["overall"], "unverifiable")
        # …and the matrix shows it as not run, never as a pass or a fail.
        self.assertIn("NOT RUN — scheduled for the settled round", gates.render_md(out))

    def test_f_an_advisory_pending_row_leaves_overall_unchanged(self) -> None:
        for other in ("pass", "fail", "unverifiable"):
            out = gates._finalize(self._rows(("C4", other, True), ("T3", PENDING, False)),
                                  name="x", write_to=None)
            self.assertEqual(out["overall"], other)

    def test_f_a_gating_fail_still_outranks_a_gating_pending_row(self) -> None:
        out = gates._finalize(self._rows(("C4", "fail", True), ("T3", PENDING, True)),
                              name="x", write_to=None)
        self.assertEqual(out["overall"], "fail")


class FailClosedDeclaration(_Base):
    def test_g_a_misspelt_schedule_runs_every_round_and_names_the_row(self) -> None:
        self.cfg.gates_checks = [_gating(_RED_UNTIL_ROUND_3),
                                 _settled(self.counter, rounds="setled")]
        d = self._bundle("TYPO")
        err = self._wave(d)
        self.assertEqual(_count(self.counter), 3)
        self.assertTrue(any(SETTLED_ID in ln and "setled" in ln for ln in err.splitlines()),
                        err)

    def test_a_settled_row_the_round_cannot_key_runs_every_round(self) -> None:
        # The splice keys on the row's id, so a settled row with none, or one another
        # configured row shares, is run as "every", with a warning naming it.
        dup, anon = self.tmp / "dup.count", self.tmp / "anon.count"
        self.cfg.gates_checks = [
            _gating(_RED_UNTIL_ROUND_3),
            _settled(dup, rid="T3-dup"),
            _settled(self.tmp / "twin.count", rid="T3-dup", rounds="every", tier="T2"),
            _settled(anon, rid=""),
        ]
        d = self._bundle("UNKEYED")
        err = self._wave(d).splitlines()
        self.assertEqual((_count(dup), _count(anon)), (3, 3))
        self.assertTrue(any("T3-dup" in ln and "settled" in ln for ln in err), err)
        self.assertTrue(any("(no id)" in ln and "settled" in ln for ln in err), err)


class UnwaivableRefusal(_Base):
    def test_d_a_pending_row_refuses_accept_whatever_section_6_says(self) -> None:
        d = self._stopped_in_pass_b("UNWAIVE")
        six = _section6(d)
        self.assertTrue(any("NEVER RAN" in ln and SETTLED_ID in ln for ln in six.splitlines()),
                        six)
        _tick_all(d)
        self.assertEqual(signoff.open_needs_human(d / "SUMMARY.md"), [])   # every row ticked
        blockers = flow.accept_blockers(d)
        self.assertTrue(any(SETTLED_ID in b for b in blockers), blockers)
        # Both accept paths take that read: `pdca signoff --accept` …
        args = SimpleNamespace(issue_id="UNWAIVE", accept=True, iterate_do=False,
                               iterate_plan=False, discontinue=False, by="t", delta="")
        with _quiet():
            self.assertEqual(cli._signoff(self.cfg, args), 1)
        # … and a flow applying a recorded accept.
        (d / leaves.SIGNOFF_DECISION).write_text("accept\n", encoding="utf-8")
        with _quiet():
            outcome = flow._apply_decision(self.cfg, d, by="t", today=TODAY, apply_now=False)
        self.assertEqual(outcome, "blocked")
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)

    def test_d_an_unfinished_settled_round_refuses_accept_with_no_row_pending(self) -> None:
        # The rows ran and were spliced; the run died before it re-assembled (see h2).
        d = self._stopped_after_the_splice("UNFIN")
        self.assertEqual(_pending(d), [])
        _tick_all(d)
        self.assertEqual(signoff.open_needs_human(d / "SUMMARY.md"), [])
        self.assertTrue(flow.accept_blockers(d))

    def test_an_unreadable_record_refuses_accept_too(self) -> None:
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter)]
        d = self._bundle("UNREAD")
        self._pdca_run(d)
        _tick_all(d)
        self.assertEqual(flow.accept_blockers(d), [])     # settled and cleared: it accepts
        (d / MARKER).write_text("{}\n", encoding="utf-8")
        self.assertTrue(flow.accept_blockers(d))          # an unfinished round refuses
        (d / "check-gates.json").write_text('{"rows": [', encoding="utf-8")
        blockers = flow.accept_blockers(d)
        self.assertTrue(any("check-gates.json" in b for b in blockers), blockers)
        self.assertEqual(self._pdca_run(d), state.AWAITING_SIGNOFF)   # no crash; still held
        self.assertTrue(flow.accept_blockers(d))


class Resume(_Base):
    def test_h1_rows_still_pending_are_run_by_pdca_run(self) -> None:
        self.assertIn(MARKER, state.DOWNSTREAM_OF_BRIEF)   # an iterate archives it
        d = self._stopped_in_pass_b("H1")
        self.assertEqual(_count(self.counter), 0)
        self.assertEqual(self._pdca_run(d), state.AWAITING_SIGNOFF)
        self.assertEqual(_count(self.counter), 1)
        self.assertEqual(_pending(d), [])
        self.assertFalse((d / MARKER).exists())
        self.assertNotIn("NEVER RAN", _text(d / "SUMMARY.md"))
        _tick_all(d)
        self.assertEqual(flow.accept_blockers(d), [])

    def test_h2_rows_already_spliced_are_not_run_again(self) -> None:
        self.assertIn(MARKER, state.DOWNSTREAM_OF_BRIEF)
        d = self._stopped_after_the_splice("H2")
        self.assertEqual(_pending(d), [])
        self.assertEqual(_count(self.counter), 1)
        self.assertIn("NEVER RAN", _text(d / "SUMMARY.md"))   # still the round's first SUMMARY
        self.assertEqual(self._pdca_run(d), state.AWAITING_SIGNOFF)
        self.assertEqual(_count(self.counter), 1)                # not run again …
        self.assertNotIn("NEVER RAN", _text(d / "SUMMARY.md"))   # … but re-assembled
        self.assertFalse((d / MARKER).exists())
        self.assertEqual(_row(_json(d / "check-gates.json"), SETTLED_ID)["result"], "pass")

    def test_a_resume_re_runs_the_reviewer_the_death_cut_off(self) -> None:
        # The settled row failed; the run died in the reviewer's re-run on that evidence.
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter, tail="; false")]
        d = self._bundle("REREVIEW")

        def dying_review(dd: Path, cfg: Config) -> None:
            self._review(dd, cfg)
            if len(self.reviews) == 2:
                raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            self._wave(d, review=dying_review)
        self.assertEqual(_pending(d), [])
        self.assertEqual(self._pdca_run(d), state.AWAITING_SIGNOFF)
        self.assertEqual(self.reviews, [0, 1, 1])    # read again on resume, row not re-run
        self.assertFalse((d / MARKER).exists())

    def test_a_stop_between_the_record_and_its_matrix_is_re_rendered(self) -> None:
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter, tail="; false")]
        d = self._bundle("MDSTOP")
        real = gates.render_md
        died: list[bool] = []

        def render(result: dict) -> str:
            rows = [r for r in result["rows"] if r.get("rule_id") == SETTLED_ID]
            if rows and rows[0]["result"] != PENDING and not died:
                died.append(True)            # after the JSON write, before the Markdown one
                raise KeyboardInterrupt
            return real(result)

        with mock.patch.object(gates, "render_md", render), \
             self.assertRaises(KeyboardInterrupt):
            self._wave(d)
        self.assertEqual(_pending(d), [])                       # the record holds the row …
        self.assertIn("NOT RUN", _text(d / "check-gates.md"))   # … its matrix does not yet
        self.assertEqual(self._pdca_run(d), state.AWAITING_SIGNOFF)
        md = _text(d / "check-gates.md")
        self.assertNotIn("NOT RUN", md)
        self.assertTrue(any(SETTLED_ID in ln and "| fail |" in ln for ln in md.splitlines()), md)
        self.assertEqual(self.reviews, [0, 1])                  # the reviewer read the fail
        self.assertFalse((d / MARKER).exists())

    def test_a_pending_row_no_longer_configured_resolves_unverifiable(self) -> None:
        d = self._stopped_in_pass_b("GONE")
        self.cfg.gates_checks = [_gating("true")]               # removed before the resume
        self._pdca_run(d)
        row = _row(_json(d / "check-gates.json"), SETTLED_ID)
        self.assertEqual(row["result"], "unverifiable")
        self.assertIn("no longer configured", row["path_line"])
        self.assertEqual(_pending(d), [])
        self.assertFalse((d / MARKER).exists())

    def test_a_pending_row_whose_target_no_longer_applies_records_none(self) -> None:
        self.cfg.gate_target_match = {"core": "no-such-target"}
        self.cfg.gate_target_default = "core"
        d = self._stopped_in_pass_b("SKIP")
        self.cfg.gates_checks[1] = {**self.cfg.gates_checks[1], "target": "addon"}
        self._pdca_run(d)
        row = _row(_json(d / "check-gates.json"), SETTLED_ID)
        self.assertEqual(row["result"], "none")
        self.assertIn("skipped", row["path_line"])
        self.assertEqual(_count(self.counter), 0)
        self.assertFalse((d / MARKER).exists())

    def test_a_tree_pass_b_cannot_reconstruct_splices_the_mismatch_row(self) -> None:
        d = self._stopped_in_pass_b("BUSY")

        def busy(dd: Path, cfg: Config, hold=None):
            raise worktree.WorktreeError(f"{dd.name}: the lane is busy (another gate run)")

        with mock.patch.object(worktree, "for_gate", busy):
            self._pdca_run(d)
        rec = _json(d / "check-gates.json")
        self.assertEqual(_row(rec, SETTLED_ID)["result"], "unverifiable")
        self.assertEqual(_row(rec, "worktree-mismatch")["result"], "fail")
        self.assertTrue(_row(rec, "worktree-mismatch")["gating"])
        self.assertEqual(rec["overall"], "fail")
        self.assertEqual(_count(self.counter), 0)
        self.assertEqual(_pending(d), [])
        self.assertFalse((d / MARKER).exists())

    def test_pdca_run_leaves_a_round_a_live_flow_holds_to_that_flow(self) -> None:
        d = self._stopped_in_pass_b("CLAIMED")
        with drive_claim.run(self.cfg) as live:                 # a live `pdca flow` run
            self.assertIsNone(live.take(d))
            self._pdca_run(d)
            self.assertEqual(_count(self.counter), 0)           # no second Pass B beside it
            self.assertTrue((d / MARKER).exists())              # nor its marker removed
            self.assertEqual(_pending(d), [SETTLED_ID])
        self._pdca_run(d)                                       # that run has ended
        self.assertEqual(_count(self.counter), 1)
        self.assertFalse((d / MARKER).exists())

    def test_a_death_after_the_final_assembly_is_resumed_not_held(self) -> None:
        # The round re-assembled SUMMARY.md, then died before removing its marker. What
        # SUMMARY.md now holds is the harness's own output, not a human's edit to keep.
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter)]
        d = self._bundle("LATE")
        real = Path.unlink

        def unlink(p: Path, *a, **kw):
            if p.name == MARKER:
                raise KeyboardInterrupt
            return real(p, *a, **kw)

        with mock.patch.object(Path, "unlink", unlink), self.assertRaises(KeyboardInterrupt):
            self._wave(d)
        self.assertTrue((d / MARKER).exists())
        self.assertEqual(self.offered, [])
        self._wave(d)                                           # a later flow finishes it
        self.assertEqual([o["name"] for o in self.offered], [d.name])
        self.assertFalse((d / MARKER).exists())
        self.assertEqual(_count(self.counter), 1)
        self.assertEqual(state.state(d), state.COMPLETE)

    def test_a_death_right_after_the_final_assembly_returns_is_resumed_not_held(self) -> None:
        # The round's last write is its re-assembled SUMMARY.md. A death the moment that write
        # returns, before anything else is recorded, leaves the harness's own SUMMARY.md: no
        # human edit, so a later flow finishes the round instead of holding it.
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter)]
        d = self._bundle("ASSEMBLED")
        real = assemble.assemble_summary

        def assemble_then_die(dd: Path, cfg: Config, **kw) -> None:
            real(dd, cfg, **kw)
            if kw.get("settling"):
                raise KeyboardInterrupt

        with mock.patch.object(assemble, "assemble_summary", assemble_then_die), \
             self.assertRaises(KeyboardInterrupt):
            self._wave(d)
        self.assertNotIn("NEVER RAN", _text(d / "SUMMARY.md"))   # the final SUMMARY landed …
        self.assertTrue((d / MARKER).exists())                    # … the marker is still there
        self.assertEqual(self.offered, [])
        self._wave(d)                                             # a later flow finishes it
        self.assertEqual([o["name"] for o in self.offered], [d.name])
        self.assertFalse((d / MARKER).exists())
        self.assertEqual(_count(self.counter), 1)
        self.assertEqual(state.state(d), state.COMPLETE)

    def test_a_final_summary_torn_mid_write_is_redone_not_held(self) -> None:
        # The final SUMMARY.md write fails half-way (a full disk). What it leaves is the
        # round's own Pass A SUMMARY.md, not a torn one a resume would have to keep as a
        # human's edit, so a later flow writes it again and hands the round over.
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter)]
        d = self._bundle("TORNSUMM")
        real = Path.write_text
        torn: list[str] = []

        def tearing(p: Path, text: str, *a, **kw):
            if (p.name.lstrip(".").startswith("SUMMARY.md") and _count(self.counter) == 1
                    and not torn):                 # the final write: its row has run
                torn.append(p.name)
                real(p, text[: len(text) // 2], *a, **kw)
                raise OSError("No space left on device")
            return real(p, text, *a, **kw)

        with mock.patch.object(Path, "write_text", tearing):
            self._wave(d, max_passes=1)
        self.assertTrue(torn, "the final SUMMARY.md write was never reached")
        self.assertEqual(self.offered, [])
        self.assertTrue((d / MARKER).exists())
        self._wave(d)                                             # a later flow finishes it
        self.assertEqual([o["name"] for o in self.offered], [d.name])
        self.assertNotIn("NEVER RAN", self.offered[0]["summary"])
        self.assertFalse((d / MARKER).exists())
        self.assertEqual(_count(self.counter), 1)
        self.assertEqual(state.state(d), state.COMPLETE)

    def test_a_resume_does_not_pay_again_for_a_review_that_finished(self) -> None:
        # The settled row failed, so the reviewer re-read the evidence. It finished (it closed
        # its review with the completion trailer), and the run died before recording that.
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter, tail="; false")]
        d = self._bundle("REVIEWED")

        def closing_review(dd: Path, cfg: Config) -> None:
            self.reviews.append(_count(self.counter))
            (dd / "check-review.md").write_text(
                f"Review {len(self.reviews)}: all PASS.\n\n{assemble.LEAF_COMPLETE_TRAILER}\n",
                encoding="utf-8")
            if len(self.reviews) == 2:          # Pass B's re-review returned; then the death
                raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            self._wave(d, review=closing_review)
        self.assertEqual(self.reviews, [0, 1])
        with mock.patch.object(leaves, "run_review", closing_review), _quiet():
            self.assertEqual(driver.run_issue(d, self.cfg), state.AWAITING_SIGNOFF)
        self.assertEqual(self.reviews, [0, 1])                 # not paid for again …
        self.assertIn("Review 2", _text(d / "SUMMARY.md"))     # … and it is the one handed over
        self.assertFalse((d / MARKER).exists())
        self.assertEqual(_count(self.counter), 1)


class ReviewerReadsTheSettledEvidence(_Base):
    def test_i_a_failing_settled_row_re_runs_the_reviewer_once_after_pass_b(self) -> None:
        self.cfg.gates_checks = [_gating(_RED_UNTIL_ROUND_3),
                                 _settled(self.counter, tail="; false")]
        d = self._bundle("REREV")
        self._wave(d)
        self.assertEqual(self.reviews, [0, 0, 0, 1])
        self.assertEqual(_row(self.offered[-1]["gates"], SETTLED_ID)["result"], "fail")

    def test_i_a_passing_settled_row_does_not(self) -> None:
        self.cfg.gates_checks = [_gating(_RED_UNTIL_ROUND_3), _settled(self.counter)]
        d = self._bundle("NOREREV")
        self._wave(d)
        self.assertEqual(self.reviews, [0, 0, 0])

    def test_a_settled_gating_fail_is_re_decided_and_rebuilt_within_budget(self) -> None:
        # A gating settled row red on round 1 (confirmed once: two runs), green on round 2.
        self.cfg.gates_checks = [
            _gating("true"),
            _settled(self.counter, gating=True, tail='; test -d "$PDCA_BUNDLE/iteration-v1"')]
        d = self._bundle("REDECIDE")
        self._wave(d)
        self.assertEqual(autoiterate.count(d), 1)
        # Round 1: Pass A review, then the re-review on Pass B's red; round 2: Pass A review.
        self.assertEqual(self.reviews, [0, 2, 2])
        v1 = _json(d / "iteration-v1" / "check-gates.json")
        self.assertEqual(_row(v1, SETTLED_ID)["result"], "fail")
        self.assertEqual(_row(self.offered[-1]["gates"], SETTLED_ID)["result"], "pass")
        self.assertEqual(state.state(d), state.COMPLETE)


class SignoffWaitsForTheSettledRound(_Base):
    """No sign-off session on a round whose settled round did not finish."""

    _EDIT = "<!-- a note the human wrote while the settled row ran -->"

    def _editing_row(self) -> dict:
        # The human edits SUMMARY.md while the row runs: on Pass B, SUMMARY.md exists. The
        # note comes from a file, so the row's command (which §4 shows) does not carry it.
        note = self.tmp / "note.txt"
        note.write_text(self._EDIT + "\n", encoding="utf-8")
        return _settled(self.counter, tail=f'; [ -f "$PDCA_BUNDLE/SUMMARY.md" ] && cat '
                                           f'"{note}" >> "$PDCA_BUNDLE/SUMMARY.md"; true')

    def test_a_pass_b_that_cannot_write_its_record_offers_no_signoff(self) -> None:
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter)]
        d = self._bundle("IOFAIL")
        real = gates._finalize

        def finalize(rows: list[dict], **kw) -> dict:
            if kw.get("write_to") is not None and not any(
                    r.get("result") == PENDING for r in rows):
                raise OSError("No space left on device")
            return real(rows, **kw)

        with mock.patch.object(gates, "_finalize", finalize):
            self._wave(d, max_passes=3)
        self.assertEqual(self.offered, [])
        self.assertEqual(_pending(d), [SETTLED_ID])
        self.assertTrue((d / MARKER).exists())
        self.assertTrue(any(SETTLED_ID in b for b in flow.accept_blockers(d)))
        self.assertEqual(self._pdca_run(d), state.AWAITING_SIGNOFF)   # once it can write
        self.assertEqual(_pending(d), [])
        self.assertFalse((d / MARKER).exists())

    def test_a_write_torn_mid_splice_leaves_the_record_readable(self) -> None:
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter)]
        d = self._bundle("TORN")
        real = Path.write_text

        def tearing(p: Path, text: str, *a, **kw):
            if p.name.lstrip(".").startswith("check-gates.json") \
                    and f'"result": "{PENDING}"' not in text:
                real(p, text[: len(text) // 2], *a, **kw)
                raise OSError("No space left on device")
            return real(p, text, *a, **kw)

        with mock.patch.object(Path, "write_text", tearing):
            self._wave(d, max_passes=3)
        rec = _json(d / "check-gates.json")
        self.assertIsNotNone(rec, "a torn write left check-gates.json unreadable")
        self.assertEqual(_pending(d), [SETTLED_ID])
        self.assertEqual(self.offered, [])
        self.assertEqual(self._pdca_run(d), state.AWAITING_SIGNOFF)
        self.assertEqual(_pending(d), [])
        self.assertFalse((d / MARKER).exists())

    def test_an_edit_during_pass_b_holds_the_wave_and_is_kept(self) -> None:
        self.cfg.gates_checks = [_gating("true"), self._editing_row()]
        d = self._bundle("HOLDW")
        self._wave(d)
        self.assertEqual(self.offered, [])
        self.assertIn(self._EDIT, _text(d / "SUMMARY.md"))
        self.assertTrue((d / MARKER).exists())
        self.assertEqual(_pending(d), [])                  # the fresh row is kept …
        _tick_all(d)
        self.assertTrue(flow.accept_blockers(d))           # … but accept waits for the human
        # A later flow, auto-iterate off, does not overwrite what the hold kept …
        self.cfg.auto_iterate = False
        self._single("HOLDW")
        self.assertEqual(self.offered, [])
        self.assertIn(self._EDIT, _text(d / "SUMMARY.md"))
        # … `pdca run`, the human's explicit choice, re-assembles over it.
        self.assertEqual(self._pdca_run(d), state.AWAITING_SIGNOFF)
        self.assertNotIn(self._EDIT, _text(d / "SUMMARY.md"))
        self.assertFalse((d / MARKER).exists())
        self.assertEqual(_count(self.counter), 1)

    def test_an_edit_during_pass_b_holds_the_single_bundle_loop(self) -> None:
        self.cfg.gates_checks = [_gating("true"), self._editing_row()]
        d = self._bundle("HOLDS")
        self._single("HOLDS")
        self.assertEqual(self.offered, [])
        self.assertIn(self._EDIT, _text(d / "SUMMARY.md"))
        self.assertTrue((d / MARKER).exists())

    def test_a_wave_resumed_after_the_splice_keeps_an_edit_made_meanwhile(self) -> None:
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter, tail="; false")]
        d = self._bundle("RESUMEW")

        def dying_review(dd: Path, cfg: Config) -> None:
            self._review(dd, cfg)
            if len(self.reviews) == 2:          # Pass B's re-review: the run dies here
                raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            self._wave(d, review=dying_review)
        self.assertEqual(_pending(d), [])
        summ = d / "SUMMARY.md"
        summ.write_text(_text(summ) + f"\n{self._EDIT}\n", encoding="utf-8")
        self._wave(d)                            # a later flow resumes the round
        self.assertEqual(self.offered, [])
        self.assertIn(self._EDIT, _text(summ))
        self.assertTrue((d / MARKER).exists())
        self.assertEqual(_count(self.counter), 1)

    def test_a_rebuild_that_crashes_after_pass_b_opens_no_signoff(self) -> None:
        # A gating settled row is red, so the re-decision after Pass B rebuilds the round, and
        # the rebuild's builder crashes. That crash is the rebuild's, not the settled round's:
        # it stops the single-bundle loop as a crash in the rebuild after Pass A does, and no
        # sign-off session opens on a bundle that has no SUMMARY.md.
        self.cfg.gates_checks = [_gating("true"),
                                 _settled(self.counter, gating=True, tail="; false")]
        d = self._bundle("CRASH")
        real = leaves.do_build
        builds: list[str] = []
        sessions: list[str] = []

        def build(dd: Path, cfg: Config) -> None:
            builds.append(state.state(dd))
            if len(builds) > 1:
                raise RuntimeError("the builder crashed")
            real(dd, cfg)

        def signoff_session(dd: Path, cfg: Config) -> None:
            sessions.append(state.state(dd))

        with mock.patch.object(leaves, "do_build", build), \
             mock.patch.object(leaves, "run_review", self._review), \
             mock.patch.object(leaves, "run_signoff", signoff_session), _quiet(), \
             self.assertRaises(RuntimeError):
            flow.flow(self.cfg, "CRASH", today=TODAY, do_publish=False)
        self.assertEqual(sessions, [])
        self.assertEqual(len(builds), 2)                     # the crash was the rebuild's
        self.assertEqual(self.reviews, [0, 2])               # after Pass B's red, re-read
        self.assertFalse(getattr(self.cfg, "in_flow", False))   # the span ended with it

    def test_a_re_decision_that_moves_summary_aside_opens_no_session_on_it(self) -> None:
        # The re-decision after a finished settled round returns the bundle to CHECKED, as an
        # unsignable SUMMARY.md moved aside does (`_repair_unsignable`). Nothing is left to
        # sign, so the single-bundle loop re-assembles it before it opens a session.
        self.cfg.gates_checks = [_gating("true"), _settled(self.counter)]
        d = self._bundle("ASIDE")
        real = flow._maybe_auto_iterate
        decided: list[int] = []      # the settled row's run count at each decision
        sessions: list[str] = []

        def decide(cfg: Config, dd: Path, **kw) -> bool:
            decided.append(_count(self.counter))
            if len(decided) == 2:                     # the re-decision after Pass B
                flow._quarantine_summary(dd, TODAY)   # SUMMARY.md moved aside → CHECKED
                return False
            return real(cfg, dd, **kw)

        def session(dd: Path, cfg: Config) -> None:
            sessions.append(state.state(dd))
            if (dd / "SUMMARY.md").exists():
                self._accept(dd)

        with mock.patch.object(flow, "_maybe_auto_iterate", decide), \
             mock.patch.object(leaves, "run_review", self._review), \
             mock.patch.object(leaves, "run_signoff", session), _quiet():
            flow.flow(self.cfg, "ASIDE", today=TODAY, do_publish=False)
        self.assertEqual(decided[:2], [0, 1])          # the second came after Pass B ran it
        self.assertEqual(sessions, [state.AWAITING_SIGNOFF])
        self.assertEqual(_count(self.counter), 1)
        self.assertEqual(state.state(d), state.COMPLETE)


class BothPassesAttestOneTree(_Base):
    """Real git: the base advances between the round's two passes, so its rows would attest
    two different trees. The settled row is not run, and the round is not handed over as
    green."""

    _BRIEF = ("- **Slug:** drift\n"
              "- **Repo + branch target:** example-org/example-repo @ main\n")
    _PATCH = ("diff --git a/file.txt b/file.txt\n--- a/file.txt\n+++ b/file.txt\n"
              "@@ -1 +1,2 @@\n base\n+fix\n")

    def setUp(self) -> None:
        super().setUp()
        self.origin = self.tmp / "origin.git"
        self.repo = self.tmp / "checkout"
        sp.run(["git", "init", "-q", "--bare", str(self.origin)], check=True)
        sp.run(["git", "clone", "-q", str(self.origin), str(self.repo)], check=True,
               capture_output=True)
        self._commit(self.repo, "file.txt", "base\n")
        self._git(self.repo, "branch", "-M", "main")
        self._git(self.repo, "push", "-q", "-u", "origin", "main")
        self.cfg.repo_checkouts = {"example-org/example-repo": str(self.repo)}
        self.cfg.max_auto_iters = 1

    @staticmethod
    def _git(repo: Path, *args: str) -> None:
        sp.run(["git", "-C", str(repo), *args], check=True, capture_output=True)

    def _commit(self, repo: Path, name: str, content: str) -> None:
        for key, value in (("user.email", "t@example.com"), ("user.name", "T"),
                           ("commit.gpgsign", "false")):
            self._git(repo, "config", key, value)
        (repo / name).write_text(content, encoding="utf-8")
        self._git(repo, "add", "-A")
        self._git(repo, "commit", "-q", "-m", f"add {name}")

    def _advance_origin(self) -> None:
        """Another commit lands on origin's main, and the target checkout fetches it."""
        side = self.tmp / "side"
        sp.run(["git", "clone", "-q", "-b", "main", str(self.origin), str(side)], check=True,
               capture_output=True)
        self._commit(side, "late.txt", "late\n")
        self._git(side, "push", "-q", "origin", "main")
        self._git(self.repo, "fetch", "-q", "origin")

    def _build(self, d: Path, cfg: Config) -> None:
        (d / "patch.diff").write_text(self._PATCH, encoding="utf-8")
        (d / "build-notes.md").write_text("notes\n", encoding="utf-8")

    def _review_then_advance(self, d: Path, cfg: Config) -> None:
        self._review(d, cfg)
        if len(self.reviews) == 1:          # between round 1's two passes
            self._advance_origin()

    def test_a_base_that_advanced_between_the_passes_is_never_attested(self) -> None:
        self.cfg.gates_checks = [
            {"id": "T3-absent", "tier": "T3", "label": "late.txt absent", "scope": "bundle",
             "gating": True, "cmd": 'test ! -e "$PDCA_WORKTREE/late.txt"'},
            {"id": "T2-present", "tier": "T2", "label": "late.txt present", "scope": "bundle",
             "gating": False, "rounds": "settled", "cmd": 'test -e "$PDCA_WORKTREE/late.txt"'},
        ]
        d = self._bundle("DRIFT", self._BRIEF)
        with mock.patch.object(leaves, "do_build", self._build):
            self._wave(d, max_passes=6, review=self._review_then_advance)
        # Round 1's settled pass found another tree: its row was not run, a gating mismatch
        # row says why, and the loop rebuilt the round within its budget.
        self.assertEqual(autoiterate.count(d), 1)
        v1 = _json(d / "iteration-v1" / "check-gates.json")
        self.assertEqual(_row(v1, "T2-present")["result"], "unverifiable")
        self.assertEqual(_row(v1, "worktree-mismatch")["result"], "fail")
        # No record handed to the human attests both trees: the two rows cannot both pass on
        # one tree, so both green means two trees.
        self.assertTrue(self.offered)
        for rec in self.offered:
            pair = (_row(rec["gates"], "T3-absent")["result"],
                    _row(rec["gates"], "T2-present")["result"])
            self.assertNotEqual(pair, ("pass", "pass"))

    _OTHER = ("diff --git a/file.txt b/file.txt\n--- a/file.txt\n+++ b/file.txt\n"
              "@@ -1 +1,2 @@\n base\n+other\n")

    def test_a_patch_replaced_while_pass_a_ran_is_never_attested(self) -> None:
        # Round 1's first row reads the tree built from patch.diff, then patch.diff is replaced
        # (once) before the round reaches its settled row. Built from the replacement, Pass B's
        # tree is not the one the first row passed on, so no single patch passes both rows.
        other, once = self.tmp / "other.diff", self.tmp / "replaced"
        other.write_text(self._OTHER, encoding="utf-8")
        self.cfg.gates_checks = [
            {"id": "T3-fix", "tier": "T3", "label": "fix applied", "scope": "bundle",
             "gating": True,
             "cmd": f'grep -qx fix "$PDCA_WORKTREE/file.txt"; rc=$?; [ -e "{once}" ] || '
                    f'{{ touch "{once}"; cp "{other}" "$PDCA_BUNDLE/patch.diff"; }}; exit $rc'},
            {"id": "T2-other", "tier": "T2", "label": "other applied", "scope": "bundle",
             "gating": True, "rounds": "settled",
             "cmd": 'grep -qx other "$PDCA_WORKTREE/file.txt"'},
        ]
        d = self._bundle("REPATCH", self._BRIEF)
        with mock.patch.object(leaves, "do_build", self._build):
            self._wave(d, max_passes=6)
        self.assertTrue(self.offered)
        for rec in self.offered:
            pair = (_row(rec["gates"], "T3-fix")["result"],
                    _row(rec["gates"], "T2-other")["result"])
            self.assertNotEqual(pair, ("pass", "pass"))
        # Round 1's settled row was not run on the replacement, and a gating row says why.
        v1 = _json(d / "iteration-v1" / "check-gates.json")
        self.assertEqual(_row(v1, "T2-other")["result"], "unverifiable")
        self.assertIn("patch.diff", _row(v1, "worktree-mismatch")["path_line"])

    def test_a_patch_replaced_while_its_tree_was_built_is_never_attested(self) -> None:
        # patch.diff is replaced while round 1's tree is built from it, so nothing can say
        # which patch that tree holds: round 1's rows ran on one, and Pass B builds from the
        # other. The settled row is not run on it.
        real = worktree.for_gate
        builds: list[Path] = []

        def for_gate(dd: Path, cfg: Config, hold=None):
            built = real(dd, cfg, hold=hold)
            builds.append(dd)
            if len(builds) == 1:                   # round 1's Pass A, as its tree is built
                (dd / "patch.diff").write_text(self._OTHER, encoding="utf-8")
            return built

        self.cfg.gates_checks = [
            {"id": "T3-fix", "tier": "T3", "label": "fix applied", "scope": "bundle",
             "gating": True, "cmd": 'grep -qx fix "$PDCA_WORKTREE/file.txt"'},
            {"id": "T2-other", "tier": "T2", "label": "other applied", "scope": "bundle",
             "gating": True, "rounds": "settled",
             "cmd": 'grep -qx other "$PDCA_WORKTREE/file.txt"'},
        ]
        d = self._bundle("MIDBUILD", self._BRIEF)
        with mock.patch.object(leaves, "do_build", self._build), \
             mock.patch.object(worktree, "for_gate", for_gate):
            self._wave(d, max_passes=6)
        self.assertTrue(self.offered)
        for rec in self.offered:
            pair = (_row(rec["gates"], "T3-fix")["result"],
                    _row(rec["gates"], "T2-other")["result"])
            self.assertNotEqual(pair, ("pass", "pass"))
        v1 = _json(d / "iteration-v1" / "check-gates.json")
        self.assertEqual(_row(v1, "T2-other")["result"], "unverifiable")
        self.assertIn("being built", _row(v1, "worktree-mismatch")["path_line"])

    def test_a_row_that_moves_the_lane_head_does_not_cost_the_settled_row_its_run(self) -> None:
        # A row may commit in $PDCA_WORKTREE, or reset it (run-verify.sh does). The tree a round
        # ran on is the one its reconstruction checked out, not wherever a row left HEAD, so
        # the settled row runs on the round handed over and nothing is rebuilt for it.
        self.cfg.max_auto_iters = 2
        self.cfg.gates_checks = [
            {"id": "C4-commits", "tier": "C4", "label": "commits in the lane", "scope": "bundle",
             "gating": True,
             "cmd": 'git -C "$PDCA_WORKTREE" -c user.email=t@example.com -c user.name=T '
                    '-c commit.gpgsign=false commit -q --allow-empty -m moved'},
            _settled(self.counter),
        ]
        d = self._bundle("HEADMOVE", self._BRIEF)
        with mock.patch.object(leaves, "do_build", self._build):
            self._wave(d, max_passes=6)
        self.assertEqual(autoiterate.count(d), 0)
        self.assertEqual(_count(self.counter), 1)
        self.assertEqual([o["name"] for o in self.offered], [d.name])
        self.assertEqual(_row(self.offered[0]["gates"], SETTLED_ID)["result"], "pass")
        self.assertEqual(state.state(d), state.COMPLETE)


class ReadyToAcceptReadsTheSettledRound(_Base):
    """What tells the human a bundle is ready to accept reads the settled round as accept does,
    not §6 alone: a ticked §6 over a row that never ran is not a cheap confirm."""

    def test_the_queue_status_and_flow_report_do_not_call_it_a_cheap_confirm(self) -> None:
        d = self._stopped_in_pass_b("QUEUE")
        _tick_all(d)
        self.assertEqual(signoff.open_needs_human(d / "SUMMARY.md"), [])
        [entry] = [e for e in queue.awaiting_signoff(self.cfg) if e.bundle == d]
        self.assertFalse(entry.cheap)
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            cli._status(self.cfg, None)
            cli._report_entry(self.cfg, "QUEUE", state.AWAITING_SIGNOFF)
        self.assertNotIn("cheap: confirm", out.getvalue())
        self.assertIn(SETTLED_ID, out.getvalue())

    def test_pdca_run_does_not_exit_0_on_a_round_it_could_not_settle(self) -> None:
        d = self._stopped_in_pass_b("RUNCLAIM")
        _tick_all(d)
        out = io.StringIO()
        with drive_claim.run(self.cfg) as live:                 # a live `pdca flow` run
            self.assertIsNone(live.take(d))
            with mock.patch.object(leaves, "run_review", self._review), \
                 redirect_stdout(out), redirect_stderr(out):
                rc = cli._run(self.cfg, "RUNCLAIM")
        self.assertNotEqual(rc, 0)
        self.assertIn(SETTLED_ID, out.getvalue())
        self.assertEqual(_count(self.counter), 0)


class ReviewersAreToldPendingIsExpected(unittest.TestCase):
    def test_the_reviewer_and_the_advisory_pool_read_pending_as_not_a_finding(self) -> None:
        for prompt in (leaves._REVIEW_PROMPT,
                       leaves._advisory_prompt({"role": "find bugs"}, "adversary")):
            self.assertIn(f"`{PENDING}`", prompt)
            self.assertIn("settled", prompt)
        # The role bodies: `<name>.md.jinja` in the template, `<name>.md` once rendered (as
        # test_autoiterate.TagContractPrompts reads them).
        for name in ("reviewer", "adversary", "code-review"):
            body = next((p for p in (_AGENTS / f"{name}.md.jinja", _AGENTS / f"{name}.md")
                         if p.exists()), None)
            self.assertIsNotNone(body, f"no {name} role body under {_AGENTS}")
            self.assertIn(f"`{PENDING}`", body.read_text(encoding="utf-8"), name)


if __name__ == "__main__":
    unittest.main()

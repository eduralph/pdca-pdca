"""Settled-round gate rows (issue #1040; stdlib unittest).

A ``[[gates.checks]]`` row may declare ``rounds = "settled"``. In a flow that may
auto-iterate, such a row is not run on a Check round the loop rebuilds: Pass A records it
``pending``, and it runs exactly once, on the round that stops for the human, before that
round's SUMMARY is final (Pass B). No bundle reaches the human with a row that never ran on
its patch: a ``pending`` row, or an unfinished Pass B (``check-settle.inprogress``), is a §6
no-verdict item, and accept is refused on it whatever §6's ticks say. ``pdca run``
(``driver.run_issue`` outside a deferring flow) never defers, and settles a leaked row.

Offline: stub builder, a stubbed reviewer and sign-off, and REAL gate commands. Each settled
row's command appends a line to a counter file under the test's tmpdir, so "how many times
did it run" is read off the disk, never off a mock. The gating row fails on rounds 1 and 2
and passes on round 3, keyed on the round's archives (``iteration-v2/`` exists only from
round 3 on) rather than on a raw invocation count, because #371 confirm-once re-runs a
failed gating row once per Check.

Red-leg constraint (brief, run-verify.sh): the module imports only names that exist before
the change. The new result, the new row value and the resume marker are spelled here as
string literals (``"pending"``, ``"settled"``, ``"check-settle.inprogress"``), so with the
production change reverted the module still imports and every leg that binds goes red.
"""

from __future__ import annotations

import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from pdca_harness import assemble, autoiterate, cli, driver, flow, gates, leaves, state
from pdca_harness.config import Config, LeafConfig

# The literals the brief fixes (see the module docstring for why they are not imported).
PENDING = "pending"
MARKER = "check-settle.inprogress"

_CLEAN_REVIEW = "All advisory items PASS.\n"
_TODAY = "2026-12-11"

# Fails on rounds 1 and 2, passes on round 3: `iteration-v2/` is archived by the second
# rebuild, so it exists only once round 3 is being Checked. Deterministic per round, so the
# #371 confirm re-run of a red (same command, same tree) agrees with the first run.
_GATING = {"id": "C4-verify", "tier": "C4", "label": "verify red->green", "scope": "bundle",
           "gating": True, "cmd": 'test -d "$PDCA_BUNDLE/iteration-v2"'}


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
        # Hermetic: an absent target checkout inside the tmp root, so worktree isolation
        # legitimately does not apply and the gates run in place.
        repo_checkouts={"example-org/example-repo": str(root / "example-repo")},
    )
    # The size backstop fires at 2 rounds by design (#324) and would stop the loop for a
    # different reason than the one under test (as test_autoiterate.py:619 does).
    cfg.size_signal = {"rounds": 0}
    return cfg


def _rows(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["rows"]


def _row(path: Path, rule_id: str) -> dict:
    found = [r for r in _rows(path) if r.get("rule_id") == rule_id]
    assert len(found) == 1, f"{rule_id} rows in {path}: {found}"
    return found[0]


def _section6(summary: Path) -> str:
    """The §6 assembly wrote: the section under the LAST `## 6. NEEDS-HUMAN` heading."""
    text = summary.read_text(encoding="utf-8")
    return text.rsplit("## 6. NEEDS-HUMAN", 1)[1].split("\n## ", 1)[0]


def _gate_lines(summary: Path) -> list[str]:
    """SUMMARY §3 / §4 gate lines (`- <check>: <result> — <evidence>`)."""
    text = summary.read_text(encoding="utf-8")
    body = text.split("## 3. Correctness", 1)[1].split("## 5. Advisory review", 1)[0]
    return [ln for ln in body.splitlines() if ln.startswith("- ")]


def _tick_all(summary: Path) -> None:
    summary.write_text(summary.read_text(encoding="utf-8").replace("- [ ]", "- [x]"),
                       encoding="utf-8")


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = _config(self.tmp)
        self.counter = self.tmp / "settled-row-runs"
        self.reviews: list[int] = []   # the settled row's run count at each reviewer call

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -- fixtures ---------------------------------------------------------------------
    def runs(self) -> int:
        """How many times the settled row's command actually ran."""
        if not self.counter.exists():
            return 0
        return len(self.counter.read_text(encoding="utf-8").splitlines())

    def settled_row(self, *, rounds: object = "settled", fails: bool = False,
                    gating: bool = False) -> dict:
        cmd = f'echo run >> "{self.counter}"' + ("; exit 1" if fails else "")
        return {"id": "T3-slow", "tier": "T3", "label": "slow suite", "scope": "bundle",
                "gating": gating, "rounds": rounds, "cmd": cmd}

    def planned(self, iid: str) -> Path:
        """A fresh PLANNED bundle: an authored brief, nothing built yet."""
        d = self.cfg.bundle(iid)
        d.mkdir(parents=True)
        (d / "brief.md").write_text("- **Slug:** settled-rows\n", encoding="utf-8")
        self.assertEqual(state.state(d), state.PLANNED)
        return d

    def at_signoff(self, iid: str, rows: list[dict]) -> Path:
        """A bundle at AWAITING_SIGNOFF whose check-gates.json holds ``rows``, assembled the
        way the driver assembles it."""
        d = self.planned(iid)
        (d / "patch.diff").write_text("--- a\n+++ b\n", encoding="utf-8")
        (d / "check-review.md").write_text(_CLEAN_REVIEW, encoding="utf-8")
        gates._finalize(gates._assemble_matrix(rows, stub=False), name=d.name, write_to=d)
        assemble.assemble_summary(d, self.cfg)
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)
        return d

    def pending_row(self, *, gating: bool = False) -> dict:
        """What Pass A records for the settled row (built from pre-existing API)."""
        chk = self.settled_row(gating=gating)
        return gates._row("T3 slow suite", PENDING, oracle=chk["cmd"], rule_id="T3-slow",
                          path_line='deferred to the settled round (rounds = "settled")',
                          gating=gating, element="T3")

    # -- stubbed leaves ---------------------------------------------------------------
    def review(self, bundle: Path, cfg: Config) -> None:
        self.reviews.append(self.runs())
        (bundle / "check-review.md").write_text(_CLEAN_REVIEW, encoding="utf-8")

    @staticmethod
    def accept(b: Path) -> None:
        """A human who clears §6 and accepts."""
        _tick_all(b / "SUMMARY.md")
        (b / leaves.SIGNOFF_DECISION).write_text("accept\n", encoding="utf-8")

    def drive_wave(self, d: Path) -> str:
        """`pdca flow <id>`'s path (`flow_ids` → `_drive_and_act` → `_drive_wave`)."""
        buf = io.StringIO()
        with mock.patch.object(leaves, "run_signoff_batch",
                               lambda cfg, bundles: [self.accept(b) for b in bundles]), \
             mock.patch.object(leaves, "run_review", self.review), \
             redirect_stderr(buf), redirect_stdout(io.StringIO()):
            flow._drive_wave(self.cfg, [d], by="t", today=_TODAY, max_passes=6)
        return buf.getvalue()

    def drive_flow(self, iid: str) -> str:
        """The single-bundle loop: rounds 2 and 3 are Checked inside
        `_apply_decision → driver.run_issue`, not by the loop's own `run_issue`."""
        buf = io.StringIO()
        with mock.patch.object(leaves, "run_signoff", lambda b, cfg: self.accept(b)), \
             mock.patch.object(leaves, "run_review", self.review), \
             redirect_stderr(buf), redirect_stdout(io.StringIO()):
            flow.flow(self.cfg, iid, today=_TODAY, do_publish=False)
        return buf.getvalue()

    # -- shared assertions ------------------------------------------------------------
    def assert_rebuilt_rounds_recorded_pending(self, d: Path) -> None:
        """(b) Each archived (rebuilt) round recorded the settled row `pending`, with a
        reason — never `pass`, and never #401's `deferred`."""
        for n in (1, 2):
            row = _row(d / f"iteration-v{n}" / "check-gates.json", "T3-slow")
            self.assertEqual(row["result"], PENDING, f"iteration-v{n}: {row}")
            self.assertTrue(row["path_line"].strip(), f"iteration-v{n}: no reason given")

    def assert_handed_over_without_pending(self, d: Path) -> None:
        """(c) The round handed to the human holds no `pending` row anywhere."""
        self.assertEqual([r for r in _rows(d / "check-gates.json")
                          if r.get("result") == PENDING], [])
        self.assertFalse(any(": pending" in ln for ln in _gate_lines(d / "SUMMARY.md")),
                         _gate_lines(d / "SUMMARY.md"))
        self.assertNotIn("NEVER RAN", (d / "SUMMARY.md").read_text(encoding="utf-8"))
        self.assertFalse((d / MARKER).exists())


class WavePath(_Base):
    """(a) The path `pdca flow <id>` takes: every Check runs through `_build_all →
    _advance_one → driver.advance`."""

    def test_settled_row_runs_once_on_the_round_handed_to_the_human(self) -> None:
        self.cfg.gates_checks = [_GATING, self.settled_row()]
        d = self.planned("SWAVE")
        self.drive_wave(d)

        self.assertEqual(autoiterate.count(d), 2)              # two rebuilt rounds …
        self.assertEqual(self.runs(), 1)                       # … and ONE settled run
        self.assertEqual(_row(d / "check-gates.json", "T3-slow")["result"], "pass")
        self.assert_rebuilt_rounds_recorded_pending(d)         # (b)
        self.assert_handed_over_without_pending(d)             # (c)
        self.assertEqual(state.state(d), state.COMPLETE)       # the human could accept it

    def test_a_typo_in_rounds_runs_the_row_every_round_and_names_it(self) -> None:
        """(g) Fail closed: an unreadable schedule makes a row run more, never less."""
        self.cfg.gates_checks = [_GATING, self.settled_row(rounds="setled")]
        d = self.planned("STYPO")
        err = self.drive_wave(d)

        self.assertEqual(self.runs(), 3)
        warned = [ln for ln in err.splitlines() if "T3-slow" in ln and "setled" in ln]
        self.assertTrue(warned, "no stderr warning names the row and its bad `rounds`")
        self.assertEqual(_row(d / "iteration-v1" / "check-gates.json", "T3-slow")["result"],
                         "pass")

    def test_a_non_green_settled_row_re_runs_the_reviewer_after_pass_b(self) -> None:
        """(i) The reviewer's verdict must not predate the settled row's evidence."""
        self.cfg.gates_checks = [_GATING, self.settled_row(fails=True)]
        d = self.planned("SREVIEW")
        self.drive_wave(d)

        # Three Pass-A reviews (none had the row's evidence), then one more AFTER it ran.
        self.assertEqual(self.reviews, [0, 0, 0, 1])
        self.assertEqual(_row(d / "check-gates.json", "T3-slow")["result"], "fail")
        self.assert_handed_over_without_pending(d)

    def test_a_green_settled_row_does_not_re_run_the_reviewer(self) -> None:
        """(i), the negative: a `pass` is not new evidence about the patch."""
        self.cfg.gates_checks = [_GATING, self.settled_row()]
        d = self.planned("SNOREVIEW")
        self.drive_wave(d)

        self.assertEqual(self.reviews, [0, 0, 0])
        self.assertEqual(self.runs(), 1)


class SingleBundleLoop(_Base):
    """(a′) `flow.flow`: rounds 2 and 3 are Checked inside `_apply_decision →
    driver.run_issue`, so a deferral set only around the first Check fails here."""

    def test_settled_row_runs_once_across_rebuilds_inside_apply_decision(self) -> None:
        self.cfg.gates_checks = [_GATING, self.settled_row()]
        d = self.planned("SFLOW")
        self.drive_flow("SFLOW")

        self.assertEqual(autoiterate.count(d), 2)
        self.assertEqual(self.runs(), 1)
        self.assert_rebuilt_rounds_recorded_pending(d)
        self.assert_handed_over_without_pending(d)
        self.assertEqual(state.state(d), state.COMPLETE)


class PdcaRunNeverDefers(_Base):
    def test_run_issue_with_auto_iterate_on_runs_the_settled_row_once(self) -> None:
        """(e) `cfg.auto_iterate` is also set by `[driver].auto_iterate` /
        `PDCA_AUTO_ITERATE`, which plain `pdca run` reads — and `pdca run` never defers."""
        self.cfg.gates_checks = [self.settled_row()]
        d = self.planned("SRUN")
        with mock.patch.object(leaves, "run_review", self.review), \
             redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            final = driver.run_issue(d, self.cfg)

        self.assertEqual(final, state.AWAITING_SIGNOFF)
        self.assertEqual(self.runs(), 1)
        self.assertEqual(_row(d / "check-gates.json", "T3-slow")["result"], "pass")
        self.assertFalse((d / MARKER).exists())


class UnwaivableRefusal(_Base):
    """(d) No accept over a row that never ran, or over an unfinished Pass B — and a §6 tick
    does not change that: the refusal reads check-gates.json and the marker, not §6."""

    def _assert_refused(self, d: Path, needle: str) -> None:
        _tick_all(d / "SUMMARY.md")
        self.assertNotIn("- [ ]", _section6(d / "SUMMARY.md"))     # every §6 row ticked
        blockers = flow.accept_blockers(d)
        self.assertTrue(any(needle in b for b in blockers), blockers)
        # Both accept paths take their C6 read from `accept_blockers`.
        args = SimpleNamespace(issue_id=d.name.removeprefix("issue_"), accept=True,
                               iterate_do=False, iterate_plan=False, discontinue=False,
                               by="t", delta="")
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(cli._signoff(self.cfg, args), 1)
            (d / leaves.SIGNOFF_DECISION).write_text("accept\n", encoding="utf-8")
            outcome = flow._apply_decision(self.cfg, d, by="t", today=_TODAY,
                                           apply_now=False)
        self.assertEqual(outcome, "blocked")
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)

    def test_a_pending_row_is_a_section_6_item_and_a_tick_does_not_clear_it(self) -> None:
        self.cfg.gates_checks = [self.settled_row()]
        d = self.at_signoff("SREFUSE", [self.pending_row()])
        self.assertIn("T3-slow", _section6(d / "SUMMARY.md"))
        self._assert_refused(d, "T3-slow")

    def test_an_unfinished_pass_b_is_a_section_6_item_and_refuses_accept(self) -> None:
        self.cfg.gates_checks = [self.settled_row()]
        d = self.at_signoff("SMARKER", [gates._row("T3 slow suite", "pass", oracle="true",
                                                   rule_id="T3-slow", element="T3")])
        (d / MARKER).write_text("", encoding="utf-8")
        assemble.assemble_summary(d, self.cfg)
        self.assertIn(MARKER, _section6(d / "SUMMARY.md"))
        self._assert_refused(d, MARKER)


class RollUp(_Base):
    """(f) A gating row that never ran is no green; an advisory one changes nothing."""

    def test_gating_pending_rolls_overall_up_as_unverifiable(self) -> None:
        green = gates._row("C4 verify", "pass", oracle="true", rule_id="C4", gating=True,
                           element="C4")
        result = gates._finalize([green, self.pending_row(gating=True)], name="x",
                                 write_to=None)
        self.assertEqual(result["overall"], "unverifiable")

    def test_a_fail_still_outranks_a_gating_pending_row(self) -> None:
        red = gates._row("C4 verify", "fail", oracle="false", rule_id="C4", gating=True,
                         element="C4")
        result = gates._finalize([red, self.pending_row(gating=True)], name="x",
                                 write_to=None)
        self.assertEqual(result["overall"], "fail")

    def test_advisory_pending_leaves_overall_unchanged(self) -> None:
        green = gates._row("C4 verify", "pass", oracle="true", rule_id="C4", gating=True,
                           element="C4")
        result = gates._finalize([green, self.pending_row(gating=False)], name="x",
                                 write_to=None)
        self.assertEqual(result["overall"], "pass")


class Resume(_Base):
    """(h) An interrupted Pass B is resumed by `driver.run_issue` (`pdca run`), and an
    iterate archives its marker with the attempt."""

    def test_the_marker_is_archived_with_its_attempt(self) -> None:
        self.assertIn(MARKER, state.DOWNSTREAM_OF_BRIEF)

    def test_a_death_while_the_rows_ran_re_runs_every_row_still_pending(self) -> None:
        """(h1) The marker is present and the row is still `pending`."""
        self.cfg.gates_checks = [self.settled_row()]
        d = self.at_signoff("SRESUME1", [self.pending_row()])
        (d / MARKER).write_text("", encoding="utf-8")
        with mock.patch.object(leaves, "run_review", self.review), \
             redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            final = driver.run_issue(d, self.cfg)

        self.assertEqual(final, state.AWAITING_SIGNOFF)
        self.assertEqual(self.runs(), 1)
        self.assertEqual(_row(d / "check-gates.json", "T3-slow")["result"], "pass")
        self.assertFalse((d / MARKER).exists())
        self.assertNotIn("NEVER RAN", (d / "SUMMARY.md").read_text(encoding="utf-8"))
        self.assertEqual(flow.accept_blockers(d), [])      # nothing left to refuse on

    def test_a_death_after_the_splice_does_not_pay_for_the_rows_again(self) -> None:
        """(h2) The marker is present and the rows are already spliced."""
        self.cfg.gates_checks = [self.settled_row()]
        d = self.at_signoff("SRESUME2", [self.pending_row()])  # SUMMARY from Pass A …
        spliced = gates._row("T3 slow suite", "pass", oracle="true", rule_id="T3-slow",
                             path_line="ran on the settled round", element="T3")
        gates._finalize(gates._assemble_matrix([spliced], stub=False), name=d.name,
                        write_to=d)                           # … rows already spliced
        (d / MARKER).write_text("", encoding="utf-8")
        with mock.patch.object(leaves, "run_review", self.review), \
             redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            final = driver.run_issue(d, self.cfg)

        self.assertEqual(final, state.AWAITING_SIGNOFF)
        self.assertEqual(self.runs(), 0)                       # the paid row is not re-run
        self.assertEqual(self.reviews, [])                     # a green row: no re-review
        self.assertFalse((d / MARKER).exists())
        # Re-assembled from the spliced record, not left as Pass A wrote it.
        self.assertIn("- T3 slow suite: pass — ran on the settled round",
                      _gate_lines(d / "SUMMARY.md"))


if __name__ == "__main__":
    unittest.main()

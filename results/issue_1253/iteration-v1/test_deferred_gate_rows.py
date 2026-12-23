"""A deferred gate row is settled in §6 by a clean pass of that gate (#1253; stdlib unittest).

An auto-iterate round defers a gate's own §6 row — its ``FLAKY`` row, its ``FAILED (gating)``
row, or (in ledgers written before #409) its ``unverifiable`` row — to
``deferred-findings.json``. When this round's ``check-gates.json`` holds rows with that exact
``check`` and every one of them is a clean ``pass`` (not ``flaky``), §6 does not list the
entry. It stays in the ledger, it returns to §6 when the gate is not clean again, and since §6
did not show it, no tick at an iterate retires it. When the gate record cannot be read at the
iterate, no tick counts at all.

Driven through the production beats: ``assemble.assemble_summary`` for §6,
``signoff.record`` + ``driver.advance`` for the iterate. The gate record starts as a real gate
run (``gates.run_gates``) and only its rows are rewritten per case.

New symbols are reached as module attributes, never imported at module top: with the
production change reverted, an import error would read as "the module never loaded", not as
the red leg.
"""

from __future__ import annotations

import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from pdca_harness import assemble, driver, gates, signoff, state
from pdca_harness.config import Config, LeafConfig

_GATE = {"id": "C4", "tier": "C4", "label": "verify", "scope": "bundle", "gating": True,
         "cmd": "true"}
_CHECK = "C4 verify"
_LEDGER = "deferred-findings.json"
_CLEAN_REVIEW = "All advisory items PASS.\n"

FLAKY = ("C4 verify FLAKY — first run fail, confirm re-run pass (attempts: fail → pass); "
         "recorded pass. Confirm the red sample was environmental, not the patch — run-verify")
FAILED = "C4 verify FAILED (gating) — engine/scripts/run-verify.sh"
UNVERIFIABLE = "C4 verify unverifiable — no production file in the patch"
GATE_ENTRIES = (FLAKY, FAILED, UNVERIFIABLE)
# A finding that is not a gate row: never hidden.
C5 = "C5 Causal adequacy — guards the symptom, not the cause"


def _config(root: Path) -> Config:
    return Config(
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
    )


def _section6(d: Path) -> str:
    """The §6 body assembly wrote, between its heading and the next section."""
    text = (d / "SUMMARY.md").read_text(encoding="utf-8")
    body = text.rsplit("## 6. NEEDS-HUMAN", 1)[1].split("\n## ", 1)[0]
    return body.split("\n", 1)[1]


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = _config(self.tmp)
        self.n = 0

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _bundle(self, ledger: list[str] | None, rows=lambda base: [base]) -> Path:
        """A bundle at AWAITING_SIGNOFF: a real gate run whose rows ``rows(base)`` rewrites,
        the given ledger (None: no ledger file), a clean review, then a real assembly."""
        self.n += 1
        d = self.cfg.bundle(f"G{self.n}")
        d.mkdir(parents=True)
        (d / "brief.md").write_text("- **Slug:** g\n", encoding="utf-8")
        (d / "patch.diff").write_text("--- a\n+++ b\n", encoding="utf-8")
        self.cfg.gates_checks = [_GATE]
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            gates.run_gates(d, self.cfg)
        (d / "check-review.md").write_text(_CLEAN_REVIEW, encoding="utf-8")
        self._set_rows(d, rows)
        if ledger is not None:
            self._write_ledger(d, ledger)
        assemble.assemble_summary(d, self.cfg)
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)
        return d

    def _base_row(self, d: Path) -> dict:
        if not hasattr(self, "_base_cache"):
            self._base_cache = {}
        if d not in self._base_cache:
            rec = json.loads((d / "check-gates.json").read_text(encoding="utf-8"))
            (row,) = [r for r in rec["rows"] if r.get("rule_id") == _GATE["id"]]
            self.assertEqual(row["check"], _CHECK, "precondition: the gate's check label")
            self.assertEqual(row["result"], "pass")
            self._base_cache[d] = dict(row)
        return dict(self._base_cache[d])

    def _set_rows(self, d: Path, rows) -> None:
        """Replace the configured gate's row with ``rows(base)``; the record's other rows (the
        5/5/1 cells no gate ran, ``result`` ``none``) stay as the gate run wrote them."""
        base = self._base_row(d)
        rec = json.loads((d / "check-gates.json").read_text(encoding="utf-8"))
        rec["rows"] = ([r for r in rec["rows"] if r.get("check") != _CHECK
                        and r.get("rule_id") != _GATE["id"]] + rows(base))
        (d / "check-gates.json").write_text(json.dumps(rec), encoding="utf-8")

    @staticmethod
    def _write_ledger(d: Path, entries: list[str]) -> None:
        (d / _LEDGER).write_text(json.dumps({"items": entries}), encoding="utf-8")

    @staticmethod
    def _ledger(d: Path) -> list[str]:
        return json.loads((d / _LEDGER).read_text(encoding="utf-8"))["items"]


def _row(base: dict, **kw) -> dict:
    out = dict(base, **kw)
    return {k: v for k, v in out.items() if v is not _DROP}


_DROP = object()


class SettledInSection6(_Base):
    """(a) and (d): what §6 lists, through ``assemble.assemble_summary``."""

    def test_a_clean_pass_hides_every_gate_row_form(self) -> None:
        clean_shapes = {
            "one pass row": lambda b: [b],
            "two pass rows sharing the check": lambda b: [b, _row(b, rule_id="C4b")],
            "flaky explicitly false": lambda b: [_row(b, flaky=False)],
        }
        for entry in GATE_ENTRIES:
            for name, rows in clean_shapes.items():
                with self.subTest(entry=entry[:28], rows=name):
                    d = self._bundle([entry, C5], rows)
                    six = _section6(d)
                    self.assertNotIn(entry, six, "a settled gate row is still in §6")
                    self.assertIn(f"- [ ] {C5}", six, "a non-gate entry must stay listed")

    def test_a_gate_that_is_not_clean_or_absent_keeps_the_row(self) -> None:
        shown_shapes = {
            "fail": lambda b: [_row(b, result="fail")],
            "unverifiable": lambda b: [_row(b, result="unverifiable")],
            "pending": lambda b: [_row(b, result="pending")],
            "deferred": lambda b: [_row(b, result="deferred")],
            "none": lambda b: [_row(b, result="none")],
            "pass + flaky": lambda b: [_row(b, flaky=True, attempts=["fail", "pass"])],
            "one of two rows fails": lambda b: [b, _row(b, rule_id="C4b", result="fail")],
            "no row with that check (renamed)": lambda b: [_row(b, check="C4 verify-all")],
            "the gate removed": lambda b: [],
        }
        for entry in GATE_ENTRIES:
            for name, rows in shown_shapes.items():
                with self.subTest(entry=entry[:28], rows=name):
                    d = self._bundle([entry], rows)
                    self.assertEqual(_section6(d).count(f"- [ ] {entry}\n"), 1,
                                     "an unsettled gate row must be listed exactly once")

    def test_a_row_without_a_result_settles_nothing(self) -> None:
        # Assembly itself cannot render a row with no `result` (§5 reads it), so this case is
        # pinned on the one rule both readers use.
        base = {"check": _CHECK, "result": "pass", "path_line": "", "oracle": "x"}
        rec = {"rows": [_row(base, result=_DROP)]}
        self.assertEqual(assemble.settled_deferred([FLAKY], rec), [])
        self.assertEqual(assemble.settled_deferred([FLAKY], {"rows": [base]}), [FLAKY])

    def test_an_entry_that_could_name_two_gates_needs_both_clean(self) -> None:
        other = "C4 verify FLAKY — retry"            # a check that contains another's name
        entry = f"{other} FLAKY — first run fail, confirm re-run pass; recorded pass"
        cases = {
            "both clean": (lambda b: [b, _row(b, check=other, rule_id="X")], False),
            "the longer one fails": (lambda b: [b, _row(b, check=other, rule_id="X",
                                                       result="fail")], True),
            "the shorter one fails": (lambda b: [_row(b, result="fail"),
                                                 _row(b, check=other, rule_id="X")], True),
        }
        for name, (rows, shown) in cases.items():
            with self.subTest(case=name):
                d = self._bundle([entry], rows)
                self.assertEqual(f"- [ ] {entry}" in _section6(d), shown)

    def test_the_author_of_the_text_is_not_told_apart(self) -> None:
        bullet = "C4 verify FLAKY — the adversary thinks this gate is flaky on CI"
        d = self._bundle([bullet])
        self.assertNotIn(bullet, _section6(d))

    def test_this_rounds_own_row_with_the_same_text_is_listed_once(self) -> None:
        rows = lambda b: [_row(b, flaky=True, attempts=["fail", "pass"])]   # noqa: E731
        probe = self._bundle(None, rows)
        rec = json.loads((probe / "check-gates.json").read_text(encoding="utf-8"))
        (own,) = assemble._flaky_items(rec)
        d = self._bundle([own], rows)
        self.assertEqual(_section6(d).count(f"- [ ] {own}\n"), 1)

    def test_every_entry_hidden_leaves_the_none_line(self) -> None:
        d = self._bundle([FLAKY, FAILED])
        bare = self._bundle(None)
        self.assertEqual(_section6(d), _section6(bare))
        self.assertTrue(_section6(d).startswith("- (none"), _section6(d))

    def test_d_section6_is_unchanged_without_a_settled_gate_row(self) -> None:
        """(d) — §6 is exactly the rendering of this round's items plus every ledger entry,
        as before #1253, whenever no gate row is settled."""
        cases = {
            "no ledger": (None, lambda b: [b]),
            "ledger with no gate row": ([C5, "T5 Judgment — the retry loop hides a failure"],
                                        lambda b: [b]),
            "gate row whose gate is red": ([FAILED, C5], lambda b: [_row(b, result="fail")]),
        }
        for name, (ledger, rows) in cases.items():
            with self.subTest(case=name):
                d = self._bundle(ledger, rows)
                fresh = [it.text for it in assemble.collect_needs_human(d, self.cfg)]
                expected = fresh + [t for t in ledger or [] if t not in fresh]
                self.assertEqual(_section6(d).rstrip("\n"),
                                 assemble._needs_human_block(expected))


class HidingKeepsTheLedger(_Base):
    """(b): hiding is a view — the ledger file is untouched and a later red brings it back."""

    def test_hidden_then_shown_again_when_the_gate_goes_red(self) -> None:
        d = self._bundle([FLAKY, C5])
        before = (d / _LEDGER).read_bytes()
        self.assertNotIn(FLAKY, _section6(d))
        assemble.assemble_summary(d, self.cfg)                  # a second assembly, still clean
        self.assertEqual((d / _LEDGER).read_bytes(), before)
        self._set_rows(d, lambda b: [_row(b, result="fail")])   # a later round: gate not clean
        assemble.assemble_summary(d, self.cfg)
        self.assertIn(f"- [ ] {FLAKY}", _section6(d))
        self.assertEqual((d / _LEDGER).read_bytes(), before)


class NoTickRetiresAHiddenEntry(_Base):
    """(c): at an iterate a hidden entry is never retired; a visible one still is."""

    VISIBLE = "T5 Judgment — the retry loop swallows the first failure and reports the last one"

    def _iterate(self, d: Path, action: str, edit) -> None:
        summ = d / "SUMMARY.md"
        summ.write_text(edit(summ.read_text(encoding="utf-8")), encoding="utf-8")
        signoff.record(summ, action=action, by="human", date="2026-12-23")
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            driver.advance(d, self.cfg)
        self.assertTrue((d / "iteration-v1").is_dir(), "the iterate must complete")

    @staticmethod
    def _add_ticks(*rows: str):
        """Add ticked rows at the top of §6 — as a SUMMARY an older harness assembled (where
        the row was visible) would carry them."""
        def edit(text: str) -> str:
            head = "## 6. NEEDS-HUMAN — items the human must clear before sign-off\n"
            self_rows = "".join(f"- [x] {r}\n" for r in rows)
            return text.replace(head, head + self_rows, 1)
        return edit

    @classmethod
    def _tick_edited(cls, row: str, edited: str):
        """Tick ``row`` as ``edited``: in place where §6 lists it, else as an added row."""
        def edit(text: str) -> str:
            if f"- [ ] {row}\n" in text:
                return text.replace(f"- [ ] {row}\n", f"- [x] {edited}\n", 1)
            return cls._add_ticks(edited)(text)
        return edit

    @staticmethod
    def _tick(row: str):
        return lambda text: text.replace(f"- [ ] {row}", f"- [x] {row}", 1)

    def test_a_word_for_word_tick_on_a_hidden_entry_retires_nothing(self) -> None:
        for action in ("iterate-do", "iterate-plan"):
            for entry in GATE_ENTRIES:
                with self.subTest(action=action, entry=entry[:28]):
                    d = self._bundle([entry, self.VISIBLE])
                    self.assertNotIn(entry, _section6(d), "precondition: hidden")
                    self._iterate(d, action, self._add_ticks(entry))
                    self.assertEqual(self._ledger(d), [entry, self.VISIBLE])

    def test_an_edited_tick_that_resembles_a_hidden_entry_retires_nothing(self) -> None:
        # Alone: the hidden entry is its only possible match.
        for action in ("iterate-do", "iterate-plan"):
            with self.subTest(action=action, case="hidden only"):
                d = self._bundle([FLAKY, self.VISIBLE])
                self._iterate(d, action,
                              self._tick_edited(FLAKY, f"{FLAKY} (env, checked the log)"))
                self.assertEqual(self._ledger(d), [FLAKY, self.VISIBLE])
        # Beside a visible entry it could equally be an edit of: still nothing.
        tail = "first run fail, confirm re-run pass; recorded pass"
        hidden = f"C4 verify FLAKY — {tail}"
        visible = tail                             # an advisory bullet, not a gate row
        for action in ("iterate-do", "iterate-plan"):
            with self.subTest(action=action, case="hidden and visible"):
                d = self._bundle([hidden, visible])
                self.assertIn(f"- [ ] {visible}", _section6(d), "precondition: visible")
                self._iterate(d, action, self._tick_edited(hidden, f"{hidden} (env)"))
                self.assertEqual(self._ledger(d), [hidden, visible])

    def test_a_tick_on_another_row_retires_that_row_only(self) -> None:
        for action in ("iterate-do", "iterate-plan"):
            with self.subTest(action=action):
                d = self._bundle([FLAKY, self.VISIBLE])
                self._iterate(d, action, self._tick(self.VISIBLE))
                self.assertEqual(self._ledger(d), [FLAKY])

    def test_hidden_is_decided_from_the_gate_record_at_the_iterate(self) -> None:
        """Shown and ticked at assembly, the gate re-run clean before the iterate: hidden now,
        so the tick is not consent for it."""
        for action in ("iterate-do", "iterate-plan"):
            with self.subTest(action=action):
                d = self._bundle([FAILED, self.VISIBLE], lambda b: [_row(b, result="fail")])
                self.assertIn(f"- [ ] {FAILED}", _section6(d), "precondition: shown")
                self._set_rows(d, lambda b: [b])                # re-run, now clean
                # The human ticks both red rows: the entry and this round's own fresh one
                # (left open, that fresh row would protect the entry on its own).
                self._iterate(d, action, lambda t: t.replace(
                    "- [ ] C4 verify FAILED (gating) — ", "- [x] C4 verify FAILED (gating) — "))
                self.assertEqual(self._ledger(d), [FAILED, self.VISIBLE])

    def test_an_unreadable_gate_record_retires_nothing(self) -> None:
        breakers = {
            "not json": lambda d: (d / "check-gates.json").write_text("{ nope",
                                                                     encoding="utf-8"),
            "no rows": lambda d: (d / "check-gates.json").write_text(
                json.dumps({"overall": "pass"}), encoding="utf-8"),
        }
        for action in ("iterate-do", "iterate-plan"):
            for name, brk in breakers.items():
                with self.subTest(action=action, record=name):
                    d = self._bundle([FLAKY, self.VISIBLE])
                    before = (d / _LEDGER).read_bytes()
                    brk(d)
                    self._iterate(d, action, lambda t: self._add_ticks(FLAKY)(
                        self._tick(self.VISIBLE)(t)))
                    self.assertEqual((d / _LEDGER).read_bytes(), before)


if __name__ == "__main__":
    unittest.main()

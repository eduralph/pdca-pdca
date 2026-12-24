"""What the deferred-findings ledger contributes to §6, and what a tick on it retires (#642).

A HUMAN finding an auto-iterate round deferred (`deferred-findings.json`, #409) used to come
back into every later §6 exactly as it was written. Three faults followed:

1. a gate row (`<check> FLAKY — …`, `… FAILED (gating) — …`, `… unverifiable — …`) came back
   although that gate now passes cleanly;
2. a prose line that merely opens with `NEEDS-HUMAN external dependency` became an item;
3. one question the reviewer worded differently each round became one row per wording.

Driven through the production entry points: `assemble.assemble_summary` renders §6 from a
bundle holding a ledger, `driver._retire_cleared_deferrals` is the iterate step that reads
the human's ticks back into the ledger, and `assemble._declared_external_deps` /
`dependency_halt.declared_dependencies` are the one declared-dependency parser.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from pdca_harness import act, assemble, dependency_halt, driver
from pdca_harness.config import Config, LeafConfig

_LEDGER = "deferred-findings.json"
_STANDING_ROW = "| Validation — fitness-to-purpose | NEEDS-HUMAN | fitness is the human's call |"

# The three gate-row forms, as `assemble` renders them for the check `C4 x`.
FLAKY = ("C4 x FLAKY — first run fail, confirm re-run pass (attempts: fail → pass); "
         "recorded pass. Confirm the red sample was environmental, not the patch — o")
FAILED = "C4 x FAILED (gating) — engine/scripts/run-verify.sh exited 1"
UNVERIFIABLE = "C4 x unverifiable — PDCA-UNVERIFIABLE: no prod file"   # pre-#409 ledger
GATE_ROWS = [FLAKY, FAILED, UNVERIFIABLE]

# Three wordings of one T5 question, one per round, and the one this round's reviewer wrote.
T5_A = "T5 Judgment — confirm the merged and closed prior art by hand"
T5_B = "T5 Judgment — prior art cannot be checked in this clone"
T5_NOW_BASIS = "no remote here, so confirm the prior art"
T5_NOW = f"T5 Judgment — {T5_NOW_BASIS}"
C1_A = "C1 Spec — the brief never says which config file wins at runtime"


def _review(*rows: str) -> str:
    body = "".join(f"{r}\n" for r in rows)
    return f"# Review\n\n| Item | Verdict | Basis |\n|---|---|---|\n{body}{_STANDING_ROW}\n"


def _row(check: str, result: str = "pass", **extra) -> dict:
    return {"check": check, "result": result, "path_line": "", "oracle": "o",
            "gating": True, **extra}


def _section6_rows(d: Path) -> list[str]:
    """The checkbox lines of the §6 assembly wrote (the LAST §6 heading)."""
    text = (d / "SUMMARY.md").read_text(encoding="utf-8")
    sec = text.rsplit("## 6. NEEDS-HUMAN", 1)[1].split("\n## ", 1)[0]
    return [ln for ln in sec.splitlines() if ln.startswith("- [")]


def _ledger(d: Path) -> list[str]:
    return json.loads((d / _LEDGER).read_text(encoding="utf-8"))["items"]


class _Bundle(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = Config(
            root=self.tmp, bundle_root=self.tmp / "results", process_dir=self.tmp / "process",
            templates_dir=self.tmp / "templates", default_branch="main",
            tracker_system="github", tracker_url="", issue_id_example="#1",
            builder=LeafConfig(mode="stub", family="claude"),
            reviewer=LeafConfig(mode="stub", family="codex"),
            auto_iterate=True, max_auto_iters=3)
        self.n = 0

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def bundle(self, *, ledger: list[str] | None, rows: list[dict] | None = None,
               review: str | None = None) -> Path:
        self.n += 1
        d = self.cfg.bundle(f"D{self.n}")
        d.mkdir(parents=True)
        (d / "brief.md").write_text("- **Slug:** deferred-rows\n", encoding="utf-8")
        (d / "patch.diff").write_text("--- a\n+++ b\n", encoding="utf-8")
        self.gates(d, rows if rows is not None else [_row("C2 other")])
        (d / "check-review.md").write_text(review or _review(), encoding="utf-8")
        if ledger is not None:
            (d / _LEDGER).write_text(json.dumps({"items": ledger}), encoding="utf-8")
        assemble.assemble_summary(d, self.cfg)
        return d

    @staticmethod
    def gates(d: Path, rows: list[dict]) -> None:
        overall = "pass" if all(r.get("result") == "pass" for r in rows) else "fail"
        (d / "check-gates.json").write_text(json.dumps({"overall": overall, "rows": rows}),
                                            encoding="utf-8")

    def shown(self, d: Path, text: str) -> bool:
        return any(text in row for row in _section6_rows(d))

    def tick(self, d: Path, old: str, new: str | None = None) -> None:
        """Tick the open §6 row ``old`` (rewritten as ``new`` when the human edited it)."""
        summ = d / "SUMMARY.md"
        body = summ.read_text(encoding="utf-8")
        self.assertIn(f"- [ ] {old}\n", body, "precondition: the row is open in §6")
        summ.write_text(body.replace(f"- [ ] {old}\n", f"- [x] {new or old}\n"),
                        encoding="utf-8")

    def retire(self, d: Path) -> list[str]:
        driver._retire_cleared_deferrals(d, self.cfg)    # the iterate step's call site
        return _ledger(d)


class GateRowsSettledThisRound(_Bundle):
    """(a), (b): a deferred gate row is not asked again while its gate passes cleanly."""

    def test_a_clean_pass_hides_all_three_forms_and_keeps_the_ledger(self) -> None:
        d = self.bundle(ledger=GATE_ROWS, rows=[_row("C4 x")])
        before = (d / _LEDGER).read_bytes()
        for text in GATE_ROWS:
            self.assertFalse(self.shown(d, text), f"settled gate row still in §6: {text}")
        self.assertEqual((d / _LEDGER).read_bytes(), before, "(b) hiding must not rewrite")

    def test_any_other_state_of_that_gate_shows_them(self) -> None:
        cases = {
            "pass + flaky": [_row("C4 x", flaky=True, attempts=["fail", "pass"])],
            "fail": [_row("C4 x", "fail")],
            "unverifiable": [_row("C4 x", "unverifiable")],
            "pending": [_row("C4 x", "pending")],
            "deferred": [_row("C4 x", "deferred")],
            "none": [_row("C4 x", "none")],
            "no row with that check": [_row("C4 y"), _row("C4 x y")],
            "one of two rows sharing the check fails": [_row("C4 x"), _row("C4 x", "fail")],
            "one of two rows sharing the check is flaky": [_row("C4 x"),
                                                          _row("C4 x", flaky=True)],
        }
        for name, rows in cases.items():
            with self.subTest(name):
                d = self.bundle(ledger=GATE_ROWS, rows=rows)
                for text in GATE_ROWS:
                    self.assertTrue(self.shown(d, text), f"{name}: {text} hidden")

    def test_two_clean_rows_sharing_the_check_hide_it(self) -> None:
        d = self.bundle(ledger=[FLAKY], rows=[_row("C4 x"), _row("C4 x")])
        self.assertFalse(self.shown(d, FLAKY))

    def test_a_later_unclean_round_shows_it_again(self) -> None:
        d = self.bundle(ledger=[FLAKY, T5_A], rows=[_row("C4 x")])
        self.assertFalse(self.shown(d, FLAKY))
        self.assertEqual(self.retire(d), [FLAKY, T5_A], "absence is not a clearance")
        self.gates(d, [_row("C4 x", "fail")])            # a later round, the gate red again
        assemble.assemble_summary(d, self.cfg)
        self.assertTrue(self.shown(d, FLAKY))

    def test_an_edited_tick_resembling_a_hidden_row_retires_nothing(self) -> None:
        d = self.bundle(ledger=[FLAKY, T5_A], rows=[_row("C4 x")])
        self.tick(d, T5_A, FLAKY + " (seen, environmental)")
        self.assertEqual(self.retire(d), [FLAKY, T5_A])

    def test_a_gate_row_whose_check_is_a_canonical_label_is_never_grouped(self) -> None:
        g1 = ("C4 Verification (red→green) FLAKY — first run fail, confirm re-run pass; "
              "recorded pass — a")
        g2 = ("C4 Verification (red→green) FLAKY — first run fail, confirm re-run pass; "
              "recorded pass — b")
        d = self.bundle(ledger=[g1, g2], rows=[_row("C2 other")])
        self.assertIn(f"- [ ] {g1}", _section6_rows(d))
        self.assertIn(f"- [ ] {g2}", _section6_rows(d))


class DeclaredDependencyParser(unittest.TestCase):
    """(c): only the documented marker form is a declared dependency."""

    NOT_ITEMS = [
        "NEEDS-HUMAN external dependency.",
        "done. No\nNEEDS-HUMAN external dependency.",
        "the build needed nothing new, so there is no\nNEEDS-HUMAN external dependency to raise",
        "NEEDS-HUMAN external dependency: none",
        "NEEDS-HUMAN external dependency: none.",
        "- needs-human EXTERNAL DEPENDENCY: None",
        "* NEEDS-HUMAN external dependency: NONE.",
        "NEEDS-HUMAN external dependency:",
        "NEEDS-HUMAN external dependency:   ",
        "NEEDS-HUMAN external dependency —",
    ]
    ITEMS = [
        ("NEEDS-HUMAN external dependency: protoc — blocks the proto build", "protoc"),
        ("- NEEDS-HUMAN external dependency: docker — the gates need a daemon", "docker"),
        ("* needs-human External Dependency: etcd — no live cluster", "etcd"),
        ("NEEDS-HUMAN EXTERNAL DEPENDENCY: tikv — the split-brain leg", "tikv"),
    ]

    def test_prose_and_none_declare_nothing(self) -> None:
        for notes in self.NOT_ITEMS:
            with self.subTest(notes=notes):
                self.assertEqual(assemble._declared_external_deps(notes), [])
                self.assertEqual(dependency_halt.declared_dependencies(notes), [],
                                 "the Do halt reads the same parser")

    def test_the_documented_form_still_declares(self) -> None:
        for notes, dep in self.ITEMS:
            with self.subTest(notes=notes):
                items = assemble._declared_external_deps(notes)
                self.assertEqual(len(items), 1)
                self.assertTrue(items[0].lower().startswith("external dependency"))
                self.assertIn(dep, items[0])
                self.assertEqual(dependency_halt.declared_dependencies(notes), [dep])


class OneLabelOneRow(_Bundle):
    """(d): the wordings of one 5/5/1 question are one §6 row."""

    def _t5_rows(self, d: Path) -> list[str]:
        return [r for r in _section6_rows(d) if "T5 Judgment" in r]

    def test_ledger_wordings_join_this_rounds_row(self) -> None:
        d = self.bundle(ledger=[T5_A, T5_B],
                        review=_review(f"| T5 Judgment | NEEDS-HUMAN | {T5_NOW_BASIS} |"))
        rows = self._t5_rows(d)
        self.assertEqual(len(rows), 1, rows)
        row = rows[0]
        self.assertTrue(row.startswith(f"- [ ] {T5_NOW} "), row)    # this round's wording
        self.assertIn("raised 3×", row)
        for w in (T5_NOW, T5_A, T5_B):
            self.assertIn(w, row, "every wording in full")
        self.assertLess(row.index(T5_NOW), row.index(T5_A))
        self.assertLess(row.index(T5_A), row.index(T5_B), "the ledger's oldest first")
        self.assertEqual(act._norm(row[len("- [ ] "):]), act._norm(T5_NOW),
                         "Act keys the grouped row as it keyed its first wording")

    def test_ledger_only_group_opens_with_the_oldest(self) -> None:
        d = self.bundle(ledger=[T5_A, C1_A, T5_B])
        rows = self._t5_rows(d)
        self.assertEqual(len(rows), 1, rows)
        self.assertTrue(rows[0].startswith(f"- [ ] {T5_A} "), rows[0])
        self.assertIn("raised 2×", rows[0])
        self.assertIn(T5_B, rows[0])
        self.assertEqual(act._norm(rows[0][len("- [ ] "):]), act._norm(T5_A))
        self.assertIn(f"- [ ] {C1_A}", _section6_rows(d), "a lone entry renders as today")

    def test_short_wordings_stay_their_own_rows(self) -> None:
        short = "T5 Judgment — check prior art"            # five words
        d = self.bundle(ledger=[short, T5_A])
        rows = _section6_rows(d)
        self.assertIn(f"- [ ] {short}", rows)
        self.assertIn(f"- [ ] {T5_A}", rows)

    def test_a_single_matching_entry_has_no_count(self) -> None:
        d = self.bundle(ledger=[T5_A])
        self.assertEqual(self._t5_rows(d), [f"- [ ] {T5_A}"])

    def test_an_impl_row_of_the_label_never_joins(self) -> None:
        d = self.bundle(ledger=[T5_A, T5_B],
                        review=_review(f"| T5 Judgment | NEEDS-HUMAN [impl] | {T5_NOW_BASIS} |"))
        rows = self._t5_rows(d)
        self.assertEqual(len(rows), 2, rows)
        self.assertIn(f"- [ ] {T5_NOW}", rows, "the IMPL row stands alone")
        grouped = next(r for r in rows if r != f"- [ ] {T5_NOW}")
        self.assertTrue(grouped.startswith(f"- [ ] {T5_A} "), grouped)

    def test_entries_without_a_label_or_with_a_leaf_status_label_stay_their_own(self) -> None:
        bare = "the patch leaves the old parser reachable from the CLI entry point"
        leaf = (f"{assemble._LEAF_STATUS_LABEL[assemble.LEAF_STATUS_HUMAN]} — "
                "T5 Judgment — the advisory leaf never closed its report at all")
        d = self.bundle(ledger=[bare, leaf, T5_A])
        rows = _section6_rows(d)
        for text in (bare, leaf, T5_A):
            self.assertIn(f"- [ ] {text}", rows)


class TicksOnGroupedRows(_Bundle):
    """(e): a tick on a grouped row retires every entry in it; an open one retires none."""

    def _grouped(self) -> tuple[Path, str]:
        d = self.bundle(ledger=[T5_A, C1_A, T5_B])
        rows = [r for r in _section6_rows(d) if r.startswith(f"- [ ] {T5_A} ")]
        self.assertEqual(len(rows), 1, f"precondition: one grouped T5 row — {rows}")
        return d, rows[0][len("- [ ] "):]

    def test_a_ticked_grouped_row_retires_every_entry_in_it(self) -> None:
        d, row = self._grouped()
        self.tick(d, row)
        self.assertEqual(self.retire(d), [C1_A])

    def test_an_open_grouped_row_retires_none(self) -> None:
        d, _row = self._grouped()
        self.tick(d, C1_A)
        self.assertEqual(self.retire(d), [T5_A, T5_B])

    def test_an_edited_tick_on_the_grouped_row_matches_it_as_rendered(self) -> None:
        d, row = self._grouped()
        self.tick(d, row, row + " — accepted, out of scope")
        self.assertEqual(self.retire(d), [C1_A])

    def test_with_this_rounds_row_joined_a_tick_retires_the_ledgers_entries(self) -> None:
        d = self.bundle(ledger=[T5_A, T5_B],
                        review=_review(f"| T5 Judgment | NEEDS-HUMAN | {T5_NOW_BASIS} |"))
        rows = [r for r in _section6_rows(d) if "T5 Judgment" in r]
        self.assertEqual(len(rows), 1, f"precondition: one grouped T5 row — {rows}")
        self.tick(d, rows[0][len("- [ ] "):])
        self.assertEqual(self.retire(d), [])

    def test_a_summary_with_one_row_per_entry_still_retires_by_entry(self) -> None:
        d, row = self._grouped()
        summ = d / "SUMMARY.md"                          # as an older harness rendered it
        summ.write_text(summ.read_text(encoding="utf-8").replace(
            f"- [ ] {row}\n", f"- [x] {T5_A}\n- [ ] {T5_B}\n"), encoding="utf-8")
        self.assertEqual(self.retire(d), [C1_A, T5_B])


class NoLedgerUnchanged(_Bundle):
    """(f): with no ledger, §6 is exactly this round's items, one row each, as before."""

    def test_section6_is_this_rounds_items(self) -> None:
        review = _review(f"| T5 Judgment | NEEDS-HUMAN | {T5_NOW_BASIS} |",
                         "| T5 Judgment | NEEDS-HUMAN | prior art is a second question here |",
                         "| C1 Spec | NEEDS-HUMAN | the brief never says which file wins |")
        d = self.bundle(ledger=None, rows=[_row("C4 x", flaky=True, attempts=["fail", "pass"])],
                        review=review)
        expected = "\n".join(f"- [ ] {it.text}"
                             for it in assemble.collect_needs_human(d, self.cfg))
        sec = (d / "SUMMARY.md").read_text(encoding="utf-8").rsplit(
            "## 6. NEEDS-HUMAN — items the human must clear before sign-off\n", 1)[1]
        self.assertTrue(sec.startswith(expected + "\n\n## 7."), sec)


if __name__ == "__main__":
    unittest.main()

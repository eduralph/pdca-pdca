"""What the deferred-findings ledger puts into §6, and what a tick on it clears (#642).

A HUMAN finding an auto-iterate round deferred (`deferred-findings.json`, #409) came back into
every later §6 as it was written. Three faults followed, one class each below:

1. a gate's row (`<check> FLAKY — …`, `… FAILED (gating) — …`, `… unverifiable — …`) came back
   although that gate passes cleanly this round;
2. a prose line that merely opens with `NEEDS-HUMAN external dependency` became an item;
3. one 5/5/1 question the reviewer worded differently each round became one row per wording.

`TicksOnGroupedRows` and `RowsThatNeverJoin` then pin what one tick is consent for: what its
own checkbox shows, and nothing else. That holds for both records a tick can clear, the ledger
and the one a plan reviewer's findings have of their own (#603), so those tests also look at
what the next round's §6 still asks.

Driven through the production entry points: `assemble.assemble_summary` renders §6 from a bundle
that holds a ledger, `signoff.record` + `driver.advance` is the iterate that reads the human's
ticks back, `flow.accept_blockers` is C6, and `dependency_halt.declared_dependencies` is the Do
halt's reading of the same marker. Only pre-existing API is called, so without the fix the file
loads and fails on the behaviour.

Run from ``template/``: ``PYTHONPATH=src python3 -m unittest tests.test_deferred_rows_section6``
"""

from __future__ import annotations

import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from pdca_harness import act, assemble, autoiterate, dependency_halt, driver, flow, signoff, state
from pdca_harness.config import Config, LeafConfig

_LEDGER = "deferred-findings.json"
_V = "Validation — fitness-to-purpose"
_FITNESS = "fitness is the human's call"

# The rows assembly writes for the check `C4 x` as `_gate` below records it.
FLAKY = ("C4 x FLAKY — first run fail, confirm re-run pass (attempts: fail → pass); "
         "recorded pass. Confirm the red sample was environmental, not the patch — o")
FAILED = "C4 x FAILED (gating) — o"
UNVERIFIABLE = "C4 x unverifiable — o"      # deferred only by a harness older than #409
GATE_ROWS = [FLAKY, FAILED, UNVERIFIABLE]

# One T5 question as three rounds worded it. NOW is this round's.
T5_A = "T5 Judgment — confirm the merged and closed prior art by hand"
T5_B = "T5 Judgment — no reviewer can search the tracker from this clone"
T5_NOW = "T5 Judgment — there is no remote here, so look the issue up yourself"
C1_A = "C1 Spec — the brief never says which config file wins at runtime"
C1_B = "C1 Spec — two config files are named and neither is given precedence"
BARE = "the patch leaves the old parser reachable from the CLI entry point"


def _gate(check: str, result: str = "pass", **extra) -> dict:
    return {"check": check, "result": result, "path_line": "", "oracle": "o",
            "gating": True, **extra}


def _review(*rows: str, validation: str = _FITNESS) -> str:
    """The reviewer's verdict table: ``rows``, then the Validation row every review carries.
    A finding given as `<label> — <basis>` is put into the table as a NEEDS-HUMAN verdict. The
    PASS row makes it the mandated table (two 5/5/1 rows or more): only there is the
    Validation row the STANDING one."""
    cells = ["| C3 Change | PASS | ok |"]
    cells += [row if row.startswith("|") else
              "| {} | NEEDS-HUMAN | {} |".format(*row.split(" — ", 1)) for row in rows]
    cells.append(f"| {_V} | NEEDS-HUMAN | {validation} |")
    return "# Review\n\n| Item | Verdict | Basis |\n|---|---|---|\n" + "\n".join(cells) + "\n"


def _impl(finding: str) -> str:
    """The same finding as a table row the reviewer tagged as work for the builder."""
    label, basis = finding.split(" — ", 1)
    return f"| {label} | NEEDS-HUMAN [impl] | {basis} |"


def _bullets(*findings: str) -> str:
    return "# Advisory\n\n" + "".join(f"- NEEDS-HUMAN — {f}\n" for f in findings)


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

    # --- the beats -----------------------------------------------------------------------
    def bundle(self, ledger: list[str] | None, **check) -> Path:
        """A bundle awaiting sign-off whose earlier rounds deferred ``ledger``."""
        self.n += 1
        d = self.cfg.bundle(f"D{self.n}")
        d.mkdir(parents=True)
        (d / "brief.md").write_text("- **Slug:** deferred-rows\n", encoding="utf-8")
        if ledger is not None:
            (d / _LEDGER).write_text(json.dumps({"items": ledger}), encoding="utf-8")
        self.check_round(d, **check)
        return d

    def check_round(self, d: Path, *, gates: list[dict] | None = None,
                    review: str | None = None, leaves: dict[str, str] | None = None,
                    plan: list[str] | None = None) -> None:
        """One Do + Check round's artifacts, then the real assembly. ``leaves`` maps a file
        name to what that advisory leaf wrote, ``plan`` is what a plan reviewer raised before
        Do: an iterate-do keeps its artifact, so later rounds raise it again."""
        rows = [_gate("C2 other")] if gates is None else gates
        overall = "pass" if all(r["result"] == "pass" for r in rows) else "fail"
        (d / "patch.diff").write_text("--- a\n+++ b\n", encoding="utf-8")
        (d / "check-gates.json").write_text(json.dumps({"overall": overall, "rows": rows}),
                                            encoding="utf-8")
        (d / "check-review.md").write_text(review or _review(), encoding="utf-8")
        for name, text in (leaves or {}).items():
            (d / name).write_text(text, encoding="utf-8")
        if plan:
            (d / "plan-advisory-x.md").write_text(
                f"{_bullets(*plan)}\n{assemble.LEAF_COMPLETE_TRAILER}\n", encoding="utf-8")
        assemble.assemble_summary(d, self.cfg)
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)

    def sign_off(self, d: Path, action: str) -> None:
        """The human signs off and the driver archives the attempt."""
        signoff.record(d / "SUMMARY.md", action=action, by="human", date="2026-10-10")
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            driver.advance(d, self.cfg)
        self.assertFalse((d / "SUMMARY.md").exists(), "precondition: the iterate ran")

    def iterate(self, d: Path, action: str = "iterate-do") -> list[str]:
        """:meth:`sign_off`, then what the ledger still holds."""
        self.sign_off(d, action)
        return self.ledger(d)

    def auto_iterate(self, d: Path) -> list[str]:
        """The driver iterates on its own, deferring this round's HUMAN findings first; then
        what the ledger holds."""
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertTrue(flow._maybe_auto_iterate(self.cfg, d, by="", today="2026-10-10",
                                                     apply_now=False))
            driver.advance(d, self.cfg)
        return self.ledger(d)

    def ledger(self, d: Path) -> list[str]:
        return json.loads((d / _LEDGER).read_text(encoding="utf-8"))["items"]

    # --- §6 as the human reads and marks it ------------------------------------------------
    def rows(self, d: Path) -> list[str]:
        """The text of every checkbox row of the §6 assembly wrote, all of them open."""
        section = (d / "SUMMARY.md").read_text(encoding="utf-8").rsplit("## 6. NEEDS-HUMAN", 1)[1]
        rows = [ln for ln in section.split("\n## ", 1)[0].splitlines() if ln.startswith("- [")]
        self.assertTrue(all(r.startswith("- [ ] ") for r in rows), "assembly ticks nothing")
        return [r[len("- [ ] "):] for r in rows]

    def the_row(self, d: Path, *wordings: str) -> str:
        """The ONE row that shows every one of ``wordings`` — and no other row shows any."""
        hits = [r for r in self.rows(d) if any(w in r for w in wordings)]
        self.assertEqual(len(hits), 1, f"one question must be one row: {hits}")
        for w in wordings:
            self.assertIn(w, hits[0], "every wording must be in the row in full")
        return hits[0]

    def asked(self, d: Path, *wordings: str) -> list[str]:
        """Which of ``wordings`` this round's §6 still shows, in a row of its own or in one
        with others."""
        return [w for w in wordings if any(w in row for row in self.rows(d))]

    def mark(self, d: Path, row: str, *lines: str) -> None:
        """Replace one open ``row`` with the ``lines`` the human left in its place."""
        summary = d / "SUMMARY.md"
        text = summary.read_text(encoding="utf-8")
        self.assertIn(f"- [ ] {row}\n", text, "precondition: the row is open in §6")
        summary.write_text(text.replace(f"- [ ] {row}\n", "".join(f"{ln}\n" for ln in lines), 1),
                           encoding="utf-8")

    def tick(self, d: Path, row: str, as_: str | None = None) -> None:
        self.mark(d, row, f"- [x] {as_ or row}")


class GateRowsSettledThisRound(_Bundle):
    """(a), (b): a deferred gate row is not asked again while that gate passes cleanly."""

    def test_a_clean_pass_hides_all_three_forms(self) -> None:
        for name, gates in {"one row": [_gate("C4 x")],
                            "two gates share the check, both clean": [_gate("C4 x")] * 2}.items():
            with self.subTest(name):
                d = self.bundle([*GATE_ROWS, T5_A], gates=gates)
                self.assertEqual(self.rows(d), [f"{_V} — {_FITNESS}", T5_A])

    def test_a_clean_pass_settles_the_gates_own_row_and_nothing_said_about_it(self) -> None:
        """A finding that merely opens with the gate's name, or quotes its row, is a question
        like any other. A gate may be named after a 5/5/1 cell, and then every verdict on that
        cell opens with its name."""
        about = "C4 x passes, but nothing in it ever runs the new flag"
        quoting = f"nobody has looked into this row of the first round: {FLAKY}"
        verdict = "C4 Verification (red→green) — the red leg fails for another reason"
        d = self.bundle([about, quoting, verdict],
                        gates=[_gate("C4 x"), _gate("C4 Verification (red→green)")])
        self.assertEqual(self.rows(d), [f"{_V} — {_FITNESS}", about, quoting, verdict])

    def test_any_other_state_of_that_gate_shows_each_of_them_once(self) -> None:
        cases = {
            "pass, but flaky": [_gate("C4 x", flaky=True, attempts=["fail", "pass"])],
            "fail": [_gate("C4 x", "fail")],
            "unverifiable": [_gate("C4 x", "unverifiable")],
            "pending": [_gate("C4 x", "pending")],
            "deferred": [_gate("C4 x", "deferred")],
            "none": [_gate("C4 x", "none")],
            "no row with exactly that check": [_gate("C4 y"), _gate("C4 x y"), _gate("c4 x")],
            "one of two gates sharing the check fails": [_gate("C4 x"), _gate("C4 x", "fail")],
            "one of two gates sharing the check is flaky": [
                _gate("C4 x", flaky=True, attempts=["fail", "pass"]), _gate("C4 x")],
        }
        for name, gates in cases.items():
            with self.subTest(name):
                rows = self.rows(self.bundle(GATE_ROWS, gates=gates))
                # Once, even where this round's own row for that gate says the same.
                self.assertEqual([rows.count(text) for text in GATE_ROWS], [1, 1, 1], rows)

    def test_a_hidden_row_stays_in_the_ledger_and_shows_when_the_gate_is_unclean(self) -> None:
        d = self.bundle([FLAKY, T5_A], gates=[_gate("C4 x")])
        self.assertEqual((d / _LEDGER).read_text(encoding="utf-8"),
                         json.dumps({"items": [FLAKY, T5_A]}), "assembly must not rewrite it")
        self.assertNotIn(FLAKY, self.rows(d))
        # Neither its absence from §6 nor an edited tick that resembles it retires it.
        self.tick(d, T5_A, f"{FLAKY} (seen, environmental)")
        self.assertEqual(self.iterate(d), [FLAKY, T5_A])
        self.check_round(d, gates=[_gate("C4 x", "fail")])
        self.assertIn(FLAKY, self.rows(d))

    def test_a_gate_row_is_never_grouped(self) -> None:
        """Not even when the gate's `check` is a 5/5/1 label, or opens with one."""
        for check in ("C4 Verification (red→green)", "T5 Judgment — the repo's own lint"):
            with self.subTest(check):
                first, second = (f"{check} FLAKY — first run fail, confirm re-run pass — {w}"
                                 for w in ("a", "b"))
                d = self.bundle([first, T5_A, second, T5_B], gates=[_gate(check, "fail")])
                rows = self.rows(d)
                self.assertEqual((rows.count(first), rows.count(second)), (1, 1), rows)
                self.the_row(d, T5_A, T5_B)

    def test_a_tick_on_a_gate_that_still_cannot_run_is_about_this_round(self) -> None:
        """A ledger from before #409 holds the row this round's gate writes again. It is asked
        once, as this round's no-verdict row, whose tick cannot clear a deferred question."""
        d = self.bundle([UNVERIFIABLE], gates=[_gate("C4 x", "unverifiable")])
        self.assertEqual(self.rows(d).count(UNVERIFIABLE), 1)
        self.tick(d, UNVERIFIABLE)
        self.assertEqual(self.iterate(d), [UNVERIFIABLE])


class DeclaredDependencyParser(unittest.TestCase):
    """(c): the words alone, `none`, and an empty remainder declare no dependency."""

    NOTHING = [
        "NEEDS-HUMAN external dependency.",
        "all tools were here. No\nNEEDS-HUMAN external dependency.",
        "the build needed nothing new, so there is no\nNEEDS-HUMAN external dependency to raise",
        "this was an\nNEEDS-HUMAN external dependency-free build",
        "NEEDS-HUMAN external dependency: none",
        "NEEDS-HUMAN external dependency: none.",
        "- needs-human EXTERNAL DEPENDENCY: None",
        "* NEEDS-HUMAN external dependency — NONE.",
        "**NEEDS-HUMAN external dependency:** `none`.",
        "NEEDS-HUMAN external dependency:",
        "- NEEDS-HUMAN external dependency:   ",
        "NEEDS-HUMAN external dependency —",
        "**NEEDS-HUMAN external dependency:**",
    ]
    DECLARED = {
        "NEEDS-HUMAN external dependency: protoc — blocks the proto build": "protoc",
        "- NEEDS-HUMAN external dependency: docker — the gates need a daemon": "docker",
        "* needs-human External Dependency: etcd — no live cluster": "etcd",
        "NEEDS-HUMAN EXTERNAL DEPENDENCY: TIKV — the split-brain leg": "TIKV",
        # Not the documented form to the letter, and items before: still read, not dropped.
        "NEEDS-HUMAN external dependency - protoc": "protoc",
        "**NEEDS-HUMAN external dependency:** protoc — blocks the build": "protoc",
        "**NEEDS-HUMAN** external dependency: protoc — blocks the build": "protoc",
        "NEEDS-HUMAN undeclared external dependency: protoc — blocks the build": "protoc",
        "NEEDS-HUMAN external dependency (not in the brief): protoc — no build": "protoc",
        "NEEDS-HUMAN external dependency (protoc) — blocks the build": "protoc",
        # Only a bare `none` declares nothing.
        "NEEDS-HUMAN external dependency: nonesuch — blocks the build": "nonesuch",
        "NEEDS-HUMAN external dependency: none of the brokers — no topic": "none of the brokers",
    }

    def test_what_declares_nothing(self) -> None:
        for notes in self.NOTHING:
            with self.subTest(notes=notes):
                self.assertEqual(assemble._declared_external_deps(notes), [])
                self.assertEqual(dependency_halt.declared_dependencies(notes), [],
                                 "the Do halt reads the same marker")

    def test_what_still_declares_one(self) -> None:
        for notes, dep in self.DECLARED.items():
            with self.subTest(notes=notes):
                (item,) = assemble._declared_external_deps(notes)
                self.assertIn(dep, item)
                self.assertTrue(notes.endswith(item), "the item is the marker's remainder")
                self.assertIn(dep, dependency_halt.declared_dependencies(notes)[0])


class OneQuestionOneRow(_Bundle):
    """(d): the wordings of one 5/5/1 question are one row, on one physical line."""

    def test_the_ledgers_wordings_join_this_rounds_row(self) -> None:
        d = self.bundle([T5_A, C1_A, T5_B], review=_review(T5_NOW))
        row = self.the_row(d, T5_NOW, T5_A, T5_B)
        # It opens as the first wording's own row would, then the count, then the others:
        # this round's first, then the ledger's, oldest first.
        self.assertTrue(row.startswith(f"{T5_NOW} "), row)
        order = [row.index(part) for part in (T5_NOW, "raised 3×", T5_A, T5_B)]
        self.assertEqual(order, sorted(order), row)
        self.assertEqual(act._norm(row), act._norm(T5_NOW), "Act counts it under its old key")
        self.assertIn(C1_A, self.rows(d), "a single deferred finding renders as it always did")
        # C6 holds accept on the grouped row like on any other.
        self.assertIn(f"- [ ] {row}", flow.accept_blockers(d))

    def test_entries_alone_open_with_the_oldest_and_each_label_has_its_own_row(self) -> None:
        d = self.bundle([T5_A, C1_A, BARE, T5_B, C1_B])
        t5, c1 = self.the_row(d, T5_A, T5_B), self.the_row(d, C1_A, C1_B)
        for row, oldest in ((t5, T5_A), (c1, C1_A)):
            self.assertTrue(row.startswith(f"{oldest} "), row)
            self.assertIn("raised 2×", row)
            self.assertEqual(act._norm(row), act._norm(oldest))
        # Each group stands where its oldest entry stood.
        self.assertEqual(self.rows(d), [f"{_V} — {_FITNESS}", t5, c1, BARE])

    def test_the_ledger_an_auto_iterate_round_wrote(self) -> None:
        """End to end: the round defers its wording itself, and both of the next round's join
        it. Which reviewer wrote one is not told apart: one is an advisory leaf's."""
        d = self.bundle(None, review=_review("C4 Verification (red→green) — off by one", T5_A))
        self.assertEqual(self.auto_iterate(d), [T5_A])
        self.check_round(d, review=_review(T5_NOW),
                         leaves={"check-advisory-adversary.md": _bullets(T5_B)})
        row = self.the_row(d, T5_NOW, T5_B, T5_A)
        order = [row.index(part) for part in (T5_NOW, "raised 3×", T5_B, T5_A)]
        self.assertEqual(order, sorted(order), row)

    def test_a_wording_under_eight_words_keeps_its_own_row(self) -> None:
        seven = "T5 Judgment — check the prior art"
        eight = "T5 Judgment — check the prior art again"
        self.assertEqual((len(seven.split()), len(eight.split())), (7, 8), "precondition")
        d = self.bundle([seven, T5_A, eight], review=_review("T5 Judgment — see the tracker"))
        rows = self.rows(d)
        self.assertIn(seven, rows)
        self.assertIn("T5 Judgment — see the tracker", rows)
        (row,) = [r for r in rows if T5_A in r]
        self.assertIn(f'"{eight}"', row)
        # At exactly eight words the count comes after the words Act keys on.
        row = self.the_row(self.bundle([eight, T5_A]), eight, T5_A)
        self.assertEqual(act._norm(row), act._norm(eight))

    def test_one_wording_is_shown_once_and_has_no_count(self) -> None:
        again = {"review": _review(T5_A)}
        for name, ledger, check in (
                ("one entry, not raised this round", [T5_A], {}),
                ("raised again this round, word for word", [T5_A], again),
                ("raised again by two reviewers", [T5_A],
                 {**again, "leaves": {"check-advisory-adversary.md": _bullets(T5_A)}}),
                ("differing only in case and spacing", [T5_A, "  ".join(T5_A.upper().split())],
                 {})):
            with self.subTest(name):
                rows = [r for r in self.rows(self.bundle(ledger, **check))
                        if r.casefold().startswith("t5 judgment")]
                self.assertEqual(rows, [T5_A])

    def test_a_row_is_one_physical_line_and_changes_no_wording(self) -> None:
        broken = "T5 Judgment — prior  art\ncannot be checked\u2028in this clone at all"
        d = self.bundle([T5_A, broken])
        row = self.the_row(d, T5_A, "prior  art cannot be checked in this clone at all")
        self.tick(d, row)
        self.assertEqual(self.iterate(d), [])

    def test_an_entry_without_a_plain_label_keeps_its_own_row(self) -> None:
        placeholder = (f"{assemble._LEAF_STATUS_LABEL[assemble.LEAF_STATUS_HUMAN]} — "
                       "T5 Judgment — the advisory leaf never closed its report at all")
        lookalike = "T5 Judgment: the prior art is for a person to look up here"
        ledger = [BARE, placeholder, lookalike, T5_A]
        self.assertEqual(self.rows(self.bundle(ledger))[1:], ledger)


class RowsThatNeverJoin(_Bundle):
    """This round's IMPL, STANDING or no-verdict row of a label is another question than the
    deferred ones of that label: it stays its own row, and a tick on it clears none of them."""

    V_A = f"{_V} — nobody has said who is going to use the new flag"
    V_B = f"{_V} — the flag may have no user at all in this project"

    def kinds(self, impl: str, standing: str, note: str):
        """``(name, how a round raises it, the row it renders)`` for each kind that never joins."""
        note_file = {"check-advisory-decorrelation.md": _bullets(note)}
        yield "IMPL", {"review": _review(_impl(impl))}, impl
        yield "STANDING", {"review": _review(validation=standing.split(" — ", 2)[2])}, standing
        yield "no_verdict", {"leaves": note_file}, note

    def test_it_stays_its_own_row_and_its_tick_clears_no_deferred_question(self) -> None:
        standing = f"{_V} — whether this is worth shipping is for the human to say"
        for name, check, own in self.kinds(T5_NOW, standing, T5_NOW):
            ledger = [self.V_A, self.V_B] if name == "STANDING" else [T5_A, T5_B]
            with self.subTest(kind=name):
                d = self.bundle(ledger, **check)
                self.assertEqual(self.rows(d).count(own), 1, self.rows(d))
                grouped = self.the_row(d, *ledger)
                self.assertNotIn(own, grouped)
                self.assertIn("raised 2×", grouped)
                self.tick(d, own)
                self.assertEqual(self.iterate(d), ledger)

    def test_word_for_word_the_same_it_clears_nothing_but_itself(self) -> None:
        """The two rows then read the same, so one tick does not say which of them it is on: the
        question is cleared once both are ticked, and not before. That goes for a finding from
        the ledger, for a plan reviewer's, and for one that is both."""
        for name, check, text in self.kinds(T5_A, self.V_A, T5_A):
            for held, ledger, plan in (("deferred", [text], None), ("plan", None, [text]),
                                       ("both", [text], [text])):
                for left, still_asked in {("- [x] ", "- [ ] "): [text],   # one ticked, one open
                                          ("- [x] ",): [text],            # one ticked, one deleted
                                          ("- [x] ", "- [x] "): []}.items():
                    with self.subTest(kind=name, finding=held, rows=left):
                        d = self.bundle(ledger, plan=plan, **check)
                        self.assertEqual(self.rows(d).count(text), 2, self.rows(d))
                        self.mark(d, text)
                        self.mark(d, text, *(box + text for box in left))
                        self.sign_off(d, "iterate-do")
                        if ledger:
                            self.assertEqual(self.ledger(d), still_asked)
                        # The next round no longer raises the other row.
                        self.check_round(d)
                        self.assertEqual([r for r in self.rows(d) if r == text], still_asked)

    def test_worded_like_a_finding_in_a_grouped_row_it_is_still_another_checkbox(self) -> None:
        """A plan reviewer's finding, asked in a grouped row, beside a row of the same words that
        is not that question. A tick on that row alone clears the finding in neither record; a
        tick on the group clears it in both, whatever the other row's box says."""
        for name, check, a in self.kinds(T5_A, self.V_A, T5_A):
            b = self.V_B if name == "STANDING" else T5_B
            for other, group, still_asked in (
                    (["- [x] {a}"], ["- [ ] {row}"], [a, b]),
                    (["- [x] {a}"], [], [a, b]),                        # the group deleted
                    (["- [x] {a} — done"], ["- [ ] {row}"], [a, b]),
                    (["- [ ] {a}"], ["- [x] {row}"], []),
                    ([], ["- [x] {row}"], []),
                    (["- [x] {a}"], ["- [x] {row}"], []),
                    # …and the finding kept open on a line of its own, beside either.
                    (["- [ ] {a}"], ["- [x] {row}", "- [ ] {a}"], [a]),
                    (["- [x] {a}"], ["- [x] {row}", "- [ ] {a}"], [a])):
                for ledger in ([a, b], [b]):        # the plan finding deferred before, or not
                    with self.subTest(kind=name, other=other, group=group, ledger=len(ledger)):
                        d = self.bundle(ledger, plan=[a], **check)
                        self.assertEqual(self.rows(d).count(a), 1, "precondition: the other row")
                        (row,) = [r for r in self.rows(d) if a in r and b in r]
                        for text, lines in ((a, other), (row, group)):
                            self.mark(d, text, *(ln.format(a=a, row=row) for ln in lines))
                        self.assertEqual(self.iterate(d), [e for e in ledger if e in still_asked])
                        self.check_round(d)
                        self.assertEqual(self.asked(d, a, b), still_asked)


class TicksOnGroupedRows(_Bundle):
    """(e): a tick on a grouped row retires every entry in it; an open one retires none."""

    def grouped(self, ledger: list[str], *wordings: str, **check) -> tuple[Path, str]:
        d = self.bundle(ledger, **check)
        return d, self.the_row(d, *wordings)

    def test_a_ticked_row_retires_every_entry_in_it_and_no_other(self) -> None:
        for name, note in (("as rendered", ""), ("with a note", " — accepted, out of scope")):
            for action in ("iterate-do", "iterate-plan"):
                with self.subTest(name, action=action):
                    d, row = self.grouped([T5_A, C1_A, T5_B], T5_A, T5_B, T5_NOW,
                                          review=_review(T5_NOW))
                    self.tick(d, row, row + note)
                    self.assertEqual(self.iterate(d, action), [C1_A])

    def test_an_open_row_retires_none_of_them_and_is_asked_again(self) -> None:
        for name, note in (("as rendered", ""), ("with a note", " (owner: plan)")):
            with self.subTest(name):
                d, row = self.grouped([T5_A, C1_A, T5_B], T5_A, T5_B)
                self.mark(d, row, f"- [ ] {row}{note}")
                self.tick(d, C1_A)
                self.assertEqual(self.iterate(d), [T5_A, T5_B])
                self.check_round(d)
                self.the_row(d, T5_A, T5_B)

    def test_a_wording_kept_open_on_a_line_of_its_own_is_not_retired(self) -> None:
        for name, note in (("as the driver worded it", ""), ("with a note", " (owner: plan)")):
            with self.subTest(name):
                d, row = self.grouped([T5_A, T5_B], T5_A, T5_B)
                self.mark(d, row, f"- [x] {row}", f"- [ ] {T5_B}{note}")
                self.assertEqual(self.iterate(d), [T5_B])

    def test_an_edited_tick_that_could_be_another_row_retires_nothing(self) -> None:
        """The grouped row and this round's IMPL row of the label open alike. With a note added,
        the ticked line could be an edit of either, so it is read as neither — whichever of the
        two §6 lists first. Control: the same tick, with no IMPL row it could be."""
        like_a = "T5 Judgment — confirm the merged and closed prior art by a tracker search"
        like_now = "T5 Judgment — there is no remote here, so look the issue up in the tracker"
        for name, wordings, review, impl_row, raised_by in (
                ("the IMPL row is listed first", (T5_A, T5_B), _review(),
                 like_a, {"review": _review(_impl(like_a))}),
                ("the grouped row is listed first", (T5_NOW, T5_A, T5_B), _review(T5_NOW),
                 like_now, {"leaves": {"check-advisory-adversary.md":
                                       f"- NEEDS-HUMAN [impl] — {like_now}\n"}})):
            for round_, expected in (({"review": review, **raised_by}, [T5_A, T5_B]),
                                     ({"review": review}, [])):
                with self.subTest(name, expected=expected):
                    d, row = self.grouped([T5_A, T5_B], *wordings, **round_)
                    self.assertEqual(impl_row in self.rows(d), bool(expected), "precondition")
                    noted = f"{row} — accepted"
                    self.assertTrue(autoiterate._same_finding(impl_row, noted), "precondition")
                    self.tick(d, row, noted)
                    self.assertEqual(self.iterate(d), expected)

    def test_a_line_that_shows_one_wording_clears_only_that_one(self) -> None:
        """One row per entry is what an older harness rendered. The human may also cut a grouped
        row down to one wording. Either way the ticked line shows one question, not the group."""
        for name, lines in {
            "the entry's own text": [f"- [x] {T5_A}", f"- [ ] {T5_B}"],
            "with a note, the other row deleted": [f"- [x] {T5_A} (checked, none found)"],
            "with a note, the other row open with one": [f"- [x] {T5_A} (checked)",
                                                         f"- [ ] {T5_B} (owner: plan)"],
        }.items():
            with self.subTest(name):
                d, row = self.grouped([T5_A, C1_A, T5_B], T5_A, T5_B)
                self.mark(d, row, *lines)
                self.assertEqual(self.iterate(d), [C1_A, T5_B])

    def test_an_older_summarys_gate_row_ticked_as_it_stands_still_retires(self) -> None:
        """…unless a copy of it, with a note, was left open beside it."""
        for name, more, left in (("alone", [], []),
                                 ("beside an open copy", [f"- [ ] {FLAKY} (owner: ops)"], [FLAKY])):
            with self.subTest(name):
                d = self.bundle([FLAKY, T5_A], gates=[_gate("C4 x")])
                self.mark(d, T5_A, f"- [ ] {T5_A}", f"- [x] {FLAKY}", *more)
                self.assertEqual(self.iterate(d), [*left, T5_A])

    def test_a_tick_given_before_the_round_was_deferred_clears_its_own_finding(self) -> None:
        """Auto-iterate defers this round's findings after §6 was rendered. By the time the ticks
        are read, two rows the human could tick one by one are one group in the ledger."""
        work = "C4 Verification (red→green) — off by one"
        d = self.bundle(None, review=_review(work, T5_A, T5_B))
        self.assertEqual(self.asked(d, T5_A, T5_B), [T5_A, T5_B])
        self.tick(d, T5_A)
        self.assertEqual(self.auto_iterate(d), [T5_B])

    def test_a_plan_finding_in_a_ticked_row_does_not_reopen(self) -> None:
        """An iterate-do keeps the plan advisory, so its findings have a record of their own
        (#603). A tick on the row that shows one clears it like the entries beside it; a finding
        the human left open, in the row or on a line of its own, stays open. One with a row of
        its own is cleared by an exact tick and by no other, as before."""
        for raised, ledger in (("this round only", [C1_A]), ("deferred before too", [C1_B, C1_A])):
            for name, lines, still_asked in (
                    ("ticked", ["- [x] {row}"], []),
                    ("ticked, with a note", ["- [x] {row} — accepted"], []),
                    ("ticked, and kept open on its own line",
                     ["- [x] {row}", f"- [ ] {C1_B} (owner: plan)"], [C1_B]),
                    ("cut down to it", [f"- [x] {C1_B}"], [C1_A]),
                    ("left open", ["- [ ] {row}"], [C1_A, C1_B])):
                with self.subTest(name, raised=raised):
                    d, row = self.grouped(ledger, C1_A, C1_B, plan=[C1_B, BARE])
                    self.mark(d, row, *(ln.format(row=row) for ln in lines))
                    self.tick(d, BARE, f"{BARE} (see the brief)")
                    self.assertEqual(self.iterate(d), [e for e in ledger if e in still_asked])
                    self.assertTrue((d / "plan-advisory-x.md").exists(), "precondition")
                    self.check_round(d)
                    self.assertEqual(self.asked(d, C1_A, C1_B), still_asked)
                    self.assertEqual(self.asked(d, BARE), [BARE], "an edited tick does not count")

    def test_when_the_rows_cannot_be_rebuilt_no_tick_is_read_and_the_iterate_goes_on(self) -> None:
        """It takes this round's gates and review to know which row a tick is on. Without them
        no tick is read: every finding is asked again, and nothing is lost."""
        d, row = self.grouped([T5_A, T5_B], T5_A, T5_B, plan=[BARE])
        self.tick(d, row)
        self.tick(d, BARE)
        (d / "check-gates.json").write_text("{torn", encoding="utf-8")
        self.assertEqual(self.iterate(d), [T5_A, T5_B])
        self.check_round(d)
        self.assertEqual(self.asked(d, T5_A, T5_B, BARE), [T5_A, T5_B, BARE])


class WhatStaysAsItWas(_Bundle):
    """(f): without a readable ledger to add to it, §6 is this round's rows, one each."""

    REVIEW = _review(T5_NOW, T5_A, C1_A)       # two wordings of one label, both of this round

    def test_with_no_ledger_section6_is_byte_identical(self) -> None:
        gates = [_gate("C4 x", flaky=True, attempts=["fail", "pass"]), _gate("C4 y", "fail"),
                 _gate("C4 z", "unverifiable")]
        d = self.bundle(None, gates=gates, review=self.REVIEW)
        section = (d / "SUMMARY.md").read_text(encoding="utf-8").rsplit("## 6. ", 1)[1]
        self.assertEqual(
            section.split("\n## 7.", 1)[0],
            "NEEDS-HUMAN — items the human must clear before sign-off\n"
            f"- [ ] {T5_NOW}\n- [ ] {T5_A}\n- [ ] {C1_A}\n- [ ] {_V} — {_FITNESS}\n"
            f"- [ ] C4 z unverifiable — o\n- [ ] {FLAKY}\n- [ ] C4 y FAILED (gating) — o\n")

    def test_an_unreadable_ledger_adds_one_fixed_row_and_is_not_rewritten(self) -> None:
        d = self.bundle(None, review=self.REVIEW, plan=[BARE])
        before = self.rows(d)
        (d / _LEDGER).write_text("{not json", encoding="utf-8")
        assemble.assemble_summary(d, self.cfg)
        self.assertEqual(self.rows(d), [*before, autoiterate.UNREADABLE_LEDGER_ITEM])
        self.tick(d, T5_A)
        self.tick(d, BARE)
        self.sign_off(d, "iterate-do")
        self.assertEqual((d / _LEDGER).read_text(encoding="utf-8"), "{not json")
        # The plan reviewer's findings do not depend on the ledger: a tick on one still counts.
        self.check_round(d, review=self.REVIEW)
        self.assertEqual(self.asked(d, T5_A, BARE), [T5_A])


if __name__ == "__main__":
    unittest.main()

"""§6 asks each open question once: what the deferred ledger adds to it, and what a tick on
one of its rows retires (issue #642; stdlib unittest).

An auto-iterate round holds its HUMAN findings in ``deferred-findings.json``, and every later
§6 listed them exactly as they were written: a gate's row long after that gate had recovered,
one question once for every way a reviewer had worded it, and a sentence of
``build-notes.md`` that merely wrapped before the words "NEEDS-HUMAN external dependency".

What §6 must do instead: a gate that passes cleanly hides its own old row, which stays in the
ledger (``ACleanPassSettlesTheGatesOwnRow``); a line that names no dependency declares none
(``ProseDeclaresNoDependency``); the wordings under one 5/5/1 label are one row
(``OneRowPerLabel``); and a tick clears what its own checkbox stands for
(``ATickClearsWhatItsRowShows``, ``APlanFindingInTheRow``). A bundle with no ledger renders as
it always did (``WithoutAReadableLedger``).

Load-bearing negatives: nothing the human has not cleared may vanish. A gate that is red,
flaky, not run or gone hides nothing; a row that cannot hold a deferred question never joins
one; and no tick clears a wording its row no longer shows, or one that only reads the same.

Every round here goes through the production beats: real gate commands,
``assemble.assemble_summary``, ``flow._maybe_auto_iterate`` for an unattended round, and
``signoff.record`` + ``driver.advance`` for the human's. Only API that predates the fix is
called, so with the fix reverted the module loads and fails on the behaviour.
"""

from __future__ import annotations

import functools
import io
import itertools
import json
import re
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import (act, assemble, autoiterate, dependency_halt, driver, flow, gates,
                          signoff, state)
from pdca_harness.config import Config, LeafConfig

_LEDGER = "deferred-findings.json"

# One question, as three rounds worded it.
_HAND = "T5 Judgment — confirm the merged and closed prior art by hand"
_CLONE = "T5 Judgment — prior art cannot be checked in this clone"
_REMOTE = "T5 Judgment — no remote here, so confirm the prior art"
# Another label, and no label.
_SPEC = "C1 Spec — the brief never says which config file wins"
_PLAIN = "src/x.py:12 — the retry loop swallows the first failure"
# Implementation work, so an unattended round has something to rebuild for.
_DEFECT = "C4 Verification (red→green) — off-by-one"
# The row a reviewer writes every round, whatever it found.
_STANDING = "Validation — fitness-to-purpose — fitness is the human's call"

_RED = "echo '2 failed'; exit 1"
_CANNOT_RUN = "echo 'PDCA-UNVERIFIABLE: no runtime here'"


def _gate(cmd: str = "true", *, id: str = "g1", tier: str = "C4", label: str = "verify",
          **more) -> dict:
    return {"id": id, "tier": tier, "label": label, "scope": "bundle", "gating": True,
            "cmd": cmd, **more}


def _gate_rows(check: str) -> list[str]:
    """A deferred row of gate ``check`` in each form assembly writes. The last one is only in
    a ledger older than #409."""
    return [f"{check} FLAKY — first run fail, confirm re-run pass (attempts: fail → pass); "
            "recorded pass. Confirm the red sample was environmental, not the patch — 1 failed",
            f"{check} FAILED (gating) — 1 failed, 12 passed",
            f"{check} unverifiable — the container never came up"]


def _review(*findings: str, tag: str = "") -> str:
    """The reviewer's 5/5/1 verdict table: NEEDS-HUMAN (with ``tag``) on the cells of
    ``findings``, each `<label> — <basis>`; NEEDS-HUMAN on Validation; PASS on the rest."""
    cells = {label: ("PASS", "ok") for _e, label, _k, _o in gates.canonical_elements()}
    label, _, basis = _STANDING.rpartition(" — ")
    cells[label] = ("NEEDS-HUMAN", basis)
    for finding in findings:
        label, _, basis = finding.rpartition(" — ")
        cells[label] = (f"NEEDS-HUMAN{tag}", basis)
    rows = "".join(f"| {label} | {verdict} | {basis} |\n"
                   for label, (verdict, basis) in cells.items())
    return f"# Review\n\n| Item | Verdict | Basis |\n|---|---|---|\n{rows}"


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.cfg = Config(
            root=self.tmp, bundle_root=self.tmp / "results", process_dir=self.tmp / "process",
            templates_dir=self.tmp / "templates", default_branch="main",
            tracker_system="github", tracker_url="", issue_id_example="#1",
            builder=LeafConfig(mode="stub", family="claude"),
            reviewer=LeafConfig(mode="stub", family="codex"),
            auto_iterate=True, max_auto_iters=3, size_signal={"rounds": 0})
        self.n = 0

    def _flaky(self, **more) -> dict:
        """A gate that fails its first run and passes the confirm re-run."""
        self.n += 1
        ran = self.tmp / f"ran-{self.n}"
        return _gate(f'test -e "{ran}" || {{ touch "{ran}"; echo "1 failed"; exit 1; }}; echo ok',
                     **more)

    # --- the beats -----------------------------------------------------------------------
    def _check(self, d: Path | None = None, *, ledger: list[str] | None = None,
               gate: list[dict] | None = None, review: str = _review(), adversary: str = "",
               notes: str = "", settled_later: bool = False) -> Path:
        """One Do and Check round, up to sign-off: on ``d``, or on a new bundle that starts
        with ``ledger``."""
        if d is None:
            self.n += 1
            d = self.cfg.bundle(str(self.n))
            d.mkdir(parents=True)
        if not (d / "brief.md").exists():
            (d / "brief.md").write_text("- **Slug:** ai\n", encoding="utf-8")
        if ledger is not None:
            (d / _LEDGER).write_text(json.dumps({"items": ledger}), encoding="utf-8")
        (d / "patch.diff").write_text("--- a\n+++ b\n", encoding="utf-8")
        if notes:
            (d / "build-notes.md").write_text(notes, encoding="utf-8")
        self.cfg.gates_checks = [_gate()] if gate is None else gate
        with redirect_stderr(io.StringIO()):
            gates.run_gates(d, self.cfg, defer_settled=settled_later)
        # After the gates, as in the Check beat: a gate run refuses their output (#909).
        (d / "check-review.md").write_text(review, encoding="utf-8")
        if adversary:
            (d / "check-advisory-adversary.md").write_text(adversary, encoding="utf-8")
        assemble.assemble_summary(d, self.cfg)
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)
        return d

    def _iterate(self, d: Path, action: str = "iterate-do") -> list[str]:
        """The human iterates on §6 as it stands. Returns what the ledger still holds."""
        signoff.record(d / "SUMMARY.md", action=action, by="human", date="2026-10-10")
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            driver.advance(d, self.cfg)
        return self._ledger(d)

    def _auto(self, d: Path) -> list[str]:
        """An unattended round: the driver defers §6's HUMAN findings and iterates."""
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertTrue(flow._maybe_auto_iterate(self.cfg, d, by="", today="2026-10-10",
                                                     apply_now=False))
            driver.advance(d, self.cfg)
        return self._ledger(d)

    # --- the files -----------------------------------------------------------------------
    @staticmethod
    def _ledger(d: Path) -> list[str]:
        return json.loads((d / _LEDGER).read_text(encoding="utf-8"))["items"]

    @staticmethod
    def _section6(d: Path) -> str:
        """The §6 assembly wrote, from its heading to the next one."""
        text = (d / "SUMMARY.md").read_text(encoding="utf-8")
        return "## 6." + text.rsplit("## 6.", 1)[1].split("\n## ", 1)[0]

    def _rows(self, d: Path, count: int | None = None) -> list[str]:
        """Every §6 row but ``_STANDING``, checkbox stripped. Each line of §6 is one open row."""
        lines = [line for line in self._section6(d).splitlines()[1:] if line]
        for line in lines:
            self.assertRegex(line, r"^- \[ \] \S", "a §6 row spans more than one line")
        rows = [line[len("- [ ] "):] for line in lines if line != f"- [ ] {_STANDING}"]
        if count is not None:
            self.assertEqual(len(rows), count, rows)
        return rows

    def _group(self, d: Path, *wordings: str) -> str:
        """The ONE §6 row that holds ``wordings``, in the shape criterion (d) gives it."""
        holding = [row for row in self._rows(d) if any(w in row for w in wordings)]
        self.assertEqual(len(holding), 1, "one question, one row")
        [row] = holding
        self.assertTrue(row.startswith(wordings[0]), row)
        self.assertIn(f"raised {len(wordings)}×", row)
        end = 0
        for wording in wordings:            # each after the one before it: one may quote another
            at = row.find(wording, end)
            self.assertNotEqual(at, -1, f"not in full, or not in that order: {wording}\n{row}")
            end = at + len(wording)
        self.assertEqual(act._norm(row), act._norm(wordings[0]), "Act would count a new signal")
        return row

    def _mark(self, d: Path, row: str, edited: str | None = None, *, box: str = "x",
              nth: int = 0) -> None:
        """The human's hand on SUMMARY.md: tick the ``nth`` open row that reads ``row``, or
        leave it as ``edited``. An empty ``box`` deletes the line."""
        summary = d / "SUMMARY.md"
        head, _, body = summary.read_text(encoding="utf-8").rpartition("## 6.")
        lines = body.split("\n")
        at = [i for i, line in enumerate(lines) if line == f"- [ ] {row}"]
        self.assertGreater(len(at), nth, f"no such open row: {row}")
        text = row if edited is None else edited
        lines[at[nth]:at[nth] + 1] = [f"- [{box}] {text}"] if box else []
        summary.write_text(f"{head}## 6." + "\n".join(lines), encoding="utf-8")


class ACleanPassSettlesTheGatesOwnRow(_Base):
    """Criteria (a) and (b). The entry is a statement about a gate this round ran again, so a
    clean pass answers it. Anything less than that leaves it open."""

    def test_only_a_clean_pass_of_every_row_with_that_check_hides_it(self) -> None:
        verify = "C4 verify"
        rounds = {     # what this round recorded for the gate → is its old row settled?
            "pass": (verify, [_gate()], True),
            "two gates of that name, both pass": (verify, [_gate(), _gate(id="g2")], True),
            "pass, but flaky": (verify, [self._flaky()], False),
            "fail": (verify, [_gate(_RED)], False),
            "unverifiable": (verify, [_gate(_CANNOT_RUN)], False),
            "pending": (verify, [_gate(rounds="settled")], False),
            "deferred": ("T4 contribution", [_gate("echo 'PDCA-DEFERRED: drafted at publish'",
                                                   tier="T4", label="contribution")], False),
            "none": ("C4 Verification (red→green)", [_gate(tier="T3", label="suite")], False),
            "no such row": (verify, [_gate(tier="T3", label="suite")], False),
            "two gates of that name, one flaky": (
                verify, [_gate(), self._flaky(id="g2")], False),
            "two gates of that name, one fails": (
                verify, [_gate(_RED), _gate(id="g2")], False),
        }
        for name, (check, gate, settled) in rounds.items():
            with self.subTest(this_round=name):
                entries = _gate_rows(check)
                d = self._check(ledger=entries, gate=gate, settled_later=name == "pending")
                if name in ("fail", "unverifiable", "pending", "deferred", "none"):
                    record = json.loads((d / "check-gates.json").read_text(encoding="utf-8"))
                    self.assertEqual([r["result"] for r in record["rows"] if r["check"] == check],
                                     [name], "precondition")
                self.assertEqual([row for row in self._rows(d) if row in entries],
                                 [] if settled else entries)

    def test_a_clean_gate_hides_no_row_but_its_own(self) -> None:
        # `C4 verify` passes cleanly. None of these is that gate's row, or not for certain.
        others = {
            "a longer name": "C4 verify-docs FAILED (gating) — 2 failed",
            "a shorter name": "verify FAILED (gating) — 2 failed",
            "another case": "c4 verify FAILED (gating) — 2 failed",
            "a finding about the gate": "C4 verify — it never reaches the changed branch",
            "a gate that is gone, whose name reads like a row of this one":
                "C4 verify FLAKY — quarantined tests FAILED (gating) — 2 failed",
        }
        two_readings = list(others.values())[-1]
        d = self._check(ledger=list(others.values()))
        for name, entry in others.items():
            with self.subTest(entry=name):
                self.assertIn(entry, self._rows(d))
        # That last gate is back and clean. Its row can still be about `C4 verify`, so that one
        # has to be clean too.
        back = _gate(id="g2", label="verify FLAKY — quarantined tests")
        for verify, settled in ((_gate(_RED), False), (_gate(), True)):
            with self.subTest(verify=verify["cmd"]):
                self._iterate(d)
                self._check(d, gate=[verify, back])
                self.assertEqual(two_readings not in self._rows(d), settled)

    def test_hidden_is_not_gone_a_later_round_shows_it_again(self) -> None:
        """(b), over the rounds that produce it: the ledger holds the row assembly itself wrote
        for a flaky gate, and hiding it writes nothing."""
        def suite(cmd: str = "true") -> dict:
            return _gate(cmd, tier="T3", label="suite")

        d = self._check(gate=[self._flaky(tier="T3", label="suite")], review=_review(_DEFECT))
        [flaky] = [row for row in self._rows(d) if row.startswith("T3 suite FLAKY — ")]
        self.assertEqual(self._auto(d), [flaky])
        before = (d / _LEDGER).read_bytes()
        self._check(d, gate=[suite()], review=_review(_DEFECT))
        self.assertEqual(self._rows(d), [_DEFECT], "the gate recovered, so nobody is asked")
        self._auto(d)                                 # and an unattended round drops nothing
        self.assertEqual((d / _LEDGER).read_bytes(), before)
        for name, gate in {"red": suite(_RED), "gone": _gate()}.items():
            with self.subTest(gate=name):
                self._check(d, gate=[gate])
                self.assertIn(flaky, self._rows(d))
                self.assertEqual(self._iterate(d), [flaky])

    def test_no_edited_tick_retires_a_hidden_row(self) -> None:
        flaky = _gate_rows("C4 verify")[0]
        edited = f"{flaky} (the runner was out of disk)"
        self.assertTrue(autoiterate._same_finding(flaky, edited), "precondition")
        d = self._check(ledger=[flaky, _PLAIN])
        self._mark(d, _PLAIN, edited)
        self.assertEqual(self._iterate(d), [flaky, _PLAIN])
        # Its own text, ticked, is the human's word on it: a §6 from before the update still
        # listed the row.
        self._check(d)
        self._mark(d, _PLAIN, flaky)
        self.assertEqual(self._iterate(d), [_PLAIN])

    def test_an_entry_this_rounds_own_gate_row_repeats_is_shown_once(self) -> None:
        for check, gate, retired in (
                ("T5 house lint", _gate(_RED, tier="T5", label="house lint"), True),
                # A no-verdict row: it is not deferred (#409), so its tick answers nothing the
                # ledger holds.
                ("C4 verify", _gate(_CANNOT_RUN), False)):
            with self.subTest(check=check):
                [entry] = self._rows(self._check(gate=[gate]))
                self.assertTrue(entry.startswith(check), entry)
                d = self._check(ledger=[entry], gate=[gate])
                self.assertEqual(self._rows(d), [entry])
                self._mark(d, entry)
                self.assertEqual(self._iterate(d), [] if retired else [entry])


class ProseDeclaresNoDependency(_Base):
    """Criterion (c): a line opens with the words "NEEDS-HUMAN external dependency" for more
    reasons than declaring one."""

    PROSE = (
        "NEEDS-HUMAN external dependency.",
        "NEEDS-HUMAN external dependency",
        "- needs-human external dependency.",
        # A sentence that wrapped just before the words.
        "NEEDS-HUMAN external dependency. The whole suite ran offline: nothing to install.",
        "NEEDS-HUMAN external dependency, and none was added: the change is stdlib only.",
        "NEEDS-HUMAN external dependency line was needed for this slice.",
        "NEEDS-HUMAN external dependency marker in these notes — the slice is stdlib only.",
        "NEEDS-HUMAN external dependency, although the brief names an external dependency: tar.",
        "NEEDS-HUMAN external dependency - the suite ran offline.",
        "NEEDS-HUMAN external dependency — everything it needs is in the tree.",
        # The marker, saying there is nothing to declare.
        "NEEDS-HUMAN external dependency: none",
        "NEEDS-HUMAN external dependency: none.",
        "- NEEDS-HUMAN external dependency: None.",
        "needs-human External Dependency: NONE",
        "**NEEDS-HUMAN external dependency:** none",
        "NEEDS-HUMAN external dependency — none",
        # The marker with nothing after its separator.
        "NEEDS-HUMAN external dependency:",
        "NEEDS-HUMAN external dependency:   ",
        "**NEEDS-HUMAN external dependency:**",
        "NEEDS-HUMAN external dependency —",
    )
    # line → its §6 item, in the words it always had.
    DECLARED = {
        "NEEDS-HUMAN external dependency: protoc — cannot compile the stubs":
            "external dependency: protoc — cannot compile the stubs",
        "  - NEEDS-HUMAN external dependency: a live etcd — the lease test never ran":
            "external dependency: a live etcd — the lease test never ran",
        "* needs-human External Dependency: `docker` — the gates need a daemon":
            "External Dependency: `docker` — the gates need a daemon",
        "NEEDS-HUMAN EXTERNAL DEPENDENCY: TiKV — NO CLUSTER HERE":
            "EXTERNAL DEPENDENCY: TiKV — NO CLUSTER HERE",
        "**NEEDS-HUMAN external dependency:** qemu — no image to boot":
            "external dependency:** qemu — no image to boot",
        # Not the documented form to the letter, and still a dependency someone named.
        "NEEDS-HUMAN external dependency: kubectl": "external dependency: kubectl",
        "NEEDS-HUMAN external dependency — helm — the chart was never rendered":
            "external dependency — helm — the chart was never rendered",
        "NEEDS-HUMAN (unlisted) external dependency: a GPU — the kernels were never run":
            "(unlisted) external dependency: a GPU — the kernels were never run",
        "NEEDS-HUMAN external dependency: none of the runners has KVM — the VM test is skipped":
            "external dependency: none of the runners has KVM — the VM test is skipped",
        "NEEDS-HUMAN external dependency: None — but only because the registry was up":
            "external dependency: None — but only because the registry was up",
    }

    def test_a_line_that_names_no_dependency_is_no_item(self) -> None:
        for line in self.PROSE:
            for notes in (line, f"This slice has no\n{line}\nThe rest is stdlib.\n"):
                with self.subTest(notes=notes):
                    self.assertEqual(assemble._declared_external_deps(notes), [])
                    self.assertEqual(dependency_halt.declared_dependencies(notes), [])

    def test_a_declared_dependency_still_is_one(self) -> None:
        for line, item in self.DECLARED.items():
            with self.subTest(line=line):
                self.assertEqual(assemble._declared_external_deps(line), [item])
        self.assertEqual(
            dependency_halt.declared_dependencies("\n".join(list(self.DECLARED)[:4])),
            ["protoc", "a live etcd", "docker", "TiKV"])

    def test_section_6_and_the_do_halt_see_only_the_declared_one(self) -> None:
        self.cfg.dependency_halt = True
        line, item = next(iter(self.DECLARED.items()))
        prose = "I added no\n" + "\n\nAgain, no\n".join(self.PROSE) + "\n"
        for name, notes, rows, named in (
                ("prose only", prose, [], None),
                ("a marker amid prose", f"{prose}\n{line}\n\n{prose}", [item], ["protoc"])):
            with self.subTest(build_notes=name):
                d = self._check(notes=notes)
                self.assertEqual(self._rows(d), rows)
                verdicts = dependency_halt.adjudicate(d, self.cfg)
                self.assertEqual(verdicts and [v.dependency for v in verdicts], named)


class OneRowPerLabel(_Base):
    """Criterion (d): the ledger's entries under one 5/5/1 label, and this round's own
    deferrable findings on that cell, are one row that shows every wording."""

    def test_the_wordings_of_one_label_are_one_row(self) -> None:
        """The brief's repro: a recovered gate's two rows, and one question asked three ways."""
        flaky, _, unverifiable = _gate_rows("C4 verify")
        d = self._check(ledger=[flaky, unverifiable, _HAND, _CLONE], review=_review(_REMOTE))
        self.assertEqual(self._rows(d), [self._group(d, _REMOTE, _HAND, _CLONE)])

    def test_this_rounds_wordings_come_first_then_the_ledgers_oldest_first(self) -> None:
        adversary = "T5 Judgment — nobody outside this clone has looked for a duplicate yet"
        d = self._check(ledger=[_CLONE, _SPEC, _HAND], review=_review(_REMOTE),
                        adversary=f"- NEEDS-HUMAN [human] — {adversary}\n")
        # The row stands where the label's first finding stood; `C1 Spec` has one wording.
        self.assertEqual(self._rows(d),
                         [self._group(d, _REMOTE, adversary, _CLONE, _HAND), _SPEC])
        # Nobody raised it this round: the ledger's oldest opens the row.
        d = self._check(ledger=[_CLONE, _SPEC, _HAND])
        self.assertEqual(self._rows(d), [self._group(d, _CLONE, _HAND), _SPEC])

    def test_a_repeat_or_another_case_makes_no_second_row(self) -> None:
        shouted = "T5 JUDGMENT — someone has to look for the prior art outside this clone"
        again = _HAND.replace("confirm the merged", "CONFIRM the  merged")
        d = self._check(ledger=[_HAND, _PLAIN, shouted, "", f" {_PLAIN.upper()}"],
                        review=_review(again))
        self.assertEqual(self._rows(d), [self._group(d, again, shouted), _PLAIN])

    def test_one_wording_reads_as_it_always_did(self) -> None:
        for name, review in {"nobody raised it again": _review(),
                             "raised again, word for word": _review(_HAND)}.items():
            with self.subTest(this_round=name):
                self.assertEqual(self._rows(self._check(ledger=[_HAND], review=review)), [_HAND])

    def test_act_still_counts_the_signal_whatever_the_count(self) -> None:
        # `act._norm` keys a signal by the row's first eight words, the dash included. A
        # wording of eight fills that key; one of seven does not, so it stays its own row.
        eight = "T5 Judgment — prior art was never checked"
        seven = "T5 Judgment — prior art never checked"
        self.assertEqual([len(w.split()) for w in (eight, seven)], [8, 7])
        for more in (1, 8, 9, 11):
            with self.subTest(wordings=more + 1):
                others = [f"T5 Judgment — reviewer {i} could not look for prior art"
                          for i in range(more)]
                d = self._check(ledger=[eight, seven, *others])
                self.assertEqual(self._rows(d), [self._group(d, eight, *others), seven])

    def test_a_wording_with_line_breaks_is_still_one_line_with_one_box(self) -> None:
        broken = "T5 Judgment — prior art\n- [ ] was not checked\r\nin this clone at all"
        d = self._check(ledger=[_HAND, broken, _REMOTE])
        row = self._group(d, _HAND, " ".join(broken.splitlines()), _REMOTE)
        self.assertEqual(self._rows(d), [row])
        self._mark(d, row)
        self.assertEqual(self._iterate(d), [])

    def test_a_row_that_holds_no_deferred_question_never_joins(self) -> None:
        """One subtest per kind. Such a row stays as it was written, and a tick on it, as
        rendered or edited, answers nothing the ledger holds."""
        goal = "Validation — fitness-to-purpose — "
        standing = f"{goal}the human decides whether this is the right fix"
        lint = _gate(tier="T5", label="Judgment — the repo's own lint", rounds="settled")
        kinds = {
            "IMPL": (_REMOTE, [_HAND, _CLONE], {"review": _review(_REMOTE, tag=" [impl]")}),
            "STANDING": (standing, [f"{goal}the guide still tells operators to do it by hand",
                                    f"{goal}no operator has asked for this so far"],
                         {"review": _review(standing)}),
            "no_verdict": ("T5 Judgment — the repo's own lint NOT RUN on this patch",
                           [_HAND, _CLONE], {"gate": [lint], "settled_later": True}),
        }
        for kind, (opening, ledger, this_round) in kinds.items():
            with self.subTest(kind=kind):
                d = self._check(ledger=ledger, **this_round)
                [own] = [it for it in assemble.collect_needs_human(d, self.cfg)
                         if it.text.startswith(opening)]
                self.assertEqual("no_verdict" if own.no_verdict else own.kind.upper(), kind,
                                 "precondition")
                self.assertEqual(act._norm(f"{own.text} …"), act._norm(own.text),
                                 "precondition: nothing but its kind keeps it out")
                self.assertEqual(self._rows(d), [own.text, self._group(d, *ledger)])
                for edited in (own.text, f"{own.text} (seen)"):
                    self._mark(d, own.text, edited)
                    self.assertEqual(self._iterate(d), ledger)
                    self._check(d, **this_round)

    def test_a_gates_row_is_never_grouped(self) -> None:
        cell = "C4 Verification (red→green)"
        questions = [f"{cell} — nobody has seen the new test go red yet",
                     f"{cell} — the red leg failed on an import, not on the defect"]
        for check, ledger in (
                (cell, questions),
                # Gates an instance named like a finding, and that are gone from its matrix:
                # nothing but the form after the name is left to know their rows by.
                ("T5 Judgment — the repo's own lint", [_HAND, _CLONE]),
                ("T5 Judgment —", [_HAND, _CLONE])):
            for entry in _gate_rows(check):
                with self.subTest(entry=entry[:60]):
                    d = self._check(ledger=[ledger[0], entry, ledger[1]],
                                    gate=[_gate(tier="T3", label="suite")])
                    row = self._group(d, *ledger)
                    self.assertEqual(self._rows(d), [row, entry])
                    self._mark(d, row)
                    self.assertEqual(self._iterate(d), [entry])

    def test_only_a_label_groups(self) -> None:
        """Entries under a leaf-status label, or under none, keep a row each, however alike."""
        status = "leaf produced no usable verdict (needs a human)"
        self.assertIn(status, assemble.FINDING_LABELS, "precondition")
        ledger = [_PLAIN, f"{_PLAIN} and the second",
                  f"{status} — the adversary returned an empty file", f"{status} — it timed out",
                  "T5 Judgment: prior art was never checked in this clone",
                  "T5 Judgment: prior art was never checked in that clone",
                  f"see also {_HAND}", f"see also {_CLONE}"]
        self.assertEqual(self._rows(self._check(ledger=ledger)), ledger)


class ATickClearsWhatItsRowShows(_Base):
    """Criterion (e), and its limits: one tick on a grouped row is consent for every wording
    the row shows, and for nothing else."""

    # Wordings that are hard to tell apart: these hold _CLONE's own words, and the last two only
    # read alike.
    _OPENING = f"{_CLONE}, and nobody has a second one"
    _QUOTING = f"T5 Judgment — nobody has answered “{_CLONE}” so far"
    _ENDING = f"T5 Judgment — round 1 said it as well: {_CLONE}"
    _NEAR = "T5 Judgment — the merged prior art was never compared with this patch"
    _TWIN = "T5 Judgment — the merged prior art was never compared with the issue"

    def test_a_tick_on_a_grouped_row_retires_every_entry_in_it(self) -> None:
        for action in ("iterate-do", "iterate-plan"):
            with self.subTest(action=action):
                d = self._check(ledger=[_HAND, _PLAIN, _CLONE], review=_review(_REMOTE))
                self._mark(d, self._group(d, _REMOTE, _HAND, _CLONE))
                self.assertEqual(self._iterate(d, action), [_PLAIN])

    def test_one_left_open_retires_none(self) -> None:
        d = self._check(ledger=[_HAND, _CLONE, _PLAIN], review=_review(_REMOTE))
        self._group(d, _REMOTE, _HAND, _CLONE)
        self._mark(d, _PLAIN)
        self.assertEqual(self._iterate(d), [_HAND, _CLONE])

    def test_an_edited_row_left_open_keeps_what_it_could_still_ask(self) -> None:
        """Even a wording the human ticked on another line: the last one in each ledger here."""
        near = _CLONE.replace("this clone", "that clone")
        short = "T5 Judgment — is it ok to do so"      # too short to be known by its words
        for name, ledger, edit in (
                ("a note after it", [_HAND, _CLONE], lambda row: f"{row} (owner: plan)"),
                ("a note after a short wording", [_HAND, short],
                 lambda row: f"{row} (owner: plan)"),
                ("that wording edited", [_HAND, _CLONE],
                 lambda row: row.replace("in this clone", "in the clone")),
                ("a wording edited that could be that one or its near-twin",
                 [_HAND, near, _CLONE], lambda row: row.replace("in this clone", "in a clone")),
                ("cut down to that one", [_HAND, _CLONE], lambda row: f"{_CLONE} (owner: plan)")):
            with self.subTest(left_open=name):
                d = self._check(ledger=[*ledger, _PLAIN])
                row = self._group(d, *ledger)
                self.assertNotEqual(edit(row), row, "precondition")
                self._mark(d, row, edit(row), box=" ")
                self._mark(d, _PLAIN, ledger[-1])
                self.assertEqual(self._iterate(d), [*ledger, _PLAIN])

    def test_a_row_the_human_split_is_read_line_by_line(self) -> None:
        """Consent for some of the wordings: one of them on a line of its own."""
        impl = {"review": _review(_CLONE, tag=" [impl]")}
        for name, this_round, box, own_box, kept in (
                ("the rest open, that one ticked", {}, " ", "x", [_HAND]),
                ("the rest ticked, that one open", {}, "x", " ", [_CLONE]),
                # That line reads like this round's implementation work, and is one too many.
                ("the same, beside a row worded like it", impl, "x", " ", [_CLONE])):
            with self.subTest(split=name):
                d = self._check(ledger=[_HAND, _CLONE], **this_round)
                row = self._rows(d)[-1]
                rest = row.replace(_CLONE, "") if box == " " else row
                self._mark(d, row, f"{rest}\n- [{own_box}] {_CLONE}", box=box)
                self.assertEqual(self._iterate(d), kept)

    def test_a_note_on_the_ticked_row_does_not_get_in_the_way(self) -> None:
        ledger = [_HAND, _REMOTE, _CLONE, _PLAIN, self._QUOTING, f"{_REMOTE} again"]
        for name, edit in {
                "after it": lambda row: f"{row} (checked on the forge)",
                "before it": lambda row: f"done: {row}",
                "inside it, twice": lambda row: row.replace(f"{_HAND} (", f"{_HAND}: done (")
                                                   .replace(f"{_REMOTE}”", f"{_REMOTE}: too”"),
                "in place of the count": lambda row: re.sub(r"\(raised [^)]*\)", "ok", row),
                "and its quotes retyped": lambda row: re.sub("(?<=[:·] )“|”(?= ·|$)", '"', row),
                "in place of a wording's end": lambda row: row.replace(
                    "closed prior art by hand (", "("),
                "in place of the end of one that opens with another": lambda row: row.replace(
                    "prior art again", "prior art once more"),
        }.items():
            with self.subTest(note=name):
                d = self._check(ledger=ledger)
                row = self._rows(d, 2)[0]
                self.assertNotEqual(edit(row), row, "precondition")
                self._mark(d, row, edit(row))
                self.assertEqual(self._iterate(d), [_PLAIN])

    @staticmethod
    def _without(row: str, wording: str) -> str:
        """``row`` once the human deleted that wording from it: its opening, or its own quote and
        not one inside another wording."""
        own = re.escape(wording)
        return re.sub(rf"^{own}(?= \(raised)|(?<=[:·] “){own}(?=”)", "", row)

    def test_a_wording_deleted_from_the_row_is_not_cleared_by_its_tick(self) -> None:
        """Every way to delete some of the wordings: the tick clears those the row still shows,
        and the deleted ones stay. It still says `raised 3×`, which is no evidence."""
        for wordings in ([_CLONE, self._OPENING, self._QUOTING], [self._NEAR, self._TWIN]):
            for ledger in map(list, itertools.permutations(wordings)):
                for cut in itertools.product((False, True), repeat=len(ledger)):
                    with self.subTest(ledger=ledger, deleted=cut):
                        deleted = list(itertools.compress(ledger, cut))
                        d = self._check(ledger=ledger)
                        row = self._group(d, *ledger)
                        edited = functools.reduce(self._without, deleted, row)
                        self.assertIn(f"raised {len(ledger)}×", edited, "precondition")
                        self._mark(d, row, edited)
                        self.assertEqual(self._iterate(d), deleted)

    def test_nor_is_one_whose_words_another_wording_still_holds(self) -> None:
        """One wording deleted, another edited: what the row says there could be left over from
        either, so its tick clears neither. It clears the third, which has a note beside it."""
        short = "T5 Judgment — is it ok to do so"
        asking = f"T5 Judgment — the maintainers never answered the question “{_CLONE}”"
        for name, (deleted, other, edited) in {
            "quotes it, and has a note":
                (_CLONE, self._QUOTING, f"{self._QUOTING} (asked)"),
            "opens with it, and has a note":
                (_CLONE, self._OPENING, f"{self._OPENING} (asked)"),
            "ends with it, and has a note":
                (_CLONE, self._ENDING, f"asked: {self._ENDING}"),
            "reads like it, and has a note":
                (self._TWIN, self._NEAR, f"{self._NEAR} (asked)"),
            "quotes it, and is reworded":
                (_CLONE, self._QUOTING, self._QUOTING.replace("nobody has", "no one")),
            "quotes it, and is reworded in the quote":
                (_CLONE, asking, asking.replace("in this clone", "in the clone")),
            "opens with it, and is reworded there":
                (_CLONE, self._OPENING, self._OPENING.replace("in this clone", "in here")),
            "ends with it, and is reworded":
                (_CLONE, self._ENDING, self._ENDING.replace("round 1", "round one")),
            "opens with it, too short to be known by its words, and is reworded":
                (short, f"{short} without asking upstream", f"{short} without telling upstream"),
        }.items():
            with self.subTest(the_other=name):
                d = self._check(ledger=[_HAND, other, deleted])
                row = self._group(d, _HAND, other, deleted)
                left = self._without(row, deleted)
                self.assertNotEqual(left, row, "precondition")
                self.assertEqual(left.count(other), 1, "precondition")
                self._mark(d, row, left.replace(other, edited).replace(_HAND, f"{_HAND}: done"))
                self.assertEqual(self._iterate(d), [other, deleted])

    def test_a_lone_finding_that_quotes_is_read_whole(self) -> None:
        """“ and ” join the wordings of a grouped row, and they occur in any finding."""
        finding = "the “fast” path skips the lock that the slow one takes"
        for name, box, elsewhere, kept in (
                ("ticked", "x", _PLAIN, []),
                ("left open, and its own text ticked", " ", finding, [finding, _PLAIN])):
            with self.subTest(reworded_and=name):
                d = self._check(ledger=[finding, _PLAIN])
                self._mark(d, finding, finding.replace("takes", "holds"), box=box)
                self._mark(d, _PLAIN, elsewhere)
                self.assertEqual(self._iterate(d), kept)

    def test_a_row_cut_down_to_one_wording_clears_that_one(self) -> None:
        d = self._check(ledger=[_HAND, _CLONE])
        self._mark(d, self._group(d, _HAND, _CLONE), _CLONE)
        self.assertEqual(self._iterate(d), [_HAND])

    def test_a_tick_that_could_be_on_two_rows_clears_neither(self) -> None:
        """This round's own row of the same label is implementation work and reads like a
        wording in the group. Once edited, the ticked row could be either."""
        twin = f"{_HAND} and link it"
        for name, edited in {"the count kept": f"{twin} (raised 2×, see the log)",
                             "the count gone": f"{twin}, as discussed"}.items():
            with self.subTest(edited=name):
                self.assertTrue(autoiterate._same_finding(twin, edited), "precondition")
                self.assertTrue(autoiterate._same_finding(_HAND, edited), "precondition")
                d = self._check(ledger=[_HAND, _CLONE], review=_review(twin, tag=" [impl]"))
                own, group = self._rows(d, 2)
                self.assertEqual(own, twin)
                self._mark(d, group, edited)
                self._mark(d, own, box="")
                self.assertEqual(self._iterate(d), [_HAND, _CLONE])
                # Control: with no such row, the same tick can only be on the group.
                d = self._check(ledger=[_HAND, _CLONE])
                self._mark(d, self._group(d, _HAND, _CLONE), edited)
                self.assertEqual(self._iterate(d), [_CLONE])

    def test_an_identically_worded_row_answers_only_for_itself(self) -> None:
        """This round tagged a question `[impl]` that the ledger holds for the human, word for
        word. The two rows read the same, and each tick is its own row's."""
        this_round = {"review": _review(_HAND, tag=" [impl]")}
        d = self._check(ledger=[_HAND], **this_round)
        self.assertEqual(self._rows(d), [_HAND, _HAND])
        self._mark(d, _HAND, nth=0)                      # this round's: it stands first
        self.assertEqual(self._iterate(d), [_HAND])
        self._check(d, **this_round)
        self._mark(d, _HAND, nth=1)                      # the deferred one
        self.assertEqual(self._iterate(d), [])
        # With one of the two deleted, nothing says which one the tick is on.
        for edited in (_HAND, f"{_HAND} (seen)"):
            with self.subTest(the_other=edited):
                d = self._check(ledger=[_HAND], **this_round)
                self._mark(d, _HAND, box="")
                self._mark(d, _HAND, edited)
                self.assertEqual(self._iterate(d), [_HAND])

    def test_a_section_6_with_a_row_per_entry_still_retires_by_row(self) -> None:
        """A SUMMARY an older harness assembled gave each entry a row of its own."""
        d = self._check(ledger=[_HAND, _CLONE, _SPEC])
        self._mark(d, self._group(d, _HAND, _CLONE), f"{_HAND}\n- [ ] {_CLONE}")
        self.assertEqual(self._iterate(d), [_CLONE, _SPEC])

    def test_unattended_rounds_add_wordings_and_retire_nothing(self) -> None:
        """The issue's third fault, end to end: the reviewer rewords one question every round,
        nobody is watching, and the human is asked once at the end."""
        d = self._check(review=_review(_DEFECT, _HAND))
        self.assertEqual(self._auto(d), [_HAND])
        self._check(d, review=_review(_DEFECT, _CLONE))
        self.assertEqual(self._rows(d), [_DEFECT, self._group(d, _CLONE, _HAND)])
        self.assertEqual(self._auto(d), [_HAND, _CLONE])
        self._check(d, review=_review(_REMOTE))
        row = self._group(d, _REMOTE, _HAND, _CLONE)
        self.assertEqual(self._rows(d), [row])
        self._mark(d, row)
        self.assertEqual(self._iterate(d), [])


class APlanFindingInTheRow(_Base):
    """A plan reviewer's finding (#603) under the same label joins the row like any deferrable
    finding. Only a checkbox that stands for it may record it as cleared."""

    def _planned(self, *plan: str, ledger: list[str], **this_round) -> Path:
        """A bundle whose plan reviewer raised ``plan``."""
        d = self._check(ledger=ledger)
        (d / "plan-advisory-x.md").write_text(
            "".join(f"- NEEDS-HUMAN — {finding}\n" for finding in plan)
            + f"\n{assemble.LEAF_COMPLETE_TRAILER}\n", encoding="utf-8")
        self._iterate(d)
        return self._check(d, **this_round)

    def test_a_tick_on_the_row_clears_it_for_good(self) -> None:
        for name, edited, returns in (("as rendered", "{}", []),
                                      # #603: only a row ticked as rendered clears one.
                                      ("annotated", "{} (seen)", [_CLONE])):
            with self.subTest(ticked=name):
                d = self._planned(_CLONE, ledger=[_HAND])
                row = self._group(d, _CLONE, _HAND)
                self._mark(d, row, edited.format(row))
                self.assertEqual(self._iterate(d), [])
                self._check(d)
                self.assertEqual(self._rows(d), returns)

    def test_a_tick_on_implementation_work_worded_the_same_does_not(self) -> None:
        this_round = {"review": _review(_CLONE, tag=" [impl]")}
        d = self._planned(_CLONE, ledger=[_HAND, _CLONE], **this_round)
        own, group = self._rows(d, 2)
        self.assertEqual(own, _CLONE)
        self._mark(d, own)
        self.assertEqual(self._iterate(d), [_HAND, _CLONE])
        self._check(d, **this_round)
        self.assertEqual(self._rows(d), [own, group])

    def test_neither_does_a_tick_on_the_row_once_it_is_cut_from_it(self) -> None:
        for name, ledger, kept in (("held only by Plan", [_HAND], []),
                                   ("in the ledger too", [_HAND, _CLONE], [_CLONE])):
            with self.subTest(wording=name):
                d = self._planned(_REMOTE, _CLONE, ledger=ledger)
                row = self._group(d, _REMOTE, _CLONE, _HAND)
                self._mark(d, row, row.replace(_CLONE, ""))
                self.assertEqual(self._iterate(d), kept)
                self._check(d)
                self.assertTrue(any(_CLONE in open_row for open_row in self._rows(d)),
                                "a finding nobody answered is gone")

    def test_a_reading_that_fails_clears_nothing_and_the_iterate_goes_on(self) -> None:
        d = self._planned(_CLONE, ledger=[_HAND])
        row = self._group(d, _CLONE, _HAND)
        self._mark(d, row)
        with mock.patch.object(assemble, "collect_needs_human", side_effect=OSError("gone")):
            self.assertEqual(self._iterate(d), [_HAND])
        self.assertEqual(state.state(d), state.PLANNED)
        self._check(d)
        self.assertEqual(self._rows(d), [row])


class WithoutAReadableLedger(_Base):
    """Criterion (f): hiding and grouping are about the ledger. No ledger, no change."""

    # Two findings on one label, a flaky, a red, an unrunnable and an owed gate, a declared
    # dependency: the text `main` rendered before the fix.
    SECTION_6 = """\
## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — the brief never says which config file wins
- [ ] T5 Judgment — confirm the merged and closed prior art by hand
- [ ] Validation — fitness-to-purpose — fitness is the human's call
- [ ] T5 Judgment — prior art cannot be checked in this clone
- [ ] off-by-one at src/x.py:12
- [ ] T3 suite unverifiable — no runtime here
- [ ] T3 slow NOT RUN on this patch — gate `g4` is `pending` (rounds = "settled"): accept is \
refused until it runs. Run `pdca run {n}`.
- [ ] C4 verify FLAKY — first run fail, confirm re-run pass (attempts: fail → pass); recorded \
pass (both runs in gate-logs/g1.log). Confirm the red sample was environmental, not the patch — ok
- [ ] T5 house lint FAILED (gating) — 2 failed
- [ ] external dependency: protoc — cannot compile the stubs
"""

    def _round(self) -> Path:
        return self._check(
            settled_later=True,
            gate=[self._flaky(), _gate(_RED, id="g2", tier="T5", label="house lint"),
                  _gate(_CANNOT_RUN, id="g3", tier="T3", label="suite"),
                  _gate(id="g4", tier="T3", label="slow", rounds="settled")],
            review=_review(_SPEC, _HAND),
            adversary=(f"- NEEDS-HUMAN [human] — {_CLONE}\n"
                       "- NEEDS-HUMAN [impl] — off-by-one at src/x.py:12\n"),
            notes="NEEDS-HUMAN external dependency: protoc — cannot compile the stubs\n")

    def test_with_none_section_6_is_byte_identical(self) -> None:
        d = self._round()
        self.assertFalse((d / _LEDGER).exists(), "precondition")
        self.assertEqual(self._section6(d),
                         self.SECTION_6.replace("{n}", d.name.removeprefix("issue_")))

    def test_one_that_cannot_be_read_is_one_row_and_never_rewritten(self) -> None:
        d = self._round()
        fresh = self._rows(d)
        broken = b'{"items": ["T5 Judg'
        (d / _LEDGER).write_bytes(broken)
        assemble.assemble_summary(d, self.cfg)
        self.assertEqual(self._rows(d), [*fresh, autoiterate.UNREADABLE_LEDGER_ITEM])
        for row in self._rows(d):
            self._mark(d, row)
        with mock.patch.object(self, "_ledger", lambda _d: None):
            self._iterate(d)
        self.assertEqual((d / _LEDGER).read_bytes(), broken)


if __name__ == "__main__":
    unittest.main()

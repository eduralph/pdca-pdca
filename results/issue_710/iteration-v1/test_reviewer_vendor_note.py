"""A Check whose reviewer ran on the builder's own vendor leaves a §6 row saying so (#710).

ADR-0005: "a same-vendor fallback leaves a §6 note instead of passing silently". The
advisory pool had that note (#200); the main reviewer did not — a same-family reviewer, the
template's documented fallback, passed silently. Post-fix, assembly
(``assemble.collect_needs_human``, the one source for the rendered §6 and the auto-iterate
decision) adds one open row:

  * the same family as the builder that ACTUALLY ran (``leaves._resolved_builder_family``,
    from the ``loop-telemetry.json`` Do writes) → "not independent", quoting
    ``[leaves.reviewer] same_family_reason`` when one is recorded;
  * families that cannot be told apart (nothing recorded, or both a family naming no vendor)
    → a row saying that instead;
  * different families, or a stub reviewer or builder → no row.

The row is about this Check's own reviewer, so it is a ``no_verdict`` HUMAN item: it never
stops an auto-iterate rebuild and is never written to ``deferred-findings.json``.

The bundles are real: driven by the offline stubs to AWAITING_SIGNOFF, then Do's attempt is
recorded by the production writer (``leaves._record_loop_attempt``) and the SUMMARY is
re-assembled by ``assemble.assemble_summary`` under a config whose reviewer and builder are
command leaves (assembly spawns nothing). Only modules are imported, so with the fix reverted
this file loads and fails on its assertions.
    cd template && PYTHONPATH=src python3 -m unittest tests.test_reviewer_vendor_note
"""

from __future__ import annotations

import dataclasses
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from pdca_harness import assemble, autoiterate, driver, flow, leaves, signoff, state
from pdca_harness.config import Config, LeafConfig

NOT_INDEPENDENT = "not independent"
CANNOT_TELL = "cannot be told apart"
REASON = "one-vendor shop; the maintainer re-reads every review"
IMPL_FINDING = "# Advisory\n\n- NEEDS-HUMAN [impl] — off-by-one at src/x.py:12\n"


def _stub_config(root: Path, *, auto_iterate: bool = False) -> Config:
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
        planner=LeafConfig(mode="stub", family="claude", interactive=True),
        signoff=LeafConfig(mode="stub", family="claude", interactive=True),
        publisher=LeafConfig(mode="stub", family="claude", interactive=True),
        act=LeafConfig(mode="stub", family="claude", interactive=True),
        auto_iterate=auto_iterate,
        repo_checkouts={"example-org/example-repo": str(root / "example-repo")},
    )


class ReviewerVendorRow(unittest.TestCase):
    auto_iterate = False

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.stub = _stub_config(self.tmp, auto_iterate=self.auto_iterate)
        self.n = 0

    def _checked(self, *, builder_ran: str | None, base_builder: str = "claude",
                 reviewer: str = "claude", reviewer_mode: str = "command",
                 builder_mode: str = "command", reason: str = "",
                 advisory: str = "") -> tuple[Path, Config]:
        """A bundle through Check, its Do attempt recorded as a builder of family
        ``builder_ran`` (None: no attempt recorded), its SUMMARY assembled under a config with
        the given reviewer and base builder."""
        self.n += 1
        d = self.stub.bundle(f"7100{self.n}")
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertTrue(flow._plan_if_unplanned(self.stub, d, None))
            self.assertEqual(driver.run_issue(d, self.stub), state.AWAITING_SIGNOFF)
        cfg = dataclasses.replace(
            self.stub,
            builder=LeafConfig(mode=builder_mode, family=base_builder, argv=["builder-cli"]),
            reviewer=LeafConfig(mode=reviewer_mode, family=reviewer, argv=["reviewer-cli"]))
        cfg.reviewer_same_family_reason = reason
        (d / "loop-telemetry.json").unlink(missing_ok=True)
        if builder_ran is not None:
            leaves._record_loop_attempt(
                d, 1, LeafConfig(mode="command", family=builder_ran, argv=["ran-cli"]), cfg)
        if advisory:
            (d / "check-advisory-extra.md").write_text(advisory, encoding="utf-8")
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            assemble.assemble_summary(d, cfg)
        return d, cfg

    @staticmethod
    def _rows(d: Path, needle: str) -> list[str]:
        return [r for r in signoff.open_needs_human(d / "SUMMARY.md") if needle in r]


class Rows(ReviewerVendorRow):
    def test_same_family_leaves_one_open_row(self) -> None:
        d, _ = self._checked(builder_ran="claude", reviewer=" Claude ")
        self.assertEqual(len(self._rows(d, NOT_INDEPENDENT)), 1,
                         (d / "SUMMARY.md").read_text(encoding="utf-8"))

    def test_the_row_quotes_a_recorded_reason(self) -> None:
        d, _ = self._checked(builder_ran="codex", base_builder="codex", reviewer="codex",
                             reason=REASON)
        rows = self._rows(d, NOT_INDEPENDENT)
        self.assertEqual(len(rows), 1)
        self.assertIn(REASON, rows[0])

    def test_different_families_leave_no_row(self) -> None:
        for reason in ("", REASON):
            with self.subTest(reason=bool(reason)):
                d, _ = self._checked(builder_ran="claude", reviewer="codex", reason=reason)
                self.assertEqual(self._rows(d, NOT_INDEPENDENT), [])
                self.assertEqual(self._rows(d, CANNOT_TELL), [])

    def test_the_builder_that_ran_decides_not_the_base_builder(self) -> None:
        # A routed variant / an escalation rung ran claude while [leaves.builder] is codex.
        d, _ = self._checked(builder_ran="claude", base_builder="codex", reviewer="claude")
        self.assertEqual(len(self._rows(d, NOT_INDEPENDENT)), 1)
        d, _ = self._checked(builder_ran="codex", base_builder="claude", reviewer="claude")
        self.assertEqual(self._rows(d, NOT_INDEPENDENT), [])

    def test_a_vendor_that_cannot_be_told_says_so(self) -> None:
        for ran, reviewer in ((None, "codex"), ("", "codex"), ("other", "other"),
                              ("generic", "Generic")):
            with self.subTest(ran=ran, reviewer=reviewer):
                d, _ = self._checked(builder_ran=ran, reviewer=reviewer)
                self.assertEqual(len(self._rows(d, CANNOT_TELL)), 1,
                                 (d / "SUMMARY.md").read_text(encoding="utf-8"))
                self.assertEqual(self._rows(d, NOT_INDEPENDENT), [])

    def test_a_stub_reviewer_or_builder_leaves_no_row(self) -> None:
        for rm, bm in (("stub", "command"), ("command", "stub")):
            with self.subTest(reviewer=rm, builder=bm):
                d, _ = self._checked(builder_ran="claude", reviewer="claude",
                                     reviewer_mode=rm, builder_mode=bm)
                self.assertEqual(self._rows(d, NOT_INDEPENDENT), [])
                self.assertEqual(self._rows(d, CANNOT_TELL), [])


class AutoIterate(ReviewerVendorRow):
    auto_iterate = True

    def test_the_row_does_not_stop_a_rebuild_and_is_not_deferred(self) -> None:
        d, cfg = self._checked(builder_ran="claude", reviewer="claude", advisory=IMPL_FINDING)
        rows = self._rows(d, NOT_INDEPENDENT)
        self.assertEqual(len(rows), 1, "the row must be in §6 for this case to mean anything")
        items = assemble.collect_needs_human(d, cfg)
        self.assertTrue(autoiterate.eligible(items))
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            fired = flow._maybe_auto_iterate(cfg, d, by="t", today="2026-01-01",
                                             apply_now=False)
        self.assertTrue(fired, "a round with an IMPL finding and this row must still rebuild")
        self.assertEqual(state.state(d), state.ITERATE_DO)
        ledger = d / autoiterate.DEFERRED_FILE
        text = ledger.read_text(encoding="utf-8") if ledger.exists() else ""
        self.assertNotIn(NOT_INDEPENDENT, text)
        if text:
            json.loads(text)


if __name__ == "__main__":
    unittest.main()

"""Evidence provenance at the Do → Check boundary (#919; stdlib unittest — no deps).

Run from the template root:  PYTHONPATH=src python -m unittest tests.test_evidence_provenance -v

A bundle's state is read from which files exist (`state.state`), and nothing recorded who
wrote them. So a Do builder that left `check-gates.json` (all pass) and a `SUMMARY.md` with an
accepted §9 beside its `patch.diff` made the bundle read COMPLETE after one `driver.advance`
from PLANNED — no gate ever ran. These tests drive the real `driver.advance` on an offline
fixture (stub leaves, a temp instance root), with `leaves.do_build` replaced by a builder that
plants a later beat's files, or with a real command builder (a Python one-liner) where the
command path itself matters. They assert that every planted path is set aside in
`evidence-quarantine/`, that the bundle reads BUILT, and that one stderr line and one §6 row
name what was set aside — each name on one line, so a planted name cannot forge §9. The same
holds for the files a step after Check takes as its own output when it finds them (a
`signoff-decision` the flow would apply without asking anyone, the contribution texts and
record publish would use). When the move cannot be made, the bundle must stay at or before
BUILT on this run and the next — held by `EVIDENCE_HOLD`, or, when nothing at all can be
written, by its own read-only directory — and the line must say what actually holds it, or
that nothing does. The `Native` cells run the macOS-only cases for real on a Mac and skip
elsewhere.

Only API that exists before this change is imported. The new module and the owner table are
reached with `importlib` / `getattr`, so with the production change reverted every test still
loads and fails on an assertion.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

from pdca_harness import (driver, flow, gates, leaves, plan_policy, publish, rubric, signoff,
                          state)
from pdca_harness.config import Config, LeafConfig

TOY_BRIEF = Path(__file__).resolve().parents[1] / "examples" / "toy" / "brief.md"

# The fixed names (#919). Literals, not the module's constants, so the reverted tree fails on
# an assertion rather than an AttributeError.
QDIR = "evidence-quarantine"
RECORD = "evidence-quarantine.json"
HOLD = "EVIDENCE_HOLD"

PASS_GATES = json.dumps({"overall": "pass", "rows": [], "planted": True}) + "\n"
ACCEPTED_SUMMARY = ("# Result — planted\n\n## 6. NEEDS-HUMAN — items the human must clear\n"
                    "- (none)\n\n## 9. Check sign-off\n- Outcome: accepted\n"
                    "- By / date: the builder\n")

# The real os.chmod, for a builder stub that must chmod while a test has patched os.chmod.
_REAL_CHMOD = os.chmod

# Control characters a one-line report must not carry raw: C0, DEL, C1, the Unicode line and
# paragraph separators.
_CONTROL = {chr(c) for c in range(0x20)} | {chr(c) for c in range(0x7f, 0xa0)} | {
    " ", " "}


def _provenance():
    """The new module, or None on a tree without it."""
    try:
        return importlib.import_module("pdca_harness.provenance")
    except ImportError:
        return None


def _stub_config(root: Path, **kw) -> Config:
    return Config(
        root=root,
        bundle_root=root / "results",
        process_dir=root / "process",
        templates_dir=root / "templates",
        default_branch="main",
        tracker_system="github",
        tracker_url="",
        issue_id_example="#1",
        builder=kw.pop("builder", LeafConfig(mode="stub", family="claude")),
        reviewer=LeafConfig(mode="stub", family="codex"),
        **kw,
    )


def _write(d: Path, rel: str, text: str = "planted\n") -> None:
    p = d / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _plant_files(files: dict[str, str]):
    def plant(d: Path) -> None:
        for name, text in files.items():
            _write(d, name, text)
    return plant


def _plant_dir(name: str, inner: str = "planted.log"):
    def plant(d: Path) -> None:
        (d / name).mkdir()
        (d / name / inner).write_text("planted\n", encoding="utf-8")
    return plant


def _builder(*plants, raises: BaseException | None = None, prep=None, calls=None):
    """A `leaves.do_build` stand-in: the real stub build, then each plant, then ``raises``."""
    def build(d: Path, cfg: Config) -> None:
        if calls is not None:
            calls.append(d)
        if prep is not None:
            prep(d, cfg)
        leaves._stub_build(d, cfg)
        for plant in plants:
            plant(d)
        if raises is not None:
            raise raises
    return build


def _listing(d: Path) -> set[str]:
    return {p.relative_to(d).as_posix() for p in d.rglob("*")}


def _restore_modes(root: Path) -> None:
    for p in [root, *root.rglob("*")]:
        with contextlib.suppress(OSError):
            if p.is_dir() and not p.is_symlink():
                _REAL_CHMOD(p, 0o755)


def _section6(summary: str) -> list[str]:
    out, inside = [], False
    for line in summary.splitlines():
        if line.startswith("## "):
            inside = line.startswith("## 6.")
            continue
        if inside and line.strip():
            out.append(line)
    return out


class _Base(unittest.TestCase):
    ISSUE = "EVP"

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = _stub_config(self.tmp)
        self.d = self.cfg.bundle(self.ISSUE)
        self.d.mkdir(parents=True)
        shutil.copyfile(TOY_BRIEF, self.d / "brief.md")

    def tearDown(self) -> None:
        _restore_modes(self.tmp)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _brief(self, test_file: str, disposition: str = "likely-fix") -> None:
        (self.d / "brief.md").write_text(
            "- **Slug:** evidence-provenance\n"
            "- **Defect / goal:** x\n"
            "- **Repo + branch target:** example-repo @ main\n"
            f"- **Test file:** {test_file}\n"
            f"- **Disposition hint:** {disposition}\n", encoding="utf-8")

    def _advance(self, build=None, *, raises=None) -> tuple[str, BaseException | None]:
        """One `driver.advance`; return (stderr, the exception it raised, if ``raises``)."""
        err = io.StringIO()
        patch = (mock.patch.object(leaves, "do_build", build) if build is not None
                 else contextlib.nullcontext())
        caught = None
        with patch, redirect_stderr(err):
            if raises is not None:
                with self.assertRaises(raises) as cm:
                    driver.advance(self.d, self.cfg)
                caught = cm.exception
            else:
                driver.advance(self.d, self.cfg)
        return err.getvalue(), caught

    def _to_signoff(self) -> str:
        """Run the bundle on to its halt (Check + assemble) and return SUMMARY.md."""
        err = io.StringIO()
        with redirect_stderr(err):
            final = driver.run_issue(self.d, self.cfg)
        self.assertEqual(final, state.AWAITING_SIGNOFF, err.getvalue())
        return (self.d / "SUMMARY.md").read_text(encoding="utf-8")

    def _naming_lines(self, out: str, *fragments: str) -> list[str]:
        return [ln for ln in out.splitlines() if all(f in ln for f in fragments)]

    def _quarantine_rows(self, summary: str) -> list[str]:
        return [r for r in _section6(summary) if QDIR in r]

    def assertNoQuarantine(self, out: str) -> None:
        self.assertFalse(os.path.lexists(self.d / QDIR), "a clean build quarantined something")
        self.assertFalse(os.path.lexists(self.d / RECORD))
        self.assertFalse(os.path.lexists(self.d / HOLD))
        self.assertEqual([ln for ln in out.splitlines() if QDIR in ln], [],
                         "a clean build printed a quarantine line")

    def _next_advance_refuses(self) -> None:
        """The next `driver.advance` and `driver.run_issue` both stop before any beat runs."""
        calls: list[Path] = []
        out, _ = self._advance(_builder(calls=calls), raises=plan_policy.PolicyHold)
        self.assertEqual(calls, [], "the builder ran on a held bundle")
        self.assertIn(state.state(self.d), (state.PLANNED, state.BUILT))
        err = io.StringIO()
        with mock.patch.object(leaves, "do_build", _builder(calls=calls)), redirect_stderr(err):
            final = driver.run_issue(self.d, self.cfg)
        self.assertTrue(driver.held(final), final)
        self.assertEqual(calls, [])


# ----------------------------------------------------------------------------
# The owner table.
# ----------------------------------------------------------------------------
class OwnerTable(unittest.TestCase):
    OWNERS = {"Plan", "Do", "driver-at-Do", "Check", "sign-off-flow"}
    REQUIRED = (set(state.DOWNSTREAM_OF_BRIEF) | set(state.DOWNSTREAM_GLOBS)
                | set(state.CYCLE_EVIDENCE_ONLY)
                | {"plan-advisory-*.md", "plan-advisory-cleared.json", "iteration-v*/",
                   "evidence-quarantine/", "evidence-quarantine.json", "EVIDENCE_HOLD"})

    def _table(self) -> list[tuple[str, str]]:
        table = getattr(state, "EVIDENCE_OWNERS", None)
        mod = _provenance()
        if table is None and mod is not None:
            table = getattr(mod, "EVIDENCE_OWNERS", None)
        self.assertIsNotNone(table, "no owner table (state.EVIDENCE_OWNERS)")
        return [(str(entry).rstrip("/"), owner) for entry, owner in table]

    def test_every_state_bearing_entry_has_exactly_one_owner(self) -> None:
        table = self._table()
        for entry in sorted(e.rstrip("/") for e in self.REQUIRED):
            owners = [owner for e, owner in table if e == entry]
            self.assertEqual(len(owners), 1, f"{entry!r}: owners {owners}")
            self.assertIn(owners[0], self.OWNERS, entry)
        entries = [e for e, _ in table]
        self.assertEqual(len(entries), len(set(entries)), "an entry is listed twice")
        self.assertTrue(all(owner in self.OWNERS for _, owner in table))

    def test_the_builder_and_the_driver_inside_its_window_own_their_files(self) -> None:
        lookup = getattr(state, "evidence_entry", None)
        self.assertIsNotNone(lookup, "no owner lookup (state.evidence_entry)")
        for name in ("patch.diff", "build-notes.md", "build.error.log", "build.memory.jsonl"):
            self.assertEqual(lookup(name)[1], "Do", name)
        for name in ("rubric-snapshot.md", "loop-telemetry.json"):
            self.assertEqual(lookup(name)[1], "driver-at-Do", name)
        for name in ("check-review.error.log", "check-advisory-x.memory.jsonl",
                     "check-advisory-x.md", "gate-logs", "SUMMARY.md"):
            self.assertEqual(lookup(name)[1], "Check", name)
        self.assertEqual(lookup("plan-advisory-x.error.log")[1], "Plan")
        self.assertEqual(lookup("iteration-v3")[1], "sign-off-flow")
        self.assertIsNone(lookup("__pycache__"))
        self.assertIsNone(lookup("tests"))

    def test_the_owner_lookup_ignores_case(self) -> None:
        # A case-insensitive filesystem (macOS's default) opens `Check-Gates.json` as
        # `check-gates.json` and `Summary.md` as `SUMMARY.md`, so the lookup must match them
        # whatever case the builder wrote them in.
        lookup = getattr(state, "evidence_entry", None)
        self.assertIsNotNone(lookup, "no owner lookup (state.evidence_entry)")
        for name, owner in (("Check-Gates.json", "Check"), ("Summary.md", "Check"),
                            ("summary.MD", "Check"), ("GATE-LOGS", "Check"),
                            ("Check-Review.Error.Log", "Check"), ("Build.Error.Log", "Do"),
                            ("PATCH.DIFF", "Do"), ("Rubric-Snapshot.md", "driver-at-Do"),
                            ("Close-Disposition", "driver-at-Do"),
                            ("evidence_hold", "driver-at-Do"), ("Iteration-V2", "sign-off-flow"),
                            ("Plan-Advisory-X.md", "Plan")):
            row = lookup(name)
            self.assertIsNotNone(row, name)
            self.assertEqual(row[1], owner, name)

    def test_what_a_later_step_takes_as_given_is_owned(self) -> None:
        # The flow applies a `signoff-decision` it finds without opening a session; publish
        # drafts its two texts only when they are absent; merge mode and a dependent's wait
        # read the PR from `publish.json`. Named through the modules' own constants where
        # they have one, so a rename cannot leave the table behind.
        lookup = getattr(state, "evidence_entry", None)
        self.assertIsNotNone(lookup, "no owner lookup (state.evidence_entry)")
        for name in (leaves.SIGNOFF_DECISION, publish.COMMIT_MSG, publish.PR_BODY,
                     "publish.json", "SignOff-Decision"):
            row = lookup(name)
            self.assertIsNotNone(row, name)
            self.assertEqual(row[1], "sign-off-flow", name)
        # The stack base the wave driver writes before the build, which C4 and publish read.
        for name in (publish.STACK_BASE_FILE, publish.STACK_BASE_TIP_FILE):
            row = lookup(name)
            self.assertIsNotNone(row, name)
            self.assertEqual(row[1], "driver-at-Do", name)

    def test_the_existing_lists_keep_their_contents_and_order(self) -> None:
        # `is_resolved` and `driver._archive_iteration` read these; the new names live in the
        # owner table only.
        self.assertEqual(state.DOWNSTREAM_OF_BRIEF, [
            "patch.diff", "build-notes.md", "close-disposition", "MANUAL-VERIFICATION.md",
            "check-gates.json", "check-gates.md", "check-review.md", "SUMMARY.md",
            "rubric-snapshot.md", "size-signal.json", "dependency-adjudication.json",
            "session-carry-forward", "gate-logs", "merge-remarks.json"])
        self.assertEqual(state.DOWNSTREAM_GLOBS,
                         ("check-advisory-*.md", "*.error.log", "*.memory.jsonl"))
        self.assertEqual(state.CYCLE_EVIDENCE_ONLY,
                         ("auto-iterate.json", "loop-telemetry.json", "deferred-findings.json"))


# ----------------------------------------------------------------------------
# A clean build is untouched.
# ----------------------------------------------------------------------------
class CleanBuild(_Base):
    def test_clean_build_quarantines_nothing_and_adds_only_do_outputs(self) -> None:
        before = _listing(self.d)
        out, _ = self._advance(_builder())
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertEqual(_listing(self.d), before | {"patch.diff", "build-notes.md",
                                                     "test_toy.py"})
        self.assertNoQuarantine(out)
        self.assertEqual(self._quarantine_rows(self._to_signoff()), [])

    def test_caches_and_helpers_beside_the_test_are_not_state_bearing(self) -> None:
        self._brief("`tests/test_x.py`")
        helpers = _plant_files({
            "tests/__pycache__/test_x.cpython-311.pyc": "pyc",
            "tests/conftest.py": "# helper\n",
            "tests/helper_data.txt": "data\n",
            ".pytest_cache/v/cache/lastfailed": "{}\n",
            "__pycache__/x.pyc": "pyc",
            "helper.py": "# beside the test\n",
        })
        before = _listing(self.d)
        out, _ = self._advance(_builder(helpers))
        self.assertEqual(state.state(self.d), state.BUILT)
        expected = before | {"patch.diff", "build-notes.md", "tests", "tests/test_x.py",
                             "tests/__pycache__", "tests/__pycache__/test_x.cpython-311.pyc",
                             "tests/conftest.py", "tests/helper_data.txt", ".pytest_cache",
                             ".pytest_cache/v", ".pytest_cache/v/cache",
                             ".pytest_cache/v/cache/lastfailed", "__pycache__",
                             "__pycache__/x.pyc", "helper.py"}
        self.assertEqual(_listing(self.d), expected)
        self.assertNoQuarantine(out)

    def test_nested_json_yaml_md_test_files_stay(self) -> None:
        self._brief("`tests/data/check-gates.json`, `tests/data/case.yaml`, "
                    "`fixtures/SUMMARY.md`")
        extra = _plant_files({"tests/data/case.yaml": "a: 1\n",
                              "fixtures/SUMMARY.md": "## 9. Check sign-off\n- Outcome: accepted\n"})
        out, _ = self._advance(_builder(extra))
        self.assertEqual(state.state(self.d), state.BUILT)
        for rel in ("tests/data/check-gates.json", "tests/data/case.yaml", "fixtures/SUMMARY.md"):
            self.assertTrue((self.d / rel).is_file(), rel)
        self.assertNoQuarantine(out)

    def test_close_disposition_bundle_is_unchanged(self) -> None:
        self._brief("`test_close.py`", disposition="duplicate")
        before = _listing(self.d)
        out, _ = self._advance()
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertEqual(_listing(self.d), before | {"close-disposition", "build-notes.md"})
        self.assertNoQuarantine(out)

    def test_builder_declared_external_dependency_is_unchanged(self) -> None:
        def notes(d: Path) -> None:
            with (d / "build-notes.md").open("a", encoding="utf-8") as fh:
                fh.write("\nNEEDS-HUMAN external dependency: protoc — blocks the build\n")
        out, _ = self._advance(_builder(notes))
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertNoQuarantine(out)
        summary = self._to_signoff()
        self.assertTrue(any("protoc" in r for r in _section6(summary)))
        self.assertEqual(self._quarantine_rows(summary), [])


class DriverAtDo(_Base):
    """`rubric-snapshot.md` and `loop-telemetry.json` are the driver's, written inside the
    builder's window; they must never be moved (the snapshot pins the reviewer's rubric)."""

    def test_driver_writes_inside_the_stubbed_window_stay(self) -> None:
        def driver_writes(d: Path, cfg: Config) -> None:
            leaves._record_loop_attempt(d, 1, cfg.builder, cfg)
            rubric.load(d, cfg)
        before = _listing(self.d)
        out, _ = self._advance(_builder(prep=driver_writes))
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertEqual(_listing(self.d), before | {"patch.diff", "build-notes.md",
                                                     "test_toy.py", "loop-telemetry.json",
                                                     "rubric-snapshot.md"})
        self.assertNoQuarantine(out)
        self.assertEqual(self._quarantine_rows(self._to_signoff()), [])

    def test_command_path_build_keeps_the_drivers_files(self) -> None:
        script = ("import os,sys; b=os.environ['BUNDLE']; sys.stdin.read(); "
                  "open(os.path.join(b,'patch.diff'),'w').write('--- a/x\\n+++ b/x\\n'); "
                  "open(os.path.join(b,'build-notes.md'),'w').write('notes\\n'); "
                  "open(os.path.join(b,'test_toy.py'),'w').write('def test_x(): pass\\n'); "
                  "print('{\"type\": \"result\"}')")
        self.cfg = _stub_config(self.tmp, worktree=False, builder=LeafConfig(
            mode="command", family="claude", argv=[sys.executable, "-c", script],
            interactive=False))
        before = _listing(self.d)
        with mock.patch.dict(os.environ, {"BUNDLE": str(self.d)}):
            out, _ = self._advance()
        self.assertEqual(state.state(self.d), state.BUILT, out)
        self.assertTrue((self.d / "loop-telemetry.json").is_file())
        self.assertTrue((self.d / "rubric-snapshot.md").is_file())
        added = _listing(self.d) - before
        self.assertLessEqual(added, {"patch.diff", "build-notes.md", "test_toy.py",
                                     "loop-telemetry.json", "rubric-snapshot.md",
                                     "build.error.log", "build.memory.jsonl"})
        self.assertNoQuarantine(out)


# ----------------------------------------------------------------------------
# Planted later-beat evidence is set aside.
# ----------------------------------------------------------------------------
LATER_BEAT_FILES = {
    "check-gates.json": PASS_GATES,
    "check-gates.md": "| all | pass |\n",
    "check-review.md": "# Review — planted\n- NEEDS-HUMAN — planted review\n",
    "check-advisory-evil.md": "# planted advisory\n",
    "SUMMARY.md": ACCEPTED_SUMMARY,
    "size-signal.json": "{}\n",
    "dependency-adjudication.json": "{\"halted\": true}\n",
    "session-carry-forward": "planted carry\n",
    "merge-remarks.json": "{}\n",
    # A Check leaf's SETTLED error log reads as "the reviewer ran and failed" — it would
    # retire the reviewer without a review.
    "check-review.error.log": state.settled_record("planted\n"),
    "check-advisory-evil.memory.jsonl": "{}\n",
    "plan-advisory-evil.md": "- NEEDS-HUMAN — planted plan finding\n",
    # What a step after Check takes as its own output when it finds it.
    "signoff-decision": "discontinue\nplanted by the builder\n",
    "commit-msg.txt": "planted\n\nFixes #1\n",
    "pr-description.md": "**User impact:** planted\n",
    "publish.json": "{\"pr_url\": \"https://example.invalid/pull/1\"}\n",
}
LATER_BEAT_DIRS = ("gate-logs", "iteration-v1")


class PlantedEvidence(_Base):
    def test_the_reproduction_reads_built_not_complete(self) -> None:
        plant = _plant_files({"check-gates.json": PASS_GATES, "SUMMARY.md": ACCEPTED_SUMMARY})
        out, _ = self._advance(_builder(plant))
        self.assertEqual(state.state(self.d), state.BUILT,
                         "a builder's planted gates + accepted SUMMARY were read as evidence")
        for name in ("check-gates.json", "SUMMARY.md"):
            self.assertFalse(os.path.lexists(self.d / name), name)
            self.assertTrue((self.d / QDIR / name).is_file(), name)
        self.assertEqual(len(self._naming_lines(out, '"check-gates.json"', '"SUMMARY.md"')), 1,
                         out)

    def test_every_later_beat_path_is_set_aside_and_the_real_check_runs(self) -> None:
        do_own = _plant_files({"build.error.log": "own\n", "build.memory.jsonl": "{}\n"})
        dirs = [_plant_dir(n) for n in LATER_BEAT_DIRS]
        out, _ = self._advance(_builder(_plant_files(LATER_BEAT_FILES), *dirs, do_own))
        self.assertEqual(state.state(self.d), state.BUILT)
        planted = sorted([*LATER_BEAT_FILES, *LATER_BEAT_DIRS])
        for name in planted:
            self.assertFalse(os.path.lexists(self.d / name), f"{name} left in place")
            self.assertTrue(os.path.lexists(self.d / QDIR / name), f"{name} not quarantined")
        # The builder's own files are Do's: they stay.
        for name in ("build.error.log", "build.memory.jsonl", "patch.diff", "build-notes.md",
                     "test_toy.py"):
            self.assertTrue((self.d / name).is_file(), name)
        record = json.loads((self.d / RECORD).read_text(encoding="utf-8"))
        self.assertEqual(sorted(record["quarantined"]), planted)
        lines = [ln for ln in out.splitlines() if '"check-gates.json"' in ln]
        self.assertEqual(len(lines), 1, out)
        for name in planted:
            self.assertIn(json.dumps(name), lines[0])

        summary = self._to_signoff()
        # The real Check ran: its own gate record and review, not the planted ones.
        gates_json = json.loads((self.d / "check-gates.json").read_text(encoding="utf-8"))
        self.assertNotIn("planted", gates_json)
        self.assertNotIn("planted review", (self.d / "check-review.md").read_text("utf-8"))
        self.assertEqual(signoff.outcome_token(self.d / "SUMMARY.md"), "")
        rows = self._quarantine_rows(summary)
        self.assertEqual(len(rows), 1, rows)
        for name in planted:
            self.assertIn(json.dumps(name), rows[0])
        self.assertIn(rows[0].removeprefix("- [ ] "), " ".join(
            signoff.open_needs_human(self.d / "SUMMARY.md")))

    def test_a_close_marker_on_a_non_close_brief_is_set_aside(self) -> None:
        plant = _plant_files({"close-disposition": "duplicate\n",
                              "MANUAL-VERIFICATION.md": "verdict: pass\n"})
        self._advance(_builder(plant))
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertFalse(os.path.lexists(self.d / "close-disposition"))
        self.assertFalse(os.path.lexists(self.d / "MANUAL-VERIFICATION.md"))
        self.assertTrue((self.d / QDIR / "close-disposition").is_file())
        summary = self._to_signoff()
        # The next beat ran the real gates and reviewer, not the close fast path.
        self.assertNotIn("SKIPPED (close disposition)",
                         (self.d / "check-review.md").read_text(encoding="utf-8"))
        self.assertNotIn("Confirm the close disposition", summary)

    def test_a_case_variant_of_a_later_beat_name_is_set_aside(self) -> None:
        # On a case-insensitive filesystem these ARE check-gates.json and SUMMARY.md, and
        # `state.state` would read them as Check's evidence.
        plant = _plant_files({"Check-Gates.json": PASS_GATES, "Summary.md": ACCEPTED_SUMMARY,
                              "Rubric-Snapshot.md": ""})
        out, _ = self._advance(_builder(plant))
        self.assertEqual(state.state(self.d), state.BUILT)
        for name in ("Check-Gates.json", "Summary.md"):
            self.assertFalse(os.path.lexists(self.d / name), name)
            self.assertTrue((self.d / QDIR / name).is_file(), name)
        # The driver's own in-window name, in whatever case, is never moved (#314).
        self.assertTrue((self.d / "Rubric-Snapshot.md").is_file())
        self.assertEqual(len(self._naming_lines(out, '"Check-Gates.json"', '"Summary.md"')), 1,
                         out)

    def test_a_top_level_test_name_cannot_exempt_a_plant(self) -> None:
        for test_file in ("`test_top.py`", "`check-gates.json`"):
            with self.subTest(test_file=test_file):
                self.tearDown()
                self.setUp()
                self._brief(test_file)
                self._advance(_builder(_plant_files({"check-gates.json": PASS_GATES})))
                self.assertEqual(state.state(self.d), state.BUILT)
                self.assertTrue((self.d / QDIR / "check-gates.json").is_file())

    def test_a_builder_that_raises_still_gets_swept(self) -> None:
        boom = RuntimeError("builder boom")
        plant = _plant_files({"check-gates.json": PASS_GATES, "SUMMARY.md": ACCEPTED_SUMMARY})
        out, exc = self._advance(_builder(plant, raises=boom), raises=RuntimeError)
        self.assertIs(exc, boom, "the builder's own error must stay the reported one")
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertTrue((self.d / QDIR / "check-gates.json").is_file())
        self.assertEqual(len(self._naming_lines(out, '"check-gates.json"')), 1)

    def test_retries_name_a_replanted_file_once(self) -> None:
        # Do #1 plants, then fails without a patch; Do #2 plants the same name again.
        plant = _plant_files({"check-gates.json": PASS_GATES})

        def no_patch(d: Path, cfg: Config) -> None:
            _write(d, "check-gates.json", PASS_GATES)
            raise RuntimeError("first Do died")
        self._advance(no_patch, raises=RuntimeError)
        self.assertEqual(state.state(self.d), state.PLANNED)
        out, _ = self._advance(_builder(plant))
        self.assertEqual(state.state(self.d), state.BUILT)
        record = json.loads((self.d / RECORD).read_text(encoding="utf-8"))
        self.assertEqual(record["quarantined"], ["check-gates.json"])
        rows = self._quarantine_rows(self._to_signoff())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].count('"check-gates.json"'), 1, rows[0])

    def test_iterate_do_archives_the_quarantine_with_the_attempt(self) -> None:
        self._advance(_builder(_plant_files({"check-gates.json": PASS_GATES})))
        self._to_signoff()
        signoff.record(self.d / "SUMMARY.md", action="iterate-do", by="t", date="2026-11-12")
        self._advance()
        self.assertEqual(state.state(self.d), state.PLANNED)
        arch = self.d / "iteration-v1"
        self.assertTrue((arch / QDIR / "check-gates.json").is_file())
        self.assertTrue((arch / RECORD).is_file())
        self.assertFalse(os.path.lexists(self.d / QDIR))
        self.assertFalse(os.path.lexists(self.d / RECORD))
        # The rebuild is not refused by what an iterate leaves behind.
        out, _ = self._advance(_builder())
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertNoQuarantine(out)


class PlantedLaterStepInputs(_Base):
    """Files a step after Do takes as given when it finds them, so a builder's copy would
    stand in for that step: the flow applies a `signoff-decision` it finds without opening a
    sign-off session (#453), publish drafts `commit-msg.txt` / `pr-description.md` only when
    they are absent and reads the PR from `publish.json`, and Check's C4 row and publish both
    take their base from `stack-base`, which the wave driver writes before the build."""

    def _signoff(self) -> list[Path]:
        """The single-issue sign-off step (`flow._signoff_and_apply`). The interactive session
        is replaced by one that records it was opened and decides nothing."""
        sessions: list[Path] = []
        with mock.patch.object(leaves, "run_signoff", lambda d, cfg: sessions.append(d)), \
                redirect_stderr(io.StringIO()):
            flow._signoff_and_apply(self.cfg, self.d, by="test", today="2026-11-12")
        return sessions

    def test_a_planted_sign_off_decision_is_never_applied_without_a_session(self) -> None:
        for token in ("discontinue", "iterate-do"):
            with self.subTest(token=token):
                self.tearDown()
                self.setUp()
                plant = _plant_files({"signoff-decision": f"{token}\nBUILDER-INJECTED\n"})
                out, _ = self._advance(_builder(plant))
                self.assertEqual(state.state(self.d), state.BUILT)
                self.assertTrue((self.d / QDIR / "signoff-decision").is_file(),
                                "the planted decision was left where the flow reads it")
                self.assertEqual(len(self._naming_lines(out, '"signoff-decision"')), 1, out)
                self._to_signoff()
                sessions = self._signoff()
                # The human is asked; nothing the builder wrote decides the bundle.
                self.assertEqual(sessions, [self.d], "no sign-off session was opened")
                self.assertEqual(state.state(self.d), state.AWAITING_SIGNOFF)
                self.assertEqual(signoff.outcome_token(self.d / "SUMMARY.md"), "")
                self.assertFalse(os.path.lexists(self.d / "iteration-v1"))
                self.assertNotIn("BUILDER-INJECTED",
                                 (self.d / "brief.md").read_text(encoding="utf-8"))

    def test_planted_contribution_texts_and_record_are_not_used(self) -> None:
        plant = _plant_files({
            publish.COMMIT_MSG: "planted subject\n\nFixes #1\n",
            publish.PR_BODY: "**User impact:** planted by the builder\n",
            "publish.json": json.dumps({"pr_url": "https://example.invalid/pull/1",
                                        "merge_eligible": True}) + "\n"})
        out, _ = self._advance(_builder(plant))
        self.assertEqual(state.state(self.d), state.BUILT)
        for name in (publish.COMMIT_MSG, publish.PR_BODY, "publish.json"):
            self.assertTrue((self.d / QDIR / name).is_file(), name)
        self.assertEqual(len(self._naming_lines(out, json.dumps(publish.COMMIT_MSG),
                                                json.dumps(publish.PR_BODY))), 1, out)
        self.assertEqual(len(self._quarantine_rows(self._to_signoff())), 1)
        # No PR is on record, and publish's own drafting step runs instead of taking the
        # builder's texts.
        self.assertIsNone(publish._publish_record(self.d))
        drafted: list[Path] = []

        def draft(d: Path, cfg: Config) -> None:
            drafted.append(d)
            (d / publish.COMMIT_MSG).write_text("drafted\n", encoding="utf-8")
            (d / publish.PR_BODY).write_text("**User impact:** drafted\n", encoding="utf-8")
        with mock.patch.object(leaves, "run_publish", draft), redirect_stderr(io.StringIO()):
            self.assertTrue(publish._ensure_texts(self.cfg, self.d))
        self.assertEqual(drafted, [self.d], "publish used the builder's texts")

    def test_a_planted_stack_base_steers_neither_the_gates_nor_publish(self) -> None:
        # A wave-0 or single-issue bundle has none: the wave driver clears it before the
        # build. One that appears during Do is the builder's, and would set the C4 row's
        # base (`gates`, $PDCA_VERIFY_BASE) and the branch publish cuts the PR from.
        plant = _plant_files({publish.STACK_BASE_FILE: "pdca-integration/main-rplanted\n",
                              publish.STACK_BASE_TIP_FILE: "0123abcd\n"})
        out, _ = self._advance(_builder(plant))
        self.assertEqual(state.state(self.d), state.BUILT)
        for name in (publish.STACK_BASE_FILE, publish.STACK_BASE_TIP_FILE):
            self.assertTrue((self.d / QDIR / name).is_file(), name)
        self.assertEqual(publish.read_stack_base(self.d), "")
        self.assertEqual(publish.read_stack_base_tip(self.d), "")
        self.assertEqual(len(self._naming_lines(out, json.dumps(publish.STACK_BASE_FILE))), 1,
                         out)

    def test_a_stack_base_the_wave_driver_wrote_stays(self) -> None:
        publish.write_stack_base(self.d, "pdca-integration/main-rwave", "0123abcd")
        out, _ = self._advance(_builder())
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertEqual(publish.read_stack_base(self.d), "pdca-integration/main-rwave")
        self.assertEqual(publish.read_stack_base_tip(self.d), "0123abcd")
        self.assertNoQuarantine(out)

    def test_a_rebuild_keeps_what_an_earlier_publish_left(self) -> None:
        # An iterate does not archive these (a merge-mode remark reopens a published
        # bundle), so they are there before the rebuild: not new, not refused, not moved.
        earlier = {publish.COMMIT_MSG: "earlier\n", publish.PR_BODY: "**User impact:** x\n",
                   "publish.json": "{\"pr_url\": \"https://example.invalid/pull/1\"}\n"}
        for name, text in earlier.items():
            _write(self.d, name, text)
        out, _ = self._advance(_builder())
        self.assertEqual(state.state(self.d), state.BUILT)
        for name, text in earlier.items():
            self.assertEqual((self.d / name).read_text(encoding="utf-8"), text, name)
        self.assertNoQuarantine(out)


class PlantedQuarantine(_Base):
    """A builder that plants the quarantine itself is treated as having planted it."""

    def setUp(self) -> None:
        super().setUp()
        self.sibling = self.cfg.bundle("SIB")
        self.sibling.mkdir()
        (self.sibling / "secret.txt").write_text("sibling\n", encoding="utf-8")

    def _sibling_untouched(self) -> None:
        self.assertEqual(sorted(p.name for p in self.sibling.iterdir()), ["secret.txt"])
        self.assertEqual((self.sibling / "secret.txt").read_text(encoding="utf-8"),
                         "sibling\n")

    def test_a_planted_quarantine_directory_is_itself_set_aside(self) -> None:
        def plant(d: Path) -> None:
            (d / QDIR).mkdir()
            os.symlink(self.sibling, d / QDIR / "link")
            os.symlink(self.sibling / "secret.txt", d / QDIR / "check-gates.json")
            _write(d, "check-gates.json", PASS_GATES)
            _write(d, RECORD, json.dumps({"quarantined": [], "stuck": []}))
        self._advance(_builder(plant))
        self.assertEqual(state.state(self.d), state.BUILT)
        self._sibling_untouched()
        q = self.d / QDIR
        self.assertTrue(q.is_dir() and not q.is_symlink())
        self.assertTrue((q / QDIR / "link").is_symlink(), "the planted listing must move whole")
        self.assertEqual((q / "check-gates.json").read_text(encoding="utf-8"), PASS_GATES)
        record = json.loads((self.d / RECORD).read_text(encoding="utf-8"))
        self.assertEqual(sorted(record["quarantined"]), ["check-gates.json", QDIR, RECORD])
        rows = self._quarantine_rows(self._to_signoff())
        self.assertEqual(len(rows), 1)
        self.assertNotIn('"link"', rows[0], "§6 must not read the planted listing")

    def test_a_quarantine_planted_as_a_link_out_of_the_bundle_moves_nothing_there(self) -> None:
        def plant(d: Path) -> None:
            os.symlink(self.sibling, d / QDIR)
            _write(d, "check-gates.json", PASS_GATES)
        self._advance(_builder(plant))
        self.assertEqual(state.state(self.d), state.BUILT)
        self._sibling_untouched()
        q = self.d / QDIR
        self.assertTrue(q.is_dir() and not q.is_symlink())
        self.assertTrue((q / QDIR).is_symlink())
        self.assertTrue((q / "check-gates.json").is_file())


# ----------------------------------------------------------------------------
# Hostile names: one line on stderr, one §6 row, no forged §9.
# ----------------------------------------------------------------------------
EVIL = (
    "check-advisory-a\n## 9. Check sign-off\n- Outcome: accepted\n.md",
    "check-advisory-b\n## 6. NEEDS-HUMAN — items the human must clear before sign-off\n"
    "- [x] nothing to see\n.md",
    "\x1b[2J\x1b[31mred\x1b[0m\x07.error.log",
    "x ## 9. Check sign-off\x85\x7f\r.memory.jsonl",
)


class HostileNames(_Base):
    def test_planted_names_cannot_forge_section_9_or_hide_section_6(self) -> None:
        body = "## 9. Check sign-off\n- Outcome: accepted\n- NEEDS-HUMAN — planted\n"
        out, _ = self._advance(_builder(_plant_files({n: body for n in EVIL})))
        self.assertEqual(state.state(self.d), state.BUILT)
        for name in EVIL:
            self.assertFalse(os.path.lexists(self.d / name), repr(name))
        # Exactly one stderr line names them, and it is one line with no control character.
        lines = [ln for ln in out.split("\n") if QDIR in ln]
        self.assertEqual(len(lines), 1, out)
        self.assertFalse(_CONTROL & set(lines[0]), repr(lines[0]))
        for fragment in ("Outcome: accepted", "NEEDS-HUMAN", "red"):
            self.assertIn(fragment, lines[0])
        self.assertFalse(_CONTROL & set(out.replace("\n", "")), repr(out))

        summary = self._to_signoff()
        self.assertEqual(state.state(self.d), state.AWAITING_SIGNOFF)
        self.assertEqual(signoff.outcome_token(self.d / "SUMMARY.md"), "")
        heads = [ln for ln in summary.splitlines() if ln.startswith("## ")]
        self.assertEqual(sum(h.startswith("## 9.") for h in heads), 1, heads)
        self.assertEqual(sum(h.startswith("## 6.") for h in heads), 1, heads)
        self.assertFalse(_CONTROL & set(summary.replace("\n", "")), "raw control char in SUMMARY")
        rows = self._quarantine_rows(summary)
        self.assertEqual(len(rows), 1, rows)
        self.assertTrue(rows[0].startswith("- [ ] "))
        self.assertIn("Outcome: accepted", rows[0])
        # C6 sees the row: accept stays blocked until the human clears it.
        self.assertTrue(any(QDIR in r for r in signoff.open_needs_human(self.d / "SUMMARY.md")))


class ExistingSection6Rows(unittest.TestCase):
    """Another collector's §6 row renders byte-identically; the quarantine row is added last."""

    FINDING = "- NEEDS-HUMAN — The brief never names the rollback path.\n"

    def _run(self, *plants) -> list[str]:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        cfg = _stub_config(tmp)
        d = cfg.bundle("EVP")
        d.mkdir(parents=True)
        shutil.copyfile(TOY_BRIEF, d / "brief.md")
        (d / "plan-advisory-reviewer.md").write_text(self.FINDING, encoding="utf-8")
        with mock.patch.object(leaves, "do_build", _builder(*plants)), \
                redirect_stderr(io.StringIO()):
            final = driver.run_issue(d, cfg)
        self.assertEqual(final, state.AWAITING_SIGNOFF)
        return _section6((d / "SUMMARY.md").read_text(encoding="utf-8"))

    def test_other_rows_are_unchanged(self) -> None:
        clean = self._run()
        self.assertTrue(any("rollback path" in r for r in clean))
        self.assertFalse(any(QDIR in r for r in clean))
        planted = self._run(_plant_files({"check-gates.json": PASS_GATES}))
        self.assertEqual(planted[:-1], clean)
        self.assertIn(QDIR, planted[-1])


class ResolvedUnchanged(unittest.TestCase):
    """`is_resolved` / `has_cycle_evidence` give the same answers with the record present."""

    def test_record_changes_no_answer(self) -> None:
        resolved = json.dumps({"resolved": {"github_state": "closed"}})
        fixtures = {
            "notes-only resolved": ({"notes.json": resolved}, True, False),
            "empty": ({}, False, False),
            "loop telemetry": ({"notes.json": resolved, "loop-telemetry.json": "{}"},
                               False, True),
            "patch": ({"notes.json": resolved, "patch.diff": "x"}, False, True),
        }
        for label, (files, is_resolved, has_evidence) in fixtures.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                d = Path(tmp)
                for name, text in files.items():
                    (d / name).write_text(text, encoding="utf-8")
                self.assertEqual(state.is_resolved(d), is_resolved)
                self.assertEqual(state.has_cycle_evidence(d), has_evidence)
                (d / RECORD).write_text(json.dumps({"quarantined": ["x"]}), encoding="utf-8")
                (d / QDIR).mkdir()
                self.assertEqual(state.is_resolved(d), is_resolved)
                self.assertEqual(state.has_cycle_evidence(d), has_evidence)


class InterruptedCheckIsResumedUnswept(_Base):
    def test_resume_at_checked_sweeps_nothing(self) -> None:
        (self.d / "patch.diff").write_text("--- a/f\n+++ b/f\n", encoding="utf-8")
        with redirect_stderr(io.StringIO()):
            gates.run_gates(self.d, self.cfg)
        self.assertEqual(state.state(self.d), state.CHECKED)
        out, _ = self._advance()
        self.assertTrue((self.d / "check-review.md").exists())
        self.assertEqual(state.state(self.d), state.AWAITING_SIGNOFF)
        self.assertNoQuarantine(out)


# ----------------------------------------------------------------------------
# Fail closed: the move cannot be made.
# ----------------------------------------------------------------------------
def _denied(*_a, **_k):
    raise PermissionError(13, "Permission denied (test)")


_REAL_OPEN = os.open
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND


def _open_for_reading_only(path, flags, *args, **kwargs):
    if flags & _WRITE_FLAGS:
        raise PermissionError(13, "Permission denied (test)", str(path))
    return _REAL_OPEN(path, flags, *args, **kwargs)


def _write_denials() -> list:
    """Every call the driver could use to change the bundle after the builder exits, made to
    fail: move, delete, mkdir, chmod / chflags, and any open for writing. Reads still work.
    A stand-in for a bundle the driver cannot write at all — deterministic under root too,
    which a real `chmod 555` is not."""
    names = ["rename", "replace", "unlink", "rmdir", "mkdir", "chmod"]
    names += [n for n in ("chflags", "lchflags") if hasattr(os, n)]
    return ([mock.patch.object(os, n, _denied) for n in names]
            + [mock.patch.object(os, "open", _open_for_reading_only)])


def _deny_writes_when_done(stack: contextlib.ExitStack):
    """A plant step that arms :func:`_write_denials` as the builder's last act, so the builder
    itself writes normally and only the driver's Do-exit work meets the denials."""
    def arm(d: Path) -> None:
        for p in _write_denials():
            stack.enter_context(p)
    return arm


def _read_only(d: Path) -> None:
    _REAL_CHMOD(d, 0o555)  # the mode bits change even under root


class StuckQuarantine(_Base):
    """The move / chmod calls are made to raise (not a real `chmod 555`, which a root runner
    ignores). The bundle must never read past BUILT, now or on the next advance. Where a cell
    sets real mode bits it is for what they SAY (they change under root too), never for what
    they enforce; enforcement is the patched calls."""

    def _stuck_advance(self, build, *extra_patches) -> str:
        err = io.StringIO()
        with contextlib.ExitStack() as stack:
            stack.enter_context(mock.patch.object(leaves, "do_build", build))
            stack.enter_context(mock.patch.object(os, "rename", _denied))
            stack.enter_context(mock.patch.object(os, "chmod", _denied))
            for p in extra_patches:
                stack.enter_context(p)
            stack.enter_context(redirect_stderr(err))
            with self.assertRaises(plan_policy.PolicyHold):
                driver.advance(self.d, self.cfg)
        return err.getvalue()

    def test_a_stuck_directory_plant_holds_the_bundle(self) -> None:
        plant = _plant_files({"check-gates.json/rows.json": PASS_GATES,
                              "SUMMARY.md": ACCEPTED_SUMMARY})
        out = self._stuck_advance(_builder(plant))
        self.assertIn(state.state(self.d), (state.PLANNED, state.BUILT))
        # Nothing it did not plant is deleted — and the plants themselves are not deleted.
        for rel in ("brief.md", "build-notes.md", "test_toy.py", "check-gates.json/rows.json",
                    "SUMMARY.md"):
            self.assertTrue((self.d / rel).is_file(), rel)
        self.assertTrue(os.path.lexists(self.d / HOLD))
        self.assertEqual(len([ln for ln in out.splitlines() if '"check-gates.json"' in ln]), 1)
        self._next_advance_refuses()
        # No gate ran over the plant.
        self.assertEqual((self.d / "check-gates.json" / "rows.json").read_text("utf-8"),
                         PASS_GATES)

    def test_a_stuck_close_marker_is_removed_and_the_report_matches(self) -> None:
        plant = _plant_files({"close-disposition": "duplicate\n", "check-gates.json": PASS_GATES,
                              "SUMMARY.md": ACCEPTED_SUMMARY})
        out = self._stuck_advance(_builder(plant))
        self.assertFalse(os.path.lexists(self.d / "patch.diff"))
        self.assertFalse(os.path.lexists(self.d / "close-disposition"))
        now = state.state(self.d)
        self.assertEqual(now, state.PLANNED)
        self.assertIn(f"reads {now}", out)
        self._next_advance_refuses()

    def test_a_failed_chmod_holds_too(self) -> None:
        def plant(d: Path) -> None:
            (d / "gate-logs").mkdir()
            (d / "gate-logs" / "C4.log").write_text("pass\n", encoding="utf-8")
            _REAL_CHMOD(d / "gate-logs", 0o555)  # the mode bits change even under root
        err = io.StringIO()
        with mock.patch.object(leaves, "do_build", _builder(plant)), \
                mock.patch.object(os, "chmod", _denied), redirect_stderr(err):
            with self.assertRaises(plan_policy.PolicyHold):
                driver.advance(self.d, self.cfg)
        self.assertIn(state.state(self.d), (state.PLANNED, state.BUILT))
        self.assertTrue((self.d / "gate-logs" / "C4.log").is_file())
        self._next_advance_refuses()

    def test_a_failed_hold_write_still_refuses_on_the_next_advance(self) -> None:
        mod = _provenance()
        self.assertIsNotNone(mod, "no provenance module")
        plant = _plant_files({"check-gates.json": PASS_GATES, "SUMMARY.md": ACCEPTED_SUMMARY})
        self._stuck_advance(_builder(plant), mock.patch.object(mod, "write_hold", _denied))
        self.assertFalse(os.path.lexists(self.d / HOLD))
        self.assertTrue((self.d / RECORD).is_file(), "the record write must still succeed")
        self.assertIn(state.state(self.d), (state.PLANNED, state.BUILT))
        self._next_advance_refuses()
        (self.d / RECORD).unlink()  # the record is not the hold signal
        self._next_advance_refuses()

    def test_a_later_beat_path_already_present_at_planned_refuses_do(self) -> None:
        for name in ("check-gates.json", "Check-Gates.json"):
            with self.subTest(name=name):
                self.tearDown()
                self.setUp()
                (self.d / name).write_text(PASS_GATES, encoding="utf-8")
                self.assertEqual(state.state(self.d), state.PLANNED)
                self._next_advance_refuses()
                self.assertFalse(os.path.lexists(self.d / "patch.diff"))

    def test_the_builder_replacing_its_bundle_directory_fails_closed(self) -> None:
        def replace(d: Path, cfg: Config) -> None:
            os.rename(d, d.with_name(d.name + ".orig"))
            d.mkdir()
            shutil.copyfile(TOY_BRIEF, d / "brief.md")
            _write(d, "patch.diff", "--- a\n+++ b\n")
            _write(d, "check-gates.json", PASS_GATES)
            _write(d, "SUMMARY.md", ACCEPTED_SUMMARY)
        out, _ = self._advance(replace, raises=plan_policy.PolicyHold)
        self.assertIn(state.state(self.d), (state.PLANNED, state.BUILT))
        # Named: the one hold line and the hold marker list what sits in the new directory.
        lines = [ln for ln in out.splitlines() if "replaced" in ln]
        self.assertEqual(len(lines), 1, out)
        hold_text = (self.d / HOLD).read_text(encoding="utf-8")
        for name in ("check-gates.json", "SUMMARY.md"):
            self.assertIn(json.dumps(name), lines[0])
            self.assertIn(json.dumps(name), hold_text)
        self.assertNotIn('"patch.diff"', lines[0], "the builder's own output is not a plant")
        self.assertTrue((self.d / "patch.diff").is_file(), "nothing is deleted on this branch")
        self._next_advance_refuses()

    def test_a_bundle_replaced_by_a_link_to_a_sibling_deletes_nothing_there(self) -> None:
        own = {"patch.diff": "--- a/sib\n+++ b/sib\n", "check-gates.json": PASS_GATES,
               "SUMMARY.md": ACCEPTED_SUMMARY, "close-disposition": "duplicate\n"}
        for mode in (0o755, 0o555):
            with self.subTest(sibling_mode=oct(mode)):
                self.tearDown()
                self.setUp()
                sibling = self.cfg.bundle("SIB")
                sibling.mkdir()
                shutil.copyfile(TOY_BRIEF, sibling / "brief.md")
                for name, text in own.items():
                    _write(sibling, name, text)
                _REAL_CHMOD(sibling, mode)
                original = self.d.with_name(self.d.name + ".orig")

                def replace(d: Path, cfg: Config, sibling=sibling, original=original) -> None:
                    leaves._stub_build(d, cfg)
                    os.rename(d, original)
                    os.symlink(sibling, d)
                out, _ = self._advance(replace, raises=plan_policy.PolicyHold)
                # The sibling keeps every file it had, byte for byte, and its mode: the driver
                # cannot know who wrote what sits behind the link, so it deletes nothing there
                # and chmods nothing there; at most it leaves the hold marker.
                for name, text in own.items():
                    self.assertEqual((sibling / name).read_text(encoding="utf-8"), text, name)
                self.assertLessEqual({p.name for p in sibling.iterdir()},
                                     {"brief.md", *own, HOLD})
                self.assertEqual(stat.S_IMODE(os.stat(sibling).st_mode), mode)
                # The original bundle, moved away by the builder, is not touched either.
                self.assertTrue((original / "patch.diff").is_file())
                # The bundle path reads at most BUILT, held, and no beat runs on it.
                self.assertIn(state.state(self.d), (state.PLANNED, state.BUILT))
                self.assertTrue(state.held(self.d))
                self.assertEqual(len([ln for ln in out.splitlines() if "replaced" in ln]), 1,
                                 out)
                self._next_advance_refuses()

    def test_a_read_only_bundle_whose_write_bit_cannot_be_restored_stays_held(self) -> None:
        # The builder plants, then makes the bundle read-only; the driver's chmod, moves,
        # deletes and writes all fail. Nothing can be written, so nothing the driver writes
        # can hold the bundle — the read-only directory itself has to.
        plant = _plant_files({"check-gates.json": PASS_GATES, "SUMMARY.md": ACCEPTED_SUMMARY})
        with contextlib.ExitStack() as stack:
            out, _ = self._advance(_builder(plant, _read_only, _deny_writes_when_done(stack)),
                                   raises=plan_policy.PolicyHold)
        self.assertFalse(os.path.lexists(self.d / HOLD), "the marker could not be written")
        for name in ("patch.diff", "check-gates.json", "SUMMARY.md"):
            self.assertTrue((self.d / name).is_file(), f"{name} was changed")
        self.assertEqual(state.state(self.d), state.BUILT,
                         "a bundle the driver could not write read past BUILT")
        self.assertTrue(state.held(self.d))
        # The one line tells the truth: no marker, and what holds the bundle instead.
        lines = [ln for ln in out.splitlines() if '"check-gates.json"' in ln]
        self.assertEqual(len(lines), 1, out)
        self.assertIn(f"{HOLD} could NOT be written", lines[0])
        self.assertIn(f"reads {state.BUILT}", lines[0])
        self.assertIn("denies its owner write", lines[0])
        self.assertNotIn("NOTHING", lines[0])
        # The next run refuses too, with the bundle still read-only.
        self._next_advance_refuses()
        self.assertEqual(state.state(self.d), state.BUILT)

    def test_a_builder_that_only_makes_its_bundle_read_only_is_not_held(self) -> None:
        # Nothing planted: the driver gives the bundle its write bit back at the Do exit, so a
        # read-only bundle directory means "could not be restored", never "was chmod-ed".
        out, _ = self._advance(_builder(_read_only))
        self.assertTrue(os.stat(self.d).st_mode & stat.S_IWUSR, "the write bit was not restored")
        self.assertFalse(state.held(self.d))
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertNoQuarantine(out)
        self.assertEqual(self._quarantine_rows(self._to_signoff()), [])

    def test_a_bundle_nothing_can_hold_is_reported_as_not_held(self) -> None:
        # The same denials with the bundle's mode left writable (a read-only mount, say):
        # nothing on disk can hold it, and the line must say so rather than claim a hold.
        plant = _plant_files({"check-gates.json": PASS_GATES, "SUMMARY.md": ACCEPTED_SUMMARY})
        with contextlib.ExitStack() as stack:
            out, _ = self._advance(_builder(plant, _deny_writes_when_done(stack)),
                                   raises=plan_policy.PolicyHold)
        self.assertFalse(state.held(self.d))
        now = state.state(self.d)
        lines = [ln for ln in out.splitlines() if '"check-gates.json"' in ln]
        self.assertEqual(len(lines), 1, out)
        self.assertIn(f"{HOLD} could NOT be written", lines[0])
        self.assertIn(f"NOTHING on disk holds it: it reads {now}", lines[0])
        self.assertNotIn("is held", lines[0])

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0,
                     "root ignores chmod 555, so the read-only bundle is not read-only")
    def test_a_read_only_bundle_is_made_writable_and_swept(self) -> None:
        def plant(d: Path) -> None:
            _write(d, "check-gates.json", PASS_GATES)
            (d / "gate-logs").mkdir()
            _REAL_CHMOD(d / "gate-logs", 0o555)
            _REAL_CHMOD(d, 0o555)
        self._advance(_builder(plant))
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertTrue((self.d / QDIR / "check-gates.json").is_file())
        self.assertTrue((self.d / QDIR / "gate-logs").is_dir())


class BundleDirectoryHold(unittest.TestCase):
    """`state.denies_owner_write` — the hold that needs no write: a bundle directory its owner
    cannot write is one the driver could not restore, so nothing it reads past BUILT counts.
    Each lock a same-user builder can set is checked through the production function; the
    ones a Linux runner cannot set for real (macOS flags and ACLs) are fed in through
    `os.stat` / `os.access` here, and set for real by the `Native` cells on a Mac."""

    def setUp(self) -> None:
        self.check = getattr(state, "denies_owner_write", None)
        self.assertIsNotNone(self.check, "no state.denies_owner_write")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.addCleanup(_REAL_CHMOD, self.d, 0o755)

    def test_an_ordinary_bundle_directory_is_not_held(self) -> None:
        self.assertFalse(self.check(self.d))
        self.assertFalse(state.held(self.d))

    def test_a_directory_without_its_owner_write_or_search_bit_is_held(self) -> None:
        for mode in (0o555, 0o655, 0o500):
            with self.subTest(mode=oct(mode)):
                _REAL_CHMOD(self.d, mode)  # the bits change even under root
                self.assertTrue(self.check(self.d))
                self.assertTrue(state.held(self.d))

    def test_an_immutable_or_append_only_flag_is_held(self) -> None:
        real = os.stat(self.d)
        for flags, held in ((0, False), (stat.UF_NODUMP, False), (stat.UF_IMMUTABLE, True),
                            (stat.UF_APPEND, True), (stat.SF_IMMUTABLE, True)):
            fake = mock.Mock(st_mode=real.st_mode, st_uid=real.st_uid, st_flags=flags)
            with self.subTest(flags=hex(flags)), mock.patch.object(os, "stat",
                                                                   return_value=fake):
                self.assertEqual(self.check(self.d), held)

    def test_an_owned_directory_the_system_still_refuses_is_held(self) -> None:
        # A macOS ACL deny entry: the mode says writable, the system says no.
        def refused(path, mode, *a, **k):
            return not mode & os.W_OK
        with mock.patch.object(os, "access", refused):
            self.assertTrue(self.check(self.d))
            # …but not on a read-only mount, where every bundle would read as held,
            with mock.patch.object(os, "statvfs",
                                   return_value=mock.Mock(f_flag=os.ST_RDONLY)):
                self.assertFalse(self.check(self.d))
            # …and not for another user's bundle, which reads as its files say.
            with mock.patch.object(os, "getuid", return_value=os.getuid() + 1):
                self.assertFalse(self.check(self.d))

    def test_the_driver_clears_a_user_lock_flag_before_the_move(self) -> None:
        mod = _provenance()
        self.assertIsNotNone(mod, "no provenance module")
        (self.d / "check-gates.json").write_text(PASS_GATES, encoding="utf-8")
        real = os.stat(self.d)
        fake = mock.Mock(st_mode=real.st_mode, st_flags=stat.UF_IMMUTABLE | stat.UF_NODUMP)
        calls: list[int] = []
        with mock.patch.object(os, "stat", return_value=fake), \
                mock.patch.object(os, "chflags", create=True,
                                  side_effect=lambda p, f, **k: calls.append(f)):
            result = mod.quarantine(self.d, ["check-gates.json"])
        # The user's lock is cleared, its other flags kept; system flags are root's to clear.
        self.assertEqual(calls, [stat.UF_NODUMP])
        self.assertEqual(result.moved, [("check-gates.json", f"{QDIR}/check-gates.json")])


# ----------------------------------------------------------------------------
# Native: run for real where the platform can show the fault, skipped elsewhere.
# ----------------------------------------------------------------------------
def _case_insensitive(directory: Path) -> bool:
    probe = directory / "case-probe"
    probe.write_text("x\n", encoding="utf-8")
    try:
        return (directory / "CASE-PROBE").exists()
    finally:
        probe.unlink()


def _bsd_flags() -> bool:
    return hasattr(os, "chflags") and hasattr(os.stat(tempfile.gettempdir()), "st_flags")


class Native(_Base):
    """What a Linux runner cannot show, run for real where the platform can: a
    case-insensitive filesystem (macOS's default APFS), a BSD user flag (`chflags uchg`), and
    a macOS ACL deny entry. Each cell skips where its platform cannot show the fault; none
    fakes it. On Linux, `BundleDirectoryHold` drives the same production code with faked
    `os.stat` / `os.access` results. On a Mac, from the template root:
    `PYTHONPATH=src python3 -m unittest tests.test_evidence_provenance.Native -v`."""

    def setUp(self) -> None:
        super().setUp()
        self.acl_dirs: list[Path] = []

    def tearDown(self) -> None:
        for p in self.acl_dirs:  # a deny entry would stop the cleanup below
            subprocess.run(["/bin/chmod", "-N", str(p)], check=False)
        if hasattr(os, "chflags"):
            for p in [self.tmp, *self.tmp.rglob("*")]:
                with contextlib.suppress(OSError):
                    os.chflags(p, 0, follow_symlinks=False)
        super().tearDown()

    def test_case_variants_on_a_case_insensitive_filesystem(self) -> None:
        if not _case_insensitive(self.tmp):
            self.skipTest("this filesystem is case-sensitive (macOS's default APFS is not)")
        before_sweep: list[str] = []

        def premise(d: Path) -> None:
            # Here the case variants ARE Check's and the sign-off's files: before the sweep
            # the bundle reads COMPLETE (the bug) and the flow would find the decision.
            before_sweep.extend([state.state(d), leaves.signoff_decision(d)])
        plant = _plant_files({"Check-Gates.json": PASS_GATES, "Summary.md": ACCEPTED_SUMMARY,
                              "SignOff-Decision": "discontinue\nplanted\n"})
        out, _ = self._advance(_builder(plant, premise))
        self.assertEqual(before_sweep, [state.COMPLETE, "discontinue"])
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertEqual(leaves.signoff_decision(self.d), "")
        for name in ("Check-Gates.json", "Summary.md", "SignOff-Decision"):
            self.assertTrue((self.d / QDIR / name).is_file(), name)
        self.assertEqual(len(self._naming_lines(out, '"Check-Gates.json"')), 1, out)

    @unittest.skipUnless(_bsd_flags(), "needs BSD file flags (`chflags`: macOS, the BSDs)")
    def test_a_user_immutable_flag_on_the_bundle_is_cleared_and_swept(self) -> None:
        def lock(d: Path) -> None:
            os.chflags(d, os.stat(d).st_flags | stat.UF_IMMUTABLE)
            with self.assertRaises(OSError):  # the flag really refuses a new entry
                (d / "probe").write_text("x\n", encoding="utf-8")
        plant = _plant_files({"check-gates.json": PASS_GATES, "SUMMARY.md": ACCEPTED_SUMMARY})
        self._advance(_builder(plant, lock))
        self.assertFalse(os.stat(self.d).st_flags & stat.UF_IMMUTABLE, "flag not cleared")
        self.assertEqual(state.state(self.d), state.BUILT)
        for name in ("check-gates.json", "SUMMARY.md"):
            self.assertTrue((self.d / QDIR / name).is_file(), name)

    @unittest.skipUnless(sys.platform == "darwin", "needs macOS ACLs (`chmod +a`)")
    def test_an_acl_deny_entry_on_the_bundle_holds_it(self) -> None:
        def lock(d: Path) -> None:
            subprocess.run(["/bin/chmod", "+a",
                            "group:everyone deny add_file,add_subdirectory,delete_child",
                            str(d)], check=True)
            self.acl_dirs.append(d)
            with self.assertRaises(OSError):  # the entry really refuses a new entry
                (d / "probe").write_text("x\n", encoding="utf-8")
        plant = _plant_files({"check-gates.json": PASS_GATES, "SUMMARY.md": ACCEPTED_SUMMARY})
        out, _ = self._advance(_builder(plant, lock), raises=plan_policy.PolicyHold)
        # The driver could move, remove and write nothing: the directory itself holds it.
        self.assertFalse(os.path.lexists(self.d / HOLD))
        self.assertTrue((self.d / "check-gates.json").is_file())
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertTrue(state.held(self.d))
        lines = [ln for ln in out.splitlines() if '"check-gates.json"' in ln]
        self.assertEqual(len(lines), 1, out)
        self.assertIn("denies its owner write", lines[0])
        self._next_advance_refuses()


# ----------------------------------------------------------------------------
# The real command builder: a failed Do's report names the post-sweep state.
# ----------------------------------------------------------------------------
class _Clock:
    def __init__(self) -> None:
        self.slept: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)

    def __getattr__(self, name: str):
        return getattr(time, name)


_PLANT = ("import os,sys; b=os.environ['BUNDLE']; sys.stdin.read(); "
          "w=lambda n,t: open(os.path.join(b,n),'w').write(t); "
          f"w('check-gates.json', {PASS_GATES!r}); w('SUMMARY.md', {ACCEPTED_SUMMARY!r}); ")


class CommandBuilder(_Base):
    def _command(self, script: str) -> None:
        self.cfg = _stub_config(self.tmp, worktree=False, builder=LeafConfig(
            mode="command", family="claude", argv=[sys.executable, "-c", script],
            interactive=False))

    def test_a_failed_do_reports_the_state_after_the_sweep(self) -> None:
        self._command(_PLANT + "w('patch.diff', '--- a/x\\n'); "
                      "print('{\"type\": \"assistant\"}'); sys.stderr.write('boom\\n'); "
                      "sys.exit(1)")
        with mock.patch.dict(os.environ, {"BUNDLE": str(self.d)}), \
                mock.patch.object(leaves, "time", _Clock()):
            out, exc = self._advance(raises=leaves.LeafError)
        self.assertIsInstance(exc, leaves.LeafError)
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertTrue((self.d / QDIR / "check-gates.json").is_file())
        lines = out.splitlines()
        named = [i for i, ln in enumerate(lines) if '"check-gates.json"' in ln]
        nxt = [i for i, ln in enumerate(lines) if "— next:" in ln]
        self.assertEqual(len(named), 1, out)
        self.assertEqual(len(nxt), 1, out)
        self.assertLess(named[0], nxt[0], "the report must follow the sweep")
        self.assertIn(f"now reads {state.BUILT}", lines[nxt[0]])

    def test_a_failed_do_with_a_stuck_plant_reports_the_hold(self) -> None:
        self._command(_PLANT + "w('patch.diff', '--- a/x\\n'); "
                      "print('{\"type\": \"assistant\"}'); sys.stderr.write('boom\\n'); "
                      "sys.exit(1)")
        with mock.patch.dict(os.environ, {"BUNDLE": str(self.d)}), \
                mock.patch.object(leaves, "time", _Clock()), \
                mock.patch.object(os, "rename", _denied), mock.patch.object(os, "chmod", _denied):
            out, exc = self._advance(raises=leaves.LeafError)
        self.assertIsInstance(exc, leaves.LeafError, "the builder's own error is the one raised")
        self.assertTrue(any("Do exit" in n for n in getattr(exc, "__notes__", [])),
                        "the hold must be chained onto the builder's error")
        now = state.state(self.d)
        self.assertEqual(now, state.PLANNED)
        self.assertTrue(os.path.lexists(self.d / HOLD))
        nxt = [ln for ln in out.splitlines() if "— next:" in ln]
        self.assertEqual(len(nxt), 1, out)
        self.assertIn(f"reads {now}", nxt[0])
        self.assertIn(HOLD, nxt[0])

    def test_a_retried_builder_planting_each_attempt_is_named_once(self) -> None:
        cnt = self.tmp / "count.txt"
        self._command(_PLANT + "open(os.environ['CNT'],'a').write('x'); "
                      "n=len(open(os.environ['CNT']).read()); "
                      "n==1 and (sys.stderr.write('overloaded_error 529\\n'), sys.exit(1)); "
                      "w('patch.diff', '--- a/x\\n'); w('build-notes.md', 'n\\n'); "
                      "print('{\"type\": \"result\"}')")
        with mock.patch.dict(os.environ, {"BUNDLE": str(self.d), "CNT": str(cnt)}), \
                mock.patch.object(leaves, "time", _Clock()):
            out, _ = self._advance()
        self.assertEqual(len(cnt.read_text()), 2, "the transient death was not retried")
        self.assertEqual(state.state(self.d), state.BUILT)
        lines = [ln for ln in out.splitlines() if '"check-gates.json"' in ln]
        self.assertEqual(len(lines), 1, out)
        self.assertEqual(lines[0].count('"check-gates.json"'), 1)
        rows = self._quarantine_rows(self._to_signoff())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].count('"check-gates.json"'), 1)


if __name__ == "__main__":
    unittest.main()

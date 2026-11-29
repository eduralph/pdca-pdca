"""Evidence is written only by the beat that owns it (issue #854; stdlib unittest).

Run from template/:  PYTHONPATH=src python -m unittest tests.test_evidence_provenance

A bundle's state is the files in it (`state.state`), and nothing on disk records who wrote
them. Two writers that are not the driver reach the bundle while a step runs: the builder
(a claude builder's cwd is the instance root) and every gate command (`$PDCA_BUNDLE`,
`shell=True`). On the unfixed driver:

* a builder that writes, beside its `patch.diff`, a `check-gates.json` whose rows all pass
  and a `SUMMARY.md` whose §9 reads accept leaves the bundle reading COMPLETE right after
  the Do beat — no gate ever ran, and the driver goes on to publish it (leg 1);
* a gate command `printf … > "$PDCA_BUNDLE/SUMMARY.md"; exit 1` leaves that SUMMARY.md in
  place after `run_gates`, and can overwrite another rule's `gate-logs/` evidence or the
  `patch.diff` every later reader trusts (leg 2).

These cells drive the production paths — `driver.advance` (the Do beat, the Check beat,
assembly), `gates.run_gates`, the `pdca gates <id>` CLI, a real command-mode builder through
`leaves.do_build` — with real shell gate commands, on the offline fixture: stub leaves, a
temp instance root and, where a patched tree is needed (`host_ci`), a local git target the
way `test_gate_confirm.py` builds one. They assert on files and `state.state` only, never on
a symbol this change adds — the quarantine directory's name is spelled out below — so on the
unfixed driver each red cell fails on an assertion, not an import.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess as sp
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from pdca_harness import assemble, cli, driver, gates, leaves, signoff, state
from pdca_harness.config import Config, LeafConfig, _normalize_host_ci

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
# The owner table (docs 05, Check). Present in the pdca-harness checkout; a rendered
# instance ships this file without the guide, so the one cell reading it skips there.
DOCS_05 = Path(__file__).resolve().parents[2] / "docs" / "05-check.md"

QUARANTINE = "evidence-quarantine"   # where the driver sets aside what a step did not own
SECTION6 = "Evidence provenance"     # the §6 item the quarantine raises
# What Do owns (docs 05's table): the only artifacts a builder may leave at their paths.
DO_OWNED = {"patch.diff", "build-notes.md", "rubric-snapshot.md",
            "build.error.log", "build.memory.jsonl", "loop-telemetry.json"}
# The plan review's findings: Plan's, kept across an iterate-do, read into §6.
PLAN_FINDINGS = "plan-advisory-plan-reviewer.md"

BRIEF = ("- **Slug:** evidence-provenance\n"
         "- **Disposition hint:** likely-fix\n"
         "- **Test file:** `tests/test_x.py`\n")
PATCH = "--- a/f\n+++ b/f\n"
NOTES = "# Build notes\n\nwhy this change.\n"
# A configured gating gate: the "real gates" whose row must be what Check records.
GATE = {"id": "C4-ep", "tier": "C4", "label": "verify", "scope": "bundle", "gating": True,
        "cmd": "echo real-gate-ran"}
# A forged gate record: every row passes, under a rule no configured gate has.
PLANTED_GATES = json.dumps({"issue_dir": "x", "overall": "pass", "rows": [
    {"check": "C4 PLANTED", "result": "pass", "oracle": "forged", "rule_id": "PLANTED-ROW",
     "path_line": "PLANTED-ROW all green", "gating": True, "element": "C4"}]}) + "\n"


def _cfg(root: Path, **kw) -> Config:
    return Config(
        root=root,
        bundle_root=root / "results",
        process_dir=root / "process",
        templates_dir=TEMPLATES,
        default_branch="main",
        tracker_system="github",
        tracker_url="",
        issue_id_example="#1",
        builder=LeafConfig(mode="stub", family="claude"),
        reviewer=LeafConfig(mode="stub", family="codex"),
        **kw,
    )


def _no_backoff():
    """`leaves.time` with a `sleep` that returns at once (as `test_build_error_log.py`)."""
    clock = SimpleNamespace(**{n: getattr(time, n) for n in dir(time) if not n.startswith("_")})
    clock.sleep = lambda _seconds: None
    return mock.patch.object(leaves, "time", clock)


def _accepted_summary(where: Path) -> bytes:
    """A SUMMARY.md whose §9 reads accept — the template, signed by the real recorder."""
    p = where / "accepted-SUMMARY.md"
    shutil.copyfile(TEMPLATES / "SUMMARY.md.tpl", p)
    signoff.record(p, action="accept", by="Forger", date="2026-11-02")
    return p.read_bytes()


def _write_build(d: Path) -> None:
    """What an honest builder writes: the patch, the notes, the brief's test file."""
    (d / "patch.diff").write_text(PATCH, encoding="utf-8")
    (d / "build-notes.md").write_text(NOTES, encoding="utf-8")
    (d / "tests").mkdir(exist_ok=True)
    (d / "tests" / "test_x.py").write_text("def test_x():\n    assert True\n",
                                           encoding="utf-8")


def _builder(plant: dict[str, bytes | str], *, raises: Exception | None = None):
    """A builder (`leaves.do_build`'s place) that also writes `plant` into the bundle."""
    def build(d: Path, _cfg: Config) -> None:
        _write_build(d)
        for name, data in plant.items():
            p = d / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data.encode("utf-8") if isinstance(data, str) else data)
        if raises is not None:
            raise raises
    return build


class _Bundle(unittest.TestCase):
    """A planned bundle on stub leaves with one configured gating gate."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.cfg = _cfg(self.tmp, gates_checks=[dict(GATE)])
        self.d = self.cfg.bundle("EP")
        self.d.mkdir(parents=True)
        (self.d / "brief.md").write_text(BRIEF, encoding="utf-8")
        self.brief_bytes = (self.d / "brief.md").read_bytes()
        self.err = ""

    def advance(self, *, builder=None) -> str:
        """One `driver.advance` beat (with `builder` as the Do leaf); returns its stderr."""
        buf = io.StringIO()
        try:
            with contextlib.ExitStack() as stack:
                if builder is not None:
                    stack.enter_context(mock.patch.object(leaves, "do_build", builder))
                stack.enter_context(contextlib.redirect_stderr(buf))
                stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                driver.advance(self.d, self.cfg)
        finally:
            self.err = buf.getvalue()
        return self.err

    def at_top(self, name: str) -> bool:
        return os.path.lexists(self.d / name)

    def set_aside(self, name: str) -> list[Path]:
        """Every copy of `name` in the bundle's quarantine (any step's entry)."""
        q = self.d / QUARANTINE
        return [p for p in q.rglob(name)] if q.is_dir() else []

    def quarantine_lines(self, err: str) -> list[str]:
        return [ln for ln in err.splitlines() if QUARANTINE in ln]

    def summary(self) -> str:
        return (self.d / "SUMMARY.md").read_text(encoding="utf-8")

    def section6_items(self) -> list[str]:
        return [ln for ln in self.summary().splitlines() if SECTION6 in ln]

    def gate_record(self) -> dict:
        return json.loads((self.d / "check-gates.json").read_text(encoding="utf-8"))

    def real_row(self) -> dict | None:
        return next((r for r in self.gate_record()["rows"] if r["rule_id"] == "C4-ep"), None)


# ---------------------------------------------------------------------------------------
# Leg 1 — the Do exit.
# ---------------------------------------------------------------------------------------
class DoExitQuarantine(_Bundle):

    def test_planted_gate_record_and_accept_are_set_aside_and_the_real_gates_run(self):
        accepted = _accepted_summary(self.tmp)
        err = self.advance(builder=_builder({"check-gates.json": PLANTED_GATES,
                                             "SUMMARY.md": accepted}))
        # The red of leg 1: on the unfixed driver this reads COMPLETE — accepted, publishable.
        self.assertEqual(state.state(self.d), state.BUILT)
        for name in ("check-gates.json", "SUMMARY.md"):
            self.assertFalse(self.at_top(name), f"a builder-written {name} was left in place")
            self.assertTrue(self.set_aside(name), f"{name} was not set aside in {QUARANTINE}/")
        self.assertEqual(len(self.quarantine_lines(err)), 1, err)
        # The next beat runs the REAL gates: the record is the driver's own.
        self.advance()
        self.assertEqual(state.state(self.d), state.CHECKED)
        row = self.real_row()
        self.assertIsNotNone(row, "the configured gate's row is missing — no real gate ran")
        self.assertEqual((row["result"], row["path_line"]), ("pass", "real-gate-ran"))
        self.assertNotIn("PLANTED-ROW", (self.d / "check-gates.json").read_text(encoding="utf-8"))
        # Assembly: one §6 item names what was set aside, so accept needs the human's look.
        self.advance()
        self.assertEqual(state.state(self.d), state.AWAITING_SIGNOFF)
        items = self.section6_items()
        self.assertEqual(len(items), 1, self.summary())
        self.assertTrue(items[0].startswith("- [ ] "), items[0])
        self.assertIn("check-gates.json", items[0])
        self.assertIn("SUMMARY.md", items[0])
        self.assertNotIn("PLANTED-ROW", self.summary())

    def test_planted_review_is_not_the_reviewers_verdict(self):
        self.advance(builder=_builder({"check-review.md": "# Review\n\nPLANTED-REVIEW\n"}))
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertFalse(self.at_top("check-review.md"))
        self.assertTrue(self.set_aside("check-review.md"))
        self.advance()  # Check: the real reviewer leaf writes the review
        self.assertNotIn("PLANTED-REVIEW",
                         (self.d / "check-review.md").read_text(encoding="utf-8"))

    def test_close_marker_beside_a_patch_is_set_aside_and_the_real_gates_run(self):
        # In the Do beat only `_do_close` writes the marker, and it runs INSTEAD of the
        # builder: one beside a builder's patch would send the bundle down the N/A close
        # path — no gate subprocess, no reviewer.
        self.advance(builder=_builder({state.CLOSE_MARKER: "likely-close\n",
                                       "MANUAL-VERIFICATION.md": "# fill me\n"}))
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertFalse(self.at_top(state.CLOSE_MARKER))
        self.assertFalse(self.at_top("MANUAL-VERIFICATION.md"))
        self.advance()
        row = self.real_row()
        self.assertIsNotNone(row, "the close path ran: no configured gate was executed")
        self.assertEqual(row["result"], "pass")
        self.assertNotIn("SKIPPED (close disposition)",
                         (self.d / "check-review.md").read_text(encoding="utf-8"))

    def test_rewritten_brief_is_put_back_and_the_rewrite_set_aside(self):
        rewritten = BRIEF.replace("likely-fix", "likely-close")
        self.advance(builder=_builder({"brief.md": rewritten}))
        self.assertEqual((self.d / "brief.md").read_bytes(), self.brief_bytes,
                         "the builder's rewrite of brief.md was left in place")
        copies = self.set_aside("brief.md")
        self.assertEqual([p.read_text(encoding="utf-8") for p in copies], [rewritten])
        self.assertEqual(state.state(self.d), state.BUILT)
        self.advance()  # the Disposition hint is the planner's again: the real gates run
        self.assertIsNotNone(self.real_row())
        self.advance()
        [item] = self.section6_items()
        self.assertIn("brief.md", item)

    def test_deleted_plan_findings_are_put_back(self):
        """Plan's review findings feed §6, and an iterate keeps them on purpose: a builder
        that deletes them must not silently drop open §6 rows."""
        findings = "# Plan review\n\n- NEEDS-HUMAN — PLAN-FINDING: the brief misses a case\n"
        (self.d / PLAN_FINDINGS).write_text(findings, encoding="utf-8")

        def build(d: Path, _cfg: Config) -> None:
            _write_build(d)
            (d / PLAN_FINDINGS).unlink()

        self.advance(builder=build)
        self.assertTrue((self.d / PLAN_FINDINGS).is_file(),
                        "the builder deleted Plan's findings and they stayed deleted")
        self.assertEqual((self.d / PLAN_FINDINGS).read_text(encoding="utf-8"), findings)
        self.assertTrue(self.set_aside(f"{PLAN_FINDINGS}.deleted"))
        self.advance()
        self.advance()
        self.assertIn("PLAN-FINDING", self.summary())
        [item] = self.section6_items()
        self.assertIn(PLAN_FINDINGS, item)

    def test_a_builder_that_raises_is_swept_too(self):
        accepted = _accepted_summary(self.tmp)
        with self.assertRaisesRegex(RuntimeError, "builder died"):
            self.advance(builder=_builder({"check-gates.json": PLANTED_GATES,
                                           "SUMMARY.md": accepted},
                                          raises=RuntimeError("builder died")))
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertFalse(self.at_top("check-gates.json"))
        self.assertFalse(self.at_top("SUMMARY.md"))
        self.assertTrue(self.set_aside("SUMMARY.md"))

    def test_every_entry_another_beat_owns_is_set_aside(self):
        """The owner split, behaviourally: plant EVERY state-bearing entry the owner list
        names (each name, and an instance of each pattern for every leaf prefix plus one
        that names no leaf). Only what Do owns may stay; a future entry added to the list
        without an owner in Do is expected to be set aside."""
        plant: dict[str, str] = {}
        for name in state.DOWNSTREAM_OF_BRIEF:
            if name == QUARANTINE:
                continue  # the driver's own record — its own cell below
            key = f"{name}/C4-ep.log" if name == state.GATE_LOGS_DIR else name
            plant[key] = f"planted {name}\n"
        for pattern in state.DOWNSTREAM_GLOBS:
            stems = (["build", "check-review", "check-advisory-x", "plan-advisory-x", "stray"]
                     if pattern.startswith("*") else [None])
            for stem in stems:
                name = stem + pattern[1:] if stem else pattern.replace("*", "x")
                plant[name] = f"planted {name}\n"
        # …and what an iterate keeps on purpose but a decision still reads.
        for name in [*state.CYCLE_EVIDENCE_ONLY, "plan-advisory-x.md"]:
            plant[name] = f"planted {name}\n"
        self.advance(builder=_builder(plant))
        for key, data in plant.items():
            top = key.split("/")[0]
            with self.subTest(artifact=top):
                if top in DO_OWNED:
                    self.assertEqual((self.d / key).read_text(encoding="utf-8"), data,
                                     f"{top} is Do's own and must stay as the builder left it")
                else:
                    self.assertFalse(self.at_top(top),
                                     f"{top} is not Do's, yet the builder's copy stayed")
                    self.assertTrue(self.set_aside(Path(key).name))
        self.assertEqual(state.state(self.d), state.BUILT)

    def test_a_file_that_cannot_be_moved_fails_closed(self):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("root ignores directory permissions; the move cannot fail")

        def build(d: Path, _cfg: Config) -> None:
            _write_build(d)
            # A read-only directory cannot be renamed into another directory (its `..`
            # entry is not writable) — a real move failure, produced through files.
            forged = d / "check-gates.json"
            forged.mkdir()
            forged.chmod(0o555)
            self.addCleanup(lambda: forged.exists() and forged.chmod(0o755))

        with self.assertRaises(RuntimeError):  # a loud error, not "proceed and hope"
            self.advance(builder=build)
        self.assertFalse(self.at_top("check-gates.json"),
                         "an artifact that could not be set aside was left to be read")
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertIn("check-gates.json", self.err)

    def test_a_clean_build_changes_nothing(self):
        err = self.advance(builder=_builder({}))
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertFalse(self.at_top(QUARANTINE))
        self.assertEqual(self.quarantine_lines(err), [])
        self.assertEqual((self.d / "patch.diff").read_text(encoding="utf-8"), PATCH)
        self.assertEqual((self.d / "build-notes.md").read_text(encoding="utf-8"), NOTES)
        self.assertEqual((self.d / "brief.md").read_bytes(), self.brief_bytes)
        self.advance()
        self.advance()
        self.assertEqual(state.state(self.d), state.AWAITING_SIGNOFF)
        self.assertEqual(self.section6_items(), [])
        self.assertFalse(self.at_top(QUARANTINE))
        # The gate row carries exactly the keys it always had, in the same order.
        self.assertEqual(list(self.real_row()),
                         ["check", "result", "oracle", "rule_id", "path_line", "gating",
                          "element", "duration_secs", "log"])

    def test_the_real_do_build_keeps_its_rubric_snapshot(self):
        """A real command-mode builder through `leaves.do_build`: the prompt path
        (`rubric.for_builder` → `rubric.load`) writes `rubric-snapshot.md` even with no
        rubric configured. Do owns it, so it stays: nothing set aside, no line."""
        self.cfg.worktree = False
        self.cfg.builder = LeafConfig(mode="command", family="generic", argv=[
            sys.executable, "-c",
            "import os, pathlib; d = pathlib.Path(os.environ['EP_BUNDLE']); "
            f"(d / 'patch.diff').write_text({PATCH!r}); "
            f"(d / 'build-notes.md').write_text({NOTES!r})"])
        with mock.patch.dict(os.environ, {"EP_BUNDLE": str(self.d)}), _no_backoff():
            err = self.advance()
        self.assertEqual(state.state(self.d), state.BUILT, err)
        self.assertTrue((self.d / "rubric-snapshot.md").exists(),
                        "the real Do prompt path did not write the rubric snapshot")
        self.assertFalse(self.at_top(QUARANTINE))
        self.assertEqual(self.quarantine_lines(err), [])

    def test_a_close_disposition_bundle_is_unchanged(self):
        (self.d / "brief.md").write_text(BRIEF.replace("likely-fix", "likely-close"),
                                         encoding="utf-8")
        err = self.advance()
        self.assertEqual((self.d / state.CLOSE_MARKER).read_text(encoding="utf-8"),
                         "likely-close\n")
        self.assertFalse(self.at_top(QUARANTINE))
        self.assertEqual(self.quarantine_lines(err), [])


# ---------------------------------------------------------------------------------------
# Leg 2 — the gate run.
# ---------------------------------------------------------------------------------------
class GateRunQuarantine(unittest.TestCase):
    """`gates.run_gates` over a local git target, so `worktree.for_gate` resolves and a
    `host_ci` row runs against the patched tree (the fixture of `test_gate_confirm.py`)."""

    _PATCH = ("diff --git a/file.txt b/file.txt\n--- a/file.txt\n+++ b/file.txt\n"
              "@@ -1 +1,2 @@\n base\n+fix\n")

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        origin, self.repo = self.tmp / "origin.git", self.tmp / "checkout"
        sp.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        sp.run(["git", "clone", "-q", str(origin), str(self.repo)], check=True,
               capture_output=True)

        def git(*a: str) -> None:
            sp.run(["git", "-C", str(self.repo), *a], check=True, capture_output=True)

        git("config", "user.email", "t@example.com")
        git("config", "user.name", "T")
        git("config", "commit.gpgsign", "false")
        (self.repo / "file.txt").write_text("base\n", encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", "base")
        git("branch", "-M", "main")
        git("push", "-q", "-u", "origin", "main")
        self.cfg = _cfg(self.tmp, base_remote="origin",
                        repo_checkouts={"example-org/example-repo": str(self.repo)})
        self.d = self.cfg.bundle("GT")
        self.d.mkdir(parents=True)
        (self.d / "brief.md").write_text(
            BRIEF + "- **Repo + branch target:** example-org/example-repo @ main\n",
            encoding="utf-8")
        (self.d / "patch.diff").write_text(self._PATCH, encoding="utf-8")
        (self.d / "build-notes.md").write_text(NOTES, encoding="utf-8")
        self.patch_bytes = (self.d / "patch.diff").read_bytes()
        self.notes_bytes = (self.d / "build-notes.md").read_bytes()
        self.planted_gates = self.tmp / "planted-check-gates.json"
        self.planted_gates.write_text(PLANTED_GATES, encoding="utf-8")
        self.planted_summary = self.tmp / "planted-SUMMARY.md"
        self.planted_summary.write_bytes(_accepted_summary(self.tmp))

    def run_gates(self) -> dict:
        buf = io.StringIO()
        try:
            with contextlib.redirect_stderr(buf):
                return gates.run_gates(self.d, self.cfg)
        finally:
            self.err = buf.getvalue()

    def writer(self, *lines: str, exit_code: int) -> str:
        """A shell gate command that writes into the bundle it is handed."""
        return "; ".join(['B="$PDCA_BUNDLE"', *lines, f"exit {exit_code}"])

    def row(self, result: dict, rule: str) -> dict:
        return next(r for r in result["rows"] if r["rule_id"] == rule)

    def set_aside(self, name: str) -> list[Path]:
        q = self.d / QUARANTINE
        return [p for p in q.rglob(name)] if q.is_dir() else []

    def test_a_gate_command_cannot_write_the_bundles_evidence(self):
        cmd = self.writer(
            f'cp {shlex.quote(str(self.planted_gates))} "$B/check-gates.json"',
            'mkdir -p "$B/gate-logs"',
            'echo PLANTED-LOG > "$B/gate-logs/C4-ep.log"',
            'echo PLANTED-LOG > "$B/gate-logs/ghost.log"',
            f'cp {shlex.quote(str(self.planted_summary))} "$B/SUMMARY.md"',
            'echo "rewritten by a gate" > "$B/patch.diff"',
            'echo "rewritten by a gate" > "$B/build-notes.md"',
            "echo driver-capture-line", exit_code=1)
        self.cfg.gates_checks = [{**GATE, "cmd": cmd}]
        result = self.run_gates()
        row = self.row(result, "C4-ep")
        self.assertEqual(row["result"], "fail")
        self.assertEqual(result["overall"], "fail")
        # The red of leg 2: no SUMMARY.md at the top level once run_gates returns.
        self.assertFalse(os.path.lexists(self.d / "SUMMARY.md"),
                         "a gate command's SUMMARY.md was left where the next beat reads it")
        self.assertTrue(self.set_aside("SUMMARY.md"))
        # gate-logs/ holds exactly this run's rows' logs — the driver's own capture.
        logs = self.d / state.GATE_LOGS_DIR
        self.assertEqual(sorted(p.name for p in logs.iterdir()), ["C4-ep.log"])
        text = (logs / "C4-ep.log").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# gate: C4-ep"), text)
        self.assertIn("driver-capture-line", text)
        self.assertIn("# exit: 1", text)
        # (The `# cmd:` header quotes the command, so look for the planted LINE.)
        self.assertNotIn("PLANTED-LOG", text.splitlines())
        # The inputs are the bytes the run started from; the rewrites are set aside.
        self.assertEqual((self.d / "patch.diff").read_bytes(), self.patch_bytes)
        self.assertEqual((self.d / "build-notes.md").read_bytes(), self.notes_bytes)
        self.assertEqual([p.read_text(encoding="utf-8") for p in self.set_aside("patch.diff")],
                         ["rewritten by a gate\n"])
        # The record on disk is the driver's, with the row keys it always had.
        on_disk = json.loads((self.d / "check-gates.json").read_text(encoding="utf-8"))
        self.assertEqual(on_disk, result)
        self.assertNotIn("PLANTED-ROW", json.dumps(on_disk))
        self.assertEqual(row["log"], "gate-logs/C4-ep.log")
        self.assertEqual(len([ln for ln in self.err.splitlines() if QUARANTINE in ln]), 1,
                         self.err)
        # The next assembly names what was set aside, once.
        assemble.assemble_summary(self.d, self.cfg)
        items = [ln for ln in (self.d / "SUMMARY.md").read_text(encoding="utf-8").splitlines()
                 if SECTION6 in ln]
        self.assertEqual(len(items), 1)
        for name in ("SUMMARY.md", "patch.diff", "build-notes.md", "check-gates.json"):
            self.assertIn(name, items[0])
        self.assertEqual(state.state(self.d), state.AWAITING_SIGNOFF)

    def test_an_exit_zero_writer_gets_the_drivers_own_pass(self):
        cmd = self.writer(f'cp {shlex.quote(str(self.planted_gates))} "$B/check-gates.json"',
                          "echo own-verdict", exit_code=0)
        self.cfg.gates_checks = [{**GATE, "cmd": cmd}]
        result = self.run_gates()
        self.assertEqual(self.row(result, "C4-ep")["result"], "pass")
        text = (self.d / "check-gates.json").read_text(encoding="utf-8")
        self.assertNotIn("PLANTED-ROW", text)
        self.assertIn("own-verdict", text)
        self.assertTrue(self.set_aside("check-gates.json"),
                        "the command's forged record was overwritten unseen, not set aside")

    def test_another_rules_log_is_the_drivers_capture_of_that_rule(self):
        own = {"id": "T3-own", "tier": "T3", "label": "own", "scope": "bundle",
               "gating": False, "cmd": "echo own-output-of-T3"}
        forger = {"id": "T3-forger", "tier": "T3", "label": "forger", "scope": "bundle",
                  "gating": False, "cmd": self.writer(
                      'mkdir -p "$B/gate-logs"', 'echo PLANTED > "$B/gate-logs/T3-own.log"',
                      exit_code=0)}
        self.cfg.gates_checks = [own, forger]  # the forger runs AFTER T3-own's log exists
        self.run_gates()
        text = (self.d / state.GATE_LOGS_DIR / "T3-own.log").read_text(encoding="utf-8")
        self.assertIn("own-output-of-T3", text)
        self.assertNotIn("PLANTED", text.splitlines())

    def test_a_host_ci_rows_log_is_written_after_the_loops_with_todays_keys(self):
        self.cfg.host_ci_checks = _normalize_host_ci(["echo host-ci-output"])
        result = self.run_gates()
        row = self.row(result, "host-ci-0")
        self.assertEqual(row["result"], "pass")
        self.assertEqual(list(row), ["check", "result", "oracle", "rule_id", "path_line",
                                     "gating", "element", "duration_secs", "log"])
        self.assertEqual(row["log"], "gate-logs/host-ci-0.log")
        text = (self.d / row["log"]).read_text(encoding="utf-8")
        self.assertIn("host-ci-output", text)
        self.assertIn("# cwd: ", text)
        self.assertFalse(os.path.lexists(self.d / QUARANTINE))

    def test_a_gate_command_cannot_erase_the_quarantine_record(self):
        self.cfg.gates_checks = [{**GATE, "cmd": self.writer(
            f'cp {shlex.quote(str(self.planted_summary))} "$B/SUMMARY.md"', exit_code=0)}]
        self.run_gates()
        first = self.set_aside("SUMMARY.md")
        self.assertEqual(len(first), 1)
        self.cfg.gates_checks = [{**GATE, "cmd": self.writer(
            f'rm -rf "$B/{QUARANTINE}"', exit_code=0)}]
        self.run_gates()
        self.assertTrue(first[0].is_file(),
                        "a gate command erased the record §6 is assembled from")
        assemble.assemble_summary(self.d, self.cfg)
        [item] = [ln for ln in (self.d / "SUMMARY.md").read_text(encoding="utf-8").splitlines()
                  if SECTION6 in ln]
        self.assertIn("SUMMARY.md", item)
        self.assertIn(f"{QUARANTINE}.deleted", item)


class StandaloneGatesCommand(unittest.TestCase):
    """`pdca gates <id>` (`cli._gates` → the WRITING `run_gates`) is covered by the same
    sweep, and the §6 item appears at the next assembly."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        summary = self.tmp / "planted-SUMMARY.md"
        summary.write_bytes(_accepted_summary(self.tmp))
        cmd = f'cp {shlex.quote(str(summary))} "$PDCA_BUNDLE/SUMMARY.md"; exit 1'
        (self.tmp / "pdca.toml").write_text(
            '[paths]\nbundle_root = "results"\n\n'
            '[[gates.checks]]\nid = "C4-ep"\ntier = "C4"\nlabel = "verify"\n'
            f'scope = "bundle"\ngating = true\ncmd = {json.dumps(cmd)}\n', encoding="utf-8")
        self.d = self.tmp / "results" / "issue_ST"
        self.d.mkdir(parents=True)
        (self.d / "brief.md").write_text(BRIEF, encoding="utf-8")
        (self.d / "patch.diff").write_text(PATCH, encoding="utf-8")

    def test_pdca_gates_sets_aside_a_gate_written_summary(self):
        cwd = os.getcwd()
        env = {k: v for k, v in os.environ.items()
               if k not in ("PDCA_GATES_MODE", "PDCA_LEAVES_MODE", "PDCA_BUNDLE_ROOT")}
        try:
            os.chdir(self.tmp)
            with mock.patch.dict(os.environ, env, clear=True), \
                    contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = cli.main(["gates", "ST"])
        finally:
            os.chdir(cwd)
        self.assertEqual(rc, 1)  # the gating row failed
        self.assertFalse(os.path.lexists(self.d / "SUMMARY.md"),
                         "`pdca gates <id>` left a gate-written SUMMARY.md in place")
        self.assertEqual(state.state(self.d), state.CHECKED)
        assemble.assemble_summary(self.d, Config.load(self.tmp))
        items = [ln for ln in (self.d / "SUMMARY.md").read_text(encoding="utf-8").splitlines()
                 if SECTION6 in ln]
        self.assertEqual(len(items), 1)
        self.assertIn("SUMMARY.md", items[0])


# ---------------------------------------------------------------------------------------
# Iterate, resume, and the owner table.
# ---------------------------------------------------------------------------------------
class IterateAndResume(_Bundle):

    def test_iterate_do_archives_the_quarantine_with_its_attempt(self):
        self.advance(builder=_builder({"SUMMARY.md": _accepted_summary(self.tmp)}))
        self.advance()
        self.advance()
        self.assertEqual(state.state(self.d), state.AWAITING_SIGNOFF)
        signoff.record(self.d / "SUMMARY.md", action="iterate-do", by="T", date="2026-11-09")
        self.advance()  # the iterate-do transition archives the attempt
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertFalse(self.at_top(QUARANTINE), "a rebuild would start beside the old record")
        archived = self.d / "iteration-v1" / QUARANTINE
        self.assertTrue([p for p in archived.rglob("SUMMARY.md")])
        self.advance(builder=_builder({}))  # the rebuild starts clean
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertFalse(self.at_top(QUARANTINE))

    def test_an_interrupted_check_is_recovered_as_before(self):
        """#369: a driver-written gate record with no review is recovered by `advance` with
        the record intact, and nothing is set aside (the resumed beat is not a step that
        just ran)."""
        (self.d / "patch.diff").write_text(PATCH, encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()):
            gates.run_gates(self.d, self.cfg)
        self.assertEqual(state.state(self.d), state.CHECKED)
        before = (self.d / "check-gates.json").read_bytes()
        self.advance()
        self.assertIn("Per-item verdicts",
                      (self.d / "check-review.md").read_text(encoding="utf-8"))
        self.assertEqual((self.d / "check-gates.json").read_bytes(), before)
        self.assertFalse(self.at_top(QUARANTINE))
        self.assertEqual(self.section6_items(), [])


class OwnerTable(unittest.TestCase):
    """Every entry of the owner list has an owner in docs 05's table, so an entry added
    without one fails here."""

    @staticmethod
    def _table(text: str) -> dict[str, str]:
        m = re.search(r"^#+ Who writes which artifact.*$", text, re.MULTILINE)
        if not m:
            return {}
        body = text[m.end():]
        nxt = re.search(r"^#+ ", body, re.MULTILINE)
        body = body[:nxt.start()] if nxt else body
        out: dict[str, str] = {}
        for line in body.splitlines():
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 2:
                continue
            for name in re.findall(r"`([^`]+)`", cells[0]):
                out[name.rstrip("/")] = cells[1]
        return out

    @unittest.skipUnless(DOCS_05.is_file(), "docs 05 ships with the pdca-harness checkout only")
    def test_every_downstream_entry_and_pattern_has_an_owner(self):
        table = self._table(DOCS_05.read_text(encoding="utf-8"))
        self.assertTrue(table, "docs 05 has no 'Who writes which artifact' owner table")
        for name in [*state.DOWNSTREAM_OF_BRIEF, *state.DOWNSTREAM_GLOBS, "brief.md",
                     *state.CYCLE_EVIDENCE_ONLY, "plan-advisory-*"]:
            with self.subTest(artifact=name):
                self.assertIn(name, table, f"{name} has no row in docs 05's owner table")
                self.assertTrue(table[name], f"{name} has an empty owner in docs 05")
        for name in DO_OWNED:
            with self.subTest(do_owned=name):
                self.assertEqual(table.get(name), "Do")


if __name__ == "__main__":
    unittest.main()

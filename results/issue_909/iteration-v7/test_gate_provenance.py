"""The gate run under the provenance rule (issue #909; stdlib unittest).

Every gate command runs with `$PDCA_BUNDLE` = the bundle directory, as the driver's own user,
so the test a patch ships can write the bundle while the gates run. A bundle file counts as
evidence only if the beat that owns it wrote it (ADR-0006; `state.EVIDENCE_OWNERS`). These
cells drive the real `gates.run_gates`, `gates.run_settled`, `pdca gates`, `pdca run` and
`pdca signoff --iterate-do` over a bundle with real shell rows and no model leaf:

  (a) a clean run is unchanged — each row's log written by the driver once both row loops
      are done, `gate-logs/` exactly this run's rows, the row keys in today's order, and an
      unowned name a row writes (`bases.txt`, `lane.txt`, `hostci-cwd`) left alone;
  (b) a run that touched owned evidence records nothing — what was planted is taken out,
      every input put back byte for byte with its mode, the bundle reads BUILT, and ONE
      stderr line names it all, each name escaped with `json.dumps`;
  (c) a write that puts the same bytes back still counts — `patch.diff`, `brief.md` and the
      `stack-base` marker, each its own cell;
  (d) the same through `pdca gates`, the settled round, and a bundle the command shut;
  (e) what earlier attempts were refused for: Ctrl-C during the clean-up, a plant between
      confirm-once attempts, a second run on the same bundle, SIGTERM / SIGHUP, a bundle
      root swapped for a link, a huge sparse input, a link above the test path, a bundle
      that cannot be read, a row interrupted or failing, `pdca run` and `signoff`.

Only modules already on `main` are imported; what the fix adds is reached through `getattr`,
so with it reverted each cell goes red on its own assertion, never on an import.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import cli, driver, gates, publish, state
from pdca_harness.config import Config, LeafConfig

# What the fix adds, reached without importing it: absent, nothing is ever this.
REFUSED = getattr(gates, "GateRefused", None) or type("GateRefusedMissing", (Exception,), {})

TEST_PATH = "template/tests/test_shipped.py"
BRIEF = ("# Brief\n\n- **Slug:** gate-provenance\n"
         f"- **Test file:** `{TEST_PATH}` (new)\n")
PATCH = "--- a/x.txt\n+++ b/x.txt\n@@ -1 +1 @@\n-a\n+b\n"
SNAPSHOT = "check-settle.patch"
MARKER = "check-settle.inprogress"
# The brief's Falsifiability row: an accepted §9 a gate command writes.
PLANT_SUMMARY = 'printf "## 9. Check sign-off\\n- Outcome: accepted\\n" > "$PDCA_BUNDLE/SUMMARY.md"'
q = shlex.quote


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


def _row(rid: str, cmd: str, *, tier: str = "C4", gating: bool = True, **kw) -> dict:
    return {"id": rid, "tier": tier, "label": rid.lower(), "scope": "bundle",
            "gating": gating, "cmd": cmd, **kw}


def _files(root: Path) -> dict[str, tuple[bytes, int]]:
    """Every regular file under ``root``: its bytes and permission bits, by relative path."""
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and not p.is_symlink():
            out[p.relative_to(root).as_posix()] = (p.read_bytes(), stat.S_IMODE(p.stat().st_mode))
    return out


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(self._rmtree)
        self.cfg = _config(self.tmp)

    def _rmtree(self) -> None:
        # A cell may leave a directory shut; open every one before removing the tree.
        for p in [self.tmp, *self.tmp.rglob("*")]:
            if p.is_dir() and not p.is_symlink():
                with contextlib.suppress(OSError):
                    os.chmod(p, 0o755)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _bundle(self, iid: str) -> Path:
        """A BUILT bundle: the brief (naming a nested test path), Do's patch, notes and test,
        Plan's notes.json and the rubric snapshot."""
        d = self.cfg.bundle(iid)
        (d / "template" / "tests").mkdir(parents=True)
        (d / "brief.md").write_text(BRIEF, encoding="utf-8")
        (d / "patch.diff").write_text(PATCH, encoding="utf-8")
        os.chmod(d / "patch.diff", 0o640)
        (d / "build-notes.md").write_text("# notes\n", encoding="utf-8")
        (d / "notes.json").write_text("{}\n", encoding="utf-8")
        (d / "rubric-snapshot.md").write_text("# rubric\n", encoding="utf-8")
        (d / TEST_PATH).write_text("import unittest\n", encoding="utf-8")
        self.assertEqual(state.state(d), state.BUILT)
        return d

    def _gates(self, d: Path, **kw) -> tuple[Exception | None, str, dict | None]:
        """`gates.run_gates` with stderr captured: (what it raised, stderr, what it returned)."""
        err = io.StringIO()
        raised = result = None
        with redirect_stderr(err):
            try:
                result = gates.run_gates(d, self.cfg, **kw)
            except Exception as exc:  # noqa: BLE001 — the refusal is an Exception subclass
                raised = exc
        return raised, err.getvalue(), result

    @staticmethod
    def _lines(d: Path, err: str) -> list[str]:
        return [ln for ln in err.splitlines()
                if ln.startswith(f"gates: {d.name} — gate run refused:")]

    def _refused(self, d: Path, raised, err: str, *names: str, reads: str = state.BUILT,
                 fresh: bool = True) -> str:
        """The run raised, recorded nothing, left the bundle reading ``reads``, and said so on
        ONE line naming each of ``names`` through `json.dumps`. Returns that line."""
        self.assertIsInstance(raised, REFUSED, err)
        lines = self._lines(d, err)
        self.assertEqual(len(lines), 1, err)
        for name in names:
            self.assertIn(json.dumps(name), lines[0])
        if fresh:
            for name in ("check-gates.json", "check-gates.md", "gate-logs"):
                self.assertFalse(os.path.lexists(d / name), name)
        self.assertEqual(state.state(d), reads)
        return lines[0]

    def _deferred_round(self, d: Path) -> None:
        """A clean round that defers its `rounds = "settled"` row (#1040): the record holds it
        `pending`, pinned to the snapshot of patch.diff."""
        self.cfg.gates_checks = [_row("C4-verify", "echo ok"),
                                 _row("T2-slow", "echo slow", tier="T2", gating=False,
                                      rounds="settled")]
        raised, err, _ = self._gates(d, defer_settled=True)
        self.assertIsNone(raised, err)
        self.assertEqual(self._pending(d), ["T2-slow"])

    @staticmethod
    def _pending(d: Path) -> list[str]:
        rows = json.loads((d / "check-gates.json").read_text(encoding="utf-8"))["rows"]
        return [r["rule_id"] for r in rows if r["result"] == "pending"]

    def _awaiting(self, iid: str) -> Path:
        """A bundle at AWAITING_SIGNOFF over a pinned record (#1040): the round deferred a
        row and SUMMARY was assembled from it, its §9 not yet decided."""
        d = self._bundle(iid)
        self._deferred_round(d)
        (d / "SUMMARY.md").write_text("# SUMMARY\n\n## 9. Check sign-off\n- Outcome:\n",
                                      encoding="utf-8")
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)
        return d

    def _cli_gates(self, d: Path) -> tuple[int | None, str]:
        """`pdca gates <id>` through `cli.main`: (exit code — None when it raised, stderr)."""
        return self._main("gates", d.name.removeprefix("issue_"))

    def _main(self, *argv: str) -> tuple[int | None, str]:
        err = io.StringIO()
        rc = None
        with mock.patch.object(cli.Config, "load", return_value=self.cfg), \
                redirect_stderr(err), redirect_stdout(io.StringIO()):
            try:
                rc = cli.main(list(argv))
            except Exception as exc:  # noqa: BLE001 — a traceback is what the cell rules out
                err.write(f"\nraised {type(exc).__name__}: {exc}\n")
        return rc, err.getvalue()


class A_CleanRun(_Base):
    def test_a_a_clean_run_writes_this_runs_logs_after_both_loops(self) -> None:
        # Pass, fail (confirmed once), a fail→pass confirm-once row and a host_ci row. Each
        # later row checks that no log of this run exists yet: the driver writes them only
        # once both loops are done. An unowned name each writes is no state and stays.
        d = self._bundle("CLEAN")
        (d / "gate-logs").mkdir()
        (d / "gate-logs" / "stale.log").write_text("a run before\n", encoding="utf-8")
        count, tree = self.tmp / "flaky-count", self.tmp / "tree"
        tree.mkdir()
        no_log = 'test ! -e "$PDCA_BUNDLE/gate-logs/{}.log"'
        self.cfg.gates_checks = [
            _row("A-pass", 'echo ok; printf x > "$PDCA_BUNDLE/bases.txt"'),
            _row("B-fail", f'{no_log.format("A-pass")} && echo red; exit 1', tier="T2"),
            _row("C-flaky", f'n=$(cat {q(str(count))} 2>/dev/null || echo 0); '
                            f'echo $((n + 1)) > {q(str(count))}; test "$n" -ge 1', tier="T3"),
            _row("D-probe", f'{no_log.format("A-pass")} && {no_log.format("C-flaky")} && '
                            'printf 1 > "$PDCA_BUNDLE/lane.txt"', tier="T4"),
        ]
        self.cfg.host_ci_checks = [{"id": "H-host", "tier": "T2", "label": "host", "gating": True,
                                    "cmd": f'{no_log.format("D-probe")} && '
                                           'pwd > "$PDCA_BUNDLE/hostci-cwd"'}]
        with mock.patch.object(gates.worktree, "for_gate",
                               lambda bundle, cfg, hold=None, **pin: (tree, None)):
            raised, err, result = self._gates(d)
        self.assertIsNone(raised, err)
        self.assertEqual(self._lines(d, err), [])
        rows = {r["rule_id"]: r for r in result["rows"] if r.get("rule_id")}
        self.assertEqual({k: rows[k]["result"] for k in ("A-pass", "B-fail", "C-flaky",
                                                          "D-probe", "H-host")},
                         {"A-pass": "pass", "B-fail": "fail", "C-flaky": "pass",
                          "D-probe": "pass", "H-host": "pass"})
        # The additive keys, in today's order, after every key a row had before them.
        for rid in ("A-pass", "D-probe", "H-host"):
            self.assertEqual(list(rows[rid])[-2:], ["duration_secs", "log"], rid)
        self.assertEqual(list(rows["B-fail"])[-3:], ["attempts", "duration_secs", "log"])
        self.assertEqual(list(rows["C-flaky"])[-4:],
                         ["attempts", "flaky", "duration_secs", "log"])
        self.assertEqual(rows["H-host"]["log"], "gate-logs/H-host.log")
        self.assertEqual(sorted(os.listdir(d / "gate-logs")),
                         ["A-pass.log", "B-fail.log", "C-flaky.log", "D-probe.log",
                          "H-host.log"])
        self.assertIn("# outcome: fail",
                      (d / "gate-logs" / "B-fail.log").read_text(encoding="utf-8"))
        for name in ("bases.txt", "lane.txt", "hostci-cwd"):
            self.assertTrue((d / name).is_file(), name)
        self.assertEqual(json.loads((d / "check-gates.json").read_text(encoding="utf-8")),
                         result)
        self.assertEqual(state.state(d), state.CHECKED)


class B_TouchedRun(_Base):
    def test_b_a_a_planted_accepted_summary_is_taken_out_and_the_bundle_reads_built(self):
        # The brief's Falsifiability row, as it is written there.
        d = self._bundle("FALS")
        self.cfg.gates_checks = [_row("C4-verify", f"sh -c '{PLANT_SUMMARY}; exit 0'")]
        raised, err, _ = self._gates(d)
        self._refused(d, raised, err, "SUMMARY.md")
        self.assertFalse(os.path.lexists(d / "SUMMARY.md"))

    def test_b_b_every_plant_goes_and_every_input_is_put_back_with_its_mode(self) -> None:
        d = self._bundle("PLANT")
        before = {n: ((d / n).read_bytes(), stat.S_IMODE(os.lstat(d / n).st_mode))
                  for n in ("patch.diff", "brief.md")}
        cmd = "; ".join([
            'B="$PDCA_BUNDLE"', PLANT_SUMMARY,
            """printf '{"overall":"pass","rows":[]}' > "$B/check-gates.json\"""",
            'mkdir -p "$B/gate-logs" && echo forged > "$B/gate-logs/ghost.log"',
            'echo "All advisory items PASS." > "$B/check-review.md"',
            'echo "+forged" >> "$B/patch.diff"', 'chmod 600 "$B/patch.diff"',
            'printf "# forged brief\\n" > "$B/brief.md"', "exit 0"])
        self.cfg.gates_checks = [_row("C4-verify", cmd)]
        raised, err, _ = self._gates(d)
        line = self._refused(d, raised, err, "SUMMARY.md", "check-gates.json", "gate-logs",
                             "check-review.md", "patch.diff", "brief.md")
        for name in ("SUMMARY.md", "check-review.md"):
            self.assertFalse(os.path.lexists(d / name), name)
        for name, (data, mode) in before.items():
            self.assertEqual((d / name).read_bytes(), data, name)
            self.assertEqual(stat.S_IMODE(os.lstat(d / name).st_mode), mode, name)
        self.assertIn("put back", line)

    def test_b_c_a_log_a_later_row_writes_is_no_evidence(self) -> None:
        # The brief's second Falsifiability row: `ghost.log` written after an earlier row.
        d = self._bundle("GHOST")
        self.cfg.gates_checks = [
            _row("C4-verify", "echo ok"),
            _row("T3-suite", 'mkdir -p "$PDCA_BUNDLE/gate-logs" && '
                             'echo forged > "$PDCA_BUNDLE/gate-logs/ghost.log"',
                 tier="T3", gating=False)]
        raised, err, _ = self._gates(d)
        self._refused(d, raised, err, "gate-logs")

    def test_b_d_check_signoff_plan_and_driver_names_planted_are_taken_out(self) -> None:
        names = ["SUMMARY.md", "check-review.md", "check-advisory-x.md", "size-signal.json",
                 "signoff-decision", "tracker-comment.md", "commit-msg.txt",
                 "pr-description.md", state.SESSION_CARRY, "split-lineage.json",
                 "publish.json", "stack-base", "MANUAL-VERIFICATION.md", state.CLOSE_MARKER,
                 "check-gates.md"]
        d = self._bundle("LATER")
        self.cfg.gates_checks = [_row("C4-verify", " ".join(
            ["for n in", *(q(n) for n in names), '; do echo x > "$PDCA_BUNDLE/$n"; done']))]
        raised, err, _ = self._gates(d)
        self._refused(d, raised, err, *names)
        for name in names:
            self.assertFalse(os.path.lexists(d / name), name)

    def test_b_e_an_earlier_record_and_its_logs_are_left_as_they_were(self) -> None:
        # A `pdca gates` re-run: gate-logs/ and the record of a run before are there at launch.
        d = self._bundle("RERUN")
        self.cfg.gates_checks = [_row("C4-verify", "echo first")]
        raised, err, _ = self._gates(d)
        self.assertIsNone(raised, err)
        record = {n: (d / n).read_bytes() for n in ("check-gates.json", "check-gates.md")}
        logs = _files(d / "gate-logs")
        self.cfg.gates_checks = [_row("C4-verify", 'echo forged > "$PDCA_BUNDLE/gate-logs/'
                                                   'C4-verify.log"; echo forged > '
                                                   '"$PDCA_BUNDLE/gate-logs/other.log"')]
        raised, err, _ = self._gates(d)
        self._refused(d, raised, err, "gate-logs", reads=state.CHECKED, fresh=False)
        self.assertEqual(_files(d / "gate-logs"), logs)
        self.assertEqual({n: (d / n).read_bytes() for n in record}, record)

    def test_b_f_do_plan_and_driver_inputs_are_put_back_whatever_their_size(self) -> None:
        # Removed, rewritten, chmod'ed: a patch over the sizer's 1 MiB cap, the brief's test
        # path (nested), Do's notes, Plan's notes.json and the rubric snapshot.
        d = self._bundle("INPUTS")
        (d / "patch.diff").write_bytes(PATCH.encode() + b"+" * (2 << 20) + b"\n")
        publish.write_stack_base(d, "pdca-integration/main")
        names = ["patch.diff", TEST_PATH, "build-notes.md", "notes.json", "rubric-snapshot.md",
                 "stack-base"]
        before = {n: ((d / n).read_bytes(), stat.S_IMODE(os.lstat(d / n).st_mode))
                  for n in names}
        b = '"$PDCA_BUNDLE"'
        self.cfg.gates_checks = [_row("C4-verify", "; ".join([
            f"rm {b}/patch.diff", f"echo '# forged' >> {b}/{TEST_PATH}",
            f"chmod 000 {b}/build-notes.md", f"printf '{{}}x' > {b}/notes.json",
            f"rm {b}/rubric-snapshot.md", f"printf 'forged\\n' > {b}/stack-base"]))]
        raised, err, _ = self._gates(d)
        line = self._refused(d, raised, err, *names)
        for name, (data, mode) in before.items():
            self.assertEqual((d / name).read_bytes(), data, name)
            self.assertEqual(stat.S_IMODE(os.lstat(d / name).st_mode), mode, name)
        self.assertNotIn("could NOT be put back", line)

    def test_b_g_an_archived_attempt_and_sources_are_put_back(self) -> None:
        d = self._bundle("ARCH")
        (d / "iteration-v1").mkdir()
        (d / "iteration-v1" / "build-notes.md").write_text("attempt 1\n", encoding="utf-8")
        (d / "sources").mkdir()
        (d / "sources" / "thread.md").write_text("the thread\n", encoding="utf-8")
        before = {n: _files(d / n) for n in ("iteration-v1", "sources")}
        self.cfg.gates_checks = [_row("C4-verify", 'echo forged >> "$PDCA_BUNDLE/iteration-v1/'
                                                   'build-notes.md"; echo x > '
                                                   '"$PDCA_BUNDLE/sources/new.md"')]
        raised, err, _ = self._gates(d)
        self._refused(d, raised, err, "iteration-v1", "sources")
        self.assertEqual({n: _files(d / n) for n in before}, before)


class C_SameBytesPutBack(_Base):
    """One row rewrites an input, a later row reads it, a third copies the bytes back."""

    def _rewrite_read_restore(self, iid: str, name: str, reader: str) -> None:
        d = self._bundle(iid)
        if name == "stack-base":
            publish.write_stack_base(d, "pdca-integration/main")
        keep, seen = self.tmp / f"keep-{iid}", self.tmp / f"seen-{iid}"
        before = (d / name).read_bytes()
        self.cfg.gates_checks = [
            _row("T2-write", f'cp "$PDCA_BUNDLE/{name}" {q(str(keep))} && '
                             f'printf "forged\\n" > "$PDCA_BUNDLE/{name}"',
                 tier="T2", gating=False),
            _row("C4-verify", f"{reader} >> {q(str(seen))}"),
            _row("T3-restore", f'cp {q(str(keep))} "$PDCA_BUNDLE/{name}"', tier="T3",
                 gating=False)]
        raised, err, _ = self._gates(d)
        self._refused(d, raised, err, name)
        self.assertEqual((d / name).read_bytes(), before)
        # No row after the rewrite measured the forged input.
        self.assertFalse(seen.exists() and "forged" in seen.read_text(encoding="utf-8"))

    def test_c_a_patch_diff(self) -> None:
        self._rewrite_read_restore("CPATCH", "patch.diff", 'cat "$PDCA_BUNDLE/patch.diff"')

    def test_c_b_brief_md(self) -> None:
        self._rewrite_read_restore("CBRIEF", "brief.md", 'cat "$PDCA_BUNDLE/brief.md"')

    def test_c_c_the_stack_base_marker_read_for_the_base_export(self) -> None:
        # Under wave_mode = "stack" the C4 row's base export is read from `stack-base`.
        self.assertEqual(self.cfg.wave_mode, "stack")
        self._rewrite_read_restore("CSTACK", "stack-base", 'echo "$PDCA_VERIFY_BASE"')


class D_EveryEntryPoint(_Base):
    def test_d_a_pdca_gates_exits_non_zero_with_the_line_and_no_traceback(self) -> None:
        d = self._bundle("CLI")
        self.cfg.gates_checks = [_row("C4-verify", PLANT_SUMMARY)]
        rc, err = self._cli_gates(d)
        self.assertEqual(rc, 1, err)
        self.assertEqual(len(self._lines(d, err)), 1, err)
        self.assertNotIn("raised", err)
        self.assertEqual(state.state(d), state.BUILT)

    def test_d_b_pdca_gates_over_awaiting_signoff_keeps_record_summary_and_marker(self):
        d = self._awaiting("AWAIT")
        kept = {n: (d / n).read_bytes() for n in ("check-gates.json", "SUMMARY.md", SNAPSHOT)}
        self.cfg.gates_checks[0]["cmd"] = PLANT_SUMMARY   # rewrites SUMMARY: §9 accepted
        rc, err = self._cli_gates(d)
        self.assertEqual(rc, 1, err)
        lines = self._lines(d, err)
        self.assertEqual(len(lines), 1, err)
        self.assertIn(json.dumps("SUMMARY.md"), lines[0])
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)
        self.assertEqual({n: (d / n).read_bytes() for n in kept}, kept)
        # Written by the driver before any row, so accept stays refused (fail-closed).
        self.assertTrue((d / MARKER).is_file())

    def test_d_c_the_settled_round_splices_nothing_after_a_plant(self) -> None:
        d = self._bundle("SETTLE")
        self._deferred_round(d)
        (d / MARKER).write_text("settling\n", encoding="utf-8")   # as `driver.settle` does
        record, patch = (d / "check-gates.json").read_bytes(), (d / "patch.diff").read_bytes()
        self.cfg.gates_checks[1]["cmd"] = (f'{PLANT_SUMMARY}; echo "+forged" >> '
                                           '"$PDCA_BUNDLE/patch.diff"')
        err = io.StringIO()
        with redirect_stderr(err):
            out = gates.run_settled(d, self.cfg)
        self.assertEqual((d / "check-gates.json").read_bytes(), record)
        self.assertEqual(self._pending(d), ["T2-slow"])
        self.assertEqual(out["rows"], json.loads(record)["rows"])
        self.assertFalse(os.path.lexists(d / "SUMMARY.md"))
        self.assertEqual((d / "patch.diff").read_bytes(), patch)
        self.assertTrue((d / MARKER).is_file())
        lines = self._lines(d, err.getvalue())
        self.assertEqual(len(lines), 1, err.getvalue())
        self.assertIn("nothing was spliced", lines[0])
        self.assertEqual(state.state(d), state.CHECKED)

    def test_d_d_a_clean_settled_round_writes_each_spliced_rows_log(self) -> None:
        d = self._bundle("SETLOG")
        self._deferred_round(d)
        self.assertFalse((d / "gate-logs" / "T2-slow.log").exists())
        err = io.StringIO()
        with redirect_stderr(err):
            out = gates.run_settled(d, self.cfg)
        self.assertEqual(self._lines(d, err.getvalue()), [])
        row = next(r for r in out["rows"] if r["rule_id"] == "T2-slow")
        self.assertEqual((row["result"], row["log"], row["settled"]),
                         ("pass", "gate-logs/T2-slow.log", True))
        self.assertIn("# cmd: echo slow",
                      (d / "gate-logs" / "T2-slow.log").read_text(encoding="utf-8"))
        self.assertTrue((d / "gate-logs" / "C4-verify.log").is_file())   # Pass A's kept

    @unittest.skipIf(os.name != "posix" or os.geteuid() == 0, "needs POSIX modes, not root")
    def test_d_e_a_bundle_the_command_shut_is_opened_cleaned_and_its_mode_set_back(self):
        for mode in (0o555, 0o000):
            with self.subTest(mode=oct(mode)):
                d = self._bundle(f"SHUT{mode:o}")
                self.cfg.gates_checks = [_row("C4-verify", "; ".join([
                    PLANT_SUMMARY, 'mkdir -p "$PDCA_BUNDLE/check-advisory-x.md/sub"',
                    'echo x > "$PDCA_BUNDLE/check-advisory-x.md/sub/f"',
                    'chmod 555 "$PDCA_BUNDLE/check-advisory-x.md/sub" '
                    '"$PDCA_BUNDLE/check-advisory-x.md"',
                    f'chmod {mode:o} "$PDCA_BUNDLE"']))]
                raised, err, _ = self._gates(d)
                self.assertEqual(stat.S_IMODE(os.stat(d).st_mode), mode)   # as the row left it
                os.chmod(d, 0o755)
                line = self._refused(d, raised, err, "SUMMARY.md", "check-advisory-x.md")
                self.assertIn("opened it to itself", line)
                self.assertFalse(os.path.lexists(d / "SUMMARY.md"))
                self.assertFalse(os.path.lexists(d / "check-advisory-x.md"))


class E_EarlierFindings(_Base):
    def test_e_a_ctrl_c_during_the_clean_up_waits_for_it_to_end(self) -> None:
        d = self._bundle("INT")
        self.cfg.gates_checks = [_row("C4-verify", PLANT_SUMMARY)]
        real = getattr(gates, "_take_out", None)

        def take_out(*a, **kw):
            os.kill(os.getpid(), signal.SIGINT)   # Ctrl-C as the clean-up starts
            return real(*a, **kw)

        old = signal.signal(signal.SIGINT, signal.default_int_handler)
        self.addCleanup(signal.signal, signal.SIGINT, old)
        err, got = io.StringIO(), None
        with mock.patch.object(gates, "_take_out", take_out, create=True), \
                redirect_stderr(err):
            try:
                gates.run_gates(d, self.cfg)
            except BaseException as exc:  # noqa: BLE001 — the KeyboardInterrupt is the point
                got = exc
        self.assertIsInstance(got, KeyboardInterrupt)
        self.assertFalse(os.path.lexists(d / "SUMMARY.md"))
        self.assertEqual(len(self._lines(d, err.getvalue())), 1, err.getvalue())
        self.assertEqual(state.state(d), state.BUILT)

    def test_e_b_a_plant_between_confirm_once_attempts_is_seen(self) -> None:
        # Attempt 1 plants and fails; the re-run would remove the plant and pass.
        d = self._bundle("TRANS")
        runs = q(str(self.tmp / "attempts"))
        self.cfg.gates_checks = [_row("C4-verify", (
            f'echo run >> {runs}; if [ "$(wc -l < {runs})" -eq 1 ]; then {PLANT_SUMMARY}; '
            'exit 1; fi; rm -f "$PDCA_BUNDLE/SUMMARY.md"'))]
        raised, err, _ = self._gates(d)
        self._refused(d, raised, err, "SUMMARY.md")
        self.assertEqual((self.tmp / "attempts").read_text(encoding="utf-8").split(), ["run"])

    def test_e_c_a_second_gate_run_on_the_bundle_is_refused_and_writes_nothing(self) -> None:
        d = self._bundle("TWO")
        self.cfg.gates_checks = [_row("C4-verify", "echo ok")]
        real, inner = gates._attempt, {}

        def attempt(*a, **kw):
            if not inner:
                inner["busy"] = True
                err = io.StringIO()
                with redirect_stderr(err):
                    try:
                        inner["got"] = gates.run_gates(d, self.cfg)
                    except Exception as exc:  # noqa: BLE001
                        inner["got"] = exc
                inner["err"], inner["files"] = err.getvalue(), sorted(os.listdir(d))
            return real(*a, **kw)

        with mock.patch.object(gates, "_attempt", attempt):
            raised, err, result = self._gates(d)
        self.assertIsInstance(inner["got"], REFUSED, inner["err"])
        self.assertIn("another gate run holds this bundle", inner["err"])
        self.assertNotIn("check-gates.json", inner["files"])
        self.assertIsNone(raised, err)   # the first run is not disturbed
        self.assertEqual(result["overall"], "pass")
        self.assertTrue((d / "gate-logs" / "C4-verify.log").is_file())

    @unittest.skipIf(os.name != "posix", "SIGTERM / SIGHUP from a row need POSIX")
    def test_e_d_sigterm_and_sighup_run_the_clean_up_then_stop_the_driver(self) -> None:
        src = Path(gates.__file__).resolve().parents[1]
        child = ("import sys\nfrom pathlib import Path\nfrom pdca_harness import gates\n"
                 "from pdca_harness.config import Config, LeafConfig\n"
                 "root = Path(sys.argv[1])\n"
                 "cfg = Config(root=root, bundle_root=root / 'results', "
                 "process_dir=root / 'process', templates_dir=root / 'templates', "
                 "default_branch='main', tracker_system='github', tracker_url='', "
                 "issue_id_example='#1', builder=LeafConfig(mode='stub', family='claude'), "
                 "reviewer=LeafConfig(mode='stub', family='codex'))\n"
                 "cfg.gates_checks = [{'id': 'C4-verify', 'tier': 'C4', 'label': 'v', "
                 "'scope': 'bundle', 'gating': True, 'cmd': sys.argv[3]}]\n"
                 "gates.run_gates(cfg.bundle(sys.argv[2]), cfg)\n")
        for name in ("SIGTERM", "SIGHUP"):
            with self.subTest(name):
                d = self._bundle(name)
                cmd = f"{PLANT_SUMMARY}; kill -{name[3:]} $PPID; sleep 30"
                proc = subprocess.run(
                    [sys.executable, "-c", child, str(self.tmp), name, cmd],
                    env={**os.environ, "PYTHONPATH": str(src)}, capture_output=True,
                    text=True, timeout=120)
                self.assertEqual(proc.returncode, -getattr(signal, name), proc.stderr)
                self.assertFalse(os.path.lexists(d / "SUMMARY.md"), proc.stderr)
                self.assertEqual(len(self._lines(d, proc.stderr)), 1, proc.stderr)
                self.assertIn(f"stopped by {name}", self._lines(d, proc.stderr)[0])
                self.assertEqual(state.state(d), state.BUILT)

    def test_e_e_a_bundle_root_swapped_for_a_link_is_touched_no_further(self) -> None:
        d = self._bundle("SWAP")
        victim = self.tmp / "victim"
        victim.mkdir()
        for name, text in (("SUMMARY.md", "## 9. Check sign-off\n- Outcome: accepted\n"),
                           ("check-review.md", "PASS\n"), ("unrelated.txt", "x\n")):
            (victim / name).write_text(text, encoding="utf-8")
        before = _files(victim)
        moved = d.with_name(d.name + ".moved")
        self.cfg.gates_checks = [_row("C4-verify", f'mv "$PDCA_BUNDLE" {q(str(moved))} && '
                                                   f'ln -s {q(str(victim))} "$PDCA_BUNDLE"')]
        raised, err, _ = self._gates(d)
        self.assertIsInstance(raised, REFUSED, err)
        self.assertEqual(_files(victim), before)
        self.assertEqual(sorted(os.listdir(victim)), sorted(before))
        lines = self._lines(d, err)
        self.assertEqual(len(lines), 1, err)
        self.assertIn("no longer the directory the rows started in", lines[0])

    def test_e_f_a_huge_sparse_input_is_put_back_without_being_read(self) -> None:
        probe = self.tmp / "sparse-probe"
        try:
            with open(probe, "wb") as fh:
                fh.truncate(64 << 30)
        except (OSError, OverflowError):
            self.skipTest("no sparse 64 GiB file here")
        probe.unlink()
        d = self._bundle("SPARSE")
        before = (d / "patch.diff").read_bytes()
        self.cfg.gates_checks = [_row("C4-verify", 'truncate -s 64G "$PDCA_BUNDLE/patch.diff"')]
        t0 = time.monotonic()
        raised, err, _ = self._gates(d)
        took = time.monotonic() - t0
        self._refused(d, raised, err, "patch.diff")
        self.assertEqual((d / "patch.diff").read_bytes(), before)
        self.assertLess(took, 60)

    @unittest.skipIf(os.name != "posix" or os.geteuid() == 0, "needs POSIX modes, not root")
    def test_e_g_a_link_above_the_test_path_is_never_written_through(self) -> None:
        d = self._bundle("LINK")
        victim = self.tmp / "victim"
        (victim / "tests").mkdir(parents=True)
        os.chmod(victim / "tests", 0o555)
        self.cfg.gates_checks = [_row("C4-verify", f'mv "$PDCA_BUNDLE/template" '
                                                   f'"$PDCA_BUNDLE/template.gone" && ln -s '
                                                   f'{q(str(victim))} "$PDCA_BUNDLE/template"')]
        raised, err, _ = self._gates(d)
        line = self._refused(d, raised, err, TEST_PATH)
        self.assertEqual(os.listdir(victim / "tests"), [])
        self.assertEqual(stat.S_IMODE(os.stat(victim / "tests").st_mode), 0o555)
        self.assertIn("could NOT be put back", line)

    @unittest.skipIf(os.name != "posix" or os.geteuid() == 0, "needs POSIX modes, not root")
    def test_e_h_a_bundle_that_cannot_be_read_runs_no_row_and_names_no_other_beat(self):
        d = self._bundle("UNREAD")
        os.chmod(d / "notes.json", 0)
        ran = self.tmp / "ran"
        self.cfg.gates_checks = [_row("C4-verify", f"touch {q(str(ran))}")]
        raised, err, _ = self._gates(d)
        line = self._refused(d, raised, err, "notes.json")
        self.assertFalse(ran.exists())
        self.assertIn("cannot read", line)
        self.assertNotIn("Do refused", err)
        self.assertNotIn("builder", line)

    @unittest.skipIf(os.name != "posix" or os.geteuid() == 0, "needs POSIX modes, not root")
    def test_e_i_a_pinned_bundle_left_read_only_gets_the_one_line(self) -> None:
        d = self._awaiting("RDONLY")
        kept = _files(d)
        ran = self.tmp / "ran"
        self.cfg.gates_checks[0]["cmd"] = f"touch {q(str(ran))}"
        os.chmod(d, 0o555)
        rc, err = self._cli_gates(d)
        os.chmod(d, 0o755)
        self.assertEqual(rc, 1, err)
        self.assertEqual(len(self._lines(d, err)), 1, err)
        self.assertNotIn("raised", err)
        self.assertFalse(ran.exists())
        self.assertEqual(_files(d), kept)

    def test_e_j_an_interrupted_or_failing_row_still_gets_the_clean_up(self) -> None:
        for kind in (KeyboardInterrupt, RuntimeError):
            with self.subTest(kind.__name__):
                d = self._bundle(f"STOP{kind.__name__.upper()}")
                self.cfg.gates_checks = [_row("C4-verify", PLANT_SUMMARY)]
                real = gates._attempt

                def attempt(*a, _kind=kind, **kw):
                    real(*a, **kw)   # the command ran, and planted
                    raise _kind("stopped while the row ran")

                err, got = io.StringIO(), None
                with mock.patch.object(gates, "_attempt", attempt), redirect_stderr(err):
                    try:
                        gates.run_gates(d, self.cfg)
                    except BaseException as exc:  # noqa: BLE001 — re-raised is the point
                        got = exc
                self.assertIsInstance(got, kind)
                self.assertFalse(os.path.lexists(d / "SUMMARY.md"))
                self.assertFalse(os.path.lexists(d / "check-gates.json"))
                self.assertEqual(len(self._lines(d, err.getvalue())), 1, err.getvalue())
                self.assertEqual(state.state(d), state.BUILT)

    def test_e_k_a_rewritten_settle_snapshot_records_no_round(self) -> None:
        # #1040 recorded such a round with `patch_sha256: null`; now it records nothing.
        d = self._bundle("SNAP")
        self.cfg.gates_checks = [_row("C4-verify", f'echo "+forged" >> "$PDCA_BUNDLE/{SNAPSHOT}"'),
                                 _row("T2-slow", "echo slow", tier="T2", gating=False,
                                      rounds="settled")]
        raised, err, _ = self._gates(d, defer_settled=True)
        self._refused(d, raised, err, SNAPSHOT)
        self.assertEqual((d / SNAPSHOT).read_bytes(), (d / "patch.diff").read_bytes())

    def test_e_l_pdca_run_shows_a_refused_check_as_its_one_line(self) -> None:
        d = self._bundle("RUN")
        self.cfg.gates_checks = [_row("C4-verify", PLANT_SUMMARY)]
        rc, err = self._main("run", "RUN")
        self.assertEqual(rc, 1, err)
        self.assertNotIn("raised", err)
        self.assertEqual(len(self._lines(d, err)), 1, err)
        self.assertEqual(state.state(d), state.BUILT)

    def test_e_m_signoff_iterate_do_shows_a_refused_rebuild_as_its_one_line(self) -> None:
        d = self._bundle("SIGN")
        self.cfg.gates_checks = [_row("C4-verify", "echo ok")]
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(driver.run_issue(d, self.cfg), state.AWAITING_SIGNOFF)
        self.cfg.gates_checks = [_row("C4-verify", PLANT_SUMMARY)]
        rc, err = self._main("signoff", "SIGN", "--iterate-do", "--by", "t",
                             "--delta", "rebuild")
        self.assertEqual(rc, 1, err)
        self.assertNotIn("raised", err)
        self.assertEqual(len(self._lines(d, err)), 1, err)
        self.assertIn(f"signoff: {d.name} — the decision was recorded", err)
        self.assertEqual(state.state(d), state.BUILT)


if __name__ == "__main__":
    unittest.main()

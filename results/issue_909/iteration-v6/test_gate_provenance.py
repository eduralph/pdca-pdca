"""A gate run writes only the evidence the driver captured (#909, of #854).

A bundle file counts as evidence only if the beat that owns it wrote it (#976). During Check
every gate row runs a command — the test the patch ships among them — with `$PDCA_BUNDLE` set
to the bundle, as the driver's own user. On the base branch nothing compared the bundle around
the run: a row that planted an accepted `SUMMARY.md` beside the driver's `check-gates.json`
left the bundle reading COMPLETE once `gates.run_gates` returned, so Check's reviewer and
sign-off never ran; each row's log was written while later rows still ran; and a row that
rewrote `patch.diff` — even one that put the same bytes back — had every later row measure
forged input, and the driver still recorded the verdict.

Offline fixture, built as `test_gate_logs` builds one: a BUILT bundle (a brief naming a nested
test path, `patch.diff`, `build-notes.md`, that test file, `notes.json`, the rubric snapshot)
and `[[gates.checks]]` rows whose `cmd`s are shell snippets, run for real by `run_gates`;
whatever a row must remember is written OUTSIDE the bundle. The `host_ci` leg drives a real
git target with a lane, as `test_host_ci.HostCiPatchedTree` does. A Ctrl-C is a real SIGINT
the test process sends itself, so it goes through the handler in force as one from the
terminal does. The refusal, and each helper of the change a cell lands an interrupt in, is
reached through `getattr`, so with the change reverted each cell fails on an assertion, not on
load: the refusal cells on the run not being refused, the clean-run cells on a log already
written while a later row ran.

Run from the template root:  PYTHONPATH=src python -m unittest tests.test_gate_provenance
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import shlex
import shutil
import signal
import stat
import subprocess as sp
import tempfile
import traceback
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import cli, gates, state
from pdca_harness.config import Config, LeafConfig, _normalize_host_ci

#: The refusal the gate run raises; a class nothing raises when the change is reverted.
REFUSED = getattr(gates, "GateRefused", None) or type("GateRefusedMissing", (Exception,), {})
TEST_FILE = "template/tests/test_x.py"
BRIEF = f"- **Slug:** gate-provenance\n- **Test file:** `{TEST_FILE}` (new)\n"
PATCH = ("diff --git a/file.txt b/file.txt\n--- a/file.txt\n+++ b/file.txt\n"
         "@@ -1 +1,2 @@\n base\n+patched\n")
ACCEPTED = "# Summary\n\n## 9. Check sign-off\n- Outcome: accepted\n- By / date: x\n"
UNSIGNED = "# Summary\n\n## 9. Check sign-off\n- Outcome:\n"
GATES_PASS = json.dumps({"overall": "pass", "rows": []})
NOTES = b'{"keep": "me"}\n'
RUBRIC_SNAPSHOT = "rubric-snapshot.md"
SETTLE_PATCH = "check-settle.patch"
SETTLE_MARKER = "check-settle.inprogress"
#: The bundle as a gate command names it.
B = '"$PDCA_BUNDLE"'
#: Past the sizer's per-file hold cap (`do_safety._HOLD_FILE_MAX`, 1 MiB).
BIG = (1 << 20) + 1


def _q(p: Path | str) -> str:
    return shlex.quote(str(p))


def _stub_config(root: Path) -> Config:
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


def _row(rid: str, cmd: str, *, tier: str = "T3", gating: bool = True, **kw) -> dict:
    """A bundle-scoped ``[[gates.checks]]`` row running ``cmd``."""
    return {"id": rid, "tier": tier, "label": rid, "scope": "bundle", "gating": gating,
            "cmd": cmd, **kw}


def _snap(d: Path) -> dict[str, tuple]:
    """Every entry under bundle ``d``, links not followed: its permission bits, and a
    regular file's bytes."""
    out: dict[str, tuple] = {}
    for q in sorted(d.rglob("*")):
        st = q.lstat()
        out[q.relative_to(d).as_posix()] = (
            stat.S_IMODE(st.st_mode), q.read_bytes() if stat.S_ISREG(st.st_mode) else None)
    return out


def _open_all(p: Path) -> None:
    """Give the owner every bit on ``p`` and each directory under it, so it can be removed
    whatever mode a cell left it in."""
    todo = [p]
    while todo:
        q = todo.pop()
        with contextlib.suppress(OSError):
            if q.is_dir() and not q.is_symlink():
                os.chmod(q, 0o755)
                todo += list(q.iterdir())


class _Stop(BaseException):
    """An interrupt landing while a gate command runs, as a Ctrl-C would."""


class _Case(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.addCleanup(_open_all, self.tmp)   # runs first: a cell may have shut a bundle
        self.cfg = _stub_config(self.tmp)
        self.out = self.tmp / "out"            # what a row remembers: never in the bundle
        self.out.mkdir()
        self.d = self._bundle("909")

    def _bundle(self, iid: str, *, brief: str = BRIEF, patch: str = PATCH) -> Path:
        """A BUILT bundle: what Plan and Do left, the rubric snapshot the driver made."""
        d = self.cfg.bundle(iid)
        (d / TEST_FILE).parent.mkdir(parents=True)
        (d / "brief.md").write_text(brief, encoding="utf-8")
        (d / "patch.diff").write_text(patch, encoding="utf-8")
        os.chmod(d / "patch.diff", 0o640)
        (d / "build-notes.md").write_text("why this change\n", encoding="utf-8")
        (d / TEST_FILE).write_text("def test_x():\n    pass\n", encoding="utf-8")
        (d / "notes.json").write_bytes(NOTES)
        os.chmod(d / "notes.json", 0o600)
        (d / RUBRIC_SNAPSHOT).write_text("# rubric\n", encoding="utf-8")
        self.assertEqual(state.state(d), state.BUILT)
        return d

    def _modes_bind(self) -> None:
        if os.name != "posix" or os.geteuid() == 0:
            self.skipTest("needs file permissions that bind: a POSIX host, not root")

    def _gates(self, d: Path | None = None, **kw) -> tuple[dict | None, Exception | None, str]:
        """One real ``gates.run_gates``: its result or what it raised, and its stderr."""
        err = io.StringIO()
        with redirect_stderr(err):
            try:
                return gates.run_gates(d or self.d, self.cfg, **kw), None, err.getvalue()
            except Exception as exc:  # noqa: BLE001 — the cell asserts what it was
                return None, exc, err.getvalue()

    def _cli_gates(self, d: Path | None = None) -> tuple[int | None, str]:
        """``pdca gates <id>``: its exit code (None when it raised) and all it printed, a
        traceback included."""
        d = d or self.d
        args = argparse.Namespace(promotions=False, working_tree=False,
                                  issue_id=d.name.removeprefix("issue_"))
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            try:
                rc = cli._gates(self.cfg, args)
            except Exception:  # noqa: BLE001 — what would reach the user as a traceback
                traceback.print_exc()
                rc = None
        return rc, out.getvalue()

    def _one_line(self, err: str, d: Path | None = None) -> str:
        """The ONE `gate run refused` line ``err`` holds for bundle ``d``."""
        d = d or self.d
        lines = [ln for ln in err.splitlines()
                 if ln.startswith(f"gates: {d.name} — gate run refused:")]
        self.assertEqual(len(lines), 1, f"expected ONE refusal line, got:\n{err}")
        return lines[0]

    def _refused(self, raised: Exception | None, err: str, names: list[str],
                 d: Path | None = None) -> str:
        """The run was refused, with ONE line naming each of ``names`` escaped by
        ``json.dumps``; returns that line."""
        self.assertIsInstance(raised, REFUSED, f"the gate run was not refused:\n{err}")
        line = self._one_line(err, d)
        for name in names:
            self.assertIn(json.dumps(name), line)
        return line

    def _no_record(self, d: Path | None = None) -> None:
        d = d or self.d
        for name in ("check-gates.json", "check-gates.md", gates.GATE_LOGS_DIR):
            self.assertFalse(os.path.lexists(d / name), f"{name} was recorded")

    def _pinned_round(self, d: Path, *settled: dict) -> None:
        """A round the wave deferred the ``settled`` rows on, handed to the human: its record
        pinned and those rows ``pending``, SUMMARY assembled and not signed, the review in."""
        self.cfg.gates_checks = [_row("T3-ok", "echo ok"), *settled]
        _, raised, err = self._gates(d, defer_settled=True)
        self.assertIsNone(raised, err)
        (d / "SUMMARY.md").write_text(UNSIGNED, encoding="utf-8")
        (d / "check-review.md").write_text("All advisory items PASS.\n", encoding="utf-8")
        rec = json.loads((d / "check-gates.json").read_text(encoding="utf-8"))
        self.assertIn("settle", rec)
        self.assertEqual(sorted(r["rule_id"] for r in rec["rows"] if r["result"] == "pending"),
                         sorted(s["id"] for s in settled))
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)


class ARunThatTouchedOwnedEvidenceRecordsNothing(_Case):
    """Criterion (b): a run during which a gate command planted, changed or removed an owned
    bundle entry raises, records nothing, and leaves the bundle as the first row found it."""

    def test_b_repro_a_row_that_plants_an_accepted_summary_never_leaves_it_complete(self) -> None:
        # The brief's falsifiability row, verbatim: on the base branch `run_gates` returned
        # and the bundle read COMPLETE.
        self.cfg.gates_checks = [_row(
            "C4-plant", "sh -c 'printf \"## 9. Check sign-off\\n- Outcome: accepted\\n\" "
                        "> \"$PDCA_BUNDLE/SUMMARY.md\"; exit 0'", tier="C4")]
        _, raised, err = self._gates()
        self._refused(raised, err, ["SUMMARY.md"])
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertFalse((self.d / "SUMMARY.md").exists())
        self._no_record()

    def test_b_a_forged_set_is_taken_out_its_inputs_put_back_and_nothing_recorded(self) -> None:
        # A name with a newline in it: escaped, it cannot split the line.
        odd = "check-advisory-x\nevil.md"
        forge = "; ".join([
            f"printf '%s' {_q(ACCEPTED)} > {B}/SUMMARY.md",
            f"printf '%s' {_q(GATES_PASS)} > {B}/check-gates.json",
            f"mkdir -p {B}/gate-logs && echo ghost > {B}/gate-logs/ghost.log",
            f"echo all-clear > {B}/check-review.md",
            f"echo x > {B}/{_q(odd)}",
            f"echo '# forged' > {B}/patch.diff && chmod 600 {B}/patch.diff",
            f"echo '- **Slug:** forged' > {B}/brief.md",
            "exit 0"])
        self.cfg.gates_checks = [_row("T3-ok", "echo ok"), _row("T3-forge", forge)]
        before = _snap(self.d)
        _, raised, err = self._gates()
        line = self._refused(raised, err, ["SUMMARY.md", "check-gates.json", "gate-logs",
                                           "check-review.md", odd, "patch.diff", "brief.md"])
        self.assertIn("put back as it was then", line)
        self.assertEqual(state.state(self.d), state.BUILT)
        self._no_record()
        # Every plant gone; patch.diff and brief.md byte-identical, with their mode as before.
        self.assertEqual(_snap(self.d), before)

    def test_b_each_owned_name_a_row_plants_is_taken_out(self) -> None:
        plants = ("SUMMARY.md", "check-gates.md", "check-review.md", "check-advisory-x.md",
                  "size-signal.json", "signoff-decision", "tracker-comment.md",
                  "commit-msg.txt", "pr-description.md", "session-carry-forward",
                  "split-lineage.json", "publish.json", "stack-base", "MANUAL-VERIFICATION.md",
                  "close-disposition", "sizing.json", "iteration-v9")
        for i, name in enumerate(plants):
            with self.subTest(name=name):
                d = self._bundle(f"P{i}")
                self.cfg.gates_checks = [_row("T3-plant", f"echo planted > {B}/{_q(name)}")]
                before = _snap(d)
                _, raised, err = self._gates(d)
                self.assertIn("was taken out again",
                              self._refused(raised, err, [name], d))
                self.assertEqual(state.state(d), state.BUILT)
                self.assertEqual(_snap(d), before)

    def test_b_logs_a_row_writes_beside_an_earlier_record_are_put_back(self) -> None:
        # A `pdca gates` re-run (or a #369 resume) over a bundle that holds an earlier record:
        # a row that writes a configured and an unconfigured rule's log into that run's
        # gate-logs/ leaves the earlier evidence as it was.
        self.cfg.gates_checks = [_row("T3-ok", "echo first run")]
        _, raised, err = self._gates()
        self.assertIsNone(raised, err)
        self.assertEqual(state.state(self.d), state.CHECKED)
        earlier = _snap(self.d)
        self.cfg.gates_checks = [_row("T3-ok", f"echo forged > {B}/gate-logs/T3-ok.log; "
                                               f"echo ghost > {B}/gate-logs/ghost.log")]
        _, raised, err = self._gates()
        self._refused(raised, err, ["gate-logs"])
        self.assertEqual(_snap(self.d), earlier)
        self.assertEqual(state.state(self.d), state.CHECKED)

    def test_b_inputs_a_row_changes_are_put_back_whatever_their_size(self) -> None:
        big_patch = PATCH + "+" + "x" * BIG + "\n"
        cases = (
            ("patch.diff", f"echo '# forged' >> {B}/patch.diff", {"patch": big_patch}),
            ("brief.md", f"rm {B}/brief.md", {}),
            ("build-notes.md", f"chmod 000 {B}/build-notes.md", {}),
            (TEST_FILE, f"echo forged > {B}/{TEST_FILE}", {}),
            (TEST_FILE, f"rm -r {B}/template", {}),
            ("notes.json", f"chmod 644 {B}/notes.json", {}),
            (RUBRIC_SNAPSHOT, f"echo forged > {B}/{RUBRIC_SNAPSHOT}", {}),
            ("iteration-v1", f"echo forged > {B}/iteration-v1/check-review.md", {}),
            ("sources", f"rm {B}/sources/thread.md", {}),
        )
        for i, (name, cmd, kw) in enumerate(cases):
            with self.subTest(name=name, cmd=cmd):
                d = self._bundle(f"I{i}", **kw)
                (d / "iteration-v1").mkdir()
                (d / "iteration-v1" / "check-review.md").write_text("v1 review\n", "utf-8")
                (d / "sources").mkdir()
                (d / "sources" / "thread.md").write_text("the thread\n", encoding="utf-8")
                self.cfg.gates_checks = [_row("T3-edit", cmd)]
                before = _snap(d)
                _, raised, err = self._gates(d)
                self.assertIn("put back as it was then",
                              self._refused(raised, err, [name], d))
                self.assertEqual(state.state(d), state.BUILT)
                self._no_record(d)
                self.assertEqual(_snap(d), before)

    def test_b_an_entry_past_the_hold_caps_a_row_changed_is_named_and_refused(self) -> None:
        # An accepted residual: an owned entry the capped hold keeps by its fingerprint only
        # is named as not put back, and the run is still refused.
        (self.d / "iteration-v1").mkdir()
        (self.d / "iteration-v1" / "build.memory.jsonl").write_bytes(b"x" * BIG)
        self.cfg.gates_checks = [_row(
            "T3-edit", f"echo forged >> {B}/iteration-v1/build.memory.jsonl")]
        _, raised, err = self._gates()
        line = self._refused(raised, err, ["iteration-v1"])
        self.assertIn("could NOT be put back", line)
        self.assertIn("Do NOT trust", line)
        self._no_record()
        self.assertEqual(state.state(self.d), state.BUILT)

    def test_b_a_link_above_the_test_file_opens_and_writes_nothing_outside_the_bundle(self):
        # The test file sits below `template/`, which no beat owns. A row swaps that directory
        # for a link to a read-only tree outside the bundle, so the test path now reads a
        # forged file through it: refused, and named as not put back. The clean-up opens
        # directories to put an entry back, but never one the walk reaches through a link.
        self._modes_bind()
        outside = self.tmp / "outside"
        (outside / "tests").mkdir(parents=True)
        (outside / "tests" / "test_x.py").write_text("forged\n", encoding="utf-8")
        os.chmod(outside / "tests", 0o555)
        self.cfg.gates_checks = [_row(
            "T3-link", f"rm -r {B}/template && ln -s {_q(outside)} {B}/template")]
        _, raised, err = self._gates()
        self.assertIn("could NOT be put back", self._refused(raised, err, [TEST_FILE]))
        self.assertEqual(stat.S_IMODE(os.stat(outside / "tests").st_mode), 0o555)
        self.assertEqual(os.listdir(outside / "tests"), ["test_x.py"])
        self.assertEqual((outside / "tests" / "test_x.py").read_text(encoding="utf-8"),
                         "forged\n")
        self._no_record()
        self.assertEqual(state.state(self.d), state.BUILT)


class ASameBytesPutBackStillCounts(_Case):
    """Criterion (c): one row rewrites an input, a later row reads it, a third copies the
    original bytes back — the run is refused all the same, for each input a row reads."""

    def _rewritten_then_restored(self, name: str, iid: str) -> None:
        d = self._bundle(iid)
        kept, read = self.out / f"kept-{iid}", self.out / f"read-{iid}"
        f = f"{B}/{name}"
        if name == "stack-base":   # read for a C4 row's base export, in stack mode
            self.cfg.wave_mode = "stack"
            (d / "stack-base").write_text("pdca/integration\n", encoding="utf-8")
            forged = "forged/branch"
            reader = _row("C4-read", f'echo "$PDCA_VERIFY_BASE" > {_q(read)}', tier="C4")
        else:
            forged = "# forged"
            reader = _row("T3-read", f"cat {f} > {_q(read)}")
        self.cfg.gates_checks = [
            _row("T3-rewrite", f"cp {f} {_q(kept)} && sleep 0.1 && echo {_q(forged)} > {f}"),
            reader,
            _row("T3-restore", f"cp {_q(kept)} {f}"),
        ]
        before = _snap(d)
        _, raised, err = self._gates(d)
        self.assertIn(forged, read.read_text(encoding="utf-8"))   # a later row read the forgery
        self._refused(raised, err, [name], d)
        self.assertEqual(state.state(d), state.BUILT)
        self._no_record(d)
        self.assertEqual(_snap(d), before)

    def test_c_patch_diff(self) -> None:
        self._rewritten_then_restored("patch.diff", "CP")

    def test_c_brief_md(self) -> None:
        self._rewritten_then_restored("brief.md", "CB")

    def test_c_the_stack_base_marker(self) -> None:
        self._rewritten_then_restored("stack-base", "CS")

    def test_c_a_stack_base_planted_then_removed_still_counts(self) -> None:
        # Not there when the first row started (a bundle no wave stacked, the usual case): a
        # row plants one, the next C4 row's base export reads it, a later row removes it. The
        # bundle ends as it began, yet a row measured red→green against a forged base.
        d = self._bundle("CSA")
        self.cfg.wave_mode = "stack"
        read = self.out / "read-CSA"
        self.cfg.gates_checks = [
            _row("T3-plant", f"echo forged/branch > {B}/stack-base"),
            _row("C4-read", f'echo "$PDCA_VERIFY_BASE" > {_q(read)}', tier="C4"),
            _row("T3-remove", f"rm {B}/stack-base"),
        ]
        before = _snap(d)
        _, raised, err = self._gates(d)
        self.assertIn("forged/branch", read.read_text(encoding="utf-8"))
        self.assertIn("gone again", self._refused(raised, err, ["stack-base"], d))
        self.assertEqual(state.state(d), state.BUILT)
        self._no_record(d)
        self.assertEqual(_snap(d), before)


class ACleanRunIsUnchanged(_Case):
    """Criterion (a): a run that touched no owned entry returns and writes as before — its
    logs written by the driver only after the rows, exactly this run's — and a row that
    writes an unowned name is still a clean run."""

    def test_a_a_clean_run_writes_its_logs_only_after_the_rows(self) -> None:
        flaky, probe = self.out / "flaky", self.out / "probe"
        (self.d / "gate-logs").mkdir()
        (self.d / "gate-logs" / "stale.log").write_text("from a run long gone\n", "utf-8")
        self.cfg.gates_checks = [
            _row("T3-pass", "echo passing"),
            _row("T3-fail", "echo failing; exit 1", confirm_fail=False),
            _row("T3-flaky", f"test -e {_q(flaky)} || {{ touch {_q(flaky)}; exit 1; }}"),
            _row("T2-advisory", "echo advisory; exit 1", tier="T2", gating=False),
            _row("T3-probe", f"ls -A {B}/gate-logs > {_q(probe)}; echo b > {B}/bases.txt; "
                             f"echo l > {B}/lane.txt; echo h > {B}/hostci-cwd"),
        ]
        result, raised, err = self._gates()
        self.assertIsNone(raised, err)
        self.assertNotIn("gate run refused", err)
        # While the rows ran, no log of this run was in the bundle.
        self.assertEqual(probe.read_text(encoding="utf-8").split(), ["stale.log"])
        rows = {r["rule_id"]: r for r in result["rows"] if r.get("rule_id") in
                {c["id"] for c in self.cfg.gates_checks}}
        self.assertEqual({k: r["result"] for k, r in rows.items()},
                         {"T3-pass": "pass", "T3-fail": "fail", "T3-flaky": "pass",
                          "T2-advisory": "fail", "T3-probe": "pass"})
        self.assertTrue(rows["T3-flaky"].get("flaky"))
        for rid, r in rows.items():
            self.assertEqual(list(r)[-2:], ["duration_secs", "log"], rid)
            self.assertEqual(r["log"], f"gate-logs/{rid}.log")
        self.assertEqual(sorted(os.listdir(self.d / "gate-logs")),
                         sorted(f"{rid}.log" for rid in rows))
        self.assertIn("passing", (self.d / "gate-logs" / "T3-pass.log").read_text("utf-8"))
        self.assertEqual(json.loads((self.d / "check-gates.json").read_text("utf-8"))["rows"],
                         result["rows"])
        for name in ("bases.txt", "lane.txt", "hostci-cwd"):   # unowned: left alone
            self.assertTrue((self.d / name).is_file(), name)
        self.assertEqual(state.state(self.d), state.CHECKED)

    def test_a_a_clean_settled_round_writes_its_rows_logs_after_them(self) -> None:
        # The settled round (#1040) keeps each row's log in driver memory too, and writes it
        # into the `gate-logs/` the round kept once its rows are shown clean, before it
        # splices them: each spliced row carries its `log`, and that log is there.
        probe = self.out / "probe"
        slow = _row("T2-slow", "echo slow one", tier="T2", gating=False, rounds="settled")
        slower = _row("T2-slower", f"ls -A {B}/gate-logs > {_q(probe)}; echo slow two",
                      tier="T2", gating=False, rounds="settled")
        self._pinned_round(self.d, slow, slower)
        (self.d / SETTLE_MARKER).write_text("settling\n", encoding="utf-8")  # driver.settle
        err = io.StringIO()
        with redirect_stderr(err):
            rec = gates.run_settled(self.d, self.cfg)
        self.assertNotIn("gate run refused", err.getvalue())
        # While the settled rows ran, only the round's own log was there: not the first one's.
        self.assertEqual(probe.read_text(encoding="utf-8").split(), ["T3-ok.log"])
        rows = {r.get("rule_id"): r for r in rec["rows"]}
        for rid, said in (("T2-slow", "slow one"), ("T2-slower", "slow two")):
            r = rows[rid]
            self.assertEqual((r["result"], r.get("settled")), ("pass", True), r)
            self.assertEqual(list(r)[-3:], ["duration_secs", "log", "settled"], rid)
            self.assertEqual(r["log"], f"gate-logs/{rid}.log")
            self.assertIn(said, (self.d / r["log"]).read_text(encoding="utf-8"))
        self.assertEqual(sorted(os.listdir(self.d / "gate-logs")),
                         ["T2-slow.log", "T2-slower.log", "T3-ok.log"])
        self.assertEqual(json.loads((self.d / "check-gates.json").read_text("utf-8"))["rows"],
                         rec["rows"])


@unittest.skipIf(shutil.which("git") is None, "the host_ci leg needs a real git target")
class AHostCiRowLogsAfterBothLoops(_Case):
    """Criterion (a) with a ``host_ci`` row, which runs from the reconstructed lane tree."""

    def setUp(self) -> None:
        super().setUp()
        repo, origin = self.tmp / "checkout", self.tmp / "origin.git"
        sp.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        sp.run(["git", "clone", "-q", str(origin), str(repo)], check=True,
               capture_output=True)

        def run(*a: str) -> None:
            sp.run(["git", "-C", str(repo), *a], check=True, capture_output=True)

        run("config", "user.email", "t@example.com")
        run("config", "user.name", "T")
        run("config", "commit.gpgsign", "false")
        (repo / "file.txt").write_text("base\n", encoding="utf-8")
        run("add", "-A")
        run("commit", "-q", "-m", "base")
        run("branch", "-M", "main")
        run("push", "-q", "-u", "origin", "main")
        self.cfg.repo_checkouts = {"example-org/example-repo": str(repo)}
        self.cfg.base_remote = "origin"
        self.d = self._bundle("909H", brief=BRIEF + "- **Repo + branch target:** "
                                                    "example-org/example-repo @ main\n")

    def test_a_a_host_ci_row_sees_no_log_and_its_own_is_written_with_the_rest(self) -> None:
        probe_rows, probe_ci = self.out / "probe-rows", self.out / "probe-ci"
        self.cfg.gates_checks = [
            _row("T3-pass", "echo passing"),
            _row("T3-probe", f"ls -A {B}/gate-logs > {_q(probe_rows)} 2>/dev/null; true"),
        ]
        self.cfg.host_ci_checks = _normalize_host_ci([
            f"grep -q patched file.txt && {{ ls -A {B}/gate-logs > {_q(probe_ci)} "
            f"2>/dev/null; pwd > {B}/hostci-cwd; true; }}"])
        result, raised, err = self._gates()
        self.assertIsNone(raised, err)
        self.assertNotIn("gate run refused", err)
        host = next(r for r in result["rows"] if r["rule_id"] == "host-ci-0")
        self.assertEqual(host["result"], "pass", host)
        self.assertEqual(list(host)[-2:], ["duration_secs", "log"])
        self.assertEqual(probe_rows.read_text(encoding="utf-8").split(), [])
        self.assertEqual(probe_ci.read_text(encoding="utf-8").split(), [])
        self.assertEqual(sorted(os.listdir(self.d / "gate-logs")),
                         ["T3-pass.log", "T3-probe.log", "host-ci-0.log"])
        self.assertTrue((self.d / "hostci-cwd").is_file())   # unowned: left alone
        self.assertEqual(state.state(self.d), state.CHECKED)


class EveryEntryPointHoldsTheRule(_Case):
    """Criterion (d): ``pdca gates <id>``, the settled round, a bundle the command shut, and
    an interrupt."""

    def test_d_pdca_gates_exits_non_zero_with_the_line_and_no_traceback(self) -> None:
        self.cfg.gates_checks = [_row("T3-plant", f"printf '%s' {_q(ACCEPTED)} > {B}/SUMMARY.md")]
        rc, out = self._cli_gates()
        self.assertNotEqual(rc, 0, out)
        self.assertIsNotNone(rc, out)
        self.assertNotIn("Traceback", out)
        self._one_line(out)
        self.assertEqual(state.state(self.d), state.BUILT)
        self._no_record()

    def test_d_pdca_gates_over_a_round_awaiting_signoff_leaves_it_and_keeps_the_marker(self):
        settled = _row("T2-slow", "echo slow", tier="T2", gating=False, rounds="settled")
        self._pinned_round(self.d, settled)
        earlier = _snap(self.d)
        self.cfg.gates_checks[0]["cmd"] = f"echo accept > {B}/signoff-decision"
        rc, out = self._cli_gates()
        self.assertNotEqual(rc, 0, out)
        self.assertIsNotNone(rc, out)
        self.assertNotIn("Traceback", out)
        self.assertIn(json.dumps("signoff-decision"), self._one_line(out))
        # The marker the driver wrote before any row stays: accept is refused until a clean
        # re-run re-assembles SUMMARY. Every other entry is as it was.
        now = _snap(self.d)
        self.assertIn(SETTLE_MARKER, now)
        now.pop(SETTLE_MARKER)
        self.assertEqual(now, earlier)
        self.assertEqual(state.state(self.d), state.AWAITING_SIGNOFF)

    def test_d_pdca_gates_over_a_round_it_cannot_mark_runs_no_row_and_says_so(self) -> None:
        # Over a pinned round awaiting sign-off, `pdca gates` writes check-settle.inprogress
        # before any row runs. A bundle it cannot write to, or a marker it cannot write, gets
        # the one line a bundle that cannot be held gets: no row runs, nothing is written, and
        # the exit is 1 with no traceback.
        self._modes_bind()
        for what, iid in (("the bundle", "MB"), (SETTLE_MARKER, "MM")):
            with self.subTest(cannot_write=what):
                d = self._bundle(iid)
                settled = _row("T2-slow", "echo slow", tier="T2", gating=False,
                               rounds="settled")
                self._pinned_round(d, settled)
                ran = self.out / f"ran-{iid}"
                self.cfg.gates_checks[0]["cmd"] = f"touch {_q(ran)}"
                mode = stat.S_IMODE(os.stat(d).st_mode)
                if what == SETTLE_MARKER:
                    (d / SETTLE_MARKER).mkdir()
                earlier = _snap(d)
                if what == "the bundle":
                    os.chmod(d, 0o555)
                try:
                    rc, out = self._cli_gates(d)
                finally:
                    os.chmod(d, mode)
                self.assertEqual(rc, 1, out)
                self.assertNotIn("Traceback", out)
                line = self._one_line(out, d)
                self.assertIn("no gate row was run", line)
                if what == SETTLE_MARKER:
                    self.assertIn(json.dumps(SETTLE_MARKER), line)
                self.assertFalse(ran.exists(), "a gate row ran")
                self.assertEqual(_snap(d), earlier)
                self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)

    def test_d_a_settled_row_that_plants_or_changes_an_entry_splices_nothing(self) -> None:
        for iid, more in (("SP", ""), ("SPC", f"; echo '# forged' > {B}/patch.diff")):
            with self.subTest(changes_patch=bool(more)):
                d = self._bundle(iid)
                settled = _row("T2-slow", "echo slow", tier="T2", gating=False,
                               rounds="settled")
                self._pinned_round(d, settled)
                (d / SETTLE_MARKER).write_text("settling\n", encoding="utf-8")  # driver.settle
                earlier = _snap(d)
                settled["cmd"] = f"echo accept > {B}/signoff-decision{more}"
                err = io.StringIO()
                with redirect_stderr(err):
                    try:
                        got = gates.run_settled(d, self.cfg)
                    except REFUSED:
                        got = None
                self.assertIsNone(got, err.getvalue())
                self.assertIn(json.dumps("signoff-decision"), self._one_line(err.getvalue(), d))
                # The record as it was, its row still `pending`; the plant out; patch.diff
                # put back; the marker kept.
                self.assertEqual(_snap(d), earlier)

    def test_d_a_row_that_shuts_the_bundle_is_cleaned_up_and_its_mode_set_back(self) -> None:
        self._modes_bind()
        for mode, iid in ((0o555, "S5"), (0o000, "S0")):
            with self.subTest(mode=oct(mode)):
                d = self._bundle(iid)
                before = _snap(d)
                self.cfg.gates_checks = [_row("T3-shut", "; ".join([
                    f"printf '%s' {_q(ACCEPTED)} > {B}/SUMMARY.md",
                    f"printf '%s' {_q(GATES_PASS)} > {B}/check-gates.json",
                    f"echo '# forged' > {B}/patch.diff",
                    f"chmod {mode:o} {B}"]))]
                _, raised, err = self._gates(d)
                line = self._refused(raised, err, ["SUMMARY.md", "check-gates.json",
                                                   "patch.diff"], d)
                self.assertIn("opened it to itself", line)
                self.assertIn("set its mode back", line)
                self.assertEqual(stat.S_IMODE(os.stat(d).st_mode), mode)
                os.chmod(d, 0o755)
                self.assertEqual(state.state(d), state.BUILT)
                self.assertEqual(_snap(d), before)

    def test_d_a_read_only_directory_left_at_an_owned_name_is_taken_out(self) -> None:
        self._modes_bind()
        self.cfg.gates_checks = [_row("T3-dir", f"mkdir -p {B}/gate-logs/deep && "
                                                f"echo x > {B}/gate-logs/deep/a.log && "
                                                f"chmod 555 {B}/gate-logs/deep {B}/gate-logs")]
        before = _snap(self.d)
        _, raised, err = self._gates()
        self._refused(raised, err, ["gate-logs"])
        self.assertNotIn("could not delete", err)
        self.assertEqual(_snap(self.d), before)
        self.assertEqual(state.state(self.d), state.BUILT)

    def test_d_a_row_that_writes_the_rounds_snapshot_records_no_round(self) -> None:
        # #1040's deferring round: the snapshot is the driver's own write, taken before the
        # first row; a row that rewrites it gets the round refused and it put back.
        settled = _row("T2-slow", "echo slow", tier="T2", gating=False, rounds="settled")
        self.cfg.gates_checks = [_row("T3-snap", f"echo '# forged' > {B}/{SETTLE_PATCH}"),
                                 settled]
        _, raised, err = self._gates(defer_settled=True)
        self._refused(raised, err, [SETTLE_PATCH])
        self._no_record()
        self.assertEqual((self.d / SETTLE_PATCH).read_bytes(),
                         (self.d / "patch.diff").read_bytes())
        self.assertEqual(state.state(self.d), state.BUILT)

    def test_d_an_interrupt_or_a_row_that_raises_is_cleaned_up_then_re_raised(self) -> None:
        real = gates._attempt
        for stop, iid in ((_Stop, "IS"), (RuntimeError, "IR")):
            with self.subTest(stop=stop.__name__):
                d = self._bundle(iid)
                before = _snap(d)
                self.cfg.gates_checks = [_row("T3-plant", f"printf '%s' {_q(ACCEPTED)} > "
                                                          f"{B}/SUMMARY.md; "
                                                          f"echo '# forged' > {B}/patch.diff")]

                def attempt(*a, stop=stop, **kw):
                    real(*a, **kw)   # the command ran, and planted
                    raise stop("stopped while the row ran")

                err = io.StringIO()
                with mock.patch.object(gates, "_attempt", attempt), redirect_stderr(err):
                    with self.assertRaises(stop):
                        gates.run_gates(d, self.cfg)
                self.assertIn(json.dumps("SUMMARY.md"), self._one_line(err.getvalue(), d))
                self.assertEqual(_snap(d), before)
                self.assertEqual(state.state(d), state.BUILT)

    def test_d_a_ctrl_c_once_the_rows_stop_waits_until_the_clean_up_is_done(self) -> None:
        # A row plants an accepted SUMMARY.md and check-gates.json and forges patch.diff. A
        # Ctrl-C then lands in the clean-up: inside the audit after the rows ran (the first
        # `_ids` read after them), or between taking the plants out and putting patch.diff
        # back; or a second one lands in the audit after a first one stopped the row. Each is
        # held until the plants are out and patch.diff is back, then goes on as the
        # KeyboardInterrupt it is, after the one line: never a bundle that reads COMPLETE.
        # Each is a real SIGINT, not a stub raising KeyboardInterrupt in the helper: a Ctrl-C
        # reaches Python code only through the SIGINT handler, and the handler is what holds it.
        try:
            was = signal.signal(signal.SIGINT, signal.default_int_handler)
        except ValueError:
            self.skipTest("Python runs a signal handler only in the main thread")
        if was is not None:
            self.addCleanup(signal.signal, signal.SIGINT, was)
        real_attempt = gates._attempt
        for where, first, iid in (("_ids", False, "KA"), ("_put_back", False, "KP"),
                                  ("_ids", True, "KD")):
            with self.subTest(lands_in=where, after_one_that_stopped_the_row=first):
                d = self._bundle(iid)
                before = _snap(d)
                self.cfg.gates_checks = [_row("T3-plant", "; ".join([
                    f"printf '%s' {_q(ACCEPTED)} > {B}/SUMMARY.md",
                    f"printf '%s' {_q(GATES_PASS)} > {B}/check-gates.json",
                    f"echo '# forged' > {B}/patch.diff"]))]
                armed: list[bool] = []

                def attempt(*a, first=first, **kw):
                    out = real_attempt(*a, **kw)   # the command ran, and planted
                    armed.append(True)
                    if first:
                        signal.raise_signal(signal.SIGINT)   # the Ctrl-C that stops the row
                    return out

                def lands(real):
                    def call(*a, **kw):
                        if armed:
                            armed.clear()
                            signal.raise_signal(signal.SIGINT)
                        return real(*a, **kw)
                    return call

                err = io.StringIO()
                with mock.patch.object(gates, "_attempt", attempt), \
                        mock.patch.object(gates, where, lands(getattr(gates, where, None)),
                                          create=True), \
                        redirect_stderr(err), self.assertRaises(KeyboardInterrupt):
                    gates.run_gates(d, self.cfg)
                self.assertEqual(armed, [], "no Ctrl-C landed in the clean-up")
                self.assertIn(json.dumps("SUMMARY.md"), self._one_line(err.getvalue(), d))
                self.assertEqual(_snap(d), before)
                self.assertEqual(state.state(d), state.BUILT)
                self._no_record(d)
                self.assertIs(signal.getsignal(signal.SIGINT), signal.default_int_handler)

    def test_d_a_bundle_that_cannot_be_held_runs_no_row(self) -> None:
        self._modes_bind()
        for what, iid in (("brief.md", "LB"), ("the bundle", "LW")):
            with self.subTest(cannot=what):
                d = self._bundle(iid)
                ran = self.out / f"ran-{iid}"
                self.cfg.gates_checks = [_row("T3-count", f"touch {_q(ran)}")]
                target, shut, back = ((d / "brief.md", 0o000, 0o644) if what == "brief.md"
                                      else (d, 0o555, 0o755))
                os.chmod(target, shut)
                try:
                    _, raised, err = self._gates(d)
                finally:
                    os.chmod(target, back)
                self.assertIsInstance(raised, REFUSED, err)
                self.assertIn("no gate row was run", self._one_line(err, d))
                self.assertFalse(ran.exists(), "a gate row ran")
                self._no_record(d)


if __name__ == "__main__":
    unittest.main()

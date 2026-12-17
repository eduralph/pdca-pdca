"""Concurrent Check leaves (issue #1043; stdlib unittest — no deps).

Run from the project root:  PYTHONPATH=src python -m unittest discover -s tests

`[driver] check_leaf_concurrency` lets the Check beat's model leaves — the reviewer and every
selected `[[leaves.advisory]]` leaf — start together, so a round costs the slowest leaf instead
of the sum of them all. The default `1` keeps today's sequential order. Every leg drives the
real beat, `driver.advance` from BUILT, with only the leaves' sandboxed runners
(`leaves._run_review_sandboxed`, `leaves._run_advisory_sandboxed`) patched; the cancellation
leg runs one leaf through the real retry loop and the real `progress.run_with_heartbeat`.

The knob is set with `setattr` on a constructed Config, or read by `Config.load`: a test that
imported or passed anything this change adds would fail to LOAD without it, and a module that
does not load proves nothing.
"""

from __future__ import annotations

import contextlib
import contextvars
import io
import os
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from pdca_harness import doctor, driver, lane, leaves, progress, state
from pdca_harness.config import Config, LeafConfig

TOY_BRIEF = Path(__file__).resolve().parents[1] / "examples" / "toy" / "brief.md"

#: How long a leaf waits at the rendezvous for its siblings. Run one at a time, the first leaf
#: waits this long, finds itself alone, and the leg fails naming it.
RENDEZVOUS_SECS = 5.0

#: The cancellation leg's real sibling: a stream-less (`generic`) leaf that would sleep 30 s.
SLEEPER_ARGV = ["sh", "-c", "sleep 30"]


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


def _advisory(leaf_id: str | None, mode: str = "command", **extra) -> dict:
    spec = {"role": "x", "mode": mode, **extra}
    if leaf_id is not None:
        spec["id"] = leaf_id
    return spec


class _Leaves:
    """Stand-ins for the two sandboxed runners, recording what each leaf saw.

    ``body(leaf_id)`` runs where the real runner would spawn the model; afterwards the leaf
    files its artifact, as a real one does. Each call is recorded as it starts and ends, so a
    leg can read the order, the threads, the lane slots and the most leaves ever in flight."""

    def __init__(self, d: Path, body=None) -> None:
        self.d = d
        self.body = body or (lambda leaf_id: None)
        self.lock = threading.Lock()
        self.started: list[str] = []
        self.threads: dict[str, threading.Thread] = {}
        self.lanes: dict[str, int | None] = {}
        self.context: dict[str, object] = {}
        self.inflight = 0
        self.max_inflight = 0
        self.var: contextvars.ContextVar | None = None

    def _run(self, leaf_id: str, artifact: Path) -> None:
        with self.lock:
            self.started.append(leaf_id)
            self.threads[leaf_id] = threading.current_thread()
            self.lanes[leaf_id] = lane.current()
            if self.var is not None:
                self.context[leaf_id] = self.var.get("<unset>")
            self.inflight += 1
            self.max_inflight = max(self.max_inflight, self.inflight)
        try:
            self.body(leaf_id)
        finally:
            with self.lock:
                self.inflight -= 1
        artifact.write_text(f"# {leaf_id}\n", encoding="utf-8")

    def review(self, d: Path, cfg: Config) -> None:
        self._run("reviewer", d / "check-review.md")

    def advisory(self, d: Path, cfg: Config, leaf: LeafConfig, spec: dict, leaf_id: str) -> None:
        self._run(leaf_id, leaves.advisory_artifact(d, leaf_id))

    @contextlib.contextmanager
    def patched(self):
        with mock.patch.object(leaves, "_run_review_sandboxed", self.review), \
                mock.patch.object(leaves, "_run_advisory_sandboxed", self.advisory):
            yield


class _Rendezvous:
    """An N-party meeting point with a short timeout. A leaf that times out — its siblings
    never arrived while it waited — is recorded as never having overlapped."""

    def __init__(self, parties: int) -> None:
        self.barrier = threading.Barrier(parties, timeout=RENDEZVOUS_SECS)
        self.alone: list[str] = []

    def __call__(self, leaf_id: str) -> None:
        try:
            self.barrier.wait()
        except threading.BrokenBarrierError:
            self.alone.append(leaf_id)


class CheckLeavesBase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.cfg = _stub_config(self.tmp)
        self.d = self._bundle("CONC")
        self.addCleanup(lane.set_current, None)

    def _bundle(self, name: str) -> Path:
        """A BUILT bundle: the toy brief and a patch, no gate record yet."""
        d = self.cfg.bundle(name)
        d.mkdir(parents=True)
        shutil.copyfile(TOY_BRIEF, d / "brief.md")
        (d / "patch.diff").write_text("--- a/f\n+++ b/f\n", encoding="utf-8")
        self.assertEqual(state.state(d), state.BUILT)
        return d

    def _command_leaves(self, *advisory_ids, reviewer: LeafConfig | None = None) -> None:
        self.cfg.reviewer = reviewer or LeafConfig(mode="command", family="codex")
        self.cfg.advisory_leaves = [_advisory(i) for i in advisory_ids]

    def _advance(self, d: Path | None = None) -> str:
        """`driver.advance` once, its stderr captured and returned."""
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            driver.advance(d or self.d, self.cfg)
        return err.getvalue()


class Concurrency(CheckLeavesBase):
    """(a) At width 0 every leaf reaches one shared rendezvous, so they overlapped; at width 1
    they run one at a time, reviewer first, in today's order, on the driver's own thread."""

    def test_width_zero_starts_every_leaf_together(self) -> None:
        self._command_leaves("code-review", "security")
        setattr(self.cfg, "check_leaf_concurrency", 0)
        meet = _Rendezvous(3)
        rec = _Leaves(self.d, meet)
        with rec.patched():
            self._advance()
        for leaf_id in meet.alone:
            self.fail(f"leaf {leaf_id!r} waited {RENDEZVOUS_SECS:g}s at the rendezvous alone: "
                      "the Check leaves never overlapped (run one at a time)")
        self.assertEqual(sorted(rec.started), ["code-review", "reviewer", "security"])
        self.assertEqual(state.state(self.d), state.CHECKED)

    def test_width_one_runs_them_in_todays_order(self) -> None:
        self._command_leaves("code-review", "security")
        setattr(self.cfg, "check_leaf_concurrency", 1)
        rec = _Leaves(self.d, lambda _id: time.sleep(0.05))
        with rec.patched():
            self._advance()
        self.assertEqual(rec.started, ["reviewer", "code-review", "security"])
        self.assertEqual(rec.max_inflight, 1)
        main = threading.main_thread()
        self.assertTrue(all(t is main for t in rec.threads.values()),
                        "width 1 must run on the driver's own thread, no pool")


class Width(CheckLeavesBase):
    """(b) Width k with n > k leaves: never more than k in flight, and k reached. Width 0
    collapses to one at a time for an interactive reviewer and for colliding advisory ids."""

    def test_at_most_k_in_flight(self) -> None:
        self._command_leaves("a", "b", "c")   # n = 4
        setattr(self.cfg, "check_leaf_concurrency", 2)
        meet = _Rendezvous(2)  # reusable: each pair in flight meets, then the next pair
        rec = _Leaves(self.d, meet)
        with rec.patched():
            self._advance()
        for leaf_id in meet.alone:
            self.fail(f"leaf {leaf_id!r} found no sibling in flight at width 2: the Check "
                      "leaves ran one at a time")
        self.assertEqual(rec.max_inflight, 2, "width 2 must bound the leaves in flight at 2")
        self.assertEqual(sorted(rec.started), ["a", "b", "c", "reviewer"])

    def _assert_sequential(self, rec: _Leaves, order: list[str]) -> None:
        self.assertEqual(rec.started, order)
        self.assertEqual(rec.max_inflight, 1)

    def test_interactive_reviewer_runs_the_round_one_at_a_time(self) -> None:
        self._command_leaves("a", "b", reviewer=LeafConfig(mode="command", family="codex",
                                                           interactive=True))
        setattr(self.cfg, "check_leaf_concurrency", 0)
        rec = _Leaves(self.d, lambda _id: time.sleep(0.05))
        with rec.patched():
            self._advance()
        self._assert_sequential(rec, ["reviewer", "a", "b"])

    def test_two_advisory_leaves_with_one_id_run_one_at_a_time(self) -> None:
        for ids, shared in ((["dup", "dup", "other"], "dup"),
                            ([None, None, "other"], "advisory")):
            with self.subTest(ids=ids):
                d = self._bundle(f"DUP-{shared}")
                self.cfg.reviewer = LeafConfig(mode="command", family="codex")
                self.cfg.advisory_leaves = [_advisory(i) for i in ids]
                setattr(self.cfg, "check_leaf_concurrency", 0)
                rec = _Leaves(d, lambda _id: time.sleep(0.05))
                with rec.patched():
                    err = self._advance(d)
                self._assert_sequential(rec, ["reviewer", shared, shared, "other"])
                notes = [line for line in err.splitlines() if repr(shared) in line]
                self.assertEqual(len(notes), 1, f"want one stderr note naming {shared!r}:\n{err}")


class SameArtifacts(CheckLeavesBase):
    """(c) A concurrent round leaves the same artifact paths as a sequential one — selection
    (vendor-complement's decorrelation note included), placeholders and error logs."""

    @staticmethod
    def _artifacts(d: Path) -> list[str]:
        return sorted(p.name for p in d.iterdir()
                      if p.name == "check-review.md" or p.name.startswith("check-advisory-")
                      or p.name.endswith(".error.log"))

    def _round(self, name: str, width: int) -> list[str]:
        d = self._bundle(name)
        setattr(self.cfg, "check_leaf_concurrency", width)

        def body(leaf_id: str) -> None:
            if leaf_id == "flaky":  # a leaf that degraded: settled log + §6 placeholder
                leaves.advisory_error_log(d, leaf_id).write_text(
                    state.settled_record("----- attempt 1 — exit 1 -----\nboom\n"),
                    encoding="utf-8")

        with _Leaves(d, body).patched():
            self._advance(d)
        self.assertEqual(state.state(d), state.CHECKED)
        return self._artifacts(d)

    def test_concurrent_round_files_what_a_sequential_one_does(self) -> None:
        self.cfg.reviewer = LeafConfig(mode="command", family="codex")
        self.cfg.advisory_leaves = [_advisory("code-review"), _advisory("flaky"),
                                    _advisory("lens", mode="stub")]
        sequential = self._round("SEQ", 1)
        self.assertIn("check-advisory-flaky.error.log", sequential)
        self.assertEqual(self._round("ALL", 0), sequential)

    def test_stub_leaves(self) -> None:
        self.cfg.advisory_leaves = [_advisory("a", mode="stub"), _advisory("b", mode="stub")]
        self.assertEqual(self._round("ALL", 0), self._round("SEQ", 1))

    def test_vendor_complement_selects_once_before_the_fan_out(self) -> None:
        # No loop-telemetry.json: the builder family is unknown, so selection falls back to
        # the first leaf and writes the decorrelation note — on the calling thread, once.
        self.cfg.reviewer = LeafConfig(mode="command", family="codex")
        self.cfg.advisory_selection = {"mode": "vendor-complement"}
        self.cfg.advisory_leaves = [_advisory("claude-lens", family="claude"),
                                    _advisory("codex-lens", family="codex")]
        sequential = self._round("SEQ", 1)
        self.assertIn("check-advisory-decorrelation.md", sequential)
        self.assertEqual(self._round("ALL", 0), sequential)


class LaneIdentity(CheckLeavesBase):
    """(d) A leaf on a worker thread resolves the caller's lane slot (worktree.path reads it)
    and runs in a copy of the caller's contextvars context."""

    def test_workers_carry_the_callers_slot_and_context(self) -> None:
        self._command_leaves("a", "b")
        setattr(self.cfg, "check_leaf_concurrency", 0)
        var: contextvars.ContextVar[str] = contextvars.ContextVar("pdca-test-run")
        for slot in (1, None):
            with self.subTest(slot=slot):
                d = self._bundle(f"LANE-{slot}")
                rec = _Leaves(d, _Rendezvous(3))
                rec.var = var
                token = var.set(f"run-{slot}")
                lane.set_current(slot)
                try:
                    with rec.patched():
                        self._advance(d)
                finally:
                    lane.set_current(None)
                    var.reset(token)
                main = threading.main_thread()
                self.assertTrue(all(t is not main for t in rec.threads.values()),
                                "width 0 must run the leaves on worker threads")
                self.assertEqual(rec.lanes, {"reviewer": slot, "a": slot, "b": slot})
                self.assertEqual(rec.context, dict.fromkeys(("reviewer", "a", "b"),
                                                            f"run-{slot}"))


class Cancellation(CheckLeavesBase):
    """(e) A raising leaf cancels its siblings: a running one kills its process group and
    unwinds unsettled, the first exception propagates within seconds, and the next advance
    re-runs exactly the leaves that did not finish."""

    def test_raise_cancels_the_real_sleeper_and_resume_reruns_only_the_unfinished(self):
        self._command_leaves("boom", "sleeper")  # boom first: run in order, it waits in vain
        setattr(self.cfg, "check_leaf_concurrency", 0)
        spawned: list[subprocess.Popen] = []
        sleeper_spawned = threading.Event()
        reviewer_done = threading.Event()
        raised_at: list[float] = []
        real_popen = subprocess.Popen

        def popen(*args, **kw):
            proc = real_popen(*args, **kw)
            if list(args[0] if args else kw.get("args", [])) == SLEEPER_ARGV:
                spawned.append(proc)
                sleeper_spawned.set()
            return proc

        def kill_leftovers() -> None:
            for proc in spawned:
                with contextlib.suppress(OSError):
                    os.killpg(proc.pid, signal.SIGKILL)
                with contextlib.suppress(OSError):
                    proc.kill()
                proc.wait()
        self.addCleanup(kill_leftovers)

        def review(d: Path, cfg: Config) -> None:
            (d / "check-review.md").write_text("# reviewer\n", encoding="utf-8")
            reviewer_done.set()

        def advisory(d: Path, cfg: Config, leaf: LeafConfig, spec: dict, leaf_id: str) -> None:
            if leaf_id == "sleeper":
                sandbox = self.tmp / "sleeper-sandbox"
                sandbox.mkdir(exist_ok=True)
                leaves._invoke_leaf_resilient(
                    LeafConfig(mode="command", family="generic", argv=list(SLEEPER_ARGV)),
                    sandbox, "review the patch",
                    error_log=leaves.advisory_error_log(d, leaf_id),
                    label=f"Advisory {leaf_id} {d.name}")
                leaves.advisory_artifact(d, leaf_id).write_text("# sleeper\n", encoding="utf-8")
                return
            if not sleeper_spawned.wait(RENDEZVOUS_SECS):
                raise RuntimeError("boom — but leaf 'sleeper' never started beside it")
            reviewer_done.wait(RENDEZVOUS_SECS)
            raised_at.append(time.monotonic())
            raise RuntimeError("boom")

        err = io.StringIO()
        with mock.patch.object(progress.subprocess, "Popen", popen), \
                mock.patch.object(leaves, "_run_review_sandboxed", review), \
                mock.patch.object(leaves, "_run_advisory_sandboxed", advisory), \
                contextlib.redirect_stderr(err), \
                self.assertRaises(RuntimeError) as raised:
            driver.advance(self.d, self.cfg)
        returned_at = time.monotonic()

        self.assertTrue(sleeper_spawned.is_set(),
                        "leaf 'sleeper' never started beside 'boom': the Check leaves ran one "
                        "at a time")
        self.assertEqual(str(raised.exception), "boom", "the ORIGINAL exception must propagate")
        self.assertLess(returned_at - raised_at[0], 5.0,
                        "advance must re-raise within seconds, not wait out the 30 s sleeper")
        sleeper = spawned[0]
        self.assertIsNotNone(sleeper.poll(), "the sleeper's process outlived the cancel")
        with self.assertRaises(ProcessLookupError, msg="the sleeper's process group survived"):
            os.killpg(sleeper.pid, 0)
        for log in (self.d / state.REVIEW_ERROR_LOG, leaves.advisory_error_log(self.d, "boom"),
                    leaves.advisory_error_log(self.d, "sleeper")):
            self.assertFalse(state.leaf_ran_and_failed(log),
                             f"{log.name} is SETTLED: a cancelled leaf read as ran-and-failed")

        # Resume (#369): the bundle is CHECKED, the reviewer finished; boom and the sleeper
        # did not, so exactly those two run again.
        self.assertEqual(state.state(self.d), state.CHECKED)
        rec = _Leaves(self.d)
        with rec.patched():
            self._advance()
        self.assertEqual(sorted(rec.started), ["boom", "sleeper"])
        for leaf_id in ("boom", "sleeper"):
            self.assertTrue(leaves.advisory_artifact(self.d, leaf_id).exists())


class OutputPrefix(CheckLeavesBase):
    """(f) At width > 1 a leaf's tee'd stderr and heartbeat lines start with `[<leaf-id>] `;
    at width 1 they are what they were."""

    def _reviewer_output(self, width: int) -> tuple[str, list[str], tuple]:
        self._command_leaves("quiet")
        setattr(self.cfg, "check_leaf_concurrency", width)
        seen: dict[str, object] = {}

        def review(d: Path, cfg: Config) -> None:
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf):
                seen["result"] = progress.run_with_heartbeat(
                    ["sh", "-c", "echo x >&2; sleep 1.5"], tee_stderr=True, interval=1,
                    label="Check review")
            seen["stderr"] = buf.getvalue()
            (d / "check-review.md").write_text("# reviewer\n", encoding="utf-8")

        rec = _Leaves(self.d)
        with mock.patch.object(leaves, "_run_review_sandboxed", review), \
                mock.patch.object(leaves, "_run_advisory_sandboxed", rec.advisory):
            self._advance()
        lines = str(seen["stderr"]).splitlines(keepends=True)
        tee = "".join(line for line in lines if "still working" not in line)
        beats = [line for line in lines if "still working" in line]
        self.assertTrue(beats, f"no heartbeat line in {seen['stderr']!r}")
        return tee, beats, seen["result"]

    def test_width_above_one_prefixes_each_line_with_the_leaf_id(self) -> None:
        tee, beats, result = self._reviewer_output(0)
        self.assertEqual(tee, "[reviewer] x\n")
        for beat in beats:
            self.assertTrue(beat.startswith("[reviewer] "), beat)
        self.assertEqual(result[:2], (0, "x\n"), "the error-log tail stays unprefixed")

    def test_width_one_output_is_unchanged(self) -> None:
        tee, beats, result = self._reviewer_output(1)
        self.assertEqual(tee, "x\n")
        for beat in beats:
            self.assertFalse(beat.startswith("["), beat)
        self.assertEqual(result[:2], (0, "x\n"))


class MemoryBudget(unittest.TestCase):
    """(g) `pdca doctor` budgets the concurrent leaves' memory bounds against host RAM — and
    prints no such row at all while they run one at a time. Host-independent: the bounds are
    absurdly large or tiny, and the host probe is the patched `leaves._resolve_memory_cap`
    seam (non-empty: enforceable; `[]`: this host cannot enforce it)."""

    WRAPPER = ["systemd-run", "--user", "--scope", "--"]

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        leaves._MEMORY_CAP_DECISION.clear()
        self.addCleanup(leaves._MEMORY_CAP_DECISION.clear)

    def _cfg(self, width, bound: str, *, advisory_bound: str = "") -> Config:
        cfg = _stub_config(self.tmp)
        cfg.reviewer = LeafConfig(mode="command", family="generic", argv=["true"])
        cfg.advisory_leaves = [
            {"id": "a", "mode": "command", "family": "generic", "argv": ["true"]},
            {"id": "b", "mode": "command", "family": "generic", "argv": ["true"],
             **({"memory_max": advisory_bound} if advisory_bound else {})},
        ]
        cfg.leaf_memory_max = bound
        setattr(cfg, "check_leaf_concurrency", width)
        return cfg

    def _rows(self, cfg: Config, wrapper: list[str]) -> list[str]:
        leaves._MEMORY_CAP_DECISION.clear()
        out = io.StringIO()
        with mock.patch.object(leaves, "_resolve_memory_cap", return_value=list(wrapper)), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            doctor.run(cfg)
        return [line for line in out.getvalue().splitlines()
                if "check_leaf_concurrency" in line]

    def _one(self, rows: list[str], status: str) -> str:
        self.assertEqual(len(rows), 1, f"want one check_leaf_concurrency row, got {rows}")
        self.assertTrue(rows[0].startswith(status), rows[0])
        return rows[0]

    def test_bounds_above_ram_warn(self) -> None:
        row = self._one(self._rows(self._cfg(0, "1000T"), self.WRAPPER), doctor.WARN)
        self.assertIn("lanes", row)
        self.assertIn("memory_max", row)

    @unittest.skipUnless(Path("/proc/meminfo").is_file(), "host RAM is read from /proc/meminfo")
    def test_bounds_that_fit_are_ok(self) -> None:
        self._one(self._rows(self._cfg(0, "1K"), self.WRAPPER), doctor.OK)

    def test_a_concurrent_leaf_without_a_bound_warns(self) -> None:
        row = self._one(self._rows(self._cfg(0, "1K", advisory_bound="off"), self.WRAPPER),
                        doctor.WARN)
        self.assertIn("nothing bounds the concurrent total", row)

    def test_a_bound_the_host_cannot_enforce_warns(self) -> None:
        row = self._one(self._rows(self._cfg(0, "1K"), []), doctor.WARN)
        self.assertIn("systemd-run --user --scope", row)

    def test_width_one_prints_no_row(self) -> None:
        self.assertEqual(self._rows(self._cfg(1, "1000T"), self.WRAPPER), [])


class KnobParsing(unittest.TestCase):
    """`Config.load`: exactly a TOML integer >= 0 that is not a boolean, or "all" (= 0).
    Anything else is one stderr note and 1; absent is 1 and says nothing."""

    def _load(self, line: str) -> tuple[object, str]:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        (tmp / "pdca.toml").write_text(
            '[project]\ndefault_branch = "main"\n[driver]\n' + line, encoding="utf-8")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            cfg = Config.load(tmp)
        return getattr(cfg, "check_leaf_concurrency", None), err.getvalue()

    def test_accepted_values(self) -> None:
        for line, want in (("", 1), ("check_leaf_concurrency = 1\n", 1),
                           ("check_leaf_concurrency = 0\n", 0),
                           ("check_leaf_concurrency = 3\n", 3),
                           ('check_leaf_concurrency = "all"\n', 0)):
            with self.subTest(line=line):
                got, err = self._load(line)
                self.assertEqual(got, want)
                self.assertNotIn("check_leaf_concurrency", err)

    def test_refused_values_read_as_one_with_a_note(self) -> None:
        for raw in ("-1", "1.5", "true", "false", '"2"', '"ALL"'):
            with self.subTest(raw=raw):
                got, err = self._load(f"check_leaf_concurrency = {raw}\n")
                self.assertEqual(got, 1)
                self.assertEqual(err.count("check_leaf_concurrency"), 1, err)


if __name__ == "__main__":
    unittest.main()

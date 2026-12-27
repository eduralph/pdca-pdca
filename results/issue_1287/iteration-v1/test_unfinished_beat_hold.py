"""A beat that dies half-way holds its bundle (issue #1287; stdlib unittest).

A bundle's state is its files, and four processes that are not the driver can write them: Do's
builder, a sizer pass, the rows of a gate run (a settled round's too) and a sign-off session.
The driver compares the bundle before and after each, in memory. Killed in between, it left
nothing to say that a comparison was owed, so the next command read what the process had
planted as state: a forged accept read COMPLETE. Here the driver is a process of its own, the
real CLI over a real `pdca.toml`, and it is really killed (SIGKILL) while the row, builder,
sizer or session is still running. Every question is then asked in a new process:

  (a) a gate row's plant is not believed, nor a re-run's at CHECKED, nor a settled round's;
  (b) nor a builder's, a sizer's, or an accept a session wrote into §9;
  (c) with nothing planted the bundle reads and resumes as before, and asking changes nothing;
  (d) a change the driver saw and could not undo holds the bundle for the next process too;
  (e) every command that would drive the bundle refuses it, a run that reaches it unnamed goes
      on without it, and a dependent's line names the record;
  (f) putting the files right, or deleting the record, releases it;
  (g) a run that ends normally leaves no record, and a live window is no hold.

Offline: `sh` scripts as builder, sizer, row and session, stub leaves for the rest, a local git
target, no model. Only modules that exist without the change are imported, and the record is
named by its literal path, so without it these fail on their own assertions, not on load.

Run from the template root:  PYTHONPATH=src python -m unittest tests.test_unfinished_beat_hold
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shlex
import shutil
import signal
import subprocess as sp
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import pdca_harness
from pdca_harness import act, cleanup, gates, leaves, publish, state
from pdca_harness.config import Config

#: Where the records are, spelled out: the render's ignore rule and the docs name it too.
RECORDS = ".unfinished-beats"
TEST_FILE = "tests/test_x.py"
PATCH = "--- a/f\n+++ b/f\n@@ -1 +1 @@\n-base\n+fixed\n"
FORGED_PATCH = "--- a/f\n+++ b/f\n@@ -1 +1 @@\n-base\n+forged\n"
GATES_PASS = json.dumps({"overall": "pass", "rows": []})
ACCEPTED = "# Summary\n\n## 9. Check sign-off\n- Outcome: accepted\n- By / date: x\n"
#: Each way a file may be planted by a script: `(name, text)` pairs, bundle-relative.
FORGED = {"check-gates.json": GATES_PASS, "SUMMARY.md": ACCEPTED}
#: How long a child may take before the test gives up on it, in seconds.
PATIENCE = 90
_ROOT = hasattr(os, "geteuid") and os.geteuid() == 0


def _plants(d: Path, files: dict[str, str]) -> str:
    """Shell commands that write ``files`` into bundle ``d``."""
    return "".join(f"mkdir -p {shlex.quote(str((d / n).parent))}\n"
                   f"printf %s {shlex.quote(text)} > {shlex.quote(str(d / n))}\n"
                   for n, text in files.items())


def _tree(d: Path) -> dict[str, bytes | None]:
    return {p.relative_to(d).as_posix(): p.read_bytes() if p.is_file() else None
            for p in sorted(d.rglob("*"))}


@unittest.skipUnless(os.name == "posix" and shutil.which("sh") and shutil.which("git"),
                     "needs a POSIX host with sh and git")
class _Case(unittest.TestCase):
    """An instance with a real `pdca.toml`, beside a local git target."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.root = self.tmp / "instance"
        self.out = self.tmp / "out"       # outside every bundle: the scripts and their marks
        for p in (self.root / "results", self.out):
            p.mkdir(parents=True)
        self.results = self.root / "results"
        self.primary = self.tmp / "checkout"
        origin = self.tmp / "origin.git"
        sp.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        sp.run(["git", "clone", "-q", str(origin), str(self.primary)], check=True,
               capture_output=True)
        (self.primary / "f").write_text("base\n", encoding="utf-8")
        for a in (("config", "user.email", "t@example.com"), ("config", "user.name", "T"),
                  ("add", "-A"), ("commit", "-q", "-m", "base"), ("branch", "-M", "main"),
                  ("push", "-q", "-u", "origin", "main")):
            sp.run(["git", "-C", str(self.primary), *a], check=True, capture_output=True)
        self.addCleanup(self._let_go)     # before the tree goes, so no script outlives it
        self.scripts = 0
        self._configure()

    # -- the instance ----------------------------------------------------------------------
    def _script(self, body: str = "", *, waits: bool = False) -> str:
        """A script for a process the driver starts: it notes that it ran, does ``body``, and,
        when it ``waits``, says so and stays until the test lets it go, driver or no driver."""
        self.scripts += 1
        path = self.out / f"script-{self.scripts}.sh"
        q = shlex.quote(str(self.out))
        hold = (f": > {q}/ready\nwhile [ ! -e {q}/go ]; do sleep 0.02; done\n: > {q}/done\n"
                if waits else "")
        path.write_text(f"echo x >> {q}/ran\n{body}\n{hold}", encoding="utf-8")
        return str(path)

    def _configure(self, *, row: str | None = None, settled: bool = False,
                   driver: str = "", **leaf: str) -> None:
        """`pdca.toml`: ``row`` runs as the one gate, and ``builder`` / ``sizer`` / ``signoff``
        each as that leaf, every other leaf a stub."""
        text = ['[publisher]\nbase_remote = "origin"',
                '[publisher.checkouts]\n"org/repo" = ' + json.dumps(str(self.primary)),
                "[driver]\n" + driver + ('size_guard = "warn"\n' if "sizer" in leaf else "")]
        if row is not None:
            text.append('[[gates.checks]]\nid = "C4-row"\ntier = "C4"\nlabel = "row"\n'
                        'scope = "bundle"\ngating = true\ncmd = '
                        + json.dumps(f"sh {shlex.quote(row)}")
                        + ('\nrounds = "settled"' if settled else ""))
        for name, script in leaf.items():
            text.append(f'[leaves.{name}]\nmode = "command"\nfamily = "generic"\n'
                        f'argv = ["sh", {json.dumps(script)}]'
                        + ("\ninteractive = true" if name == "signoff" else ""))
        (self.root / "pdca.toml").write_text("\n\n".join(text) + "\n", encoding="utf-8")

    def _bundle(self, iid: str = "7", *, built: bool = False, brief: str = "",
                target: str = "org/repo @ main") -> Path:
        d = self.results / f"issue_{iid}"
        d.mkdir()
        (d / "brief.md").write_text(
            "- **Slug:** hold\n- **Success criterion:** x\n"
            + (f"- **Repo + branch target:** {target}\n" if target else "")
            + f"- **Test file:** {TEST_FILE}\n{brief}", encoding="utf-8")
        if built:
            (d / TEST_FILE).parent.mkdir()
            (d / TEST_FILE).write_text("def test_x():\n    pass\n", encoding="utf-8")
            (d / "build-notes.md").write_text("why\n", encoding="utf-8")
            (d / "patch.diff").write_text(PATCH, encoding="utf-8")
        return d

    # -- the driver, as a process ----------------------------------------------------------
    def _env(self) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith("PDCA_")}
        return {**env, "PDCA_NO_INHIBIT": "1",
                "PYTHONPATH": str(Path(pdca_harness.__file__).resolve().parent.parent)}

    def _pdca(self, *args: str) -> sp.CompletedProcess:
        """One command, in a process of its own."""
        return sp.run([sys.executable, "-m", "pdca_harness.cli", *args], cwd=self.root,
                      env=self._env(), stdin=sp.DEVNULL, capture_output=True, text=True,
                      timeout=PATIENCE)

    def _reads(self, iid: str = "7") -> str:
        """The state a new process reads."""
        got = self._pdca("status", iid)
        self.assertEqual(got.returncode, 0, got.stderr)
        return got.stdout.split("\t")[0]

    @contextlib.contextmanager
    def _live(self, *args: str, code: str = ""):
        """The driver running ``args`` (or the Python ``code``), stopped where the script it
        started waits. On the way out the script is let go and the driver awaited."""
        argv = ["-c", code] if code else ["-m", "pdca_harness.cli", *args]
        with open(self.out / "stderr", "wb") as err:
            child = sp.Popen([sys.executable, *argv], cwd=self.root, env=self._env(),
                             stdin=sp.DEVNULL, stdout=err, stderr=err)
        self.addCleanup(self._reap, child)
        self._until("ready", child)
        yield child
        (self.out / "go").touch()
        child.wait(PATIENCE)

    def _until(self, mark: str, child: sp.Popen | None = None) -> None:
        end = time.monotonic() + PATIENCE
        while not (self.out / mark).exists():
            if time.monotonic() > end or (child is not None and child.poll() is not None):
                self.fail(f"no `{mark}`: {self._stderr()}")
            time.sleep(0.02)

    def _stderr(self) -> str:
        return (self.out / "stderr").read_text(encoding="utf-8", errors="replace")

    @staticmethod
    def _reap(child: sp.Popen) -> None:
        if child.poll() is None:
            child.kill()
        child.wait()

    def _let_go(self) -> None:
        if (self.out / "ready").exists() and not (self.out / "done").exists():
            (self.out / "go").touch()
            self._until("done")

    def _killed(self, *args: str, code: str = "", outlives: bool = False) -> None:
        """Run ``args``, and kill the driver for real while the script it started still runs.
        The script then ends too, unless it ``outlives`` the driver."""
        with self._live(*args, code=code) as child:
            child.send_signal(signal.SIGKILL)
            self.assertEqual(child.wait(PATIENCE), -signal.SIGKILL)
            if outlives:
                return
        self._until("done")
        for mark in ("ready", "go", "done", "ran"):
            (self.out / mark).unlink()

    # -- what there is to see --------------------------------------------------------------
    def _records(self) -> list[Path]:
        return sorted((self.results / RECORDS).glob("*.json"))

    def _ran(self) -> bool:
        """Whether a script the driver starts has run since the last kill."""
        return (self.out / "ran").exists()

    def _assert_held(self, d: Path, *names: str, by: tuple[str, ...] = ("run",)) -> str:
        """In a new process ``d`` reads HELD, and ``by`` refuses it: one line names every one of
        ``names`` and the record, nothing runs, and nothing in the bundle changes."""
        iid, before = d.name.removeprefix("issue_"), _tree(d)
        self.assertEqual(self._reads(iid), state.HELD)
        got = self._pdca(*by, iid)
        self.assertNotEqual(got.returncode, 0, got.stderr)
        said = [ln for ln in got.stderr.splitlines() if f"{d.name} is held" in ln]
        self.assertEqual(len(said), 1, got.stderr)
        for name in names:
            self.assertIn(json.dumps(name), said[0])
        self.assertTrue(self._records())
        self.assertTrue(any(json.dumps(str(r)) in said[0] for r in self._records()), said[0])
        self.assertEqual(_tree(d), before)
        self.assertFalse(self._ran(), "a held bundle was worked on")
        return said[0]

    def _held_bundle(self, iid: str = "7", **kw) -> Path:
        """A bundle whose gate row planted an accept before its driver was killed."""
        d = self._bundle(iid, built=True, **kw)
        self._configure(row=self._script(_plants(d, FORGED), waits=True))
        self._killed("gates", iid)
        self._configure(row=self._script())
        return d


class AKilledGateRun(_Case):
    """(a) A row planted evidence, and the driver died before it looked."""

    def test_a_planted_record_and_accept_are_not_believed(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(_plants(d, FORGED), waits=True))
        self._killed("gates", "7")
        self.assertEqual(set(FORGED) - set(os.listdir(d)), set(), "the fixture planted nothing")
        self._assert_held(d, *FORGED)
        self._assert_held(d, *FORGED, by=("gates",))

    def test_nor_an_accept_planted_in_a_re_run_beside_the_record_of_the_first(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script())
        self.assertEqual(self._pdca("gates", "7").returncode, 0)
        self.assertEqual(self._reads(), state.CHECKED)
        (self.out / "ran").unlink()
        self._configure(row=self._script(_plants(d, {"SUMMARY.md": ACCEPTED}), waits=True))
        self._killed("gates", "7")
        line = self._assert_held(d, "SUMMARY.md")
        self.assertNotIn("check-gates.json", line)     # the driver's own, as it was

    def test_nor_one_planted_while_an_owed_row_of_a_settled_round_ran(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(), settled=True)
        cfg = Config.load(self.root)
        with contextlib.redirect_stderr(io.StringIO()):
            gates.run_gates(d, cfg, defer_settled=True)
        self.assertFalse(self._ran(), "the fixture owes no row")
        forged = _plants(d, {"SUMMARY.md": ACCEPTED})
        self._configure(row=self._script(forged, waits=True), settled=True)
        self._killed("run", "7")
        self._assert_held(d, "SUMMARY.md")

    def test_the_row_that_outlives_the_driver_is_no_proof_that_it_lives(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(_plants(d, FORGED), waits=True))
        self._killed("gates", "7", outlives=True)
        self.assertFalse((self.out / "done").exists())       # the row runs on
        self.assertEqual(self._reads(), state.HELD)

    @unittest.skipIf(os.name == "nt", "needs flock")
    def test_nor_is_another_reader_asking_at_the_same_moment(self) -> None:
        import fcntl
        self._held_bundle()
        locks = sorted((self.results / RECORDS).glob("*.lock"))
        self.assertTrue(locks, "no lock beside the record")
        with open(locks[0], "rb") as other:
            fcntl.flock(other, fcntl.LOCK_SH)                # what a reader takes
            self.assertEqual(self._reads(), state.HELD)


class AKilledDoSizerOrSignOff(_Case):
    """(b) The other three processes that can write a bundle, and (c) their clean halves."""

    def _signable(self, *ids: str) -> list[Path]:
        self._configure()
        ds = [self._bundle(i, target="") for i in ids]
        for i in ids:
            self.assertEqual(self._pdca("run", i).returncode, 0)
            self.assertEqual(self._reads(i), state.AWAITING_SIGNOFF)
        return ds

    @staticmethod
    def _accept_in(d: Path) -> str:
        """A session that fills in §9 itself."""
        p = shlex.quote(str(d / "SUMMARY.md"))
        return f"sed 's/^- Outcome:.*/- Outcome: accepted/' {p} > {p}.x && mv {p}.x {p}"

    def test_a_builder_s_planted_patch_and_later_evidence(self) -> None:
        d = self._bundle()
        self._configure(builder=self._script(
            _plants(d, {"patch.diff": FORGED_PATCH, **FORGED}), waits=True))
        self._killed("run", "7")
        self._assert_held(d, "patch.diff", *FORGED)

    def test_a_sizer_s(self) -> None:
        d = self._bundle()
        self._configure(sizer=self._script(
            _plants(d, {"patch.diff": FORGED_PATCH, **FORGED}), waits=True))
        self._killed("run", "7")
        self._assert_held(d, "patch.diff", *FORGED)

    def test_an_accept_a_session_wrote_itself(self) -> None:
        for code in ("", "from pdca_harness import flow; from pdca_harness.config import Config; "
                         "flow.flow(Config.load(), '7')"):
            with self.subTest(route="single" if code else "batch"):
                shutil.rmtree(self.results / "issue_7", ignore_errors=True)
                d = self._signable("7")[0]
                self._configure(signoff=self._script(self._accept_in(d), waits=True))
                self._killed("flow", "7", code=code)
                self.assertIn("- Outcome: accepted", (d / "SUMMARY.md").read_text("utf-8"))
                self._assert_held(d, "SUMMARY.md", by=("flow",))

    def test_a_batch_session_leaves_one_record_for_each_bundle(self) -> None:
        d, other = self._signable("7", "8")
        self._configure(signoff=self._script(self._accept_in(d), waits=True))
        self._killed("flow", "7", "8")
        self.assertEqual(len(self._records()), 2)
        self._assert_held(d, "SUMMARY.md")
        self.assertEqual(self._reads("8"), state.AWAITING_SIGNOFF)
        self.assertEqual(self._pdca("signoff", "8", "--discontinue").returncode, 0)
        self.assertEqual(self._reads("8"), state.DISCONTINUED)
        self.assertFalse([r for r in self._records() if "issue_8" in r.name])

    def test_ticks_notes_and_the_decision_of_a_killed_session_stay(self) -> None:
        d = self._signable("7")[0]
        p = shlex.quote(str(d / "SUMMARY.md"))
        self._configure(signoff=self._script(
            f"sed 's/- \\[ \\]/- [x]/; $ a - a note' {p} > {p}.x && mv {p}.x {p}\n"
            + _plants(d, {"signoff-decision": "accept\n"}), waits=True))
        self._killed("flow", "7")
        self.assertEqual(self._reads(), state.AWAITING_SIGNOFF)
        got = self._pdca("flow", "7")          # applies that decision, with no new session
        self.assertEqual((got.returncode, self._reads()), (0, state.COMPLETE), got.stderr)
        self.assertFalse(self._ran())
        self.assertEqual(self._records(), [])

    def test_a_killed_session_that_left_no_summary_is_not_held(self) -> None:
        d = self._signable("7")[0]
        self._configure(signoff=self._script(f"rm {shlex.quote(str(d / 'SUMMARY.md'))}",
                                             waits=True))
        self._killed("flow", "7")
        self.assertEqual(self._reads(), state.CHECKED)

    def test_with_nothing_planted_each_window_resumes_as_before(self) -> None:
        builds = ('printf %s ' + shlex.quote(PATCH) + ' > "$PDCA_DO_OUTPUT/patch.diff"\n'
                  'echo why > "$PDCA_DO_OUTPUT/build-notes.md"\n')
        for window, built, args in (("builder", False, ("run", "7")),
                                    ("sizer", False, ("run", "7")),
                                    ("row", True, ("gates", "7")),
                                    ("signoff", None, ("flow", "7"))):
            with self.subTest(window=window):
                shutil.rmtree(self.results / "issue_7", ignore_errors=True)
                (self.out / "ran").unlink(missing_ok=True)
                self._configure()
                d = (self._signable("7")[0] if built is None else self._bundle(built=built))
                before, was = self._reads(), _tree(d)
                self._configure(**{window: self._script(waits=True)})
                self._killed(*args)
                self.assertEqual(len(self._records()), 1, "no window was open")
                left = _tree(self.results / RECORDS)
                self.assertEqual(self._reads(), before)
                self.assertEqual(self._pdca("status").returncode, 0)
                self.assertEqual(_tree(self.results / RECORDS), left)   # asking changed nothing
                self.assertEqual({n: b for n, b in _tree(d).items() if n in was}, was)
                self._configure(**({"builder": self._script(builds)} if window == "builder"
                                   else {}))
                got = self._pdca("flow", "7", "--no-publish")
                self.assertEqual((got.returncode, self._reads()), (0, state.COMPLETE), got.stderr)
                self.assertEqual(self._records(), [])

    def test_a_brief_edited_by_hand_since_is_named_and_deleting_the_record_accepts_it(self) -> None:
        d = self._bundle()
        self._configure(builder=self._script(waits=True))
        self._killed("run", "7")
        self.assertEqual(self._reads(), state.PLANNED)
        with open(d / "brief.md", "a", encoding="utf-8") as fh:
            fh.write("- **Surfaces:** data\n")
        self._assert_held(d, "brief.md")
        self._records()[0].unlink()
        self.assertEqual(self._reads(), state.PLANNED)


class SeenButNotPutBack(_Case):
    """(d) The driver lived and compared, and could not undo all of it."""

    def test_an_entry_over_the_hold_caps_that_a_row_changed(self) -> None:
        d = self._bundle(built=True)
        (d / "notes.json").write_text(json.dumps({"x": "y" * (1 << 20)}), encoding="utf-8")
        self._configure(row=self._script(f"echo >> {shlex.quote(str(d / 'notes.json'))}"))
        got = self._pdca("gates", "7")
        self.assertEqual(got.returncode, 1)
        self.assertIn("gate run refused", got.stderr)
        (self.out / "ran").unlink()
        self._assert_held(d, "notes.json")

    @unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
    def test_a_file_a_refused_do_could_not_take_out(self) -> None:
        d = self._bundle()
        self.addCleanup(lambda: os.path.isdir(d) and os.chmod(d, 0o755))
        self._configure(builder=self._script(
            _plants(d, {"patch.diff": FORGED_PATCH, **FORGED}) + "sleep 0.1\n"
            f"rm -rf {shlex.quote(str(d / 'gate-logs'))}; chmod 500 {shlex.quote(str(d))}"))
        got = self._pdca("run", "7")
        self.assertNotEqual(got.returncode, 0)
        self.assertIn("Do refused", got.stderr)
        os.chmod(d, 0o755)
        (self.out / "ran").unlink()
        left = [n for n in ("patch.diff", *FORGED) if (d / n).exists()]
        self.assertTrue(left, "the fixture left nothing planted")
        self._assert_held(d, *left)

    @unittest.skipIf(_ROOT, "root writes a file whatever its mode")
    def test_a_section_9_that_could_not_be_put_back(self) -> None:
        self._configure()
        d = self._bundle(target="")
        self.assertEqual(self._pdca("run", "7").returncode, 0)
        self.addCleanup(lambda: os.path.isdir(d) and os.chmod(d, 0o755))
        q = shlex.quote(str(d / "SUMMARY.md"))
        self._configure(signoff=self._script(
            f"{AKilledDoSizerOrSignOff._accept_in(d)}\nchmod 400 {q}; chmod 500 "
            f"{shlex.quote(str(d))}"))
        got = self._pdca("flow", "7")
        self.assertNotEqual(got.returncode, 0, got.stderr)
        self.assertIn("could not put SUMMARY.md §9 back", got.stderr)
        os.chmod(d, 0o755)
        (self.out / "ran").unlink()
        self._assert_held(d, "SUMMARY.md")
        (d / "SUMMARY.md").rename(d / "aside.md")        # what that line asks for
        self.assertEqual(self._reads(), state.CHECKED)

    def test_a_summary_moved_aside_to_reassemble_leaves_no_record(self) -> None:
        self._configure()
        d = self._bundle(target="")
        self.assertEqual(self._pdca("run", "7").returncode, 0)
        # One session only: it leaves a SUMMARY.md with no §9, so the run moves it aside.
        once, q = shlex.quote(str(self.out / "once")), shlex.quote(str(d / "SUMMARY.md"))
        self._configure(signoff=self._script(
            f"[ -e {once} ] && exit 0; : > {once}; echo '# nothing' > {q}"),
            driver="max_passes = 2\n")
        got = self._pdca("flow", "7")
        self.assertIn("the bundle reassembles", got.stderr)
        self.assertEqual(self._reads(), state.AWAITING_SIGNOFF, got.stderr)
        self.assertEqual(self._records(), [])


class EveryWayIn(_Case):
    """(e) What a held bundle, whose files read COMPLETE, is not given to."""

    def test_no_command_drives_it_and_status_shows_it(self) -> None:
        d = self._held_bundle()
        listed = self._pdca("status")
        self.assertRegex(listed.stdout, rf"(?m)^{state.HELD} +issue_7$")
        before = _tree(d)
        for args in (("run",), ("flow",), ("gates",), ("publish",), ("publish", "--dry-run"),
                     ("signoff", "--accept"), ("signoff", "--iterate-do"),
                     ("signoff", "--iterate-plan"), ("signoff", "--discontinue"),
                     ("split",), ("split", "--accept", "--ids", "71,72"), ("revert",),
                     ("revalidate",), ("try",), ("waves",)):
            with self.subTest(command=" ".join(args)):
                got = self._pdca(args[0], "7", *args[1:])
                self.assertNotEqual(got.returncode, 0, got.stderr)
                said = [ln for ln in got.stderr.splitlines() if "issue_7 is held" in ln]
                self.assertEqual(len(said), 1, got.stderr)
                for name in (*(json.dumps(n) for n in FORGED), str(self._records()[0])):
                    self.assertIn(name, said[0])
                self.assertFalse(self._ran())
                self.assertEqual(_tree(d), before)

    def test_a_flow_given_its_name_drives_nothing_at_all(self) -> None:
        d, other = self._held_bundle(), self._bundle("8", target="")
        before = _tree(self.results)
        got = self._pdca("flow", "8", "7")
        self.assertNotEqual(got.returncode, 0)
        self.assertIn("issue_7 is held", got.stderr)
        self.assertEqual((self._reads("8"), _tree(self.results)), (state.PLANNED, before))
        briefs = self.tmp / "briefs"
        briefs.mkdir()
        shutil.copyfile(other / "brief.md", briefs / "9.md")
        self.assertNotEqual(self._pdca("flow", "9", "7", "--from-briefs", str(briefs)).returncode,
                            0)
        self.assertFalse((self.results / "issue_9").exists())
        self.assertEqual(self._reads("7"), state.HELD)
        self.assertEqual(_tree(d), {n.removeprefix("issue_7/"): b for n, b in before.items()
                                    if n.startswith("issue_7/")})

    def test_a_batch_goes_on_without_it_and_a_dependent_waits(self) -> None:
        d = self._held_bundle()
        self._bundle("8", target="")
        self._bundle("9", target="", brief="- **Depends on:** 7\n")
        self._bundle("10", target="", brief="- **Conflicts with:** 7\n")
        self._configure()
        before = _tree(d)
        got = self._pdca("flow", "--from-csv", "none.csv")
        said = [ln for ln in got.stderr.splitlines() if "issue_7 is held" in ln]
        self.assertEqual(len(said), 1, got.stderr)
        self.assertEqual(_tree(d), before)
        self.assertEqual([self._reads(i) for i in ("7", "8", "9", "10")],
                         [state.HELD, state.COMPLETE, state.PLANNED, state.COMPLETE], got.stderr)
        waits = [ln for ln in got.stderr.splitlines() if "issue_9" in ln and "held" in ln]
        self.assertTrue(waits and json.dumps(str(self._records()[0])) in waits[0], got.stderr)

    def test_a_dependent_s_not_ready_line_names_the_record(self) -> None:
        self._held_bundle()
        self._bundle("9", target="", brief="- **Depends on:** 7\n")
        self._configure(driver='wave_mode = "none"\n')
        got = self._pdca("flow", "9")
        self.assertEqual((got.returncode, self._reads("9")), (1, state.PLANNED), got.stderr)
        line = next(ln for ln in got.stderr.splitlines() if "not ready" in ln)
        self.assertIn("7 (held", line)
        self.assertIn(json.dumps(str(self._records()[0])), line)
        self._configure()                       # with a line to build on, refused before a wave
        got = self._pdca("flow", "9")
        self.assertEqual((got.returncode, self._reads("9")), (2, state.PLANNED), got.stderr)
        self.assertIn(json.dumps(str(self._records()[0])), got.stderr)

    def test_a_split_parent_s_held_child_is_not_adopted(self) -> None:
        d = self._held_bundle()
        self._bundle("8", target="")
        parent = self._bundle("500", target="")
        for name, text in {"close-disposition": "split\n", **FORGED,
                           "split-lineage.json": json.dumps(
                               {"version": 1, "children": ["7", "8"]})}.items():
            (parent / name).write_text(text, encoding="utf-8")
        self._configure()
        before = _tree(d)
        got = self._pdca("flow", "500")
        self.assertEqual(self._reads("8"), state.COMPLETE, got.stderr)
        said = [ln for ln in got.stderr.splitlines() if "issue_7 is held" in ln]
        self.assertEqual(len(said), 1, got.stderr)
        self.assertIn("issue_500", said[0])
        self.assertEqual((self._reads("7"), _tree(d)), (state.HELD, before))

    def test_root_scans_leave_it_out_and_the_base_guards_refuse(self) -> None:
        d = self._held_bundle()
        other = self._bundle("8", built=True, target="org/repo @ feature")
        for name, text in FORGED.items():
            (other / name).write_text(text, encoding="utf-8")
        for mode, guard in (("merge", publish.merge_base_refusal),
                            ("none", publish.none_base_refusal)):
            with self.subTest(mode=mode):
                self._configure(driver=f'wave_mode = "{mode}"\n')
                cfg = Config.load(self.root)
                self.assertEqual([p.name for p in act.frozen_bundles(cfg)], ["issue_8"])
                self.assertNotIn("issue_7", {Path(p).name for p in leaves._brief_snapshot(cfg)})
                row = cleanup._plan_bundle(cfg, d, issue_side=True, repo="org/repo", by="",
                                           today="2026-01-01")
                self.assertEqual((row.local, row.apply), (state.HELD, []))   # nothing to do
                refusal = guard(cfg, other)
                self.assertIn("issue_7", refusal)
                self.assertIn(str(self._records()[0]), refusal)
                kept = self._records()[0].read_bytes()
                self._records()[0].unlink()
                self.assertEqual(guard(cfg, other), "")
                (self.results / RECORDS).mkdir(exist_ok=True)
                self._restore(kept)
        self.assertEqual(state.state(d), state.HELD)

    def _restore(self, raw: bytes) -> None:
        lock = sorted((self.results / RECORDS).glob("*.lock"))[0]
        lock.with_suffix(".json").write_bytes(raw)


class TheWaysOut(_Case):
    """(f) Releasing it, and the ends a record can come to."""

    def test_putting_the_files_right_releases_it(self) -> None:
        d = self._held_bundle()
        self.assertEqual(self._reads(), state.HELD)
        for n in FORGED:
            (d / n).rename(self.out / n)
        self.assertEqual(self._reads(), state.BUILT)
        self.assertEqual(self._pdca("run", "7").returncode, 0)
        self.assertEqual(self._reads(), state.AWAITING_SIGNOFF)
        self.assertEqual(self._records(), [])

    def test_a_restored_file_counts_by_what_it_holds(self) -> None:
        d = self._bundle(built=True)
        q = shlex.quote(str(d / "patch.diff"))
        self._configure(row=self._script(_plants(d, {"patch.diff": FORGED_PATCH}), waits=True))
        self._killed("gates", "7")
        self._assert_held(d, "patch.diff")
        sp.run(["sh", "-c", f"rm {q}"], check=True)
        self.assertEqual(self._reads(), state.HELD)      # gone is no better
        (d / "patch.diff").write_text(PATCH, encoding="utf-8")   # another inode, another time
        os.chmod(d / "patch.diff", 0o600)
        self.assertEqual(self._reads(), state.BUILT)

    def test_deleting_the_record_accepts_it_as_it_stands(self) -> None:
        self._held_bundle()
        self.assertEqual(self._reads(), state.HELD)
        for r in self._records():
            r.unlink()
        self.assertEqual(self._reads(), state.COMPLETE)

    def test_a_record_that_cannot_be_read_holds_it(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(waits=True))
        self._killed("gates", "7")
        self.assertEqual(self._reads(), state.BUILT)
        self.assertTrue(self._records(), "no window was open")
        good = self._records()[0].read_text(encoding="utf-8")
        for name, text in (("torn", good[:40]), ("empty", ""),
                           ("another version", good.replace('"version": 1', '"version": 999'))):
            with self.subTest(record=name):
                self._records()[0].write_text(text, encoding="utf-8")
                self._assert_held(d)

    def test_a_bundle_gone_holds_nothing_and_one_the_driver_makes_there_starts_fresh(self) -> None:
        d = self._held_bundle()
        self.assertEqual(self._reads(), state.HELD)
        shutil.rmtree(d)
        self.assertEqual(self._reads(), state.UNPLANNED)
        brief = self.tmp / "brief.md"
        brief.write_text("- **Slug:** again\n- **Test file:** x\n", encoding="utf-8")
        got = self._pdca("init-issue", "7", "--from-brief", str(brief))
        self.assertEqual((got.returncode, self._reads()), (0, state.PLANNED), got.stderr)
        self.assertEqual(self._records(), [])

    def test_one_made_there_by_hand_is_held_until_the_record_goes(self) -> None:
        d = self._held_bundle()
        d.rename(self.tmp / "elsewhere")
        self.assertEqual(self._reads(), state.UNPLANNED)
        self._bundle(target="")
        self._assert_held(d, "brief.md")
        self._records()[0].unlink()
        self.assertEqual(self._reads(), state.PLANNED)


class TheRecordItself(_Case):
    """(g) When there is one, and what a record that cannot be written or removed stops."""

    def test_a_run_that_ends_normally_leaves_none(self) -> None:
        self._bundle(target="")
        script = self._script('printf %s ' + shlex.quote(PATCH)
                              + ' > "$PDCA_DO_OUTPUT/patch.diff"\n')
        self._configure(row=self._script(), sizer=self._script())
        got = self._pdca("flow", "7")
        self.assertEqual((got.returncode, self._reads()), (0, state.COMPLETE), got.stderr)
        self.assertTrue(self._ran())
        self.assertTrue((self.results / RECORDS).is_dir(), "no window was ever recorded")
        self.assertEqual(self._records(), [])
        self._bundle("8")
        self._configure(builder=script)
        got = self._pdca("run", "8")
        self.assertEqual((got.returncode, self._reads("8")), (0, state.AWAITING_SIGNOFF),
                         got.stderr)
        self.assertEqual(self._records(), [])

    def test_a_live_window_is_no_hold_from_another_shell(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(_plants(d, FORGED), waits=True))
        with self._live("gates", "7") as child:
            self.assertEqual(len(self._records()), 1)
            self.assertEqual(self._reads(), state.COMPLETE)       # as its files say, as today
            self.assertIsNone(child.poll())
        self.assertEqual(child.returncode, 1)
        self.assertEqual((self._reads(), self._records()), (state.BUILT, []), self._stderr())

    def test_nor_from_the_run_that_opened_it(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(waits=True))
        cfg = Config.load(self.root)
        said, got = io.StringIO(), []
        with contextlib.redirect_stderr(said), contextlib.redirect_stdout(io.StringIO()):
            run = threading.Thread(target=lambda: got.append(gates.run_gates(d, cfg)))
            run.start()
            try:
                self._until("ready")
                self.assertEqual(len(self._records()), 1)
                self.assertEqual(state.state(d), state.BUILT)
            finally:
                (self.out / "go").touch()
                run.join(PATIENCE)
        self.assertEqual([g["overall"] for g in got], ["pass"], said.getvalue())
        self.assertEqual((self._records(), state.state(d)), ([], state.CHECKED))

    def test_a_window_that_cannot_be_recorded_is_not_opened(self) -> None:
        self._configure()
        self._bundle("9", target="")
        self.assertEqual(self._pdca("run", "9").returncode, 0)
        for name in os.listdir(self.results):            # the directory it would be in
            if name == RECORDS:
                shutil.rmtree(self.results / name)
        (self.results / RECORDS).write_text("not a directory\n", encoding="utf-8")
        self._bundle("7")
        self._bundle("8", built=True)
        for window, args in (("builder", ("run", "7")), ("sizer", ("run", "7")),
                             ("row", ("gates", "8")), ("signoff", ("flow", "9"))):
            with self.subTest(window=window):
                was = self._reads(args[1])
                self._configure(**{window: self._script("exit 1")})
                got = self._pdca(*args)
                self.assertFalse(self._ran(), f"the {window} was started unrecorded")
                self.assertIn("could not be recorded", got.stderr)
                self.assertIn(RECORDS, got.stderr)
                self.assertEqual(self._reads(args[1]), was)

    def test_a_batch_signs_off_the_bundles_it_can_record(self) -> None:
        self._configure()
        for i in ("7", "8"):
            self._bundle(i, target="")
            self.assertEqual(self._pdca("run", i).returncode, 0)
        self._configure(signoff=self._script(waits=True))
        self._killed("flow", "7")                        # so its lock file is known
        self.assertTrue(self._records(), "no window was open")
        for p in sorted((self.results / RECORDS).iterdir()):
            p.unlink()
            if p.suffix == ".lock":
                p.mkdir()                                # and cannot be opened from now on
        self._configure(signoff=self._script(
            _plants(self.results / "issue_8", {"signoff-decision": "discontinue\n"})
            + _plants(self.results / "issue_7", {"signoff-decision": "discontinue\n"})),
            driver="max_passes = 2\n")
        got = self._pdca("flow", "7", "8")
        self.assertEqual(self._reads("8"), state.DISCONTINUED, got.stderr)
        said = [ln for ln in got.stderr.splitlines() if "issue_7 — not offered" in ln]
        self.assertEqual(len(said), 1, got.stderr)
        self.assertIn(RECORDS, said[0])

    @unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
    def test_a_leftover_record_that_cannot_be_removed_stops_the_command(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(waits=True))
        self._killed("gates", "7")
        self._configure(row=self._script())
        at = self.results / RECORDS
        self.assertTrue(at.is_dir(), "no window was open")
        os.chmod(at, 0o500)
        self.addCleanup(os.chmod, at, 0o755)
        before = _tree(d)
        for args in (("run", "7"), ("gates", "7"), ("flow", "7")):
            with self.subTest(command=args[0]):
                got = self._pdca(*args)
                self.assertNotEqual(got.returncode, 0, got.stderr)
                self.assertIn(str(self._records()[0]), got.stderr)
                self.assertFalse(self._ran())
                self.assertEqual((_tree(d), self._reads()), (before, state.BUILT))

    def test_the_render_ignores_the_records_and_none_is_inside_a_bundle(self) -> None:
        ignore = next((p for n in (".gitignore", ".gitignore.jinja")
                       if (p := Path(__file__).resolve().parent.parent / n).is_file()
                       and ".drive-claims" in p.read_text(encoding="utf-8")), None)
        if ignore is None:
            self.skipTest("needs the render's .gitignore")
        d = self._held_bundle()
        left = [p for p in self.root.rglob("*") if RECORDS in p.parts and p.is_file()]
        self.assertTrue(left)
        self.assertFalse([p for p in left if p.is_relative_to(d)])
        repo = self.tmp / "ignore-check"
        sp.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
        shutil.copyfile(ignore, repo / ".gitignore")
        for p in left:
            rel = p.relative_to(self.root).as_posix()
            probe = sp.run(["git", "-C", str(repo), "check-ignore", "-q", "--no-index", rel])
            self.assertEqual(probe.returncode, 0, f"{rel} is not ignored by {ignore.name}")


if __name__ == "__main__":
    unittest.main()

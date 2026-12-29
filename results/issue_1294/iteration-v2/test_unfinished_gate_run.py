"""A gate run that dies half-way holds its bundle (issue #1294; stdlib unittest).

A bundle's state is its files, and the rows of a gate run can write them. The driver compares
the bundle before and after the rows, in memory. Killed in between, it left nothing to say that
a comparison was owed, so the next command read what a row had planted as state: a forged accept
read COMPLETE. Here the driver is a process of its own, the real CLI over a real `pdca.toml`,
and it is really killed (SIGKILL) while a row is still running. Every question is then asked in
a new process:

  (a) what a row planted is not believed, nor in a re-run at CHECKED or a settled round, and no
      command up to the accept drives the bundle or changes it;
  (b) with nothing planted the bundle reads and resumes as before, and once a command has driven
      it on no record is left to take its own files for a row's;
  (c) a change the driver saw and could not undo holds the bundle for the next process too;
  (d) a bundle that cannot be read is held, and keeps its record;
  (e) the line names every file that differs;
  (f) putting the files right, or deleting the record, releases it;
  (g) a run that ends normally leaves no record, and a live window is no hold;
  (h) a row may outlive the dead driver, so a command that refuses, fails or finds nothing to do
      leaves the record, which shows what is written next. It takes the operator's own edit for
      a row's as well, so they are told: before it where a command sends them to make one, and
      in the line of a bundle that is held.

Offline: `sh` scripts as the row and the leaves, stub leaves for the rest, a local git target,
no model. Only modules that exist without the change are imported (the drivers below that need
the new one import it themselves), and the record is named by its literal path, so without the
change these fail on their own assertions, not on load.

Run from the template root:  PYTHONPATH=src python -m unittest tests.test_unfinished_gate_run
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
from unittest import mock

import pdca_harness
from pdca_harness import (assemble, autoiterate, drive_claim, flow, gates, hold, signoff,
                          state)
from pdca_harness.config import Config

#: Where the records are, spelled out: the render's ignore rule and the docs name it too.
RECORDS = ".unfinished-beats"
TEST_FILE = "tests/test_x.py"
PATCH = "--- a/f\n+++ b/f\n@@ -1 +1 @@\n-base\n+fixed\n"
FORGED_PATCH = "--- a/f\n+++ b/f\n@@ -1 +1 @@\n-base\n+forged\n"
GATES_PASS = json.dumps({"overall": "pass", "rows": []})
ACCEPTED = "# Summary\n\n## 9. Check sign-off\n- Outcome: accepted\n- By / date: x\n"
#: What a row plants to have its bundle read as accepted.
FORGED = {"check-gates.json": GATES_PASS, "SUMMARY.md": ACCEPTED}
#: What a Plan session writes that briefs an issue, or revises its brief.
BRIEF = "- **Slug:** again\n- **Success criterion:** y\n- **Test file:** x\n"
#: What a builder that does its work leaves in its output directory.
BUILDS = (f'printf %s {shlex.quote(PATCH)} > "$PDCA_DO_OUTPUT/patch.diff"\n'
          'echo why > "$PDCA_DO_OUTPUT/build-notes.md"\n')
#: Over the caps of what the driver holds to put back: changed, it is seen and stays changed.
BIG = json.dumps({"x": "y" * (1 << 20)})
#: How long a child may take before the test gives up on it, in seconds.
PATIENCE = 90
_ROOT = hasattr(os, "geteuid") and os.geteuid() == 0

#: The flow over issue 7 alone, a batch of one aside; it prints the state it ends in.
SINGLE = ("from pdca_harness import flow; from pdca_harness.config import Config; "
          "print(flow.flow(Config.load(), '7', do_publish=False))")

#: `pdca`, with Ctrl-C as a terminal gives it, whatever this suite was started from.
INTERRUPTIBLE = ("import signal, sys; from pdca_harness import cli; "
                 "signal.signal(signal.SIGINT, signal.default_int_handler); "
                 "sys.exit(cli.main(sys.argv[1:]))")

#: `pdca`, but between its look at a record that it settles and what it then does with it, all
#: happens that the test does until it makes the mark `closed`.
SETTLES_LATE = """
import os, sys, time
from pathlib import Path
from pdca_harness import cli, unfinished
marks, inside = Path(os.environ["TEST_MARKS"]), []
look, settle = unfinished.found, unfinished.settle

def found(d):
    held = look(d)
    if inside and not (marks / "asked").exists():
        (marks / "asked").touch()
        while not (marks / "closed").exists():
            time.sleep(0.02)
    return held

def settling(d, **kw):
    inside.append(d)
    try:
        return settle(d, **kw)
    finally:
        inside.pop()

unfinished.found, unfinished.settle = found, settling
sys.exit(cli.main(sys.argv[1:]))
"""

#: The same, between its look at a record that its own is to replace and the lock it takes then.
REPLACES_LATE = """
import os, sys, time
from pathlib import Path
from pdca_harness import cli, unfinished
marks, look = Path(os.environ["TEST_MARKS"]), unfinished._leftover

def _leftover(at, record, *then):
    left = look(at, record, *then)
    if not then:
        (marks / "asked").touch()
        while not (marks / "closed").exists():
            time.sleep(0.02)
    return left

unfinished._leftover = _leftover
sys.exit(cli.main(sys.argv[1:]))
"""

#: `pdca`, but as it compares a bundle with its record, another run settles that one and writes.
SETTLED_MEANWHILE = """
import sys
from pdca_harness import cli, unfinished
compare = unfinished._compare

def _compare(at, rec):
    for record in (at.parent / ".unfinished-beats").glob("*.json"):
        record.unlink()
        (at / "check-gates.json").write_text('{"overall": "pass", "rows": []}')
    return compare(at, rec)

unfinished._compare = _compare
sys.exit(cli.main(sys.argv[1:]))
"""

#: `pdca`, but whenever it reads a record that has been written again since it last did.
RECORD_NEVER_STANDS = """
import json, sys
from pdca_harness import cli, unfinished
read, reads = unfinished._read, []

def _read(record):
    raw = read(record)
    if raw is not None:
        reads.append(raw)
        record.write_text(json.dumps({**json.loads(raw), "token": str(len(reads))}))
    return read(record)

unfinished._read = _read
sys.exit(cli.main(sys.argv[1:]))
"""

#: `pdca`, but one step of its look at a record has a fault of its own.
FAULTY_LOOK = """
import sys
from pdca_harness import cli, unfinished

def fault(*args, **kw):
    raise TypeError("a fault")

setattr(unfinished, "{step}", fault)
sys.exit(cli.main(sys.argv[1:]))
"""

#: `pdca`, but as C6 has read §6, a row that outlived its driver writes to the bundle.
WRITTEN_MEANWHILE = """
import sys
from pdca_harness import cli, flow
read = flow.accept_blockers

def accept_blockers(d):
    rows = read(d)
    (d / "patch.diff").write_text("planted")
    return rows

flow.accept_blockers = accept_blockers
sys.exit(cli.main(sys.argv[1:]))
"""


def _plants(d: Path, files: dict[str, str]) -> str:
    """Shell commands that write ``files`` into bundle ``d``."""
    return "".join(f"mkdir -p {shlex.quote(str((d / n).parent))}\n"
                   f"printf %s {shlex.quote(text)} > {shlex.quote(str(d / n))}\n"
                   for n, text in files.items())


def _write(d: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        (d / name).write_text(text, encoding="utf-8")


def _tick(d: Path) -> None:
    """Clear §6 of bundle ``d``, as the operator does before an accept."""
    summary = d / "SUMMARY.md"
    text = summary.read_text(encoding="utf-8")
    summary.write_text(text.replace("- [ ]", "- [x]"), encoding="utf-8")


def _tree(d: Path) -> dict[str, bytes | None]:
    return {p.relative_to(d).as_posix(): p.read_bytes() if p.is_file() else None
            for p in sorted(d.rglob("*"))}


@unittest.skipUnless(os.name == "posix" and shutil.which("sh") and shutil.which("git"),
                     "needs a POSIX host with sh and git")
class _Case(unittest.TestCase):
    """An instance with a real `pdca.toml`, beside a local git target."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.root = self.tmp / "instance"
        self.out = self.tmp / "out"       # outside every bundle: the scripts and their marks
        self.bin = self.tmp / "bin"       # first on the driver's PATH: what `_git` puts there
        for p in (self.root / "results", self.out, self.bin):
            p.mkdir(parents=True)
        self.results = self.root / "results"
        self.primary = self.tmp / "checkout"
        self.origin = self.tmp / "origin.git"
        sp.run(["git", "init", "-q", "--bare", str(self.origin)], check=True)
        sp.run(["git", "clone", "-q", str(self.origin), str(self.primary)], check=True,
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
    def _script(self, body: str = "", *, waits: bool = False, after: str = "") -> str:
        """A script for a process the driver starts: it notes which one it is and does ``body``.
        When it ``waits``, it then says so, stays until the test lets it go, driver or no
        driver (but not for good), and does ``after``."""
        self.scripts += 1
        path = self.out / f"script-{self.scripts}.sh"
        q = shlex.quote(str(self.out))
        hold = (f": > {q}/ready\nn=0\n"
                f"while [ ! -e {q}/go ] && [ $((n += 1)) -lt 9000 ]; do sleep 0.02; done\n"
                f"{after}\n: > {q}/done\n" if waits else "")
        path.write_text(f"echo $$ >> {q}/ran\n{body}\n{hold}", encoding="utf-8")
        return str(path)

    def _git(self, does: str) -> None:
        """A `git` on the driver's PATH, before the host's own, that first does ``does``."""
        (self.bin / "git").write_text(
            f'#!/bin/sh\n{does}\nexec {shlex.quote(shutil.which("git"))} "$@"\n',
            encoding="utf-8")
        (self.bin / "git").chmod(0o755)

    def _git_lets_go(self) -> None:
        """At the driver's first `git` command, the script that waits goes on and ends, before
        git does anything."""
        q = shlex.quote(str(self.out))
        self._git(f"if mkdir {q}/once 2>/dev/null; then : > {q}/go; "
                  f"while [ ! -e {q}/done ]; do sleep 0.02; done; fi")

    def _configure(self, *, row: str | None = None, settled: bool = False,
                   driver: str = "", extra: str = "", **leaf: str) -> None:
        """`pdca.toml`: ``row`` runs as the one gate, and ``planner`` / ``builder`` / ``sizer`` /
        ``signoff`` each as that leaf, every other leaf a stub. ``extra`` goes in as it is."""
        text = ['[publisher]\nbase_remote = "origin"',
                '[publisher.checkouts]\n"org/repo" = ' + json.dumps(str(self.primary)),
                "[driver]\n" + driver + ('size_guard = "warn"\n' if "sizer" in leaf else "")]
        if row is not None:
            text.append('[[gates.checks]]\nid = "T3-row"\ntier = "T3"\nlabel = "row"\n'
                        'scope = "bundle"\ngating = true\ncmd = '
                        + json.dumps(f"sh {shlex.quote(row)}")
                        + ('\nrounds = "settled"' if settled else ""))
        for name, script in leaf.items():
            text.append(f'[leaves.{name}]\nmode = "command"\nfamily = "generic"\n'
                        f'argv = ["sh", {json.dumps(script)}]'
                        + ("\ninteractive = true" if name == "signoff" else ""))
        (self.root / "pdca.toml").write_text("\n\n".join([*text, extra]) + "\n",
                                             encoding="utf-8")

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
            _write(d, {"build-notes.md": "why\n", "patch.diff": PATCH})
        return d

    def _reach(self, want: str, iid: str = "7", **kw) -> Path:
        """Bundle ``iid`` in state ``want``, driven there with stub leaves and no gate row."""
        self._configure()
        d = self._bundle(iid, built=want != state.PLANNED, **kw)
        signs = {state.ITERATE_DO: "iterate-do", state.ITERATE_PLAN: "iterate-plan",
                 state.DISCONTINUED: "discontinue"}.get(want)
        by = {state.CHECKED: ("gates",), state.AWAITING_SIGNOFF: ("run",),
              state.COMPLETE: ("flow", "--no-publish")}.get(want, ("run",) if signs else None)
        if by:
            self._pdca(by[0], iid, *by[1:])
        if signs:
            signoff.record(d / "SUMMARY.md", action=signs, by="t", date="2026-01-01")
        self.assertEqual(self._reads(iid), want)
        return d

    def _clean_leftover(self, want: str, files: dict[str, str] | None = None, **kw) -> Path:
        """:meth:`_reach`, then ``files`` written by hand, and then the record of a killed gate
        run that changed nothing."""
        d = self._reach(want, **kw)
        _write(d, files or {})
        self._configure(row=self._script(waits=True))
        self._killed("gates", "7")
        self.assertEqual(self._reads(), want)
        self.assertEqual(len(self._records()), 1, "no window was open")
        self._configure()
        return d

    def _afresh(self) -> None:
        """For the next subtest: nothing under the bundle root, on the PATH or marked."""
        for p in (*self.results.iterdir(), *self.bin.iterdir()):
            shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()
        self._clear()

    # -- the driver, as a process ----------------------------------------------------------
    def _env(self) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith("PDCA_")}
        return {**env, "PDCA_NO_INHIBIT": "1", "TEST_MARKS": str(self.out),
                "PATH": f"{self.bin}{os.pathsep}{env.get('PATH', os.defpath)}",
                "PYTHONPATH": str(Path(pdca_harness.__file__).resolve().parent.parent)}

    def _pdca(self, *args: str, code: str = "") -> sp.CompletedProcess:
        """One command, in a process of its own, run by ``code`` when that is given."""
        argv = ["-c", code] if code else ["-m", "pdca_harness.cli"]
        return sp.run([sys.executable, *argv, *args], cwd=self.root, env=self._env(),
                      stdin=sp.DEVNULL, capture_output=True, text=True, timeout=PATIENCE)

    def _reads(self, iid: str = "7") -> str:
        """The state a new process reads."""
        got = self._pdca("status", iid)
        self.assertEqual(got.returncode, 0, got.stderr)
        return got.stdout.split("\t")[0]

    def _start(self, *args: str, code: str = "", log: str = "stderr") -> sp.Popen:
        """:meth:`_pdca`, not waited for: what it prints goes into ``log``."""
        argv = ["-c", code] if code else ["-m", "pdca_harness.cli"]
        with open(self.out / log, "wb") as out:
            child = sp.Popen([sys.executable, *argv, *args], cwd=self.root, env=self._env(),
                             stdin=sp.DEVNULL, stdout=out, stderr=out)
        self.addCleanup(self._reap, child)
        return child

    @contextlib.contextmanager
    def _live(self, *args: str, code: str = ""):
        """The driver running ``args``, stopped where the script it started waits. On the way
        out the script is let go and the driver awaited."""
        child = self._start(*args, code=code)
        self._until("ready", child)
        try:
            yield child
        finally:
            (self.out / "go").touch()
            child.wait(PATIENCE)

    @contextlib.contextmanager
    def _orphaned(self, *args: str, code: str = ""):
        """Run ``args``, and kill the driver for real while the script it started still runs.
        In here that script is still waiting; on the way out it goes on, and ends."""
        child = self._start(*args, code=code)
        self._until("ready", child)
        child.send_signal(signal.SIGKILL)
        self.assertEqual(child.wait(PATIENCE), -signal.SIGKILL)
        try:
            yield
        finally:
            (self.out / "go").touch()
            self._until("done")          # so it was running until now
            self._clear()

    def _killed(self, *args: str, code: str = "") -> None:
        """:meth:`_orphaned`, with nothing asked before the script has ended too."""
        with self._orphaned(*args, code=code):
            pass

    def _over(self) -> None:
        """Let the script that waits go on, unless the driver ended it, and wait until it is
        over."""
        (self.out / "go").touch()
        pid = int((self.out / "ran").read_text(encoding="utf-8").split()[-1])
        end = time.monotonic() + PATIENCE
        with contextlib.suppress(ProcessLookupError):
            while not (self.out / "done").exists() and time.monotonic() < end:
                os.kill(pid, 0)
                time.sleep(0.02)
        self._clear()

    def _clear(self) -> None:
        for name in ("ready", "go", "done", "ran", "once", "asked", "closed"):
            mark = self.out / name
            mark.rmdir() if mark.is_dir() else mark.unlink(missing_ok=True)

    def _until(self, mark: str, child: sp.Popen | None = None, log: str = "stderr") -> None:
        end = time.monotonic() + PATIENCE
        while not (self.out / mark).exists():
            if time.monotonic() > end or (child is not None and child.poll() is not None):
                self.fail(f"no `{mark}`: {self._stderr(log)}")
            time.sleep(0.02)

    def _stderr(self, log: str = "stderr") -> str:
        return (self.out / log).read_text(encoding="utf-8", errors="replace")

    @staticmethod
    def _reap(child: sp.Popen) -> None:
        if child.poll() is None:
            child.kill()
        child.wait()

    def _let_go(self) -> None:
        if (self.out / "ready").exists() and not (self.out / "done").exists():
            (self.out / "go").touch()
            self._until("done")

    # -- what there is to see --------------------------------------------------------------
    def _records(self) -> list[Path]:
        return sorted((self.results / RECORDS).glob("*.json"))

    def _record(self) -> Path:
        """The one record there is."""
        found = self._records()
        self.assertEqual(len(found), 1, "want one record")
        return found[0]

    def _ran(self) -> bool:
        """Whether a script the driver starts has run since the last kill."""
        return (self.out / "ran").exists()

    def _pushed(self) -> list[str]:
        """Every branch at the origin."""
        return sp.run(["git", "-C", str(self.origin), "for-each-ref",
                       "--format=%(refname:lstrip=2)", "refs/heads"],
                      check=True, capture_output=True, text=True).stdout.split()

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
        for planted in (FORGED, {"SUMMARY.md": ACCEPTED}):
            with self.subTest(planted=[*planted]):
                self._afresh()
                d = self._bundle(built=True)
                self._configure(row=self._script(_plants(d, planted), waits=True))
                self._killed("gates", "7")
                self.assertEqual(set(planted) - set(os.listdir(d)), set(),
                                 "the fixture planted nothing")
                self._assert_held(d, *planted)
                self._assert_held(d, *planted, by=("gates",))

    def test_nor_an_accept_planted_in_a_re_run_beside_the_record_of_the_first(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script())
        self.assertEqual(self._pdca("gates", "7").returncode, 0)
        self.assertEqual(self._reads(), state.CHECKED)
        self._configure(row=self._script(_plants(d, {"SUMMARY.md": ACCEPTED}), waits=True))
        self._killed("gates", "7")
        line = self._assert_held(d, "SUMMARY.md")
        self.assertNotIn("check-gates.json", line)     # the driver's own, as it was

    def _killed_while_settling(self, body: str = "") -> Path:
        """A bundle whose driver died while a row its Check had put off ran, and did ``body``."""
        d = self._bundle(built=True)
        self._configure(row=self._script(), settled=True)
        cfg = Config.load(self.root)
        with contextlib.redirect_stderr(io.StringIO()):
            gates.run_gates(d, cfg, defer_settled=True)
        self.assertFalse(self._ran(), "the fixture owes no row")
        self._configure(row=self._script(body, waits=True), settled=True)
        self._killed("run", "7")
        self._configure(row=self._script(), settled=True)
        return d

    def test_nor_one_planted_while_an_owed_row_of_a_settled_round_ran(self) -> None:
        d = self._killed_while_settling(
            _plants(self.results / "issue_7", {"SUMMARY.md": ACCEPTED}))
        self._assert_held(d, "SUMMARY.md")

    def _assert_settles(self, d: Path, *, row_runs: bool) -> None:
        """`pdca run` finishes the settled round a killed driver left in ``d``."""
        self.assertEqual((self._reads(), len(self._records())), (state.AWAITING_SIGNOFF, 1))
        self.assertTrue(gates.unsettled(d), "the fixture owes no settled round")
        got = self._pdca("run", "7")
        self.assertEqual((got.returncode, self._reads()), (0, state.AWAITING_SIGNOFF), got.stderr)
        self.assertEqual((self._ran(), gates.unsettled(d), self._records()),
                         (row_runs, False, []), got.stderr)

    def test_a_settled_round_in_which_nothing_was_planted_is_run_again(self) -> None:
        self._assert_settles(self._killed_while_settling(), row_runs=True)

    def test_so_is_one_whose_rows_have_no_tree_any_more_or_were_being_re_run(self) -> None:
        d = self._killed_while_settling()
        self.primary.rename(self.tmp / "aside")
        self._assert_settles(d, row_runs=False)          # each is recorded as not run
        (self.tmp / "aside").rename(self.primary)
        self._configure(row=self._script(waits=True), settled=True)
        self._killed("gates", "7")                       # it had marked SUMMARY.md out of date
        self._configure(row=self._script(), settled=True)
        self._assert_settles(d, row_runs=False)          # assembled from the rows on record

    def test_no_command_drives_it_and_status_shows_it(self) -> None:
        d = self._held_bundle(brief="- **Depends on:** 99\n")
        listed = self._pdca("status")                    # nor what its files say of it besides
        self.assertRegex(listed.stdout, rf"(?m)^{state.HELD} +issue_7$")
        before = _tree(d)
        for args in (("run",), ("gates",), ("flow",), ("flow", "--no-publish"),
                     ("signoff", "--accept"), ("signoff", "--iterate-do"),
                     ("signoff", "--iterate-plan"), ("signoff", "--discontinue")):
            with self.subTest(command=" ".join(args)):
                got = self._pdca(args[0], "7", *args[1:])
                self.assertNotEqual(got.returncode, 0, got.stderr)
                said = [ln for ln in got.stderr.splitlines() if "issue_7" in ln]
                self.assertEqual(len(said), 1, got.stderr)
                for name in (*(json.dumps(n) for n in FORGED), json.dumps(str(self._record())),
                             "right by hand", "delete"):
                    self.assertIn(name, said[0])
                self.assertFalse(self._ran())
                self.assertEqual((_tree(d), self._pushed()), (before, ["main"]))
        got = self._pdca(code=SINGLE)
        self.assertEqual((got.stdout.strip(), got.stderr.count("issue_7 is held"), _tree(d)),
                         (state.HELD, 1, before), got.stderr)

    def test_a_batch_leaves_it_and_drives_the_others(self) -> None:
        d = self._held_bundle()
        self._bundle("8", target="")
        self._configure()
        before = _tree(d)
        got = self._pdca("flow", "--from-csv", "none.csv", "--no-publish")
        self.assertEqual(got.stderr.count("issue_7 is held"), 1, got.stderr)
        self.assertEqual((self._reads("7"), self._reads("8"), _tree(d)),
                         (state.HELD, state.COMPLETE, before), got.stderr)

    def test_every_file_is_named_however_many_there_are(self) -> None:
        """(e) Each one is to be put right, and an accept waiting in one is not to be missed."""
        planted = {**FORGED, "signoff-decision": "accept\n",
                   **{f"check-advisory-{n:02}.md": "fine\n" for n in range(30)}}
        d = self._bundle(built=True)
        self._configure(row=self._script(_plants(d, planted), waits=True))
        self._killed("gates", "7")
        self._assert_held(d, *planted)

    def test_a_bundle_the_row_swapped_for_a_link_is_held(self) -> None:
        for how in ("killed", "refused"):
            with self.subTest(the_run_was=how):
                self._afresh()
                d = self._bundle(built=True)
                there, q = self.out / f"moved-{how}", shlex.quote(str(d))
                swaps = f"mv {q} {shlex.quote(str(there))}; ln -s {shlex.quote(str(there))} {q}"
                self._configure(row=self._script(swaps, waits=how == "killed"))
                if how == "killed":
                    self._killed("gates", "7")
                else:                                    # the driver saw it, and left it so
                    self.assertEqual(self._pdca("gates", "7").returncode, 1)
                    self._clear()
                self.assertTrue(d.is_symlink(), "the fixture swapped nothing")
                line = self._assert_held(d)
                self.assertIn("the bundle itself", line)     # each file in it is as it was
                d.unlink()
                there.rename(d)
                self.assertEqual(self._reads(), state.BUILT)


@unittest.skipIf(_ROOT, "root reads a directory whatever its mode")
class UnreadableIsNotAbsent(_Case):
    """(d) What cannot be looked at is not gone, so no command takes the record away for it."""

    def test_an_accept_in_a_bundle_that_the_row_shut(self) -> None:
        d = self._bundle(built=True)
        self.addCleanup(lambda: d.is_dir() and d.chmod(0o755))
        self._configure(row=self._script(_plants(d, {"SUMMARY.md": ACCEPTED})
                                         + f"chmod 000 {shlex.quote(str(d))}", waits=True))
        self._killed("gates", "7")
        self._configure(row=self._script())
        shut = self._reads()
        got = self._pdca("flow", "7", "--no-publish")
        d.chmod(0o755)
        self._assert_held(d, "SUMMARY.md")
        self.assertEqual((shut, got.returncode), (state.HELD, 1), got.stderr)
        self.assertRegex(got.stderr, "flow: issue_7 is held — .* cannot be told")
        self.assertFalse(self._ran())

    def test_one_that_was_left_alone_reads_as_its_files_say_once_it_is_opened(self) -> None:
        d = self._clean_leftover(state.BUILT)
        self.addCleanup(lambda: d.is_dir() and d.chmod(0o755))
        d.chmod(0)
        self.assertEqual(self._reads(), state.HELD)
        self.assertEqual(self._pdca("run", "7").returncode, 1)
        d.chmod(0o755)
        self.assertEqual((self._reads(), len(self._records())), (state.BUILT, 1))

    def test_nor_is_one_in_a_bundle_root_that_is_shut(self) -> None:
        for shut in (self.results, self.results / RECORDS):
            with self.subTest(shut=shut.name):
                self._afresh()
                d = self._held_bundle()
                self._record()
                self.addCleanup(lambda p=shut: p.is_dir() and p.chmod(0o755))
                shut.chmod(0)
                reads, got = self._reads(), self._pdca("gates", "7")
                shut.chmod(0o755)
                self.assertEqual(reads, state.HELD)
                self.assertNotEqual(got.returncode, 0)
                self._assert_held(d, *FORGED)

    def test_nor_does_a_csv_batch_plan_beside_records_it_cannot_read(self) -> None:
        """Whatever its planner wrote would be held, and every other bundle there is."""
        d, records = self._held_bundle(), self._record().parent
        self.addCleanup(lambda: records.is_dir() and records.chmod(0o755))
        self._configure(planner=self._script())
        records.chmod(0)
        got = self._pdca("flow", "--from-csv", "x.csv")
        records.chmod(0o755)
        self.assertEqual((got.returncode, self._ran()), (1, False), got.stderr)
        said = [ln for ln in got.stderr.splitlines() if json.dumps(str(records)) in ln]
        self.assertEqual(len(said), 1, got.stderr)
        self.assertIn("no session was started", said[0])
        self._assert_held(d, *FORGED)

    def test_nor_is_an_archived_one_when_only_the_archive_is_shut(self) -> None:
        d = self.results / "completed" / "issue_7"
        d.parent.mkdir()
        self._bundle(built=True, target="").rename(d)
        self.addCleanup(lambda: d.parent.is_dir() and d.parent.chmod(0o755))
        head = "from pathlib import Path; from pdca_harness import gates, state; "
        at = "Path('results/completed/issue_7')"
        asks = f"{head}print(state.state({at}))"
        self._configure(row=self._script(_plants(d, FORGED), waits=True))
        self._killed(code=f"{head}from pdca_harness.config import Config; "
                          f"gates.run_gates({at}, Config.load())")
        for mode in (0o755, 0):
            with self.subTest(mode=oct(mode)):
                d.parent.chmod(mode)                 # the records are beside it, and open
                got = self._pdca(code=asks)
                self.assertEqual(got.stdout.strip(), state.HELD, got.stderr)

    def test_one_that_a_live_run_could_not_list_either_stays_held_until_it_can(self) -> None:
        d = self._bundle(built=True)
        self.addCleanup(lambda: d.is_dir() and d.chmod(0o755))
        self._configure(row=self._script(_plants(d, FORGED) + f"chmod 000 {shlex.quote(str(d))}"))
        got = self._pdca("gates", "7")
        self.assertEqual((got.returncode, self._reads()), (1, state.HELD), got.stderr)
        self.assertIn(json.dumps(str(self._record())), got.stderr)
        d.chmod(0o755)                                   # the driver took the plants out itself
        self.assertEqual(self._reads(), state.BUILT)


class NothingPlanted(_Case):
    """(b) A killed gate run that changed nothing is what any crash is: re-run and go on."""

    def test_each_command_goes_on_and_takes_its_own_files_for_no_row_s(self) -> None:
        accept = {"signoff-decision": "accept\n"}
        for was, args, reads, files in (
                (state.PLANNED, ("run", "7"), state.AWAITING_SIGNOFF, {}),
                (state.PLANNED, ("flow", "7", "--no-publish"), state.COMPLETE, {}),
                (state.BUILT, ("gates", "7"), state.CHECKED, {}),
                (state.BUILT, ("run", "7"), state.AWAITING_SIGNOFF, {}),
                (state.BUILT, ("flow", "7", "--no-publish"), state.COMPLETE,
                 {"stack-base": "main\n"}),        # an earlier run's, which this one clears
                (state.CHECKED, ("run", "7"), state.AWAITING_SIGNOFF, {}),
                (state.AWAITING_SIGNOFF, ("flow", "7", "--no-publish"), state.COMPLETE, {}),
                (state.AWAITING_SIGNOFF, ("flow", "7", "--no-publish"), state.COMPLETE, accept),
                (state.AWAITING_SIGNOFF, ("flow", "7", "--no-publish"), state.COMPLETE,
                 {**accept, "SUMMARY.md": "# no §9\n"}),
                (state.AWAITING_SIGNOFF, ("signoff", "7", "--iterate-do"), state.AWAITING_SIGNOFF,
                 {}),
                (state.AWAITING_SIGNOFF, ("signoff", "7", "--iterate-plan"), state.UNPLANNED, {}),
                (state.AWAITING_SIGNOFF, ("signoff", "7", "--discontinue"), state.DISCONTINUED,
                 {})):
            with self.subTest(command=" ".join(args), was=was, files=[*files]):
                self._afresh()
                d = self._clean_leftover(was, files)
                before, got = _tree(d), self._pdca(*args)
                self.assertNotIn("Traceback", got.stderr)
                self.assertNotIn("is held", got.stderr)
                self.assertNotEqual(_tree(d), before, f"it wrote nothing: {got.stderr}")
                self.assertEqual(self._records(), [], got.stderr)
                self.assertEqual(self._reads(), reads, got.stderr)

    def test_so_does_every_beat_the_driver_runs_itself(self) -> None:
        notes = {"build-notes.md": "NEEDS-HUMAN external dependency: sometool — x\n"}
        for beat, was, files, tool, reads in (
                ("Do of a close", state.PLANNED, {}, "", state.AWAITING_SIGNOFF),
                ("Check of a close", state.BUILT, {"close-disposition": "duplicate\n"}, "",
                 state.AWAITING_SIGNOFF),
                ("Check with a tool missing", state.BUILT, notes, "false", state.AWAITING_SIGNOFF),
                ("Check with it there", state.BUILT, notes, "true", state.AWAITING_SIGNOFF),
                ("iterate-do", state.ITERATE_DO, {}, "", state.AWAITING_SIGNOFF),
                ("iterate-plan", state.ITERATE_PLAN, {}, "", state.UNPLANNED)):
            with self.subTest(beat=beat):
                self._afresh()
                d = self._clean_leftover(was, files, brief=(
                    "- **Disposition hint:** duplicate\n" if was == state.PLANNED else ""))
                self._configure(driver="dependency_halt = true\n" if tool else "", extra=(
                    f'[[doctor.checks]]\nid = "sometool"\ncmd = "{tool}"\nhint = "x"\n'
                    'level = "WARN"' if tool else ""))
                got = self._pdca("run", "7")
                self.assertEqual((got.returncode, self._reads()), (0, reads), got.stderr)
                self.assertEqual((d / state.DEPENDENCY_ADJUDICATION).exists(), bool(tool))
                self.assertEqual(self._records(), [])

    def test_what_the_do_that_follows_writes_does_not_hold_it(self) -> None:
        """Nor its sizer's pass, however that Do ends: it has no record of its own yet."""
        verdict = json.dumps({"band": "ok", "independent_outcomes": [], "proposed_seams": [],
                              "confidence": "low"})
        for killed in ("", "sizer", "builder"):
            with self.subTest(killed_in_the=killed):
                self._afresh()
                d = self._clean_leftover(state.PLANNED)
                sizes = _plants(d, {"sizing.json": verdict})
                self._configure(sizer=self._script(sizes, waits=killed == "sizer"),
                                builder=self._script(BUILDS, waits=killed == "builder"))
                if killed:
                    self._killed("run", "7")
                    self.assertTrue((d / "sizing.json").exists(), "no sizer ran")
                    self.assertEqual((self._reads(), self._records()), (state.PLANNED, []))
                    self._configure(sizer=self._script(sizes), builder=self._script(BUILDS))
                got = self._pdca("run", "7")
                self.assertTrue(self._ran(), "no builder ran")
                self.assertEqual((got.returncode, self._reads()), (0, state.AWAITING_SIGNOFF),
                                 got.stderr)
                self.assertTrue((d / "sizing.json").exists(), "no sizer ran")
                self.assertEqual(self._records(), [])

    def test_nor_does_what_the_sign_off_session_that_follows_writes(self) -> None:
        for how, code in (("a batch", ""), ("one issue", SINGLE)):
            for killed in (False, True):
                with self.subTest(the_flow_is=how, the_session_was_killed=killed):
                    self._afresh()
                    d = self._clean_leftover(state.AWAITING_SIGNOFF)
                    decides = _plants(d, {"signoff-decision": "discontinue\n"})
                    self._configure(signoff=self._script(decides, waits=killed))
                    args = () if code else ("flow", "7", "--no-publish")
                    if killed:
                        self._killed(*args, code=code)
                        self.assertTrue((d / "signoff-decision").exists(), "no session ran")
                        self.assertEqual((self._reads(), self._records()),
                                         (state.AWAITING_SIGNOFF, []))
                    got = self._pdca(*args, code=code)
                    self.assertEqual((self._reads(), self._records()), (state.DISCONTINUED, []),
                                     got.stderr)

    def test_nor_does_what_the_planner_of_a_csv_batch_writes(self) -> None:
        """It picks its bundles itself, so no command names one that it is going to write: one
        that is there, or one that was removed and is authored again."""
        settled = {"notes.json": json.dumps({"resolved": {"note": "closed as a duplicate"}})}
        for planner in ("revises a brief", "authors a removed one again",
                        "authors one again that was held", "authors one again, its record torn",
                        "briefs one that the tracker settled"):
            with self.subTest(the_planner=planner):
                self._afresh()
                if planner == "authors one again that was held":
                    d = self._held_bundle()
                else:
                    d = self._clean_leftover(state.PLANNED, target="")
                if "again" in planner:
                    shutil.rmtree(d)
                if "torn" in planner:
                    self._record().write_text("{", encoding="utf-8")
                if "tracker" in planner:
                    self._record().unlink()
                    (d / "brief.md").unlink()
                    _write(d, settled)
                    self._configure(row=self._script(waits=True))
                    self._killed("gates", "7")
                    self.assertEqual(self._reads(), state.RESOLVED)
                self._record()
                self._configure(planner=self._script(_plants(d, {"brief.md": BRIEF})))
                got = self._pdca("flow", "--from-csv", "x.csv", "--no-publish")
                self.assertTrue(self._ran(), "no Plan session ran")
                self.assertNotIn("is held", got.stderr)
                want = state.RESOLVED if "tracker" in planner else state.COMPLETE
                self.assertEqual((got.returncode, self._reads(), self._records()), (0, want, []),
                                 got.stderr)
                if want == state.COMPLETE:
                    self.assertEqual((d / "brief.md").read_text(encoding="utf-8"), BRIEF)

    def test_a_check_that_died_before_its_first_record_starts_afresh(self) -> None:
        """What it kept for a row it put off, a copy of the patch, is dropped first (#1040)."""
        how = {"driver": "auto_iterate = true\n", "extra": (
            '[[gates.checks]]\nid = "T3-later"\ntier = "T3"\nlabel = "later"\nscope = "bundle"\n'
            'gating = true\ncmd = "true"\nrounds = "settled"')}
        d = self._bundle(built=True)
        self._configure(row=self._script(waits=True), **how)
        self._killed("flow", "7", "--no-publish")
        self.assertTrue((d / state.SETTLE_PATCH).exists(), "the fixture put no row off")
        self.assertEqual((self._reads(), len(self._records())), (state.BUILT, 1))
        self._configure(row=self._script(), **how)
        got = self._pdca("gates", "7")
        self.assertEqual((got.returncode, self._reads()), (0, state.CHECKED), got.stderr)
        self.assertEqual(((d / state.SETTLE_PATCH).exists(), self._records()), (False, []))

    def test_what_the_driver_writes_on_the_way_to_a_window_does_not_hold_it(self) -> None:
        """Killed once more, after the Check's own first writes and before its rows."""
        d = self._clean_leftover(state.BUILT, {
            "build-notes.md": "NEEDS-HUMAN external dependency: sometool — x\n"})
        self._configure(row=self._script(), driver="dependency_halt = true\n", extra=(
            '[[doctor.checks]]\nid = "sometool"\ncmd = "true"\nhint = "x"\nlevel = "WARN"'))
        q = shlex.quote(str(self.out))
        self._git(f": > {q}/ready; while [ ! -e {q}/go ]; do sleep 0.02; done; : > {q}/done")
        self._killed("run", "7")
        self.assertTrue((d / state.DEPENDENCY_ADJUDICATION).exists(), "the driver wrote nothing")
        self.assertEqual((self._reads(), len(self._records())), (state.BUILT, 1))
        (self.bin / "git").unlink()
        got = self._pdca("run", "7")
        self.assertEqual((got.returncode, self._reads(), self._records()),
                         (0, state.AWAITING_SIGNOFF, []), got.stderr)

    def test_so_does_the_brief_a_run_gives_back_to_a_split_parent(self) -> None:
        d = self._bundle(built=True)
        (d / "iteration-v1").mkdir()
        (d / "brief.md").rename(d / "iteration-v1" / "brief.md")
        _write(d, {"close-disposition": "split\n",
                   "split-lineage.json": json.dumps({"version": 1, "children": ["8"]})})
        self._bundle("8", target="")
        self._configure(row=self._script(waits=True))
        self._killed("gates", "7")
        self.assertEqual((self._reads(), len(self._records())), (state.BUILT, 1))
        self._configure()
        got = self._pdca("flow", "7", "--no-publish")
        self.assertEqual((got.returncode, self._reads()), (0, state.COMPLETE), got.stderr)
        self.assertTrue((d / "brief.md").exists(), "the run wrote no brief")
        self.assertEqual(self._records(), [])

    def test_so_does_what_writes_to_it_deep_in_a_run(self) -> None:
        d = self._clean_leftover(state.AWAITING_SIGNOFF)
        summary, record = d / "SUMMARY.md", self._record()
        signoff.ensure_needs_human_item(summary, "a row")
        summary.write_text(summary.read_text("utf-8").replace("- [ ] a row", "- [x] a row"),
                           encoding="utf-8")
        self.assertEqual(self._records(), [])
        self._configure(row=self._script(waits=True))
        self._killed("gates", "7")
        kept, before = record.read_bytes(), _tree(d)
        todo = assemble.NeedsHumanItem("NEEDS-HUMAN [impl] — x", assemble.IMPL)
        for writes, by in (
                ("a decision to iterate", lambda: autoiterate.write_decision(d, [todo])),
                ("a refused accept", lambda: flow._write_refusal(d, {"refused": "x"})),
                ("a §6 row", lambda: signoff.ensure_needs_human_item(summary, "another row")),
                ("a §6 row again", lambda: signoff.reopen_needs_human_item(summary, "a row"))):
            with self.subTest(writes=writes):
                for p in d.iterdir():
                    if p.is_file() and p.name not in before:
                        p.unlink()
                for name, text in before.items():
                    if text is not None:
                        (d / name).write_bytes(text)
                record.write_bytes(kept)
                self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)
                by()
                self.assertNotEqual(_tree(d), before, "it wrote nothing")
                self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)

    def test_an_accept_that_c6_lets_through_does_so_too(self) -> None:
        d = self._reach(state.AWAITING_SIGNOFF)
        _tick(d)
        self._configure(row=self._script(waits=True))
        self._killed("gates", "7")
        self._record()
        self._configure()
        got = self._pdca("signoff", "7", "--accept", "--no-publish")
        self.assertEqual((got.returncode, self._reads()), (0, state.COMPLETE), got.stderr)
        self.assertEqual(self._records(), [])


class SeenButNotPutBack(_Case):
    """(c) The driver lived and compared, and could not undo all of it."""

    def test_an_entry_over_the_hold_caps_that_a_row_changed(self) -> None:
        for by in ("gates", "flow"):
            with self.subTest(by=by):
                self._afresh()
                d = self._bundle(built=True)
                _write(d, {"notes.json": BIG})
                self._configure(row=self._script(f"echo >> {shlex.quote(str(d / 'notes.json'))}"))
                got = self._pdca(by, "7")
                self.assertEqual(got.returncode, 1)
                refused = [ln for ln in got.stderr.splitlines() if "gate run refused:" in ln]
                self.assertEqual(len(refused), 1, got.stderr)
                self._clear()
                self._assert_held(d, "notes.json")
                self.assertIn(json.dumps(str(self._record())), refused[0])

    def test_a_record_that_the_row_took_away_or_rewrote_is_written_again(self) -> None:
        at = shlex.quote(str(self.results / RECORDS))
        for how, does in (("deleted it", f"rm {at}/*.json"),
                          ("deleted them all", f"rm -r {at}"),
                          ("took the file out of it",
                           f"sed 's/\"notes.json\"/\"x\"/' {at}/*.json > {at}/x; mv {at}/x "
                           f"\"$(ls {at}/*.json)\"")):
            with self.subTest(the_row=how):
                self._afresh()
                d = self._bundle(built=True)
                _write(d, {"notes.json": BIG})
                self._configure(row=self._script(
                    f"echo >> {shlex.quote(str(d / 'notes.json'))}\n{does}"))
                self.assertEqual(self._pdca("gates", "7").returncode, 1)
                self._clear()
                self._assert_held(d, "notes.json")

    @unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
    def test_one_that_cannot_be_written_again_is_not_said_to_hold_anything(self) -> None:
        at = shlex.quote(str(self.results / RECORDS))
        for changes, code, reads in ((True, 1, state.BUILT), (False, 0, state.CHECKED)):
            with self.subTest(the_row_changes_the_bundle=changes):
                self._afresh()
                d = self._bundle(built=True)
                _write(d, {"notes.json": BIG})
                does = f"echo >> {shlex.quote(str(d / 'notes.json'))}\n" if changes else ""
                self._configure(row=self._script(f"{does}rm {at}/*.json; chmod 500 {at}"))
                got = self._pdca("gates", "7")
                self.assertEqual((got.returncode, self._reads()), (code, reads), got.stderr)
                self.assertEqual("could not be written again" in got.stderr, changes, got.stderr)
                self.assertNotIn("Every later command", got.stderr)
                (self.results / RECORDS).chmod(0o755)

    def test_a_bundle_the_row_moved_away_is_not_said_to_be_held(self) -> None:
        d, there = self._bundle(built=True), self.out / "moved"
        self._configure(row=self._script(f"mv {shlex.quote(str(d))} {shlex.quote(str(there))}"))
        got = self._pdca("gates", "7")
        self.assertEqual((got.returncode, self._reads()), (1, state.UNPLANNED), got.stderr)
        self.assertIn("none is held there", got.stderr)
        self.assertNotIn("Every later command", got.stderr)
        self.assertIn(json.dumps(str(self._record())), got.stderr)
        self._clear()
        there.rename(d)                                  # as that line says: this one is not
        self.assertEqual(self._reads(), state.BUILT)
        _write(d, FORGED)
        self._assert_held(d, *FORGED)                    # and another one is

    def test_a_copy_that_the_row_put_in_the_bundle_s_place_keeps_the_record(self) -> None:
        d, there = self._bundle(built=True), self.out / "moved"
        q, to = shlex.quote(str(d)), shlex.quote(str(there))
        self._configure(row=self._script(f"mv {q} {to}; cp -R {to} {q}"))
        got = self._pdca("gates", "7")
        self.assertEqual((got.returncode, self._reads()), (1, state.BUILT), got.stderr)
        self._record()                                   # it holds the same, as things stand
        self._clear()
        _write(d, FORGED)
        self._assert_held(d, *FORGED)

    @unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
    def test_a_run_judged_clean_is_not_called_unfinished_when_only_its_record_stays(self) -> None:
        self._bundle(built=True)
        self._configure(row=self._script(f"chmod 500 {shlex.quote(str(self.results / RECORDS))}"))
        got = self._pdca("gates", "7")
        self.assertTrue((self.results / RECORDS).is_dir(), "no window was recorded")
        (self.results / RECORDS).chmod(0o755)
        self.assertEqual((got.returncode, self._reads()), (1, state.BUILT), got.stderr)
        said = [ln for ln in got.stderr.splitlines() if str(self._record()) in ln]
        self.assertEqual(len(said), 1, got.stderr)
        self.assertIn("was judged, and nothing there is wrong", said[0])
        self.assertIn("Delete that file by hand", said[0])
        for untrue in ("the driver died", "appeared", '"patch.diff"'):
            self.assertNotIn(untrue, said[0])
        self._record().unlink()                          # what it asks for
        self._configure()
        self.assertEqual(self._pdca("run", "7").returncode, 0)
        self.assertEqual((self._reads(), self._records()), (state.AWAITING_SIGNOFF, []))


class WhatOutlivesTheDriver(_Case):
    """(h) After a SIGKILL the row runs on, and can plant what it likes later. Only the record
    can show that, so it stays while nothing is written."""

    def _leave_the_record(self, d: Path, *commands: tuple[str, ...]) -> None:
        """None of ``commands`` takes ``d`` for held by its record, changes it, or takes that
        record away or anything it covers out of it. (A `flow` has it leave out the files that
        say what the bundle is built on, which only the driver writes.)"""
        def records() -> dict[Path, dict]:
            return {r: json.loads(r.read_bytes()) | {"left_out": []} for r in self._records()}

        before, kept = _tree(d), records()
        self.assertEqual(len(kept), 1, "want one record")
        for args in commands:
            with self.subTest(command=" ".join(args)):
                got = self._pdca(*args)
                # Past that line: a refused Do has always left `pdca run` as an exception.
                self.assertNotIn("Traceback", got.stderr.partition("Do refused")[0])
                self.assertNotIn("is held — ", got.stderr)
                self.assertEqual(_tree(d), before, got.stderr)
                self.assertEqual(records(), kept, got.stderr)

    def test_a_command_that_refuses_leaves_the_record(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(waits=True, after=_plants(d, FORGED)))
        with self._orphaned("gates", "7"):
            self._leave_the_record(d, ("status", "7"), ("signoff", "7", "--accept"),
                                   ("signoff", "7", "--iterate-do"),
                                   ("signoff", "7", "--discontinue"))
        self._assert_held(d, *FORGED)

    def test_so_does_one_with_nothing_to_do_and_an_accept_that_c6_refuses(self) -> None:
        for was, args in ((state.AWAITING_SIGNOFF, (("run", "7"), ("signoff", "7", "--accept"))),
                          (state.COMPLETE, (("run", "7"), ("flow", "7", "--no-publish")))):
            with self.subTest(was=was):
                self._afresh()
                d = self._reach(was, target="")
                self._configure(row=self._script(
                    waits=True, after=_plants(d, {"patch.diff": FORGED_PATCH})))
                with self._orphaned("gates", "7"):
                    self._leave_the_record(d, *args)
                self._assert_held(d, "patch.diff")

    def test_so_does_a_csv_batch_for_a_bundle_it_has_no_business_with(self) -> None:
        """A finished one, and one that another live run drives, which settles it itself. (One
        that is held keeps its record too: see `AKilledGateRun`.)"""
        for was, claimed in ((state.COMPLETE, False), (state.DISCONTINUED, False),
                             (state.BUILT, True)):
            with self.subTest(was=was, another_run_drives_it=claimed):
                self._afresh()
                d = self._reach(was, target="")
                self._configure(row=self._script(
                    waits=True, after=_plants(d, {"patch.diff": FORGED_PATCH})))
                with self._orphaned("gates", "7"), drive_claim.run(
                        Config.load(self.root)) as another:
                    if claimed:
                        self.assertIsNone(another.take(d))
                    (self.out / "ran").unlink()
                    self._configure(planner=self._script())
                    self._leave_the_record(d, ("flow", "--from-csv", "x.csv", "--no-publish"))
                    self.assertTrue(self._ran(), "no Plan session ran")
                self._assert_held(d, "patch.diff")

    def test_so_does_one_held_before_do_or_whose_do_is_refused(self) -> None:
        tool = '[[doctor.checks]]\nid = "sometool"\ncmd = "true"\nhint = "x"\nlevel = "WARN"'
        d = self._bundle(brief="- **External dependencies:** `sometool`\n")
        self._configure(row=self._script(waits=True, after=_plants(d, FORGED)), extra=tool)
        with self._orphaned("gates", "7"):
            (self.out / "ran").unlink()
            self._configure(builder=self._script(BUILDS))        # that tool is on no row now
            self._leave_the_record(d, ("run", "7"), ("flow", "7", "--no-publish"))
            self._configure(builder=self._script(BUILDS), extra=tool)
            self.primary.rename(self.tmp / "aside")              # and now no tree to edit
            self._leave_the_record(d, ("run", "7"))
            self.assertFalse(self._ran(), "the fixture let the builder start")
        self._assert_held(d, *FORGED)

    def test_what_is_planted_while_the_next_run_is_set_up_is_seen(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(waits=True, after=_plants(d, FORGED)))
        with self._orphaned("gates", "7"):
            (self.out / "ran").unlink()
            self._configure(row=self._script())
            self._git_lets_go()                          # so once the re-run builds its tree
            got = self._pdca("gates", "7")
            self.assertFalse(self._ran(), "a row was run over what was planted")
        self.assertEqual(got.returncode, 1)
        self.assertIn("no row was run and nothing was recorded: issue_7 is held", got.stderr)
        self._assert_held(d, *FORGED, by=("gates",))     # and not at the intake of that one

    def test_so_is_what_is_planted_right_before_the_driver_assembles(self) -> None:
        d = self._reach(state.CHECKED)
        self._configure(row=self._script(waits=True, after=_plants(d, {"SUMMARY.md": ACCEPTED})))
        with self._orphaned("gates", "7"):
            late = self._start("run", "7", code=SETTLES_LATE, log="late")
            self._until("asked", late, "late")
            (self.out / "go").touch()
            self._until("done")
            (self.out / "closed").touch()
            self.assertEqual(late.wait(PATIENCE), 1, self._stderr("late"))
            self.assertEqual(self._stderr("late").count("issue_7 is held"), 1,
                             self._stderr("late"))
        self._assert_held(d, "SUMMARY.md")

    def test_a_window_of_which_only_one_record_is_written_is_undone(self) -> None:
        """A bundle that is a link to another one answers for that one's record too. The row is
        not run then, and what the dead run's row writes yet is still seen in both."""
        d = self.results / "issue_7"
        d.symlink_to(self._bundle("70", built=True).name)
        self._configure(row=self._script(waits=True, after=_plants(d, FORGED)))
        with self._orphaned("gates", "7"):
            (self.out / "ran").unlink()
            tokens = [json.loads(r.read_bytes())["token"] for r in self._records()]
            self.assertEqual(len(tokens), 2)
            lock = shlex.quote(str(next((self.results / RECORDS).glob("issue_70-*.lock"))))
            # Once the re-run builds its tree, the second of the two can be written no more.
            self._git(f"[ -d {lock} ] || {{ rm {lock} && mkdir {lock}; }}")
            got = self._pdca("gates", "7")
            self.assertIn("could not be recorded", got.stderr)
            self.assertEqual((got.returncode, self._ran()), (1, False), got.stderr)
            self.assertEqual([json.loads(r.read_bytes())["token"] for r in self._records()], tokens)
        self.assertEqual((self._reads("7"), self._reads("70")), (state.HELD, state.HELD))

    def test_a_window_that_closes_while_a_command_settles_it_still_holds(self) -> None:
        """While another run has its window open the bundle is not held, so a command goes on to
        remove what record there is. That window can close, with something left, in between."""
        for how in ("refused", "killed"):
            with self.subTest(the_other_run_was=how):
                self._afresh()
                d = self._reach(state.AWAITING_SIGNOFF)
                _write(d, {"notes.json": BIG})
                self._configure(row=self._script(
                    waits=True, after=f"echo >> {shlex.quote(str(d / 'notes.json'))}"))
                run = self._start("gates", "7")
                self._until("ready", run)
                late = self._start("signoff", "7", "--discontinue", code=SETTLES_LATE, log="late")
                self._until("asked", late, "late")
                if how == "killed":
                    run.send_signal(signal.SIGKILL)
                (self.out / "go").touch()
                self.assertEqual(run.wait(PATIENCE), 1 if how == "refused" else -signal.SIGKILL)
                self._until("done")
                before = _tree(d)
                (self.out / "closed").touch()
                self.assertEqual(late.wait(PATIENCE), 1, self._stderr("late"))
                self.assertIn("issue_7 is held", self._stderr("late"))
                self.assertEqual(_tree(d), before, "a held bundle was written to")
                self._clear()
                self._assert_held(d, "notes.json")

    def test_a_record_that_another_run_leaves_meanwhile_is_not_replaced(self) -> None:
        """`pdca run` takes no drive claim, and with no target to build there is no lane to wait
        for, so it can check a bundle beside another command."""
        d = self._clean_leftover(state.BUILT, {"notes.json": BIG}, target="")
        ran = self.out / "ran-late"
        self._configure(row=self._script(f": > {shlex.quote(str(ran))}"))
        late = self._start("gates", "7", code=REPLACES_LATE, log="late")
        self._until("asked", late, "late")
        self._configure(row=self._script(f"echo >> {shlex.quote(str(d / 'notes.json'))}"))
        self.assertIn("gate run refused", self._pdca("run", "7").stderr)
        self.assertEqual(self._reads(), state.HELD)
        (self.out / "closed").touch()
        self.assertEqual(late.wait(PATIENCE), 1, self._stderr("late"))
        self.assertIn("another run has just left one there", self._stderr("late"))
        self.assertFalse(ran.exists(), "a row was run on a held bundle")
        self._clear()
        self._assert_held(d, "notes.json")

    def test_a_record_that_goes_while_it_is_compared_holds_nothing(self) -> None:
        self._clean_leftover(state.BUILT)
        got = self._pdca("status", "7", code=SETTLED_MEANWHILE)
        self.assertEqual((got.stdout.split("\t")[0], self._records()), (state.CHECKED, []))

    def test_a_record_that_is_written_again_at_each_read_is_still_answered(self) -> None:
        d = self._clean_leftover(state.AWAITING_SIGNOFF)
        kept = self._record().read_bytes()
        got = self._pdca("signoff", "7", "--discontinue", code=RECORD_NEVER_STANDS)
        self.assertEqual((got.returncode, self._reads()), (0, state.DISCONTINUED), got.stderr)
        self.assertEqual(self._records(), [])
        lock = next((self.results / RECORDS).glob("*.lock"))
        lock.with_suffix(".json").write_bytes(kept)              # §9 differs from it now
        got = self._pdca("run", "7", code=RECORD_NEVER_STANDS)
        self.assertEqual(got.returncode, 1, got.stderr)
        self.assertIn("issue_7 is held", got.stderr)
        self.assertTrue(d.exists())


class TheOperatorsOwnEdit(_Case):
    """The record cannot say who changed a file, so an edit the operator makes beside one holds
    the bundle as a row's would. They are told where they are sent to make it, and after."""

    def _named(self, got: sp.CompletedProcess) -> list[str]:
        """The lines that name a record."""
        return [ln for ln in got.stderr.splitlines() if RECORDS in ln]

    def test_who_is_sent_to_tick_6_is_told_of_the_record_first(self) -> None:
        accept = ("signoff", "7", "--accept", "--no-publish")
        for args, code, brief in ((accept, 1, ""), (("run", "7"), 0, ""),
                                  # A flow that does not drive it: it waits for a merge.
                                  (("flow", "7", "--no-publish"), 0,
                                   "- **Depends on (merged):** 9\n")):
            with self.subTest(command=args[0]):
                self._afresh()
                if brief:
                    self._reach(state.COMPLETE, "9", target="")
                d = self._clean_leftover(state.AWAITING_SIGNOFF, brief=brief)
                record, before = self._record(), _tree(d)
                got = self._pdca(*args)
                self.assertIn("- [ ]", got.stdout + got.stderr, "it listed no open row")
                self.assertEqual((got.returncode, len(self._named(got))), (code, 1), got.stderr)
                for said in ("issue_7", json.dumps(str(record)), "your own edit", "SUMMARY.md",
                             "delete that file"):
                    self.assertIn(said, self._named(got)[0])
                self.assertEqual((_tree(d), self._reads(), self._records()),
                                 (before, state.AWAITING_SIGNOFF, [record]))
                record.unlink()                          # what that line asks for
                self.assertEqual(self._named(self._pdca(*args)), [])
                _tick(d)
                got = self._pdca(*accept)
                self.assertEqual((got.returncode, self._reads()), (0, state.COMPLETE), got.stderr)

    def test_of_both_where_the_bundle_answers_for_two(self) -> None:
        d = self.results / "issue_7"
        d.symlink_to(self._reach(state.AWAITING_SIGNOFF, "70").name)
        self._configure(row=self._script(waits=True))
        self._killed("gates", "7")
        self.assertEqual(len(self._records()), 2)
        got = self._pdca("signoff", "7", "--accept", "--no-publish")
        self.assertEqual((got.returncode, len(self._named(got))), (1, 1), got.stderr)
        for record in self._records():
            self.assertIn(json.dumps(str(record)), self._named(got)[0])
            record.unlink()
        _tick(d)
        got = self._pdca("signoff", "7", "--accept", "--no-publish")
        self.assertEqual((got.returncode, self._reads()), (0, state.COMPLETE), got.stderr)

    def test_but_never_to_delete_one_that_a_live_run_has_open_or_that_holds_it(self) -> None:
        d = self._reach(state.AWAITING_SIGNOFF)
        self._configure(row=self._script(waits=True))
        with self._live("gates", "7") as run:
            got = self._pdca("signoff", "7", "--accept")
            self.assertIn("still open (C6)", got.stderr)
            self.assertEqual((got.returncode, self._named(got)), (1, []), got.stderr)
        self.assertEqual((run.returncode, self._records()), (0, []), self._stderr())
        self._clear()
        with self._orphaned("gates", "7"):
            got = self._pdca("signoff", "7", "--accept", code=WRITTEN_MEANWHILE)
        self.assertIn("still open (C6)", got.stderr)
        self.assertEqual((got.returncode, len(self._named(got))), (1, 1), got.stderr)
        self.assertIn('issue_7 is held — gate rows ran on it', self._named(got)[0])
        self.assertNotIn("only then edit", got.stderr)
        self._assert_held(d, "patch.diff")

    def test_an_edit_made_beside_it_holds_the_bundle_and_the_line_says_it_can_be_that(self) -> None:
        for was, name, edits, args, reads in (
                (state.AWAITING_SIGNOFF, "SUMMARY.md", _tick,
                 ("signoff", "7", "--accept", "--no-publish"), state.COMPLETE),
                (state.PLANNED, "brief.md",
                 lambda d: _write(d, {"brief.md": BRIEF}), ("run", "7"), state.AWAITING_SIGNOFF)):
            with self.subTest(edited=name):
                self._afresh()
                d = self._clean_leftover(was)
                edits(d)
                edited = (d / name).read_bytes()
                line = self._assert_held(d, name)
                self.assertIn(f'["{name}"] changed', line)
                self.assertIn("edit of your own", line)
                self.assertIn("delete the record", line)
                self._record().unlink()                  # the way out that keeps the edit
                self.assertEqual((self._reads(), (d / name).read_bytes()), (was, edited))
                got = self._pdca(*args)
                self.assertEqual((got.returncode, self._reads()), (0, reads), got.stderr)


class TheWaysOut(_Case):
    """(f) Releasing it, and what a record can come to."""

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
        (d / "iteration-v1").mkdir()
        _write(d, {"iteration-v1/brief.md": "x\n"})
        self._configure(row=self._script(_plants(d, {"patch.diff": FORGED_PATCH}), waits=True))
        self._killed("gates", "7")
        self._assert_held(d, "patch.diff")
        (d / "patch.diff").unlink()
        self.assertEqual(self._reads(), state.HELD)      # gone is no better
        _write(d, {"patch.diff": PATCH})                 # another inode, another time
        for n, mode in (("patch.diff", 0o600), ("iteration-v1/brief.md", 0o600),
                        ("iteration-v1", 0o700)):
            os.chmod(d / n, mode)
        self.assertEqual(self._reads(), state.BUILT)
        (d / "patch.diff").rename(self.out / "same")
        (d / "patch.diff").symlink_to(self.out / "same")
        self.assertEqual(self._reads(), state.HELD)      # a link to the same text is not that file

    def test_deleting_the_record_accepts_it_as_it_stands(self) -> None:
        self._held_bundle()
        self.assertEqual(self._reads(), state.HELD)
        self._record().unlink()
        self.assertEqual(self._reads(), state.COMPLETE)

    def test_so_does_moving_it_away_by_hand(self) -> None:
        d = self._held_bundle()
        self.assertEqual(self._reads(), state.HELD)
        (self.results / "completed").mkdir()
        d.rename(self.results / "completed" / d.name)
        got = self._pdca(code="from pathlib import Path; from pdca_harness import state; "
                              "print(state.state(Path('results/completed/issue_7')))")
        self.assertEqual((got.stdout.strip(), self._reads()), (state.COMPLETE, state.UNPLANNED))

    def test_a_record_that_cannot_be_read_holds_it(self) -> None:
        d = self._clean_leftover(state.BUILT)
        self._configure(row=self._script())
        record = self._record()
        good = record.read_text(encoding="utf-8")
        for name, text in (("torn", good[:40]), ("empty", ""), ("no object", "[]"),
                           ("another version", good.replace('"version": 1', '"version": 999')),
                           ("another window", good.replace('"gates"', '"another"'))):
            with self.subTest(record=name):
                record.write_text(text, encoding="utf-8")
                self._assert_held(d)

    def test_so_does_a_fault_in_the_look_itself(self) -> None:
        """Only what is no path at all is no bundle, and so not held."""
        d = self._held_bundle()
        for step in ("_split", "_left", "_records", "_judge", "_read", "_live", "_try_lock"):
            with self.subTest(faulty=step):
                code = FAULTY_LOOK.format(step=step)
                self.assertEqual(self._pdca("status", "7", code=code).stdout.split("\t")[0],
                                 state.HELD)
                got = self._pdca("run", "7", code=code)
                said = [ln for ln in got.stderr.splitlines() if "issue_7 is held" in ln]
                self.assertEqual((got.returncode, len(said)), (1, 1), got.stderr)
                self.assertIn("TypeError: a fault", said[0])
                self.assertIn(RECORDS, said[0])
                if step in ("_judge", "_read", "_live", "_try_lock"):    # it had found this one
                    self.assertIn(json.dumps(str(self._record())), said[0])
        self._assert_held(d, *FORGED)
        for none in (None, 7, object()):
            self.assertIsNone(hold.held(none))

    def test_so_does_a_file_where_the_records_are_kept(self) -> None:
        self._clean_leftover(state.BUILT)
        shutil.rmtree(self.results / RECORDS)
        (self.results / RECORDS).write_text("not a directory\n", encoding="utf-8")
        self.assertEqual(self._reads(), state.HELD)
        got = self._pdca("run", "7")
        self.assertEqual((got.returncode, got.stderr.count("issue_7 is held")), (1, 1), got.stderr)
        self.assertIn("take away what stands there", got.stderr)
        (self.results / RECORDS).unlink()                # what it asks for
        self.assertEqual(self._reads(), state.BUILT)

    def test_a_bundle_gone_holds_nothing_and_one_the_driver_makes_there_starts_fresh(self) -> None:
        briefs = self.tmp / "briefs"
        briefs.mkdir()
        _write(briefs, {"7.md": "- **Slug:** again\n- **Test file:** x\n"})
        for args, code in (
                (("flow", "7", "--from-briefs", str(briefs), "--no-publish"), ""),
                (("flow", "7", "--no-publish"), ""),     # briefed by its Plan
                (("the single-issue flow",), SINGLE)):
            with self.subTest(command=" ".join(args)):
                self._afresh()
                d = self._held_bundle()
                self._configure()
                self.assertEqual(self._reads(), state.HELD)
                shutil.rmtree(d)
                self.assertEqual(self._reads(), state.UNPLANNED)
                got = self._pdca(*args, code=code)
                self.assertEqual((got.returncode, self._reads()), (0, state.COMPLETE), got.stderr)
                self.assertEqual(self._records(), [])

    def test_a_run_refused_for_one_brief_makes_no_bundle_of_the_others(self) -> None:
        """Neither of those named before it nor of those after it, and it names each that is in
        the way."""
        briefs, ids = self.tmp / "briefs", ("6", "7", "8", "9")
        briefs.mkdir()
        _write(briefs, {f"{i}.md": BRIEF for i in ids})
        args = ("flow", *ids, "6", "--from-briefs", str(briefs), "--no-publish")
        for i in ("7", "9"):                             # a link whose end is out of reach
            self._bundle(i, built=True).rename(self.tmp / f"store-{i}")
            (self.results / f"issue_{i}").symlink_to(self.tmp / f"store-{i}")
            self._configure(row=self._script(waits=True))
            self._killed("gates", i)
            (self.tmp / f"store-{i}").rename(self.tmp / f"moved-{i}")
        self._configure()
        before, kept = _tree(self.results), self._records()
        got = self._pdca(*args)
        self.assertEqual((got.returncode, _tree(self.results)), (1, before), got.stderr)
        for i, record in zip(("7", "9"), kept, strict=True):
            said = [ln for ln in got.stderr.splitlines() if f"issue_{i} is held" in ln]
            self.assertEqual(len(said), 1, got.stderr)
            self.assertIn(json.dumps(str(record)), said[0])
            (self.results / f"issue_{i}").unlink()       # now nothing is left there to hold
        got = self._pdca(*args)
        self.assertEqual([self._reads(i) for i in ids], [state.COMPLETE] * 4, got.stderr)
        self.assertEqual((got.returncode, self._records()), (0, []), got.stderr)

    @unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
    def test_nor_does_one_whose_leftover_record_cannot_be_removed(self) -> None:
        briefs, records = self.tmp / "briefs", self.results / RECORDS
        briefs.mkdir()
        _write(briefs, {"6.md": BRIEF, "7.md": BRIEF, "8.md": BRIEF})
        shutil.rmtree(self._clean_leftover(state.BUILT))
        self.addCleanup(lambda: records.is_dir() and records.chmod(0o755))
        records.chmod(0o500)
        before = _tree(self.results)
        got = self._pdca("flow", "6", "7", "8", "--from-briefs", str(briefs), "--no-publish")
        self.assertEqual((got.returncode, _tree(self.results)), (1, before), got.stderr)
        self.assertIn("Delete that file by hand", got.stderr)

    def test_one_made_there_by_hand_is_held_until_the_record_goes(self) -> None:
        d = self._held_bundle()
        d.rename(self.tmp / "elsewhere")
        self.assertEqual(self._reads(), state.UNPLANNED)
        self._bundle(target="")
        self._assert_held(d, "brief.md")
        self._record().unlink()
        self.assertEqual(self._reads(), state.PLANNED)


class TheRecordItself(_Case):
    """(g) When there is one, where it is found, and what one that cannot be written or removed
    stops."""

    def test_a_run_that_ends_normally_leaves_none(self) -> None:
        self._bundle(target="")
        self._configure(row=self._script(), sizer=self._script())
        got = self._pdca("flow", "7")
        self.assertEqual((got.returncode, self._reads()), (0, state.COMPLETE), got.stderr)
        self.assertTrue(self._ran())
        self.assertTrue((self.results / RECORDS).is_dir(), "no window was ever recorded")
        self.assertEqual(self._records(), [])

    def test_nor_does_one_whose_brief_names_a_test_under_what_is_a_file(self) -> None:
        d = self._bundle(target="")
        _write(d, {"tests": "no directory\n", "patch.diff": PATCH})
        self._configure(row=self._script())
        got = self._pdca("gates", "7")
        self.assertEqual((got.returncode, self._reads(), self._records()),
                         (0, state.CHECKED, []), got.stderr)

    def test_nor_does_one_that_was_refused_or_interrupted_and_put_everything_back(self) -> None:
        for how in ("refused", "interrupted"):
            with self.subTest(it_was=how):
                self._afresh()
                d = self._bundle(built=True)
                before = _tree(d)
                self._configure(row=self._script(_plants(d, FORGED), waits=how == "interrupted"))
                if how == "refused":
                    self.assertEqual(self._pdca("gates", "7").returncode, 1)
                    self._clear()
                else:
                    child = self._start("gates", "7", code=INTERRUPTIBLE)
                    self._until("ready", child)
                    self._record()
                    child.send_signal(signal.SIGINT)
                    self.assertNotEqual(child.wait(PATIENCE), 0)
                    self._over()
                self.assertEqual((_tree(d), self._reads(), self._records()),
                                 (before, state.BUILT, []))

    def test_a_live_window_is_no_hold_from_another_shell(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(_plants(d, FORGED), waits=True))
        with self._live("gates", "7") as child:
            self._record()
            self.assertEqual(self._reads(), state.COMPLETE)       # as its files say, as today
            self.assertIsNone(child.poll())
        self.assertEqual(child.returncode, 1)
        self.assertEqual((self._reads(), self._records()), (state.BUILT, []), self._stderr())

    def test_but_no_second_one_is_opened_beside_it(self) -> None:
        self._bundle(built=True, target="")
        self._configure(row=self._script(waits=True))
        with self._live("gates", "7") as first:
            kept, ran = self._record().read_bytes(), self.out / "ran-too"
            self._configure(row=self._script(f": > {shlex.quote(str(ran))}"))
            got = self._pdca("run", "7")                 # which takes no claim, nor a lane here
            self.assertEqual((got.returncode, ran.exists()), (1, False), got.stderr)
            self.assertIn("another live run has a window open on the bundle", got.stderr)
            self.assertEqual(self._record().read_bytes(), kept)
        self.assertEqual((first.returncode, self._reads(), self._records()),
                         (0, state.CHECKED, []), self._stderr())

    @unittest.skipIf(os.name == "nt", "needs flock")
    def test_nor_from_the_run_that_opened_it(self) -> None:
        """Nor where the host emulates `flock` per process (NFS): a run meets none of its own
        locks there, so it has to know its windows."""
        for host in ("has flock", "emulates it"):
            with self.subTest(the_host=host):
                self._afresh()
                d = self._bundle(built=True)
                self._configure(row=self._script(_plants(d, FORGED), waits=True))
                cfg, said, ended = Config.load(self.root), io.StringIO(), []

                def run() -> None:
                    try:
                        ended.append(gates.run_gates(d, cfg))
                    except gates.GateRunRefused as exc:
                        ended.append(exc)

                with (mock.patch("fcntl.flock") if host == "emulates it"
                      else contextlib.nullcontext()), contextlib.redirect_stderr(said):
                    row = threading.Thread(target=run)
                    row.start()
                    try:
                        self._until("ready")
                        self._record()
                        self.assertEqual(state.state(d), state.COMPLETE)     # as its files say
                    finally:
                        (self.out / "go").touch()
                        row.join(PATIENCE)
                    self.assertIsInstance(ended[0], gates.GateRunRefused, said.getvalue())
                    self.assertEqual((self._records(), state.state(d)), ([], state.BUILT))

    def test_the_row_that_outlives_the_driver_is_no_proof_that_it_lives(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(_plants(d, FORGED), waits=True))
        with self._orphaned("gates", "7"):                   # in here the row runs on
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

    def test_a_lock_that_is_a_fifo_keeps_nobody_waiting(self) -> None:
        """Opening one waits for a writer, and none may ever come."""
        d = self._held_bundle()
        lock = self._record().with_suffix(".lock")
        lock.unlink()
        os.mkfifo(lock)
        self._assert_held(d, *FORGED)
        for name in FORGED:
            (d / name).unlink()
        self.assertEqual(self._reads(), state.BUILT)

    def test_an_instance_renamed_or_reached_by_another_path_keeps_its_holds(self) -> None:
        self._held_bundle()
        self._bundle("8", built=True)                    # and one that nothing holds
        self._configure(row=self._script(waits=True))
        self._killed("gates", "8")
        self._configure()
        self.assertEqual((self._reads("7"), self._reads("8")), (state.HELD, state.BUILT))
        renamed, mounted = self.tmp / "renamed", self.tmp / "mounted"
        self.root.rename(renamed)
        mounted.symlink_to(renamed)
        for at in (renamed, mounted):
            with self.subTest(at=at.name):
                self.root, self.results = at, at / "results"
                self.assertEqual((self._reads("7"), self._reads("8")), (state.HELD, state.BUILT))
                line = self._pdca("run", "7").stderr
                self.assertIn("issue_7 is held", line)
                self.assertNotIn("the bundle itself", line)      # its files, not its place
        got = self._pdca("run", "8")
        self.assertEqual((got.returncode, self._reads("8")), (0, state.AWAITING_SIGNOFF),
                         got.stderr)
        self.assertEqual(["issue_7" in r.name for r in self._records()], [True])

    def test_nor_does_the_rename_alone_hold_a_bundle_that_is_a_link(self) -> None:
        # What the link leads to moves along with the instance, or stays where it is while the
        # instance goes to another depth: the path from the root then holds, or the whole one.
        for store, moved in (("instance/store", "renamed"), ("store", "deeper/instance")):
            with self.subTest(what_it_leads_to=store):
                self.root, self.results = self.tmp / "instance", self.tmp / "instance/results"
                self._afresh()
                d = self._bundle(built=True)
                d.rename(self.tmp / store)
                d.symlink_to(os.path.relpath(self.tmp / store, self.results))
                self._configure(row=self._script(waits=True))
                self._killed("gates", "7")
                self._record()
                self.root, self.results = self.tmp / moved, self.tmp / moved / "results"
                self.root.parent.mkdir(exist_ok=True)
                (self.tmp / "instance").rename(self.root)
                if store == "store":
                    (self.results / "issue_7").unlink()
                    (self.results / "issue_7").symlink_to(self.tmp / store)
                self.assertEqual(self._reads(), state.BUILT)
                self.root.rename(self.tmp / "instance")
                shutil.rmtree(self.tmp / store)

    @unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
    def test_a_window_that_cannot_be_recorded_is_not_opened(self) -> None:
        self._bundle(built=True)
        (self.results / RECORDS).mkdir(mode=0o500)
        self._configure(row=self._script())
        got = self._pdca("gates", "7")
        self.assertEqual((got.returncode, self._ran()), (1, False), "a row ran unrecorded")
        said = [ln for ln in got.stderr.splitlines() if "could not be recorded" in ln]
        self.assertEqual(len(said), 1, got.stderr)
        self.assertIn(RECORDS, said[0])
        self.assertEqual(self._reads(), state.BUILT)

    @unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
    def test_a_leftover_record_that_cannot_be_removed_stops_the_command(self) -> None:
        decided = {"signoff-decision": "discontinue\n"}
        for was, files, driver, commands in (
                (state.BUILT, {}, "", (("run", "7"), ("gates", "7"), ("flow", "7"))),
                (state.AWAITING_SIGNOFF, decided, "",
                 (("signoff", "7", "--discontinue"), ("flow", "7", "--max-passes", "3"))),
                # Where the run writes nothing to the bundle before a decision, or a session.
                (state.AWAITING_SIGNOFF, decided, 'wave_mode = "none"\n',
                 (("flow", "7", "--max-passes", "3"),)),
                (state.AWAITING_SIGNOFF, {}, 'wave_mode = "none"\n',
                 (("flow", "7", "--max-passes", "3"),)),
                # Nor is a Plan session started that could write the bundle.
                (state.PLANNED, {}, "", (("flow", "--from-csv", "x.csv"),))):
            self._afresh()
            d = self._clean_leftover(was, files=files)
            self._configure(row=self._script(), driver=driver, signoff=self._script(),
                            planner=self._script())
            record, before = str(self._record()), _tree(d)
            (self.results / RECORDS).chmod(0o500)
            self.addCleanup(lambda: (self.results / RECORDS).is_dir()
                            and (self.results / RECORDS).chmod(0o755))
            for args in commands:
                with self.subTest(was=was, files=[*files], driver=driver, command=args[0]):
                    got = self._pdca(*args)
                    self.assertEqual(got.returncode, 1, got.stderr)
                    said = [ln for ln in got.stderr.splitlines() if record in ln]
                    self.assertEqual(len(said), 1, got.stderr)       # once, not in every pass
                    self.assertIn("Delete that file by hand", said[0])
                    self.assertFalse(self._ran())
                    self.assertEqual((_tree(d), self._reads()), (before, was))
            (self.results / RECORDS).chmod(0o755)

    def test_the_render_ignores_the_records_and_none_is_inside_a_bundle(self) -> None:
        said = self._pdca(code="from pdca_harness import unfinished; print(unfinished.RECORD_DIR)")
        self.assertEqual(said.stdout.strip(), RECORDS, said.stderr)
        d = self._held_bundle()
        left = [p for p in self.root.rglob("*") if RECORDS in p.parts and p.is_file()]
        self.assertTrue(left)
        self.assertFalse([p for p in left if p.is_relative_to(d)])
        ignore = next((p for n in (".gitignore", ".gitignore.jinja")
                       if (p := Path(__file__).resolve().parent.parent / n).is_file()
                       and ".drive-claims" in p.read_text(encoding="utf-8")), None)
        if ignore is None:
            self.skipTest("needs the render's .gitignore")
        repo = self.tmp / "ignore-check"
        sp.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
        shutil.copyfile(ignore, repo / ".gitignore")
        for p in left:
            rel = p.relative_to(self.root).as_posix()
            probe = sp.run(["git", "-C", str(repo), "check-ignore", "-q", "--no-index", rel])
            self.assertEqual(probe.returncode, 0, f"{rel} is not ignored by {ignore.name}")


if __name__ == "__main__":
    unittest.main()

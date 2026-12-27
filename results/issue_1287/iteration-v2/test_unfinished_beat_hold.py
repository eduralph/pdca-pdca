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
  (g) a run that ends normally leaves no record, and a live window is no hold;
  (h) what the dead driver started may run on, so a command that refuses, fails or finds
      nothing to do leaves the record, which shows what is written next; one that goes on to
      write removes it first, so that its own files are never taken for the beat's.

Offline: `sh` scripts as builder, sizer, row and session, stub leaves for the rest, a local git
target, a script as `gh`, no model. Only modules that exist without the change are imported
(the drivers below that need the new one import it themselves), and the record is named by its
literal path, so without it these fail on their own assertions, not on load.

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
from types import SimpleNamespace
from unittest import mock

import pdca_harness
from pdca_harness import (act, assemble, autoiterate, cleanup, flow, gates, leaves, merge,
                          publish, signoff, state)
from pdca_harness import record as recording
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
#: What a builder that does its work leaves in its output directory.
BUILDS = (f'printf %s {shlex.quote(PATCH)} > "$PDCA_DO_OUTPUT/patch.diff"\n'
          'echo why > "$PDCA_DO_OUTPUT/build-notes.md"\n')
#: Over the caps of what the driver holds to put back: changed, it is seen and stays changed.
BIG = json.dumps({"x": "y" * (1 << 20)})
#: The texts `publish` wants, so that it drafts none and corrects none.
TEXTS = {"commit-msg.txt": "fix: f\n\nFixes #7\n", "pr-description.md": "## Summary\n\nFixes #7\n"}
PR = "https://github.com/org/repo/pull/1"
#: An instance whose tracker is on GitHub, so that `gh` is asked.
TRACKER = '[tracker]\nsystem = "github"\nurl = "https://github.com/org/repo"'
#: How long a child may take before the test gives up on it, in seconds.
PATIENCE = 90
_ROOT = hasattr(os, "geteuid") and os.geteuid() == 0

#: The flow over issue 7 alone, a batch of one aside; it prints the state it ends in.
SINGLE = ("from pdca_harness import flow; from pdca_harness.config import Config; "
          "print(flow.flow(Config.load(), '7', do_publish=False))")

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

#: `pdca`, but once a Do has copied what its builder left into the bundle it waits there, as the
#: scripts do, and has not read that back yet.
COPIES_IN_AND_WAITS = """
import os, sys, time
from pathlib import Path
from pdca_harness import cli, do_safety
marks, copy_in = Path(os.environ["TEST_MARKS"]), do_safety._copy_in

def _copy_in(*args):
    done = copy_in(*args)
    (marks / "copied").touch()
    while not (marks / "go").exists():
        time.sleep(0.02)
    return done

do_safety._copy_in = _copy_in
sys.exit(cli.main(sys.argv[1:]))
"""

#: `pdca`, but a Ctrl-C lands once a window is open on issue 7 and another one is to be.
INTERRUPTED_AS_IT_OPENS = """
import sys
from pdca_harness import cli, unfinished
opened, open_window = [], unfinished.open_window

def _open_window(d, *args, **kw):
    if "issue_7" in opened:
        raise KeyboardInterrupt
    opened.append(d.name)
    return open_window(d, *args, **kw)

unfinished.open_window = _open_window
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


def _plants(d: Path, files: dict[str, str]) -> str:
    """Shell commands that write ``files`` into bundle ``d``."""
    return "".join(f"mkdir -p {shlex.quote(str((d / n).parent))}\n"
                   f"printf %s {shlex.quote(text)} > {shlex.quote(str(d / n))}\n"
                   for n, text in files.items())


def _accepts(d: Path) -> str:
    """Shell commands of a sign-off session that fills in §9 of bundle ``d`` itself."""
    p = shlex.quote(str(d / "SUMMARY.md"))
    return f"sed 's/^- Outcome:.*/- Outcome: accepted/' {p} > {p}.x && mv {p}.x {p}"


def _proposal() -> str:
    """What `split --accept` makes two children from."""
    child = "<!-- pdca:child child-{0} -->\n- **Slug:** s{0}\n<!-- pdca:end child-{0} -->\n"
    return "<!-- pdca:split-proposal v1 -->\n" + child.format(1) + child.format(2)


def _write(d: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        (d / name).write_text(text, encoding="utf-8")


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
        self.bin = self.tmp / "bin"       # first on the driver's PATH: what `_shim` puts there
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

    def _shim(self, name: str, body: str) -> None:
        """Put a ``name`` on the driver's PATH, before the host's own, that does ``body``."""
        (self.bin / name).write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        (self.bin / name).chmod(0o755)

    def _git(self, when: str, does: str) -> None:
        """A `git` that first does ``does`` for a command whose arguments match ``when``."""
        self._shim("git", f'case " $* " in {when}) {does};; esac\n'
                          f'exec {shlex.quote(shutil.which("git"))} "$@"')

    def _git_lets_go(self, when: str = "*") -> None:
        """At the driver's first `git` command that matches ``when``, the script that waits goes
        on and ends, before git does anything."""
        q = shlex.quote(str(self.out))
        self._git(when, f"if mkdir {q}/once 2>/dev/null; then : > {q}/go; "
                        f"while [ ! -e {q}/done ]; do sleep 0.02; done; fi")

    def _gh(self, **says: str) -> None:
        """A `gh` that does the given shell for each command named by its first two words
        (``pr_view=``) and nothing for any other. It notes them all, for :meth:`_gh_ran`."""
        arms = "".join(f'"{verb.replace("_", " ")}") {does};;\n' for verb, does in says.items())
        self._shim("gh", f'echo "$1 $2" >> {shlex.quote(str(self.out))}/gh\n'
                         f'case "$1 $2" in\n{arms}esac')

    def _gh_ran(self, verb: str) -> bool:
        log = self.out / "gh"
        return log.exists() and verb in log.read_text(encoding="utf-8").splitlines()

    def _configure(self, *, row: str | None = None, settled: bool = False,
                   driver: str = "", extra: str = "", **leaf: str) -> None:
        """`pdca.toml`: ``row`` runs as the one gate, and ``builder`` / ``sizer`` / ``signoff``
        each as that leaf, every other leaf a stub. ``extra`` goes in as it is."""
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
        iterate = {state.ITERATE_DO: "iterate-do", state.ITERATE_PLAN: "iterate-plan"}.get(want)
        by = {state.CHECKED: ("gates",), state.AWAITING_SIGNOFF: ("run",),
              state.COMPLETE: ("flow", "--no-publish")}.get(want, ("run",) if iterate else None)
        if by:
            self._pdca(by[0], iid, *by[1:])
        if iterate:
            signoff.record(d / "SUMMARY.md", action=iterate, by="t", date="2026-01-01")
        self.assertEqual(self._reads(iid), want)
        return d

    def _clean_leftover(self, want: str, files: dict[str, str] | None = None, *,
                        window: str = "row", **kw) -> Path:
        """:meth:`_reach`, then ``files`` written by hand, and then the record of a killed beat
        that changed nothing: a gate run, or a Do (``window="builder"``)."""
        d = self._reach(want, **kw)
        _write(d, files or {})
        self._configure(**{window: self._script(waits=True)})
        self._killed("gates" if window == "row" else "run", "7")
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
        for name in ("ready", "go", "done", "ran", "once", "asked", "closed", "copied", "gh"):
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


class AKilledDoSizerOrSignOff(_Case):
    """(b) The other three processes that can write a bundle, and (c) their clean halves."""

    def test_a_builder_s_planted_patch_and_later_evidence(self) -> None:
        d = self._bundle()
        plants = {"patch.diff": FORGED_PATCH, TEST_FILE: "pass\n", **FORGED}
        self._configure(builder=self._script(_plants(d, plants), waits=True))
        self._killed("run", "7")
        self._assert_held(d, *plants)

    def test_what_a_do_had_copied_in_but_not_read_back(self) -> None:
        d = self._bundle()
        self._configure(builder=self._script(BUILDS))
        run = self._start("run", "7", code=COPIES_IN_AND_WAITS)
        self._until("copied", run)
        run.send_signal(signal.SIGKILL)
        self.assertEqual(run.wait(PATIENCE), -signal.SIGKILL)
        self._clear()
        self._assert_held(d, "patch.diff", "build-notes.md")
        for n in ("patch.diff", "build-notes.md"):
            (d / n).unlink()
        self.assertEqual(self._pdca("run", "7").returncode, 0)
        self.assertEqual((self._reads(), self._records()), (state.AWAITING_SIGNOFF, []))

    def test_a_sizer_s(self) -> None:
        d = self._bundle()
        plants = {"patch.diff": FORGED_PATCH, TEST_FILE: "pass\n", **FORGED}
        self._configure(sizer=self._script(_plants(d, plants), waits=True))
        self._killed("run", "7")
        self._assert_held(d, *plants)

    def test_an_accept_a_session_wrote_itself(self) -> None:
        for code in ("", SINGLE):
            with self.subTest(route="single" if code else "batch"):
                self._afresh()
                d = self._reach(state.AWAITING_SIGNOFF, target="")
                self._configure(signoff=self._script(_accepts(d), waits=True))
                self._killed("flow", "7", code=code)
                self.assertIn("- Outcome: accepted", (d / "SUMMARY.md").read_text("utf-8"))
                self._assert_held(d, "SUMMARY.md", by=("flow",))

    def test_a_batch_session_leaves_one_record_for_each_bundle(self) -> None:
        d, _ = (self._reach(state.AWAITING_SIGNOFF, i, target="") for i in ("7", "8"))
        self._configure(signoff=self._script(_accepts(d), waits=True))
        self._killed("flow", "7", "8")
        self.assertEqual(len(self._records()), 2)
        self._assert_held(d, "SUMMARY.md")
        self.assertEqual(self._reads("8"), state.AWAITING_SIGNOFF)
        self.assertEqual(self._pdca("signoff", "8", "--discontinue").returncode, 0)
        self.assertEqual(self._reads("8"), state.DISCONTINUED)
        self.assertFalse([r for r in self._records() if "issue_8" in r.name])

    def test_so_does_one_over_a_bundle_and_a_link_to_it_for_each_name(self) -> None:
        for other in ("5", "9"):         # the link is first in the session's queue, or second
            with self.subTest(link=other):
                self._afresh()
                d = self._reach(state.AWAITING_SIGNOFF, target="")
                link, before = self.results / f"issue_{other}", _tree(d)
                link.symlink_to(d)
                self._configure(signoff=self._script(_accepts(d), waits=True))
                self._killed("flow", "7", other)
                self.assertEqual(len(self._records()), 2)
                for name in (d, link):
                    self._assert_held(name, "SUMMARY.md")
                (d / "SUMMARY.md").write_bytes(before["SUMMARY.md"])
                self._configure()
                got = self._pdca("flow", "7", other, "--no-publish")     # and refuses neither
                self.assertEqual((got.returncode, self._reads("7"), self._reads(other)),
                                 (0, state.COMPLETE, state.COMPLETE), got.stderr)
                self.assertEqual(self._records(), [])

    def test_ticks_notes_and_the_decision_of_a_killed_session_stay(self) -> None:
        d = self._reach(state.AWAITING_SIGNOFF, target="")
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
        d = self._reach(state.AWAITING_SIGNOFF, target="")
        self._configure(signoff=self._script(f"rm {shlex.quote(str(d / 'SUMMARY.md'))}",
                                             waits=True))
        self._killed("flow", "7")
        self.assertEqual(self._reads(), state.CHECKED)

    def test_with_nothing_planted_each_window_resumes_as_before(self) -> None:
        for window, was, args in (("builder", state.PLANNED, ("run", "7")),
                                  ("sizer", state.PLANNED, ("run", "7")),
                                  ("row", state.BUILT, ("gates", "7")),
                                  ("signoff", state.AWAITING_SIGNOFF, ("flow", "7"))):
            with self.subTest(window=window):
                self._afresh()
                d = self._reach(was)
                before = _tree(d)
                # Logs that the driver itself adds to while a builder runs are no plant.
                logs = {"build.error.log": "x\n", "build.memory.jsonl": "{}\n"}
                self._configure(**{window: self._script(
                    _plants(d, logs) if window == "builder" else "", waits=True)})
                self._killed(*args)
                self.assertEqual(len(self._records()), 1, "no window was open")
                left = _tree(self.results / RECORDS)
                self.assertEqual(self._reads(), was)
                self.assertEqual(self._pdca("status").returncode, 0)
                self.assertEqual(_tree(self.results / RECORDS), left)   # asking changed nothing
                self.assertEqual({n: b for n, b in _tree(d).items() if n in before}, before)
                self._configure(**({"builder": self._script(BUILDS)} if window == "builder"
                                   else {}))
                got = self._pdca("flow", "7", "--no-publish")
                self.assertEqual((got.returncode, self._reads()), (0, state.COMPLETE), got.stderr)
                self.assertEqual(self._records(), [])

    def test_an_interrupted_beat_that_is_undone_leaves_no_record(self) -> None:
        """Ctrl-C: the driver goes too, but not before it has compared and put all back."""
        d = self.results / "issue_7"
        theirs = _plants(d, {"brief.md": "x\n", "patch.diff": FORGED_PATCH})
        for window, was, args, does in (
                ("builder", state.PLANNED, ("run", "7"), theirs),
                ("sizer", state.PLANNED, ("run", "7"), theirs),
                ("row", state.BUILT, ("gates", "7"), _plants(d, FORGED)),
                ("signoff", state.AWAITING_SIGNOFF, ("flow", "7"), _accepts(d))):
            for body in (does, ""):
                with self.subTest(window=window, planted=bool(body)):
                    self._afresh()
                    self._reach(was)
                    names = {"brief.md", "patch.diff", *FORGED}
                    before = {n: b for n, b in _tree(d).items() if n in names}
                    self._configure(**{window: self._script(body, waits=True)})
                    run = self._start(*args)
                    self._until("ready", run)
                    self._record()
                    now = {n: b for n, b in _tree(d).items() if n in names}
                    self.assertEqual(now != before, bool(body), "what the fixture planted")
                    run.send_signal(signal.SIGINT)
                    self.assertNotEqual(run.wait(PATIENCE), 0)
                    self._over()
                    self.assertEqual((self._reads(), self._records()), (was, []), self._stderr())

    def test_a_do_killed_after_its_sizer_judges_the_size_again(self) -> None:
        sizes = """echo '{"band": "ok"}' > sizing.json"""
        for by in ("another sizer", "the stub"):
            with self.subTest(by=by):
                self._afresh()
                d = self._bundle()
                self._configure(sizer=self._script(sizes), builder=self._script(waits=True))
                self._killed("run", "7")
                self.assertTrue((d / "sizing.json").exists(), "the fixture judged no size")
                self.assertEqual((self._reads(), len(self._records())), (state.PLANNED, 1))
                sizer = {"sizer": self._script(sizes)} if by == "another sizer" else {}
                self._configure(builder=self._script(BUILDS), **sizer,
                                driver="" if sizer else 'size_guard = "warn"\n')
                got = self._pdca("run", "7")
                self.assertEqual((got.returncode, self._reads()), (0, state.AWAITING_SIGNOFF),
                                 got.stderr)
                self.assertEqual(self._records(), [])

    def test_a_file_of_do_s_own_that_went_is_not_missed(self) -> None:
        """Do makes it again, so the comparison that was owed would not miss it either."""
        for window in ("builder", "sizer"):
            with self.subTest(window=window):
                self._afresh()
                d = self._bundle()
                (d / TEST_FILE).parent.mkdir()
                _write(d, {TEST_FILE: "pass\n"})
                self._configure(**{window: self._script(f"rm {shlex.quote(str(d / TEST_FILE))}",
                                                        waits=True)})
                self._killed("run", "7")
                self.assertFalse((d / TEST_FILE).exists(), "the fixture removed nothing")
                self.assertEqual((self._reads(), len(self._records())), (state.PLANNED, 1))

    def test_a_brief_edited_by_hand_since_is_named_and_deleting_the_record_accepts_it(self) -> None:
        d = self._clean_leftover(state.PLANNED, window="builder")
        with open(d / "brief.md", "a", encoding="utf-8") as fh:
            fh.write("- **Surfaces:** data\n")
        self._assert_held(d, "brief.md")
        self._record().unlink()
        self.assertEqual(self._reads(), state.PLANNED)


class SeenButNotPutBack(_Case):
    """(d) The driver lived and compared, and could not undo all of it."""

    def test_an_entry_over_the_hold_caps_that_a_row_changed(self) -> None:
        for by in ("gates", "flow"):
            with self.subTest(by=by):
                self._afresh()
                d = self._bundle(built=True)
                _write(d, {"notes.json": BIG})
                self._configure(row=self._script(f"echo >> {shlex.quote(str(d / 'notes.json'))}"))
                got = self._pdca(by, "7")
                self.assertEqual(got.returncode, 1)
                self.assertIn("gate run refused", got.stderr)
                if by == "flow":                         # which lists what it has left behind
                    self.assertRegex(got.stderr, r"issue_7 \[HELD\] \(held: .* — release it")
                self._clear()
                self._assert_held(d, "notes.json")

    def test_a_record_that_the_row_took_away_or_rewrote_is_written_again(self) -> None:
        at = shlex.quote(str(self.results / RECORDS))
        for how, does in (("deleted it", f"rm {at}/*.json"),
                          ("deleted them all", f"rm -r {at}"),
                          ("made it a sign-off's",
                           f"sed -i 's/\"gates\"/\"sign-off\"/' {at}/*.json")):
            with self.subTest(the_row=how):
                self._afresh()
                d = self._bundle(built=True)
                _write(d, {"notes.json": BIG})
                self._configure(row=self._script(
                    f"echo >> {shlex.quote(str(d / 'notes.json'))}\n{does}"))
                self.assertEqual(self._pdca("gates", "7").returncode, 1)
                self._clear()
                self._assert_held(d, "notes.json")

    def test_one_that_cannot_be_written_again_is_not_said_to_hold_anything(self) -> None:
        at = shlex.quote(str(self.results / RECORDS))
        for changes, code, reads in ((True, 1, state.BUILT), (False, 0, state.CHECKED)):
            with self.subTest(the_row_changes_the_bundle=changes):
                self._afresh()
                d = self._bundle(built=True)
                _write(d, {"notes.json": BIG})
                does = f"echo >> {shlex.quote(str(d / 'notes.json'))}\n" if changes else ""
                self._configure(row=self._script(f"{does}rm -r {at}; : > {at}"))
                got = self._pdca("gates", "7")
                self.assertEqual((got.returncode, self._reads()), (code, reads), got.stderr)
                self.assertEqual("could not be written again" in got.stderr, changes, got.stderr)
                self.assertNotIn("Every later command", got.stderr)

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
        self._clear()
        left = [n for n in ("patch.diff", *FORGED) if (d / n).exists()]
        self.assertTrue(left, "the fixture left nothing planted")
        self._assert_held(d, *left)

    def test_a_later_beat_s_file_that_a_refused_do_leaves_on_purpose(self) -> None:
        d = self._bundle()
        self._configure(builder=self._script(BUILDS + _plants(d, FORGED)))
        got = self._pdca("run", "7")
        self.assertNotEqual(got.returncode, 0)
        self.assertIn("Do refused", got.stderr)
        self.assertIn("every later command, a plain re-run (`pdca run 7`) included, holds",
                      got.stderr)
        self._clear()
        self._assert_held(d, *FORGED)
        for n in FORGED:
            (d / n).rename(self.out / n)                 # what that line asks for
        self._configure(builder=self._script(BUILDS))
        self.assertEqual((self._reads(), self._pdca("run", "7").returncode), (state.PLANNED, 0))
        self.assertEqual((self._reads(), self._records()), (state.AWAITING_SIGNOFF, []))

    @unittest.skipIf(_ROOT, "root writes a file whatever its mode")
    def test_a_section_9_that_could_not_be_put_back(self) -> None:
        d = self._reach(state.AWAITING_SIGNOFF, target="")
        self.addCleanup(lambda: os.path.isdir(d) and os.chmod(d, 0o755))
        q = shlex.quote(str(d / "SUMMARY.md"))
        self._configure(signoff=self._script(
            f"{_accepts(d)}\nchmod 400 {q}; chmod 500 {shlex.quote(str(d))}"))
        got = self._pdca("flow", "7")
        self.assertNotEqual(got.returncode, 0, got.stderr)
        self.assertIn("could not put SUMMARY.md §9 back", got.stderr)
        said = [ln for ln in got.stderr.splitlines() if str(self._record()) in ln]
        self.assertEqual(len(said), 1, got.stderr)       # held twice over, by the run's own cause
        self.assertIn("issue_7 held — its §9 could not be put back", said[0])
        os.chmod(d, 0o755)
        self._clear()
        self._assert_held(d, "SUMMARY.md")
        (d / "SUMMARY.md").rename(d / "aside.md")        # what that line asks for
        self.assertEqual(self._reads(), state.CHECKED)

    def test_a_summary_moved_aside_to_reassemble_leaves_no_record(self) -> None:
        for decision in ("goes", "stays"):
            with self.subTest(its_decision=decision):
                self._afresh()
                d = self._reach(state.AWAITING_SIGNOFF, target="")
                # One session only: it leaves a SUMMARY.md with no §9, so the run moves it aside.
                once = shlex.quote(str(self.out / f"session-{decision}"))
                does = f"echo '# nothing' > {shlex.quote(str(d / 'SUMMARY.md'))}"
                if decision == "stays":                  # one that no unlink removes
                    does += f"; mkdir -p {shlex.quote(str(d / 'signoff-decision' / 'x'))}"
                self._configure(
                    signoff=self._script(f"[ -e {once} ] && exit 0; : > {once}; {does}"),
                    driver="max_passes = 2\n")
                got = self._pdca("flow", "7")
                self.assertIn("the bundle reassembles", got.stderr)
                self.assertEqual("could not be removed" in got.stderr, decision == "stays")
                self.assertEqual((self._reads(), self._records()), (state.AWAITING_SIGNOFF, []),
                                 got.stderr)

    @unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
    def test_a_beat_judged_clean_is_not_called_unfinished_when_only_its_record_stays(self) -> None:
        shut = f"chmod 500 {shlex.quote(str(self.results / RECORDS))}"
        for window, does, args, was, reads in (
                ("row", "", ("gates", "7"), state.BUILT, state.BUILT),
                ("builder", BUILDS, ("run", "7"), state.PLANNED, state.BUILT),
                ("sizer", "", ("run", "7"), state.PLANNED, state.PLANNED),
                ("signoff", "", ("flow", "7"), state.AWAITING_SIGNOFF, state.AWAITING_SIGNOFF)):
            with self.subTest(window=window):
                self._afresh()
                d = self._reach(was)
                self._configure(**{window: self._script(does + shut)})
                got = self._pdca(*args)
                (self.results / RECORDS).chmod(0o755)
                self.assertEqual(got.returncode, 1, got.stderr)
                self.assertEqual((d / "patch.diff").exists(), reads != state.PLANNED)
                said = [ln for ln in got.stderr.splitlines() if str(self._record()) in ln]
                self.assertEqual(len(said), 1, got.stderr)
                self.assertIn("was judged, and nothing there is wrong", said[0])
                self.assertIn("Delete that file by hand", said[0])
                for untrue in ("the driver died", "appeared", '"patch.diff"'):
                    self.assertNotIn(untrue, said[0])
                self._record().unlink()                  # what it asks for
                self.assertEqual(self._reads(), reads)
                self._configure()
                self.assertEqual(self._pdca("run", "7").returncode, 0)
                self.assertEqual(self._reads(), state.AWAITING_SIGNOFF)


class WhatOutlivesTheDriver(_Case):
    """(h) After a SIGKILL the row, the builder or the session runs on, and can plant what it
    likes later. Only the record can show that, so it stays while nothing is written."""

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

    def _looks_too_early(self, *args: str) -> str:
        """Run ``args``, which looks at a record before the script that still waits goes on and
        ends, and would write after it. It has to stop; what it said."""
        late = self._start(*args, code=SETTLES_LATE, log="late")
        self._until("asked", late, "late")
        (self.out / "go").touch()
        self._until("done")
        (self.out / "closed").touch()
        self.assertEqual(late.wait(PATIENCE), 1, self._stderr("late"))
        return self._stderr("late")

    def test_a_command_that_refuses_a_built_bundle_leaves_the_record(self) -> None:
        d = self._bundle(built=True)
        self._configure(row=self._script(waits=True, after=_plants(d, FORGED)))
        with self._orphaned("gates", "7"):
            self._leave_the_record(
                d, ("publish", "7"), ("publish", "7", "--dry-run"), ("revert", "7"),
                ("revalidate", "7"), ("signoff", "7", "--accept"),
                ("signoff", "7", "--iterate-do"), ("signoff", "7", "--discontinue"),
                ("split", "7", "--accept", "--ids", "71,72"),
                ("init-issue", "7", "--from-brief", str(d / "brief.md")))
        self._assert_held(d, *FORGED, by=("publish",))

    def test_so_does_one_with_nothing_to_do_and_an_accept_that_c6_refuses(self) -> None:
        for window, by in (("row", "gates"), ("signoff", "flow")):
            with self.subTest(window=window):
                self._afresh()
                d = self._reach(state.AWAITING_SIGNOFF, target="")
                self._configure(**{window: self._script(waits=True, after=_accepts(d))})
                with self._orphaned(by, "7"):
                    self._leave_the_record(
                        d, ("run", "7"), ("signoff", "7", "--accept"), ("publish", "7"),
                        ("revert", "7"), ("revalidate", "7"))
                self._assert_held(d, "SUMMARY.md")

    def test_so_does_one_that_has_nothing_to_publish_or_drive(self) -> None:
        d = self._reach(state.COMPLETE, target="")
        self._configure(row=self._script(waits=True,
                                         after=_plants(d, {"patch.diff": FORGED_PATCH})))
        with self._orphaned("gates", "7"):
            self._leave_the_record(d, ("run", "7"), ("flow", "7"), ("publish", "7"),
                                   ("split", "7", "--accept", "--ids", "71,72"))
        self._assert_held(d, "patch.diff", by=("publish",))

    def test_so_does_one_held_before_do_or_whose_do_is_refused(self) -> None:
        tool = '[[doctor.checks]]\nid = "sometool"\ncmd = "true"\nhint = "x"\nlevel = "WARN"'
        d = self._bundle(brief="- **External dependencies:** `sometool`\n")
        self._configure(builder=self._script(waits=True, after=_plants(d, FORGED)), extra=tool)
        with self._orphaned("run", "7"):
            (self.out / "ran").unlink()
            self._configure(builder=self._script(BUILDS))        # that tool is on no row now
            self._leave_the_record(d, ("run", "7"), ("flow", "7", "--no-publish"))
            self._configure(builder=self._script(BUILDS), extra=tool)
            self.primary.rename(self.tmp / "aside")              # and now no tree to edit
            self._leave_the_record(d, ("run", "7"))
            self.assertFalse(self._ran(), "the fixture let the builder start")
        self._assert_held(d, *FORGED)

    def test_a_step_on_the_host_that_fails_leaves_it_too(self) -> None:
        d = self._reach(state.COMPLETE)
        _write(d, {**TEXTS, "publish.json": json.dumps({"pr_url": PR, "repo": "org/repo"}),
                   "split-proposal.md": _proposal()})
        self._configure(row=self._script(waits=True,
                                         after=_plants(d, {"patch.diff": FORGED_PATCH})),
                        extra=TRACKER)
        self._gh(pr_view="""echo '{"state": "OPEN"}'""", pr_close="exit 1",
                 issue_create="exit 1")
        self._git('*" push "*', "exit 1")
        with self._orphaned("gates", "7"):
            self._leave_the_record(d, ("publish", "7"), ("revert", "7"), ("split", "7", "--accept"))
            self.assertTrue(self._gh_ran("pr close") and self._gh_ran("issue create"))
        self._assert_held(d, "patch.diff", by=("publish",))

    def test_a_split_that_refuses_once_it_has_looked_leaves_every_record(self) -> None:
        shutil.rmtree(self._held_bundle())                 # so where a child is made one is left
        d = self._bundle("500", built=True)
        _write(d, {"split-proposal.md": _proposal()})
        self._configure(row=self._script(waits=True, after=_plants(d, FORGED)))
        with self._orphaned("gates", "500"):
            left = self._records()
            self.assertEqual(len(left), 2)
            self.assertIn("issue_500 is held",
                          self._looks_too_early("split", "500", "--accept", "--ids", "7,8"))
        self.assertEqual(self._records(), left)
        self.assertEqual((self._reads("500"), self._reads("7"), self._reads("8")),
                         (state.HELD, state.UNPLANNED, state.UNPLANNED))

    def test_what_is_planted_while_the_bundle_is_published_is_not_pushed(self) -> None:
        d = self._reach(state.COMPLETE)
        _write(d, TEXTS)
        self._configure(row=self._script(waits=True,
                                         after=_plants(d, {"patch.diff": FORGED_PATCH})))
        with self._orphaned("gates", "7"):
            self._git_lets_go('*" commit "*')            # after the patch was applied
            got = self._pdca("publish", "7")
        self.assertEqual(got.returncode, 1, got.stderr)
        self.assertEqual(self._pushed(), ["main"])
        self.assertFalse((d / "publish.json").exists())
        self._assert_held(d, "patch.diff", by=("publish",))

    def test_what_is_planted_while_the_next_beat_is_set_up_is_seen(self) -> None:
        for window, was, args, says in (
                ("row", state.BUILT, ("gates", "7"), "no row was run and nothing was recorded"),
                ("builder", state.PLANNED, ("run", "7"), "the builder was not started")):
            with self.subTest(window=window):
                self._afresh()
                d = self._reach(was)
                self._configure(**{window: self._script(waits=True, after=_plants(d, FORGED))})
                with self._orphaned(*args):
                    (self.out / "ran").unlink()
                    self._configure(**{window: self._script()})
                    self._git_lets_go()                  # so once the re-run builds its tree
                    got = self._pdca(*args)
                    self.assertFalse(self._ran(), "a beat was started over what was planted")
                self.assertNotEqual(got.returncode, 0)
                self.assertIn(f"{says}: issue_7 is held", got.stderr)     # not at its intake
                self._assert_held(d, *FORGED, by=args[:1])

    def test_so_is_what_is_planted_right_before_the_driver_assembles(self) -> None:
        d = self._reach(state.CHECKED)
        self._configure(row=self._script(waits=True, after=_plants(d, {"SUMMARY.md": ACCEPTED})))
        with self._orphaned("gates", "7"):
            said = self._looks_too_early("run", "7")
        self.assertEqual(said.count("issue_7 is held"), 1, said)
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
            self._git("*", f"[ -d {lock} ] || {{ rm {lock} && mkdir {lock}; }}")
            got = self._pdca("gates", "7")
            self.assertIn("could not be recorded", got.stderr)
            self.assertEqual((got.returncode, self._ran()), (1, False), got.stderr)
            self.assertEqual([json.loads(r.read_bytes())["token"] for r in self._records()], tokens)
        self.assertEqual((self._reads("7"), self._reads("70")), (state.HELD, state.HELD))

    def test_so_is_a_batch_s_when_it_is_interrupted_before_its_session(self) -> None:
        """The record for a session covers §9 alone, so the row's own has to come back."""
        d, _ = (self._reach(state.AWAITING_SIGNOFF, i) for i in ("7", "8"))
        self._configure(row=self._script(waits=True,
                                         after=_plants(d, {"patch.diff": FORGED_PATCH})))
        with self._orphaned("gates", "7"):
            (self.out / "ran").unlink()
            self._configure(signoff=self._script())
            got = self._pdca("flow", "7", "8", code=INTERRUPTED_AS_IT_OPENS)
            self.assertIn("KeyboardInterrupt", got.stderr)
            self.assertFalse(self._ran(), "the session was started")
        self._assert_held(d, "patch.diff")

    def test_what_the_driver_writes_on_the_way_to_a_window_is_not_held_against_it(self) -> None:
        d = self._bundle()
        self._configure(sizer=self._script(waits=True))
        self._killed("run", "7")
        gone = self.tmp / "gone.git"
        self.origin.rename(gone)                         # so the next Do can build no tree
        sp.run(["git", "-C", str(self.primary), "update-ref", "-d", "refs/remotes/origin/main"],
               check=True)
        self._configure(builder=self._script(BUILDS))
        self.assertNotEqual(self._pdca("run", "7").returncode, 0)
        self.assertFalse(self._ran(), "the fixture let the builder start")
        self.assertTrue((d / "build.error.log").exists(), "the driver wrote nothing")
        self.assertEqual((self._reads(), len(self._records())), (state.PLANNED, 1))
        gone.rename(self.origin)
        got = self._pdca("run", "7")
        self.assertEqual((got.returncode, self._reads()), (0, state.AWAITING_SIGNOFF), got.stderr)
        self.assertEqual(self._records(), [])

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


class EveryWayIn(_Case):
    """(e) What a held bundle, whose files read COMPLETE, is not given to."""

    def test_no_command_drives_it_and_status_shows_it(self) -> None:
        d = self._held_bundle(brief="- **Depends on:** 99\n")
        listed = self._pdca("status")                    # nor what its files say of it besides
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
                for name in (*(json.dumps(n) for n in FORGED), str(self._record())):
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
        got = self._pdca(code=SINGLE)
        self.assertEqual((got.stdout.strip(), got.stderr.count("issue_7 is held")),
                         (state.HELD, 1), got.stderr)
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
        self._bundle("10", target="", brief="- **Conflicts with:** 7\n")
        self._configure()
        before = _tree(d)
        got = self._pdca("flow", "--from-csv", "none.csv")
        said = [ln for ln in got.stderr.splitlines() if "issue_7 is held" in ln]
        self.assertEqual(len(said), 1, got.stderr)
        self.assertIn("This run goes on without it", said[0])
        self.assertEqual((got.returncode, _tree(d)), (0, before), got.stderr)    # nor fails for it
        self.assertEqual([self._reads(i) for i in ("7", "8", "10")],
                         [state.HELD, state.COMPLETE, state.COMPLETE], got.stderr)
        self._bundle("9", target="", brief="- **Depends on:** 7\n")
        got = self._pdca("flow", "--from-csv", "none.csv")
        self.assertEqual((self._reads("9"), _tree(d)), (state.PLANNED, before), got.stderr)
        waits = [ln for ln in got.stderr.splitlines() if "issue_9" in ln and "held" in ln]
        self.assertTrue(waits and json.dumps(str(self._record())) in waits[0], got.stderr)

    def test_a_dependent_s_not_ready_line_names_the_record(self) -> None:
        self._held_bundle()
        self._bundle("9", target="", brief="- **Depends on:** 7\n")
        self._configure(driver='wave_mode = "none"\n')
        got = self._pdca("flow", "9")
        self.assertEqual((got.returncode, self._reads("9")), (1, state.PLANNED), got.stderr)
        line = next(ln for ln in got.stderr.splitlines() if "not ready" in ln)
        self.assertIn("7 (held", line)
        self.assertIn(json.dumps(str(self._record())), line)
        self._configure()                       # with a line to build on, refused before a wave
        got = self._pdca("flow", "9")
        self.assertEqual((got.returncode, self._reads("9")), (2, state.PLANNED), got.stderr)
        self.assertIn(json.dumps(str(self._record())), got.stderr)

    def test_a_split_parent_s_held_child_is_not_adopted(self) -> None:
        d = self._held_bundle()
        self._bundle("8", target="")
        parent = self._bundle("500", target="")
        _write(parent, {"close-disposition": "split\n", **FORGED,
                        "split-lineage.json": json.dumps({"version": 1, "children": ["7", "8"]})})
        self._configure()
        before = _tree(d)
        got = self._pdca("flow", "500")
        self.assertEqual(self._reads("8"), state.COMPLETE, got.stderr)
        said = [ln for ln in got.stderr.splitlines() if "issue_7 is held" in ln]
        self.assertEqual(len(said), 1, got.stderr)
        self.assertIn("issue_500", said[0])
        self.assertRegex(got.stderr, r"did not drive all of its children — 7 \(held: ")
        self.assertEqual((self._reads("7"), _tree(d)), (state.HELD, before))

    def test_root_scans_leave_it_out_and_the_base_guards_refuse(self) -> None:
        d = self._held_bundle()
        other = self._bundle("8", built=True, target="org/repo @ feature")
        _write(other, FORGED)
        for mode, guard in (("merge", publish.merge_base_refusal),
                            ("none", publish.none_base_refusal)):
            with self.subTest(mode=mode):
                self._configure(driver=f'wave_mode = "{mode}"\n')
                cfg = Config.load(self.root)
                self.assertEqual([p.name for p in act.frozen_bundles(cfg)], ["issue_8"])
                self.assertIn("no briefed bundles to schedule", self._pdca("waves").stdout)
                with contextlib.redirect_stderr(io.StringIO()) as said:
                    self.assertEqual(recording.select(cfg, ["7"]), [])
                self.assertIn(str(self._record()), said.getvalue())
                self.assertNotIn("issue_7", {Path(p).name for p in leaves._brief_snapshot(cfg)})
                row = cleanup._plan_bundle(cfg, d, issue_side=True, repo="org/repo", by="",
                                           today="2026-01-01")
                self.assertEqual((row.local, row.apply), (state.HELD, []))   # nothing to do
                record = self._record()
                refusal, kept = guard(cfg, other), record.read_bytes()
                self.assertIn("issue_7", refusal)
                self.assertIn(str(record), refusal)
                record.unlink()
                self.assertEqual(guard(cfg, other), "")
                record.write_bytes(kept)
        self.assertEqual(state.state(d), state.HELD)

    def test_nor_does_a_run_change_it_on_the_side(self) -> None:
        d = self._held_bundle()
        _write(d, {state.SAME_WAVE_PARKED: "x\n"})        # a name no beat owns
        cfg, before = Config.load(self.root), _tree(d)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertFalse(flow._unpark(cfg, d))
            leaves._reject_resolved_briefs(cfg, {d.name})
        self.assertEqual(_tree(d), before)

    def test_the_guards_find_it_under_a_root_that_is_named_like_the_archive(self) -> None:
        self.results = self.root / "completed"
        self.results.mkdir()
        at = '[paths]\nbundle_root = "completed"'
        d = self._bundle(built=True)
        self._configure(row=self._script(_plants(d, FORGED), waits=True), extra=at)
        self._killed("gates", "7")
        other = self._bundle("8", built=True, target="org/repo @ feature")
        self._configure(driver='wave_mode = "merge"\n', extra=at)
        self.assertEqual((self._reads("7"), self._reads("8")), (state.HELD, state.BUILT))
        self.assertIn("issue_7", publish.merge_base_refusal(Config.load(self.root), other))

    def test_the_sibling_check_names_the_bundle_that_a_record_is_about(self) -> None:
        self._held_bundle("8")
        self.assertEqual(leaves._bundle_under(f"{RECORDS}/{self._record().name}"), "issue_8")


class TheWaysOut(_Case):
    """(f) Releasing it, (h) the commands that go on to write, and what a record can come to."""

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

    def test_a_command_that_goes_on_to_write_takes_its_own_files_for_no_beat_s(self) -> None:
        """Each one writes over a record that holds nothing: that record is gone, and the bundle
        reads as the command left it."""
        accept = {"signoff-decision": "accept\n"}
        linked = {**TEXTS, "pr-description.md": "## Summary\n\nFixes [#7](https://x.example/7)\n"}
        for was, args, reads, files in (
                (state.PLANNED, ("run", "7"), state.AWAITING_SIGNOFF, {}),
                (state.BUILT, ("gates", "7"), state.CHECKED, {}),
                (state.BUILT, ("flow", "7", "--no-publish"), state.COMPLETE,
                 {"stack-base": "main\n"}),        # an earlier run's, which this one clears
                (state.AWAITING_SIGNOFF, ("flow", "7", "--no-publish"), state.COMPLETE, accept),
                (state.AWAITING_SIGNOFF, ("flow", "7", "--no-publish"), state.COMPLETE,
                 {**accept, "SUMMARY.md": "# no §9\n"}),
                (state.AWAITING_SIGNOFF, ("signoff", "7", "--iterate-do"), state.AWAITING_SIGNOFF,
                 {}),
                (state.AWAITING_SIGNOFF, ("signoff", "7", "--iterate-plan"), state.UNPLANNED, {}),
                (state.AWAITING_SIGNOFF, ("signoff", "7", "--discontinue"), state.DISCONTINUED,
                 {}),
                (state.AWAITING_SIGNOFF, ("split", "7"), state.AWAITING_SIGNOFF, {}),
                (state.COMPLETE, ("revalidate", "7"), state.COMPLETE, {}),
                (state.COMPLETE, ("publish", "7"), state.COMPLETE, {}),
                (state.COMPLETE, ("publish", "7"), state.COMPLETE, linked),
                (state.COMPLETE, ("publish", "7"), state.COMPLETE, TEXTS),
                (state.COMPLETE, ("revert", "7"), state.COMPLETE,
                 {"publish.json": json.dumps({"pr_url": PR, "repo": "org/repo"})})):
            with self.subTest(command=" ".join(args), was=was, files=[*files]):
                self._afresh()
                d = self._clean_leftover(was, files)
                self._gh(pr_create=f"echo {PR}", pr_view="""echo '{"state": "OPEN"}'""")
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
                ("assembly", state.CHECKED, {}, "", state.AWAITING_SIGNOFF),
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
        summary = d / "SUMMARY.md"
        summary.write_text(summary.read_text("utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")
        self._configure(row=self._script(waits=True))
        self._killed("gates", "7")
        self._record()
        self._configure()
        got = self._pdca("signoff", "7", "--accept", "--no-publish")
        self.assertEqual((got.returncode, self._reads()), (0, state.COMPLETE), got.stderr)
        self.assertEqual(self._records(), [])

    def test_a_record_that_cannot_be_read_holds_it(self) -> None:
        d = self._clean_leftover(state.BUILT)
        self._configure(row=self._script())
        record = self._record()
        good = record.read_text(encoding="utf-8")
        for name, text in (("torn", good[:40]), ("empty", ""),
                           ("another version", good.replace('"version": 1', '"version": 999'))):
            with self.subTest(record=name):
                record.write_text(text, encoding="utf-8")
                self._assert_held(d)

    @unittest.skipIf(_ROOT, "root lists a directory whatever its mode")
    def test_so_does_one_whose_bundle_cannot_be_listed(self) -> None:
        d = self._clean_leftover(state.BUILT)
        self.addCleanup(lambda: d.is_dir() and d.chmod(0o755))
        d.chmod(0)
        self.assertEqual(self._reads(), state.HELD)
        got = self._pdca("run", "7")
        self.assertEqual(got.returncode, 1, got.stderr)
        self.assertRegex(got.stderr, "issue_7 is held — .* cannot be told")
        self.assertIn(str(self._record()), got.stderr)
        d.chmod(0o755)
        self.assertEqual(self._reads(), state.BUILT)

    def test_a_bundle_gone_holds_nothing_and_one_the_driver_makes_there_starts_fresh(self) -> None:
        briefs = self.tmp / "briefs"
        briefs.mkdir()
        _write(briefs, {"7.md": "- **Slug:** again\n- **Test file:** x\n"})
        for iid, args, code, reads in (
                ("7", ("init-issue", "7", "--from-brief", str(briefs / "7.md")), "",
                 state.PLANNED),
                ("7", ("flow", "7", "--from-briefs", str(briefs), "--no-publish"), "",
                 state.COMPLETE),
                ("7", ("flow", "7", "--no-publish"), "", state.COMPLETE),   # briefed by its Plan
                ("7", ("the single-issue flow",), SINGLE, state.COMPLETE),
                ("BATCH1", ("flow", "--from-csv", "none.csv", "--no-publish"), "",
                 state.COMPLETE)):                       # an id the stub of a batch Plan picks
            with self.subTest(command=" ".join(args)):
                self._afresh()
                d = self._held_bundle(iid)
                self._configure()
                self.assertEqual(self._reads(iid), state.HELD)
                shutil.rmtree(d)
                self.assertEqual(self._reads(iid), state.UNPLANNED)
                got = self._pdca(*args, code=code)
                self.assertEqual((got.returncode, self._reads(iid)), (0, reads), got.stderr)
                self.assertEqual(self._records(), [])

    def test_so_do_the_children_a_split_makes(self) -> None:
        for record in ("", "not one that can be read"):
            with self.subTest(the_record_left_there=record or "whole"):
                self._afresh()
                d = self._held_bundle()
                self.assertEqual(self._reads(), state.HELD)
                shutil.rmtree(d)
                if record:
                    self._record().write_text(record, encoding="utf-8")
                _write(self._bundle("500"), {"split-proposal.md": _proposal()})
                got = self._pdca("split", "500", "--accept", "--ids", "7,8")
                self.assertEqual((got.returncode, self._reads(), self._reads("8")),
                                 (0, state.PLANNED, state.PLANNED), got.stderr)
                self.assertEqual(self._records(), [])

    def test_one_made_there_by_hand_is_held_until_the_record_goes(self) -> None:
        d = self._held_bundle()
        d.rename(self.tmp / "elsewhere")
        self.assertEqual(self._reads(), state.UNPLANNED)
        self._bundle(target="")
        self._assert_held(d, "brief.md")
        self._record().unlink()
        self.assertEqual(self._reads(), state.PLANNED)


class MergeModeAndCleanup(_Case):
    """(h) The two commands that write to a bundle whose cycle is over."""

    def _published(self, remarks: bool = False, **rec: object) -> Path:
        """An accepted bundle with a recorded PR, and a record that holds nothing."""
        d = self._clean_leftover(state.COMPLETE, files={
            "publish.json": json.dumps({"pr_url": PR, "repo": "org/repo", "base": "main", **rec}),
            **({"merge-remarks.json": "{}\n"} if remarks else {})})
        self._configure(driver='wave_mode = "merge"\nmerge_requires = "required"\n')
        return d

    def _merge(self, d: Path, *, mark: bool = True, base: str = "main", state: str = "OPEN",
               blocked: bool = False) -> tuple[int, list[str]]:
        """One attempt to merge ``d``'s PR, the host answered here, where that PR is on ``base``
        and in ``state``, and with ``blocked`` a review keeps it from merging. The return code,
        and the verb of each `gh` command."""
        verbs, now = [], {"base": base}

        def host(cmd: list[str], **_: object) -> SimpleNamespace:
            said, code = "", 0
            if cmd[0] == "gh":
                verbs.append(cmd[2])
                if cmd[2] == "edit":
                    now["base"] = cmd[-1]
                elif cmd[2] == "view":
                    said = json.dumps({
                        "state": state, "headRefOid": "1" * 40, "baseRefName": now["base"],
                        "isCrossRepository": False, "mergeStateStatus": "BLOCKED",
                        "reviewDecision": "CHANGES_REQUESTED", "latestReviews": []})
                elif cmd[2] == "merge":
                    code = int(blocked)
            return SimpleNamespace(returncode=code, stdout=said, stderr="")

        cfg = Config.load(self.root)
        with mock.patch.object(merge.subprocess, "run", side_effect=host), \
                mock.patch.object(merge, "_sleep"), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            return merge.merge_wave(cfg, [d], pushed=None if mark else set()), verbs

    def test_whatever_a_merge_attempt_writes_first_the_record_goes_before_it(self) -> None:
        marked = {"merge_eligible": True}
        for writes, rec, how in (("its mark", {}, {}),
                                 ("the base", {"base": "line"}, {"mark": False, "base": "line"}),
                                 ("the remarks", marked, {"blocked": True}),
                                 ("no remarks any more", {**marked, "remarks": True}, {})):
            with self.subTest(writes=writes):
                self._afresh()
                d = self._published(**rec)
                before = _tree(d)
                self._merge(d, **how)
                self.assertNotEqual(_tree(d), before, "the attempt wrote nothing")
                self.assertEqual((self._reads(), self._records()), (state.COMPLETE, []))

    def test_one_that_finds_nothing_to_do_leaves_it(self) -> None:
        d = self._published()
        kept, before = self._record().read_bytes(), _tree(d)
        self.assertEqual(self._merge(d, state="MERGED"), (0, ["view"]))
        self.assertEqual((self._record().read_bytes(), _tree(d)), (kept, before))

    @unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
    def test_one_whose_record_cannot_go_stops_before_the_pr_is_touched(self) -> None:
        d = self._published()
        before = _tree(d)
        (self.results / RECORDS).chmod(0o500)
        self.addCleanup(os.chmod, self.results / RECORDS, 0o755)
        self.assertEqual(self._merge(d), (1, ["view"]))
        self.assertEqual((self._reads(), _tree(d)), (state.COMPLETE, before))

    def _cleanup(self, *args: str, issue: str = "CLOSED",
                 plants: dict[str, str] | None = None) -> sp.CompletedProcess:
        """`pdca cleanup`, whose issue is ``issue`` and whose PR is merged. ``plants``: what
        appears in the bundle while the host is asked."""
        self._configure(extra=TRACKER)
        self._gh(issue_view=f"""echo '{{"state": "{issue}", "stateReason": "COMPLETED"}}'""",
                 pr_view=_plants(self.results / "issue_7", plants or {})
                 + """echo '{"state": "MERGED"}'""")
        return self._pdca("cleanup", "7", *args)

    def test_cleanup_removes_it_before_it_writes(self) -> None:
        notes = json.dumps({"title": "t"})
        resolved = json.dumps({"title": "t", "resolved": {"github_state": "CLOSED"}})
        for was, files, issue, reads in (
                (state.AWAITING_SIGNOFF, None, "CLOSED", state.DISCONTINUED),
                (state.UNPLANNED, notes, "CLOSED", state.RESOLVED),
                (state.RESOLVED, resolved, "OPEN", state.UNPLANNED)):
            with self.subTest(was=was):
                self._afresh()
                if files is None:
                    self._clean_leftover(was)
                else:                                    # a tracker item with no brief yet
                    d = self.results / "issue_7"
                    d.mkdir()
                    _write(d, {"notes.json": files})
                    self._configure(row=self._script(waits=True))
                    self._killed("gates", "7")
                self.assertEqual((self._reads(), len(self._records())), (was, 1))
                got = self._cleanup("--apply", issue=issue)
                self.assertEqual((got.returncode, self._reads()), (0, reads), got.stderr)
                self.assertEqual(self._records(), [])

    def test_cleanup_leaves_it_where_it_writes_nothing(self) -> None:
        d = self._published()
        kept, before = self._record().read_bytes(), _tree(d)
        for args in ((), ("--apply",)):                  # a plan, then an issue closed
            got = self._cleanup(*args, issue="OPEN")
            self.assertEqual(got.returncode, 0, got.stderr)
            self.assertEqual(self._gh_ran("issue close"), bool(args), got.stdout)
            self.assertEqual((self._record().read_bytes(), _tree(d)), (kept, before))

    def test_cleanup_asks_again_before_it_closes_an_issue(self) -> None:
        self._published()
        got = self._cleanup("--apply", issue="OPEN", plants={"tracker-comment.md": "x\n"})
        self.assertIn("comment + close as completed", got.stdout)    # planned while it was asked
        self.assertEqual(got.returncode, 1, got.stderr)
        self.assertIn("issue_7 is held", got.stderr)
        self.assertFalse(self._gh_ran("issue close"), got.stdout)
        self.assertEqual((self._reads(), len(self._records())), (state.HELD, 1))

    def test_cleanup_does_not_touch_a_held_bundle(self) -> None:
        d = self._held_bundle()
        before = _tree(d)
        got = self._cleanup("--apply", issue="OPEN")
        self.assertEqual(got.returncode, 1, got.stderr)
        self.assertIn("issue_7 is held", got.stdout)
        self.assertFalse(self._gh_ran("issue close") or self._gh_ran("issue view"))
        self.assertEqual((self._reads(), _tree(d), len(self._records())), (state.HELD, before, 1))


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
        self._bundle("8")
        self._configure(builder=self._script(BUILDS))
        got = self._pdca("run", "8")
        self.assertEqual((got.returncode, self._reads("8")), (0, state.AWAITING_SIGNOFF),
                         got.stderr)
        self.assertEqual(self._records(), [])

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

    def test_a_window_that_cannot_be_recorded_is_not_opened(self) -> None:
        self._reach(state.AWAITING_SIGNOFF, "9", target="")
        shutil.rmtree(self.results / RECORDS, ignore_errors=True)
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
        for i in ("7", "8"):
            self._reach(state.AWAITING_SIGNOFF, i, target="")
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
        for was, files, commands in (
                (state.BUILT, {}, (("run", "7"), ("gates", "7"), ("flow", "7"), ("split", "7"))),
                (state.AWAITING_SIGNOFF, {"signoff-decision": "discontinue\n"},
                 (("signoff", "7", "--discontinue"), ("flow", "7", "--max-passes", "3"))),
                (state.COMPLETE, TEXTS, (("publish", "7"), ("revalidate", "7")))):
            self._afresh()
            d = self._clean_leftover(was, files=files)
            self._configure(row=self._script())
            record, before = str(self._record()), _tree(d)
            (self.results / RECORDS).chmod(0o500)
            self.addCleanup(lambda: (self.results / RECORDS).is_dir()
                            and (self.results / RECORDS).chmod(0o755))
            for args in commands:
                with self.subTest(was=was, command=args[0]):
                    got = self._pdca(*args)
                    self.assertEqual(got.returncode, 1, got.stderr)
                    said = [ln for ln in got.stderr.splitlines() if record in ln]
                    self.assertEqual(len(said), 1, got.stderr)       # once, not in every pass
                    # `revalidate` writes nothing but its stamp, once its rows have run.
                    self.assertEqual(self._ran(), args[0] == "revalidate")
                    self.assertEqual((_tree(d), self._reads()), (before, was))
                    self.assertEqual(self._pushed(), ["main"])
            (self.results / RECORDS).chmod(0o755)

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

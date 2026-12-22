"""The STOP guard requires its shell parser, bashwalker (#957, ADR-0024).

`.claude/hooks/builder_guard.py` judges a command line only in a process that has loaded
bashwalker: ``import bashwalker`` raised nothing and the module has ``walk`` and
``ParseRefused``. Today's rules still decide (#898 moves the reading onto the parser).
Started by an interpreter that lacks it, the hook re-runs itself once, under the first of
these that exists: ``$PDCA_GUARD_PYTHON``; ``<root>/.venv/bin/python3`` or
``<root>/.venv/Scripts/python.exe`` of the instance it sits in; the same two under
``$CLAUDE_PROJECT_DIR``. With no interpreter that loads it, a line that names ``gh`` as a
word is blocked and any other is allowed, and nothing exits with anything but 0 or 2. The
driver tells every leaf it spawns which Python has the parser (``PDCA_GUARD_PYTHON``).

Every cell runs the REAL hook file as a subprocess (in place, or copied into a temp root
with or without a ``.venv``), or the real ``leaves._invoke`` and ``guard.shim_env``. An
interpreter the hook can find is a ``/bin/sh`` wrapper that records each start and runs this
test's own interpreter, with its site-packages (``HAS``) or without them (``LACKS``). The
interpreter that starts the hook is made to lack the parser by a ``PYTHONPATH`` entry whose
``bashwalker`` cannot be loaded: offline, and nothing is uninstalled. Nothing this change
adds is imported, so with the change reverted the module loads and its cells fail on what
they assert.

Cells that need a real bashwalker skip, naming it, when this interpreter cannot load it
(:func:`require_bashwalker`, shared with the guard cells of test_guard_shim.py,
test_driver_slice.py and test_builder_sandbox_claude.py). The others run anywhere, so a run
of this file is never all skips.
"""

from __future__ import annotations

import ast
import functools
import importlib.util
import json
import os
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from pdca_harness import guard, leaves
from pdca_harness.config import Config, LeafConfig

#: template/ in the template repository, or a rendered instance's root.
ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / ".claude" / "hooks" / "builder_guard.py"
#: The template repository, which holds docs/design/; None in a rendered instance.
REPO = ROOT.parent if (ROOT / "pyproject.toml.jinja").is_file() else None
PIN = "bashwalker==0.2.1"

#: They steer the hook's search, or mark a re-run: no cell inherits them from whoever runs
#: the suite (a leaf the driver spawned carries PDCA_GUARD_PYTHON).
STEERING = ("PDCA_GUARD_PYTHON", "CLAUDE_PROJECT_DIR", "PDCA_GUARD_RERUN")
#: Seconds one hook run may take here: above the hook's own bound on its child, which is
#: below Claude Code's 60 s hook timeout, so a child that hangs is the hook's to end.
TIMEOUT = 120

#: Main's two messages, verbatim (b968224, template/.claude/hooks/builder_guard.py:40-49).
BLOCK = ("Blocked by the builder STOP discipline: the Do beat must not mark a PR ready or "
         "merge it. Push and open a DRAFT PR instead; the ready-mark happens at human Check "
         "sign-off (docs 03 §Do).")
SUBST = ("Blocked by the builder STOP discipline: `gh pr` with command substitution cannot "
         "be statically verified — write the gh arguments literally.")
#: Main's verdicts, recorded with b968224's hook in both modes: (line, exit, stderr).
UNCHANGED = (
    ("gh pr merge 5", 2, BLOCK),
    ("gh pr ready 5", 2, BLOCK),
    ("gh pr review 5 --approve", 2, BLOCK),
    ("timeout 30 gh pr merge 123", 2, BLOCK),
    ("git push origin feat && gh pr ready 123", 2, BLOCK),
    ("gh pr view $(echo 5)", 2, SUBST),
    ("gh pr comment 5 --body 'x; gh pr merge 5'", 2, BLOCK),   # today's false block
    ("bash -c 'cd x && gh pr merge 5'", 2, BLOCK),
    ("gh pr create --draft --body 'see [x](`y`)'", 2, SUBST),
    ("gh pr view 5", 0, ""),
    ("gh pr create --draft --fill", 0, ""),
    ("gh issue list", 0, ""),
    ("FOO=1 gh pr merge 5", 0, ""),                             # today's false allow (#898)
    ("ls -la", 0, ""),
    ("git status", 0, ""),
    ("git checkout gh-pages", 0, ""),
)
#: What the block for a missing parser says: what blocked, what is missing, how to fix it.
NO_PARSER_WORDS = ("STOP discipline", "bashwalker", "make install", "scripts/install.ps1",
                   "PDCA_GUARD_PYTHON")
#: Stdin that holds no tool call: unparseable (truncated too), no object, no command string.
NO_TOOL_CALL = (b"", b"not json", b'{"tool_input":{"command":"gh pr merge 5"', b"[]", b'"x"',
                b'{"tool_input":null}', b'{"tool_input":"gh pr merge 5"}',
                b'{"tool_input":{"command":5}}', b'{"tool_input":{"command":""}}')
#: The bodies of the interpreters a hook can find.
HAS = f'exec "{sys.executable}" "$@"'
LACKS = f'exec "{sys.executable}" -S "$@"'   # -S: no site-packages, so no bashwalker
EXIT1 = "exit 1"
HANG = "exec sleep 600"
#: `bashwalker` packages that cannot be loaded, put first on PYTHONPATH: the import raises
#: an ImportError, raises something else, or yields a module without `walk`.
SHADOWS = {
    "ImportError": "raise ImportError('bashwalker: a test shadow')\n",
    "OSError": "raise OSError('tree_sitter: cannot load its native extension (a test shadow)')\n",
    "no walk": "class ParseRefused(Exception):\n    pass\n",
}


@functools.cache
def _parser_missing() -> str:
    """Why this interpreter cannot load the guard's parser the way the hook's re-run loads
    it (isolated, ``-I``), or "" when it can."""
    probe = "import bashwalker as b; b.walk; b.ParseRefused"
    try:
        r = sp.run([sys.executable, "-I", "-c", probe], capture_output=True, text=True,
                   timeout=TIMEOUT)
    except (OSError, sp.SubprocessError) as exc:
        return f"{type(exc).__name__}: {exc}"
    lines = r.stderr.strip().splitlines()
    return "" if r.returncode == 0 else (lines[-1] if lines else f"exit {r.returncode}")


def require_bashwalker(test: unittest.TestCase) -> None:
    """Skip ``test`` when this interpreter cannot load bashwalker, the STOP guard's parser.

    Without it the guard blocks every line that names `gh` (#957, ADR-0024), so a cell that
    needs such a line allowed, or the parser found, cannot hold. Asked as the hook's re-run
    asks: ``python -I``, so neither PYTHONPATH nor user site-packages count."""
    why = _parser_missing()
    if why:
        test.skipTest(f"needs bashwalker, the STOP guard's parser, which {sys.executable} "
                      f"cannot load with -I ({why}): run the suite with an instance's "
                      f".venv/bin/python3 after `make install`, or a Python with {PIN}")


def _cfg(root: Path) -> Config:
    """A stub instance at ``root``, as test_guard_shim.py builds one."""
    return Config(root=root, bundle_root=root / "results", process_dir=root / "process",
                  templates_dir=root / "templates", default_branch="main",
                  tracker_system="github", tracker_url="", issue_id_example="1",
                  builder=LeafConfig(mode="stub"), reviewer=LeafConfig(mode="stub"))


def _env(**extra: str) -> dict[str, str]:
    """This process's environment without what steers the hook's search, plus ``extra``."""
    env = {k: v for k, v in os.environ.items() if k not in STEERING}
    env.update(extra)
    return env


def _text(data: bytes) -> str:
    return data.decode("utf-8", "replace")


def _shadow(where: Path, kind: str) -> str:
    """``where``, made a PYTHONPATH entry whose `bashwalker` cannot be loaded."""
    (where / "bashwalker").mkdir(parents=True)
    (where / "bashwalker" / "__init__.py").write_text(SHADOWS[kind], encoding="utf-8")
    return str(where)


def _frontmatter(path: Path) -> dict[str, str]:
    """The top-level ``key: value`` lines of a Markdown file's frontmatter."""
    lines = path.read_text(encoding="utf-8").splitlines()
    end = lines.index("---", 1) if lines[:1] == ["---"] else 0
    pairs = (line.split(":", 1) for line in lines[1:end]
             if ":" in line and not line.startswith((" ", "-")))
    return {key.strip(): value.strip() for key, value in pairs}


class _HookCase(unittest.TestCase):
    """Runs a hook file as Claude Code does (the tool call as JSON on stdin) or as the `gh`
    shim does (``--command``), and holds every run to exit 0 or 2."""

    def setUp(self) -> None:
        if not HOOK.is_file():
            self.skipTest("this instance was rendered without the guard hook "
                          "(ship_merge_guard = false)")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self._made = 0

    def _name(self, stem: str) -> Path:
        self._made += 1
        return self.tmp / f"{stem}{self._made}"

    def run_hook(self, hook: Path, command: str, mode: str, env: dict[str, str], *,
                 stdin: bytes | None = None) -> sp.CompletedProcess:
        """``hook`` run by this interpreter on ``command``, in ``mode`` "json" or
        "command"; ``stdin``, when given, is sent instead of the JSON tool call."""
        if mode == "json":
            argv = [sys.executable, str(hook)]
            data = stdin if stdin is not None else json.dumps(
                {"tool_name": "Bash", "tool_input": {"command": command}}).encode("utf-8")
        else:
            argv, data = [sys.executable, str(hook), "--command", command], b""
        r = sp.run(argv, input=data, capture_output=True, env=env, timeout=TIMEOUT)
        self.assertIn(r.returncode, (0, 2), f"{mode} {command or stdin!r} exited "
                      f"{r.returncode}, which Claude Code reads as allow\n{_text(r.stderr)}")
        return r

    def root(self) -> Path:
        """A new instance root that holds a copy of the hook, and no .venv."""
        root = self._name("root")
        (root / ".claude" / "hooks").mkdir(parents=True)
        shutil.copy2(HOOK, root / ".claude" / "hooks" / "builder_guard.py")
        return root

    @staticmethod
    def hook_in(root: Path) -> Path:
        return root / ".claude" / "hooks" / "builder_guard.py"

    def lacking(self, kind: str = "ImportError") -> str:
        """A PYTHONPATH entry that makes this interpreter lack the parser (:data:`SHADOWS`)."""
        return _shadow(self._name("shadow"), kind)

    def interpreter(self, path: Path, body: str) -> Path:
        """An interpreter at ``path``: a script that records each start, then runs
        ``body``. Returns the record, which :meth:`starts` counts."""
        record = self._name("starts")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'#!/bin/sh\necho started >> "{record}"\n{body}\n', encoding="utf-8")
        path.chmod(0o755)
        return record

    @staticmethod
    def starts(record: Path) -> int:
        return len(record.read_text(encoding="utf-8").splitlines()) if record.exists() else 0

    def assert_judged(self, r: sp.CompletedProcess, rc: int, message: str, what: str) -> None:
        """``r`` is main's verdict: exit ``rc``, ``message`` (or nothing) on stderr, and
        nothing on stdout."""
        self.assertEqual((r.returncode, _text(r.stderr)), (rc, message + "\n" if message else ""),
                         what)
        self.assertEqual(r.stdout, b"", what)

    def assert_blocked_without_parser(self, r: sp.CompletedProcess, what: str) -> None:
        err = _text(r.stderr)
        self.assertEqual(r.returncode, 2, f"{what}: not blocked\n{err}")
        for word in NO_PARSER_WORDS:
            self.assertIn(word, err, f"{what}: the block does not say {word!r}")


class UnchangedVerdicts(_HookCase):
    """With the parser loaded, the hook judges every line as main did, in both modes. So
    does a child it re-ran itself under: the child's exit and stderr are passed on as they
    are."""

    def test_the_hook_judges_as_main_did(self) -> None:
        require_bashwalker(self)
        for command, rc, message in UNCHANGED:
            for mode in ("command", "json"):
                with self.subTest(command=command, mode=mode):
                    self.assert_judged(self.run_hook(HOOK, command, mode, _env()), rc,
                                       message, f"{mode} {command!r}")

    def test_a_re_run_passes_the_childs_verdict_on_unchanged(self) -> None:
        require_bashwalker(self)
        root = self.root()
        record = self.interpreter(root / ".venv" / "bin" / "python3", HAS)
        env = _env(PYTHONPATH=self.lacking())
        runs = 0
        for command, rc, message in UNCHANGED:
            for mode in ("command", "json"):
                with self.subTest(command=command, mode=mode):
                    runs += 1
                    self.assert_judged(self.run_hook(self.hook_in(root), command, mode, env),
                                       rc, message, f"{mode} {command!r}")
        self.assertEqual(self.starts(record), runs, "not one re-run per run, under the .venv")


class WithoutTheParser(_HookCase):
    """No interpreter the hook can reach loads the parser: a line whose raw text names `gh`
    as a word is blocked, saying what is missing and how to install it; any other line is
    allowed. `git checkout gh-pages` is the accepted over-block (allowed with the parser)."""

    def test_a_line_naming_gh_is_blocked_and_any_other_allowed(self) -> None:
        for kind in SHADOWS:
            hook = self.hook_in(self.root())
            env = _env(PYTHONPATH=self.lacking(kind))
            for mode in ("command", "json"):
                for command in ("gh pr view 5", "gh issue list", "git checkout gh-pages"):
                    with self.subTest(kind=kind, mode=mode, command=command):
                        self.assert_blocked_without_parser(
                            self.run_hook(hook, command, mode, env), f"{kind}, {mode}")
                for command in ("ls -la", "git status"):
                    with self.subTest(kind=kind, mode=mode, command=command):
                        r = self.run_hook(hook, command, mode, env)
                        self.assertEqual((r.returncode, _text(r.stderr)), (0, ""))

    def test_what_is_no_tool_call_exits_0_before_any_interpreter_is_started(self) -> None:
        root = self.root()
        record = self.interpreter(root / ".venv" / "bin" / "python3", HAS)
        env = _env(PYTHONPATH=self.lacking())
        for stdin in NO_TOOL_CALL:
            with self.subTest(stdin=stdin):
                r = self.run_hook(self.hook_in(root), "", "json", env, stdin=stdin)
                self.assertEqual((r.returncode, _text(r.stderr)), (0, ""))
        self.assertEqual(self.starts(record), 0, "an interpreter was started for no tool call")
        # The control: a tool call starts it, so the empty record above is no accident.
        self.run_hook(self.hook_in(root), "gh pr view 5", "json", env)
        self.assertEqual(self.starts(record), 1)


class Exits(_HookCase):
    """Nothing makes the hook exit with anything but 0 or 2 (:meth:`run_hook` holds every
    cell to that), and what is no tool call exits 0: main exited 1 on JSON that parses but
    is not one, which Claude Code reads as allow."""

    def test_no_tool_call_exits_0(self) -> None:
        for stdin in NO_TOOL_CALL:
            with self.subTest(stdin=stdin):
                r = self.run_hook(HOOK, "", "json", _env(), stdin=stdin)
                self.assertEqual(r.returncode, 0, _text(r.stderr))
        for argv in (["--command"], ["--command", ""]):
            with self.subTest(argv=argv):
                r = sp.run([sys.executable, str(HOOK), *argv], capture_output=True,
                           env=_env(), timeout=TIMEOUT)
                self.assertEqual(r.returncode, 0, _text(r.stderr))

    def test_the_hook_compiles_as_python_3_8(self) -> None:
        # So an old system `python3` reaches the search instead of a SyntaxError (exit 1).
        ast.parse(HOOK.read_text(encoding="utf-8"), filename=str(HOOK), feature_version=(3, 8))


class FindingTheParser(_HookCase):
    """Started by an interpreter that lacks the parser, the hook re-runs itself, once,
    under the first interpreter that exists in its order, and that child judges."""

    def assert_found(self, hook: Path, env: dict[str, str], record: Path) -> None:
        for mode in ("command", "json"):
            with self.subTest(mode=mode):
                self.assert_judged(self.run_hook(hook, "gh pr view 5", mode, env), 0, "", mode)
                self.assert_judged(self.run_hook(hook, "gh pr merge 5", mode, env), 2, BLOCK,
                                   mode)
        self.assertEqual(self.starts(record), 4, "each run starts the interpreter found once")

    def test_in_the_venv_of_the_instance_it_sits_in(self) -> None:
        require_bashwalker(self)
        root = self.root()
        record = self.interpreter(root / ".venv" / "bin" / "python3", HAS)
        self.assert_found(self.hook_in(root), _env(PYTHONPATH=self.lacking()), record)

    def test_named_by_PDCA_GUARD_PYTHON(self) -> None:
        require_bashwalker(self)
        python = self._name("elsewhere") / "python"
        record = self.interpreter(python, HAS)
        self.assert_found(self.hook_in(self.root()),
                          _env(PYTHONPATH=self.lacking(), PDCA_GUARD_PYTHON=str(python)), record)

    def test_in_the_venv_under_CLAUDE_PROJECT_DIR(self) -> None:
        require_bashwalker(self)
        project = self._name("project")
        record = self.interpreter(project / ".venv" / "bin" / "python3", HAS)
        self.assert_found(self.hook_in(self.root()),
                          _env(PYTHONPATH=self.lacking(), CLAUDE_PROJECT_DIR=str(project)),
                          record)

    def test_an_empty_PDCA_GUARD_PYTHON_counts_as_unset(self) -> None:
        require_bashwalker(self)
        root = self.root()
        record = self.interpreter(root / ".venv" / "bin" / "python3", HAS)
        self.assert_found(self.hook_in(root),
                          _env(PYTHONPATH=self.lacking(), PDCA_GUARD_PYTHON=""), record)

    def test_a_dangling_venv_link_is_passed_over(self) -> None:
        # The usual state of a .venv after the system Python it was built from is upgraded.
        require_bashwalker(self)
        root = self.root()
        (root / ".venv" / "bin").mkdir(parents=True)
        (root / ".venv" / "bin" / "python3").symlink_to(self.tmp / "python-since-removed")
        project = self._name("project")
        record = self.interpreter(project / ".venv" / "bin" / "python3", HAS)
        self.assert_found(self.hook_in(root),
                          _env(PYTHONPATH=self.lacking(), CLAUDE_PROJECT_DIR=str(project)),
                          record)

    def test_a_windows_venv_is_found_and_started(self) -> None:
        # Runs anywhere: the interpreter found lacks the parser, so it is started once and
        # the line is judged without the parser.
        root = self.root()
        record = self.interpreter(root / ".venv" / "Scripts" / "python.exe", LACKS)
        r = self.run_hook(self.hook_in(root), "gh pr view 5", "command",
                          _env(PYTHONPATH=self.lacking()))
        self.assert_blocked_without_parser(r, "a Windows .venv that lacks the parser")
        self.assertEqual(self.starts(record), 1)

    def test_a_windows_venv_with_the_parser_judges(self) -> None:
        require_bashwalker(self)
        root = self.root()
        record = self.interpreter(root / ".venv" / "Scripts" / "python.exe", HAS)
        self.assert_found(self.hook_in(root), _env(PYTHONPATH=self.lacking()), record)


class UnusableInterpreters(_HookCase):
    """Only the first interpreter that exists is started, and at most once: when it lacks
    the parser, fails, hangs or cannot start, the line is judged without the parser and no
    later candidate is tried. A set PDCA_GUARD_PYTHON is never second-guessed."""

    def setUp(self) -> None:
        super().setUp()
        self.inst = self.root()
        # What a fall-back would start: the instance's own .venv, which has the parser.
        self.venv = self.interpreter(self.inst / ".venv" / "bin" / "python3", HAS)
        self.env = _env(PYTHONPATH=self.lacking())

    def judge(self, mode: str = "command", **extra: str) -> sp.CompletedProcess:
        return self.run_hook(self.hook_in(self.inst), "gh pr view 5", mode,
                             {**self.env, **extra})

    def test_one_lacking_the_parser_is_started_exactly_once(self) -> None:
        python = self._name("lacks") / "python"
        record = self.interpreter(python, LACKS)
        for runs, mode in enumerate(("command", "json"), 1):
            with self.subTest(mode=mode):
                self.assert_blocked_without_parser(
                    self.judge(mode, PDCA_GUARD_PYTHON=str(python)), mode)
                self.assertEqual(self.starts(record), runs)
        self.assertEqual(self.starts(self.venv), 0, "fell back after PDCA_GUARD_PYTHON failed")

    def test_an_instance_venv_lacking_the_parser_is_not_passed_over(self) -> None:
        root = self.root()
        record = self.interpreter(root / ".venv" / "bin" / "python3", LACKS)
        project = self._name("project")
        later = self.interpreter(project / ".venv" / "bin" / "python3", HAS)
        r = self.run_hook(self.hook_in(root), "gh pr view 5", "command",
                          {**self.env, "CLAUDE_PROJECT_DIR": str(project)})
        self.assert_blocked_without_parser(r, "an instance .venv that lacks the parser")
        self.assertEqual(self.starts(record), 1)
        self.assertEqual(self.starts(later), 0, "the $CLAUDE_PROJECT_DIR .venv was tried too")

    def test_a_child_that_fails_or_hangs_gives_no_verdict(self) -> None:
        for name, body in (("exits-1", EXIT1), ("hangs", HANG)):
            with self.subTest(name):
                python = self._name(name) / "python"
                record = self.interpreter(python, body)
                began = time.monotonic()
                r = self.judge(PDCA_GUARD_PYTHON=str(python))
                self.assertLess(time.monotonic() - began, 60, "past Claude Code's hook timeout")
                self.assert_blocked_without_parser(r, name)
                self.assertEqual(self.starts(record), 1)
        self.assertEqual(self.starts(self.venv), 0, "fell back after PDCA_GUARD_PYTHON failed")

    def test_one_that_cannot_be_started_is_final(self) -> None:
        plain = self._name("not-executable")
        plain.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        plain.chmod(0o644)
        for python in (plain, self._name("gone") / "python"):
            with self.subTest(python=python.name):
                self.assert_blocked_without_parser(self.judge(PDCA_GUARD_PYTHON=str(python)),
                                                   str(python))
        self.assertEqual(self.starts(self.venv), 0, "fell back after PDCA_GUARD_PYTHON failed")

    def test_a_relative_PDCA_GUARD_PYTHON_starts_nothing_and_says_why(self) -> None:
        # A `python3` first on PATH records any start a relative value would get.
        bin_dir = self._name("bin")
        on_path = self.interpreter(bin_dir / "python3", HAS)
        r = self.judge(PDCA_GUARD_PYTHON="python3",
                       PATH=f"{bin_dir}{os.pathsep}{self.env.get('PATH', '')}")
        self.assert_blocked_without_parser(r, "a relative PDCA_GUARD_PYTHON")
        self.assertIn("must be an absolute path", _text(r.stderr))
        self.assertEqual((self.starts(on_path), self.starts(self.venv)), (0, 0))


class DriverEnv(unittest.TestCase):
    """A leaf the driver spawns through leaves._invoke is told, in PDCA_GUARD_PYTHON, the
    driver's own interpreter when that one can find the parser. A value it would get anyway
    is kept, a drop_env naming the key wins, and the driver never loads the parser."""

    STUB = ('#!/bin/sh\n'
            'if [ "${PDCA_GUARD_PYTHON+set}" = set ]; then printf "set:%s" "$PDCA_GUARD_PYTHON"\n'
            'else printf unset; fi > guard-python.txt\n')

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.cfg = _cfg(self.tmp)
        self.stub = self.tmp / "leaf.sh"
        self.stub.write_text(self.STUB, encoding="utf-8")
        self.stub.chmod(0o755)
        self.workdir = self.tmp / "work"
        self.workdir.mkdir()
        # Whoever runs the suite may be a leaf the driver spawned: start without the key.
        patcher = mock.patch.dict(os.environ)
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop("PDCA_GUARD_PYTHON", None)

    def seen(self, env: dict | None = None, drop: tuple[str, ...] = ()) -> str:
        """What a leaf spawned with ``env`` and ``drop_env`` finds in PDCA_GUARD_PYTHON."""
        leaf = LeafConfig(mode="command", family="generic", argv=[str(self.stub)],
                          interactive=True)
        out = self.workdir / "guard-python.txt"
        out.unlink(missing_ok=True)
        leaves._invoke(leaf, self.workdir, "TASK-PROMPT", cfg=self.cfg, env=env, drop_env=drop)
        return out.read_text(encoding="utf-8")

    def test_a_leaf_is_told_the_drivers_interpreter(self) -> None:
        require_bashwalker(self)
        overlay, blank = {"PDCA_TEST_OVERLAY": "1"}, {"PDCA_GUARD_PYTHON": ""}
        self.assertEqual(self.seen(), f"set:{sys.executable}")
        self.assertEqual(self.seen(overlay), f"set:{sys.executable}")
        self.assertEqual(self.seen(blank), f"set:{sys.executable}", "an empty value is none")
        self.assertEqual((overlay, blank),
                         ({"PDCA_TEST_OVERLAY": "1"}, {"PDCA_GUARD_PYTHON": ""}),
                         "the env given to _invoke was changed")
        # The probe finds the parser, and still a drop_env that names the key wins.
        self.assertEqual(self.seen(drop=("PDCA_GUARD_PYTHON",)), "unset")

    def test_a_value_the_leaf_gets_anyway_is_kept(self) -> None:
        self.assertEqual(self.seen({"PDCA_GUARD_PYTHON": "/opt/given/python"}),
                         "set:/opt/given/python")
        os.environ["PDCA_GUARD_PYTHON"] = "/opt/inherited/python"
        self.assertEqual(self.seen(), "set:/opt/inherited/python")
        self.assertEqual(self.seen({"PDCA_TEST_OVERLAY": "1"}), "set:/opt/inherited/python")

    def test_a_drop_env_naming_the_key_wins(self) -> None:
        os.environ["PDCA_GUARD_PYTHON"] = "/opt/inherited/python"
        self.assertEqual(self.seen(drop=("PDCA_GUARD_PYTHON",)), "unset")

    def test_the_driver_never_loads_the_parser(self) -> None:
        # In a fresh interpreter, as test_sweep_import_light.py checks a module's footprint:
        # one this suite has loaded cannot hide one, and the package is this checkout's.
        require_bashwalker(self)
        spec = importlib.util.find_spec("pdca_harness")   # found, not imported
        package = Path(next(iter(spec.submodule_search_locations))).resolve()
        env = {k: v for k, v in os.environ.items() if not k.startswith("PDCA_")}
        env["PYTHONPATH"] = str(package.parent)
        code = (
            "import json, sys\n"
            "from pathlib import Path\n"
            "import pdca_harness\n"
            "from pdca_harness import leaves\n"
            "from pdca_harness.config import Config, LeafConfig\n"
            "root, stub = Path(sys.argv[1]), sys.argv[2]\n"
            "cfg = Config(root=root, bundle_root=root / 'results', process_dir=root / 'p',\n"
            "             templates_dir=root / 't', default_branch='main',\n"
            "             tracker_system='github', tracker_url='', issue_id_example='1',\n"
            "             builder=LeafConfig(mode='stub'), reviewer=LeafConfig(mode='stub'))\n"
            "leaf = LeafConfig(mode='command', family='generic', argv=[stub],\n"
            "                  interactive=True)\n"
            "leaves._invoke(leaf, root, 'TASK-PROMPT', cfg=cfg)\n"
            "print(json.dumps([pdca_harness.__file__,\n"
            "                  (root / 'guard-python.txt').read_text(encoding='utf-8'),\n"
            "                  sorted(m for m in sys.modules if m.split('.')[0] in\n"
            "                         ('bashwalker', 'tree_sitter', 'tree_sitter_bash'))]))\n")
        r = sp.run([sys.executable, "-c", code, str(self.workdir), str(self.stub)],
                   cwd=package.parent, env=env, capture_output=True, text=True,
                   timeout=TIMEOUT)
        self.assertEqual(r.returncode, 0, r.stderr)
        file, seen, loaded = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(Path(file).resolve().parent, package,
                         "the fresh interpreter imported another copy of the package")
        self.assertEqual(seen, f"set:{sys.executable}", "the leaf was not told the interpreter")
        self.assertEqual(loaded, [], "the driver loaded the guard's parser")


class Shim(unittest.TestCase):
    """The `gh` PATH shim of a non-claude builder asks the same hook, so a `gh` call is
    blocked through it exactly when the hook blocks it, a missing parser included."""

    def setUp(self) -> None:
        if not HOOK.is_file():
            self.skipTest("this instance was rendered without the guard hook "
                          "(ship_merge_guard = false)")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        root = self.tmp / "inst"                    # no .venv: nothing the hook can find
        (root / ".claude" / "hooks").mkdir(parents=True)
        shutil.copy2(HOOK, root / ".claude" / "hooks" / "builder_guard.py")
        self.cfg = _cfg(root)
        # A fake "real gh": records its argv, so a call the shim let through shows.
        fake = self.tmp / "bin" / "gh"
        fake.parent.mkdir()
        self.marker = self.tmp / "gh-ran.txt"
        fake.write_text(f'#!/bin/sh\necho "$@" >> "{self.marker}"\n', encoding="utf-8")
        fake.chmod(0o755)
        self.path = f"{fake.parent}{os.pathsep}{os.environ.get('PATH', '')}"

    def gh(self, args: str, **extra: str) -> sp.CompletedProcess:
        """``gh <args>`` through the shim ``guard.shim_env`` puts first on PATH."""
        with mock.patch.dict(os.environ, {"PATH": self.path}):
            shimmed = guard.shim_env(self.cfg, None)
        self.assertNotEqual(shimmed.get("PATH", self.path), self.path, "no shim was set up")
        env = {**_env(**extra), "PATH": shimmed["PATH"]}
        return sp.run(["sh", "-c", f"gh {args}"], env=env, capture_output=True, text=True,
                      timeout=TIMEOUT)

    def ran(self) -> str:
        return self.marker.read_text(encoding="utf-8") if self.marker.exists() else ""

    def test_with_the_parser_a_read_runs_and_a_merge_does_not(self) -> None:
        require_bashwalker(self)
        view = self.gh("pr view 5")
        self.assertEqual(view.returncode, 0, view.stderr)
        self.assertIn("pr view 5", self.ran())
        merge = self.gh("pr merge 5")
        self.assertEqual(merge.returncode, 2, merge.stderr)
        self.assertIn(BLOCK, merge.stderr)
        self.assertNotIn("pr merge", self.ran(), "a blocked call reached gh")

    def test_without_the_parser_a_read_is_blocked_before_gh(self) -> None:
        view = self.gh("pr view 5", PYTHONPATH=_shadow(self.tmp / "shadow", "ImportError"))
        self.assertEqual(view.returncode, 2, view.stderr)
        for word in NO_PARSER_WORDS:
            self.assertIn(word, view.stderr)
        self.assertEqual(self.ran(), "", "a blocked call reached gh")

    def test_a_missing_hook_leaves_the_env_unchanged(self) -> None:
        bare = _cfg(self.tmp / "bare")
        with mock.patch.dict(os.environ, {"PATH": self.path}):
            self.assertEqual(guard.shim_env(bare, {"A": "1"}), {"A": "1"})


class Content(unittest.TestCase):
    """The pin, and the ADR that allows it: supplementary, they read files only."""

    def test_the_template_pins_the_parser_exactly(self) -> None:
        if REPO is not None:
            text = (ROOT / "pyproject.toml.jinja").read_text(encoding="utf-8")
            line = next((ln for ln in text.splitlines() if ln.startswith("dependencies")), "")
            m = re.match(r"dependencies\s*=\s*(\[[^\]]*\])", line)
            self.assertIsNotNone(m, f"pyproject.toml.jinja has no dependencies list: {line!r}")
            deps = ast.literal_eval(m[1])
        else:   # a rendered instance, where this suite runs under render-check
            pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
            deps = pyproject["project"]["dependencies"]
        self.assertEqual(deps, [PIN])

    def test_adr_0024_supersedes_adr_0008(self) -> None:
        if REPO is None:
            self.skipTest("a rendered instance has no docs/design/: the ADRs live in the "
                          "template repository")
        adrs = REPO / "docs" / "design" / "adr"
        found = sorted(adrs.glob("0024-*.md"))
        self.assertEqual(len(found), 1, found)
        new = _frontmatter(found[0])
        self.assertEqual((new.get("status"), new.get("supersedes"), new.get("decided")),
                         ("Accepted", "0008", "2026-11-14"))
        old = _frontmatter(adrs / "0008-stdlib-only-python.md")
        self.assertEqual((old.get("status"), old.get("superseded-by")), ("Superseded", "0024"))
        index = (adrs / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"[0024]({found[0].name})", index)
        row = next(ln for ln in index.splitlines() if ln.startswith("| [0008]"))
        self.assertIn("Superseded by 0024", row)


if __name__ == "__main__":
    unittest.main()

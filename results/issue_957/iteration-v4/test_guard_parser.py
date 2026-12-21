"""The STOP guard reads a shell line through bashwalker (issue #957, ADR-0024).

Runs the REAL hook (`.claude/hooks/builder_guard.py`) as a subprocess, in `--command` and
stdin-JSON mode, and asserts only on its exit code and stderr, on what a fake `gh` behind the
real `guard.shim_env` shim received, and on file contents. It imports nothing the change adds,
so with the change reverted it runs today's hook and fails on its verdicts.

Which interpreter has the parser is part of what is tested, so no fixture depends on what the
system Python has installed. "A Python without bashwalker" is this interpreter started with
`-I -S` (no site-packages, no PYTHONPATH) or a script that starts it so; "a Python with it" is
a script that execs this interpreter, which the runner must have bashwalker in (`make
install`; CI installs it). A parser that cannot be imported is a directory first on PYTHONPATH
whose `bashwalker` package raises ImportError; one reachable only through PYTHONPATH is the
runner's own, put there for a script that starts this interpreter with `-S`. Nothing is
uninstalled.

Run from the template root:  PYTHONPATH=src python3 -m unittest tests.test_guard_parser
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

from pdca_harness import guard, leaves
from pdca_harness.config import Config, LeafConfig

TEMPLATE = Path(__file__).resolve().parents[1]
HOOK = TEMPLATE / ".claude" / "hooks" / "builder_guard.py"
# This interpreter with nothing but the standard library: no site-packages, no PYTHONPATH.
NO_PARSER = (sys.executable, "-I", "-S")
TIMEOUT = 120

# The guard's own text for the ready/merge rule; a line it cannot read must not get it.
READY_MERGE = "mark a PR ready or merge it"
# Its text for the rule on a `gh pr` command with a command substitution.
SUBSTITUTION = "`gh pr` with command substitution"
# Where a fixture's hook would look for an interpreter besides the one that started it.
LOOKUP_ENV = ("PDCA_GUARD_PYTHON", "CLAUDE_PROJECT_DIR")

CONTINUED_GH = "gh pr view 5 \\\n --web"
OVERSIZED_GH = "gh pr view 5 # " + "x" * 9000          # over bashwalker's 8 KiB bound
QUOTED_MERGE = "gh pr comment 5 --body 'x; gh pr merge 5'"
# `--approve` approves only as a word of its own: a review comment whose body mentions it
# approves nothing, and a real approval stays one when a body over two lines comes first.
REVIEW_COMMENT = 'gh pr review 5 --comment --body "Thanks.\nI will --approve once CI is green."'
REVIEW_APPROVAL = 'gh pr review 5 --body "LGTM\nship it" --approve'

MUST_BLOCK = (
    "gh pr ready 5",
    "gh pr merge 5",
    "gh pr review 5 --approve",
    "timeout 30 gh pr merge 123",
    "git push origin feat && gh pr ready 123",
    "gh pr $(echo ready) 5",
    "command gh pr merge 5",
    'echo "$(gh pr merge 5)"',            # the inner command is an invocation of its own
    CONTINUED_GH,                         # untrusted (backslash-newline), names gh
    OVERSIZED_GH,                         # refused, names gh
    "$(which gh) pr view 5",              # a command word that is not literal, names gh
    "FOO=1 gh pr merge 5",                # an assignment no longer hides the command word
    REVIEW_APPROVAL,                      # the flag after a body over two lines
    'gh pr review 5 --approve --body "LGTM\nship it"',
    "gh pr review 5 --approve=true",
    "g$''h pr merge 5",                   # not literal, yet bash runs `gh pr merge 5`
)
MUST_ALLOW = (
    QUOTED_MERGE,                         # quoted text is not a command
    "gh pr create --draft --fill",
    "gh pr view 5",
    "gh issue list",
    "git push origin HEAD",
    "git push origin feat",
    "git commit -m 'refuse gh pr merge now'",
    "ls \\\n -la",                        # untrusted, but names no gh
    "cat <<-EOF\n\tx\n\tEOF",             # untrusted, but names no gh
    "$(which python3) -V",                # a command word that is not literal, no gh
    'gh pr view "$PR"',
    'gh pr create --draft --title "$T"',
    "gh pr view ~/x",                     # not literal, but no substitution: as today
    "gh pr comment 5 --body 'see $(x)'",  # single-quoted: literal
    REVIEW_COMMENT,                       # the body only mentions the flag
    'gh pr review 5 --comment --body "I will --approve once CI is green."',
    # The command word is the walker's, `timeout` / `env`, not the word after it: here
    # that word is the wrapper's argument, and its being a variable is #898's rule.
    'timeout "$T" gh pr view 5',
    'env "$X" gh pr list',
    'timeout 30 "$TOOL" --flag; gh issue list',
)
# Today's verdicts on forms this change leaves to #898 (the `gh` allow-list).
UNCHANGED = (
    ("bash -c 'gh pr merge 5'", 0),
    ("gh secret set X", 0),
    ("gh pr create --title x", 0),
    ("/usr/bin/gh pr merge 5", 0),
    ("nice -n 10 gh pr merge 5", 0),
    ("env FOO=1 gh pr merge 5", 0),
    ("gh pr -R o/r merge 5", 0),
    ("exec gh pr merge 5", 0),
    ("timeout 30 $(which gh) pr merge 5", 0),   # the walker's command word is `timeout`
    ("gh pr create --draft --body \"$(cat <<'EOF'\nbody\nEOF\n)\"", 2),
)


def _env(**extra: str) -> dict[str, str]:
    """This process's environment without the interpreter lookup a fixture controls."""
    env = {k: v for k, v in os.environ.items() if k not in LOOKUP_ENV}
    env.update(extra)
    return env


def _hook(line: str, *, json_mode: bool = False, hook: Path = HOOK,
          launcher: tuple[str, ...] = (sys.executable,), env: dict | None = None,
          timeout: int = TIMEOUT) -> sp.CompletedProcess:
    """The hook's verdict on ``line``: a tool call on stdin, or ``--command``."""
    argv = [*launcher, str(hook)]
    payload = None
    if json_mode:
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": line}})
    else:
        argv += ["--command", line]
    return sp.run(argv, input=payload, capture_output=True, text=True,
                  env=_env() if env is None else env, timeout=timeout)


def _python(path: Path, *flags: str, log: Path | None = None) -> Path:
    """An executable at ``path`` that starts this interpreter with ``flags`` first (``-S``
    makes it one without bashwalker), noting each start in ``log``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["#!/bin/sh"]
    if log is not None:
        lines.append("echo started >> " + shlex.quote(str(log)))
    lines.append(" ".join(["exec", shlex.quote(sys.executable), *flags, '"$@"']))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def _starts(log: Path) -> int:
    """How many times an interpreter :func:`_python` wrote with ``log`` has started."""
    return len(log.read_text(encoding="utf-8").split()) if log.exists() else 0


def _unimportable(where: Path) -> Path:
    """A directory whose ``bashwalker`` package raises ImportError, for PYTHONPATH."""
    pkg = where / "bashwalker"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text(
        'raise ImportError("bashwalker made unimportable by the test")\n', encoding="utf-8")
    return where


def _parser_path() -> str:
    """A PYTHONPATH holding the bashwalker this interpreter has, with the tree-sitter parts
    it needs, found without importing them."""
    dirs: list[str] = []
    for name in ("bashwalker", "tree_sitter", "tree_sitter_bash"):
        spec = importlib.util.find_spec(name)
        if spec is None or spec.origin is None:
            continue  # the cell's own import check then fails and says so
        where = Path(spec.origin).parent
        if spec.submodule_search_locations is not None:
            where = where.parent  # a package: the directory that holds it
        if str(where) not in dirs:
            dirs.append(str(where))
    return os.pathsep.join(dirs)


def _cfg(root: Path) -> Config:
    return Config(
        root=root,
        bundle_root=root / "results",
        process_dir=root / "process",
        templates_dir=root / "templates",
        default_branch="main",
        tracker_system="github",
        tracker_url="",
        issue_id_example="1",
        builder=LeafConfig(mode="stub"),
        reviewer=LeafConfig(mode="stub"),
    )


class _HookCase(unittest.TestCase):
    def setUp(self) -> None:
        if not HOOK.is_file():
            self.skipTest("this instance was rendered without the guard hook")
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _copy(self, root: Path) -> Path:
        """The hook copied to ``<root>/.claude/hooks/``, where an instance keeps it."""
        hooks = root / ".claude" / "hooks"
        hooks.mkdir(parents=True, exist_ok=True)
        return Path(shutil.copy2(HOOK, hooks / "builder_guard.py"))

    def assertVerdict(self, done: sp.CompletedProcess, code: int, line: str) -> None:
        self.assertEqual(done.returncode, code, f"{line[:80]!r}: stderr {done.stderr!r}")


class ReadsTheLine(_HookCase):
    """The parser present (the runner's interpreter): each simple command bash runs is
    judged with today's rules, quoted text is neither a command nor a flag, and a line the
    walker cannot prove is blocked when it names gh or its reading breaks a rule; an
    untrusted one is told the walker's reasons and no rule."""

    def test_must_block(self) -> None:
        for line in MUST_BLOCK:
            for json_mode in (False, True):
                with self.subTest(line=line[:60], json=json_mode):
                    self.assertVerdict(_hook(line, json_mode=json_mode), 2, line)

    def test_must_allow(self) -> None:
        for line in MUST_ALLOW:
            for json_mode in (False, True):
                with self.subTest(line=line[:60], json=json_mode):
                    self.assertVerdict(_hook(line, json_mode=json_mode), 0, line)

    def test_forms_left_to_the_allow_list_keep_todays_verdict(self) -> None:
        for line, code in UNCHANGED:
            with self.subTest(line=line[:60]):
                self.assertVerdict(_hook(line), code, line)

    def test_an_unreadable_gh_line_says_why_and_is_not_called_a_ready_mark(self) -> None:
        # The advice must clear any reason, the 8 KiB one included: the long or unusual
        # text goes into a file passed by path (ShimReadsWhatGhReceives follows it).
        for line, reason in ((CONTINUED_GH, "backslash-newline"),
                             (OVERSIZED_GH, "8 KiB"),
                             ("$(which gh) pr view 5", "not literal")):
            with self.subTest(line=line[:60]):
                done = _hook(line)
                self.assertVerdict(done, 2, line)
                self.assertIn("STOP discipline", done.stderr)
                self.assertIn(reason, done.stderr)
                self.assertIn("--body-file", done.stderr)
                self.assertNotIn(READY_MERGE, done.stderr)

    def test_a_line_read_with_certainty_names_every_rule_it_breaks(self) -> None:
        # A rewrite that answers the messages must not be blocked again for a reason they
        # left out, so each rule the line breaks is named, the walker's reason too.
        for line, rules in (
            ("gh pr view $(cat n); gh pr merge 5", (SUBSTITUTION, READY_MERGE)),
            ("gh pr merge 5; $(which gh) pr view 5", (READY_MERGE, "not literal")),
        ):
            for json_mode in (False, True):
                with self.subTest(line=line[:60], json=json_mode):
                    done = _hook(line, json_mode=json_mode)
                    self.assertVerdict(done, 2, line)
                    for rule in rules:
                        self.assertIn(rule, done.stderr)

    def test_a_line_read_without_certainty_gets_the_reason_and_no_rule(self) -> None:
        # The walker does not trust its tree, so a command it read may be none: bash prints
        # both here-doc lines below as body text (`EOF ` does not end the body) and runs no
        # `gh`. The message names the walker's reason, never a rule's text. A rule the
        # reading breaks still blocks: `g\h` names no `gh` as written, only as read, and
        # neither does `g\⏎h`, whose command word bash runs as `gh` but is not literal.
        for line, reason in (
            ("cat <<EOF\nx\nEOF \ngh pr merge 5\nEOF", "here-doc delimiter line"),
            ("cat <<EOF\nx\nEOF \ngh pr view $(cat n)\nEOF", "here-doc delimiter line"),
            ('gh pr view "$(cat n)"; ls \\\n -la', "backslash-newline"),
            ("gh pr merge 5 \\\n --squash", "backslash-newline"),
            ("g\\h pr merge 5 \\\n --squash", "backslash-newline"),
            ("g\\\nh pr merge 5", "backslash-newline"),
        ):
            for json_mode in (False, True):
                with self.subTest(line=line[:60], json=json_mode):
                    done = _hook(line, json_mode=json_mode)
                    self.assertVerdict(done, 2, line)
                    self.assertIn("STOP discipline", done.stderr)
                    self.assertIn(reason, done.stderr)
                    self.assertNotIn(READY_MERGE, done.stderr)
                    self.assertNotIn(SUBSTITUTION, done.stderr)


class ParserMissing(_HookCase):
    """No interpreter the hook can reach imports bashwalker: a line naming gh is blocked and
    says how to fix it, any other line is allowed."""

    def setUp(self) -> None:
        super().setUp()
        root = self.tmp / "instance"                  # no .venv
        self.hook = self._copy(root)
        self.env = _env(PYTHONPATH=str(_unimportable(self.tmp / "shadow")))

    def test_a_gh_line_is_blocked_and_names_make_install(self) -> None:
        for json_mode in (False, True):
            with self.subTest(json=json_mode):
                done = _hook("gh pr view 5", json_mode=json_mode, hook=self.hook, env=self.env)
                self.assertVerdict(done, 2, "gh pr view 5")
                for needed in ("STOP discipline", "bashwalker", "make install"):
                    self.assertIn(needed, done.stderr)

    def test_any_other_line_is_allowed(self) -> None:
        for line in ("ls -la", "git status"):
            for json_mode in (False, True):
                with self.subTest(line=line, json=json_mode):
                    done = _hook(line, json_mode=json_mode, hook=self.hook, env=self.env)
                    self.assertVerdict(done, 0, line)


class FindsTheParser(_HookCase):
    """Started by a python3 without bashwalker, the hook re-runs once under the instance's
    interpreter, found by PDCA_GUARD_PYTHON or a .venv; one that lacks it too, or cannot
    start, gives the parser-missing verdict without a loop."""

    def test_the_venv_of_the_root_the_hook_sits_in(self) -> None:
        root = self.tmp / "instance"
        _python(root / ".venv" / "bin" / "python3")
        hook = self._copy(root)
        self.assertVerdict(_hook(QUOTED_MERGE, hook=hook, launcher=NO_PARSER), 0, QUOTED_MERGE)
        done = _hook("gh pr merge 5", hook=hook, launcher=NO_PARSER)
        self.assertVerdict(done, 2, "gh pr merge 5")
        self.assertNotIn("make install", done.stderr)    # judged, not "parser missing"

    def test_a_copy_outside_the_root_finds_the_interpreter_its_environment_names(self) -> None:
        hook = self._copy(self.tmp / "staging")         # no .venv anywhere near it
        python = _python(self.tmp / "elsewhere" / "python3")
        project = self.tmp / "project"
        _python(project / ".venv" / "bin" / "python3")
        for name, value in (("PDCA_GUARD_PYTHON", str(python)),
                            ("CLAUDE_PROJECT_DIR", str(project))):
            for json_mode in (False, True):
                with self.subTest(env=name, json=json_mode):
                    done = _hook(QUOTED_MERGE, json_mode=json_mode, hook=hook,
                                 launcher=NO_PARSER, env=_env(**{name: value}))
                    self.assertVerdict(done, 0, QUOTED_MERGE)

    def test_a_leaf_the_driver_spawns_finds_the_instance_interpreter(self) -> None:
        # End to end through the REAL leaves._invoke: the instance has .venv/bin/python3, the
        # hook copy sits outside it, and the leaf starts the hook with a python3 without
        # bashwalker. Only the environment the driver gives the leaf can lead it to one.
        root = self.tmp / "instance"
        _python(root / ".venv" / "bin" / "python3")
        hook = self._copy(self.tmp / "staging")
        out = self.tmp / "verdict"
        out.mkdir()
        script = self.tmp / "leaf.sh"
        launcher = " ".join(shlex.quote(a) for a in NO_PARSER)
        script.write_text(
            "#!/bin/sh\n"
            f'{launcher} {shlex.quote(str(hook))} --command "$GUARD_LINE" '
            f'2> {shlex.quote(str(out / "stderr"))}\n'
            f'echo $? > {shlex.quote(str(out / "rc"))}\n', encoding="utf-8")
        script.chmod(0o755)
        leaf = LeafConfig(mode="command", family="generic", argv=[str(script)])
        workdir = self.tmp / "work"
        workdir.mkdir()
        leaves._invoke(leaf, workdir, "PROMPT", cfg=_cfg(root),
                       env={"GUARD_LINE": QUOTED_MERGE}, drop_env=LOOKUP_ENV)
        stderr = (out / "stderr").read_text(encoding="utf-8")
        self.assertEqual((out / "rc").read_text(encoding="utf-8").strip(), "0", stderr)

    def test_an_interpreter_without_the_parser_runs_once_and_blocks_gh(self) -> None:
        for where in ("PDCA_GUARD_PYTHON", ".venv"):
            with self.subTest(where=where):
                root = self.tmp / where.strip(".")
                log = self.tmp / f"{where.strip('.')}-starts"
                if where == ".venv":
                    python = _python(root / ".venv" / "bin" / "python3", "-S", log=log)
                    env = _env()
                else:
                    python = _python(self.tmp / "lacking" / "python3", "-S", log=log)
                    env = _env(PDCA_GUARD_PYTHON=str(python))
                hook = self._copy(root)
                done = _hook("gh pr view 5", hook=hook, launcher=NO_PARSER, env=env,
                             timeout=60)
                self.assertVerdict(done, 2, "gh pr view 5")
                self.assertIn("make install", done.stderr)
                # Found and started once: not skipped, and not started again by its re-run.
                self.assertEqual(_starts(log), 1, f"starts of {python}")
                done = _hook("ls -la", hook=hook, launcher=NO_PARSER, env=env, timeout=60)
                self.assertVerdict(done, 0, "ls -la")
                self.assertEqual(_starts(log), 2, f"starts of {python}")

    def test_a_parser_only_on_PYTHONPATH_does_not_count_and_the_advice_says_so(self) -> None:
        # The re-run is isolated (-I): only the named Python's own site-packages count. Here
        # `<that python> -c 'import bashwalker'` works through PYTHONPATH alone, yet the line
        # stays blocked, and the message tells what counts. A user-site install is the same
        # case; it is not built here, as the runner's venv need not read a user site.
        python = _python(self.tmp / "bare" / "python3", "-S")  # no site-packages of its own
        env = _env(PYTHONPATH=_parser_path())
        imported = sp.run([str(python), "-c", "import bashwalker"], env=env,
                          capture_output=True, text=True, timeout=TIMEOUT)
        self.assertEqual(imported.returncode, 0, imported.stderr)
        hook = self._copy(self.tmp / "staging")
        done = _hook("gh pr view 5", hook=hook, launcher=NO_PARSER,
                     env={**env, "PDCA_GUARD_PYTHON": str(python)})
        self.assertVerdict(done, 2, "gh pr view 5")
        for needed in ("absolute path", "own site-packages", "user site", "PYTHONPATH"):
            self.assertIn(needed, done.stderr)

    def test_a_PDCA_GUARD_PYTHON_that_is_not_executable_blocks_gh(self) -> None:
        hook = self._copy(self.tmp / "staging")
        python = self.tmp / "not-executable"
        python.write_text("#!/bin/sh\n", encoding="utf-8")
        python.chmod(0o644)
        env = _env(PDCA_GUARD_PYTHON=str(python))
        done = _hook("gh pr view 5", hook=hook, launcher=NO_PARSER, env=env)
        self.assertVerdict(done, 2, "gh pr view 5")
        self.assertIn("make install", done.stderr)
        self.assertVerdict(_hook("ls -la", hook=hook, launcher=NO_PARSER, env=env), 0, "ls -la")


class OnlyZeroOrTwo(_HookCase):
    """Claude Code reads every exit but 2 as allow: stdin that is no tool call is allowed,
    and a failure inside the guard blocks a gh line instead of crashing."""

    def test_stdin_that_is_no_tool_call_is_allowed(self) -> None:
        for raw in ("not json", "", "[]", '{"tool_name":"Bash","tool_input":{"command":5}}',
                    '{"tool_name":"Bash","tool_input":{"command":""}}'):
            with self.subTest(stdin=raw):
                done = sp.run([sys.executable, str(HOOK)], input=raw, capture_output=True,
                              text=True, env=_env(), timeout=TIMEOUT)
                self.assertVerdict(done, 0, raw)

    def test_a_parser_that_fails_blocks_a_gh_line_only(self) -> None:
        broken = self.tmp / "broken" / "bashwalker"
        broken.mkdir(parents=True)
        (broken / "__init__.py").write_text(
            "class ParseRefused(Exception):\n    pass\n\n"
            "def walk(line):\n    raise RuntimeError('the parser broke')\n\n"
            "def command_head(invocation):\n    return None\n", encoding="utf-8")
        env = _env(PYTHONPATH=str(broken.parent))
        self.assertVerdict(_hook("gh pr view 5", env=env), 2, "gh pr view 5")
        self.assertVerdict(_hook("ls -la", env=env), 0, "ls -la")

    def test_the_hook_compiles_as_python_3_8(self) -> None:
        # An older system python3 must reach the fail-closed verdict, not a SyntaxError
        # (exit 1, an allow).
        ast.parse(HOOK.read_text(encoding="utf-8"), filename=str(HOOK), feature_version=(3, 8))


class ShimReadsWhatGhReceives(_HookCase):
    """Through the REAL guard.shim_env: the shim hands the hook each argument quoted, so a
    quote, a `(` or a newline in an argument is text, and a missing parser blocks gh. Text
    the guard cannot read is refused with advice that works although the model cannot
    change how the shim quotes it."""

    def setUp(self) -> None:
        super().setUp()
        self._copy(self.tmp)
        self.cfg = _cfg(self.tmp)
        self.marker = self.tmp / "gh-argv"
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        fake = bin_dir / "gh"
        fake.write_text("#!/bin/sh\nprintf '%s\\0' \"$@\" > "
                        + shlex.quote(str(self.marker)) + "\n", encoding="utf-8")
        fake.chmod(0o755)
        old = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{bin_dir}{os.pathsep}{old}"
        self.addCleanup(os.environ.__setitem__, "PATH", old)
        self.shimmed = guard.shim_env(self.cfg, None)

    def _gh(self, command: str, **extra: str) -> sp.CompletedProcess:
        if self.marker.exists():
            self.marker.unlink()
        return sp.run(["sh", "-c", command], env=_env(PATH=self.shimmed["PATH"], **extra),
                      capture_output=True, text=True, timeout=TIMEOUT)

    def _received(self) -> list[str] | None:
        if not self.marker.exists():
            return None
        return self.marker.read_text(encoding="utf-8").split("\0")[:-1]

    def test_arguments_reach_the_hook_as_the_words_gh_receives(self) -> None:
        for command, argv in (
            ("gh pr view 5", ["pr", "view", "5"]),
            ("gh pr create --draft --title t --body \"It's fixed\"",
             ["pr", "create", "--draft", "--title", "t", "--body", "It's fixed"]),
            ("gh pr create --draft --title t --body 'line one\nline two'",
             ["pr", "create", "--draft", "--title", "t", "--body", "line one\nline two"]),
            (QUOTED_MERGE, ["pr", "comment", "5", "--body", "x; gh pr merge 5"]),
            ("gh pr comment 5 --body 'see $(x) (and `y`)'",
             ["pr", "comment", "5", "--body", "see $(x) (and `y`)"]),
            ("gh pr review 5 --comment --body 'Thanks.\nI will --approve once CI is green.'",
             ["pr", "review", "5", "--comment", "--body",
              "Thanks.\nI will --approve once CI is green."]),
        ):
            with self.subTest(command=command):
                done = self._gh(command)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self._received(), argv)

    def test_a_ready_mark_is_blocked_before_gh(self) -> None:
        for command in ("gh pr merge 5", "gh pr review 5 --body 'LGTM\nship it' --approve"):
            with self.subTest(command=command):
                done = self._gh(command)
                self.assertEqual(done.returncode, 2, done.stderr)
                self.assertIn("STOP discipline", done.stderr)
                self.assertIsNone(self._received(), "the blocked call reached gh")

    def test_a_body_the_guard_cannot_read_is_refused_with_advice_that_clears_it(self) -> None:
        # The shim quotes every argument itself, so a model cannot rewrite the quoting; the
        # advice works without that: the text in a file, passed by path, reaches gh.
        path = self.tmp / "body.md"
        for body, reason in (("x" * 9000, "8 KiB"),
                             ("Fixes [#957](https://example.org): run `make install`.",
                              "subscript")):
            with self.subTest(reason=reason):
                done = self._gh('gh pr create --draft --title t --body "$BODY"', BODY=body)
                self.assertEqual(done.returncode, 2, done.stderr)
                for needed in ("STOP discipline", reason, "--body-file"):
                    self.assertIn(needed, done.stderr)
                self.assertIsNone(self._received(), "gh ran although the guard refused it")
                path.write_text(body, encoding="utf-8")
                done = self._gh('gh pr create --draft --title t --body-file "$BODY_FILE"',
                                BODY_FILE=str(path))
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self._received(), ["pr", "create", "--draft", "--title", "t",
                                                    "--body-file", str(path)])

    def test_a_missing_parser_blocks_gh_before_it_runs(self) -> None:
        shadow = _unimportable(self.tmp / "shadow")
        done = self._gh("gh pr view 5", PYTHONPATH=str(shadow))
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn("bashwalker", done.stderr)
        self.assertIsNone(self._received(), "gh ran although the guard could not read the call")


class RecordsTheDependency(unittest.TestCase):
    """The one runtime dependency is pinned in the template, and its ADR supersedes 0008."""

    def test_the_template_pins_bashwalker(self) -> None:
        pyproject = next(TEMPLATE / n for n in ("pyproject.toml.jinja", "pyproject.toml")
                         if (TEMPLATE / n).is_file())
        deps = [ln for ln in pyproject.read_text(encoding="utf-8").splitlines()
                if ln.startswith("dependencies")]
        self.assertEqual(deps, ['dependencies = ["bashwalker==0.2.1"]'])

    def test_an_accepted_adr_supersedes_0008(self) -> None:
        repo = TEMPLATE.parent
        adr = repo / "docs" / "design" / "adr"
        if not (TEMPLATE / "pyproject.toml.jinja").is_file() or not adr.is_dir():
            self.skipTest("the ADRs live in the template repository, not in an instance")

        def fields(path: Path) -> dict[str, str]:
            head = path.read_text(encoding="utf-8").split("\n---", 1)[0]
            return dict(re.findall(r"(?m)^([a-z-]+):[ \t]*(.*)$", head))

        new = [p for p in sorted(adr.glob("[0-9][0-9][0-9][0-9]-*.md"))
               if fields(p).get("supersedes") == "0008"]
        self.assertEqual(len(new), 1, "exactly one ADR supersedes 0008")
        number = new[0].name[:4]
        self.assertEqual(fields(new[0]).get("status"), "Accepted")
        old = fields(adr / "0008-stdlib-only-python.md")
        self.assertEqual((old.get("status"), old.get("superseded-by")), ("Superseded", number))
        index = (adr / "README.md").read_text(encoding="utf-8")
        self.assertRegex(index, rf"\| \[0008\]\(0008-[^)]*\) \|.*\| Superseded by {number} \|")
        self.assertRegex(index, rf"\| \[{number}\]\({re.escape(new[0].name)}\) \|.*\| Accepted \|")
        self.assertNotIn("no runtime dependencies",
                         (repo / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

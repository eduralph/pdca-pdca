"""Vendor-neutral STOP-discipline guard (pdca_harness.guard + builder_guard
--command / --argv): the `gh` PATH shim holds non-claude builders to the SAME
single-sourced rules as the claude PreToolUse hook, the `gh` allow-list of issue
#898. Stdlib unittest; a fake `gh` binary stands in for the real CLI and records
the argv of each call (no network, no GitHub).
"""

from __future__ import annotations

import importlib.util
import json
import os
import shlex
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

from pdca_harness import guard
from pdca_harness.config import Config, LeafConfig

HOOK = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "builder_guard.py"

# Without its parser, bashwalker, the guard blocks every `gh` command (issue #957), so a cell
# that needs one allowed skips, naming it, under a Python that cannot import it.
_SPEC = importlib.util.spec_from_file_location(
    "guard_parser_cells", Path(__file__).with_name("test_guard_parser.py"))
_guard_parser = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_guard_parser)
require_bashwalker = _guard_parser.require_bashwalker

# The bound, in seconds, on a hook or shim run of the cells below: twice Claude Code's 60 s
# hook timeout. A run that waits on stdin fails its cell instead of hanging the suite.
_BOUND = 120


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


def _calls(marker: Path) -> list:
    """The fake gh's calls in order, each the argv it got: it writes one argument a line and
    ``--END--`` after each call. [] when it never ran."""
    if not marker.exists():
        return []
    calls, argv = [], []
    for line in marker.read_text(encoding="utf-8").split("\n")[:-1]:
        if line == "--END--":
            calls.append(argv)
            argv = []
        else:
            argv.append(line)
    return calls


class CommandMode(unittest.TestCase):
    """builder_guard.py --command mirrors the stdin-JSON verdicts."""

    def _rc(self, command: str) -> int:
        return sp.run([sys.executable, str(HOOK), "--command", command],
                      capture_output=True).returncode

    def test_blocks_ready_merge_and_substitution(self) -> None:
        for cmd in ("gh pr ready 5",
                    "gh pr merge 5",
                    "git push && gh pr ready 5",
                    "timeout 60 gh pr merge 5",
                    "gh pr $(echo ready) 5"):
            self.assertEqual(self._rc(cmd), 2, cmd)

    def test_allows_draft_and_reads(self) -> None:
        require_bashwalker(self)
        for cmd in ("gh pr create --draft",
                    "gh pr view 5",
                    "gh issue list",
                    "git push origin HEAD"):
            self.assertEqual(self._rc(cmd), 0, cmd)

    # Issue #898: the `gh` allow-list, the expansion rule and the look-through set, cell by
    # cell through the real hook, in --command mode and, for the cells in ARGV_BLOCK and
    # ARGV_ALLOW, as --argv words.

    #: Blocked: a verb, sub-verb or flag off the list, an expansion anywhere but a quoted
    #: --title/--body value, and gh behind a wrapper, a shell, eval, trap, alias or `$(…)`.
    MUST_BLOCK = (
        "gh pr ready 5", "gh pr merge 5", "gh pr review 5 --approve",
        "gh pr review 5 --comment -b x", "gh pr create --title x",
        "gh pr create --draft=false --title x",
        "gh pr create --attach --draft --title x",   # --draft is --attach's value
        "gh pr create --draft --bogus --title x",
        "gh pr create -t --draft",                   # --draft is the title
        "gh pr edit 5 --base main", "gh pr close 5", "gh pr reopen 5", "gh pr update-branch 5",
        "gh pr checkout 5", "gh issue edit 5 --body x", "gh issue close 5", "gh issue create -t x",
        "gh api -X PUT repos/o/r/pulls/5/merge", "gh api -XPUT x", "gh api --method=PUT x",
        "gh api --method delete x", "gh api repos/o/r/issues -f title=x", "gh api x -F a=b",
        "gh api --field=title=x x", "gh api --raw-field a=b x", "gh api --input f.json x",
        "gh api graphql -f query=x", "gh api --verbose repos/o/r", "gh -X PUT api x",
        "gh --method PUT api x", "gh -R o/r secret set X", "gh secret set X",
        "gh variable set X", "gh release create v1", "gh release delete v1",
        "gh workflow run x.yml", "gh run rerun 5", "gh run cancel 5", "gh repo create x",
        "gh repo edit --default-branch x", "gh repo delete o/r", "gh label delete x",
        "gh label create x", "gh cache delete --all", "gh ssh-key add k.pub",
        "gh extension install o/x", "gh alias set m 'pr merge'", "gh m 5", "gh auth login",
        "gh auth token", "gh auth git-credential get", "gh auth refresh", "gh auth status -t",
        "gh auth status --show-token", "gh auth status --show-token=true",
        "gh auth status -at", "gh auth status --json hosts", "gh auth status --jq .",
        "gh api repos/$O/$R", "gh pr $X 5", "gh $(echo pr) merge 5",
        "gh pr create --draft $F", 'gh pr create --draft --title x "$F"',
        "gh pr create --draft --title $T", 'gh pr create --draft --title x --body "$@"',
        'gh pr create --draft --title "${A[@]}"',
        "timeout -k 5 60 gh pr merge 5", "nice -n 5 gh pr merge 5",
        "env -i GH_TOKEN=x gh pr merge 5", "env -u A gh pr merge 5", "setsid gh pr merge 5",
        "command gh pr merge 5", 'builtin eval "gh pr merge 5"', "exec gh pr merge 5",
        "GH_TOKEN=x gh api -X DELETE x", "2>/dev/null gh pr merge 5", "/usr/bin/gh pr merge 5",
        "echo hi && gh secret set X", "true; gh pr merge 5", "ls | gh pr merge 5",
        "bash -c 'gh pr merge 5'", 'sh -lc "gh pr merge 5"', 'eval "gh pr merge 5"',
        "trap 'gh pr merge 5' EXIT", "alias m='gh pr merge 5'",
        "git status && bash -c 'cd x; gh pr ready 5'", 'echo "$(gh pr merge 5)"',
        "echo `gh pr merge 5`", 'gh pr comment 5 --body "$(gh pr merge 5)"',
        'gh pr create --draft --title "$(gh pr ready 5)"',
        # an allowed expansion in a text value does not exempt the commands inside it
        "gh issue comment 5 -b \"$(bash -c 'gh pr merge 5')\"",
        "# a comment\ngh pr merge 5",
        # A brace, `{a,b}` or `{a..b}`, that bash expands before gh runs (what it makes is
        # on the right): no literal word, so it blocks wherever it stands in a gh command.
        "gh api {-XPUT,x}",                                 # gh api -XPUT x
        "gh api x {-f,a=b}",                                # gh api x -f a=b
        "gh pr create --draft {--web,--title=x}",           # not read, whatever it makes
        "gh pr create {--draft,--draft=false} --title x",   # --draft=false comes last
        "gh api -{X..X}PUT x",                              # gh api -XPUT x
        "timeout {5,gh} pr merge 5",                        # timeout 5 gh pr merge 5
        "gh pr {merge,} 5",                                 # gh pr merge 5
        # Code bash runs from a value, which the line does not show: a prompt expansion of
        # a text value (its value may hold `$(gh pr merge 5)`), arithmetic on a string.
        'gh pr comment 5 --body "${X@P}"',
        "X='$(gh pr merge 5)'; gh pr comment 5 --body \"${X@P}\"",
        "declare -i n; n='a[$(gh pr merge 5)]'",
    )
    #: Allowed: the reads, the comments, a draft PR, and lines that run no gh (git included).
    MUST_ALLOW = (
        "gh", "gh --version", "gh --help", "gh help pr", "gh pr create --draft --title x",
        "gh pr create -d --title x", "gh pr create --draft=true --fill",
        "gh pr create --draft -B main -H fix/x --title x",
        'gh pr create --draft --title "$T" --body "$B"',
        "gh pr create --draft --title x --body \"$(cat <<'EOF'\nfixes gh pr merge handling\n"
        "EOF\n)\"",
        "gh pr view 5", "gh pr list", "gh -R o/r pr checks 5", "gh --repo=o/r pr diff 5",
        "gh pr status", "gh pr comment 5 --body x",
        "gh pr comment 5 --body 'x; gh pr merge 5'",   # text, not a command
        'gh pr comment 5 -b "$MSG"', "gh issue view 5", "gh issue list",
        "gh issue comment 5 --body x", "gh issue status", "gh api repos/o/r/pulls/5",
        "gh api -X GET repos/o/r", "gh api --method=get repos/o/r --jq .name",
        "gh api repos/o/r/pulls --paginate", "gh auth status", "gh auth status -h github.com",
        "gh auth status --active", "gh repo view o/r", "gh run view 5", "gh run list",
        "gh run watch 5", "gh search prs x", "gh release list", "gh label list",
        "timeout 60 gh pr view 5", "GH_PAGER=cat gh pr view 5", "2>/dev/null gh pr list",
        "git push origin HEAD:main", "git -C /repo push origin HEAD",
        "git commit -m 'refuse gh pr merge now'",
        "git commit -m \"$(cat <<'EOF'\nx gh pr merge\nEOF\n)\"",
        "echo 'gh secret set X' | tee f", "grep -rn 'gh pr merge' src/", "which gh",
        "bash -c 'gh pr view 5'", './run.sh "$X"',
        "gh api 'repos/{owner}/{repo}/pulls'",   # a quoted brace is gh's, not bash's
    )
    #: The cells also judged as --argv words, split as gh gets them.
    ARGV_BLOCK = (
        "gh pr ready 5", "gh pr merge 5", "gh pr review 5 --approve", "gh pr create --title x",
        "gh pr create --draft=false --title x", "gh pr create --attach --draft --title x",
        "gh pr create --draft --bogus --title x", "gh pr create -t --draft",
        "gh api -X PUT repos/o/r/pulls/5/merge", "gh api repos/o/r/issues -f title=x",
        "gh api --verbose repos/o/r", "gh -X PUT api x", "gh -R o/r secret set X", "gh m 5",
        "gh auth token", "gh auth status -t", "gh auth status --show-token",
        "gh auth status -at", "gh auth status --json hosts",
    )
    ARGV_ALLOW = (
        "gh --version", "gh pr create --draft --title x", "gh pr create -d --title x",
        "gh pr create --draft -B main -H fix/x --title x", "gh pr view 5",
        "gh -R o/r pr checks 5", "gh pr comment 5 --body x",
        "gh pr comment 5 --body 'x; gh pr merge 5'", "gh api repos/o/r/pulls/5",
        "gh api -X GET repos/o/r", "gh auth status", "gh auth status -h github.com",
    )
    #: A --title/--body value written as one double-quoted word. Bash makes ONE word of each
    #: of these: an `@` in it is text, or works on one value, and a `[@]` that is not the
    #: subscript right after `${name` is text (in a default, after `$A`) or a count.
    ONE_WORD = (
        'gh pr comment 5 --body "${MESSAGE:-contact@example.com}"',
        'gh pr create --draft --title "${TITLE:-me@example.com}"',
        'gh issue comment 5 --body="${MAIL#*@}"',
        'gh pr comment 5 -b "${MSG@Q}"',
        'gh pr comment 5 --body "${MESSAGE:-team[@]}"',
        'gh issue comment 5 -b "${X:-$A[@]}"',
        'gh pr create --draft --title "${#A[@]} items"',
    )
    #: Bash may make zero or several words of each of these: `$@`, `${@…}`, `${name[@]…}`
    #: or `${!…}`, in a default or an alternate value too, or a plain `$R` once R is a
    #: reference to `A[@]` (here `--title x --draft=false`: not a draft).
    MANY_WORDS = (
        'gh pr comment 5 --body "${X:-$@}"',
        'gh pr comment 5 --body "${X:-${A[@]}}"',
        'gh issue comment 5 -b "${@:1}"',
        'gh pr create --draft --title "${!P@}"',
        'gh pr comment 5 --body "${A[@]:0:1}"',   # no word at all once A is empty
        'gh pr comment 5 --body "${T:+${A[@]}}"',
        'gh pr comment 5 --body "x${H[@]}y"',
        "A=(x --draft=false); declare -n R='A[@]'; gh pr create --draft --title \"$R\"",
        "A=(x --draft=false); eval 'declare -n R=A[@]'; gh pr create --draft --title \"$R\"",
    )

    def _hook(self, *args: str, data: str | None = None) -> sp.CompletedProcess:
        """The real hook run with ``args``: stdin closed, or ``data`` on it, and bounded."""
        stdin = {"stdin": sp.DEVNULL} if data is None else {"input": data}
        return sp.run([sys.executable, str(HOOK), *args], capture_output=True,
                      encoding="utf-8", errors="replace", timeout=_BOUND, **stdin)

    def test_blocks_every_gh_command_off_the_allow_list(self) -> None:
        # Every line here names gh, so without the parser the guard blocks each one whatever
        # the allow-list says (issue #957): only with the parser can this test fail.
        require_bashwalker(self)
        for line in self.MUST_BLOCK:
            with self.subTest(command=line):
                ran = self._hook("--command", line)
                self.assertEqual(ran.returncode, 2, ran.stderr)
                self.assertIn("STOP discipline", ran.stderr)
                self.assertEqual(ran.stdout, "")
        for line in self.ARGV_BLOCK:
            with self.subTest(argv=line):
                ran = self._hook("--argv", *shlex.split(line))
                self.assertEqual(ran.returncode, 2, ran.stderr)
                self.assertIn("STOP discipline", ran.stderr)
                self.assertEqual(ran.stdout, "")

    def test_allows_every_gh_command_on_the_allow_list(self) -> None:
        require_bashwalker(self)
        for line in self.MUST_ALLOW:
            with self.subTest(command=line):
                ran = self._hook("--command", line)
                self.assertEqual((ran.returncode, ran.stdout), (0, ""), ran.stderr)
        for line in self.ARGV_ALLOW:
            with self.subTest(argv=line):
                ran = self._hook("--argv", *shlex.split(line))
                self.assertEqual(ran.returncode, 0, ran.stderr)
                self.assertNotEqual(ran.stdout.strip(), "", "no allow answer")

    def test_a_quoted_text_value_passes_only_as_one_word(self) -> None:
        """Both text modes, --command and JSON as Claude Code sends it, allow a quoted
        --title/--body value bash makes one word of, an `@` in it or not, and block one that
        bash may split."""
        require_bashwalker(self)
        for line in self.ONE_WORD + self.MANY_WORDS:
            call = json.dumps({"tool_name": "Bash", "tool_input": {"command": line}})
            for mode, ran in (("--command", self._hook("--command", line)),
                              ("json", self._hook(data=call))):
                with self.subTest(mode=mode, command=line):
                    if line in self.ONE_WORD:
                        self.assertEqual((ran.returncode, ran.stdout), (0, ""), ran.stderr)
                    else:
                        self.assertEqual(ran.returncode, 2, ran.stderr)
                        self.assertIn("STOP discipline", ran.stderr)

    def test_only_argv_mode_answers_on_stdout(self) -> None:
        """Claude Code parses the stdout of a PreToolUse hook that exits 0, so an allow in JSON
        or --command mode writes none; in --argv mode the allow answer is on stdout."""
        require_bashwalker(self)
        for line in ("gh pr create --draft --fill", "gh pr view 5"):
            with self.subTest(json=line):
                call = json.dumps({"tool_name": "Bash", "tool_input": {"command": line}})
                ran = self._hook(data=call)
                self.assertEqual((ran.returncode, ran.stdout), (0, ""), ran.stderr)
        ran = self._hook("--command", "gh pr view 5")
        self.assertEqual((ran.returncode, ran.stdout), (0, ""), ran.stderr)
        ran = self._hook("--argv", "gh", "pr", "view", "5")
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertNotEqual(ran.stdout.strip(), "", "no allow answer")


class ShimEnv(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        # The harness root must carry the hook the shim single-sources from.
        hooks = self.tmp / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy2(HOOK, hooks / "builder_guard.py")
        self.cfg = _cfg(self.tmp)
        # A fake "real gh" on PATH: records its argv so the test can tell whether
        # the shim let a call through.
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.marker = self.tmp / "gh-ran.txt"
        fake = self.bin / "gh"
        fake.write_text(f"#!/bin/sh\nprintf '%s\\n' \"$@\" --END-- >> \"{self.marker}\"\n",
                        encoding="utf-8")
        fake.chmod(0o755)
        self._old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{self.bin}{os.pathsep}{self._old_path}"
        self.addCleanup(os.environ.__setitem__, "PATH", self._old_path)

    def _run(self, env: dict, command: str) -> sp.CompletedProcess:
        full = {**os.environ, **env}
        return sp.run(["sh", "-c", command], env=full, capture_output=True, text=True)

    def test_shim_blocks_ready_and_passes_draft_through(self) -> None:
        env = guard.shim_env(self.cfg, {"PDCA_WORKTREE": "x"})
        self.assertIn("PATH", env)
        self.assertTrue(env["PATH"].split(os.pathsep)[0].startswith(tempfile.gettempdir()))

        blocked = self._run(env, "gh pr ready 5")
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("STOP discipline", blocked.stderr)
        self.assertFalse(self.marker.exists(), "blocked call reached the real gh")

        require_bashwalker(self)
        allowed = self._run(env, "gh pr create --draft --title t")
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertIn(["pr", "create", "--draft", "--title", "t"], _calls(self.marker))

    def test_input_env_is_copied_not_mutated(self) -> None:
        base = {"PDCA_WORKTREE": "x"}
        env = guard.shim_env(self.cfg, base)
        self.assertNotIn("PATH", base)
        self.assertEqual(env["PDCA_WORKTREE"], "x")

    def test_missing_hook_or_gh_degrades_to_unchanged_env(self) -> None:
        # No hook file at the root → nothing to guard with.
        bare = _cfg(Path(tempfile.mkdtemp()))
        self.addCleanup(shutil.rmtree, bare.root, ignore_errors=True)
        self.assertEqual(guard.shim_env(bare, {"A": "1"}), {"A": "1"})
        # No gh anywhere on PATH → nothing to guard.
        os.environ["PATH"] = str(self.tmp / "empty-nonexistent")
        try:
            self.assertEqual(guard.shim_env(self.cfg, None), {})
        finally:
            os.environ["PATH"] = f"{self.bin}{os.pathsep}{self._old_path}"

    # Issue #898: the shim asks with the arguments exactly as gh gets them, closes the hook's
    # stdin, and runs gh only on the hook's allow answer.

    def _shim(self, env: dict, command: str, data: str | None = None) -> sp.CompletedProcess:
        """``command`` run by sh with the shim's env: stdin closed, or ``data`` on it, and
        bounded."""
        stdin = {"stdin": sp.DEVNULL} if data is None else {"input": data}
        return sp.run(["sh", "-c", command], env={**os.environ, **env}, capture_output=True,
                      encoding="utf-8", errors="replace", timeout=_BOUND, **stdin)

    def _stand_in(self, body: str) -> None:
        """A Python stand-in that runs ``body``, in the hook's place at the harness root."""
        (self.tmp / ".claude" / "hooks" / "builder_guard.py").write_text(body, encoding="utf-8")

    def test_shim_blocks_a_call_off_the_allow_list(self) -> None:
        require_bashwalker(self)   # without it the guard blocks every gh call: no proof
        env = guard.shim_env(self.cfg, {"PDCA_WORKTREE": "x"})
        token = self._shim(env, "gh auth status -t")   # -t prints the token
        self.assertEqual(token.returncode, 2, token.stderr)
        self.assertIn("STOP discipline", token.stderr)
        self.assertEqual(_calls(self.marker), [])

    def test_shim_judges_the_arguments_as_gh_gets_them(self) -> None:
        """A quoted body is one argument, text and not a command: gh gets it as it is."""
        require_bashwalker(self)
        env = guard.shim_env(self.cfg, {"PDCA_WORKTREE": "x"})
        text = self._shim(env, "gh pr comment 5 --body 'a; gh pr merge 5'")
        self.assertEqual(text.returncode, 0, text.stderr)
        self.assertEqual(_calls(self.marker),
                         [["pr", "comment", "5", "--body", "a; gh pr merge 5"]])

    def test_shim_runs_gh_only_on_the_allow_answer(self) -> None:
        """An exit 0 alone is no allow: a hook that does not know --argv exits 0 and prints
        nothing, and gh must not run on that."""
        env = guard.shim_env(self.cfg, {"PDCA_WORKTREE": "x"})
        for name, body in (("exits 0, prints nothing", "raise SystemExit(0)\n"),
                           ("exits 0, prints another line", "print('allow')\n"),
                           ("exits 2", "raise SystemExit(2)\n")):
            with self.subTest(name):
                self.marker.unlink(missing_ok=True)   # each stand-in on its own record
                self._stand_in(body)
                ran = self._shim(env, "gh pr view 5")
                self.assertNotEqual(ran.returncode, 0)
                self.assertEqual(_calls(self.marker), [])

    def test_the_hook_gets_a_closed_stdin(self) -> None:
        """A hook that reads stdin gets nothing from the shim, so it never waits on the
        caller's."""
        record = self.tmp / "hook-stdin.txt"
        self._stand_in("import sys\n"
                       f"open({str(record)!r}, 'w', encoding='utf-8').write(sys.stdin.read())\n"
                       "raise SystemExit(2)\n")
        env = guard.shim_env(self.cfg, {"PDCA_WORKTREE": "x"})
        ran = self._shim(env, "gh pr view 5", data="the caller's stdin\n")
        self.assertEqual(ran.returncode, 2, ran.stderr)
        self.assertEqual(record.read_text(encoding="utf-8"), "")
        self.assertEqual(_calls(self.marker), [])


class DoBuildWiring(unittest.TestCase):
    """do_build wraps a non-native-guard command builder with the shim: a fake
    vendor builder that calls `gh pr ready` sees it blocked, while `gh pr create
    --draft` still works — end to end through the real do_build path."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        hooks = self.tmp / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy2(HOOK, hooks / "builder_guard.py")
        self.marker = self.tmp / "gh-ran.txt"
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        fake = self.bin / "gh"
        fake.write_text(f"#!/bin/sh\nprintf '%s\\n' \"$@\" --END-- >> \"{self.marker}\"\n",
                        encoding="utf-8")
        fake.chmod(0o755)
        self._old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{self.bin}{os.pathsep}{self._old_path}"
        self.addCleanup(os.environ.__setitem__, "PATH", self._old_path)

    def test_generic_builder_gets_the_shim(self) -> None:
        builder_sh = self.tmp / "builder.sh"
        builder_sh.write_text(
            "#!/bin/sh\n"
            "gh pr ready 5; echo \"ready-rc=$?\" > guard-probe.txt\n"
            "gh pr create --draft; echo \"draft-rc=$?\" >> guard-probe.txt\n"
            # Issue #898: a body is text, passed to gh as ONE argument.
            "gh pr comment 5 --body 'x; gh pr merge 5'\n"
            "echo \"comment-rc=$?\" >> guard-probe.txt\n",
            encoding="utf-8")
        builder_sh.chmod(0o755)
        cfg = _cfg(self.tmp)
        cfg.builder = LeafConfig(mode="command", family="generic", argv=[str(builder_sh)])
        # No worktree: the builder runs in the brief's target checkout, a plain directory
        # outside the instance — never in cfg.root (#1029).
        cfg.worktree = False
        target = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, target, ignore_errors=True)
        cfg.repo_checkouts = {"org/repo": str(target)}
        d = cfg.bundle("GUARD")
        d.mkdir(parents=True)
        (d / "brief.md").write_text("- **Slug:** s\n- **Repo + branch target:** org/repo @ main\n",
                                    encoding="utf-8")
        from pdca_harness import leaves
        leaves.do_build(d, cfg)
        probe = (target / "guard-probe.txt").read_text(encoding="utf-8")
        self.assertIn("ready-rc=2", probe)   # STOP discipline enforced
        calls = _calls(self.marker)
        self.assertNotIn(["pr", "ready"], [argv[:2] for argv in calls])
        require_bashwalker(self)
        self.assertIn("draft-rc=0", probe)   # legitimate draft-PR path intact
        self.assertIn(["pr", "create", "--draft"], calls)
        self.assertIn("comment-rc=0", probe)
        self.assertIn(["pr", "comment", "5", "--body", "x; gh pr merge 5"], calls)


if __name__ == "__main__":
    unittest.main()

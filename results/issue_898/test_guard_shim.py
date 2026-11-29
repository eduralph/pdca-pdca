"""Vendor-neutral STOP-discipline guard (pdca_harness.guard + builder_guard
--command / --argv): the `gh` PATH shim holds non-claude leaves to the SAME
single-sourced `gh` allow-list as the claude PreToolUse hook. Stdlib unittest; a
fake `gh` binary stands in for the real CLI (no network, no GitHub).
"""

from __future__ import annotations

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


def _fake_gh(bin_dir: Path, marker: Path) -> None:
    """A fake "real gh" that appends its argv, exactly, to ``marker``: one JSON list
    per call, so a test can tell one argument from four."""
    fake = bin_dir / "gh"
    fake.write_text(
        "#!/bin/sh\n"
        f'exec "{sys.executable}" -c \'import json, sys; '
        'open(sys.argv[1], "a").write(json.dumps(sys.argv[2:]) + "\\n")\' '
        f'"{marker}" "$@"\n',
        encoding="utf-8")
    fake.chmod(0o755)


def _gh_calls(marker: Path) -> list[list[str]]:
    """The argv of every call the fake gh received, in order."""
    if not marker.exists():
        return []
    return [json.loads(line) for line in marker.read_text(encoding="utf-8").splitlines()]


def _hook(*args: str, stdin: str | None = None) -> sp.CompletedProcess:
    """Run the REAL hook file. Without JSON its stdin is /dev/null, so a hook that
    falls back to reading JSON cannot wait on the test runner's stdin."""
    io = {"input": stdin} if stdin is not None else {"stdin": sp.DEVNULL}
    return sp.run([sys.executable, str(HOOK), *args], capture_output=True, text=True,
                  timeout=60, **io)


def _bash_call(command: str) -> str:
    return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})


# The `gh` allow-list cells (issue #898). Each runs in both text modes (--command and
# the Claude Code JSON); the *_ARGV cells also run through --argv, split the way a
# shell splits them, which is how the gh shim hands them over.
MUST_BLOCK = (
    "gh pr ready 5",
    "gh pr merge 5",
    "gh pr review 5 --approve",
    "gh pr review 5 --comment -b x",
    "gh pr create --title x",
    "gh pr create --draft=false --title x",
    "gh pr edit 5 --base main",
    "gh pr close 5",
    "gh pr reopen 5",
    "gh pr update-branch 5",
    "gh pr checkout 5",
    "gh issue edit 5 --body x",
    "gh issue close 5",
    "gh issue create -t x",
    "gh api -X PUT repos/o/r/pulls/5/merge",
    "gh api -XPUT x",
    "gh api --method=PUT x",
    "gh api --method delete x",
    "gh api repos/o/r/issues -f title=x",
    "gh api x -F a=b",
    "gh api --field=title=x x",
    "gh api --raw-field a=b x",
    "gh api --input f.json x",
    "gh api graphql -f query=x",
    "gh -X PUT api x",
    "gh --method PUT api x",
    "gh -R o/r secret set X",
    "gh secret set X",
    "gh variable set X",
    "gh release create v1",
    "gh release delete v1",
    "gh workflow run x.yml",
    "gh run rerun 5",
    "gh run cancel 5",
    "gh repo create x",
    "gh repo edit --default-branch x",
    "gh repo delete o/r",
    "gh label delete x",
    "gh label create x",
    "gh cache delete --all",
    "gh ssh-key add k.pub",
    "gh extension install o/x",
    "gh alias set m 'pr merge'",
    "gh m 5",
    "gh auth login",
    "gh auth token",
    "gh auth git-credential get",
    "gh api repos/$O/$R",
    "gh pr $X 5",
    "gh $(echo pr) merge 5",
    "gh pr create --draft $F",
    'gh pr create --draft --title x "$F"',
    "timeout -k 5 60 gh pr merge 5",
    "nice -n 5 gh pr merge 5",
    "env -i GH_TOKEN=x gh pr merge 5",
    "env -u A gh pr merge 5",
    "setsid gh pr merge 5",
    "command gh pr merge 5",
    "GH_TOKEN=x gh api -X DELETE x",
    "2>/dev/null gh pr merge 5",
    "/usr/bin/gh pr merge 5",
    "echo hi && gh secret set X",
    "true; gh pr merge 5",
    "ls | gh pr merge 5",
    "bash -c 'gh pr merge 5'",
    'sh -lc "gh pr merge 5"',
    'eval "gh pr merge 5"',
    "git status && bash -c 'cd x; gh pr ready 5'",
    'echo "$(gh pr merge 5)"',
    "echo `gh pr merge 5`",
    'gh pr comment 5 --body "$(gh pr merge 5)"',
    'gh pr create --draft --title "$(gh pr ready 5)"',
    'gh pr comment 5 --body="`gh pr merge 5`"',
    # an allowed expansion in a text-value flag does NOT exempt the commands inside it
    "gh issue comment 5 -b \"$(bash -c 'gh pr merge 5')\"",
    "# a comment\ngh pr merge 5",
    "gh pr merge 'unbalanced",
)
MUST_BLOCK_ARGV = (
    "gh pr ready 5",
    "gh pr merge 5",
    "gh pr review 5 --approve",
    "gh pr create --title x",
    "gh pr create --draft=false --title x",
    "gh api -X PUT repos/o/r/pulls/5/merge",
    "gh api repos/o/r/issues -f title=x",
    "gh -X PUT api x",
    "gh -R o/r secret set X",
    "gh m 5",
)
MUST_ALLOW = (
    "gh",
    "gh --version",
    "gh --help",
    "gh help pr",
    "gh pr create --draft --title x",
    "gh pr create -d --title x",
    "gh pr create --draft=true --fill",
    'gh pr create --draft --title "$T" --body "$B"',
    "gh pr create --draft --title x --body \"$(cat <<'EOF'\n"
    "fixes gh pr merge handling\n"
    "EOF\n"
    ")\"",
    "gh pr view 5",
    "gh pr list",
    "gh -R o/r pr checks 5",
    "gh --repo=o/r pr diff 5",
    "gh pr status",
    "gh pr comment 5 --body x",
    "gh pr comment 5 --body 'x; gh pr merge 5'",   # text, not a command
    'gh pr comment 5 -b "$MSG"',
    "gh issue view 5",
    "gh issue list",
    "gh issue comment 5 --body x",
    "gh issue status",
    "gh api repos/o/r/pulls/5",
    "gh api -X GET repos/o/r",
    "gh api --method=get repos/o/r --jq .name",
    "gh api repos/o/r/pulls --paginate",
    "gh auth status",
    "gh repo view o/r",
    "gh run view 5",
    "gh run list",
    "gh run watch 5",
    "gh search prs x",
    "gh release list",
    "gh label list",
    "timeout 60 gh pr view 5",
    "GH_PAGER=cat gh pr view 5",
    "2>/dev/null gh pr list",
    "git push origin HEAD:main",                    # git is not judged
    "git -C /repo push origin HEAD",
    "git commit -m 'refuse gh pr merge now'",
    "git commit -m \"$(cat <<'EOF'\n"
    "x gh pr merge\n"
    "EOF\n"
    ")\"",
    "echo 'gh secret set X' | tee f",
    "grep -rn 'gh pr merge' src/",
    "which gh",
    "bash -c 'gh pr view 5'",
    './run.sh "$X"',
)
MUST_ALLOW_ARGV = (
    "gh --version",
    "gh pr create --draft --title x",
    "gh pr create -d --title x",
    "gh pr view 5",
    "gh -R o/r pr checks 5",
    "gh pr comment 5 --body x",
    "gh pr comment 5 --body 'x; gh pr merge 5'",
    "gh api repos/o/r/pulls/5",
    "gh api -X GET repos/o/r",
)
# Shell syntax the text modes must read as bash reads it (the Check review of #898).
# In bash, with a fake gh, every READER_BLOCK line runs a gh call the allow-list
# refuses, and every READER_ALLOW line runs only calls it accepts.
READER_BLOCK = (
    "eval -- 'gh pr merge 5'",                       # eval ends its options at --
    "eval -- 'gh secret set X'",
    "(( x = 1 << 2 ))\ngh pr merge 5",               # an arithmetic << is no heredoc
    "for (( i=0; i < 1<<2; i++ )); do :; done\ngh pr merge 5",
    "echo $[1<<2]\ngh pr merge 5",
    "a[1<<2]=x\ngh pr merge 5",
    "x=( [1<<2]=y )\ngh pr merge 5",
    "bash -c $'true\\ngh pr merge 5'",               # $'…' escapes are decoded
    "eval $'true\\ngh pr merge 5'",
    "$'\\x67h' pr merge 5",
    'gh pr create --title x --body "$@" --draft',    # "$@" can be no word or several
    'gh pr create --title x -b "$@" -d',
    'gh pr create --title x --body "${A[@]}" --draft',
    "coproc gh pr merge 5",                          # a reserved word, like if or !
    "coproc N { gh pr merge 5; }",
    "a[0]=x gh pr merge 5",                          # an assignment with a subscript
    "g'h' pr merge 5\necho 'x",                      # unreadable, and names gh in quotes
)
READER_ALLOW = (
    "(( x = 1 << 2 ))\ngh pr view 5",
    "echo $((1<<2)) $[1<<2]\ngh pr view 5",
    "a[1<<2]=x gh pr view 5",
    "gh pr comment 5 --body $'line 1\\nline 2'",
)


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
        for cmd in ("gh pr create --draft",
                    "gh pr view 5",
                    "gh issue list",
                    "git push origin HEAD"):
            self.assertEqual(self._rc(cmd), 0, cmd)

    def test_allow_list_blocks_everything_else(self) -> None:
        for cmd in MUST_BLOCK:
            for mode, r in (("--command", _hook("--command", cmd)),
                            ("json", _hook(stdin=_bash_call(cmd)))):
                with self.subTest(cmd=cmd, mode=mode):
                    self.assertEqual(r.returncode, 2, r.stderr)
                    self.assertIn("STOP discipline", r.stderr)

    def test_allow_list_allows_reads_comments_and_drafts(self) -> None:
        for cmd in MUST_ALLOW:
            for mode, r in (("--command", _hook("--command", cmd)),
                            ("json", _hook(stdin=_bash_call(cmd)))):
                with self.subTest(cmd=cmd, mode=mode):
                    self.assertEqual(r.returncode, 0, r.stderr)
                    self.assertEqual(r.stdout, "")

    def test_text_modes_read_the_line_as_bash_does(self) -> None:
        for cells, rc in ((READER_BLOCK, 2), (READER_ALLOW, 0)):
            for cmd in cells:
                for mode, r in (("--command", _hook("--command", cmd)),
                                ("json", _hook(stdin=_bash_call(cmd)))):
                    with self.subTest(cmd=cmd, mode=mode):
                        self.assertEqual(r.returncode, rc, r.stderr)
                        if rc:
                            self.assertIn("STOP discipline", r.stderr)
                        else:
                            self.assertEqual(r.stdout, "")
        # A heredoc whose delimiter never comes may be a << the reader took for one, so
        # the lines it would skip are not trusted as text: a line naming gh blocks.
        r = _hook("--command", "cat <<EOF\ngh pr merge 5")
        self.assertEqual(r.returncode, 2, r.stderr)

    def test_argv_mode_judges_split_arguments(self) -> None:
        for cmd in MUST_BLOCK_ARGV:
            with self.subTest(cmd=cmd):
                r = _hook("--argv", *shlex.split(cmd))
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertIn("STOP discipline", r.stderr)
                self.assertEqual(r.stdout, "")
        for cmd in MUST_ALLOW_ARGV:
            with self.subTest(cmd=cmd):
                r = _hook("--argv", *shlex.split(cmd))
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertNotEqual(r.stdout.strip(), "")   # the allow answer

    def test_only_argv_mode_prints_an_answer(self) -> None:
        # Claude Code parses a PreToolUse hook's exit-0 stdout: the text modes stay silent.
        for cmd in ("gh pr create --draft --fill", "gh pr view 5"):
            r = _hook(stdin=_bash_call(cmd))
            self.assertEqual((r.returncode, r.stdout), (0, ""), cmd)
        r = _hook("--command", "gh pr view 5")
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        r = _hook("--argv", "gh", "pr", "view", "5")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotEqual(r.stdout.strip(), "")
        # Not a tool call, or no command: let other layers decide, as before.
        for stdin in ("not json", json.dumps({"tool_input": {"command": ""}})):
            r = _hook(stdin=stdin)
            self.assertEqual((r.returncode, r.stdout), (0, ""), stdin)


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
        _fake_gh(self.bin, self.marker)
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

        allowed = self._run(env, "gh pr create --draft --title t")
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertTrue(any(c[:3] == ["pr", "create", "--draft"]
                            for c in _gh_calls(self.marker)))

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

    def _stand_in_hook(self, source: str) -> dict:
        """Put a stand-in hook at the root and return a shimmed env that asks it."""
        (self.tmp / ".claude" / "hooks" / "builder_guard.py").write_text(
            source, encoding="utf-8")
        return guard.shim_env(self.cfg, {})

    def test_shim_hands_gh_each_argument_whole(self) -> None:
        env = guard.shim_env(self.cfg, {})
        r = self._run(env, "gh pr comment 5 --body 'a; gh pr merge 5'")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(_gh_calls(self.marker),
                         [["pr", "comment", "5", "--body", "a; gh pr merge 5"]])

    def test_hook_exit_0_without_an_answer_fails_closed(self) -> None:
        # An older hook given a flag it does not know reads no JSON and exits 0 silently.
        env = self._stand_in_hook("import sys\nsys.exit(0)\n")
        r = self._run(env, "gh pr view 5")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(self.marker.exists(), "gh ran on a bare exit 0 from the hook")

    def test_hook_exit_2_stops_gh(self) -> None:
        env = self._stand_in_hook("import sys\nsys.exit(2)\n")
        r = self._run(env, "gh pr view 5")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(self.marker.exists(), "blocked call reached the real gh")

    def test_hook_gets_a_closed_stdin(self) -> None:
        # The hook must read EOF at once, never the leaf's stdin: a hook that falls
        # back to reading JSON would otherwise wait on it (or read it).
        seen = self.tmp / "hook-stdin.txt"
        env = self._stand_in_hook(
            "import sys\n"
            f"open({str(seen)!r}, 'w').write(sys.stdin.read() if sys.stdin else '')\n")
        r = sp.run(["sh", "-c", "gh pr view 5"], env={**os.environ, **env},
                   input="the leaf's own stdin\n", capture_output=True, text=True,
                   timeout=60)
        self.assertEqual(seen.read_text(encoding="utf-8"), "", r.stderr)
        self.assertFalse(self.marker.exists())


class DoBuildWiring(unittest.TestCase):
    """do_build wraps a non-native-guard command builder with the shim: a fake
    vendor builder that calls `gh pr ready` sees it blocked, while `gh pr create
    --draft` and a comment whose body quotes a merge still work — end to end
    through the real do_build path."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        hooks = self.tmp / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy2(HOOK, hooks / "builder_guard.py")
        self.marker = self.tmp / "gh-ran.txt"
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        _fake_gh(self.bin, self.marker)
        self._old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{self.bin}{os.pathsep}{self._old_path}"
        self.addCleanup(os.environ.__setitem__, "PATH", self._old_path)

    def test_generic_builder_gets_the_shim(self) -> None:
        builder_sh = self.tmp / "builder.sh"
        builder_sh.write_text(
            "#!/bin/sh\n"
            "gh pr ready 5; echo \"ready-rc=$?\" > guard-probe.txt\n"
            "gh pr create --draft; echo \"draft-rc=$?\" >> guard-probe.txt\n"
            "gh pr comment 5 --body 'x; gh pr merge 5'; "
            "echo \"comment-rc=$?\" >> guard-probe.txt\n",
            encoding="utf-8")
        builder_sh.chmod(0o755)
        cfg = _cfg(self.tmp)
        cfg.builder = LeafConfig(mode="command", family="generic", argv=[str(builder_sh)])
        cfg.worktree = False  # no target checkout in this test; run in cfg.root
        d = cfg.bundle("GUARD")
        d.mkdir(parents=True)
        (d / "brief.md").write_text("- **Slug:** s\n", encoding="utf-8")
        from pdca_harness import leaves
        leaves.do_build(d, cfg)
        probe = (self.tmp / "guard-probe.txt").read_text(encoding="utf-8")
        self.assertIn("ready-rc=2", probe)   # STOP discipline enforced
        self.assertIn("draft-rc=0", probe)   # legitimate draft-PR path intact
        self.assertIn("comment-rc=0", probe)  # the quoted `; gh pr merge 5` is text
        gh_calls = _gh_calls(self.marker)
        self.assertFalse(any(c[:2] == ["pr", "ready"] for c in gh_calls))
        self.assertTrue(any(c[:3] == ["pr", "create", "--draft"] for c in gh_calls))
        self.assertIn(["pr", "comment", "5", "--body", "x; gh pr merge 5"], gh_calls)


if __name__ == "__main__":
    unittest.main()

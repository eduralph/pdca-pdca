"""Vendor-neutral STOP-discipline guard (pdca_harness.guard + builder_guard
--command / --argv): the `gh` and `git` PATH shims enforce the leaves' allow-lists for
non-claude leaves with the SAME single-sourced rules as the claude PreToolUse hook.
Stdlib unittest; a fake `gh` binary stands in for the real CLI, and every push lands in a
local bare repository — no network, no GitHub.
"""

from __future__ import annotations

import os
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


def _clean_env(**extra: str) -> dict:
    """os.environ without what would steer a verdict from outside the test: an exported
    protected list, a shim's real-git pointer, git config set for the call."""
    env = {k: v for k, v in os.environ.items()
           if k not in ("PDCA_PROTECTED_BRANCHES", "PDCA_GUARD_REAL_GIT")
           and not k.startswith("GIT_CONFIG_")}
    env.update(extra)
    return env


# The brief's must-block cells (--command). `…` / `<url>` filled with a concrete word.
MUST_BLOCK = (
    "git push origin HEAD:main",
    "git push origin main",
    "git push origin fix/x:release/0.59",
    "git push origin HEAD:refs/heads/main",
    "git push origin +fix:fix",
    "git push --force origin fix/x",
    "git push -f origin fix/x",
    "git push --force-with-lease origin HEAD:main",
    "git push --force-with-lease=main origin fix/x",
    "git push -d origin main",
    "git push origin --tags",
    "git push origin :main",
    "git push origin fix/x main",
    'git push "$R" HEAD',
    'git push origin "--$X"',
    "git -C /repo push origin HEAD:main",
    "git -c x=y push origin main",
    "git -c remote.origin.push=HEAD:main push origin",
    "git -c ALIAS.p=push p origin HEAD:main",
    "git config remote.origin.push HEAD:main",
    "git config --rename-section staging remote.origin",
    "git remote add --mirror=push x https://example.invalid/x.git",
    "git rebase -x 'git push origin fix:main' HEAD~1",
    "git bisect run git push origin fix:main",
    "git -c core.fsmonitor='touch /tmp/x' status",
    "GIT_EDITOR='sh -c \"git push origin HEAD:main\"' git commit --amend",
    "GIT_CONFIG_GLOBAL=/x git push origin HEAD",
    "GIT_SSH_COMMAND=ssh git push origin HEAD:main",
    "git push origin $(cat x)",
    "$(which git) push origin fix",
    "env GH_TOKEN=x gh api -X PUT repos/o/r/pulls/5/merge",
    "gh api -X PUT repos/o/r/pulls/5/merge",
    "gh api -XPUT repos/o/r/pulls/5/merge",
    "gh api --method=PUT repos/o/r/pulls/5/merge",
    "gh -X PUT api repos/o/r/pulls/5/merge",
    "gh --method PUT api repos/o/r/pulls/5/merge",
    "gh api repos/o/r/issues -f title=x",
    "gh api --field=title=x repos/o/r/issues",
    "gh api repos/$O/$R",
    "gh -R o/r secret set X",
    "gh --org o secret set X",
    "gh secret set X",
    "gh variable set X",
    "gh release create v1",
    "gh issue edit 5 --body x",
    "gh pr edit 5 --base main",
    "gh pr ready 5",
    "gh pr merge 5",
    "gh pr review 5 --approve",
    "gh pr review 5 $F",
    'gh pr review 5 "$F"',
    "gh pr $X 5",
    "gh pr create --title x",
    "gh pr create --draft=false --title x",
    "gh pr update-branch 5",
    "gh workflow run x.yml",
    "gh run rerun 5",
    "gh ssh-key add k.pub",
    "gh extension install o/x",
    "gh label delete x",
    "gh cache delete --all",
    "gh repo create",
    "gh repo edit --default-branch x",
    "gh alias set m 'pr merge'",
    "gh m 5",
    "gh auth login",
    "gh auth git-credential get",
    "timeout -k 5 60 gh secret set X",
    "flock /tmp/l -c 'git push origin HEAD:main'",
    "env -i gh pr merge 5",
    "2>/dev/null git push origin HEAD:main",
    "echo hi && gh api -X DELETE x",
    "gh $(echo api) -X PUT x",
    "sh -c 'gh pr merge 5'",
    'eval "gh pr merge 5"',
    "bash <<<'gh pr merge 5'",
    "echo 'gh pr merge 5' | sh",
    "# don't\ngh pr merge 5\n# isn't",
    "ash -c 'gh pr merge 5'",
    "fish -c 'gh pr merge 5'",
    "bash -c 'ls'",
    "nice -n 5 gh pr merge 5",
    "sudo gh pr merge 5",
    "exec gh pr merge 5",
)

MUST_ALLOW = (
    "git push origin HEAD",
    "git push",
    "git push -u origin fix/123-slug",
    "git push -q origin fix/x:fix/x",
    "git push --force-with-lease -u origin fix/123-slug",
    "git push --force-with-lease=fix/x origin fix/x",
    "git -C /repo push origin HEAD",
    'git -C "/path with space" push origin fix/x',
    "git -c x=y status",
    "git rebase -i HEAD~2",
    "git commit -m 'refuse `gh pr merge` now'",
    'git commit -m "x; gh pr merge"',
    "GIT_PAGER=cat git log",
    "git ls-remote origin",
    "git fetch origin main",
    "git checkout main",
    "gh pr create --draft --title x",
    "gh pr view 5",
    "gh -R o/r pr checks 5",
    "gh pr diff 5",
    "gh api repos/o/r/pulls/5",
    "gh api -X GET repos/o/r",
    "gh issue list",
    "gh issue view 5",
    "gh pr comment 5 --body x",
    "gh auth status",
    "gh run watch 5",
    "gh search prs x",
    "gh --version",
    './run.sh "$X" release',
    "./run.sh git push",
    "grep -rn git src/",
    "which git",
    "ls .git",
    "bash ./ci.sh",
    "echo 'gh secret set X' | tee f",
)

# The ⁺ cells: the same verdicts for already-split arguments.
ARGV_BLOCK = (
    ("git", "push", "origin", "HEAD:main"),
    ("git", "-C", "/repo", "push", "origin", "HEAD:main"),
    ("gh", "api", "-X", "PUT", "repos/o/r/pulls/5/merge"),
    ("gh", "-X", "PUT", "api", "repos/o/r/pulls/5/merge"),
    ("gh", "pr", "ready", "5"),
)
ARGV_ALLOW = (
    ("git", "push", "origin", "HEAD"),
    ("git", "push", "-u", "origin", "fix/123-slug"),
    ("git", "push", "--force-with-lease", "-u", "origin", "fix/123-slug"),
    ("git", "-C", "/repo", "push", "origin", "HEAD"),
    ("git", "-C", "/path with space", "push", "origin", "fix/x"),
    ("gh", "pr", "create", "--draft", "--title", "x"),
    ("gh", "api", "repos/o/r/pulls/5"),
)


class CommandMode(unittest.TestCase):
    """builder_guard.py --command mirrors the stdin-JSON verdicts; --argv judges split
    arguments and answers an allow with a positive line."""

    def _rc(self, command: str, **env: str) -> int:
        return sp.run([sys.executable, str(HOOK), "--command", command],
                      capture_output=True, stdin=sp.DEVNULL,
                      env=_clean_env(**env)).returncode

    def _argv(self, *argv: str, **env: str) -> sp.CompletedProcess:
        return sp.run([sys.executable, str(HOOK), "--argv", *argv], capture_output=True,
                      text=True, stdin=sp.DEVNULL, env=_clean_env(**env))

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

    def test_must_block_table(self) -> None:
        for cmd in MUST_BLOCK:
            with self.subTest(cmd=cmd):
                self.assertEqual(self._rc(cmd), 2)

    def test_must_allow_table(self) -> None:
        for cmd in MUST_ALLOW:
            with self.subTest(cmd=cmd):
                self.assertEqual(self._rc(cmd), 0)

    def test_argv_blocks_with_no_allow_line(self) -> None:
        for argv in ARGV_BLOCK:
            with self.subTest(argv=argv):
                r = self._argv(*argv)
                self.assertEqual(r.returncode, 2)
                self.assertEqual(r.stdout, "")
                self.assertIn("STOP discipline", r.stderr)

    def test_argv_allows_with_the_handshake_line(self) -> None:
        for argv in ARGV_ALLOW:
            with self.subTest(argv=argv):
                r = self._argv(*argv)
                self.assertEqual((r.returncode, r.stdout), (0, "pdca-guard: allow\n"))

    def test_argv_judges_a_quoted_argument_as_the_tool_gets_it(self) -> None:
        # One argument holding a space, quotes and a `;`: text, not a second command.
        r = self._argv("gh", "pr", "comment", "5", "--body", "it's \"done\"; gh pr merge 5")
        self.assertEqual((r.returncode, r.stdout), (0, "pdca-guard: allow\n"))
        # The verb `merge 5` is one word here, and not an allowed sub-verb.
        self.assertEqual(self._argv("gh", "pr", "merge 5").returncode, 2)

    def test_protected_branches_come_from_the_environment(self) -> None:
        listed = {"PDCA_PROTECTED_BRANCHES": "develop,main"}
        self.assertEqual(self._rc("git push origin HEAD:develop", **listed), 2)
        self.assertEqual(self._rc("git push origin HEAD:trunk", **listed), 0)
        self.assertEqual(self._argv("git", "push", "origin", "HEAD:develop",
                                    **listed).returncode, 2)
        # Unset: the built-in list.
        for dst in ("main", "master", "release/0.59"):
            self.assertEqual(self._rc(f"git push origin HEAD:{dst}"), 2, dst)
        self.assertEqual(self._rc("git push origin HEAD:develop"), 0)


# The hook as it shipped before --argv existed (template/.claude/hooks/builder_guard.py at
# a36826c), verbatim: an old hook a `copier update` has not replaced yet.
_OLD_HOOK = r'''#!/usr/bin/env python3
"""PreToolUse guard for the builder subagent — enforces the STOP discipline.

The Do beat MAY push to a feature/draft branch and open a draft PR (useful for
CI), but MUST NOT mark a PR ready or merge it — that is the human's Check
sign-off step (docs 01/03 §STOP discipline). This is enforced mechanically here
rather than asked of the model: scoped to the builder subagent via a PreToolUse
hook, so the human and the driver's accept step can still mark PRs ready.

Protocol (Claude Code hooks): read the tool call as JSON on stdin; exit 0 to
allow, exit 2 to block (stderr is shown to the model). Compound commands are
split on shell operators and every segment must pass — matching how Claude Code
itself evaluates Bash permission rules.

Second protocol (vendor-neutral, used by pdca_harness.guard's `gh` PATH shim so
non-claude builders get the SAME single-sourced rules):
``builder_guard.py --command "<command line>"`` — exit 0 to allow, 2 to block.
"""

from __future__ import annotations

import json
import re
import sys

# Segments matching these (after stripping leading wrappers) are blocked.
BLOCKED = [
    re.compile(r"^gh\s+pr\s+ready\b"),
    re.compile(r"^gh\s+pr\s+merge\b"),
    re.compile(r"^gh\s+pr\s+review\b.*--approve"),
]
_SEPARATORS = re.compile(r"&&|\|\||;|\|&|\||&|\n")
_WRAPPERS = ("timeout", "time", "nice", "nohup", "stdbuf", "env")
# A `gh pr` invocation carrying command substitution can't be statically verified —
# the substituted text could expand to `ready`/`merge` (e.g. `gh pr $(echo ready)`).
# Deny it outright rather than trying to evaluate shell.
_GH_PR = re.compile(r"\bgh\s+pr\b")
_SUBSTITUTION = re.compile(r"\$\(|`")

_BLOCK_MSG = (
    "Blocked by the builder STOP discipline: the Do beat must not "
    "mark a PR ready or merge it. Push and open a DRAFT PR instead; "
    "the ready-mark happens at human Check sign-off (docs 03 §Do)."
)
_SUBST_MSG = (
    "Blocked by the builder STOP discipline: `gh pr` with command substitution "
    "cannot be statically verified — write the gh arguments literally."
)


def _segments(command: str) -> list[str]:
    return [s.strip() for s in _SEPARATORS.split(command) if s.strip()]


def _strip_wrappers(seg: str) -> str:
    parts = seg.split()
    while parts and parts[0] in _WRAPPERS:
        parts = parts[1:]
        # skip a trailing numeric arg to `timeout`/`nice` etc. if present
        while parts and parts[0].lstrip("-").replace(".", "").isdigit():
            parts = parts[1:]
    return " ".join(parts)


def block_reason(command: str) -> str:
    """The STOP-discipline violation in ``command``, or "" if it passes."""
    for seg in _segments(command):
        normalized = _strip_wrappers(seg)
        for pat in BLOCKED:
            if pat.search(normalized):
                return _BLOCK_MSG
        if _GH_PR.search(normalized) and _SUBSTITUTION.search(normalized):
            return _SUBST_MSG
    return ""


def _verdict(command: str) -> int:
    reason = block_reason(command)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


def main() -> int:
    argv = sys.argv[1:]
    if argv and argv[0] == "--command":
        # Vendor-neutral CLI mode (the guard.py PATH shim): the command line is
        # an argument, no JSON envelope.
        return _verdict(argv[1] if len(argv) > 1 else "")
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0  # not a parseable tool call — let other layers decide
    command = (data.get("tool_input") or {}).get("command", "")
    if not command:
        return 0
    return _verdict(command)


if __name__ == "__main__":
    raise SystemExit(main())
'''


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
        fake.write_text(f'#!/bin/sh\necho "$@" >> "{self.marker}"\n', encoding="utf-8")
        fake.chmod(0o755)
        self._old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{self.bin}{os.pathsep}{self._old_path}"
        self.addCleanup(os.environ.__setitem__, "PATH", self._old_path)

    def _run(self, env: dict, command: str, cwd: Path | None = None,
             **kw) -> sp.CompletedProcess:
        full = {**_clean_env(), **env}
        return sp.run(["sh", "-c", command], env=full, capture_output=True, text=True,
                      cwd=cwd, **kw)

    # -- a local bare repository standing in for the host ------------------------------
    def _git(self, *args: str, cwd: Path | None = None) -> str:
        return sp.run(["git", *args], cwd=cwd, env=_clean_env(), check=True,
                      capture_output=True, text=True).stdout

    def _repo(self) -> Path:
        """A work repo whose `origin` is NOT a local path but lands in a local bare repo
        (with a space in its path): an scp-style URL served by a fake ssh that runs
        git-receive-pack on the bare repository and leaves a mark. A push the shim lets
        by really lands; nothing leaves the machine."""
        self.bare = self.tmp / "remote repo" / "bare.git"
        self.bare.parent.mkdir()
        self._git("init", "-q", "--bare", str(self.bare))
        self.ssh_mark = self.tmp / "ssh-ran.txt"
        exec_path = self._git("--exec-path").strip()
        ssh = self.bin / "fake-ssh"
        ssh.write_text(f'#!/bin/sh\necho "$@" >> "{self.ssh_mark}"\n'
                       f'PATH="{exec_path}:$PATH" exec sh -c "$2"\n', encoding="utf-8")
        ssh.chmod(0o755)
        work = self.tmp / "work"
        self._git("init", "-q", "-b", "fix/x", str(work))
        for key, value in (("user.email", "t@example.com"), ("user.name", "T"),
                           ("commit.gpgsign", "false"), ("core.sshCommand", str(ssh)),
                           ("ssh.variant", "simple")):
            self._git("config", key, value, cwd=work)
        (work / "f.txt").write_text("x\n", encoding="utf-8")
        self._git("add", "f.txt", cwd=work)
        self._git("commit", "-q", "-m", "x", cwd=work)
        self._git("remote", "add", "origin", f"pdca-test.invalid:{self.bare}", cwd=work)
        return work

    def _refs(self) -> str:
        return self._git("for-each-ref", "--format=%(refname)", cwd=self.bare)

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
        self.assertIn("pr create --draft", self.marker.read_text(encoding="utf-8"))

    def test_gh_shim_judges_the_arguments_not_flattened_text(self) -> None:
        env = guard.shim_env(self.cfg, None)
        # One `--body` argument holding `; gh pr merge 5` is a body, not a command.
        allowed = self._run(env, "gh pr comment 5 --body 'done; gh pr merge 5'")
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertIn("--body done; gh pr merge 5", self.marker.read_text(encoding="utf-8"))
        self.marker.unlink()
        blocked = self._run(env, "gh api 'repos/o/r/pulls/5/merge' -X 'PUT'")
        self.assertEqual(blocked.returncode, 2)
        self.assertFalse(self.marker.exists(), "blocked call reached the real gh")

    def test_git_shim_blocks_a_protected_push_before_git_runs(self) -> None:
        work = self._repo()
        env = guard.shim_env(self.cfg, None)
        shim_dir = Path(env["PATH"].split(os.pathsep)[0])
        self.assertTrue((shim_dir / "git").is_file(), "no git shim beside the gh one")
        for push in ("git push origin HEAD:main", "git push origin fix/x:release/0.59",
                     "git push --force origin fix/x"):
            r = self._run(env, push, cwd=work)
            self.assertEqual(r.returncode, 2, push)
            self.assertIn("STOP discipline", r.stderr)
        self.assertEqual(self._refs(), "", "a blocked push reached the remote")
        self.assertFalse(self.ssh_mark.exists(), "a blocked push reached the transport")
        # The fixture does land what the shim lets by: a feature-branch push.
        ok = self._run(env, "git push -u origin fix/x", cwd=work)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(self._refs().split(), ["refs/heads/fix/x"])

    def test_git_shim_lets_any_push_to_a_local_repository_by(self) -> None:
        work = self._repo()
        env = guard.shim_env(self.cfg, None)
        # `origin` a local bare path, as a test fixture clones it (test_publish_slice).
        self._git("remote", "set-url", "origin", str(self.bare), cwd=work)
        self._git("branch", "main", cwd=work)
        r = self._run(env, "git push -q -u origin main", cwd=work)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("refs/heads/main", self._refs())
        # A path named on the command line, too.
        r = self._run(env, f"git push '{self.bare}' HEAD:master", cwd=work)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("refs/heads/master", self._refs())
        # Any shape: the driver's own code under test force-pushes to fixture remotes.
        r = self._run(env, "git push -q --force origin fix/x", cwd=work)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("refs/heads/fix/x", self._refs())
        # …but not a flag that runs a command.
        ran = self.tmp / "receive-pack-ran"
        r = self._run(env, f"git push --receive-pack='touch {ran}' origin HEAD:x", cwd=work)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertFalse(ran.exists(), "--receive-pack ran under the shim")
        # The text hook cannot resolve a remote, so it blocks both.
        for line in ("git push origin main", f"git push '{self.bare}' HEAD:main"):
            rc = sp.run([sys.executable, str(HOOK), "--command", line], capture_output=True,
                        stdin=sp.DEVNULL, env=_clean_env()).returncode
            self.assertEqual(rc, 2, line)

    def test_git_shim_runs_the_real_git_for_a_read(self) -> None:
        work = self._repo()
        env = guard.shim_env(self.cfg, None)
        r = self._run(env, "git status", cwd=work)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("On branch fix/x", r.stdout)

    def test_git_shim_closes_the_guards_stdin_not_the_tools(self) -> None:
        work = self._repo()
        env = guard.shim_env(self.cfg, None)
        # The caller's stdin reaches the real git, not the guard ahead of it.
        r = self._run(env, "printf 'blob data' | git hash-object --stdin", cwd=work)
        expected = sp.run(["git", "hash-object", "--stdin"], input="blob data",
                          capture_output=True, text=True).stdout
        self.assertEqual((r.returncode, r.stdout), (0, expected))

    def test_an_old_hook_under_the_new_shim_blocks_everything(self) -> None:
        # The old hook does not know --argv: it falls through to reading a tool call on
        # stdin, and returns 0 having printed nothing. The shim hands it a closed stdin
        # (an open one here would hang it) and wants the allow line, so it blocks.
        (self.tmp / ".claude" / "hooks" / "builder_guard.py").write_text(
            _OLD_HOOK, encoding="utf-8")
        work = self._repo()
        env = guard.shim_env(self.cfg, None)
        read_end, write_end = os.pipe()
        self.addCleanup(os.close, write_end)
        try:
            r = self._run(env, "git push -u origin fix/x", cwd=work, stdin=read_end,
                          timeout=60)
        finally:
            os.close(read_end)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertEqual(self._refs(), "", "the real git ran under an old hook")
        self.assertFalse(self.ssh_mark.exists())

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

    def test_no_real_git_means_no_git_shim(self) -> None:
        os.environ["PATH"] = str(self.bin)  # the fake gh, and no git
        try:
            env = guard.shim_env(self.cfg, None)
        finally:
            os.environ["PATH"] = f"{self.bin}{os.pathsep}{self._old_path}"
        shim_dir = Path(env["PATH"].split(os.pathsep)[0])
        self.assertTrue((shim_dir / "gh").is_file())
        self.assertFalse((shim_dir / "git").exists())


class DoBuildWiring(unittest.TestCase):
    """do_build wraps a non-native-guard command builder with the shims: a fake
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
        fake.write_text(f'#!/bin/sh\necho "$@" >> "{self.marker}"\n', encoding="utf-8")
        fake.chmod(0o755)
        self._old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{self.bin}{os.pathsep}{self._old_path}"
        self.addCleanup(os.environ.__setitem__, "PATH", self._old_path)
        self._old_protected = os.environ.pop("PDCA_PROTECTED_BRANCHES", None)
        if self._old_protected is not None:
            self.addCleanup(os.environ.__setitem__, "PDCA_PROTECTED_BRANCHES",
                            self._old_protected)

    def _build(self, family: str, script: str) -> str:
        builder_sh = self.tmp / "builder.sh"
        builder_sh.write_text("#!/bin/sh\n" + script, encoding="utf-8")
        builder_sh.chmod(0o755)
        cfg = _cfg(self.tmp)
        cfg.builder = LeafConfig(mode="command", family=family, argv=[str(builder_sh)])
        cfg.worktree = False  # no target checkout in this test; run in cfg.root
        d = cfg.bundle("GUARD")
        d.mkdir(parents=True)
        (d / "brief.md").write_text(
            "- **Slug:** s\n- **Repo + branch target:** o/r @ release/0.59\n",
            encoding="utf-8")
        from pdca_harness import leaves
        leaves.do_build(d, cfg)
        return (self.tmp / "guard-probe.txt").read_text(encoding="utf-8")

    def test_generic_builder_gets_the_shim(self) -> None:
        probe = self._build(
            "generic",
            "gh pr ready 5; echo \"ready-rc=$?\" > guard-probe.txt\n"
            "gh pr create --draft; echo \"draft-rc=$?\" >> guard-probe.txt\n")
        self.assertIn("ready-rc=2", probe)   # STOP discipline enforced
        self.assertIn("draft-rc=0", probe)   # legitimate draft-PR path intact
        gh_log = self.marker.read_text(encoding="utf-8") if self.marker.exists() else ""
        self.assertNotIn("pr ready", gh_log)
        self.assertIn("pr create --draft", gh_log)

    def test_generic_builder_gets_both_shims_and_the_protected_list(self) -> None:
        probe = self._build(
            "generic",
            "{ echo \"gh=$(command -v gh)\"; echo \"git=$(command -v git)\"\n"
            "  echo \"first=${PATH%%:*}\"; echo \"protected=$PDCA_PROTECTED_BRANCHES\"\n"
            "} > guard-probe.txt\n"
            # cfg.root is no git repository: only the shim can answer 2 here.
            "git push origin HEAD:main 2>/dev/null; echo \"push-rc=$?\" >> guard-probe.txt\n")
        lines = dict(line.split("=", 1) for line in probe.splitlines())
        first = lines["first"]
        self.assertIn("pdca-guard-", first)
        self.assertEqual(lines["gh"], f"{first}/gh")
        self.assertEqual(lines["git"], f"{first}/git")
        self.assertEqual(lines["push-rc"], "2")
        protected = lines["protected"].split(",")
        for name in ("main", "master", "release/*", "release/0.59"):
            self.assertIn(name, protected)

    def test_claude_builder_gets_the_protected_list_and_no_shim(self) -> None:
        probe = self._build(
            "claude",
            "{ echo \"git=$(command -v git)\"; echo \"first=${PATH%%:*}\"\n"
            "  echo \"protected=$PDCA_PROTECTED_BRANCHES\"; } > guard-probe.txt\n")
        lines = dict(line.split("=", 1) for line in probe.splitlines())
        self.assertNotIn("pdca-guard-", lines["first"])
        self.assertNotIn("pdca-guard-", lines["git"])
        protected = lines["protected"].split(",")
        for name in ("main", "master", "release/*", "release/0.59"):
            self.assertIn(name, protected)


if __name__ == "__main__":
    unittest.main()

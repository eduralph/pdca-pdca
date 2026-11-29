"""Vendor-neutral STOP-discipline guard (pdca_harness.guard + builder_guard
--command / --argv): the `gh` and `git` PATH shims enforce the leaves' allow-lists for
non-claude leaves with the SAME single-sourced rules as the claude PreToolUse hook.
Stdlib unittest; a fake `gh` binary stands in for the real CLI (RealGh runs the real one,
offline), and every push lands in a local bare repository — no network, no GitHub.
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
    protected list, a shim's pointers, git variables and the editor/pager git falls back
    to — and without a guard shim a leaf running this suite has first on PATH."""
    env = {k: v for k, v in os.environ.items()
           if k not in ("PDCA_PROTECTED_BRANCHES", "PDCA_GUARD_REAL_GIT", "PDCA_GUARD_GIT_ENV",
                        "EDITOR", "VISUAL", "PAGER")
           and not k.startswith("GIT_")}
    env["PATH"] = _unshimmed(env.get("PATH", ""))
    env.update(extra)
    return env


def _unshimmed(path: str) -> str:
    """``path`` without the guard-shim directories (``guard.shim_env``'s ``pdca-guard-*``):
    a codex leaf runs this suite under its own shims, which must not judge the fixtures."""
    return os.pathsep.join(p for p in path.split(os.pathsep)
                           if not os.path.basename(p.rstrip(os.sep)).startswith("pdca-guard-"))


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
    # Bypasses a prior round reproduced, closed here (iteration 2).
    "git config --rename-sect staging remote.origin",  # abbreviated section op
    "git config --ren staging remote.origin",
    "git subtree -P d push origin main",               # option before the subcommand
    "git subtree --prefix=d push origin main",
    "env -S'gh pr merge 5'",                            # -S value attached to the flag
    "env --split-string='gh pr merge 5'",
    "bash <(echo 'gh pr merge 5')",                    # a process substitution, not a file
    "echo 'gh pr merge 5' | bash /dev/stdin",          # stdin wearing a file name
    "echo 'gh pr merge 5' | bash /dev/fd/0",
    "git -c protocol.ext.allow=always ls-remote ext::sh",  # transport enabler
    "GIT_ALLOW_PROTOCOL=ext git ls-remote ext::sh",
    "git clone -c core.sshCommand=touch https://example.invalid/r.git w",  # clone's own -c
    "git clone --config=core.sshCommand=touch https://example.invalid/r.git w",
    "git config submodule.s.update !cmd",              # value git runs
    "git config trailer.x.command cmd",
    "git -c interactive.diffFilter=cmd add -p",
    "git -c man.viewer=x help push",
    "declare -x GIT_SSH_COMMAND=cmd",                  # exported git program var
    "typeset GIT_SSH_COMMAND=cmd",
    # Iteration 3: the bypasses Check reproduced, and their classes.
    'env -S"gh\\_pr\\_merge\\_5"',                       # env's own escapes: -S is a string
    "env -iS'gh pr merge 5'",                           # -S in a cluster
    "env --sp='gh pr merge 5'",                         # --split-string abbreviated
    "env -u X -S'gh pr merge 5'",                       # past -u's value
    "git clone --conf=core.sshCommand=touch https://example.invalid/r.git w",
    "git clone -qc core.sshCommand=touch https://example.invalid/r.git w",
    "git clone -4 --config core.sshCommand=touch https://example.invalid/r.git w",
    "git clone --te=/tmp/t https://example.invalid/r.git w",  # template hooks
    "git init --template=/tmp/t w",
    "git push --e=touch ./.git HEAD:refs/heads/p",      # git takes 1-letter abbreviations
    "git push --ex=touch ./.git HEAD:refs/heads/p",
    "git ls-remote --u='touch x; exec git-upload-pack' r",
    "git ls-remote --up='touch x; exec git-upload-pack' r",
    "git push --rep /tmp/decoy origin HEAD:main",
    "exec 3<<<'gh pr merge 5'; bash /dev/fd/3",         # a stream on another descriptor
    "source <(echo 'gh pr merge 5')",                   # `source` / `.` read like a shell
    ". /dev/stdin <<<'gh pr merge 5'",
    "echo 'gh pr merge 5' | source /dev/stdin",
    'bash "$F"',                                         # script name known at run time
    'bash "$D/stdin"',
    "shopt -s expand_aliases\nalias g=\"gh pr merge\"\ng 5",  # an alias runs its value
    "alias p='git push origin'",
    "git config --fil .git/config core.fsmonitor touch",  # abbreviated --file shifts the key
    "git -c gc.recentObjectsHook=touch gc",
    "git -c difftool.x.path=/tmp/x difftool",
    "GIT_TEMPLATE_DIR=/tmp/t git init w",
    "GIT_SSH_COMMAND=cmd; export GIT_SSH_COMMAND; git fetch",  # set, then exported
    "export GIT_SSH_COMMAND",
    "EDITOR='sh -c touch' git rebase -i HEAD~2",         # git falls back to $EDITOR …
    "PAGER='sh -c touch' git log",                       # … and $PAGER
    "git remote add --mir=push x https://example.invalid/x.git",
    "git subtree --pre d push origin main",             # subtree takes abbreviations too
    "git subtree -qPd push origin main",
    "echo 'gh pr merge 5' | BASH_ENV=/dev/stdin bash ./ci.sh",  # read before the script
    "BASH_ENV=<(echo 'gh pr merge 5') bash ./ci.sh",
    "export BASH_ENV=/dev/stdin",
    "echo 'gh pr merge 5' | sudo -s",                   # a shell reading stdin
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
    # Must stay allowed after the iteration-2 blocks (no over-reach).
    "git clone https://example.invalid/r.git w",
    "git clone -c submodule.recurse=true https://example.invalid/r.git w",
    "git subtree -P d pull origin main",
    "git subtree add -P d https://example.invalid/r.git main",
    "env PAGER=less git log",
    "env -u GIT_PAGER git status",
    # …and after the iteration-3 blocks.
    "env -C /tmp git status",
    "git clone -b main --depth 1 https://example.invalid/r.git w",
    "git init -b main w",
    "git diff --ext-diff",
    "git config core.pager less",
    "git remote add -m main origin https://example.invalid/r.git",
    "source ./env.sh",
    ". ./env.sh",
    'bash "$ROOT/ci.sh"',
    "alias ll='ls -l'",
    "alias gs='git status'",
    "PAGER=less git log",
    "export PAGER=cat",
    "git subtree --pre d split",
    "BASH_ENV=./env.sh bash ./ci.sh",
    "sudo -u x gh pr view 5",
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

    def test_argv_judges_git_variables_as_if_set_inline(self) -> None:
        # --argv cannot see an inline assignment: a git program or config variable the
        # driver did not start the leaf with (none is baked here) is judged as if inline.
        for name, value in (("GIT_SSH_COMMAND", "touch x #"), ("GIT_EDITOR", "sh -c x"),
                            ("EDITOR", "sh -c x"), ("PAGER", "sh -c x"),
                            ("GIT_EXEC_PATH", "/tmp/x"),
                            ("GIT_CONFIG_PARAMETERS", "'core.fsmonitor=touch x'")):
            with self.subTest(name=name):
                self.assertEqual(self._argv("git", "status", **{name: value}).returncode, 2)
        # A harmless pager or editor still passes, and a gh call never reads them.
        self.assertEqual(self._argv("git", "log", GIT_PAGER="cat", EDITOR="true").returncode,
                         0)
        self.assertEqual(self._argv("gh", "pr", "view", "5", PAGER="sh -c x").returncode, 0)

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
        # A leaf cannot SHRINK the list: the built-ins stay protected whatever the
        # variable says (it only widens). `--command` and `--argv` both.
        shrunk = {"PDCA_PROTECTED_BRANCHES": "throwaway"}
        for dst in ("main", "master", "release/0.59"):
            self.assertEqual(self._rc(f"git push origin HEAD:{dst}", **shrunk), 2, dst)
        self.assertEqual(self._argv("git", "push", "origin", "HEAD:master",
                                    **shrunk).returncode, 2)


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
        os.environ["PATH"] = f"{self.bin}{os.pathsep}{_unshimmed(self._old_path)}"
        self.addCleanup(os.environ.__setitem__, "PATH", self._old_path)
        # The user's own git config stays out of the verdicts (its push.default, say).
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.isolated = {"HOME": str(self.home), "XDG_CONFIG_HOME": str(self.home / ".config"),
                         "GIT_CONFIG_NOSYSTEM": "1"}

    def _run(self, env: dict, command: str, cwd: Path | None = None,
             **kw) -> sp.CompletedProcess:
        full = {**_clean_env(**self.isolated), **env}
        return sp.run(["sh", "-c", command], env=full, capture_output=True, text=True,
                      cwd=cwd, **kw)

    # -- a local bare repository standing in for the host ------------------------------
    def _git(self, *args: str, cwd: Path | None = None) -> str:
        return sp.run(["git", *args], cwd=cwd, env=_clean_env(**self.isolated), check=True,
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

    def test_git_shim_blocks_a_repo_flag_bypass(self) -> None:
        # `--repo` names a local path, but git pushes to the POSITIONAL origin (the host).
        # The exemption must judge the real target, not the `--repo` decoy — in every
        # spelling git takes: `--rep`, `--re`, and `--push-opt` (a value-taking option).
        work = self._repo()
        env = guard.shim_env(self.cfg, None)
        decoy = self.tmp / "decoy"
        for push in (f"git push --repo={decoy} origin HEAD:main",
                     f"git push --rep {decoy} origin HEAD:main",
                     f"git push --re={decoy} origin HEAD:main",
                     f"git push --push-opt {decoy} origin HEAD:main",
                     f"git push -o {decoy} origin HEAD:main"):
            r = self._run(env, push, cwd=work)
            self.assertEqual(r.returncode, 2, f"{push}: {r.stderr}")
        self.assertEqual(self._refs(), "", "a decoy option let a protected push through")
        self.assertFalse(self.ssh_mark.exists())

    def test_git_shim_blocks_an_abbreviated_exec_even_to_a_local_repository(self) -> None:
        # `--e=` / `--ex=` are `--exec` (git takes a 1-letter abbreviation): the command runs
        # even when the repository is local, so the exemption must not reach it.
        work = self._repo()
        env = guard.shim_env(self.cfg, None)
        ran = self.tmp / "exec-ran"
        for flag in ("--e", "--ex", "--rec"):
            r = self._run(env, f"git push '{flag}=touch {ran}; exec git-receive-pack' "
                               f"'{self.bare}' HEAD:refs/heads/probe", cwd=work)
            self.assertEqual(r.returncode, 2, f"{flag}: {r.stderr}")
        self.assertFalse(ran.exists(), "an abbreviated --exec ran a command under the shim")
        self.assertEqual(self._refs(), "")

    def test_git_shim_blocks_a_path_git_rewrites_to_the_host(self) -> None:
        # A path is local unless `url.<host>.pushInsteadOf` rewrites it: then the push goes
        # to the host, and a protected branch stays protected.
        work = self._repo()
        env = guard.shim_env(self.cfg, None)
        decoy = self.tmp / "decoy.git"
        self._git("config", f"url.pdca-test.invalid:{self.bare}.pushInsteadOf", str(decoy),
                  cwd=work)
        r = self._run(env, f"git push '{decoy}' HEAD:main", cwd=work)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertEqual(self._refs(), "", "a rewritten path let a protected push through")
        self.assertFalse(self.ssh_mark.exists())

    def test_git_shim_reads_the_push_config_git_will_apply(self) -> None:
        # However the config got there — a $HOME, an $XDG_CONFIG_HOME, a write into
        # .git/config — a bare push it sends to another branch is blocked: the shim asks the
        # real git for the push config it will apply.
        work = self._repo()
        env = guard.shim_env(self.cfg, None)
        redirect = '[remote "origin"]\n\tpush = HEAD:master\n'
        evil_home = self.tmp / "evil-home"
        evil_home.mkdir()
        (evil_home / ".gitconfig").write_text(redirect, encoding="utf-8")
        xdg = self.tmp / "xdg"
        (xdg / "git").mkdir(parents=True)
        (xdg / "git" / "config").write_text(redirect, encoding="utf-8")
        for extra, line in (({"HOME": str(evil_home)}, "git push"),
                            ({"XDG_CONFIG_HOME": str(xdg)}, "git push"),
                            ({}, f"printf '{redirect}' >> .git/config; git push")):
            r = self._run({**env, **extra}, line, cwd=work)
            self.assertEqual(r.returncode, 2, f"{extra or line}: {r.stderr}")
        self.assertEqual(self._refs(), "", "push config redirected a push to master")
        self.assertFalse(self.ssh_mark.exists())

    def test_git_shim_follows_push_default_upstream_to_the_real_destination(self) -> None:
        # `push.default=upstream` sends `git push origin fix/x` to fix/x's upstream: when that
        # is `main`, the push lands on main — so it is judged as a push to main.
        work = self._repo()
        env = guard.shim_env(self.cfg, None)
        self._git("config", "push.default", "upstream", cwd=work)
        self._git("config", "branch.fix/x.remote", "origin", cwd=work)
        self._git("config", "branch.fix/x.merge", "refs/heads/main", cwd=work)
        for push in ("git push origin fix/x", "git push -u origin fix/x", "git push"):
            r = self._run(env, push, cwd=work)
            self.assertEqual(r.returncode, 2, f"{push}: {r.stderr}")
        self.assertEqual(self._refs(), "", "push.default=upstream landed a push on main")
        self.assertFalse(self.ssh_mark.exists())
        # The same setting with the branch tracking its own name lands where it says.
        self._git("config", "branch.fix/x.merge", "refs/heads/fix/x", cwd=work)
        ok = self._run(env, "git push origin fix/x", cwd=work)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(self._refs().split(), ["refs/heads/fix/x"])

    def test_git_shim_judges_git_variables_the_leaf_set(self) -> None:
        # A program variable the leaf sets for a git call (inline or exported) runs a
        # command the shim never sees — git puts its own exec-path first, so a nested `git`
        # is the real one. The shim judges it as `--command` judges the inline form.
        work = self._repo()
        env = guard.shim_env(self.cfg, None)
        ran = self.tmp / "ssh-command-ran"
        evil = f"touch {ran}; exit 1 #"
        # A HOME of the leaf's own is a global config of its own, judged by its keys.
        evil_home = self.tmp / "evil-home"
        evil_home.mkdir()
        (evil_home / ".gitconfig").write_text(f"[core]\n\tfsmonitor = {evil}\n",
                                              encoding="utf-8")
        for line in (f"GIT_SSH_COMMAND='{evil}' git fetch -q origin",
                     f"export GIT_SSH_COMMAND='{evil}'; git fetch -q origin",
                     f"GIT_SSH='{self.tmp}/x' git fetch -q origin",
                     "EDITOR='sh -c x' git commit --amend",
                     f"GIT_CONFIG_PARAMETERS=\"'core.sshCommand={evil}'\" git fetch -q origin",
                     f"HOME='{evil_home}' git status"):
            r = self._run(env, line, cwd=work)
            self.assertEqual(r.returncode, 2, f"{line}: {r.stderr}")
        self.assertFalse(ran.exists(), "a variable the leaf set ran a command under the shim")
        self.assertFalse(self.ssh_mark.exists())
        # The driver's own value — the user's GIT_SSH_COMMAND, baked into the shim — passes.
        ssh = str(self.bin / "fake-ssh")
        own = guard.shim_env(self.cfg, {"GIT_SSH_COMMAND": ssh})
        ok = self._run(own, "git push -u origin fix/x", cwd=work)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(self._refs().split(), ["refs/heads/fix/x"])

    def test_git_shim_judges_a_config_file_push_redirect(self) -> None:
        # A global config file can redirect a bare `git push` to a protected branch. The
        # shim reads the file's keys (via the real git) and blocks it; /dev/null passes.
        work = self._repo()
        env = guard.shim_env(self.cfg, None)
        evil = self.tmp / "evil.cfg"
        evil.write_text('[remote "origin"]\n\tpush = HEAD:master\n', encoding="utf-8")
        r = self._run({**env, "GIT_CONFIG_GLOBAL": str(evil)}, "git push", cwd=work)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertEqual(self._refs(), "", "a config-file redirect reached the remote")
        self.assertFalse(self.ssh_mark.exists())
        # A harmless global config (the common /dev/null isolation idiom) still passes.
        ok = self._run({**env, "GIT_CONFIG_GLOBAL": os.devnull},
                       "git push -u origin fix/x", cwd=work)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(self._refs().split(), ["refs/heads/fix/x"])

    def test_git_shim_keeps_a_protected_list_a_leaf_cannot_shrink(self) -> None:
        # The driver bakes its list — including a non-built-in branch — into the shim; a
        # leaf that resets $PDCA_PROTECTED_BRANCHES in its own shell cannot shrink it.
        work = self._repo()
        env = guard.shim_env(self.cfg,
                             {"PDCA_PROTECTED_BRANCHES": "main,master,release/*,staging"})
        for dst in ("main", "staging"):
            r = self._run({**env, "PDCA_PROTECTED_BRANCHES": "throwaway"},
                          f"git push origin HEAD:{dst}", cwd=work)
            self.assertEqual(r.returncode, 2, f"{dst}: {r.stderr}")
        self.assertEqual(self._refs(), "", "a shrunk list let a protected push through")
        self.assertFalse(self.ssh_mark.exists())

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
            os.environ["PATH"] = f"{self.bin}{os.pathsep}{_unshimmed(self._old_path)}"
        shim_dir = Path(env["PATH"].split(os.pathsep)[0])
        self.assertTrue((shim_dir / "gh").is_file())
        self.assertFalse((shim_dir / "git").exists())


class RealGh(unittest.TestCase):
    """The shims around the REAL `gh` (the brief's external dependency), offline: a dummy
    token, an empty gh config, and every HTTP(S) request sent to a closed local port, so
    nothing reaches GitHub. What it shows: the real binary runs through the `gh` shim, and
    the git calls `gh` itself makes pass the `git` shim. An authenticated draft-PR round
    trip needs a real host and stays a manual check."""

    def setUp(self) -> None:
        real_gh = shutil.which("gh", path=_unshimmed(os.environ.get("PATH", "")))
        if not real_gh:
            self.skipTest("gh is not installed (the shim cells' external dependency)")
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        hooks = self.tmp / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy2(HOOK, hooks / "builder_guard.py")
        # "The real git" the shim execs on an allow logs each call it is handed.
        self.log = self.tmp / "git-calls.log"
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        real_git = shutil.which("git", path=_unshimmed(os.environ.get("PATH", "")))
        logger = self.bin / "git"
        logger.write_text(f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{self.log}"\n'
                          f'exec "{real_git}" "$@"\n', encoding="utf-8")
        logger.chmod(0o755)
        self._old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = (f"{self.bin}{os.pathsep}{os.path.dirname(real_gh)}{os.pathsep}"
                              f"{_unshimmed(self._old_path)}")
        self.addCleanup(os.environ.__setitem__, "PATH", self._old_path)
        home = self.tmp / "home"
        home.mkdir()
        self.env = {**_clean_env(), **guard.shim_env(_cfg(self.tmp), None),
                    "HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"),
                    "GH_CONFIG_DIR": str(home / "gh"), "GH_TOKEN": "pdca-test-dummy",
                    "HTTPS_PROXY": "http://127.0.0.1:9", "HTTP_PROXY": "http://127.0.0.1:9",
                    "NO_PROXY": "", "GH_PROMPT_DISABLED": "1", "GH_NO_UPDATE_NOTIFIER": "1",
                    "GIT_CONFIG_NOSYSTEM": "1"}
        for name in ("GITHUB_TOKEN", "GH_HOST", "GH_REPO", "GH_ENTERPRISE_TOKEN"):
            self.env.pop(name, None)

    def _gh(self, *args: str, cwd: Path | None = None) -> sp.CompletedProcess:
        return sp.run(["gh", *args], env=self.env, cwd=cwd, capture_output=True, text=True,
                      stdin=sp.DEVNULL, timeout=120)

    def test_the_real_gh_runs_through_the_shim(self) -> None:
        first = self.env["PATH"].split(os.pathsep)[0]
        self.assertEqual(shutil.which("gh", path=self.env["PATH"]), f"{first}/gh")
        version = self._gh("--version")
        self.assertEqual(version.returncode, 0, version.stderr)
        self.assertTrue(version.stdout.startswith("gh version"), version.stdout)
        help_ = self._gh("pr", "create", "--draft", "--help")
        self.assertEqual(help_.returncode, 0, help_.stderr)
        blocked = self._gh("pr", "ready", "5")
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("STOP discipline", blocked.stderr)

    def test_the_git_calls_gh_makes_pass_the_git_shim(self) -> None:
        work = self.tmp / "work"
        work.mkdir()
        for args in (("init", "-q", "-b", "fix/x"),
                     ("-c", "user.email=t@example.com", "-c", "user.name=T", "commit", "-q",
                      "--allow-empty", "-m", "x"),
                     ("remote", "add", "origin", "https://github.com/pdca-test/none.git")):
            sp.run(["git", *args], cwd=work, env=self.env, check=True, capture_output=True)
        self.log.unlink(missing_ok=True)
        # The network is refused, so gh stops at its first request — after the git calls
        # it makes to find the repository and the branch.
        for verb in (("pr", "status"), ("pr", "view"), ("pr", "checks"),
                     ("pr", "create", "--draft", "--title", "t", "--body", "b")):
            r = self._gh(*verb, cwd=work)
            self.assertNotIn("STOP discipline", r.stderr, verb)
            self.assertNotEqual(r.returncode, 2, f"{verb}: {r.stderr}")
        # gh's own git calls (`remote -v`, `config --get-regexp …` in gh 2.x) went through
        # the git shim and reached the real git.
        calls = self.log.read_text(encoding="utf-8").splitlines()
        self.assertTrue(any(c.split()[:1] in (["remote"], ["config"]) for c in calls), calls)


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
        os.environ["PATH"] = f"{self.bin}{os.pathsep}{_unshimmed(self._old_path)}"
        self.addCleanup(os.environ.__setitem__, "PATH", self._old_path)
        self._old_protected = os.environ.pop("PDCA_PROTECTED_BRANCHES", None)
        if self._old_protected is not None:
            self.addCleanup(os.environ.__setitem__, "PDCA_PROTECTED_BRANCHES",
                            self._old_protected)

    def _bundle(self, cfg: Config, target: str = "release/0.59") -> Path:
        d = cfg.bundle("GUARD")
        d.mkdir(parents=True)
        (d / "brief.md").write_text(
            f"- **Slug:** s\n- **Repo + branch target:** o/r @ {target}\n",
            encoding="utf-8")
        return d

    def _script(self, name: str, script: str) -> str:
        path = self.tmp / name
        path.write_text("#!/bin/sh\n" + script, encoding="utf-8")
        path.chmod(0o755)
        return str(path)

    def _build(self, family: str, script: str) -> str:
        cfg = _cfg(self.tmp)
        cfg.builder = LeafConfig(mode="command", family=family,
                                 argv=[self._script("builder.sh", script)])
        cfg.worktree = False  # no target checkout in this test; run in cfg.root
        from pdca_harness import leaves
        leaves.do_build(self._bundle(cfg), cfg)
        return (self.tmp / "guard-probe.txt").read_text(encoding="utf-8")

    def _publish(self, family: str, script: str) -> str:
        cfg = _cfg(self.tmp)
        cfg.publisher = LeafConfig(mode="command", family=family,
                                   argv=[self._script("publisher.sh", script)])
        from pdca_harness import leaves
        leaves.run_publish(self._bundle(cfg, target="staging"), cfg)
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

    # The publisher's spawn site (run_publish) composes the same env. Its brief targets
    # `staging` — on no built-in list — so only the driver's export protects it, and the
    # leaf's own override cannot unprotect it only if the export is baked into the shim.
    _PROBE = ("{ echo \"gh=$(command -v gh)\"; echo \"git=$(command -v git)\"\n"
              "  echo \"first=${PATH%%:*}\"; echo \"protected=$PDCA_PROTECTED_BRANCHES\"\n"
              "} > guard-probe.txt\n"
              "PDCA_PROTECTED_BRANCHES=throwaway git push origin HEAD:staging 2>/dev/null; "
              "echo \"push-rc=$?\" >> guard-probe.txt\n")

    def test_generic_publisher_gets_both_shims_and_the_protected_list(self) -> None:
        lines = dict(line.split("=", 1)
                     for line in self._publish("generic", self._PROBE).splitlines())
        first = lines["first"]
        self.assertIn("pdca-guard-", first)
        self.assertEqual(lines["gh"], f"{first}/gh")
        self.assertEqual(lines["git"], f"{first}/git")
        # cfg.root is no git repository: only the shim can answer 2 here.
        self.assertEqual(lines["push-rc"], "2")
        protected = lines["protected"].split(",")
        for name in ("main", "master", "release/*", "staging"):
            self.assertIn(name, protected)

    def test_claude_publisher_gets_the_protected_list_and_no_shim(self) -> None:
        lines = dict(line.split("=", 1)
                     for line in self._publish("claude", self._PROBE).splitlines())
        self.assertNotIn("pdca-guard-", lines["first"])
        self.assertNotIn("pdca-guard-", lines["git"])
        protected = lines["protected"].split(",")
        for name in ("main", "master", "release/*", "staging"):
            self.assertIn(name, protected)


if __name__ == "__main__":
    unittest.main()

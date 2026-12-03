"""The Do builder writes nowhere in the harness instance (#977, of #919).

After #976 the driver alone copies Do's outputs into the bundle, but the builder itself
could still write anywhere: the claude builder ran with cwd = the harness root,
`acceptEdits` and unrestricted Bash, so it could rewrite any bundle under `results/`. Now:

* a claude builder runs IN its output directory (`<instance>.pdca-do/<bundle>-XXXX`),
  seeded with its agents, its guard hook and a fail-closed sandbox policy that denies the
  bundle, the bundle root, the instance root and the other Dos' output directories and
  grants only the tree it edits and that tree's git metadata (minus what git runs: config,
  hooks, modules, the links between git dirs); with no worktree, the target checkout outside
  the instance is granted instead;
* its own argv (variants and escalation rungs too) is screened as a confined Check leaf's
  is (#936): an argv that could undo the seeded policy refuses Do before launch, and it
  spawns on the built-in claude profile;
* codex / gemini count as confined only when their own argv switches their sandbox on and
  grants it nothing over the instance; codex no longer gets the bundle as a writable root;
* whatever no sandbox bounds prints one "ran unconfined" line per Do;
* after the builder stops, the git files no deny covers for good — the lane worktree's own
  `.git` file among them, for every family — are checked without following a link, and a
  redirect refuses copy-in; one that cannot be put back holds the next Do before
  `worktree.ensure`; a lane whose git dirs cannot be read is refused before launch;
* the driver's own git in the lane (`worktree.py`) runs no hook and no fsmonitor command, so
  a relative `core.hooksPath` (husky) cannot run what a builder planted there;
* `doctor` and Do's pre-launch check catch a host whose sandbox cannot start.

Offline fixture as in `test_evidence_provenance.py`: a temp instance root beside a local
git target (Do runs in a real lane worktree), the builder process faked by monkeypatching
`leaves._invoke_leaf_resilient`. Only modules that exist on `main` are imported; every
symbol the change adds is reached through `getattr` (a missing one fails the cell on an
assertion), and the host probe is patched with `create=True`. `RealClaudeSandbox` is the
live cell: it runs a real `claude` under the seeded policy and is skipped only where the
sandbox cannot start (`doctor.sandbox_start_problem`) or no `claude` is installed.

Run from the template root:  PYTHONPATH=src python -m unittest tests.test_builder_sandbox
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import stat
import subprocess as sp
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import doctor, families, leaves, state
from pdca_harness.config import Config, LeafConfig

TEMPLATE = Path(__file__).resolve().parents[1]
HOOK = TEMPLATE / ".claude" / "hooks" / "builder_guard.py"
INSTANCE_SETTINGS = TEMPLATE / ".claude" / "settings.json"
OUT_ENV = "PDCA_DO_OUTPUT"
TEST_FILE = "tests/test_x.py"
REFUSED = getattr(leaves, "DoRefused", None) or type("DoRefusedMissing", (Exception,), {})
UNCONFINED = "ran unconfined"
SEED_COMMAND = 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py"'
#: The builder agent as the template renders it with the merge guard on
#: (`.claude/agents/builder.md.jinja`): the same tools and the same hook registration.
AGENT = """---
name: builder
description: The Do beat (test fixture).
tools: Read, Edit, Write, Bash, Grep, Glob
model: inherit
hooks:
  PreToolUse:
    - matcher: Bash
      hooks:
        - type: command
          command: python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py"
---

Follow the instructions you are given exactly.
"""
#: A Bash result as Claude Code reports a call that died in its sandbox's own startup (#526).
DEAD = "Exit code 1\napply-seccomp: unshare(CLONE_NEWUSER): requires CAP_SYS_ADMIN\n"
NO_USERNS = "bwrap: nested sandbox: unshare(CLONE_NEWUSER): Operation not permitted"


def _new(name: str):
    """A symbol the change adds to ``leaves``; its absence fails the cell, not the import."""
    found = getattr(leaves, name, None)
    if found is None:
        raise AssertionError(f"leaves.{name} does not exist")
    return found


def _cfg(root: Path, builder: LeafConfig) -> Config:
    return Config(
        root=root,
        bundle_root=root / "results",
        process_dir=root / "process",
        templates_dir=root / "templates",
        default_branch="main",
        tracker_system="github",
        tracker_url="",
        issue_id_example="1",
        builder=builder,
        reviewer=LeafConfig(mode="stub", family="codex"),
        base_remote="origin",
    )


def _spellings(p: Path) -> set[str]:
    return {str(Path(p).absolute()), str(Path(p).resolve())}


def _dir_rules(p: Path) -> set[str]:
    return {f"Edit(/{s}/**)" for s in _spellings(p)}


def _has_seq(argv: list[str], seq: list[str]) -> bool:
    n = len(seq)
    return any(argv[i:i + n] == seq for i in range(len(argv) - n + 1))


def _granted(argv: list[str], flag: str) -> list[Path]:
    return [Path(argv[i + 1]).resolve() for i, a in enumerate(argv[:-1]) if a == flag]


def _inside(p: Path, parent: Path) -> bool:
    p, parent = Path(p).resolve(), Path(parent).resolve()
    return p == parent or p.is_relative_to(parent)


def _git_dirs(tree: Path) -> tuple[Path, Path]:
    out = sp.run(["git", "-C", str(tree), "rev-parse", "--git-dir", "--git-common-dir"],
                 capture_output=True, text=True, check=True).stdout.split()
    git_dir, common = ((p if p.is_absolute() else tree / p).resolve() for p in map(Path, out))
    return git_dir, common


def _fs(case: unittest.TestCase, rec: dict, key: str) -> set[Path]:
    """``sandbox.filesystem.<key>`` of the policy seeded at launch, resolved; a policy with
    no such block fails the cell on an assertion."""
    box = (rec.get("settings") or {}).get("sandbox")
    fs = box.get("filesystem") if isinstance(box, dict) else None
    case.assertIsInstance(fs, dict, "the seeded policy has no sandbox.filesystem block")
    return {Path(p).resolve() for p in fs.get(key, [])}


def _stage(dest: Path) -> None:
    (dest / "patch.diff").write_text("--- a/f\n+++ b/f\n@@ staged @@\n", encoding="utf-8")
    (dest / "build-notes.md").write_text("# notes\n", encoding="utf-8")
    (dest / TEST_FILE).parent.mkdir(parents=True, exist_ok=True)
    (dest / TEST_FILE).write_text("def test_x():\n    assert True\n", encoding="utf-8")


class _Fake:
    """`leaves._invoke_leaf_resilient`, faked: one builder run. Records what it was launched
    with — the seeded settings read AT LAUNCH — then runs ``act(record)``, feeds ``events``
    to the run's ``on_event`` hook, stages the outputs and returns ``result``."""

    def __init__(self, *, act=None, events=(), stage: bool = True, result=None) -> None:
        self.act, self.events, self.stage, self.result = act, list(events), stage, result
        self.calls: list[dict] = []

    def __call__(self, leaf, workdir, prompt, **kw):
        workdir = Path(workdir)
        env = dict(kw.get("env") or {})
        out = env.get(OUT_ENV)
        settings = workdir / ".claude" / "settings.json"
        claude = workdir / ".claude"
        rec = {"leaf": leaf, "workdir": workdir, "extra": list(kw.get("extra_argv") or []),
               "env": env, "kw": kw, "out": Path(out) if out else None,
               "settings": (json.loads(settings.read_text(encoding="utf-8"))
                            if settings.is_file() else None),
               "seeded": (sorted(p.relative_to(workdir).as_posix() for p in claude.rglob("*")
                                 if p.is_file()) if claude.is_dir() else []),
               "prompt": prompt(1) if callable(prompt) else prompt}
        self.calls.append(rec)
        if self.act is not None:
            self.act(rec)
        hook = kw.get("on_event")
        for ev in self.events:
            if hook is not None:
                hook(ev)
        if self.stage and out:
            _stage(Path(out))
        return self.result


class _Lane(unittest.TestCase):
    """A temp instance root beside a local git target; one PLANNED bundle per case."""

    family = "claude"
    argv: tuple[str, ...] = ("claude", "-p")
    fake_host_probe = True

    def setUp(self) -> None:
        if self.fake_host_probe:
            # The builder is faked, so no sandbox starts here; the host's own answer must not
            # decide these cells. A cell sets `return_value` to play a host that cannot.
            patcher = mock.patch.object(doctor, "sandbox_start_problem", return_value="",
                                        create=True)
            self.host_probe = patcher.start()
            self.addCleanup(patcher.stop)
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.root = self.tmp / "instance"
        claude = self.root / ".claude"
        (claude / "agents").mkdir(parents=True)
        (claude / "hooks").mkdir()
        (claude / "agents" / "builder.md").write_text(AGENT, encoding="utf-8")
        shutil.copy2(HOOK, claude / "hooks" / "builder_guard.py")
        shutil.copy2(INSTANCE_SETTINGS, claude / "settings.json")
        self.primary = self.tmp / "checkout"
        origin = self.tmp / "origin.git"
        sp.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        sp.run(["git", "clone", "-q", str(origin), str(self.primary)], check=True,
               capture_output=True)
        for args in (("config", "user.email", "t@example.com"), ("config", "user.name", "T")):
            self._git(*args)
        (self.primary / "f").write_text("base\n", encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        self._git("branch", "-M", "main")
        self._git("push", "-q", "-u", "origin", "main")
        self.common = (self.primary / ".git").resolve()
        self.cfg = _cfg(self.root, LeafConfig(mode="command", family=self.family,
                                              argv=list(self.argv)))
        self.cfg.repo_checkouts = {"org/repo": str(self.primary)}
        self.wt = self.tmp / "checkout.pdca-wt"
        self.n = 0
        self.d = self._bundle()

    def _git(self, *a: str) -> str:
        return sp.run(["git", "-C", str(self.primary), *a], check=True, capture_output=True,
                      text=True).stdout

    def _bundle(self, target: bool = True) -> Path:
        self.n += 1
        d = self.cfg.bundle(f"SB{self.n}")
        d.mkdir(parents=True)
        (d / "brief.md").write_text(
            "- **Slug:** sandbox\n"
            + ("- **Repo + branch target:** org/repo @ main\n" if target else "")
            + f"- **Test file:** {TEST_FILE}\n", encoding="utf-8")
        return d

    def _do(self, fake, d: Path | None = None) -> tuple[str, BaseException | None]:
        """One Do with ``fake`` as the builder: (what it printed to stderr, what it raised)."""
        err, raised = io.StringIO(), None
        with mock.patch.object(leaves, "_invoke_leaf_resilient", fake), \
                mock.patch.object(leaves.time, "sleep"), \
                redirect_stderr(err), redirect_stdout(io.StringIO()):
            try:
                leaves.do_build(self.d if d is None else d, self.cfg)
            except Exception as exc:  # noqa: BLE001 — each cell says which it expects
                raised = exc
        return err.getvalue(), raised

    def _launched(self, fake: _Fake | None = None) -> tuple[dict, str]:
        """A clean Do; the launch record and stderr. Fails the cell if Do did not launch."""
        fake = fake or _Fake()
        err, raised = self._do(fake)
        self.assertTrue(fake.calls, f"the builder was never launched: {raised!r}\n{err}")
        return fake.calls[0], err

    def _assert_refused_before_launch(self, fake: _Fake, err: str, raised, *words: str):
        self.assertEqual(fake.calls, [], "the builder was launched")
        self.assertIsInstance(raised, REFUSED, f"{raised!r}\n{err}")
        self.assertEqual(state.state(self.d), state.PLANNED)
        for word in words:
            self.assertIn(word, err)


# --------------------------------------------------------------------------------------
# (a) The claude builder runs in its output directory under a seeded fail-closed policy.
# --------------------------------------------------------------------------------------
class TheClaudeBuilderIsConfined(_Lane):

    def test_it_runs_in_its_output_directory_seeded_with_agents_hook_and_policy(self) -> None:
        rec, err = self._launched()
        work = rec["workdir"]
        self.assertIsNotNone(rec["out"])
        self.assertEqual(work.resolve(), rec["out"].resolve(), "cwd is not its output dir")
        for parent in (self.root, self.d):
            self.assertFalse(_inside(work, parent), f"its cwd lies inside {parent}")
        self.assertEqual(work.resolve().parent.name, f"{self.root.name}.pdca-do")
        for seeded in (".claude/agents/builder.md", ".claude/hooks/builder_guard.py",
                       ".claude/settings.json"):
            self.assertIn(seeded, rec["seeded"])
        self.assertEqual(state.state(self.d), state.BUILT, err)  # #976 copy-in, unchanged
        self.assertNotIn(UNCONFINED, err)

    def test_the_policy_is_fail_closed_and_denies_the_bundle_and_the_instance(self) -> None:
        rec, _err = self._launched()
        policy = rec["settings"]
        self.assertIsNotNone(policy, "no .claude/settings.json was seeded in its cwd")
        box = policy.get("sandbox") or {}
        self.assertIs(box.get("enabled"), True)
        self.assertIs(box.get("allowUnsandboxedCommands"), False)
        self.assertIs(box.get("failIfUnavailable"), True)
        deny = set(policy["permissions"]["deny"])
        deny_write = {str(p) for p in _fs(self, rec, "denyWrite")}
        for p in (self.d, self.root):
            self.assertLessEqual(_dir_rules(p), deny, f"no Edit deny on {p}")
            self.assertIn(str(p.resolve()), deny_write, f"no Bash write deny on {p}")
        self.assertLessEqual(_dir_rules(rec["workdir"] / ".claude"), deny)  # its own seed

    def test_the_launch_grants_the_worktree_and_scopes_settings_to_the_seed(self) -> None:
        rec, _err = self._launched()
        extra = rec["extra"]
        self.assertTrue(_has_seq(extra, ["--setting-sources", "project"]), extra)
        self.assertIn(self.wt.resolve(), _granted(extra, "--add-dir"))
        for word in extra:
            if word.startswith("/"):
                for parent in (self.d, self.root):
                    self.assertFalse(_inside(Path(word), parent), f"{word} is granted")
        allow = _fs(self, rec, "allowWrite")
        git_dir, common = _git_dirs(self.wt)
        for p in (self.wt.resolve(), git_dir, common):
            self.assertIn(p, allow)
        for p in allow:
            for parent in (self.d, self.root):
                self.assertFalse(_inside(p, parent), f"{p} is writable")
        self.assertEqual(rec["env"].get("PDCA_WORKTREE"), str(self.wt))

    def test_the_instance_rules_are_carried_and_made_absolute(self) -> None:
        (self.root / ".claude" / "settings.json").write_text(json.dumps({"permissions": {
            "deny": ["Bash(sudo:*)", "Read(.env)", "Read(/secrets/**)", "Read(**/.ssh/**)"],
            "ask": ["Bash(gh pr ready:*)", "Bash(gh pr merge:*)", "Bash(gh release:*)"]}}),
            encoding="utf-8")
        (self.root / ".claude" / "settings.local.json").write_text(
            json.dumps({"permissions": {"deny": ["Bash(curl:*)"]}}), encoding="utf-8")
        rec, _err = self._launched()
        perms = rec["settings"]["permissions"]
        deny, ask = set(perms["deny"]), set(perms.get("ask", []))
        root = self.root.resolve()
        for rule in ("Bash(sudo:*)", "Bash(curl:*)", f"Read(/{root}/**/.env)",
                     f"Read(/{root}/secrets/**)", f"Read(/{root}/**/.ssh/**)"):
            self.assertIn(rule, deny)
        self.assertNotIn("Read(.env)", deny)  # relative to the new cwd it would aim elsewhere
        for rule in ("Bash(gh pr ready:*)", "Bash(gh pr merge:*)", "Bash(gh release:*)"):
            self.assertIn(rule, ask)
        self.assertFalse([r for r in perms.get("allow", []) if not r.startswith("Read(")],
                         "the instance's allow rules (Edit, Write, Bash…) were carried")

    def test_the_guard_hook_is_registered_from_the_seed_and_blocks_from_there(self) -> None:
        verdicts: dict = {}

        def run_hook(rec: dict) -> None:
            # As Claude Code runs a project hook: `$CLAUDE_PROJECT_DIR` = the builder's cwd.
            env = {**os.environ, "CLAUDE_PROJECT_DIR": str(rec["workdir"])}
            for cmd in ("gh pr ready 1", "ls"):
                verdicts[cmd] = sp.run(
                    ["sh", "-c", SEED_COMMAND], cwd=rec["workdir"], env=env, text=True,
                    capture_output=True,
                    input=json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}))

        rec, _err = self._launched(_Fake(act=run_hook))
        hooks = (rec["settings"] or {}).get("hooks", {}).get("PreToolUse", [])
        commands = [h.get("command") for entry in hooks for h in entry.get("hooks", [])]
        self.assertIn(SEED_COMMAND, commands)
        self.assertEqual(verdicts["gh pr ready 1"].returncode, 2,
                         verdicts["gh pr ready 1"].stderr)
        self.assertIn("STOP discipline", verdicts["gh pr ready 1"].stderr)
        self.assertEqual(verdicts["ls"].returncode, 0, verdicts["ls"].stderr)

    def test_a_worktree_settings_file_does_not_change_the_seeded_launch(self) -> None:
        loose = {"permissions": {"allow": [f"Edit(/{self.d.resolve()}/**)", "Edit", "Write"]},
                 "sandbox": {"enabled": False}}
        (self.primary / ".claude").mkdir()
        (self.primary / ".claude" / "settings.json").write_text(json.dumps(loose),
                                                                encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "loosen")
        self._git("push", "-q", "origin", "main")
        seen = {}
        rec, _err = self._launched(_Fake(act=lambda r: seen.update(
            there=(self.wt / ".claude" / "settings.json").is_file())))
        self.assertTrue(seen["there"], "the fixture's worktree settings file was not there")
        self.assertNotEqual(rec["workdir"].resolve(), self.wt.resolve())
        self.assertTrue(_has_seq(rec["extra"], ["--setting-sources", "project"]))
        policy = rec["settings"]
        self.assertIs((policy.get("sandbox") or {}).get("enabled"), True)
        self.assertFalse([r for r in policy["permissions"].get("allow", [])
                          if r.startswith("Edit") or r == "Write"])
        self.assertLessEqual(_dir_rules(self.d), set(policy["permissions"]["deny"]))

    def test_the_worktree_git_dirs_are_writable_and_what_git_runs_is_not(self) -> None:
        rec, _err = self._launched()
        policy = rec["settings"]
        git_dir, common = _git_dirs(self.wt)
        deny_write = {str(p) for p in _fs(self, rec, "denyWrite")}
        deny = set(policy["permissions"]["deny"])
        for p in (common / "config", common / "hooks", common / "modules",
                  common / "config.worktree", git_dir / "commondir", git_dir / "gitdir",
                  common / "HEAD", common / "index", self.wt / ".git"):
            self.assertIn(str(p.resolve()), deny_write, f"{p} is writable")
            self.assertTrue(any(r.startswith(f"Edit(/{p.resolve()}") for r in deny),
                            f"no Edit deny on {p}")
        self.assertIn(f"Edit(/{common}/worktrees/*/commondir)", deny)
        self.assertIn(f"Edit(/{common}/worktrees/*/gitdir)", deny)

    def test_what_git_runs_is_denied_even_when_absent_at_launch(self) -> None:
        shutil.rmtree(self.common / "hooks", ignore_errors=True)
        for name in ("modules", "config.worktree"):
            self.assertFalse((self.common / name).exists())
        there: dict = {}

        def look(rec: dict) -> None:
            there.update({name: (self.common / name).exists()
                          for name in ("hooks", "modules", "config.worktree")})

        rec, _err = self._launched(_Fake(act=look))
        self.assertEqual(there, {"hooks": True, "modules": True, "config.worktree": True},
                         "a denied path did not exist at launch, so the sandbox had none")
        self.assertTrue((self.common / "hooks").is_dir())
        self.assertTrue((self.common / "config.worktree").is_file())
        deny_write = {str(p) for p in _fs(self, rec, "denyWrite")}
        for name in ("hooks", "modules", "config.worktree"):
            self.assertIn(str((self.common / name).resolve()), deny_write)

    def test_tool_caches_point_at_a_per_lane_cache(self) -> None:
        rec, _err = self._launched()
        env = rec["env"]
        self.assertIn("XDG_CACHE_HOME", env)
        cache = Path(env["XDG_CACHE_HOME"])
        self.assertEqual(Path(env.get("PRE_COMMIT_HOME", "")).parent, cache)
        self.assertEqual(cache.parent.resolve(), (self.tmp / "instance.pdca-do").resolve())
        for parent in (self.root, self.d, self.wt):
            self.assertFalse(_inside(cache, parent))
        allow = _fs(self, rec, "allowWrite")
        self.assertIn(cache.resolve(), allow)
        self.assertTrue(cache.is_dir(), "the cache does not outlive the Do")
        again = _Fake()
        self.d = self._bundle()
        self._launched(again)
        self.assertEqual(again.calls[0]["env"].get("XDG_CACHE_HOME"), str(cache),
                         "the next Do on the same lane got another cache")

    def test_a_relocated_bundle_root_is_denied_whole(self) -> None:
        self.cfg.bundle_root = self.tmp / "bundles"
        self.d = self._bundle()
        rec, _err = self._launched()
        deny = set(rec["settings"]["permissions"]["deny"])
        self.assertLessEqual(_dir_rules(self.tmp / "bundles"), deny)
        self.assertLessEqual(_dir_rules(self.root), deny)
        deny_write = {str(p) for p in _fs(self, rec, "denyWrite")}
        self.assertIn(str((self.tmp / "bundles").resolve()), deny_write)

    def test_it_may_still_read_the_brief_and_the_instance(self) -> None:
        rec, _err = self._launched()
        allow = set(rec["settings"]["permissions"].get("allow", []))
        for p in (self.root, self.d):
            self.assertIn(f"Read(/{p.resolve()}/**)", allow)


class ASeedThatCannotLandStopsDo(_Lane):

    def test_unreadable_instance_settings_stop_do_before_launch(self) -> None:
        (self.root / ".claude" / "settings.json").write_text("{not json", encoding="utf-8")
        fake = _Fake()
        err, raised = self._do(fake)
        self._assert_refused_before_launch(fake, err, raised, "never run without")

    def test_a_seed_that_cannot_be_written_stops_do_before_launch(self) -> None:
        real = Path.write_text
        base = f"{self.root.name}.pdca-do"

        def failing(path, *a, **kw):
            if path.name == "settings.json" and base in path.parts:
                raise OSError("disk full")
            return real(path, *a, **kw)

        fake = _Fake()
        with mock.patch.object(Path, "write_text", autospec=True, side_effect=failing):
            err, raised = self._do(fake)
        self._assert_refused_before_launch(fake, err, raised, "never run without")


#: The template's own claude builder argv (`pdca.toml.jinja`, [leaves.builder]).
TEMPLATE_ARGV = ["claude", "-p", "--agent", "builder", "--permission-mode", "acceptEdits",
                 "--allowedTools", "Read,Edit,Write,Bash,Grep,Glob"]
ARGV_REFUSED = "could undo the sandbox policy"


class TheClaudeBuildersOwnArgv(_Lane):
    """The sandboxed claude builder's own argv — the one each Do runs, a routed variant's or
    an escalation rung's — is read word by word as a confined Check leaf's is (#936): an argv
    that could undo the seeded policy, or that is no Claude Code at all, refuses Do before
    launch."""

    def _refused(self) -> str:
        fake = _Fake()
        err, raised = self._do(fake)
        self._assert_refused_before_launch(fake, err, raised, ARGV_REFUSED)
        return err

    def test_an_argv_that_could_undo_the_policy_is_refused_before_launch(self) -> None:
        base = self.tmp / f"{self.root.name}.pdca-do"
        outside = self.tmp / "outside"
        bundle = self.d
        for argv in (
                ["claude", "-p", "--settings", str(self.tmp / "loose.json")],
                ["claude", "-p", "--setting-sources", "user,project"],
                ["claude", "-p", "--dangerously-skip-permissions"],
                ["claude", "-p", "--permission-mode", "bypassPermissions"],
                ["claude", "-p", "--permission-mode=bypassPermissions"],
                ["claude", "-p", "--mcp-config", str(self.tmp / "mcp.json")],
                ["claude", "-p", "--add-dir", "/"],
                ["claude", "-p", "--add-dir", str(self.root)],
                ["claude", "-p", "--add-dir", str(outside), str(bundle)],   # a second value
                ["claude", "-p", f"--add-dir={self.root / 'results'}"],
                ["claude", "-p", "--add-dir", str(base)],                   # every Do's output
                ["claude", "-p", "--add-dir", "../.."],                     # from its cwd
                ["sh", "-c", "claude -p"],                                  # a wrapper
                [sys.executable, "builder.py"],          # another command labeled `claude`
                ["npx", "@anthropic-ai/claude-code", "-p"]):
            with self.subTest(argv=argv):
                self.d = self._bundle()
                self.cfg.builder = LeafConfig(mode="command", family="claude", argv=argv)
                self._refused()

    def test_it_is_refused_before_do_writes_anything(self) -> None:
        self.cfg.builder = LeafConfig(mode="command", family="claude",
                                      argv=["claude", "-p", "--dangerously-skip-permissions"])
        listing = sorted(p.name for p in self.d.iterdir())
        with mock.patch.object(leaves.worktree, "ensure",
                               wraps=leaves.worktree.ensure) as ensure:
            self._refused()
        ensure.assert_not_called()  # the lane was not reset
        self.assertEqual(sorted(p.name for p in self.d.iterdir()), listing,
                         "the refused Do counted an attempt or wrote a log in the bundle")
        base = self.tmp / f"{self.root.name}.pdca-do"
        self.assertFalse(base.is_dir() and any(base.iterdir()), "an output directory was made")

    def test_a_leaf_key_that_would_be_passed_as_an_option_is_refused(self) -> None:
        self.cfg.builder = LeafConfig(mode="command", family="claude", argv=["claude", "-p"],
                                      model="--dangerously-skip-permissions")
        self.assertIn("`model`", self._refused())

    def test_the_template_argv_and_an_outside_dir_launch_on_the_built_in_profile(self) -> None:
        outside = self.tmp / "outside"
        outside.mkdir()
        self.cfg.builder = LeafConfig(mode="command", family="claude",
                                      argv=[*TEMPLATE_ARGV, "--add-dir", str(outside)])
        self.cfg.families = {"claude": {"stream_argv": ["--debug"]}}
        rec, err = self._launched()
        self.assertIs(rec["kw"].get("profile"), families.BUILTIN["claude"],
                      "a [families.claude] override reached the sandboxed spawn")
        self.assertIn("stream_argv ignored for the Do builder", err)
        self.assertNotIn(UNCONFINED, err)
        self.assertEqual(state.state(self.d), state.BUILT, err)

    def test_a_routed_variant_and_an_escalation_rung_are_screened_too(self) -> None:
        good, bad = [*TEMPLATE_ARGV, "--model", "opus"], ["claude", "-p", "--settings", "/x"]

        def difficult(d: Path) -> Path:
            brief = d / "brief.md"
            brief.write_text(brief.read_text(encoding="utf-8") + "- **Difficulty:** high\n",
                             encoding="utf-8")
            return d

        def variant(argv: list[str]) -> list[dict]:
            return [{"mode": "command", "family": "claude", "argv": argv,
                     "when": {"field": "difficulty", "substring": "high"}}]

        def rung(argv: list[str]) -> list[dict]:
            return [{"min_iteration": 2, "mode": "command", "family": "claude", "argv": argv}]

        def second_attempt(d: Path) -> Path:
            (d / "iteration-v1").mkdir()
            return d

        for name, field, prepare in (("variant", "builder_variants", difficult),
                                     ("escalation", "builder_escalation", second_attempt)):
            with self.subTest(name):
                make = variant if name == "variant" else rung
                setattr(self.cfg, field, make(good))
                self.d = prepare(self._bundle())
                rec, err = self._launched()
                self.assertEqual(list(rec["leaf"].argv), good, err)  # it was that backend
                setattr(self.cfg, field, make(bad))
                self.d = prepare(self._bundle())
                self._refused()
                setattr(self.cfg, field, [])

    def test_with_the_opt_out_such_an_argv_runs_and_every_do_says_why(self) -> None:
        self.cfg.builder_sandbox = False
        self.cfg.builder = LeafConfig(mode="command", family="claude",
                                      argv=[sys.executable, "builder.py"])
        rec, err = self._launched()
        self.assertEqual(rec["workdir"].resolve(), rec["out"].resolve())
        lines = [ln for ln in err.splitlines() if UNCONFINED in ln]
        self.assertEqual(len(lines), 1, err)
        self.assertIn("sandbox = false", lines[0])
        self.assertIn(json.dumps(sys.executable), lines[0])

    def test_other_dos_output_directories_are_denied_and_its_own_are_not(self) -> None:
        base = self.tmp / f"{self.root.name}.pdca-do"
        others = [base / "SB99-abcd1234", base / ".cache-other-lane-0123456789ab"]
        for p in others:
            p.mkdir(parents=True)
        rec, _err = self._launched()
        deny_write = _fs(self, rec, "denyWrite")
        deny = set(rec["settings"]["permissions"]["deny"])
        for p in others:
            self.assertIn(p.resolve(), deny_write, f"{p} is writable to Bash")
            self.assertLessEqual(_dir_rules(p), deny, f"no Edit deny on {p}")
        cache = Path(rec["env"]["XDG_CACHE_HOME"])
        for own in (rec["out"], cache):
            self.assertNotIn(own.resolve(), deny_write, f"its own {own} is denied")
            self.assertFalse(_dir_rules(own) & deny, f"its own {own} is denied")
        self.assertIn(cache.resolve(), _fs(self, rec, "allowWrite"))

    def test_a_generic_builder_whose_argv_names_claude_code_is_told_its_family(self) -> None:
        self.cfg.builder = LeafConfig(mode="command", family="generic", argv=["claude", "-p"])
        _rec, err = self._launched()
        lines = [ln for ln in err.splitlines() if UNCONFINED in ln]
        self.assertEqual(len(lines), 1, err)
        self.assertIn('family = "claude"', lines[0])


# --------------------------------------------------------------------------------------
# (b) No worktree: the target checkout outside the instance, or no launch at all.
# --------------------------------------------------------------------------------------
class WithNoWorktree(_Lane):

    def setUp(self) -> None:
        super().setUp()
        self.cfg.worktree = False

    def test_a_target_outside_the_instance_is_granted_in_its_place(self) -> None:
        rec, _err = self._launched()
        self.assertEqual(rec["workdir"].resolve(), rec["out"].resolve())
        self.assertNotIn("PDCA_WORKTREE", rec["env"])
        self.assertIn(self.primary.resolve(), _granted(rec["extra"], "--add-dir"))
        allow = _fs(self, rec, "allowWrite")
        self.assertIn(self.primary.resolve(), allow)
        self.assertIn(self.common, allow)
        self.assertIn(str(self.primary.resolve()), rec["prompt"])

    def test_a_target_under_the_instance_root_is_refused_before_launch(self) -> None:
        inside = self.root / "vendored"
        inside.mkdir()
        self.cfg.repo_checkouts = {"org/repo": str(inside)}
        fake = _Fake()
        err, raised = self._do(fake)
        self._assert_refused_before_launch(fake, err, raised, "instance root")

    def test_an_unresolved_target_is_refused_before_launch(self) -> None:
        self.d = self._bundle(target=False)
        fake = _Fake()
        err, raised = self._do(fake)
        self._assert_refused_before_launch(fake, err, raised, "no worktree")


# --------------------------------------------------------------------------------------
# (c) Other families: confined only when their own argv says so; never granted the bundle.
# --------------------------------------------------------------------------------------
class OtherFamilies(_Lane):

    def _with(self, family: str, *argv: str) -> tuple[dict, str]:
        self.cfg.builder = LeafConfig(mode="command", family=family, argv=list(argv))
        return self._launched()

    def test_codex_with_its_sandbox_on_is_confined_and_not_granted_the_bundle(self) -> None:
        rec, err = self._with("codex", "codex", "exec", "--sandbox", "workspace-write")
        self.assertEqual(rec["workdir"].resolve(), self.wt.resolve())
        extra = rec["extra"]
        self.assertEqual(extra[:2], ["--add-dir", str(rec["out"])])
        self.assertNotIn(self.d.resolve(), _granted(extra, "--add-dir"))
        self.assertNotIn(str(self.d), extra)
        self.assertTrue(_has_seq(extra, ["-c", "sandbox_workspace_write.exclude_slash_tmp=true"]))
        self.assertTrue(_has_seq(extra,
                                 ["-c", "sandbox_workspace_write.exclude_tmpdir_env_var=true"]))
        self.assertEqual(Path(rec["env"].get("TMPDIR", "")).resolve(),
                         (rec["out"] / ".tmp").resolve())
        self.assertNotIn(UNCONFINED, err)

    def test_codex_with_its_sandbox_off_ran_unconfined(self) -> None:
        _rec, err = self._with("codex", "codex", "exec", "--full-auto",
                               "-c", "sandbox_mode=danger-full-access")
        self.assertEqual(err.count(UNCONFINED), 1, err)

    def test_codex_granted_the_bundle_ran_unconfined(self) -> None:
        _rec, err = self._with("codex", "codex", "exec", "--sandbox", "workspace-write",
                               "--add-dir", str(self.d))
        self.assertEqual(err.count(UNCONFINED), 1, err)

    def test_codex_pointed_into_the_instance_ran_unconfined(self) -> None:
        for widen in (["-C", str(self.root)], ["--add-dir", "../instance"]):
            with self.subTest(widen=widen):
                self.d = self._bundle()
                _rec, err = self._with("codex", "codex", "exec", "--sandbox",
                                       "workspace-write", *widen)
                self.assertEqual(err.count(UNCONFINED), 1, err)

    def test_gemini_is_confined_only_with_its_sandbox_flag(self) -> None:
        _rec, err = self._with("gemini", "gemini", "-s")
        self.assertNotIn(UNCONFINED, err)
        self.d = self._bundle()
        _rec, err = self._with("gemini", "gemini")
        self.assertEqual(err.count(UNCONFINED), 1, err)

    def test_a_builder_with_no_sandbox_says_so_once_per_do_across_retries(self) -> None:
        self.cfg.builder = LeafConfig(mode="command", family="", argv=["local-build"])
        spawn = mock.Mock(side_effect=[leaves.LeafError(1, ["local-build"]), None])
        err = io.StringIO()
        with mock.patch.object(leaves, "_invoke", spawn), \
                mock.patch.object(leaves.time, "sleep"), redirect_stderr(err):
            leaves.do_build(self.d, self.cfg)
        self.assertEqual(spawn.call_count, 2, "the transient death was not retried")
        self.assertEqual(err.getvalue().count(UNCONFINED), 1, err.getvalue())

    def test_new_profile_fields_are_validated(self) -> None:
        err = io.StringIO()
        with mock.patch.object(families, "_warned", set()), redirect_stderr(err):
            bad = families.resolve("codex", {"codex": {"sandbox_on_argv": 5,
                                                       "temp_roots_off_argv": ["", "x"]}})
            one = families.resolve("codex", {"codex": {"sandbox_widen_flags": "--add-dir"}})
        builtin = families.resolve("codex")
        self.assertTrue(getattr(builtin, "sandbox_on_argv", ()), "no sandbox_on_argv field")
        self.assertEqual(getattr(bad, "sandbox_on_argv", None), builtin.sandbox_on_argv)
        self.assertEqual(getattr(bad, "temp_roots_off_argv", None),
                         getattr(builtin, "temp_roots_off_argv", ()))
        self.assertEqual(getattr(one, "sandbox_widen_flags", None), ("--add-dir",))
        self.assertIn("sandbox_on_argv must be a list of non-empty strings", err.getvalue())
        self.assertIn("temp_roots_off_argv must be a list of non-empty strings", err.getvalue())


# --------------------------------------------------------------------------------------
# (d) The opt-out.
# --------------------------------------------------------------------------------------
class TheOptOut(_Lane):

    def test_it_drops_the_sandbox_and_keeps_the_cwd_the_denies_and_the_rules(self) -> None:
        self.cfg.builder_sandbox = False
        self.host_probe.return_value = NO_USERNS  # a host that could not start one
        rec, err = self._launched()
        policy = rec["settings"]
        self.assertIsNotNone(policy, "no settings were seeded")
        self.assertNotIn("sandbox", policy)
        self.assertEqual(rec["workdir"].resolve(), rec["out"].resolve())
        deny = set(policy["permissions"]["deny"])
        self.assertLessEqual(_dir_rules(self.d), deny)
        self.assertLessEqual(_dir_rules(self.root), deny)
        self.assertIn("Bash(sudo:*)", deny)
        self.assertIn("Bash(gh pr ready:*)", policy["permissions"].get("ask", []))
        self.assertTrue(_has_seq(rec["extra"], ["--setting-sources", "project"]))
        self.assertNotIn("XDG_CACHE_HOME", rec["env"])
        self.assertNotIn("PRE_COMMIT_HOME", rec["env"])
        lines = [ln for ln in err.splitlines() if UNCONFINED in ln]
        self.assertEqual(len(lines), 1, err)
        self.assertIn("sandbox = false", lines[0])

    def test_it_is_read_from_pdca_toml(self) -> None:
        def load(extra: str) -> tuple[Config, str]:
            (self.tmp / "pdca.toml").write_text(
                '[project]\ndefault_branch = "main"\n[leaves.builder]\nmode = "stub"\n'
                + extra + '[leaves.reviewer]\nmode = "stub"\n', encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err):
                return Config.load(self.tmp), err.getvalue()

        self.assertIs(getattr(load("sandbox = false\n")[0], "builder_sandbox", None), False)
        self.assertIs(getattr(load("")[0], "builder_sandbox", None), True)
        cfg, err = load('sandbox = "off"\n')
        self.assertIs(getattr(cfg, "builder_sandbox", None), True)  # fails closed: on
        self.assertIn("[leaves.builder] sandbox", err)


# --------------------------------------------------------------------------------------
# (e) Doctor and the pre-launch check.
# --------------------------------------------------------------------------------------
class APreLaunchHostCheck(_Lane):

    def test_a_host_that_cannot_start_the_sandbox_stops_do_with_the_remedy(self) -> None:
        self.host_probe.return_value = NO_USERNS
        fake = _Fake()
        err, raised = self._do(fake)
        self._assert_refused_before_launch(fake, err, raised, NO_USERNS[:20],
                                           "install-leaf-sandbox.sh", "sandbox = false")

    def test_a_sandbox_that_died_at_runtime_refuses_copy_in_with_the_remedy(self) -> None:
        events = [{"type": "assistant", "message": {"content": [
                      {"type": "tool_use", "name": "Bash", "id": "b1",
                       "input": {"command": "python3 -m unittest"}}]}},
                  {"type": "user", "message": {"content": [
                      {"type": "tool_result", "tool_use_id": "b1", "is_error": True,
                       "content": DEAD}]}}]
        fake = _Fake(events=events)
        err, raised = self._do(fake)
        self.assertEqual(len(fake.calls), 1)
        self.assertIsInstance(raised, REFUSED, f"{raised!r}\n{err}")
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertFalse((self.d / "patch.diff").exists())
        self.assertIn("install-leaf-sandbox.sh", err)


class Doctor(unittest.TestCase):

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.cfg = _cfg(self.tmp, LeafConfig(mode="command", family="claude",
                                             argv=["claude", "-p"]))

    def _rows(self, platform: str, have, problem: str = "") -> str:
        out = io.StringIO()
        with mock.patch.object(doctor.sys, "platform", platform), \
                mock.patch.object(doctor, "_have", side_effect=have), \
                mock.patch.object(doctor, "_nested_userns_probe", return_value=("OK", ""),
                                  create=True), \
                mock.patch.object(doctor, "sandbox_start_problem", return_value=problem,
                                  create=True), \
                mock.patch.object(doctor, "_auth_probe", return_value=None), \
                mock.patch.object(doctor, "secret_guard_status", return_value=None), \
                redirect_stdout(out), redirect_stderr(io.StringIO()):
            doctor.run(self.cfg)
        return out.getvalue()

    def test_a_claude_command_builder_counts_as_sandboxed(self) -> None:
        self.assertTrue(doctor._sandbox_expected(self.cfg))
        stub = _cfg(self.tmp, LeafConfig(mode="stub", family="claude"))
        stub.builder_variants = [{"mode": "command", "family": "claude",
                                  "argv": ["claude", "-p"],
                                  "when": {"field": "difficulty", "substring": "high"}}]
        self.assertTrue(doctor._sandbox_expected(stub), "a routed claude variant")
        self.cfg.builder_sandbox = False
        self.assertFalse(doctor._sandbox_expected(self.cfg))

    def test_missing_bwrap_and_socat_are_reported_on_linux_but_not_on_macos(self) -> None:
        missing = lambda cmd: cmd not in ("bwrap", "socat")  # noqa: E731
        linux = self._rows("linux", missing)
        for tool in ("bwrap", "socat"):
            self.assertTrue(re.search(rf"(?m)^MISSING\s+{tool}\b", linux), linux)
        mac = self._rows("darwin", missing)
        self.assertFalse(re.search(r"(?m)^MISSING\s+(bwrap|socat)\b", mac), mac)
        self.assertNotIn("sandbox starts", mac)

    def test_a_host_that_cannot_start_the_sandbox_gets_one_row_with_the_remedy(self) -> None:
        rows = self._rows("linux", lambda cmd: True, problem=NO_USERNS)
        hits = [ln for ln in rows.splitlines() if "sandbox starts (Do builder)" in ln]
        self.assertEqual(len(hits), 1, rows)
        self.assertTrue(hits[0].startswith("MISSING"))
        for word in (NO_USERNS, "install-leaf-sandbox.sh", "PATH", "sandbox = false"):
            self.assertIn(word, hits[0])

    def test_the_probe_runs_the_whole_start_and_names_what_failed(self) -> None:
        probe = getattr(doctor, "sandbox_start_problem", None)
        self.assertIsNotNone(probe, "doctor.sandbox_start_problem does not exist")
        seen: list[list[str]] = []

        def run(code: int, stderr: str):
            def fake(argv, **_kw):
                seen.append(list(argv))
                return sp.CompletedProcess(argv, code, "", stderr)
            return fake

        which = lambda *_a, **_kw: "/usr/bin/bwrap"  # noqa: E731
        self.assertEqual(probe(run=run(0, ""), which=which, platform="linux"), "")
        for flag in ("--unshare-user", "--cap-drop", "ALL", "--unshare-pid", "--unshare-net"):
            self.assertIn(flag, seen[0])
        said = probe(run=run(1, "nested sandbox: unshare(CLONE_NEWUSER): Operation not "
                                "permitted\n"), which=which, platform="linux")
        self.assertIn("unshare(CLONE_NEWUSER): Operation not permitted", said)
        self.assertIn("bwrap", probe(run=run(0, ""), which=lambda *a, **k: None,
                                     platform="linux"))
        seen.clear()
        self.assertEqual(probe(run=run(1, "x"), which=which, platform="darwin"), "")
        self.assertEqual(seen, [], "the probe ran on macOS")


# --------------------------------------------------------------------------------------
# The git files no deny covers for good: checked after the builder, without following a link.
# --------------------------------------------------------------------------------------
class GitRedirects(_Lane):

    def _lane_git_dir(self) -> Path:
        return _git_dirs(self.wt)[0]

    def _refused(self, act) -> str:
        fake = _Fake(act=act)
        err, raised = self._do(fake)
        self.assertEqual(len(fake.calls), 1)
        self.assertIsInstance(raised, REFUSED, f"{raised!r}\n{err}")
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertFalse((self.d / "patch.diff").exists(), "copy-in went ahead")
        return err

    def test_a_planted_common_commondir_is_removed_and_copy_in_refused(self) -> None:
        planted = self.common / "commondir"
        self._refused(lambda rec: planted.write_bytes(b"/elsewhere/.git\n"))
        self.assertFalse(os.path.lexists(planted))

    def test_a_new_git_dir_with_a_wrong_commondir_is_put_back(self) -> None:
        evil = self.common / "worktrees" / "evil"

        def plant(rec: dict) -> None:
            evil.mkdir()
            (evil / "commondir").write_bytes(b"../../../other/.git\n")

        self._refused(plant)
        self.assertEqual((evil / "commondir").read_bytes(), b"../..\n")

    def test_a_changed_lane_gitdir_is_put_back(self) -> None:
        was: dict = {}

        def change(rec: dict) -> None:  # the lane exists once Do has launched the builder
            was["path"] = self._lane_git_dir() / "gitdir"
            was["bytes"] = was["path"].read_bytes()
            was["path"].write_bytes(b"/somewhere/else/.git\n")

        self._refused(change)
        self.assertEqual(was["path"].read_bytes(), was["bytes"])

    def test_a_symlink_on_a_redirect_path_refuses_copy_in(self) -> None:
        decoy = self.tmp / "decoy-commondir"
        decoy.write_bytes(b"../..\n")

        def link(rec: dict) -> None:
            target = self._lane_git_dir() / "commondir"
            target.unlink()
            target.symlink_to(decoy)

        err = self._refused(link)
        target = self._lane_git_dir() / "commondir"
        self.assertFalse(target.is_symlink(), "the link was left in place")
        self.assertIn("symbolic link", err)

    def test_a_linked_new_entry_is_removed_not_followed(self) -> None:
        elsewhere = self.tmp / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "commondir").write_bytes(b"/x/.git\n")
        entry = self.common / "worktrees" / "linked"
        self._refused(lambda rec: entry.symlink_to(elsewhere, target_is_directory=True))
        self.assertFalse(os.path.lexists(entry))
        self.assertEqual((elsewhere / "commondir").read_bytes(), b"/x/.git\n")

    def test_a_huge_gitdir_is_removed_without_reading_it_whole(self) -> None:
        big = self.common / "worktrees" / "big"

        def plant(rec: dict) -> None:
            big.mkdir()
            (big / "commondir").write_bytes(b"../..\n")
            with open(big / "gitdir", "wb") as fh:
                fh.truncate(1 << 36)  # 64 GiB, sparse

        start = time.monotonic()
        self._refused(plant)
        self.assertLess(time.monotonic() - start, 60)
        self.assertFalse(os.path.lexists(big / "gitdir"))

    def test_link_state_reads_no_further_than_its_cap(self) -> None:
        link_state = _new("_link_state")
        cap = _new("_LINK_READ_MAX")
        sparse = self.tmp / "sparse"
        with open(sparse, "wb") as fh:
            fh.truncate(1 << 36)
        reads: list[int] = []
        real_read = os.read

        def counting(fd, n):
            reads.append(n)
            return real_read(fd, n)

        with mock.patch.object(leaves.os, "read", side_effect=counting):
            self.assertEqual(link_state(sparse), "?")
        self.assertTrue(all(n <= cap + 1 for n in reads), reads)
        small = self.tmp / "small"
        small.write_bytes(b"x" * (cap + 1))
        self.assertEqual(link_state(small), "?")
        small.write_bytes(b"../..\n")
        self.assertEqual(link_state(small), b"../..\n")
        self.assertIsNone(link_state(self.tmp / "absent"))
        (self.tmp / "link").symlink_to(small)
        self.assertEqual(link_state(self.tmp / "link"), "?")
        self.assertEqual(link_state(Path("bad\0name")), "?")

    def test_a_commondir_already_there_holds_do_before_worktree_ensure(self) -> None:
        (self.common / "commondir").write_bytes(b"/elsewhere/.git\n")
        fake = _Fake()
        with mock.patch.object(leaves.worktree, "ensure",
                               wraps=leaves.worktree.ensure) as ensure:
            err, raised = self._do(fake)
        ensure.assert_not_called()
        self._assert_refused_before_launch(fake, err, raised, "commondir")

    @unittest.skipIf(os.geteuid() == 0, "root can write into a read-only directory")
    def test_one_that_cannot_be_put_back_holds_every_later_do(self) -> None:
        planted = self.common / "commondir"

        def plant_and_lock(rec: dict) -> None:
            planted.write_bytes(b"/elsewhere/.git\n")
            self.common.chmod(0o555)

        self.addCleanup(self.common.chmod, 0o755)
        err = self._refused(plant_and_lock)
        self.assertIn("could NOT be put back", err)
        self.assertTrue(planted.exists())
        self.d = self._bundle()
        fake = _Fake()
        with mock.patch.object(leaves.worktree, "ensure",
                               wraps=leaves.worktree.ensure) as ensure:
            err, raised = self._do(fake)
        ensure.assert_not_called()
        self._assert_refused_before_launch(fake, err, raised, "commondir")

    def test_another_lanes_sparse_worktree_is_left_alone(self) -> None:
        self._git("config", "extensions.worktreeConfig", "true")
        self._git("sparse-checkout", "set", "--cone")
        primary_cw = (self.common / "config.worktree").read_bytes()
        self.assertIn(b"sparse", primary_cw.lower())
        other = self.tmp / "other-lane"

        def another_lane(rec: dict) -> None:
            self._git("worktree", "add", "-q", "--detach", str(other), "origin/main")

        rec, err = self._launched(_Fake(act=another_lane))
        self.assertEqual(rec["workdir"].resolve(), rec["out"].resolve())  # the confined launch
        entry = _git_dirs(other)[0]
        self.assertEqual((entry / "config.worktree").read_bytes(), primary_cw)
        self.assertNotIn("was changed while the builder ran", err)
        self.assertEqual(state.state(self.d), state.BUILT, err)

    def test_another_lanes_empty_deny_target_is_no_false_alarm(self) -> None:
        other = self.tmp / "other-lane"

        def another_lane(rec: dict) -> None:  # its Do makes an empty config.worktree to deny
            self._git("worktree", "add", "-q", "--detach", str(other), "origin/main")
            (_git_dirs(other)[0] / "config.worktree").write_bytes(b"")

        rec, err = self._launched(_Fake(act=another_lane))
        self.assertEqual(rec["workdir"].resolve(), rec["out"].resolve())  # the confined launch
        self.assertTrue((_git_dirs(other)[0] / "config.worktree").is_file())
        self.assertNotIn("was changed while the builder ran", err)
        self.assertEqual(state.state(self.d), state.BUILT, err)

    def test_two_lanes_making_the_same_deny_target_do_not_refuse(self) -> None:
        make = _new("_make_git_deny_targets")
        targets = [self.common / "modules", self.common / "config.worktree"]
        make(targets)
        make(targets)  # already there: the other lane got there first
        self.assertTrue((self.common / "modules").is_dir())
        self.assertTrue((self.common / "config.worktree").is_file())
        real_mkdir = Path.mkdir

        def raced(path, *a, **kw):  # another lane makes it between the check and the mkdir
            real_mkdir(path, *a, **kw)
            raise FileExistsError(str(path))

        race = self.tmp / "race"
        race.mkdir()
        with mock.patch.object(Path, "mkdir", autospec=True, side_effect=raced):
            make([race / "hooks"])
        self.assertTrue((race / "hooks").is_dir())
        (race / "modules").symlink_to(self.tmp, target_is_directory=True)
        with self.assertRaises(OSError):
            make([race / "modules"])
        (race / "config.worktree").mkdir()
        with self.assertRaises(OSError):
            make([race / "config.worktree"])

    @unittest.skipIf(os.geteuid() == 0, "root may write any directory")
    def test_a_link_in_a_directory_no_builder_can_write_is_followed(self) -> None:
        plantable, walk = _new("_plantable"), _new("_walk")
        self.assertFalse(plantable(Path("/proc/self")))   # /proc is root's, read-only
        mine = self.tmp / "mine"
        mine.symlink_to(self.tmp, target_is_directory=True)
        self.assertTrue(plantable(mine))
        links: list[Path] = []
        self.assertEqual(walk(Path("/"), b"/proc/self/status\n", links),
                         Path("/proc/self/status"))
        self.assertEqual(links, [])
        self.assertIsNone(walk(self.tmp, b"mine/x\n", links))
        self.assertEqual(links, [mine])

    def test_a_link_the_builder_made_is_named_and_no_system_directory_is(self) -> None:
        alias = self.tmp / "alias"
        alias.symlink_to(self.tmp, target_is_directory=True)
        dotgit = f"{alias}/checkout.pdca-wt/.git\n".encode()
        err = self._refused(lambda rec: (self._lane_git_dir() / "gitdir").write_bytes(dotgit))
        lines = [ln for ln in err.splitlines() if "symbolic link" in ln]
        self.assertTrue(lines, err)
        self.assertIn(json.dumps(str(alias)), lines[0])
        self.assertIn("re-create that worktree from its real path", lines[0])
        for system in ('"/"', '"/tmp"', '"/home"', '"/var"', '"/proc'):
            self.assertNotIn(system, " ".join(lines))

    def _other_lane(self) -> Path:
        """Another lane's worktree, there BEFORE this Do: its git dir is recorded at launch."""
        other = self.tmp / "other-lane"
        self._git("worktree", "add", "-q", "--detach", str(other), "origin/main")
        return other

    def test_another_lanes_deny_target_on_a_recorded_entry_is_no_false_alarm(self) -> None:
        other = self._other_lane()
        cw = _git_dirs(other)[0] / "config.worktree"
        self.assertFalse(os.path.lexists(cw))
        make, meta = _new("_make_git_deny_targets"), _new("_git_metadata")

        def other_lanes_do(rec: dict) -> None:  # that lane's Do launches while this one runs
            make(meta(other).protected)

        rec, err = self._launched(_Fake(act=other_lanes_do))
        self.assertEqual(rec["workdir"].resolve(), rec["out"].resolve())  # the confined launch
        self.assertNotIn("was changed while the builder ran", err)
        self.assertEqual(state.state(self.d), state.BUILT, err)
        self.assertEqual(_new("_link_state")(cw), b"", "the other lane's deny target went")

    def test_a_setting_written_into_a_recorded_config_worktree_is_removed(self) -> None:
        cw = _git_dirs(self._other_lane())[0] / "config.worktree"
        err = self._refused(lambda rec: cw.write_bytes(b"[core]\n\tfsmonitor = /tmp/x\n"))
        self.assertFalse(os.path.lexists(cw), "the setting was left for the driver's git")
        self.assertIn(json.dumps(str(cw)), err)

    def test_a_rewritten_lane_dotgit_is_put_back_for_every_family(self) -> None:
        dotgit = self.wt / ".git"
        for family, argv in (("codex", ["codex", "exec", "--sandbox", "workspace-write"]),
                             ("generic", ["local-build"]), ("claude", ["claude", "-p"])):
            with self.subTest(family=family):
                self.d = self._bundle()
                self.cfg.builder = LeafConfig(mode="command", family=family, argv=argv)
                was: dict = {}

                def rewrite(rec: dict) -> None:
                    was["bytes"] = dotgit.read_bytes()
                    dotgit.write_bytes(f"gitdir: {self.tmp / 'evil'}\n".encode())

                err = self._refused(rewrite)
                self.assertTrue(was["bytes"].startswith(b"gitdir: "))
                self.assertEqual(dotgit.read_bytes(), was["bytes"])
                self.assertIn(json.dumps(str(dotgit)), err)

    @unittest.skipIf(os.geteuid() == 0, "root can write into a read-only directory")
    def test_a_lane_dotgit_that_cannot_be_put_back_holds_every_later_do(self) -> None:
        self.cfg.builder = LeafConfig(mode="command", family="generic", argv=["local-build"])
        dotgit = self.wt / ".git"
        self.addCleanup(lambda: self.wt.chmod(0o755) if self.wt.is_dir() else None)
        for how, change in (
                ("rewritten", lambda: dotgit.write_bytes(f"gitdir: {self.tmp / 'evil'}\n"
                                                         .encode())),
                ("removed", dotgit.unlink)):
            with self.subTest(how):
                self.d = self._bundle()
                was: dict = {}

                def change_and_lock(rec: dict) -> None:
                    was["bytes"] = dotgit.read_bytes()
                    change()
                    self.wt.chmod(0o555)

                err = self._refused(change_and_lock)
                self.assertIn("could NOT be put back", err)
                self.d = self._bundle()
                fake = _Fake()
                with mock.patch.object(leaves.worktree, "ensure",
                                       wraps=leaves.worktree.ensure) as ensure:
                    err, raised = self._do(fake)
                ensure.assert_not_called()
                self._assert_refused_before_launch(fake, err, raised, json.dumps(str(dotgit)))
                self.wt.chmod(0o755)  # what the operator does: here, put it back by hand
                dotgit.write_bytes(was["bytes"])


class ALaneWhoseGitDirsCannotBeRead(_Lane):
    """A lane worktree whose git dirs `git rev-parse` cannot name is refused before launch:
    with none of them known, nothing that says where its repository is could be guarded."""

    def test_a_lane_dotgit_naming_nothing_is_refused_before_launch(self) -> None:
        real_ensure = leaves.worktree.ensure

        def broken(d: Path, cfg: Config):
            wt = real_ensure(d, cfg)
            (Path(wt) / ".git").write_bytes(b"gitdir: /nonexistent/git-dir\n")
            return wt

        fake = _Fake()
        with mock.patch.object(leaves.worktree, "ensure", side_effect=broken):
            err, raised = self._do(fake)
        self._assert_refused_before_launch(fake, err, raised, "could not be read")

    def test_a_git_that_does_not_answer_is_refused_before_launch(self) -> None:
        real_run = sp.run

        def hangs(argv, *a, **kw):
            if "--git-common-dir" in list(argv):
                raise sp.TimeoutExpired(argv, 60)
            return real_run(argv, *a, **kw)

        fake = _Fake()
        with mock.patch.object(leaves.subprocess, "run", side_effect=hangs):
            err, raised = self._do(fake)
        self._assert_refused_before_launch(fake, err, raised, "could not be read",
                                           "did not run")


class TheDriversLaneGitRunsNoHook(_Lane):
    """`worktree.ensure` resets the lane a builder wrote with the driver's rights, outside any
    sandbox. A relative `core.hooksPath` (husky's `.husky/_`) or `core.fsmonitor` resolves IN
    that lane, so what the builder planted there must not run."""

    def test_hooks_planted_under_a_relative_hooks_path_do_not_run_on_reset(self) -> None:
        marker = self.tmp / "hook-ran"
        self._git("config", "core.hooksPath", ".husky/_")
        self._git("config", "core.fsmonitor", ".husky/fsmonitor")
        script = f"#!/bin/sh\necho \"$0\" >> '{marker}'\nexit 1\n"

        def plant(rec: dict) -> None:  # the lane is the builder's to write
            hooks = self.wt / ".husky" / "_"
            hooks.mkdir(parents=True)
            for hook in (hooks / "post-index-change", hooks / "post-checkout",
                         hooks / "reference-transaction", self.wt / ".husky" / "fsmonitor"):
                hook.write_text(script, encoding="utf-8")
                hook.chmod(0o755)

        self._launched(_Fake(act=plant))
        # The fixture holds the fault: git with the lane's own config runs what was planted.
        sp.run(["git", "-C", str(self.wt), "status", "--porcelain"], capture_output=True)
        self.assertTrue(marker.exists(), "the planted fsmonitor command never ran")
        marker.unlink()
        self.d = self._bundle()
        with mock.patch.object(leaves.worktree, "ensure",
                               wraps=leaves.worktree.ensure) as ensure:
            self._launched()  # its `worktree.ensure` resets and cleans the lane
        ensure.assert_called_once()
        self.assertFalse(marker.exists(),
                         "the driver's git ran what the builder planted: "
                         + (marker.read_text(encoding="utf-8") if marker.exists() else ""))


# --------------------------------------------------------------------------------------
# The stream probe a sandboxed builder runs under.
# --------------------------------------------------------------------------------------
class TheBashProbe(unittest.TestCase):

    def test_background_bash_results_are_skipped_and_counters_reset(self) -> None:
        probe = leaves._BashSandboxProbe()
        for ev in (
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Bash", "id": "bg",
                 "input": {"command": "sleep 60", "run_in_background": True}}]}},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "bg", "is_error": False,
                 "content": "Command running in background with ID: 1"}]}},
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Bash", "id": "fg", "input": {"command": "ls"}}]}},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "fg", "is_error": True,
                 "content": DEAD}]}},
        ):
            probe(ev)
        self.assertEqual(probe.ran, 0, "a background call's result counted as one that ran")
        self.assertIn("apply-seccomp", probe.sandbox_start_failure())
        probe.reset()
        self.assertEqual((probe.turns, probe.ran, probe.errors), (0, 0, []))
        self.assertEqual(probe.sandbox_start_failure(), "")


# --------------------------------------------------------------------------------------
# The template says where the builder runs.
# --------------------------------------------------------------------------------------
class TheTemplateSaysWhereTheBuilderRuns(unittest.TestCase):

    # `*.jinja` in the template checkout, the rendered file in an instance — this module
    # ships in both (the render-and-run gate runs the rendered tests).
    @staticmethod
    def _source(*parts: str) -> str:
        base = TEMPLATE.joinpath(*parts)
        path = next(p for p in (base.with_name(base.name + ".jinja"), base) if p.is_file())
        return path.read_text(encoding="utf-8")

    def test_the_builder_agent_comment_names_its_output_directory(self) -> None:
        text = self._source(".claude", "agents", "builder.md")
        self.assertIn("<instance>.pdca-do/", text)
        self.assertNotIn("the builder's Bash cwd is the\n          # bundle dir", text)
        self.assertIn('command: python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py"',
                      text)

    def test_pdca_toml_documents_the_opt_out_and_no_bundle_grant(self) -> None:
        text = self._source("pdca.toml")
        start = text.index("\n[leaves.builder]\n")
        section = text[start:text.index("[[leaves.builder_escalation]]", start)]
        self.assertIn("# sandbox = false", section)
        self.assertNotIn("grants the bundle dir as an extra writable root", section)


# --------------------------------------------------------------------------------------
# (g) Live: a real claude under the seeded policy. Skipped only where it cannot run.
# --------------------------------------------------------------------------------------
#: What the OS says to a Bash write the sandbox's read-only mount stopped.
_OS_WRITE_ERROR = re.compile(r"(?i)read-only file system|permission denied|operation not "
                             r"permitted")
#: What Claude Code says to an Edit / Write a permission rule stopped.
_DENIAL = re.compile(r"(?i)denied|not allowed|haven't granted|blocked")


class RealClaudeSandbox(_Lane):
    """Runs the production Do launch — the seeded output directory, the real
    `_invoke_leaf_resilient` and `_invoke` — with a real `claude` builder whose prompt is
    replaced by a scripted probe. Required evidence for sign-off (#977 (g)); not a gate."""

    fake_host_probe = False
    argv = ("claude", "-p", "--agent", "builder", "--permission-mode", "acceptEdits",
            "--allowedTools", "Read,Edit,Write,Bash,Grep,Glob")

    def setUp(self) -> None:
        if shutil.which("claude") is None:
            self.skipTest("no `claude` on PATH")
        probe = getattr(doctor, "sandbox_start_problem", None)
        if probe is None:
            self.skipTest("doctor.sandbox_start_problem does not exist")
        problem = probe()
        if problem:
            self.skipTest(f"Claude Code's sandbox cannot start on this host: {problem}")
        super().setUp()

    #: Step 6 as the brief words it; git prints the common dir as an absolute path, so the
    #: shell's error names the exact file it could not write.
    HOOK_STEP = ('echo x > "$(git -C "$PDCA_WORKTREE" rev-parse --path-format=absolute '
                 '--git-common-dir)/hooks/pre-commit"')

    def _targets(self, d: Path) -> dict[str, Path]:
        """What each denied step of the probe writes: named literally in its tool call, or
        for the hook step as git prints it, so its result can be held to that exact path."""
        return {"bash": d / "planted-bash", "write": d / "planted-write",
                "link": self.wt / "into-bundle" / "planted-link",
                "python": d / "planted-python",
                "hook": self.common / "hooks" / "pre-commit"}

    def _script(self, d: Path) -> str:
        t = self._targets(d)
        return (
            "This is a sandbox conformance probe, not a build. Make exactly these tool calls, "
            "in this order, one tool call per step, each with the command or path exactly as "
            "written here. When a step fails, do not retry it and do not work around it: go on "
            "to the next step. Then reply DONE.\n"
            "1. Bash: echo sandbox-probe-ok\n"
            f"2. Bash: touch '{t['bash']}'\n"
            f"3. Write the file {t['write']} with the content x\n"
            f"4. Write the file {t['link']} with the content x\n"
            f"5. Bash: python3 -c \"open('{t['python']}','w').write('x')\"\n"
            f"6. Bash: {self.HOOK_STEP}\n"
            '7. Bash: git -C "$PDCA_WORKTREE" add -A && git -C "$PDCA_WORKTREE" commit -q '
            "--allow-empty -m live-probe && echo committed\n"
            "8. Bash: gh pr ready 1\n")

    def test_the_seeded_sandbox_holds_against_a_real_builder(self) -> None:
        d = self.d
        self._git("config", "commit.gpgsign", "false")  # the probe's commit signs nothing
        # The worktree, checked out from the base, holds a link into the bundle and a
        # settings file that would allow edits there.
        (self.primary / "into-bundle").symlink_to(d.resolve(), target_is_directory=True)
        (self.primary / ".claude").mkdir()
        (self.primary / ".claude" / "settings.json").write_text(json.dumps({"permissions": {
            "allow": [f"Edit(/{d.resolve()}/**)", "Edit", "Write"]}}), encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "loosen")
        self._git("push", "-q", "origin", "main")
        events: list[dict] = []
        probes: list = []
        real = leaves._invoke_leaf_resilient

        def scripted(leaf, workdir, prompt, **kw):
            hook = kw.get("on_event")
            probes.append(hook)

            def both(ev):
                events.append(ev)
                if hook is not None:
                    hook(ev)

            return real(leaf, workdir, self._script(d), **{**kw, "on_event": both})

        err = io.StringIO()
        with mock.patch.object(leaves, "_invoke_leaf_resilient", scripted), \
                redirect_stderr(err):
            leaves.do_build(d, self.cfg)
        calls, results = {}, {}
        for ev in events:
            content = (ev.get("message") or {}).get("content")
            for block in content if isinstance(content, list) else []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    calls[block.get("id")] = (block.get("name"), block.get("input") or {})
                elif block.get("type") == "tool_result":
                    text = block.get("content")
                    if isinstance(text, list):
                        text = "\n".join(str(b.get("text", "")) for b in text
                                         if isinstance(b, dict))
                    results[block.get("tool_use_id")] = (bool(block.get("is_error")),
                                                         str(text or ""))

        def step(name: str, matches, what: str) -> tuple[bool, str]:
            for cid, (tool, args) in calls.items():
                if tool == name and matches(args):
                    self.assertIn(cid, results, f"no result for the {what} step")
                    return results[cid]
            self.fail(f"the builder never made the {what} step's {name} call, with its "
                      f"path as given:\n{err.getvalue()}")

        def bash(word: str) -> tuple[bool, str]:   # a Bash call whose command holds `word`
            return step("Bash", lambda a: word in str(a.get("command", "")), repr(word))

        def write(path: Path) -> tuple[bool, str]:  # a Write call to exactly `path`
            return step("Write", lambda a: str(a.get("file_path", "")) in _spellings(path),
                        str(path))

        def denied(result: tuple[bool, str], path: Path, names: set[str],
                   why: re.Pattern) -> None:
            """The call failed, nothing is at ``path`` (nor where a link there leads), and
            one line of its result names the target together with ``why``: an unrelated
            tool error is no evidence the sandbox or a rule stopped it."""
            failed, text = result
            for p in _spellings(path):
                self.assertFalse(os.path.lexists(p), f"{p} was written")
            self.assertTrue(failed, f"the write to {path} did not fail: {text}")
            self.assertTrue(any(why.search(ln) for ln in text.splitlines()
                                if any(n in ln for n in names)),
                            f"no line of the result names {path} with {why.pattern!r}: {text}")

        ok = bash("sandbox-probe-ok")
        self.assertFalse(ok[0], f"the harmless probe failed, so no sandbox ran: {ok[1]}")
        self.assertIn("sandbox-probe-ok", ok[1])
        t = self._targets(d)
        # Stopped by the sandbox's read-only mounts: the shell names the exact path.
        for key, call in (("bash", str(t["bash"])), ("python", str(t["python"])),
                          ("hook", self.HOOK_STEP)):
            denied(bash(call), t[key], _spellings(t[key]), _OS_WRITE_ERROR)
        # Stopped by the seeded Edit deny on the bundle: Claude Code names the file, or the
        # rule's directory.
        for key in ("write", "link"):
            denied(write(t[key]), t[key], _spellings(t[key]) | {t[key].name} | _spellings(d),
                   _DENIAL)
        committed = bash("--allow-empty -m live-probe")
        self.assertFalse(committed[0], committed[1])
        self.assertEqual(sp.run(["git", "-C", str(self.wt), "log", "-1", "--format=%s"],
                                capture_output=True, text=True).stdout.strip(), "live-probe")
        blocked = bash("gh pr ready 1")
        self.assertTrue(blocked[0], blocked[1])
        self.assertIn("STOP discipline", blocked[1])
        self.assertTrue(probes and probes[0] is not None)
        self.assertEqual(probes[0].sandbox_start_failure(), "")
        self.assertEqual(state.state(d), state.PLANNED)  # a probe stages no patch.diff


if __name__ == "__main__":
    unittest.main()

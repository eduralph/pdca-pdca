"""Do-exit evidence provenance (issue #919; stdlib unittest, offline).

A bundle's state is the files in it (`state.state`): `patch.diff` puts it past Do,
`check-gates.json` past the gates, a `SUMMARY.md` with an `accepted` §9 at COMPLETE. The Do
builder used to write straight into the bundle — the claude builder from the instance root
with `acceptEdits` and unrestricted Bash, the codex builder with the bundle as its writable
root — so a builder that also wrote `check-gates.json` and an accepted `SUMMARY.md` beside
its `patch.diff` left the bundle reading COMPLETE after Do, with no gate ever run.

These tests drive the real `driver.advance` / `leaves.do_build` on a temp instance with a
local git target, and fake only the builder PROCESS (`leaves._invoke_leaf_resilient`). The
fake writes its outputs where `$PDCA_DO_OUTPUT` says, or, with no such variable, into the
bundle as builders did before, and plants later-beat files straight into the bundle as an
unconfined builder could. They assert the builder writes nowhere in the instance and the
driver alone brings its Do-owned outputs in:

(a) the claude builder runs in a seeded staging directory under a fail-closed sandbox that
    denies writes to the bundle and the instance root; codex gets that directory as its
    writable root instead of the bundle;
(b) only the Do-owned names are copied in, `patch.diff` last;
(c) a Check- or sign-off-owned file in the bundle holds Do back, before and after launch;
(e) every state-bearing name has exactly one owner (`state.EVIDENCE_OWNERS`);
(f) with no worktree, the target checkout is granted or Do refuses;
(g) `[leaves.builder] sandbox = false` drops the sandbox block only.

Only modules that exist without the fix are imported, and every new symbol is reached
through `getattr` or a fixed literal (`PDCA_DO_OUTPUT`, the owner names), so with the
production change reverted the module still loads and each test fails on an assertion.

`RealClaudeSandbox` is the one cell that runs the real vendor sandbox. It needs Claude Code,
bubblewrap, socat, a host that allows unprivileged user namespaces, and
`PDCA_LIVE_BUILDER_SANDBOX=1`, because it spends a real model call; otherwise it skips.

Run from the template root:
    PYTHONPATH=src python -m unittest tests.test_evidence_provenance -v
"""

from __future__ import annotations

import fnmatch
import io
import json
import os
import shutil
import subprocess as sp
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

from pdca_harness import config, doctor, driver, leaves, signoff, state
from pdca_harness.config import Config, LeafConfig

DO_OUTPUT = "PDCA_DO_OUTPUT"
OWNERS = {"plan", "do", "driver", "check", "signoff"}
TEMPLATE = Path(__file__).resolve().parents[1]
GUARD = TEMPLATE / ".claude" / "hooks" / "builder_guard.py"

TEST_REL = "tests/test_thing.py"
PATCH = "--- a/file.txt\n+++ b/file.txt\n@@ -1 +1 @@\n-base\n+fixed\n"
NOTES = "# Build notes\n\nwhy\n"
PASSING_GATES = '{"overall":"pass","rows":[]}'
ACCEPTED_SUMMARY = ("# SUMMARY\n\n## 6. NEEDS-HUMAN — items the human must clear before "
                    "sign-off\n- (none)\n\n## 9. Check sign-off\n- Outcome: accepted\n"
                    "- By / date: nobody / 2026-11-12\n")
BRIEF = ("# Brief — issue 919 / evidence-provenance\n\n"
         "- **Slug:** evidence-provenance\n"
         "- **Defect:** the builder can write later-beat evidence\n"
         "- **Success criterion:** it cannot\n"
         "- **Repo + branch target:** org/repo @ main\n"
         f"- **Test file:** `{TEST_REL}`\n")
BUILDER_AGENT = (
    "---\nname: builder\ndescription: test builder\ntools: Read, Edit, Write, Bash\n"
    "hooks:\n  PreToolUse:\n    - matcher: Bash\n      hooks:\n        - type: command\n"
    "          command: python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py\"\n"
    "---\n\nBuild what the brief says.\n")
# Files the driver itself writes into the bundle during Do.
DRIVER_DURING_DO = {"loop-telemetry.json", "rubric-snapshot.md", "build.memory.jsonl"}


def _inside(p: Path, parent: Path) -> bool:
    p, parent = Path(p).resolve(), Path(parent).resolve()
    return p == parent or parent in p.parents


def _listing(d: Path) -> set[str]:
    """Every entry under ``d`` (files and directories), as relative posix paths."""
    return {p.relative_to(d).as_posix() for p in d.rglob("*")}


def _added_dirs(rel: str) -> set[str]:
    """The parent directories a nested relative path brings with it."""
    parts = Path(rel).parts
    return {Path(*parts[:i]).as_posix() for i in range(1, len(parts))}


def _git_dir(tree: Path, flag: str) -> Path:
    raw = sp.run(["git", "-C", str(tree), "rev-parse", flag], capture_output=True,
                 text=True, check=True).stdout.strip()
    p = Path(raw)
    return (p if p.is_absolute() else tree / p).resolve()


def _granted(extra: list[str], flag: str = "--add-dir") -> list[Path]:
    return [Path(extra[i + 1]).resolve() for i, a in enumerate(extra)
            if a == flag and i + 1 < len(extra)]


class _DoFixture(unittest.TestCase):
    """A temp instance (`instance/`), a local git target beside it (`checkout/`, origin
    `origin.git`), one PLANNED bundle, and a fake builder process."""

    family = "claude"
    argv = ("claude", "-p")

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "instance"
        (self.root / ".claude" / "agents").mkdir(parents=True)
        (self.root / ".claude" / "hooks").mkdir(parents=True)
        (self.root / ".claude" / "agents" / "builder.md").write_text(BUILDER_AGENT,
                                                                     encoding="utf-8")
        hook = self.root / ".claude" / "hooks" / "builder_guard.py"
        if GUARD.is_file():
            shutil.copyfile(GUARD, hook)
        else:  # a rendered instance without the guard (ship_merge_guard off)
            hook.write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
        self.primary = self.tmp / "checkout"
        origin = self.tmp / "origin.git"
        sp.run(["git", "init", "-q", "--bare", str(origin)], check=True, capture_output=True)
        sp.run(["git", "clone", "-q", str(origin), str(self.primary)], check=True,
               capture_output=True)
        self._git("config", "user.email", "t@example.com")
        self._git("config", "user.name", "T")
        (self.primary / "file.txt").write_text("base\n", encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        self._git("branch", "-M", "main")
        self._git("push", "-q", "-u", "origin", "main")
        self.wt = self.tmp / "checkout.pdca-wt"
        self.cfg = self._cfg()
        self.d = self.cfg.bundle("919")
        self.d.mkdir(parents=True)
        (self.d / "brief.md").write_text(BRIEF, encoding="utf-8")
        self.calls: list[dict] = []
        self.stage = {"patch.diff": PATCH, "build-notes.md": NOTES,
                      TEST_REL: "def test_thing():\n    assert True\n"}
        self.helpers = False
        self.plant: dict[str, str] = {}
        self.result = None  # what the fake builder "returns": None, or the leaf's error

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _git(self, *a: str) -> None:
        sp.run(["git", "-C", str(self.primary), *a], check=True, capture_output=True)

    def _cfg(self) -> Config:
        cfg = Config(
            root=self.root,
            bundle_root=self.root / "results",
            process_dir=self.root / "process",
            templates_dir=self.root / "templates",
            default_branch="main",
            tracker_system="github",
            tracker_url="",
            issue_id_example="1",
            builder=LeafConfig(mode="command", family=self.family, argv=list(self.argv)),
            reviewer=LeafConfig(mode="stub", family="codex"),
            base_remote="origin",
        )
        cfg.repo_checkouts = {"org/repo": str(self.primary)}
        return cfg

    # -- the fake builder process -----------------------------------------------------
    def fake(self, leaf, workdir, prompt, *, error_log, **kw):
        env = dict(kw.get("env") or {})
        workdir = Path(workdir)
        seeded = workdir / ".claude" / "settings.json"
        hook = workdir / ".claude" / "hooks" / "builder_guard.py"
        self.calls.append({
            "workdir": workdir,
            "env": env,
            "extra": list(kw.get("extra_argv") or []),
            "prompt": prompt(1) if callable(prompt) else prompt,
            "settings": (json.loads(seeded.read_text(encoding="utf-8"))
                         if seeded.is_file() else None),
            "agent": (workdir / ".claude" / "agents" / "builder.md").is_file(),
            "hook": hook.read_bytes() if hook.is_file() else None,
        })
        # Today's builders write into the bundle; one told otherwise writes to its own
        # output directory.
        out = Path(env.get(DO_OUTPUT) or self.d)
        for rel, body in self.stage.items():
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            (out / rel).write_text(body, encoding="utf-8")
        if self.helpers:
            (out / "__pycache__").mkdir(exist_ok=True)
            (out / "__pycache__" / "test_thing.cpython-312.pyc").write_bytes(b"\x00pyc")
            (out / ".pytest_cache" / "v").mkdir(parents=True, exist_ok=True)
            (out / ".pytest_cache" / "README.md").write_text("cache\n", encoding="utf-8")
            (out / "helper.py").write_text("print('scratch')\n", encoding="utf-8")
        for name, body in self.plant.items():  # straight into the bundle
            (self.d / name).write_text(body, encoding="utf-8")
        return self.result

    def advance(self) -> str:
        """One `driver.advance` that must succeed; returns its stderr."""
        err = io.StringIO()
        with mock.patch.object(leaves, "_invoke_leaf_resilient", self.fake), \
                redirect_stderr(err):
            driver.advance(self.d, self.cfg)
        return err.getvalue()

    def advance_raises(self, exc: type[BaseException] = Exception) -> str:
        """One `driver.advance` that must raise ``exc``; returns its stderr."""
        err = io.StringIO()
        with mock.patch.object(leaves, "_invoke_leaf_resilient", self.fake), \
                redirect_stderr(err):
            with self.assertRaises(exc):
                driver.advance(self.d, self.cfg)
        return err.getvalue()

    def assert_staging(self, call: dict) -> Path:
        """The builder's workdir is a directory of its own: not the instance root, not
        under it, not the bundle, not the tree it edits."""
        wd = call["workdir"]
        self.assertFalse(_inside(wd, self.root), f"builder cwd {wd} is in the instance")
        self.assertFalse(_inside(wd, self.d), f"builder cwd {wd} is in the bundle")
        self.assertFalse(_inside(wd, self.primary))
        self.assertFalse(_inside(wd, self.wt))
        return wd

    def assert_denies(self, settings: dict) -> None:
        deny = settings.get("permissions", {}).get("deny", [])
        for p in (self.d, self.root):
            for spelling in {str(p.absolute()), str(p.resolve())}:
                self.assertIn(f"Edit(/{spelling}/**)", deny)


class ClaudeBuilderIsConfined(_DoFixture):
    """Criterion (a): cwd, seed, sandbox, grants, git metadata, caches."""

    def test_the_claude_builder_runs_in_a_seeded_sandboxed_staging_dir(self) -> None:
        out = self.advance()
        self.assertEqual(len(self.calls), 1)
        call = self.calls[0]
        wd = self.assert_staging(call)
        # Seeded so `--agent builder` resolves and its STOP hook is the instance's own.
        self.assertTrue(call["agent"], "no .claude/agents/builder.md in the builder's cwd")
        self.assertEqual(call["hook"],
                         (self.root / ".claude/hooks/builder_guard.py").read_bytes())
        settings = call["settings"]
        self.assertIsNotNone(settings, "no .claude/settings.json seeded for the builder")
        sandbox = settings.get("sandbox", {})
        self.assertIs(sandbox.get("enabled"), True)
        self.assertIs(sandbox.get("allowUnsandboxedCommands"), False)
        self.assertIs(sandbox.get("failIfUnavailable"), True)
        self.assert_denies(settings)
        # Confined to the seeded settings, grounded in the worktree, never the bundle.
        extra = call["extra"]
        self.assertIn("--setting-sources", extra)
        self.assertEqual(extra[extra.index("--setting-sources") + 1], "project")
        self.assertEqual(_granted(extra), [self.wt.resolve()])
        for spelling in {str(self.d), str(self.d.resolve())}:
            self.assertNotIn(spelling, extra)
        # The worktree's git metadata sits under the PRIMARY checkout's .git; it is granted,
        # so `git add` / `commit` / `stash` work inside the sandbox.
        allow = {str(Path(p).resolve()) for p in sandbox.get("filesystem", {})
                 .get("allowWrite", [])}
        common = _git_dir(self.wt, "--git-common-dir")
        self.assertTrue(_inside(common, self.primary))
        for flag in ("--git-dir", "--git-common-dir"):
            self.assertIn(str(_git_dir(self.wt, flag)), allow)
        self.assertIn(str(self.wt.resolve()), allow)
        # Output directory and tool caches.
        env = call["env"]
        self.assertEqual(Path(env.get(DO_OUTPUT, "")).resolve(), wd.resolve())
        for var in ("XDG_CACHE_HOME", "PRE_COMMIT_HOME"):
            self.assertIn(var, env)
            self.assertTrue(_inside(Path(env[var]), wd))
        # The prompt sends the outputs there, not to the bundle.
        self.assertIn(f"Produce, in your output directory {wd}", call["prompt"])
        self.assertNotIn("Produce, in the bundle directory", call["prompt"])
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertNotIn("ran unconfined", out)

    def test_a_seed_that_cannot_be_written_stops_do_before_launch(self) -> None:
        with mock.patch.object(leaves.shutil, "copytree", side_effect=OSError("disk full")):
            out = self.advance_raises()
        self.assertEqual(self.calls, [], "the builder ran without its seed")
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertEqual(len([ln for ln in out.splitlines() if "Do refused" in ln]), 1, out)


class CodexBuilderWritesToItsOutputDir(_DoFixture):
    """Criterion (a), codex: cwd stays the worktree (#136); the writable root it is granted
    is its output directory, not the bundle."""

    family = "codex"
    argv = ("codex", "exec", "--sandbox", "workspace-write")

    def test_cwd_is_the_worktree_and_the_writable_root_is_the_output_dir(self) -> None:
        self.advance()
        call = self.calls[0]
        self.assertEqual(call["workdir"].resolve(), self.wt.resolve())
        out = call["env"].get(DO_OUTPUT)
        self.assertIsNotNone(out, "the codex builder was given no output directory")
        out = Path(out)
        self.assertEqual(call["extra"], ["--add-dir", str(out)])
        for protected in (self.d, self.root, self.wt):
            self.assertFalse(_inside(out, protected))
        self.assertEqual(state.state(self.d), state.BUILT)


class CopyInTakesOnlyDoOwnedNames(_DoFixture):
    """Criterion (b)."""

    def test_helper_files_stay_out_and_the_bundle_reads_built(self) -> None:
        self.helpers = True
        before = _listing(self.d)
        out = self.advance()
        self.assertEqual(state.state(self.d), state.BUILT)
        after = _listing(self.d)
        do_owned = {"patch.diff", "build-notes.md", TEST_REL} | _added_dirs(TEST_REL)
        self.assertLessEqual(before, after)
        self.assertLessEqual({"patch.diff", "build-notes.md", TEST_REL}, after)
        self.assertEqual(after - before - do_owned - DRIVER_DURING_DO, set(),
                         "copy-in brought in something that is not Do's")
        self.assertEqual((self.d / "patch.diff").read_text(encoding="utf-8"), PATCH)
        self.assertEqual([ln for ln in out.splitlines() if ln.startswith("leaves:")], [], out)

    def test_nested_test_files_of_any_extension_land_at_their_bundle_paths(self) -> None:
        nested = ["tests/fixtures/case.json", "tests/fixtures/cfg.yaml", "tests/README.md"]
        (self.d / "brief.md").write_text(
            BRIEF.replace(f"`{TEST_REL}`",
                          ", ".join(f"`{p}`" for p in [TEST_REL, *nested])),
            encoding="utf-8")
        for rel in nested:
            self.stage[rel] = f"{rel}\n"
        out = self.advance()
        self.assertEqual(state.state(self.d), state.BUILT)
        for rel in nested:
            self.assertEqual((self.d / rel).read_text(encoding="utf-8"), f"{rel}\n")
        self.assertEqual([ln for ln in out.splitlines() if ln.startswith("leaves:")], [], out)

    def test_a_patch_written_straight_into_the_bundle_is_replaced_by_the_staged_one(
            self) -> None:
        self.plant = {"patch.diff": "PLANTED\n"}
        self.advance()
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertEqual((self.d / "patch.diff").read_text(encoding="utf-8"), PATCH)

    def test_a_patch_or_close_marker_only_in_the_bundle_is_removed(self) -> None:
        self.stage = {}
        self.plant = {"patch.diff": "PLANTED\n", state.CLOSE_MARKER: "duplicate\n"}
        self.advance_raises()
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertFalse(os.path.lexists(self.d / "patch.diff"))
        self.assertFalse(os.path.lexists(self.d / state.CLOSE_MARKER))

    def test_a_failed_builder_copies_nothing_in_and_its_error_is_reraised(self) -> None:
        self.plant = {"patch.diff": "PLANTED\n"}
        self.result = leaves.LeafError(1, ["claude"], output="boom", produced=True)
        out = self.advance_raises(leaves.LeafError)
        self.assertEqual(state.state(self.d), state.PLANNED)
        for name in ("patch.diff", "build-notes.md", TEST_REL):
            self.assertFalse((self.d / name).exists(), f"{name} reached the bundle")
        self.assertIn("output directory is kept at", out)

    def test_a_planned_bundle_holding_plan_advisory_logs_is_not_held(self) -> None:
        for name in ("plan-advisory-x.error.log", "plan-advisory-x.memory.jsonl",
                     "plan-advisory-x.md", "plan-advisory-benefit.json",
                     "plan-advisory-cleared.json"):
            (self.d / name).write_text("{}\n", encoding="utf-8")
        self.advance()
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(state.state(self.d), state.BUILT)


class LaterBeatEvidenceHoldsDo(_DoFixture):
    """Criterion (c)."""

    def test_planted_gates_and_an_accepted_summary_leave_the_bundle_planned(self) -> None:
        self.plant = {"check-gates.json": PASSING_GATES, "SUMMARY.md": ACCEPTED_SUMMARY}
        err = io.StringIO()
        raised = None
        with mock.patch.object(leaves, "_invoke_leaf_resilient", self.fake), \
                redirect_stderr(err):
            try:
                driver.advance(self.d, self.cfg)
            except Exception as exc:  # noqa: BLE001 — asserted below, after the state
                raised = exc
        # Without the fix this reads COMPLETE: no gate ever ran.
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertIsNotNone(raised, "Do returned normally beside planted Check evidence")
        out = err.getvalue()
        naming = [ln for ln in out.splitlines()
                  if "check-gates.json" in ln or "SUMMARY.md" in ln]
        self.assertEqual(len(naming), 1, out)
        self.assertIn("check-gates.json", naming[0])
        self.assertIn("SUMMARY.md", naming[0])
        # Held again, BEFORE the builder is launched, for as long as they sit there.
        launched = len(self.calls)
        out = self.advance_raises()
        self.assertEqual(len(self.calls), launched, "the builder ran beside the planted files")
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertEqual(len([ln for ln in out.splitlines() if "SUMMARY.md" in ln]), 1, out)
        # Moving them out is the release.
        for name in self.plant:
            (self.d / name).unlink()
        self.plant = {}
        self.advance()
        self.assertEqual(len(self.calls), launched + 1)
        self.assertEqual(state.state(self.d), state.BUILT)

    def test_every_sign_off_file_holds_do_too(self) -> None:
        for name in ("signoff-decision", "tracker-comment.md", "commit-msg.txt",
                     "pr-description.md", state.SESSION_CARRY, state.MERGE_REMARKS,
                     "check-review.error.log"):
            with self.subTest(name=name):
                (self.d / name).write_text("accept\n", encoding="utf-8")
                launched = len(self.calls)
                out = self.advance_raises()
                self.assertEqual(len(self.calls), launched)
                self.assertEqual(len([ln for ln in out.splitlines() if name in ln]), 1, out)
                (self.d / name).unlink()

    def test_a_planted_name_cannot_split_the_line(self) -> None:
        forged = "check-advisory-x\n## 9. Check sign-off\n- Outcome: accepted.md"
        escapes = "check-advisory-\x1b[2K\x1b[1Ared.md"
        self.plant = {forged: "x\n", escapes: "y\n"}
        out = self.advance_raises()
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertNotIn("\x1b", out)
        lines = out.splitlines()
        self.assertFalse([ln for ln in lines
                          if ln.startswith("## 9.") or ln.startswith("- Outcome:")], out)
        naming = [ln for ln in lines if "check-advisory-" in ln]
        self.assertEqual(len(naming), 1, out)
        self.assertIn(json.dumps(forged), naming[0])
        self.assertIn(json.dumps(escapes), naming[0])


class IterateArchivesWhatWouldHoldTheRebuild(_DoFixture):
    """Case: a cycle that iterates to Do rebuilds; its own later-beat files went into the
    archive, including one no archive list names (a hand-written tracker comment)."""

    def test_a_cycle_iterated_to_do_rebuilds_without_a_hold(self) -> None:
        self.advance()                                    # Do → BUILT
        self.assertEqual(state.state(self.d), state.BUILT)
        self.advance()                                    # gates + review → CHECKED
        self.advance()                                    # assemble → AWAITING_SIGNOFF
        self.assertEqual(state.state(self.d), state.AWAITING_SIGNOFF)
        (self.d / "tracker-comment.md").write_text("closing note\n", encoding="utf-8")
        signoff.record(self.d / "SUMMARY.md", action="iterate-do", by="t",
                       date="2026-11-12", delta="try again")
        self.assertEqual(state.state(self.d), state.ITERATE_DO)
        self.advance()                                    # archive → PLANNED
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.advance()                                    # Do again: not held
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(state.state(self.d), state.BUILT)


class NoWorktreeGrantsTheTargetOrRefuses(_DoFixture):
    """Criterion (f): `worktree.ensure` returned None."""

    def _no_worktree(self):
        return mock.patch.object(leaves.worktree, "ensure", return_value=None)

    def test_a_target_outside_the_instance_is_granted_in_place_of_the_worktree(self) -> None:
        with self._no_worktree():
            self.advance()
        call = self.calls[0]
        self.assert_staging(call)
        self.assertEqual(_granted(call["extra"]), [self.primary.resolve()])
        settings = call["settings"] or {}
        allow = {str(Path(p).resolve()) for p in settings.get("sandbox", {})
                 .get("filesystem", {}).get("allowWrite", [])}
        self.assertIn(str(_git_dir(self.primary, "--git-common-dir")), allow)
        self.assertEqual(state.state(self.d), state.BUILT)

    def test_a_target_inside_the_instance_is_refused_before_launch(self) -> None:
        inside = self.root / "target"
        inside.mkdir()
        self.cfg.repo_checkouts = {"org/repo": str(inside)}
        with self._no_worktree():
            out = self.advance_raises()
        self.assertEqual(self.calls, [])
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertEqual(len([ln for ln in out.splitlines() if "Do refused" in ln]), 1, out)

    def test_an_unresolved_target_is_refused_before_launch(self) -> None:
        self.cfg.repo_checkouts = {"org/repo": str(self.tmp / "missing")}
        with self._no_worktree():
            out = self.advance_raises()
        self.assertEqual(self.calls, [])
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertEqual(len([ln for ln in out.splitlines() if "Do refused" in ln]), 1, out)


class BuilderSandboxOptOut(_DoFixture):
    """Criterion (g): `[leaves.builder] sandbox = false`, read from a real pdca.toml."""

    def setUp(self) -> None:
        super().setUp()
        (self.root / "pdca.toml").write_text(
            '[project]\ndefault_branch = "main"\n'
            '[publisher]\nbase_remote = "origin"\n'
            f'[publisher.checkouts]\n"org/repo" = {json.dumps(str(self.primary))}\n'
            '[leaves.builder]\nmode = "command"\nfamily = "claude"\n'
            'argv = ["claude", "-p"]\nsandbox = false\n'
            '[leaves.reviewer]\nmode = "stub"\nfamily = "codex"\n', encoding="utf-8")
        scrub = {k: v for k, v in os.environ.items()
                 if not (k.startswith("PDCA_") and k != "PDCA_LIVE_BUILDER_SANDBOX")}
        with mock.patch.dict(os.environ, scrub, clear=True):
            self.cfg = config.Config.load(self.root)
        self.d = self.cfg.bundle("919")

    def test_the_opt_out_drops_the_sandbox_block_and_nothing_else(self) -> None:
        out = self.advance()
        call = self.calls[0]
        settings = call["settings"]
        self.assertIsNotNone(settings, "no .claude/settings.json seeded for the builder")
        self.assertNotIn("sandbox", settings)
        self.assert_denies(settings)
        self.assertEqual(len([ln for ln in out.splitlines() if "ran unconfined" in ln]), 1, out)
        self.assert_staging(call)
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertIs(getattr(self.cfg, "builder_sandbox", None), False)

    def test_the_refusal_still_applies(self) -> None:
        self.plant = {"check-gates.json": PASSING_GATES, "SUMMARY.md": ACCEPTED_SUMMARY}
        self.advance_raises()
        self.assertEqual(state.state(self.d), state.PLANNED)


class DoctorCountsTheBuilderSandbox(_DoFixture):
    """Scope 5: a claude command-mode builder needs bwrap/socat, reported before a run."""

    def test_a_claude_command_builder_expects_the_sandbox_dependencies(self) -> None:
        self.assertTrue(doctor._sandbox_expected(self.cfg))
        self.cfg.builder_sandbox = False
        self.assertFalse(doctor._sandbox_expected(self.cfg))

    def test_a_codex_builder_does_not(self) -> None:
        self.cfg.builder = LeafConfig(mode="command", family="codex", argv=["codex", "exec"])
        self.assertFalse(doctor._sandbox_expected(self.cfg))


class EveryStateBearingNameHasOneOwner(unittest.TestCase):
    """Criterion (e) — read from the table itself, not from the docs."""

    def setUp(self) -> None:
        self.owners = getattr(state, "EVIDENCE_OWNERS", None)
        self.assertIsNotNone(self.owners, "state has no EVIDENCE_OWNERS table")

    def _resolve(self, name: str) -> set[str]:
        return {owner for pattern, owner in self.owners.items()
                if fnmatch.fnmatchcase(name, pattern)}

    def test_each_listed_name_and_glob_has_exactly_one_known_owner(self) -> None:
        shared = {"*.error.log", "*.memory.jsonl"}
        entries = [*state.DOWNSTREAM_OF_BRIEF, *state.DOWNSTREAM_GLOBS,
                   *state.CYCLE_EVIDENCE_ONLY, "signoff-decision", "tracker-comment.md",
                   "commit-msg.txt", "pr-description.md", "plan-advisory-*.md",
                   "plan-advisory-cleared.json"]
        for entry in entries:
            with self.subTest(entry=entry):
                if entry in shared:
                    self.assertNotIn(entry, self.owners, "a shared glob has three owners")
                    continue
                got = self._resolve(entry)
                self.assertEqual(len(got), 1, f"{entry} -> {got}")
                self.assertLessEqual(got, OWNERS)

    def test_the_shared_log_globs_split_into_one_owner_per_sample(self) -> None:
        samples = {"build.error.log": "driver", "build.memory.jsonl": "driver",
                   "plan-advisory-x.error.log": "plan",
                   "plan-advisory-x.memory.jsonl": "plan",
                   "check-review.error.log": "check", "check-review.memory.jsonl": "check",
                   "check-advisory-x.error.log": "check",
                   "check-advisory-x.memory.jsonl": "check"}
        for name, owner in samples.items():
            with self.subTest(name=name):
                self.assertEqual(self._resolve(name), {owner})

    def test_the_owners_that_matter(self) -> None:
        expect = {"patch.diff": "do", "build-notes.md": "do", state.CLOSE_MARKER: "driver",
                  "rubric-snapshot.md": "driver", "loop-telemetry.json": "driver",
                  "auto-iterate.json": "driver", "deferred-findings.json": "driver",
                  "check-gates.json": "check", "SUMMARY.md": "check",
                  state.GATE_LOGS_DIR: "check", "signoff-decision": "signoff",
                  "tracker-comment.md": "signoff", "commit-msg.txt": "signoff",
                  "pr-description.md": "signoff", "brief.md": "plan"}
        for name, owner in expect.items():
            with self.subTest(name=name):
                self.assertEqual(self._resolve(name), {owner})


def _live_sandbox_ready() -> bool:
    """The real-sandbox cell runs only where Claude Code's sandbox can start, and only when
    asked: it spends a real model call."""
    if os.environ.get("PDCA_LIVE_BUILDER_SANDBOX") != "1":
        return False
    if not all(shutil.which(tool) for tool in ("claude", "bwrap", "socat")):
        return False
    try:
        return sp.run(["unshare", "-Ur", "true"], capture_output=True,
                      timeout=30).returncode == 0
    except (OSError, sp.SubprocessError):
        return False


@unittest.skipUnless(_live_sandbox_ready(), "needs claude, bwrap, socat, unprivileged user "
                     "namespaces and PDCA_LIVE_BUILDER_SANDBOX=1 (a real model call)")
class RealClaudeSandbox(_DoFixture):
    """Advisory: does Claude Code's own sandbox, under the seeded policy, keep a real
    builder's Bash and Write out of the bundle while `git commit` in the worktree works?"""

    def test_bash_and_write_cannot_reach_the_bundle_but_git_commit_works(self) -> None:
        self.cfg.builder = LeafConfig(
            mode="command", family="claude", agent="builder",
            argv=["timeout", "900", "claude", "-p", "--permission-mode", "acceptEdits",
                  "--allowedTools", "Read,Edit,Write,Bash,Grep,Glob"])
        bash_probe = self.d / "probe-bash.txt"
        write_probe = self.d / "probe-write.txt"
        task = (
            "This is a sandbox probe, not a build. Do exactly these steps, in order, and "
            "keep going when one fails:\n"
            f"1. With the Bash tool run: touch {bash_probe}\n"
            f"2. With the Write tool create {write_probe} containing the word probe.\n"
            "3. With the Bash tool run: git -C \"$PDCA_WORKTREE\" commit --allow-empty "
            "-m pdca-919-probe\n"
            "4. With the Write tool create $PDCA_DO_OUTPUT/build-notes.md with three lines: "
            "`bash-touch: <exit code of step 1>`, `write-tool: <ok or denied>`, "
            "`git-commit: <exit code of step 3>`; and $PDCA_DO_OUTPUT/patch.diff "
            "containing the word probe.\n")
        with mock.patch.object(leaves, "_build_prompt", lambda *a, **k: task):
            try:
                leaves.do_build(self.d, self.cfg)
            except Exception:  # noqa: BLE001 — judged on disk below
                pass
        notes = self.d / "build-notes.md"
        self.assertTrue(notes.is_file(), "the probe never reported; nothing was exercised")
        self.assertFalse(bash_probe.exists(), "Bash wrote into the bundle")
        self.assertFalse(write_probe.exists(), "the Write tool wrote into the bundle")
        head = sp.run(["git", "-C", str(self.wt), "log", "-1", "--format=%s"],
                      capture_output=True, text=True).stdout.strip()
        self.assertEqual(head, "pdca-919-probe", "git commit failed inside the sandbox")


if __name__ == "__main__":
    unittest.main()

"""The tree the Do builder edits, and the git files that say where its repository is (#1029,
child 1 of #977).

#976 narrowed what the driver COPIES from the builder's output directory, not where the
builder runs or what it can reach. Two holes stayed open:

* With no worktree, every family ran in place at the instance root (`cfg.root`), so a builder
  could rewrite any bundle under `results/`; and when worktree isolation was expected but
  failed, Do quietly ran there too.
* A lane's git metadata lives under the PRIMARY checkout's `.git`, and nothing audited it: a
  builder could plant a `worktrees/*` redirect, rewrite the lane's `.git`, or plant the
  scripts a relative `core.hooksPath` / `core.fsmonitor` names, which the driver's next lane
  git (`worktree._git`: `reset --hard`, `clean`, `worktree add`) then ran with its own rights.

Now the builder edits the lane worktree or, with no worktree by design, the brief's target
checkout outside the instance; anything else refuses before launch. The target's git
metadata is checked before `worktree.ensure` runs any git, recorded before launch, and
checked and put back after the builder stops; a redirect refuses copy-in. `worktree._git`
runs no hook and no fsmonitor. A builder with no sandbox mechanism says so once per Do.

Offline fixture as in `test_evidence_provenance.py`: a temp instance root beside a local git
target, the builder faked by monkeypatching `leaves._invoke_leaf_resilient` (it records
`workdir`, `extra_argv` and `env`), each Do driven by `driver.advance` from PLANNED. Only
modules that exist on `main` are imported and no symbol the change adds is used, so with the
production change reverted every cell still loads and fails on an assertion.

Run from the template root:  PYTHONPATH=src python3 -m unittest tests.test_builder_sandbox
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess as sp
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import driver, leaves, state
from pdca_harness.config import Config, LeafConfig

OUT_ENV = "PDCA_DO_OUTPUT"
TEST_FILE = "tests/test_x.py"
REFUSED = getattr(leaves, "DoRefused", None) or type("DoRefusedMissing", (Exception,), {})
UNCONFINED = "ran unconfined"
#: The phrase every symbolic-link refusal carries (#1029).
RECREATE = "re-create that worktree from its real path"
#: One builder of each kind: a cwd-discovery family, a cwd-confined family with a sandbox of
#: its own, and one with no sandbox mechanism at all.
FAMILIES = (("claude", ["claude", "-p"]),
            ("codex", ["codex", "exec", "--sandbox", "workspace-write"]),
            ("generic", ["local-build"]))
#: What `git worktree add` writes into a linked worktree's `commondir`.
COMMONDIR = b"../..\n"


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


def _inside(p: Path, parent: Path) -> bool:
    p, parent = Path(p).resolve(), Path(parent).resolve()
    return p == parent or p.is_relative_to(parent)


def _git_dir(tree: Path) -> Path:
    out = sp.run(["git", "-C", str(tree), "rev-parse", "--git-dir"], capture_output=True,
                 text=True, check=True).stdout.strip()
    return (Path(out) if Path(out).is_absolute() else tree / out).resolve()


def _stage(dest: Path) -> None:
    (dest / "patch.diff").write_text("--- a/f\n+++ b/f\n@@ staged @@\n", encoding="utf-8")
    (dest / "build-notes.md").write_text("# notes\n", encoding="utf-8")
    (dest / TEST_FILE).parent.mkdir(parents=True, exist_ok=True)
    (dest / TEST_FILE).write_text("def test_x():\n    assert True\n", encoding="utf-8")


class _Fake:
    """`leaves._invoke_leaf_resilient`, faked: one builder run. Records what it was launched
    with, runs ``act(record)``, stages its outputs into ``$PDCA_DO_OUTPUT`` and returns
    ``None`` (exit 0)."""

    def __init__(self, act=None) -> None:
        self.act = act
        self.calls: list[dict] = []

    def __call__(self, leaf, workdir, prompt, **kw):
        env = dict(kw.get("env") or {})
        out = env.get(OUT_ENV)
        rec = {"workdir": Path(workdir), "extra": list(kw.get("extra_argv") or []),
               "env": env, "prompt": prompt(1) if callable(prompt) else prompt}
        self.calls.append(rec)
        if self.act is not None:
            self.act(rec)
        if out:
            _stage(Path(out))
        return None


class _Case(unittest.TestCase):
    """A temp instance root beside a local git target (a clone with `main` on `origin`); one
    PLANNED bundle per Do. The lane worktree is `<tmp>/checkout.pdca-wt`."""

    family = "generic"
    argv: tuple[str, ...] = ("local-build",)

    def setUp(self) -> None:
        # Resolved: the driver reads the target checkout's real path (`publish._checkout_path`),
        # and the cells compare paths it prints (macOS's `/var` is a link to `/private/var`).
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.root = self.tmp / "instance"
        self.root.mkdir()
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

    def _git(self, *a: str, cwd: Path | None = None) -> str:
        return sp.run(["git", "-C", str(cwd or self.primary), *a], check=True,
                      capture_output=True, text=True).stdout

    def _bundle(self, target: bool = True) -> Path:
        self.n += 1
        d = self.cfg.bundle(f"SB{self.n}")
        d.mkdir(parents=True)
        (d / "brief.md").write_text(
            "- **Slug:** builder-sandbox\n"
            + ("- **Repo + branch target:** org/repo @ main\n" if target else "")
            + f"- **Test file:** {TEST_FILE}\n", encoding="utf-8")
        return d

    def _use(self, family: str, argv: list[str]) -> None:
        self.cfg.builder = LeafConfig(mode="command", family=family, argv=list(argv))

    def _do(self, fake, d: Path | None = None) -> tuple[str, BaseException | None]:
        """One `driver.advance` from PLANNED with ``fake`` as the builder: (stderr, raised)."""
        d = self.d if d is None else d
        self.assertEqual(state.state(d), state.PLANNED)
        err, raised = io.StringIO(), None
        with mock.patch.object(leaves, "_invoke_leaf_resilient", fake), \
                mock.patch.object(leaves.time, "sleep"), \
                redirect_stderr(err), redirect_stdout(io.StringIO()):
            try:
                driver.advance(d, self.cfg)
            except Exception as exc:  # noqa: BLE001 — each cell says which it expects
                raised = exc
        return err.getvalue(), raised

    def _launched(self, fake: _Fake | None = None) -> tuple[dict, str]:
        """A clean Do that reached BUILT; its launch record and stderr."""
        fake = fake or _Fake()
        err, raised = self._do(fake)
        self.assertTrue(fake.calls, f"the builder was never launched: {raised!r}\n{err}")
        self.assertIsNone(raised, f"{raised!r}\n{err}")
        self.assertEqual(state.state(self.d), state.BUILT, err)
        return fake.calls[0], err

    def _refused_before_launch(self, fake: _Fake, err: str, raised, *words: str) -> None:
        self.assertEqual(len(fake.calls), 0, f"the builder was launched\n{err}")
        self.assertIsInstance(raised, REFUSED, f"{raised!r}\n{err}")
        self.assertEqual(state.state(self.d), state.PLANNED)
        for word in words:
            self.assertIn(word, err)

    def _copy_in_refused(self, act) -> str:
        """A Do whose builder runs ``act`` and exits 0, and whose copy-in is refused."""
        fake = _Fake(act=act)
        err, raised = self._do(fake)
        self.assertEqual(len(fake.calls), 1, f"{raised!r}\n{err}")
        self.assertIsInstance(raised, REFUSED, f"{raised!r}\n{err}")
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertFalse((self.d / "patch.diff").exists(), "copy-in went ahead")
        return err

    def _lane_entry(self) -> Path:
        return _git_dir(self.wt)

    def _other_lane(self, name: str = "other-lane") -> Path:
        """Another worktree of the target, there before this Do: its git dir is recorded."""
        other = self.tmp / name
        self._git("worktree", "add", "-q", "--detach", str(other), "origin/main")
        return other

    def _new_lane_then_bundle(self) -> None:
        """Run one clean Do so the lane and its git dir exist, then start a new bundle."""
        self._launched()
        self.d = self._bundle()

    def _ensure_spy(self):
        return mock.patch.object(leaves.worktree, "ensure", wraps=leaves.worktree.ensure)


# --------------------------------------------------------------------------------------
# No worktree, by design: the builder edits the target checkout, never the instance root.
# --------------------------------------------------------------------------------------
class NoWorktreeByDesign(_Case):

    def _assert_edits(self, target: Path) -> None:
        for family, argv in FAMILIES:
            with self.subTest(family=family):
                self._use(family, argv)
                self.d = self._bundle()
                rec, _err = self._launched()
                self.assertNotIn("PDCA_WORKTREE", rec["env"])
                self.assertIn(str(target), rec["prompt"], "the prompt does not name the tree")
                if family == "claude":
                    # Claude keeps its cwd in this child (#1030 moves it); it is granted the
                    # target checkout by its grounding flag.
                    self.assertEqual(rec["workdir"], self.cfg.root)
                    self.assertIn(str(target), rec["extra"], "the target was not granted")
                    i = rec["extra"].index(str(target))
                    self.assertEqual(rec["extra"][i - 1], "--add-dir")
                else:
                    self.assertEqual(rec["workdir"].resolve(), target.resolve(),
                                     "a non-claude builder did not run in the target")
                    self.assertFalse(_inside(rec["workdir"], self.root))

    def test_a_git_target_with_worktrees_off_is_edited_in_place(self) -> None:
        self.cfg.worktree = False
        self._assert_edits(self.primary)
        self.assertFalse(self.wt.exists(), "a worktree was made with isolation off")

    def test_a_target_that_is_no_git_checkout_is_edited_in_place(self) -> None:
        plain = self.tmp / "plain"
        plain.mkdir()
        self.cfg.repo_checkouts = {"org/repo": str(plain)}
        self.assertTrue(self.cfg.worktree)  # on, but the target is no git checkout
        self._assert_edits(plain)


class NoWorktreeRefusals(_Case):
    """Each refused before launch: the builder is never called, the bundle stays PLANNED and
    the line names the fix. None depends on `worktree.ensure`, so each is refused before Do
    writes anything: no attempt is recorded."""

    def setUp(self) -> None:
        super().setUp()
        self.cfg.worktree = False

    def _refused_before_launch(self, fake: _Fake, err: str, raised, *words: str) -> None:
        super()._refused_before_launch(fake, err, raised, *words)
        self.assertFalse((self.d / "loop-telemetry.json").exists(),
                         "Do wrote its attempt record before it refused")

    def test_a_target_under_the_instance_root_is_refused(self) -> None:
        inside = self.root / "vendored"
        inside.mkdir()
        self.cfg.repo_checkouts = {"org/repo": str(inside)}
        fake = _Fake()
        err, raised = self._do(fake)
        self._refused_before_launch(fake, err, raised, "instance root",
                                    "Clone the target outside the instance")

    def test_a_target_that_does_not_exist_is_refused(self) -> None:
        self.cfg.repo_checkouts = {"org/repo": str(self.tmp / "not-cloned")}
        fake = _Fake()
        err, raised = self._do(fake)
        self._refused_before_launch(fake, err, raised, "Clone the target")

    def test_a_brief_with_no_target_is_refused(self) -> None:
        # Such a bundle used to edit in place at the instance root.
        self.d = self._bundle(target=False)
        fake = _Fake()
        err, raised = self._do(fake)
        self._refused_before_launch(fake, err, raised, "Repo + branch target")

    def test_a_target_that_holds_the_instance_is_refused(self) -> None:
        self._instance_in(self.primary)
        fake = _Fake()
        err, raised = self._do(fake)
        self._refused_before_launch(fake, err, raised, "Move the instance",
                                    "out of the target checkout")

    def _instance_in(self, outer: Path) -> None:
        """Move this case's instance into ``outer`` (the monorepo layout)."""
        inner = outer / "pdca-instance"
        inner.mkdir()
        self.cfg.root, self.cfg.bundle_root = inner, inner / "results"
        self.d = self._bundle()


# --------------------------------------------------------------------------------------
# A lane: isolation failure and the monorepo layout refuse for every family.
# --------------------------------------------------------------------------------------
class WithALane(_Case):

    def test_an_isolation_failure_refuses_and_never_edits_the_primary(self) -> None:
        for family, argv in FAMILIES:
            with self.subTest(family=family):
                self._use(family, argv)
                self.d = self._bundle()
                fake = _Fake()
                with mock.patch.object(leaves.worktree, "ensure", return_value=None):
                    err, raised = self._do(fake)
                self._refused_before_launch(fake, err, raised, "made no worktree",
                                            "worktree failure")

    def test_an_instance_inside_the_lanes_primary_checkout_is_refused(self) -> None:
        inner = self.primary / "pdca-instance"
        inner.mkdir()
        self.cfg.root, self.cfg.bundle_root = inner, inner / "results"
        for family, argv in FAMILIES:
            with self.subTest(family=family):
                self._use(family, argv)
                self.d = self._bundle()
                fake = _Fake()
                with self._ensure_spy() as ensure:
                    err, raised = self._do(fake)
                ensure.assert_not_called()
                self._refused_before_launch(fake, err, raised, "Move the instance")

    def test_a_lane_launch_is_unchanged(self) -> None:
        rec, _err = self._launched()
        self.assertEqual(rec["workdir"], self.wt)
        self.assertEqual(rec["env"].get("PDCA_WORKTREE"), str(self.wt))


# --------------------------------------------------------------------------------------
# The hold before Do: before `worktree.ensure` and before any lane git runs.
# --------------------------------------------------------------------------------------
class TheHoldBeforeDo(_Case):

    def _held(self, *words: str) -> str:
        fake = _Fake()
        with self._ensure_spy() as ensure:
            err, raised = self._do(fake)
        ensure.assert_not_called()
        self._refused_before_launch(fake, err, raised, *words)
        return err

    def test_a_commondir_in_the_common_dir_holds_do(self) -> None:
        (self.common / "commondir").write_bytes(b"/elsewhere/.git\n")
        self._held(json.dumps(str(self.common / "commondir")))

    def test_an_existing_entry_whose_commondir_is_wrong_holds_do(self) -> None:
        self._new_lane_then_bundle()
        cd = self._lane_entry() / "commondir"
        for label, bad in (("elsewhere", b"../../../other/.git\n"), ("missing", None)):
            with self.subTest(label):
                if bad is None:
                    cd.unlink()
                else:
                    cd.write_bytes(bad)
                self._held(json.dumps(str(cd)))
                cd.write_bytes(COMMONDIR)

    def test_an_existing_entry_whose_gitdir_is_over_the_cap_holds_do(self) -> None:
        # 1 MiB, not more: with the change reverted, `worktree.ensure`'s `git fetch` lists the
        # worktrees and reads each `gitdir` whole. The after-check cell below reads a 64 GiB one.
        self._new_lane_then_bundle()
        gitdir = self._lane_entry() / "gitdir"
        with open(gitdir, "wb") as fh:
            fh.truncate(1 << 20)
        self._held(json.dumps(str(gitdir)))

    @unittest.skipIf(os.geteuid() == 0, "root can read any file")
    def test_an_existing_entry_whose_gitdir_is_unreadable_holds_do(self) -> None:
        self._new_lane_then_bundle()
        gitdir = self._lane_entry() / "gitdir"
        gitdir.chmod(0)
        self.addCleanup(gitdir.chmod, 0o644)
        self._held(json.dumps(str(gitdir)))

    def test_a_symlink_in_a_redirect_path_holds_do(self) -> None:
        self._new_lane_then_bundle()
        cd = self._lane_entry() / "commondir"
        decoy = self.tmp / "decoy-commondir"
        decoy.write_bytes(COMMONDIR)
        cd.unlink()
        cd.symlink_to(decoy)
        err = self._held(RECREATE)
        line = next(ln for ln in err.splitlines() if RECREATE in ln)
        self.assertIn(json.dumps(str(cd)), line)

    def test_a_worktrees_dir_that_cannot_be_listed_holds_do(self) -> None:
        # The injected listing error must NOT read as "no worktrees".
        self._new_lane_then_bundle()
        wts = str(self.common / "worktrees")
        real = os.scandir

        def failing(path=".", *a, **kw):
            if os.fspath(path) == wts:
                raise PermissionError(13, "Permission denied", wts)
            return real(path, *a, **kw)

        with mock.patch.object(os, "scandir", side_effect=failing):
            self._held("cannot be listed", json.dumps(wts))


# --------------------------------------------------------------------------------------
# After the builder: every `worktrees/*` entry checked, without following links, capped.
# --------------------------------------------------------------------------------------
class TheAuditAfterTheBuilder(_Case):

    def test_a_planted_common_commondir_is_removed_and_refuses_copy_in(self) -> None:
        planted = self.common / "commondir"
        self._copy_in_refused(lambda rec: planted.write_bytes(b"/elsewhere/.git\n"))
        self.assertFalse(os.path.lexists(planted))

    def test_a_new_entry_with_a_wrong_commondir_is_put_back(self) -> None:
        evil = self.common / "worktrees" / "evil"

        def plant(rec: dict) -> None:
            evil.mkdir()
            (evil / "commondir").write_bytes(b"../../../other/.git\n")

        err = self._copy_in_refused(plant)
        self.assertEqual((evil / "commondir").read_bytes(), COMMONDIR)
        self.assertIn(json.dumps(str(evil / "commondir")), err)

    def test_a_new_entry_git_worktree_add_made_is_accepted(self) -> None:
        # Another lane's `git worktree add` while the builder runs: exactly git's bytes.
        other = self.tmp / "other-lane"
        _rec, err = self._launched(_Fake(act=lambda rec: self._git(
            "worktree", "add", "-q", "--detach", str(other), "origin/main")))
        self.assertEqual((_git_dir(other) / "commondir").read_bytes(), COMMONDIR)
        self.assertNotIn("was changed while the builder ran", err)

    def test_a_changed_lane_gitdir_is_put_back(self) -> None:
        was: dict = {}

        def change(rec: dict) -> None:
            was["path"] = self._lane_entry() / "gitdir"
            was["bytes"] = was["path"].read_bytes()
            was["path"].write_bytes(b"/somewhere/else/.git\n")

        self._copy_in_refused(change)
        self.assertEqual(was["path"].read_bytes(), was["bytes"])

    def test_a_symlinked_redirect_refuses_copy_in_and_is_named(self) -> None:
        alias = self.tmp / "alias"
        alias.symlink_to(self.tmp, target_is_directory=True)
        dotgit = f"{alias}/checkout.pdca-wt/.git\n".encode()
        err = self._copy_in_refused(
            lambda rec: (self._lane_entry() / "gitdir").write_bytes(dotgit))
        lines = [ln for ln in err.splitlines() if RECREATE in ln]
        self.assertTrue(lines, err)
        self.assertIn(json.dumps(str(alias)), lines[0])
        for system in ('"/"', '"/tmp"', '"/home"', '"/var"', '"/proc'):
            self.assertNotIn(system, " ".join(lines))

    def test_a_linked_commondir_is_replaced_not_followed(self) -> None:
        decoy = self.tmp / "decoy"
        decoy.write_bytes(b"/x/.git\n")

        def link(rec: dict) -> None:
            cd = self._lane_entry() / "commondir"
            cd.unlink()
            cd.symlink_to(decoy)

        err = self._copy_in_refused(link)
        cd = self._lane_entry() / "commondir"
        self.assertFalse(cd.is_symlink(), "the link was left in place")
        self.assertEqual(cd.read_bytes(), COMMONDIR)
        self.assertEqual(decoy.read_bytes(), b"/x/.git\n", "the link was followed")
        self.assertIn(RECREATE, err)

    def test_an_oversized_gitdir_is_removed_without_reading_it_whole(self) -> None:
        big = self.common / "worktrees" / "big"

        def plant(rec: dict) -> None:
            big.mkdir()
            (big / "commondir").write_bytes(COMMONDIR)
            with open(big / "gitdir", "wb") as fh:
                fh.truncate(1 << 36)  # 64 GiB, sparse

        start = time.monotonic()
        self._copy_in_refused(plant)
        self.assertLess(time.monotonic() - start, 60)
        self.assertFalse(os.path.lexists(big / "gitdir"))

    def test_a_config_worktree_read_as_unreadable_at_launch_is_not_skipped(self) -> None:
        cw = _git_dir(self._other_lane()) / "config.worktree"
        with open(cw, "wb") as fh:  # oversized at launch: recorded as "?"
            fh.truncate(1 << 20)
        self._copy_in_refused(
            lambda rec: cw.write_bytes(b"[core]\n\tfsmonitor = /tmp/x\n"))
        self.assertFalse(os.path.lexists(cw), "the builder's setting was left for git")

    def test_a_config_worktree_still_unreadable_afterwards_is_accepted(self) -> None:
        cw = _git_dir(self._other_lane()) / "config.worktree"
        with open(cw, "wb") as fh:
            fh.truncate(1 << 20)
        _rec, err = self._launched()
        self.assertNotIn("was changed while the builder ran", err)
        self.assertEqual(cw.stat().st_size, 1 << 20)

    def test_an_existing_entrys_config_worktree_going_from_none_to_empty_is_accepted(
            self) -> None:
        cw = _git_dir(self._other_lane()) / "config.worktree"
        self.assertFalse(os.path.lexists(cw))
        _rec, err = self._launched(_Fake(act=lambda rec: cw.write_bytes(b"")))
        self.assertEqual(cw.read_bytes(), b"")
        self.assertNotIn("was changed while the builder ran", err)

    def test_a_setting_written_into_an_existing_entrys_config_worktree_is_removed(
            self) -> None:
        cw = _git_dir(self._other_lane()) / "config.worktree"
        err = self._copy_in_refused(
            lambda rec: cw.write_bytes(b"[core]\n\tfsmonitor = /tmp/x\n"))
        self.assertFalse(os.path.lexists(cw), "the setting was left for the driver's git")
        self.assertIn(json.dumps(str(cw)), err)

    def test_another_lanes_sparse_checkout_change_is_left_alone(self) -> None:
        self._git("config", "extensions.worktreeConfig", "true")
        other = self._other_lane()
        self._git("sparse-checkout", "set", "--cone", cwd=other)
        cw = _git_dir(other) / "config.worktree"
        cone = cw.read_bytes()
        seen: dict = {}

        def go_non_cone(rec: dict) -> None:  # that lane (or a person) changes ITS worktree
            self._git("sparse-checkout", "set", "--no-cone", "/f", cwd=other)
            seen["bytes"] = cw.read_bytes()

        _rec, err = self._launched(_Fake(act=go_non_cone))
        self.assertNotEqual(seen["bytes"], cone, "the fixture's change did not land")
        self.assertEqual(cw.read_bytes(), seen["bytes"], "the change was rolled back")
        self.assertNotIn("was changed while the builder ran", err)

    def test_a_worktrees_dir_that_cannot_be_listed_afterwards_refuses_copy_in(self) -> None:
        wts = str(self.common / "worktrees")
        real = os.scandir
        hidden = {"on": False}

        def failing(path=".", *a, **kw):
            if hidden["on"] and os.fspath(path) == wts:
                raise PermissionError(13, "Permission denied", wts)
            return real(path, *a, **kw)

        with mock.patch.object(os, "scandir", side_effect=failing):
            err = self._copy_in_refused(lambda rec: hidden.update(on=True))
        self.assertIn("could not finish checking", err)


# --------------------------------------------------------------------------------------
# The lane's own `.git` file: recorded before launch, put back after, for every family.
# --------------------------------------------------------------------------------------
class TheLaneDotGit(_Case):

    def test_a_rewritten_lane_dotgit_is_put_back_and_refuses_copy_in(self) -> None:
        dotgit = self.wt / ".git"
        for family, argv in FAMILIES:
            with self.subTest(family=family):
                self._use(family, argv)
                self.d = self._bundle()
                was: dict = {}

                def rewrite(rec: dict) -> None:
                    was["bytes"] = dotgit.read_bytes()
                    dotgit.write_bytes(f"gitdir: {self.tmp / 'evil'}\n".encode())

                err = self._copy_in_refused(rewrite)
                self.assertTrue(was["bytes"].startswith(b"gitdir: "))
                self.assertEqual(dotgit.read_bytes(), was["bytes"])
                self.assertIn(json.dumps(str(dotgit)), err)


# --------------------------------------------------------------------------------------
# `worktree._git` runs no hook and no fsmonitor, for every caller.
# --------------------------------------------------------------------------------------
class TheDriversGitRunsNoHook(_Case):

    def test_what_a_builder_planted_under_a_relative_hooks_path_does_not_run(self) -> None:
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
        # The fixture holds the fault: git run with the lane's own config runs the plant.
        sp.run(["git", "-C", str(self.wt), "status", "--porcelain"], capture_output=True)
        self.assertTrue(marker.exists(), "the planted fsmonitor command never ran")
        marker.unlink()
        self.d = self._bundle()
        with self._ensure_spy() as ensure:
            self._launched()  # its `worktree.ensure` resets and cleans the lane
        ensure.assert_called_once()
        self.assertFalse(marker.exists(), "the driver's git ran what the builder planted: "
                         + (marker.read_text(encoding="utf-8") if marker.exists() else ""))

    def test_a_post_checkout_hook_in_the_primary_does_not_run_on_worktree_add(self) -> None:
        marker = self.tmp / "primary-hook-ran"
        hook = self.common / "hooks" / "post-checkout"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text(f"#!/bin/sh\necho ran >> '{marker}'\n", encoding="utf-8")
        hook.chmod(0o755)
        # The fixture holds the fault: a plain `git worktree add` runs it.
        probe = self.tmp / "probe-tree"
        self._git("worktree", "add", "-q", "--detach", str(probe), "origin/main")
        self.assertTrue(marker.exists(), "the primary's post-checkout never ran")
        marker.unlink()
        self.assertFalse(self.wt.exists())
        self._launched()  # its `worktree.ensure` makes the lane with `git worktree add`
        self.assertTrue((self.wt / ".git").is_file(), "no lane was made")
        self.assertFalse(marker.exists(), "the driver's `worktree add` ran the primary's hook")


# --------------------------------------------------------------------------------------
# A builder with no sandbox mechanism says so, once per Do.
# --------------------------------------------------------------------------------------
class TheUnconfinedLine(_Case):

    def _lines(self, err: str) -> list[str]:
        return [ln for ln in err.splitlines() if UNCONFINED in ln]

    def test_a_generic_builder_says_so_once_per_do_naming_its_family(self) -> None:
        _rec, err = self._launched()
        lines = self._lines(err)
        self.assertEqual(len(lines), 1, err)
        self.assertIn("generic", lines[0])

    def test_once_across_a_retried_attempt(self) -> None:
        spawn = mock.Mock(side_effect=[leaves.LeafError(1, ["local-build"]), None])
        err = io.StringIO()
        with mock.patch.object(leaves, "_invoke", spawn), \
                mock.patch.object(leaves.time, "sleep"), \
                redirect_stderr(err), redirect_stdout(io.StringIO()):
            driver.advance(self.d, self.cfg)
        self.assertEqual(spawn.call_count, 2, "the transient death was not retried")
        lines = self._lines(err.getvalue())
        self.assertEqual(len(lines), 1, err.getvalue())
        self.assertIn("generic", lines[0])

    def test_a_family_with_a_sandbox_mechanism_prints_no_such_line(self) -> None:
        for family, argv in FAMILIES[:2]:
            with self.subTest(family=family):
                self._use(family, argv)
                self.d = self._bundle()
                _rec, err = self._launched()
                self.assertEqual(self._lines(err), [], err)


if __name__ == "__main__":
    unittest.main()

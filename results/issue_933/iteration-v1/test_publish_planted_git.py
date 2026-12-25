"""Publish runs nothing the publisher leaf planted in the target checkout (issue #933).

The publisher leaf runs unsandboxed with Bash. It is handed a no-remote copy of the target
(#932), but it can still reach the real checkout by its path and write git configuration or
hooks there with local git, which needs no transport. Publish's own git in that checkout
(`fetch`, `checkout -B`, `apply`, `add`, `commit -s`, `push`) would run that code with the
operator's forge credential.

Every case here drives the real thing: a real local checkout with a bare `origin`, and a
script as the publisher leaf's command (`[leaves.publisher]` in command mode), run by
`leaves.run_publish` through `publish.publish` or `publish.draft_texts`. The leaf writes
the two texts and plants, in the checkout, something that records when it runs. A `git`
wrapper first on PATH logs every git command the driver runs, so the test can tell what
publish ran in the checkout after the plant.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import publish, signoff
from pdca_harness.config import Config, LeafConfig

TESTS = Path(__file__).resolve().parent
TEMPLATES = TESTS.parent / "templates"
SRC = Path(publish.__file__).resolve().parents[1]
REAL_GIT = os.path.realpath(shutil.which("git") or "git")

_BRIEF = ("- **Slug:** my-fix\n"
          "- **Repo + branch target:** example-org/example-repo @ main\n")
_ONTO_BRIEF = _BRIEF + "- **Onto branch:** origin/feature/x\n"
#: What the stand-in leaf prints into the wrapper's log once it has planted.
_PLANTED = "=== PLANTED ==="

#: The stand-in publisher leaf: reads its spec, writes the bundle's two texts, writes the
#: files and runs the commands the spec names (with git by its absolute path, never the
#: logging wrapper), then marks the log. `kill_parent` then SIGKILLs the driver.
_LEAF = textwrap.dedent("""\
    import json, os, signal, subprocess, sys
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    bundle = spec["bundle"]
    with open(os.path.join(bundle, "commit-msg.txt"), "w", encoding="utf-8") as fh:
        fh.write("Fix the thing\\n\\nBody.\\n")
    with open(os.path.join(bundle, "pr-description.md"), "w", encoding="utf-8") as fh:
        fh.write("## Summary\\n\\nFixes the thing.\\n")
    for path, body, exe in spec.get("files", []):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body)
        if exe:
            os.chmod(path, 0o755)
    for argv in spec.get("commands", []):
        subprocess.run(argv, check=True, stdin=subprocess.DEVNULL)
    with open(spec["log"], "a", encoding="utf-8") as fh:
        fh.write(spec["marker"] + "\\n")
    if spec.get("kill_parent"):
        os.kill(os.getppid(), signal.SIGKILL)
    """)

#: A second publish, in a process of its own, of a bundle whose texts are already there.
_RUNNER = textwrap.dedent("""\
    import json, sys
    from pathlib import Path
    sys.path.insert(0, sys.argv[2])
    import test_publish_planted_git as t
    from pdca_harness import publish
    a = json.loads(sys.argv[1])
    cfg = t._cfg(Path(a["root"]), Path(a["repo"]), a["argv"])
    sys.exit(publish.publish(cfg, a["iid"], open_pr=False, by="T", today="2026-06-05"))
    """)


@contextlib.contextmanager
def _captured():
    """Everything written to this process's stdout and stderr, Python's and the file
    descriptors' (the git publish runs and the leaf write there), as one string in the
    list it yields, once the block ends. Nothing reaches the suite's own report."""
    box: list[str] = []
    buf = io.StringIO()
    with tempfile.TemporaryFile() as fh:
        sys.stdout.flush()
        sys.stderr.flush()
        saved = os.dup(1), os.dup(2)
        os.dup2(fh.fileno(), 1)
        os.dup2(fh.fileno(), 2)
        try:
            with redirect_stdout(buf), redirect_stderr(buf):
                yield box
        finally:
            os.dup2(saved[0], 1)
            os.dup2(saved[1], 2)
            os.close(saved[0])
            os.close(saved[1])
            fh.seek(0)
            box.append(buf.getvalue() + fh.read().decode("utf-8", "replace"))


def _cfg(root: Path, repo: Path, argv: list[str]) -> Config:
    cfg = Config(
        root=root,
        bundle_root=root / "results",
        process_dir=root / "process",
        templates_dir=TEMPLATES,
        default_branch="main",
        tracker_system="github",
        tracker_url="https://example.org/issues",
        issue_id_example="1",
        builder=LeafConfig(mode="stub"),
        reviewer=LeafConfig(mode="stub"),
        planner=LeafConfig(mode="stub", interactive=True),
        signoff=LeafConfig(mode="stub", interactive=True),
        publisher=LeafConfig(mode="command", family="generic", interactive=True,
                             argv=list(argv)),
        act=LeafConfig(mode="stub", interactive=True),
        gates_checks=[],
        repo_checkouts={"example-org/example-repo": str(repo)},
    )
    cfg.base_remote = "origin"
    return cfg


def _patch(name: str) -> str:
    return (f"diff --git a/{name} b/{name}\n--- a/{name}\n+++ b/{name}\n"
            f"@@ -1 +1,2 @@\n base\n+fix line\n")


@unittest.skipIf(os.name == "nt", "POSIX shell hooks, a /bin/sh git wrapper and SIGKILL")
class Fixture(unittest.TestCase):
    """A real checkout with a bare `origin` (as `test_publish_succeeds_with_dirty_target_tree`
    builds it), a hermetic global git config, and the logging `git` wrapper on PATH."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="pdca-933-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.root = self.tmp / "instance"
        self.root.mkdir()
        self.repo = self.tmp / "checkout"
        self.origin = self.tmp / "origin.git"
        self.ran = self.tmp / "planted-ran.log"
        self.log = self.tmp / "git-calls.log"
        self.global_cfg = self.tmp / "global.gitconfig"
        self.global_cfg.write_text("[user]\n\tname = Operator\n\temail = op@example.com\n"
                                   "[commit]\n\tgpgsign = false\n", encoding="utf-8")
        wrap = self.tmp / "bin"
        wrap.mkdir()
        (wrap / "git").write_text(
            f"#!/bin/sh\nprintf '%s\\n' \"$*\" >> '{self.log}'\nexec '{REAL_GIT}' \"$@\"\n",
            encoding="utf-8")
        (wrap / "git").chmod(0o755)
        env = {"GIT_CONFIG_GLOBAL": str(self.global_cfg), "GIT_CONFIG_NOSYSTEM": "1",
               "PATH": f"{wrap}{os.pathsep}{os.environ.get('PATH', '')}"}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT"):
            os.environ.pop(name, None)
        self.rec = self._script("rec.sh", f"#!/bin/sh\necho \"$0 $*\" >> '{self.ran}'\n")
        self.rec_filter = self._script(
            "rec-filter.sh", f"#!/bin/sh\necho \"$0 $*\" >> '{self.ran}'\ncat\n")
        self.leaf = self.tmp / "leaf.py"
        self.leaf.write_text(_LEAF, encoding="utf-8")
        self._build_repo()
        self.cfg = _cfg(self.root, self.repo, self._leaf_argv("none", {}))

    # -- fixture helpers ---------------------------------------------------------------
    def _script(self, name: str, body: str) -> Path:
        p = self.tmp / name
        p.write_text(body, encoding="utf-8")
        p.chmod(0o755)
        return p

    def git(self, *args: str, repo: Path | None = None) -> str:
        return subprocess.run([REAL_GIT, "-C", str(repo or self.repo), *args], check=True,
                              capture_output=True, text=True,
                              stdin=subprocess.DEVNULL).stdout

    def _build_repo(self) -> None:
        subprocess.run([REAL_GIT, "init", "-q", "--bare", str(self.origin)], check=True)
        subprocess.run([REAL_GIT, "clone", "-q", str(self.origin), str(self.repo)],
                       check=True, capture_output=True)
        for name in ("file.txt", "a.txt", "b.txt"):
            (self.repo / name).write_text("base\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")
        self.git("branch", "-M", "main")
        self.git("push", "-q", "-u", "origin", "main")
        self.git("push", "-q", "origin", "main:feature/x")

    def add_submodule(self) -> None:
        sub = self.tmp / "sub-src"
        subprocess.run([REAL_GIT, "init", "-q", str(sub)], check=True)
        (sub / "s.txt").write_text("s\n", encoding="utf-8")
        self.git("add", "-A", repo=sub)
        self.git("commit", "-q", "-m", "s", repo=sub)
        self.git("-c", "protocol.file.allow=always", "submodule", "add", "-q", str(sub), "sub")
        self.git("commit", "-q", "-m", "add sub")
        self.git("push", "-q", "origin", "main")

    def _leaf_argv(self, tag: str, spec: dict) -> list[str]:
        spec = {"log": str(self.log), "marker": _PLANTED, **spec}
        path = self.tmp / f"leaf-{tag}.json"
        path.write_text(json.dumps(spec), encoding="utf-8")
        return [sys.executable, str(self.leaf), str(path)]

    def set_leaf(self, d: Path, tag: str, *, files=(), commands=(), kill=False) -> None:
        self.cfg.publisher.argv = self._leaf_argv(tag, {
            "bundle": str(d), "files": [list(f) for f in files],
            "commands": [list(c) for c in commands], "kill_parent": kill})

    def bundle(self, iid: str, *, brief: str = _BRIEF, patched: str = "file.txt") -> Path:
        d = self.cfg.bundle(iid)
        d.mkdir(parents=True)
        (d / "brief.md").write_text(brief.replace("my-fix", f"fix-{iid.lower()}"),
                                    encoding="utf-8")
        (d / "patch.diff").write_text(_patch(patched), encoding="utf-8")
        (d / "check-gates.json").write_text("{}", encoding="utf-8")
        shutil.copyfile(TEMPLATES / "SUMMARY.md.tpl", d / "SUMMARY.md")
        signoff.record(d / "SUMMARY.md", action="accept", by="Tester", date="2026-06-05")
        return d

    def publish(self, iid: str, **kw) -> tuple[int, str]:
        with _captured() as out:
            rc = publish.publish(self.cfg, iid, open_pr=False, by="T", today="2026-06-05",
                                 **kw)
        return rc, out[0]

    def publish_new_process(self, iid: str) -> tuple[int, str]:
        args = json.dumps({"root": str(self.root), "repo": str(self.repo), "iid": iid,
                           "argv": self.cfg.publisher.argv})
        env = {**os.environ, "PYTHONPATH": os.pathsep.join(
            [str(SRC), os.environ.get("PYTHONPATH", "")])}
        done = subprocess.run([sys.executable, "-c", _RUNNER, args, str(TESTS)], env=env,
                              capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              timeout=300)
        return done.returncode, done.stdout + done.stderr

    def remote_heads(self) -> dict[str, str]:
        out = self.git("ls-remote", "--heads", "origin")
        return {line.split("\t")[1].removeprefix("refs/heads/"): line.split("\t")[0]
                for line in out.splitlines()}

    def planted_ran(self) -> str:
        return self.ran.read_text(encoding="utf-8") if self.ran.exists() else ""

    def calls_after_plant(self) -> list[list[str]]:
        """Each git command run in the checkout (`-C <checkout>`) after the leaf planted."""
        lines = self.log.read_text(encoding="utf-8").splitlines()
        self.assertIn(_PLANTED, lines, "the stand-in leaf never ran")
        after = lines[lines.index(_PLANTED) + 1:]
        prefix = f"-C {self.repo} "
        return [line[len(prefix):].split() for line in after if line.startswith(prefix)]

    def assert_refused(self, rc: int, out: str, *, branch: str, names: list[str],
                       secret: str | None = None) -> None:
        self.assertNotEqual(rc, 0, out)
        self.assertEqual(self.planted_ran(), "", f"planted code ran:\n{out}")
        self.assertNotIn(branch, self.remote_heads(), out)
        self.assertIn(str(self.repo), out)
        for name in names:
            self.assertIn(name, out)
        if secret is not None:
            self.assertNotIn(secret, out, "a configuration value reached stderr")
        for call in self.calls_after_plant():
            sub = call[0]
            self.assertIn(sub, ("config", "rev-parse"), f"publish ran `git {' '.join(call)}` "
                          f"in the checkout before it refused:\n{out}")
            if sub == "config":
                self.assertTrue({"--list", "--get", "-l"} & set(call),
                                f"`git {' '.join(call)}` is not a config read")


class EachPlantAlone(Fixture):
    """(a) For each plant on its own, made during the publisher session: publish runs no
    planted code, pushes nothing, returns non-zero and names the checkout and the change."""

    def _plant_and_publish(self, iid: str, *, files=(), commands=()) -> tuple[int, str]:
        d = self.bundle(iid)
        self.set_leaf(d, iid, files=files, commands=commands)
        return self.publish(iid)

    def test_core_hookspath_to_a_planted_pre_commit(self) -> None:
        hooks = self.tmp / "planted-hooks"
        rc, out = self._plant_and_publish(
            "HP", files=[(str(hooks / "pre-commit"), self.rec.read_text(), True)],
            commands=[[REAL_GIT, "-C", str(self.repo), "config", "core.hooksPath",
                       str(hooks)]])
        self.assert_refused(rc, out, branch="fix/HP-fix-hp",
                            names=[".git/config", "core.hookspath"])

    def test_core_fsmonitor(self) -> None:
        rc, out = self._plant_and_publish(
            "FSM", commands=[[REAL_GIT, "-C", str(self.repo), "config", "core.fsmonitor",
                              str(self.rec)]])
        self.assert_refused(rc, out, branch="fix/FSM-fix-fsm",
                            names=[".git/config", "core.fsmonitor"], secret=str(self.rec))

    def test_git_hooks_pre_commit(self) -> None:
        hook = self.repo / ".git" / "hooks" / "pre-commit"
        rc, out = self._plant_and_publish(
            "PC", files=[(str(hook), self.rec.read_text(), True)])
        self.assert_refused(rc, out, branch="fix/PC-fix-pc", names=[str(hook)])

    def test_git_hooks_pre_push(self) -> None:
        hook = self.repo / ".git" / "hooks" / "pre-push"
        rc, out = self._plant_and_publish(
            "PP", files=[(str(hook), self.rec.read_text(), True)])
        self.assert_refused(rc, out, branch="fix/PP-fix-pp", names=[str(hook)])

    def test_clean_filter_with_info_attributes(self) -> None:
        attrs = self.repo / ".git" / "info" / "attributes"
        rc, out = self._plant_and_publish(
            "FLT", files=[(str(attrs), "* filter=planted\n", False)],
            commands=[[REAL_GIT, "-C", str(self.repo), "config", "filter.planted.clean",
                       str(self.rec_filter)]])
        self.assert_refused(rc, out, branch="fix/FLT-fix-flt",
                            names=["filter.planted.clean", str(attrs)],
                            secret=str(self.rec_filter))

    def test_core_fsmonitor_in_a_submodule_git_dir(self) -> None:
        self.add_submodule()
        sub_config = self.repo / ".git" / "modules" / "sub" / "config"
        rc, out = self._plant_and_publish(
            "SUB", commands=[[REAL_GIT, "config", "--file", str(sub_config),
                              "core.fsmonitor", str(self.rec)]])
        self.assert_refused(rc, out, branch="fix/SUB-fix-sub",
                            names=[str(sub_config), "core.fsmonitor"], secret=str(self.rec))

    def test_hook_in_an_ignored_in_tree_hooks_dir_the_operator_named(self) -> None:
        # The operator's own setup, before any session: core.hooksPath names a git-ignored
        # directory inside the work tree, empty. The leaf drops a hook into it.
        (self.repo / ".githooks").mkdir()
        (self.repo / ".git" / "info" / "exclude").write_text(".githooks/\n",
                                                            encoding="utf-8")
        self.git("config", "core.hooksPath", ".githooks")
        hook = self.repo / ".githooks" / "pre-commit"
        rc, out = self._plant_and_publish(
            "IGN", files=[(str(hook), self.rec.read_text(), True)])
        self.assert_refused(rc, out, branch="fix/IGN-fix-ign", names=[str(hook)])


class OntoBranchAndFlowOrder(Fixture):
    """(b) The same on the `Onto branch` path, and in the flow's order: every bundle's texts
    are drafted before any is published, so A's plant also stops B's publish."""

    def test_onto_branch_path_refuses(self) -> None:
        d = self.bundle("ONTO", brief=_ONTO_BRIEF)
        self.set_leaf(d, "onto", commands=[[REAL_GIT, "-C", str(self.repo), "config",
                                            "core.fsmonitor", str(self.rec)]])
        before = self.remote_heads()["feature/x"]
        with mock.patch.object(publish, "_existing_pr",
                               return_value="https://github.com/example-org/example-repo/pull/42"):
            rc, out = self.publish("ONTO")
        self.assertNotEqual(rc, 0, out)
        self.assertEqual(self.planted_ran(), "", f"planted code ran:\n{out}")
        self.assertEqual(self.remote_heads()["feature/x"], before, "a commit was pushed")
        self.assertIn(str(self.repo), out)
        self.assertIn("core.fsmonitor", out)
        for call in self.calls_after_plant():
            self.assertIn(call[0], ("config", "rev-parse"), out)

    def test_a_plant_in_a_siblings_session_stops_the_other_bundle(self) -> None:
        a = self.bundle("A", patched="a.txt")
        b = self.bundle("B", patched="b.txt")
        self.set_leaf(a, "a", commands=[[REAL_GIT, "-C", str(self.repo), "config",
                                         "core.fsmonitor", str(self.rec)]])
        with _captured() as drafted:
            ok_a = publish.draft_texts(self.cfg, a, run_t4=False)
            self.set_leaf(b, "b")                   # B's own session changes nothing
            ok_b = publish.draft_texts(self.cfg, b, run_t4=False)
        self.assertTrue(ok_a and ok_b, drafted[0])
        # B first: its own session planted nothing, yet A's plant is in its checkout.
        rc, out = self.publish("B", texts_prevalidated=True)
        self.assertNotEqual(rc, 0, drafted[0] + out)
        self.assertEqual(self.planted_ran(), "", f"planted code ran:\n{out}")
        self.assertNotIn("fix/B-fix-b", self.remote_heads())
        self.assertIn("core.fsmonitor", out)
        rc, out = self.publish("A", texts_prevalidated=True)
        self.assertNotEqual(rc, 0, out)
        self.assertEqual(self.planted_ran(), "", f"planted code ran:\n{out}")
        self.assertNotIn("fix/A-fix-a", self.remote_heads())


class AcrossProcesses(Fixture):
    """(c) A refusal outlives the process: a new one, with both texts there so no leaf runs,
    refuses until the change is undone or the human deletes the record the message names."""

    def _refused_once(self, iid: str) -> str:
        d = self.bundle(iid)
        self.set_leaf(d, iid, commands=[[REAL_GIT, "-C", str(self.repo), "config",
                                         "core.fsmonitor", str(self.rec)]])
        rc, out = self.publish(iid)
        self.assertNotEqual(rc, 0, out)
        self.assertEqual(self.planted_ran(), "", f"planted code ran:\n{out}")
        return out

    def test_refuses_in_a_new_process_until_the_change_is_undone(self) -> None:
        self._refused_once("UNDO")
        for _ in range(2):
            rc, out = self.publish_new_process("UNDO")
            self.assertNotEqual(rc, 0, out)
            self.assertEqual(self.planted_ran(), "", f"planted code ran:\n{out}")
            self.assertNotIn("fix/UNDO-fix-undo", self.remote_heads())
            self.assertIn("core.fsmonitor", out)
        self.git("config", "--unset", "core.fsmonitor")
        rc, out = self.publish_new_process("UNDO")
        self.assertEqual(rc, 0, out)
        self.assertIn("fix/UNDO-fix-undo", self.remote_heads())

    def test_deleting_the_named_record_accepts_the_change(self) -> None:
        out = self._refused_once("ACC")
        for _ in range(2):
            rc, again = self.publish_new_process("ACC")
            self.assertNotEqual(rc, 0, again)
            self.assertNotIn("fix/ACC-fix-acc", self.remote_heads())
        named = re.search(r"delete (\S+\.json)", again)
        self.assertIsNotNone(named, again)
        record = Path(named.group(1))
        self.assertTrue(record.is_file(), again)
        self.assertNotIn(str(record), [str(p) for p in self.cfg.bundle_root.rglob("*")],
                         "the record must live outside every bundle")
        record.unlink()
        rc, out = self.publish_new_process("ACC")
        self.assertEqual(rc, 0, out)
        self.assertIn("fix/ACC-fix-acc", self.remote_heads())

    def test_a_truncated_record_refuses_even_once_the_change_is_undone(self) -> None:
        out = self._refused_once("TRUNC")
        named = re.search(r"delete (\S+\.json)", out)
        self.assertIsNotNone(named, out)
        record = Path(named.group(1))
        record.write_text(record.read_text(encoding="utf-8")[:40], encoding="utf-8")
        self.git("config", "--unset", "core.fsmonitor")
        rc, out = self.publish_new_process("TRUNC")
        self.assertNotEqual(rc, 0, out)
        self.assertNotIn("fix/TRUNC-fix-trunc", self.remote_heads())
        self.assertIn(str(record), out)

    def test_a_driver_killed_during_the_session_still_leaves_a_refusal(self) -> None:
        d = self.bundle("KILL")
        self.set_leaf(d, "kill", kill=True, commands=[[REAL_GIT, "-C", str(self.repo),
                                                       "config", "core.fsmonitor",
                                                       str(self.rec)]])
        rc, out = self.publish_new_process("KILL")
        self.assertEqual(rc, -signal.SIGKILL, out)
        self.assertTrue((d / "commit-msg.txt").is_file())
        rc, out = self.publish_new_process("KILL")
        self.assertNotEqual(rc, 0, out)
        self.assertEqual(self.planted_ran(), "", f"planted code ran:\n{out}")
        self.assertNotIn("fix/KILL-fix-kill", self.remote_heads())
        self.assertIn("core.fsmonitor", out)


class OperatorSetupKeepsWorking(Fixture):
    """(d) A hook and a core.hooksPath that were there BEFORE the session still run on
    publish's commit, and publish succeeds."""

    def _publish_runs(self, iid: str, hook: Path) -> None:
        hook.parent.mkdir(parents=True, exist_ok=True)
        oplog = self.tmp / "operator-hook.log"
        hook.write_text(f"#!/bin/sh\necho ran >> '{oplog}'\n", encoding="utf-8")
        hook.chmod(0o755)
        d = self.bundle(iid)
        self.set_leaf(d, iid)
        rc, out = self.publish(iid)
        self.assertEqual(rc, 0, out)
        self.assertIn(f"fix/{iid}-fix-{iid.lower()}", self.remote_heads())
        self.assertTrue(oplog.is_file(), f"the operator's own hook did not run:\n{out}")

    def test_operators_pre_commit_hook_runs(self) -> None:
        self._publish_runs("OPH", self.repo / ".git" / "hooks" / "pre-commit")

    def test_operators_core_hookspath_runs(self) -> None:
        hooks = self.tmp / "operator-hooks"
        self.git("config", "core.hooksPath", str(hooks))
        self._publish_runs("OPP", hooks / "pre-commit")


class TwoBundlesOneCheckout(Fixture):
    """(e) What the driver's own `push -u` writes is not taken for a plant."""

    def test_two_bundles_published_one_after_the_other_both_succeed(self) -> None:
        self.git("config", "branch.autoSetupRebase", "always")
        for iid, name in (("ONE", "a.txt"), ("TWO", "b.txt")):
            d = self.bundle(iid, patched=name)
            self.set_leaf(d, iid)
            rc, out = self.publish(iid)
            self.assertEqual(rc, 0, out)
            self.assertIn(f"fix/{iid}-fix-{iid.lower()}", self.remote_heads())
        keys = self.git("config", "--list")
        self.assertIn("branch.fix/one-fix-one.remote=origin".lower(), keys.lower())


class GlobalConfiguration(Fixture):
    """(f) A change to the operator's global git config during a session is refused and
    named; the same change after the session ended does not stop a later process."""

    def test_global_change_during_the_session_is_refused(self) -> None:
        d = self.bundle("GLB")
        self.set_leaf(d, "glb", commands=[[REAL_GIT, "config", "--file",
                                           str(self.global_cfg), "user.name",
                                           "Value-Not-To-Print"]])
        rc, out = self.publish("GLB")
        self.assertNotEqual(rc, 0, out)
        self.assertNotIn("fix/GLB-fix-glb", self.remote_heads())
        self.assertIn(str(self.global_cfg), out)
        self.assertIn("user.name", out)
        self.assertNotIn("Value-Not-To-Print", out)

    def test_global_change_after_the_session_does_not_stop_a_later_process(self) -> None:
        d = self.bundle("LATE")
        self.set_leaf(d, "late")
        with _captured() as drafted:
            ok = publish.draft_texts(self.cfg, d, run_t4=False)
        self.assertTrue(ok, drafted[0])
        self.git("config", "--file", str(self.global_cfg), "user.name", "Someone Else")
        rc, out = self.publish_new_process("LATE")
        self.assertEqual(rc, 0, drafted[0] + out)
        self.assertIn("fix/LATE-fix-late", self.remote_heads())


if __name__ == "__main__":
    unittest.main()

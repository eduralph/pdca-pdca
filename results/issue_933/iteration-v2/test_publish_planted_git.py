"""Publish runs nothing that came into the target checkout's git while a publisher leaf was
at work (issue #933).

The publisher leaf runs unsandboxed with Bash. It is handed a copy of the target with no
remote (#932), but it can reach the checkout itself by its path, and write git configuration
or hooks there with plain local git. Publish's own git in that checkout (`fetch`,
`checkout -B`, `apply`, `add`, `commit -s`, `push`) would then run that code with the
operator's forge credential.

Every case drives the real thing: a real checkout with a bare `origin`, and the driver in a
process of its own, as each `pdca` command is. The driver starts the publisher leaf itself
(`[leaves.publisher]` in command mode); a script stands in for the model there. It writes the
two texts and then does to the checkout what the case says. What it plants records when it
runs. A `git` wrapper first on PATH logs each git command the driver runs.

Nothing here imports the module the fix adds at load time, so with the fix reverted these
cases still load, and fail on their assertions.
    cd template && PYTHONPATH=src python3 -m unittest tests.test_publish_planted_git
"""

from __future__ import annotations

import importlib.util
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
import time
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from typing import NamedTuple
from unittest import mock

from pdca_harness import publish, signoff, state
from pdca_harness.config import Config, LeafConfig

TESTS = Path(__file__).resolve().parent
TEMPLATES = TESTS.parent / "templates"
SRC = Path(publish.__file__).resolve().parents[1]
GIT = shutil.which("git") or "git"
ROOT = hasattr(os, "geteuid") and os.geteuid() == 0

#: The render's ignore rules, as the template ships them or as an instance has them.
IGNORE = next((p for p in (TEMPLATES.parent / n for n in (".gitignore.jinja", ".gitignore"))
               if p.is_file()), None)

TARGET = "example-org/example-repo"
OTHER = "example-org/other-repo"
#: What the leaf writes into the wrapper's log once it has done what the case says.
_PLANTED = "=== the leaf is done ==="

#: The script in the publisher leaf's place. Its prompt names the bundle, as the real leaf's
#: does. It writes the two texts, does what `leaf-<id>.json` says if there is one (writes
#: files, runs commands, with git by its own path and never the logging wrapper), marks the
#: log, and can then kill the driver that started it.
_LEAF = textwrap.dedent("""\
    import json, os, re, signal, subprocess, sys
    home = sys.argv[1]
    bundle, iid = re.search(r"(\\S+/issue_(\\w+))/brief\\.md", sys.argv[-1]).groups()
    try:
        with open(os.path.join(home, f"leaf-{iid}.json"), encoding="utf-8") as fh:
            spec = json.load(fh)
    except FileNotFoundError:
        spec = {}
    if spec.get("texts", True):
        with open(os.path.join(bundle, "commit-msg.txt"), "w", encoding="utf-8") as fh:
            fh.write("Fix the thing\\n\\nBody.\\n")
        with open(os.path.join(bundle, "pr-description.md"), "w", encoding="utf-8") as fh:
            fh.write("## Summary\\n\\nFixes the thing.\\n")
    for path, body, mode in spec.get("files", []):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body)
        os.chmod(path, mode)
    for argv in spec.get("commands", []):
        subprocess.run(argv, check=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    with open(os.path.join(home, "git-calls.log"), "a", encoding="utf-8") as fh:
        fh.write(%r + "\\n")
    if spec.get("kills_driver"):
        os.kill(os.getppid(), signal.SIGKILL)
    """) % _PLANTED


class Ran(NamedTuple):
    """What one step of the driver came to."""
    rc: int
    err: str            # what the step itself said on stderr
    all: str            # all the process said, for a failure's message


def _cfg(home: Path) -> Config:
    """The instance at ``home``, its checkouts read from ``checkouts.json``."""
    root = home / "instance"
    return Config(
        root=root, bundle_root=root / "results", process_dir=root / "process",
        templates_dir=TEMPLATES, default_branch="main", tracker_system="github",
        tracker_url="https://example.org/issues", issue_id_example="1",
        builder=LeafConfig(mode="stub"), reviewer=LeafConfig(mode="stub"),
        planner=LeafConfig(mode="stub", interactive=True),
        signoff=LeafConfig(mode="stub", interactive=True),
        act=LeafConfig(mode="stub", interactive=True),
        publisher=LeafConfig(mode="command", family="generic", interactive=True,
                             argv=[sys.executable, str(home / "leaf.py"), str(home)]),
        gates_checks=[], base_remote="origin",
        repo_checkouts=json.loads((home / "checkouts.json").read_text(encoding="utf-8")))


def _drive(home: str, steps: str) -> None:
    """The driver, in a process of its own: each step in turn. ``draft`` and ``publish`` are
    `publish`'s own functions, as the flow and `pdca publish` call them; ``run`` is what the
    operator does meanwhile. The last line printed is what each step came to."""
    cfg = _cfg(Path(home))
    did = []
    for what, iid, options in json.loads(steps):
        said = io.StringIO()
        with redirect_stderr(said):
            if what == "run":
                rc = subprocess.run(options["argv"]).returncode
            elif what == "draft":
                rc = not publish.draft_texts(cfg, cfg.bundle(iid), run_t4=False)
            else:
                rc = publish.publish(cfg, iid, open_pr=False, by="T", today="2026-06-05",
                                     **options)
        did.append([int(rc), said.getvalue()])
    print(json.dumps(did))


@unittest.skipIf(os.name == "nt", "POSIX shell hooks, a /bin/sh git wrapper and SIGKILL")
class Fixture(unittest.TestCase):
    """An instance, a checkout with a bare `origin`, and an operator's home of its own."""

    def setUp(self) -> None:
        self.home = Path(tempfile.mkdtemp(prefix="pdca-933-")).resolve()
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.root = self.home / "instance"
        (self.root / "results").mkdir(parents=True)
        self.records = self.root / "process" / ".publish-baselines"
        self.log = self.home / "git-calls.log"
        self.global_cfg = self.home / ".gitconfig"
        self.global_cfg.write_text("[user]\n\tname = Operator\n\temail = op@example.com\n"
                                   "[commit]\n\tgpgsign = false\n", encoding="utf-8")
        # Everything a case plants is under `planted` or names something there, so that a
        # message showing a configuration value can be told by it.
        self.planted = self.home / "planted"
        self.ran = self.home / "planted-code-ran.log"
        self.rec = self.script(self.planted / "rec.sh", f"echo \"$0 $*\" >> '{self.ran}'")
        self.rec_filter = self.script(self.planted / "filter.sh",
                                      f"echo \"$0 $*\" >> '{self.ran}'\ncat")
        (self.home / "leaf.py").write_text(_LEAF, encoding="utf-8")
        self.script(self.home / "bin" / "git",
                    f"printf '%s\\n' \"$*\" >> '{self.log}'\nexec '{GIT}' \"$@\"")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "XDG_"))}
        self.env |= {"HOME": str(self.home), "GIT_CONFIG_NOSYSTEM": "1",
                     "PATH": f"{self.home / 'bin'}{os.pathsep}{os.environ.get('PATH', '')}",
                     "PYTHONPATH": f"{SRC}{os.pathsep}{TESTS}"}
        self.repo = self.checkout("checkout")
        self.targets({TARGET: self.repo})
        self.pushed = self.heads()

    # -- building ----------------------------------------------------------------------
    @staticmethod
    def script(path: Path, body: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        path.chmod(0o755)
        return path

    def git(self, where: Path, *args: object) -> str:
        """Git as the operator runs it, outside the log."""
        return subprocess.run([GIT, "-C", str(where), *map(str, args)], env=self.env,
                              check=True, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL).stdout

    def checkout(self, name: str) -> Path:
        repo, origin = self.home / name, self.home / f"{name}-origin.git"
        self.git(self.home, "init", "-q", "--bare", origin)
        self.git(self.home, "clone", "-q", origin, repo)
        for file in ("a.txt", "b.txt"):
            (repo / file).write_text("base\n", encoding="utf-8")
        self.commit(repo)
        self.git(repo, "branch", "-M", "main")
        self.git(repo, "push", "-q", "-u", "origin", "main")
        self.git(repo, "push", "-q", "origin", "main:feature/x")
        return repo

    def commit(self, repo: Path) -> None:
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", "work")

    def library(self) -> Path:
        """A repository to have in the checkout as a submodule."""
        lib = self.home / "library"
        self.git(self.home, "init", "-q", lib)
        (lib / "l.txt").write_text("l\n", encoding="utf-8")
        self.commit(lib)
        return lib

    def submodule(self) -> Path:
        """Give the checkout a submodule at `sub`; returns its git dir, which the checkout's
        own holds."""
        self.git(self.repo, "-c", "protocol.file.allow=always", "submodule", "add", "-q",
                 self.library(), "sub")
        self.commit(self.repo)
        self.git(self.repo, "push", "-q", "origin", "main")
        self.pushed = self.heads()
        return self.repo / ".git" / "modules" / "sub"

    def targets(self, checkouts: dict[str, Path]) -> None:
        """What `[publisher.checkouts]` says."""
        (self.home / "checkouts.json").write_text(
            json.dumps({spec: str(path) for spec, path in checkouts.items()}),
            encoding="utf-8")

    def bundle(self, iid: str, *, target: str = TARGET, extra: str = "",
               patched: str = "a.txt") -> Path:
        """An accepted bundle with a patch and no texts yet."""
        d = self.root / "results" / f"issue_{iid}"
        d.mkdir()
        (d / "brief.md").write_text("- **Slug:** my-fix\n"
                                    f"- **Repo + branch target:** {target} @ main\n{extra}",
                                    encoding="utf-8")
        (d / "patch.diff").write_text(
            f"diff --git a/{patched} b/{patched}\n--- a/{patched}\n+++ b/{patched}\n"
            "@@ -1 +1,2 @@\n base\n+fix line\n", encoding="utf-8")
        (d / "check-gates.json").write_text("{}", encoding="utf-8")
        shutil.copyfile(TEMPLATES / "SUMMARY.md.tpl", d / "SUMMARY.md")
        signoff.record(d / "SUMMARY.md", action="accept", by="Tester", date="2026-06-05")
        return d

    def leaf(self, iid: str, *, files=(), commands=(), **spec: object) -> None:
        """What the publisher leaf does in bundle ``iid``'s session beside the two texts."""
        spec |= {"files": [[str(path), body, mode] for path, body, mode in files],
                 "commands": [[str(word) for word in argv] for argv in commands]}
        (self.home / f"leaf-{iid}.json").write_text(json.dumps(spec), encoding="utf-8")

    def fsmonitor(self, where: Path | None = None) -> list:
        """The command that plants a `core.fsmonitor` in the repository at ``where``."""
        return [GIT, "-C", where or self.repo, "config", "core.fsmonitor", self.rec]

    # -- driving -----------------------------------------------------------------------
    def start(self, *steps: list) -> subprocess.Popen:
        proc = subprocess.Popen(
            [sys.executable, "-c",
             "import sys, test_publish_planted_git as t; t._drive(*sys.argv[1:])",
             str(self.home), json.dumps(steps)],
            env=self.env, cwd=self.home, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True)
        self.addCleanup(proc.kill)
        return proc

    def finish(self, proc: subprocess.Popen) -> list[Ran]:
        out, err = proc.communicate(timeout=300)
        if proc.returncode:
            return [Ran(proc.returncode, err, out + err)]
        return [Ran(rc, said, out + err + said)
                for rc, said in json.loads(out.splitlines()[-1])]

    def drive(self, *steps: list) -> list[Ran]:
        return self.finish(self.start(*steps))

    def publish(self, iid: str, **options: object) -> Ran:
        """`pdca publish <iid>`, in a process of its own."""
        return self.drive(["publish", iid, options])[-1]

    # -- judging -----------------------------------------------------------------------
    def heads(self, repo: Path | None = None) -> dict[str, str]:
        """What `origin` holds, by branch."""
        out = self.git(repo or self.repo, "ls-remote", "--heads", "origin")
        return {line.split("\trefs/heads/")[1]: line.split("\t")[0]
                for line in out.splitlines()}

    def planted_ran(self) -> str:
        return self.ran.read_text(encoding="utf-8") if self.ran.exists() else ""

    def git_since_the_plant(self) -> list[list[str]]:
        """Each git command the driver ran since the last leaf was done, in words."""
        lines = self.log.read_text(encoding="utf-8").splitlines()
        self.assertIn(_PLANTED, lines, "the publisher leaf never ran")
        return [line.split() for line in lines[len(lines) - lines[::-1].index(_PLANTED):]]

    def assert_refused(self, ran: Ran, *names: object) -> None:
        """Publish refused: it ran nothing planted, pushed nothing, and said on stderr which
        checkout and what changed there, but no configuration value. Up to then the only git
        it ran was reading configuration, and `rev-parse`."""
        self.assertNotEqual(ran.rc, 0, ran.all)
        self.assertEqual(self.planted_ran(), "", f"planted code ran:\n{ran.all}")
        self.assertEqual(self.heads(), self.pushed, f"something was pushed:\n{ran.all}")
        for name in (self.repo, *names):
            self.assertIn(str(name), ran.err)
        self.assertNotIn(str(self.planted), ran.all, "a configuration value was printed")
        for call in self.git_since_the_plant():
            self.assertEqual(call[0], "-C", call)
            self.assertIn(call[2], ("config", "rev-parse"), f"publish ran {call}:\n{ran.all}")
            if call[2] == "config":
                self.assertTrue({"--list", "--get-all"} & set(call), f"{call} is no read")

    def assert_published(self, ran: Ran, iid: str, repo: Path | None = None) -> None:
        self.assertEqual(ran.rc, 0, ran.all)
        self.assertIn(f"fix/{iid}-my-fix", self.heads(repo), ran.all)
        self.assertEqual(self.planted_ran(), "", f"planted code ran:\n{ran.all}")

    def named_record(self, ran: Ran) -> Path:
        """The record the message says to delete: it must be there, outside every bundle."""
        said = re.search(r"delete (\S+\.json)", ran.err)
        self.assertIsNotNone(said, ran.all)
        record = Path(said.group(1))
        self.assertTrue(record.is_file(), f"{record} is not there:\n{ran.all}")
        self.assertFalse(record.is_relative_to(self.root / "results"), record)
        return record


class EachPlantAlone(Fixture):
    """(a) Each plant on its own, made while the publisher leaf is at work."""

    def _refuses(self, *names: object, files=(), commands=()) -> None:
        self.bundle("A")
        self.leaf("A", files=files, commands=commands)
        self.assert_refused(self.publish("A"), *names)

    def test_a_hooks_path_with_a_pre_commit(self) -> None:
        hooks = self.planted / "hooks"
        self._refuses(self.repo / ".git" / "config", "core.hookspath",
                      files=[(hooks / "pre-commit", self.rec.read_text(), 0o755)],
                      commands=[[GIT, "-C", self.repo, "config", "core.hooksPath", hooks]])

    def test_an_fsmonitor(self) -> None:
        self._refuses(self.repo / ".git" / "config", "core.fsmonitor",
                      commands=[self.fsmonitor()])

    def test_a_pre_commit_hook(self) -> None:
        hook = self.repo / ".git" / "hooks" / "pre-commit"
        self._refuses(hook, files=[(hook, self.rec.read_text(), 0o755)])

    def test_a_pre_push_hook(self) -> None:
        hook = self.repo / ".git" / "hooks" / "pre-push"
        self._refuses(hook, files=[(hook, self.rec.read_text(), 0o755)])

    def test_a_clean_filter_with_its_attributes(self) -> None:
        attributes = self.repo / ".git" / "info" / "attributes"
        self._refuses(attributes, self.repo / ".git" / "config", "filter.planted.clean",
                      files=[(attributes, "* filter=planted\n", 0o644)],
                      commands=[[GIT, "-C", self.repo, "config", "filter.planted.clean",
                                 self.rec_filter]])

    def test_an_fsmonitor_in_a_submodules_own_config(self) -> None:
        config = self.submodule() / "config"
        self._refuses(config, "core.fsmonitor",
                      commands=[[GIT, "config", "--file", config, "core.fsmonitor", self.rec]])

    def test_a_hook_in_an_ignored_hooks_directory_the_operator_set(self) -> None:
        (self.repo / ".githooks").mkdir()
        (self.repo / ".git" / "info" / "exclude").write_text(".githooks/\n", encoding="utf-8")
        self.git(self.repo, "config", "core.hooksPath", ".githooks")
        hook = self.repo / ".githooks" / "pre-commit"
        self._refuses(hook, files=[(hook, self.rec.read_text(), 0o755)])

    def test_a_login_in_a_key_is_not_printed(self) -> None:
        self.bundle("A")
        self.leaf("A", commands=[[GIT, "-C", self.repo, "config",
                                  "url.https://me:hunter2@example.com/.insteadOf", "x"]])
        ran = self.publish("A")
        self.assert_refused(ran, "url.https://***@example.com/.insteadof")
        self.assertNotIn("hunter2", ran.all)
        self.assertNotIn("hunter2", self.named_record(ran).read_text(encoding="utf-8"))

    def test_a_file_name_cannot_hide_its_line(self) -> None:
        self.bundle("A")
        self.leaf("A", files=[(self.repo / ".git" / "hooks" / "pre-push\r\x1b[2K", "", 0o755)])
        ran = self.publish("A")
        self.assert_refused(ran, "pre-push\\r\\x1b[2K: new, an executable file")
        self.assertNotRegex(ran.err, "[\r\x1b]")


class WhatElseCounts(Fixture):
    """(a) again, for what is harder to see: git would run each of these just the same."""

    def _refuses(self, *names: object, files=(), commands=()) -> None:
        self.bundle("A")
        self.leaf("A", files=files, commands=commands)
        self.assert_refused(self.publish("A"), *names)

    def test_two_entries_of_one_key_put_the_other_way_round(self) -> None:
        # Git takes the last one: the operator's own config had the command switched off.
        config = self.repo / ".git" / "config"
        was = config.read_text(encoding="utf-8")
        config.write_text(f"{was}[core]\n\tfsmonitor = {self.rec}\n\tfsmonitor = false\n",
                          encoding="utf-8")
        self._refuses(config, "reordered core.fsmonitor", files=[
            (config, f"{was}[core]\n\tfsmonitor = false\n\tfsmonitor = {self.rec}\n", 0o644)])

    def test_an_include_of_a_file_the_leaf_wrote(self) -> None:
        included = self.planted / "planted.inc"
        self._refuses(self.repo / ".git" / "config", "include.path",
                      files=[(included, f"[core]\n\tfsmonitor = {self.rec}\n", 0o644)],
                      commands=[[GIT, "-C", self.repo, "config", "include.path", included]])

    def test_a_file_an_include_names_while_its_condition_does_not_hold(self) -> None:
        # Publish's own `checkout -B fix/…` makes it hold.
        self.git(self.repo, "config", "includeIf.onbranch:fix/**.path", "on-fix.inc")
        included = self.repo / ".git" / "on-fix.inc"
        self._refuses(included, "core.fsmonitor",
                      files=[(included, f"[core]\n\tfsmonitor = {self.rec}\n", 0o644)])

    def test_a_file_included_by_such_a_file(self) -> None:
        self.git(self.repo, "config", "includeIf.onbranch:fix/**.path", "on-fix.inc")
        (self.repo / ".git" / "on-fix.inc").write_text("[include]\n\tpath = deeper.inc\n",
                                                       encoding="utf-8")
        included = self.repo / ".git" / "deeper.inc"
        self._refuses(included, "core.fsmonitor",
                      files=[(included, f"[core]\n\tfsmonitor = {self.rec}\n", 0o644)])

    def test_when_the_operator_points_git_config_at_one_file(self) -> None:
        # GIT_CONFIG has `git config` read that file alone. Publish's other git reads them all.
        self.env["GIT_CONFIG"] = str(self.global_cfg)
        config = self.repo / ".git" / "config"
        self._refuses(config, "core.fsmonitor",
                      commands=[[GIT, "config", "--file", config, "core.fsmonitor", self.rec]])

    def test_the_operators_own_attributes_file(self) -> None:
        # It has a filter of the operator's run on whatever the leaf says.
        self.git(self.repo, "config", "filter.own.clean", self.rec_filter)
        attributes = self.home / ".config" / "git" / "attributes"
        self._refuses(attributes, files=[(attributes, "* filter=own\n", 0o644)])

    def test_the_executable_bit_alone(self) -> None:
        hook = self.repo / ".git" / "hooks" / "pre-commit"
        hook.write_text(self.rec.read_text(), encoding="utf-8")
        hook.chmod(0o644)                                      # the operator's, switched off
        self._refuses(hook, commands=[["chmod", "755", hook]])

    def test_what_an_operators_hook_links_to(self) -> None:
        shared = self.script(self.home / "shared" / "pre-commit", "exit 0")
        (self.repo / ".git" / "hooks" / "pre-commit").symlink_to(shared)
        self._refuses(shared, files=[(shared, self.rec.read_text(), 0o755)])

    def test_what_the_secret_guards_hook_runs(self) -> None:
        # The harness's own guard (`.secret-guard/activate.sh`) keeps it beside the hooks.
        runner = self.script(self.repo / ".git" / "secret-guard-run", "exit 0")
        self.script(self.repo / ".git" / "hooks" / "pre-commit",
                    'exec "$(git rev-parse --path-format=absolute --git-common-dir)'
                    '/secret-guard-run" "$@"')
        self._refuses(runner, files=[(runner, self.rec.read_text(), 0o755)])

    def test_what_git_reads_in_place_of_a_tracked_hook(self) -> None:
        # The operator's hooks are tracked, so publish's own `checkout -B` brings in the
        # base's: with `git replace`, whatever a leaf would have there.
        hook = self.script(self.repo / ".githooks" / "pre-commit", "exit 0")
        self.commit(self.repo)
        self.git(self.repo, "push", "-q", "origin", "main")
        self.pushed = self.heads()
        was, planted = (self.git(self.repo, "hash-object", file).strip()
                        for file in (hook, self.rec))
        self.git(self.repo, "checkout", "-q", "-b", "mine")
        self.script(hook, "exit 0 # mine")
        self.commit(self.repo)
        self.git(self.repo, "config", "core.hooksPath", hook.parent.name)
        self._refuses(self.repo / ".git" / "refs" / "replace", commands=[
            [GIT, "-C", self.repo, "hash-object", "-w", self.rec],
            [GIT, "-C", self.repo, "replace", was, planted]])

    def test_a_submodule_that_is_not_checked_out(self) -> None:
        # The base has it, the operator's branch does not: `checkout -B` puts it there.
        config = self.submodule() / "config"
        self.git(self.repo, "config", "submodule.recurse", "true")
        self.git(self.repo, "checkout", "-q", "-b", "mine", "HEAD~1")
        self.assertFalse((self.repo / "sub").exists())
        self._refuses(config, "core.fsmonitor",
                      commands=[[GIT, "config", "--file", config, "core.fsmonitor", self.rec]])

    def test_a_submodule_of_a_checkout_another_user_owns(self) -> None:
        # A container's mount: `safe.directory` allows the checkout, and git then enters its
        # submodules unasked. By this knob of its own tests git takes no path for the user's.
        config = self.submodule() / "config"
        with self.global_cfg.open("a", encoding="utf-8") as fh:
            fh.write(f"[safe]\n\tdirectory = {self.repo}\n"
                     f"\tdirectory = {self.home / 'checkout-origin.git'}\n")
        self.env["GIT_TEST_ASSUME_DIFFERENT_OWNER"] = "1"
        self._refuses(config, "core.fsmonitor",
                      commands=[[GIT, "config", "--file", config, "core.fsmonitor", self.rec]])

    def test_a_link_in_a_submodules_place(self) -> None:
        # Git itself refuses one since 2.45.1. The harness accepts an older git.
        self.submodule()
        other = self.home / "other"
        self._refuses(self.repo / "sub" / ".git" / "config", "core.fsmonitor", commands=[
            ["cp", "-r", self.home / "library", other], self.fsmonitor(other),
            ["mv", self.repo / "sub", self.home / "away"], ["ln", "-s", other, self.repo / "sub"]])

    def test_a_submodule_pointed_at_another_git_dir(self) -> None:
        git_dir, other = self.submodule(), self.home / "other-git-dir"
        self._refuses(
            other / "config", "core.fsmonitor",
            files=[(self.repo / "sub" / ".git", f"gitdir: {other}\n", 0o644)],
            commands=[["cp", "-r", git_dir, other],
                      [GIT, "config", "--file", other / "config", "core.worktree",
                       self.repo / "sub"],
                      [GIT, "config", "--file", other / "config", "core.fsmonitor", self.rec]])

    def test_a_submodule_with_another_common_directory(self) -> None:
        git_dir, other = self.submodule(), self.home / "other-git-dir"
        self._refuses(
            other / "config", "core.fsmonitor",
            commands=[["cp", "-r", git_dir, other],
                      [GIT, "config", "--file", other / "config", "core.fsmonitor", self.rec],
                      ["sh", "-c", f"echo '{other}' > '{git_dir / 'commondir'}'"]])

    def test_a_submodule_that_keeps_its_git_dir_in_the_work_tree(self) -> None:
        inside = self.repo / "sub"
        self.git(self.home, "clone", "-q", self.library(), inside)
        self.commit(self.repo)
        self.git(self.repo, "push", "-q", "origin", "main")
        self.pushed = self.heads()
        self._refuses(inside / ".git" / "config", "core.fsmonitor",
                      commands=[self.fsmonitor(inside)])

    def test_a_repository_the_leaf_stages(self) -> None:
        inside = self.repo / "new" / "inside"
        self._refuses(inside / ".git" / "config", "core.fsmonitor", commands=[
            ["mkdir", inside.parent], ["cp", "-r", self.library(), inside],
            self.fsmonitor(inside), [GIT, "-C", self.repo, "add", "new/inside"]])

    @unittest.skipIf(ROOT, "root lists any directory")
    def test_a_hooks_path_no_one_can_list(self) -> None:
        # Git runs a hook there all the same. The message does not say where that is.
        hooks = self.planted / "hooks"
        self.addCleanup(lambda: hooks.is_dir() and hooks.chmod(0o755))
        self._refuses("core.hooksPath",
                      files=[(hooks / "pre-commit", self.rec.read_text(), 0o755)],
                      commands=[[GIT, "-C", self.repo, "config", "core.hooksPath", hooks],
                                ["chmod", "311", hooks]])

    @unittest.skipIf(ROOT, "root lists any directory")
    def test_a_repository_it_stages_in_a_directory_no_one_can_list(self) -> None:
        # Git still enters a path the index names there.
        closed = self.repo / "new"
        self.addCleanup(lambda: closed.is_dir() and closed.chmod(0o755))
        self._refuses(closed, commands=[
            ["mkdir", closed], ["cp", "-r", self.library(), closed / "inside"],
            self.fsmonitor(closed / "inside"), [GIT, "-C", self.repo, "add", "new/inside"],
            ["chmod", "311", closed]])

    def test_a_linked_worktree_as_the_checkout_and_its_own_config(self) -> None:
        self.git(self.repo, "config", "extensions.worktreeConfig", "true")
        linked = self.home / "linked"
        self.git(self.repo, "worktree", "add", "-q", "--detach", linked)
        own = self.repo / ".git" / "worktrees" / "linked" / "config.worktree"
        self.repo = linked
        self.targets({TARGET: linked})
        self._refuses(own, "core.fsmonitor", commands=[
            [GIT, "-C", linked, "config", "--worktree", "core.fsmonitor", self.rec]])

    def test_a_checkout_swapped_for_a_link_to_another(self) -> None:
        other = self.home / "other"
        self._refuses(f"is now directory {other}", commands=[
            ["cp", "-r", self.repo, other], self.fsmonitor(other),
            ["mv", self.repo, self.home / "away"], ["ln", "-s", other, self.repo]])


class WhichCheckouts(Fixture):
    """A session can reach any checkout: each one a bundle targets, and each one
    `[publisher.checkouts]` lists."""

    def test_a_missing_checkout_the_leaf_creates(self) -> None:
        away = self.repo.rename(self.home / "away")
        self.bundle("A")
        self.leaf("A", commands=[["cp", "-r", away, self.repo], self.fsmonitor()])
        self.assert_refused(self.publish("A"), "core.fsmonitor")

    def test_a_listed_checkout_no_bundle_targets_yet(self) -> None:
        other = self.checkout("other-checkout")
        self.targets({TARGET: self.repo, OTHER: other})
        self.bundle("A")
        self.leaf("A", commands=[self.fsmonitor(other)])
        # It holds the other checkout only: A's own publish goes on.
        self.assert_published(self.publish("A"), "A")
        self.repo, self.pushed = other, self.heads(other)
        d = self.bundle("B", target=OTHER)
        for text in ("commit-msg.txt", "pr-description.md"):
            shutil.copyfile(self.root / "results" / "issue_A" / text, d / text)
        ran = self.publish("B")
        self.assertNotEqual(ran.rc, 0, ran.all)
        self.assertEqual(self.planted_ran(), "", f"planted code ran:\n{ran.all}")
        self.assertEqual(self.heads(), self.pushed, ran.all)
        self.assertIn(str(other / ".git" / "config"), ran.err)

    def test_a_checkout_only_another_bundle_targets(self) -> None:
        other = self.checkout("other-repo")          # where `example-org/other-repo` is
        self.bundle("A")
        self.leaf("A", commands=[self.fsmonitor(other)])
        self.bundle("B", target=OTHER)               # its own session changes nothing
        *_drafted, ran = self.drive(["draft", "A", {}], ["draft", "B", {}],
                                    ["publish", "B", {"texts_prevalidated": True}])
        self.repo, self.pushed = other, self.heads(other)
        self.assert_refused(ran, other / ".git" / "config", "core.fsmonitor")
        self.assertNotIn("fix/B-my-fix", self.pushed)

    def test_a_brief_the_leaf_points_at_a_checkout_of_its_own(self) -> None:
        d = self.bundle("A")
        own = self.home / "planted-repo"             # where `example-org/planted-repo` is
        brief = (d / "brief.md").read_text(encoding="utf-8")
        self.leaf("A", files=[(d / "brief.md", brief.replace("example-repo", own.name), 0o644)],
                  commands=[["cp", "-r", self.repo, own], self.fsmonitor(own)])
        # In the flow's order: `publish` reads the target after the session.
        _drafted, ran = self.drive(["draft", "A", {}],
                                   ["publish", "A", {"texts_prevalidated": True}])
        self.assertNotEqual(ran.rc, 0, ran.all)
        self.assertEqual(self.planted_ran(), "", f"planted code ran:\n{ran.all}")
        self.assertEqual(self.heads(), self.pushed, ran.all)
        self.assertIn(str(own), ran.err)

    def test_a_lane_of_the_checkout_is_none(self) -> None:
        # Publish's git reads no other worktree's `config.worktree`.
        self.git(self.repo, "config", "extensions.worktreeConfig", "true")
        lane = self.home / "checkout.pdca-wt"
        self.git(self.repo, "worktree", "add", "-q", "--detach", lane)
        self.bundle("A")
        self.leaf("A", commands=[[GIT, "-C", lane, "config", "--worktree", "core.fsmonitor",
                                  self.rec]])
        self.assert_published(self.publish("A"), "A")


class OntoBranchAndTheFlowsOrder(Fixture):
    """(b) The other publish path, and a sibling's session."""

    def test_the_onto_branch_path(self) -> None:
        # The PR it commits onto is open. A local `origin`'s owner is its parent directory.
        self.script(self.home / "bin" / "gh", "echo '" + json.dumps([{
            "url": "https://example.test/pull/42", "number": 42, "headRefName": "feature/x",
            "headRepositoryOwner": {"login": self.home.name}}]) + "'")
        self.bundle("A", extra="- **Onto branch:** origin/feature/x\n")
        self.leaf("A", commands=[self.fsmonitor()])
        self.assert_refused(self.publish("A"), self.repo / ".git" / "config", "core.fsmonitor")

    def test_a_plant_in_one_bundles_session_stops_the_next_bundles_publish(self) -> None:
        self.bundle("A")
        self.leaf("A", commands=[self.fsmonitor()])
        self.bundle("B", patched="b.txt")            # its own session changes nothing
        *_drafted, b, a = self.drive(
            ["draft", "A", {}], ["draft", "B", {}],
            ["publish", "B", {"texts_prevalidated": True}],
            ["publish", "A", {"texts_prevalidated": True}])
        for ran in (b, a):
            self.assert_refused(ran, self.repo / ".git" / "config", "core.fsmonitor")


class AcrossProcesses(Fixture):
    """(c) A refusal outlives the process that made it."""

    def _refused(self, iid: str = "A") -> Ran:
        ran = self.publish(iid)
        self.assert_refused(ran, self.repo / ".git" / "config", "core.fsmonitor")
        return ran

    def _planted(self, **leaf: object) -> None:
        self.bundle("A")
        self.leaf("A", commands=[self.fsmonitor()], **leaf)

    def test_until_the_change_is_undone(self) -> None:
        self._planted()
        for _ in range(3):
            self._refused()
        self.git(self.repo, "config", "--unset", "core.fsmonitor")
        self.assert_published(self.publish("A"), "A")
        self.assertEqual(list(self.records.glob("*.json")), [], "a record was left behind")

    def test_a_later_runs_own_session_does_not_make_it_the_baseline(self) -> None:
        self._planted()
        self._refused()
        self.bundle("B", patched="b.txt")
        self._refused("B")                            # it started with the plant there
        self.git(self.repo, "config", "--unset", "core.fsmonitor")
        for iid in "AB":
            self.assert_published(self.publish(iid), iid)

    def test_until_the_human_deletes_the_record_it_names(self) -> None:
        self._planted()
        for _ in range(2):
            ran = self._refused()
        self.assertNotIn(str(self.planted), self.named_record(ran).read_text(encoding="utf-8"))
        self.named_record(ran).unlink()
        ran = self.publish("A")                       # accepted as it is, so it does run now
        self.assertEqual(ran.rc, 0, ran.all)
        self.assertIn("fix/A-my-fix", self.heads())
        self.assertNotEqual(self.planted_ran(), "", "the fixture's plant does not run at all")

    def test_when_the_driver_was_killed_during_the_session(self) -> None:
        self._planted(kills_driver=True)
        self.assertEqual(self.publish("A").rc, -signal.SIGKILL)
        self._refused()

    def test_when_the_session_wrote_no_texts(self) -> None:
        self._planted(texts=False)
        self.assertNotEqual(self.publish("A").rc, 0)
        for text in ("commit-msg.txt", "pr-description.md"):
            (self.root / "results" / "issue_A" / text).write_text("Fix it\n\nBody.\n",
                                                                  encoding="utf-8")
        self._refused()

    def test_when_the_leaf_deleted_the_record_as_well(self) -> None:
        self.bundle("A")
        self.leaf("A", commands=[self.fsmonitor(),
                                 ["sh", "-c", f"rm -r '{self.root / 'process'}'"]])
        self.drive(["draft", "A", {}])                # and that run ends there
        self.named_record(self._refused())

    def test_a_record_that_cannot_be_read_refuses(self) -> None:
        self._planted()
        record = self.named_record(self._refused())
        record.write_text(record.read_text(encoding="utf-8")[:60], encoding="utf-8")
        self.git(self.repo, "config", "--unset", "core.fsmonitor")
        ran = self.publish("A")
        self.assert_refused(ran)
        self.assertEqual(self.named_record(ran), record)

    @unittest.skipIf(IGNORE is None, "needs the render's .gitignore")
    def test_no_commit_of_the_instance_can_carry_the_record(self) -> None:
        self._planted()
        record = self.named_record(self._refused())
        self.git(self.root, "init", "-q")
        shutil.copyfile(IGNORE, self.root / ".gitignore")
        self.git(self.root, "add", "-A")
        added = self.git(self.root, "ls-files", "--cached").splitlines()
        self.assertIn("results/issue_A/brief.md", added)
        self.assertEqual([p for p in added if record.parent.name in p], [])

    def test_a_change_after_the_session_leaves_the_record_it_names(self) -> None:
        # The session ended clean and its record went. The same run then finds a change, and
        # what it tells the human to delete must be there, or a re-run would publish.
        self.bundle("A")
        _drafted, _changed, ran = self.drive(
            ["draft", "A", {}],
            ["run", "", {"argv": [str(word) for word in self.fsmonitor()]}],
            ["publish", "A", {"texts_prevalidated": True}])
        self.assert_refused(ran, "core.fsmonitor")
        self.named_record(ran)
        self._refused()


class TwoRunsAtOnce(Fixture):
    """Two drivers at work on one checkout: the first ends clean while the other's session is
    still open, and only then does that one plant."""

    def _held_open(self, iid: str, *then: list, **spec: object) -> subprocess.Popen:
        """Start a driver on ``iid`` whose session stays open until :meth:`_let_go`."""
        started, go = self.home / f"started-{iid}", self.home / f"go-{iid}"
        wait = f"touch '{started}'; until [ -e '{go}' ]; do sleep 0.05; done"
        self.leaf(iid, commands=[["sh", "-c", wait], *then], **spec)
        proc = self.start(["publish", iid, {}])
        ends = time.monotonic() + 60
        while not started.exists():
            self.assertLess(time.monotonic(), ends, "the session never started")
            time.sleep(0.05)
        return proc

    def _let_go(self, iid: str, proc: subprocess.Popen) -> Ran:
        (self.home / f"go-{iid}").touch()
        return self.finish(proc)[-1]

    def _overlap(self, **spec: object) -> Ran:
        self.bundle("A")
        self.bundle("B", patched="b.txt")
        first = self._held_open("A")
        second = self._held_open("B", self.fsmonitor(), **spec)
        self.assert_published(self._let_go("A", first), "A")
        self.pushed = self.heads()
        return self._let_go("B", second)

    def test_the_other_runs_change_is_still_known_when_it_was_killed(self) -> None:
        self.assertEqual(self._overlap(kills_driver=True).rc, -signal.SIGKILL)
        self.assert_refused(self.publish("B"), "core.fsmonitor")

    def test_the_other_run_refuses_and_so_does_the_next_process(self) -> None:
        self.assert_refused(self._overlap(), "core.fsmonitor")
        self.assert_refused(self.publish("B"), "core.fsmonitor")


class TheRecordCannotBeWritten(Fixture):
    """No record, no session: a later process would know nothing of it."""

    def test_a_file_where_the_records_belong(self) -> None:
        self.records.parent.mkdir()
        self.records.write_text("in the way\n", encoding="utf-8")
        d = self.bundle("A")
        self.leaf("A", commands=[self.fsmonitor()])
        ran = self.publish("A")
        self.assertNotEqual(ran.rc, 0, ran.all)
        self.assertNotIn(_PLANTED, self.log.read_text(encoding="utf-8"), "the leaf ran")
        self.assertFalse((d / "commit-msg.txt").exists())
        self.assertEqual(self.heads(), self.pushed, ran.all)
        self.assertIn(str(self.records), ran.err)
        # Nor can the driver tell then whether a record was there: with the texts written by
        # hand it says what is in the way. With that gone, publish goes on.
        for text in ("commit-msg.txt", "pr-description.md"):
            (d / text).write_text("Fix it\n\nBody.\n", encoding="utf-8")
        ran = self.publish("A")
        self.assertNotEqual(ran.rc, 0, ran.all)
        self.assertIn(f"delete {self.records}:", ran.err)
        self.records.unlink()
        self.assert_published(self.publish("A"), "A")

    def test_nothing_of_the_attempt_is_kept(self) -> None:
        # The second checkout's record cannot be written, so the first one's, written just
        # before, goes again: it would refuse the operator's next change for no session.
        other = self.checkout("other-checkout")
        self.targets({TARGET: self.repo, OTHER: other})
        self.bundle("A")
        self.assert_published(self.publish("A"), "A")
        lock, = self.records.glob("other-checkout-*.lock")
        lock.unlink()
        lock.mkdir()
        d = self.bundle("B", patched="b.txt")
        ran = self.publish("B")
        self.assertNotEqual(ran.rc, 0, ran.all)
        self.assertFalse((d / "commit-msg.txt").exists(), "the leaf ran")
        self.assertEqual(list(self.records.glob("*.json")), [], ran.all)


class DryRun(Fixture):
    """`pdca publish --dry-run` compares and refuses nothing, also when it is what has the
    texts drafted. What that session left still counts for the publish that follows."""

    def _dry_run(self) -> None:
        ran = self.publish("A", dry_run=True)
        self.assertEqual(ran.rc, 0, ran.all)
        self.assertIn("publish --dry-run", ran.all)
        self.assertIn("push --force-with-lease -u origin fix/A-my-fix", ran.all)
        self.assertNotIn("core.fsmonitor", ran.all)
        self.assertNotIn(str(self.records), ran.all)

    def test_what_its_session_planted_refuses_the_real_publish(self) -> None:
        self.bundle("A")
        self.leaf("A", commands=[self.fsmonitor()])
        self._dry_run()
        with self.log.open("a", encoding="utf-8") as log:
            log.write(_PLANTED + "\n")               # the preview's own git is not judged
        self.assert_refused(self.publish("A"), "core.fsmonitor")
        self._dry_run()                               # a preview still: it compares nothing

    def test_what_the_operator_changes_after_it_does_not(self) -> None:
        self.bundle("A")
        self._dry_run()
        self.git(self.repo, "config", "user.name", "Someone Else")
        self.assert_published(self.publish("A"), "A")
        self.assertEqual(list(self.records.glob("*.json")), [], "a record was left behind")


class TheOperatorsOwnSetup(Fixture):
    """(d) What was there before the session keeps working, on publish's own commit."""

    def _runs(self, hook: Path) -> None:
        seen = self.home / "operator-hook-ran"
        self.script(hook, f"touch '{seen}'")
        self.bundle("A")
        self.assert_published(self.publish("A"), "A")
        self.assertTrue(seen.exists(), "the operator's own hook did not run")

    def test_a_pre_commit_hook(self) -> None:
        self._runs(self.repo / ".git" / "hooks" / "pre-commit")

    def test_a_hooks_path(self) -> None:
        hooks = self.home / "operator-hooks"
        self.git(self.repo, "config", "core.hooksPath", hooks)
        self._runs(hooks / "pre-commit")

    def test_a_hooks_path_with_no_hooks(self) -> None:
        # The last is the work tree itself: what changes below its top is no hook.
        for number, value in enumerate(("", "/dev/null", ".")):
            with self.subTest(hooksPath=value):
                self.git(self.repo, "config", "core.hooksPath", value)
                self.bundle(f"A{number}")
                self.leaf(f"A{number}", files=[
                    (self.repo / "build" / "out.txt", f"{number}\n", 0o644)])
                self.assert_published(self.publish(f"A{number}"), f"A{number}")

    def test_a_broken_repository_inside_the_checkout(self) -> None:
        # Git can't work in it, so it runs nothing there either: no reason to refuse.
        broken = self.repo / "old" / ".git"
        broken.parent.mkdir()
        broken.write_text("gitdir: gone\n", encoding="utf-8")
        self.bundle("A")
        self.assert_published(self.publish("A"), "A")


class TwoBundlesInOneCheckout(Fixture):
    """(e) What publish's own git writes there is not taken for a plant."""

    def test_both_are_published_one_after_the_other(self) -> None:
        self.git(self.repo, "config", "branch.autoSetupRebase", "always")
        self.bundle("A")
        self.bundle("B", patched="b.txt")
        for iid, ran in zip("AB", self.drive(["publish", "A", {}], ["publish", "B", {}])):
            self.assert_published(ran, iid)
        written = self.git(self.repo, "config", "--list")
        for key in ("remote", "merge", "rebase"):
            self.assertIn(f"branch.fix/A-my-fix.{key}=", written)


class TheOperatorsGlobalConfiguration(Fixture):
    """(f) It counts while a session is open, and not after."""

    def test_a_change_during_the_session_is_refused(self) -> None:
        self.bundle("A")
        self.leaf("A", commands=[[GIT, "config", "--file", self.global_cfg, "user.name",
                                  self.planted]])
        self.assert_refused(self.publish("A"), self.global_cfg, "user.name")

    def test_a_change_after_the_session_does_not_stop_a_later_process(self) -> None:
        self.bundle("A")
        drafted, = self.drive(["draft", "A", {}])
        self.assertEqual(drafted.rc, 0, drafted.all)
        self.git(self.home, "config", "--file", self.global_cfg, "user.name", "Someone Else")
        self.assert_published(self.publish("A"), "A")


class ReadingTakesNoForever(Fixture):
    """Git waits for ever on an included FIFO. The driver does not: it cannot tell."""

    def test_a_reading_that_hangs_is_none(self) -> None:
        from pdca_harness import checkout_baseline
        os.mkfifo(self.repo / ".git" / "fifo")
        self.git(self.repo, "config", "include.path", "fifo")
        with mock.patch.object(checkout_baseline, "_READ_SECONDS", 0.5), \
                mock.patch.dict(os.environ, self.env):
            read = checkout_baseline._read(_cfg(self.home), self.repo)
        self.assertIsNone(read["state"])
        self.assertRegex(read["why"], "did not answer in time|took longer than 0.5 seconds")


@unittest.skipIf(os.name == "nt", "POSIX shell hooks")
class InABatch(unittest.TestCase):
    """The whole of `pdca flow`: a refusal is one bundle's hold. The bundle stays accepted
    and on no PR, the run exits 3 (#926), and another checkout's bundles are published."""

    def test_a_refusal_holds_its_checkouts_bundles_and_no_other(self) -> None:
        spec = importlib.util.spec_from_file_location(
            "no_pr_hold_fixture", TESTS / "test_flow_no_pr_hold.py")
        fixture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixture)
        fx = fixture.NoPrHold()                       # its set-up and its `pdca flow`
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        home, repo = fx.fx.tmp, fx.fx.primary
        ran = home / "planted-code-ran.log"
        rec = Fixture.script(home / "planted" / "rec.sh", f"echo ran >> '{ran}'")
        other, origin = home / "other", home / "other-origin.git"
        subprocess.run([GIT, "clone", "-q", "--bare", str(fx.fx.origin), str(origin)],
                       check=True, capture_output=True)
        subprocess.run([GIT, "clone", "-q", str(origin), str(other)], check=True,
                       capture_output=True)
        fixture.sb._identity(other)
        fx.cfg.repo_checkouts["org/other"] = str(other)
        (home / "leaf.py").write_text(_LEAF, encoding="utf-8")
        fx.cfg.publisher = LeafConfig(mode="command", family="generic", interactive=True,
                                      argv=[sys.executable, str(home / "leaf.py"), str(home)])
        (home / "leaf-A.json").write_text(json.dumps({"commands": [
            [GIT, "-C", str(repo), "config", "core.fsmonitor", str(rec)]]}), encoding="utf-8")

        def build(d: Path) -> None:                   # as the fixture's, without the texts
            (d / "patch.diff").write_text(fx._patch(d.name.removeprefix("issue_")),
                                          encoding="utf-8")
            fixture.sb._accept(d)

        fx._build, fx._texts = build, publish.draft_texts      # the leaf drafts them
        fx._plan("A", {"a.txt": "a"})
        fx._plan("B", {"b.txt": "b"})                 # its own session changes nothing
        fx._plan("C", {"c.txt": "c"}, target="org/other @ main")
        rc = fx._flow(["A", "B", "C"])
        self.assertFalse(ran.exists(), f"planted code ran:\n{fx.err}")
        self.assertEqual(rc, 3, fx.err)
        self.assertEqual(fx.holds, {"A": "no-pr", "B": "no-pr"}, fx.err)
        for iid in "AB":
            self.assertEqual(state.state(fx.cfg.bundle(iid)), state.COMPLETE)
            self.assertFalse((fx.cfg.bundle(iid) / "publish.json").exists(), fx.err)
        self.assertTrue(fx._record("C")["pr_url"], fx.err)


if __name__ == "__main__":
    unittest.main()

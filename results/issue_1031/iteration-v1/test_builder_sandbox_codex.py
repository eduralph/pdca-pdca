"""The codex Do builder's confinement is read from the argv it is launched with (#1031).

Before: a codex builder ran in the tree it edits with its bundle granted as an extra writable
root (#230), and its confinement was never read (`_unconfined_why` returned "" for codex), so
an argv that switched its sandbox off or widened it launched without a word. Now:

* the argv screened is the one `_invoke` composes — the builder's argv and role argv, the
  `model` / `effort` mapping, the driver's `extra_argv` (grants and temp-root flags), then the
  stream flags — any part of it from a `[families.codex]` override;
* it reads as confined only with at least one sandbox-mode signal (`-s` / `--sandbox` in every
  spelling, `-c sandbox_mode=` in every spelling of `-c` / `--config`, the key TOML-normalised)
  and every one of them `workspace-write` or `read-only`, in any order or channel; every off
  or widening row of the brief prints the "ran unconfined" line, naming codex;
* `extra_argv` grants no bundle path: the output directory and the tree's git dirs only. A
  gemini builder keeps its bundle grant (out of scope here);
* the temp roots are off (`exclude_slash_tmp` / `exclude_tmpdir_env_var`), `TMPDIR` is
  `<out>/tmp`, made before launch and removed once the builder stops, however it stopped;
* `families.resolve` rejects a `temp_roots_off_argv` override that is not a list of strings.

Offline fixture (the brief's): a temp instance beside a local git target, `driver.advance` from
PLANNED in a lane, the builder faked by monkeypatching `leaves._invoke_leaf_resilient` (it
records `workdir`, `extra_argv`, `env`, its `**kw` and a call count). Only modules on `main`
are imported, so with the production change reverted every codex cell loads and fails on an
assertion; the gemini cell is green either way (a guard against over-reach).

Run from the template root:  PYTHONPATH=src python3 -m unittest tests.test_builder_sandbox_codex
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess as sp
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import driver, families, leaves, state
from pdca_harness.config import Config, LeafConfig

OUT_ENV = "PDCA_DO_OUTPUT"
TEST_FILE = "tests/test_x.py"
TEMP_FLAGS = ["-c", "sandbox_workspace_write.exclude_slash_tmp=true",
              "-c", "sandbox_workspace_write.exclude_tmpdir_env_var=true"]
CONFINED = ["codex", "exec", "-s", "workspace-write"]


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


def _real(p) -> Path:
    return Path(os.path.realpath(p))


def _granted(argv: list[str], flag: str = "--add-dir") -> list[Path]:
    return [_real(argv[i + 1]) for i, a in enumerate(argv[:-1]) if a == flag]


def _stage(dest: Path) -> None:
    (dest / "patch.diff").write_text("--- a/f\n+++ b/f\n@@ staged @@\n", encoding="utf-8")
    (dest / "build-notes.md").write_text("# notes\n", encoding="utf-8")
    (dest / TEST_FILE).parent.mkdir(parents=True, exist_ok=True)
    (dest / TEST_FILE).write_text("def test_x():\n    assert True\n", encoding="utf-8")


class _Fake:
    """`leaves._invoke_leaf_resilient`, faked: one builder run. Records what it was launched
    with, writes ``$TMPDIR/scratch`` when ``scratch`` (and the launch set a ``TMPDIR`` that is
    there), stages the outputs into ``$PDCA_DO_OUTPUT`` when ``stage``, then ends as ``end``
    says: ``"ok"`` (exit 0), ``"fail"`` (a returned failure) or ``"raise"``. ``calls`` is the
    call count."""

    def __init__(self, *, scratch: bool = False, stage: bool = True, end: str = "ok") -> None:
        self.scratch, self.stage, self.end = scratch, stage, end
        self.calls: list[dict] = []

    def __call__(self, leaf, workdir, prompt, **kw):
        env = dict(kw.get("env") or {})
        out = env.get(OUT_ENV)
        tmp = env.get("TMPDIR")
        rec = {"leaf": leaf, "workdir": _real(workdir), "extra": list(kw.get("extra_argv") or []),
               "env": env, "kw": kw, "out": _real(out) if out else None,
               "drop_env": kw.get("drop_env"),
               "tmp_at_launch": bool(tmp) and os.path.isdir(tmp)}
        if callable(prompt):
            prompt(1)
        self.calls.append(rec)
        if self.scratch and rec["tmp_at_launch"]:
            Path(tmp, "scratch").write_text("scratch\n", encoding="utf-8")
        if self.stage and out:
            _stage(Path(out))
        if self.end == "fail":
            return leaves.LeafError(1, ["codex"], produced=True)
        if self.end == "raise":
            raise RuntimeError("the faked builder raised")
        return None


class _Lane(unittest.TestCase):
    """A temp instance root beside a local git target; one PLANNED bundle per Do, advanced by
    `driver.advance` in a lane worktree (`<tmp>/checkout.pdca-wt`)."""

    def setUp(self) -> None:
        self.tmp = _real(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.root = self.tmp / "instance"
        self.root.mkdir()
        self.primary = self.tmp / "checkout"
        origin = self.tmp / "origin.git"
        sp.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        sp.run(["git", "clone", "-q", str(origin), str(self.primary)], check=True,
               capture_output=True)
        for args in (("config", "user.email", "t@example.com"), ("config", "user.name", "T"),
                     ("config", "commit.gpgsign", "false")):
            self._git(*args)
        (self.primary / "f").write_text("base\n", encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        self._git("branch", "-M", "main")
        self._git("push", "-q", "-u", "origin", "main")
        self.wt = self.tmp / "checkout.pdca-wt"
        self.base = self.tmp / "instance.pdca-do"
        self.n = 0

    def _git(self, *a: str) -> str:
        return sp.run(["git", "-C", str(self.primary), *a], check=True, capture_output=True,
                      text=True).stdout

    def _setup(self, argv: list[str], *, family: str = "codex", effort: str = "",
               overrides: dict | None = None) -> Path:
        """A config for a ``family`` command builder with ``argv``, and a fresh PLANNED bundle."""
        self.cfg = _cfg(self.root, LeafConfig(mode="command", family=family, argv=list(argv),
                                              effort=effort))
        self.cfg.repo_checkouts = {"org/repo": str(self.primary)}
        if overrides:
            self.cfg.families = overrides
        self.n += 1
        d = self.cfg.bundle(f"CX{self.n}")
        d.mkdir(parents=True)
        (d / "brief.md").write_text(
            "- **Slug:** sandbox\n- **Repo + branch target:** org/repo @ main\n"
            f"- **Test file:** {TEST_FILE}\n", encoding="utf-8")
        return d

    def _do(self, d: Path, fake: _Fake) -> tuple[str, BaseException | None]:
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

    def _launch(self, argv: list[str], **kw) -> tuple[dict, str, Path]:
        """One clean Do of a builder with ``argv``: its launch record, stderr and bundle."""
        d = self._setup(argv, **kw)
        fake = _Fake()
        err, raised = self._do(d, fake)
        self.assertEqual(len(fake.calls), 1, f"the builder was not launched once: {raised!r}\n"
                                             f"{err}")
        return fake.calls[0], err, d

    @staticmethod
    def _unconfined_lines(err: str) -> list[str]:
        return [ln for ln in err.splitlines() if "ran unconfined" in ln and "codex" in ln]


class CodexGrants(_Lane):
    def test_extra_argv_grants_no_bundle_only_its_output_and_git_dirs(self) -> None:
        rec, err, d = self._launch(CONFINED)
        self.assertEqual(rec["workdir"], _real(self.wt))                 # cwd: its tree (#1029)
        granted = _granted(rec["extra"])
        for p in granted:
            for protected in (d, self.cfg.bundle_root, self.root):
                self.assertFalse(p == _real(protected) or p.is_relative_to(_real(protected)),
                                 f"{p} reaches {protected}: {rec['extra']}")
        lane = _real(sp.run(["git", "-C", str(self.wt), "rev-parse", "--absolute-git-dir"],
                            capture_output=True, text=True, check=True).stdout.strip())
        common = _real(self.primary / ".git")
        self.assertEqual(granted, [rec["out"], lane, common / "objects"])
        self.assertEqual(self._unconfined_lines(err), [], err)

    def test_gemini_keeps_its_bundle_grant(self) -> None:
        # Out of scope here (#1032): the shared grant is unchanged for gemini. Green before and
        # after — a guard against over-reach, not a red cell.
        rec, _err, d = self._launch(["gemini", "-s"], family="gemini")
        self.assertEqual(rec["extra"], ["--include-directories", str(d),
                                        "--include-directories", str(rec["out"])])
        self.assertNotIn("TMPDIR", rec["env"])


class CodexTempRoots(_Lane):
    def test_confined_argv_carries_the_temp_root_flags_and_its_tmpdir(self) -> None:
        rec, err, _d = self._launch(CONFINED)
        extra = rec["extra"]
        for i in range(0, len(TEMP_FLAGS), 2):
            pair = TEMP_FLAGS[i:i + 2]
            self.assertTrue(any(extra[j:j + 2] == pair for j in range(len(extra) - 1)),
                            f"{pair} not in {extra}")
        self.assertEqual(rec["env"].get("TMPDIR"), str(rec["out"] / "tmp"))
        self.assertTrue(rec["tmp_at_launch"], "TMPDIR was not made before launch")
        self.assertEqual(self._unconfined_lines(err), [], err)

    def _scratch(self, end: str) -> tuple[dict, Path, str, BaseException | None]:
        d = self._setup(CONFINED)
        fake = _Fake(scratch=True, stage=(end == "ok"), end=end)
        err, raised = self._do(d, fake)
        self.assertEqual(len(fake.calls), 1, f"{raised!r}\n{err}")
        rec = fake.calls[0]
        self.assertEqual(rec["env"].get("TMPDIR"), str(rec["out"] / "tmp"), err)
        self.assertTrue(rec["tmp_at_launch"], "TMPDIR was not made before launch")
        return rec, d, err, raised

    def test_scratch_then_success_is_built_with_no_tmp_and_the_output_dir_dropped(self) -> None:
        rec, d, err, raised = self._scratch("ok")
        self.assertIsNone(raised, err)
        self.assertEqual(state.state(d), state.BUILT, err)
        self.assertFalse((d / "tmp").exists(), "TMPDIR was copied into the bundle")
        self.assertFalse(rec["out"].exists(), "the output directory was not dropped")

    def test_scratch_then_failure_leaves_no_tmp_and_drops_the_output_dir(self) -> None:
        rec, d, err, raised = self._scratch("fail")
        self.assertIsNotNone(raised, err)
        self.assertFalse((rec["out"] / "tmp").exists(), "TMPDIR was left behind")
        self.assertFalse(rec["out"].exists(), "the otherwise empty output directory was kept")
        self.assertFalse((d / "tmp").exists())

    def test_scratch_then_raise_leaves_no_tmp_and_drops_the_output_dir(self) -> None:
        rec, d, err, raised = self._scratch("raise")
        self.assertIsInstance(raised, RuntimeError, err)
        self.assertFalse((rec["out"] / "tmp").exists(), "TMPDIR was left behind")
        self.assertFalse(rec["out"].exists(), "the otherwise empty output directory was kept")
        self.assertFalse((d / "tmp").exists())


class CodexArgvReading(_Lane):
    def _assert_unconfined(self, argv: list[str], **kw) -> None:
        rec, err, _d = self._launch(argv, **kw)
        lines = self._unconfined_lines(err)
        self.assertEqual(len(lines), 1, f"argv {argv} (extra {rec['extra']}) gave {lines}\n{err}")

    def _cells(self, rows: list[list[str]]) -> None:
        for argv in rows:
            with self.subTest(argv=argv):
                self._assert_unconfined(argv)

    def test_confined_spellings_print_no_line(self) -> None:
        for rest in (["--sandbox=workspace-write"], ["-c", "sandbox_mode=read-only"]):
            with self.subTest(argv=rest):
                rec, err, _d = self._launch(["codex", "exec", *rest])
                self.assertEqual(self._unconfined_lines(err), [], err)
                # …and it is confined as launched: the temp roots are off, no bundle granted.
                self.assertIn("sandbox_workspace_write.exclude_slash_tmp=true", rec["extra"])
                self.assertFalse(any(p.is_relative_to(_real(self.cfg.bundle_root))
                                     for p in _granted(rec["extra"])), rec["extra"])

    def test_mixed_channels_order_independent(self) -> None:
        self._cells([
            ["codex", "exec", "-s", "workspace-write", "-c", "sandbox_mode=danger-full-access"],
            ["codex", "exec", "-c", "sandbox_mode=danger-full-access", "-s", "workspace-write"],
            ["codex", "exec", "--sandbox=danger-full-access"],
            ["codex", "exec", "-s", "danger-full-access", "-s", "workspace-write"],
            ["codex", "exec", "-c", '"sandbox_mode"="danger-full-access"'],
            ["codex", "exec"],                                    # no sandbox signal at all
        ])

    def test_danger_full_access_in_every_spelling(self) -> None:
        self._cells([[*CONFINED, *row] for row in (
            ["-s", "danger-full-access"], ["-s=danger-full-access"], ["-sdanger-full-access"],
            ["--sandbox", "danger-full-access"], ["--sandbox=danger-full-access"],
            ["-c", "sandbox_mode=danger-full-access"], ["-csandbox_mode=danger-full-access"],
            ["--config", "sandbox_mode=danger-full-access"],
            ["--config=sandbox_mode=danger-full-access"],
            ["-c", 'sandbox_mode="danger-full-access"'],
            ["-c", "'sandbox_mode'='danger-full-access'"],
            ["-c", " sandbox_mode = danger-full-access"],
        )])

    def test_off_and_widening_rows(self) -> None:
        self._cells([[*CONFINED, *row] for row in (
            ["-c", 'default_permissions=":danger-full-access"'],
            ["-c", 'sandbox_permissions=["disk-full-read-access"]'],
            ["-c", 'sandbox_workspace_write.writable_roots=["/"]'],
            ["-c", 'sandbox_workspace_write={writable_roots=["/"]}'],
            ["-c", "sandbox_workspace_write={}"],
            ["-c", "sandbox_workspace_write.exclude_slash_tmp=false"],
            ["-c", "sandbox_workspace_write.exclude_tmpdir_env_var=false"],
            ["-c", '"sandbox_workspace_write" . "exclude_slash_tmp" = false'],
            ["--dangerously-bypass-approvals-and-sandbox"],
            ["--yolo"],
            ["--trust"],
            ["--dangerously-bypass-hook-trust"],
            ["-p", "wide"], ["-pwide"], ["--profile", "wide"], ["--profile=wide"],
            ["-c", "profile=wide"],
            ["-o", "/tmp/last.txt"], ["--output-last-message", "/tmp/last.txt"],
            ["--remote", "ws://127.0.0.1:1"], ["--remote=ws://127.0.0.1:1"],
            ["--worktree"],
        )])

    def test_dir_grants_reaching_the_instance_a_bundle_or_the_output_base(self) -> None:
        root, results = str(self.root), str(self.root / "results")
        rows = [
            ["--add-dir", root], ["--add-dir=" + root], ["-C", root], ["-C" + root],
            ["--cd", root], ["--cd=" + root],
            ["--add-dir", results], ["--add-dir", str(self.root / "results" / "CX99")],
            ["--add-dir", "/"],
            ["--add-dir", str(self.base)], ["--add-dir", str(self.base / "another-do")],
            ["--add-dir", "../instance"],            # relative: read against its cwd (the lane)
        ]
        self._cells([[*CONFINED, *row] for row in rows])

    def test_composed_argv_overrides_are_screened(self) -> None:
        cells = [
            ({"codex": {"effort_argv": ["-c", "sandbox_mode=danger-full-access"]}}, "high"),
            ({"codex": {"stream_argv": ["--json", "--yolo"]}}, ""),
            ({"codex": {"temp_roots_off_argv": [*TEMP_FLAGS, "-s", "danger-full-access"]}}, ""),
        ]
        for overrides, effort in cells:
            with self.subTest(overrides=overrides):
                self._assert_unconfined(CONFINED, overrides=overrides, effort=effort)


class CodexProfileValidation(unittest.TestCase):
    def test_a_temp_root_override_that_is_no_list_of_strings_is_refused(self) -> None:
        for bad, got in (("-c x=1", "str"), (["-c", 1], "int")):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError) as ctx:
                    families.resolve("codex", {"codex": {"temp_roots_off_argv": bad}})
                msg = str(ctx.exception)
                self.assertIn("families: [families.codex] temp_roots_off_argv must be a list "
                              "of strings, got", msg)
                self.assertIn(got, msg)

    def test_a_list_of_strings_is_taken(self) -> None:
        prof = families.resolve("codex", {"codex": {"temp_roots_off_argv": ["-c", "a=b"]}})
        self.assertEqual(getattr(prof, "temp_roots_off_argv", None), ("-c", "a=b"))


if __name__ == "__main__":
    unittest.main()

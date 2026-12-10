"""The gemini Do builder's confinement: read from its argv, held on in its environment, and
checked against every `.env` gemini-cli may load (#1032).

Before: a gemini builder's argv was never read (`_unconfined_why` returned "" for gemini), so
an argv with no `-s` / `--sandbox`, or one that switched it off, launched without a word. Its
launch env was only an overlay on the driver's own, so an inherited `GEMINI_SANDBOX=false` or
`SANDBOX=1` switched gemini-cli's sandbox off under a `-s` argv; and a `.env` gemini-cli loads
(in the lane, an ancestor of it, or `$HOME`) could do the same. Now:

* the argv read is the one `_invoke` spawns, `[families.gemini]` overrides included; with no
  `-s` / `--sandbox`, or with one that switches it off, the Do prints its one "ran unconfined"
  line naming gemini;
* under a `-s` argv, the effective env (`leaves._leaf_env` of the recorded overlay and
  `drop_env`) holds `GEMINI_SANDBOX=true`, or the inherited value when it already switches the
  sandbox on (`docker`), and never `SANDBOX`;
* a `.env` in the fixed search set (the lane's `.gemini/.env` and `.env`, the same two in each
  ancestor, `$HOME`'s two) that names `GEMINI_SANDBOX` or `SANDBOX` prints the line, at launch
  and before a retry;
* an operator `--include-directories` that covers the instance root, another bundle or the
  output base prints the line; the driver's own grants (this bundle, this Do's output
  directory) do not.

Offline fixture (the brief's): a temp instance beside a local git target whose `.gitignore`
ignores `.env` and `.gemini/`, `driver.advance` from PLANNED in a lane, `HOME` pointed at a
temp dir, the builder faked by monkeypatching `leaves._invoke_leaf_resilient` (it records
`workdir`, `extra_argv`, `env`, `drop_env` and a call count). A lane `.env` is planted in a
lane an earlier Do left, which the next Do's reset keeps (it cleans without `-x`). Only
modules on `main` are imported, so with the production change reverted every red cell loads
and fails on an assertion; the clean `-s`, `docker` and driver-only-grant cells are green
either way (guards).

Run from the template root:  PYTHONPATH=src python3 -m unittest tests.test_builder_sandbox_gemini
"""

from __future__ import annotations

import io
import os
import re
import shutil
import subprocess as sp
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import driver, leaves, state
from pdca_harness.config import Config, LeafConfig

OUT_ENV = "PDCA_DO_OUTPUT"
TEST_FILE = "tests/test_x.py"
CONFINED = ["gemini", "-s"]
SWITCH_KEY = re.compile(r"^\s*(?:export\s+)?(?:GEMINI_SANDBOX|SANDBOX)\s*[=:]",
                        re.IGNORECASE | re.MULTILINE)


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
        reviewer=LeafConfig(mode="stub", family="gemini"),
        base_remote="origin",
    )


def _real(p) -> Path:
    return Path(os.path.realpath(p))


def _stage(dest: Path) -> None:
    (dest / "patch.diff").write_text("--- a/f\n+++ b/f\n@@ staged @@\n", encoding="utf-8")
    (dest / "build-notes.md").write_text("# notes\n", encoding="utf-8")
    (dest / TEST_FILE).parent.mkdir(parents=True, exist_ok=True)
    (dest / TEST_FILE).write_text("def test_x():\n    assert True\n", encoding="utf-8")


class _Fake:
    """`leaves._invoke_leaf_resilient`, faked: one builder run. Records what it was launched
    with and the effective env it would start the child with (`leaves._leaf_env` of the
    overlay and `drop_env`, under this process's environment at launch), asks for one prompt
    per entry of ``attempts`` (calling each, when callable, after its prompt), stages the
    outputs into ``$PDCA_DO_OUTPUT`` and exits 0. ``calls`` is the call count."""

    def __init__(self, attempts=(None,)) -> None:
        self.attempts = attempts
        self.calls: list[dict] = []

    def __call__(self, leaf, workdir, prompt, **kw):
        env = dict(kw.get("env") or {})
        drop = tuple(kw.get("drop_env") or ())
        rec = {"workdir": _real(workdir), "extra": list(kw.get("extra_argv") or []),
               "env": env, "drop_env": drop, "effective": leaves._leaf_env(env, drop) or {}}
        self.calls.append(rec)
        for n, between in enumerate(self.attempts, start=1):
            if callable(prompt):
                prompt(n)
            if between is not None:
                between()
        out = env.get(OUT_ENV)
        if out:
            _stage(Path(out))
        return None


class _Lane(unittest.TestCase):
    """A temp instance root beside a local git target; one PLANNED bundle per Do, advanced by
    `driver.advance` in a lane worktree (`<tmp>/checkout.pdca-wt`), with `HOME` at
    `<tmp>/home`."""

    def setUp(self) -> None:
        self.tmp = _real(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        # The search set runs up to `/`: a host `.env` above the temp dir that names either key
        # would make every cell print the line, so such a host cannot run these cells.
        for a in self.tmp.parents:
            for name in (".env", ".gemini/.env"):
                with_key = a / name
                try:
                    if SWITCH_KEY.search(with_key.read_text(encoding="utf-8", errors="replace")):
                        self.skipTest(f"{with_key} on this host names GEMINI_SANDBOX/SANDBOX")
                except OSError:
                    pass
        self.root = self.tmp / "instance"
        self.root.mkdir()
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.primary = self.tmp / "checkout"
        origin = self.tmp / "origin.git"
        sp.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        sp.run(["git", "clone", "-q", str(origin), str(self.primary)], check=True,
               capture_output=True)
        for args in (("config", "user.email", "t@example.com"), ("config", "user.name", "T"),
                     ("config", "commit.gpgsign", "false")):
            self._git(*args)
        (self.primary / "f").write_text("base\n", encoding="utf-8")
        # As a target repo ignores them: an ignored `.env` in the lane survives the next Do's
        # lane reset, which cleans without `-x` (worktree._reset).
        (self.primary / ".gitignore").write_text(".env\n.gemini/\n", encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        self._git("branch", "-M", "main")
        self._git("push", "-q", "-u", "origin", "main")
        self.wt = self.tmp / "checkout.pdca-wt"
        self.n = 0

    def _git(self, *a: str) -> str:
        return sp.run(["git", "-C", str(self.primary), *a], check=True, capture_output=True,
                      text=True).stdout

    def _setup(self, argv: list[str], *, effort: str = "",
               overrides: dict | None = None) -> Path:
        """A config for a gemini command builder with ``argv``, and a fresh PLANNED bundle."""
        self.cfg = _cfg(self.root, LeafConfig(mode="command", family="gemini", argv=list(argv),
                                              effort=effort))
        self.cfg.repo_checkouts = {"org/repo": str(self.primary)}
        if overrides:
            self.cfg.families = overrides
        self.n += 1
        d = self.cfg.bundle(f"GM{self.n}")
        d.mkdir(parents=True)
        (d / "brief.md").write_text(
            "- **Slug:** sandbox\n- **Repo + branch target:** org/repo @ main\n"
            f"- **Test file:** {TEST_FILE}\n", encoding="utf-8")
        return d

    def _launch(self, argv: list[str], *, environ: dict | None = None,
                fake: _Fake | None = None, **kw) -> tuple[dict, str, Path]:
        """One Do of a builder with ``argv`` under ``environ`` laid over this process's
        environment (``GEMINI_SANDBOX`` and ``SANDBOX`` taken out first; ``HOME`` at the temp
        home): its launch record, stderr and bundle."""
        d = self._setup(argv, **kw)
        fake = fake or _Fake()
        err, raised = io.StringIO(), None
        with mock.patch.dict(os.environ, {"HOME": str(self.home)}):
            for key in ("GEMINI_SANDBOX", "SANDBOX"):
                os.environ.pop(key, None)
            os.environ.update(environ or {})
            with mock.patch.object(leaves, "_invoke_leaf_resilient", fake), \
                    mock.patch.object(leaves.time, "sleep"), \
                    redirect_stderr(err), redirect_stdout(io.StringIO()):
                self.assertEqual(state.state(d), state.PLANNED)
                try:
                    driver.advance(d, self.cfg)
                except Exception as exc:  # noqa: BLE001 — every cell expects a launch
                    raised = exc
        self.assertEqual(len(fake.calls), 1, f"the builder was not launched once: {raised!r}\n"
                                             f"{err.getvalue()}")
        return fake.calls[0], err.getvalue(), d

    @staticmethod
    def _unconfined_lines(err: str) -> list[str]:
        return [ln for ln in err.splitlines() if "ran unconfined" in ln and "gemini" in ln]

    def _assert_line(self, err: str) -> str:
        lines = self._unconfined_lines(err)
        self.assertEqual(len(lines), 1, err)
        return lines[0]

    def _assert_no_line(self, err: str) -> None:
        self.assertEqual(self._unconfined_lines(err), [], err)

    def _lane_with(self, rel: str, text: str) -> None:
        """Make the lane with a clean Do first, then plant ``rel`` in it, as a builder of that
        earlier Do could have."""
        _rec, err, _d = self._launch(CONFINED)
        self._assert_no_line(err)
        self.assertTrue(self.wt.is_dir(), "the earlier Do left no lane")
        (self.wt / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.wt / rel).write_text(text, encoding="utf-8")


class GeminiArgv(_Lane):
    def test_a_confined_argv_in_a_clean_environment_prints_no_line(self) -> None:
        # Guard: green before and after.
        for argv in (CONFINED, ["gemini", "--sandbox"], ["gemini", "--sandbox=true"],
                     ["gemini", "-ys"]):
            with self.subTest(argv=argv):
                rec, err, _d = self._launch(argv)
                self.assertEqual(rec["workdir"], _real(self.wt))
                self._assert_no_line(err)

    def test_an_argv_without_the_sandbox_or_switching_it_off_prints_the_line(self) -> None:
        for argv in (["gemini"], ["gemini", "--yolo"], ["gemini", "--sandbox=false"],
                     ["gemini", "-s", "--no-sandbox"], ["gemini", "-s", "false"],
                     ["gemini", "--", "-s"]):
            with self.subTest(argv=argv):
                _rec, err, _d = self._launch(argv)
                self._assert_line(err)

    def test_a_families_override_is_read_in_the_composed_argv(self) -> None:
        # `[families.gemini]` adds `--no-sandbox` through the `effort` mapping: the argv as
        # spawned switches the sandbox off, though the builder's own argv carries `-s`.
        _rec, err, _d = self._launch(CONFINED, effort="high",
                                     overrides={"gemini": {"effort_argv": ["--no-sandbox"]}})
        self._assert_line(err)


class GeminiEnvPin(_Lane):
    def test_an_inherited_gemini_sandbox_false_is_pinned_true(self) -> None:
        rec, err, _d = self._launch(CONFINED, environ={"GEMINI_SANDBOX": "false"})
        self.assertEqual(rec["effective"].get("GEMINI_SANDBOX"), "true")
        self._assert_no_line(err)

    def test_an_inherited_sandbox_is_dropped(self) -> None:
        rec, err, _d = self._launch(CONFINED, environ={"SANDBOX": "1"})
        self.assertFalse("SANDBOX" in rec["effective"], "the effective env holds SANDBOX")
        self._assert_no_line(err)

    def test_an_inherited_value_that_switches_the_sandbox_on_is_kept(self) -> None:
        # Guard: green before and after.
        rec, err, _d = self._launch(CONFINED, environ={"GEMINI_SANDBOX": "docker"})
        self.assertEqual(rec["effective"].get("GEMINI_SANDBOX"), "docker")
        self._assert_no_line(err)


class GeminiDotenv(_Lane):
    PLANT = "GEMINI_SANDBOX=false\n"

    def _assert_named(self, err: str, path: Path) -> None:
        line = self._assert_line(err)
        self.assertIn(str(path), line)

    def test_a_lane_dotenv_prints_the_line(self) -> None:
        self._lane_with(".env", self.PLANT)
        _rec, err, _d = self._launch(CONFINED)
        self.assertTrue((self.wt / ".env").is_file(), "the lane reset removed the .env")
        self._assert_named(err, self.wt / ".env")

    def test_a_lane_gemini_dotenv_prints_the_line(self) -> None:
        self._lane_with(".gemini/.env", self.PLANT)
        _rec, err, _d = self._launch(CONFINED)
        self._assert_named(err, self.wt / ".gemini" / ".env")

    def test_an_ancestor_dotenv_prints_the_line(self) -> None:
        (self.wt.parent / ".env").write_text(self.PLANT, encoding="utf-8")
        _rec, err, _d = self._launch(CONFINED)
        self._assert_named(err, self.wt.parent / ".env")

    def test_a_home_dotenv_prints_the_line(self) -> None:
        (self.home / ".env").write_text(self.PLANT, encoding="utf-8")
        _rec, err, _d = self._launch(CONFINED)
        self._assert_named(err, self.home / ".env")

    def test_a_dotenv_naming_neither_key_prints_no_line(self) -> None:
        # Guard: green before and after.
        (self.home / ".env").write_text("GEMINI_API_KEY=x\nGEMINI_SANDBOX_IMAGE=y\n",
                                        encoding="utf-8")
        self._lane_with(".env", "# SANDBOX is not set here\nFOO=1\n")
        _rec, err, _d = self._launch(CONFINED)
        self._assert_no_line(err)

    def test_a_dotenv_planted_before_a_retry_prints_the_line(self) -> None:
        # The first attempt plants `SANDBOX=1` in its lane; the retry's gemini-cli would load it.
        def plant() -> None:
            (self.wt / ".env").write_text("SANDBOX=1\n", encoding="utf-8")
        _rec, err, _d = self._launch(CONFINED, fake=_Fake(attempts=(plant, None)))
        self._assert_named(err, self.wt / ".env")


class GeminiWidening(_Lane):
    def test_only_the_driver_grants_print_no_line(self) -> None:
        # Guard: green before and after. The bundle (#230, kept for gemini) and the output dir.
        rec, err, d = self._launch(CONFINED)
        out = rec["env"][OUT_ENV]
        self.assertEqual(rec["extra"], ["--include-directories", str(d),
                                        "--include-directories", out])
        self._assert_no_line(err)

    def test_an_operator_grant_of_the_instance_root_prints_the_line(self) -> None:
        for name, value in (("root", lambda: str(self.root)),
                            ("root=", lambda: f"--include-directories={self.root}"),
                            ("other bundle", lambda: str(self.root / "results" / "issue_X")),
                            ("output base", lambda: str(self.tmp / "instance.pdca-do"))):
            with self.subTest(grant=name):
                v = value()
                argv = [*CONFINED, v] if v.startswith("--") else \
                    [*CONFINED, "--include-directories", v]
                _rec, err, _d = self._launch(argv)
                self._assert_line(err)


if __name__ == "__main__":
    unittest.main()

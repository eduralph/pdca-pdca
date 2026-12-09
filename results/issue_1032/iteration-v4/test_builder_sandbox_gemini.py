"""The gemini Do builder's confinement: read from its argv, held on in its environment, and
checked against every `.env` gemini-cli may load (#1032).

Before: a gemini builder's argv was never read (`_unconfined_why` returned "" for gemini), so
an argv with no `-s` / `--sandbox`, or one that switched it off, launched without a word. Its
launch env was only an overlay on the driver's own, so an inherited `GEMINI_SANDBOX=false` or
`SANDBOX=1` switched gemini-cli's sandbox off under a `-s` argv; and a `.env` gemini-cli loads
(in the lane, an ancestor of it, or `$HOME`) could do the same. Now:

* the argv read is the one `_invoke` spawns, `[families.gemini]` overrides included; with no
  `-s` / `--sandbox`, or with one that switches it off (`--no-sandbox`, `--sandbox=false`,
  `-s false`, the alias's long form `--no-s`), the Do prints its one "ran unconfined" line
  naming gemini;
* under a `-s` argv, the effective env (`leaves._leaf_env` of the recorded overlay and
  `drop_env`) holds `GEMINI_SANDBOX=true`, or the inherited value when it already switches the
  sandbox on (`docker`), and never `SANDBOX`; and the builder the real `_invoke` spawns starts
  with exactly that. An argv that also switches the sandbox off is not pinned: it keeps the
  `GEMINI_SANDBOX` it inherits, so the operator's `--no-sandbox` stands, and prints the line;
* a `.env` in the fixed search set (the lane's `.gemini/.env` and `.env`, the same two in each
  ancestor, `$HOME`'s two) that names `GEMINI_SANDBOX` or `SANDBOX` prints the line, at launch
  and before a retry, whatever blanks stand around the key in a line dotenv (gemini-cli's
  parser) reads: a byte order mark, `\\v`, a no-break space, a U+2028 line end. The key counts
  in the case the environment reads it in: `sandbox=demo` is another variable in a POSIX
  environment (no line), and `SANDBOX` in a Windows one (the line; driven on this host by a
  Windows `PATHEXT`, as the publisher's Windows lookups are);
* an operator `--include-directories` that covers the instance root, another bundle or the
  output base prints the line; the driver's own grants (this bundle, this Do's output
  directory) do not, unless a link in one leads out of it. A directory is read as gemini-cli
  resolves it (`resolvePath`, then `path.resolve` against its cwd, then `decodeURIComponent`,
  then its links): `%USERPROFILE%` in any case and `~` read as gemini-cli's home
  (`GEMINI_CLI_HOME`, else `HOME`), `~user` as a relative path, a value trimmed as JavaScript
  trims, `%XX` escapes decoded.

Offline fixture (the brief's): a temp instance beside a local git target whose `.gitignore`
ignores `.env` and `.gemini/`, `driver.advance` from PLANNED in a lane, `HOME` pointed at a
temp dir, the builder faked by monkeypatching `leaves._invoke_leaf_resilient` (it records
`workdir`, `extra_argv`, `env`, `drop_env` and a call count). A lane `.env` is planted in a
lane an earlier Do left, which the next Do's reset keeps (it cleans without `-x`).
`GeminiSpawnedEnv` fakes nothing: the real `_invoke_leaf_resilient` and `_invoke` spawn a
stand-in builder script that records what it finds of both keys. Only modules on `main` are
imported, so with the production change reverted every red cell loads and fails on an
assertion; the clean `-s`, `docker`, no-key `.env`, other-case `.env` (POSIX) and
driver-only-grant cells are green either way (guards).

Run from the template root:  PYTHONPATH=src python3 -m unittest tests.test_builder_sandbox_gemini
"""

from __future__ import annotations

import io
import os
import shutil
import stat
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
CONFINED = ["gemini", "-s"]
#: Lines dotenv 17.1.0 (lib/main.js:36, the parser gemini-cli pins) reads as setting a sandbox
#: key — checked with that parser — each with blanks a `[ \t]` reading misses: a byte order
#: mark (before a value that switches the sandbox ON: the line counts whatever the value),
#: `\v`, `\f`, a no-break space, an ideographic space, JS's line ends U+2028 / U+2029 / `\r`
#: after a comment, a blank after `export`, a blank or a line end before `=`, a no-break
#: space after `:`.
DOTENV_SPELLINGS = (
    "\ufeffGEMINI_SANDBOX=true\n",
    "\x0bSANDBOX=1\n",
    "\x0cSANDBOX=1\n",
    "\u00a0SANDBOX=1\n",
    "\u3000GEMINI_SANDBOX=false\n",
    "# c\u2028SANDBOX=1\n",
    "# c\u2029SANDBOX=1\n",
    "# c\rSANDBOX=1",
    "export\x0bSANDBOX=1\n",
    "export\ufeffGEMINI_SANDBOX=false\n",
    "SANDBOX\ufeff=1\n",
    "SANDBOX\n=1\n",
    "SANDBOX:\u00a01\n",
)
#: A `.env` dotenv reads as setting neither key (checked with that parser): other keys, keys
#: that hold the name, a comment, a value.
DOTENV_NEITHER = ("GEMINI_API_KEY=x\nGEMINI_SANDBOX_IMAGE=y\n# SANDBOX=1\nMY_SANDBOX=1\n"
                  "FOO=SANDBOX=1\nSANDBOX_MOUNTS=/a:/b\n")
#: Lines dotenv reads as setting a sandbox key in another case (checked with that parser):
#: another variable where a name keeps its case (POSIX), the key itself where it does not
#: (Windows). The first is the round-3 reviewer's `$HOME/.env`.
DOTENV_OTHER_CASE = ("sandbox=demo\n", "gemini_sandbox=false\n", "Sandbox=1\n",
                     "GEMINI_sandbox=1\n", "export sandbox=1\n", "\ufeffsandbox=1\n")
#: A `PATHEXT` as Windows sets it, by which the driver knows a Windows environment.
WINDOWS_PATHEXT = ".COM;.EXE;.BAT;.CMD"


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


def _host_dotenv(p: Path) -> str:
    """Why the host's ``p``, above the temp dir, would make the driver print the line in every
    cell, or ``""``: one it cannot read, no regular file, or one that holds ``sandbox`` in any
    case — wider than the driver reads, so such a host skips rather than fails."""
    try:
        st = p.stat()
    except (FileNotFoundError, NotADirectoryError):
        return ""
    except OSError as exc:
        return f"{p} cannot be looked at ({exc})"
    if stat.S_ISDIR(st.st_mode):
        return ""
    if not stat.S_ISREG(st.st_mode) or st.st_size > (1 << 20):
        return f"{p} is no regular file, or a large one"
    try:
        text = p.read_bytes().decode("utf-8", errors="replace")
    except OSError as exc:
        return f"{p} cannot be read ({exc})"
    return f"{p} names sandbox" if "sandbox" in text.casefold() else ""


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
        made = tempfile.mkdtemp()
        self.tmp = _real(made)
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        # The search set runs up to `/`: a host `.env` above the temp dir that the driver would
        # count would make every cell print the line, so such a host cannot run these cells.
        for start in dict.fromkeys((Path(os.path.abspath(made)).parent, self.tmp.parent)):
            for a in (start, *start.parents):
                for name in (".env", ".gemini/.env"):
                    if why := _host_dotenv(a / name):
                        self.skipTest(f"{why}: this host cannot run the cells")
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

    def _do(self, d: Path, fake: _Fake | None, environ: dict | None = None
            ) -> tuple[str, BaseException | None]:
        """One Do of ``d`` under ``environ`` laid over this process's environment
        (``GEMINI_SANDBOX``, ``SANDBOX``, ``GEMINI_CLI_HOME`` and ``PATHEXT`` taken out first;
        ``HOME`` at the temp home): the builder faked by ``fake``, or spawned for real when
        None. Its stderr, and what it raised."""
        err, raised = io.StringIO(), None
        with mock.patch.dict(os.environ, {"HOME": str(self.home)}):
            for key in ("GEMINI_SANDBOX", "SANDBOX", "GEMINI_CLI_HOME", "PATHEXT"):
                os.environ.pop(key, None)
            os.environ.update(environ or {})
            with mock.patch.object(leaves, "_invoke_leaf_resilient",
                                   fake or leaves._invoke_leaf_resilient), \
                    mock.patch.object(leaves.time, "sleep"), \
                    redirect_stderr(err), redirect_stdout(io.StringIO()):
                self.assertEqual(state.state(d), state.PLANNED)
                try:
                    driver.advance(d, self.cfg)
                except Exception as exc:  # noqa: BLE001 — each cell says which it expects
                    raised = exc
        return err.getvalue(), raised

    def _launch(self, argv: list[str], *, environ: dict | None = None,
                fake: _Fake | None = None, **kw) -> tuple[dict, str, Path]:
        """One Do of a builder with ``argv`` under ``environ``: its launch record, stderr and
        bundle."""
        d = self._setup(argv, **kw)
        fake = fake or _Fake()
        err, raised = self._do(d, fake, environ)
        self.assertEqual(len(fake.calls), 1, f"the builder was not launched once: {raised!r}\n"
                                             f"{err}")
        return fake.calls[0], err, d

    @staticmethod
    def _unconfined_lines(err: str) -> list[str]:
        return [ln for ln in err.splitlines() if "ran unconfined" in ln and "gemini" in ln]

    def _assert_line(self, err: str) -> str:
        lines = self._unconfined_lines(err)
        self.assertEqual(len(lines), 1, err)
        return lines[0]

    def _assert_no_line(self, err: str) -> None:
        self.assertEqual(self._unconfined_lines(err), [], err)

    def _assert_named(self, err: str, path: Path) -> None:
        line = self._assert_line(err)
        self.assertIn(str(path), line)

    def _lane_with(self, rel: str, text: str) -> None:
        """Make the lane with a clean Do first, then plant ``rel`` in it, as a builder of that
        earlier Do could have."""
        _rec, err, _d = self._launch(CONFINED)
        self._assert_no_line(err)
        self.assertTrue(self.wt.is_dir(), "the earlier Do left no lane")
        (self.wt / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.wt / rel).write_bytes(text.encode("utf-8"))


class GeminiArgv(_Lane):
    def test_a_confined_argv_in_a_clean_environment_prints_no_line(self) -> None:
        # Guard: green before and after.
        for argv in (CONFINED, ["gemini", "--sandbox"], ["gemini", "--sandbox=true"],
                     ["gemini", "-ys"], ["gemini", "--s"]):
            with self.subTest(argv=argv):
                rec, err, _d = self._launch(argv)
                self.assertEqual(rec["workdir"], _real(self.wt))
                self._assert_no_line(err)

    def test_an_argv_without_the_sandbox_or_switching_it_off_prints_the_line(self) -> None:
        # The line, and no pin: the environment holds no GEMINI_SANDBOX the driver set, so an
        # argv that switches the sandbox off after a `-s` is not switched back on behind it.
        for argv in (["gemini"], ["gemini", "--yolo"], ["gemini", "--sandbox=false"],
                     ["gemini", "-s", "--no-sandbox"], ["gemini", "-s", "false"],
                     ["gemini", "--", "-s"], ["gemini", "-s", "--no-s"],
                     ["gemini", "--s=false"], ["gemini", "--s", "false"]):
            with self.subTest(argv=argv):
                rec, err, _d = self._launch(argv)
                self._assert_line(err)
                # Only the one value is shown on a failure, never the whole environment.
                self.assertIsNone(rec["effective"].get("GEMINI_SANDBOX"))

    def test_the_reason_stays_on_its_one_line(self) -> None:
        # A word with a line end in it (`\n`, or a NEL, which Python's `splitlines` takes for
        # one) is shown JSON-quoted, so the whole reason is on the one line.
        for word in ("--sandbox=a\nb", "--sandbox=\x85"):
            with self.subTest(word=word):
                _rec, err, _d = self._launch(["gemini", "-s", word])
                self.assertIn("switches the sandbox off", self._assert_line(err))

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

    def test_an_argv_switching_the_sandbox_off_keeps_what_it_inherits(self) -> None:
        # The pin follows the argv's reading: one that switches the sandbox off after its `-s`
        # (gemini-cli's parser takes the last word), itself or through a `[families.gemini]`
        # override, is not pinned. The inherited GEMINI_SANDBOX stays as the operator set it,
        # the line is printed, and SANDBOX is dropped all the same.
        off = {"gemini": {"effort_argv": ["--no-sandbox"]}}
        for name, argv, kw in (("--no-sandbox", ["gemini", "-s", "--no-sandbox"], {}),
                               ("--no-s", ["gemini", "-s", "--no-s"], {}),
                               ("-s5", ["gemini", "-s", "-s5"], {}),
                               ("--sandbox=false", ["gemini", "-s", "--sandbox=false"], {}),
                               ("override", CONFINED, {"effort": "high", "overrides": off})):
            with self.subTest(argv=name):
                rec, err, _d = self._launch(argv, environ={"GEMINI_SANDBOX": "false",
                                                           "SANDBOX": "1"}, **kw)
                self.assertEqual(rec["effective"].get("GEMINI_SANDBOX"), "false")
                self.assertFalse("SANDBOX" in rec["effective"], "the effective env holds SANDBOX")
                self._assert_line(err)

    def test_an_inherited_value_is_read_as_gemini_cli_reads_it(self) -> None:
        # gemini-cli lower-cases GEMINI_SANDBOX and trims it as JavaScript trims
        # (sandboxConfig.ts:52-58 @ 47337ee): a byte order mark goes, so `\ufeffDOCKER` is
        # docker and is kept; a `\x1c` stays, so `\x1cdocker` names no backend (gemini-cli
        # would refuse to start) and is pinned.
        for inherited, want in (("\ufeffDOCKER", "\ufeffDOCKER"), ("\x1cdocker", "true")):
            with self.subTest(inherited=inherited):
                rec, err, _d = self._launch(CONFINED, environ={"GEMINI_SANDBOX": inherited})
                self.assertEqual(rec["effective"].get("GEMINI_SANDBOX"), want)
                self._assert_no_line(err)


class GeminiSpawnedEnv(_Lane):
    """The environment the gemini builder is actually started with. Nothing is faked: the real
    `_invoke_leaf_resilient` and `_invoke` spawn a stand-in builder (a `/bin/sh` script) that
    records what it finds of `GEMINI_SANDBOX` and `SANDBOX`, then stages the outputs."""

    def setUp(self) -> None:
        super().setUp()
        if not os.access("/bin/sh", os.X_OK):
            self.skipTest("needs /bin/sh for the stand-in builder")
        self.record = self.tmp / "env-seen"
        self.script = self.tmp / "pdca-test-gemini"
        self.script.write_text(
            "#!/bin/sh\n"
            f"{{ printf 'GEMINI_SANDBOX=%s\\n' \"${{GEMINI_SANDBOX-<unset>}}\"\n"
            f"  printf 'SANDBOX=%s\\n' \"${{SANDBOX-<unset>}}\"; }} > '{self.record}'\n"
            'mkdir -p "$PDCA_DO_OUTPUT/tests"\n'
            "printf '%s\\n' '--- a/f' '+++ b/f' '@@ staged @@' > \"$PDCA_DO_OUTPUT/patch.diff\"\n"
            "printf '# notes\\n' > \"$PDCA_DO_OUTPUT/build-notes.md\"\n"
            "printf 'def test_x():\\n    assert True\\n' > \"$PDCA_DO_OUTPUT/tests/test_x.py\"\n",
            encoding="utf-8")
        self.script.chmod(0o755)

    def test_the_spawned_builder_holds_the_sandbox_on(self) -> None:
        d = self._setup([str(self.script), "-s"])
        err, raised = self._do(d, None, {"GEMINI_SANDBOX": "false", "SANDBOX": "1"})
        self.assertIsNone(raised, err)
        self.assertTrue(self.record.is_file(), f"the stand-in builder never ran\n{err}")
        seen = dict(ln.split("=", 1) for ln in self.record.read_text(encoding="utf-8")
                    .splitlines())
        self.assertEqual(seen, {"GEMINI_SANDBOX": "true", "SANDBOX": "<unset>"}, err)
        self.assertEqual(state.state(d), state.BUILT, err)
        self._assert_no_line(err)


class GeminiDotenv(_Lane):
    PLANT = "GEMINI_SANDBOX=false\n"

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

    def test_a_dotenv_line_dotenv_reads_prints_the_line_whatever_its_blanks(self) -> None:
        # The line dotenv reads, behind blanks a `[ \t]` reading misses (the byte order mark
        # before an enabling value among them): each in the lane `.env`, which the lane resets
        # in between keep.
        self._lane_with(".env", "FOO=1\n")
        for text in DOTENV_SPELLINGS:
            with self.subTest(text=text):
                (self.wt / ".env").write_bytes(text.encode("utf-8"))
                _rec, err, _d = self._launch(CONFINED)
                self._assert_named(err, self.wt / ".env")

    def test_a_dotenv_naming_neither_key_prints_no_line(self) -> None:
        # Guard: green before and after.
        (self.home / ".env").write_text(DOTENV_NEITHER, encoding="utf-8")
        self._lane_with(".env", "# SANDBOX is not set here\nFOO=1\n")
        _rec, err, _d = self._launch(CONFINED)
        self._assert_no_line(err)

    @unittest.skipIf(os.name == "nt", "Windows reads a variable's name in any case")
    def test_a_dotenv_key_in_another_case_prints_no_line_where_case_counts(self) -> None:
        # Guard: green before and after (red on the round-3 reading, which ignored case on
        # every host). In a POSIX environment `sandbox` is another variable: gemini-cli sets it
        # beside SANDBOX, and its sandbox checks read SANDBOX and GEMINI_SANDBOX, so its builder
        # still runs sandboxed. The reviewer's `$HOME/.env` first, then each spelling in the
        # lane `.env`.
        (self.home / ".env").write_text(DOTENV_OTHER_CASE[0], encoding="utf-8")
        _rec, err, _d = self._launch(CONFINED)
        self._assert_no_line(err)
        self._lane_with(".env", "FOO=1\n")
        for text in DOTENV_OTHER_CASE:
            with self.subTest(text=text):
                (self.wt / ".env").write_bytes(text.encode("utf-8"))
                _rec, err, _d = self._launch(CONFINED)
                self._assert_no_line(err)

    def test_a_dotenv_key_in_another_case_prints_the_line_where_case_does_not(self) -> None:
        # In a Windows environment, which reads a name in any case (known here by its
        # PATHEXT, as the publisher's Windows lookups are driven on a POSIX host),
        # `sandbox=demo` sets SANDBOX: each spelling prints the line, naming its file.
        windows = {"PATHEXT": WINDOWS_PATHEXT}
        (self.home / ".env").write_text(DOTENV_OTHER_CASE[0], encoding="utf-8")
        _rec, err, _d = self._launch(CONFINED, environ=windows)
        self._assert_named(err, self.home / ".env")
        (self.home / ".env").write_text("FOO=1\n", encoding="utf-8")
        self._lane_with(".env", "FOO=1\n")
        for text in DOTENV_OTHER_CASE:
            with self.subTest(text=text):
                (self.wt / ".env").write_bytes(text.encode("utf-8"))
                _rec, err, _d = self._launch(CONFINED, environ=windows)
                self._assert_named(err, self.wt / ".env")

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

    def test_a_grant_is_read_as_gemini_cli_resolves_it(self) -> None:
        # Each reaches the instance root `<tmp>/instance` only once read as gemini-cli reads it
        # (resolvePath.ts:10-26, workspaceContext.ts:137-138, core paths.ts:502-516 @ 47337ee),
        # from the lane `<tmp>/checkout.pdca-wt`, with HOME at `<tmp>/home`.
        for name, value, environ in (
                ("%USERPROFILE%", "%USERPROFILE%/../instance", None),
                ("%userprofile%", "%userprofile%/../instance", None),
                ("~user is no home", "~root/../../instance", None),
                ("GEMINI_CLI_HOME", "~/instance", {"GEMINI_CLI_HOME": str(self.tmp)}),
                ("a BOM JavaScript trims", "\ufeff" + str(self.root), None),
                ("a NEL JavaScript keeps", "\x85/../../instance", None),
                ("%XX decoded", "%2e%2e/instance", None),
                ("%2F decoded", "x%2F..%2F..%2Finstance", None)):
            with self.subTest(grant=name):
                _rec, err, _d = self._launch([*CONFINED, f"--include-directories={value}"],
                                             environ=environ)
                self.assertIn("instance root", self._assert_line(err))

    def test_a_grant_the_driver_cannot_read_prints_the_line(self) -> None:
        # `%00` decodes to a NUL, which no path holds: it counts, and the Do still launches.
        _rec, err, _d = self._launch([*CONFINED, "--include-directories=%00"])
        self.assertIn("cannot read", self._assert_line(err))

    def test_a_grant_gemini_cli_resolves_elsewhere_prints_no_line(self) -> None:
        # Guard: green before and after. Read as gemini-cli reads them, none reaches what the
        # driver fences: `<tmp>/home/work`, `<tmp>/home`, `<lane>/~root/x`, `<tmp>/elsewhere`.
        for value in ("%USERPROFILE%/work", "~/work", "~", "~root/x", "%2e%2e/elsewhere"):
            with self.subTest(grant=value):
                _rec, err, _d = self._launch([*CONFINED, f"--include-directories={value}"])
                self._assert_no_line(err)

    def test_a_grant_through_a_link_in_the_bundle_prints_the_line(self) -> None:
        # `<bundle>/escape` lies in this bundle as written, but is the instance root once its
        # link is read, which gemini-cli does last (core paths.ts:516 @ 47337ee): it is no
        # grant of the driver's.
        d = self._setup(CONFINED)
        (d / "escape").symlink_to(self.root, target_is_directory=True)
        self.cfg.builder.argv = [*CONFINED, f"--include-directories={d / 'escape'}"]
        fake = _Fake()
        err, raised = self._do(d, fake)
        self.assertEqual(len(fake.calls), 1, f"the builder was not launched once: {raised!r}")
        self.assertIn("instance root", self._assert_line(err))


class GeminiIncludeDirReading(unittest.TestCase):
    """The production reading of a gemini `--include-directories` value, one row per rule, each
    the directory gemini-cli @ 47337ee resolves it to before it reads links (checked in node
    against gemini-cli's own code: resolvePath.ts, `coerceCommaSeparated` in config.ts,
    workspaceContext.ts, core paths.ts), from the cwd `/w/lane` with the home `/h/u`."""

    ROWS = (
        ("%USERPROFILE%/../instance", "/h/instance"),   # its home, in any case
        ("%UserProfile%x", "/h/ux"),
        ("~", "/h/u"),
        ("~/a/./b/../c/", "/h/u/a/c"),
        ("~root/../../i", "/w/i"),                      # `~user` is no home: relative
        ("a/../../x", "/w/x"),
        ("//x//y/", "/x/y"),
        ("/..", "/"),
        ("%2e%2e/instance", "/w/instance"),             # escapes decoded, then resolved
        ("%2e%2e%2F%2e%2e%2Fi", "/i"),
        ("%zz/%2e%2e", "/w/lane/%zz/%2e%2e"),           # a bad escape: nothing decoded
        ("%e2%82/%2e%2e", "/w/lane/%e2%82/%2e%2e"),     # no UTF-8: nothing decoded
        ("%2525", "/w/lane/%25"),                       # decoded once
    )

    def test_a_value_resolves_as_gemini_cli_resolves_it(self) -> None:
        resolve = getattr(families, "gemini_include_dir", None)
        self.assertIsNotNone(resolve, "no reading of a gemini --include-directories value")
        for value, want in self.ROWS:
            with self.subTest(value=value):
                self.assertEqual(resolve(value, "/w/lane", "/h/u"), want)
        self.assertEqual(resolve("~/x", "/w/lane", ""), "/x")   # an empty home, as node has it

    def test_a_list_is_split_and_trimmed_as_javascript_trims(self) -> None:
        dirs = getattr(families, "gemini_dirs", None)
        self.assertIsNotNone(dirs, "no reading of gemini's --include-directories")
        self.assertEqual(dirs(["gemini", "--include-directories", "\ufeff/x, \x85y ,,z\u3000"]),
                         [("--include-directories", "/x"), ("--include-directories", "\x85y"),
                          ("--include-directories", "z")])

    def test_the_home_is_gemini_cli_home_first(self) -> None:
        home = getattr(leaves, "_gemini_home", None)
        self.assertIsNotNone(home, "no reading of gemini-cli's home")
        self.assertEqual(home({"GEMINI_CLI_HOME": "/g", "HOME": "/h"}), "/g")
        self.assertEqual(home({"GEMINI_CLI_HOME": "", "HOME": "/h"}), "/h")
        self.assertEqual(home({"HOME": ""}), "")


if __name__ == "__main__":
    unittest.main()

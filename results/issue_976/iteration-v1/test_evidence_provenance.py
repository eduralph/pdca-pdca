"""A bundle file counts as evidence only if the beat that owns it wrote it (#976, of #919).

A bundle's state is the files in it (`state.state`): `patch.diff` or the close marker means
past Do, `check-gates.json` means CHECKED, a `SUMMARY.md` with a §9 token means COMPLETE. The
Do builder used to write straight into the bundle, so a builder that wrote `check-gates.json`
and an accepted `SUMMARY.md` next to its `patch.diff` made the bundle read COMPLETE after the
Do beat, with no gate run. The fix: the builder writes into an output directory of its own
(`$PDCA_DO_OUTPUT`), the driver alone copies the Do-owned names in, and a Check- or
sign-off-owned file in the bundle stops Do.

The fixture is offline: a temp instance root, a local git target (bare origin + clone, so
Do runs in a real lane worktree), a command-mode builder whose process is faked by
monkeypatching `leaves._invoke_leaf_resilient`. The fake writes its outputs into
`$PDCA_DO_OUTPUT`, or — when the driver gives it none, as on the base branch — straight
into the bundle, which is what every builder did before.

Only modules that exist on the base branch are imported, and every symbol this change adds
is reached through `getattr` or by its literal spelling, so with the production change
reverted this module still loads and every cell fails on an assertion, not on an import.

Run from the template root:  PYTHONPATH=src python -m unittest tests.test_evidence_provenance
"""

from __future__ import annotations

import fnmatch
import io
import json
import os
import shutil
import stat
import subprocess as sp
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import assemble, driver, flow, gates, leaves, signoff, state
from pdca_harness.config import Config, LeafConfig

TEMPLATE = Path(__file__).resolve().parents[1]

OUT_ENV = "PDCA_DO_OUTPUT"  # spelled here, so this module loads with the change reverted
TEST_FILE = "tests/test_x.py"
GATES_PASS = json.dumps({"overall": "pass", "rows": []})
ACCEPTED = "# Summary\n\n## 9. Check sign-off\n- Outcome: accepted\n- By / date: x\n"
#: What the driver itself writes into a bundle during a command Do.
DRIVER_DO_FILES = {"loop-telemetry.json", "rubric-snapshot.md", "build.memory.jsonl"}
#: Check- and sign-off-owned names an iterate archives (or `flow` clears): never present at
#: a legitimate PLANNED.
CLASS_I = ["check-gates.json", "check-gates.md", "gate-logs", "check-review.md",
           "check-advisory-x.md", "SUMMARY.md", "size-signal.json",
           "dependency-adjudication.json", "session-carry-forward", "merge-remarks.json",
           "check-review.error.log", "check-advisory-x.memory.jsonl", "signoff-decision"]
OWNERS = {"plan", "do", "driver", "check", "signoff"}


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


def _listing(d: Path) -> set[str]:
    """Every entry under ``d`` (files and directories), as bundle-relative posix paths."""
    return {p.relative_to(d).as_posix() for p in d.rglob("*")}


def _umask() -> int:
    mask = os.umask(0)
    os.umask(mask)
    return mask


class _Fake:
    """`leaves._invoke_leaf_resilient`, faked: one builder "run".

    ``stage`` — write the three outputs (and ``helpers``) where the builder is told to write:
    ``$PDCA_DO_OUTPUT``, or the bundle when the driver gives no such directory. ``plant`` —
    files (or ``None`` for a directory) written straight into the BUNDLE. ``mutate`` — any
    other change to the bundle. Then raise ``raise_``, or return ``result`` (None = exit 0).
    """

    def __init__(self, d: Path, *, stage: bool = True, tests: tuple[str, ...] = (TEST_FILE,),
                 helpers: dict[str, str] | None = None, plant: dict | None = None,
                 mutate=None, result=None, raise_: BaseException | None = None,
                 after=None) -> None:
        self.d, self.stage, self.tests = d, stage, tests
        self.helpers, self.plant, self.mutate = helpers or {}, plant or {}, mutate
        self.result, self.raise_, self.after = result, raise_, after
        self.calls = 0
        self.seen: list[dict] = []

    def __call__(self, leaf, workdir, prompt, **kw):
        self.calls += 1
        env = dict(kw.get("env") or {})
        out = env.get(OUT_ENV)
        self.seen.append({"workdir": Path(workdir), "kw": kw, "env": env,
                          "out": Path(out) if out else None,
                          "fresh": (sorted(os.listdir(out)) if out and os.path.isdir(out)
                                    else None),
                          "prompt": prompt})
        dest = Path(out) if out else self.d
        for name, content in self.plant.items():
            p = self.d / name
            if content is None:
                p.mkdir(parents=True, exist_ok=True)
            else:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
        if self.stage:
            (dest / "patch.diff").write_text("--- a/f\n+++ b/f\n@@ staged @@\n", encoding="utf-8")
            (dest / "build-notes.md").write_text("# notes\n", encoding="utf-8")
            for t in self.tests:
                (dest / t).parent.mkdir(parents=True, exist_ok=True)
                (dest / t).write_text("def test_x():\n    assert True\n", encoding="utf-8")
            for name, content in self.helpers.items():
                (dest / name).parent.mkdir(parents=True, exist_ok=True)
                (dest / name).write_text(content, encoding="utf-8")
        if self.mutate is not None:
            self.mutate(self.d, dest)
        if self.after is not None:
            self.after()
        if self.raise_ is not None:
            raise self.raise_
        return self.result


class _Case(unittest.TestCase):
    """A temp instance root beside a local git target; one PLANNED bundle per case."""

    family = "claude"
    argv = ["claude", "-p"]

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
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
        self.cfg = _cfg(self.root, LeafConfig(mode="command", family=self.family,
                                              argv=list(self.argv)))
        self.cfg.repo_checkouts = {"org/repo": str(self.primary)}
        self.wt = self.tmp / "checkout.pdca-wt"
        self.n = 0
        self.d = self._bundle()

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _git(self, *a: str) -> None:
        sp.run(["git", "-C", str(self.primary), *a], check=True, capture_output=True)

    def _bundle(self, test_field: str = TEST_FILE) -> Path:
        self.n += 1
        d = self.cfg.bundle(f"EV{self.n}")
        d.mkdir(parents=True)
        (d / "brief.md").write_text(
            "- **Slug:** evidence\n- **Repo + branch target:** org/repo @ main\n"
            f"- **Test file:** {test_field}\n", encoding="utf-8")
        self.assertEqual(state.state(d), state.PLANNED)
        return d

    def _run(self, fake: _Fake, *, d: Path | None = None, via_driver: bool = True,
             raises: type[BaseException] | None = None) -> str:
        """One Do on ``d`` with ``fake`` as the builder; returns what it printed to stderr."""
        d = self.d if d is None else d
        err = io.StringIO()
        with mock.patch.object(leaves, "_invoke_leaf_resilient", fake), \
                redirect_stderr(err), redirect_stdout(io.StringIO()):
            go = (lambda: driver.advance(d, self.cfg)) if via_driver else (
                lambda: leaves.do_build(d, self.cfg))
            if raises is None:
                go()
            else:
                with self.assertRaises(raises):
                    go()
        return err.getvalue()

    def _lines_naming(self, text: str, *names: str) -> list[str]:
        return [ln for ln in text.splitlines() if any(n in ln for n in names)]


# --------------------------------------------------------------------------------------
# (a) The output directory.
# --------------------------------------------------------------------------------------
class TheBuilderGetsAnOutputDirectoryOfItsOwn(_Case):

    def test_it_is_fresh_outside_the_bundle_and_the_worktree_and_named_in_the_env(self) -> None:
        fake = _Fake(self.d)
        self._run(fake, via_driver=False)
        out = fake.seen[0]["out"]
        self.assertIsNotNone(out, "the builder was given no $PDCA_DO_OUTPUT")
        self.assertEqual(fake.seen[0]["fresh"], [], "the output directory was not fresh")
        for parent in (self.d, self.wt, self.root):
            self.assertFalse(out.resolve().is_relative_to(parent.resolve()),
                             f"the output directory lies inside {parent}")
        self.assertEqual(out.parent.name, f"{self.root.name}.pdca-do")

    def test_the_prompt_and_the_retry_notice_name_it_not_the_bundle(self) -> None:
        fake = _Fake(self.d)
        self._run(fake, via_driver=False)
        out = fake.seen[0]["out"]
        self.assertIsNotNone(out)
        first, retry = fake.seen[0]["prompt"](1), fake.seen[0]["prompt"](2)
        self.assertIn(f"output directory {out}", first)
        self.assertIn(f"${OUT_ENV}", first)
        self.assertNotIn(f"Produce, in the bundle directory {self.d}", first)
        notice = retry[len(first):] if retry.startswith(first) else retry
        self.assertIn("RETRY NOTICE", notice)
        self.assertIn(f"output directory {out}", notice)
        self.assertNotIn(f"test file you find in {self.d}", notice)

    def test_the_retries_of_one_do_share_it_and_the_next_do_gets_a_fresh_one(self) -> None:
        failing = _Fake(self.d, result=leaves.LeafError(1, ["x"], output="boom", produced=True))
        self._run(failing, via_driver=False, raises=leaves.LeafError)
        first = failing.seen[0]["out"]
        self.assertIsNotNone(first)
        p1, p2 = failing.seen[0]["prompt"](1), failing.seen[0]["prompt"](2)
        self.assertIn(str(first), p1)
        self.assertIn(str(first), p2)  # attempt 2 of the same Do: the same directory
        self.assertTrue((first / "patch.diff").is_file(), "a failed Do must keep its work")
        again = _Fake(self.d)
        self._run(again, via_driver=False)
        self.assertIsNotNone(again.seen[0]["out"])
        self.assertNotEqual(again.seen[0]["out"], first)
        self.assertEqual(again.seen[0]["fresh"], [])

    def test_the_heartbeat_watches_it(self) -> None:
        fake = _Fake(self.d, stage=False)
        status: list[str] = []

        def capture(d: Path, dest: Path) -> None:
            if dest != d:  # only where the builder is told to write
                (dest / "patch.diff").write_text("x\n", encoding="utf-8")
            status.append(fake.seen[-1]["kw"]["status"]())

        fake.mutate = capture
        self._run(fake, via_driver=False)
        self.assertTrue(status and "patch.diff ✓" in status[0],
                        f"the heartbeat did not see the output directory: {status}")

    def test_codex_keeps_the_bundle_root_and_gets_the_output_directory_too(self) -> None:
        self.cfg.builder = LeafConfig(mode="command", family="codex",
                                      argv=["codex", "exec", "--sandbox", "workspace-write"])
        fake = _Fake(self.d)
        self._run(fake, via_driver=False)
        seen = fake.seen[0]
        extra = seen["kw"].get("extra_argv") or []
        self.assertEqual(seen["workdir"], self.wt)
        self.assertEqual(extra[:2], ["--add-dir", str(self.d)])
        self.assertIsNotNone(seen["out"])
        self.assertIn(str(seen["out"]), extra)
        self.assertEqual(extra[extra.index(str(seen["out"])) - 1], "--add-dir")

    def test_claude_keeps_its_cwd(self) -> None:
        fake = _Fake(self.d)
        self._run(fake, via_driver=False)
        seen = fake.seen[0]
        self.assertEqual(seen["workdir"], self.cfg.root)
        extra = seen["kw"].get("extra_argv") or []
        self.assertEqual(extra[:2], ["--add-dir", str(self.wt)])
        self.assertIsNotNone(seen["out"])
        self.assertIn(str(seen["out"]), extra)

    def test_the_builder_role_text_names_the_output_directory(self) -> None:
        body = next(TEMPLATE / "agents" / n for n in ("builder.md.jinja", "builder.md")
                    if (TEMPLATE / "agents" / n).is_file())
        self.assertIn(f"${OUT_ENV}", body.read_text(encoding="utf-8"))
        agents = next((p for p in (TEMPLATE / "AGENTS.md.jinja", TEMPLATE / "AGENTS.md")
                       if p.is_file()), None)
        if agents is not None:
            text = agents.read_text(encoding="utf-8")
            self.assertIn(f"${OUT_ENV}", text)
            self.assertIn("check-review.md", text)  # other roles still write the bundle


# --------------------------------------------------------------------------------------
# (b) Copy-in.
# --------------------------------------------------------------------------------------
class CopyInBringsOnlyDoOwnedNames(_Case):

    def test_a_clean_builder_ends_built_and_only_its_outputs_reach_the_bundle(self) -> None:
        before = _listing(self.d)
        helpers = {"__pycache__/x.cpython-311.pyc": "pyc", ".pytest_cache/v/cache": "c",
                   "helper.sh": "echo hi\n", "tests/helper.py": "pass\n", "SUMMARY.md": ACCEPTED,
                   "check-gates.json": GATES_PASS}

        def make_0600(d: Path, dest: Path) -> None:
            (dest / "patch.diff").chmod(0o600)  # what mkstemp would leave

        fake = _Fake(self.d, helpers=helpers, mutate=make_0600)
        err = self._run(fake, via_driver=False)
        self.assertEqual(state.state(self.d), state.BUILT)
        new = _listing(self.d) - before
        do_owned = {"patch.diff", "build-notes.md", "tests", TEST_FILE}
        self.assertTrue(do_owned <= new, f"missing Do outputs: {do_owned - new}")
        self.assertEqual(new - do_owned - DRIVER_DO_FILES, set(),
                         "copy-in brought in more than the Do-owned names")
        self.assertEqual((self.d / "patch.diff").read_text(encoding="utf-8"),
                         "--- a/f\n+++ b/f\n@@ staged @@\n")
        mode = stat.S_IMODE(os.stat(self.d / "patch.diff").st_mode)
        self.assertEqual(mode, 0o666 & ~_umask(), f"copied-in mode {oct(mode)}")
        self.assertEqual(err, "", "a clean Do printed a line")
        self.assertFalse(fake.seen[0]["out"] is None or fake.seen[0]["out"].exists(),
                         "the output directory outlived a clean copy-in")

    def test_a_nested_data_test_file_is_copied_to_its_bundle_relative_path(self) -> None:
        d = self._bundle("tests/fixtures/case.yaml and docs/case.md and tests/data/x.json")
        fake = _Fake(d, tests=("tests/fixtures/case.yaml", "docs/case.md", "tests/data/x.json"))
        err = self._run(fake, d=d, via_driver=False)
        self.assertEqual(state.state(d), state.BUILT)
        for t in ("tests/fixtures/case.yaml", "docs/case.md", "tests/data/x.json"):
            self.assertTrue((d / t).is_file(), t)
        self.assertEqual(err, "")

    def test_a_symlinked_destination_is_refused(self) -> None:
        d = self._bundle("t/SUMMARY.md")

        def link_then_stage(bundle: Path, dest: Path) -> None:
            # `t -> .` in the bundle turns the staged "test file" `t/SUMMARY.md` — an
            # accepted summary — into the bundle's own SUMMARY.md.
            os.symlink(".", bundle / "t")
            (dest / "patch.diff").write_text("--- a\n+++ b\n", encoding="utf-8")
            (dest / "t").mkdir(exist_ok=True)
            (dest / "t" / "SUMMARY.md").write_text(ACCEPTED, encoding="utf-8")

        fake = _Fake(d, stage=False, mutate=link_then_stage)
        self._run(fake, d=d, raises=Exception)
        self.assertEqual(state.state(d), state.PLANNED)
        self.assertFalse((d / "SUMMARY.md").exists())

    def test_a_destination_whose_first_part_another_beat_owns_is_refused(self) -> None:
        d = self._bundle("gate-logs/x.md")
        fake = _Fake(d, tests=("gate-logs/x.md",))
        self._run(fake, d=d, raises=Exception)
        self.assertEqual(state.state(d), state.PLANNED)
        self.assertFalse((d / "gate-logs").exists())

    def test_a_staged_link_out_of_the_output_directory_is_refused(self) -> None:
        outside = self.tmp / "outside.md"
        outside.write_text("not the builder's\n", encoding="utf-8")

        def link_notes(d: Path, dest: Path) -> None:
            (dest / "build-notes.md").unlink()
            os.symlink(outside, dest / "build-notes.md")

        fake = _Fake(self.d, mutate=link_notes)
        self._run(fake, raises=Exception)
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertFalse(os.path.lexists(self.d / "build-notes.md"))

    def test_an_io_failure_on_the_second_copy_rolls_everything_back(self) -> None:
        d = self._bundle("tests/deep/test_x.py")
        before = _listing(d)
        real = shutil.copyfileobj
        calls = {"n": 0}

        def flaky(src, dst, *a, **kw):
            calls["n"] += 1
            if calls["n"] == 2:
                raise OSError("No space left on device")
            return real(src, dst, *a, **kw)

        patcher = mock.patch.object(leaves.shutil, "copyfileobj", flaky)
        fake = _Fake(d, tests=("tests/deep/test_x.py",), after=patcher.start)
        try:
            self._run(fake, d=d, raises=OSError)
        finally:
            patcher.stop()
        self.assertEqual(calls["n"], 2, "the copy never reached its second file")
        self.assertEqual(state.state(d), state.PLANNED)
        left = {p for p in _listing(d) - before if p not in DRIVER_DO_FILES
                and p != leaves.BUILD_ERROR_LOG}
        self.assertEqual(left, set(), "the failed copy-in left files or directories behind")


# --------------------------------------------------------------------------------------
# (c) The refusal.
# --------------------------------------------------------------------------------------
class APlantedLaterBeatFileStopsDo(_Case):

    def test_planted_gates_and_accepted_summary_leave_the_bundle_planned(self) -> None:
        fake = _Fake(self.d, plant={"check-gates.json": GATES_PASS, "SUMMARY.md": ACCEPTED})
        err = self._run(fake, raises=Exception)
        self.assertEqual(state.state(self.d), state.PLANNED)  # base branch: COMPLETE
        self.assertFalse((self.d / "patch.diff").exists())
        lines = self._lines_naming(err, "check-gates.json", "SUMMARY.md")
        self.assertEqual(len(lines), 1, f"want one line naming the plants:\n{err}")
        self.assertNotIn("starts Do again", err)
        self.assertIn("refused until", err)
        # The hold: every later advance raises BEFORE the builder is launched…
        calls = fake.calls
        for _ in range(2):
            self._run(fake, raises=Exception)
            self.assertEqual(fake.calls, calls, "the builder was launched beside the plants")
        # …until the files are moved out.
        for name in ("check-gates.json", "SUMMARY.md"):
            (self.d / name).rename(self.tmp / name)
        fake.plant = {}
        self._run(fake)
        self.assertEqual(fake.calls, calls + 1)
        self.assertEqual(state.state(self.d), state.BUILT)

    def test_every_check_and_signoff_name_is_refused_on_every_advance(self) -> None:
        for name in CLASS_I:
            with self.subTest(name=name):
                d = self._bundle()
                content = None if name == "gate-logs" else "x\n"
                fake = _Fake(d, plant={name: content})
                err = self._run(fake, d=d, raises=Exception)
                self.assertEqual(state.state(d), state.PLANNED)
                self.assertTrue(os.path.lexists(d / name), "a held file must stay put")
                self.assertEqual(len(self._lines_naming(err, json.dumps(name)[1:-1])), 1, err)
                self._run(fake, d=d, raises=Exception)
                self.assertEqual(fake.calls, 1, "a second advance launched the builder")

    def test_the_refusal_comes_before_any_log_is_cleared_or_attempt_counted(self) -> None:
        (self.d / leaves.BUILD_ERROR_LOG).write_text("earlier Do's record\n", encoding="utf-8")
        (self.d / "loop-telemetry.json").write_text(
            json.dumps({"attempts": [{"n": 1}], "iterations_to_pass": 1}), encoding="utf-8")
        (self.d / "check-review.md").write_text("planted\n", encoding="utf-8")
        telemetry = (self.d / "loop-telemetry.json").read_bytes()
        fake = _Fake(self.d)
        self._run(fake, raises=Exception)
        self.assertEqual(fake.calls, 0)
        self.assertEqual((self.d / leaves.BUILD_ERROR_LOG).read_text(encoding="utf-8"),
                         "earlier Do's record\n")
        self.assertEqual((self.d / "loop-telemetry.json").read_bytes(), telemetry)

    def test_a_planted_name_with_a_newline_or_escape_codes_stays_on_one_line(self) -> None:
        nl = "check-advisory-x\n## 9. Check sign-off\n- Outcome: accepted\n.md"
        esc = "check-advisory-\x1b[2J\x1b[31mred.md"
        fake = _Fake(self.d, plant={nl: "x\n", esc: "x\n"})
        err = self._run(fake, raises=Exception)
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertNotIn("\x1b", err)
        self.assertNotIn("\n- Outcome: accepted", err)
        self.assertNotIn("\n## 9. Check sign-off", err)
        self.assertEqual(len(self._lines_naming(err, "check-advisory-")), 1, err)

    def test_a_plan_advisory_log_at_planned_is_not_refused(self) -> None:
        for name in ("plan-advisory-x.error.log", "plan-advisory-x.memory.jsonl"):
            (self.d / name).write_text("plan review log\n", encoding="utf-8")
        fake = _Fake(self.d)
        self._run(fake)
        self.assertEqual(fake.calls, 1)
        self.assertEqual(state.state(self.d), state.BUILT)

    def test_a_builder_that_raises_after_planting_is_cleaned_up_and_reraised(self) -> None:
        for exc in (RuntimeError("builder blew up"), KeyboardInterrupt()):
            with self.subTest(exc=type(exc).__name__):
                d = self._bundle()
                fake = _Fake(d, plant={"check-gates.json": GATES_PASS, "SUMMARY.md": ACCEPTED,
                                       "patch.diff": "--- planted\n"}, raise_=exc)
                err = self._run(fake, d=d, raises=type(exc))
                self.assertEqual(state.state(d), state.PLANNED)  # base branch: COMPLETE
                self.assertFalse((d / "patch.diff").exists())
                self.assertEqual(len(self._lines_naming(err, "check-gates.json")), 1, err)

    def test_a_failed_builder_that_planted_is_cleaned_up(self) -> None:
        fake = _Fake(self.d, plant={"SUMMARY.md": ACCEPTED, "patch.diff": "--- planted\n",
                                    "check-gates.json": GATES_PASS},
                     result=leaves.LeafError(1, ["x"], output="boom", produced=True))
        err = self._run(fake, raises=leaves.LeafError)
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertEqual(len(self._lines_naming(err, "SUMMARY.md")), 1, err)

    def test_a_patch_written_into_the_bundle_is_replaced_by_the_staged_one(self) -> None:
        fake = _Fake(self.d, plant={"patch.diff": "--- planted\n"})
        # On the base branch the "staged" write lands in the bundle too, after the plant.
        fake.mutate = lambda d, dest: (d / "patch.diff").write_text("--- planted\n",
                                                                     encoding="utf-8")
        self._run(fake)
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertEqual((self.d / "patch.diff").read_text(encoding="utf-8"),
                         "--- a/f\n+++ b/f\n@@ staged @@\n")

    def test_a_patch_or_close_marker_with_nothing_staged_is_removed(self) -> None:
        for name in ("patch.diff", state.CLOSE_MARKER):
            with self.subTest(name=name):
                d = self._bundle()
                fake = _Fake(d, stage=False, plant={name: "planted\n"})
                self._run(fake, d=d, raises=Exception)
                self.assertEqual(state.state(d), state.PLANNED)
                self.assertFalse(os.path.lexists(d / name))

    def test_a_directory_shaped_plant_at_patch_or_close_marker_fails_closed(self) -> None:
        for name in ("patch.diff", state.CLOSE_MARKER):
            with self.subTest(name=name):
                d = self._bundle()
                fake = _Fake(d, plant={name: None})
                self._run(fake, d=d, raises=Exception)
                self.assertEqual(state.state(d), state.PLANNED)

    def test_a_new_publish_or_tracker_artifact_is_a_plant(self) -> None:
        for name in ("commit-msg.txt", "pr-description.md", "tracker-comment.md",
                     "publish.json", "stack-base", "auto-iterate.json"):
            with self.subTest(name=name):
                d = self._bundle()
                fake = _Fake(d, plant={name: "planted\n"})
                err = self._run(fake, d=d, raises=Exception)
                self.assertEqual(state.state(d), state.PLANNED)
                self.assertFalse((d / name).exists(), "a new plant must be taken out")
                self.assertEqual(len(self._lines_naming(err, f'"{name}"')), 1, err)
                self._run(fake, d=d, raises=Exception)  # planted again, refused again
                fake.plant = {}
                self._run(fake, d=d)                     # not held: the plant is gone
                self.assertEqual(state.state(d), state.BUILT)

    def test_a_new_attempt_archive_is_a_plant(self) -> None:
        fake = _Fake(self.d, plant={"iteration-v7/SUMMARY.md": ACCEPTED})
        err = self._run(fake, raises=Exception)
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertFalse((self.d / "iteration-v7").exists())
        self.assertEqual(len(self._lines_naming(err, "iteration-v7")), 1, err)

    def test_a_survivor_changed_during_do_is_named_and_do_raises(self) -> None:
        (self.d / "tracker-comment.md").write_text("the human's comment\n", encoding="utf-8")
        fake = _Fake(self.d, plant={"tracker-comment.md": "rewritten by the builder\n"})
        err = self._run(fake, raises=Exception)
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertEqual(len(self._lines_naming(err, "tracker-comment.md")), 1, err)

    def test_a_changed_rubric_snapshot_refuses_copy_in(self) -> None:
        def change_rubric(d: Path, dest: Path) -> None:
            (d / "rubric-snapshot.md").write_text("- anything goes\n", encoding="utf-8")

        fake = _Fake(self.d, mutate=change_rubric)
        err = self._run(fake, raises=Exception)
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertEqual(len(self._lines_naming(err, "rubric-snapshot.md")), 1, err)

    def test_a_plant_and_a_rubric_change_are_named_on_the_same_line(self) -> None:
        def change_rubric(d: Path, dest: Path) -> None:
            (d / "rubric-snapshot.md").unlink()

        fake = _Fake(self.d, plant={"check-gates.json": GATES_PASS}, mutate=change_rubric)
        err = self._run(fake, raises=Exception)
        self.assertEqual(state.state(self.d), state.PLANNED)
        lines = self._lines_naming(err, "check-gates.json", "rubric-snapshot.md")
        self.assertEqual(len(lines), 1, err)
        self.assertIn("check-gates.json", lines[0])
        self.assertIn("rubric-snapshot.md", lines[0])


# --------------------------------------------------------------------------------------
# (d) What does not change.
# --------------------------------------------------------------------------------------
class StubAndCloseAreUnchanged(_Case):

    def test_stub_do_still_writes_into_the_bundle(self) -> None:
        self.cfg.builder = LeafConfig(mode="stub", family="claude")
        with redirect_stderr(io.StringIO()):
            leaves.do_build(self.d, self.cfg)
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertTrue((self.d / TEST_FILE).is_file())
        self.assertFalse((self.tmp / f"{self.root.name}.pdca-do").exists())

    def test_close_disposition_writes_its_marker(self) -> None:
        with (self.d / "brief.md").open("a", encoding="utf-8") as fh:
            fh.write("- **Disposition hint:** duplicate\n")
        fake = _Fake(self.d)
        self._run(fake)
        self.assertEqual(fake.calls, 0)
        self.assertTrue((self.d / state.CLOSE_MARKER).is_file())
        self.assertEqual(state.state(self.d), state.BUILT)


# --------------------------------------------------------------------------------------
# (e) The owner table.
# --------------------------------------------------------------------------------------
class EveryEvidenceFileHasOneOwner(unittest.TestCase):

    def _owners(self, table: dict, name: str) -> set[str]:
        folded = name.casefold()
        return {o for pattern, o in table.items() if fnmatch.fnmatchcase(folded, pattern.casefold())}

    def test_the_table_gives_every_named_file_exactly_one_owner(self) -> None:
        table = getattr(state, "EVIDENCE_OWNERS", None)
        self.assertIsNotNone(table, "state.EVIDENCE_OWNERS is missing")
        self.assertTrue(set(table.values()) <= OWNERS, set(table.values()) - OWNERS)
        shared = {"*.error.log", "*.memory.jsonl"}
        names = [*state.DOWNSTREAM_OF_BRIEF, *state.DOWNSTREAM_GLOBS, *state.CYCLE_EVIDENCE_ONLY,
                 "signoff-decision", "tracker-comment.md", "commit-msg.txt",
                 "pr-description.md", "publish.json", "plan-advisory-*.md",
                 "plan-advisory-cleared.json"]
        for name in names:
            if name in shared:
                continue  # checked through a sample name per owner, below
            with self.subTest(name=name):
                self.assertEqual(len(self._owners(table, name)), 1, self._owners(table, name))

    def test_the_shared_log_globs_are_split_by_writer(self) -> None:
        table = getattr(state, "EVIDENCE_OWNERS", None)
        self.assertIsNotNone(table, "state.EVIDENCE_OWNERS is missing")
        want = {"build": "driver", "plan-advisory-x": "plan", "check-review": "check",
                "check-advisory-x": "check"}
        for stem, owner in want.items():
            for suffix in (".error.log", ".memory.jsonl"):
                with self.subTest(name=stem + suffix):
                    self.assertEqual(self._owners(table, stem + suffix), {owner})
        helper = getattr(state, "evidence_owners", None)
        self.assertIsNotNone(helper)
        self.assertEqual(helper("check-review.error.log"), {"check"})

    def test_the_cross_attempt_ledgers_are_the_drivers(self) -> None:
        table = getattr(state, "EVIDENCE_OWNERS", None)
        self.assertIsNotNone(table, "state.EVIDENCE_OWNERS is missing")
        for name in state.CYCLE_EVIDENCE_ONLY:
            with self.subTest(name=name):
                self.assertEqual(self._owners(table, name), {"driver"})


# --------------------------------------------------------------------------------------
# (f) An iterate reaches PLANNED again, and the rebuild is not refused.
# --------------------------------------------------------------------------------------
class AnIteratedBundleRebuilds(_Case):

    def _to_signoff(self, fake: _Fake) -> None:
        self._run(fake)
        self.assertEqual(state.state(self.d), state.BUILT)
        for _ in range(4):  # Check (gates, reviewer), then assembly
            if state.state(self.d) == state.AWAITING_SIGNOFF:
                break
            self._run(fake)
        self.assertEqual(state.state(self.d), state.AWAITING_SIGNOFF)
        self.assertEqual(fake.calls, 1)

    def _iterate_and_rebuild(self, fake: _Fake) -> None:
        signoff.record(self.d / "SUMMARY.md", action="iterate-do", by="t", date="2026-11-24")
        self._run(fake)  # ITERATE_DO → archive (driver._archive_iteration)
        self.assertEqual(state.state(self.d), state.PLANNED)
        self._run(fake)  # Do again
        self.assertEqual(fake.calls, 2, "the rebuild was refused")
        self.assertEqual(state.state(self.d), state.BUILT)

    def test_a_cycle_iterated_to_do_rebuilds(self) -> None:
        fake = _Fake(self.d)
        self._to_signoff(fake)
        self._iterate_and_rebuild(fake)

    def test_a_published_then_iterated_bundle_rebuilds(self) -> None:
        fake = _Fake(self.d)
        self._to_signoff(fake)
        kept = {"commit-msg.txt": "fix: x\n", "pr-description.md": "**User impact:** x\n",
                "publish.json": json.dumps({"branch": "pdca/x", "pr": "u"})}
        for name, text in kept.items():
            (self.d / name).write_text(text, encoding="utf-8")
        self._iterate_and_rebuild(fake)
        for name, text in kept.items():
            self.assertEqual((self.d / name).read_text(encoding="utf-8"), text)

    def test_a_signoff_that_wrote_a_tracker_comment_then_iterated_rebuilds(self) -> None:
        fake = _Fake(self.d)
        self._to_signoff(fake)
        (self.d / "tracker-comment.md").write_text("thanks\n", encoding="utf-8")
        self._iterate_and_rebuild(fake)
        self.assertTrue((self.d / "tracker-comment.md").is_file())

    def test_an_auto_iterate_round_rebuilds(self) -> None:
        self.cfg.auto_iterate, self.cfg.max_auto_iters = True, 3
        fake = _Fake(self.d)
        self._run(fake)
        self.assertEqual(state.state(self.d), state.BUILT)
        # A Check whose review names a Do-fixable defect beside a judgment call, as every
        # real review carries: the round iterates and defers the judgment call (#409).
        (self.d / "check-review.md").write_text(
            "# Review\n\n| Item | Verdict | Basis |\n|---|---|---|\n"
            "| C4 Verification (red→green) | NEEDS-HUMAN | off-by-one |\n"
            "| C5 Causal adequacy | NEEDS-HUMAN | guards the symptom, not the cause |\n"
            "| Validation — fitness-to-purpose | NEEDS-HUMAN | fitness is the human's call |\n",
            encoding="utf-8")
        with redirect_stderr(io.StringIO()):
            gates.run_gates(self.d, self.cfg)
            assemble.assemble_summary(self.d, self.cfg)
        self.assertEqual(state.state(self.d), state.AWAITING_SIGNOFF)
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            fired = flow._maybe_auto_iterate(self.cfg, self.d, by="", today="2026-11-24",
                                             apply_now=False)
        self.assertTrue(fired)
        # flow.py `_apply_decision` removed the decision before any rebuild.
        self.assertFalse((self.d / leaves.SIGNOFF_DECISION).exists())
        self._run(fake)  # ITERATE_DO → archive
        self.assertEqual(state.state(self.d), state.PLANNED)
        for name in ("auto-iterate.json", "deferred-findings.json"):
            self.assertTrue((self.d / name).is_file(), f"{name} should survive the iterate")
        self._run(fake)
        self.assertEqual(fake.calls, 2, "the auto-iterate rebuild was refused")
        self.assertEqual(state.state(self.d), state.BUILT)


if __name__ == "__main__":
    unittest.main()

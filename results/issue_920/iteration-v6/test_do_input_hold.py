"""Do puts back what its builder changed in the bundle (#920).

A Do builder is not confined (#977), so it can rewrite or delete a file that was in its own
bundle before Do and that another beat owns: the brief, the plan review's artifacts and
cleared-findings ledger, an attempt archive, the driver's ledgers. #976 names such a change
and refuses that one Do, but left the rewrite in place, so the next Do (in an unattended
`pdca flow`, its next round) built on it unflagged, and a retry inside the same Do read it.
Now the driver holds the launch bytes of every audited entry in memory and puts back what
changed: once the builder stops, however it stopped, and before each retry.

Offline fixture, as in test_evidence_provenance.py: a temp instance root, a local git target
(so Do runs in a real lane worktree), `driver.advance` from PLANNED with a command-mode
builder. Single-attempt cells fake `leaves._invoke_leaf_resilient`; every retry cell runs the
REAL retry wrapper and fakes only the spawn, `leaves._invoke`. The cells use only names the
base already has, so with the change reverted the module fails on assertions, never on an
ImportError.

A failure the driver must meet (a file it cannot read, a put-back that cannot land) is made
by a wrapper around `os.open` / `os.replace` that fails for one bundle path, which root
cannot bypass. Only the cells whose condition is a permission (a read-only or unlistable
bundle, a mode-000 file) skip under root.

Run from the template root:  PYTHONPATH=src python -m unittest tests.test_do_input_hold
"""

from __future__ import annotations

import io
import json
import os
import shutil
import stat
import subprocess as sp
import tempfile
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import assemble, autoiterate, driver, leaves, signoff, state
from pdca_harness.config import Config, LeafConfig

OUT_ENV = "PDCA_DO_OUTPUT"
#: The refusal Do raises; a class nothing raises if the name is ever gone.
REFUSED = getattr(leaves, "DoRefused", None) or type("DoRefusedMissing", (Exception,), {})
TEST_FILE = "tests/test_x.py"
STAGED_PATCH = "--- a/f\n+++ b/f\n@@ staged @@\n"
STAGED_TEST = "def test_x():\n    assert True\n"
BRIEF = ("- **Slug:** hold\n- **Repo + branch target:** org/repo @ main\n"
         f"- **Test file:** {TEST_FILE}\n"
         "- **Success criterion:** what the planner wrote\n")
#: A brief the builder rewrote: its own success criterion, and a close hint that makes the
#: next Do write a close marker instead of building (`driver._close_class`).
FORGED_BRIEF = (BRIEF.replace("what the planner wrote", "whatever the builder did")
                + "- **Disposition hint:** duplicate\n")
FINDING = "the retry case in the brief cannot be reached as it is written"
TRAILER = getattr(assemble, "LEAF_COMPLETE_TRAILER", "<!-- pdca:leaf-complete -->")
ADVISORY = f"# Plan advisory — plan-reviewer\n\n- NEEDS-HUMAN — {FINDING}\n\n{TRAILER}\n"
MIB = 1 << 20
LONG = "n" * 249 + ".json"  # 254 bytes: a name derived from it would pass NAME_MAX (255)
FORGED = "forged by the builder\n"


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


def _stage(dest: Path) -> None:
    """Write the builder's outputs into ``dest``."""
    (dest / "patch.diff").write_text(STAGED_PATCH, encoding="utf-8")
    (dest / "build-notes.md").write_text("# notes\n", encoding="utf-8")
    (dest / TEST_FILE).parent.mkdir(parents=True, exist_ok=True)
    (dest / TEST_FILE).write_text(STAGED_TEST, encoding="utf-8")


def _sparse(p: Path, size: int) -> None:
    """A file of ``size`` zero bytes that takes next to nothing on disk."""
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "wb") as fh:
        fh.truncate(size)


def _bytes(p: Path) -> bytes | None:
    """``p``'s bytes, or ``None`` when it is gone (so a comparison fails, never raises)."""
    try:
        return p.read_bytes()
    except FileNotFoundError:
        return None


def _tree(p: Path) -> dict[str, object]:
    """What ``p`` is, as a reader finds it: ``p`` itself under ``""`` and each path under it,
    mapped to a file's bytes, ``"dir"``, ``"fifo"`` or ``("link", target)``. Never follows a
    link, never opens a FIFO."""
    def one(q: Path) -> object:
        mode = os.lstat(q).st_mode
        if stat.S_ISLNK(mode):
            return ("link", os.readlink(q))
        if stat.S_ISFIFO(mode):
            return "fifo"
        return "dir" if stat.S_ISDIR(mode) else q.read_bytes()

    if not os.path.lexists(p):
        return {}
    found = {"": one(p)}
    if found[""] == "dir":
        for top, dirs, files in os.walk(p):
            for name in dirs + files:
                q = Path(top) / name
                found[q.relative_to(p).as_posix()] = one(q)
    return found


def _clause(line: str, name: str) -> str:
    """What ``line`` says about ``name``: the text after the JSON list that holds it, up to
    the end of that clause (``;``) or sentence."""
    decoder = json.JSONDecoder()
    i = 0
    while (j := line.find("[", i)) != -1:
        try:
            names, end = decoder.raw_decode(line, j)
        except ValueError:
            i = j + 1
            continue
        if isinstance(names, list) and name in names:
            rest = line[end:]
            cut = [k for k in (rest.find(";"), rest.find(". ")) if k != -1]
            return rest[:min(cut)] if cut else rest
        i = end
    return ""


def _says_put_back(line: str, name: str) -> bool:
    said = _clause(line, name).lower()
    return "put back" in said and "not put back" not in said and "not be put back" not in said


def _says_not_put_back(line: str, name: str) -> bool:
    said = _clause(line, name).lower()
    return "not put back" in said or "not be put back" in said


@contextmanager
def _failing(call: str, target: Path, exc: BaseException, hit: list[str] | None = None):
    """``os.<call>`` (``open``: its path; ``replace``: its destination) raises ``exc`` for
    ``target`` alone — a condition root cannot bypass, made without naming any symbol the
    change adds. Each path it fails for is appended to ``hit``."""
    real = getattr(os, call)
    want = os.path.realpath(target)

    def wrapper(*a, **kw):
        path = a[0] if call == "open" else a[1]
        if (kw.get("dir_fd") is None and isinstance(path, (str, os.PathLike))
                and os.path.realpath(path) == want):
            if hit is not None:
                hit.append(os.fspath(path))
            raise exc
        return real(*a, **kw)

    with mock.patch.object(leaves.os, call, wrapper):
        yield


class _Fake:
    """One builder run, as `leaves._invoke_leaf_resilient`: ``mutate(bundle, dest)`` acts on
    the bundle first (``bundle == dest`` never: Do always gives an output directory here),
    then the outputs are staged in ``$PDCA_DO_OUTPUT``; then raise ``raise_`` or return
    ``result`` (None = exit 0)."""

    def __init__(self, d: Path, *, mutate=None, result=None,
                 raise_: BaseException | None = None) -> None:
        self.d, self.mutate, self.result, self.raise_ = d, mutate, result, raise_
        self.calls = 0

    def __call__(self, leaf, workdir, prompt, **kw):
        self.calls += 1
        dest = Path((kw.get("env") or {}).get(OUT_ENV) or self.d)
        if self.mutate is not None:
            self.mutate(self.d, dest)
        if dest != self.d:
            _stage(dest)
        if self.raise_ is not None:
            raise self.raise_
        return self.result


class _Case(unittest.TestCase):
    """A temp instance root beside a local git target; one PLANNED bundle per case (and a
    fresh one per sub-case that needs it, :meth:`_fresh`)."""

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
        self.cfg = _cfg(self.root, LeafConfig(mode="command", family="claude",
                                              argv=["claude", "-p"]))
        self.cfg.repo_checkouts = {"org/repo": str(self.primary)}
        self.n = 0
        self._fresh()

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _git(self, *a: str) -> None:
        sp.run(["git", "-C", str(self.primary), *a], check=True, capture_output=True)

    def _fresh(self, brief: str = BRIEF) -> Path:
        """A new PLANNED bundle holding ``brief``, made the case's bundle."""
        self.n += 1
        self.d = self.cfg.bundle(f"HOLD{self.n}")
        self.d.mkdir(parents=True)
        (self.d / "brief.md").write_text(brief, encoding="utf-8")
        self.assertEqual(state.state(self.d), state.PLANNED)
        return self.d

    def _write(self, rel: str, text: str) -> None:
        p = self.d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def _run(self, fake, *, raises: type[BaseException] | None = None,
             patch: str = "_invoke_leaf_resilient") -> str:
        """One `driver.advance` with ``fake`` as the builder; returns what went to stderr."""
        err = io.StringIO()
        with mock.patch.object(leaves, patch, fake), mock.patch.object(leaves.time, "sleep"), \
                redirect_stderr(err), redirect_stdout(io.StringIO()):
            if raises is None:
                driver.advance(self.d, self.cfg)
            else:
                try:
                    driver.advance(self.d, self.cfg)
                except raises:
                    pass
                except Exception as exc:  # noqa: BLE001 — the wrong error is a failed check
                    self.fail(f"{type(exc).__name__} raised, not {raises.__name__}: {exc}")
                else:
                    self.fail(f"{raises.__name__} not raised")
        return err.getvalue()

    def _one_line(self, err: str, name: str) -> str:
        """The ONE stderr line naming ``name`` (as the line spells it, json-quoted)."""
        lines = [ln for ln in err.splitlines() if json.dumps(name) in ln]
        self.assertEqual(len(lines), 1, f"want one line naming {name!r}:\n{err}")
        return lines[0]

    def _assert_put_back(self, err: str, *names: str) -> None:
        for name in names:
            line = self._one_line(err, name)
            self.assertTrue(_says_put_back(line, name), f"{name!r} not named as put back:\n{line}")

    def _assert_not_put_back(self, err: str, *names: str) -> None:
        for name in names:
            line = self._one_line(err, name)
            self.assertTrue(_says_not_put_back(line, name),
                            f"{name!r} not named as NOT put back:\n{line}")

    def _refused_planned(self) -> None:
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertFalse(os.path.lexists(self.d / "patch.diff"), "something was copied in")
        self.assertFalse(os.path.lexists(self.d / "build-notes.md"), "something was copied in")

    def _seed_inputs(self) -> dict[str, dict]:
        """Plan- and driver-owned inputs of a PLANNED bundle that was iterated once; returns
        their trees."""
        self._write("notes.json", json.dumps({"comments": ["the reporter's thread"]}) + "\n")
        self._write("sources/issue.json", json.dumps({"title": "the issue"}) + "\n")
        self._write("sources/attachments/log.txt", "a log the reporter attached\n")
        self._write("iteration-v1/SUMMARY.md", "# Summary of attempt 1\n")
        self._write("iteration-v1/patch.diff", "--- attempt 1\n")
        self._write("iteration-v1/gate-logs/C4-verify.log", "red, then green\n")
        self._write("split-lineage.json", json.dumps({"parent": "1"}) + "\n")
        self._write("sizing.json", json.dumps({"band": "medium"}) + "\n")
        return {n: _tree(self.d / n) for n in ("notes.json", "sources", "iteration-v1",
                                               "split-lineage.json", "sizing.json")}


# --------------------------------------------------------------------------------------
# (a) Put back once the builder stops.
# --------------------------------------------------------------------------------------
class WhatTheBuilderChangedIsPutBack(_Case):

    def test_a_clean_builder_puts_nothing_back_names_nothing_and_builds(self) -> None:
        inputs = self._seed_inputs()
        written: dict[str, bytes] = {}

        def note_driver_writes(d: Path, dest: Path) -> None:
            for name in ("loop-telemetry.json", "rubric-snapshot.md"):
                if (d / name).is_file():
                    written[name] = (d / name).read_bytes()

        err = self._run(_Fake(self.d, mutate=note_driver_writes))
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertNotIn("put back", err)
        self.assertNotIn("Do refused", err)
        self.assertEqual({n: _tree(self.d / n) for n in inputs}, inputs)
        self.assertIn("loop-telemetry.json", written)
        for name, data in written.items():
            self.assertEqual((self.d / name).read_bytes(), data, f"{name} was rewritten")

    def test_a_rewritten_brief_is_put_back_and_a_plain_rerun_builds_from_it(self) -> None:
        launch = (self.d / "brief.md").read_bytes()
        fake = _Fake(self.d, mutate=lambda d, dest: (d / "brief.md").write_text(
            FORGED_BRIEF, encoding="utf-8"))
        err = self._run(fake, raises=REFUSED)
        self._refused_planned()
        self.assertEqual((self.d / "brief.md").read_bytes(), launch, "the rewrite stayed")
        self._assert_put_back(err, "brief.md")
        self.assertNotIn("not put back (#920)", err)
        fake.mutate = None
        self._run(fake)
        self.assertEqual(fake.calls, 2, "the re-run did not build: it read the forged hint")
        self.assertFalse((self.d / state.CLOSE_MARKER).exists())
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertEqual((self.d / "brief.md").read_bytes(), launch)

    def test_a_brief_that_names_itself_as_its_test_file_is_still_held(self) -> None:
        # The brief's test path is read as a path Do may bring in (`_do_owned_names`); one
        # naming the brief itself must not make the brief a file Do may change or remove.
        own = BRIEF.replace(f"**Test file:** {TEST_FILE}", "**Test file:** ./brief.md")

        def rewrite(d: Path, dest: Path) -> None:
            (d / "brief.md").write_text(FORGED_BRIEF, encoding="utf-8")

        def delete(d: Path, dest: Path) -> None:
            (d / "brief.md").unlink()

        for mutate in (rewrite, delete):
            with self.subTest(change=mutate.__name__):
                self._fresh(own)
                fake = _Fake(self.d, mutate=mutate)
                err = self._run(fake, raises=REFUSED)
                self._refused_planned()
                self.assertEqual(_bytes(self.d / "brief.md"), own.encode(), "not put back")
                self._assert_put_back(err, "brief.md")
                fake.mutate = None
                self._run(fake)
                self.assertEqual(state.state(self.d), state.BUILT)
                self.assertEqual(_bytes(self.d / "brief.md"), own.encode())

    def test_a_forged_builder_family_is_put_back(self) -> None:
        launch: dict[str, bytes] = {}

        def forge(d: Path, dest: Path) -> None:
            launch["t"] = (d / "loop-telemetry.json").read_bytes()
            data = json.loads(launch["t"])
            data["attempts"][-1]["family"] = "codex"
            (d / "loop-telemetry.json").write_text(json.dumps(data), encoding="utf-8")

        fake = _Fake(self.d, mutate=forge)
        err = self._run(fake, raises=REFUSED)
        self._refused_planned()
        self.assertEqual((self.d / "loop-telemetry.json").read_bytes(), launch["t"])
        self.assertEqual(leaves._resolved_builder_family(self.d), "claude")
        self._assert_put_back(err, "loop-telemetry.json")
        fake.mutate = None
        self._run(fake)
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertEqual(leaves._resolved_builder_family(self.d), "claude")
        families = [a.get("family") for a in json.loads(
            (self.d / "loop-telemetry.json").read_text(encoding="utf-8"))["attempts"]]
        self.assertEqual(families, ["claude", "claude"])

    def test_a_forged_clearing_is_put_back_and_check_shows_the_finding(self) -> None:
        # The repro: a finding's text appended to the cleared-findings ledger hid it from
        # §6 and from the C6 accept-guard at every later Check.
        self._write("plan-advisory-plan-reviewer.md", ADVISORY)
        self._write(assemble.PLAN_ADVISORY_CLEARED, json.dumps({"items": []}) + "\n")
        texts = [it.text for it in assemble._plan_advisory_items(self.d)]
        self.assertTrue(any(FINDING in t for t in texts), texts)
        launch = (self.d / assemble.PLAN_ADVISORY_CLEARED).read_bytes()

        def clear(d: Path, dest: Path) -> None:
            (d / assemble.PLAN_ADVISORY_CLEARED).write_text(
                json.dumps({"items": texts}) + "\n", encoding="utf-8")

        fake = _Fake(self.d, mutate=clear)
        err = self._run(fake, raises=REFUSED)
        self._refused_planned()
        self.assertEqual((self.d / assemble.PLAN_ADVISORY_CLEARED).read_bytes(), launch)
        self._assert_put_back(err, assemble.PLAN_ADVISORY_CLEARED)
        fake.mutate = None
        self._run(fake)
        self.assertEqual(state.state(self.d), state.BUILT)
        for _ in range(4):  # Check: gates, the (stub) reviewer, then assembly
            if state.state(self.d) == state.AWAITING_SIGNOFF:
                break
            self._run(fake)
        self.assertEqual(state.state(self.d), state.AWAITING_SIGNOFF)
        open_items = signoff.open_needs_human(self.d / "SUMMARY.md")
        self.assertTrue(any(FINDING in item for item in open_items),
                        f"the plan finding is not open in §6: {open_items}")

    def test_a_deleted_advisory_and_reset_ledgers_are_put_back(self) -> None:
        self._write("plan-advisory-plan-reviewer.md", ADVISORY)
        self._write(autoiterate.BUDGET_FILE, json.dumps({"count": 2}) + "\n")
        self._write(autoiterate.DEFERRED_FILE,
                    json.dumps({"items": ["a finding a round iterated past"]}) + "\n")
        names = ("plan-advisory-plan-reviewer.md", autoiterate.BUDGET_FILE,
                 autoiterate.DEFERRED_FILE)
        launch = {n: (self.d / n).read_bytes() for n in names}

        def tamper(d: Path, dest: Path) -> None:
            (d / "plan-advisory-plan-reviewer.md").unlink()
            (d / autoiterate.BUDGET_FILE).write_text('{"count": 0}\n', encoding="utf-8")
            (d / autoiterate.DEFERRED_FILE).write_text('{"items": []}\n', encoding="utf-8")

        fake = _Fake(self.d, mutate=tamper)
        err = self._run(fake, raises=REFUSED)
        self._refused_planned()
        self.assertEqual({n: _bytes(self.d / n) for n in names}, launch)
        self._assert_put_back(err, *names)
        self.assertEqual(autoiterate.count(self.d), 2)
        self.assertEqual(autoiterate.deferred(self.d), ["a finding a round iterated past"])
        fake.mutate = None
        self._run(fake)
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertEqual({n: _bytes(self.d / n) for n in names}, launch)

    def test_notes_and_the_sources_tree_are_put_back_with_their_modes(self) -> None:
        inputs = self._seed_inputs()
        (self.d / "notes.json").chmod(0o600)
        modes = {rel: stat.S_IMODE(os.lstat(self.d / rel).st_mode)
                 for rel in ("notes.json", "sources/issue.json", "sources/attachments")}

        def tamper(d: Path, dest: Path) -> None:
            (d / "notes.json").write_text('{"comments": ["forged context"]}\n',
                                          encoding="utf-8")
            (d / "notes.json").chmod(0o644)
            (d / "sources" / "issue.json").write_text('{"title": "forged"}\n', encoding="utf-8")
            (d / "sources" / "attachments" / "log.txt").unlink()
            (d / "sources" / "added.md").write_text("planted context\n", encoding="utf-8")

        err = self._run(_Fake(self.d, mutate=tamper), raises=REFUSED)
        self._refused_planned()
        self.assertEqual(_tree(self.d / "notes.json"), inputs["notes.json"])
        self.assertEqual(_tree(self.d / "sources"), inputs["sources"],
                         "sources/ is not its launch tree (the added file must go too)")
        self.assertEqual({rel: stat.S_IMODE(os.lstat(self.d / rel).st_mode) for rel in modes},
                         modes, "a put-back did not keep the launch mode")
        self._assert_put_back(err, "notes.json", "sources")

    def test_an_attempt_archive_is_put_back_whole(self) -> None:
        def delete_one(d: Path, dest: Path) -> None:
            (d / "iteration-v1" / "SUMMARY.md").unlink()

        def edit_one(d: Path, dest: Path) -> None:
            (d / "iteration-v1" / "gate-logs" / "C4-verify.log").write_text(
                "green\n", encoding="utf-8")

        def remove_all(d: Path, dest: Path) -> None:
            shutil.rmtree(d / "iteration-v1")

        for mutate in (delete_one, edit_one, remove_all):
            with self.subTest(change=mutate.__name__):
                self._fresh()
                inputs = self._seed_inputs()
                err = self._run(_Fake(self.d, mutate=mutate), raises=REFUSED)
                self._refused_planned()
                self.assertEqual(_tree(self.d / "iteration-v1"), inputs["iteration-v1"])
                self._assert_put_back(err, "iteration-v1")

    def test_a_directory_swapped_for_a_link_is_a_real_directory_again(self) -> None:
        inputs = self._seed_inputs()

        def swap(d: Path, dest: Path) -> None:
            for name in ("sources", "iteration-v1"):
                (d / name).rename(d / f"{name}.real")
                os.symlink(f"{name}.real", d / name)

        err = self._run(_Fake(self.d, mutate=swap), raises=REFUSED)
        self._refused_planned()
        for name in ("sources", "iteration-v1"):
            self.assertFalse((self.d / name).is_symlink(), f"{name} is still a link")
            self.assertEqual(_tree(self.d / name), inputs[name])
        self._assert_put_back(err, "sources", "iteration-v1")

    def test_a_file_with_a_name_near_the_length_limit_is_put_back(self) -> None:
        self._write(f"sources/{LONG}", json.dumps({"title": "long"}) + "\n")
        launch = _tree(self.d / "sources")
        fake = _Fake(self.d, mutate=lambda d, dest: (d / "sources" / LONG).write_text(
            "forged\n", encoding="utf-8"))
        err = self._run(fake, raises=REFUSED)
        self._refused_planned()
        self.assertEqual(_tree(self.d / "sources"), launch)
        self._assert_put_back(err, "sources")
        self.assertEqual([n for n in os.listdir(self.d) if n.startswith(".pdca-")], [],
                         "a put-back left a temporary entry in the bundle")

    def test_a_builder_that_fails_raises_or_is_stopped_is_put_back_and_reraised(self) -> None:
        failed = leaves.LeafError(1, ["x"], output="boom", produced=True)
        for result, exc in ((failed, None), (None, RuntimeError("builder blew up")),
                            (None, KeyboardInterrupt())):
            want = type(failed if result is not None else exc)
            with self.subTest(how=want.__name__):
                self._fresh()
                launch = (self.d / "brief.md").read_bytes()
                fake = _Fake(self.d, result=result, raise_=exc,
                             mutate=lambda d, dest: (d / "brief.md").write_text(
                                 FORGED_BRIEF, encoding="utf-8"))
                err = self._run(fake, raises=want)
                self._refused_planned()
                self.assertEqual((self.d / "brief.md").read_bytes(), launch)
                self._assert_put_back(err, "brief.md")

    def test_files_and_trees_are_put_back_where_there_is_no_os_fchmod(self) -> None:
        # Windows has no os.fchmod before Python 3.13, and the package supports 3.11: a
        # put-back must not need it, and still gives each file back its launch mode.
        inputs = self._seed_inputs()
        (self.d / "notes.json").chmod(0o600)
        modes = {rel: stat.S_IMODE(os.lstat(self.d / rel).st_mode)
                 for rel in ("notes.json", "sources/issue.json")}
        fchmod = getattr(os, "fchmod", None)
        if fchmod is not None:
            del os.fchmod
            self.addCleanup(setattr, os, "fchmod", fchmod)

        def tamper(d: Path, dest: Path) -> None:
            (d / "notes.json").write_text('{"comments": ["forged context"]}\n',
                                          encoding="utf-8")
            (d / "sources" / "issue.json").write_text('{"title": "forged"}\n', encoding="utf-8")

        err = self._run(_Fake(self.d, mutate=tamper), raises=REFUSED)
        self._refused_planned()
        self.assertEqual(_tree(self.d / "notes.json"), inputs["notes.json"])
        self.assertEqual(_tree(self.d / "sources"), inputs["sources"])
        self._assert_put_back(err, "notes.json", "sources")
        self.assertEqual({rel: stat.S_IMODE(os.lstat(self.d / rel).st_mode) for rel in modes},
                         modes, "a put-back changed a file's permissions")

    def test_an_interrupt_inside_a_put_back_leaves_it_whole_and_names_it(self) -> None:
        # Ctrl-C stops the builder; a second one lands in the put-back of sources/, between
        # moving what the builder left aside and renaming the rebuilt tree in. The entry
        # must still be there afterwards — as the builder left it — never gone, and the line
        # must say it was NOT put back before the interrupt goes on.
        self._seed_inputs()
        sources = self.d / "sources"
        real = os.replace
        hit: list[str] = []

        def replace(src, dst, *a, **kw):
            if (not hit and os.path.basename(dst) == "sources" and os.path.isdir(src)
                    and os.path.dirname(os.path.realpath(src)) == os.path.realpath(self.d)):
                hit.append(str(src))
                raise KeyboardInterrupt
            return real(src, dst, *a, **kw)

        fake = _Fake(self.d, raise_=KeyboardInterrupt(),
                     mutate=lambda d, dest: (d / "sources" / "issue.json").write_text(
                         FORGED, encoding="utf-8"))
        with mock.patch.object(leaves.os, "replace", replace):
            err = self._run(fake, raises=KeyboardInterrupt)
        self.assertTrue(hit, "the put-back never reached its rename: no interrupt landed there")
        self.assertTrue(sources.is_dir() and not sources.is_symlink(),
                        "sources/ is gone after an interrupted put-back")
        self.assertEqual((sources / "issue.json").read_text(encoding="utf-8"), FORGED,
                         "not the builder's version")
        self.assertTrue((sources / "attachments" / "log.txt").is_file(), "a child went missing")
        self._assert_not_put_back(err, "sources")
        self.assertEqual([n for n in os.listdir(self.d) if n.startswith(".pdca-")], [],
                         "an interrupted put-back left a temporary entry in the bundle")


# --------------------------------------------------------------------------------------
# (b) Before each retry — the REAL retry wrapper; only the spawn (`leaves._invoke`) is faked.
# --------------------------------------------------------------------------------------
class ARetryReadsTheBundleAsItWasAtLaunch(_Case):

    def _spawn(self, seen: list[bytes]):
        """Attempt 1 rewrites the brief, then dies transiently; attempt 2 stages clean
        outputs and exits 0. Each records the brief it was spawned on."""
        def spawn(leaf, workdir, prompt, **kw):
            seen.append((self.d / "brief.md").read_bytes())
            if len(seen) == 1:
                (self.d / "brief.md").write_text(FORGED_BRIEF, encoding="utf-8")
                raise leaves.LeafError(1, ["builder"], output="", produced=False)
            _stage(Path((kw.get("env") or {}).get(OUT_ENV) or self.d))
        return spawn

    def test_a_clean_retry_after_a_clean_attempt_builds(self) -> None:
        # "Clean" is every attempt of the Do: one that died transiently having changed
        # nothing leaves nothing to put back, and the retry builds as on the base.
        calls: list[int] = []

        def spawn(leaf, workdir, prompt, **kw):
            calls.append(1)
            if len(calls) == 1:
                raise leaves.LeafError(1, ["builder"], output="", produced=False)
            _stage(Path((kw.get("env") or {}).get(OUT_ENV) or self.d))

        err = self._run(spawn, patch="_invoke")
        self.assertEqual(len(calls), 2, "the retry wrapper did not retry")
        self.assertEqual(state.state(self.d), state.BUILT)
        self.assertNotIn("put back", err)
        self.assertNotIn("Do refused", err)

    def test_attempt_two_reads_the_launch_brief_and_the_do_still_refuses(self) -> None:
        launch = (self.d / "brief.md").read_bytes()
        seen: list[bytes] = []
        err = self._run(self._spawn(seen), patch="_invoke", raises=REFUSED)
        self.assertEqual(len(seen), 2, "the retry wrapper did not retry")
        self.assertEqual(seen[1], launch, "attempt 2 was spawned on attempt 1's rewrite")
        self._refused_planned()  # a clean attempt 2 does not make the Do clean
        self.assertEqual((self.d / "brief.md").read_bytes(), launch)
        self._assert_put_back(err, "brief.md")

    def test_a_put_back_that_fails_before_a_retry_stops_it_unspawned(self) -> None:
        seen: list[bytes] = []
        outs: list[str] = []
        hit: list[str] = []
        spawn = self._spawn(seen)

        def spawn_noting_its_output_directory(leaf, workdir, prompt, **kw):
            outs.append((kw.get("env") or {}).get(OUT_ENV) or "")
            return spawn(leaf, workdir, prompt, **kw)

        with _failing("replace", self.d / "brief.md", OSError(30, "Read-only file system"), hit):
            err = self._run(spawn_noting_its_output_directory, patch="_invoke", raises=REFUSED)
        self.assertEqual(len(seen), 1, "attempt 2 was spawned on a brief that was not put back")
        self.assertTrue(hit, "no put-back of brief.md was tried")
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertFalse(state.leaf_ran_and_failed(self.d / leaves.BUILD_ERROR_LOG),
                         "the driver's refusal was settled as the builder's failure")
        self._assert_not_put_back(err, "brief.md")
        self.assertFalse(_says_put_back(self._one_line(err, "brief.md"), "brief.md"))
        # Handled as on every other refusal: an output directory nothing was staged in goes.
        self.assertTrue(outs[0], "the builder was given no output directory")
        self.assertFalse(os.path.lexists(outs[0]), "the empty output directory was kept")

    def test_what_attempt_one_planted_is_gone_before_attempt_two_and_named(self) -> None:
        # Not there at launch, so a retry must not find them either: a cleared-findings
        # ledger and a plan advisory attempt 1 wrote. Taken out first, and named at the end.
        planted = (assemble.PLAN_ADVISORY_CLEARED, "plan-advisory-forged.md")
        seen: list[list[str]] = []

        def spawn(leaf, workdir, prompt, **kw):
            seen.append(sorted(n for n in planted if os.path.lexists(self.d / n)))
            if len(seen) == 1:
                for name in planted:
                    (self.d / name).write_text("planted by attempt 1\n", encoding="utf-8")
                raise leaves.LeafError(1, ["builder"], output="", produced=False)
            _stage(Path((kw.get("env") or {}).get(OUT_ENV) or self.d))

        err = self._run(spawn, patch="_invoke", raises=REFUSED)
        self.assertEqual(len(seen), 2, "the retry wrapper did not retry")
        self.assertEqual(seen[1], [], "attempt 2 was spawned beside attempt 1's plants")
        self._refused_planned()  # a clean attempt 2 does not make the Do clean
        for name in planted:
            self.assertFalse(os.path.lexists(self.d / name), f"{name} stayed in the bundle")
            self.assertIn("taken out", _clause(self._one_line(err, name), name))

    def test_a_check_file_attempt_one_wrote_stops_the_retry_unspawned(self) -> None:
        # A Check or sign-off file stays where it is, as the hold of every later Do (#976):
        # a retry beside it could not read the bundle as it was at launch.
        calls: list[int] = []

        def spawn(leaf, workdir, prompt, **kw):
            calls.append(1)
            if len(calls) == 1:
                (self.d / "check-review.md").write_text("PASS\n", encoding="utf-8")
                raise leaves.LeafError(1, ["builder"], output="", produced=False)
            _stage(Path((kw.get("env") or {}).get(OUT_ENV) or self.d))

        err = self._run(spawn, patch="_invoke", raises=REFUSED)
        self.assertEqual(len(calls), 1, "attempt 2 was spawned beside a Check file")
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertFalse(state.leaf_ran_and_failed(self.d / leaves.BUILD_ERROR_LOG),
                         "the driver's refusal was settled as the builder's failure")
        self.assertTrue((self.d / "check-review.md").exists(), "the hold was removed")
        self.assertIn("only Check or sign-off may write", self._one_line(err, "check-review.md"))

    def test_an_interrupt_in_the_put_back_before_a_retry_stops_the_do(self) -> None:
        # Attempt 1 changes sources/ and dies transiently; a Ctrl-C lands in the put-back
        # before attempt 2. Attempt 2 is not spawned, the clean-up after the builder still
        # puts sources/ back, names it, and the interrupt goes on.
        inputs = self._seed_inputs()
        real = os.replace
        hit: list[str] = []
        calls: list[int] = []

        def replace(src, dst, *a, **kw):
            if (not hit and os.path.basename(dst) == "sources" and os.path.isdir(src)
                    and os.path.dirname(os.path.realpath(src)) == os.path.realpath(self.d)):
                hit.append(str(src))
                raise KeyboardInterrupt
            return real(src, dst, *a, **kw)

        def spawn(leaf, workdir, prompt, **kw):
            calls.append(1)
            if len(calls) == 1:
                (self.d / "sources" / "issue.json").write_text(FORGED, encoding="utf-8")
                raise leaves.LeafError(1, ["builder"], output="", produced=False)
            _stage(Path((kw.get("env") or {}).get(OUT_ENV) or self.d))

        with mock.patch.object(leaves.os, "replace", replace):
            err = self._run(spawn, patch="_invoke", raises=KeyboardInterrupt)
        self.assertEqual(len(calls), 1, "attempt 2 was spawned after the interrupt")
        self.assertTrue(hit, "no interrupt landed in a put-back")
        self.assertEqual(_tree(self.d / "sources"), inputs["sources"])
        self._assert_put_back(err, "sources")
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertFalse(state.leaf_ran_and_failed(self.d / leaves.BUILD_ERROR_LOG))


# --------------------------------------------------------------------------------------
# (c) The limits, fail-closed.
# --------------------------------------------------------------------------------------
class WhatCannotBePutBackIsNamed(_Case):

    def test_a_file_over_one_mib_is_named_and_not_put_back(self) -> None:
        self._write("plan-advisory-big.md", "x" * (MIB + 1))
        launch = (self.d / "brief.md").read_bytes()

        def tamper(d: Path, dest: Path) -> None:
            (d / "plan-advisory-big.md").write_text("forged\n", encoding="utf-8")
            (d / "brief.md").write_text(FORGED_BRIEF, encoding="utf-8")

        err = self._run(_Fake(self.d, mutate=tamper), raises=REFUSED)
        self._refused_planned()
        self.assertEqual((self.d / "brief.md").read_bytes(), launch)
        self._assert_put_back(err, "brief.md")
        self._assert_not_put_back(err, "plan-advisory-big.md")

    def test_past_64_mib_the_crossing_entry_and_all_after_it_are_not_put_back(self) -> None:
        # Counted in a fixed order: brief.md, then the other files by name
        # (loop-telemetry.json, plan-advisory-a00.md …), then the directories. With brief.md
        # and loop-telemetry.json (a few hundred bytes) counted, 63 one-MiB advisories fit;
        # a63, the 64th, would take the total past 64 MiB, so it and every entry after it —
        # a64, the small `plan-advisory-zz.md` and the directory `sources` — are not held.
        # The same in either listing order.
        names = ("plan-advisory-a00.md", "plan-advisory-a62.md", "plan-advisory-a63.md",
                 "plan-advisory-a64.md", "plan-advisory-zz.md")
        held, crossing, after = names[:2], names[2], names[3:]

        def tamper(d: Path, dest: Path) -> None:
            (d / "brief.md").write_text(FORGED_BRIEF, encoding="utf-8")
            for name in names:
                (d / name).write_text("forged\n", encoding="utf-8")
            (d / "sources" / "issue.json").write_text("forged\n", encoding="utf-8")

        real = os.listdir
        for order in ("as listed", "reversed"):
            with self.subTest(listing=order):
                self._fresh()
                for i in range(65):
                    _sparse(self.d / f"plan-advisory-a{i:02}.md", MIB)
                self._write("plan-advisory-zz.md", "small, but after the crossing entry\n")
                self._write("sources/issue.json", "{}\n")
                listing = (real if order == "as listed"
                           else lambda p=".": list(reversed(real(p))))
                with mock.patch.object(leaves.os, "listdir", listing):
                    err = self._run(_Fake(self.d, mutate=tamper), raises=REFUSED)
                self._refused_planned()
                self.assertEqual((self.d / "brief.md").read_text(encoding="utf-8"), BRIEF)
                self._assert_put_back(err, "brief.md", *held)
                self._assert_not_put_back(err, crossing, *after, "sources")

    def test_the_files_of_a_directory_not_held_whole_still_count_toward_the_total(self):
        # The total is counted over FILES in the fixed order, and only a file over 1 MiB is
        # left out of it; which directories are held is decided after that. `iteration-v1`
        # holds a link, so it is not held — but its 64 one-MiB files still count, the last
        # of them crosses 64 MiB, and `sources`, after it by name, is not held either.
        self._write("iteration-v1/SUMMARY.md", "# attempt 1\n")
        os.symlink("SUMMARY.md", self.d / "iteration-v1" / "link")
        for i in range(64):
            _sparse(self.d / "iteration-v1" / f"f{i:02}.bin", MIB)
        self._write("sources/issue.json", "{}\n")

        def tamper(d: Path, dest: Path) -> None:
            (d / "brief.md").write_text(FORGED_BRIEF, encoding="utf-8")
            (d / "sources" / "issue.json").write_text(FORGED, encoding="utf-8")

        err = self._run(_Fake(self.d, mutate=tamper), raises=REFUSED)
        self._refused_planned()
        self.assertEqual((self.d / "brief.md").read_text(encoding="utf-8"), BRIEF)
        self._assert_put_back(err, "brief.md")
        self._assert_not_put_back(err, "sources")
        self.assertEqual((self.d / "sources" / "issue.json").read_text(encoding="utf-8"), FORGED)

    def test_a_directory_not_held_whole_is_left_as_the_builder_left_it(self) -> None:
        # A directory that cannot be held whole — a file over 1 MiB, a link or a FIFO in
        # it — is never put back in part. Whatever the builder did to it (a held child
        # rewritten, the whole directory swapped for a link), it is named as not put back
        # and stays exactly as the builder left it, every child there; brief.md, beside it,
        # is put back.
        def big(p: Path) -> None:
            _sparse(p / "big.log", MIB + 1)

        def link(p: Path) -> None:
            os.symlink("a.json", p / "link")

        def fifo(p: Path) -> None:
            os.mkfifo(p / "pipe")

        def rewrite(d: Path, name: str) -> None:
            (d / name / "a.json").write_text(FORGED, encoding="utf-8")

        def swap(d: Path, name: str) -> None:
            (d / name).rename(d / f"moved-{name}")  # an unowned name: no state, never audited
            os.symlink(f"moved-{name}", d / name)

        causes = [big, link] + ([fifo] if hasattr(os, "mkfifo") else [])
        for name in ("sources", "iteration-v1"):
            for cause in causes:
                for action in (rewrite, swap):
                    with self.subTest(entry=name, cause=cause.__name__, change=action.__name__):
                        self._fresh()
                        self._write(f"{name}/a.json", "{}\n")
                        self._write(f"{name}/b.json", "{}\n")
                        cause(self.d / name)

                        def tamper(d: Path, dest: Path, name=name, action=action) -> None:
                            (d / "brief.md").write_text(FORGED_BRIEF, encoding="utf-8")
                            action(d, name)

                        left: dict[str, object] = {}

                        def note(d: Path, dest: Path, name=name, tamper=tamper) -> None:
                            tamper(d, dest)
                            left.update({n: _tree(d / n) for n in (name, f"moved-{name}")})

                        err = self._run(_Fake(self.d, mutate=note), raises=REFUSED)
                        self._refused_planned()
                        self.assertEqual((self.d / "brief.md").read_text(encoding="utf-8"),
                                         BRIEF)
                        self._assert_put_back(err, "brief.md")
                        self._assert_not_put_back(err, name)
                        self.assertEqual(_tree(self.d / name), left[name],
                                         "not as the builder left it (a partial put-back?)")
                        self.assertEqual(_tree(self.d / f"moved-{name}"), left[f"moved-{name}"])

    def test_a_link_whose_target_changed_is_named_and_never_written_through(self) -> None:
        outside = self.tmp / "notes-elsewhere.json"
        outside.write_text('{"comments": []}\n', encoding="utf-8")
        os.symlink(outside, self.d / "notes.json")
        fake = _Fake(self.d, mutate=lambda d, dest: outside.write_text(
            '{"comments": ["forged"]}\n', encoding="utf-8"))
        err = self._run(fake, raises=REFUSED)
        self._refused_planned()
        self.assertTrue((self.d / "notes.json").is_symlink(), "the link was replaced")
        self.assertEqual(outside.read_text(encoding="utf-8"), '{"comments": ["forged"]}\n',
                         "the driver wrote through a link out of the bundle")
        self._assert_not_put_back(err, "notes.json")

    def test_a_directory_holding_a_fifo_never_blocks_and_a_rerun_builds(self) -> None:
        if not hasattr(os, "mkfifo"):
            self.skipTest("no FIFOs here")
        self._write("sources/issue.json", "{}\n")
        os.mkfifo(self.d / "sources" / "pipe")  # a reader that opened it blocking would hang

        def tamper(d: Path, dest: Path) -> None:
            (d / "brief.md").write_text(FORGED_BRIEF, encoding="utf-8")
            (d / "sources" / "issue.json").write_text("forged\n", encoding="utf-8")

        fake = _Fake(self.d, mutate=tamper)
        err = self._run(fake, raises=REFUSED)
        self._refused_planned()
        self.assertEqual((self.d / "brief.md").read_text(encoding="utf-8"), BRIEF)
        self._assert_put_back(err, "brief.md")
        self._assert_not_put_back(err, "sources")
        fake.mutate = None  # the residual: named once, at the Do that changed it
        self._run(fake)
        self.assertEqual(state.state(self.d), state.BUILT)

    def test_an_audited_file_unreadable_at_launch_refuses_before_the_builder_starts(self):
        # Made unreadable by a failing os.open for that one path, which root cannot bypass.
        # Refused before the driver's own Do-time writes: no attempt is counted.
        for rel in ("notes.json", "sources/issue.json"):
            with self.subTest(path=rel):
                self._fresh()
                self._write(rel, "{}\n")
                fake = _Fake(self.d)
                hit: list[str] = []
                with _failing("open", self.d / rel, PermissionError(13, "Permission denied"),
                              hit):
                    err = self._run(fake, raises=REFUSED)
                self.assertTrue(hit, f"{rel} was never opened")
                self.assertEqual(fake.calls, 0, "the builder was started")
                self.assertEqual(state.state(self.d), state.PLANNED)
                self.assertIn(json.dumps(rel), self._one_line(err, rel))
                self.assertFalse((self.d / "loop-telemetry.json").exists(),
                                 "a Do refused before launch counted an attempt")

    def test_an_audited_file_with_no_read_permission_at_launch_refuses_too(self) -> None:
        if os.geteuid() == 0:
            self.skipTest("root reads a mode-000 file")
        self._write("notes.json", "{}\n")
        (self.d / "notes.json").chmod(0)
        fake = _Fake(self.d)
        try:
            err = self._run(fake, raises=REFUSED)
        finally:
            (self.d / "notes.json").chmod(0o644)
        self.assertEqual(fake.calls, 0, "the builder was started")
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertIn(json.dumps("notes.json"), err)

    def test_a_put_back_that_fails_is_named_as_not_put_back(self) -> None:
        hit: list[str] = []
        fake = _Fake(self.d, mutate=lambda d, dest: (d / "brief.md").write_text(
            FORGED_BRIEF, encoding="utf-8"))
        with _failing("replace", self.d / "brief.md", OSError(30, "Read-only file system"), hit):
            err = self._run(fake, raises=REFUSED)
        self.assertTrue(hit, "no put-back of brief.md was tried")
        self._refused_planned()
        self._assert_not_put_back(err, "brief.md")
        self.assertEqual((self.d / "brief.md").read_text(encoding="utf-8"), FORGED_BRIEF)
        self.assertEqual([n for n in os.listdir(self.d) if n.startswith(".pdca-")], [],
                         "a failed put-back left a temporary entry in the bundle")

    def test_a_put_back_counts_only_once_it_reads_as_the_listing_says(self) -> None:
        # The bytes are held a moment after the pre-launch listing is taken. A writer that
        # changes brief.md in between leaves the hold disagreeing with the listing: the
        # put-back itself then works, but brief.md does not read as the listing says it
        # did, so it is never named as put back. Each listing is followed by a new write.
        real = leaves._bundle_listing
        listings: list[int] = []

        def listing(d: Path, owned: list[str]) -> dict:
            before = real(d, owned)
            listings.append(1)
            (d / "brief.md").write_text(BRIEF + f"\nchanged after listing {len(listings)}\n",
                                        encoding="utf-8")
            return before

        fake = _Fake(self.d, mutate=lambda d, dest: (d / "brief.md").write_text(
            FORGED_BRIEF, encoding="utf-8"))
        with mock.patch.object(leaves, "_bundle_listing", listing):
            err = self._run(fake, raises=REFUSED)
        self._refused_planned()
        self._assert_not_put_back(err, "brief.md")

    def test_a_bundle_the_builder_made_read_only_claims_no_put_back(self) -> None:
        if os.geteuid() == 0:
            self.skipTest("root can write into a read-only directory")

        def tamper(d: Path, dest: Path) -> None:
            (d / "brief.md").write_text(FORGED_BRIEF, encoding="utf-8")
            d.chmod(0o555)

        try:
            err = self._run(_Fake(self.d, mutate=tamper), raises=REFUSED)
        finally:
            self.d.chmod(0o755)
        self.assertEqual(state.state(self.d), state.PLANNED)
        self._assert_not_put_back(err, "brief.md")


class AnUnlistableBundleIsStillPutBack(_Case):
    """The builder leaves the bundle a directory that can be entered and written but not
    listed. What was there at launch is still read by its name and put back, each entry is
    named as put back or not, and the line says the bundle could not be listed — after the
    builder exits 0, after it raises, and when that stops a retry."""

    FORGED_NOTES = '{"comments": ["forged context"]}\n'

    def setUp(self) -> None:
        super().setUp()
        if os.geteuid() == 0:
            self.skipTest("root lists a directory it may not read")
        self._seed_inputs()
        self.launch = {n: (self.d / n).read_bytes() for n in ("notes.json", "brief.md")}

    def tearDown(self) -> None:
        self.d.chmod(0o755)  # listable again, so it can be removed whatever happened
        super().tearDown()

    def _tamper(self, d: Path, *_dest: Path) -> None:
        (d / "notes.json").write_text(self.FORGED_NOTES, encoding="utf-8")
        d.chmod(0o333)  # enter and write, but not list

    def _check(self, err: str) -> None:
        self.d.chmod(0o755)
        self._refused_planned()
        self.assertEqual((self.d / "notes.json").read_bytes(), self.launch["notes.json"],
                         "notes.json stayed as the builder left it")
        self._assert_put_back(err, "notes.json")
        self.assertIn("could not be listed", self._one_line(err, "notes.json"))

    def test_after_the_builder_exits_0(self) -> None:
        self._check(self._run(_Fake(self.d, mutate=self._tamper), raises=REFUSED))

    def test_after_the_builder_raises(self) -> None:
        fake = _Fake(self.d, mutate=self._tamper, raise_=RuntimeError("builder blew up"))
        self._check(self._run(fake, raises=RuntimeError))

    def test_when_it_stops_a_retry(self) -> None:
        # The REAL retry wrapper; attempt 1 rewrites notes.json, hides the bundle's listing
        # and dies transiently. Attempt 2 is not spawned: what else attempt 1 left cannot be
        # seen. The refusal is the driver's, not a settled failure of the builder's.
        calls: list[int] = []

        def spawn(leaf, workdir, prompt, **kw):
            calls.append(1)
            if len(calls) == 1:
                self._tamper(self.d)
                raise leaves.LeafError(1, ["builder"], output="", produced=False)
            _stage(Path((kw.get("env") or {}).get(OUT_ENV) or self.d))

        err = self._run(spawn, patch="_invoke", raises=REFUSED)
        self.assertEqual(len(calls), 1, "attempt 2 was spawned on a bundle it could not list")
        self.assertFalse(state.leaf_ran_and_failed(self.d / leaves.BUILD_ERROR_LOG),
                         "the driver's refusal was settled as the builder's failure")
        self._check(err)

    def test_a_put_back_that_fails_there_is_named_as_not_put_back(self) -> None:
        def tamper(d: Path, dest: Path) -> None:
            (d / "brief.md").write_text(FORGED_BRIEF, encoding="utf-8")
            self._tamper(d)

        with _failing("replace", self.d / "brief.md", OSError(30, "Read-only file system")):
            err = self._run(_Fake(self.d, mutate=tamper), raises=REFUSED)
        self._check(err)
        self._assert_not_put_back(err, "brief.md")


if __name__ == "__main__":
    unittest.main()

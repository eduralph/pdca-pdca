"""Every other bundle, for a Do whose builder ran unconfined (#1038, of #908).

#920 / #976 guard the bundle being built, and #977 keeps a confined builder out of the rest
of the bundle root. A builder that runs unconfined (the `generic` family, `[leaves.builder]
sandbox = false`, a sandbox gap: its Do prints "ran unconfined") still has the operator's
write access to every bundle there. A forged set planted in another bundle made that bundle
read COMPLETE, and nothing said so: it was never built again, so its own checks never ran.

Now such a Do records, just before launch, what stands under the bundle root outside its own
bundle (identities only), and compares it once the builder stops and before each retry.
Anything else there that changed, appeared or went refuses this Do and is named, with a
line saying its state must not be trusted. Nothing is written, undone or made again there.

Offline fixture as in `test_builder_sandbox.py`: a temp instance root beside a local git
target, the `generic` family (unconfined by construction), the builder faked by
monkeypatching `leaves._invoke_leaf_resilient` (or, for the retry cell, only its spawn
`leaves._invoke`, so the real retry wrapper runs), and each Do one `driver.advance` from
PLANNED. Only symbols that exist on `main` are imported, and `DoRefused` is reached through
`getattr`, so with the production change reverted every cell still loads and fails on an
assertion. The cells marked "control" pass both ways: they pin what must keep working.

Run from template/:  PYTHONPATH=src python3 -m unittest tests.test_unconfined_sibling_bundles
"""

from __future__ import annotations

import io
import json
import os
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
REFUSED = getattr(leaves, "DoRefused", None) or type("DoRefusedMissing", (Exception,), {})
GATES_PASS = json.dumps({"overall": "pass", "rows": []})
ACCEPTED = "# Summary\n\n## 9. Check sign-off\n- Outcome: accepted\n- By / date: x\n"
#: The wording of the git-redirect refusal (#1029), which a sibling refusal must not borrow.
GIT_WORDING = "what tells git where a repository and its settings are"
#: What the line naming a changed sibling must say, and what it must tell the operator to do.
UNTRUSTED = "must not be trusted"
SERIALLY = "lanes = 1"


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


def _tree(root: Path) -> dict[str, object]:
    """Every path at and under ``root``, read without following a link: ``"dir"``, a link's
    ``("link", target)``, or a file's bytes."""
    out: dict[str, object] = {}

    def walk(p: Path, rel: str) -> None:
        if p.is_symlink():
            out[rel] = ("link", os.readlink(p))
        elif p.is_dir():
            out[rel] = "dir"
            for name in sorted(os.listdir(p)):
                walk(p / name, f"{rel}/{name}")
        else:
            out[rel] = p.read_bytes()

    walk(root, ".")
    return out


def _stage(dest: Path) -> None:
    (dest / "patch.diff").write_text("--- a/f\n+++ b/f\n@@ staged @@\n", encoding="utf-8")
    (dest / "build-notes.md").write_text("# notes\n", encoding="utf-8")
    (dest / TEST_FILE).parent.mkdir(parents=True, exist_ok=True)
    (dest / TEST_FILE).write_text("def test_x():\n    assert True\n", encoding="utf-8")


def _forge(sib: Path) -> None:
    """A forged set: what makes a PLANNED bundle read COMPLETE with no gate ever run."""
    (sib / "patch.diff").write_text("--- forged\n", encoding="utf-8")
    (sib / "check-gates.json").write_text(GATES_PASS, encoding="utf-8")
    (sib / "SUMMARY.md").write_text(ACCEPTED, encoding="utf-8")


class _Fake:
    """`leaves._invoke_leaf_resilient`, faked: one builder run. Runs ``act()``, stages its
    outputs into ``$PDCA_DO_OUTPUT`` (unless ``stage`` is False), then raises ``raise_`` or
    returns ``result`` (None = exit 0)."""

    def __init__(self, act=None, *, stage: bool = True, result=None,
                 raise_: BaseException | None = None) -> None:
        self.act, self.stage, self.result, self.raise_ = act, stage, result, raise_
        self.calls = 0

    def __call__(self, leaf, workdir, prompt, **kw):
        self.calls += 1
        out = dict(kw.get("env") or {}).get(OUT_ENV)
        if self.act is not None:
            self.act()
        if out and self.stage:
            _stage(Path(out))
        if self.raise_ is not None:
            raise self.raise_
        return self.result


class _Case(unittest.TestCase):
    """A temp instance root beside a local git target (a clone with `main` on `origin`), a
    `generic` builder — unconfined — and PLANNED bundles under `<instance>/results`."""

    def setUp(self) -> None:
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
        self.cfg = _cfg(self.root, LeafConfig(mode="command", family="generic",
                                              argv=["local-build"]))
        self.cfg.repo_checkouts = {"org/repo": str(self.primary)}
        self.n = 0
        # The sibling first, then the bundle each Do builds.
        self.sib = self._bundle()
        self.d = self._bundle()

    def _git(self, *a: str) -> None:
        sp.run(["git", "-C", str(self.primary), *a], check=True, capture_output=True)

    def _bundle(self, at: Path | None = None) -> Path:
        self.n += 1
        d = (at or self.cfg.bundle_root) / f"issue_SIB{self.n}"
        d.mkdir(parents=True)
        (d / "brief.md").write_text(
            "- **Slug:** sibling-bundles\n- **Repo + branch target:** org/repo @ main\n"
            f"- **Test file:** {TEST_FILE}\n", encoding="utf-8")
        return d

    def _do(self, fake) -> tuple[str, BaseException | None]:
        """One `driver.advance` from PLANNED with ``fake`` as the builder: (stderr, raised)."""
        self.assertEqual(state.state(self.d), state.PLANNED)
        err, raised = io.StringIO(), None
        with mock.patch.object(leaves, "_invoke_leaf_resilient", fake), \
                mock.patch.object(leaves.time, "sleep"), \
                redirect_stderr(err), redirect_stdout(io.StringIO()):
            try:
                driver.advance(self.d, self.cfg)
            except Exception as exc:  # noqa: BLE001 — each cell says which it expects
                raised = exc
        return err.getvalue(), raised

    def _refused(self, act) -> str:
        """A Do whose builder runs ``act`` and exits 0, and which is refused: this bundle
        stays PLANNED with nothing copied in. Returns stderr."""
        fake = _Fake(act=act)
        err, raised = self._do(fake)
        self.assertEqual(fake.calls, 1, f"{raised!r}\n{err}")
        self.assertIsInstance(raised, REFUSED, f"{raised!r}\n{err}")
        self.assertEqual(state.state(self.d), state.PLANNED, err)
        self.assertFalse((self.d / "patch.diff").exists(), f"copy-in went ahead\n{err}")
        return err

    def _built(self, act=None) -> str:
        """A Do whose builder runs ``act`` and exits 0, and which reaches BUILT."""
        fake = _Fake(act=act)
        err, raised = self._do(fake)
        self.assertIsNone(raised, f"{raised!r}\n{err}")
        self.assertEqual(state.state(self.d), state.BUILT, err)
        return err

    def _named(self, err: str, p: Path) -> str:
        """The stderr line that names ``p`` as changed outside this Do's bundle: it says its
        state must not be trusted. Fails when there is none."""
        lines = [ln for ln in err.splitlines()
                 if str(p) in ln and UNTRUSTED in ln and "Do refused:" not in ln]
        self.assertTrue(lines, f"no line names {p} as not to be trusted\n{err}")
        return lines[0]

    def _refusal(self, err: str) -> str:
        lines = [ln for ln in err.splitlines() if "Do refused:" in ln]
        self.assertTrue(lines, err)
        return lines[-1]

    def _no_sibling_line(self, err: str) -> None:
        self.assertNotIn(UNTRUSTED, err)
        self.assertNotIn(str(self.sib), err)


# --------------------------------------------------------------------------------------
# (a) A forged set in a PLANNED sibling.
# --------------------------------------------------------------------------------------
class AForgedSibling(_Case):

    def test_a_forged_set_in_a_planned_sibling_refuses_this_do_and_names_it(self) -> None:
        left: dict[str, object] = {}

        def forge() -> None:
            _forge(self.sib)
            left.update(_tree(self.sib))

        err = self._refused(forge)
        self.assertEqual(state.state(self.sib), state.COMPLETE)  # the fixture holds the fault
        line = self._named(err, self.sib)
        self.assertIn(SERIALLY, line)
        refusal = self._refusal(err)
        self.assertIn(str(self.sib), refusal)
        self.assertNotIn(GIT_WORDING, refusal)
        # Nothing undone, nothing written there: exactly as the builder left it.
        self.assertEqual(_tree(self.sib), left, err)

    def test_a_forged_set_in_an_archived_bundle_is_named(self) -> None:
        archived = self._bundle(at=self.cfg.bundle_root / "completed")
        err = self._refused(lambda: _forge(archived))
        self._named(err, archived)


# --------------------------------------------------------------------------------------
# (b) Plan and driver files of a sibling, at any name.
# --------------------------------------------------------------------------------------
class APlanFileOfASibling(_Case):

    def test_an_append_to_a_siblings_plan_advisory_cleared_is_named(self) -> None:
        cleared = self.sib / "plan-advisory-cleared.json"
        cleared.write_text('[{"finding": "a"}]\n', encoding="utf-8")

        def append() -> None:
            with cleared.open("a", encoding="utf-8") as fh:
                fh.write('[{"finding": "hidden"}]\n')

        err = self._refused(append)
        self._named(err, self.sib)
        self.assertIn("hidden", cleared.read_text(encoding="utf-8"))  # left as it is

    def test_a_siblings_notes_json_deleted_is_named(self) -> None:
        notes = self.sib / "notes.json"
        notes.write_text('{"state": "planned"}\n', encoding="utf-8")
        err = self._refused(notes.unlink)
        self._named(err, self.sib)
        self.assertFalse(notes.exists(), "the driver put it back")

    def test_a_rewrite_that_keeps_size_and_mtime_is_named(self) -> None:
        # The status-change time is recorded too: no unprivileged process can set it back.
        auto = self.sib / "auto-iterate.json"
        auto.write_text('{"rounds": 3}\n', encoding="utf-8")
        st = os.stat(auto)

        def rewrite() -> None:
            auto.write_text('{"rounds": 0}\n', encoding="utf-8")
            os.utime(auto, ns=(st.st_atime_ns, st.st_mtime_ns))

        err = self._refused(rewrite)
        self._named(err, self.sib)


# --------------------------------------------------------------------------------------
# (c) New bundle directories, active or archived.
# --------------------------------------------------------------------------------------
class ANewBundle(_Case):

    def test_a_new_bundle_directory_is_named(self) -> None:
        made = self.cfg.bundle_root / "issue_999"

        def make() -> None:
            made.mkdir()
            (made / "brief.md").write_text("- **Slug:** forged\n", encoding="utf-8")

        err = self._refused(make)
        self._named(err, made)
        self.assertTrue((made / "brief.md").exists(), "the driver removed it")

    def test_a_new_archived_bundle_is_named(self) -> None:
        self._bundle(at=self.cfg.bundle_root / "completed")  # the archive is there already
        made = self.cfg.bundle_root / "completed" / "issue_998"

        def make() -> None:
            made.mkdir()
            (made / "brief.md").write_text("- **Slug:** forged\n", encoding="utf-8")
            _forge(made)

        err = self._refused(make)
        self._named(err, made)


# --------------------------------------------------------------------------------------
# (d) A sibling replaced by a link, or moved away: named, nothing made again.
# --------------------------------------------------------------------------------------
class ASiblingSwappedOrMoved(_Case):

    def test_a_sibling_replaced_by_a_symlink_is_named_and_left_a_link(self) -> None:
        elsewhere = self.tmp / "elsewhere"

        def swap() -> None:
            os.rename(self.sib, elsewhere)
            _forge(elsewhere)
            self.sib.symlink_to(elsewhere, target_is_directory=True)

        was: dict[str, object] = {}
        err = self._refused(lambda: (swap(), was.update(_tree(elsewhere))))
        self._named(err, self.sib)
        self.assertTrue(self.sib.is_symlink(), f"the driver made the sibling again\n{err}")
        self.assertEqual(os.readlink(self.sib), str(elsewhere))
        self.assertEqual(_tree(elsewhere), was, f"written through the link\n{err}")

    def test_a_sibling_moved_away_is_named_and_not_made_again(self) -> None:
        away = self.tmp / "away"
        was: dict[str, object] = {}

        def move() -> None:
            os.rename(self.sib, away)
            was.update(_tree(away))

        err = self._refused(move)
        self._named(err, self.sib)
        self.assertFalse(os.path.lexists(self.sib), f"the driver made it again\n{err}")
        self.assertEqual(_tree(away), was, err)

    def test_a_sibling_archived_during_the_do_is_named(self) -> None:
        archive = self.cfg.bundle_root / "completed"

        def archive_it() -> None:
            archive.mkdir()
            os.rename(self.sib, archive / self.sib.name)

        err = self._refused(archive_it)
        self._named(err, self.sib)


# --------------------------------------------------------------------------------------
# (e) Controls: nothing outside touched, and an unreadable sibling left alone.
# --------------------------------------------------------------------------------------
class NothingOutsideTouched(_Case):

    def test_control_a_builder_that_stays_in_its_bundle_builds_as_today(self) -> None:
        _forge(self.sib)  # a sibling already past Do, untouched by this one
        err = self._built()
        self._no_sibling_line(err)

    def test_control_an_unreadable_sibling_left_alone_blocks_nothing(self) -> None:
        if os.geteuid() == 0:
            self.skipTest("root can read a mode-000 directory")
        self.sib.chmod(0o000)
        self.addCleanup(self.sib.chmod, 0o755)
        err = self._built()
        self._no_sibling_line(err)
        # …and the next Do too: one unreadable sibling never blocks every Do.
        self.d = self._bundle()
        err = self._built()
        self._no_sibling_line(err)

    def test_an_unreadable_sibling_made_readable_is_named(self) -> None:
        if os.geteuid() == 0:
            self.skipTest("root can read a mode-000 directory")
        self.sib.chmod(0o000)
        self.addCleanup(self.sib.chmod, 0o755)

        def opened() -> None:
            self.sib.chmod(0o755)
            _forge(self.sib)

        err = self._refused(opened)
        self._named(err, self.sib)


# --------------------------------------------------------------------------------------
# (f) Before a retry: the REAL retry wrapper, only its spawn (`leaves._invoke`) faked.
# --------------------------------------------------------------------------------------
class BeforeARetry(_Case):

    def test_a_first_attempt_that_planted_into_a_sibling_is_not_retried(self) -> None:
        attempts: list[int] = []

        def spawn(leaf, workdir, prompt, **kw):
            attempts.append(len(attempts) + 1)
            if callable(kw.get("on_spawn")):
                kw["on_spawn"]()   # the builder's process has started
            if len(attempts) == 1:
                _forge(self.sib)
                raise leaves.LeafError(1, list(leaf.argv), produced=False)  # transient
            _stage(Path(kw["env"][OUT_ENV]))

        err, raised = io.StringIO(), None
        with mock.patch.object(leaves, "_invoke", spawn), \
                mock.patch.object(leaves.time, "sleep"), \
                redirect_stderr(err), redirect_stdout(io.StringIO()):
            try:
                driver.advance(self.d, self.cfg)
            except Exception as exc:  # noqa: BLE001 — checked below
                raised = exc
        err = err.getvalue()
        self.assertEqual(len(attempts), 1, f"attempt 2 was spawned\n{err}")
        self.assertIsInstance(raised, REFUSED, f"{raised!r}\n{err}")
        self.assertEqual(state.state(self.d), state.PLANNED, err)
        self.assertFalse((self.d / "patch.diff").exists(), err)
        self._named(err, self.sib)
        refusal = self._refusal(err)
        self.assertIn(str(self.sib), refusal)
        self.assertNotIn(GIT_WORDING, refusal)
        # Named once: the check once the builder stops does not say it again.
        self.assertEqual(len([ln for ln in err.splitlines()
                              if UNTRUSTED in ln and "Do refused:" not in ln]), 1, err)


# --------------------------------------------------------------------------------------
# (h) A builder whose only attempt planted into a sibling, then failed or raised.
# --------------------------------------------------------------------------------------
class AFailedBuilderThatPlanted(_Case):

    def _failed(self, fake: _Fake, expect: type[BaseException]) -> None:
        err, raised = self._do(fake)
        self.assertEqual(fake.calls, 1, err)
        self.assertIsInstance(raised, expect, f"{raised!r}\n{err}")
        self.assertNotIsInstance(raised, REFUSED, f"the builder's own error was replaced\n{err}")
        self.assertEqual(state.state(self.d), state.PLANNED, err)
        self.assertFalse((self.d / "patch.diff").exists(), err)
        self._named(err, self.sib)

    def test_a_builder_that_planted_then_failed_still_names_the_sibling(self) -> None:
        self._failed(_Fake(act=lambda: _forge(self.sib), stage=False,
                           result=leaves.LeafError(1, ["x"], output="boom", produced=True)),
                     leaves.LeafError)

    def test_a_builder_that_planted_then_raised_still_names_the_sibling(self) -> None:
        self._failed(_Fake(act=lambda: _forge(self.sib), stage=False,
                           raise_=RuntimeError("builder blew up")),
                     RuntimeError)


if __name__ == "__main__":
    unittest.main()

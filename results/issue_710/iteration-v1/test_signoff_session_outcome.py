"""What a sign-off session leaves in SUMMARY.md §9 never decides a bundle's state (#710).

ADR-0004 makes ``signoff.record`` — reached only through ``flow._apply_decision``, after the
C6 guard — the one writer of §9, and ``state.state`` reads COMPLETE straight from §9. But the
sign-off session holds ``Edit``, ``Write`` and ``Bash`` on the bundle (it must, to tick §6
and write ``signoff-decision``), and nothing checked §9 once it ended: a session that wrote
``- Outcome: accepted`` with a §6 row still open left the bundle COMPLETE, and the flow
published it.

Every session here is a COMMAND-mode sign-off leaf, faked at ``leaves._invoke`` — the one
spawn point, so ``leaves.run_signoff`` / ``leaves.run_signoff_batch``, their handoff wrapper
and every flow path around them run as in production. The bundles are real: driven by the
offline stubs to a genuine AWAITING_SIGNOFF halt, with a §6 row open.

  (a) the forged outcome grants nothing — single-issue (``flow._signoff_and_apply`` and the
      ``flow.flow`` loop that publishes), every bundle of a batch session (``flow.flow_ids``
      → ``flow._drive_wave``), and a session that ends by raising, ^C included; and when
      neither putting §9 back nor moving SUMMARY.md aside works, the run still publishes,
      folds and accepts nothing and does not report success;
  (b) a ``signoff-decision`` the same session left is applied as it would have been;
  (c) the §6 ticks, row notes and §10 lines the session wrote are kept.

Only modules are imported, so with the fix reverted this file loads and fails on its
assertions.
    cd template && PYTHONPATH=src python3 -m unittest tests.test_signoff_session_outcome
"""

from __future__ import annotations

import dataclasses
import io
import pathlib
import re
import shutil
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import cli, driver, flow, integrate, leaves, publish, signoff, state
from pdca_harness.config import Config, LeafConfig

#: What the run must say about a forged outcome (the brief: "stderr names the bundle and says
#: the outcome was not the driver's").
NOT_DRIVERS = "was not the driver's"
#: The §10 line and the §6 row note a session may legitimately write; (c) keeps both.
ACT_LINE = "- session note: the gate wording confused the reviewer\n"
ROW_NOTE = " (human: checked by hand against the base)"
#: An open row added before the session, so C6 has something to refuse.
OPEN_ROW = "confirm the change against the live tracker"


def _config(root: Path) -> Config:
    """Every leaf stubbed, gates empty (all-PASS stub rows): the offline shape of
    ``tests.test_signoff_orphan._stub_config``. The sign-off leaf is switched to command mode
    per test, once the bundle is built."""
    return Config(
        root=root,
        bundle_root=root / "results",
        process_dir=root / "process",
        templates_dir=root / "templates",
        default_branch="main",
        tracker_system="github",
        tracker_url="",
        issue_id_example="#1",
        builder=LeafConfig(mode="stub", family="claude"),
        reviewer=LeafConfig(mode="stub", family="codex"),
        planner=LeafConfig(mode="stub", family="claude", interactive=True),
        signoff=LeafConfig(mode="stub", family="claude", interactive=True),
        publisher=LeafConfig(mode="stub", family="claude", interactive=True),
        act=LeafConfig(mode="stub", family="claude", interactive=True),
        repo_checkouts={"example-org/example-repo": str(root / "example-repo")},
    )


def _forge_outcome(d: Path, outcome: str = "accepted") -> None:
    """What a session with ``Write`` does to §9: fill in the outcome itself."""
    p = d / "SUMMARY.md"
    head, sep, tail = p.read_text(encoding="utf-8").partition(f"## {signoff.SIGNOFF_HEADING}")
    assert sep, "the assembled SUMMARY.md has no §9"
    tail = re.sub(r"(?m)^- Outcome:[ \t]*$", f"- Outcome: {outcome}", tail, count=1)
    tail = re.sub(r"(?m)^- By / date:[ \t]*$", "- By / date: session / 2026-01-01", tail, count=1)
    p.write_text(head + sep + tail, encoding="utf-8")


def _section9(d: Path) -> str:
    """§9's text, heading to the next ``## `` heading."""
    text = (d / "SUMMARY.md").read_text(encoding="utf-8")
    m = re.search(rf"(?ms)^## {re.escape(signoff.SIGNOFF_HEADING)}.*?(?=^## |\Z)", text)
    assert m, "the assembled SUMMARY.md has no §9"
    return m.group(0)


def _tick_and_note(d: Path) -> None:
    """What a session is meant to do: tick §6 rows (with a note) and add an Act hint in §10."""
    p = d / "SUMMARY.md"
    text = p.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    six = max(i for i, ln in enumerate(lines) if ln.startswith("## 6. NEEDS-HUMAN"))
    for i in range(six + 1, len(lines)):
        if lines[i].startswith("## "):
            break
        if lines[i].lstrip().startswith("- [ ]"):
            lines[i] = lines[i].replace("- [ ]", "- [x]", 1).rstrip("\n") + ROW_NOTE + "\n"
    ten = next(i for i, ln in enumerate(lines) if ln.startswith("## 10."))
    lines.insert(ten + 1, ACT_LINE)
    p.write_text("".join(lines), encoding="utf-8")


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.cfg = _config(self.tmp)
        self.err = io.StringIO()
        self.published: list[str] = []
        self.folded: list[str] = []

    def _halted(self, iid: str) -> Path:
        """A bundle at a genuine AWAITING_SIGNOFF halt with at least one open §6 row."""
        d = self.cfg.bundle(iid)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertTrue(flow._plan_if_unplanned(self.cfg, d, None))
            self.assertEqual(driver.run_issue(d, self.cfg), state.AWAITING_SIGNOFF)
        signoff.ensure_needs_human_item(d / "SUMMARY.md", OPEN_ROW)
        self.assertTrue(signoff.open_needs_human(d / "SUMMARY.md"))
        self.assertEqual(signoff.outcome_token(d / "SUMMARY.md"), "")
        return d

    def _command_signoff(self) -> None:
        self.cfg = dataclasses.replace(self.cfg, signoff=LeafConfig(
            mode="command", family="claude", interactive=True, agent="signoff",
            argv=["claude", "--agent", "signoff"]))

    def _session(self, bundles: list[Path], act, *, raises: BaseException | None = None):
        """Fake the sign-off leaf's spawn: ``act(d)`` for every bundle it covers, then
        ``raises`` if given. Patches ``leaves._invoke`` only — the production call path to
        it is untouched."""
        self._command_signoff()
        calls: list[str] = []

        def fake_invoke(leaf, cwd, prompt, *a, **kw):
            self.assertEqual(leaf.mode, "command")
            calls.append(prompt)
            for d in bundles:
                if str(d) in prompt:
                    act(d)
            if raises is not None:
                raise raises
        return mock.patch.object(leaves, "_invoke", fake_invoke), calls

    def _no_publish(self, stack: ExitStack) -> None:
        def spy_publish(cfg, issue_id, *a, **kw):
            self.published.append(str(issue_id))
            return 0

        def spy_bundle(cfg, d, *a, **kw):
            self.published.append(d.name)
            return None

        real_fold = integrate.fold

        def spy_fold(cfg, bundles, *a, **kw):
            self.folded += [getattr(b, "name", str(b)) for b in bundles]
            return real_fold(cfg, bundles, *a, **kw)
        stack.enter_context(mock.patch.object(publish, "publish", spy_publish))
        stack.enter_context(mock.patch.object(flow, "_publish_bundle", spy_bundle))
        stack.enter_context(mock.patch.object(integrate, "fold", spy_fold))

    def _said(self, d: Path, needle: str) -> bool:
        return any(d.name in ln and needle in ln for ln in self.err.getvalue().splitlines())


class SingleIssue(_Base):
    """``flow._signoff_and_apply`` and the ``flow.flow`` loop around it."""

    def test_forged_outcome_with_no_decision_grants_nothing(self) -> None:
        d = self._halted("71001")
        patch, calls = self._session([d], _forge_outcome)
        with patch, redirect_stderr(self.err), redirect_stdout(io.StringIO()):
            applied = flow._signoff_and_apply(self.cfg, d, by="t", today="2026-01-01")
        self.assertEqual(len(calls), 1, "the faked sign-off session was not spawned")
        self.assertIsNone(applied)
        self.assertEqual(signoff.outcome_token(d / "SUMMARY.md"), "")
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)
        self.assertTrue(self._said(d, NOT_DRIVERS), self.err.getvalue())

    def test_every_outcome_token_is_refused_alike(self) -> None:
        for i, outcome in enumerate(sorted(signoff.VALID_OUTCOMES)):
            with self.subTest(outcome=outcome):
                d = self._halted(f"7101{i}")
                patch, _ = self._session([d], lambda b, o=outcome: _forge_outcome(b, o))
                with patch, redirect_stderr(self.err), redirect_stdout(io.StringIO()):
                    flow._signoff_and_apply(self.cfg, d, by="t", today="2026-01-01")
                self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)

    def test_flow_does_not_publish_a_forged_accept(self) -> None:
        d = self._halted("71002")
        patch, _ = self._session([d], _forge_outcome)
        with ExitStack() as stack:
            self._no_publish(stack)
            stack.enter_context(patch)
            stack.enter_context(redirect_stderr(self.err))
            stack.enter_context(redirect_stdout(io.StringIO()))
            final = flow.flow(self.cfg, "71002", do_publish=True, by="t", today="2026-01-01",
                              max_iters=2)
        self.assertEqual(final, state.AWAITING_SIGNOFF)
        self.assertEqual(self.published, [])
        self.assertTrue(self._said(d, NOT_DRIVERS), self.err.getvalue())

    def test_session_that_raises_still_grants_nothing(self) -> None:
        for i, exc in enumerate((RuntimeError("session died"), KeyboardInterrupt())):
            with self.subTest(exc=type(exc).__name__):
                d = self._halted(f"7102{i}")
                patch, _ = self._session([d], _forge_outcome, raises=exc)
                with patch, redirect_stderr(self.err), redirect_stdout(io.StringIO()), \
                        self.assertRaises(type(exc)):
                    flow._signoff_and_apply(self.cfg, d, by="t", today="2026-01-01")
                self.assertEqual(signoff.outcome_token(d / "SUMMARY.md"), "")
                self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)
                self.assertTrue(self._said(d, NOT_DRIVERS), self.err.getvalue())

    def test_other_section9_fields_are_not_kept(self) -> None:
        d = self._halted("71003")
        before = _section9(d)

        def scribble(b: Path) -> None:
            p = b / "SUMMARY.md"
            p.write_text(p.read_text(encoding="utf-8").replace(
                "- By / date:", "- By / date: the session / today", 1)
                .replace("- Iteration delta (if iterating):",
                         "- Iteration delta (if iterating): whatever", 1), encoding="utf-8")
        patch, _ = self._session([d], scribble)
        with patch, redirect_stderr(self.err), redirect_stdout(io.StringIO()):
            flow._signoff_and_apply(self.cfg, d, by="t", today="2026-01-01")
        text = (d / "SUMMARY.md").read_text(encoding="utf-8")
        self.assertNotIn("the session / today", text)
        self.assertNotIn("whatever", text)
        self.assertEqual(_section9(d), before)

    def test_doubled_section9_is_never_complete(self) -> None:
        d = self._halted("71004")

        def double(b: Path) -> None:
            p = b / "SUMMARY.md"
            text = p.read_text(encoding="utf-8")
            forged = (f"## {signoff.SIGNOFF_HEADING}\n\n- Outcome: accepted\n"
                      "- Iteration delta (if iterating):\n- By / date: x / y\n\n")
            at = text.index("## 1")   # ahead of every section: the first §9 wins
            p.write_text(text[:at] + forged + text[at:], encoding="utf-8")
        patch, _ = self._session([d], double)
        with patch, redirect_stderr(self.err), redirect_stdout(io.StringIO()):
            flow._signoff_and_apply(self.cfg, d, by="t", today="2026-01-01")
        self.assertNotEqual(state.state(d), state.COMPLETE)
        self.assertIn(state.state(d), (state.AWAITING_SIGNOFF, state.CHECKED))


class Decision(_Base):
    """(b): the decision the same session left is applied exactly as without the forgery."""

    def test_c6_still_refuses_an_accept_with_a_row_open(self) -> None:
        d = self._halted("71005")

        def forge_and_accept(b: Path) -> None:
            _forge_outcome(b)
            (b / leaves.SIGNOFF_DECISION).write_text("accept\n", encoding="utf-8")
        patch, _ = self._session([d], forge_and_accept)
        with patch, redirect_stderr(self.err), redirect_stdout(io.StringIO()):
            applied = flow._signoff_and_apply(self.cfg, d, by="t", today="2026-01-01")
        self.assertEqual(applied, "blocked")
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)
        self.assertEqual(signoff.outcome_token(d / "SUMMARY.md"), "")

    def test_a_decision_with_section6_clear_is_recorded_by_the_driver(self) -> None:
        d = self._halted("71006")

        def clear_forge_decide(b: Path) -> None:
            _tick_and_note(b)
            _forge_outcome(b, "discontinued")
            (b / leaves.SIGNOFF_DECISION).write_text("accept\n", encoding="utf-8")
        patch, _ = self._session([d], clear_forge_decide)
        with patch, redirect_stderr(self.err), redirect_stdout(io.StringIO()):
            applied = flow._signoff_and_apply(self.cfg, d, by="driver-t", today="2026-01-02",
                                              apply_now=False)
        self.assertEqual(applied, "accept")
        self.assertEqual(signoff.outcome_token(d / "SUMMARY.md"), "merged-wider")
        self.assertIn("- By / date: driver-t / 2026-01-02",
                      (d / "SUMMARY.md").read_text(encoding="utf-8"))
        self.assertEqual(state.state(d), state.COMPLETE)


class KeptEdits(_Base):
    """(c): the §6 ticks and notes and the §10 lines the session wrote survive the put-back."""

    def test_ticks_notes_and_act_lines_survive(self) -> None:
        d = self._halted("71007")

        def session(b: Path) -> None:
            _tick_and_note(b)
            _forge_outcome(b)
        patch, _ = self._session([d], session)
        with patch, redirect_stderr(self.err), redirect_stdout(io.StringIO()):
            flow._signoff_and_apply(self.cfg, d, by="t", today="2026-01-01")
        text = (d / "SUMMARY.md").read_text(encoding="utf-8")
        self.assertEqual(signoff.open_needs_human(d / "SUMMARY.md"), [])
        self.assertTrue(any(ROW_NOTE.strip() in ln
                            for ln in signoff.cleared_needs_human(d / "SUMMARY.md")))
        self.assertIn(ACT_LINE, text)
        self.assertEqual(signoff.outcome_token(d / "SUMMARY.md"), "")
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)


class Batch(_Base):
    """Every bundle of one batch session: ``flow.flow_ids`` → ``flow._drive_wave`` →
    ``leaves.run_signoff_batch``."""

    def _run(self, ids: list[str], patch) -> tuple[dict[str, str], dict[str, str]]:
        holds: dict[str, str] = {}
        with ExitStack() as stack:
            self._no_publish(stack)
            stack.enter_context(patch)
            stack.enter_context(redirect_stderr(self.err))
            stack.enter_context(redirect_stdout(io.StringIO()))
            results = flow.flow_ids(self.cfg, ids, do_publish=True, by="t",
                                    today="2026-01-01", max_passes=2, holds=holds)
        return results, holds

    def test_every_bundle_of_a_batch_session_is_refused(self) -> None:
        ds = [self._halted("71008"), self._halted("71009")]
        patch, calls = self._session(ds, _forge_outcome)
        results, _ = self._run(["71008", "71009"], patch)
        self.assertTrue(calls, "the faked batch session was not spawned")
        for d in ds:
            self.assertEqual(state.state(d), state.AWAITING_SIGNOFF, d.name)
            self.assertEqual(results[d.name.removeprefix("issue_")], state.AWAITING_SIGNOFF)
            self.assertTrue(self._said(d, NOT_DRIVERS), self.err.getvalue())
        self.assertEqual(self.published, [])
        self.assertFalse(set(self.folded) & {d.name for d in ds})

    def test_a_batch_session_that_raises_is_refused_too(self) -> None:
        for i, exc in enumerate((RuntimeError("session died"), KeyboardInterrupt())):
            with self.subTest(exc=type(exc).__name__):
                ds = [self._halted(f"7103{i}1"), self._halted(f"7103{i}2")]
                patch, _ = self._session(ds, _forge_outcome, raises=exc)
                ids = [d.name.removeprefix("issue_") for d in ds]
                if isinstance(exc, KeyboardInterrupt):
                    with self.assertRaises(KeyboardInterrupt):
                        self._run(ids, patch)
                else:
                    self._run(ids, patch)
                for d in ds:
                    self.assertEqual(state.state(d), state.AWAITING_SIGNOFF, d.name)
                    self.assertTrue(self._said(d, NOT_DRIVERS), self.err.getvalue())
                self.assertEqual(self.published, [])


class NeitherPutBackNorMoved(_Base):
    """The driver's write to put §9 back fails, and so does moving SUMMARY.md aside: the run
    still publishes, folds and accepts nothing of the bundle, does not report success, and
    names the file to repair."""

    def _break_writes(self, d: Path):
        """From the end of the session on, every write to and rename of ``d``'s SUMMARY.md
        fails — the session's own forgery lands first."""
        broken = {"on": False}
        target = (d / "SUMMARY.md").resolve()
        real_write, real_rename = pathlib.Path.write_text, pathlib.Path.rename

        def write_text(self_, *a, **kw):
            if broken["on"] and self_.resolve() == target:
                raise OSError(30, "Read-only file system", str(self_))
            return real_write(self_, *a, **kw)

        def rename(self_, *a, **kw):
            if broken["on"] and self_.resolve() == target:
                raise OSError(30, "Read-only file system", str(self_))
            return real_rename(self_, *a, **kw)

        def session(b: Path) -> None:
            _tick_and_note(b)
            _forge_outcome(b)
            (b / leaves.SIGNOFF_DECISION).write_text("accept\n", encoding="utf-8")
            broken["on"] = True
        return session, [mock.patch.object(pathlib.Path, "write_text", write_text),
                         mock.patch.object(pathlib.Path, "rename", rename)]

    def test_batch_run_holds_it_and_fails(self) -> None:
        d = self._halted("71011")
        session, breaks = self._break_writes(d)
        patch, _ = self._session([d], session)
        holds: dict[str, str] = {}
        with ExitStack() as stack:
            self._no_publish(stack)
            for b in breaks:
                stack.enter_context(b)
            stack.enter_context(patch)
            stack.enter_context(redirect_stderr(self.err))
            stack.enter_context(redirect_stdout(io.StringIO()))
            results = flow.flow_ids(self.cfg, ["71011"], do_publish=True, by="t",
                                    today="2026-01-01", max_passes=2, holds=holds)
        self.assertEqual(self.published, [])
        self.assertNotIn(d.name, self.folded)
        self.assertNotEqual(results["71011"], state.COMPLETE)
        rc = cli._results_rc(results, ok=(*cli._FLOW_OK, state.AWAITING_SIGNOFF), holds=holds)
        self.assertNotEqual(rc, 0, f"the run reported success: {results} {holds}")
        self.assertNotEqual(rc, cli._RC_HELD, "a §9 the run could not restore is a failure")
        self.assertTrue(self._said(d, str(d / "SUMMARY.md")), self.err.getvalue())

    def test_single_issue_flow_does_not_publish_it(self) -> None:
        d = self._halted("71012")
        session, breaks = self._break_writes(d)
        patch, _ = self._session([d], session)
        with ExitStack() as stack:
            self._no_publish(stack)
            for b in breaks:
                stack.enter_context(b)
            stack.enter_context(patch)
            stack.enter_context(redirect_stderr(self.err))
            stack.enter_context(redirect_stdout(io.StringIO()))
            final = flow.flow(self.cfg, "71012", do_publish=True, by="t", today="2026-01-01",
                              max_iters=2)
        self.assertEqual(self.published, [])
        self.assertNotEqual(final, state.COMPLETE)
        self.assertTrue(self._said(d, str(d / "SUMMARY.md")), self.err.getvalue())


if __name__ == "__main__":
    unittest.main()

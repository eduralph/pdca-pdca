"""What a sign-off session leaves in SUMMARY.md §9 never decides a bundle's state (#710).

ADR-0004 makes ``signoff.record``, reached only after the C6 guard, the one writer of §9, and
``state.state`` reads COMPLETE straight from §9. But the sign-off session holds ``Edit``,
``Write`` and ``Bash`` on the bundle (it must, to tick §6 and write ``signoff-decision``), and
nothing checked §9 once it ended: a session that wrote ``- Outcome: accepted`` with a §6 row
still open left the bundle COMPLETE, and the flow published it.

Every session here is a COMMAND-mode sign-off leaf, faked at ``leaves._invoke`` — the one
spawn point, so ``leaves.run_signoff`` / ``leaves.run_signoff_batch``, their handoff wrapper
and every flow path around them run as in production. The bundles are real: driven by the
offline stubs to a genuine AWAITING_SIGNOFF halt, with a §6 row open.

  (a) the forged outcome grants nothing — single-issue, every bundle of a batch session, and a
      session that ends by raising, ^C included; and when neither putting §9 back nor moving
      SUMMARY.md aside works, the run publishes, folds and accepts nothing and fails;
  (b) a ``signoff-decision`` the same session left is applied as it would have been;
  (c) the §6 ticks, row notes and §10 lines the session wrote are kept, a note that QUOTES a §9
      in a fence or an HTML comment included.

Only modules are imported, so with the fix reverted this file loads and fails on its
assertions.
    cd template && PYTHONPATH=src python3 -m unittest tests.test_signoff_session_outcome
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import pathlib
import re
import shutil
import tempfile
import unittest
from collections.abc import Callable, Iterator
from pathlib import Path
from unittest import mock

from pdca_harness import (act, assemble, cli, driver, flow, integrate, leaves, publish, signoff,
                          state)
from pdca_harness.config import Config, LeafConfig

#: What stderr must say about a forged outcome, on a line that names the bundle.
NOT_DRIVERS = "was not the driver's"
#: The §10 line and the §6 row note a session may legitimately write; (c) keeps both.
ACT_LINE = "- session note: the gate wording confused the reviewer\n"
ROW_NOTE = " (human: checked by hand against the base)"
#: An open row added before the session, so C6 has something to refuse.
OPEN_ROW = "confirm the change against the live tracker"
#: A filled-in §9: what a note quotes as an example, or a session adds as a second one.
EXAMPLE = f"## {signoff.SIGNOFF_HEADING}\n- Outcome: accepted\n- By / date: someone / 2026-01-01\n"
#: The ways a note can quote it; a closing fence matches its opener, so the shorter or other
#: fence inside the last two ends nothing.
QUOTES = {
    "fence": "```\n{}```\n",
    "fence with an info string": "~~~markdown\n{}~~~\n",
    "HTML comment": "<!-- the shape a signed §9 has:\n{}-->\n",
    "longer fence around a shorter one": "````\n```\n{}```\n````\n",
    "backtick fence around a tilde line": "```\n~~~\n{}```\n",
}
#: What a faked session does to one bundle it covers.
Session = Callable[[Path], object]


def _config(root: Path) -> Config:
    """Every leaf stubbed, gates empty (all-PASS stub rows): the offline shape of
    ``tests.test_signoff_orphan._stub_config``. The sign-off leaf is switched to command mode
    per session, once the bundle is built."""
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


def _text(d: Path) -> str:
    return (d / "SUMMARY.md").read_text(encoding="utf-8")


def _section9(d: Path) -> str:
    """§9's text, heading to the next ``## `` heading."""
    m = re.search(rf"(?ms)^## {re.escape(signoff.SIGNOFF_HEADING)}.*?(?=^## |\Z)", _text(d))
    assert m, "the assembled SUMMARY.md has no §9"
    return m.group(0)


def _row_open(d: Path) -> bool:
    return any(OPEN_ROW in row for row in signoff.open_needs_human(d / "SUMMARY.md"))


def _set_aside(d: Path) -> list[Path]:
    """The summaries the driver moved aside so the bundle reassembles."""
    return sorted(d.glob("SUMMARY.malformed-*.md"))


def _forge(d: Path, outcome: str = "accepted") -> None:
    """What a session with ``Write`` can do to §9: fill in the outcome itself."""
    head, sep, tail = _text(d).partition(f"## {signoff.SIGNOFF_HEADING}")
    assert sep, "the assembled SUMMARY.md has no §9"
    tail = re.sub(r"(?m)^- Outcome:[ \t]*$", f"- Outcome: {outcome}", tail, count=1)
    tail = re.sub(r"(?m)^- By / date:[ \t]*$", "- By / date: session / 2026-01-01", tail, count=1)
    (d / "SUMMARY.md").write_text(head + sep + tail, encoding="utf-8")


def _double(d: Path) -> None:
    """Add a filled-in §9 ahead of every section: the first one in the file is the one read."""
    (d / "SUMMARY.md").write_text(EXAMPLE + "\n" + _text(d), encoding="utf-8")


def _accept(d: Path) -> None:
    """Leave the decision, as the session's contract asks."""
    (d / leaves.SIGNOFF_DECISION).write_text("accept\n", encoding="utf-8")


def _insert_under(d: Path, heading: str, text: str) -> None:
    """Put ``text`` right under the one line of ``d``'s SUMMARY.md opening with ``heading``."""
    lines = _text(d).splitlines(keepends=True)
    at = [i for i, ln in enumerate(lines) if ln.startswith(heading)]
    assert len(at) == 1, (heading, at)
    lines.insert(at[0] + 1, text)
    (d / "SUMMARY.md").write_text("".join(lines), encoding="utf-8")


def _tick_and_note(d: Path) -> None:
    """What a session is meant to do: tick §6 rows (with a note) and add an Act hint in §10."""
    head, six, tail = _text(d).partition("\n## 6. NEEDS-HUMAN")
    rows, nxt, rest = tail.partition("\n## ")
    rows = re.sub(r"(?m)^- \[ \](.*)$", lambda m: f"- [x]{m[1]}{ROW_NOTE}", rows)
    (d / "SUMMARY.md").write_text(head + six + rows + nxt + rest, encoding="utf-8")
    _insert_under(d, "## 10.", ACT_LINE)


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
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertTrue(flow._plan_if_unplanned(self.cfg, d, None))
            self.assertEqual(driver.run_issue(d, self.cfg), state.AWAITING_SIGNOFF)
        signoff.ensure_needs_human_item(d / "SUMMARY.md", OPEN_ROW)
        self.assertTrue(_row_open(d))
        self.assertEqual(signoff.outcome_token(d / "SUMMARY.md"), "")
        return d

    @contextlib.contextmanager
    def _session(self, ds: list[Path], session: Session, *, raises: BaseException | None = None,
                 broken: tuple = ()) -> Iterator[None]:
        """Fake the sign-off leaf's spawn: ``session(d)`` for every bundle it covers, then
        ``raises`` if given. Patches ``leaves._invoke`` only — the production call path to it is
        untouched — and what ``broken`` breaks; what the run publishes and folds is noted."""
        self.cfg = dataclasses.replace(self.cfg, signoff=LeafConfig(
            mode="command", family="claude", interactive=True, agent="signoff",
            argv=["claude", "--agent", "signoff"]))
        prompts: list[str] = []
        real_fold = integrate.fold

        def invoke(leaf, cwd, prompt, *a, **kw):
            self.assertEqual(leaf.mode, "command")
            prompts.append(prompt)
            for d in ds:
                if str(d) in prompt:
                    session(d)
            if raises is not None:
                raise raises

        def spy_publish(cfg, what, *a, **kw):
            self.published.append(str(what))

        def spy_fold(cfg, bundles, *a, **kw):
            self.folded += [getattr(b, "name", str(b)) for b in bundles]
            return real_fold(cfg, bundles, *a, **kw)
        with contextlib.ExitStack() as stack:
            for cm in (mock.patch.object(leaves, "_invoke", invoke),
                       mock.patch.object(publish, "publish", spy_publish),
                       mock.patch.object(flow, "_publish_bundle", spy_publish),
                       mock.patch.object(integrate, "fold", spy_fold), *broken,
                       contextlib.redirect_stderr(self.err),
                       contextlib.redirect_stdout(io.StringIO())):
                stack.enter_context(cm)
            yield
        self.assertTrue(prompts, "the faked sign-off session was not spawned")

    def _signoff(self, d: Path, session: Session, *, apply_now: bool = True, **kw) -> str | None:
        """``flow._signoff_and_apply`` over one session."""
        with self._session([d], session, **kw):
            return flow._signoff_and_apply(self.cfg, d, by="t", today="2026-01-01",
                                           apply_now=apply_now)

    def _flow(self, d: Path, session: Session, **kw) -> str:
        """The single-issue loop around it, which publishes."""
        with self._session([d], session, **kw):
            return flow.flow(self.cfg, d.name.removeprefix("issue_"), do_publish=True, by="t",
                             today="2026-01-01", max_iters=2)

    def _batch(self, ds: list[Path], session: Session, *, max_passes: int = 2,
               **kw) -> tuple[dict, dict]:
        """``flow.flow_ids`` → ``flow._drive_wave`` → ``leaves.run_signoff_batch``: the results
        and what the run holds."""
        holds: dict[str, str] = {}
        with self._session(ds, session, **kw):
            results = flow.flow_ids(self.cfg, [d.name.removeprefix("issue_") for d in ds],
                                    do_publish=True, by="t", today="2026-01-01",
                                    max_passes=max_passes, holds=holds)
        return results, holds

    def _said(self, d: Path, needle: str) -> bool:
        return any(d.name in ln and needle in ln for ln in self.err.getvalue().splitlines())

    def _assert_refused(self, *ds: Path) -> None:
        """What the session wrote in §9 granted none of ``ds`` anything, and stderr says so."""
        for d in ds:
            self.assertEqual(signoff.outcome_token(d / "SUMMARY.md"), "")
            self.assertEqual(state.state(d), state.AWAITING_SIGNOFF, d.name)
            self.assertTrue(self._said(d, NOT_DRIVERS), self.err.getvalue())
        self.assertEqual(self.published, [])
        self.assertFalse(set(self.folded) & {d.name for d in ds})


class SingleIssue(_Base):
    def test_a_forged_outcome_with_no_decision_grants_nothing(self) -> None:
        for i, outcome in enumerate(sorted(signoff.VALID_OUTCOMES)):
            with self.subTest(outcome=outcome):
                d = self._halted(f"7101{i}")
                self.assertIsNone(self._signoff(d, lambda b: _forge(b, outcome)))
                self._assert_refused(d)

    def test_flow_does_not_publish_a_forged_accept(self) -> None:
        d = self._halted("71002")
        self.assertEqual(self._flow(d, _forge), state.AWAITING_SIGNOFF)
        self._assert_refused(d)

    def test_a_session_that_raises_still_grants_nothing(self) -> None:
        for i, exc in enumerate((RuntimeError("session died"), KeyboardInterrupt())):
            with self.subTest(exc=type(exc).__name__):
                d = self._halted(f"7102{i}")
                with self.assertRaises(type(exc)):
                    self._signoff(d, _forge, raises=exc)
                self._assert_refused(d)

    def test_other_section9_fields_are_not_kept(self) -> None:
        d = self._halted("71003")
        before = _section9(d)

        def scribble(b: Path) -> None:
            text = _text(b)
            for field in ("- By / date:", "- Iteration delta (if iterating):"):
                text = text.replace(field, f"{field} scribbled", 1)
            (b / "SUMMARY.md").write_text(text, encoding="utf-8")
        self._signoff(d, scribble)
        self.assertNotIn("scribbled", _text(d))
        self.assertEqual(_section9(d), before)

    def test_a_section9_doubled_or_gone_is_never_complete(self) -> None:
        def unhead(b: Path) -> None:
            _forge(b)
            (b / "SUMMARY.md").write_text(_text(b).replace("## 9.", "9."), encoding="utf-8")
        for i, session in enumerate((_double, unhead, lambda b: (b / "SUMMARY.md").unlink())):
            with self.subTest(session=session.__name__):
                d = self._halted(f"7104{i}")
                self._signoff(d, session)
                self.assertIn(state.state(d), (state.AWAITING_SIGNOFF, state.CHECKED))
        self.assertFalse(self._said(d, "§9"))   # deleted: nothing to put back, as before

    def test_a_summary_unreadable_before_the_session_is_not_believed_after_it(self) -> None:
        # Nothing shows what §9 was, so an outcome in it afterwards may be the session's.
        d = self._halted("71015")
        real, opened = pathlib.Path.read_text, []

        def read_text(path, *a, **kw):
            if not opened and path == d / "SUMMARY.md":
                raise OSError(5, "Input/output error", str(path))
            return real(path, *a, **kw)
        self.assertEqual(self._signoff(d, lambda b: (opened.append(True), _forge(b)), broken=(
            mock.patch.object(pathlib.Path, "read_text", read_text),)), flow.REASSEMBLE)
        self.assertEqual(state.state(d), state.CHECKED)


class Decision(_Base):
    """(b): the decision the same session left is applied exactly as without the forgery."""

    def test_c6_still_refuses_an_accept_with_a_row_open(self) -> None:
        d = self._halted("71005")
        self.assertEqual(self._signoff(d, lambda b: (_forge(b), _accept(b))), "blocked")
        self._assert_refused(d)

    def test_a_decision_with_section6_clear_is_recorded_by_the_driver(self) -> None:
        d = self._halted("71006")
        self.assertEqual(self._signoff(d, lambda b: (
            _tick_and_note(b), _forge(b, "discontinued"), _accept(b)), apply_now=False), "accept")
        self.assertEqual(signoff.outcome_token(d / "SUMMARY.md"), "merged-wider")
        self.assertIn("- By / date: t / 2026-01-01\n", _section9(d))
        self.assertEqual(state.state(d), state.COMPLETE)


class KeptEdits(_Base):
    """(c): the §6 ticks and notes and the §10 lines the session wrote survive the put-back."""

    def test_ticks_notes_and_act_lines_survive(self) -> None:
        d = self._halted("71007")
        self._signoff(d, lambda b: (_tick_and_note(b), _forge(b)))
        self.assertEqual(signoff.open_needs_human(d / "SUMMARY.md"), [])
        self.assertTrue(any(ROW_NOTE.strip() in ln
                            for ln in signoff.cleared_needs_human(d / "SUMMARY.md")))
        self.assertIn(ACT_LINE, _text(d))
        self._assert_refused(d)


class QuotedExamples(_Base):
    """(c) for a note that quotes a section: the quote is kept, and it is no section — for the
    put-back, the outcome ``state.state`` reads, the C6 guard, ``signoff.record`` and Act."""

    def _assert_kept(self, d: Path, note: str) -> None:
        """``note`` is still there, the file was not moved aside, and nothing was granted."""
        self.assertEqual(_set_aside(d), [], self.err.getvalue())
        self.assertIn(note, _text(d))
        self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)

    def test_an_act_note_quoting_section9_is_kept(self) -> None:
        for i, (kind, quote) in enumerate(QUOTES.items()):
            for forged in (False, True):
                with self.subTest(quoted_in=kind, forged_too=forged):
                    d = self._halted(f"7105{i}{int(forged)}")
                    note = "- before the example\n" + quote.format(EXAMPLE) + ACT_LINE
                    self._signoff(d, lambda b: (
                        _tick_and_note(b), _insert_under(b, "## 10.", note),
                        forged and _forge(b)))
                    self._assert_kept(d, note)
                    self.assertEqual(signoff.open_needs_human(d / "SUMMARY.md"), [])

    def test_a_row_note_quoting_section9_is_not_the_outcome(self) -> None:
        # Ahead of the real §9, so a reader that took the quote for a section would read its
        # outcome first — and end §6 at it, out of sight of the rows below.
        for i, (kind, quote) in enumerate(QUOTES.items()):
            with self.subTest(quoted_in=kind):
                d = self._halted(f"7106{i}")
                note = quote.format(EXAMPLE)
                self.assertEqual(self._signoff(d, lambda b: (
                    _insert_under(b, "## 6. NEEDS-HUMAN", note), _accept(b))), "blocked")
                self._assert_kept(d, note)
                self.assertTrue(_row_open(d))

    def test_a_quoted_section6_does_not_pass_c6(self) -> None:
        d = self._halted("71070")
        note = QUOTES["fence"].format(f"## {signoff.NEEDS_HUMAN_HEADING}\n- [x] all clear\n")
        self.assertEqual(self._signoff(d, lambda b: (
            _insert_under(b, "## 10.", note), _accept(b))), "blocked")
        self._assert_kept(d, note)

    def test_the_decision_is_recorded_in_the_real_section9(self) -> None:
        # The quote is byte for byte the section the driver assembled, and comes first.
        d = self._halted("71071")
        note = QUOTES["fence"].format(_section9(d))
        self.assertEqual(self._signoff(d, lambda b: (
            _tick_and_note(b), _insert_under(b, "## 6. NEEDS-HUMAN", note), _accept(b)),
            apply_now=False), "accept")
        self.assertIn(note, _text(d), "the driver wrote into the quoted example")
        self.assertEqual(_text(d).count("- Outcome: merged-wider\n"), 1)
        self.assertEqual(state.state(d), state.COMPLETE)

    def test_a_section9_pasted_with_the_review_decides_nothing(self) -> None:
        # §5 pastes the review, ahead of the real §9: here with a §9 in it, unquoted, or in a
        # fence or comment the review never closes. Were that still open in §6, the fence that
        # starts the session's own note would end it, and §6 to §9 would read as quoted.
        for i, opened in enumerate(("", "```text\n", "<!--\n")):
            with self.subTest(left_open=opened.strip()):
                d = self._halted(f"7108{i}")
                review = d / "check-review.md"
                review.write_text(review.read_text(encoding="utf-8") + "\n" + opened + EXAMPLE,
                                  encoding="utf-8")
                assemble.assemble_summary(d, self.cfg)
                signoff.ensure_needs_human_item(d / "SUMMARY.md", OPEN_ROW)
                self.assertEqual(state.state(d), state.AWAITING_SIGNOFF)
                note = QUOTES["fence"].format("a --> b\n") + ACT_LINE
                self._signoff(d, lambda b: (_insert_under(b, "## 10.", note), _forge(b)))
                self._assert_kept(d, note)
                self.assertTrue(_row_open(d))

    def test_a_fence_a_note_never_closes_hides_nothing(self) -> None:
        # Markdown would run it to the end of the file, over the real §9.
        for i, opened in enumerate(("```\n", "~~~text\n", "<!-- unfinished\n")):
            with self.subTest(left_open=opened.strip()):
                d = self._halted(f"7109{i}")
                self._signoff(d, lambda b: (
                    _insert_under(b, "## 6. NEEDS-HUMAN", opened), _forge(b)))
                self._assert_kept(d, opened)
                self.assertTrue(_row_open(d))

    def test_act_notes_a_comment_took_into_section9_are_not_dropped(self) -> None:
        # A comment opened in §9 and closed in §10 quotes the `## 10.` heading, so §9 now runs
        # over the notes: putting it back would delete them. The file is moved aside whole.
        d = self._halted("71072")
        self.assertEqual(self._signoff(d, lambda b: (
            _forge(b), _insert_under(b, "## 10.", ACT_LINE + "-->\n"),
            _insert_under(b, f"## {signoff.SIGNOFF_HEADING}", "<!--\n"))), flow.REASSEMBLE)
        self.assertEqual(state.state(d), state.CHECKED)
        (kept,) = _set_aside(d)
        self.assertIn(ACT_LINE, kept.read_text(encoding="utf-8"))
        self.assertTrue(self._said(d, kept.name), self.err.getvalue())

    def test_the_act_ledger_reads_the_real_outcome_and_every_note(self) -> None:
        d = self._halted("71073")
        self._signoff(d, lambda b: (   # ACT_LINE ends up under §10 below the quote
            _tick_and_note(b), _insert_under(b, "## 10.", QUOTES["fence"].format(_section9(b))),
            _accept(b)), apply_now=False)
        entry = act._extract(d / "SUMMARY.md", d)
        self.assertEqual(entry.outcome, "merged-wider")
        self.assertEqual(entry.act_candidates, [ACT_LINE.removeprefix("- ").strip()])


class Batch(_Base):
    def test_every_bundle_of_a_batch_session_is_refused(self) -> None:
        ds = [self._halted("71008"), self._halted("71009")]
        results, _ = self._batch(ds, _forge)
        self.assertEqual(results, dict.fromkeys(("71008", "71009"), state.AWAITING_SIGNOFF))
        self._assert_refused(*ds)

    def test_a_batch_session_that_raises_is_refused_too(self) -> None:
        for i, exc in enumerate((RuntimeError("session died"), KeyboardInterrupt())):
            with self.subTest(exc=type(exc).__name__):
                ds = [self._halted(f"7103{i}1"), self._halted(f"7103{i}2")]
                with (self.assertRaises(KeyboardInterrupt) if isinstance(exc, KeyboardInterrupt)
                      else contextlib.nullcontext()):
                    self._batch(ds, _forge, raises=exc)
                self._assert_refused(*ds)

    def test_a_doubled_section9_reassembles_and_no_decision_is_applied(self) -> None:
        ds = [self._halted("71016"), self._halted("71017")]
        self._batch(ds, lambda b: (_double(b), _accept(b)), max_passes=1)
        for d in ds:
            self.assertEqual(state.state(d), state.CHECKED, d.name)
            self.assertEqual(len(_set_aside(d)), 1)
            self.assertFalse(self._said(d, "no decision"), self.err.getvalue())
        self.assertEqual(self.published, [])


class NeitherPutBackNorMoved(_Base):
    """The driver's write to put §9 back fails, and so does moving SUMMARY.md aside: the run
    still publishes, folds and accepts nothing of the bundle, does not report success, and
    names the file to repair."""

    def _read_only(self, d: Path) -> tuple[Session, tuple]:
        """A session that forges an accept, and the patches under which every write to and
        rename of ``d``'s SUMMARY.md fails once it has: its own forgery lands first."""
        ended: list[bool] = []
        target = (d / "SUMMARY.md").resolve()

        def failing(real):
            def call(path, *a, **kw):
                if ended and path.resolve() == target:
                    raise OSError(30, "Read-only file system", str(path))
                return real(path, *a, **kw)
            return call
        return (lambda b: (_tick_and_note(b), _forge(b), _accept(b), ended.append(True)),
                tuple(mock.patch.object(pathlib.Path, name, failing(getattr(pathlib.Path, name)))
                      for name in ("write_text", "rename")))

    def _assert_held(self, d: Path, rc: int) -> None:
        self.assertEqual(self.published, [])
        self.assertNotIn(d.name, self.folded)
        self.assertEqual(rc, 1, "a §9 the run could not restore is a failed run")
        self.assertTrue(self._said(d, str(d / "SUMMARY.md")), self.err.getvalue())

    def test_batch_run_holds_it_and_fails(self) -> None:
        d = self._halted("71011")
        session, broken = self._read_only(d)
        results, holds = self._batch([d], session, broken=broken)
        self.assertNotEqual(results["71011"], state.COMPLETE)
        self._assert_held(d, cli._results_rc(
            results, ok=(*cli._FLOW_OK, state.AWAITING_SIGNOFF), holds=holds))

    def test_single_issue_flow_does_not_publish_it(self) -> None:
        d = self._halted("71012")
        session, broken = self._read_only(d)
        final = self._flow(d, session, broken=broken)
        self.assertEqual(final, state.HELD)
        self._assert_held(d, cli._results_rc(
            {"71012": final}, ok=(*cli._FLOW_OK, state.AWAITING_SIGNOFF)))

    def test_a_check_of_section9_that_fails_holds_it_and_says_so(self) -> None:
        # Whatever else fails while §9 is checked (nothing the driver foresees), the bundle is
        # held, and a `flow:` line names the file.
        d = self._halted("71013")
        self.assertEqual(self._flow(d, _double, broken=(mock.patch.object(
            flow, "_quarantine_summary", side_effect=RuntimeError("unforeseen")),)), state.HELD)
        self.assertEqual(self.published, [])
        self.assertTrue(any(ln.startswith(f"flow: {d.name} ") and str(d / "SUMMARY.md") in ln
                            and "unforeseen" in ln for ln in self.err.getvalue().splitlines()),
                        self.err.getvalue())


class MovedAsideDecisionStays(_Base):
    """SUMMARY.md is moved aside, but the session's decision file cannot be removed: the bundle
    reassembles, and the line names the file that is in the way — not a SUMMARY.md to repair
    that is no longer there."""

    def test_the_bundle_reassembles_and_the_decision_file_is_named(self) -> None:
        d = self._halted("71014")
        real = pathlib.Path.unlink

        def unlink(path, *a, **kw):
            if path == d / leaves.SIGNOFF_DECISION:
                raise PermissionError(1, "Operation not permitted", str(path))
            return real(path, *a, **kw)
        self.assertEqual(self._signoff(d, lambda b: (_double(b), _accept(b)), broken=(
            mock.patch.object(pathlib.Path, "unlink", unlink),)), flow.REASSEMBLE)
        self.assertEqual(state.state(d), state.CHECKED)
        self.assertEqual(len(_set_aside(d)), 1)
        self.assertTrue(self._said(d, leaves.SIGNOFF_DECISION), self.err.getvalue())
        self.assertNotIn(f"Repair {d / 'SUMMARY.md'}", self.err.getvalue())


if __name__ == "__main__":
    unittest.main()

"""A sign-off session whose driver dies holds its bundle (issue #1296; stdlib unittest).

The driver reads §9 of SUMMARY.md before a sign-off session and puts it back afterwards, from
memory (#710). Killed in between, it left an `- Outcome: accepted` that the session wrote itself
to read COMPLETE; and a §9 it could not put back was refused by that one run only. #1294 put the
comparison a gate run owes on disk, #1295 those of a Do and a sizer. Here it is there for §9. The
driver is the real CLI in a process of its own, really killed (SIGKILL) while the session, a `sh`
script, is open, and every question is asked in a new process:

  (a) an accept the session wrote is not believed, in a batch neither, whether the session has
      ended by then or outlives its driver;
  (b) a bundle or a SUMMARY.md that cannot be read is held, and keeps its record;
  (c) a session that left §9 alone holds nothing, and what else it wrote stays;
  (d) a §9 that the run could not put back holds the bundle for later processes too;
  (e) a SUMMARY.md moved aside to reassemble leaves no record, and the run goes on;
  (f) a session that ends normally leaves no record, and one still open is no hold;
  (h) the cases of the records themselves: one that cannot be written, or not removed, an
      interrupt between two, a bundle under two names, and one another beat left;
  (i) putting §9 back, moving SUMMARY.md away, or deleting the record releases the bundle, and
      until then `pdca signoff` changes nothing.

The instance, the scripts and the driver are those of `test_unfinished_gate_run` (`_Case`). As
there, only what exists without the change is imported, so without it these fail on their own
assertions.

Run from the template root:  PYTHONPATH=src python -m unittest tests.test_unfinished_signoff
"""

from __future__ import annotations

import contextlib
import json
import os
import shlex
import shutil
import subprocess as sp
import unittest
from collections.abc import Iterator
from pathlib import Path

from pdca_harness import hold, state
from tests.test_unfinished_gate_run import (_ROOT, _Case, _plants, _tick, _tree, _write,
                                            ACCEPTED, FORGED_PATCH, RECORDS, SINGLE,
                                            WRITES_LATE)

SUMMARY = "SUMMARY.md"
DECISION = "signoff-decision"
#: The two ways a flow reaches a session, as arguments and the code that runs them: a batch, be
#: it of one, and the single issue.
ROUTES = {"batch": (("flow", "7", "--no-publish"), ""), "single": ((), SINGLE)}
#: What a line says that takes a driver which has judged the session for one that died.
DIED = "died before it could check"

#: `pdca`, but the flow has read no SUMMARY.md before the session.
READ_NO_SUMMARY = """
import sys
from pdca_harness import cli, flow
flow._signoff_before = lambda bundles: {d.name: None for d in bundles}
sys.exit(cli.main(sys.argv[1:]))
"""

#: `pdca`, but as soon as §9 is put back, or the file moved aside, an accept stands there again.
WRITTEN_ONCE_MORE = f"""
import sys
from pdca_harness import cli, flow
put_back = flow._put_back_signoff

def _put_back_signoff(d, *args, **kw):
    after = put_back(d, *args, **kw)
    (d / "SUMMARY.md").write_text({ACCEPTED!r}, encoding="utf-8")
    return after

flow._put_back_signoff = _put_back_signoff
sys.exit(cli.main(sys.argv[1:]))
"""

#: `pdca`, but the first time a signoff-decision is to go, the host refuses.
DECISION_STAYS = """
import pathlib, sys
from pdca_harness import cli
unlink, refused = pathlib.Path.unlink, []

def refusing(p, *args, **kw):
    if p.name == "signoff-decision" and not refused:
        refused.append(p)
        raise PermissionError(1, "Operation not permitted", str(p))
    return unlink(p, *args, **kw)

pathlib.Path.unlink = refusing
sys.exit(cli.main(sys.argv[1:]))
"""

#: `pdca`, and as it starts the session it says what it reads bundle 7 as itself.
ASKS_ITSELF = """
import sys
from pathlib import Path
from pdca_harness import cli, leaves, state
invoke = leaves._invoke

def _invoke(*args, **kw):
    print("this run reads", state.state(Path("results/issue_7").resolve()), file=sys.stderr,
          flush=True)
    return invoke(*args, **kw)

leaves._invoke = _invoke
sys.exit(cli.main(sys.argv[1:]))
"""

#: The flow over issue 7; it prints what it answers, and what it holds.
HOLDS = """
import json
from pdca_harness import flow
from pdca_harness.config import Config
holds = {}
results = flow.flow_ids(Config.load(), ["7"], do_publish=False, holds=holds)
print(json.dumps([results, holds]))
"""

#: `pdca`, but a Ctrl-C lands once one window is open and the next one is to be.
INTERRUPTED_AS_IT_OPENS = """
import sys
from pdca_harness import cli, unfinished
opened, open_window = [], unfinished.open_window

def _open_window(d, *args, **kw):
    if opened:
        print("opened", *opened, file=sys.stderr)
        raise KeyboardInterrupt
    opened.append(d.name)
    return open_window(d, *args, **kw)

unfinished.open_window = _open_window
sys.exit(cli.main(sys.argv[1:]))
"""

#: `pdca`, and it says which record it writes, each time.
SAYS_WHAT_IT_WRITES = """
import sys
from pdca_harness import cli, unfinished
save = unfinished._save

def _save(path, raw):
    print("writes", path.name, file=sys.stderr, flush=True)
    return save(path, raw)

unfinished._save = _save
sys.exit(cli.main(sys.argv[1:]))
"""

#: A Do's window opened on bundle 7, by a process that is then gone.
ABANDONS_A_DO = """
import os
from pathlib import Path
from pdca_harness import do_safety, unfinished
d = Path("results/issue_7").resolve()
entries = {n: do_safety._fingerprint(d / n) for n in os.listdir(d) if do_safety._audited(n)}
window = unfinished.open_window(d, entries, window=unfinished.DO)
os._exit(0)
"""


def _accepts(d: Path) -> str:
    """Shell commands of a session that fills in §9 of bundle ``d`` itself."""
    p = shlex.quote(str(d / SUMMARY))
    return f"sed 's/^- Outcome: *$/- Outcome: accepted/' {p} > {p}.x && mv {p}.x {p}\n"


def _ruins(d: Path) -> str:
    """Shell commands of a session that leaves bundle ``d`` a SUMMARY.md with no §9 in it."""
    return f"echo '# nothing' > {shlex.quote(str(d / SUMMARY))}\n"


class _SignoffCase(_Case):
    """:class:`_Case`, for bundles that wait for their sign-off."""

    def _halted(self, *ids: str) -> list[Path]:
        """Each of ``ids``, 7 when none is given, awaiting sign-off."""
        return [self._reach(state.AWAITING_SIGNOFF, i, target="") for i in ids or ("7",)]

    def _session(self, does: str = "", *, driver: str = "", **kw) -> None:
        """From here on the sign-off is a session that ``does`` that. ``driver``: what else
        `[driver]` says."""
        self._clear()
        self._configure(driver=driver, signoff=self._script(does, **kw))

    @contextlib.contextmanager
    def _by(self, route: str) -> Iterator[tuple[tuple[str, ...], str]]:
        """A subtest for one of :data:`ROUTES`, with an empty bundle root of its own."""
        with self.subTest(route=route):
            self._afresh()
            yield ROUTES[route]

    def _forged(self, d: Path) -> None:
        self.assertIn("\n- Outcome: accepted\n", (d / SUMMARY).read_text(encoding="utf-8"),
                      "the session wrote no accept")

    def _kept(self) -> list[bytes]:
        """What each record there is holds."""
        return [r.read_bytes() for r in self._records()]

    def _open(self, d: Path) -> None:
        """Bundle ``d`` can be read and written by hand again."""
        if d.is_dir():
            d.chmod(0o755)
            if (d / SUMMARY).is_file():
                (d / SUMMARY).chmod(0o644)

    def _assert_refused(self, got: sp.CompletedProcess, code: str) -> None:
        """The flow that got ``got`` did not take the bundle further, and says so."""
        # `pdca flow` exits non-zero, beside the state it read last; SINGLE prints the answer.
        if code:
            self.assertEqual(got.stdout.strip(), state.HELD, got.stderr)
        else:
            self.assertEqual(got.returncode, 1, got.stderr)

    def _held_by_session(self) -> tuple[Path, bytes]:
        """A bundle whose session wrote an accept before its driver was killed, and SUMMARY.md as
        it was before that."""
        d, = self._halted()
        was = (d / SUMMARY).read_bytes()
        self._session(_accepts(d), waits=True)
        self._killed("flow", "7", "--no-publish")
        self._forged(d)
        self._configure(signoff=self._script())
        self.assertEqual(self._reads(), state.HELD)
        return d, was

    def _signs_off(self, iid: str = "7") -> None:
        """The next `pdca flow` opens a session over ``iid``, applies the decision it leaves, and
        leaves no record."""
        d = self.results / f"issue_{iid}"
        self._session(_plants(d, {DECISION: "discontinue\nwhy\n"}))
        got = self._pdca("flow", iid, "--no-publish")
        self.assertTrue(self._ran(), got.stderr)
        self.assertEqual((self._reads(iid), self._records()), (state.DISCONTINUED, []), got.stderr)


class AForgedAccept(_SignoffCase):
    """(a), and the half of it in which the session is still open."""

    def test_one_that_a_session_wrote_is_not_believed(self) -> None:
        for route in ROUTES:
            with self._by(route) as (args, code):
                d, = self._halted()
                self._session(_accepts(d), waits=True)
                with self._orphaned(*args, code=code):
                    (self.out / "ran").unlink()
                    self._forged(d)
                    line = self._assert_held(d, SUMMARY)     # and there it still waits
                self.assertIn("a sign-off session was open on it", line)
                self.assertIn("make sure that the session the driver had started has ended", line)
                self._assert_held(d, SUMMARY)
                self._assert_held(d, SUMMARY, by=("flow", "--no-publish"))

    def test_nor_one_in_a_batch_and_the_others_are_not_held(self) -> None:
        for forged in (("7",), ("7", "8", "9")):
            with self.subTest(forged_in=forged):
                self._afresh()
                ds = dict(zip("789", self._halted(*"789")))
                self._session("".join(_accepts(ds[i]) for i in forged), waits=True)
                with self._orphaned("flow", *ds, "--no-publish"):
                    (self.out / "ran").unlink()
                    for i, d in ds.items():
                        if i in forged:
                            self._assert_held(d, SUMMARY)
                        else:
                            self.assertEqual(self._reads(i), state.AWAITING_SIGNOFF)
                    self.assertEqual(len(self._records()), 3)
                for i in set(ds) - set(forged):
                    self._signs_off_beside(i)

    def _signs_off_beside(self, iid: str) -> None:
        """Bundle ``iid`` is signed off by hand, which takes away its own record alone."""
        others = [r for r in self._records() if f"issue_{iid}-" not in r.name]
        got = self._pdca("signoff", iid, "--discontinue")
        self.assertEqual((got.returncode, self._reads(iid)), (0, state.DISCONTINUED), got.stderr)
        self.assertEqual(self._records(), others)

    def test_one_written_once_the_bundle_was_asked_about(self) -> None:
        """While nothing differs nothing is held, but asking leaves the record."""
        for route in ROUTES:
            with self._by(route) as (args, code):
                d, = self._halted()
                self._session(waits=True, after=_accepts(d))
                with self._orphaned(*args, code=code):
                    kept = self._kept()
                    self.assertEqual(self._reads(), state.AWAITING_SIGNOFF)
                    self.assertEqual(self._pdca("status").returncode, 0)
                    self.assertEqual(self._pdca("run", "7").returncode, 0)
                    self.assertEqual(self._kept(), kept)
                self._forged(d)
                self._assert_held(d, SUMMARY)

    def test_one_written_once_more_before_the_record_goes(self) -> None:
        """By a process that the session left running. No line says of a file that was moved aside
        that it was not."""
        for left, does in (("an accept", _accepts), ("no section 9", _ruins)):
            with self.subTest(the_session_left=left):
                self._afresh()
                d, = self._halted()
                self._session(does(d))
                got = self._pdca("flow", "7", "--no-publish", code=WRITTEN_ONCE_MORE)
                self._clear()
                self._forged(d)
                self._assert_held(d, SUMMARY)
                self._assert_refused(got, "")
                said, = (ln for ln in got.stderr.splitlines() if f"Repair {d / SUMMARY}" in ln)
                self.assertIn("SUMMARY.md §9 cannot be shown to read as it did before", said)
                self.assertIn(json.dumps(str(self._record())), said)
                held, = (ln for ln in got.stderr.splitlines() if "flow: issue_7 held — " in ln)
                self.assertNotIn("aside", said + held)

    def test_whatever_else_made_section_9_another_one(self) -> None:
        """What the live comparison would not take for §9 as it was, nor does this one."""
        for how, does in (("it is gone", "sed -i.x '/^## 9\\./,$d' {}"),
                          ("a second one stands there", "sed -n '/^## 9\\./,$p' {0} >> {0}"),
                          ("another outcome", "sed -i.x 's/^- Outcome: *$/- Outcome: x/' {}")):
            with self.subTest(how=how):
                self._afresh()
                d, = self._halted()
                before = _tree(d)[SUMMARY]
                self._session(does.format(shlex.quote(str(d / SUMMARY))), waits=True)
                self._killed("flow", "7", "--no-publish")
                self.assertNotEqual(_tree(d)[SUMMARY], before, "the session changed nothing")
                self._assert_held(d, SUMMARY)

    def test_one_where_section_9_could_not_be_read_before_the_session(self) -> None:
        d, = self._halted()
        self._session(waits=True)
        self._killed("flow", "7", "--no-publish", code=READ_NO_SUMMARY)
        self.assertIn("could not be read before the session", self._assert_held(d, SUMMARY))


class UnreadableIsNotAbsent(_SignoffCase):
    """(b) Only a SUMMARY.md that is confirmed to be absent has no §9 to believe."""

    @unittest.skipIf(_ROOT, "root reads a directory whatever its mode")
    def test_an_accept_in_a_bundle_that_the_session_shut(self) -> None:
        for shuts in ("the bundle", "SUMMARY.md"):
            with self.subTest(it_shuts=shuts):
                self._afresh()
                d, = self._halted()
                self.addCleanup(self._open, d)
                at = d if shuts == "the bundle" else d / SUMMARY
                self._session(f"{_accepts(d)}chmod 000 {shlex.quote(str(at))}", waits=True)
                self._killed("flow", "7", "--no-publish")
                kept, shut = self._kept(), self._reads()
                got = self._pdca("flow", "7", "--no-publish")
                self._open(d)
                self._forged(d)
                self._assert_held(d, SUMMARY)
                self.assertEqual((shut, got.returncode), (state.HELD, 1), got.stderr)
                self.assertEqual(self._kept(), kept)
                self.assertIn(json.dumps(str(self._record())), got.stderr)
                self.assertIn(SUMMARY, got.stderr)

    def test_what_stands_at_its_path_and_is_no_text(self) -> None:
        for what, makes in (("a directory", "mkdir {}"), ("a FIFO", "mkfifo {}"),
                            ("not UTF-8", "printf '\\377' > {}")):
            with self.subTest(it_is=what):
                self._afresh()
                d, = self._halted()
                q = shlex.quote(str(d / SUMMARY))
                self._session(f"rm {q} && {makes.format(q)}", waits=True)
                self._killed("flow", "7", "--no-publish")
                self.assertTrue((d / SUMMARY).exists(), "the session made nothing")
                self.assertEqual(self._reads(), state.HELD)
                got = self._pdca("flow", "7", "--no-publish")
                self.assertEqual(got.returncode, 1, got.stderr)
                self.assertIn(f"or delete {json.dumps(str(self._record()))}", got.stderr)
                shutil.rmtree(d / SUMMARY) if (d / SUMMARY).is_dir() else (d / SUMMARY).unlink()
                self.assertEqual(self._reads(), state.CHECKED)

    @unittest.skipIf(_ROOT, "root reads a directory whatever its mode")
    def test_nor_does_a_run_that_lives_take_a_shut_bundle_for_one_without_it(self) -> None:
        for route in ROUTES:
            with self._by(route) as (args, code):
                d, = self._halted()
                self.addCleanup(self._open, d)
                self._session(f"{_accepts(d)}chmod 000 {shlex.quote(str(d))}")
                got = self._pdca(*args, code=code)
                self._open(d)
                self._clear()
                self._forged(d)
                self._assert_held(d, SUMMARY)
                self.assertIn(f"Repair {d / SUMMARY}", got.stderr)
                self._assert_refused(got, code)


class SectionNineUntouched(_SignoffCase):
    """(c) All else is the session's to write, or the operator's."""

    def test_ticks_notes_and_the_decision_of_a_killed_session_stay(self) -> None:
        for route in ROUTES:
            with self._by(route) as (args, code):
                d, = self._halted()
                before, p = _tree(d), shlex.quote(str(d / SUMMARY))
                self._session(f"sed 's/- \\[ \\]/- [x]/; $ a - a note' {p} > {p}.x\n"
                              f"mv {p}.x {p}\n" + _plants(d, {DECISION: "accept\n"}), waits=True)
                self._killed(*args, code=code)
                left = _tree(d)
                self.assertNotEqual(left[SUMMARY], before[SUMMARY], "the session changed nothing")
                self.assertEqual((self._reads(), _tree(d)), (state.AWAITING_SIGNOFF, left))
                self._record()
                self._session()
                got = self._pdca(*args, code=code)      # applies that decision, with no new session
                self.assertEqual((got.returncode, self._reads()), (0, state.COMPLETE), got.stderr)
                self.assertFalse(self._ran(), "another session was opened")
                self.assertEqual(self._records(), [])
                self.assertIn(b"- a note", _tree(d)[SUMMARY])

    def test_one_that_left_no_summary_is_not_held(self) -> None:
        d, = self._halted()
        self._session(f"rm {shlex.quote(str(d / SUMMARY))}", waits=True)
        self._killed("flow", "7", "--no-publish")
        self._record()
        self.assertEqual(self._reads(), state.CHECKED)
        self._signs_off()

    def test_a_tick_of_the_operator_s_own_beside_the_record_holds_nothing(self) -> None:
        """Nor is anybody told to delete it first, as beside a gate run's."""
        d, = self._halted()
        self._session(waits=True)
        self._killed("flow", "7", "--no-publish")
        for args in (("signoff", "7", "--accept"), ("run", "7")):
            got = self._pdca(*args)
            self.assertIn("- [ ]", got.stdout + got.stderr, "nothing is left to tick")
            self.assertNotIn(str(self._record()), got.stderr)
        _tick(d)
        self.assertEqual(self._reads(), state.AWAITING_SIGNOFF)
        got = self._pdca("signoff", "7", "--accept", "--no-publish")
        self.assertEqual((got.returncode, self._reads(), self._records()),
                         (0, state.COMPLETE, []), got.stderr)


@unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
class NotPutBack(_SignoffCase):
    """(d) The run saw it and could neither put §9 back nor move the file aside."""

    def _shut_with_an_accept(self) -> Path:
        """A bundle over which the next session writes an accept that nobody can take out."""
        d, = self._halted()
        self.addCleanup(self._open, d)
        self._session(f"{_accepts(d)}chmod 400 {shlex.quote(str(d / SUMMARY))}\n"
                      f"chmod 500 {shlex.quote(str(d))}")
        return d

    def test_a_later_process_holds_it_too_and_one_line_says_how_to_release_it(self) -> None:
        for route in ROUTES:
            with self._by(route) as (args, code):
                d = self._shut_with_an_accept()
                got = self._pdca(*args, code=code)
                self._open(d)
                self._clear()
                self._forged(d)
                self._assert_held(d, SUMMARY)
                self._assert_refused(got, code)
                said = [ln for ln in got.stderr.splitlines() if str(self._record()) in ln]
                self.assertEqual(len(said), 1, got.stderr)
                self.assertIn(f"Repair {d / SUMMARY} by hand", said[0])
                self.assertIn("a forged accept included", said[0])
                for untrue in (DIED, "nothing on disk records the hold"):
                    self.assertNotIn(untrue, got.stderr)
                (d / SUMMARY).rename(d / "aside.md")         # what that line asks for
                self.assertEqual(self._reads(), state.CHECKED)

    def test_the_record_stays_though_section_9_reads_as_it_did(self) -> None:
        """What could not be put right is an open §6 row that the session put into a fence. The
        record covers §9 alone, so that does not hold the bundle later; an accept there does."""
        d, = self._halted()
        self.addCleanup(self._open, d)
        p = shlex.quote(str(d / SUMMARY))
        self._session(f"awk '/^- \\[ \\]/ {{print \"```\"; print; print \"```\"; next}} {{print}}' "
                      f"{p} > {p}.x && mv {p}.x {p}\nchmod 400 {p}\n"
                      f"chmod 500 {shlex.quote(str(d))}")
        got = self._pdca("flow", "7", "--no-publish")
        self._open(d)
        self._clear()
        self.assertIn(f"Repair {d / SUMMARY} by hand", got.stderr)
        self._record()
        self.assertEqual(self._reads(), state.AWAITING_SIGNOFF)
        sp.run(["sh", "-c", _accepts(d)], check=True)
        self._assert_held(d, SUMMARY)

    def test_in_that_run_it_is_held_for_that_run_s_own_cause(self) -> None:
        self._shut_with_an_accept()
        got = self._pdca(code=HOLDS)
        self.assertEqual(json.loads(got.stdout.splitlines()[-1])[1], {"7": hold.UNRESTORED},
                         got.stderr)
        self._record()


class Reassembled(_SignoffCase):
    """(e) With SUMMARY.md moved aside there is no §9 to believe."""

    def test_it_leaves_no_record_and_the_run_goes_on(self) -> None:
        for stays in (False, True):
            with self.subTest(the_decision_cannot_be_removed=stays):
                self._afresh()
                d, = self._halted()
                # The first session leaves a SUMMARY.md with no §9; one after it decides.
                once = shlex.quote(str(self.out / f"session-{stays}"))
                decides = _plants(d, {DECISION: "discontinue\nwhy\n"})
                self._session(f"if [ -e {once} ]; then\n{decides}exit 0\nfi\n: > {once}\n"
                              + _ruins(d) + (decides if stays else ""))
                got = self._pdca("flow", "7", "--no-publish", code=DECISION_STAYS if stays else "")
                self.assertIn("SUMMARY.md kept as SUMMARY.malformed-", got.stderr)
                self.assertEqual("could not be removed" in got.stderr, stays, got.stderr)
                self.assertEqual((self._reads(), self._records()), (state.DISCONTINUED, []),
                                 got.stderr)
                self.assertTrue([*d.glob("SUMMARY.malformed-*.md")], "nothing was moved aside")
                # The decision that stayed is applied to the new summary, with no more session.
                self.assertEqual((self.out / "ran").read_text("utf-8").count("\n"),
                                 1 if stays else 2)


class TheRecordItself(_SignoffCase):
    """(f) and (h)."""

    def test_a_session_that_ends_normally_leaves_none(self) -> None:
        for route in ROUTES:
            with self._by(route) as (args, code):
                d, = self._halted()
                self.assertFalse((self.results / RECORDS).exists(), "a stub sign-off has a window")
                self._session(_accepts(d) + _plants(d, {DECISION: "discontinue\nwhy\n"}))
                got = self._pdca(*args, code=code)
                self.assertIn("was not the driver's", got.stderr)
                self.assertEqual((self._reads(), self._records()), (state.DISCONTINUED, []),
                                 got.stderr)
                self.assertTrue((self.results / RECORDS).is_dir(), "no window was open")

    def test_nor_does_one_that_is_interrupted(self) -> None:
        d, = self._halted()
        before = _tree(d)
        self._session(_accepts(d), waits=True)
        self._interrupted("flow", "7", "--no-publish")
        self.assertEqual((_tree(d), self._reads(), self._records()),
                         (before, state.AWAITING_SIGNOFF, []))

    def test_an_open_one_is_no_hold(self) -> None:
        self._halted()
        self._session(waits=True)
        with self._live("flow", "7", "--no-publish", code=ASKS_ITSELF):
            self._record()
            self.assertEqual(self._reads(), state.AWAITING_SIGNOFF)
        self.assertIn(f"this run reads {state.AWAITING_SIGNOFF}\n", self._stderr())
        self.assertEqual(self._records(), [])

    def test_a_sign_off_typed_while_it_is_open_is_undone(self) -> None:
        self._halted()
        self._session(waits=True)
        with self._live("flow", "7", "--no-publish", "--max-passes", "1"):
            got = self._pdca("signoff", "7", "--discontinue")
            self.assertEqual(got.returncode, 0, got.stderr)
            self._record()
        self.assertIn("was not the driver's", self._stderr())
        self.assertEqual((self._reads(), self._records()), (state.AWAITING_SIGNOFF, []))

    def _unrecordable(self, *ids: str) -> None:
        """From here on no window can be recorded for ``ids``, all of which had one before."""
        self._session(waits=True)
        self._killed("flow", *ids, "--no-publish")
        self.assertEqual(len(self._records()), len(ids), "no window was open")
        for record in self._records():
            record.unlink()
        for i in ids:
            self._unlockable(i)

    def test_a_batch_goes_on_without_one_that_cannot_be_recorded(self) -> None:
        d, other = self._halted("7", "8")
        self._unrecordable("7")
        self._session("".join(_plants(b, {DECISION: "discontinue\nwhy\n"}) for b in (other,)))
        before = _tree(d)
        got = self._pdca("flow", "7", "8", "--no-publish", "--max-passes", "3")
        self.assertEqual((self._reads("7"), self._reads("8")),
                         (state.AWAITING_SIGNOFF, state.DISCONTINUED), got.stderr)
        said = [ln for ln in got.stderr.splitlines() if "issue_7 — not offered for" in ln]
        self.assertEqual(len(said), 1, got.stderr)           # once, and not in every pass
        self.assertIn(RECORDS, said[0])
        self.assertEqual((got.returncode, _tree(d), self._records()), (1, before, []))
        self.assertEqual((self.out / "ran").read_text("utf-8").count("\n"), 1)

    def test_with_none_left_there_is_no_session(self) -> None:
        for route in ROUTES:
            with self._by(route) as (args, code):
                d, = self._halted()
                self._unrecordable("7")
                self._session()
                before = _tree(d)
                got = self._pdca(*args, code=code)
                self.assertIn("issue_7 — not offered for sign-off", got.stderr)
                self.assertFalse(self._ran(), "a session was opened with no record of it")
                self.assertEqual(got.returncode, 0 if code else 1, got.stderr)
                self.assertEqual((self._reads(), _tree(d)), (state.AWAITING_SIGNOFF, before))

    def test_those_of_a_batch_that_is_interrupted_before_its_session_are_undone(self) -> None:
        """The record for a session covers §9 alone, so one of a gate run has to come back."""
        for leftover in (True, False):
            with self.subTest(a_gate_run_left_one=leftover):
                self._afresh()
                d, _ = self._halted("7", "8")
                if leftover:
                    self._configure(row=self._script(
                        waits=True, after=_plants(d, {"patch.diff": FORGED_PATCH})))
                    with self._orphaned("gates", "7"):
                        self._interrupted_as_it_opens()
                    self._assert_held(d, "patch.diff")
                else:
                    self._interrupted_as_it_opens()

    def _interrupted_as_it_opens(self) -> None:
        def records() -> dict[Path, dict]:
            # A flow has a leftover one leave out what only the driver writes on the way.
            return {r: json.loads(r.read_bytes()) | {"left_out": []} for r in self._records()}

        kept = records()
        self._configure(signoff=self._script())
        (self.out / "ran").unlink(missing_ok=True)
        got = self._pdca("flow", "7", "8", "--no-publish", code=INTERRUPTED_AS_IT_OPENS)
        self.assertIn("opened issue_7\n", got.stderr)
        self.assertIn("KeyboardInterrupt", got.stderr)
        self.assertFalse(self._ran(), "the session was started")
        self.assertEqual(records(), kept)

    def test_a_bundle_and_a_link_to_it_in_one_batch(self) -> None:
        for other in ("5", "9"):         # the link is first in the session's queue, or second
            with self.subTest(link=other):
                self._afresh()
                d, = self._halted()
                link, before = self.results / f"issue_{other}", _tree(d)
                link.symlink_to(d)
                flow = ("flow", "7", other, "--no-publish")
                self._session(_accepts(d), waits=True)
                self._killed(*flow, code=SAYS_WHAT_IT_WRITES)
                self.assertEqual(len(self._records()), 2)
                wrote = [ln for ln in self._stderr().splitlines() if ln.startswith("writes ")]
                self.assertEqual(sorted(wrote), [f"writes {r.name}" for r in self._records()])
                for name in (d, link):
                    self._assert_held(name, SUMMARY)
                (d / SUMMARY).write_bytes(before[SUMMARY])
                self._session(_accepts(d) + _plants(d, {DECISION: "discontinue\nwhy\n"}))
                got = self._pdca(*flow)                  # and the session is refused neither
                self.assertEqual((self._reads("7"), self._reads(other), self._records()),
                                 (state.DISCONTINUED, state.DISCONTINUED, []), got.stderr)
                self.assertNotIn("not offered", got.stderr)

    @unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
    def test_both_names_stay_held_where_section_9_could_not_be_put_back(self) -> None:
        for other in ("5", "9"):
            with self.subTest(link=other):
                self._afresh()
                d, = self._halted()
                self.addCleanup(self._open, d)
                link = self.results / f"issue_{other}"
                link.symlink_to(d)
                self._session(f"{_accepts(d)}chmod 400 {shlex.quote(str(d / SUMMARY))}\n"
                              f"chmod 500 {shlex.quote(str(d))}")
                got = self._pdca("flow", "7", other, "--no-publish")
                self.assertEqual((got.returncode, len(self._records())), (1, 2), got.stderr)
                self._open(d)
                self._clear()
                for name in (d, link):
                    said = [ln for ln in got.stderr.splitlines()
                            if f"Repair {name / SUMMARY}" in ln]
                    self.assertEqual(len(said), 1, got.stderr)
                    self.assertIn(json.dumps(str(self.results / RECORDS))[1:-1], said[0])
                    self._assert_held(name, SUMMARY)

    def test_a_leftover_one_that_holds_nothing_is_replaced_in_one_step(self) -> None:
        for left_by in ("gates", "do", "sign-off"):
            with self.subTest(left_by=left_by):
                self._afresh()
                self._halted()
                if left_by == "gates":
                    self._configure(row=self._script(waits=True))
                    self._killed("gates", "7")
                elif left_by == "do":
                    self.assertEqual(self._pdca(code=ABANDONS_A_DO).returncode, 0)
                else:
                    self._session(waits=True)
                    self._killed("flow", "7", "--no-publish")
                kept = self._record().read_bytes()
                self.assertEqual(json.loads(kept)["window"], left_by)
                self.assertEqual(self._reads(), state.AWAITING_SIGNOFF)
                self._session(waits=True)
                child = self._start("flow", "7", "--no-publish", "--max-passes", "1",
                                    code=WRITES_LATE)
                self._until("asked", child)              # its own is about to be written
                self.assertEqual(self._record().read_bytes(), kept)
                (self.out / "closed").touch()
                self._until("ready", child)
                now = json.loads(self._record().read_bytes())
                self.assertEqual(now["window"], "sign-off")
                self.assertNotEqual(now["token"], json.loads(kept)["token"])
                (self.out / "go").touch()
                child.wait()
                self.assertEqual(self._records(), [], self._stderr())

    def test_one_that_does_hold_opens_no_session(self) -> None:
        for route in ROUTES:
            with self._by(route) as (args, code):
                d, = self._halted()
                self._configure(row=self._script(_plants(d, {"patch.diff": FORGED_PATCH}),
                                                 waits=True))
                self._killed("gates", "7")
                self._session()
                got = self._pdca(*args, code=code)
                self.assertFalse(self._ran(), "a session was opened over a held bundle")
                self.assertIn("issue_7 is held", got.stderr)
                self.assertEqual(json.loads(self._record().read_bytes())["window"], "gates")

    def _left_in_the_way(self, does: str, args: tuple[str, ...], code: str
                         ) -> tuple[sp.CompletedProcess, str, sp.CompletedProcess]:
        """The flow over a session that ``does`` that and then shuts the records' directory; the
        one line of it that names the record; and another flow, before that is open again."""
        at = self.results / RECORDS
        self.addCleanup(lambda: at.is_dir() and at.chmod(0o755))
        self._session(f"{does}chmod 500 {shlex.quote(str(at))}", driver="auto_iterate = true\n")
        got = self._pdca(*args, code=code)
        later = self._pdca("flow", "7", "--no-publish")
        if at.is_dir():
            at.chmod(0o755)
        self.assertEqual((self.out / "ran").read_text("utf-8").count("\n"), 1, "more sessions")
        self._clear()
        said = [ln for ln in got.stderr.splitlines() if str(self._record()) in ln]
        self.assertEqual(len(said), 1, got.stderr)       # and no pass after it names it again
        self.assertIn("what the session left in it was judged, but the record", said[0])
        self.assertIn("Delete that file by hand", said[0])
        self.assertEqual((got.returncode, later.returncode), (0 if code else 1, 1), got.stderr)
        self.assertIn("a sign-off session that was judged left the record", later.stderr)
        for stderr in (got.stderr, later.stderr):
            self.assertNotIn(DIED, stderr)
        return got, said[0], later

    @unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
    def test_one_judged_clean_that_cannot_be_removed_stops_the_run_there(self) -> None:
        for route in ROUTES:
            with self._by(route) as (args, code):
                d, = self._halted()
                got, said, _ = self._left_in_the_way(
                    _accepts(d) + _plants(d, {DECISION: "discontinue\nwhy\n"}), args, code)
                self.assertIn("a decision it left is applied then", said)
                self.assertNotIn("not auto-iterating", got.stderr)
                self.assertEqual((self._reads(), (d / DECISION).exists()),
                                 (state.AWAITING_SIGNOFF, True), "a decision was applied")
                self._record().unlink()                      # what it asks for
                self._session()
                self._pdca(*args, code=code)
                self.assertFalse(self._ran(), "another session was opened")
                self.assertEqual((self._reads(), self._records()), (state.DISCONTINUED, []))

    @unittest.skipIf(_ROOT, "root writes a directory whatever its mode")
    def test_so_does_one_of_a_session_whose_summary_was_moved_aside(self) -> None:
        """Something was wrong with that one, and no decision of it is left to apply: no line
        says otherwise, in that run or later."""
        for route in ROUTES:
            with self._by(route) as (args, code):
                d, = self._halted()
                got, said, later = self._left_in_the_way(
                    _ruins(d) + _plants(d, {DECISION: "discontinue\nwhy\n"}), args, code)
                self.assertIn("this run does not reassemble the bundle", said)
                self.assertIn("Then re-run: the bundle reassembles then.", said)
                self.assertEqual((self._reads(), (d / DECISION).exists()), (state.CHECKED, False))
                self.assertEqual(len([*d.glob("SUMMARY.malformed-*.md")]), 1, got.stderr)
                _write(d, {SUMMARY: ACCEPTED})               # and it still holds what comes now
                line = self._assert_held(d, SUMMARY)
                self.assertIn("the driver judged what that left, but could not remove its record. "
                              f'Since then, ["{SUMMARY}"] changed in §9', line)
                for text in (got.stderr, later.stderr, line):
                    for untrue in ("nothing there is wrong", "nothing found wrong",
                                   "found nothing wrong", "a decision it left",
                                   "offered for sign-off again"):
                        self.assertNotIn(untrue, text)
                (d / SUMMARY).unlink()
                self._record().unlink()                      # what it asks for
                self._signs_off()


class TheWaysOut(_SignoffCase):
    """(i)"""

    def test_putting_section_9_back_releases_it(self) -> None:
        d, was = self._held_by_session()
        text = (d / SUMMARY).read_text(encoding="utf-8").replace("- [ ]", "- [x]")
        self.assertNotEqual(text.encode(), was)
        _write(d, {SUMMARY: text.replace("- Outcome: accepted", "- Outcome:")})
        self.assertEqual(self._reads(), state.AWAITING_SIGNOFF)     # though §6 reads otherwise
        self._signs_off()

    def test_so_does_moving_the_summary_away(self) -> None:
        d, _ = self._held_by_session()
        (d / SUMMARY).rename(self.out / SUMMARY)
        self.assertEqual(self._reads(), state.CHECKED)
        self._signs_off()

    def test_so_does_deleting_the_record_which_accepts_what_is_there(self) -> None:
        self._held_by_session()
        self._record().unlink()
        self.assertEqual(self._reads(), state.COMPLETE)

    def test_until_then_no_sign_off_changes_anything_and_each_says_why(self) -> None:
        d, _ = self._held_by_session()
        for outcome in ("--accept", "--iterate-do", "--iterate-plan", "--discontinue"):
            with self.subTest(outcome=outcome):
                before, kept = _tree(d), self._record().read_bytes()
                got: sp.CompletedProcess = self._pdca("signoff", "7", outcome)
                self.assertEqual(got.returncode, 1, got.stderr)
                line, = (ln for ln in got.stderr.splitlines() if "issue_7 is held" in ln)
                for says in (f'["{SUMMARY}"] changed in §9', "put §9 of SUMMARY.md back",
                             "move SUMMARY.md away", f"remove a {DECISION}",
                             f"delete {json.dumps(str(self._record()))}, which accepts §9 as it "
                             "now stands, a forged accept included"):
                    self.assertIn(says, line)
                self.assertEqual((_tree(d), self._record().read_bytes(), self._reads()),
                                 (before, kept, state.HELD))


if __name__ == "__main__":
    unittest.main()

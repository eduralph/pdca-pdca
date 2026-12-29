# Build notes: #1296, the window of a sign-off session (second attempt)

Base: worktree HEAD `66e3b23` (`main` with #1129, #1294 and #1295 folded in). "Base" line numbers
are of that commit, "now" those with the patch. Paths without a directory are in
`template/src/pdca_harness/`.

## For the human first

1. **One existing assertion changed, against leg (g). It needs your waiver.**
   `template/tests/test_unfinished_gate_run.py:1217-1218` (base), in
   `test_nor_does_what_the_sign_off_session_that_follows_writes`, wanted *no* record after a
   SIGKILL during a sign-off session. The brief's own Case ("asking leaves the record, so an
   outcome written later still holds it") needs one to be there, and a killed driver cannot remove
   it, so both cannot hold. It now asserts that the one record is of the `sign-off` window. The
   state it wants and the end of the test are as before. No other assertion changed.
2. **Three docs pages outside the brief's list are now incomplete, and I left them.** Text you
   could add:
   - `docs/08-command-reference.md:123`: name "a sign-off session" beside builder, sizer and gate
     rows.
   - `docs/10-upgrading-an-instance.md:126`: "So can one whose driver was killed while a sign-off
     session was open, if §9 of its `SUMMARY.md` changed (issue #1296)."
   - `docs/11-troubleshooting.md:55`: "`a sign-off session was open on it` means that §9 changed.
     A ticked box does not count there; [05] gives the three ways out."
3. **Five tests could not pass in the build sandbox** (see "Checks"). Check's T3 has to show them.

## What changed since iteration 1

The finding: with `SUMMARY.md` moved aside and the record not removable, the run printed the text
for a §9 that was put back. It said that nothing was wrong and that a decision would be applied,
though the decision was gone.

- **The two outcomes have their own text** (`_close_signoff`, `flow.py:222`; it replaces
  `_record_stays`). Moved aside: "this run does not reassemble the bundle … Delete that file by
  hand. Then re-run: the bundle reassembles then."
- **The same kind of untrue text stood in three more places**, so I fixed them too:
  - The line before it said that the bundle "reassembles and is offered for sign-off again", which
    this run then does not do (`flow.py:297`; base `:237`). It now says that the bundle goes back
    to be reassembled and signed off again, which is true of either run.
  - Later commands said "judged, with nothing found wrong". The record does not say whether the
    file was moved aside, so for a session no line claims that now (`unfinished.py:728`, `:1044`,
    `:1105`; base `:681`, `:988`, `:1025`). The texts for gate rows, Do and sizer are unchanged.
  - The run's hold line said "nor was SUMMARY.md moved aside" also where it had been, or nobody
    had tried (`hold.py:439`; base `:436`).
- **Tests for it** (`template/tests/test_unfinished_signoff.py`):
  - `:753` is the finding, on both routes. It failed on iteration 1's code with the line quoted
    there. It also pins the build-all guard (`flow.py:4459`).
  - `:736` now runs with `auto_iterate` on and pins the other guard (`flow.py:4470`).
  - `:294`: a process the session left running writes §9 again before the record goes. The code
    named that case, but no test covered it.
  - `:467`: the record stays after `UNRESTORED` though §9 is intact. No test noticed when I dropped
    `keep=True`.
- **The red leg shows the defect itself.** In (a), (b) and (d) the state is asked before the
  records are counted, so a forged accept shows as `'COMPLETE' != 'HELD'`.
- **One redundant guard is gone**: `if not chunk: continue` in the batch, as `run_signoff_batch`
  returns on an empty list (`leaves.py:8095`).
- **Docs** say what the record does not cover: a §6 row the session hid before the driver was
  killed is not opened again.

## What the change does

- **The record goes on disk before the session** (`flow.py:174`, `_open_signoff`; base `:879`
  single, `:4478` batch). One window for each bundle. One that cannot be recorded has a line and is
  not offered; with none left there is no session (`flow.py:947`, `:4547`). An interrupt between
  two undoes those written and puts back what stood there.
- **What is compared** (`signoff.py:543`, `signoff_digest`; `unfinished.py:291`, `_section_9`): a
  digest over what `put_back_signoff` (base `:541`) goes by. Ticks, notes and `signoff-decision`
  are not in it.
- **Unreadable is not absent** (`unfinished.py:291-304`): only `FileNotFoundError` means that there
  is no §9. This is the second of the two places the brief names.
- **The window closes in `_put_back_all`** (`flow.py:201`; base `:172`), before any decision is
  applied. If the record then stays, either it could not be removed (`UNSETTLED`), or it sees a
  difference the live comparison missed (`UNRESTORED`). A bundle the session shut is such a case on
  Python 3.14, where `Path.exists()` is False on a permission error. Before 3.14 it raises, and the
  put-back ends `UNRESTORED` by itself. Iteration 1's notes had that version wrong.
- **`UNRESTORED` keeps the record** (`flow.py:304`; base `:244`). Its path and ways out are added
  to the `Repair …` line. The run's own hold line no longer says "nothing on disk records the
  hold" where that is untrue (`hold.py:438`, `:516`, `:673`; base `:435`, `:513`, `:664`).
- **The three ways out** are in `unfinished.py:1082`.
- **A bundle in `unsettled` is not taken up again** (`flow.py:4459`, `:4470`, `:4569`; base
  `:4392`, `:4403`, `:4496`), so its line comes once and the run exits 1.
- **Docs:** ADR-0025 (base `:42-44`, `:71-75`) and `docs/05-check.md` (base `:765`, `:776`,
  `:1779`, `:1789`).

## `unfinished.py` outside the sign-off parts

The brief allows this only where a leg needs it:

- `open_window(…, beside=…)` (`:803`): a bundle and a link to it in one batch (h) share a record.
- `Window._undo` is now `undo` (`:780`; base `:731`): the batch interrupt (h) undoes from `flow`.
- `Window._said` starts as `None` (`:678`; base `:635`): a window with no record of its own answers
  by what the one closed before it left.
- `edit_line` (`:994`; base `:936`) skips session records: a tick does not touch §9.
- The `Unrecorded` line (base `:788`) adds "Delete that file by hand if it still cannot be
  replaced" where a leftover that holds nothing is in the way. The existing
  `test_a_leftover_record_that_cannot_be_removed_stops_the_command` wants that text and now reaches
  this line. A gate run and a Do get the added sentence too.
- `_at_once` (`:277`): the no-wait opener `_live` had inline, now used twice.

## Tried or ruled out

- **Passing the sentence into `Window.close`**, so that the put-back case keeps "nothing there is
  wrong". It takes a parameter through `close` and `_drop` and an argument at the call (3 places),
  and later commands need their two conditions all the same. Leaving the claim out for sessions is
  three conditions and no parameter.
- **Going on to reassemble beside the record that cannot be removed.** The new `SUMMARY.md` would
  agree with it, but the next `signoff.record` would not, so the bundle would end up `HELD` for the
  driver's own outcome.
- **Holding a bundle whose §9 is intact but whose hidden §6 row could not be opened again.** The
  brief has the record compare §9 and nothing else. It would need another kind of record. ADR-0025
  lists it as open.
- **Asserting that no line says "aside" where the session shut the bundle.** It held on Python 3.14
  only: before that the driver does try to move the file. Running C4 on 3.12 showed it, and `:294`
  took its place.
- **Calling `may_write` first and opening the window after it** (keeps the base's 2 lines): it
  removes the leftover before the new record exists. The brief wants one step.
- **Deduplicating a batch by record in `flow`** instead of `beside`: about 15 lines by my estimate
  (not written) against 5 (`:804`, `:828`, `:704-706`), as `_put_back_all` and `_unrestored` work by
  name.
- **A digest of the whole SUMMARY.md**: saves about 30 lines, but each tick would hold the bundle,
  against (c).

## Refute your own test

- **(a) Genuine red? Yes.** `run-verify.sh` (C4): PASS. With the production change reverted the new
  module has 50 failures and 2 errors in 33 tests, `test_unfinished_gate_run` 2 failures. Seventeen
  are `'COMPLETE' != 'HELD'`, and every test of (a), (b) and (d) is among the failures. The two
  errors: `pdca status` hangs on a FIFO without the change, and a bundle left shut by the failure
  before it. I also broke 19 single parts of the fix one at a time, through the same runner; each
  turned at least one test red, both guards included.
- **(b) Production path? Yes.** Every leg runs the real CLI (or `flow.flow`, for the single route)
  in its own process, and asks in a new one. Some legs wrap one function to place a fault, a write
  or a print at a point, and one stands in for the read of §9 before the session
  (`READ_NO_SUMMARY`). None replaces the record, the comparison or the hold. The test of the finding
  wraps nothing.
- **(c) Fixture includes the fault? Yes.** The session is a `sh` process that really writes the
  accept, the driver is really SIGKILLed while it is open, and in `AForgedAccept` it still runs
  while the bundle is asked about. In the test of the finding the session itself ruins `SUMMARY.md`,
  leaves a decision and shuts the records' directory with `chmod`.

(b), (d) and some of (h) need a non-root user and are skipped as root. The gates have one.

## Checks

- `run-verify.sh`: C4 PASS (green 117 + 33 tests) on Python 3.14, and also on 3.12, which the
  target's CI runs, and 3.11, the oldest it supports.
- `run-docs-check.sh`: clean. `run-prod-path.py`: pass. `gitleaks` over the patch: no leaks. The
  repo configures no formatter.
- `run-suite.sh`: **not green here.** Driver suite 4638 tests, 1 failure and 1 error; root suite 57
  tests, 3 errors. The same five as in iteration 1, none in a file this patch touches:
  - `test_render_then_slice`, `test_namespaced_cli_name_reaches_every_rendered_command`,
    `UpdateCompat.setUpClass`: they copy the worktree, and the sandbox has an unreadable
    `.mcp.json` in it.
  - `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (`Operation not permitted`) and
    `test_real_installed_copy_nests` (the sandbox's `bwrap` copy is not trusted).
- Logs and the script that broke the fix piece by piece are in `$TMPDIR` (`/tmp/claude-1000`:
  `*.log`, `mutants.py`, `mut/`, `src-before.sha`), outside my two roots. Nothing needs them.

## Still open, as the brief has it

A session that writes §9 after a later command has settled the record, and what a dead run's row
plants outside §9 while a session's record stands in for its own (#1289). `docs/05-check.md` says
the second, and tells the operator to end the old session first.

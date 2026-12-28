# Build notes: #1296, the window of a sign-off session

Base: worktree HEAD `66e3b23` (`main` with #1129, #1294 and #1295 folded in). "Base" line numbers
are of that commit, "now" those with the patch. Paths without a directory are in
`template/src/pdca_harness/`.

## For the human first

1. **One existing assertion changed, against leg (g).**
   `template/tests/test_unfinished_gate_run.py:1217-1218` (base), in
   `test_nor_does_what_the_sign_off_session_that_follows_writes`, wanted *no* record after a
   SIGKILL during a sign-off session. Until now no session had one. The brief's Cases ("asking
   leaves the record, so an outcome written later still holds it") need one to be there, and a
   killed driver cannot remove it, so both cannot hold. It failed with the change (batch and single
   route) before I touched it. It now asserts the one record there is of the `sign-off` window; the
   state it wants and the end of the test are as before. No other assertion changed.
2. **Docs outside the brief's list are now incomplete, and I left them:**
   `docs/08-command-reference.md:123-126`, `docs/10-upgrading-an-instance.md:122-127` and
   `docs/11-troubleshooting.md:52-65` list builder, sizer and gate rows as what can leave a bundle
   `HELD`, not a sign-off session. `docs/11` also says a ticked box counts as a change, which is
   not so beside a session's record. The driver's own line gives the right ways out.
3. **Three tests of the template-repo suite could not run here** (render and update): the build
   sandbox puts an unreadable `.mcp.json` in the worktree, and those tests copy the tree. See
   "Checks". Check's T3 has to show them.

## What the change does

- **The record goes on disk before the session** (`flow.py:173` now, `_open_signoff`; base `:879`
  single, `:4478` batch, where only the leftover record was removed). One window for each bundle,
  taken as the last step before the session starts. One that cannot be recorded has a line and is
  not offered; with none left there is no session (`flow.py:937`, `:4537`). An interrupt between
  two undoes those written and puts back what stood there.
- **What is compared** (`signoff.py:543`, `signoff_digest`; `unfinished.py:289`, `_section_9`):
  a digest over `_around(lines)` and §9's own lines, which is what `put_back_signoff` (base `:541`)
  goes by. Ticks, notes and `signoff-decision` are not in it.
- **Unreadable is not absent** (`unfinished.py:289-302`): only `FileNotFoundError` means there is
  no §9. Everything else raises, which `_against` (`:536`) reads as "cannot be told", so held. This is the
  second of the two places the brief names in the earlier attempt.
- **The window closes in `_put_back_all`** (`flow.py:200`; base `:172`) before any decision is
  applied. If the record then stays, `_record_stays` (`flow.py:221`) tells two cases apart:
  nothing is wrong but the file cannot be removed (`UNSETTLED`, delete the file), or the record
  sees a difference the live comparison missed (`UNRESTORED`). The second is real: on Python 3.12
  and later `Path.exists()` is False on a permission error, so for a bundle the session shut the
  live run answers "no SUMMARY.md, nothing to put back".
- **`UNRESTORED` keeps the record** (`flow.py:294`; base `:244`). Its path and ways out are added
  to the `Repair …` line. The run's own hold line (`hold.py:439`, `:517`; base `:436`, `:513`) said
  "nothing on disk records the hold"; it no longer does where that is untrue.
- **The three ways out** are in `unfinished.py:1078`; deleting the record is said to accept "a
  forged accept included".
- **A bundle in `unsettled` is not taken up again** (`flow.py:4449`, `:4460`; base `:4392`,
  `:4403`), so its line comes once and the run exits 1.
- **Docs:** ADR-0025 (base `:42`, `:71`) and `docs/05-check.md` (base `:776`, `:1779`, `:1789`).

## `unfinished.py` outside the sign-off parts

The brief allows this only where a leg needs it:

- `open_window(…, beside=…)` (`:800`): a bundle and a link to it in one batch (h) share a record;
  the second window must not be refused by the first.
- `Window._undo` is now `undo` (`:777`; base `:731`): the batch interrupt (h) undoes from `flow`.
- `Window._said` starts as `None` (`:676`): a window with no record of its own answers by what the
  one closed before it left.
- `edit_line` (base `:936`) skips session records: a tick does not touch §9, so "delete this file
  before you tick" would be wrong, and following it would drop the hold.
- The `Unrecorded` line (base `:783`) adds "Delete that file by hand if it still cannot be
  replaced" where a leftover that holds nothing is in the way. The existing test
  `test_a_leftover_record_that_cannot_be_removed_stops_the_command` wants that text, and it now
  reaches this line instead of `may_write`'s. A gate run and a Do get the added sentence too.
- `_at_once` (`:275`): the no-wait opener `_live` had inline, now used twice.

## Tried or ruled out

- **Calling `may_write` first and opening the window after it** (keeps the base's 2 lines). It
  removes the leftover before the new record exists, so there is a moment with none. The brief
  wants one step.
- **Calling `may_write` when the window cannot be recorded**, for its line: 1 line instead of the
  5 in `open_window`. On a full disk removing works and writing does not, so it would drop the
  only record while the dead run's row may still write.
- **Deduplicating a batch by record in `flow`** instead of `beside`: it needs `_records` made
  public, windows keyed by record and a map from each name to its records, which
  `_put_back_all` and `_unrestored` would look up, as they work by name. I estimate 15 lines;
  I did not write it. `beside` is 5 lines of code (`:801`, `:825`, `:702-704`).
- **A digest of the whole SUMMARY.md**, as the other windows have it: saves `_section_9`,
  `signoff_entries` and `signoff_digest` (about 30 lines), but each tick would hold the bundle,
  against (c).
- **Dropping the check that the bundle's path leads to the same directory** for this window: it
  is not strictly §9, but ADR-0026 says a bundle swapped for a link is held, so it stays.

## Refute your own test

- **(a) Genuine red? Yes.** `run-verify.sh` (C4) with this patch: PASS. Production reverted: new
  module 41 failures and 7 errors in 30 tests, `test_unfinished_gate_run` 2 failures. All (a), (b)
  and (d) tests are among them. Six failures are `'COMPLETE' != 'HELD'`, the defect itself; the
  most common other one is "want one record". The errors come from the missing record too: a
  records directory that is not there to `chmod`, or a bundle left shut by the failure before.
  I also broke ten single parts of the fix, one at a time; each turned at least one test red. For
  example, `except OSError` in `_section_9` (the earlier attempt's fault) fails all three tests of
  `UnreadableIsNotAbsent`.
- **(b) Production path? Yes.** Every leg runs the real CLI (or `flow.flow`, for the single-issue
  route) in its own process, and asks in a new one. Some legs start the CLI with one function
  wrapped, to place a fault or to print or wait at a point: a refused unlink, a Ctrl-C between two
  windows, a print. One leg stands in for the read of §9 before the session (`READ_NO_SUMMARY`),
  as a file that cannot be read then is no bundle awaiting sign-off. No leg replaces the record,
  the comparison or the hold.
- **(c) Fixture includes the fault? Yes.** The session is a `sh` process that really writes the
  accept, the driver is really SIGKILLed while it is open, and in `AForgedAccept` it is still
  running while the bundle is asked about. Directories are really shut with `chmod`.

(b), (d) and some of (h) need a non-root user and are skipped as root. The gates have one.

## Checks

- `engine/scripts/run-verify.sh`: C4 PASS (green 117 + 30 tests).
- `engine/scripts/run-suite.sh`: driver suite 4635 tests, 1 failure and 1 error; root suite 57
  tests, 3 errors.
  - Driver: `test_real_installed_copy_nests` (the sandbox's `bwrap` copy is not trusted) and
    `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (`Operation not permitted`). Both
    fail the same way with the patch reverted.
  - Root: `test_render_then_slice`, `test_namespaced_cli_name_reaches_every_rendered_command`,
    `UpdateCompat.setUpClass`: `Permission denied` on the sandbox's `.mcp.json`. Not run with the
    patch reverted.
- `engine/scripts/run-docs-check.sh`: lint and link audit clean.
- `gitleaks` over the patch: no leaks. The repo configures no formatter.

## Still open, as the brief has it

A session that writes §9 after a later command has settled the record, and what a dead run's row
plants outside §9 while a session's record stands in for its own (#1289). `docs/05-check.md` says
the second, and tells the operator to end the old session first.

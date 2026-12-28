## Summary
**User impact:** if the tool is killed while you are in a sign-off session, a result that the session itself wrote down as "accepted" is believed by the next command. The item then shows as complete although you never accepted it through the tool. The same could happen on a later run when the tool failed to undo what a session had written.

This change keeps a note on disk while a sign-off session is open, so that later commands hold such an item and say how to release it.

Reported in [#1296](https://github.com/eduralph/pdca-harness/issues/1296).

## What to look at
The question is when an item should be held after a sign-off that did not finish cleanly, and how an operator gets it out again.

- **Try it:** use an interactive sign-off command that changes the `- Outcome:` line in §9 of `SUMMARY.md` to `accepted` and then sleeps. Kill `pdca flow <id> --no-publish` with SIGKILL, then run `pdca status <id>`. Before this change it prints `COMPLETE`; now it prints `HELD`.
- **Not held:** a killed session that only ticked boxes, wrote notes or left a `signoff-decision`.
- **Releasing:** put §9 back, move `SUMMARY.md` away, or delete the record that the message names. Deleting accepts the file as it stands. Putting §9 back is not offered where it would not be enough.

**Stacking:** this builds on #1129, #1294 and #1295, whose changes are in the base it was developed on. Please merge those first.

**Known gaps** (also worth a follow-up):
- The record covers §9 only. If a session hid an open §6 row and the driver was then killed, the row is not reopened. A queued `accept` can then go through. Where the row was moved into §9, following "put §9 back" deletes it. The docs say to read §6 before re-running, but the hold message does not.
- With a bundle and a link to it in *different* sign-off batches, a record that cannot be removed does not stop both names.
- A ^C after the records are written but before the session process starts leaves them in place, and an older record they replaced is not restored.
- ADR-0026 and docs pages 08, 10 and 11 do not yet describe the sign-off record.

## Root cause
The driver remembered §9 only in memory across a sign-off session and put it back afterwards, so killing it in between lost the obligation to do so. When §9 could not be put back, the hold was likewise kept in the running process only.

## Fix
- The sign-off session, single and batch, gets a record in the existing unfinished-run store before it starts. The record is removed once §9 is judged, before any decision is applied.
- Only what the driver's own restore goes by for §9 is compared (`signoff_digest`), so ticking a box holds nothing.
- Only a missing `SUMMARY.md` counts as "no §9". One that cannot be read holds the bundle.
- When the file cannot be put right, the record stays. It is marked to hold whatever §9 reads, unless §9 is seen to be all that is wrong.
- A bundle whose record cannot be written is left out of the session with a message; the others go on and the run exits 1.
- `docs/05-check.md` and ADR-0025 are updated.

One existing assertion changes, in `template/tests/test_unfinished_gate_run.py:1217-1220`. A killed sign-off session used to leave no record; it now leaves its own, which replaces the older one.

## Verification
- **Claim:** an accept written by a session is not believed after the driver is killed, single or batch.
  **Checked:** `template/src/pdca_harness/flow.py:1005` and `:4609` open the record before the session; `template/src/pdca_harness/unfinished.py:305-318` compares §9.
  **Test:** `template/tests/test_unfinished_signoff.py:446` and `:460`.
- **Claim:** a bundle the session made unreadable stays held.
  **Checked:** `unfinished.py:309-315`.
  **Test:** `test_unfinished_signoff.py:586`.
- **Claim:** a file that could not be put right holds for later commands, also when §9 reads as before.
  **Checked:** `flow.py:243-293`, `unfinished.py:332-334`.
  **Test:** `test_unfinished_signoff.py:715` and `:734`.
- **Claim:** an interrupt while the records are still being written undoes those written so far.
  **Checked:** `flow.py:178-199`.
  **Test:** `test_unfinished_signoff.py:1010` and `:1045`.
- **Claim:** the two texts compared are equal exactly when the driver's restore would change nothing.
  **Checked:** `template/src/pdca_harness/signoff.py:543-550`.
  **Test:** `test_unfinished_signoff.py:549`.

The tests kill a real driver process and ask in a new one. Of the 53 new tests, 50 fail without the change; the other three guard behaviour that must not change. The offline driver suite and the render and update-compatibility suite passed.

Fixes #1296

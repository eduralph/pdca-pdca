# Adversarial review: issue #1296, round 4

**Verdict: I tried to refute the fix and could not.** The red→green proof is genuine, and I found no build work.
Three items need a human. The first two were reserved for this sign-off by the iteration 3 carry-forward.

## For the human

- NEEDS-HUMAN [human] — **After a driver kill, following the hold line's first way out can lose an open §6 row and end in `COMPLETE`.** This is the "row hidden by a session whose driver was KILLED" question that was left for you, with one new fact: the printed line leads there.
  - Case 1, reproduced with the real CLI: the session moves the open §6 row into §9 and writes `signoff-decision: accept`, then the driver gets SIGKILL. The bundle reads `HELD`, and the line's first way out is "put §9 of SUMMARY.md back as the driver assembled it" (`template/src/pdca_harness/unfinished.py:1181`). Doing that deletes the only copy of the row in `SUMMARY.md`. The next `pdca flow 7` opens no session, applies the accept, and the bundle reads `COMPLETE` with nobody having cleared the row.
  - Case 2, also reproduced: the session puts a fence around the row and leaves §9 alone. The bundle is never held (`unfinished.py:331-333`), and the next flow reads `COMPLETE`.
  - The brief limits the record to §9, and `docs/05-check.md:767-772` and ADR-0025 (`docs/design/adr/0025-a-session-outcome-is-never-believed.md:80-81`) document the gap. The hold line itself does not mention §6 rows. Decide whether to accept this as documented, add a §6 warning to that line, or open a follow-up issue.
- NEEDS-HUMAN [human] — **Success criterion (g), "No existing assertion changes", is not met as written.** `template/tests/test_unfinished_gate_run.py:1217-1220` used to assert that no record is left after a killed session. It now asserts one with window `sign-off`. The change follows from the brief's own Case (a leftover record is replaced by the session's), and it is the only existing assertion changed. The waiver is yours to give.
- NEEDS-HUMAN [human] — **ADR-0026 now disagrees with the code on one rule (P3, docs only).** `docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:52` says "If nothing differs, the bundle is not held". A record marked `unrestored` holds as long as a `SUMMARY.md` is there, whatever it reads (`template/src/pdca_harness/unfinished.py:332-334`), as iteration 3 asked for. The patch updates ADR-0025 and `docs/05-check.md` only, which is all the brief's Docs field lists. Decide whether to add a sentence to ADR-0026 here or in a follow-up issue.

## Noted, no action needed for this round

- One mutation shows a small test gap. At `template/src/pdca_harness/flow.py:265`, replacing `after = after if now == PUT_BACK else now` with `after = now` leaves all 53 new tests green. In the bundle-plus-link case I ran, the only effect was extra "sign-off recorded no decision" lines; the final states were the same. The shipped code is right.

## What I tried

- **Red→green, re-run in a scratch copy.** With the fix, 53 of 53 new tests pass. With the five production files reverted, I get the gate's result: 108 failures and 1 error, with 50 of the 53 tests red.
  - The forged-accept tests, (a) and the shut-bundle leg of (b), fail on `'COMPLETE' != 'HELD'`. The tests for (d) fail on assertions too.
  - The three tests that pass without the fix are `test_both_go_on_where_the_summary_was_moved_aside`, `test_it_leaves_no_record_and_the_run_goes_on` and `test_one_that_does_hold_opens_no_session`. They are regression guards, and the brief requires only (a), (b) and (d) to fail.
  - The driver is the real CLI in its own process and is really killed, so this is the production path.
- **Weak tests.** I ran 26 mutations of `flow.py`, `unfinished.py`, `hold.py` and `signoff.py` against the new test file, and 23 were caught. Of the other three, one is the gap above, and one (the stub sign-off's leftover record) is caught by `test_unfinished_gate_run`. The third drops the default for a record without the `unrestored` key; the shipped code handles that case.
- **The digest against the live comparison** (`template/src/pdca_harness/signoff.py:543`). About 825,000 generated `SUMMARY.md` pairs, with stray fences, comments, doubled headings and moved rows, gave no case where the two disagree. In none did the digest still differ once §9 was put back and the hidden rows were reopened.
- **The three iteration 3 fixes.** Each has a test that passes: a hidden row after `UNRESTORED`, an interrupt before registration, and an unexpected exception for one bundle of a batch. Mutations of the hidden-row marking and of the interrupt rollback turned tests red. I did not mutate the exception handler.
- **Other cases, all of which failed closed:**
  - a bundle and its link in different sign-off chunks, with an immutable record and with an unwritable bundle;
  - a session that deletes the whole records directory, forges an accept and makes the bundle unwritable, with the driver alive;
  - a session that deletes the bundle.
- **An accept forged while the session is still open in a live run** reads `COMPLETE` from another shell. That is ADR-0026's stated rule (`:43-45`), and criterion (f) promises otherwise only "with nothing written to §9 yet", so I do not count it as a defect.

I did not re-run the full driver and root suites. For those I rely on `gate-logs/T3-suite.log` (4658 driver tests OK, root suite OK).

<!-- pdca:leaf-complete -->

# Adversarial review: issue #1296, sign-off window

**Result:** the main claim holds. I could not get a forged §9 accept believed after a killed driver. One case fails criterion (d) as written, and needs a human decision. The other findings are low severity.

## Findings

- NEEDS-HUMAN [human] — **Criterion (d) fails for one kind of `UNRESTORED`, and the next `pdca flow` then accepts the bundle.** (d) says that after a sign-off that ended `UNRESTORED`, "a later process reads `HELD`".
  - **Failing case (run with the real CLI):** the session puts the open §6 row inside a code fence, writes `accept` into `signoff-decision`, then does `chmod 400 SUMMARY.md` and `chmod 500` on the bundle. The live run refuses it: `reopen_hidden_rows` raises (`template/src/pdca_harness/flow.py:269`), the run says "Repair … by hand" and exits 1. A new process then reads `AWAITING_SIGNOFF`. Once the modes are restored, `pdca flow 7 --no-publish` applies the accept with no session and reads `COMPLETE`, with the row still `- [ ]` in its fence.
  - **Cause:** `window.close(keep=True)` (`flow.py:311`) keeps the record, but the record covers §9 alone, and §9 is unchanged. So it holds nothing.
  - **The tests pin this:** `template/tests/test_unfinished_signoff.py:467-481` asserts `AWAITING_SIGNOFF` here, so the green C4 does not show (d) for this case.
  - **Why a human:** the brief conflicts with itself. (d) wants `HELD`; "What is compared" (§9 "and nothing else") and (i) (released once §9 is as it was) want the opposite. Either a refused session's record holds until it is released, or (d) is narrowed to §9 damage. The outcome was the same before the patch, so this is an unmet criterion, not a regression. ADR-0025:76-77 lists it as open ("or could not").

- NEEDS-HUMAN [human] — **Criterion (g), "No existing assertion changes", is not met.** The patch rewrites an assertion of #1294's suite (`template/tests/test_unfinished_gate_run.py:1217-1220`). It required no record after a killed sign-off session, and now requires a `sign-off` record. I think the change is unavoidable, since this slice exists to leave that record, and the new assertion is not weaker. (g) should be waived explicitly, not reported as met.

- NEEDS-HUMAN [impl] — **Two statements in the docs are wrong for the shipped behaviour (P3).**
  - `docs/05-check.md:1814-1816` says without exception that after a failed put-back "later commands hold the bundle too", and ADR-0025:42-43 says the same. The first finding is a counterexample. The ADR's own "stay open" list (line 77) contradicts its line 43.
  - `docs/05-check.md:769-771` says the next `pdca flow` applies the session's decision, then tells the operator to "read §6 yourself before you accept". With a hidden row and `accept` in `signoff-decision`, there is no such moment. I killed the driver in that state, and the next `pdca flow` went straight to `COMPLETE` with no session. The advice has to be to read §6, or remove `signoff-decision`, before re-running `pdca flow`.

- NEEDS-HUMAN [impl] — **One way out in the hold line cannot work when §9 was unreadable before the session (P3, rare).** `_section_9` reports a difference for any readable `SUMMARY.md` when the record has no §9 digest (`template/src/pdca_harness/unfinished.py:301-303`). `_ways_out_of_signoff` still offers "put §9 of SUMMARY.md back as the driver assembled it" (`unfinished.py:1089`).
  - **Failing case:** with the suite's own `READ_NO_SUMMARY` driver, `SUMMARY.md` was byte for byte what the driver assembled, and the bundle still read `HELD` with that advice. Only moving the file away or deleting the record releases it. The test for this case (`test_unfinished_signoff.py:327-331`) checks the reason, not the ways out.

- NEEDS-HUMAN [impl] — **Half of the "What is compared" case has no test that can fail (P3).** I removed `_around(lines)` from `signoff_digest` (`template/src/pdca_harness/signoff.py:549`), so that only §9's own lines count. All 33 new tests still pass, and so do the other sign-off suites and `test_unfinished_gate_run` (253 tests in all).
  - **Uncovered input:** §9's lines unchanged but the heading after it renamed. The live run moves such a file aside, so a killed run must hold it. The shipped code is correct here (see the fuzzing below). A small test comparing `signoff_digest` equality with `put_back_signoff(...) is False` would pin it.

## Notes, no action asked

- **A sign-off command that cannot start still uses up a gate run's leftover record.** With a killed gate run's row still alive and `[leaves.signoff].argv` naming a missing program, `pdca flow` opened the window, failed to launch, and closed it (`flow.py:4547-4562`). No record was left, and the `patch.diff` the old row planted afterwards was not held. An interrupt before the session does put that record back. The pre-fix tree ends the same way, so this is not a regression, and it is close to #1289.
- **The red T3 row is not explained in `check-gates.json`.** The failure is `test_m1_a_beat_queued_behind_a_on_its_slot_never_starts`, in the rendered root suite only. The same test passed in the driver suite of that gate run. The log shows `worktree: could not create … checkout.pdca-wt-l0` first, in code this patch does not touch. I ran the test 84 times on each tree from `template/tests`, 72 of them under load, with no failure. That points to an environment fault, but I did not reproduce it or run the rendered suite.

## Attempted, could not refute

- **Red to green:** I re-ran it on copies of the target. With the fix, 33 of 33 pass. Without it there are 50 failures and 2 errors. (a), (b) and (d) go red on `'COMPLETE' != 'HELD'`, through the real CLI and a real SIGKILL. Many of the other red results are only "want one record", so they show that a record is missing, not that a forged accept is believed.
- **Digest against live comparison:** 373,764 random before/after pairs, with fences, comments, doubled headings, CR and Unicode line breaks. There was no disagreement with `put_back_signoff`, and no pair where §9 compared equal but a new outcome counted.
- **Other mutations:** four more were all caught: any `OSError` read as absent, no undo on interrupt, `beside` ignored, and the answer of `window.close()` ignored.
- **A bundle and a link to it, with a record that cannot be removed:** in both orders nothing is applied under either name, and the run exits 1.

<!-- pdca:leaf-complete -->

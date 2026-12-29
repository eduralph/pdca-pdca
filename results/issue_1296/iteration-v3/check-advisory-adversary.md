# Adversarial review: issue_1296, round 3 (advisory)

**Result:** I could not break the main fix. A forged §9 accept is held after a real SIGKILL, and the red→green proof is real. One success criterion, (d), is not met in one reachable case, and a test in the patch asserts the opposite of it. Whether that is acceptable is a human decision.

## Findings

- NEEDS-HUMAN [human] — **Leg (d) fails when the session hid a §6 row, and the next `pdca flow` then accepts the bundle.** The brief says that after a sign-off that ended `UNRESTORED`, "a later process reads `HELD` and names `SUMMARY.md`". The patch keeps the record, but the record covers §9 only (`template/src/pdca_harness/unfinished.py:320`), so a later process does not hold.
  - **Reproduced with the real CLI.** The session puts the open §6 row in a code fence, writes `accept` to `signoff-decision`, then runs `chmod 400 SUMMARY.md` and `chmod 500` on the bundle.
    - Run 1 detects this (`flow.py:296`), ends `UNRESTORED` and exits 1.
    - After restoring only the modes, a new process reads `AWAITING_SIGNOFF`.
    - `pdca flow 7 --no-publish` then prints "applied the 'accept' sign-off decision already recorded" and exits 0. The bundle is `COMPLETE`, no session was opened, and the "Validation — fitness-to-purpose" row is still `- [ ]` inside the fence.
  - **Same result with a killed driver.** If the session hides the row and the driver is SIGKILLed, the re-run also goes to `COMPLETE`. A driver that lives reopens the row and C6 refuses the accept.
  - **The patch knows about this.** `template/tests/test_unfinished_signoff.py:564-585` asserts `AWAITING_SIGNOFF` after `UNRESTORED`. The stderr line (`unfinished.py:745-758`), `docs/05-check.md:1822` and ADR-0025 all disclose it.
  - **Why a human has to decide.** The brief conflicts with itself. "What is compared" says §9 "and nothing else". Leg (d) and the fail-closed rule for unlisted cases say held. Leg (c) lists ticks, notes and a decision as harmless, but not a hidden row.
  - **Options.** Accept the documented gap, with a follow-up issue. Or have the driver mark the record it keeps as "not put right", much as `judged` is marked now, so that it holds until released. The second option leaves what is compared unchanged.

- NEEDS-HUMAN [human] — **Leg (g), "No existing assertion changes", is not literally met.** `template/tests/test_unfinished_gate_run.py:1217-1220` replaces an existing assertion. It used to require no record after a killed session (`(AWAITING_SIGNOFF, [])`). It now requires a record whose window is `sign-off`. I think the change is unavoidable, because this issue makes a killed session leave a record, and the old assertion encoded the gap being closed. The brief ruled it out all the same, so sign-off should waive it explicitly. No rebuild can satisfy both.

## Minor observations (P3, no rebuild suggested)

- **Two stderr lines contradict each other in the hidden-row case.** `template/src/pdca_harness/hold.py:439` says "its §9 cannot be shown to read as it did before a sign-off session". The next line, from `unfinished.py:752`, says the record is "of §9 alone, which reads as it did before the session". The second is right.
- **ADR-0026 is now out of date for this window.** Lines 66-69 say a box ticked beside a leftover record holds the bundle, and that C6's refusal names the record. Neither is true of a sign-off record. Line 129 lists only "a gate row" as able to remove the record. A session can too: in my probe it forged the accept and deleted the record, the driver was killed, and the bundle read `COMPLETE`. Sandboxing the session is out of scope (#551), but ADR-0025's new "These stay open" list does not mention this. The brief did not list ADR-0026 among the docs to edit.
- **Two of round 2's pass-budget fixes are pinned only together.** Reverting either the wave's exit test (`flow.py:4597`) or the "made no progress" filter (`flow.py:4545`) alone leaves the new file, `test_signoff_session_outcome` and `test_unfinished_gate_run` green. Reverting both fails four subtests. If only the exit test regressed, I would expect one idle pass and no wrong message.

## Attempted and not refuted

- **Red→green evidence.** I re-ran both legs in scratch copies. With the fix, 41 tests pass, and pass again in three parallel runs. With `template/src` reverted, there are 78 failures and 1 error, the same as `gate-logs/C4-verify.log`. The one error is the FIFO case timing out, which the test file's docstring predicts. Three tests are green before the fix. They cover behaviour that should not change, and the brief requires only (a), (b) and (d) to fail.
- **Production path.** The tests run the real CLI in child processes and really SIGKILL it. Where they patch something, it is a host fault or a timing point, not the comparison under test.
- **"Compared exactly as the live run does."** I fuzzed `signoff.signoff_digest` against `signoff.put_back_signoff` over 391,428 generated pairs with fences, comments, doubled or renamed headings and unusual line breaks. There were 0 mismatches, and no pair had equal digests but different outcomes.
- **Unreadable is not absent, leg (b).** Treating any `OSError` as absence fails three tests.
- **Round 2 carry-forward.** Single mutations of the alias lines, the unsettled handling after a session, the build, auto-iterate and settle filters, the budget warning, the undo on interrupt, the kept record and the headings half of the digest each fail at least one new test.
- **A bundle and a link to it in different batch chunks.** With `SIGNOFF_BATCH_SIZE` forced to 1 and either record impossible to remove, no forged accept was believed. When the first name's record stayed, the decision was applied under neither name.

<!-- pdca:leaf-complete -->

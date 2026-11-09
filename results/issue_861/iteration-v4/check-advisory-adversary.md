# Adversarial review — issue 861 (iteration 4)

Verdict: **one concrete break found, and it is a regression.** The red→green evidence holds,
and every wiring point the earlier rounds flagged is now covered by a test. But the shared
`Reissue` record can take in an id whose "re-issue without" advice never reaches the
operator. When that happens, the advice that does print sends the operator to delete the
wrong line, and D is built COMPLETE without P's merge. The pre-fix code got this case right.

## Findings

- NEEDS-HUMAN [impl] — **`_gone_branch` writes to the shared record before it raises, and the carry can throw that message away. A later line then names the line of a batch nobody was told to run.**
  `template/src/pdca_harness/integrate.py:1475-1483` records `leave_out(X)` (plus `drop_on` and `tell`) into the run's `Reissue`, then raises. Inside the carry's fold, `fold` catches that error as a skip (`integrate.py:679-687`). If `fold` then raises anyway, for example because origin refuses the push (`integrate.py:745-753`), the carry's handler at `template/src/pdca_harness/flow.py:2042-2044` replaces every clean id's skip message with the new error. `flow.py:2048` then gives X the `open` hint ("get issue_X's PR open …, then re-issue"). So no line says "re-issue without issue_X", but `rerun.without` still holds X, and P's line, printed after the fold (`flow.py:2071-2072`), names the line of the batch without P **and X**.
  **Failing case, run on the patched tree** (`ReissueCarry` fixture, `_drive_and_act`, stack mode, real git, no mocks beyond the fixture's own stubs). Batch `P, X, R, D`. P is finished, squash-merged, and its record never counts (`_onto_record("P")`). X is finished with its PR open when the carry reads it, then squash-merged with its branch deleted just before the carry's fold fetches (the existing `_merged_once("X", …, folded=False)` helper). R is finished. D has `Depends on: R, P`. An older line of `R, D, X` holds R but not P's merge (`_line_older_than_the_merge(…, batch=("R","D","X"))`). A `pre-receive` hook on the fixture's bare origin refuses pushes to this run's line.
  Output: P's line says "(for this batch without issue_P, issue_X: pdca-integration/main-ref1376602881)". X's line says "could not push … get issue_X's PR open …, then re-issue". `_every_step` (the test file's own reading of the advice) gives the re-run `X, R, D`, so the older line `main-rfe98583049bc` is never deleted. The re-run carries R onto that line and D reaches COMPLETE: "D built on pdca-integration/main-rfe98583049bc at 6b737260a712, which lacks 9cd1fe526e1a".
  **Pre-fix code, same probe:** P's line names `main-rfe98583049bc`, the operator deletes it, and D is built with the merge (test OK). So this is a regression the patch introduces, not old debt. A mocked variant (real fold, then raise) fails the same way whether X's record counts or not.
  Fix options: don't overwrite skip messages that `fold` already recorded (only add the new error for ids not yet in `skipped`), so X's line still says "re-issue without issue_X". Or take a snapshot of the `Reissue` before `_fold_lines` and restore it in the `except`. Add the case above as a test.

- `docs/07-crosscutting.md:847-848` ("The carry's lines know every id the carry leaves out, on every target") claims too much in the case above. There the carry's lines also leave out an id whose advice the run never printed. Fixing the finding above makes the sentence true again, so no separate action is needed.

- Gate note, not a refutation: C5 passed with "patch adds no new test file — nothing to assert" (`gate-logs/C5-prod-path.log`), so that gate checked nothing. I checked the same question by hand (next section), and the appended tests do exercise production.

## What I tried and could not break

- **Red→green.** I re-ran both legs on copies inside my sandbox. Pre-fix production with the patched test file: 22 failures. Nearly all fail on the outcome check ("D/F built on … which lacks <merge>"), not on wording. Patched: 138 tests, OK. T3's full driver suite is green (2967 tests, `gate-logs/T3-suite.log`).
- **Do the tests cover each wiring point?** I removed one thing at a time and re-ran the module. Each mutation was caught by at least one test:
  - `reissue=` at `_bundle_bases` (`flow.py:1321`): 2 failures. This closes the iteration-3 gap.
  - The carry's `_fold_lines` (`flow.py:2041`): 1 failure.
  - The in-run fold (`flow.py:3640`): 4 failures.
  - `_runnable` (`flow.py:3465`): 7 failures.
  - `_carry_finished` (`flow.py:3403`): 7 failures.
  - `delete_step` made to return nothing: 9 failures.
  - The "wait" re-run removed from `reissue_batches`: 4 failures.
  - The reverse-`Conflicts with` check in `_on_a_line_next`: 1 failure.
  - The forecast cut to `here` only: 3 failures.
- **Can the forecast miss a case?** `_on_a_line_next` (`flow.py:1226-1258`) guesses whether the re-run puts D on a line. I compared it with `_closure_members` (`flow.py:1163-1223`) for transitive `Depends on`, a no-patch finished id (#728), a walked bundle that declares `Stacks on`, and `Conflicts with` declared on either side. Every path that puts D on a line goes through a direct edge from D to a member of the re-run's batch, so the guess errs on the safe side. The only path I found around it goes through a bundle that is in the drive set but not the batch (an adopted split child). I did not build that case, so I am not filing it.
- **Dry-run.** `_uncounted_squash` returns "" for the stub publisher (`flow.py:1059`), so a dry run never asks for a drop. The changed assertion in the renamed `test_a_target_with_no_line_has_none_to_delete_and_no_recorded_tip_is_not_checked` (a line with no recorded tip) covers a state only a dry run produces. Production behaviour in a dry run does not change.
- **Order and repeats.** Print order across `_runnable` holds, base holds and fold stops, two dependents sharing one gone member, naming the same id twice, and two ids to name on different targets. In each case either the `since`/`told` bookkeeping in `delete_step` (`integrate.py` `Reissue.delete_step`) or the forecast-filtered step names the line. I found no single-run order that leaves a line out, other than the finding above.
- **Out of scope, not filed.** Across two runs, an edge dropped in run 1 plus a new "name O" hold in run 2 can still continue an unchecked line. That is the brief's out-of-scope root-cause option (recording dropped prerequisites).

<!-- pdca:leaf-complete -->

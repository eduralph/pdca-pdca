## Summary
**User impact:** In stack mode, a bundle whose prerequisite was squash-merged could finish as COMPLETE on top of an old integration line that does not contain that prerequisite's merge, with no warning. The run told the user only to drop the prerequisite from the brief and re-run. It left out the step that prevents this (delete the old line on origin), because it gave that step only when the bundle was held for some other reason too.

This PR gives that delete step to any bundle the run keeps on a line it did not check, whether or not it is held for anything else.

Reported in [#911](https://github.com/eduralph/pdca-harness/issues/911) (part of #861, follow-up to #626).

**Merge order:** this branch is stacked on #865's change. Merge it only after #925.

## What to look at
- The one-line condition change in `_runnable` (in `flow.py`) that decides when the "this run did not check that line … delete it if it is there" step is printed, plus the new flag behind it.
- To try it: a batch `R, D` where `R` finished in an earlier run, `D` has `Depends on: P` and `Conflicts with: R`, `P` is squash-merged outside the batch, and the fold fails. Before: D's hold line says only "drop issue_P from issue_D's brief, then re-run". After: it also names the line, says this run did not check it, and says to delete it on origin if it is there.
- The real harm shows when a batch-mate (`E`, with `Depends on: R`) makes the re-run continue the old line. Before the fix, D then ends COMPLETE without P's merge commit.

## Root cause
In `_runnable`'s squash-hold branch, one flag (`unjudged`) was set both when D's line was not checked and when D was not on any line, so the code used "held for something else" (`unmet`) as a stand-in for "D is on a line". A `Conflicts with` edge to a finished, named id keeps D on the run's line without any other hold, so D fell through to the drop-only message.

## Fix
- Add a separate flag, `unchecked`: D is on a line this run (`on_line` membership, or, when `on_line` is None, the target has a line) and that line was not judged.
- OR it onto the existing condition: `(unjudged and unmet) or carryable or unchecked`. Every case that got the step before still gets it, and the line named (`integrate.integration_branch(cfg, base, asked | set(carryable))`) is unchanged.
- Update the `_runnable` docstring and `docs/07-crosscutting.md` so they no longer say the step comes only "because it is held for something else too".

## Verification
- **Claim:** a dependent on a line the run did not check is told to delete it, held for anything else or not; once it follows every printed step, it is built on a tip with the prerequisite's merge.
  - **Checked (pre-fix, `main` 43b112cf995db94c63ac91cc8769520a004312b2):** `template/src/pdca_harness/flow.py:865-873` sets `unjudged` for both "not judged" and "not on the line"; `flow.py:915` gates the step on `(unjudged and unmet) or carryable`; `flow.py:1150-1152` (`_closure_members`) is the seam that keeps D on the line.
  - **Test:** `template/tests/test_stack_squash_merge.py::test_a_seam_with_no_other_hold_is_told_the_line_was_not_checked` — fails pre-fix (no delete step in D's hold line), passes post-fix.
  - **Test:** `test_a_seam_whose_line_a_re_run_continues_is_built_on_the_merge` — fails pre-fix on the end result (`D built on a line without P's merge commit`), passes post-fix.
- **Claim:** no case that got the step before loses it, and a bundle on no line still gets only the drop step.
  - **Test:** `test_a_prerequisite_left_unbuilt_keeps_d_off_the_line_only_this_run` and `test_a_bundle_held_for_nothing_else_is_not_told_the_line_was_not_checked` — unchanged and green.
- **Claim (deliberately changed assertion):** with every bundle on the line and a line that has no recorded tip, D is now told the line was not checked.
  - **Test:** `test_a_target_with_no_line_or_no_recorded_tip_has_none_to_delete` is renamed `test_a_target_with_no_line_has_none_to_delete_and_one_with_no_tip_is_not_checked`; its no-line and other-target subtests are unchanged, and the no-tip subtest now expects the not-checked step. In real runs that state only occurs in a dry run, which never reaches this branch, so no real run's output changes there.
- **Claim:** docs match the code.
  - **Checked:** `docs/07-crosscutting.md:935-941` on `main` (the "held for something else too" sentence) is rewritten.
- **Regression run:** `cd template && PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge` plus all `tests/test_flow_*.py` — 585 tests, OK.

Fixes #911

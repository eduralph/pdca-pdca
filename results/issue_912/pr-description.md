## Summary
**User impact:** when a prerequisite of a stacked batch was squash- or rebase-merged
and its publish record never counts, `pdca flow` prints recovery steps (drop the edge,
re-issue without the id, delete an old integration branch on origin). Following every
one of those steps could still land a dependent on an older integration branch that
lacks the prerequisite's merge, and the run reported it COMPLETE with no warning. The
branch to delete was named wrongly, so the recovery the tool prescribed did not work.

This PR makes every recovery message name the integration branches of the same re-run:
the one the run's own advice adds up to.

Reported in [#912](https://github.com/eduralph/pdca-harness/issues/912).

**Merge order:** this is stacked on #911. Its PR, #930, must merge first. Do not
merge this one before it.

## What to look at
- The core idea: one shared, growing record of "the re-run you are being told to do"
  (the batch, minus every id any message says to leave out, plus every id any message
  says to name). Every place that prints recovery advice reads that record instead of
  working out its own set of ids.
- Where it's read: the carry of bundles finished in an earlier run, a fold that stops on
  a gone, squash-merged branch, and the hold printed for a dependent before it builds.
- The operator contract in the docs (`docs/07-crosscutting.md`): delete **every**
  integration branch any message names (not just one), and name all the extra ids or none.
- To try it: `cd template && PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge`.
  Each new case builds a real git origin with an older integration branch that lacks
  the merge, runs the flow, follows every printed step, and checks that no dependent is
  built on that older branch.

## Root cause
The name of an integration branch is a hash of the whole batch, but the three places
that print recovery advice each hashed a different id set: the carry used one target's
ids, a fold's stop used only its own id, and the dependent's hold used the whole
requested batch with nothing removed. None of these matched the re-run the advice as a
whole describes, so with ids from two targets or from two sites, or with an out-of-batch
id the operator is told to name, the branch that re-run would continue went unnamed.

## Fix
- `integrate.Rerun` (`integrate.py:1896`) is the per-run record: ids to leave out, ids
  to name, and the targets where an edge was dropped. It is made once in
  `_drive_and_act` (`flow.py:4024`) and passed to the carry, every hold, every
  own-base build and every in-run fold.
- `rerun_lines` / `all_or_none` / `reissue_line` / `lines_unchecked`
  (`integrate.py:1988-2055`) turn the record into branch names: at most two per base
  (without the left-out ids, and that plus the ids to name). `reissue_line` keeps its
  old "(for this batch without …: <line>)" wording. A branch on another repo's origin
  with the same base name gets a repo label.
- `_carry_finished` (`flow.py:2458`) is split into stages: judge every target and record
  every id it leaves out (`:2588-2593`), fold each target into a copy of the record
  (`:2607`), keep a stop's id only if its message survived (`:2643-2646`), rebuild
  the kept stops' messages from the final record (`:2650-2651`), then print.
- `_gone_branch` (`integrate.py:1782`) records its id, and its edge drop when the record
  never counts, *before* it builds its message (`:1839-1842`). It then names the record's
  branches and the changed branches on other drop targets (`:1849-1856`).
- `_runnable` (`flow.py:1104`) records the ids a hold asks to name and the edge drops a
  squash hold asks for (`:1382`). It names the branches of any re-run that may put the
  dependent on them (`_rerun_puts_on_line`, `flow.py:1768`, which reads `Conflicts with`
  in both directions, as wave planning does).
- Docs: `docs/07-crosscutting.md:891-904` and `:1026-1056` say which branches the
  messages name, that the operator deletes every one of them, and what is left to the
  operator (a re-run built some other way; a continued branch is not checked for the
  merge of a prerequisite whose edge was dropped).

The wording of the existing messages is unchanged. Only the ids and branch names they
carry differ.

## Verification
Line numbers are on this PR's branch (main + #930 + this change).

- **Claim:** with two targets, each carry message names the branch of the batch
  without every left-out id from both targets.
  **Test:** `test_two_targets_each_name_the_line_of_the_batch_without_every_id_of_both`
  (`template/tests/test_stack_squash_merge.py:2079`).
- **Claim:** a fold that stops after the carry has printed names the branch without
  both ids. **Test:** `test_a_folds_stop_after_the_carry_names_the_line_without_both`
  (`:2110`).
- **Claim:** an out-of-batch id the operator is told to name brings that re-run's
  branch into the delete step. **Test:**
  `test_an_id_to_name_past_a_drop_the_carry_asks_for_names_that_line` (`:2166`).
- **Claim:** a stop whose message the carry later replaces does not change the branch
  other messages name (an earlier attempt broke this). **Test:**
  `test_a_stop_whose_message_the_carry_loses_does_not_change_the_line_named` (`:2220`),
  which passes before and after the fix by design.
- **Claim:** an edge drop recorded only by a dependent's hold reaches later messages.
  **Checked:** `flow.py:1382`. **Tests:** `:2463`, `:2497`, both of which fail if that
  line is removed.
- **Claim:** a drop on another repo with the same base name is named with that repo.
  **Checked:** `integrate.py:2041-2042`. **Test:** `:2533`, which checks the message only
  (the fixture has one origin).
- Every outcome case follows all printed steps (the test helper `_every_step`, `:1943`,
  reads them from the run's output and fails if it can't parse one) and asserts no
  dependent is built on a branch lacking the merge.
- **Red/green:** with the production changes reverted, 15 of the 135 cases in
  `test_stack_squash_merge.py` fail, all on assertions with no errors. With the
  fix, all 135 pass. The full offline suite passes (3045 tests, 2 skipped), and the docs
  lint and link check are clean.

**Known gaps, left for follow-up:**
- Three record-writing lines have no dedicated test: the edge drop a gone-branch stop
  records (`integrate.py:1842`), the `other.drops` loop in `Rerun.take`
  (`integrate.py:1974-1976`), and the `Stacks on` / `Onto branch` early return in
  `_rerun_puts_on_line` (`flow.py:1781`).
- Separate origins per repo are not exercised; the two-repo case aliases both repos to
  one checkout and checks wording only.

Fixes #912

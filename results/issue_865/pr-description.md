## Summary
**User impact:** If a prerequisite was rebuilt and accepted after its PR was opened, but the rebuild was never re-published, merging the old PR by hand made `pdca flow` release the dependent anyway. The dependent was then built on the old attempt's content, not the fix that was actually accepted, and nothing warned you. You only found out by reading the dependent's PR, if at all. This hits both wave modes.

This PR records which `patch.diff` each PR was published from and only counts a merged PR as the prerequisite's work when it matches the patch the bundle holds now. Otherwise the dependent is held, with a line that says the merged PR is an older attempt and what to do about it.

Reported in [#865](https://github.com/eduralph/pdca-harness/issues/865) (a follow-up to #839).

## What to look at
- **The rule.** One question decides the release: was this PR published from the patch the bundle holds now? Publish now writes a sha256 of the pushed `patch.diff` into `publish.json` (`"patch_digest"`). When a dependent's prerequisite has merged, that digest (and the existing merge-marker hash from #839, if present) must match the current `patch.diff`. If not, the merge does not count. The check lives in `merged.py` (`for_this_patch`, used by `merged_into`).
- **The hold line.** A dependent held this way gets a line naming the older attempt and a step that can actually release it: re-publish the prerequisite, closing its PR first if it is still open. If the old attempt already merged, it stays on the base. When the accepted patch changes the same lines, publish will refuse it, so the line also says to rebuild on the base first (`pdca signoff <id> --iterate-do`) and publish that. The wording is in `flow.py` (`_older_attempt`), shared by merge mode (`_merge_way_out`) and stack mode (`_runnable`).
- **Records written before this change** have no digest. They are still trusted, as today, and the run prints one `flow: note` per prerequisite saying the patch was not checked. This was a deliberate choice: refusing them would hold every dependent of every already-merged prerequisite in flight, with no clean way out.

**To try it** (offline, no GitHub needed):
`cd template && PYTHONPATH=src python3 -m unittest tests.test_merge_resume_stranded_prereq tests.test_flow_out_of_batch_prereq_hold`.
The merge-mode cases run real `pdca flow` runs on a real-git fixture with `gh` stubbed and check what is on the dependent's base. The stack-mode cases check whether the dependent was built or held, and the hold line's text.

Behaviour changes worth knowing about:
- **Reverses part of #839.** #839 decided that merging the old PR by hand "as it stands" releases the dependent (the human takes the old head knowingly). That is now an older attempt and holds the dependent. The way-out text, the docs and the tests that pinned the old ruling are updated: `test_merging_a_pr_for_another_patch_by_hand_releases_the_dependent` is now `..._does_not_release_the_dependent`, and `_old_head_held` asserts the new text.
- The marked case with an unreadable `patch.diff` (`test_a_prereq_whose_patch_cannot_be_read_holds_only_its_dependent`) used to say a hand merge then releases the dependent. It no longer does: a digest that cannot be checked is not counted.
- The merge-mode hold line for an open, unmarked PR for another patch no longer says "merge the PR by hand". That merge would not release the dependent. It now says to close it and re-publish.
- In stack mode, a prerequisite whose PR is an older attempt no longer gets the "name it in the same `pdca flow` command" or "wait until the PR merges" advice. Both would lead back to the old head. It also never takes the squash-merge "drop the edge" path.
- The `Onto branch` publish record is not changed and gets no digest. It only counts for a dependent with no target of its own. When it does, the run notes that the patch was not checked.

Known limits, not addressed here:
- A record with no digest (anything published before this change) can still release a dependent onto an older attempt, with only the note as a warning. The fix covers everything published from now on.
- Inside a single merge-mode run, if a prerequisite is rebuilt in wave 0 and its re-publish fails before the push, the wave-boundary merge can still merge its old PR. That path never read the digest before this change either.

## Root cause
`merged.merged_into` decided the release from the PR state and the record's repo and base only (`template/src/pdca_harness/merged.py:84-127` on `main`). `publish.json` survives an iterate, so after a rebuild that was never re-published it still names the old PR. Neither publish record writer stored any patch digest (`template/src/pdca_harness/publish.py:437-451`), and #839's `merge_eligible_patch` was read only by the pre-wave merge step, never at the release.

## Fix
- `merged.py`: new `PATCH_DIGEST` key; `for_this_patch` returns True / False / None (no digest) across every digest on the record; `_is_this_patch` is the one comparison, shared with `marked_for_this_patch`. `merged_into` treats `False` as "not merged" and prints a `merged:` line saying why (older attempt, or patch unreadable).
- `publish.py`: the PR record writer stores `patch_digest` for the `patch.diff` it applies and pushes. A re-publish writes the new value. The `Onto branch` writer is unchanged.
- `flow.py`: `_released` wraps `merged_into` and is used by both `_runnable` and `_merge_prereqs`. `_older_attempt` words the hold step by PR state (merged / open / closed / unknown / patch unreadable). Stack mode keeps such prerequisites in their own `older` list, off the carry and squash paths. `_merge_way_out` asks `_older_attempt` first, and the "merge this PR by hand as it stands" text is gone. `_note_no_digest` prints the once-per-prerequisite note for records with no digest, with separate wording for an `Onto branch` record. `_uncounted_squash`'s docstring is corrected.
- Docs: `docs/07-crosscutting.md`, the stack-mode and merge-mode release passages.
- Tests: new cases for each leg above in both modules, plus the #839 cases that pinned the old ruling, reversed.

## Verification
Line references are on `main` at `43b112cf995db94c63ac91cc8769520a004312b2` with this patch applied (it applies cleanly there), unless marked "before".

- **Claim:** a merged PR whose record carries a digest of another patch does not release the dependent, in merge mode, marked or unmarked.
  **Checked:** `template/src/pdca_harness/merged.py:142-149` (the refusal in `merged_into`), `merged.py:282-300` (`for_this_patch`, `_is_this_patch`).
  **Test:** `test_merge_resume_stranded_prereq.py` — `test_merging_a_pr_for_another_patch_by_hand_does_not_release_the_dependent` (:1534, the reversed #839 case), `test_a_hand_merged_unmarked_pr_for_another_patch_holds_the_dependent` (:1611), `test_a_hand_merged_pr_for_another_patch_holds_on_a_merged_edge_too` (:1624). Before: the dependent reaches COMPLETE with the old content on its base.
- **Claim:** the same holds in stack mode for an out-of-batch prerequisite, whether its PR is merged, open, closed or unreadable, and the line never says to name it in the same command or wait for the merge.
  **Checked:** `template/src/pdca_harness/flow.py:886-893` (the `older` list in `_runnable`), `flow.py:1002` (runnable needs `not older`), `flow.py:1057-1106` (`_older_attempt`), `flow.py:1108-1121` (`_uncounted_squash`, returns "" so an older attempt never drops the edge).
  **Test:** `test_flow_out_of_batch_prereq_hold.py` :503, :520, :527, :533, :545, :555, :618.
- **Claim:** a matching digest releases as before.
  **Test:** `test_a_hand_merged_pr_for_this_patch_releases_the_dependent` (:1633, real git: the dependent's base has the prerequisite's work), `test_a_hand_merged_marked_pr_for_this_patch_releases_the_dependent` (:1645), stack-mode `test_a_merged_pr_for_this_patch_lets_the_dependent_build` (:564).
- **Claim:** publish records the digest of the patch it pushed.
  **Checked:** `template/src/pdca_harness/publish.py:392-395` (hash taken before `git apply`), `publish.py:445` (stored in the PR record).
  **Test:** `test_publish_records_the_digest_of_the_patch_it_pushed` (:1713), which runs the real publish.
- **Claim:** the step on the hold line works.
  **Test:** `test_closing_and_re_publishing_an_open_older_attempt_releases_the_dependent` (:1728, the base ends with the rebuild and without the old content); `test_re_publishing_after_an_older_attempt_merged_lands_the_rebuild_too` (:1753); `test_a_rebuild_of_the_same_lines_is_rebuilt_on_main_and_then_releases_the_dependent` (:1775). In that last case both attempts change the same file, the real publish refuses the rebuild, and after an iterate on main the real publish works and the dependent is built on the rebuilt content.
- **Claim:** an unreadable `patch.diff` with a digest on record holds the dependent and never tells you to merge by hand.
  **Test:** `test_a_digest_on_record_and_a_patch_that_cannot_be_read_holds_the_dependent` (:1827), `test_a_prereq_whose_patch_cannot_be_read_holds_only_its_dependent` (:928), `test_a_marker_is_not_trusted_for_a_patch_it_cannot_read` (:1570).
- **Claim:** a record with no digest releases as before with exactly one note per prerequisite per run, and only when it releases something.
  **Checked:** `template/src/pdca_harness/flow.py:1009-1055` (`_released`, `_note_no_digest`).
  **Test:** `test_a_record_with_no_digest_releases_as_before_with_one_note` (:1684), `test_a_record_with_no_digest_that_releases_nothing_gets_no_note` (:1706), stack-mode `test_a_record_with_no_digest_counts_with_one_note_per_run` (:579) and `test_an_onto_branch_record_gets_its_own_note_not_the_one_for_a_record_before_865` (:597).
- **Claim:** a prerequisite's own prerequisite is judged by the same rule.
  **Checked:** `template/src/pdca_harness/flow.py:1907` (`_merge_prereqs` calls `_released`), `flow.py:1767` (`_merge_way_out` asks `_older_attempt` first).
  **Test:** `test_an_older_attempt_under_a_prereq_stops_the_merge_above_it` (:1851).
- **Red → green:** with the production changes reverted and the tests kept, the two modules fail (9 failures in the stack-mode module, 21 in the merge-mode module; no load errors). With the patch, all 185 tests pass. The full offline driver suite (3,027 tests) and the root suite pass. Docs lint and the site render with its link audit pass.

Fixes #865

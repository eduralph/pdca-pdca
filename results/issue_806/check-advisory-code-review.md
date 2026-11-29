# Advisory code review — issue 806

No correctness bugs found, and no NEEDS-HUMAN items. The notes below are small and none needs to block sign-off.

## What I checked

- **The check runs in the right place.** `_own_repo` runs after the `expected_checks_error` refusal and before `_target_base` (`template/src/pdca_harness/merge.py:882`). Both production paths go through `_merge_one` (`merge.py:180`, `flow.py:1779`), and the only forward `gh pr ready` and `gh pr merge` calls are inside it (`merge.py:842`, `merge.py:928`).
- **It fails closed.** Only `cross is False` returns `True` (`merge.py:368`). A non-zero exit that still prints `false` is refused, and so are `0`, `null` and `"false"`.
- **No test passes by accident.** Stubs that don't answer the new read would refuse the PR, which could make an older "is refused" test pass for the wrong reason. To rule that out, I ran 640 tests from the merge test files, the related flow files and the other files that mention merge mode, logging every `_own_repo` result. All passed. Of 392 reads, 373 returned own-repo, and the 19 refusals all came from tests written for #806.
- **The rest of the suite.** The frozen T3 gate log reports the root and driver suites OK. The C4 log shows the new tests fail on assertions, not import errors, when the fix is reverted.

Limit: the tests stub every `gh` call. I did not call the real host, so I could not confirm the `HOST_*` strings are real captures (`template/tests/test_merge.py:35`, `template/tests/test_merge.py:748`), or that PRs #857 and #888 are the fork and own-repo cases the comment says.

## Notes

- `template/tests/test_merge_retarget.py:250`, `template/tests/test_merge_retarget.py:309`, `template/tests/test_merge.py:213`, `template/tests/test_merge_onto_branch.py:162`: criterion (c) says only three pinned call logs change and every other assertion stays. These tests also changed, and one was renamed (`test_batch_produced_target_is_refused_before_any_gh_write`, `template/tests/test_merge_retarget.py:236`). Each edit only allows for the one added read, and the assertions are as strict as before, so the brief undercounted and no fix is needed. The sign-off reader should know the literal wording of (c) was not met.
- `template/src/pdca_harness/merge.py:885-890`: the comment says a fork contributor may hold no merge rights, so a stopped run also offers `wave_mode = "stack"`. A held dependent in the pre-wave walk is told only "merge the PR by hand", which that same contributor cannot do. This matches the brief's wording and a test pins it (`template/tests/test_merge_resume_stranded_prereq.py`, `test_a_fork_pr_is_refused_before_the_ready_mark_and_holds_the_dependent`), so it is a wording gap, not a bug.
- `docs/10-upgrading-an-instance.md:98`: the upgrade note follows the paragraph on release tags inside "The procedure", and it is the only release-specific note in the file. It is easy to miss there. A reader upgrading is told to read the release notes (`docs/10-upgrading-an-instance.md:71`), so the same sentence belongs in the release notes too.
- `template/src/pdca_harness/merge.py:849-850`: the marker comment lists where a PR can be stopped ("the settings, its base, the ready-mark, the rollup or the merge") and does not include the new own-repo refusal. Adding it is a one-word fix.
- `template/src/pdca_harness/merge.py:363-366`: this parse repeats `_pr_head` (`merge.py:343-346`). A shared `gh pr view --json` helper would remove the copy, but the brief asks to mirror `_pr_head` and leaves that function out of scope. Leave it for a later cleanup.
<!-- pdca:leaf-complete -->

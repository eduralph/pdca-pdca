## Summary
**User impact:** when you re-run a stacked batch and the base branch (`main`) has reverted a PR that the integration line carries, the run can quietly drop that work from the line while still reporting it as carried. In the other direction, once `main` reverts one of its own recent changes, every later re-run stops following `main` until someone deletes the line by hand. A file name on `main` that is not valid UTF-8 crashes the re-run outright.

This PR changes how the re-run decides whether it is safe to bring `main` into the line: it now checks that every line a bundle put on the line is still there after the merge, instead of only checking whether whole files went back to an old state.

Reported in [#894](https://github.com/eduralph/pdca-harness/issues/894).

**Depends on #952** (the line refresh from #893). This branch is built on top of it; the diff here only makes sense once #952 is in. Expect a text-only conflict in `docs/07-crosscutting.md` with other open docs PRs.

## What to look at
- The decision itself: one new function that compares how many times each line of text appears before and after the merge, only in files that bundles changed. Changes `main` made to its own lines are never a reason to refuse.
- The warning text: it keeps the same shape, says which file and which bundle lose work, and adds one new way out for the known false alarm (see "Known limits").
- To try it: run the new test file below. Each test builds a real git history (merge, revert, squash, cherry-pick, force-push, odd file names, submodule) and runs a full re-issue through the flow.

## Root cause
The refresh reused the whole-file check (`_undone_paths`): a file counts as undone only when its content matches the line's cut point exactly. A revert plus any other edit to the same file slips past it, and because the cut point never moves past a refresh, any later revert by `main` of its own post-cut change looks like the line losing a file.

## Fix
- `_refresh_line` calls `_lost_work` instead of `_undone_paths`. The old "came onto the line from origin/main" refusal can no longer be reached and is removed.
- `_lost_work` finds folded work by walking the line's own history (the same walk `_own_commits` already does, minus the line's first-parent chain), so it needs no publish record and no host read. A commit on `main`'s first-parent chain, such as a squash or cherry-pick, is always `main`'s. For each file the merge changed that folded work also changed, it refuses if a text folded work added now appears fewer times, a text it removed appears more times, or the file is back to its cut-point content. Blank lines are skipped. A submodule pointer counts as a one-line file.
- New byte readers `_raw`, `_tree_diff` (`diff-tree -z`) and `_line_texts` (one `cat-file --batch`) mean names and contents are never decoded, so a bad byte cannot crash the check. `_out` / `_changed` are unchanged.
- `_lost_step` words the warning. A path is named for the bundle(s) whose commits caused the loss, or `folded work` when no bundle can be named. The owner lookup moved out of `_owned` into `_bundle_commits` unchanged, so both callers name bundles the same way.
- The unused `unread` parameter is removed from `_undone_paths` / `_owned`. Only the removed refusal used it.
- `docs/07-crosscutting.md`: the refresh paragraph states the new rule and its ways out. "Known limits" drops the limits this fixes and lists the new ones.

### Known limits (documented)
- The count cannot tell a bundle's line from `main`'s own copy of the same text. If `main` deletes its own copy, the refresh is refused. The warning gives the way out: delete the line on origin and re-run. A test pins this on purpose.
- A bundle whose work reached the line *only* through a refresh (`main` merged its PR before any fold did) counts as `main`'s own, so a later revert of it is not caught. Closing this would need a publish-record read.
- The in-run checks (`_take_in_base`, `_keep_merge`) keep the whole-file rule. A non-UTF-8 name a refresh puts on the line can still stop a later branch merge there. That needs its own change to `_out` / `_changed`.
- A file name containing a line break splits the warning across two output lines. The work is still kept; this is display only and is left for a follow-up.

## Verification
Line numbers are on this branch (the patch applied on top of #952).

- **Claim:** a refresh that would remove or change a line a bundle put on the line is dropped, the line keeps that work, and the run says which file and bundle.
  **Checked:** `template/src/pdca_harness/integrate.py:1868-1876` (`_refresh_line` → `_lost_work` → `_lost_step`), `:2173-2255` (`_lost_work`).
  **Test:** `template/tests/test_flow_continued_line_refresh_guard.py:208`, `:221` (revert next to an edit, W and X), `:236` (repeated text), `:256` (reverted cherry-pick), `:294` (`main` edits a bundle's line, refused on every re-run), `:318` (squash then revert), `:417`, `:445` (reverted removals), `:567` (submodule pointer).
- **Claim:** `main`'s own changes and reverts never drop the refresh.
  **Checked:** `integrate.py:2173-2255`: only files folded work changed are judged.
  **Test:** `:280` (main reverts its own change), `:309` (edit beside a bundle's lines), `:521` (blank lines), `:551` (reverting the revert ends the refusal). `template/tests/test_flow_continued_line_refresh.py:373` now expects the refresh kept where it used to be refused.
- **Claim:** bundles are named when they can be, and `folded work` is said otherwise.
  **Checked:** `integrate.py:1893-1918` (`_LOST`, `_lost_step`), `:2142-2165` (`_bundle_commits`).
  **Test:** `:460` (force-pushed branch), `:500` (no publish record).
- **Claim:** non-UTF-8 file names no longer crash the refresh.
  **Checked:** `integrate.py:2258-2311` (`_raw`, `_tree_diff`, `_line_texts`).
  **Test:** `:344`, `:360`.
- **Claim:** the in-run checks are unchanged.
  **Checked:** `integrate.py:2081-2139` (`_undone_paths`, `_owned`), with only the unused parameter removed.
  **Test:** `:378`, `:394` pin both refusal messages byte for byte.
- **Claim:** the tests catch the bug.
  **Evidence:** with the production changes reverted and the tests kept, 13 of the 20 new tests fail on assertions and 2 fail with `UnicodeDecodeError`. Three updated tests in `test_flow_continued_line_refresh.py` also fail. With the fix, all 20 new tests and all 34 tests in that file pass. The 5 tests that pass both ways pin behaviour that must not change. Offline driver suite: 3001 tests OK (2 skipped). Root suite: 52 OK. Docs lint and site link audit: clean.

Fixes #894

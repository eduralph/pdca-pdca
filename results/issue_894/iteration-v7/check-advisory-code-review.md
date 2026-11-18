# Advisory code review — issue_894 (round 7)

Lens: bugs the patch adds, plus reuse / simplification / efficiency. Grounded on the patched tree at `$PDCA_TARGET`. Gates: C4 is red before the fix and green after it (29 failures and 2 errors before), and T3 is green (3018 tests).

I found no correctness bug that would lose work. I traced the new line-level judgement (`_lines_lost`, `template/src/pdca_harness/integrate.py:2309`) through its helpers and checked these:

- `_raw_changed` reads `diff-tree -z` records correctly.
- `_changes` (`-c --stdin -z`) never takes a record or a file name for a commit id.
- `_written`'s porcelain regex only matches header rows.
- The `_short_on_base` index maps line up, because `there` and `paired` both come from the same base blob.
- The `undone` set difference is correct.

I also ran a scratch probe (`probe/r`). It confirmed that `git blame --reverse <base>..<merge>`, as `_kept_from` uses it (`integrate.py:2237-2255`), credits surviving lines to the merge head, with group 2 being the line number in the merge and group 3 the line number on the base. That matches the code's reading. The `_owned` refactor onto `_own_by_bundle` (`integrate.py:2127`, `:2139`) gives the same result for single-tip lists, so `_take_in_base` and `_keep_merge` still behave as before, which leg (viii) requires.

Small advisory items only:

- `template/src/pdca_harness/integrate.py:2503` and `:2654`: `_unrecorded(owners)` runs twice, once in `_squashed` to decide `folded` and again in `_folded_note` to name the bundles. Each run re-reads every bundle's `patch.diff`. If a file changes between the two reads, the note could list no bundle at all ("and  have no publish record"). Simpler fix: return the unrecorded list from `_squashed` (or `_lines_lost`) and pass it to `_folded_note`. Low risk, so it is not tagged.
- `template/src/pdca_harness/integrate.py:2515-2543` (`_squash_read`) repeats the "base has the merge commit but not the head" test from `_squash_merged` (`:1771-1783`), adding a three-way result. Two copies of the same rule can drift apart. `_squash_merged` could become `_squash_read(...)[0]` once the PR state is read, but `_take_in_base` must stay byte-identical (viii) and the two read the host differently (`merge_and_head` vs `pr_state`). Leaving the duplicate is a fair call. I'm noting it, not asking for a change.
- `template/src/pdca_harness/integrate.py:2250`: `_kept_from` runs `git rev-parse HEAD` again for every judged path that has a shared commit. `_lines_lost` could read HEAD once and pass it in. The cost is small (one git process per such path).
- `template/src/pdca_harness/integrate.py:1878`: the name `folded` means a list of paths here and in `_squashed`'s return, but a bool inside each `lost` tuple (`:2431`). This is a readability nit only.
- `docs/07-crosscutting.md:1039-1073`: the "Known limits of the refresh" paragraph is now one sentence of about 35 lines joined by semicolons, holding five separate limits and three different steps. Splitting it into a short list (one limit and its step per item) would make the way out easier to find. The docs gates pass, so this is about style.
- NEEDS-HUMAN [human] — `template/src/pdca_harness/integrate.py:2284-2306` (`_owner_tips`): once a merge touches a path that a non-first-parent commit changed, every owner with a publish record gets its own `gh pr view`, one after another, before anything else is decided. That includes owners whose work the merge does not touch. `_squash_read` can then add a second `gh pr view` per owner that is at stake. This is correct, and the docstring at `:2345-2349` says so, but on a line that carries many bundles each re-run's refresh now costs N host calls in series. Decide whether that cost is acceptable, or whether the read should be limited to owners at stake (only safe once the "folded work" case is handled, which is why the patch reads everyone).

<!-- pdca:leaf-complete -->

# Advisory code review — issue 894 (refresh judged by line-text counts)

Scope: the production hunks in `template/src/pdca_harness/integrate.py` (`_refresh_line`, `_lost_step`, `_bundle_commits`, `_lost_work`, `_raw`, `_tree_diff`, `_line_texts`), the edited child-1 tests and the new guard test file. Line numbers are on the patched tree at `$PDCA_TARGET`.

I found no correctness bug the patch introduces. Things I checked and found sound:

- The folded-work walk: `_own_commits(before, since, base)` minus `chain` (`integrate.py:2207-2208`) matches the brief. The walk goes through the line's first-parent merges, stops at the base's first-parent commits (refresh parents, "Update branch" base sides, squash and cherry-pick commits), and then drops the chain itself.
- The `-z` parsing in `_tree_diff` (`integrate.py:2274-2285`). The trailing NUL is dropped by `zip`, empty output gives `{}`, `--no-renames` keeps every record at 5 columns, and anything unexpected raises `IntegrationError`, which the caller turns into a drop.
- The `cat-file --batch` framing in `_line_texts` (`integrate.py:2297-2306`). A `missing` header fails the 3-field check and raises instead of misreading the stream. Absent files and gitlinks are handled without a blob read.
- The "against every parent" rule for merges (`integrate.py:2220-2223`, `:2243-2244`). It uses `Counter`'s zero default, so a text missing from a parent counts as 0.
- Root commits diffed against the empty tree (`:2220`). The short exits at `:2201`, `:2209` and `:2224` give the brief's "no reads when nothing folded changed" case.
- Dropping `unread` from `_undone_paths` / `_owned` (`:2081`, `:2123`). Only the old refresh code passed it; `_take_in_base`, `_keep_merge` and `_last_changed` call without it and behave the same. Test (viii) pins the wording byte for byte.
- The tests drive the real path through `flow._drive_and_act` against real git, and each leg asserts the warning, the tip D is built on, and the file content. The rewritten `test_a_failed_check_for_removed_work_puts_the_line_back` now injects the failure at `_cut_point` filtered to `tip == old` (`test_flow_continued_line_refresh.py:629`), which hits `_lost_work`'s read. That is still a real failure inside the refresh check.

Advisory notes (no human decision needed; fix only if cheap):

- **Efficiency:** `integrate.py:2219-2223` starts one `git diff-tree` per parent of every folded-work commit, and each of those diffs the whole tree, not just the paths the merge changed. The folded set grows with every fold on a long-lived line (every bundle commit since the cut), so each refresh that changes any file costs O(folded commits) extra git processes. Two simpler options: feed the commits to a single `git diff-tree --stdin -m -r -z --no-renames --ignore-submodules=none` call (it prints each merge's diff per parent), or first narrow the commits with `git rev-list ... -- <paths>`. The second needs the paths as raw bytes, which the `str`-typed `_raw` args don't allow today. This affects speed, not results, so it can wait.
- **Reuse:** `_lost_step` (`integrate.py:1906-1907`) recomputes `whose` / `work` exactly as `_removed` does (`:1967-1968`). Pulling those two lines into a small shared helper would keep the "`folded work` when no bundle is known" wording in one place. Minor.
- **Wording, same as before the patch:** when one refusal mixes named and unnamed paths (e.g. `a (issue_W); b (folded work)`), the "drop …" step names only the named bundles (`integrate.py:1915`). `_removed` has always worked this way, so this is not new debt and I'm not filing it against this diff.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->

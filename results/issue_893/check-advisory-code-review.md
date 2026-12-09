# Advisory code review — issue_893 (stack-refresh-continued-line-onto-current-base)

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every citation is on the patched tree at `$PDCA_TARGET`.

**Overall:** I found no correctness bug in the production change. `integrate._refresh` (`template/src/pdca_harness/integrate.py:2177-2246`) runs at the point the brief names: after the all-skipped `continue` (`:797-798`) and before the push (`:808-818`). It never runs on a fresh line (`:801-803`). It prints its warning only after a successful push (`:819-820`). It reports the base as put only once pushed (`:821-822`). It re-raises `IntegrationTreeError` and `_LineBroken` (`:2226-2227`), and turns a plain `IntegrationError` into a dropped refresh. It reuses `_in_line`, `_merge`, `_undone_paths`, `_reset_line` and `_removed` and duplicates none of them. With `refresh=None`, the other `fold` callers are unchanged. In the carry, `based` is filled before `red` is read (`template/src/pdca_harness/flow.py:2891-2897`, `:2921-2928`), and its keys match `tgt`.

**Gate evidence:** T3 failed (`gate-logs/T3-suite.log`) in two tests, and neither traces to this diff:
- `test_render_and_run.test_render_then_slice` failed on a leaf's `overloaded_error 529`.
- `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` failed on a `PATH` difference.

The patch touches neither area. C4, C5, T2 and T4 pass.

## Findings

- NEEDS-HUMAN [impl] — `template/tests/test_flow_continued_line_refresh.py:443-457` (leg ix) does not test the undo that matters.
  - **What the test hits:** it mocks `integrate._reset_line` for the whole run on the conflict setup. The only call it reaches is `_refresh`'s reset after a conflict (`integrate.py:2225`). By then `_merge` has already put the tree back itself (`_reset_tree(wt, before)` inside `_merge`), so this second reset is a no-op.
  - **What is never tested:** the two undos that must actually remove a merge commit are never made to fail:
    - the reset after a clean merge that `_undone_paths` judged a removal (`:2225`, reached with `rc == 0`);
    - the reset when `_undone_paths` raises (`:2221`).
  - **Weak assertion:** `reset.assert_called()` (`:450`) only proves that some `_reset_line` call happened, not that it was the refresh's.
  - **Fragile:** dropping the redundant post-conflict reset, a natural simplification, would make this leg fail even though production behaviour would not change.
  - **Suggested fix:** drive (ix) on the (iii) removal setup (`_w_reverted_on_main`) and assert the mock's call arguments (`merged_in == "origin/main"`).
- NEEDS-HUMAN [impl] — The "a git step failed" drop has no test: `integrate.py:2228-2230` (a plain `IntegrationError` from `_rev`, `_in_line` or `_undone_paths`) and `:2245-2246` (`_merge` with rc≠0 and no conflicting path). Brief Cases (3) list this as a dropped refresh whose warning names the error. One leg would pin both the drop and the wording, for example with `integrate._undone_paths` mocked to raise `IntegrationError`.
- NEEDS-HUMAN [impl] — The warning can give the same step twice: `integrate.py:2229` wraps `exc.cause` and then appends "; check that checkout, then re-run." Errors from `_undone_paths`/`_cut_point` come through `_out` (`integrate.py`, `def _out`), which sets no `cause=`. So `cause` is the whole message, which already ends "a git step failed: check that checkout, then re-run", and the line reads "a git step failed (… a git step failed: check that checkout, then re-run); check that checkout, then re-run." This is P3 wording only. A fix could pass a short `cause=` from `_out`, though `_out` is shared, or trim the step from `cause` in `_refresh`.
- NEEDS-HUMAN [impl] — No test pins the reworded #626 `after` sentence (`template/src/pdca_harness/flow.py:1429-1433`). It is still reached from the `stale` and `reruns` branches (`:1443-1466`). The patch removed the only assertion that read it: `"starts from main, which has the merge commit"`, which was in the old `_assert_older_line_is_named` in `test_stack_squash_merge.py`. The surviving `reruns` assertion stops at "for that merge". This is the one hold text the brief changes that is now unpinned. One `assertIn` on "merges main into it before wave 0; only if it reports that refresh dropped" would pin it.
- Simplification (P3, no action required) — The post-conflict `_reset_line` at `integrate.py:2225` repeats the reset `_merge` already made. It is harmless, and it does check that HEAD is back at `before`, so I'm noting it rather than asking for removal. If it stays, a one-line comment saying it re-checks the tip would explain why it is there. That would also explain why leg (ix) depends on it (see the first finding).

Nothing else to report. I found no partial-state, persistence-order or lock regressions: the refresh runs under the fold's lock in the same tree, and nothing is written before the push.

<!-- pdca:leaf-complete -->

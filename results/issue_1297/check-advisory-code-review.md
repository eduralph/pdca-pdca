# Advisory code review: issue_1297 (iteration 4)

Lenses: correctness bugs the patch introduces, and reuse/simplification. Every line below was checked against the patched tree at `$PDCA_TARGET`. All gates pass (C4 red→green, T3 suites, host-CI docs). T4 is deferred to publish.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:340-353` (`_targeted`). A held bundle whose `brief.md` cannot be read is no longer dropped. It is returned as `(d, "", "", "")`. Because `_targeted` feeds `_fold_candidates`, every fold caller now sees a candidate with an empty target, not just `build_bundle_base`, which is already covered by `_none_held`.
  - `fold` (`integrate.py:546`, grouped at `:570-571`) puts it under the key `("", "")`.
  - `fold` then runs `integration_branch(cfg, "", batch)` and `publish._checkout_path(cfg, "")` (`:589-590`).
  - `targets._checkout_place` (`targets.py:55`) turns `""` into `cfg.root.parent`, the directory *above* the project. Git steps would then run there.
  - The carried-branch check (`integrate.py:1708-1712`) builds the same `("", "")` group and fetches in that directory.
  - `fold` itself does not check `hold.held`. The only things keeping a late-held accepted bundle out of a fold are flow's filters before the fold.
  - Before this patch the same input raised `UnicodeDecodeError`/`OSError`, which was loud but harmless.
  - The new behaviour also contradicts the function's own contract ("bundles with no target … are dropped") and the `if repo_spec and base` filter just below it.
  - Fix, either one: (a) raise `IntegrationError` with `unfinished.told(d)` there (fail closed, the same line `_none_held` gives); or (b) keep the sentinel but have `fold` and the carried-branch check skip, or refuse, an empty-target candidate. Add a test: a held, accepted bundle with a non-UTF-8 `brief.md` reaches `integrate.fold` and runs no git step outside the project. P2 if flow can hand such a bundle to `fold`, P3 if a filter before the fold provably prevents it. I could not prove either from the diff.

- `template/src/pdca_harness/integrate.py:218-222` (`_has_patch` → `merged.has_patch(d) is not False`). This is a deliberate behaviour change for **unheld** bundles too: an unreadable or non-UTF-8 `patch.diff` now counts as "has a patch" in `fold`, `unpublished`, `_fold_candidates` and `flow`'s `bare` sets, where it used to crash. That agrees with `merged.has_patch`'s #839 contract, and `test_nor_is_a_patch_that_cannot_be_read_taken_for_none` (`test_unfinished_commands.py:754`) covers it. I'm noting it only so the sign-off sees that the change reaches beyond held bundles. No action needed.

- `template/src/pdca_harness/unfinished.py:1159-1195` (`record_step`). Checked the iteration-3 item 1 path: `publish.py:619-620` passes `again=pr_failed`. The first `_settle_all(only=("publish.json",))` takes the file out of the record, and the second `_settle_all(only=())` rewrites the record as it is instead of deleting it, so a later row's write to `patch.diff` still holds the bundle. `test_one_on_no_pr_yet_is_held_by_what_a_row_writes_next` (`test_unfinished_commands.py:667`) exercises both the "row writes" and the "nothing changed, re-run goes on" branches. No defect found.

- `template/src/pdca_harness/integrate.py:1314-1336` (`_none_held`). It asks before the read, again on an exception, and after the read, which is correct for iteration-3 item 2. `test_nor_is_a_file_of_it_read_for_the_base_of_another` (`:957`) asserts `_fold_candidates` is not called, and `test_so_it_does_where_the_files_of_that_one_cannot_be_read` (`:720`) covers non-text files planted at each read point, with no `Traceback`. No defect found.

- `template/src/pdca_harness/merge.py:835-837, 885-886, 946-947, 967, 1085-1086, 1110`. Merge mode now leaves out of the record only the file it is about to write, uses `may_act` before `gh pr ready`, and settles once more before `gh pr merge`. The record goes only in `step_done` after the merge has worked. That matches the iteration-2 ruling, and I found no ordering bug. Moving `pub = integrate._published_ref(d)` earlier (`:840`) is safe: `_published_ref` reads only `branch`/`mode` for non-`stacked` records, and stacked records are refused before this point.

- Reuse/simplification: none worth a round. `told` / `told_of_all` / `short` / `_by` / `_release` (`unfinished.py:966-1009`) are one source of wording, shared by flow, integrate, merge and waves rather than copied, which is the right direction.

The diff is otherwise clean on both lenses, apart from the first bullet.

<!-- pdca:leaf-complete -->

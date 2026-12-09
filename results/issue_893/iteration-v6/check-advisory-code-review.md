# Advisory code review — issue_893 (stack refresh of a continued line), round 6

**Grounding.** `$PDCA_TARGET` (`pdca-harness.pdca-wt`) is held by another run: its HEAD is at an older base (43b112c) with uncommitted changes that are not in this patch. That is also why C4 reports `worktree-mismatch` / "lane … is busy". So I did not cite from that checkout. I applied `patch.diff` to `git archive origin/main` (10f2ae2, which has #952) in my scratch directory. It applied cleanly. Every `path:line` below refers to that base+patch tree.

**Gate stand-in (C4/T3 could not run):** on that tree, `test_flow_continued_line_refresh`, `test_flow_merged_prereq_on_line` and `test_stack_squash_merge` pass (180 tests, OK). The full suite gives 3661 tests with 1 failure, `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets`. That failure also happens on unpatched `origin/main` and comes from the environment, so it is not caused by this diff.

**Round-4 sign-off items:** all three are addressed.
1. The found-line `checkout -B` now runs before `kept.said = []` (`template/src/pdca_harness/integrate.py:964-967`). The test is `test_a_fold_that_stops_leaving_the_refreshed_line_says_what_it_heard`.
2. The warning now prints after the push (`integrate.py:1055-1060`). The idle path says "pushes nothing", and a refused push goes through `_Kept.stopped` and says "stops … pushes nothing". The test is `test_a_refused_push_after_a_dropped_refresh_says_the_fold_stops`.
3. When `whose` is empty and every owner was read, the removal warning gives the base-origin wording (`integrate.py:2461-2467`). The docs are updated, and the test is `test_a_file_the_base_added_then_deleted_is_said_to_come_from_the_base`.

## Findings

Correctness lens: I traced the two-attempt fold (`integrate.py:927-987`) case by case:
- base already in the line (`behind` False);
- the first read fails (`behind` None, then re-read at `:1028-1035`);
- the refresh is dropped inside `_refresh_line`;
- attempt B raises a plain `IntegrationError` (`on is None`);
- B leaves off a superset of what A leaves off, or the same set;
- a tree or line error in either attempt;
- the all-skipped `idle` path;
- the refused push.

I also checked these pieces:
- `tgt`/`(repo_spec, base)` keying of `refreshed` against `flow.py:2704-2734`.
- The `Rerun` copy and `adopt` isolation. `Rerun` defines no `__bool__`/`__len__`, so `rerun and rerun.copy()` always copies.
- The per-target `scope` that `_Kept.stopped` is pushed onto (`integrate.py:775`, `:933`).
- `_merge` resetting the tree before `_last_changed` reads it (`integrate.py:2772`).
- That the comprehension-scoped `known` in `flow.py:1418-1473` does not leak.
- The carry dry-run start being `auto`, so the plan line prints (`integrate.py:748-749`, `:755-757`).

I found no bug that this diff introduces.

Reuse and simplification lens. These are P3 nits only, none of them blocking, and neither needs a human:

- `template/src/pdca_harness/integrate.py:834`: inside the nested `passes`, the local `kept: list[tuple[str, str]]` (the wave's merged bundles) has the same name as the enclosing `kept = _Kept(...)` (`:928`) that the code right after the call uses. Python scoping keeps it correct, because `passes` assigns it and so it is a local. But in a 180-line block where both meanings sit within a screen of each other, the shared name is a trap for the next editor. Renaming one of them (for example `wave_kept`) would remove it. This is a nit; fix it only if the patch is touched again.
- `template/src/pdca_harness/integrate.py:888`: `conflicting[d.name]` is now recorded whether or not `clashes` was passed, because the old `clashes is not None` guard is gone. The change is correct and needed, since `_left_off` (`:1004-1020`) reads `on.conflicting` to name the bundle and its files. Its only consumer that writes to `clashes` is still gated at `:999`. I note it only so nobody "restores" the guard and silently breaks the (iv) warning's file list.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->

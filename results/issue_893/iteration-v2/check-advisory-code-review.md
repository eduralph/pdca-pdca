# Advisory code review — issue_893 (refresh a continued line onto the current base)

Scope: the production hunks in `integrate.py` and `flow.py` and the new or changed tests, read on the patched target. The four round-1 findings look fixed:
- The warning's last sentence now depends on `_in_line` on the tip that stands (`integrate.py:855-867`).
- `refreshed` is set from `behind and has` (`integrate.py:916-917`).
- Stderr from the attempt that is thrown away is buffered through `_say` / `_said_into` (`integrate.py:387-407`).
- Each of the refresh's own failure branches has a test (`test_flow_continued_line_refresh.py:480-506`), and the gone-branch duplicate is pinned (`:524-560`).

The gates are green: C4 is red before the fix and green after, and T3 passes.

I found no correctness bug that blocks this patch. Minor notes:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:861-867` with `:897-898`: the "refresh dropped" warning prints before the all-skipped `continue`. Take the case where `_refresh_line` drops the refresh (a conflict, a removal or a failed step), or attempt B raises, and then attempt A skips every bundle. The warning still says "This fold continues it from its tip on origin…", but the fold pushes nothing. The brief's case (4) says "Every bundle skipped in the standing attempt → nothing pushed, nothing reported, as today." One fix: move the warning after the all-skipped check, or make its last sentence say nothing is pushed in that case. This is narrow and only affects wording. No test covers it.
- `template/src/pdca_harness/integrate.py:760`: inside `passes()`, the #674 same-wave clash writes straight into the caller's `held_out`. It is not attempt-local the way `skip` / `keep` are. Today nothing breaks, because only the carry passes `refreshed`, and the carry never passes `held_out`. But if a later caller ever enabled both, the attempt that is thrown away could leave holds behind. The `refreshed` docstring (`integrate.py:~598-620`) could say that the two flags are not meant to be combined, or an assert could enforce it. This is an advisory note only.
- Reuse: `_last_changed` (`template/src/pdca_harness/integrate.py:1840-1843`) repeats the "cut point → `since` → first-parent `skip` set" steps from `_undone_paths` (`:1996-2005`). The same steps already appear a third time at `:2424-2427`. A small helper that returns `(cut, since, skip)` would keep the three in step. Optional; leaving it as is causes no bug.
- Simplification, optional: in the two-attempt block (`integrate.py:816-848`), `said = on_said` at `:826` is overwritten at `:835` on every path except "B stands with nothing left off". It would read more clearly if assigned only in that branch. This is cosmetic.

The test coverage looks solid. Each brief leg (i)-(x) has a test, and the failure-path tests check that the test double was actually hit (`assertTrue(hit)` / `broken.called`). That means they can fail.

<!-- pdca:leaf-complete -->

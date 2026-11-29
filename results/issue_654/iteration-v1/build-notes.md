# Build notes — issue 654, refresh a continued line onto the current base

Target: `eduralph/pdca-harness @ main`, base commit `05b52c9`. All `path:line` below are in the
patched worktree. The brief's own line numbers had drifted (for example it puts
`flow._carry_finished` at `flow.py:1425`; it is at `flow.py:1797` on this base), so I found the
code by symbol.

## What changed

- `template/src/pdca_harness/integrate.py:368` — `fold` takes `refresh: bool = False`.
- `integrate.py:645` — the refresh runs after the moved-line guard (`integrate.py` "start ==
  continue" block), after `checkout -B`, before any bundle merges, and only for a line not started
  fresh. It sets `start_ref` to the merge commit, so every #672 restart keeps it.
- `integrate.py:1641` `_refresh_line` — mirrors `_take_in_base`: signed-off merge on top, reset on
  a conflict or a would-be revert (`_undone_paths`). Instead of raising, it warns and returns None.
- `integrate.py:715` and `integrate.py:1688` `_refresh_cost` — see "One addition" below.
- `integrate.py:584` — the dry-run plan prints the base merge.
- `integrate.py:794` — one stderr line after the push saying the line was merged up.
- `integrate.py:700` — `conflicting` is now filled whether or not `clashes` is passed. The reader
  of it for `clashes` is still guarded by `clashes is not None`, so that path does not change.
- `template/src/pdca_harness/flow.py:1337`, `:1377` — `_fold_lines` passes `refresh` through.
- `flow.py:1925`, `:1883` — only the carry's fold and its dry-run turn it on. Wave folds do not.
- `flow.py:940` — the #655 hold text, as the brief specifies. It keeps the substring
  `delete {branch} on origin, then re-run`.
- `docs/07-crosscutting.md:812`, `:961`, `:968` — carry and #655 sections, plus two sentences
  (`:847`, `:941`) in the squash section that would otherwise have become false. See below.

Not touched, as the brief says: the carry `line` hint, and how lines are named. I also left the
`_runnable` squash-hold wording alone (`flow.py` "A re-run that finds the line on origin may
continue it…"): "may" is still true when a refresh is dropped, and #626 edits that code.

## Where I went beyond the brief — please check these at sign-off

**1. The brief named two existing tests to update. Twelve more needed it.**
Twelve cases in `template/tests/test_stack_squash_merge.py` (`ReissueCarry`) failed. They set up
"a line older than the merge" through a carry, and the carry now refreshes that line, so it is not
older any more. None of them found a production bug. Their subject, the squash hold's step for a
line that lacks the merge, now only happens when a refresh is dropped.

I did not change any of their assertions. I added one helper, `_refresh_dropped`
(`test_stack_squash_merge.py:1257`), that patches `integrate._refresh_line` to return None, called
from `_line_older_than_the_merge` and from the two cases that build their own older line. That
shows the carry "goes on exactly as today" when a refresh is dropped, because today's assertions
still hold. It is a mock of the code this change adds, so I also added two cases with no mock:

- `test_a_refresh_leaves_an_older_line_needing_only_the_drop` (`:1267`): the new real behaviour.
- `test_a_refresh_that_conflicts_leaves_the_line_older_and_it_is_named` (`:1286`): a real conflict.

Why not a real conflict in the shared helper: those tests' later steps delete the line and re-run,
which starts from main and merges R. A conflict between main and R would then skip R and hold D,
so up to 7 test tails (the `_delete(line…)` steps at `:1362` to `:1663`) would each need an extra
"update R's branch" step (5 lines each, up to 35 lines), against one 3-line helper plus 3 calls. The mock also uses `create=True`, so with production
reverted those tests still run and still pass instead of erroring.

**2. One addition the brief does not spell out: `_refresh_cost`.**
The brief drops a refresh when the base does not merge onto the line. It does not cover this case:
the base merges onto the line fine, but a finished bundle's branch not yet on the line then
conflicts with it, and that branch merges onto the line as found. Without handling, that bundle is
skipped and its dependents held, though they build today. That breaks "a dependent that builds
today still builds" and the design's "it adds no new holds". So when a bundle is skipped for a
conflict on the refreshed line, the fold tries it on the line as found (with the bundles merged
before it). If it merges there, the refresh goes, the fold starts again from the line as found, and
one warning names the bundle and files. A bundle that conflicts either way keeps the refresh and is
skipped as today. Cost: about 40 lines (`integrate.py:712-734`, `:1688-1707`). If the maintainer
prefers the simpler rule, removing those two blocks and `test_a_branch_only_the_refresh_…` is clean.

Known gap in it: it covers a textual conflict only. A #673 refusal (`_keep_merge`) that only
happens because of the refresh is not retried. From reading `_undone_paths` that needs a branch
whose non-own change puts a base-changed path back to its content at the cut point, which I could
not construct. The result would be that bundle held, named, which is safe but is a new hold.

**3. The hold test was split, because the brief's middle assertion ends the old test.**
`test_the_way_out_is_to_delete_the_line_then_re_run` built D in its middle step once D builds
there, so nothing is left for its delete step to do. I split it in two:
`test_the_way_out_is_to_re_run_and_the_carry_refreshes_the_line` (`test_flow_merged_prereq_on_line.py:317`)
and `test_when_the_refresh_conflicts_the_way_out_is_to_delete_the_line` (`:335`), which keeps the
delete path under test with a real conflict. In that second one W's branch must also be updated
from main, or the fresh line would conflict with W.

**4. A design line in the brief conflicts with its criterion.**
The brief's Design section says a failed refresh "holds the dependents that would build on it". The
Success criterion, Open questions and the plan-review note say it does not. I followed the
criterion: no hold for a failed refresh.

## Alternatives ruled out

- **Refresh in `flow._carry_finished` before the fold.** Rejected by the brief, and it would move
  the tip the fold's own guard checks, so the carry would need a second tip read and a second push.
- **Keep the refresh out of `start_ref`, and redo it on each #672 restart.** A second merge attempt
  per pass, plus a second chance of a warning, for no gain; setting `start_ref` is one line.
  `ends` is unaffected: what is reachable from the merge plus the base equals what is reachable
  from the old tip plus the base, apart from the merge commit itself.
- **Refresh after the bundles.** Would give a simpler conflict story, but the brief fixes the order.

## Known limits

- **A second refresh can over-refuse.** `_undone_paths` measures from the line's original cut
  point. If an earlier refresh took in a base commit, and the base later reverts that commit, the
  next refresh sees a path "back to its cut-point content" and refuses, naming it as folded work.
  It fails safe (one warning, line as found), and `_take_in_base` has the same limit today. Telling
  those apart needs a per-path `rev-list before --not base_ref` check (about 5 lines) that I did
  not add, because it would also change #623's judgement for the gone-branch path.
- A refresh pushed and then re-gated red stays on origin, as any carry fold's push does today. The
  carried ids are held, per leg (iii). The push comes before the re-gate in the existing order.
- Open stack PRs are untouched and lack the newest base until "Update branch", per the brief.

## The maintainer's open choices (from the brief)

A (merge-refresh) over B (a delete command) is the planner's reading, not the owner's. Refreshing
whenever a line is continued, rather than only when #655 would hold, is the brief's recommendation.
I built both as recommended. Both are for the maintainer to confirm.

## Refuting my own test

**(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` reverted the production hunks and ran all
three changed test files. Result: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
Red leg of the new file: 17 ran, 12 real assertion failures, no import failure. These include the
main case, `test_a_re_run_builds_the_dependent_on_the_line_brought_up_to_date`. The other two files
also went red: `test_flow_merged_prereq_on_line` 3 failures, `test_stack_squash_merge` 2 failures
(the two new no-mock cases).

I also broke the fix on purpose, eight ways, and ran the two refresh test files against each:

| Mutation | Caught by |
| --- | --- |
| No fallback when the refresh costs a bundle | `test_a_branch_only_the_refresh_conflicts_with_is_still_carried` |
| No revert check on the refresh | `test_a_base_that_would_undo_a_bundles_work_is_not_taken_in` |
| Wave folds refresh too | `test_a_fold_between_waves_does_not_refresh` |
| A #672 restart loses the refresh | `test_a_fold_that_starts_the_line_again_keeps_the_refresh` |
| Merge even when the line has the base | `test_a_line_that_already_has_the_base_gets_no_new_commit` |
| The carry does not refresh | 14 tests, including the main case |
| The dry-run prints no refresh | `test_a_dry_run_says_the_base_would_be_merged_into_the_line` |
| The moved-line guard is removed | `test_a_line_that_moved_after_the_carry_read_it_is_refused_not_refreshed` |

The wave-fold mutation got through at first: nothing tested that rule. I added
`test_a_fold_between_waves_does_not_refresh` and confirmed it catches it.

**(b) Production path? Yes.** The tests drive `flow._drive_and_act` and the real `integrate.fold`,
`_refresh_line` and `_refresh_cost` against real git. Stubbed, as in the test the brief cites: the
build and sign-off leaves, `flow._publish_bundle` (the fixture's real-git publish), `gh`, and in
the re-gate leg `gates.run_integration`. That re-gate stub goes red only if the new base commit is
really an ancestor of the worktree's HEAD. The one exception is `_refresh_dropped` in
`test_stack_squash_merge.py`, explained above, and it has no-mock cases beside it.

**(c) Fixture includes the fault? Yes.** The bare `origin` really holds the old line, and it is not
deleted. P's PR really merged into main after the line was cut. The conflict is a real add/add on
`issue_W.txt`, the revert is a real `git revert` of the merge on main, and the moved line is a real
push between the carry's read and the fold.

## Gates run

| Check | Result |
| --- | --- |
| `engine/scripts/run-verify.sh` | rc 0, C4 PASS |
| `engine/scripts/run-suite.sh` | root 51 tests OK; driver 2965 tests OK, 2 skipped |
| `engine/scripts/run-docs-check.sh` | docs lint clean; site render and link audit clean |
| `git diff --check` | clean |

The target has no formatter or pre-commit config (no `.pre-commit-config.yaml`; `CONTRIBUTING.md`
names none). I kept new lines to 100 columns, as `integrate.py` is. New lines in `flow.py` also fit;
its three longer lines (`:211`, `:3660`, `:3855`) were there already. The commit needs a DCO
sign-off (`git commit -s`, `AGENTS.md`), which the publish step makes.

## Housekeeping I should report

- A slip of mine: one early command included a stray `cat > /tmp/.x`, which left an empty file at
  `/tmp/.x`, outside the roots I was given. It holds nothing, and I did not delete it because
  cleanup belongs to the harness.
- My scratch scripts and logs are in `.cache/` in the worktree, which git ignores, so none are in
  the patch. Each mutation was restored by writing the original file back, and the patch was
  regenerated afterwards.
- A copy of the new test is at `results/issue_654/test_flow_continued_line_refresh.py`, as the
  prompt asked. The patch carries the real one at `template/tests/test_flow_continued_line_refresh.py`.
- The new test is left in the worktree as intent-to-add (`git add -N`), so `git diff` includes it.

No external dependency was missing. Nothing was pushed, and no PR was opened.

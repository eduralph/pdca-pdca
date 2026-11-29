# Build notes — issue 654, iteration 2: refresh a continued line onto the current base

Target: `eduralph/pdca-harness @ main`, base commit `05b52c9`. All `path:line` are in the patched
worktree. The brief's own line numbers have drifted (it puts `flow._carry_finished` at
`flow.py:1425`; it is at `flow.py:1804` here), so I found the code by symbol.

I started from the iteration 1 patch. I read its patch, notes and review files in `iteration-v1/`,
because the brief's carry-forward names them.

## What this round adds

**1. The revert check no longer counts the base's own change as the line's work.**
`template/src/pdca_harness/integrate.py:1916` (`_undone_paths`, explained at `:1857`). A path is
left out when both hold:

- no bundle of `owners` has a commit of its own among those that changed it, and
- no commit the line has "of its own" changed it, on any side of a merge. That set (`:1909`) is
  the line's first-parent chain plus what its merges brought, with the walk stopping at the
  base's first-parent chain. So a merge of the base stops the walk, and so does a branch's
  "Update branch" merge.

The check is shared, so this fixes both routes the reviewers named: the base merge (`_refresh_line`,
`_take_in_base`) and a branch merge (`_keep_merge`).

**2. A fast-forwarded PR stays protected.** `integrate.py:1906-1910`. If a bundle's PR was
fast-forwarded into the base, its commits are on the base's first-parent chain, so the filter alone
would let the base's revert remove them with no warning. Today's code refuses that, so this would
have been a regression. A bundle head found on that chain now does not stop the walk.

**3. The hold message and docs give a way out that works.** `flow.py:941-945`,
`docs/07-crosscutting.md:974-984`. It now says: if the carry warns that it dropped the merge, then for
a conflict update the conflicting PR's branch from the base and re-run; when no PR's branch can
clear it, delete the line and re-run. It keeps the substring `delete {branch} on origin, then re-run`,
so the shared `_held` helper and its four callers are unchanged.

**4. The warning prints only if the line still lacks the base.** `integrate.py:748`. My own test
found this one. Someone follows the advice and updates W's branch. On the re-run the line still holds
W's old head, so the merge of the base conflicts again, but W's updated branch then brings the base
in. Printing at that moment would tell them to do what they just did, and could push them into
deleting the line for nothing. So `_refresh_line` (`:1646`) returns the reason and `fold` prints it
once, after the bundles have merged. The wording also changed to "dropped the merge of X into Y".
The warnings now say what clears them: update the branch, or get the work back into the base.

**5. Small cleanup the code review asked for.** `_start_line` (`integrate.py:807`) replaces three copies
of the restart code. Iteration 1 added the third.

## Each carry-forward finding

| Finding | Fix | Test (`template/tests/test_flow_continued_line_refresh.py` unless named) |
| --- | --- | --- |
| A refresh causes a new hold on a later run (Q refused, E PLANNED) | item 1 | `:466` `test_a_branch_cut_after_the_bases_revert_is_still_carried` |
| Same, with this refresh dropped, so only `_keep_merge` judges it | item 1 | `:479` `test_a_branch_that_brings_the_bases_revert_is_carried_when_the_refresh_is_dropped` |
| The refresh stays dropped and #655 holds on every re-run | item 1 | `:451` `test_a_dependent_on_a_later_merge_builds_after_the_base_reverts_its_own_change` |
| Two refreshes with the base's revert between them | item 1 | `:437` `test_a_second_refresh_takes_in_the_bases_revert_of_its_own_change` |
| A branch updated from a newer base could be refused too (read, not run, by the reviewer) | item 1 | `:500` `test_a_branch_that_brought_the_base_in_is_not_the_lines_own_work_either` |
| The hold's fallback does not work alone for a conflict | item 3 | `test_flow_merged_prereq_on_line.py:366` (update alone clears it), `:380` (delete alone does not) |
| The hold covers only a conflict, not other drops | item 3 | `test_flow_merged_prereq_on_line.py:394` (a revert drop, then delete) |

The reviewer's unconfirmed `_keep_merge` route is real and **reproduces on today's main with no
refresh involved**. On the C4 red leg, `:500` errors with "merging issue_Q's branch origin/fix/Q would
remove folded work ... other.txt" from `_keep_merge`. The sizer asked exactly this, so see "Could be
split" below.

## Why not the reviewer's suggested fix

The code review suggested ignoring a path when `head` is None and
`rev-list <before> --not <base_ref> -- <path>` is empty. I ran it as a mutation, and it fails in both
directions:

- It lets through the main #623 case. In `test_a_base_that_would_undo_a_bundles_work_is_not_taken_in`
  the base reverts a merged PR, and the line was merged up with no warning. Once W's PR merges, W's
  commits are reachable from the base. `test_when_a_revert_drops_the_refresh_the_way_out_is_to_delete_the_line`
  failed too.
- It does not fix its own case. `test_a_second_refresh_takes_in_the_bases_revert_of_its_own_change`
  still warned "would remove folded work ... other.txt". The three branch-merge cases (`:466`, `:479`,
  `:500`) failed as well, since it only applies when `head` is None.

Reachability from the base cannot separate "the base's own change" from "a bundle's work the base also
merged". Who brought the commit to the line can.

Other things I tried or ruled out:

- **`--full-history` with merges listed (my first try).** Five tests stayed red. Git lists a merge
  that matches one parent but differs from the other, so the refresh merge counted as the line's own
  change. Fixed by `--no-merges`, plus the plain history listing (`touched`), which still catches a
  real content merge on the line.
- **Plain history listing only.** Fails `:609`: when a bundle makes the same change as the base, git
  follows the base's side past the bundle's commit, so the base's revert would remove the bundle's
  change unnoticed. Cost of the extra listing: one `git rev-list` per path that would be undone.
- **"No bundle named" alone.** Fails `:609` and `:627`: work no known bundle brought, which came in
  through a branch, would be lost.
- **"Nothing brought by the line's merges" alone.** Fails `:573`: Z's PR merged and reached the line
  only through the base. It is Z's work, so its revert must still be refused.
- **Comparing against `git merge-base <line> <base>` instead of the cut point.** Not run. After W's
  PR merges, W's head is that merge base, so W's change no longer shows as the line's and #623 misses
  it.
- **Finding base merges by commit message** (`pdca-integrate: origin/main (…`). Rejected:
  `_cut_point` is documented as "decided by commit, never by message" (`integrate.py:1767`), and a
  base merge made by hand would not match.
- **Merging the bundles first and the base last.** That would avoid the repeat conflict in item 4,
  but the brief fixes the order: base, then bundles, then one push.
- **Writing the fast-forward case off as a limit.** I first did this in a docstring, on the grounds
  that stack mode expects merge commits. The fix costs 4 lines of code and 16 of test, and the
  failure was silent loss of a bundle's work, so I fixed it instead.

## Please check these at sign-off

1. **The hold text differs from the brief's wording.** The brief gives "if that merge conflicts,
   delete {branch} on origin, then re-run". The carry-forward asks for the branch update and for
   covering every drop, so I followed the carry-forward. The required substring is kept.
2. **Item 1 changes behaviour outside the refresh.** It also applies to `_take_in_base` and to
   `_keep_merge` in in-run folds. Those were wrong in the same way, but a maintainer may want to know
   the check got narrower everywhere: a change the line has only from the base is no longer protected
   from a revert on the base. That matches how a line started fresh from the base behaves.
3. **`_refresh_cost` is unchanged, and the adversary's finding on it stands.** It is deferred to you, so
   I did not re-decide it. Batch W, Q, D, where D needs W and merged P, has no edge to Q, and main
   conflicts only with Q: the refresh is dropped, D is held by #655, and the line stays stale. The patch
   protects Q and pays with D. The options are to keep this rule, apply it only when a bundle being
   driven needs the conflicting branch, or remove it. Removing it means deleting the block at
   `integrate.py:712-732`, `_refresh_cost` at `:1694`, and
   `test_a_branch_only_the_refresh_conflicts_with_is_still_carried` (`:315`). Q's own dependents would
   then be held, which breaks "a dependent that builds today still builds".
4. **A over B, and refreshing on every continued line,** are still the planner's reading, for the
   maintainer to confirm, as the brief says.
5. **Still from iteration 1:** the twelve squash tests use the `_refresh_dropped` mock
   (`test_stack_squash_merge.py:1257`, now returning `(None, "")`), with two no-mock cases beside it
   at `:1268` and `:1287`. The old way-out test is split, and the second piece is now three tests.
6. **Live GitHub was not exercised.** The tests use real git with `gh` stubbed. The stack-mode live
   check (`tools/live/stack_mode_live.py`) has to be started by a human, per `CONTRIBUTING.md`.

**Could be split.** The sizer asked whether the `_undone_paths` correction could ship first, and said
it could only if it reproduces on today's main. It does. A preparatory PR would be the
`_undone_paths` hunks (`integrate.py:1857-1924`) with `:500` and `:627`, which run with no refresh. The
other guards (`:542`, `:573`, `:592`, `:609`) go through the refresh, so they would stay here or be
rewritten on `_take_in_base`. The existing #623 and #673 tests (`test_integrate_stack_bases.py`,
`test_integrate_revert_via_branch.py`) are unchanged and still pass. I kept it in this slice because
the carry-forward asks for it here.

## Known limits

- **A prerequisite finished after a refresh can conflict with what the line took in.** Q is cut before
  main's change and finishes after the line took that change in. Q conflicts with the line, so Q and
  its dependents are held, where a line that never refreshed would carry Q. This is a real exception
  to "adds no new holds". It cannot be avoided without rewriting the line, Q's PR conflicts with main
  anyway, and Q's own line says to update its branch from the base. Pinned at `:521`, and the docs
  say so at `docs/07-crosscutting.md:823-825`.
- **A refusal too many, in two rare cases.** A bundle that touched a path and left it unchanged still
  counts as having changed it. And with a fast-forwarded bundle, base commits below its head count as
  the line's. Either way one warning names the path and the line stays as found.
- **`_refresh_cost` tests only for a textual conflict** (a smaller code review item, not in the
  carry-forward). A bundle that merges cleanly on the line as found but is refused there for removing
  work still counts as a cost, so the refresh is lost for nothing. It needs a branch that both
  conflicts with the base and carries a revert, so I left it.
- **A bundle unknown to the fold, fast-forwarded and then reverted, is not protected.** This needs
  a direct caller with no batch, since the flow always passes the batch. A bundle whose branch is gone
  and whose head `gh` cannot read at that moment is also not named.
- **A refresh pushed and then re-gated red stays on origin,** as any carry fold's push does today. The
  carried ids are held, per leg (iii).

## Refuting my own test

**(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` reverted the production hunks and ran all
three changed test files: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Red leg:
`test_flow_continued_line_refresh` 28 ran, 21 failures and 1 error; `test_flow_merged_prereq_on_line`
12 ran, 5 failures; `test_stack_squash_merge` 119 ran, 2 failures. None is an import failure. The
error is the real `IntegrationError` from `_keep_merge` described above.

The 6 cases green in both legs guard things that must not change: no refresh between waves, a foreign
commit still holds, a current line gets no commit, a moved line is refused, no clean id means no fold,
and work no known bundle brought stays protected.

Separately, the new cases ran against iteration 1's production code and went red for the reported
reasons: Q refused and E skipped, E held by #655, "would remove folded work ... other.txt".

I also broke the fix on purpose, one way at a time, through the same wrapper:

| Mutation | Caught by |
| --- | --- |
| No filter (iteration 1) | `:437`, `:451`, `:466`, `:479`, `:500` |
| The reviewer's suggested filter | `test_a_base_that_would_undo_a_bundles_work_is_not_taken_in`, `test_when_a_revert_drops_…`, and four others |
| Dismiss whenever no bundle is named | `:609`, `:627` |
| Ignore whether a bundle owns the commit | `:573` |
| Plain history listing only | `:609` |
| Merges counted in the full listing | `:437`, `:451`, `:466`, `:479`, `:500` |
| A fast-forwarded head stops the walk | `:592` |
| Warn on every drop | `:315`, `test_flow_merged_prereq_on_line.py:366` |
| Never warn | 13 tests, including `:251` and `:542` |
| The old hold text | `:275`, `test_flow_merged_prereq_on_line.py:366`, `:380`, `:394` |

Iteration 1's eight mutations were not repeated. Their tests are all still in the patch and green.

**(b) Production path? Yes.** The tests drive `flow._drive_and_act` and the real `integrate.fold`,
`_refresh_line`, `_undone_paths`, `_keep_merge` and `_refresh_cost` against real git. Two of the new
cases (`:500`, `:627`) call `integrate.fold` directly, also on real git. Stubbed, as in the test the
brief cites: the build and sign-off leaves, `flow._publish_bundle` (the fixture's real-git publish),
`gh`, and in the re-gate leg `gates.run_integration`. The exception is `_refresh_dropped` in
`test_stack_squash_merge.py`, with its no-mock cases beside it.

**(c) Fixture includes the fault? Yes.** The bare `origin` really holds the line, not deleted. Each
second-refresh case really takes the base in once through a full run, then has `main` really revert with
`git revert`, or really fast-forwarded by `update-ref`. Conflicts are real add/add conflicts. The way-out
tests really update the branch (`git merge -X ours origin/main`, as "Update branch" with a resolved
conflict) or really delete the line on origin.

## Gates run

| Check | Result |
| --- | --- |
| `engine/scripts/run-verify.sh` | rc 0, C4 PASS |
| `engine/scripts/run-suite.sh` | root 51 tests OK; driver 2978 tests OK, 2 skipped |
| `engine/scripts/run-docs-check.sh` | docs lint clean; site render and link audit clean |
| `engine/scripts/run-host-ci.sh` (from the worktree, as the gate runs it) | rc 0, docs lint clean; site render and link audit clean |
| `engine/scripts/run-prod-path.py` | 1 added driver-suite test imports `pdca_harness` |
| `git diff --check` | clean |

The target has no formatter or pre-commit config (no `.pre-commit-config.yaml`; `CONTRIBUTING.md` names
none). New lines in `integrate.py` and the test files fit 100 columns, as those files do. The commit
needs a DCO sign-off (`git commit -s`, `AGENTS.md`), which the publish step makes.

## Housekeeping I should report

- **A slip of mine:** one background command included a stray `rm -f /dev/null`. It failed harmlessly
  because I am not root (`/dev/null` is intact, checked with `ls -la`), and it is not part of any gate
  or the patch. No `rm`-style command was needed there, and I should not have typed it.
- My scratch scripts and logs are in `.cache/` in the worktree, which git ignores, so none are in the
  patch. Each mutation was restored by writing the original files back, and the patch was regenerated
  and compared with the tree afterwards.
- A copy of the new test is at `results/issue_654/test_flow_continued_line_refresh.py`, as the prompt
  asked. The patch carries the real one at `template/tests/test_flow_continued_line_refresh.py`. The
  worktree holds it as intent-to-add (`git add -N`), so `git diff` includes it.

No external dependency was missing. Nothing was pushed, and no PR was opened.

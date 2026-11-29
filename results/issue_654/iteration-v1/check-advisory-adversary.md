# Adversarial review: issue 654 (refresh a continued line onto the current base)

**Verdict: the evidence holds, but the fix is refuted on three concrete cases.** I reproduced each one through the real `flow._drive_and_act` on the `StackFoldGit` fixture. The first two share one cause. The third needs a maintainer decision.

## Refutations

- NEEDS-HUMAN [impl] — **A refresh causes a new hold on a later run.** `template/src/pdca_harness/integrate.py:1859` treats every path changed between the cut point (where the line left the base) and the line tip as the line's own work. After a refresh, that includes the base's own changes that the merge brought in. Failing case:
  1. The line is refreshed and takes in a stranger's `other.txt` from main.
  2. Main reverts that commit.
  3. Finished bundle Q is cut from main after the revert.
  4. On the re-run, `_keep_merge` (`integrate.py:1444`) refuses Q: "would remove folded work ... other.txt". Q is not carried and its dependent E stays PLANNED.

  The same story on the pre-fix source ends with E COMPLETE and Q carried. This breaks "it adds no new holds" (`brief.md:52`), "A dependent that builds today … still builds" (`brief.md:10`) and "Nothing is held for that alone" (`docs/07-crosscutting.md:819`). `_refresh_cost` (`integrate.py:1688`) can't catch it, because this refusal isn't a `_Conflict`. A likely fix is to stop counting a path as line work when only base commits on the line changed it. Add a test that refreshes twice; none does today.

- NEEDS-HUMAN [impl] — **The refresh then stays dropped, and #655 holds the dependent on every re-run.** This has the same cause, reached through `integrate.py:1663`. After the same revert, every later refresh warns "would remove folded work ... other.txt", though no bundle touched that file. That warning repeats until main restores the file or someone deletes the line. Failing case: P then merges into main, and E has `Depends on (merged): P`. Runs 2 and 3 both end with E PLANNED and the tip unchanged, each printing the #655 hold.

  The hold says "re-run with the same ids and the carry merges main into {line}" (`template/src/pdca_harness/flow.py:940`), which that same run has just shown to be false. Its only way out is "if that merge conflicts" (`flow.py:941`), and nothing conflicted, so an operator following the text can loop. `docs/07-crosscutting.md:970-972` has the same gap. The wording also misses a genuine #623 revert drop and a `_refresh_cost` drop. It should cover any dropped refresh, not only a conflict.

- NEEDS-HUMAN [human] — **`_refresh_cost` adds a drop reason the brief doesn't allow, and it blocks the main case.** The criterion (`brief.md:10`) allows a drop only when the base doesn't merge cleanly onto the line, or would undo bundle work. `integrate.py:715-721` also drops it when the base merges cleanly but conflicts with any finished bundle's branch. Failing case: batch W, Q, D, where D needs W and merged P and has no edge to Q, and main changes `q.txt` so that only Q conflicts. D is held by #655 and the line stays stale.

  With `_refresh_cost` patched to return None, the same run keeps the refresh, reports Q as not carried with "holding no bundle", and D is COMPLETE. So an unrelated open PR that needs "Update branch" switches the feature off for the whole line. The patch protects Q and pays with D. `test_a_branch_only_the_refresh_conflicts_with_is_still_carried` covers only a D that depends on Q, so this trade-off is never tested. A maintainer should choose: keep this rule, apply it only when a drive-set bundle needs the conflicting branch, or accept it and document it.

## Claims I think are unwarranted

- `brief.md:52`, "Because a failed refresh falls back to today's behaviour, it adds no new holds": false after an earlier successful refresh, because the line as found is no longer today's line (first finding at `integrate.py:1859`). `check-gates.json` has no T5 reviewer verdict to challenge, and the passing gates do not cover this: no test in the suite takes a line through a second refresh with a revert between.

## Tried and could not refute

- **Red to green (`check-gates.json` C4):** re-run at the target. `test_flow_continued_line_refresh` and `test_flow_merged_prereq_on_line` give 27 passes with the fix and 15 failures with `template/src` taken from `HEAD`. `test_stack_squash_merge` was not re-run; the frozen log `gate-logs/C4-verify.log` shows 2 failures without the fix and all 119 passing with it. The failures I re-ran are assertion failures, not import errors.
- **Production path (C5):** the new tests go through `flow._drive_and_act` and the real `integrate.fold` against real git. Only the build leaf, publish, draft texts and `gh` are stubbed. The 5 of 17 new tests that pass in both legs are guards for things that must not change (no new commit, no refresh between waves, foreign commit), which is reasonable.
- **Mocked refresh:** `_refresh_dropped` (`template/tests/test_stack_squash_merge.py:1257`) replaces `_refresh_line` in the older-line tests, so those tests do not exercise it. The real path is covered by the two new tests beside it, so this hides no defect I could find.
- **Read through the code, not run:**
  - Restart state after a cost drop (`integrate.py:721-733`), including `ends`, `skipped`, `holds` and `conflicting`.
  - `_trial` restoring the tree.
  - All bundles skipped after a refresh, which pushes nothing (`integrate.py:777`).
  - `foreign_commit` on a refreshed line, where base commits are accounted for and the merge is ignored.
  - The no-force push and the moved-tip guard running before the refresh.
- **Red re-gate after a refresh:** the refreshed line stays on origin and later runs stay red until the base is fixed. The brief asks for this (leg iii), so it is not a defect.

<!-- pdca:leaf-complete -->

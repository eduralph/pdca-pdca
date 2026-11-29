- **Slug:** squash-hold-not-checked-step-for-conflicts-seam
- **Kind:** bug
- **Tracker:** eduralph/pdca-harness#911, sub-issue of #861 (shape 1 of the parent brief; follow-up to #626)
- **Defect:** In stack mode, when an out-of-batch prerequisite P was squash- or
  rebase-merged and its publish record never counts as merged, `_runnable` tells the
  dependent D to drop the edge to P. It gives the "this run did not check that line …
  delete it if it is there" step only when D is also held for something else:
  `flow.py:915` (`elif (unjudged and unmet) or carryable:`) on `origin/main` 43b112c.
  `unjudged` is set at `flow.py:873` (the `else` of the `:865` test) both when D's line
  has no recorded tip and when D is not on the line at all, so `unmet` is standing in for
  "D is on a line". When D's only other tie is a `Conflicts with` edge to a finished id
  that is named in the run, that edge keeps D on the run's line (`_closure_members`,
  `flow.py:1150-1152`), and the re-run continues the older line. D's line then reads
  only "drop issue_P from issue_D's brief, then re-run". After following it, D reaches
  COMPLETE on a tip without P's merge commit, with no warning, because once the edge is
  dropped nothing checks that line for the merge (`integrate.py:1489-1496`, the
  `DROP_PREREQ` comment). Reproduced at Plan on `main` 43b112c.
- **Success criterion:** On the `StackFoldGit` real-git fixture (class at
  `template/tests/test_integrate_stack_bases.py:126`; `test_stack_squash_merge.py`
  loads that module as `sb` and uses `sb.StackFoldGit()`, `:76`), `gh` stubbed, driven
  through `flow._drive_and_act` as the existing `ReissueCarry` cases drive it, stack mode.
  "Following every printed step" means: drop from each named brief every edge the run asks
  to drop, delete on origin every line the run names to delete (skipping one that is not
  there), re-run the batch the run prescribes.
  (a) R finished in an earlier run (`_finished("R")`, as `_line_older_than_the_merge`,
  `:1257`, makes it) and named in this run, so D's `Conflicts with: R` is a seam at
  `flow.py:1150-1152` (an R that is an ordinary in-batch bundle takes the `:1153-1156`
  path instead and does not exercise the defect). An older line of batch `R, D` on origin
  holds R. P is out of batch, has a never-counting record, and is squash-merged. D has
  `Depends on: P` and `Conflicts with: R`. The carry's fold fails (mocked, as
  `test_a_fold_that_failed_leaves_the_line_not_checked`, `test_stack_squash_merge.py:1501`,
  does). D is not built, and D's hold line names the run's line for batch `R, D`, says
  this run did not check it, and says to delete it on origin if it is there. Following
  every printed step (drop P from D's brief, delete the named line, re-run `R, D`), D
  reaches COMPLETE on a tip that has P's merge commit.
  Why D is on the line in leg (a) even though the fold fails: R is in `finished`
  (`_finished_named`, `flow.py:3270`), a list built once before the carry; `_carry_finished`
  only reads it (no remove/pop), and each wave passes it to `_base_plans` (`:3315`), which
  builds the conflict map from `[*bundles, *finished]` (`:1174`). So D's plan is the
  `:1150-1152` seam string and D is in `on_line` (`:3317`). The failed fold sets no
  `integ[tgt]` (the `except` at `:1917-1921`; it is set only at `:1938`), so `lines` has no entry for the target and `:865` falls to
  `unjudged = True`. The new leg should assert D's hold line, not internal state; the red
  run at Plan already showed the drop-only line for this D.
  (a2) Control, unchanged: a D with no edge that keeps it on a line, held for nothing
  else, is told only to drop the edge
  (`test_a_bundle_held_for_nothing_else_is_not_told_the_line_was_not_checked`, `:1635`,
  stays green; it calls `_runnable` via `_judge` with no `lines` and `on_line` None).
  (a3) Control, unchanged: a D kept off the line THIS run because a prerequisite it names
  was not built, which the re-run will build with it, still gets the not-checked step
  through today's `unjudged and unmet` path
  (`test_a_prerequisite_left_unbuilt_keeps_d_off_the_line_only_this_run`, `:1529-1545`,
  asserts it at `:1539` and stays green).
  (d) The rest of `test_stack_squash_merge.py` and `test_flow_*` stay green. Any existing
  assertion the change deliberately replaces is updated, not deleted, and listed in
  build-notes with why.
  (e1) `docs/07-crosscutting.md:935-941` no longer says the not-checked step comes only
  "because it is held for something else too". It says the step goes to a dependent that
  is on the run's line (by any seam) whenever that line was not checked. Judged by the
  reviewer, not C4.
- **Invariant to restore:** A dependent that this run puts on a line (or that a re-run may
  put on a line because it is held for a prerequisite this run left unbuilt, as today), and that is asked to
  drop an edge to a squash-merged prerequisite whose record never counts, is told to
  delete that line on origin if it is there whenever the run did not check the line for
  the merge, whether or not it is held for anything else. "The line was not checked" (no
  recorded tip, fold failed, untrusted line, red re-gate) is a separate fact from "D is
  not on the line" and is no longer read from the same flag. Source: `integrate.py:1489-1499`
  (`DROP_PREREQ`) and `docs/07-crosscutting.md:835-838`.
- **Repo + branch target:** eduralph/pdca-harness @ main   (main only: #626's code,
  ae429de, is not on `release/0.59`; checked with `git merge-base --is-ancestor`; INTEGRATION §2)
- **Repro instruction:** `cd template && PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge`
  on `origin/main`. Copy `test_a_fold_that_failed_leaves_the_line_not_checked` (`:1501`)
  with D's brief `- **Depends on:** P` and `- **Conflicts with:** R` (not
  `Depends on: R, P`). After the run D's line has no delete step. Drop P, re-run `R, D`:
  D is COMPLETE and `fx._ancestor(oid, seen["issue_D"][1])` is False.
- **Falsifiability:** C4 (`engine/scripts/run-verify.sh`) runs
  `template/tests/test_stack_squash_merge.py` from `template/` with `PYTHONPATH=src`
  against a clean worktree of the base, reverting only production hunks. Leg (a) went red
  at Plan on `origin/main` 43b112c (no delete step; after following it, `tip has merge: False`).
- **Scope:** `_runnable`'s stack-mode squash hold branch
  in `template/src/pdca_harness/flow.py` (`:865-873` and `:901-925`): split `unjudged` into
  "line has no recorded tip / not checked" vs "D not on the line"; ADD a path that gives the
  not-checked delete step when D is on a line now (this run's `on_line`, `flow.py:3317`,
  passed in at `:3336`; or `on_line` None with a line for the target in `lines`) and that
  line was not judged, with no `unmet` gate. This is OR'd onto today's condition at `:915`,
  not swapped in for it: `(unjudged and unmet) or carryable` keeps giving the step where it
  does today (leg a3), so no D that gets the step today loses it. The line named is the one today's code names
  (`integrate.integration_branch(cfg, base, asked | set(carryable))`, `flow.py:916`). When
  D's hold also offers ids to name (`carryable` non-empty), keep today's naming at `:916` /
  `:922-925` unchanged: which lines to name for the "name O" and "wait" re-runs is
  #912's. Leg (a) has no `carryable`.
  Plus the `docs/07-crosscutting.md:935-941` sentence. / Out of scope (#912 of this
  split): WHICH line is named, i.e. any shared "batch minus re-issued ids plus named ids"
  computation; the carry (`_carry_finished`) and fold-stop (`integrate._gone_branch`) line
  names; two-target and multi-site batches; the "edge to an id the re-run adds" part of the
  forecast; the docs text at `docs/07-crosscutting.md:832-841`. Also out of scope, as in the
  parent: the root-cause option (recording dropped prerequisites), checking a dependent's
  branch was updated, merge mode, any change to when a dependent is held or built.
- **Cases:** Record counts → no drop, no line (as today, `:1449`, `:1162`). Never counts,
  D on a line, line not judged → not-checked step whether or not D is held for anything
  else (leg a). Never counts, D off the line this run because a prerequisite it names was
  left unbuilt, line not judged, `unmet` set → not-checked step, as today (leg a3, `:1529`).
  Never counts, D on its own base or the real base, held for nothing else → drop step only
  (leg a2, `:1635`, `:1689`). Never counts, line judged lacking → names the line with its tip, as
  today (`:1286-1300`), unchanged here. Line judged having the merge → no delete step
  (`:1642-1688`). Dry run (stub publisher) → asks no host, as today (`:1245`). Merge mode
  → unchanged (`:1237`). `on_line` None and no line for the target in `lines` → D is on no
  line this run: drop step only (that is the a2 control's state, not an "unknown" one).
  Naming a line that does not exist is acceptable; naming none when one may exist is the
  defect.
- **External dependencies:** none
- **Prior-art check (triage cycles):** Merged history by path on `origin/main` 43b112c (`git -C ../pdca-harness log --oneline origin/main -- template/src/pdca_harness/flow.py template/src/pdca_harness/integrate.py template/tests/test_stack_squash_merge.py docs/07-crosscutting.md`): nothing since ae429de (#626, which introduced these messages) and cb632fc (#839, merge mode) changes the line naming; `origin/main` has not moved since the parent's Plan. Open PRs on these paths: #907 (`flow.py` carry, `docs/07`) and #906 (`docs/07`), neither touches line naming. Closed-unmerged PRs on these paths (649, 648, 639, 638, 600, 599, 598) are earlier forms of features since merged; none names re-issue lines. The parent's four attempts (`/home/eddie/pdca/pdca-pdca/results/issue_861/iteration-v1..v4/`) are prior art for this slice: not merged, sent back to Plan as oversized.
- **Supersedes:** none
- **Surfaces:** data
- **Test file:** `template/tests/test_stack_squash_merge.py` (append cases; import only
  modules, never a symbol the change adds, so with production reverted the cases load,
  run and fail on their assertions). Helpers to reuse: `_line_older_than_the_merge`
  (`:1257`), `_assert_told_line_not_checked` (`:1459`).
- **Citations expected:** path:line on `origin/main` for every change.
- **Difficulty:** medium
- **Conflicts with:** 865
- **Ordering note:** `Conflicts with: 865` because 865 also edits `_runnable`'s hold lines
  (`flow.py:882-925`) and `docs/07-crosscutting.md`, so they must not build on the same base.
  #912 builds on this child's accepted result. Open PRs #907 and #906 touch
  `flow.py` / `docs/07-crosscutting.md` and may need a rebase at merge.
- **Disposition hint:** likely-fix

Plan-review response: Findings 2-4 are addressed in the brief: the new on-line path is OR'd onto today's `(unjudged and unmet) or carryable` with a new control leg (a3, `:1529`); the fail-closed clause is replaced by the exact `on_line` None / no-line state (drop step only, the a2 control); and leg (a)'s reliance on R staying in `finished` is now cited (`flow.py:3270`, `:3315`, `:1174`, fold failure at `:1917-1921`). Finding 1 (tracker record missing) stands as is: #911 is a split child of #861 (`split-lineage.json`), and the thread it was planned from is the parent's `results/issue_861/notes.json`; `Conflicts with: 865` resolves to the planned bundle `results/issue_865/`. Finding 5 raised no defect.

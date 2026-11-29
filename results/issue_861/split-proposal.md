<!-- pdca:split-proposal v1 -->
# Split proposal — issue 861

<!-- Each child is a COMPLETE brief, not a sketch. A filled Slug alone makes `state.state`
     classify the materialised file as PLANNED, so `pdca flow` skips Plan and sends it
     straight to Do — a child missing `Repo + branch target` then builds successfully and
     has nowhere to publish. Fill every field. -->

<!-- Delimiters are HTML comments, not headings, DELIBERATELY: each child body is a full
     draft brief and may contain arbitrary headings and fenced code blocks, so anything
     that could also appear inside a child cannot be its boundary. `pdca split --accept`
     parses these markers; keep them exactly as written. -->

## Why this slice is oversized

Issue 861 bundles two different faults in the stack-mode squash/rebase-merge recovery
advice. They meet in the same message, but each one can be broken and fixed on its own.

1. **Whether the "not checked, delete this line" step is printed at all (shape 1).**
   `flow.py:915` gives that step only when D is also held for something else
   (`unmet`), and `unjudged` (`flow.py:865-873`) means both "the line has no recorded
   tip" and "D is not on the line". A D kept on the run's line only by a
   `Conflicts with` edge to a finished id therefore gets "drop the edge, re-run" with no
   delete step, and the re-run builds it to COMPLETE on the old line without P's merge.
   The fix is about *who gets the step*. The line it names can stay the one today's code
   names (`flow.py:916`). In shape 1 that name is already correct: the batch is `R, D`
   and nothing is re-issued without or added.

2. **Which line the step names (shapes 2 and 3).** The carry (`_carry_finished`), the
   `_runnable` hold (`flow.py:916`, `:923`) and the fold stop (`integrate._gone_branch`)
   each work out "the line of the re-run" on their own, from different id sets. None of
   them uses "the batch, minus every id any message re-issues without, on every target,
   plus every id the operator is told to name". The fix is one shared computation beside
   `integrate.reissue_line`, used by all three sites, plus the docs text that says what
   the steps cover.

Shapes 2 and 3 stay together on purpose. They are the same computation, and a split
between them would let two sites disagree, which is the defect itself. The
iteration-4 regression (the `_gone_branch` record write that outlives a lost skip
message) belongs to the shared record, so it goes with child 2.

Four build attempts (v1–v4) each found a new interaction between sites. That argues for
cutting the surface smaller, and the human chose this seam at Plan on 2026-11-09
(brief, "Ordering note" and "Plan decisions"). This proposal writes that seam out. It does
not redraw it.

**Where the two meet.** Iteration 2 found that a "name O … or wait" hold printed earlier
changes which line D's not-checked step should name. Child 1 avoids that by naming the
run's current line, the same expression as `flow.py:916` today. The "wait" and "name O"
re-runs, and any id the re-run adds, belong to child 2. Child 1 is the "whether" half and
child 2 is the "which" half. Child 1 alone fixes shape 1 end to end. Shapes 2 and 3 stay
broken until child 2 lands, as they are on `main` today.

**Caveat.** Child 2 is still a large slice (three sites, two modules, docs, a big pinned
test module). The convergence report may still call it oversized. It cannot be cut
further without separating sites that must agree, so the proposal accepts that.

## Wave sketch

Two waves, no parallel lanes:

- **Wave 0: child-1.** Builds on `origin/main`.
- **Wave 1: child-2** (`Depends on: child-1`). Builds on the folded line holding
  child-1's accepted result.

Why they stack rather than run side by side: both rewrite the same lines,
`_runnable`'s stack-mode squash hold branch (`flow.py:901-925`, and the `unjudged`
setup at `:865-873`), and the same `docs/07-crosscutting.md` paragraph (`:935-941`).
Child 2 also needs child 1's result. Its shared computation replaces the line name that
child 1's new step prints, and its forecast extends child 1's "D is on a line" test with
"or D has an edge to an id the re-run adds". Building child 2 on a base without child 1
would mean writing the same branch twice and resolving it at fold. A `Conflicts with`
alone would keep them apart but in no set order, and the order matters here, so the
field is `Depends on`.

**Outside this proposal: #865.** The parent declares `Conflicts with: 865`. Both
children inherit it, because both edit `_runnable`'s hold lines and
`docs/07-crosscutting.md`, which 865 also edits. The ordering fields below can only name
sibling labels (`split._validate_ordering` refuses a tracker id there). So after
`pdca-pdca split 861 --accept`, the human adds `- **Conflicts with:** 865` by hand to
each child's materialised brief, next to `Depends on: <child-1 id>` in child 2's. Each
child body repeats this under "Ordering note". If 865 is built first, each child's
verify base is `$PDCA_VERIFY_BASE`, the folded line holding 865. 865 does not change
these code paths' outcomes for records with no digest, which is what this fixture writes.

<!-- pdca:child child-1 -->
- **Slug:** squash-hold-not-checked-step-for-conflicts-seam
- **Kind:** bug
- **Tracker:** sub-issue of eduralph/pdca-harness#861 (shape 1 of the parent brief; follow-up to #626)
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
  (a2) Control, unchanged: a D with no edge that keeps it on a line, held for nothing
  else, is told only to drop the edge
  (`test_a_bundle_held_for_nothing_else_is_not_told_the_line_was_not_checked`, `:1635`,
  stays green).
  (d) The rest of `test_stack_squash_merge.py` and `test_flow_*` stay green. Any existing
  assertion the change deliberately replaces is updated, not deleted, and listed in
  build-notes with why.
  (e1) `docs/07-crosscutting.md:935-941` no longer says the not-checked step comes only
  "because it is held for something else too". It says the step goes to a dependent that
  is on the run's line (by any seam) whenever that line was not checked. Judged by the
  reviewer, not C4.
- **Invariant to restore:** A dependent that this run puts on a line, and that is asked to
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
  "line has no recorded tip / not checked" vs "D not on the line"; give the not-checked
  delete step when D is on a line now (this run's `on_line`, `flow.py:3317`, passed in at
  `:3336`; or `on_line` None with a line for the target in `lines`) and that line was not
  judged, with no `unmet` gate. The line named is the one today's code names
  (`integrate.integration_branch(cfg, base, asked | set(carryable))`, `flow.py:916`). When
  D's hold also offers ids to name (`carryable` non-empty), keep today's naming at `:916` /
  `:922-925` unchanged: which lines to name for the "name O" and "wait" re-runs is
  child-2's. Leg (a) has no `carryable`.
  Plus the `docs/07-crosscutting.md:935-941` sentence. / Out of scope (child-2 of this
  split): WHICH line is named, i.e. any shared "batch minus re-issued ids plus named ids"
  computation; the carry (`_carry_finished`) and fold-stop (`integrate._gone_branch`) line
  names; two-target and multi-site batches; the "edge to an id the re-run adds" part of the
  forecast; the docs text at `docs/07-crosscutting.md:832-841`. Also out of scope, as in the
  parent: the root-cause option (recording dropped prerequisites), checking a dependent's
  branch was updated, merge mode, any change to when a dependent is held or built.
- **Cases:** Record counts → no drop, no line (as today, `:1449`, `:1162`). Never counts,
  D on a line, line not judged → not-checked step whether or not D is held for anything
  else (leg a). Never counts, D on its own base or the real base → drop step only (leg a2,
  `:1635`, `:1689`). Never counts, line judged lacking → names the line with its tip, as
  today (`:1286-1300`), unchanged here. Line judged having the merge → no delete step
  (`:1642-1688`). Dry run (stub publisher) → asks no host, as today (`:1245`). Merge mode
  → unchanged (`:1237`). Fail-closed: when the run cannot tell whether D is on the line,
  give the step. Naming a line that does not exist is acceptable; naming none when one may
  exist is the defect.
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
- **Ordering note:** After `split --accept`, add `- **Conflicts with:** 865` to this
  brief by hand (865 edits `_runnable`'s hold lines, `:882-925`, and
  `docs/07-crosscutting.md`; the split's ordering fields cannot name a tracker id).
  Sibling child-2 builds on this child's accepted result. Open PRs #907 and #906 touch
  `flow.py` / `docs/07-crosscutting.md` and may need a rebase at merge.
- **Disposition hint:** likely-fix
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
- **Slug:** squash-recovery-names-the-rerun-line
- **Kind:** bug
- **Tracker:** sub-issue of eduralph/pdca-harness#861 (shapes 2 and 3 of the parent
  brief, plus the iteration-4 adversary regression; follow-up to #626)
- **Defect:** In stack mode, when a prerequisite was squash- or rebase-merged and
  its publish record never counts, the run names a line to delete on origin. Three sites
  print that advice, and each works out the re-run's line from a different id set, none of
  which is the re-run the run's own advice prescribes. (Line numbers are on `origin/main`
  43b112c. They move once sibling child-1 lands, so cite the base you build on.)
  - **Two targets / several sites.** In `_carry_finished`, `gone` is built inside the
    per-target loop (`flow.py:1868`, `:1946-1947`) and passed to `reissue_line` at `:1957`.
    The in-run fold's stop passes only `[d.name]` (`integrate.py:1462`). The line name
    hashes the whole batch (`integrate.integration_branch`, `integrate.py:141-157`;
    `batch_key`, `:173-179`). With a never-counting squash-merged id under each of two
    targets, or one held by the carry and another stopping an in-run fold, each message
    names the line of a batch that still holds the other id. `_runnable` has the same fault:
    `flow.py:916` and `:923` name `integrate.integration_branch(cfg, base, asked | set(carryable))`,
    where `asked` is the whole requested batch (`flow.py:778`) with nothing removed.
    Reproduced by #626's adversary: D reached COMPLETE on an older line at `ad4360d37d9d`,
    without P's merge, no warning.
  - **An out-of-batch id the run tells D to name.** Run `P, R, D`; D names `R, O, P`; O is
    outside the batch; an older line of exactly `R, O, D` is on origin. P's line names the
    line of `R, D`. D's plain hold tells the operator to name O. Following both gives the
    re-run `R, O, D`, which continues the older line, and D reaches COMPLETE on a tip
    without the merge. Reproduced by #626's builder.
- **Success criterion:** On the `StackFoldGit` real-git fixture (class at
  `template/tests/test_integrate_stack_bases.py:126`; `test_stack_squash_merge.py` loads that
  module as `sb` and uses `sb.StackFoldGit()`, `:76`), `gh` stubbed, driven through
  `flow._drive_and_act` as the existing `ReissueCarry` cases (`:537`) drive it, stack mode. **"Following every printed step"** means,
  in every leg: (1) drop from each named brief every edge any line of the run asks to
  drop; (2) delete on origin the UNION of every line any line of the run names to delete
  (skipping one that is not there); (3) re-run the batch minus every id any line asks to
  re-issue without, plus every id any line asks the operator to name. Where two lines name
  different lines, the operator deletes both; no leg relies on picking one.
  (b) Batch `P, O, R, S, D, E`; P and R target `main`, O and S target `release` (made with
  `sb._git(self.fx.origin, "branch", "release", "main")`, as `:370` does); P's and O's
  records never count; both squash-merged; an older line of batch `R, S, D, E` on each
  base. Every carry line that asks to delete a line names, for its own base, the line of
  batch `R, S, D, E` (the carry knows every id it re-issues without, across both targets,
  before it prints its first line). Following every printed step, no dependent reaches
  COMPLETE on a tip that lacks P's or O's merge commit on its base.
  (b2) Batch `P, A, R, D`, one target; P is held by the carry (squash-merged, never counts)
  and A's in-run fold then stops on its own squash merge (never counts); an older line of
  batch `R, D` on origin. The fold's stop names the line of `R, D`. The carry line printed
  before wave 0 may name the smaller set it knew then (`A, R, D`); the test does not assert
  it names `R, D`, and the stop need not reprint it. Following every printed step (union,
  so both lines), no dependent reaches COMPLETE on a tip lacking P's or A's merge.
  (c) Run `P, R, D`; D `Depends on: R, O, P`; O out of batch, COMPLETE, PR open, a fold
  candidate on D's target; P squash-merged, never-counting record; an older line of
  exactly `R, O, D` on origin. The run's output names the line of `R, O, D` as one to
  delete if it is there (alongside the line of `R, D`). Following every printed step (drop
  P, delete each named line, re-run naming O), D is held or reaches COMPLETE on a tip with
  P's merge commit, never COMPLETE without it.
  (f) Iteration-4 regression, must stay passing (pre-fix `main` passes it). Batch
  `P, X, R, D`; P finished, squash-merged, never-counting record (`_onto_record("P")`); X
  finished with its PR open when the carry reads it, then squash-merged with its branch
  deleted before the carry's fold fetches (`_merged_once("X", …, folded=False)` as in
  `iteration-v4`'s test file); R finished; D `Depends on: R, P`; an older line of
  `R, D, X` holds R without P's merge; a `pre-receive` hook on origin refuses pushes to
  this run's line. Following every printed step, D is not COMPLETE on a tip without P's
  merge. Detail: `/home/eddie/pdca/pdca-pdca/results/issue_861/iteration-v4/check-advisory-adversary.md`.
  (a-kept) Sibling child-1's legs (a) and (a2) stay green.
  (d) The rest of `test_stack_squash_merge.py` and `test_flow_*` stay green. Any existing
  assertion the change deliberately replaces (likely `:1443`, `:1449`, `:1547`, `:1589` on
  43b112c, plus whatever child-1 pinned at `flow.py:916`'s name) is updated, not deleted,
  and listed in build-notes with why.
  (e) `docs/07-crosscutting.md` (`:832-841` and `:935-941`) says which lines the steps
  name (the lines of the re-run the run's advice prescribes, across every target, with
  every id the run tells you to name), that the operator deletes EVERY line any message
  names, and what the run leaves to the operator: a re-run composed some other way is not
  covered (including a re-issue out of the batch per the carry's `off_line` hint,
  `flow.py:1470`), and nothing checks a continued line for a merge whose edge was dropped.
  Judged by the reviewer, not C4.
- **Invariant to restore:** Taken together, the lines a run's messages ask the operator to
  delete include every integration line on origin that the re-run prescribed by the run's
  own printed advice could continue: for every target of the batch, with every id any
  message asks to re-issue without removed and every id any message asks the operator to
  name added. The delete step goes to every dependent such a re-run would put on a line.
  Each message names the re-run as far as the run knows it when the message prints: every
  carry line knows every id the carry re-issues without (on every target); a later fold
  stop knows those plus its own and names that full set. An earlier carry line may name a
  smaller set and is not reprinted, which is allowed because the operator deletes the
  union. An id enters the shared record only once the "re-issue without it" advice is sure
  to reach the operator (the iteration-4 regression). Source: `integrate.py:1489-1499`
  (`DROP_PREREQ`), `docs/07-crosscutting.md:835-838`. No single function can satisfy it:
  the carry, the `_runnable` hold and the fold stop each print part of the advice for one
  re-run, so all three must agree on which re-run that is.
- **Repo + branch target:** eduralph/pdca-harness @ main   (main only, as the parent;
  INTEGRATION §2)
- **Repro instruction:** `cd template && PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge`
  on the base. Leg (b): the #626 adversary's setup above (`results/issue_626/SUMMARY.md`
  §5, under `/home/eddie/pdca/pdca-pdca/`). Leg (c): the #626 builder's setup (`results/issue_626/build-notes.md`, "For you to
  decide"; output `result COMPLETE, line is R,O,D's: True, tip has merge: False`). Leg (f):
  the v4 adversary's probe, which passes on pre-fix `main`.
- **Falsifiability:** C4 runs `template/tests/test_stack_squash_merge.py` from `template/`
  with `PYTHONPATH=src` against a clean worktree of the base (the folded line holding
  child-1, via `$PDCA_VERIFY_BASE`), reverting only production hunks. Legs (b), (b2), (c)
  go red there: child-1 does not change which line is named. Leg (f) is green both sides
  by design; it guards against a regression, not a defect on the base.
- **Scope:** One shared re-run computation beside
  `integrate.reissue_line` (`integrate.py:1502-1510`, the peer to extend): "batch − every
  id the run re-issues without (every target, every site) ∪ every id it asks the operator
  to name", computed once per run and used by `flow._carry_finished`, the `_runnable` hold
  (replacing `flow.py:916` / `:922-925`, which are sites to FIX, not copy) and
  `integrate._gone_branch` via `_merge_published`. The forecast of who gets the delete step
  grows from child-1's "D is on a line now" to "… OR D has a `Depends on` / `Conflicts with`
  edge to an id the re-run adds" (computed exactly via `_closure_members` against the
  re-run's batch, or that over-approximation; under-approximating is the defect).
  All-or-none rule (Plan decision 2): with two or more out-of-batch ids to name, the advice
  is name all or none, so per target at most two re-runs' lines are named, never 2^k.
  Union-only reading (decision 3): a dependent's own message need not name every line it
  could land on; the docs tell the operator to delete every line any message names. The
  carry's `off_line` hint is NOT modelled in the shared record (decision 4). Fix the
  iteration-4 regression: a fold-stop id is recorded only when its skip message survives
  (for example, do not overwrite skip messages `fold` already recorded at the carry's
  handler, or snapshot and restore the record around `_fold_lines`). Docs at
  `docs/07-crosscutting.md:832-841` and `:935-941`. / Out of scope: WHETHER the
  not-checked step is printed for a D on the run's line (child-1, already landed); the
  root-cause option (recording dropped prerequisites so a later run checks a continued
  line; file separately if wanted); checking a dependent's branch was updated from the
  base; merge mode; `_runnable`'s third reporting path size and the `merged.py:123` vs
  `flow.py` wording (accepted at #626 sign-off); reprinting an earlier carry line; any
  change to when a dependent is held or built.
- **Cases:** Record counts → no drop, no line. Never counts, D on a line, line judged
  lacking → names the line with its tip, name computed per the invariant (b, c). Line not
  judged → not-checked step (child-1's rule), name computed per the invariant. D on its
  own base or the real base in the re-run → drop step only. Line judged having the merge →
  no delete step. Two targets, or ids from several sites → every message names, per base,
  the line of the batch minus all of them (b, b2). Out-of-batch ids the operator is told to
  name → the line of batch-minus-gone plus those ids is named too, in the message that asks
  for the drop (c). A fold stop after carry lines printed → the stop names the full set;
  the earlier line is not reprinted (b2). A fold-stop id whose skip message is lost → not
  in the shared record (f). Dry run → asks no host (`:1245`). Merge mode → unchanged.
  Fail-closed: when the run cannot tell whether a prescribed re-run would continue a line
  for a dependent asked to drop an edge, that dependent's message names every such line it
  can name.
- **External dependencies:** none
- **Prior-art check (triage cycles):** Merged history by path on `origin/main` 43b112c (`git -C ../pdca-harness log --oneline origin/main -- template/src/pdca_harness/flow.py template/src/pdca_harness/integrate.py template/tests/test_stack_squash_merge.py docs/07-crosscutting.md`): nothing since ae429de (#626, which introduced these messages) and cb632fc (#839, merge mode) changes the line naming; `origin/main` has not moved since the parent's Plan. Open PRs on these paths: #907 (`flow.py` carry, `docs/07`) and #906 (`docs/07`), neither touches line naming. Closed-unmerged PRs on these paths (649, 648, 639, 638, 600, 599, 598) are earlier forms of features since merged; none names re-issue lines. The parent's four attempts (`/home/eddie/pdca/pdca-pdca/results/issue_861/iteration-v1..v4/`) are prior art for this slice: not merged, sent back to Plan as oversized.
- **Supersedes:** none
- **Surfaces:** data
- **Test file:** `template/tests/test_stack_squash_merge.py` (append cases; import only
  modules, never a symbol the change adds). Helpers to reuse: `_line_older_than_the_merge`
  (`:1257`), `_two_merged` (`:1429`), `_assert_names_the_line_to_come` (`:639`),
  `_assert_told_line_not_checked` (`:1459`); `_every_step` (a test-side reading of "following every
  printed step") and `_merged_once` are NOT on `origin/main`: the v4 attempt wrote them, so
  write them here (prior art: `/home/eddie/pdca/pdca-pdca/results/issue_861/iteration-v4/patch.diff`).
  `_onto_record` (`:68`) is on `main`.
- **Citations expected:** path:line on the base this builds on (the folded line holding
  child-1) for every change.
- **Difficulty:** high
- **Depends on:** child-1
- **Ordering note:** `Depends on: child-1` because both rewrite `_runnable`'s squash hold
  branch (`flow.py:901-925`) and the same `docs/07-crosscutting.md` paragraph, and this
  child replaces the line name child-1's step prints. After `split --accept`, add
  `- **Conflicts with:** 865` by hand (865 edits the same hold lines and docs; the split's
  ordering fields cannot name a tracker id). Open PRs #907 and #906 touch `flow.py` /
  `docs/07-crosscutting.md` and may need a rebase at merge.
- **Disposition hint:** likely-fix
<!-- pdca:end child-2 -->

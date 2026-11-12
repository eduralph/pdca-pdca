# Build notes — issue 912, iteration 2 (squash recovery names the re-run's line)

Base: the folded line holding #911's accepted patch, `pdca-integration/main-r779a4b382b38`
at `665fae3` (worktree `$PDCA_WORKTREE`). Every `path:line` below is on that tree with this
patch applied unless it says "base".

This attempt starts from iteration 1's patch (`iteration-v1/patch.diff`, whose overall design
the reviewers accepted) and fixes the three implementation findings in the carry-forward. The
iteration-1 notes are not repeated in full; what the patch does as a whole is summarised in
"The whole change" below, so this file stands on its own.

## The three carry-forward findings

### 1. The forecast missed a `Conflicts with` edge another bundle declares (C5)

Iteration 1's `_reaches` walked from the dependent along the edges it and the bundles it
reached declared, looking for an id the re-run adds. Both probes (the adversary's `B
Conflicts with D`, the reviewer's `A Conflicts with B, O`) got past it. I did **not** fix it
by making that walk symmetric, because a walk "to an id the re-run adds" is an
under-approximation even when symmetric. A dependent on a base of its own this run (its
in-batch prerequisite B was built this run) is put on the line by the re-run because B is then
a finished named id, which is a seam (`_closure_members`, `flow.py:1754-1756`). No id needs to
be added for that. `test_a_dependent_on_a_base_of_its_own_is_told_the_line_its_re_run_carries_it_to`
has no added id at all, and it still builds D without P's merge on the base and on
iteration 1's code (see the table below). The reviewer's probe is the same shape: D reaches O's
line because B is finished, not through the A-O conflict.

Replacement: `_rerun_puts_on_line` (`flow.py:1768-1788`), one hop over the re-run's whole
batch. It holds when `d` declares `Stacks on`/`Onto branch`, or has a `Depends on` /
`Depends on (merged)` / `Stacks on` edge to another bundle of that batch, or a `Conflicts
with` either side declares (read through `waves.conflict_map`, the map `_closure_members`
reads, so it is symmetric by construction). Why one hop is enough: `_closure_members` walks
from `d` only into bundles the run built or carries (`flow.py:1754-1758`), which in the
re-run are bundles of its batch. So every seam it can find lies past one of `d`'s edges into
that batch. Past that edge any bundle may be finished by then (a seam) or built (walked on),
so this function cannot tell, and says yes. With no such edge the walk is empty and the
re-run builds `d` from the base. That is the brief's "D on its own base or the real base in
the re-run → drop step only" case.

Cost against the walk the reviewers suggested: the one-hop check has 11 lines of body, and
iteration 1's `_reaches` had 15. A symmetric version of `_reaches` would need more, since it
has to read the reverse conflicts from every brief of the batch for each node it visits, and
it would still miss the case above. What one hop over-names is a dependent with an edge into the batch whose
prerequisite is not finished by the re-run (it is held, or fails, again). That dependent is
then on its own base, and it is told to delete a line "if it is there". The brief allows
this: "Naming a line that does not exist is acceptable". None of the 119 cases that were
there before this issue changes because of it. Every existing drop-only case has a
dependent whose only edges leave the batch.

Where it is used: `flow.py:1393-1397`. A line of the re-run is named when the re-run may put
`d` on it: `d` is on a line now (`judged or unchecked`), or held for something else with no
line judged (#911's `unjudged and unmet`), or `_rerun_puts_on_line` holds for that re-run's
batch. `integrate.rerun_lines` now returns each line's batch too (`integrate.py:1961-1976`),
so the check reads the same batch the line name hashes.

### 2. A bundle's own-base stop did not read the shared record

`build_bundle_base` takes `rerun` (`integrate.py:1128`, docstring `:1180-1184`) and passes
it to `_merge_published` (`integrate.py:1257`). `_bundle_bases` takes it (`flow.py:1829`,
docstring `:1847-1851`) and passes it on (`flow.py:1861`), and `_drive_and_act` hands over
the run's record (`flow.py:4139-4140`). The iteration-4 rule allows recording there, because
the stop always reaches the operator. `_bundle_bases` catches every `IntegrationError` of a
build into `held`, and `_announce_base_holds` prints each one in both of its paths, the
stopping one and the normal one (`flow.py:4141-4142`, `:4151-4152`). For this message
`_base_hold_why` prints `str(exc)`: the stop has no `cause`, and its text starts with
"<id>'s branch … is gone", which matches no `_BASE_HOLD_STEPS` prefix (`flow.py:1894`,
`:1912-1913`). The `Rerun`
docstring (`integrate.py:1890-1912`), the `_drive_and_act` comment (`flow.py:4010-4013`) and
the docs (`docs/07-crosscutting.md:895-897`) now name this site.

### 3. A dependent on a judged line was told nothing about the re-run's other line

`judged` (`flow.py:1261`, set at `:1321`) records that the line was judged for `d`. The run's
own line is left out of the delete step only when it *is* the re-run's line, which is when no
line asks to leave an id of the batch out (`flow.py:1394-1396`: `naming or not judged or
(rerun.without and x != mine)`). Otherwise the re-run's line is another one, never checked,
and it is named. `x != mine` covers one corner: an id left out that is not in the batch (an
adopted split child, stopped while building a later bundle's own base). Leaving it out does
not change the line name, so the run's own judged line is not called "not checked". The new
case (the reviewer's suggested shape) is
`test_a_line_judged_to_have_the_merge_still_names_the_re_runs_other_line`.

This refines one Cases line of the brief: "Line judged having the merge → no delete step"
still holds for the judged line itself. The re-run's other line, when a line asks to leave an
id out, is named. That is the invariant's own requirement, and the reviewer's finding.

Two smaller review points are also fixed. `repo_spec, _base` became `repo_spec, own_base`
(`integrate.py:1832-1833`). The plain hold's "Naming … too" lead still lists every id to
name, which is the all-or-none line it names (decision 2). I left that as it was.

## The whole change (iteration 1's design, kept)

- **The record**, `integrate.Rerun` (`integrate.py:1890`): `without`, `named`, `drops`
  (target → ids whose edge a line asked dropped), `said` (each stop's message). One per run
  (`flow.py:4013`), passed to the carry (`:4018`), every `_runnable` (`:4083`), every
  own-base build (`:4139-4140`) and every in-run fold (`:4270`).
- **Beside `reissue_line`**: `rerun_lines` (`integrate.py:1961`) gives "batch − without",
  then "∪ adds", as at most two lines per base (decision 2; `all_or_none`, `:1979`).
  `reissue_line` (`:1987`) formats them for `DROP_PREREQ`. Its first clause keeps the old
  form, "(for this batch without …: <line>)". `lines_unchecked` (`:2004`) is the step a
  record-changing line adds on every base where an edge was dropped.
- **(i) The carry** (`flow.py:2541-2663`), split as the brief planned: judge every target
  (`:2541`), record every `squashed`/`squashed_drop` id and drop on every target (`:2581`),
  fold each target into a copy of the record (`:2590-2640`), then print every target's lines
  (`:2641`).
- **(ii) A stop** (`integrate._gone_branch`, `integrate.py:1830-1850`), of a fold or of an
  own base: records its id (and drop) before it builds its message, names the record's lines,
  and names the changed lines on other drop bases (`lines_unchecked`).
- **(iii) `_runnable`**: the plain hold records the ids it asks to name (`flow.py:1361`) and
  names the naming re-run's line on drop bases. The squash hold records its drop (`:1382`) and
  names the lines chosen as above (`:1393-1432`). These replace the base's
  `integration_branch(asked | carryable)` sites (base `flow.py:1372`, `:1379`).
- **Docs**: `docs/07-crosscutting.md:891-902` and `:1025-1049`.

## Message forms (the `_every_step` contract)

No form changed. The new sentences reuse the contract's forms. Line names are read by
pattern. "Naming <ids> too" (form 4) only ever comes with ids a hold's "name <ids> in the
same" already asked for. The all-or-none sentence starts "Name all of", with a capital N and
"all of", so it is not read as a name step. Lowercase "naming … too" and "leaving out …" in
the hold's "the line of a re-run …" clause describe a line and are read as no step.

## The iteration-4 rule (leg f)

Unchanged from iteration 1. The carry folds into a copy of the record and takes a stop's id
only while that id's final reason still equals the stop's message (`flow.py:2636-2640`).
Mutant run this iteration: I replaced that condition with `if name not in rerun.said:`
(record every stop), and leg (f) went red with `['R', 'D'] != ['X', 'R', 'D']`. Restored, it
is green, and it is green on the base too, as the brief expects. The in-run folds pass no
`skipped`, so their stop always raises out to "wave k did not integrate" (`flow.py:4271-4276`).

## Tests (`template/tests/test_stack_squash_merge.py`)

Helpers (only modules imported): `_spans`/`_every_step` (`:1924`, `:1940`) per the brief's
pinned contract, both fail-closed rules included; `_merged_once` (`:2026`), now with `at=` to
merge one id at the fold that takes another; `_keeping_briefs` (`:2060`, the fixture's
publish rewrites a brief with no edges, so a re-run that reads a published bundle's
`Conflicts with` needs it); `_refuse_pushes_to`, `_drop_edges`, `_rerun`, `_assert_built_with`,
`_target`, `_finished_on`.

| Leg | Test | Base | Iteration 1 | This patch |
|---|---|---|---|---|
| (b) | `test_two_targets_each_name_the_line_of_the_batch_without_every_id_of_both` (`:2074`) | red | green | green |
| (b2) | `test_a_folds_stop_after_the_carry_names_the_line_without_both` (`:2105`) | red | green | green |
| counted stop | `test_a_folds_stop_that_asks_for_no_drop_names_the_line_it_changes` (`:2134`) | red | green | green |
| (c) | `test_an_id_to_name_past_a_drop_the_carry_asks_for_names_that_line` (`:2161`) | red | green | green |
| forecast | `test_a_dependent_tied_to_an_id_another_is_told_to_name_is_told_that_line` (`:2189`) | red | green | green |
| (f) | `test_a_stop_whose_message_the_carry_loses_does_not_change_the_line_named` (`:2215`) | green (by design) | green | green |
| finding 1, adversary's probe | `test_a_conflict_another_bundle_declares_ties_the_dependent_to_its_re_run` (`:2240`) | red | **red** | green |
| finding 1, reviewer's probe | `test_a_dependent_on_a_base_of_its_own_is_told_the_line_of_the_re_run_naming_an_id` (`:2267`) | red | **red** | green |
| finding 1, no id added | `test_a_dependent_on_a_base_of_its_own_is_told_the_line_its_re_run_carries_it_to` (`:2301`) | red | **red** | green |
| finding 2 | `test_a_base_holds_stop_names_the_line_of_the_batch_without_every_id` (`:2325`) | red | **red** | green |
| finding 3 | `test_a_line_judged_to_have_the_merge_still_names_the_re_runs_other_line` (`:2350`) | red | **red** | green |

Every red is the outcome assertion (`_assert_built_with`: "<id> built on <line> at <tip>,
which lacks <merge>"), after `_every_step` followed that code's own printed advice, never the
helper. The two reviewers' probes go red on exactly the lines they reported:
`pdca-integration/main-r87c28135ef75` (adversary, finding 1) and
`pdca-integration/main-rfe98583049bc` (adversary, finding 2). The "Iteration 1" column is a
run of this test file over the base with only iteration 1's production hunks applied
(`git apply --exclude='template/tests/*' --exclude='docs/*' iteration-v1/patch.diff`). Exactly
those five fail, 125 pass. Then I restored this patch and checked that `git diff` was
byte-identical to `patch.diff`.

**(d) / (a-kept):** I changed **no** existing assertion. All 119 cases that predate this issue
pass unchanged, #911's (a)/(a2)/(a3) included. So do the ones the brief expected to change: on
43b112c those are the tests at `:1443`, `:1449`, `:1547` and `:1589`, and their assertions here
are at `:1465`, `:1471`, `:1642-1643` (#911's assertion on the line its step names) and
`:1687-1688`. With an empty `without`, a judged line left to its judgement, and a forecast that
is false for a dependent whose edges all leave the batch, every single-line case prints the
base's words.

## Red → green (project runners)

- C4 (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` + `PDCA_WORKTREE`), on the final
  `patch.diff`: green leg `Ran 130 tests … OK`. Red leg (production hunks reverted) `FAILED
  (failures=10)`, the ten rows marked red under "Base". `PDCA-EVIDENCE: C4 PASS — red without
  the fix, green with it`. Afterwards the worktree's `git diff` was byte-identical to
  `patch.diff` again.
- T2 (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, render 70 pages, link audit OK.
- T3 (`engine/scripts/run-suite.sh`), on the final code: root suite `Ran 52 tests … OK`,
  driver suite `Ran 3040 tests … OK (skipped=2)`, so every `test_flow_*` case stays green (d).
  3040 is iteration 1's 3035 plus the five new cases.

## Refute-your-own-test

- **(a) Genuine red?** Yes. With the production hunks reverted (run-verify.sh's red leg), the
  ten cases above fail on the outcome, each naming the line D or X was built on and the merge
  it lacks. With iteration 1's production code instead, the five new cases fail the same way.
  Leg (f) is green on both sides by design, and the mutant above shows it binds.
- **(b) Production path?** Yes. Each case drives the real `flow._drive_and_act` over real git
  (a bare origin, a primary checkout, a maintainer clone): the real `_carry_finished`,
  `_runnable`, `_bundle_bases` → `integrate.build_bundle_base`, `integrate.fold`,
  `_gone_branch` and the record. Only what the existing `ReissueCarry` cases stub is stubbed:
  `_drive_wave`, `_publish_bundle`, `draft_texts` and `gh` (a `subprocess.run` stub).
  `_merged_once` wraps the real `_fold_lines` and only squash-merges around it.
  `_keeping_briefs` only puts a brief back after the fixture's publish rewrote it.
- **(c) Fixture includes the fault?** Yes. Each older line really exists on origin and is
  asserted to lack the merge. The squash merges are real `git merge --squash` commits on the
  real base (`release` too). In the own-base case A's branch really is deleted before wave 1
  builds D's base (`assertTrue(a_oid)`), and the hold line is asserted to come from that
  build. In the no-id-added case the run's line is asserted to lack P's merge, on origin. In
  the judged case the run's own line is asserted to have the merge and the older line to lack
  it.

## Ruled out, and left

- **Making `_reaches` symmetric** (the reviewers' suggestion): ruled out above. It is no
  smaller, and it still misses a dependent whose prerequisite the re-run carries.
- **Judging the line for a dependent not on it** (so a line that has the merge is not named):
  this would be more exact than "not checked". It would add `gh` reads that existing cases
  count (`merge_commit_reads`), and change when a line is judged, which is #911's rule. I left
  it.
- **Cross-target edges**: `DROP_PREREQ` drops an id from bundles of any target, but the record
  stores the drop on the id's own target, so a dependent on another base gets no line named
  for that drop. A dependent on another base never gets that merge from its own base anyway.
  No case drives this.
- **Carry fold stops on two targets**: the first stop's message is composed before the second
  stop exists. The second stop's `lines_unchecked` names the final lines on the first's base
  when the first asked a drop there, so the union covers it.

Diff size (`git diff --numstat`): `flow.py` +195/−68, `integrate.py` +197/−38, docs +39/−11,
test +482/−2. Iteration 1 had `flow.py` +179/−64 and `integrate.py` +185/−36, so this attempt
adds 28 production lines to it, most of them docstrings.

The bundle also holds a copy of the test at the brief's path,
`template/tests/test_stack_squash_merge.py`, as #911's bundle does. It is byte-identical to
the file in the patch.

## Housekeeping

Outside the roots I was given, I wrote one file: `/tmp/912-green.txt`, the output of one
unittest run, by mistake. I have not removed it, since cleanup is the harness's job. The
gates I ran made and removed their own temp dirs (`run-docs-check.sh` uses `mktemp -d` with a
trap), and the test fixture makes and removes its own git repos. The harness keeps the output
of background commands under `/tmp/claude-1000/`. Nothing else outside the worktree and this
bundle.

## Commit-readiness

The target repo configures no Python formatter, linter or pre-commit hook. CI runs the docs
checks (clean above), render checks and DCO, and publish adds the sign-off. Added lines are
at most 99 characters, the files' width. `git diff --check` is clean, and the three Python
files parse.

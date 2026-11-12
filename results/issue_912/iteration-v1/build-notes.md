# Build notes — issue 912 (squash recovery names the re-run's line)

Base: the folded line holding #911's accepted patch, `pdca-integration/main-r779a4b382b38`
at `665fae3` (worktree `$PDCA_WORKTREE`). Every `path:line` below is on that tree with the
patch applied unless it says "base".

## What the change does

One per-run record of the re-run the run's printed advice prescribes, and one function that
turns it into line names. Every site that names a line to delete now reads that record.

- **The record**, `integrate.Rerun` (`template/src/pdca_harness/integrate.py:1883`):
  `without` (ids any line asks to re-issue without), `named` (ids any line asks the operator
  to name), `drops` (target → ids whose edge a line asked dropped there) and `said` (the
  message of each fold stop that recorded its id). One per run, made in `_drive_and_act`
  (`flow.py:4002`) and passed to the carry (`:4007`), every `_runnable` (`:4072`) and every
  in-run fold (`:4258`).
- **The function beside `reissue_line`**, `integrate.rerun_lines` (`integrate.py:1953`):
  "batch − every id recorded as re-issued without ∪ every id the operator is told to name",
  as at most two lines per base: naming none of those ids (the hold offers to wait instead),
  then naming all of them. `reissue_line` (`:1978`) now takes the record and formats those
  lines for `DROP_PREREQ`'s `{next_line}`; the first clause keeps the old wording
  ("for this batch without …: <line>"), so every existing assertion on it still holds.
  `all_or_none` (`:1970`) is decision 2's sentence. `lines_unchecked` (`:1995`) is the one
  wording for "a line that changes the re-run names its line on each base where an edge was
  dropped", shared by the hold and the fold stop.
- **(i) The carry** (`flow.py:2522-2653`) is split as the brief planned: (1) judge every
  target from PR state and origin's line (`:2531`); (2) record every id with a
  `squashed`/`squashed_drop` hint, on every target, and each drop (`:2571`); (3) fold each
  target into a copy of the record (`:2592`), taking a fold stop's id into the real record
  only if that id's final `why` reason is still the stop's message (`:2626-2630`); (4) print
  every target's lines, naming the record's lines (`:2631-2648`). The "carried …" line is
  stored and printed in step 4, so a single-target run prints in the same order as before.
- **(ii) The fold stop**, `_gone_branch` (`integrate.py:1823-1843`): records its own id (and
  its drop) in the record, then names the record's lines. If its record counts (no drop) but
  some line already dropped an edge, it still names the changed line on those bases
  (`:1832`), since re-issuing without it changes that line too. `fold` and
  `_merge_published` just pass the record through (`:390`, `:685`, `:1702`, `:1719`).
- **(iii) The `_runnable` hold** (`flow.py:1225`, `:1352-1364`, `:1375-1421`): the plain
  hold that says "name O …" records O and, on each base where an edge is dropped, names the
  line of the re-run naming O (`:1357-1364`). The squashed hold records its own drop
  (`:1378`) and replaces base `flow.py:1372` / `:1379` (`integration_branch(asked |
  carryable)`, the sites to fix) with the record's lines, picked by the forecast below.
- **Forecast** (`flow.py:1387-1390`): the line of the "name none" re-run is named when D is
  on a line now or held for something else with no line judged (#911's rule). The line of
  the "name all" re-run is named in that case too, or when D reaches an id the re-run adds
  by a `Depends on` / `Depends on (merged)` / `Stacks on` / `Conflicts with` edge, direct or
  through other bundles, either direction (`_reaches`, `flow.py:1762`). I used the
  over-approximation instead of `_closure_members` because the direct-edge version the
  brief offers is *not* a superset in one shape: D → E (built this run) → O (named). If D's
  own line was judged and has the merge, `now` is false and a direct-edge check would miss
  it. The transitive walk follows every edge, so it can only name extra lines.
- **Docs**: `docs/07-crosscutting.md:891-902` and `:1024-1041` say which lines the steps
  name, that the operator deletes every line any line names, and what the run leaves to the
  operator (a re-run made another way, including the carry's `off_line` "out of the batch"
  hint; nothing checks a continued line for a merge whose edge was dropped).

## Message forms (the `_every_step` contract)

No existing form changed. New sentences reuse the contract's forms: the plain hold's new
sentence starts "Naming <ids> too gives the re-run …" (form 4, `flow.py:1359`), and a stop
whose record counts says "re-issue without <id>; leaving <id> out gives the re-run …". The
all-or-none sentence is "Name all of <ids> in the re-run or none of them": capital N and
"all of", so it is not read as a name step. Lowercase "naming <ids> too" inside
`reissue_line`'s parentheses is a description, not a step; the ids it carries were already
asked for by the hold's "name <ids> in the same" sentence.

## The iteration-4 rule (leg f)

I used neither of the brief's two exact suggestions. Instead the carry's fold records into
a copy, and the carry takes an id from it only if the id's final printed reason equals the
stop's message (`flow.py:2626-2630`). Why not the other two:

- "Don't overwrite skip messages at the carry's handler" (`flow.py:2598-2602`) covers the
  push-refused case but not `integrate.fold`'s own rewrite of a skip message: a bundle whose
  merge failed and whose branch holds an earlier failed one's work is re-recorded as held
  for that one (`_built_on_skipped`, `integrate.py:725-728` on base). Its line then says
  "built on W …", with no "re-issue without X", yet X would stay recorded.
- "Snapshot and restore around `_fold_lines`" only undoes the record when the fold raises,
  so it has the same gap as the first.

The equality check covers both, because it asks the question the brief's rule states: does
the line that prints still say to re-issue without X?

Leg (f) and the brief's parsing rule: rule (2) reads ids after "for this batch without" as
re-issue steps. So with the rule broken (mutant: take every stop id, `flow.py:2629`), P's line
says "for this batch without issue_P, issue_X", the helper drops X too, the re-run is `R, D`,
and D is built with the merge. The outcome alone does not catch the mutant under this
contract. The leg catches it on what it reads: `_every_step` must return `X, R, D` (`:2217`)
and P's line must name the line of the batch that still has X. I ran the mutant: red
(`['R', 'D'] != ['X', 'R', 'D']`). With the rule in place: green, and green on the base too,
as the brief expects.

## Tests (`template/tests/test_stack_squash_merge.py`)

Helpers: `_spans` / `_every_step` (`:1923`, `:1939`) per the brief's pinned contract,
including both fail-closed rules; `_merged_once` (`:2025`, prior art iteration-v4);
`_refuse_pushes_to` (`:2050`, a real `pre-receive` hook on the bare origin); `_drop_edges`,
`_rerun`, `_assert_built_with`, `_target`, `_finished_on` (prior art iteration-v4). Only
modules are imported.

| Leg | Test | Base | Patched |
|---|---|---|---|
| (b) | `test_two_targets_each_name_the_line_of_the_batch_without_every_id_of_both` (`:2058`) | red: D built on the older main line without P's merge | green |
| (b2) | `test_a_folds_stop_after_the_carry_names_the_line_without_both` (`:2089`) | red: D built on line(R,D) without the merges | green |
| (b2′) counted stop | `test_a_folds_stop_that_asks_for_no_drop_names_the_line_it_changes` (`:2118`) | red | green |
| (c) | `test_an_id_to_name_past_a_drop_the_carry_asks_for_names_that_line` (`:2145`) | red: D built on line(R,O,D) without P's merge | green |
| forecast | `test_a_dependent_tied_to_an_id_another_is_told_to_name_is_told_that_line` (`:2173`) | red | green |
| (f) | `test_a_stop_whose_message_the_carry_loses_does_not_change_the_line_named` (`:2199`) | green (by design) | green |

The two extra cases each exercise code the legs do not reach: the counted stop
(`integrate.py:1832`, `but=None`) and the forecast through a `Conflicts with` edge to an id
another bundle's hold adds (`flow.py:1388`).

**(d) / (a-kept):** I changed **no** existing assertion. All 119 existing cases pass
unchanged, including #911's (a)/(a2)/(a3)
(`test_a_seam_with_no_other_hold_…`, `test_a_seam_whose_line_a_re_run_continues_…`,
`test_a_target_with_no_line_has_none_to_delete_and_one_with_no_tip_is_not_checked`) and the
ones the brief expected to change (`:1443`, `:1449`, `:1609`, `:1651` here). They did not
need to change because, with an empty `without` and the per-re-run forecast, every
single-line case prints exactly the base's words.

## Red → green (project runner)

`engine/scripts/run-verify.sh` (the C4 gate) with `PDCA_BUNDLE`/`PDCA_WORKTREE` set: green
leg 125 tests OK; red leg (production hunks reverted) 5 failures, each on the outcome
("D built on pdca-integration/main-r… at …, which lacks <merge>"), none on the helper;
`PDCA-EVIDENCE: C4 PASS`. Docs gate `engine/scripts/run-docs-check.sh`: lint clean, render
and link audit clean. T3 (`engine/scripts/run-suite.sh`): root suite 52 tests OK, driver
suite 3035 tests OK (2 skipped), so every `test_flow_*` stays green (d). The driver suite
ran on the final code. The root render/update suite started earlier, and its window
overlapped the few seconds the leg (f) mutant (see "The iteration-4 rule") was in
`flow.py`. That mutant only
changes the carry's survival check, which no render test reaches. The final module run
after all edits: 125 tests OK.

## Refute-your-own-test

- **(a) Genuine red?** Yes. With the production hunks reverted (run-verify.sh's red leg),
  legs (b), (b2), (c), the counted stop and the forecast case fail on the outcome assertion
  (`_assert_built_with`), each naming the line D was built on and the merge it lacks. Leg (f)
  is green both sides by design. Its binding was shown with the mutant above.
- **(b) Production path?** Yes. Each case drives the real `flow._drive_and_act` over real
  git (a bare origin, a primary checkout, a maintainer clone), with the real
  `_carry_finished`, `_runnable`, `integrate.fold` / `_gone_branch` and the new record. Only
  what the existing `ReissueCarry` cases stub is stubbed: `_drive_wave`, `_publish_bundle`,
  `draft_texts` and `gh` (a `subprocess.run` stub). `_merged_once` calls the real
  `_fold_lines` and only squash-merges X around it.
- **(c) Fixture includes the fault?** Yes. Each older line really exists on origin and is
  asserted to lack the merge (`assertFalse(_ancestor(oid, line))`). The squash merges are
  real `git merge --squash` commits on the real base, `release` included for (b). In (f) the
  pre-receive hook really refuses the push (X's line is asserted to say "could not push"),
  and X really merged before the carry's fold fetched (`assertTrue(x_oid)`).

## What I ruled out, and what is left

- **Base holds are not wired** (`build_bundle_base` → `_merge_published`,
  `integrate.py:1242` base). They still name the line of the batch without their own id
  (record `None` → local `Rerun(batch)`). The brief names three sites (carry, hold, fold
  stop); a base hold is a fourth that prints "re-issue without B". Wiring it is about 6
  lines (`build_bundle_base` and `_bundle_bases` parameters plus a pass-through), but it
  needs its own test (iteration-v4's `_base_hold_on_b`, about 30 lines), and it widens a
  slice that was split for size. Worth a follow-up issue.
- **Fold-time stops on two targets.** The carry's own fold can find a squash merge that
  happened after its PR read (leg f's shape). That stop's message is made during step 3,
  so it knows the step-2 ids and stops from earlier targets' folds, not stops from later
  targets' folds. Every line printed from the record in step 4 knows them all. The gap is
  this case only: two such stops on two targets, and no other drop line on the first
  target. Closing it would mean rebuilding a stop's message at print time. I did not do
  that.
- **Cross-target naming** (a hold on `release` asks to name O; P was dropped on `main`):
  `lines_unchecked` loops over every drop target, so the hold names main's line too. No test
  drives this shape.
- **v4's larger model** (a `told` set, `delete_step` per change, a "wait" re-run list) was
  not copied. With the union-only reading, "name none / name all" plus "a changing line
  names its lines on drop bases" covers the same lines with less state.

Diff size (`git diff --numstat`): `flow.py` +179/−64, `integrate.py` +185/−36, docs
+31/−11, test +323/−2. Most of the production lines are docstrings, plus the carry's split
(a re-indent of an existing block).

## Housekeeping

I wrote one log outside the roots I was given: `/tmp/c4-912.log` (the first C4 run's
output). I have not removed it, since cleanup is the harness's job. No other files outside
the worktree and this bundle.

## Commit-readiness

The target repo has no Python formatter or pre-commit hook. CI runs the docs checks (clean
above) and DCO, and publish adds the sign-off. Every added line is 99 characters or fewer,
matching the files' existing width.

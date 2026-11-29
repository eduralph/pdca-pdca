# Build notes — issue 861 / squash-recovery-names-every-line (iteration 2)

Target: eduralph/pdca-harness @ `main`, worktree at `origin/main` 43b112c. Line numbers are on
the patched tree unless marked "base".

## What changed from iteration 1 (the carry-forward)

Iteration 1's shared record knew which ids were dropped but not on which target, guessed
"on a line in the re-run" from D's own edges only, and had `_runnable` start from a
different batch than the carry and the stop. Each finding, and what this patch does:

- **Reviewer P2 — a later "name O" line on one target changes the line on another target,
  and nothing named it.** The record now keeps, per target `(repo, base)`, the ids whose
  edge a line asked to drop (`Reissue.dropping`, `integrate.py:1561`). Every line that
  changes the re-run calls `Reissue.delete_step` (`integrate.py:1635`), which names the
  re-run's new line on **every** target with a dropped edge, unless some line already named
  it. Callers: `_runnable`'s "name O" hold (`flow.py:930`, printed at `:947`) and every fold
  stop, whatever its record (`integrate.py:1482`). The reviewer's case is now
  `test_an_id_to_name_on_one_target_names_the_line_it_changes_on_another`
  (`test_stack_squash_merge.py:2086`); the two-base version is `:2113`.
- **Adversary — `Conflicts with: D` written in the named id's brief was missed, and the
  result depended on print order.** The forecast is now `flow._on_a_line_next`
  (`flow.py:1192`): yes when D is on this run's line, declares `Stacks on` / `Onto branch`,
  or has any edge to a bundle of the re-run in either direction, including a
  `Conflicts with` naming D in that bundle's brief (the same two-way reading as
  `waves.conflict_map`). Print order no longer matters: if D prints before the "name O"
  line, D's target is already in `dropping`, so the "name O" line names the new line there.
  Both orders are tests: `:2170` (C prints first) and `:2177` (D prints first).
- **Adversary — two docs sentences claimed more than the code did.** Both paragraphs are
  rewritten to say exactly what the code does (see "Docs" below), including that a "name O"
  line names the changed line only where an *earlier* line asked for a drop, and that a
  dependent's own drop step goes by the forecast.
- **Code review — `_runnable` built the re-run from `asked` (drive set ∪ batch), the carry
  and the stop from `run_batch`.** There is now one record, `integrate.Reissue(run_batch)`,
  made once in `_drive_and_act` (`flow.py:3363`) and passed to the carry (`:3368`),
  `_runnable` (`:3430`), `_bundle_bases` → `build_bundle_base` (`:3487`) and the in-run
  fold (`:3605`). All three sites compute the re-run from `Reissue.batch`, so they cannot
  start from different batches. `asked` is still used for its old job (which prerequisites
  wait, `flow.py:835`). I did not add a test for a drive set holding an id the batch lacks:
  the CLI cannot produce one (`requested` is the drive set ∪ `batch`, and the drive set is
  the non-terminal ids of `batch`, `flow.py:3297` base), so the test would be a
  library-only setup; the single record makes the two sets impossible to diverge.
- **Code review — `_gone_branch` writes the record before it raises.** Kept, with a comment
  saying why (`integrate.py:1473-1474`): each of its three callers prints the message.
- **Code review — `_every_step` read only the first id of a list.** The test parser now
  reads id lists and "delete L1 and L2" lists (`test_stack_squash_merge.py:1850`).

## What the change does

- **One record of the re-run** (`integrate.Reissue`, `integrate.py:1561`): `batch` (the
  run's), `without` (ids a line asked to re-issue without), `named` (ids a line asked the
  operator to name), `dropping` (target → ids whose edge a line asked to drop there),
  `told` (`(repo, line)` pairs some line asked to delete).
- **One computation of "batch − without ∪ named"**: `reissue_batch` (`integrate.py:1530`),
  beside the peer the brief named. `reissue_line` (`:1546`) now takes `named` and says
  "naming X too" when ids are added. `Reissue.next_line` (`:1627`) is `reissue_line` for the
  record's current state; `Reissue.change` (`:1618`) is the "leaving out X and naming O
  too" phrase.
- **Carry** (`flow._carry_finished`): the per-target loop is split. Pass 1 judges every
  target (`flow.py:1943` collects them); then every `squashed` / `squashed_drop` id on every
  target goes into the record, and each `squashed_drop` target into `dropping`
  (`:1989-1991`); pass 2 folds and prints. Each drop line names
  `rerun.next_line(cfg, tgt)` (`:2036`), computed only when a line of that target prints it
  (`_DROP_HINTS`, `:1548`), so `told` never claims a line nobody printed. Fixes base
  `flow.py:1868`, `:1946-1947`, `:1957`.
- **Fold stop** (`integrate._gone_branch`, `:1471-1489`): leaves its bundle out of the
  record, adds a drop on its own target when the record never counts, names the line via
  `next_line`, then appends `delete_step` for the other targets (and its own, when an
  earlier line dropped an edge there). Fixes base `integrate.py:1462`. Threaded through
  `fold` (`:368`, `:663`), `build_bundle_base` (`:772`, `:897`) and `_merge_published`
  (`:1349`, `:1366`).
- **`_runnable`**:
  - `unjudged` is gone. `here` = D is on this run's line now (`flow.py:877`: `on_line`
    names it, or `on_line` is None and a line exists); `judged` = that line had a recorded
    tip and was read (`:878-879`). "No recorded tip" and "D not on the line" are now two
    different facts, as the brief asked.
  - Carryable ids go into the record before anything prints (`:896-898`).
  - The drop step (`:899-929`) names `nxt`, the re-run's line on D's target: this run's
    line when the re-run is this batch, else the re-run's (`:909`). A stale line keeps
    today's text, plus "<change> gives the re-run another line: delete … as well" when the
    re-run is another batch. Otherwise the "not checked … delete it if it is there" step is
    given when the re-run is another batch or no tip was judged, **and** `_on_a_line_next`
    says the re-run may put D on a line (`:923`). This replaces base `flow.py:915-925`,
    which named `asked | carryable` with nothing taken out.
  - The "name O" hold appends `delete_step` (`:930`, `:947`). D's own drop is registered
    after that call (`:931-932`), so the hold names other targets' lines and D's own target
    only when an earlier line dropped an edge there; D's own drop step covers D.
  - `_on_a_line_next` reads the brief of every id of the re-run. One of those may be an id
    the old code never read: in the batch, but neither driven nor finished (a DISCONTINUED
    one keeps its `patch.diff`, so `state.state` never opens its brief). If that brief is
    not text, the read would raise and stop the run. So a brief that cannot be read counts
    as "may be on a line" (`flow.py:1212-1223`, the same `(OSError, ValueError)` catch as
    `_own_target`): fail closed, as the brief's rule asks. No case drives this branch: it
    needs a DISCONTINUED bundle with a binary brief, which the fixture has no helper for.
- **Docs** (`docs/07-crosscutting.md:835-853`, `:949-970`): which batch the lines name (all
  of the advice together, every target, named ids added); that each line names the batch as
  known when it prints and a later changing line names the new batch's line where an
  earlier line asked for a drop; "delete every line the run names"; what is left to the
  operator (a batch put together some other way is not covered, and nothing checks a
  continued line for a merge whose edge was dropped); and how the run decides a dependent
  may be on a line.

## Why the union of named lines covers every target

Take a target T where some line asks for an edge to be dropped, and B, the re-run all of the
advice gives at the end of the run.

1. If the last change to the batch came after T's first drop, T was in `dropping` when that
   change printed, and the changing line called `delete_step`, which names T's line for B
   unless a line already did. Every change calls it: the "name O" hold (`flow.py:930`) and
   every fold stop (`integrate.py:1482`). The carry changes the batch once, before any line
   of the run prints, and each of its drop lines names its target's line for the carry's
   full set.
2. If every drop on T came after the last change, each drop line saw B. The carry's and the
   stop's drop lines always name T's line for B. `_runnable`'s does when the forecast says
   D may be on a line, and the forecast never says no where the re-run's
   `_closure_members` would find a seam: every seam it can find other than D's own
   `Stacks on` / `Onto branch` is reached through an edge from D to a bundle of the re-run
   batch (`flow.py:1192` docstring).

So the union always holds T's line for B. Over-naming is possible (a line that does not
exist, or one D would not be put on); under-naming is not, for the re-run the advice gives.

## The test

`template/tests/test_stack_squash_merge.py`, appended to `ReissueCarry` (`:1845-2205`). Only
modules are imported (`re` added at `:42`); no symbol the change adds is used, so with the
production hunks reverted every case loads and fails on its assertions. Each case follows
the brief's definition of "every printed step" mechanically from the run's own stderr
(`_every_step`, `:1850`): it drops every edge any line asks to drop (from the brief named,
or from each bundle of the re-run naming it, `_drop_edges` `:1879`), deletes on origin every
line any line names to delete (skipping one not there), and re-runs the batch minus every
"re-issue without" id plus every "name" id (`_rerun`, `:1897`, drives the ids that are not
finished). The outcome is checked before the wording, so the red comes from the end result
wherever the end result is affected.

| Leg | Case | Red without the fix on |
|---|---|---|
| (a) literal: batch R, D | `test_a_conflicts_with_seam_is_told_its_line_was_not_checked` `:1946` | wording only (see below) |
| (a) on a line the re-run continues | `test_a_conflicts_with_seam_on_a_line_the_re_run_continues_is_built_on_the_merge` `:1957` | outcome |
| (a2) control | `test_a_bundle_held_for_nothing_else_is_not_told_the_line_was_not_checked` `:1641` | unchanged, green both ways |
| (b) two targets | `test_two_targets_each_name_the_line_without_every_id_of_both` `:1971` | outcome |
| (b2) carry then fold stop | `test_the_folds_stop_after_the_carry_names_the_line_without_both` `:2018` | outcome |
| stop with a counting record | `test_a_folds_stop_that_asks_for_no_drop_names_the_line_it_changes` `:2039` | outcome |
| (c) shape 3 | `test_an_id_to_name_past_a_drop_the_carry_asks_for_names_that_line` `:2058` | outcome |
| reviewer P2 | `test_an_id_to_name_on_one_target_names_the_line_it_changes_on_another` `:2086` | outcome |
| P2, two bases | `test_an_id_to_name_names_the_line_it_changes_on_each_base_with_a_drop` `:2113` | outcome |
| adversary, C first | `test_a_conflicts_with_on_the_named_ids_side_is_told_on_the_drops_line` `:2170` | outcome |
| adversary, D first | `test_a_conflicts_with_on_the_named_ids_side_printed_after_the_drop_names_it` `:2177` | outcome |
| `_runnable` past a carry removal | `test_a_drop_past_a_carry_that_re_issues_without_another_id_names_that_batchs_line` `:2185` | outcome |
| (d) changed subcase | `test_a_target_with_no_line_has_none_to_delete_and_no_recorded_tip_is_not_checked` `:1738` | wording |

### Shape 1's literal batch does not bite on the outcome

With batch `R, D` and D `Depends on: P` + `Conflicts with: R`, no drive-set bundle has a
plain `Depends on` to a finished id, so the carry never runs (`flow._reached`, base
`flow.py:1525-1547`) and neither run has a line: the re-run builds D from `main`, which has
the merge. The message defect is real (before: "drop issue_P from issue_D's brief, then
re-run" only), so the literal case is red on the wording and green on the outcome. The
Plan probe's "tip has merge: False" for this batch was most likely
`fx._ancestor(oid, "")` on an empty tip. The case at `:1957` adds E `Depends on: R`, so the
carry runs (and fails, mocked as the brief asks), the re-run continues the older line of
`R, D, E`, and D's `Conflicts with: R` puts D there: before the fix, D was built on that
line without P's merge.

### (d) Existing assertions

- **Changed:** `test_a_target_with_no_line_or_no_recorded_tip_has_none_to_delete` (base
  `:1732`), renamed `test_a_target_with_no_line_has_none_to_delete_and_no_recorded_tip_is_not_checked`
  (`:1738`). Its `{TARGET: (sb.LINE, None)}` subcase is a line with no recorded tip that D
  is on (`on_line` None). It expected drop-only. The brief says `unjudged` must mean only
  "no recorded tip", which is "this run did not check that line", and that the not-checked
  step is given whether or not D is held for anything else; it also counts `on_line` None
  with a line as "on a line now". So that subcase now expects the not-checked step naming
  `sb.LINE`. The other two subcases are unchanged, and all three still read the merge
  commit once. In production this state needs a squash hold with no recorded tip, which
  only a dry-run records, and a dry-run never makes a squash hold
  (`_uncounted_squash` returns "" for the stub publisher).
- **Not changed:** the brief's likely candidates `:1443`, `:1449`, `:1547`, `:1589` (base
  numbering) stay as they were and pass. `without` is kept in the order the carry judged the
  ids (targets sorted, then the order asked for), so "issue_P, issue_O" in `:1443` holds;
  the "naming issue_O too" phrase gives exactly the pinned "Naming issue_O too gives the
  re-run another line: delete … as well if it is there" and ", the line of a re-run naming
  issue_O too,".

## Refuting my own test

- **(a) Genuine red? Yes.** I ran the project's gate,
  `PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh`, which reverts only the
  production hunks (`git apply -R --exclude=tests/* --exclude=template/tests/*`) and keeps
  the test. Green leg: `Ran 128 tests … OK`. Red leg: `Ran 128 tests … FAILED
  (failures=12)`, then `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Ten of
  the twelve fail on the end result, for example `D built on pdca-integration/main-r7ee5fd40abfc
  at 61856f779d58, which lacks cea8f106…` (the reviewer's P2 case; the line name is fixed,
  the commit ids change from run to run); the literal shape-1
  case and the `:1738` subcase fail on the missing "delete … on origin" step. Before writing
  any production code I also ran the cases on the untouched base: the ten new ones I had
  then plus the changed one, 11 of 11 failed (9 on the outcome, 2 on the wording). The
  two-base case (`:2113`) came later; the gate's red leg covers it. After the gate, the
  worktree diff hashes the same as `patch.diff`.
- **(b) Production path? Yes.** Every new case drives `flow._drive_and_act` the way the
  existing `ReissueCarry` cases do (`_run`, `:587-603`): the real carry, `_base_plans`,
  `_runnable`, `_bundle_bases`, `integrate.fold`, `_gone_branch` and `merged`. Stubbed: the
  leaves (`_drive_wave`, `_publish_bundle`, `publish.draft_texts`) and `gh` (the module's
  `subprocess.run` stub). `integrate.fold` is mocked to fail only in run 1 of the two
  shape-1 cases, as the brief asks. The re-run is another real `_drive_and_act` call on the
  edited briefs and the real origin.
- **(c) Fixture includes the fault? Yes.** A real bare `origin` (`sb.StackFoldGit`); real
  squash merges (`git merge --squash` pushed to `main` / `release`); the older lines are
  made by the real `integrate.fold` and hold R (and S, Q, or R+O) without the merge; the
  records are real `Onto branch` records that `merged.counts_into` rejects (a counting
  `new-pr` record where the case needs one); the merged branches are deleted. Which lines
  get deleted and which batch is re-run come from what the run printed, not from the test.

## Other runs

- `template/tests/test_stack_squash_merge.py`: 128 OK (117 before the change).
- All `tests.test_flow_*`, `tests.test_integrate*` and `tests.test_merge*` (36 modules):
  `Ran 814 tests … OK` (mid-build; the T3 run below covers them on the final tree).
- T3 runner (`engine/scripts/run-suite.sh`) on the final tree, the one `patch.diff` holds:
  root suite `Ran 52 tests … OK`; driver suite (all of `template/tests`) `Ran 2957 tests …
  OK (skipped=2)`; `PDCA-EVIDENCE: root suite OK, driver suite OK`.
- C4 gate on the final `patch.diff`: green 128 OK, red 12 failures, `C4 PASS`.
- Docs, as CI's `docs-check.yml` runs them: `lint_docs: OK`; `render_site --check`: 70
  pages, link audit OK; `docs_links`: 629 links, 0 broken; `adr_index`: 14 ADRs, 0
  problems.
- Commit-ready: the target has no Python formatter or linter configured (no pre-commit
  config, no ruff/flake8/black settings, no hooks installed; CI lints only docs and checks
  the DCO sign-off, which publish adds). No added line is over 100 columns, matching the
  files; `git diff --check` is clean; all three Python files compile.

## What I ruled out, with costs

- **An end-of-run line naming the final re-run's line on every target.** It would also
  cover every print order. Cost: about 15 lines, but `_drive_and_act` leaves its wave loop
  five ways (`break` at base `flow.py:3358`, `:3398`, `:3477`, `:3518`, `:3535`) and can
  raise `PreflightError` after a wave's holds printed (`:3372`), so it needs a
  `try/finally` around the loop to be printed on every exit. I did not do it because the
  brief scopes the fix to what the existing three sites name ("the later stop names the
  full set instead"; no reprint), and `delete_step` gives the same union with no new kind
  of output: about 25 lines in `integrate.py` plus two call sites. Possible follow-up.
- **The exact forecast: ask `_closure_members` against the re-run's batch.** It needs the
  re-run's `built` and `finished` sets, and which bundles are COMPLETE when the re-run
  starts is not known while this run is still printing (later waves may complete more), so
  any such call is still a guess, and one that guesses "not finished" wrongly
  under-approximates. `_on_a_line_next` is 25 lines and a proven superset.
- **The adversary's one-liner `on_next = … or bool(adds)`.** It misses a dependent tied to
  a bundle built in this run, which the re-run then carries as a finished id: D
  `Depends on: Q, P`, Q built this run, no ids added. `_on_a_line_next` covers it for the
  cost of reading the briefs of the re-run's bundles, only for a held dependent with a
  squash-merged prerequisite whose line was not judged or is another batch's.
- **Making `_runnable` judge a whole wave before printing.** It would not help with order
  across waves or sites (the carry prints before wave 0, a stop after a wave); the record
  plus `delete_step` handles any order.
- **Recording a stop's bundle in `flow` instead of `_gone_branch`.** It needs an
  `IntegrationError` subclass carrying the id and a record call at each of three catch
  sites (about 15 lines), and the stop's own text must still name the line with the id
  left out, so `_gone_branch` would compute the same thing anyway. Kept in `_gone_branch`,
  with a comment.
- **Out of scope, as the brief says:** recording dropped prerequisites so a later run
  checks a continued line anyway (the root-cause option), merge mode, the `merged.py:123`
  wording, reprinting earlier carry lines.

## For you to decide

- **Fitness for purpose (the reviewer's standing NEEDS-HUMAN).** The fix is advice: it is
  safe only for the re-run the advice prescribes, with every named line deleted. A batch
  put together differently, or a skipped delete, can still build a dependent on a line
  without the merge, with no warning. The docs say so. Closing that needs the root-cause
  option above.
- **The forecast over-approximates on purpose.** A dependent with any tie into the re-run
  batch, even one the re-run would build on its own base, is told "this run did not check
  that line … delete it if it is there". And a "name O" line names the changed line on every
  target with a dropped edge, even if no dependent there would be on a line. Worst case: an
  extra delete of a line that is not there, or of one that did not need deleting (the next
  run starts a fresh line from the base).
- **A delete step can sit in another bundle's line.** In the reviewer's case, D (on `main`)
  is told by the carry to drop P; the line that names `main`'s changed line is E's "name O"
  hold (on `release`), which says "gives the re-run another line on main". Following the
  union, as the brief defines it, covers it; an operator reading only D's lines would not
  see it.
- **The literal shape-1 batch** builds D from `main` in the re-run, so that leg is proven on
  the wording; the outcome for shape 1 is proven by the `R, D, E` case.
- `Conflicts with: 865` stands: this patch rewrites `_runnable`'s hold lines
  (`flow.py:894-958`) and both `docs/07-crosscutting.md` paragraphs, which 865 also edits.
  Open PRs #907 and #906 touch the same doc and may need a rebase.

## Housekeeping

Scratch output I left inside the worktree, none of it tracked or in `patch.diff`: the
rendered docs site from the docs check (`.render-mISL/`), the C4 gate log (`.c4-run.log`)
and the T3 log (`.t3-run.log`). I created nothing outside the worktree and the bundle.

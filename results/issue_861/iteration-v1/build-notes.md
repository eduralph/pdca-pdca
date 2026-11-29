# Build notes — issue 861 / squash-recovery-names-every-line

Target: eduralph/pdca-harness @ `main`, worktree at `origin/main` 43b112c. Line numbers
below are on the patched tree unless marked "base".

## What the change does

The three places that print the squash/rebase-merge recovery advice now share one record
of "the re-run this run's advice prescribes so far", and every line they print names that
re-run's integration line.

- **The shared record**: `integrate.Reissue` (`template/src/pdca_harness/integrate.py:1519`)
  holds `without` (ids a line asked to re-issue without), `named` (ids a line asked the
  operator to name) and `dropped` (ids whose edges a line asked to drop). One per run,
  made in `flow._drive_and_act` (`flow.py:3341`) and passed to the carry (`:3346`),
  `_runnable` (`:3408`), `_bundle_bases` → `build_bundle_base` (`:3465`, `:1272`) and the
  in-run fold (`:3583`, through `_fold_lines` `:1425`).
- **The one computation** the brief asked for, beside `reissue_line`:
  `integrate.reissue_batch` (`integrate.py:1551`) = batch − without ∪ named.
  `reissue_line` (`integrate.py:1563`) now builds on it and says "naming X too" when ids
  are added. `flow._next_run` (`flow.py:1015`) is the `_runnable`-side wrapper: the line,
  a phrase saying how the re-run differs from this run ("leaving out issue_X and naming
  issue_O too"; empty when it does not), and the ids it adds.
- **Carry** (`flow._carry_finished`): the per-target loop is split in two. Loop 1 judges
  every target (`flow.py:1964` appends to `judged`); then every `squashed` /
  `squashed_drop` id on every target goes into the record (`:1971`); loop 2 folds and
  prints (`:1972`). Each DROP_PREREQ line names `reissue_line(..., rerun.without,
  rerun.named)` (`:2024`). This fixes shape 2 across targets (base `flow.py:1868`,
  `:1946-1947`, `:1957`).
- **Fold stop** (`integrate._gone_branch`): records its own id (`integrate.py:1470`) and
  names the line without the carry's ids and its own, with the named ids
  (`:1477-1479`). This fixes shape 2 carry-plus-fold (base `integrate.py:1462`).
- **`_runnable`**:
  - `unjudged` is gone. `here` = D is on this run's line (`on_line` set, or `on_line`
    None and a line exists for the target) (`flow.py:874`); `judged` = that line was
    actually read (`:876`). So "no recorded tip" and "D not on the line" are no longer the
    same flag, as the brief asked.
  - Carryable ids go into `named`, the out-of-batch drops into `dropped` (`:894-895`).
  - The squashed message names `_next_run`'s line, not `asked | carryable` (base
    `flow.py:916`, `:923`, the two sites the brief said not to copy). The not-checked step
    is given when the forecast says the re-run may put D on a line and either nobody
    judged that line or the re-run is a different batch (`:939`, `:952`). Forecast
    (`:939`): D on a line now, OR held for something else that may put it on one once
    built (unmet / conflict partners), OR D names (Depends on / Conflicts with) an id the
    re-run adds. This is the brief's over-approximation plus the "held for something else"
    case that `:1529` (`test_a_prerequisite_left_unbuilt_keeps_d_off_the_line_only_this_run`)
    already pins. A stale line still gets today's text, plus "<how it differs> gives the
    re-run another line: delete X as well" when the re-run is another batch (`:949`).
  - Shape 3: the plain "name O" hold now adds the delete step for the line naming O gives,
    when the run has asked for any edge to be dropped and D has no drop message of its own
    (`flow.py:909`).
- **Docs**: `docs/07-crosscutting.md:835-850` and `:946-959`. They say which batch the
  lines name (all of the advice together, every target, named ids added), that an earlier
  line may name a smaller batch so you delete every line named, and what is left to the
  operator: a batch put together some other way is not covered, and nothing checks a
  continued line for a merge whose edge was dropped.

## The test

`template/tests/test_stack_squash_merge.py`, appended to `ReissueCarry` (`:1846-2055`).
Only modules are imported (`re` added at `:42`), no new symbol. The cases follow the
brief's definition of "every printed step" literally: `_every_step` (`:1850`) reads the
run's own stderr, deletes on origin every `pdca-integration/…` line any line says to
delete (or names in `(for this batch without …: <line>)`), skipping ones not there, and
returns the re-run batch = batch − every "re-issue without X" + every "name X in the same
`pdca flow <ids>` command". The test only does the brief edits (the drops) by hand. So the
outcome checks are driven by what the run printed, not by lines I picked.

| Leg | Case | Red pre-fix on |
|---|---|---|
| (a) literal | `test_a_conflicts_with_seam_is_told_its_line_was_not_checked` `:1915` | wording (see below) |
| (a) biting | `test_a_conflicts_with_seam_on_a_line_the_re_run_continues_is_built_on_the_merge` `:1925` | outcome: D built on the old line without P's merge |
| (a2) | `test_a_bundle_held_for_nothing_else_is_not_told_the_line_was_not_checked` `:1641` | unchanged, stays green |
| (b) | `test_two_targets_each_name_the_line_without_every_id_of_both` `:1938` | outcome: D on main's old line without P's merge |
| (b2) | `test_the_folds_stop_after_the_carry_names_the_line_without_both` `:1973` | outcome: D without P's/A's merge |
| (c) | `test_an_id_to_name_past_a_drop_the_carry_asks_for_names_that_line` `:2003` | outcome: D on the R,O,D line without the merge |
| extra | `test_a_drop_past_a_carry_that_re_issues_without_another_id_names_that_batchs_line` `:2033` | outcome (the `_runnable` site with a carry removal, defect 2's "same fault is in `_runnable`") |

Each case checks the outcome first, then the wording, so the red comes from the end result
wherever the end result is affected.

### Shape 1: the literal batch does not bite — I added a variant

I ran the brief's literal shape 1 on the unpatched base first (batch `R, D`, D
`Depends on: P` + `Conflicts with: R`, fold mocked to fail). Result: run 1 prints only
"drop issue_P from issue_D's brief, then re-run" (the message defect is real), but the
re-run builds D from `main`: `seen["issue_D"] == ('', '')`. The carry only runs for a
plain `Depends on` edge to a finished id (`flow._reached`, base `flow.py:1525-1547`), and
nothing in batch `R, D` has one, so neither run has a line and the fold mock never fires.
The Plan probe's "tip has merge: False" was most likely `fx._ancestor(oid, "")` on that
empty tip, which is always False.

So: the literal case (`:1915`) checks the message (red pre-fix) and that D ends COMPLETE
from a `main` with the merge. The variant (`:1925`) adds E `Depends on: R` to the batch,
so the carry runs (and fails, mocked), and the re-run carries R onto the old line of
`R, D, E` and puts D there through its `Conflicts with: R` seam. Pre-fix that re-run built
D without P's merge; post-fix the run names that line and D is built on the merge. The
line named is the batch `R, D, E`'s, not `R, D`'s, because E is in the batch.

### (d) Existing assertions

- The brief's likely candidates `:1443`, `:1449`, `:1547`, `:1589` (base numbering) are
  **not changed** and stay green. I kept their wording on purpose: `_next_run`'s phrase
  for a named-only difference is "naming issue_O too", which gives exactly the pinned
  "Naming issue_O too gives the re-run another line: delete … as well if it is there" and
  ", the line of a re-run naming issue_O too,".
- **Changed: `test_a_target_with_no_line_or_no_recorded_tip_has_none_to_delete`** (base
  `:1732`), renamed `test_a_target_with_no_line_has_none_to_delete_and_no_recorded_tip_is_not_checked`
  (`:1738`). Its `{TARGET: (sb.LINE, None)}` subcase (a line with no recorded tip,
  `on_line` None so every bundle is on it) used to expect drop only. The brief says
  `unjudged` must mean only "line has no recorded tip", which is "this run did not check
  that line", and that the not-checked step is given whether or not D is held for anything
  else. So that subcase now asserts the not-checked step. The `{}` and other-target
  subcases are unchanged (no line → drop only), and all three still read the merge commit
  once (`merge_commit_reads == ["P"]`). In production this state does not arise with a
  squash hold: a line has no recorded tip only in a dry-run, where `_uncounted_squash`
  returns "" (stub publisher). Nothing was deleted.

## Refuting my own test

- **(a) Genuine red?** Yes. I reverted only the production hunks with the C4 gate's own
  method (`git apply -R --exclude='template/tests/*' patch.diff`) and ran the module:
  7 failures out of 123 (the 6 new cases + the updated subcase). Five fail on the end
  result, e.g. `D built on pdca-integration/main-ref1376602881 at b61184b38005, which
  lacks 0ed0ddc6ff50`. The literal shape-1 case and the subcase fail on the missing
  "delete … on origin" step. Then the project gate itself:
  `PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh` →
  green leg `Ran 123 tests … OK`, red leg `FAILED (failures=7)`,
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **(b) Production path?** Yes. Every case drives `flow._drive_and_act` as the existing
  `ReissueCarry` cases do: the real carry, `_base_plans`, `_runnable`, `_bundle_bases`,
  `integrate.fold` / `_gone_branch`. Stubbed: the leaves (`_drive_wave`, `_publish_bundle`,
  `publish.draft_texts`) and `gh` (the module's `subprocess.run` stub). `integrate.fold` is
  mocked to fail only in run 1 of the two shape-1 cases, as the brief asks.
- **(c) Fixture includes the fault?** Yes. Real bare `origin` (`sb.StackFoldGit`); real
  squash merges (`git merge --squash`, pushed to `main` / `release`); the older lines are
  made by the real `integrate.fold` and hold R (and S, or R+O) without the merge; records
  are real `Onto branch` records that `merged.counts_into` rejects; the prerequisites'
  branches are deleted. The re-run batch and the lines deleted come from the run's output.

## Other runs

- `template/tests/test_stack_squash_merge.py`: 123 OK with the fix.
- All of `tests.test_flow_*`, `tests.test_integrate*`, `tests.test_merge*` together:
  `Ran 814 tests in 111.902s OK`.
- Docs: `python3 docs/publishing/tools/lint_docs.py` → `lint_docs: OK`.
- Commit-ready: the target has no Python formatter, linter or pre-commit hook (no
  `.pre-commit-config.yaml`, no ruff/flake8 in `.github/workflows`; CI lints only docs).
  New lines are ≤ 100 columns, matching the files.

## What I ruled out, and why

- **Rewriting the fold's stop message in `flow` instead of plumbing `reissue` into
  `integrate`.** The stop is an `IntegrationError` whose text `flow` prints as is
  (`flow.py:3588`). Fixing it there means parsing and replacing the
  "(for this batch without …: <line>)" part of an exception string. The plumbing is one
  keyword through `fold`, `_merge_published`, `_gone_branch` and `build_bundle_base`
  (4 signatures, 3 call lines in `integrate.py`, 3 in `flow.py`). I chose the plumbing.
- **Making `_runnable` two-pass** (judge every bundle of the wave, then print), so a
  bundle printed before another bundle's "name O" still sees O. The print block is about
  120 lines (`flow.py:891-1010`) reading ~17 per-bundle locals; moving it under a second
  loop means carrying those in a tuple per bundle. Instead, any "name O" line printed
  while the run has asked for a drop names the line naming O gives (`flow.py:909`), so the
  union of named lines covers it whichever bundle prints first, which is the rule the brief
  already relies on for the carry.
- **A fourth, end-of-run line naming the full re-run's lines.** It would guarantee the
  union in every order with about 15 lines of code, but it adds a new kind of output, and
  the brief frames the fix as the three existing sites agreeing. Listed here as a possible
  follow-up.
- **Out of scope as the brief says**: the root-cause option (recording dropped
  prerequisites so a later run checks the line anyway), merge mode, the `merged.py:123`
  wording, reprinting earlier carry lines.

## For you to decide

- The forecast is an over-approximation on purpose. A "name O" line gets the delete step
  whenever the run asked for any edge to be dropped, even when that bundle has no dropped
  edge itself (it may be another dependent's re-run line that changes). Worst case: an
  extra "delete X if it is there".
- In shape 3 the delete step for the `R, O, D` line is printed in D's "name O" hold line,
  not in P's carry line ("the message that asks for the drop"). The carry prints before
  wave 0 and cannot know O yet; the brief allows an earlier line to name the smaller set.
- The carry now judges every target before folding any. Between judging target B and
  folding it, target A is folded. The fold of B still refuses a line that moved since it
  was judged (`folded_this_run={tgt: tip}`), so nothing is lost, but the window is a
  little longer.
- `Conflicts with: 865` stands: this patch rewrites `_runnable`'s hold lines
  (`flow.py:886-960` here) and `docs/07-crosscutting.md`, which 865 also edits. Open PRs
  #907 and #906 touch the same doc and may need a rebase.

## Housekeeping I got wrong

While probing I created two stray files and did not delete them (cleanup is the
harness's): an empty untracked `template/tests/test_stack_squash_merge.py.probe_unused`
in the worktree, and a scratch copy of the test module at `/tmp/probe_src.py`, which is
outside the roots I was given. The wide test run also wrote its log to an untracked
`.wide-run.log` in the worktree root. None of them is in `patch.diff` (it is `git diff`
of tracked files only; the four files are listed by `git apply --numstat`).

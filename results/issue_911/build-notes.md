# Build notes — issue_911 (squash hold: not-checked step for a dependent on a line by a seam)

## Base

The worktree is the stacked base `pdca-integration/main-r779a4b382b38` at 69ebb8d
(`stack-base` / `stack-base-tip` in this bundle). It holds #865's integration (69ebb8d) on top of
43b112c, so line numbers differ from the brief's `origin/main` 43b112c citations. All `path:line`
below are on 69ebb8d after the patch, unless marked "base".

| Brief cite (43b112c) | On this base (69ebb8d, base) |
|---|---|
| `flow.py:865-873` (judge / `unjudged`) | `flow.py:1298-1307` |
| `flow.py:915` (`elif (unjudged and unmet) or carryable:`) | `flow.py:1362` |
| `flow.py:3317` / `:3336` (`on_line`) | `flow.py:3929` / `:3948` |
| `docs/07-crosscutting.md:935-941` | `docs/07-crosscutting.md:1012-1015` |
| test `:1501`, `:1529`, `:1635` | `test_stack_squash_merge.py:1501`, `:1529`, `:1635` (base, same) |

## The change

`template/src/pdca_harness/flow.py` (`_runnable`):

- `:1246` — new flag `unchecked`: "d is on a line now, and this run did not judge it". This is
  a separate fact from `unjudged`, which stays as it was (it is set when the line was not judged
  *and also* when d is off the line).
- `:1302-1304` — `here = d.name in on_line if on_line is not None else line is not None`: d is
  on a line this run. With `on_line` a set (stack mode with own bases, `flow.py:3929`), that is
  membership. With `on_line` None (every bundle on the line), it is "the target has a line".
  This keeps the judging condition as it was: `line and line[1] and here` is the same as the old
  `line and line[1] and (on_line is None or d.name in on_line)`, because `line[1]` truthy
  implies `line is not None`.
- `:1312-1316` — in the "not judged" `else`, also set `unchecked = unchecked or here`.
- `:1371` — `elif (unjudged and unmet) or carryable or unchecked:`. Today's condition is kept
  and the new one is OR'd on, as the brief's Scope asks. Leg a3 (`unjudged and unmet`) keeps its
  step, and nothing that gets the step today loses it. The line named is unchanged
  (`integrate.integration_branch(cfg, base, asked | set(carryable))`, `flow.py:1372`). The
  carryable naming at `:1373-1374` / `:1378-1381` is untouched (#912's).
- Docstring `flow.py:1146-1150`: rewrote the sentence that said the step came "because the
  bundle is held for something else too".

`docs/07-crosscutting.md:1012-1018`: the "because it is held for something else too" sentence
now says the step goes to a dependent on the run's line by any seam whenever the line was not
checked, held for anything else or not, and also (as today) to one kept off the line only this
run because a prerequisite it names was left unbuilt (leg e1).

Dry run: unaffected. `_uncounted_squash` returns "" for a stub publisher (`flow.py:1546`), so
the squash branch is never reached. Merge mode: same (`cfg.wave_mode != "stack"` at `:1546`).

## Tests (`template/tests/test_stack_squash_merge.py`)

Added:

- `_conflicts_with_r` (`:1547`): D with `Depends on: P` and `Conflicts with: R`.
- `test_a_seam_with_no_other_hold_is_told_the_line_was_not_checked` (`:1554`): **leg (a) as
  the brief writes it.** Batch `R, D`, R finished and named, older line of `R, D` holding R, P
  squash-merged with an onto-branch record, fold mocked to fail. Asserts D is not built, D's one
  hold line names the line, says "this run did not check that line" and "delete … on origin if
  it is there". It then follows exactly the steps that line prints (drop P; delete the line only
  if the line says so; re-run `R, D`) and asserts D is COMPLETE with P's merge commit in
  `fix/D`.
- `test_a_seam_whose_line_a_re_run_continues_is_built_on_the_merge` (`:1581`): the same, with E
  (`Depends on: R`) in the batch `R, E, D`. **This is the case that shows the real harm.** See
  "Plan's repro was partly hollow" below.

Updated (not deleted), per criterion (d):

- `test_a_target_with_no_line_or_no_recorded_tip_has_none_to_delete` is renamed
  `test_a_target_with_no_line_has_none_to_delete_and_one_with_no_tip_is_not_checked` (`:1794`).
  Its `{}` and other-target subtests are unchanged: drop step only. Its
  `{TARGET: (sb.LINE, None)}` subtest used to assert "drop step only". It now asserts the
  not-checked step, naming `integration_branch(cfg, "main", ["issue_D"])`.
  Why: with `on_line` None every bundle is on the line, and a line with no recorded tip was not
  checked. The brief's Invariant lists "no recorded tip" as a "not checked" case, and its Scope
  names "`on_line` None with a line for the target in `lines`" as "on a line now". So this is
  the assertion the brief's rule deliberately replaces. In production that state is only
  reached in a dry run (`folded_tips` gets no tip), and a dry run never reaches the squash
  branch (`flow.py:1546`), so no real run's output changes here. The comment in that test
  ("a dry-run records no tip") was moved to describe the state it now pins.

Controls, unchanged and green: a2 `test_a_bundle_held_for_nothing_else_is_not_told_the_line_was_not_checked`
(`:1697` after the patch; `on_line` None, no `lines` → `here` False → drop step only), a3
`test_a_prerequisite_left_unbuilt_keeps_d_off_the_line_only_this_run` (`:1529`; still via
`unjudged and unmet`), `test_a_bundle_not_on_the_line_is_not_told_to_delete_it`,
`test_a_dependent_built_from_the_base_has_no_line_to_delete`, and the judged-line cases.

## Plan's repro was partly hollow (for the human)

The brief's leg (a) says that after the drop alone, "D is COMPLETE and
`fx._ancestor(oid, seen["issue_D"][1])` is False". I checked this on the base with the fix
reverted. In the batch `R, D` shape, `seen["issue_D"]` is `("", "")`: D is built from
`origin/main`, and `fix/D` **does** have P's merge commit. The Plan's `_ancestor` check was
False only because the tip passed in is the empty string.

Why: a finished id is carried only from a plain `Depends on` edge. The `Conflicts with: R` seam
keeps D "on the line" (`_closure_members`), but nothing carries R, so the re-run has no line
and D falls back to the base. In that exact shape, the pre-fix harm is only the missing step in
D's hold line. The end result is already correct.

The real harm needs something that *does* carry R: a batch-mate with `Depends on: R`. Then
the re-run's carry continues the older line, D's seam keeps D on it, and D is built on the old
tip without the merge. The second new test pins exactly that, and its pre-fix failure is on the
end result, not on wording:

```
AssertionError: False is not true : D built on a line without P's merge commit
```

I kept the brief's literal leg (a) too, because the Success criterion names it and asks for
the hold line's wording. Its pre-fix failure is on the wording (no delete step). Its
end-result assertion passes both before and after the fix.

## Refute-your-own-test (forced)

- **(a) Genuine red?** Yes. I reverted only `template/src/pdca_harness/flow.py`
  (`git checkout -- flow.py`, test and docs left in place) and ran
  `cd template && PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge`:
  `FAILED (failures=2)` before the E variant was added (leg a: "'delete
  pdca-integration/main-ref1376602881 on origin' not found in … drop issue_P from issue_D's
  brief, then re-run."; the updated no-tip subtest: same). The E variant on its own, reverted:
  `AssertionError: False is not true : D built on a line without P's merge commit`. With the
  fix re-applied all three pass. Note: the test module imports only modules, no new symbol, so
  it loads and fails on assertions when production is reverted.
- **(b) Production path?** Yes. Both new legs drive `flow._drive_and_act` (via `ReissueCarry._run`)
  on the `StackFoldGit` real-git fixture, with only `gh` (`subprocess.run` stub), the Do leaf
  (`_drive_wave`), `_publish_bundle` and `draft_texts` stubbed, as the existing `ReissueCarry`
  cases do. `_runnable`, `_base_plans`, the carry and the real fold (second run) are all
  production. The first run's fold is mocked to raise `IntegrationError`, as the brief asks and
  as `test_a_fold_that_failed_leaves_the_line_not_checked` does.
- **(c) Fixture includes the fault?** Yes. The older line is really on origin (`fx._has(line)`
  asserted), it really lacks P's merge commit and head (`_line_older_than_the_merge` asserts
  both), P is really squash-merged with a never-counting onto-branch record, and in the E
  variant the re-run really continues that line (`seen["issue_D"][0] == line`, "carried
  issue_R" asserted). The test follows only the steps the printed line gives: it deletes the line
  only if the line says to, so pre-fix it keeps the stale line and ends on it.

## Runs

- With the fix: `tests.test_stack_squash_merge` plus all 23 `tests/test_flow_*.py` modules:
  `Ran 585 tests … OK`.
- Runner: the brief's repro / C4 form (`cd template && PYTHONPATH=src python3 -m unittest …`),
  wrapped in `timeout`. The C4 script `engine/scripts/run-verify.sh` runs the same module that
  way.

## Commit-readiness

pdca-harness has no `.pre-commit-config.yaml`, no `core.hooksPath`, no non-sample git hooks,
and no ruff/flake8/black config. `git diff --check` is clean, both Python files `py_compile`,
and no added line is over 100 characters (the file's existing width).

## Housekeeping

`template/.flow911.diff` (untracked, inside the worktree) is a scratch copy of the production
hunk that I used to revert and re-apply `flow.py` for the red run. It is not in `patch.diff`.
I left it for the harness to clean up, since removing files is not mine to do.

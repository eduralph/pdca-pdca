## Summary
**User impact:** In stack mode, when you re-run a batch after a prerequisite's PR
has merged into `main`, the dependent that was waiting on it is held again, every
time. The run keeps building on the integration line an earlier run left behind,
and that line never picks up the newer `main`. The only way out today is to delete
the line on origin by hand and re-run, which throws away everything the line had
collected.

This PR makes a re-run bring that line up to date with `main` before it builds
anything. It adds one merge commit on top and never rewrites the line. The waiting
dependent then builds. When the update can't be kept safely, the run says so on
one line and tells you what to do.

Reported in [#893](https://github.com/eduralph/pdca-harness/issues/893).

## What to look at
- **The core change:** before the first wave, the step that carries finished work
  onto a line that already exists on origin now merges `main` into that line first.
  This is the only caller that turns the update on. Folds during the run and runs
  that start a fresh line don't change.
- **The fallback:** the fold tries the bundles twice, once on the updated line and
  once on the line as found. It keeps the updated line unless that would leave off
  a bundle the old line could take. Nothing is pushed until one attempt is chosen,
  and only that attempt's messages are printed.
- **To try it:** run `template/tests/test_flow_continued_line_refresh.py`. The first
  case, `test_a_re_run_brings_the_line_up_to_date_and_builds_the_dependent`, is the
  reported scenario: a line on origin, a prerequisite merged into `main` later, and a
  re-run that now builds the dependent.

## Root cause
When a re-run carries finished work, `integrate.fold` continues the line from its
tip on origin and merges only the bundles into it
(`template/src/pdca_harness/integrate.py:596-616` on `main`). Nothing ever merges
the base into a continued line. So the #655 check
(`template/src/pdca_harness/flow.py:931-942`) holds a dependent whose prerequisite
merged after the line was cut, and it gives "delete the line on origin" as the only
step.

## Fix
- **`integrate.py`:** `fold` takes a `refreshed` set, and only the carry passes it.
  When the set is passed and the line on origin lacks `origin/main`:
  - **Two attempts.** The bundle passes run once on the line as found (exactly
    today's fold) and once on the line with `origin/main` merged in. The merge works
    like `_take_in_base`: one signed-off merge commit, judged with the existing
    `_undone_paths`. Each attempt has its own state and stderr buffer.
  - **Choosing.** The refreshed attempt stands unless it leaves off a bundle the
    found-line attempt took.
  - **Once, on the chosen tip:** the clash judgement, the push and the warning
    run once. The warning prints only after the push succeeds. If the fold stops,
    the warning says that nothing was pushed.
  - **The removal warning** says a file came from the base only when every
    bundle's commits could be read. `_owned` now reports owners it couldn't read so
    the warning can check this.
- **`flow.py`:**
  - `_carry_finished` turns the refresh on, both for real runs and dry runs.
  - A red re-gate after a kept refresh says the run merged the base into the line
    and gives the delete-the-line step.
  - The #655 and #626 hold texts now say that a re-run with the same ids brings
    the line up to date. They keep `delete {branch} on origin, then re-run` as the
    other way out.
- **`merged.py`:** its "could not read PR state" line goes through the same
  per-attempt buffer, so it isn't printed twice.
- **`docs/07-crosscutting.md`:**
  - The carry and stack-line paragraphs describe the refresh.
  - Each kind of dropped refresh is listed with what to do.
  - A "Known limits of the refresh" paragraph is added.
- **Existing tests** in `test_flow_merged_prereq_on_line.py` and
  `test_stack_squash_merge.py` that relied on the old behaviour (a continued line
  without the merge, and the delete step in the hold) are updated.

**Known limits, documented and not fixed here:**
- The check for removed work misses a revert of a bundle's lines when the base
  also edits that file.
- The line's cut point never moves past a refresh. So once the base deletes or
  renames a file it added after the cut, every later refresh of that line is
  dropped, until #894 or until the line is deleted.
- A kept refresh is pushed before the re-gate, so a red `main` makes the carry
  red until `main` is fixed or the line is deleted.
- One case is worded too strongly. Say an out-of-batch prerequisite's merge
  reached the line through a refresh, and `main` later reverted it. The warning
  can then say that deleting the line "loses no bundle's work", but the next
  dependent would be built without that prerequisite's work.

## Verification
- **Claim:** a re-run that continues a line on origin builds the dependent on a tip
  that has `origin/main` and the line's old tip, pushed without force, and the
  dependent is not held.
  - **Checked:** the defect is at `template/src/pdca_harness/integrate.py:596-616`
    and the hold at `template/src/pdca_harness/flow.py:931-942` on `main`.
  - **Test:**
    `test_a_re_run_brings_the_line_up_to_date_and_builds_the_dependent`
    (`template/tests/test_flow_continued_line_refresh.py:272`). It fails before
    the fix (the dependent is held for the missing merge) and passes after it.
- **Claim:** when the refresh can't be kept, the result matches today's and one
  warning gives the step for the cause.
  - **Test:** the same file covers each cause:
    - a conflict, `:307`;
    - removed work, `:351`;
    - a file that came from the base, `:372`;
    - an unreadable owner, `:402`;
    - a branch that conflicts only with the updated line, `:426`;
    - a skip the refresh didn't cause, `:446`;
    - a hold inside the refreshed attempt, `:478`;
    - failed git steps, `:499`, `:603-619`;
    - a refused push, `:550`.
- **Claim:** errors that stop the fold still stop it, and nothing is pushed.
  - **Test:** `:1026` (the line can't be put back) and `:1037`, plus the "fold
    that stops" cases at `:849-921`.
- **Claim:** nothing changes where the refresh doesn't apply.
  - **Test:** a line that already has the base, `:966`; a dry-run wave fold, `:980`;
    a re-run with no carry, `:1055`. All three pass before and after the fix.
- **Claim:** the red re-gate and hold texts are right.
  - **Test:** `:941`, `:998`, `:1012`.
- **Suites:**
  - Before the fix (production files reverted, tests kept): 31 of the 34 new tests
    fail on assertions, with no import errors. The 3 that pass are the "nothing
    changes" cases above.
  - After the fix: all 34 pass.
  - The full driver suite passes: 2,981 tests, 2 skipped.
  - Docs lint, the site render and link audit, the relative-link check and the ADR
    index check are all clean.

Fixes #893

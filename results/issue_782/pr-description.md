## Summary
**User impact:** when you run a batch with `pdca flow` in stack mode, two issues in the
same wave can both be accepted and get draft PRs even though their changes conflict. You
only find out after both PRs are open: the run either stops with the later issues unbuilt
(the original #395 report: four conflicting PRs, nine issues never built), or, since #674,
it holds one of them back — but its PR is already up and has to be dealt with by hand.

This PR moves that check to sign-off. When you accept an issue in a wave that is followed
by a fold, the run first checks it against the issues of the same wave you already
accepted. If it would conflict, the accept is refused, no PR is opened, and the sign-off
summary gets an open row naming the other issue(s) and the shared files. Everything else
in the wave is published as before. Part of #395.

Reported in [#782](https://github.com/eduralph/pdca-harness/issues/782).

## What to look at
- **The behaviour, in the user docs.** The new paragraph in the stack-mode section of
  `docs/07-crosscutting.md` (starts "In a wave the fold runs after") is the full user
  contract: what is checked, what a refusal looks like, how to override it (tick the row,
  accept again), what happens when the check itself cannot run, and which runs are not
  affected (the last wave, one-wave runs, `--no-publish`, merge mode, dry runs, and the
  standalone `pdca signoff --accept`).
- **Where the refusal happens.** `flow._apply_decision` calls the new check right after
  the existing refusal for open NEEDS-HUMAN rows, before anything is recorded.
- **How the check decides.** `integrate.same_wave_clash` builds the commits publish would
  push and runs the fold's existing conflict rule on them. It never pushes anything.
- **Try it.** Set up two issues in wave 0 whose patches edit the same lines of one file,
  with a third issue in wave 1, and accept both. The first is published. The second
  stays `AWAITING_SIGNOFF` with a row naming the first, and the wave-1 issue still builds.
  `test_a_conflicting_sibling_is_refused_and_the_later_wave_builds` does exactly this on
  real git.

This is a large change (about 180 KB of diff, most of it tests). The size comes from the
edge cases the user docs list: override, retry after a failed check, a sibling that
publish can no longer push, a refused issue that is re-planned, and a parked issue across
runs. Each has its own test.

## Root cause
The fold that runs after each wave is the only place that compares the branches of one
wave, and it only runs after every accepted issue is published. Sign-off accepted each
issue on its own, so a conflict between two issues of the same wave could not show up
until both PRs existed.

## Fix
- `template/src/pdca_harness/flow.py:212` — on accept, `_same_wave_refused` (`:283`) runs
  the check. A conflict refuses with a row naming the partners and files
  (`_refuse_conflict`, `:380`). A check that cannot complete refuses with a separate row
  that names no cause; the cause goes to stderr (`_refuse_unchecked`, `:409`). Ticking
  that row means "run the check again", never "accept without it": if it fails again, the
  row is re-opened (`signoff.reopen_needs_human_item`, `signoff.py:218`).
- `template/src/pdca_harness/integrate.py:775` — `same_wave_clash`. It builds each
  bundle's would-be commit (its patch applied where publish cuts its branch,
  `_would_be`, `:918`), merges the already-accepted ones in name order onto the line as the
  fold will find it (the run's line tip for that target, else the base), and applies the
  fold's existing rule (`_held_by`, `:2211`) via `_wave_holds` (`:1020`). It runs in the
  fold's integration worktree, under the fold's lock, and puts the tree back on every exit.
- An accepted sibling that publish will never push is left out of the check and named on
  stderr. Exactly three tests decide that, and each reads only the sibling's own inputs:
  publish has no ref to cut its branch from, that ref no longer exists, or its patch no
  longer applies there. Any other failure while building a sibling refuses the candidate,
  so a broken worktree can never make every sibling look unbuildable and let the
  candidate through unchecked.
- The check removes the files its own apply added, including git-ignored ones
  (`_paths_added` / `_remove_added`, `integrate.py:990`, `:1005`), so building the same
  sibling twice in one run does not fail on its own leftovers. Files it did not write are
  never removed.
- `template/src/pdca_harness/publish.py:777` — `cut_base` is pulled out of `publish()` so
  the check and publish pick the same ref to cut from.
- A refused bundle gets one more sign-off session per run, then is parked and named at the
  end of the wave. An iterate-plan recorded for it while the row is open is applied at the
  start of the next run (`_park_replan` / `_unpark`, `flow.py:520`, `:540`), so the new
  brief's `Conflicts with` / `Depends on` orders it.
- `docs/07-crosscutting.md:792-841` documents all of the above.

## Verification
- **Claim:** a same-wave conflict is refused at accept; the partner is published; later
  waves still build.
  **Checked:** `flow.py:212`, `integrate.py:775-917`.
  **Test:** `test_a_conflicting_sibling_is_refused_and_the_later_wave_builds`
  (`template/tests/test_flow_same_wave_accept_trial.py:549`). The refused bundle is not on
  origin, `gh pr create` is never called for it, and the run exits 1.
- **Claim:** in a middle wave the check merges onto the line tip, not the base.
  **Test:** `test_in_a_middle_wave_the_check_merges_onto_the_line_tip` (`:568`).
- **Claim:** same file, different lines is not a conflict.
  **Test:** `test_a_shared_file_that_merges_cleanly_is_accepted` (`:697`).
- **Claim:** order does not matter; the one accepted first is kept.
  **Test:** `test_whichever_is_accepted_first_is_kept` (`:710`).
- **Claim:** ticking the row overrides in the same run, and the fold then holds as before.
  **Test:** `test_a_ticked_conflict_row_overrides_in_the_same_run` (`:727`).
- **Claim:** a check that cannot complete refuses, and a tick only retries.
  **Test:** `test_a_check_that_cannot_complete_refuses_and_a_tick_only_retries` (`:774`).
- **Claim:** a sibling whose patch no longer applies is left out, which matches the step
  where publish itself would fail for it.
  **Test:** `test_a_sibling_whose_patch_no_longer_applies_is_left_out_of_the_check`
  (`:968`).
- **Claim:** an ignored file a sibling's patch adds is cleaned up between checks, and an
  unrelated ignored file is kept.
  **Test:** `test_an_ignored_file_a_siblings_patch_adds_is_removed_after_each_build`
  (`:1169`).
- **Claim:** the last wave is not checked.
  **Test:** `test_the_last_wave_is_not_checked` (`:1438`).
- **Red/green:** every test goes through `flow.flow_ids` and the real accept path on real
  git, with only `gh`, the build step and publish's push stubbed. With the production
  changes reverted, 34 of the 36 tests in the new module fail on assertions (0 errors).
  The two that pass both ways cover behaviour that is meant not to change: a clean merge
  of a shared file, and the last wave. With the patch, all 36 pass. The full offline
  driver suite passes (2982 OK, 2 skipped), and the docs lint and site render are clean.

## Known limits (follow-ups, not in this PR)
- `_remove_added` puts every path a patch adds on one `git clean` command line. A patch
  that adds roughly 40,000 files or more goes over the OS argument limit. The check then
  refuses as "could not complete" (it fails closed; nothing gets through unchecked). The fix
  is to pass only the paths that are still untracked, or to split the list.
- The cleanup on the error path of `_would_be` is correct but no test covers it yet.
- A refusal row naming a partner whose own publish later fails stays open until the next
  run. Messages avoid pointing at a PR that may not exist.
- A conflict with work an earlier wave already put on the line is still caught only at the
  fold, as before.

Fixes #782

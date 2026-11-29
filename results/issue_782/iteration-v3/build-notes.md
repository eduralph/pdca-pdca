# Build notes — #782 same-wave conflict refused at accept (iteration 3)

Target: `eduralph/pdca-harness @ main`, worktree at `565b373` (`origin/main`, the same base as
iterations 1 and 2). The brief cites lines against `3c11556`; `main` has moved since, so every
citation below says which tree it is on: "base" = `565b373`, otherwise the patched file.
Mapping for the brief's anchors: `_apply_decision` :134 → base `flow.py:134` → patched
`flow.py:152`; `_drive_wave` :2447 → base `flow.py:2830` → patched `flow.py:3252`;
`_drive_and_act` :3021 → base `flow.py:3092` → patched `flow.py:3549`, its `_SameWave` gate at
`flow.py:3882`; `_held_by` :1785 → base `integrate.py:1855` → patched `integrate.py:2064`;
`_trial` :2095 → base `integrate.py:2165` → patched `integrate.py:2374`; publish
`checkout_base` :259-265 → patched `publish.py:262`; `_build_all` :526-540 → base
`flow.py:526-540` → patched `flow.py:945` (body unchanged); docs same-wave paragraph :719-735
→ patched `docs/07-crosscutting.md:792-831`; exit-code paragraph :736-746 → patched `:844-849`.

This iteration starts from the iteration-2 patch (applied unchanged on `565b373`) and fixes
the one implementation finding the carry-forward names. Everything else in the design stands;
it is summarised further down with patched line numbers. The reasoning behind iterations 1
and 2 is in `iteration-v2/build-notes.md`.

## The carry-forward: the park marker went before the re-open succeeded

**Finding** (code review, iteration 2): `_unpark` deleted the park marker *before*
`driver.run_issue` re-opened the bundle, and ran that call under `_isolate`, which swallows
the error. A re-open that raised left the bundle `ITERATE_PLAN` with no marker. Then this
same run's `_build_all` re-planned and rebuilt it inside a wave its OLD brief had set, which
is what the park exists to prevent.

**Fix** (`template/src/pdca_harness/flow.py:536-573`, `_unpark`):

- A stale marker (bundle no longer `ITERATE_PLAN` when the run takes it on) is still just
  removed (`flow.py:556-559`), as before.
- Otherwise the re-open runs first (`flow.py:563`), and the marker is removed only once the
  bundle reads `UNPLANNED` (`flow.py:571-573`).
- If the re-open fails and the bundle is still `ITERATE_PLAN`, the marker stays, `_unpark`
  returns False and prints one line saying the iterate-plan stays parked and the next run
  tries again (`flow.py:564-570`). `_isolate` has already printed what failed.
- With the marker kept, the existing park handling takes over unchanged:
  - `_replan_parked` (`flow.py:607`) keeps the bundle out of `_build_all` (`flow.py:3299`).
  - `_settled` (`flow.py:616`) keeps the wave from waiting on it.
  - `_report_same_wave` (`flow.py:635`) names it at wave end ("…the next `pdca flow` run that
    drives it re-plans it first").
- All three intake paths get this, since all of them go through `_unpark`:
  - `flow_ids` (`flow.py:4315`).
  - The sweep, via `_replan_unparked` (`flow.py:4186`). The bundle never joins `reopened`, so
    it stays in the sweep, parked.
  - Adoption (`flow.py:3160`).

Text kept in step with the code:

- `_unpark`'s docstring says why the order matters (`flow.py:537-552`).
- `_replan_unparked`'s docstring says a failed re-open stays in, parked (`flow.py:586-588`).
- The `state.SAME_WAVE_PARKED` comment now says "archives the attempt, only then removes this
  marker" (`state.py:76-84`).
- One docs sentence: "If that archive fails, the bundle stays parked in that run too, and
  the run after it tries again" (`docs/07-crosscutting.md:823-824`).

**Why "remove only after success" and not "put it back on failure"** (the review offered
both): putting it back leaves a window with no marker. A `^C` in that window (which `_isolate`
lets through on purpose) would lose the park, and the put-back write can fail on its own.
Removing only after success has no window: a `^C` during the re-open now leaves the marker in
place for the next run. Both are about the same size; this one has no window.

## The regression test

Two new legs in `template/tests/test_flow_same_wave_accept_trial.py`, plus two helpers:

- `_re_open_fails_once` (`:864`) makes the REAL `driver.run_issue` raise from its archive step,
  `driver._archive_iteration`, once for issue_11. It raises before anything moves, the way a
  permissions error would. Any later archive works.
- `_still_parked` (`:880`) asserts the run that hit the fault left 11 parked:
  - 11 is `ITERATE_PLAN` on disk and in the results, with its marker, and nothing archived.
  - It was not re-planned (neither by the Plan step nor in a wave), not in any build of that
    run, offered no session, and not published.
  - stderr names the injected error, says "stays parked", and has the wave-end "re-plans it
    first" line; the pass budget is never named.
  - The rest of the run went on: 13 published, 21 (which depends on 11) waits as PLANNED,
    rc 1.
- `test_a_parked_bundle_whose_re_open_fails_stays_parked_for_that_run` (`:904`):
  - Run 1 parks 11 (the existing leg-(i) helper).
  - Run 2 (`flow_ids` over 11, 13, 21) hits the fault and is checked with `_still_parked`.
  - Run 3, with the fault gone, removes the marker, re-plans 11 in the run's Plan step before
    any build, then builds 11, offers it a fresh session and publishes it. This reuses
    `_replanned_before_its_waves`, which now takes the run number (`:831`). 21 is published
    too.
- `test_a_sweep_keeps_a_parked_bundle_whose_re_open_fails_parked` (`:917`): the same run 2 as
  a `--from-csv` sweep (`flow.flow_batch`), so the `_replan_unparked` path is covered.

**Red against the code with the defect.** I swapped in iteration 2's `flow.py` (the only
behavioural difference from this iteration is `_unpark`) and ran the C4 wrapper's green leg:
both new legs FAIL with `AssertionError: 'COMPLETE' != 'ITERATE_PLAN'`, and the other 21 pass.
Run 2's stderr there shows the reviewer's scenario exactly:

```
flow: issue_11 — re-opening for Plan failed (PermissionError: injected: …); skipping this bundle (left ITERATE_PLAN)
→ issue_11: iterate-to-Plan — archiving the attempt to iteration-v1/, re-planning…
→ issue_11: Check — running gates…
→ issue_11: assembling SUMMARY…
```

So 11 was archived, re-planned, rebuilt and checked inside a wave its old brief had set, and
then accepted and published. With the fix it stays parked.

## What I ruled out

- **Keeping the bundle out of the run for ANY failed re-open**, including an archive that
  stopped part way and left it, say, PLANNED with its old brief. That would mean making
  `_replan_parked` (`flow.py:607`) "marker present", whatever the state. It breaks a
  different double fault: when the marker cannot be removed after a successful re-open, the
  re-planned bundle would never be built. It also buys nothing in the next run, because
  intake clears a marker on a bundle that is no longer `ITERATE_PLAN` (`flow.py:556-559`).
  Finishing a half-done archive from `_unpark` would mean calling
  `driver._archive_iteration` (base `driver.py:457-494`) from flow, reaching into the
  driver's own archive for a failure that already behaves the same on `main`. On `main`, an
  in-run iterate-plan whose archive fails part way (`_apply_decision` → `driver.run_issue`
  under `_isolate`) is also driven from wherever the renames stopped. So that case is
  unchanged from `main`: `_isolate` names the state it was left in, and the marker stays until
  the next intake clears it.
- **Injecting the fault by replacing `driver.run_issue` wholesale.** Raising inside the real
  `run_issue` (from its archive step) also exercises the real `driver.advance` ITERATE_PLAN
  branch (base `driver.py:138-143`) that the re-open runs. The fault is one-shot on purpose:
  that is the reviewer's scenario (a re-open that fails, then a wave that re-plans it). With a
  fault that persists, the old code's damage shows as a stuck wave instead, and the test's
  `_build_all` stub (which does not isolate) would raise rather than fail an assertion.
- **The code review's minor reuse note** (`_row_state`, `flow.py:363-373`, repeats the §6 row
  matching that `signoff.ensure_needs_human_item` and `signoff.reopen_needs_human_item` do).
  Not done in this round. It is not in the carry-forward, and today the three matchers agree:
  same section (`_section` is built on `_section_span`), same box detection, same
  whitespace-collapse plus casefold. A shared `signoff` reader returning open / ticked /
  absent would be about +15 lines in `signoff.py` and −10 in `flow.py`. Named here so
  sign-off can ask for it. The note's two other items (O(N²) rebuilds per wave; the count
  vs set comparison, which is the literal 2026-10-23 ruling) are design notes, not defects.

## Still open for the human (not build work)

The items in `deferred-findings.json` are unchanged by this iteration. Two of them came from
the iteration-2 adversary and need a ruling:

- An accepted sibling whose own patch no longer applies where publish would cut it makes
  every later accept on its target "could not complete" for the rest of the run, even for
  bundles that share no file with it. The code follows the 2026-10-27 ruling and leg (e) as
  written.
- In leg (k)'s re-run, the test's session ticks the stale same-wave row. With a plain accept,
  C6 blocks on run 1's still-open row first, and the bundle is parked. Either the brief's "as
  today" assumes that tick (then the brief, docs and parked text should say so), or the
  driver should re-check its own row before C6 once the partner is no longer a sibling. The
  second touches the "a §6 row is the human's" rule.

Also still open: the T5 prior-art judgment (semantic distinctness from the rejected #395
designs).

## The design as a whole (iterations 1–2, unchanged)

- **Check** (`integrate.same_wave_clash`, `integrate.py:756`):
  - Would-be commits (`_would_be`, `integrate.py:847`) are each bundle's `patch.diff` on
    `publish.cut_base`, committed on a detached HEAD and never pushed.
  - They are merged in name order onto `pre` (`folded_tips[target]`, else
    `<base_remote>/<base>`) with the fold's `_merge` and `_held_by` (`_wave_holds`,
    `integrate.py:873`).
  - "Conflict" means more holds with the candidate than without it (2026-10-23).
  - It runs under the fold's lock on an `ExitStack`, after the fold's fetch, and the tree is
    put back on every exit.
  - A put-back that fails while an earlier error is in flight re-raises `from` that error
    (`_put_back_after`, `integrate.py:914`, used by `_trial`, `integrate.py:2374`).
- **Cut base**: `publish._checkout_base` (`publish.py:765`) is the rule publish uses
  (`publish.py:262`), and `cut_base` (`publish.py:777`) shares it.
- **Refusal**, in `flow._apply_decision` after C6 and before the record (`flow.py:212`):
  - `_same_wave_refused` (`flow.py:283`) calls one of two writers.
  - `_refuse_conflict` (`flow.py:376`): row keyed by kind + partners + files. A ticked row is
    the human's override.
  - `_refuse_unchecked` (`flow.py:405`): row keyed by kind alone. After a failed retry it is
    re-opened with `signoff.reopen_needs_human_item` (`signoff.py:218`).
  - No fallback: any exception refuses.
- **Re-offer bound**:
  - The refusal record is `state.SAME_WAVE_REFUSAL` (`state.py:74`), archived with its
    attempt (`state.py:178`).
  - A session counts only after `run_signoff_batch` returns.
  - The pieces are `_parked` (`flow.py:501`), `_settled` (`flow.py:616`) and
    `_report_same_wave` (`flow.py:635`).
- **Park**:
  - `park` (`flow.py:216`) → `_park_replan` (`flow.py:516`), which writes the marker
    `state.SAME_WAVE_PARKED` (`state.py:84`, not in `DOWNSTREAM_OF_BRIEF`).
  - Un-parked at intake by `_unpark` (above). A parked bundle is neither built (`flow.py:3299`)
    nor waited on.
- **Plumbing**: `_SameWave` is built in `_drive_and_act` (`flow.py:3882`) when
  `k < len(wave_list) - 1 and do_publish and not merge_mode and publisher != "stub"`, and
  handed to both accept routes in `_drive_wave`.
- **One existing test changed**: `test_flow_slice.py` stubs `integrate.same_wave_clash` next
  to the fold and `build_bundle_base`, which that fixture already stubs (it has no target
  checkout).

## Evidence

All runs went through the project's own wrappers, from the instance root, with
`PDCA_WORKTREE=/home/eddie/pdca/pdca-harness.pdca-wt` and a `timeout` around each. The logs
are in the worktree's ignored `.cache/` and are not part of the patch.

- **C4** (`PDCA_BUNDLE=<abs bundle> ./engine/scripts/run-verify.sh`) on the final
  `patch.diff`: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - Green: `test_flow_same_wave_accept_trial` 23/23 OK, `test_flow_slice` 108/108 OK.
  - Red (production hunks reverted, tests kept): 23 ran, **21 failures, 0 errors**.
  - The two that stay green on the red leg are (b) and (g), the "accepted as before" legs.
  - Both new legs are among the 21. They fail on the existing first assertion of the leg-(i)
    helper (`'merged-wider' != 'iterated-to-Plan'`): there is no park on `main` at all.
- **Against iteration 2's `flow.py`** (the defect), the same wrapper's green leg:
  `FAILED (failures=2)`, the two new legs, `'COMPLETE' != 'ITERATE_PLAN'`. Quoted above.
- **T3** (`./engine/scripts/run-suite.sh`): `PDCA-EVIDENCE: root suite OK, driver suite OK`.
  Root 52 tests; driver 2969 tests (2 skipped). That is iteration 2's 2967 plus the 2 new
  legs. The only edit after this run is two docstring lines in `_unpark`, and the final C4
  run re-ran its module after that edit.
- **T2** (`./engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit
  clean`.
- **C5** (`run-prod-path.py`): `1 added driver-suite test(s) import the production package
  'pdca_harness'`.
- `git apply --cached --check patch.diff` against a fresh index of `565b373`: applies. After
  every gate and probe, the tree is exactly `565b373` + `patch.diff` (`git diff | cmp`).

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.**
  - With the fix reverted (the C4 red leg), both new legs fail on assertions, with 0 errors.
  - More to the point, with only this iteration's fix reverted (iteration 2's `_unpark` back in
    place), both fail on `'COMPLETE' != 'ITERATE_PLAN'`. That is the defect the carry-forward
    names, reproduced: the bundle was re-planned and rebuilt in a wave its old brief set,
    then published.
- **(b) Production path? Yes.**
  - Run 2 goes through the real `flow.flow_ids`, or the real `flow.flow_batch` →
    `_replan_unparked`, into the real `_unpark`.
  - That calls the real `driver.run_issue` → `driver.advance`, whose archive step raises.
  - Then the real `_drive_and_act` → `_drive_wave` (the real `_replan_parked` exclusion), the
    real publish loop and fold against a real bare origin, and the real `cli._results_rc`.
  - Stubbed, as in every leg of the file: the Do leaf (`flow._build_all`), the sign-off and
    Plan leaves' outputs, the publish push stub, and `gh`.
  - Nothing replaces `_unpark`, `_replan_parked` or `run_issue`.
- **(c) Fixture includes the fault? Yes.**
  - The bundle really is parked by a real refusal plus an iterate-plan in run 1.
  - The fault is raised inside the real re-open, by the real `run_issue`, before it moves
    anything. That is the state the finding describes: `ITERATE_PLAN`, re-open failed.
  - Run 3 then really re-opens the same bundle, so the test also shows that keeping the
    marker does not strand it.

## Commit-readiness

The target configures no Python formatter, linter or pre-commit hook: no `ruff` / `flake8`
config and no `.pre-commit-config.yaml`. `.github/workflows` run DCO, docs lint/render, docs
immutability and copier render. `docs/07-crosscutting.md` has no frontmatter, so docs
immutability does not cover it.

Checked on the final patch:

- `py_compile` passes on every changed module.
- Docs lint and render are clean (T2 above).
- No added line is over 100 characters.
- `git diff --check` is clean.

DCO sign-off is added by publish's `git commit -s`.

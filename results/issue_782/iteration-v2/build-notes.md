# Build notes — #782 same-wave conflict refused at accept (iteration 2)

Target: `eduralph/pdca-harness @ main`, worktree at `565b373` (`origin/main`, unchanged since
iteration 1). The brief cites lines against `3c11556`; `main` has moved since, so every
citation below says which tree it is on: "base" = `565b373`, otherwise the patched file.
Mapping for the brief's anchors: `_apply_decision` :134 → base `flow.py:134` → patched
`flow.py:152`; `_drive_wave` :2447 → base `flow.py:2830` → patched `flow.py:3233`;
`_drive_and_act` :3021 → base `flow.py:3092`, its `_SameWave` gate patched `flow.py:3863`;
`_held_by` :1785 → base `integrate.py:1855` → patched `integrate.py:2064`; `_trial` :2095 →
base `integrate.py:2165` → patched `integrate.py:2374`; publish `checkout_base` :259-265 →
patched `publish.py:262`; `_build_all` :526-540 → base `flow.py:526-540` (unchanged);
docs same-wave paragraph :719-735 → patched `docs/07-crosscutting.md:792-830`; exit-code
paragraph :736-746 → patched `:832-848`.

This iteration starts from the iteration-1 patch (applied unchanged on `565b373`) and fixes
the three implementation findings of the carry-forward. Everything else in the iteration-1
design stands; it is summarised further down with patched line numbers.

## The carry-forward, item by item

### 1. C5 — the first failure was lost when a nested trial's cleanup also failed (leg e3)

Cause: `integrate._trial`'s `finally` (base `integrate.py:2202-2206`) reset the tree with
no reference to the error in flight, so a reset that failed there replaced the first error
and kept it only as the implicit `__context__`. The iteration-1 outer handler then chained
to that reset error, and the flow printed only the outermost error and its direct cause. The
reviewer's probe (`review-nested-reset.log`) showed the reset failure twice on stderr and the
original error nowhere.

Fix (removes the cause, not just the report):

- `integrate._put_back_after` (`integrate.py:914`, new): runs a put-back step after a step
  that raised `first`. If the put-back raises an `IntegrationError` while `first` is in
  flight, it re-raises the same kind (`_LineBroken` / `IntegrationTreeError` /
  `IntegrationError`) `from first`, its words ending with
  `(after an earlier failure: <words of the first error of the chain>)` (`_earlier`,
  `integrate.py:952`, walking back with `_first_of`, `integrate.py:939`). A `^C` (`first`
  not an `Exception`) is never replaced by a cleanup error.
- `integrate._trial` (`integrate.py:2374`): `first` is captured by
  `except BaseException as exc: first = exc; raise` (`integrate.py:2415-2417`) and the
  `finally` is `_put_back_after(first, lambda: _off_trial(...))` (`integrate.py:2419`).
  `_off_trial` (`integrate.py:2422`, new) is the old `finally` body, unchanged. So the chain
  is explicit (`raise … from`) through the trial's own reset — what (e3) asks for.
- `same_wave_clash` uses the same helper for its own reset (`integrate.py:833`); `_back_on`
  (`integrate.py:900`) lost its `first=` parameter, the helper does that now.
- `flow._failure` (`flow.py:439`) prints the outermost error and, when it was raised while
  an earlier error was, the first error of the chain (`integrate._first_of`, following
  `__cause__`, else `__context__`), unless its words already say it — so the operator sees
  the first failure even for a chain nothing explicit built.

Effect on the fold (shared production path: `_held_by` / `_held_by_line` call `_trial`):
only when a trial merge raises AND the reset after it fails. The fold's stop message then
also names the first failure, and the error has an explicit `__cause__`. Success paths and
a trial that ends normally are unchanged; `test_flow_bundle_base_holds.py:587-622` (a
`_LineBroken` after a trial that returned normally) still matches the old message, and the
full suite is green. One deliberate change in the same path: a `^C` during a trial whose
reset then fails now propagates as the `^C` (before, the tree error replaced it), the rule
`split.py:280` already follows.

Regression test: (e3) now injects the first failure INSIDE the trial merge that judges the
hold (`_held_by` → `_trial`, detected by a depth counter on a spy of `integrate._trial`),
using a real conflicting pair, then breaks every reset after it. It asserts the error out of
`same_wave_clash` is an `IntegrationTreeError` whose explicit `__cause__` chain has exactly
three links — the check's reset, the trial's reset, the injected merge error — and that the
refusal's stderr line names both "the trial merge failed" and "the tree will not reset".
Against the iteration-1 code this leg fails with `2 != 3` and the chain
`[IntegrationTreeError('injected: the tree will not reset (after an earlier failure:
injected: the tree will not reset)'), IntegrationTreeError('injected: the tree will not
reset')]` — the reviewer's finding, reproduced.

### 2. A parked iterate-plan was applied too late in the next run

Cause: iteration 1 un-parked at the top of `_drive_wave`, which runs after `flow_ids`' Plan
pre-pass (base `flow.py:3831`, UNPLANNED ids only) and after `_drive_and_act` has set the
waves, `_runnable` and the own bases from the OLD brief. The adversary's probe: 11's re-plan
declares `Conflicts with: 13`, yet run 2 builds 11 and 13 in one wave.

Fix: un-park as the run takes the bundle on, before anything reads its brief.

- `flow._unpark` (`flow.py:536`, new): removes the marker; for an ITERATE_PLAN bundle
  applies the iterate-plan (`driver.run_issue` → archive → UNPLANNED). Returns whether it
  re-opened the bundle for Plan.
- `flow_ids` (`flow.py:4296`): `_unpark` on every named id right before the Plan pre-pass,
  so the re-opened id joins `plan_targets` and is re-planned in the same shared session as
  any UNPLANNED id. `cli._flow` (base `cli.py:667`), the only caller, always passes
  `plan_missing=True`.
- `flow_batch` (`flow.py:4167`): the sweep has no pre-pass to join, so after the claim
  (#565) and before `_admit` / `waves.partition_schedulable` (`flow.py:4180`),
  `_replan_unparked` (`flow.py:559`, new) un-parks the swept parked bundles and re-plans
  them in ONE id-seeded Plan session (`leaves.do_plan_batch(cfg, csv, ids=…)`). One the
  planner leaves UNPLANNED is named, its claim let go, and left out. A Plan session that
  raises is reported and never stops the run.
- `_adopt_split_children` (`flow.py:3141`): the same call for adopted children, before
  `_reschedule` levels them. Without it a parked split child would be adopted, never built
  and never re-planned, run after run (the `_drive_wave` hook that covered it is gone).
- `_same_wave_starts` (`flow.py:604`) now only resets the "offered" counts (h3).

Session cost: on `main`, an in-run iterate-plan already costs one Plan session in that run
(`_build_all`'s serial pre-pass, base `flow.py:537-539`). Parked, it costs one in the next
run instead: none extra in `flow_ids` (it joins the pre-pass), one in a sweep. Nothing
changes for a bundle that is not parked.

Regression tests: (i) now re-plans 11 with `Conflicts with: 13` and runs `11 13 21`; a
`leaves.do_plan_batch` stub writes and records the re-plan. It asserts 11 was re-planned by
the run's Plan step before the run's first build, never inside a wave's build, and that no
wave built 11 and 13 together. A new leg runs run 2 as a `--from-csv` sweep
(`flow.flow_batch`) with the same assertions. Against iteration-1 code both fail
(`[] != [(2, '11')]`: the re-plan happened in `_build_all`), and a probe of the wave
assertion alone failed with `[['issue_11', 'issue_13']]` — the adversary's probe, reproduced.

### 3. `publish.cut_base` was not covered by any test

Cause: the fixture's `_patch` always diffed against `main`'s content, so a would-be commit
cut from the wrong place still built. The adversary's mutant
(`cut_base` → `(base_remote, f"{base_remote}/{base}")`) passed all 18 tests.

Fix (test only — production was right):

- The `_build_all` stub now writes each `patch.diff` against the commit the reused publish
  stub cuts that bundle's branch from, by that stub's own rule (recorded tip, else
  `origin/<stack base>`, else `origin/main`) — what a real build on that commit changes.
  Still made from `changes[iid]`, so the trial and the fold see the same change (brief).
- New leg (a4) `test_the_check_builds_each_commit_where_publish_cuts_its_branch`: wave 0 =
  05 (line 2 of shared.txt) and 07 (line 5); wave 1 = 15 and 16 on `Depends on: 05`, so each
  gets a base of its own (#727) holding 05 and not 07; 15 changes 05's line, so its patch
  applies only on its own base (not on `main`, not on the line, whose line 5 is in its
  context); wave 2 = 25. 16's accept is checked beside 15. It asserts every bundle is
  published with no row, 15's would-be commit was cut from its own base's recorded tip, and
  every would-be commit the check built (spy on `integrate._would_be`) has exactly the tree
  and the parent of the branch then pushed.
- New leg (a5) `test_cut_base_is_what_publish_cuts_from`: `publish.cut_base` against the
  REAL `publish.publish(dry_run=True)` (the `fetch` remote and `checkout -B` ref it prints)
  for four shapes: the base, a recorded line tip (#593), a legacy `Stacks on` (#123), an
  `Onto branch` on another remote (#54).
- Under the adversary's mutant, (a4) fails (`'AWAITING_SIGNOFF' != 'COMPLETE'`: 16 refused,
  "could not complete") and (a5) fails (`('origin', 'origin/main') != ('origin', <tip>)`).

## The design as a whole (iteration 1, unchanged except as above)

- **Check** — `integrate.same_wave_clash` (`integrate.py:756`): would-be commits
  (`_would_be`, `integrate.py:847`: `patch.diff` on `publish.cut_base`, committed on a
  detached HEAD, never pushed), merged in name order onto `pre` (= `folded_tips[target]`,
  else `<base_remote>/<base>`) with the fold's `_merge` and `_held_by` (`_wave_holds`,
  `integrate.py:873`); "conflict" = more holds with the candidate than without (2026-10-23).
  Runs under the fold's lock on an `ExitStack`, after the fold's fetch; the tree is put back
  on every exit.
- **Cut base** — `publish._checkout_base` (`publish.py:765`) is the rule publish uses
  (`publish.py:262`) and `cut_base` (`publish.py:777`) shares.
- **Refusal** — in `flow._apply_decision` after C6 and before the record (`flow.py:212`):
  `_same_wave_refused` (`flow.py:283`) → `_refuse_conflict` (`flow.py:376`, row keyed by
  kind + partners + files; a ticked row is the override) or `_refuse_unchecked`
  (`flow.py:405`, row keyed by kind alone, re-opened with `signoff.reopen_needs_human_item`,
  `signoff.py:218`, after a failed retry). No fallback: any exception refuses.
- **Re-offer bound** — refusal record `state.SAME_WAVE_REFUSAL` (`state.py:74`, archived
  with its attempt, `state.py:177`); a session counts only after `run_signoff_batch`
  returns; `_parked`, `_settled`, `_report_same_wave` (`flow.py:616`).
- **Park** — `park` (`flow.py:216`) → `_park_replan` (`flow.py:516`), marker
  `state.SAME_WAVE_PARKED` (`state.py:83`, not in `DOWNSTREAM_OF_BRIEF`); un-parked as in
  item 2; a parked bundle is neither built (`flow.py:3280`) nor waited on in its wave.
- **Plumbing** — `_SameWave` built in `_drive_and_act` (`flow.py:3863`) for
  `k < len(wave_list) - 1 and do_publish and not merge_mode and publisher != "stub"`, handed
  to both accept routes in `_drive_wave`.
- **Docs** — `docs/07-crosscutting.md:792-830` and the exit-code sentences at `:843-848`;
  this iteration adds that the re-plan happens before the next run sets its waves (in the
  Plan step for `pdca flow <ids>`, in a Plan session of its own for a `--from-csv` sweep).
- **One existing test changed** — `test_flow_slice.py:1366-1368` stubs
  `integrate.same_wave_clash` beside the fold and `build_bundle_base` that fixture already
  stubs (it has no target checkout). Unchanged from iteration 1.

## What I ruled out

- **Keeping the `_drive_wave` un-park hook as the fallback for the sweep and adoption** (the
  adversary's suggestion). It leaves the same defect in those paths: their waves would still
  be set from the old brief. Handling both at intake costs one helper (`_replan_unparked`,
  `flow.py:559-585`, 27 lines with its docstring) and two one-line call sites.
- **Un-parking inside `_drive_and_act`, before `compute_waves`, for every entry point.** In a
  sweep, `waves.partition_schedulable` (`flow.py:4180`) runs before `_drive_and_act`, on the
  old brief; a re-planned brief with an unresolvable dependency would then make
  `compute_waves` raise and stop the whole sweep, which that tolerant partition exists to
  prevent (#191). In `flow_ids` it would add a second Plan session beside the pre-pass.
- **Fixing only the report** (walking `__context__` in `flow._failure`) for item 1. The brief
  asks for an explicit chain through the trial's resets; the report walk is kept on top.
- **A dedicated test for the adoption call site** (`flow.py:3141`). The brief scopes out a
  leg for the one-id split-parent shape, and the adoption fixtures
  (`test_flow_adopt_recovery.py`, `test_flow_adopt_split.py`) run with a stub publisher,
  where no check runs and nothing can park, so a leg needs a new fixture. The helper it calls
  is covered by the sweep leg; the call site is one line. Named here so sign-off can decide.
- Still ruled out from iteration 1: v9's shared-path fallback and tick-means-publish
  (2026-10-27 ruling), v5's hold-after-accept (2026-10-25 ruling), and a "no push" mode
  threaded through `integrate.fold` (base `integrate.py:355-750`, ~400 lines with push,
  carried-tip and gone-branch handling; `_wave_holds` is 25 lines over the same two
  primitives the fold's `held_out` branch uses).

## Still open for the human (not build work)

- The adversary's [human] finding from iteration 1: an accepted sibling whose own patch no
  longer applies where publish would cut it (its base moved under its lines after Do) makes
  every later accept on its target "could not complete" for the rest of the run, even for
  bundles that share no file with it. The code follows the 2026-10-27 ruling and leg (e) as
  written ("building a would-be commit" failing is a check that cannot complete). The
  options the adversary named: treat such a sibling as one the fold will not carry (as
  `held_unpushed` is), or refuse with a row naming that sibling. Needs a ruling; not changed.
- The other items in `deferred-findings.json` are plan-review findings the brief's rounds
  1-2 already answer, plus the T5 prior-art judgment; none is build work.

## Interpretations worth a look at sign-off

- (b) and (g) are "accepted as before" regression legs: green with and without the fix by
  design. (a3) is red without the fix only because it asserts the check ran; its outcome
  assertions (16 not refused, published, held by the fold for the line, #747) hold on `main`
  too. Iteration 1's notes said (a3) was green on both sides; the C4 log says otherwise.
- (a3) "with no sibling" read as "conflicting with no sibling": the leg has an accepted
  sibling, so the check runs and sees the line clash, then does not count it.
- (i) The brief names `_build_all`'s pre-pass (`flow.py:526-540`) as where the parked bundle
  is re-planned. The carry-forward rules that too late; it now happens before the waves
  (item 2). The end result the leg states — archived, re-planned first, then built and
  offered a fresh session — still holds and is asserted.
- (h) "≤ 2" asserted as exactly 2.

## Test

`template/tests/test_flow_same_wave_accept_trial.py` — 21 cases (18 from iteration 1 with
(e3) and (i) rewritten; new: (a4), (a5), the sweep variant of (i)), ~6 s, real git. Every
run goes through `flow.flow_ids(..., holds=…)` (one through `flow.flow_batch`);
`cli._results_rc(results, holds=…)` gives the rc. Stubbed: `flow._build_all` (Do; Check is
the real stub path), `leaves.run_signoff_batch` (writes the decision file / ticks rows),
`leaves.do_plan_batch` (writes the re-plan's brief), `flow._publish_bundle` (the reused stub
plus `gh pr create`), `publish.draft_texts`, `gh`. Spied, not replaced: `integrate._trial`,
`integrate._would_be`. Not stubbed: `_drive_wave`, `_apply_decision`, the check, the fold.
Imports modules only; `integrate._would_be` / `integrate.same_wave_clash` are patched with
`create=True` and `publish.cut_base` is read with `getattr`, so the module loads on the red
leg.

## Evidence

All runs through the project's runners, from the instance root, with
`PDCA_WORKTREE=/home/eddie/pdca/pdca-harness.pdca-wt` (the logs are in the worktree root,
`.git-c4-run2.log` and `.git-suite-run2.log`; not part of the patch).

- **C4** (`PDCA_BUNDLE=<abs bundle> ./engine/scripts/run-verify.sh`) on the final
  `patch.diff`: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green:
  `test_flow_same_wave_accept_trial` 21/21 OK, `test_flow_slice` 108/108 OK. Red (production
  hunks reverted, tests kept): 21 ran, **19 failures, 0 errors**; `test_flow_slice` 108 OK.
  The two green on the red leg are (b) and (g). (A first attempt with a relative
  `PDCA_BUNDLE` exited 77 "patch ships no test": the script `cd`s into the worktree first.)
- **T3** (`./engine/scripts/run-suite.sh`) on the final production code:
  `PDCA-EVIDENCE: root suite OK, driver suite OK` — root 52 tests, driver 2967 tests
  (2 skipped). The only edit after it is a shorter comment on one test line.
- **Against iteration 1's production code** (tests of this iteration kept): 3 failures —
  (e3) `2 != 3` (first error lost), (i) and the sweep leg `[] != [(2, '11')]`; the wave
  probe showed `[['issue_11', 'issue_13']]`.
- **Against the adversary's `cut_base` mutant**: (a4) and (a5) fail, as quoted in item 3.
- `git apply --cached --check patch.diff` on `565b373`: applies. After every gate the tree
  is exactly `565b373` + `patch.diff` (compared byte for byte).
- Repeat runs of the module: green three times in a row (no flakiness seen).

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** The C4 red leg reverts every production hunk: 19 of 21 cases
  fail on assertions, 0 errors (e.g. (a) `'COMPLETE' != 'AWAITING_SIGNOFF'`, (e3) the check
  never reached a trial, (i) `'merged-wider' != 'iterated-to-Plan'`, (a4) no would-be commit
  built, (a5) `publish.cut_base` missing). More to the point for this iteration, each new or
  rewritten leg goes red against the code that had the defect the carry-forward names:
  (e3), (i) and the sweep leg against iteration 1's production code, (a4) and (a5) against
  the adversary's `cut_base` mutant.
- **(b) Production path? Yes.** Every run is `flow.flow_ids` (or `flow.flow_batch`) →
  `_drive_and_act` → the real `_drive_wave` → the real `_apply_decision` → the real
  `integrate.same_wave_clash` (real `git apply`, `_merge`, `_held_by`, `_trial` in the real
  shared integration worktree, under the real lock) → the real publish loop and fold against
  a real bare origin. The un-park runs through the real `flow_ids` pre-pass and the real
  `flow_batch` intake; only the Plan leaf's output (a brief) is stubbed. (a5) runs the real
  `publish.publish` (dry-run) and the real `cut_base`. Nothing calls
  `signoff.record(..., "accept")`.
- **(c) Fixture includes the fault? Yes.** (e3): the first failure is raised inside the real
  `_trial`, reached through the real `_held_by` from a real conflicting pair, and the reset
  failure comes through the real `_reset_tree` call sites. (i): run 1 really refuses and
  parks 11; run 2's re-plan really declares the `Conflicts with` that must order it. (a4):
  15's patch really applies only on its own base, so a would-be commit cut anywhere else
  fails to build. The check-failure legs inject into the trial's own git steps, and the
  broken tree persists into the real fold, which stops the run.

## Commit-readiness

The target configures no Python formatter, linter or pre-commit hook (no `ruff` / `flake8`
config, no `.pre-commit-config.yaml`; `.github/workflows` run DCO, docs lint/render, docs
immutability, copier render). `docs/07-crosscutting.md` has no frontmatter, so
docs-immutability does not cover it. Checked on the final patch: `py_compile` on every
changed module; `docs/publishing/tools/lint_docs.py` OK; no added line over 100 characters;
`git diff --check` clean. DCO sign-off is added by publish's `git commit -s`.

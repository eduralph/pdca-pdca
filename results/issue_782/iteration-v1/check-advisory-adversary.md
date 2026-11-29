# Adversarial review — issue_782 (same-wave conflict refused at accept)

The red→green evidence holds up. I still found two behaviour gaps and one test gap. This review is advisory only. All `path:line` references are in `$PDCA_TARGET` (the patched tree).

## Evidence, re-run

- I re-ran C4 on a sandbox copy of `$PDCA_TARGET`. With the patch, `tests.test_flow_same_wave_accept_trial` passes 18 of 18. With `template/src/pdca_harness/` and `docs/` reverted to the base commit (tests kept), 16 of 18 fail. They fail on assertions, not on imports, and match gate-logs/C4-verify.log:921-1230 (for example, leg (a) fails with `'COMPLETE' != 'AWAITING_SIGNOFF'` for issue_11). The two tests that pass on both sides are leg (b) `test_a_shared_file_that_merges_cleanly_is_accepted` and leg (g) `test_the_last_wave_is_not_checked`. Both are regression legs and should be green on main. Every leg runs through the real `flow.flow_ids` → `_drive_wave` → `_apply_decision` path (`_drive_wave` is not stubbed), so the test is not checking a copy of the production code.

## Findings

- NEEDS-HUMAN [impl] — **A parked iterate-plan is applied too late in the next run, so the new brief does not shape that run.** `_same_wave_starts` (template/src/pdca_harness/flow.py:540-557) runs at the top of `_drive_wave` (flow.py:3217). By then, `flow_ids` has run its Plan pre-pass, but only for UNPLANNED ids (flow.py:4229-4235). A parked bundle is ITERATE_PLAN, so it is skipped. `_drive_and_act` has also already set the waves (flow.py:3624), run `_runnable` (flow.py:3708) and built the bundle's own base (flow.py:3775), all from the OLD brief.
  - Probe on the real `StackFoldGit` fixture: run 1 refuses 11 because of 10, and 11's session writes iterate-plan, so it is parked. Run 2 is `11 13 21`, and 11's re-plan declares `Conflicts with: 13`. Result: 11 and 13 are built in the same wave (`[['issue_11','issue_13'], ['issue_21']]`).
  - Control: the same steps, but 11 is left UNPLANNED when run 2 starts (what main leaves after an iterate-plan applied at once), with `leaves.do_plan_batch` stubbed. The waves become `[['issue_11'], ['issue_13'], ['issue_21']]`.
  - So the fix the row and stderr tell the human to make ("declare `Conflicts with` … and iterate-plan it", flow.py:333, :393) is ignored by the very run that re-plans the bundle. A `Depends on` added by the re-plan would likewise skip its #647 merge wait and its #727 base. The docs sentence "archives and re-plans it first" (docs/07-crosscutting.md:819) claims more than the code does.
  - Suggested fix: apply the parked marker in `flow_ids` before `plan_targets` is computed (flow.py:4229), so the bundle goes through the same pre-pass as any UNPLANNED id. Keep the `_drive_wave` hook for `flow_batch`.
  - Brief leg (i) names `_build_all`'s pre-pass, but its Design pointer says "cleared at the start of the next run before the Plan pre-pass", and this fix meets that. Leg (i)'s assertion at template/tests/test_flow_same_wave_accept_trial.py:646 would then need a `do_plan_batch` stub.

- NEEDS-HUMAN [human] — **One accepted bundle whose patch no longer applies blocks every later accept on its target for the rest of the run, even bundles that share no file with it.** `integrate.same_wave_clash` builds the would-be commit of every sibling (template/src/pdca_harness/integrate.py:797, :825). In wave 0 the commit is cut from `<base_remote>/<base>` as fetched at accept time (`publish.cut_base` → `_checkout_base`, publish.py:777, :765). If the base has changed under a sibling's lines since Do built it, `_would_be` raises (integrate.py:855) and `_refuse_unchecked` (flow.py:405) refuses the candidate. A tick only retries, and the retry fails the same way. The row's advice, "fix what failed", cannot be followed during the run, because the broken bundle is already COMPLETE.
  - Probe: 10 (edits shared.txt line 2) is accepted, then origin/main changes that same line. 11 (touches only eleven.txt) is refused on 4 accepts and then parked. 20, which depends on 11, is never built. On the base commit, the same run ends with 10, 11 and 20 all COMPLETE.
  - In a real publish, 10's `git apply` would fail too, so 10 ends up in `held_unpushed` and the fold never merges it. The check refuses 11 over a bundle the fold will never carry.
  - The code follows the 2026-10-27 ruling and leg (e) as written ("building a would-be commit" counts as a check that cannot complete), so this needs a ruling. Options: treat a sibling whose own would-be commit cannot be built as one the fold will not carry (as `held_unpushed` is), or refuse with a row that names that sibling, instead of blocking unrelated bundles for the whole run.

- NEEDS-HUMAN [impl] — **The new `publish.cut_base` (publish.py:777) is not covered by any test.** So the brief's definition, "the would-be commit is `patch.diff` applied on publish's checkout base", is unverified for wave>0, own-base (#727) and `Onto branch` bundles.
  - Mutant: make `cut_base` return `(cfg.base_remote, f"{cfg.base_remote}/{base}")` for every bundle. All 18 tests still pass.
  - Cause: the fixture's `_patch` always diffs against origin/main's content (template/tests/test_flow_same_wave_conflict.py:93-104), and the reused publish stub pushes file contents rather than applying `patch.diff` (:131-142).
  - In real use, the mutant would refuse, as "could not complete", every wave-1 accept whose patch builds on wave-0 lines, and no test would notice.
  - Suggested fix: add a leg where a wave-1 bundle edits a line a wave-0 bundle changed (so its patch applies only on the line tip) and is accepted. It goes red under the mutant.
  - This also narrows check-gates.json's C5 claim ("added test exercises production, not a copy"). It holds for the accept routing, not for whether the trial matches what publish pushes.

## Attempted, could not refute

- Accept routes in a flow run: both `_drive_wave` routes pass `same_wave` (flow.py:3272-3275, :3291-3293). `_maybe_auto_iterate` only ever writes iterate-do, and it declines while the stale `accept` decision file is still there (flow.py:681-685).
- `pre` matches the fold's starting point. It uses the same `folded_tips` key (`publish._resolve_target(d)[:2]`) and the same `integration_branch(cfg, base, run_batch)`. When the run has no line yet it uses `<base_remote>/<base>`, as `fold`'s "fresh" start does (integrate.py:564-612). Leg (a2) pins the trial's `onto` to the line tip.
- `_wave_holds` follows `fold`'s hold rule: it calls `_held_by` only when `kept` is non-empty, and a bundle that conflicts with `pre` alone is neither held nor merged (integrate.py:661-674).
- Locking: `flock` is per open file, and no integration lock is held during `_drive_wave` (`_fold_lines` releases it at flow.py:1715-1729), so the check cannot deadlock on its own lock.
- The `_checkout_base` refactor keeps the old rule (`wave_stacked and bool(wave_tip)`, publish.py:251).
- Re-offer bound (h/h2/h3), override row not added twice (d), and the retry re-opening one row keyed by kind alone (e2/e4): I traced each through the code, and each is covered by a test that fails on main.

<!-- pdca:leaf-complete -->

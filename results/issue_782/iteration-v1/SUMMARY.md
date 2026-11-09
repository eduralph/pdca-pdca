# Result — issue 782 / same-wave-conflict-refused-at-accept

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: the #395 report: a 13-issue pdca-pdca batch whose wave 0 published four
  draft PRs that conflicted pairwise (all touched `config.py`, no `Conflicts with`
  declared); the fold then stopped the run with nine bundles unbuilt. Since #674 the fold
  holds the conflicting bundle instead of stopping, but only after both PRs are open.
- Success criterion: on the real-git `StackFoldGit` fixture
  (`template/tests/test_integrate_stack_bases.py`), `gh` stubbed, publisher in `command`
  mode. Every accept goes through the real `flow._drive_wave` → `flow._apply_decision`
  path, and every run goes through `flow.flow_ids` (not a hand-built call into
  `_drive_and_act`, so a COMPLETE id is skipped and carried exactly as in production):
  Do+Check stubbed, the decision written to `leaves.SIGNOFF_DECISION`, nothing calls
  `signoff.record(... "accept")` directly. A later wave exists in every leg except (g).
  `holds` below means the `holds=` dict `cli._flow` passes into `flow.flow_ids` →
  `flow._drive_and_act` (flow.py:2721) and on to `cli._results_rc` — the one the driver
  writes, never a test-local dict. The stubbed `flow._build_all` writes each bundle's
  `patch.diff` from the SAME `changes[iid]` content the reused `_publish_bundle` stub
  pushes (`test_flow_same_wave_conflict.py:126-127`, :136-139), so the trial and the fold
  see the same change and legs (a)/(b) test the rule, not the fixture.
  - (a) A and B in wave 0, no `Conflicts with`, patches change the same lines of a shared
    file, both carry `accept`. A is COMPLETE, pushed, `gh pr create` called for it. B is
    AWAITING_SIGNOFF; B's §6 has an open row naming A and the shared file, returned by
    `signoff.open_needs_human`. B's branch is not on origin; no `gh pr create` names B;
    `holds` has no entry for B; `cli._results_rc` is 1. A wave-1 bundle that depends on
    neither still builds and completes.
  - (a2) Middle wave: wave 0 = X (a file neither A nor B touches), wave 1 = A and B as in
    (a), wave 2 = one more bundle. After wave 0's fold the target's line holds X. The
    trial for B runs onto that line tip (`pre` = `folded_tips[target]`), not onto
    `origin/main`: B is refused naming A; A is published and folded; X's work is still on
    the line; the wave-2 bundle builds. Assert the trial's `onto` (by the commit it
    merges onto, or by a probe on `integrate._trial`) is the line tip.
  - (a3) Line conflict is not a same-wave conflict: wave 0 = X, wave 1 = B whose patch
    conflicts with X's lines and with no sibling. B's accept is NOT refused by this
    feature (no row of this feature); the fold then handles B as on `main` today.
  - (b) A and B change different lines of the same file: both COMPLETE, both published,
    no §6 row.
  - (c) Order independence: with B's decision applied first (B carries a recorded
    decision the pre-apply at flow.py:2514-2522 applies; A's comes from the session), A
    is refused. Exactly one of the pair is COMPLETE and `holds` is empty.
  - (d) Override in the SAME run: after B's refusal, the session ticks B's conflict row
    and writes `accept`. B is accepted and published; the fold holds B as `"conflict"`
    as on `main` (#674). The row is not added twice (`signoff.ensure_needs_human_item`,
    `signoff.py:177-216`).
  - (e) Check cannot run: A is accepted; inject a failure of the trial's git step (a
    fetch, or building a would-be commit) for every later trial. B (same target as A,
    sharing NO file with A) is refused with a §6 "check could not complete" row whose
    text names no free-text error cause — no shared-path fallback lets it through. A
    bundle whose accept needs no check (no accepted same-wave sibling on its target yet)
    is accepted and published as today. Nothing is accepted on a check that did not
    complete.
  - (e2) Retry semantics: after (e), the session ticks B's check-failure row and writes
    `accept` while the fault is STILL injected. B is refused again, and its row is
    re-opened unticked (`- [x]` → `- [ ]`, see Design pointers — a new writer, since
    `ensure_needs_human_item` leaves a ticked row alone, signoff.py:201-205). Then clear
    the fault, tick, `accept`: the check runs, finds no conflict, and B is accepted and
    published.
  - (e3) Broken tree: inject `integrate.IntegrationTreeError` (or `_LineBroken`) from the
    trial. The accept is refused under the same retry semantics as (e)/(e2) — the run
    does NOT stop at accept time (stopping there would leave already-accepted siblings
    COMPLETE with no PR). B is never accepted while the fault persists, including after a
    tick. The fold after the wave keeps its existing stop on a broken tree
    (flow.py:2996-3009, 3118-3125), unchanged. The first error is chained (`raise … from`)
    through the trial's `finally` resets.
  - (e4) Stable row key: two check failures with different error messages produce ONE
    row, not two, and a tick on it is honoured by the next attempt (which then re-runs
    the check per e2).
  - (f) The row lives only in SUMMARY §6, not in `assemble.collect_needs_human`
    (`assemble.py:389`) or any Check artifact. Reassemble B's SUMMARY with the driver's
    own assembly step, write `accept`, drive another pass: B is refused again and the row
    is back, unticked.
  - (g) Last wave: the same conflicting A/B as the only wave. Both accepted and
    published, exit code as on `main`.
  - (h) Bounded re-offer: with `max_passes = 20` and B's session stub writing nothing
    after the refusal, B is offered at most one session after the refusing pass
    (`leaves.run_signoff_batch` calls naming B ≤ 2). The wave ends with B
    AWAITING_SIGNOFF; the stderr line names the conflict, the partner and the step, and
    does NOT say "raise [driver].max_passes". A plain C6 refusal keeps today's behaviour.
  - (h2) A session that raises is not counted as B's one more session: count only after
    `run_signoff_batch` returns.
  - (h3) Re-run: on a second `pdca flow` run with B's row still unticked, B is offered one
    session again, then parked with the conflict step — not spun to the pass budget. The
    "offered" record is reset per run, not deleted.
  - (i) In-session iterate-plan on a refused bundle is parked: the session writes
    `iterate-plan` for B; §9 records it, but B is NOT archived, re-planned, rebuilt or
    re-checked in this run (`_apply_decision` applies an iterate-plan immediately today
    even under `apply_now=False`, flow.py:210-211 — this is the one new branch there, for
    a bundle with an open row of this feature), the wave's stuck check does not spin on it,
    and the row / wave-end text says it will be re-planned on the next run. On the next
    `pdca flow` run naming B, B is archived and re-planned first (the Plan pre-pass,
    `_build_all`, flow.py:526-540), then built and offered a fresh session.
  - (i2) In-session iterate-do on a refused bundle is NOT parked: the rebuild may remove
    the overlap, so it runs on the next pass as today (flow.py:2476), its SUMMARY is
    reassembled (the row drops, per f), and the "offered" count starts over for the rebuilt
    attempt, so B gets its own session. If the rebuilt B still conflicts with A it is
    refused again and offered once more (h). `discontinue` on a refused bundle behaves as
    today (DISCONTINUED, no row).
  - (j) Standalone re-plan (regression check on the sibling child 780, which makes
    `cli._signoff` delete `signoff-decision`): refuse B, `pdca signoff B --iterate-plan`,
    re-plan, re-run — B reaches AWAITING_SIGNOFF and gets a fresh session, not
    auto-accepted. 780's fix is on `main` since PR #848 (2026-10-31, `cli.py:1538-1542`
    unlinks `signoff-decision` before `run_issue`), so this leg is a regression check on
    the base. It must not be made green by a decision cleanup inside this bundle.
  - (k) Partner whose publish fails: A accepted, B refused against A (row names A), then
    A's publish fails (`_publish_bundle` returns False, flow.py:3066-3070; A enters
    `held_unpushed` at the fold, :3094-3096). B stays AWAITING_SIGNOFF with its row
    unticked; nothing accepts B later in this run; the run exits 1 and A is reported as
    unpushed as on `main`. On a re-run naming A and B: A is skipped as terminal and is NOT
    carried (no pushed branch on record → `held_finished`, flow.py:1283-1292); B has no
    accepted same-wave sibling, so its accept needs no check and B is accepted and
    published as today. (Once A is published by hand and carried, a conflict between B and
    A is the fold's #747 case.)
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review accept-time refusal of same-wave textual conflicts in stack-mode flow waves that have a subsequent fold (#782, partial #395), including retry, override, and bounded sign-off behavior.

Source citations are relative to `$PDCA_TARGET` (`target/`); evidence-log citations are relative to this review directory. This report is advisory.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The binding contract distinguishes sibling conflicts, line conflicts, overrides, and failed checks, with observable acceptance/publication outcomes and explicit exclusions; brief.md:36, brief.md:72, brief.md:217. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the tracked fix while retaining the new test produced 16 assertion failures across 18 tests, including the conflicting-sibling scenario; review-red.log:309, template/tests/test_flow_same_wave_accept_trial.py:308. |
| C3 Change | PASS | The patch stays within the planned accept/fold/sign-off behavior, shares publish's checkout-base rule, and includes the required documentation and recovery state; template/src/pdca_harness/flow.py:212, template/src/pdca_harness/publish.py:765, template/src/pdca_harness/state.py:74. |
| C4 Verification (red→green) | PASS | Restoring the stash independently changed the new suite from 16 failures to 18 passing tests; the frozen gate also records both legs, although the nested-cleanup case identified under C5 is uncovered; review-green.log:3, gate-logs/C4-verify.log:1228. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve and report the original failure when a nested trial's cleanup also fails — the independently exercised path reports only reset failures, missing binding leg (e3)'s diagnostic requirement; template/src/pdca_harness/integrate.py:830, template/src/pdca_harness/flow.py:430, review-nested-reset.log:1. |
| T1 Structure | PASS | The acceptance decision uses the existing fold conflict predicate and target lock, with separate refusal/retry records and a narrowly documented tick-reopening writer; template/src/pdca_harness/integrate.py:807, template/src/pdca_harness/integrate.py:892, template/src/pdca_harness/signoff.py:218. |
| T2 Shape | PASS | Independently rerun docs lint, site rendering/link audit, six checker tests, relative-link audit (629 links, zero broken), ADR audit (14, zero problems), production-import scanner, and diff whitespace check passed; review-docs-render.log:3, gate-logs/T2-docs.log:10, gate-logs/host-ci-docs.log:10. |
| T3 Runtime | PASS | Independent driver suite passed 2,964 tests with two skips; frozen evidence records 52 passing root tests, while this sandbox's root rerun lacked importable Copier and exited 77; review-driver-suite.log:1975, gate-logs/T3-suite.log:83, review-root-suite.log:6. |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the substantive contribution audit is deferred to its mandatory publish-time rerun; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by all affected production, documentation, and test paths across merged history and closed/rejected work — this target exposes one synthetic base commit, and the brief records a search by only the earlier test path; review-prior-art.log:1, brief.md:265. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether first-accepted preference, the explicit conflict override, and final-wave/one-wave exclusions fit the intended batch workflow — automated local-git evidence establishes behavior, while operational suitability remains a human judgment; docs/07-crosscutting.md:792, docs/07-crosscutting.md:822. |

**Builder-fixable finding (P2): nested cleanup hides the first failure.** With the conflicting-pair fixture, I allowed the initial merges to reach `_held_by`, injected `IntegrationError("ORIGINAL_TRIAL_FAILURE")` into `_merge` only while the real `_trial` was executing, then made subsequent `_reset_tree` calls raise `IntegrationTreeError("RESET_FAILURE")`. The real `flow.flow_ids` run returned `AWAITING_SIGNOFF` for the candidate, but stderr contained `RESET_FAILURE` twice and no `ORIGINAL_TRIAL_FAILURE` (`review-nested-reset.log:1`).

The nested `_trial` resets in its `finally` without explicitly chaining the earlier error (`template/src/pdca_harness/integrate.py:2378`). The new outer handler chains the reset exception it receives (`template/src/pdca_harness/integrate.py:831`), and refusal reporting prints only that exception and its immediate explicit cause (`template/src/pdca_harness/flow.py:430`). Consequently the original failure survives only deeper in implicit exception context and is absent from the operator's report. Since the §6 failure row deliberately omits the cause, stderr is the recovery channel. Preserve the initial error through nested cleanup and surface it there, and add a regression that reaches the nested trial. The current broken-tree test injects at the first outer merge, before `_held_by`/`_trial`, so its passing assertions do not cover this case (`template/tests/test_flow_same_wave_accept_trial.py:483`). This concerns diagnostics; the independently observed accept remained refused.

Independent verification used `git stash push`, the new suite against the base, `git stash pop`, and the same suite against the restored patch. The target's tracked changes and new test were restored. The production-import scanner passed against this bundle's `patch.diff`. The instance-scoped gate wrappers were adjudicated from their supplied full logs, supplemented by direct execution of the target's checkers and suites. The local root-suite limitation is a host caveat; the frozen root-suite log shows actual execution, not a skipped substitute. The brief declares no external dependencies, and the real-git topology reproduced the forbidden double-accept behavior before the fix; `gh` was stubbed as specified.

<!-- pdca:leaf-complete -->

### Advisory — adversary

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

### Advisory — code-review

# Advisory code review — issue_782 (same-wave conflict refused at accept)

Lens: correctness bugs the patch adds, plus reuse / simplification / efficiency. Advisory only.

I found no correctness bug that needs a human or a Do iteration. I traced the main paths against the target source. Each one below holds:

- `template/src/pdca_harness/flow.py:3807-3810` (the `_SameWave` gate in `_drive_and_act`): the gate is right. It has no separate dry-run check, but a dry run is `cfg.publisher.mode == "stub"` (flow.py:3869), and the gate already excludes that.
- `template/src/pdca_harness/flow.py:205-216` (C6 check before `_same_wave_refused`): a refused bundle cannot spin. After a refusal its §6 row is open, so the next pre-apply and the post-session apply stop at C6 and never reach `_refuse_conflict`. That means the `"offered": 0` rewrite does not reset the one-more-session count, and `_parked` holds.
- `template/src/pdca_harness/publish.py:765-773` (`_checkout_base`): the new rule matches the old inline one (`wave_stacked and bool(wave_tip)` ⇔ `wave_mode != "merge" and wave_base and wave_tip`). Publish behaviour does not change.
- `template/src/pdca_harness/integrate.py:756-842` (`same_wave_clash` / `_wave_holds`): it uses `_merge` (which resets on failure, integrate.py:1970-1988) and `_held_by` (whose trials never move the line). The lock, the fetch and the `checkout -B` match the fold's own setup, and on every exit inside the `try` the tree is put back by `_back_on`. `checkout -B` failing at integrate.py:816 is outside that `try`, but `_reset_tree` has just run, so the tree is still clean.

Non-blocking notes (no tag; nothing needs a decision):

- `template/src/pdca_harness/integrate.py:813` and `:825-829`. Efficiency: every accept that has an accepted sibling on its target runs a full `_fetch` of every remote involved. It also rebuilds the would-be commit (the commit publish would push) of every sibling, and re-runs the siblings-only `alone` merge pass. For n accepts on one target in one wave, that is n fetches and O(n²) commit builds and merges. That is fine at the #395 batch size (13). If waves get large, the would-be commits and `alone` could be cached per wave on the `_SameWave` object, which already has the `k` and `folded_tips` it would need as a key.
- `template/src/pdca_harness/flow.py:540-557` with `:3217`. A parked iterate-plan is applied inside `_drive_wave`, which runs after `flow_ids` has fixed the waves. So a `Conflicts with` added during that re-plan cannot move the bundle to a later wave in the same run. This matches the brief (leg i: re-planned via `_build_all`). The row and the stderr step tell the operator to start that run only after the partner's PR has merged, which covers it. I mention it only so nobody expects the new edge to sequence the bundle within that run.
- `template/tests/test_flow_slice.py:1368` and `template/tests/test_flow_same_wave_accept_trial.py:507`, `:736`. `mock.patch.object(..., create=True)` on `integrate.same_wave_clash` is not needed on the patched tree. I take it as deliberate: it lets the test import and fail on assertions on the pre-fix side (brief: red on assertions, not import errors). No change needed.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve and report the original failure when a nested trial's cleanup also fails — the independently exercised path reports only reset failures, missing binding leg (e3)'s diagnostic requirement; template/src/pdca_harness/integrate.py:830, template/src/pdca_harness/flow.py:430, review-nested-reset.log:1.
- [ ] T5 Judgment — Confirm prior art by all affected production, documentation, and test paths across merged history and closed/rejected work — this target exposes one synthetic base commit, and the brief records a search by only the earlier test path; review-prior-art.log:1, brief.md:265.
- [ ] Validation — fitness-to-purpose — Decide whether first-accepted preference, the explicit conflict override, and final-wave/one-wave exclusions fit the intended batch workflow — automated local-git evidence establishes behavior, while operational suitability remains a human judgment; docs/07-crosscutting.md:792, docs/07-crosscutting.md:822.
- [ ] **A parked iterate-plan is applied too late in the next run, so the new brief does not shape that run.** `_same_wave_starts` (template/src/pdca_harness/flow.py:540-557) runs at the top of `_drive_wave` (flow.py:3217). By then, `flow_ids` has run its Plan pre-pass, but only for UNPLANNED ids (flow.py:4229-4235). A parked bundle is ITERATE_PLAN, so it is skipped. `_drive_and_act` has also already set the waves (flow.py:3624), run `_runnable` (flow.py:3708) and built the bundle's own base (flow.py:3775), all from the OLD brief.
- [ ] **One accepted bundle whose patch no longer applies blocks every later accept on its target for the rest of the run, even bundles that share no file with it.** `integrate.same_wave_clash` builds the would-be commit of every sibling (template/src/pdca_harness/integrate.py:797, :825). In wave 0 the commit is cut from `<base_remote>/<base>` as fetched at accept time (`publish.cut_base` → `_checkout_base`, publish.py:777, :765). If the base has changed under a sibling's lines since Do built it, `_would_be` raises (integrate.py:855) and `_refuse_unchecked` (flow.py:405) refuses the candidate. A tick only retries, and the retry fails the same way. The row's advice, "fix what failed", cannot be followed during the run, because the broken bundle is already COMPLETE.
- [ ] **The new `publish.cut_base` (publish.py:777) is not covered by any test.** So the brief's definition, "the would-be commit is `patch.diff` applied on publish's checkout base", is unverified for wave>0, own-base (#727) and `Onto branch` bundles.
- [ ] **Leg (k), first half, and the "already-accepted sibling" definition describe a state production does not reach.** The brief says a bundle "already COMPLETE when the run started … counts, since the fold folds it too", and that it is "of this wave's `runnable`" and "in `published`". On the target, `flow_ids` skips a terminal id before driving (`flow.py:3458-3463`, `continue` at :3485), so it never enters `bundles`, `wave` or `runnable`. `published` and `accepted` both start empty each run (`flow.py:2799`, :2812). A finished id reaches the line through the pre-wave carry (`_finished_named` :1270-1280, `_carry_finished` :2887-2891). `B` then fails against `pre` itself, so `_held_by` returns None (`integrate.py:1803-1804`) and the case belongs to `_held_by_line`. That is the #747 line conflict the brief's Scope puts out of scope, and it is not a #674 same-wave conflict. The fixture's `_run` passes its drive list straight to `_drive_and_act` (`test_flow_same_wave_conflict.py:148`, :160), so a test can put a COMPLETE bundle in `runnable` and go green on a state `pdca flow` never produces. Revise by choosing one: make carried finished ids (`finished_heads`) trial partners and bring that case into scope, or drop the leg and state that a resumed partner is caught only at the fold. Also drive leg (k) through `flow_ids`.
- [ ] **Leg (k), second half, cannot be driven through the real path, and its filter is empty at accept time.** The brief excludes siblings in `held_unpushed` / `held_conflict` and asserts "A sibling in `held_unpushed` this wave is NOT a trial partner". `held_unpushed` is filled only at `flow.py:3094-3096`, and `held_conflict` only by the fold at :3111-3117. Both run after `_drive_wave` (:3021) and after that wave's publish loop. Both sets are per-run locals (:2805, :2811), so during wave k they can name only earlier-wave bundles, which are not in wave k's `runnable`. The leg can only pass by seeding the set by hand, which contradicts the brief's own rule that everything goes through the real path. The real case is left unruled: `A` is accepted, `B` is refused against `A`, and then `A`'s publish fails (:3066-3070). `B` is now parked on a partner with no branch and no PR. Replace the leg with this sequence and state the expected outcome.
- [ ] **Every conflict leg is in wave 0, so the rule is never tested where `pre` differs from the base, and the trial's merge target is unspecified.** Leg (a) reads "A and B in wave 0". The design pointer says only that a sibling's would-be commit is its `patch.diff` on `checkout_base` (`publish.py:261-265`). It does not say what the trial merges onto. That choice decides the outcome, because `_held_by` is "decided on `pre`, the line as the wave found it" (`integrate.py:1792`). `pre` includes earlier waves and carried ids, and those are held in `integ` / `folded_tips` (`flow.py:2813-2816`), which `_drive_wave` does not receive (:2447-2448). The pointer at "`_drive_wave` … knows `k`, `wave_list` and `do_publish`" omits them. Two more outcomes are unstated. (1) A candidate that conflicts with `pre` makes the fold raise rather than hold (`integrate.py:1795`). Is that accepted, leaving the run to stop at the fold, or is it "check could not complete"? (2) The 2026-10-23 ruling counts "the fold hold[ing] more bundles", and the fold's holds include #747 (`integrate.py:661-666`), yet Scope excludes #747. Add a leg in a middle wave with an earlier wave already on the line and with own-base bundles (#727, `flow.py:2994-3000`), and name the merge target.
- [ ] **The `Depends on: 780` mechanism in the Ordering note is stale, and leg (j) relies on it.** The note and the "Plan-review response" say the dependency "puts this bundle in a LATER wave than 780, built on the wave fold of 780's accepted result". `dependency-state.json` reports 780 as `COMPLETE`, so 780 will not be in any wave of this bundle's run. On the target, if 780 is not named in the run and not merged, `_runnable` holds this bundle (`flow.py:793-798`, :828, #647). If it is named, it is skipped as terminal (:3458) and reaches the line only through the carry, and only when clean (:2880-2891). `cli._signoff` on the target has no decision cleanup (`cli.py:1504-1561`), and a refused accept leaves `signoff-decision` on disk (`flow.py:177-179`). So leg (j) fails on a tree without 780, and it is not the "regression check" the brief calls it. The id resolves, so this is not a phantom prerequisite, but the brief should state the condition: 780 merged to `main`, or the exact `pdca flow` invocation that names it.
- [ ] **`Conflicts with` does not match its own explanation.** The field reads `843, 844, 740`. The Ordering note justifies "464" and "740" ("464 adds a wave mode that gates the same wave/publish/fold block (flow.py:3021-3125)"). So 464 is described as a real overlap but not declared, while 843 and 844 are declared with no reason given. `dependency-state.json` lists only 780, and the target tree has no `#464`, `#780`, `#843`, `#844` or `#740` reference, so I could not resolve any of these ids. `waves.py:17` treats this field as the scheduling relation, so a missing edge lets the bundles share a wave and an unexplained edge can hold a partner (`flow.py:2928-2938`). Correct the list or the note.
- [ ] **Leg (i) hides a change to the iterate path, and `iterate-do` on a refused bundle has no leg.** `_apply_decision` records §9, unlinks the decision and archives `iterate-plan` immediately even with `apply_now=False` (`flow.py:185-186`, :205, :210-211, #174). "Parked … re-planned on the next run" needs a new branch here that also holds against the pre-apply (:2518) and `_build_all` (:2476) on later passes. The Design pointers name no such change, and the Scope mentions only "parked iterate-plan". Meanwhile `iterate-do` on `B` still rebuilds in the same run (:2476) and reassembly drops the row (leg f). The "offered once" marker is then already spent, so the rebuilt bundle may get no session, or an extra one beyond the "≤ 2" limit in leg (h). No leg decides this, nor `discontinue`. Add the iterate-do leg and say why iterate-plan is parked while iterate-do is not, or park both.
- [ ] **"Single-issue `flow`" is ambiguous, and the planned doc sentence is false for one reachable run.** The Goal says single-issue `flow` does not change, and the Scope has the docs say "a refused bundle is unfinished, exit 1". A one-id `pdca flow <id>` over a split parent goes through `flow_ids` → `_drive_and_act` (`cli.py:667`, `flow.py:3498`, docstring at :447-452) and folds between its adopted children's waves (`docs/07-crosscutting.md:738-740`). That meets every condition in the Goal (`k < len-1`, `do_publish`, stack mode), so a child can be refused. That shape's exit rule counts AWAITING_SIGNOFF as OK (`cli.py:798`, comment at :786-788), so it exits 0 or 3, not 1. Rule on whether adopted-child waves are in scope, add a leg, and qualify the doc sentence.
- [ ] **The design pointer for the row cannot deliver legs (e2)/(e4).** The brief points to `signoff.ensure_needs_human_item` for the row, but that function leaves a ticked row alone: "A row already there — open, or ticked by the human — is left alone" (`signoff.py:180-181`, :201-205). "Its row is re-opened unticked" therefore needs a new writer in `signoff.py`, one that reverses a human tick, which `flow.py:228` and C6 otherwise treat as final clearance. Name this addition in the Design pointers and the Scope so it gets reviewed as a deliberate exception.
- [ ] **I could not check the problem statement or the rulings against the tracker record.** `notes.json` and `sources/` are not in this sandbox (the Read failed and Glob finds only `brief.md`, `dependency-state.json` and `.claude/`). The "two real batches (2026-07 and 2026-08-01)" claim and all three "binding" rulings rest on `results/issue_395/brief.md:9-22` and `iteration-v9/brief.md:110-111`, which are outside my permitted inputs. Treat them as unverified by this review and confirm them at sign-off.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve and report the original failure when a nested trial's cleanup also fails — the independently exercised path reports only reset failures, missing binding leg (e3)'s diagnostic requirement; template/src/pdca_harness/integrate.py:830, template/src/pdca_harness/flow.py:430, review-nested-reset.log:1.; **A parked iterate-plan is applied too late in the next run, so the new brief does not shape that run.** `_same_wave_starts` (template/src/pdca_harness/flow.py:540-557) runs at the top of `_drive_wave` (flow.py:3217). By then, `flow_ids` has run its Plan pre-pass, but only for UNPLANNED ids (flow.py:4229-4235). A parked bundle is ITERATE_PLAN, so it is skipped. `_drive_and_act` has also already set the waves (flow.py:3624), run `_runnable` (flow.py:3708) and built the bundle's own base (flow.py:3775), all from the OLD brief.; **The new `publish.cut_base` (publish.py:777) is not covered by any test.** So the brief's definition, "the would-be commit is `patch.diff` applied on publish's checkout base", is unverified for wave>0, own-base (#727) and `Onto branch` bundles.. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-02

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

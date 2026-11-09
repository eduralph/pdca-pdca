- **Slug:** same-wave-conflict-refused-at-accept
- **Kind:** enhancement
- **Tracker:** eduralph/pdca-harness#782 (child of #395; `refs #395`)
- **Goal:** In a `pdca flow` run in stack mode, in a wave the fold runs after
  (`k < len(wave_list) - 1`, `do_publish`, publisher not `stub`, not a dry run — the
  condition of the fold's non-dry `held_out`, flow.py:3085-3118), a bundle is not accepted
  if its branch would textually conflict with an already-accepted bundle of its own wave,
  judged by the fold's own #674 rule (`integrate._held_by`) in the fold's order. Nor is it
  accepted when that check cannot complete. The driver refuses such an accept the way C6
  refuses one today: the bundle stays AWAITING_SIGNOFF with an open §6 row. Siblings are
  accepted and published as before. The rule binds every `_drive_and_act` wave that meets
  the condition — a multi-id `pdca flow <ids>`, a `--from-csv` sweep, and a one-id
  `pdca flow <split-parent>` whose adopted children form several waves (it folds between
  them, docs/07-crosscutting.md:738-740). What does NOT change: the last wave of any run,
  a run with one wave (a one-id run with no adoption included), `--no-publish`, merge
  mode, dry runs, and the standalone `pdca signoff --accept`. Partial fix of #395.
- **Defect:** the #395 report: a 13-issue pdca-pdca batch whose wave 0 published four
  draft PRs that conflicted pairwise (all touched `config.py`, no `Conflicts with`
  declared); the fold then stopped the run with nine bundles unbuilt. Since #674 the fold
  holds the conflicting bundle instead of stopping, but only after both PRs are open.
- **Rulings (binding):** recorded in the parent's re-planned brief,
  `results/issue_395/brief.md:9-21` (2026-10-23 v9 sign-off, 2026-10-25, 2026-10-27 Plan);
  the 2026-10-23 one also appears in the v6 carry-forward
  (`results/issue_395/iteration-v9/brief.md:110-111`, "keep the brief's hold-count rule …
  the override loophole is accepted").
  - 2026-10-25: every accepted bundle ends in a PR. Do NOT rebuild the iteration-1..5
    "hold after accept" design (`conflict-hold.json`, a COMPLETE bundle with no PR).
  - 2026-10-23: "a conflict" = the accepted siblings plus the candidate, folded in name
    order, make the fold hold more bundles than the accepted siblings alone. The
    conflict-row override loophole is accepted. The split-during-last-wave case is a
    follow-up.
  - 2026-10-27, check-failure policy: when the check cannot complete (it cannot run, or it
    breaks the shared integration worktree), the accept is REFUSED. A tick on that row
    means "retry the check", never "publish anyway": the next accept runs the check again,
    and if it fails again the row is re-opened unticked. There is NO shared-path fallback.
    Row keys never include the free-text error cause.
- **Definitions (binding for Do and Check):**
  - *Already-accepted sibling* of a candidate = a bundle of the SAME `_drive_wave` call's
    `wave` (the wave's `runnable`, flow.py:3021) that resolves to the candidate's
    `(repo, base)` target and is COMPLETE at the moment the candidate's accept is applied
    (`flow._apply_decision`). Nothing else is a sibling. In particular a finished id the
    pre-wave carry put on the line (`_carry_finished`, flow.py:2887-2891; a COMPLETE id named
    in the run is skipped by `flow_ids`, flow.py:3458-3485, and never enters `runnable`) is
    part of `pre` below, so a conflict with it is a #747 line conflict — out of scope here
    and still caught only at the fold. `held_unpushed` / `held_conflict` are filled after
    the wave (flow.py:3094-3096, :3111-3117), so they never name a same-wave bundle and
    are not a filter here.
  - *`pre`* (the trial's merge target) = exactly what the fold would merge onto for that
    target when this wave ends: the run's integration line for the candidate's target at
    the tip the run last pushed (`integ[target]` / `folded_tips[target]`,
    flow.py:2813-2816 — seeded by the carry or by an earlier wave's fold), or
    `<base_remote>/<base>` when the run has no line for that target yet (wave 0 with no
    carry). `_drive_wave` does not receive `integ` / `folded_tips` today (flow.py:2447-2448);
    `_drive_and_act` (:3021) must hand them (or an accept-check callable built from them)
    to `_drive_wave`, which passes them to both accept routes. Whether a bundle was built
    on a base of its own (#727, `_base_plans` / `_bundle_bases`, flow.py:2994-3000) does
    not change `pre`: the fold merges onto the line either way.
  - *Conflict* = `integrate._held_by`'s rule (integrate.py:1785-1812), no more: the
    candidate's would-be commit merges cleanly onto `pre` alone but NOT onto `pre` plus the
    already-accepted siblings merged in name order. Only `_held_by` holds count toward the
    2026-10-23 hold count — never `_held_by_line` (#747). A candidate whose would-be
    commit does not merge onto `pre` alone is NOT a same-wave conflict: it is accepted,
    and the fold's existing behaviour for it (a #747 hold, or the `IntegrationError` stop,
    flow.py:3118-3125) is unchanged.
  - *Would-be commit* of a bundle = its `patch.diff` applied on publish's `checkout_base`
    for it (publish.py:259-265) — built locally in the fold's shared integration worktree
    for the target, under the fold's lock (per target, a `contextlib.ExitStack` as
    `_fold_lines` does, flow.py:1251), never pushed; the tree is reset on every exit path.
- **Success criterion:** on the real-git `StackFoldGit` fixture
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
- **Falsifiability:** RED on `StackFoldGit`. Today `_apply_decision` (flow.py:134-213) only
  checks C6 (flow.py:177-179), so in (a) both bundles reach COMPLETE, the publish loop
  (flow.py:3034-3070) pushes both and calls `gh pr create` twice before the fold
  (flow.py:3108-3118) holds B. `test_signoff_orphan.py:131-204` shows how to drive the
  real `_drive_wave`. Do NOT copy `test_flow_same_wave_conflict.py:119-129`, which stubs
  `_drive_wave` and accepts with `sb._accept` — every leg would pass on both sides. Legs
  (e)–(e4), (h)–(h3), (i), (i2), (k) are red because the row, the retry rule, the
  re-offer bound and the park do not exist on `main`.
- **Invariant to restore:** in a `pdca flow` run, an accepted (COMPLETE) bundle is one the
  run can publish without a same-wave textual conflict, and an accept is never granted on
  a check that did not complete. Sources: the 2026-10-25 ruling; project CLAUDE.md ("On an
  accept, publish … the driver opens a draft PR"); the C6 accept-guard. Binds every accept
  route of a flow run (pre-apply flow.py:2514-2522, post-session apply :2530-2532, both via
  `_apply_decision`).
- **Design pointers:**
  - Accept path: `flow._apply_decision` (flow.py:134, C6 refusal :177-179 returning
    `"blocked"`), `flow.accept_blockers` (:215), the two routes in `flow._drive_wave`
    (:2447). `_drive_wave` is called from `_drive_and_act` (:3021), which knows `k`,
    `wave_list`, `do_publish`, `integ` and `folded_tips`; `_drive_wave` must be given what
    it needs to compute `pre` per target (Definitions).
  - Row: `signoff.ensure_needs_human_item` (`signoff.py:177`), as `accept_blockers` uses
    for the unreadable-ledger row (flow.py:235-237). Key each row by kind + partner(s) +
    file(s) for a detected conflict, and by kind alone for a check failure. Re-opening a
    ticked row (e2/e4) needs a NEW writer in `signoff.py` (name is Do's) that turns
    `- [x] <item>` back into `- [ ] <item>` for that one item in the §6 C6 reads
    (`_needs_human_section`, last §6 block) — the one deliberate exception to "a tick is
    final clearance" (flow.py:228, C6), used only for this feature's rows after a refused
    retry. Name it as such in the docstring.
  - Park (leg i): a marker in the bundle's files (Do's name; not in
    `state.DOWNSTREAM_OF_BRIEF`), honoured by `_apply_decision` (:210-211) and by
    `_build_all` / the stuck check in `_drive_wave`, cleared at the start of the next run
    before the Plan pre-pass.
  - Rule to mirror, not reinvent: `integrate.fold` with `held_out` / `wave`
    (`integrate.py:354`, contract :472-480, hold :646-668), `integrate._held_by`
    (:1785), `integrate._trial` (:2095). See Definitions for `pre` and the would-be commit.
  - "Offered once" marker: Do's choice, but it lives in the bundle's files, is reset (not
    deleted) at wave start of each run, starts over when the bundle is rebuilt (i2), and
    does not change the plain C6 path.
  - Prior attempt, mechanics only: Do MAY open
    `/home/eddie/pdca/pdca-pdca/results/issue_395/iteration-v9/patch.diff` and
    `/home/eddie/pdca/pdca-pdca/results/issue_395/iteration-v5/patch.diff`. Do NOT carry
    over v5's `conflict-hold.json` / `held_conflict` code, or v9's shared-path fallback
    (`same_wave_overlap`) and its tick-means-publish handling of check failures.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** n/a (new behaviour); leg (a) shows today's double publish.
- **Scope (one logical fix) / out of scope:** the accept-time same-wave refusal in a flow
  run's stack-mode non-final waves, every accept route in `_drive_wave`, the `pre`
  plumbing from `_drive_and_act`, the check-failure policy above, the tick-reopening row
  writer in `signoff.py`, the bounded re-offer, the parked iterate-plan (not iterate-do),
  and `docs/07-crosscutting.md` (same-wave paragraph :719-735 gets the refusal, the
  override, the retry-only check-failure rule, the park, and the fact that a
  line-plus-sibling conflict, #747 `_held_by_line`, is still caught only at the fold;
  exit-code paragraph :736-746 says a refused bundle is unfinished — exit 1 in a multi-id
  run; in a one-id run over a split parent AWAITING_SIGNOFF counts as finished, cli.py:798,
  so the exit code there is 0 or 3 and the row plus the stderr line are the signal). /
  Out of scope: `cli._signoff` decision cleanup (780) and `waves.diff_files` (781); the
  last wave and one-wave runs; re-sequencing a refused bundle within the run and writing
  `Conflicts with` automatically; #747 line-work conflicts (including a finished id the
  carry put on the line, and a candidate that conflicts with `pre` alone); the issue's
  layer 1 (Plan-exit advisory); the standalone `pdca signoff --accept`; merge mode;
  `_audit_wave_overlap` (flow.py:1584); documenting "accepted ⇒ PR" with its two existing
  exceptions; a dedicated test leg for the one-id split-parent shape (same code path, no
  extra code; the exit rule there is existing behaviour).
- **External dependencies:** none
- **Test file:** `template/tests/test_flow_same_wave_accept_trial.py` (new). Import modules
  only (`from pdca_harness import assemble, autoiterate, cli, flow, integrate, leaves,
  publish, signoff, state`), so the red leg imports and fails on assertions
  (`engine/scripts/run-verify.sh:222-240`). Load the fixture by path as
  `test_flow_same_wave_conflict.py:36-39` does; reuse its `_edit` (:44-49), `gh` stub
  (:108-117) and `_publish_bundle` / `publish.draft_texts` stubs (:131-157). Drive each
  run through `flow.flow_ids` (as `cli._flow` does, cli.py:667) with a `holds` dict. Stub
  `flow._build_all`; do not stub `flow._drive_wave`. The copy of this file sitting in
  `results/issue_395/` is from iteration 9 and is not an input.
- **Citations expected:** Do cites path:line on the target branch for every change.
- **Difficulty:** high
- **Conflicts with:** 843, 844, 740, 654, 840
- **Ordering note:** `Depends on: 780` records a real dependency: the recovery text this
  bundle writes (the row's step, the docs) points the human at `pdca signoff <id>
  --iterate-plan`, which is only safe because 780 makes `cli._signoff` delete the stale
  `signoff-decision`; leg (j) checks it. 780 is COMPLETE and MERGED (PR #848, on
  `origin/main` 333990e), with a `publish.json` naming the merged PR, so the edge is
  satisfied: `check_dep_graph` accepts a COMPLETE out-of-batch prerequisite and
  `_runnable` releases this bundle through `merged.merged_into` (#647). No run condition
  remains; the gate's base is `main`, which has the fix. 781 (`waves.diff_files`, PR #847)
  is merged too and is not a dependency of this bundle.
  `Conflicts with`: 464 was split (2026-10-30) into 842, 843, 844; 843 and 844 are the
  children that edit the wave/publish/fold block (flow.py:3021-3125) and
  `docs/07-crosscutting.md`'s wave_mode section, so they carry the parent's edge; 842 only
  touches `config.py` and is not a conflict. 740 rewrites `docs/07-crosscutting.md:647-735`.
  None is a build-on dependency.
- **Disposition hint:** new-feature
- **Prior-art check:** `git -C ../pdca-harness log --oneline origin/main --
  template/tests/test_flow_same_wave_conflict.py` → 0c263a9 (#674), 89c2017 (#727),
  d51849a (#747); none checks before accept. Parent #395 iterations 1–9 are the prior
  attempts (1–5 rejected design; 6–9 this design, rejected on gaps the rulings now close).
- **Depends on:** 780

Plan-review response (round 1): findings 1, 2, 4, 5, 6 addressed; rulings provenance
cited; `holds` defined; the `_build_all` stub writes `patch.diff` from the same
`changes`. Scope finding (split off h*/i): the brief stands — legs (h)/(h2)/(h3) and
(i) are binding sign-off findings from #395 iterations 6 and 8
(`results/issue_395/iteration-v9/brief.md:111`, :127 item 2); dropping (h) brings back
the iteration-6 rejection, and that spin only exists once the refusal exists.

Plan-review response (round 2): every finding verified against origin/main 3c11556 and
addressed in place. (1) "Already-accepted sibling" redefined to the same `_drive_wave`
wave only; the "COMPLETE when the run started" sentence is dropped (such an id is carried,
is part of `pre`, and is #747 — out of scope); runs go through `flow_ids`. (2) Leg (k)
replaced by the partner-publish-fails sequence with its outcome. (3) `pre` defined as the
line tip `_drive_and_act` holds; the plumbing is named; legs (a2) middle wave and (a3) a
`pre`-only conflict added; the hold count is `_held_by` only. (4) `Depends on: 780` kept —
it is real — with the run condition spelled out (780 is unpublished today). (5) The
Conflicts note now explains 843/844 (464's children) and drops 464. (6) Leg (i) names the
new `_apply_decision` branch and the park; leg (i2) rules iterate-do (not parked) and
discontinue. (7) The one-id split-parent shape is ruled in scope (same code path) and the
docs sentence qualified with its exit rule. (8) The tick-reopening writer is named in
Design pointers and Scope. (9) The "two batches" claim is replaced by what the #395 report
verifies; the rulings are at `results/issue_395/brief.md:9-21`.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve and report the original failure when a nested trial's cleanup also fails — the independently exercised path reports only reset failures, missing binding leg (e3)'s diagnostic requirement; template/src/pdca_harness/integrate.py:830, template/src/pdca_harness/flow.py:430, review-nested-reset.log:1.; **A parked iterate-plan is applied too late in the next run, so the new brief does not shape that run.** `_same_wave_starts` (template/src/pdca_harness/flow.py:540-557) runs at the top of `_drive_wave` (flow.py:3217). By then, `flow_ids` has run its Plan pre-pass, but only for UNPLANNED ids (flow.py:4229-4235). A parked bundle is ITERATE_PLAN, so it is skipped. `_drive_and_act` has also already set the waves (flow.py:3624), run `_runnable` (flow.py:3708) and built the bundle's own base (flow.py:3775), all from the OLD brief.; **The new `publish.cut_base` (publish.py:777) is not covered by any test.** So the brief's definition, "the would-be commit is `patch.diff` applied on publish's checkout base", is unverified for wave>0, own-base (#727) and `Onto branch` bundles.. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — `template/src/pdca_harness/flow.py:548-555`: `_unpark` deletes the park marker *before* `driver.run_issue` re-opens the bundle, and runs it under `_isolate`. If `run_issue` raises, the error is swallowed. The bundle is then left `ITERATE_PLAN` with no marker, so this same run's `_build_all` re-plans and rebuilds it inside a wave whose layout came from the old brief. That is the outcome the park exists to prevent. Fix: delete the marker only after the bundle reaches `UNPLANNED`, or put it back on failure, and add a test that injects a `run_issue` failure.. Deferred, not addressed here: 12 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: C2 ruling (2026-11-04): a same-wave sibling whose would-be commit cannot be built (its patch.diff no longer applies onto cut_base) is not a trial partner — publish will never push it and the fold will never merge it, so leave it out of the trial and check the candidate against the remaining siblings. This is a new carve-out from the 2026-10-27 "cannot complete → refuse" ruling, not the shared-path fallback it forbids. Amend leg (e) accordingly and add a leg: base moves under accepted sibling 10; unrelated siblings 11/12 are accepted and published, 10 is held as unpushed as on main. C1: the stale same-wave row after a partner's failed publish is left to the 0.62 follow-up (driver-owned accept-check record, refs #712); no change in this slice beyond fixing the parked message so it does not point at a PR that does not exist. Docs/docstring: "the bundle accepted first is kept" → add "unless an earlier override already has the fold holding a bundle of the wave" (docs/07-crosscutting.md, integrate.same_wave_clash docstring). Keep everything else: core refusal, retry rule, re-offer bound and park were reviewed clean.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  C2 ruling (2026-11-04): a same-wave sibling whose would-be commit cannot be built (its patch.diff no longer applies onto cut_base) is not a trial partner — publish will never push it and the fold will never merge it, so leave it out of the trial and check the candidate against the remaining siblings. This is a new carve-out from the 2026-10-27 "cannot complete → refuse" ruling, not the shared-path fallback it forbids. Amend leg (e) accordingly and add a leg: base moves under accepted sibling 10; unrelated siblings 11/12 are accepted and published, 10 is held as unpushed as on main.
  C1: the stale same-wave row after a partner's failed publish is left to the 0.62 follow-up (driver-owned accept-check record, refs #712); no change in this slice beyond fixing the parked message so it does not point at a PR that does not exist.
  Docs/docstring: "the bundle accepted first is kept" → add "unless an earlier override already has the fold holding a bundle of the wave" (docs/07-crosscutting.md, integrate.same_wave_clash docstring).
  Keep everything else: core refusal, retry rule, re-offer bound and park were reviewed clean.
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

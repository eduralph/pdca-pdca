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

Review accept-time refusal of same-wave textual conflicts in stack-mode flow runs, including failed-check retries, bounded sign-off re-offers, and deferred re-planning (#782, partial #395).

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The binding hold-count rule, applicable waves, override policy, and recovery outcomes are explicit and falsifiable; brief.md:4, brief.md:21, template/src/pdca_harness/flow.py:3863. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the six production/docs changes reproduced 19 assertion failures across 21 tests, including the double-publish case; review-red.log:63, review-red.log:346. |
| C3 Change | PASS | Both flow accept routes use the refusal before recording acceptance, preserving the C6 boundary and the stated wave exclusions; template/src/pdca_harness/flow.py:212, template/src/pdca_harness/flow.py:3327, template/src/pdca_harness/flow.py:3863. |
| C4 Verification (red→green) | PASS | Restoring the same stash made all 21 regression tests pass; the independent driver run also passed 2,967 tests (two skips), consistent with the frozen red→green evidence; review-green.log:3, review-suite.log:1976, gate-logs/C4-verify.log:919. |
| C5 Causal adequacy | PASS | Real Git trials distinguish sibling conflicts from line conflicts, and regressions exercise publish-cut parity, nested cleanup failures, and re-planning before scheduling; template/src/pdca_harness/integrate.py:824, template/src/pdca_harness/integrate.py:2066, template/tests/test_flow_same_wave_accept_trial.py:459, template/tests/test_flow_same_wave_accept_trial.py:640, template/tests/test_flow_same_wave_accept_trial.py:829. |
| T1 Structure | PASS | The change follows existing flow, integration-lock, publish-base, and sign-off boundaries; attempt-specific refusal state archives with its attempt; template/src/pdca_harness/integrate.py:811, template/src/pdca_harness/publish.py:765, template/src/pdca_harness/state.py:175. |
| T2 Shape | PASS | Independently rerun docs lint, 70-page rendering/link audit, production-import scanner, and diff whitespace check passed; review-scanners.log:2, review-scanners.log:6, review-prod-path.log:1; documented behavior: docs/07-crosscutting.md:792. |
| T3 Runtime | PASS | Independent driver coverage passed 2,967 tests (two skips), and the root suite passed 47 tests (one skip) using the installed Copier library environment; frozen gate evidence additionally records its 52-test root run; review-suite.log:1976, review-root-copier.log:5, gate-logs/T3-suite.log:83. |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the substantive contribution audit must rerun at publish, as recorded by the deferred gate; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm semantic distinctness from rejected #395 designs — affected-path searches cover merged and closed work, including related fold-time fixes, but the rejected local iterations are only summarized in the supplied brief; review-prior-art.log:1, review-closed-art.log:17, brief.md:265. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Approve the operational tradeoff — a ticked conflict row intentionally permits a conflicting PR, while line conflicts, final/one-wave runs, and standalone acceptance remain outside this refusal; docs/07-crosscutting.md:801, docs/07-crosscutting.md:825. |

All source citations above are relative to the supplied `$PDCA_TARGET`; evidence-log and brief citations are relative to this review directory. The target was readable, the production stash restored cleanly, and no source fix was made by the reviewer.

The independent red→green replay kept the added regression file present while stashing the production changes, ran `PYTHONPATH=src python3 -m unittest discover -s tests -p test_flow_same_wave_accept_trial.py` from `target/template`, restored the stash, and ran the identical command again. Test scratch files were directed beneath this review directory. `review-stash.log` records restoration. The first root replay exited 77 because the default Python cannot import Copier (`review-root-suite.log:6`); rerunning with `/home/eddie/.local/share/copier-venv/bin/python3` exercised the real installed Copier library and passed (`review-root-copier.log:5`). The new tests exercise the real flow accept route and real Git; the stipulated sign-off, build, and GitHub boundaries are stubbed, so these results do not assert a live GitHub run.

Prior-art checks queried each affected path at the reviewed base commit `565b373af9b5d88134804138d9e65376ee976303` and searched closed work by the same paths. File lists for closed PRs #690, #751, #753, #733, and #848 were inspected; #848 contains the prerequisite standalone-decision cleanup. Public parent #395 comments were also read. This confirms that the searches ran; assessing supersession of the rejected local designs remains a human judgment.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_782 (same-wave conflict refused at accept)

Verdict: the red→green evidence holds. Two concrete failing cases survive, and both need a
human ruling rather than a rebuild. Probes are in `scratch/` in this sandbox and were run
against the patched target.

- NEEDS-HUMAN [human] — **One already-accepted sibling whose patch stops applying blocks every other bundle of its wave on that target, even bundles that share no file with it, for the rest of the run.** `integrate.same_wave_clash` builds every sibling's would-be commit before any merge and raises on the first one that fails (`template/src/pdca_harness/integrate.py:827`, step text at `:857`). `flow._same_wave_refused` turns any exception into a "check could not complete" refusal (`template/src/pdca_harness/flow.py:301-309`). Concrete case, reproduced with `scratch/probe_stale_sibling.py` on the real `flow_ids` → `_drive_wave` path: wave 0 = 10 (edits `shared.txt` line 2), 11 (new `eleven.txt`), 12 (new `twelve.txt`); wave 1 = 20 (depends on 12). After the builds, `origin/main` gets a commit that touches line 2. Everyone accepts. Result: 10 COMPLETE; 11 and 12 AWAITING_SIGNOFF, each with "check could not complete" because "issue_10's would-be commit could not be built: its patch.diff does not apply onto origin/main"; 20 stays PLANNED; exit 1. On `main`, 10's real publish fails at the same `git apply` (`publish.py:301`), so 10 is held as unpushed while 11 and 12 get PRs and 20 builds. So for 11 and 12 this is a regression against today. The row's advice ("Fix that, then tick this row and accept it again", `flow.py:352`; docs `docs/07-crosscutting.md:809`) cannot be followed in this run: what failed is 10's patch, and 10 is already COMPLETE, so every tick retries and fails again. The 2026-10-27 ruling ("cannot complete → refuse, no fallback") was written with the candidate's own check in mind. A human should decide whether it also covers a sibling that publish itself will never push, and so the fold will never merge. One option: leave such a sibling out of the trial. That is not the shared-path fallback the ruling forbids, but it is a policy call, not a builder fix.

- NEEDS-HUMAN [human] — **Leg (k)'s re-run passes only because the test ticks the stale same-wave row. With a plain accept, B is parked, which is not what the brief says.** The brief's leg (k) says that on a re-run naming A and B, "B has no accepted same-wave sibling, so its accept needs no check and B is accepted and published as today." The test's script for 11 is `[ACCEPT, NOTHING, OVERRIDE]` (`template/tests/test_flow_same_wave_accept_trial.py:925`), so run 2's session ticks this feature's row too. `scratch/probe_k_plain_accept.py` runs the same leg with a plain `ACCEPT` in run 2. Result: 11 stays AWAITING_SIGNOFF, 21 stays PLANNED, exit 1. C6 blocks first on run 1's still-open row (`flow.py:205-207`), so the check that would find no sibling never runs (`flow.py:212`), and after one session 11 is parked. The parked line is also wrong for run 2. It says 11 "conflicts with issue_10's, accepted in wave 0" and tells the human to wait until "issue_10's PR has merged into your base", but issue_10 has no PR (its publish failed) and is not in this run's wave. It also says the session "recorded nothing that settled it" (`flow.py:625`) when the session did record an accept. Two readings, and a human must pick one: (1) the brief's "as today" assumed the human ticks the stale row, and the brief, docs and parked text should say so; or (2) the driver should re-check its own open same-wave row before C6 once the named partner is no longer a sibling. Reading (2) touches the "a §6 row is the human's" rule, so it is not a plain implementation fix.

- Attempted to refute, could not:
  - **Red→green is real.** I re-ran the new file on the patched target: 21/21 green. The gate log (`gate-logs/C4-verify.log:919-1267`) shows 19/21 red with the production change reverted. The two that stay green are (b) and (g), which are no-change legs. (a3) goes red only through its trial-spy assertion (`test_flow_same_wave_accept_trial.py:446`), which is acceptable for a leg whose behaviour must not change.
  - **The test drives production, not a copy.** Real `flow.flow_ids` → `_drive_wave` → `_apply_decision` → `integrate.same_wave_clash`, with real git. `_drive_wave` and `signoff.record` are not stubbed.
  - **The trial matches the fold:**
    - Order: the fold merges the wave's COMPLETE bundles in name order (`flow.py:3877`, then `accepted += complete`), the same as the trial.
    - Start point: `pre` matches the fold's `start_ref` (`integrate.py:611-612` vs `:808`).
    - When the check runs: the `_SameWave` condition is the same as the fold's non-dry `held_out` condition.
    - Locking: the lock mirrors the fold's. Only `_fold_lines` holds it (`flow.py:1768`), so there is no self-deadlock.
  - **The `publish._checkout_base` refactor changes nothing.** I compared it with the old `wave_stacked` logic (`publish.py:251-263`).
  - **`_trial`'s new `_put_back_after` keeps the error types** (`IntegrationTreeError`, `_LineBroken`) that the fold uses to decide whether to stop (`integrate.py:675-677`).
  - **The one-more-session bound cannot loop.** C6 runs before the check, so a refusal with a still-open row never re-enters `_refuse_conflict`. The `offered` counter resets only for a new row.

- Note, not a refutation: the C5 gate's evidence ("1 added driver-suite test(s) import the production package", `gate-logs/C5-prod-path.log`) only checks imports. The claim in (a4) that "each would-be commit is the one publish pushes" is checked against the test's own copy of publish's cut rule (`_cut`, `test_flow_same_wave_accept_trial.py:161`) and the reused `_publish_bundle` stub, not against `publish.publish`. The bridge to real publish is `test_cut_base_is_what_publish_cuts_from`, which compares only the fetched remote and the cut ref across four bundle shapes, not the resulting commit. That is adequate for the ref, but it does not cover commit hooks, which publish runs and `_would_be` skips with `--no-verify` (`integrate.py` `_would_be`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #782 (same-wave conflict refused at accept)

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. Line numbers are on the patched target at `$PDCA_TARGET`.

**Overall:** no blocking correctness bug found. I traced the main risks and they hold:

- **Re-offer loop (leg h).** After a refusal, the refused bundle's own open §6 row makes C6 (the existing accept guard that refuses while §6 has unticked rows) block every later accept before the same-wave check runs. So the "offered" count is not reset by a repeat refusal, and the bundle is parked after one more session as intended (`flow.py:203-213`, `flow.py:376-402`).
- **Shared worktree reuse.** `same_wave_clash` resets the local integration branch with `checkout -B` (`integrate.py:818`). The fold does the same before it builds (`integrate.py:618`), so the check leaves nothing behind that the fold reads.
- **`publish._checkout_base` refactor** (`publish.py:765-774`). It is equivalent to the old inline `wave_stacked and bool(wave_tip)` logic. `test_cut_base_is_what_publish_cuts_from` pins it against the real `publish.publish` for all four bundle shapes.
- **`_trial` cleanup change** (`integrate.py:2412-2431`). The only behaviour change is better error reporting: the first error is chained with `raise … from`, and a ^C (Ctrl-C) is no longer replaced by the reset error.
- **Tests.** The new tests go through the real `_drive_wave` and `flow_ids`, as the brief requires. The cut-base test closes the gap the iteration-1 carry-forward flagged.

Findings, all minor:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:548-555`: `_unpark` deletes the park marker *before* `driver.run_issue` re-opens the bundle, and runs it under `_isolate`. If `run_issue` raises, the error is swallowed. The bundle is then left `ITERATE_PLAN` with no marker, so this same run's `_build_all` re-plans and rebuilds it inside a wave whose layout came from the old brief. That is the outcome the park exists to prevent. Fix: delete the marker only after the bundle reaches `UNPLANNED`, or put it back on failure, and add a test that injects a `run_issue` failure.
- `template/src/pdca_harness/flow.py:363-373` (reuse): `_row_state` re-implements signoff's row matching (whitespace-collapsed, casefolded, sliced past the `- [ ]` prefix) on top of `open_needs_human` / `cleared_needs_human`. The same matching already lives in `signoff.ensure_needs_human_item` and in the new `signoff.reopen_needs_human_item` (`signoff.py:218-251`). A small `signoff` helper returning open / ticked / absent would keep the three matchers from drifting apart. If they drift, a ticked override row stops being recognised, and the bundle is refused forever.
- `template/src/pdca_harness/integrate.py:815-831` (efficiency): every accept that has at least one sibling fetches every remote (with `--prune`), rebuilds the would-be commit of *every* accepted sibling, and replays the siblings-only merge sequence (`alone`) from scratch. Across a wave of N bundles on one target that is O(N²) commit builds and merges plus N network fetches, all during the sign-off loop. That is fine at today's wave sizes (the #395 batch had four in wave 0). If waves grow, the siblings' would-be commits and their `alone` holds could be cached for the wave, since they only change when a sibling is added.
- `template/src/pdca_harness/integrate.py:836`: `len(held) <= len(alone)` compares counts, not sets. If adding `d` released one held sibling and held another, the result is `None`, yet the fold would now hold a different bundle. This is the literal 2026-10-23 ruling ("hold more bundles"), so it is noted here, not filed. The partner list built below it would be wrong in that case anyway, which is moot because nothing is returned.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Confirm semantic distinctness from rejected #395 designs — affected-path searches cover merged and closed work, including related fold-time fixes, but the rejected local iterations are only summarized in the supplied brief; review-prior-art.log:1, review-closed-art.log:17, brief.md:265.
- [ ] Validation — fitness-to-purpose — Approve the operational tradeoff — a ticked conflict row intentionally permits a conflicting PR, while line conflicts, final/one-wave runs, and standalone acceptance remain outside this refusal; docs/07-crosscutting.md:801, docs/07-crosscutting.md:825.
- [ ] **One already-accepted sibling whose patch stops applying blocks every other bundle of its wave on that target, even bundles that share no file with it, for the rest of the run.** `integrate.same_wave_clash` builds every sibling's would-be commit before any merge and raises on the first one that fails (`template/src/pdca_harness/integrate.py:827`, step text at `:857`). `flow._same_wave_refused` turns any exception into a "check could not complete" refusal (`template/src/pdca_harness/flow.py:301-309`). Concrete case, reproduced with `scratch/probe_stale_sibling.py` on the real `flow_ids` → `_drive_wave` path: wave 0 = 10 (edits `shared.txt` line 2), 11 (new `eleven.txt`), 12 (new `twelve.txt`); wave 1 = 20 (depends on 12). After the builds, `origin/main` gets a commit that touches line 2. Everyone accepts. Result: 10 COMPLETE; 11 and 12 AWAITING_SIGNOFF, each with "check could not complete" because "issue_10's would-be commit could not be built: its patch.diff does not apply onto origin/main"; 20 stays PLANNED; exit 1. On `main`, 10's real publish fails at the same `git apply` (`publish.py:301`), so 10 is held as unpushed while 11 and 12 get PRs and 20 builds. So for 11 and 12 this is a regression against today. The row's advice ("Fix that, then tick this row and accept it again", `flow.py:352`; docs `docs/07-crosscutting.md:809`) cannot be followed in this run: what failed is 10's patch, and 10 is already COMPLETE, so every tick retries and fails again. The 2026-10-27 ruling ("cannot complete → refuse, no fallback") was written with the candidate's own check in mind. A human should decide whether it also covers a sibling that publish itself will never push, and so the fold will never merge. One option: leave such a sibling out of the trial. That is not the shared-path fallback the ruling forbids, but it is a policy call, not a builder fix.
- [ ] **Leg (k)'s re-run passes only because the test ticks the stale same-wave row. With a plain accept, B is parked, which is not what the brief says.** The brief's leg (k) says that on a re-run naming A and B, "B has no accepted same-wave sibling, so its accept needs no check and B is accepted and published as today." The test's script for 11 is `[ACCEPT, NOTHING, OVERRIDE]` (`template/tests/test_flow_same_wave_accept_trial.py:925`), so run 2's session ticks this feature's row too. `scratch/probe_k_plain_accept.py` runs the same leg with a plain `ACCEPT` in run 2. Result: 11 stays AWAITING_SIGNOFF, 21 stays PLANNED, exit 1. C6 blocks first on run 1's still-open row (`flow.py:205-207`), so the check that would find no sibling never runs (`flow.py:212`), and after one session 11 is parked. The parked line is also wrong for run 2. It says 11 "conflicts with issue_10's, accepted in wave 0" and tells the human to wait until "issue_10's PR has merged into your base", but issue_10 has no PR (its publish failed) and is not in this run's wave. It also says the session "recorded nothing that settled it" (`flow.py:625`) when the session did record an accept. Two readings, and a human must pick one: (1) the brief's "as today" assumed the human ticks the stale row, and the brief, docs and parked text should say so; or (2) the driver should re-check its own open same-wave row before C6 once the named partner is no longer a sibling. Reading (2) touches the "a §6 row is the human's" rule, so it is not a plain implementation fix.
- [ ] `template/src/pdca_harness/flow.py:548-555`: `_unpark` deletes the park marker *before* `driver.run_issue` re-opens the bundle, and runs it under `_isolate`. If `run_issue` raises, the error is swallowed. The bundle is then left `ITERATE_PLAN` with no marker, so this same run's `_build_all` re-plans and rebuilds it inside a wave whose layout came from the old brief. That is the outcome the park exists to prevent. Fix: delete the marker only after the bundle reaches `UNPLANNED`, or put it back on failure, and add a test that injects a `run_issue` failure.
- [ ] **Leg (k), first half, and the "already-accepted sibling" definition describe a state production does not reach.** The brief says a bundle "already COMPLETE when the run started … counts, since the fold folds it too", and that it is "of this wave's `runnable`" and "in `published`". On the target, `flow_ids` skips a terminal id before driving (`flow.py:3458-3463`, `continue` at :3485), so it never enters `bundles`, `wave` or `runnable`. `published` and `accepted` both start empty each run (`flow.py:2799`, :2812). A finished id reaches the line through the pre-wave carry (`_finished_named` :1270-1280, `_carry_finished` :2887-2891). `B` then fails against `pre` itself, so `_held_by` returns None (`integrate.py:1803-1804`) and the case belongs to `_held_by_line`. That is the #747 line conflict the brief's Scope puts out of scope, and it is not a #674 same-wave conflict. The fixture's `_run` passes its drive list straight to `_drive_and_act` (`test_flow_same_wave_conflict.py:148`, :160), so a test can put a COMPLETE bundle in `runnable` and go green on a state `pdca flow` never produces. Revise by choosing one: make carried finished ids (`finished_heads`) trial partners and bring that case into scope, or drop the leg and state that a resumed partner is caught only at the fold. Also drive leg (k) through `flow_ids`.
- [ ] **Leg (k), second half, cannot be driven through the real path, and its filter is empty at accept time.** The brief excludes siblings in `held_unpushed` / `held_conflict` and asserts "A sibling in `held_unpushed` this wave is NOT a trial partner". `held_unpushed` is filled only at `flow.py:3094-3096`, and `held_conflict` only by the fold at :3111-3117. Both run after `_drive_wave` (:3021) and after that wave's publish loop. Both sets are per-run locals (:2805, :2811), so during wave k they can name only earlier-wave bundles, which are not in wave k's `runnable`. The leg can only pass by seeding the set by hand, which contradicts the brief's own rule that everything goes through the real path. The real case is left unruled: `A` is accepted, `B` is refused against `A`, and then `A`'s publish fails (:3066-3070). `B` is now parked on a partner with no branch and no PR. Replace the leg with this sequence and state the expected outcome.
- [ ] **Every conflict leg is in wave 0, so the rule is never tested where `pre` differs from the base, and the trial's merge target is unspecified.** Leg (a) reads "A and B in wave 0". The design pointer says only that a sibling's would-be commit is its `patch.diff` on `checkout_base` (`publish.py:261-265`). It does not say what the trial merges onto. That choice decides the outcome, because `_held_by` is "decided on `pre`, the line as the wave found it" (`integrate.py:1792`). `pre` includes earlier waves and carried ids, and those are held in `integ` / `folded_tips` (`flow.py:2813-2816`), which `_drive_wave` does not receive (:2447-2448). The pointer at "`_drive_wave` … knows `k`, `wave_list` and `do_publish`" omits them. Two more outcomes are unstated. (1) A candidate that conflicts with `pre` makes the fold raise rather than hold (`integrate.py:1795`). Is that accepted, leaving the run to stop at the fold, or is it "check could not complete"? (2) The 2026-10-23 ruling counts "the fold hold[ing] more bundles", and the fold's holds include #747 (`integrate.py:661-666`), yet Scope excludes #747. Add a leg in a middle wave with an earlier wave already on the line and with own-base bundles (#727, `flow.py:2994-3000`), and name the merge target.
- [ ] **The `Depends on: 780` mechanism in the Ordering note is stale, and leg (j) relies on it.** The note and the "Plan-review response" say the dependency "puts this bundle in a LATER wave than 780, built on the wave fold of 780's accepted result". `dependency-state.json` reports 780 as `COMPLETE`, so 780 will not be in any wave of this bundle's run. On the target, if 780 is not named in the run and not merged, `_runnable` holds this bundle (`flow.py:793-798`, :828, #647). If it is named, it is skipped as terminal (:3458) and reaches the line only through the carry, and only when clean (:2880-2891). `cli._signoff` on the target has no decision cleanup (`cli.py:1504-1561`), and a refused accept leaves `signoff-decision` on disk (`flow.py:177-179`). So leg (j) fails on a tree without 780, and it is not the "regression check" the brief calls it. The id resolves, so this is not a phantom prerequisite, but the brief should state the condition: 780 merged to `main`, or the exact `pdca flow` invocation that names it.
- [ ] **`Conflicts with` does not match its own explanation.** The field reads `843, 844, 740`. The Ordering note justifies "464" and "740" ("464 adds a wave mode that gates the same wave/publish/fold block (flow.py:3021-3125)"). So 464 is described as a real overlap but not declared, while 843 and 844 are declared with no reason given. `dependency-state.json` lists only 780, and the target tree has no `#464`, `#780`, `#843`, `#844` or `#740` reference, so I could not resolve any of these ids. `waves.py:17` treats this field as the scheduling relation, so a missing edge lets the bundles share a wave and an unexplained edge can hold a partner (`flow.py:2928-2938`). Correct the list or the note.
- [ ] **Leg (i) hides a change to the iterate path, and `iterate-do` on a refused bundle has no leg.** `_apply_decision` records §9, unlinks the decision and archives `iterate-plan` immediately even with `apply_now=False` (`flow.py:185-186`, :205, :210-211, #174). "Parked … re-planned on the next run" needs a new branch here that also holds against the pre-apply (:2518) and `_build_all` (:2476) on later passes. The Design pointers name no such change, and the Scope mentions only "parked iterate-plan". Meanwhile `iterate-do` on `B` still rebuilds in the same run (:2476) and reassembly drops the row (leg f). The "offered once" marker is then already spent, so the rebuilt bundle may get no session, or an extra one beyond the "≤ 2" limit in leg (h). No leg decides this, nor `discontinue`. Add the iterate-do leg and say why iterate-plan is parked while iterate-do is not, or park both.
- [ ] **"Single-issue `flow`" is ambiguous, and the planned doc sentence is false for one reachable run.** The Goal says single-issue `flow` does not change, and the Scope has the docs say "a refused bundle is unfinished, exit 1". A one-id `pdca flow <id>` over a split parent goes through `flow_ids` → `_drive_and_act` (`cli.py:667`, `flow.py:3498`, docstring at :447-452) and folds between its adopted children's waves (`docs/07-crosscutting.md:738-740`). That meets every condition in the Goal (`k < len-1`, `do_publish`, stack mode), so a child can be refused. That shape's exit rule counts AWAITING_SIGNOFF as OK (`cli.py:798`, comment at :786-788), so it exits 0 or 3, not 1. Rule on whether adopted-child waves are in scope, add a leg, and qualify the doc sentence.
- [ ] **The design pointer for the row cannot deliver legs (e2)/(e4).** The brief points to `signoff.ensure_needs_human_item` for the row, but that function leaves a ticked row alone: "A row already there — open, or ticked by the human — is left alone" (`signoff.py:180-181`, :201-205). "Its row is re-opened unticked" therefore needs a new writer in `signoff.py`, one that reverses a human tick, which `flow.py:228` and C6 otherwise treat as final clearance. Name this addition in the Design pointers and the Scope so it gets reviewed as a deliberate exception.
- [ ] **I could not check the problem statement or the rulings against the tracker record.** `notes.json` and `sources/` are not in this sandbox (the Read failed and Glob finds only `brief.md`, `dependency-state.json` and `.claude/`). The "two real batches (2026-07 and 2026-08-01)" claim and all three "binding" rulings rest on `results/issue_395/brief.md:9-22` and `iteration-v9/brief.md:110-111`, which are outside my permitted inputs. Treat them as unverified by this review and confirm them at sign-off.
- [ ] T5 Judgment — Confirm prior art by all affected production, documentation, and test paths across merged history and closed/rejected work — this target exposes one synthetic base commit, and the brief records a search by only the earlier test path; review-prior-art.log:1, brief.md:265.
- [ ] **One accepted bundle whose patch no longer applies blocks every later accept on its target for the rest of the run, even bundles that share no file with it.** `integrate.same_wave_clash` builds the would-be commit of every sibling (template/src/pdca_harness/integrate.py:797, :825). In wave 0 the commit is cut from `<base_remote>/<base>` as fetched at accept time (`publish.cut_base` → `_checkout_base`, publish.py:777, :765). If the base has changed under a sibling's lines since Do built it, `_would_be` raises (integrate.py:855) and `_refuse_unchecked` (flow.py:405) refuses the candidate. A tick only retries, and the retry fails the same way. The row's advice, "fix what failed", cannot be followed during the run, because the broken bundle is already COMPLETE.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — `template/src/pdca_harness/flow.py:548-555`: `_unpark` deletes the park marker *before* `driver.run_issue` re-opens the bundle, and runs it under `_isolate`. If `run_issue` raises, the error is swallowed. The bundle is then left `ITERATE_PLAN` with no marker, so this same run's `_build_all` re-plans and rebuilds it inside a wave whose layout came from the old brief. That is the outcome the park exists to prevent. Fix: delete the marker only after the bundle reaches `UNPLANNED`, or put it back on failure, and add a test that injects a `run_issue` failure.. Deferred, not addressed here: 12 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-02

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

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

Review #782: refuse same-wave conflicting accepts before publication in stack-mode non-final waves, with retry-only check failures and bounded recovery sessions.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The acceptance boundary, hold-count rule, override policy, recovery semantics and excluded run shapes are explicit and falsifiable; brief.md:4, brief.md:28, brief.md:69; template/src/pdca_harness/flow.py:3882. |
| C2 Reproduction (red pre-fix) | PASS | Independently reverting the five production modules reproduced the forbidden COMPLETE outcome for the conflicting candidate; 21 assertion failures across 131 tests, without import errors; review-red.log:532, review-red.log:843; template/tests/test_flow_same_wave_accept_trial.py:392. |
| C3 Change | PASS | The affected files stay within the specified acceptance, integration, publication-base, sign-off-row and recovery scope; standalone sign-off cleanup and wave file discovery are untouched; patch.diff:1; template/src/pdca_harness/flow.py:205, template/src/pdca_harness/publish.py:777. |
| C4 Verification (red→green) | PASS | The same regression selection changed from 21 failures before the fix to all 131 tests passing after stash restoration; frozen C4 evidence independently agrees; review-red.log:843, review-green.log:472, gate-logs/C4-verify.log:1293. |
| C5 Causal adequacy | PASS | Real-git evidence covers conflicting versus clean shared-file changes, reversed acceptance order, line-only clashes, failed-check retries and recovery after failed archival; it exercises production acceptance and fold logic rather than a copied oracle; template/tests/test_flow_same_wave_accept_trial.py:392, template/tests/test_flow_same_wave_accept_trial.py:640, template/tests/test_flow_same_wave_accept_trial.py:904; review-prod-path.log:1. |
| T1 Structure | PASS | Both decision routes share the acceptance check, and publication and the trial share the checkout-base rule; existing fold attribution remains the conflict authority, reducing divergent policy; template/src/pdca_harness/flow.py:701, template/src/pdca_harness/flow.py:3367, template/src/pdca_harness/integrate.py:894, template/src/pdca_harness/publish.py:794. |
| T2 Shape | PASS | Independent whitespace validation and docs lint passed, and rendering audited all 70 pages without broken internal links; frozen host-CI parity evidence also passes; review-docs.log:2, gate-logs/T2-docs.log:11, gate-logs/host-ci-docs.log:11. |
| T3 Runtime | PASS | Independent offline driver discovery passed 2,969 tests with two skips; frozen root-suite evidence shows 52 executed tests passing, including render and update compatibility; review-suite.log:1975, gate-logs/T3-suite.log:83. |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the substantive audit is deferred to the mandatory publish-time rerun, not treated as verified here; gate-logs/T4-contribution.log:10. |
| T5 Judgment | PASS | Affected-path history and all ten returned closed/unmerged PR file lists were checked; related carry, merge and auto-iteration work does not supply this accept-time behavior, whose absence was independently reproduced; review-prior-art.log:3, review-red.log:532; template/src/pdca_harness/flow.py:283. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the documented refusal, override, retry and next-run re-plan workflow meets operator needs — real-git tests establish mechanics, while usability and operational fitness require human sign-off; docs/07-crosscutting.md:792, docs/07-crosscutting.md:814. |

Source citations beginning `template/` or `docs/` are relative to `$PDCA_TARGET` (`target/`); evidence-log citations are relative to this review directory. The disposable target was readable and current enough to execute both legs. Production changes were restored, and no source edits were made by this review.

Independent verification retained both regression test files while stashing only `flow.py`, `integrate.py`, `publish.py`, `signoff.py` and `state.py`. From `target/template`, both legs ran `PYTHONPATH=src python3 -m unittest tests.test_flow_same_wave_accept_trial tests.test_flow_slice`. Red exited 1 with 21 assertion failures; green exited 0 with 131 passes. The subsequent full driver suite exited 0. Git, patch application, commit construction and merge trials were real; model sessions and GitHub publication were stubbed as the brief requires, and the fixture exhibited the forbidden failure before the fix.

The instance-scoped gate wrappers are absent from this snapshot. Their frozen logs were read instead of treating wrapper absence as a defect. Copier is unavailable in the reviewer environment, so the root render/update suite was assessed from the frozen log, which records actual test execution and an OK result. Docs lint, site rendering/link audit and the shipped production-import scanner were independently rerun. The brief declares no external dependencies; no required real-git dependency remained unmet. The shipped INTEGRATION §4 adds no enumerated human-only criteria beyond its TODO placeholder (template/docs/INTEGRATION.md.jinja:80).

Prior-art queries used the original base SHA `565b373af9b5d88134804138d9e65376ee976303`, requesting the ten latest commits for each of the eight affected paths. All ten closed/unmerged PR search results had their changed-file lists fetched and compared by path; overlapping earlier work includes PRs #637–#639, #648–#649 and #598–#600. The new regression path has no base history. Commands, paths and results are recorded in review-prior-art.log. This is a bounded prior-art audit, not a claim that all historical design choices can be mechanically proven equivalent.

No implementation defect was found in the reviewed scope. Human sign-off should assess the recovery wording and workflow in docs/07-crosscutting.md:792, using the independently passing refusal/override and parked-replan scenarios as behavioral evidence (template/tests/test_flow_same_wave_accept_trial.py:570, template/tests/test_flow_same_wave_accept_trial.py:849).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_782 (same-wave conflict refused at accept)

Re-ran the proof myself, in copies of the pre-fix and post-fix trees inside my sandbox: `tests.test_flow_same_wave_accept_trial` gives 23/23 OK with the fix and 21/23 FAIL without it. Every red case fails on an assertion, not on an import or attribute error. The two that stay green on both sides are (b) and (g), which is correct for them. The tests drive production code: `flow.flow_ids` → the real `_drive_wave` → `_apply_decision` → the real `integrate.same_wave_clash` on real git. Faults are injected through the real `integrate._git` / `_merge` / `_reset_tree`, not by mocking the check away, and `cut_base` is compared against a real `publish.publish` dry run. I found no tautology and no parallel copy. Two concrete gaps came out of probes I added (sandbox only, `work/adv/test_adv_scratch.py`, a subclass of the bundle's `_Trial`):

- NEEDS-HUMAN [human] — **Leg (k)'s re-run passes only because the session overrides; a plain accept is refused by a stale row.** The brief says that on the re-run "B has no accepted same-wave sibling, so its accept needs no check and B is accepted and published as today". The test gets there with `self.script["11"] = [ACCEPT, NOTHING, OVERRIDE]` (`template/tests/test_flow_same_wave_accept_trial.py:988`). `OVERRIDE` ticks this feature's own row too. With `[ACCEPT, NOTHING, ACCEPT]` (the human clears Check's rows the usual way), run 2 ends with issue_11 still `AWAITING_SIGNOFF` and rc 1. Run 1's row is still open in §6, so C6 refuses at `template/src/pdca_harness/flow.py:205` before any check runs. The end-of-wave line in run 2 is also wrong. `_report_same_wave` (`flow.py:643`) reprints run 1's stored `why`/`step`: "conflicts with issue_10's, accepted in wave 0 … start that run once issue_10's PR has merged". But in run 2 issue_10 is not in the wave (it is skipped as terminal), no check ran, and issue_10 has no PR at all, because its publish failed. A human has to decide: should a feature row whose partner is no longer a sibling keep blocking C6 (then the brief's "as today" and the test should say a tick is needed, and the message should say the row is from an earlier refusal), or should it be retired (a second exception to "a tick is final clearance", which the brief does not allow today)?
- NEEDS-HUMAN [impl] — **"The bundle accepted first is kept" is false after an earlier override.** This is claimed at `docs/07-crosscutting.md:801` and in the `same_wave_clash` docstring (`template/src/pdca_harness/integrate.py:777`). The rule only compares counts (`integrate.py:836`, `len(held) <= len(alone)`). Concrete case, run through the real flow: wave 0 has 09 (changes line 2), 10 (lines 2 and 8) and 12 (line 8), plus a later wave. 10 is accepted first. 12 is refused, then overridden by a tick, so the fold is set to hold 12. Then 09 is accepted with a plain accept and no tick: `alone` holds {12} and `held` holds {10}, one each, so 09 passes. The fold then holds **10**, the bundle accepted first (`holds == {"10": "conflict"}`, rc 3), and keeps 12 and 09. This is allowed by the 2026-10-23 count ruling and its accepted override loophole, so the behaviour stands. The two sentences need to say "unless an override already has the fold holding a bundle of the wave". Low severity: a one-sentence fix in the docs and the docstring.
- Minor note (not a gate item): the check takes `integ_lock` with the default `wait=True` (`integrate.py:811`) during sign-off apply, which never touched git before. A concurrent run of another batch on the same target holds that lock through its fold and re-gate. So this run's apply can block for the length of that re-gate, after the human's session, with no stderr line saying why.

Attempted and could not refute:
- **Fidelity to the fold.** Same `_held_by` call shape. `pre` = `folded_tips` or `<base_remote>/<base>`, the same as the fold's continue/fresh `start_ref` (`integrate.py:611-612`). Same name order, same sibling set (COMPLETE, same `(repo, base)`, `_fold_candidates`). A candidate that conflicts with `pre` alone is not counted, which matches (a3).
- **Would-be commit = published commit.** Same fetch, `checkout`, `apply`, `add --all` and commit steps as `publish.py:298-311`. The `_checkout_base` refactor keeps publish's behaviour unchanged. (a4) checks that tree and parent equal the pushed branch.
- **The re-offer bound can't spin.** After a refusal the open row makes C6 refuse every later apply. So `offered` reaches 1 and stays there, and is reset to 0 only by a new refusal after a tick.
- **Exception chaining.** The `_trial` / `_put_back_after` change keeps the error types the fold catches, and `cause` defaults to the message.
- **Sweep re-plan path.** `do_plan_batch` with both `ids` and `csv` only adds a hint to the prompt (`leaves.py:1767-1774`); it does not re-sweep the CSV.
- **Claims (#565).** Ids are claimed before `flow_ids` calls `_unpark` (`cli.py:667`, `flow.py:4315`).
- **Call sites.** `_drive_wave` has exactly one caller, so `same_wave` can't be skipped (`flow.py:3886`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_782 (same-wave conflict refused at accept)

Lens: bugs the patch adds, plus reuse / simplification / efficiency. Grounded on `$PDCA_TARGET`
(working tree = base c48df96 + this patch). I found no correctness bug that needs a human
or a rebuild. Below: what I checked and found sound, then two low-priority notes.

## Checked and found sound

- I suspected the refused bundle would spin to the pass budget, since its `signoff-decision`
  file is kept after a refusal (template/src/pdca_harness/flow.py:208-213). It doesn't. The
  feature's own §6 row is open, so the C6 guard (the existing "§6 NEEDS-HUMAN still open"
  check, flow.py:205-207) refuses every later re-apply before `_same_wave_refused` runs. So
  the refusal record's `offered` count is not reset to 0 by the stale accept, and `_parked`
  (flow.py:501) does stop it after one more session. A tick gets past C6 and reaches the
  check, which is the intended override / retry path.
- `integrate.same_wave_clash` (template/src/pdca_harness/integrate.py:756) follows the fold's
  rule. It uses the same `_held_by`, merges in name order onto `pre`, and skips a commit
  that conflicts with `pre` alone (not held, not merged), as `fold` does. `pre` is
  `folded_tips.get(target)`, else `<base_remote>/<base>`. That matches the fold's
  `continue`/`fresh` choice from `folded_this_run=dict(folded_tips)` (integrate.py:564-565,
  flow.py:3980). The line branch name uses the same `run_batch` as the fold (flow.py:3883 vs
  :3980). Target keys `(repo_spec, base)` come from `_resolve_target` on both sides.
- `_would_be` (integrate.py, below :827) uses publish's own steps (`git apply`, then
  `add --all`, publish.py:301-307). It builds on `publish.cut_base`, which shares
  `_checkout_base` with `publish()`. That refactor (publish.py:257-263) is equivalent to the
  old `wave_stacked and bool(wave_tip)` rule.
- Locking: the check takes `integ_lock` on its own `ExitStack` from `_drive_wave`. That is
  never inside `_fold_lines`' lock scope (flow.py:1787), so the run can't deadlock on its own
  flock (the file lock both use).
- The `_trial` / `_put_back_after` rewrite keeps the old behaviour. A clean exit still
  raises the reset error as-is. A failed step plus a failed reset now raises the reset error
  `from` the step's error. A `^C` (`BaseException`) is never replaced.
- In `flow_ids`, `_unpark` runs after the CLI has already claimed every id
  (flow.py:4282-4283 docstring). That meets `_unpark`'s "the caller holds the claim" rule.

## Notes (advisory, no action required)

- template/src/pdca_harness/flow.py:4315 — `flow_ids` un-parks (archives to UNPLANNED) every
  parked id even when neither `plan_missing` nor `csv` is set, so no Plan pre-pass follows
  (flow.py:4318). With `plan_missing=False` the bundle would be archived, then dropped as
  briefless, with its parked iterate-plan used up. Only `cli._flow` calls this today, and it
  always passes `plan_missing=True` (cli.py:667), so nothing breaks now. Guarding the loop
  with `if plan_missing or csv:` would make the coupling explicit.
- template/src/pdca_harness/integrate.py:815-827 — efficiency. Each accept re-fetches and
  rebuilds every accepted sibling's would-be commit, then re-runs the sibling-only fold
  (`alone`). So a wave of n bundles on one target costs O(n²) builds and n fetches during
  sign-off. That's fine at today's wave sizes. If waves grow, caching each sibling's
  would-be commit per wave (keyed on its patch hash and cut ref) would remove the repeat
  work. Not worth doing in this bundle.

No NEEDS-HUMAN findings from this lens.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Decide whether the documented refusal, override, retry and next-run re-plan workflow meets operator needs — real-git tests establish mechanics, while usability and operational fitness require human sign-off; docs/07-crosscutting.md:792, docs/07-crosscutting.md:814.
- [x] **Leg (k)'s re-run passes only because the session overrides; a plain accept is refused by a stale row.** The brief says that on the re-run "B has no accepted same-wave sibling, so its accept needs no check and B is accepted and published as today". The test gets there with `self.script["11"] = [ACCEPT, NOTHING, OVERRIDE]` (`template/tests/test_flow_same_wave_accept_trial.py:988`). `OVERRIDE` ticks this feature's own row too. With `[ACCEPT, NOTHING, ACCEPT]` (the human clears Check's rows the usual way), run 2 ends with issue_11 still `AWAITING_SIGNOFF` and rc 1. Run 1's row is still open in §6, so C6 refuses at `template/src/pdca_harness/flow.py:205` before any check runs. The end-of-wave line in run 2 is also wrong. `_report_same_wave` (`flow.py:643`) reprints run 1's stored `why`/`step`: "conflicts with issue_10's, accepted in wave 0 … start that run once issue_10's PR has merged". But in run 2 issue_10 is not in the wave (it is skipped as terminal), no check ran, and issue_10 has no PR at all, because its publish failed. A human has to decide: should a feature row whose partner is no longer a sibling keep blocking C6 (then the brief's "as today" and the test should say a tick is needed, and the message should say the row is from an earlier refusal), or should it be retired (a second exception to "a tick is final clearance", which the brief does not allow today)?
- [ ] **"The bundle accepted first is kept" is false after an earlier override.** This is claimed at `docs/07-crosscutting.md:801` and in the `same_wave_clash` docstring (`template/src/pdca_harness/integrate.py:777`). The rule only compares counts (`integrate.py:836`, `len(held) <= len(alone)`). Concrete case, run through the real flow: wave 0 has 09 (changes line 2), 10 (lines 2 and 8) and 12 (line 8), plus a later wave. 10 is accepted first. 12 is refused, then overridden by a tick, so the fold is set to hold 12. Then 09 is accepted with a plain accept and no tick: `alone` holds {12} and `held` holds {10}, one each, so 09 passes. The fold then holds **10**, the bundle accepted first (`holds == {"10": "conflict"}`, rc 3), and keeps 12 and 09. This is allowed by the 2026-10-23 count ruling and its accepted override loophole, so the behaviour stands. The two sentences need to say "unless an override already has the fold holding a bundle of the wave". Low severity: a one-sentence fix in the docs and the docstring.
- [x] **Leg (k), first half, and the "already-accepted sibling" definition describe a state production does not reach.** The brief says a bundle "already COMPLETE when the run started … counts, since the fold folds it too", and that it is "of this wave's `runnable`" and "in `published`". On the target, `flow_ids` skips a terminal id before driving (`flow.py:3458-3463`, `continue` at :3485), so it never enters `bundles`, `wave` or `runnable`. `published` and `accepted` both start empty each run (`flow.py:2799`, :2812). A finished id reaches the line through the pre-wave carry (`_finished_named` :1270-1280, `_carry_finished` :2887-2891). `B` then fails against `pre` itself, so `_held_by` returns None (`integrate.py:1803-1804`) and the case belongs to `_held_by_line`. That is the #747 line conflict the brief's Scope puts out of scope, and it is not a #674 same-wave conflict. The fixture's `_run` passes its drive list straight to `_drive_and_act` (`test_flow_same_wave_conflict.py:148`, :160), so a test can put a COMPLETE bundle in `runnable` and go green on a state `pdca flow` never produces. Revise by choosing one: make carried finished ids (`finished_heads`) trial partners and bring that case into scope, or drop the leg and state that a resumed partner is caught only at the fold. Also drive leg (k) through `flow_ids`.
- [x] **Leg (k), second half, cannot be driven through the real path, and its filter is empty at accept time.** The brief excludes siblings in `held_unpushed` / `held_conflict` and asserts "A sibling in `held_unpushed` this wave is NOT a trial partner". `held_unpushed` is filled only at `flow.py:3094-3096`, and `held_conflict` only by the fold at :3111-3117. Both run after `_drive_wave` (:3021) and after that wave's publish loop. Both sets are per-run locals (:2805, :2811), so during wave k they can name only earlier-wave bundles, which are not in wave k's `runnable`. The leg can only pass by seeding the set by hand, which contradicts the brief's own rule that everything goes through the real path. The real case is left unruled: `A` is accepted, `B` is refused against `A`, and then `A`'s publish fails (:3066-3070). `B` is now parked on a partner with no branch and no PR. Replace the leg with this sequence and state the expected outcome.
- [x] **Every conflict leg is in wave 0, so the rule is never tested where `pre` differs from the base, and the trial's merge target is unspecified.** Leg (a) reads "A and B in wave 0". The design pointer says only that a sibling's would-be commit is its `patch.diff` on `checkout_base` (`publish.py:261-265`). It does not say what the trial merges onto. That choice decides the outcome, because `_held_by` is "decided on `pre`, the line as the wave found it" (`integrate.py:1792`). `pre` includes earlier waves and carried ids, and those are held in `integ` / `folded_tips` (`flow.py:2813-2816`), which `_drive_wave` does not receive (:2447-2448). The pointer at "`_drive_wave` … knows `k`, `wave_list` and `do_publish`" omits them. Two more outcomes are unstated. (1) A candidate that conflicts with `pre` makes the fold raise rather than hold (`integrate.py:1795`). Is that accepted, leaving the run to stop at the fold, or is it "check could not complete"? (2) The 2026-10-23 ruling counts "the fold hold[ing] more bundles", and the fold's holds include #747 (`integrate.py:661-666`), yet Scope excludes #747. Add a leg in a middle wave with an earlier wave already on the line and with own-base bundles (#727, `flow.py:2994-3000`), and name the merge target.
- [x] **The `Depends on: 780` mechanism in the Ordering note is stale, and leg (j) relies on it.** The note and the "Plan-review response" say the dependency "puts this bundle in a LATER wave than 780, built on the wave fold of 780's accepted result". `dependency-state.json` reports 780 as `COMPLETE`, so 780 will not be in any wave of this bundle's run. On the target, if 780 is not named in the run and not merged, `_runnable` holds this bundle (`flow.py:793-798`, :828, #647). If it is named, it is skipped as terminal (:3458) and reaches the line only through the carry, and only when clean (:2880-2891). `cli._signoff` on the target has no decision cleanup (`cli.py:1504-1561`), and a refused accept leaves `signoff-decision` on disk (`flow.py:177-179`). So leg (j) fails on a tree without 780, and it is not the "regression check" the brief calls it. The id resolves, so this is not a phantom prerequisite, but the brief should state the condition: 780 merged to `main`, or the exact `pdca flow` invocation that names it.
- [x] **`Conflicts with` does not match its own explanation.** The field reads `843, 844, 740`. The Ordering note justifies "464" and "740" ("464 adds a wave mode that gates the same wave/publish/fold block (flow.py:3021-3125)"). So 464 is described as a real overlap but not declared, while 843 and 844 are declared with no reason given. `dependency-state.json` lists only 780, and the target tree has no `#464`, `#780`, `#843`, `#844` or `#740` reference, so I could not resolve any of these ids. `waves.py:17` treats this field as the scheduling relation, so a missing edge lets the bundles share a wave and an unexplained edge can hold a partner (`flow.py:2928-2938`). Correct the list or the note.
- [x] **Leg (i) hides a change to the iterate path, and `iterate-do` on a refused bundle has no leg.** `_apply_decision` records §9, unlinks the decision and archives `iterate-plan` immediately even with `apply_now=False` (`flow.py:185-186`, :205, :210-211, #174). "Parked … re-planned on the next run" needs a new branch here that also holds against the pre-apply (:2518) and `_build_all` (:2476) on later passes. The Design pointers name no such change, and the Scope mentions only "parked iterate-plan". Meanwhile `iterate-do` on `B` still rebuilds in the same run (:2476) and reassembly drops the row (leg f). The "offered once" marker is then already spent, so the rebuilt bundle may get no session, or an extra one beyond the "≤ 2" limit in leg (h). No leg decides this, nor `discontinue`. Add the iterate-do leg and say why iterate-plan is parked while iterate-do is not, or park both.
- [x] **"Single-issue `flow`" is ambiguous, and the planned doc sentence is false for one reachable run.** The Goal says single-issue `flow` does not change, and the Scope has the docs say "a refused bundle is unfinished, exit 1". A one-id `pdca flow <id>` over a split parent goes through `flow_ids` → `_drive_and_act` (`cli.py:667`, `flow.py:3498`, docstring at :447-452) and folds between its adopted children's waves (`docs/07-crosscutting.md:738-740`). That meets every condition in the Goal (`k < len-1`, `do_publish`, stack mode), so a child can be refused. That shape's exit rule counts AWAITING_SIGNOFF as OK (`cli.py:798`, comment at :786-788), so it exits 0 or 3, not 1. Rule on whether adopted-child waves are in scope, add a leg, and qualify the doc sentence.
- [x] **The design pointer for the row cannot deliver legs (e2)/(e4).** The brief points to `signoff.ensure_needs_human_item` for the row, but that function leaves a ticked row alone: "A row already there — open, or ticked by the human — is left alone" (`signoff.py:180-181`, :201-205). "Its row is re-opened unticked" therefore needs a new writer in `signoff.py`, one that reverses a human tick, which `flow.py:228` and C6 otherwise treat as final clearance. Name this addition in the Design pointers and the Scope so it gets reviewed as a deliberate exception.
- [x] **I could not check the problem statement or the rulings against the tracker record.** `notes.json` and `sources/` are not in this sandbox (the Read failed and Glob finds only `brief.md`, `dependency-state.json` and `.claude/`). The "two real batches (2026-07 and 2026-08-01)" claim and all three "binding" rulings rest on `results/issue_395/brief.md:9-22` and `iteration-v9/brief.md:110-111`, which are outside my permitted inputs. Treat them as unverified by this review and confirm them at sign-off.
- [x] size backstop — this slice is behaving oversized: patch is 125 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Confirm prior art by all affected production, documentation, and test paths across merged history and closed/rejected work — this target exposes one synthetic base commit, and the brief records a search by only the earlier test path; review-prior-art.log:1, brief.md:265.
- [x] **One accepted bundle whose patch no longer applies blocks every later accept on its target for the rest of the run, even bundles that share no file with it.** `integrate.same_wave_clash` builds the would-be commit of every sibling (template/src/pdca_harness/integrate.py:797, :825). In wave 0 the commit is cut from `<base_remote>/<base>` as fetched at accept time (`publish.cut_base` → `_checkout_base`, publish.py:777, :765). If the base has changed under a sibling's lines since Do built it, `_would_be` raises (integrate.py:855) and `_refuse_unchecked` (flow.py:405) refuses the candidate. A tick only retries, and the retry fails the same way. The row's advice, "fix what failed", cannot be followed during the run, because the broken bundle is already COMPLETE.
- [ ] T5 Judgment — Confirm semantic distinctness from rejected #395 designs — affected-path searches cover merged and closed work, including related fold-time fixes, but the rejected local iterations are only summarized in the supplied brief; review-prior-art.log:1, review-closed-art.log:17, brief.md:265.
- [x] **One already-accepted sibling whose patch stops applying blocks every other bundle of its wave on that target, even bundles that share no file with it, for the rest of the run.** `integrate.same_wave_clash` builds every sibling's would-be commit before any merge and raises on the first one that fails (`template/src/pdca_harness/integrate.py:827`, step text at `:857`). `flow._same_wave_refused` turns any exception into a "check could not complete" refusal (`template/src/pdca_harness/flow.py:301-309`). Concrete case, reproduced with `scratch/probe_stale_sibling.py` on the real `flow_ids` → `_drive_wave` path: wave 0 = 10 (edits `shared.txt` line 2), 11 (new `eleven.txt`), 12 (new `twelve.txt`); wave 1 = 20 (depends on 12). After the builds, `origin/main` gets a commit that touches line 2. Everyone accepts. Result: 10 COMPLETE; 11 and 12 AWAITING_SIGNOFF, each with "check could not complete" because "issue_10's would-be commit could not be built: its patch.diff does not apply onto origin/main"; 20 stays PLANNED; exit 1. On `main`, 10's real publish fails at the same `git apply` (`publish.py:301`), so 10 is held as unpushed while 11 and 12 get PRs and 20 builds. So for 11 and 12 this is a regression against today. The row's advice ("Fix that, then tick this row and accept it again", `flow.py:352`; docs `docs/07-crosscutting.md:809`) cannot be followed in this run: what failed is 10's patch, and 10 is already COMPLETE, so every tick retries and fails again. The 2026-10-27 ruling ("cannot complete → refuse, no fallback") was written with the candidate's own check in mind. A human should decide whether it also covers a sibling that publish itself will never push, and so the fold will never merge. One option: leave such a sibling out of the trial. That is not the shared-path fallback the ruling forbids, but it is a policy call, not a builder fix.
- [x] **Leg (k)'s re-run passes only because the test ticks the stale same-wave row. With a plain accept, B is parked, which is not what the brief says.** The brief's leg (k) says that on a re-run naming A and B, "B has no accepted same-wave sibling, so its accept needs no check and B is accepted and published as today." The test's script for 11 is `[ACCEPT, NOTHING, OVERRIDE]` (`template/tests/test_flow_same_wave_accept_trial.py:925`), so run 2's session ticks this feature's row too. `scratch/probe_k_plain_accept.py` runs the same leg with a plain `ACCEPT` in run 2. Result: 11 stays AWAITING_SIGNOFF, 21 stays PLANNED, exit 1. C6 blocks first on run 1's still-open row (`flow.py:205-207`), so the check that would find no sibling never runs (`flow.py:212`), and after one session 11 is parked. The parked line is also wrong for run 2. It says 11 "conflicts with issue_10's, accepted in wave 0" and tells the human to wait until "issue_10's PR has merged into your base", but issue_10 has no PR (its publish failed) and is not in this run's wave. It also says the session "recorded nothing that settled it" (`flow.py:625`) when the session did record an accept. Two readings, and a human must pick one: (1) the brief's "as today" assumed the human ticks the stale row, and the brief, docs and parked text should say so; or (2) the driver should re-check its own open same-wave row before C6 once the named partner is no longer a sibling. Reading (2) touches the "a §6 row is the human's" rule, so it is not a plain implementation fix.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): C2 ruling (2026-11-04): a same-wave sibling whose would-be commit cannot be built (its patch.diff no longer applies onto cut_base) is not a trial partner — publish will never push it and the fold will never merge it, so leave it out of the trial and check the candidate against the remaining siblings. This is a new carve-out from the 2026-10-27 "cannot complete → refuse" ruling, not the shared-path fallback it forbids. Amend leg (e) accordingly and add a leg: base moves under accepted sibling 10; unrelated siblings 11/12 are accepted and published, 10 is held as unpushed as on main. C1: the stale same-wave row after a partner's failed publish is left to the 0.62 follow-up (driver-owned accept-check record, refs #712); no change in this slice beyond fixing the parked message so it does not point at a PR that does not exist. Docs/docstring: "the bundle accepted first is kept" → add "unless an earlier override already has the fold holding a bundle of the wave" (docs/07-crosscutting.md, integrate.same_wave_clash docstring). Keep everything else: core refusal, retry rule, re-offer bound and park were reviewed clean.
- By / date: Eduard Ralph / 2026-11-02

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up, milestone 0.62.0, refs #712 (#607): add a driver-owned "automated accept checks" record, separate from §6. The driver writes it and re-computes it on every accept, C6 reads it, and it defines a human override. First users: #782's same-wave hold (stale-row bug C1) and the unreadable-ledger row (flow.py:235).

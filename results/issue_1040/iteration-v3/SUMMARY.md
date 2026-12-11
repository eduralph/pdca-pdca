# Result — issue 1040 / settled-round-gate-rows

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A `[[gates.checks]]` row may declare `rounds = "settled"`. The default is `"every"`, so nothing changes until a row opts in. In a flow that may auto-iterate, a settled row is not run on a Check round the loop rebuilds. It runs exactly once per hand-over, on the round that stops for the human, before that round's SUMMARY is final. No bundle reaches the human (AWAITING_SIGNOFF offered to sign-off) unless every row, gating or not, has run on that exact patch. As a backstop, accept is refused while `check-gates.json` holds a `pending` row or Pass B's resume marker exists. That refusal cannot be waived: ticking the §6 item does not clear it (owner, #1040 comment 2: "Assembly must refuse to hand over a SUMMARY that still holds a `pending` row").
- Success criterion: In the offline driver suite, with `auto_iterate = true`, `max_auto_iters >= 2`, the size backstop off (`cfg.size_signal = {"rounds": 0}`, as `template/tests/test_autoiterate.py:619` does), a clean stub review, a **gating** row that fails on rounds 1 and 2 and passes on round 3, and an **advisory** row declared `rounds = "settled"`:
  - **(a) Wave path.** Driven by `flow._drive_wave`, the path `pdca flow <id>` takes through `flow.flow_ids` (`S/cli.py:672`, #468), the bundle auto-iterates twice. The settled row runs **exactly once** in total, on round 3. Pre-fix it runs 3 times.
  - **(a′) Single-bundle loop.** The same scenario driven by `flow.flow(cfg, "<id>", …)` also runs the settled row exactly once. Here rounds 2 and 3 are Checked *inside* `_apply_decision → driver.run_issue` (`S/flow.py:253`), not at `S/flow.py:888`. This leg catches a deferral that is set only around the first Check.
  - **(b)** The archived `iteration-v1/` and `iteration-v2/` `check-gates.json` record the settled row with `result = "pending"` and a non-empty reason in `path_line`. Never `pass`, and never the #401 `deferred`.
  - **(c)** Round 3's handed-over `check-gates.json` and SUMMARY contain no `pending` row.
  - **(d) Unwaivable refusal.** Take a bundle at AWAITING_SIGNOFF whose `check-gates.json` still holds a `pending` row. It gets a §6 NEEDS-HUMAN item naming that row. `flow.accept_blockers` still returns a blocker naming that row after **every** §6 row in `SUMMARY.md` is rewritten `- [x]`.
  - **(e) `pdca run` never defers.** `driver.run_issue` on a fresh PLANNED bundle with `cfg.auto_iterate = True` runs the settled row exactly once (counter = 1) and leaves no `pending` row. This separates "the flow defers" from "`cfg.auto_iterate` defers". `cfg.auto_iterate` is also set by `[driver].auto_iterate` / `PDCA_AUTO_ITERATE` (`S/config.py:759-762`), which plain `pdca run` reads.
  - **(f) Roll-up.** `gates._finalize` over rows that include a **gating** `pending` row returns `overall = "unverifiable"`. An **advisory** `pending` row leaves `overall` unchanged.
  - **(g) Fail-closed declaration.** In scenario (a), a row declared `rounds = "setled"` (typo) runs on every round (counter = 3), and stderr names the row id.
  - **(h) Resume.** Two cases, both with `check-settle.inprogress` present at AWAITING_SIGNOFF and `"check-settle.inprogress" in state.DOWNSTREAM_OF_BRIEF`:
    - **(h1)** The rows are still `pending` (a death while they ran). `driver.run_issue` runs them, removes the marker and leaves no `pending` row.
    - **(h2)** The rows are already spliced (a death after they ran). `driver.run_issue` does not run them again (the counter is unchanged), re-assembles and removes the marker.
  - **(i) Reviewer re-run.** In scenario (a), the advisory settled row is made to fail. `leaves.run_review` (counted through `mock.patch.object`) is then called once more on round 3, after Pass B. When the settled row passes, it is not called again.

  All legs are asserted by **Test file**, and the test is red without the production change. Reviewer-only surface (no test leg): the `host_ci` exclusion, which needs a CI host config; keeping `gate-logs/` across Pass B; the SUMMARY-edited-during-Pass-B hold; the `render_md` wording for `pending`.
- Repo + branch target: eduralph/pdca-harness @ `main`. This is an enhancement, not a maintenance fix (INTEGRATION §2). Milestone 0.61.1.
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

Review issue #1040, which lets opt-in gates skip rebuilt rounds and run on the exact patch handed to sign-off.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art for the new queue and reviewer behavior before sign-off — the brief makes the handover criterion testable and records merged and closed searches for the gate core, but those searches do not cover the added `queue.py` and `leaves.py` paths and the one-commit target cannot fill the gap (`brief.md:14`, `brief.md:67`, `template/src/pdca_harness/queue.py:47`, `template/src/pdca_harness/leaves.py:9727`). |
| C2 Reproduction (red pre-fix) | PASS | Both entry paths reproduced the cost the spec targets — the same slow row ran three times instead of once with the production patch stashed (`template/tests/test_settled_rounds.py:240`, `gate-logs/C4-verify.log:335`). |
| C3 Change | PASS | Scheduling is opt-in. The direct-run leg observed the row already run at review time, and an independent three-round wave kept host CI on every round (`template/pdca.toml.jinja:1154`, `template/tests/test_settled_rounds.py:275`, `template/src/pdca_harness/gates.py:686`). |
| C4 Verification (red→green) | PASS | The declared suite imported and ran on both trees — 36 assertion failures out of 40 with the fix stashed, then all 40 passed after restoring it, matching the frozen run (`template/tests/test_settled_rounds.py:35`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:500`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Bind the handover to the bytes actually tested — in a real-Git wave, replacing `patch.diff` while Pass B ran left both checks green on the old tree and let the untested replacement reach COMPLETE with no accept blocker. The production-import check does not exercise that window (`template/src/pdca_harness/gates.py:405`, `template/src/pdca_harness/gates.py:430`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The shared deterministic accept guard protects both entry points — ticking every §6 row did not clear a pending row or an unfinished-round marker (`template/src/pdca_harness/flow.py:274`, `template/tests/test_settled_rounds.py:342`, `template/tests/test_settled_rounds.py:363`). |
| T2 Shape | PASS | The opt-in is documented in the reference and the shipped template. Local lint, the 76-page render, and the relative-link and ADR checks passed, consistent with both frozen docs logs (`docs/09-configuration-reference.md:233`, `template/pdca.toml.jinja:1154`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`). |
| T3 Runtime | PASS | The frozen run passed 52 root tests including update compatibility and 3,950 driver tests with four skips. The only local driver failure was an untrusted host `bwrap` copy and reproduced identically on the base (`gate-logs/T3-suite.log:73`, `gate-logs/T3-suite.log:3868`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check, so the substantive audit is owed to the publish re-gate (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve human edits through the final SUMMARY write — an edit injected during rendering, after the last digest check, was overwritten, the marker was removed, and sign-off was offered (`template/src/pdca_harness/driver.py:501`, `template/src/pdca_harness/driver.py:512`, `template/src/pdca_harness/assemble.py:682`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide which slow gates can wait until handover — skipping rebuilt rounds saves time only when those checks rarely change the rebuild decision (`docs/05-check.md:608`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1040 / settled-round-gate-rows (iteration 3)

**Bottom line:** I could not refute the core fix: the red→green evidence holds and the mutation testing backs it up. I have one design question and one cheap test gap.

**Evidence I re-ran.**
- `PYTHONPATH=src python3 -m unittest tests.test_settled_rounds` on `$PDCA_TARGET/template` passes: 40/40 OK.
- `gate-logs/C4-verify.log:17` shows the red leg: 36 of 40 fail with the production hunks reverted. The failures are assertion failures, not import errors (exit 77), so the red-leg import constraint holds.
- The legs drive production entry points (`flow._drive_wave`, `flow.flow`, `driver.run_issue`, `cli._signoff`, `flow._apply_decision`). Only the leaves are stubbed. Nothing re-implements production.

**Mutation testing.** I applied single-line mutants to a scratch copy of the patched source. The shipped suite caught all of these:
- `defers_settled` keyed on `auto_iterate` alone (`gates.py:245`). This is the iteration-1 complaint that leg (e) could not fail. It is fixed: `test_settled_rounds.py:285` now asserts `reviews == [1]`.
- The gating-`pending` roll-up dropped from `_finalize`.
- `settle_blockers` dropped from `accept_refusals`, which would let a tick waive the refusal.
- `_drift` returning `""`.
- The HOLD check removed.
- The `run_issue` backstop removed.
- `_review_landed` forced False.
- Pass B run with `confirm=False`.
- Either post-Pass-B re-decision removed (wave and single loop).
- `_settle_owed` dropped from the queue filter.
- The patch-digest-during-build check removed.
- The mismatch-row re-lay removed.
- The drive claim skipped in `_settle_claimed`.

**Other attacks that did not land.**
- `cfg.in_flow` is restored on a raise (`_flow_span` uses `finally`). The test at `:770` checks this.
- The integration, publish and dry re-gates never pass `defer_settled`.
- `_pending_row` has the same identity and `gating` default as `_run_one`.
- The template is updated with the config: `template/pdca.toml.jinja` and the docs reference both gain `rounds`.

## Findings

- NEEDS-HUMAN [human] — **Any fetch of the base between Pass A and Pass B throws away a good round and rebuilds it.** Severity P2 (design question). I traced this through the code; I did not reproduce it end to end, because stub-mode Do skips `worktree.ensure` (`template/src/pdca_harness/leaves.py:3209`).
  - **How it happens.** Pass B rebuilds its tree with `worktree.for_gate` (`template/src/pdca_harness/gates.py:399`). That re-reads `base_ref` (for example `origin/main`) from the primary checkout (`template/src/pdca_harness/worktree.py:995`). It then compares that base with the one Pass A recorded (`template/src/pdca_harness/gates.py:340`). If they differ, the settled row is not run. A gating `worktree-mismatch` fail is spliced in instead, which rebuilds the round.
  - **What moves the base, in the same process.** In a multi-bundle wave on one target repo, `_build_all` → `_beat_sweep_serial` (`template/src/pdca_harness/flow.py:4270`, `:1055`) can Check bundle X (Pass A) and then Do sibling Y in the same pass. This is routine once the rounds fall out of step after any auto-iterate. Y's Do runs `worktree.ensure` (`template/src/pdca_harness/leaves.py:7337`), which fetches `base_remote` into the shared primary checkout (`template/src/pdca_harness/worktree.py:1155`). X's Pass B then runs at `template/src/pdca_harness/flow.py:4285`. If upstream moved at all since X's own Do, X fails with "the base advanced".
  - **Outside the process:** a concurrent `pdca flow` on another issue, a publish, or the human's own `git fetch` has the same effect.
  - **Cost per occurrence:** the reviewer re-runs, because the spliced settled rows are `unverifiable` (`template/src/pdca_harness/driver.py:487`). Then a whole Do + Check runs, and one auto-iterate is spent. With the budget gone, the human gets a gating fail that blocks accept, on a patch nothing found wrong. The shipped test treats this as intended: `template/tests/test_settled_rounds.py:869` asserts `autoiterate.count(d) == 1` after such a fetch.
  - **Why this is new.** Before the fix there was one tree build per Check. A base that moves between Do and Check is still accepted silently (`rebuild_for_gate` re-reads `base_ref` without comparing).
  - **The decision.** The fix is safe, but in the target setting (multi-hour rounds, an active upstream, multi-bundle waves) it may cost more than the settled row saves. The alternative is to build Pass B's tree at Pass A's recorded `tree.base` commit, so both passes attest one tree by construction and drift detection only has to catch a changed `patch.diff`. That needs a base override plumbed into `rebuild_for_gate`, so the human should decide between "detect and rebuild" and "pin".

- NEEDS-HUMAN [impl] — **Two cases the brief states have no test leg; each survives a one-line mutant.** Severity P3. In both cases the production code is correct; only the test is missing.
  - **Mutant 1.** `template/src/pdca_harness/gates.py:245` changed to `return bool(cfg.in_flow)`, ignoring `auto_iterate`. Brief Cases says "A flow with auto-iterate off … never defer[s]". The suite stays 40/40 green. The extra Pass A deferral and marker are invisible to the suite, because Pass B then runs the row anyway.
  - **Mutant 2.** `template/src/pdca_harness/driver.py:487` changed to re-run the reviewer on `("fail",)` only. Brief Cases requires the re-run on "fail or unverifiable (timeout included)", and a timeout is the case that motivated the feature. The suite stays 40/40 green.
  - **Probes that catch them.** I wrote two legs in scratch. They pass on `$PDCA_TARGET` and each fails on its mutant:
    - `flow.flow` with `cfg.auto_iterate = False`, asserting `reviews == [1]`.
    - A settled row with `timeout_secs = 1` running `sleep 5`, asserting the reviewer is called twice in the wave.
  - **Lower-value survivors, for the same pass.** Each fails closed or is explanatory only, so none is worth a round alone:
    - `_note_assembled`'s branch that updates an existing marker (`template/src/pdca_harness/driver.py:296`).
    - The §6 item for a marker with no pending row (`template/src/pdca_harness/assemble.py:785`).
    - The `host_ci` id collision in `row_rounds` (`template/src/pdca_harness/gates.py:274`).

Nothing else found.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1040 (settled-round gate rows), round 3

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every
cited line is on the patched tree at `$PDCA_TARGET`. Gates: C4 is red without the fix and
green with it (`gate-logs/C4-verify.log`: 36 of 40 tests fail with the fix reverted), and T3
and host-CI docs pass. I found no P1 or P2 defect. The two-pass control flow, the
all-or-nothing splice, the marker phases, the tick-proof `accept_blockers` refusal, the
`_flow_span` scoping (leg (e)), and the `pending` roll-up and rendering match the brief. The
offline suite exercises each of them.

- NEEDS-HUMAN [impl] — The guard that both passes ran on one tree fails open when git cannot read the base. `template/src/pdca_harness/gates.py:304` records `base` as `""` both when there is no worktree and when `worktree.head(wt)` returns None, meaning git could not say. `_drift` at `template/src/pdca_harness/gates.py:340` then treats two unknown bases as equal (`"" == ""`). Pass B therefore attests a tree whose base it never identified, while an unknown patch digest is already handled fail-closed (`None` matches nothing, a few lines above). That breaks the rubric's rule that "a gate, a guard or a state check fails closed". Fix: record `None` for "git cannot say" when `wt is not None`, and have `_drift` treat a `None` base the way it treats a `None` patch. Severity: P3. It is unlikely in practice, because `rebuild_for_gate` has just checked HEAD against the base.
- NEEDS-HUMAN [human] — The backstop at `template/src/pdca_harness/driver.py:211-213` runs for every `driver.run_issue` caller outside a flow, not only `pdca run`. That includes `pdca cleanup`'s `_discontinue` (`template/src/pdca_harness/cleanup.py:169`): when `signoff.record` does not take (a SUMMARY without canonical §9, the case that code exists for), the bundle stays AWAITING_SIGNOFF, and cleanup would then run the settled rows and possibly the reviewer leaf, and overwrite SUMMARY.md through `explicit=True`. It also includes `pdca signoff` (`template/src/pdca_harness/cli.py:1604`). Brief Design §5 places the backstop in `run_issue`, so this follows the brief. Whether a reconcile verb should pay for hours of gate rows is a scope call. Severity: P3.
- Duplicate lines when accept is refused. `driver.accept_refusals` (`template/src/pdca_harness/driver.py:393`) concatenates `settle_blockers` with §6's open rows. §6 already holds a "NEVER RAN" item for each pending row (`assemble._pending_items`), so `pdca signoff`, `pdca run` and the flow report print each pending row twice in slightly different wording. This is cosmetic (P3), not a correctness issue.
- Reuse: `state.write_whole` (`template/src/pdca_harness/state.py:346`) is a second copy of the temp-sibling + `os.replace` writer in `autoiterate._write_ledger` (`template/src/pdca_harness/autoiterate.py:292-299`). The new version is the more careful one: it removes the temp file on failure and does no newline translation. The ledger writer could call it. Optional (P3).

No other findings. `row_rounds` warns on every consumer of a row, and its duplicate-id scan is O(n²). That is deliberate (warn wherever the row is read) and negligible at `[[gates.checks]]` sizes.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior art for the new queue and reviewer behavior before sign-off — the brief makes the handover criterion testable and records merged and closed searches for the gate core, but those searches do not cover the added `queue.py` and `leaves.py` paths and the one-commit target cannot fill the gap (`brief.md:14`, `brief.md:67`, `template/src/pdca_harness/queue.py:47`, `template/src/pdca_harness/leaves.py:9727`).
- [ ] C5 Causal adequacy — Bind the handover to the bytes actually tested — in a real-Git wave, replacing `patch.diff` while Pass B ran left both checks green on the old tree and let the untested replacement reach COMPLETE with no accept blocker. The production-import check does not exercise that window (`template/src/pdca_harness/gates.py:405`, `template/src/pdca_harness/gates.py:430`, `gate-logs/C5-prod-path.log:10`).
- [ ] T5 Judgment — Preserve human edits through the final SUMMARY write — an edit injected during rendering, after the last digest check, was overwritten, the marker was removed, and sign-off was offered (`template/src/pdca_harness/driver.py:501`, `template/src/pdca_harness/driver.py:512`, `template/src/pdca_harness/assemble.py:682`).
- [ ] Validation — fitness-to-purpose — Decide which slow gates can wait until handover — skipping rebuilt rounds saves time only when those checks rarely change the rebuild decision (`docs/05-check.md:608`).
- [ ] **Any fetch of the base between Pass A and Pass B throws away a good round and rebuilds it.** Severity P2 (design question). I traced this through the code; I did not reproduce it end to end, because stub-mode Do skips `worktree.ensure` (`template/src/pdca_harness/leaves.py:3209`).
- [ ] **Two cases the brief states have no test leg; each survives a one-line mutant.** Severity P3. In both cases the production code is correct; only the test is missing.
- [ ] The guard that both passes ran on one tree fails open when git cannot read the base. `template/src/pdca_harness/gates.py:304` records `base` as `""` both when there is no worktree and when `worktree.head(wt)` returns None, meaning git could not say. `_drift` at `template/src/pdca_harness/gates.py:340` then treats two unknown bases as equal (`"" == ""`). Pass B therefore attests a tree whose base it never identified, while an unknown patch digest is already handled fail-closed (`None` matches nothing, a few lines above). That breaks the rubric's rule that "a gate, a guard or a state check fails closed". Fix: record `None` for "git cannot say" when `wt is not None`, and have `_drift` treat a `None` base the way it treats a `None` patch. Severity: P3. It is unlikely in practice, because `rebuild_for_gate` has just checked HEAD against the base.
- [ ] The backstop at `template/src/pdca_harness/driver.py:211-213` runs for every `driver.run_issue` caller outside a flow, not only `pdca run`. That includes `pdca cleanup`'s `_discontinue` (`template/src/pdca_harness/cleanup.py:169`): when `signoff.record` does not take (a SUMMARY without canonical §9, the case that code exists for), the bundle stays AWAITING_SIGNOFF, and cleanup would then run the settled rows and possibly the reviewer leaf, and overwrite SUMMARY.md through `explicit=True`. It also includes `pdca signoff` (`template/src/pdca_harness/cli.py:1604`). Brief Design §5 places the backstop in `run_issue`, so this follows the brief. Whether a reconcile verb should pay for hours of gate rows is a scope call. Severity: P3.
- [ ] **Pass B cannot produce a fresh row for a pending id, and the splice rule is unsaid.** Design §4 says "run **only** the pending rule ids … splice the fresh rows over the `pending` rows", keyed by rule id. Three real states break that key:
- [ ] **Interruption *during* the Pass B row run is unsaid.** Cases → Interruption covers only "between Pass A and Pass B" and "inside Pass B, **after its rows ran** but before re-review/assembly finished". The third state is a death while the settled rows are still running, which is the likeliest one, since those rows are the 2 h ones. The marker is present and `check-gates.json` still holds `pending`, or a partial splice if the splice is per row. The stated resume ("skips the paid gates, re-reviews only if `check-review.md` predates `check-gates.json`") would skip rows that never ran. Say that resume re-runs any row still `pending` under the marker, and whether the splice is all-or-nothing.
- [ ] **What the human does during the hand-over window is unsaid.**
- [ ] **Pass B row semantics that Pass A has but the brief does not carry over:**
- [ ] **Criterion (a) cannot catch a design that defers only on the first Check of a flow.** The brief's test uses 2 rounds: the gating row fails, then passes. Round 1's Check runs inside `driver.run_issue` at `S/flow.py:888`. Round 2's Check does not. `_maybe_auto_iterate(..., apply_now=True)` goes through `_apply_decision`, which calls `driver.run_issue(d, cfg)` at `S/flow.py:253` ("COMPLETE | ITERATE_* → re-loop"). That call archives, rebuilds **and re-Checks** the bundle. The next `run_issue` at `:888` then returns AWAITING_SIGNOFF at once. Suppose Do sets the "deferring" flag only around `:888`. Then round 1 defers, and round 2 runs the settled row through `:253` non-deferring, or through the §5 `run_issue` backstop. The count is 1 and (a)–(c) pass. But a 3-round loop (fail, fail, pass) would run the settled row twice, which is the defect the issue exists to fix. Add a leg with ≥3 rounds that asserts count == 1. Also state in Design §3 that the flag must cover the `_apply_decision` → `run_issue` path (`S/flow.py:253`), which is not one of the "two call sites" the brief names.
- [ ] **Leg (e) is a guard only if it runs with `cfg.auto_iterate = True`, and the brief does not say so.** `cfg.auto_iterate` is not only the `--auto-iterate` CLI flag. It is also read from `[driver].auto_iterate` and from `PDCA_AUTO_ITERATE` (`S/config.py:760-762`). The simplest Do keys deferral on `cfg.auto_iterate`. That passes (a)–(d). It also passes (e) if (e) leaves the default `False`. Yet it makes plain `pdca run` (`S/cli.py:555`) defer on every instance that has `auto_iterate = true` in `pdca.toml`, which Design §3 forbids. Leg (e) must call `driver.run_issue` with `cfg.auto_iterate = True` and assert that no `pending` row is left and that the settled counter equals 1. Only then does it separate the two designs.
- [ ] **The Goal promises an invariant that the Cases deliberately break, and the owner's wording is stronger than the plan.** The owner's comment says: "**no bundle is handed to the human without every gating row having run on that exact patch** … Assembly must refuse to hand over a SUMMARY that still holds a `pending` row." The brief's Goal repeats this ("No bundle reaches the human (AWAITING_SIGNOFF offered to sign-off) unless every row … has run"). But Cases › Interruption explicitly leaves the bundle "at AWAITING_SIGNOFF with `pending` rows". That bundle is visible to `pdca signoff` and the queue, and is guarded only by a §6 `- [ ]` item. C6 honours ticks: `accept_blockers` → `signoff.open_needs_human` (`S/flow.py:257-280`), "as C6 honours every other tick". So a human can tick the "NEVER RAN" box and accept a patch whose **gating** row never ran. That is exactly the outcome the owner's invariant rules out. Either make assembly refuse, or have accept refuse a `pending` row whether or not it is ticked. Otherwise reword the Goal and the Supersedes note so the human signs off on the weaker guarantee knowingly. Leg (d) currently tests only the weaker guarantee.
- [ ] **A large part of the scope has no red leg at all.** Leg (d) covers the §6 item alone. These items in the "In" scope have no test leg:
- [ ] **Scope is two logical changes.** The prototype itself landed as two commits: `4db16d5` (settled rows) and `ec32849` ("settle: resumable Pass B"). The brief folds the second one in, along with a new `run_issue` backstop that makes `pdca run` on an AWAITING_SIGNOFF bundle run paid gates and a reviewer leaf. Today `run_issue` returns immediately at a halted state (`S/driver.py:187-204`). The brief rates the change "Difficulty: high" across 8 modules and 2 docs. Consider splitting it: (1) the `rounds` key, Pass A/Pass B in the flow, `pending` with §6 and `overall`; (2) the resume marker and the `run_issue` backstop. (2) would stack on (1). Until (2) lands, (1)'s fail-closed §6 item is the safety net.
- [ ] **The red-leg citation points at a branch that does not exist.** The brief cites "`engine/scripts/run-verify.sh`, the `LOAD_FAILED` branch". In the target the script is `template/engine/scripts/run-verify.sh`, and it contains no `LOAD_FAILED` token. The import-failure → `PDCA-UNVERIFIABLE (77)` behaviour does exist (`template/engine/scripts/run-verify.sh:52-83`), so the constraint stands. Fix the citation so Do and the reviewer can check it.
- [ ] **Ignored context: on Pass A, the reviewer leaf reads a matrix that contains `pending` rows.** Design §2 runs the reviewer unchanged on Pass A. The reviewer may file a finding about a row that "never ran" (for example a C5 mutants row) under a gate element. `_failed_gating_items` and the element-based classifier turn gate-element findings into IMPL (`S/assemble.py:777-797`). An IMPL finding triggers an auto-iterate rebuild on every round. That is a self-sustaining loop that spends the budget and never reaches Pass B. The brief does not say whether the reviewer prompt or `render_md` must tell the reviewer that `pending` is expected and is not a finding. Add one line to Design §2, and ideally a stubbed-review leg.
- [ ] size backstop — this slice is behaving oversized: patch is 155 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C1 Spec — Confirm no upstream equivalent makes this slice redundant — the brief records merged and closed work searched by affected path, but the one-commit target cannot corroborate that history and the proposed base-pinning work overlaps this surface (brief.md:67, docs/design/adr/0023-pinned-base-per-bundle.md:43).
- [ ] `template/src/pdca_harness/flow.py:848-849`: `_settle_round` ignores whether `driver.settle` finished and always calls `_maybe_auto_iterate` again. On the "held" outcome (`template/src/pdca_harness/driver.py:357-363`, SUMMARY.md edited while the rows ran), a settled gating `fail` is an IMPL item. Auto-iterate then records `iterate-do` into the SUMMARY the human just edited, and the rebuild archives it. The hold was meant to protect that SUMMARY ("only an explicit `pdca run` re-assembles"). This follows the brief's step order literally (§4: "re-check … hold; call `_maybe_auto_iterate` once more"). Still, someone should decide whether a held round should skip the re-decision (`if not driver.settle(d, cfg): return False`).
- [ ] `template/src/pdca_harness/flow.py:4246-4253` together with `template/src/pdca_harness/driver.py:255-265`: the wave's decision point uses `held_too=False`. So a bundle whose Pass B held, or whose `check-gates.json` is unreadable (`settle` returns False at `driver.py:325-328`), stays in `queue.awaiting_signoff`. It is offered a sign-off session on every pass, and `accept_blockers` refuses every accept until `pdca run` is run outside the wave. That is fail-closed and correct. But each pass spends an interactive session that cannot succeed, which is the kind of "§6 that fires every cycle" this repo avoids. Consider leaving such bundles out of `pending` the way `_parked` does, or warning once.
- [ ] C1 Spec — Confirm no overlapping upstream solution or rejected precedent changes the scope — the brief records merged-history and closed-unmerged searches by core affected paths, and the supplied base lacks settled scheduling, but its one-commit snapshot cannot independently verify the historical search or the additional touched paths (brief.md:67–74, template/src/pdca_harness/gates.py:241).
- [ ] **A real base change between Pass A and Pass B is treated as an IMPL rebuild, so it costs a full builder round.**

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
- Iteration delta (if iterating): Re-plan to revise the design, not because of size. The production change is ~51 KB (~355 code lines); 158 KB is tests, comments and diff context. Why rejected: three rounds rebuilt on the same race-condition class between Pass A and Pass B: base moved (r1), patch.diff replaced during Pass A (r2), patch.diff replaced during Pass B and SUMMARY edit overwritten during the final render (r3). Each "detect it" guard exposed the next gap; production logic grew 29 -> 41 -> 51 KB, mostly driver.py marker/hold/attestation code. What to change in the brief: decide pin vs detect (round-3 adversary P2). Pin Pass B to Pass A's recorded base commit and a snapshot/digest of patch.diff, so both passes attest one tree by construction, instead of detect-and-rebuild (see the ADR-0023 pinned-base overlap). Re-specify the SUMMARY-edited-during-Pass-B hold and the final-write race in light of that. Consider cutting the reviewer re-run (follow-on B, leg (i)) into its own issue via pdca split; the core plus the marker may stay one slice once pinning removes most of the race handling.
- By / date: Eduard Ralph / 2026-12-11

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 11 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

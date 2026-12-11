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

Review #1040’s opt-in settled gate rows, which should skip rounds that auto-iterate rebuilds and finish on a single verified tree before sign-off.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm no upstream equivalent makes this slice redundant — the brief records merged and closed work searched by affected path, but the one-commit target cannot corroborate that history and the proposed base-pinning work overlaps this surface (brief.md:67, docs/design/adr/0023-pinned-base-per-bundle.md:43). |
| C2 Reproduction (red pre-fix) | PASS | With the test retained and production hunks stashed, both flow paths ran the settled row three times instead of once, and 11 of 14 tests failed on assertions rather than imports (template/tests/test_settled_rounds.py:218, template/tests/test_settled_rounds.py:267). |
| C3 Change | PASS | The patch stays within #1040, preserving opt-in scheduling and leaving shipped rows and publish/merge control untouched (template/pdca.toml.jinja:1151, template/src/pdca_harness/config.py:355). |
| C4 Verification (red→green) | PASS | Restoring the exact patch changed 11 assertion failures to 14 passes, including unwaivable refusal on a pending row and on the resume marker (template/tests/test_settled_rounds.py:310, template/tests/test_settled_rounds.py:316, gate-logs/C4-verify.log:147). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require both passes to attest one tree — on a real Git worktree, advancing the base ref between passes combined mutually exclusive gate passes into an all-green record with no accept blocker (template/src/pdca_harness/gates.py:335, template/src/pdca_harness/gates.py:367, template/src/pdca_harness/worktree.py:995). |
| T1 Structure | PASS | The existing driver still owns scheduling and the shared accept path still reads deterministic evidence rather than a model verdict (template/src/pdca_harness/flow.py:286, template/src/pdca_harness/flow.py:820). |
| T2 Shape | PASS | Docs and the template describe the same opt-in, and reruns passed lint, the 76-page render/link audit, the host checker tests and the base checkers (docs/09-configuration-reference.md:233, template/pdca.toml.jinja:1151, gate-logs/T2-docs.log:10, gate-logs/host-ci-docs.log:10). |
| T3 Runtime | PASS | Frozen evidence shows 52 root tests including release-update cases and 3,924 driver tests with four skips. The local reruns’ only failure also reproduced on the unchanged base with the host’s untrusted bwrap copy (gate-logs/T3-suite.log:67, gate-logs/T3-suite.log:3869, template/tests/test_leaf_sandbox_install.py:1299). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate recorded a deferred audit and the substantive check reruns at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN [impl] | Withhold sign-off until Pass B completes — after an injected I/O failure, the wave opened sign-off with a row still pending, and both flow paths opened it on an edited, stale SUMMARY after Pass B held. Accept itself remained blocked (template/src/pdca_harness/flow.py:848, template/src/pdca_harness/flow.py:937, template/src/pdca_harness/flow.py:4251). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide which slow rows can wait until hand-over — the time savings are worthwhile only where delaying the signal will not waste a rebuild or deprive the reviewer of evidence they need early (docs/05-check.md:584). |

#### Additional evidence for the implementation findings

- **C5 — Interrupted writes are not recoverable.** An injected partial JSON write left the gate record unreadable and `pdca run` could not resume. Stopping between the JSON and Markdown writes let resume clear the marker, but the rerun reviewer read the old pending matrix. The existing resume test starts after both writes. Add coverage at both interruption points (template/src/pdca_harness/gates.py:1131, template/src/pdca_harness/driver.py:324, template/src/pdca_harness/driver.py:344, template/tests/test_settled_rounds.py:374).
- **T5 — A held SUMMARY can lose human edits.** A wave interrupted after the splice took a new snapshot on resume and erased an edit made during Pass B, without explicit `pdca run`. The single-bundle flow also erased an already held edit when resumed with auto-iterate off. Cover both routes so a flow cannot silently overwrite a held edit (template/src/pdca_harness/driver.py:210, template/src/pdca_harness/driver.py:321, template/src/pdca_harness/driver.py:357).
- **Gate evidence and local limits.** The added test imports and calls production code, matching the C5 scanner log. A real-worktree probe also confirmed that host CI did not defer, and a normal Pass B retained the Pass A log beside the new row log and cleared the pending wording. The disposable checkout has no release tags, so the local update cases skipped. The frozen T3 log shows them executing successfully (template/tests/test_settled_rounds.py:36, template/tests/test_settled_rounds.py:176, gate-logs/C5-prod-path.log:10, tests/test_update_compat.py:245, gate-logs/T3-suite.log:67).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1040 (settled-round gate rows)

Lens: try to refute the red→green evidence and the reviewer's verdict, and find the input that breaks the fix. Line references are to the patched tree at `$PDCA_TARGET`. Everything below was re-run in a scratch copy of it.

## Refutations that landed

- NEEDS-HUMAN [impl] — **A `pdca run` during a live flow's Pass B starts a second Pass B and removes the live run's marker.**
  - **Cause.** `template/src/pdca_harness/driver.py:210-212` (the `run_issue` backstop) and `driver.py:255` (`settle_due`) treat any `check-settle.inprogress` as a dead run's leftover. They never check whether a live run still holds the bundle, although `drive_claim.held(cfg, d)` can answer that.
  - **Why the operator runs it.** For the whole of the flow's Pass B, which can take hours, the SUMMARY on disk is Pass A's. Its §6 row (`template/src/pdca_harness/assemble.py:772`) says "``pdca run <id>`` runs it".
  - **Repro.** Take the claim with `drive_claim.run(cfg).take(d)`, so `held()` returns True. Leave the bundle as a live `settle` leaves it: marker `{"phase":"running"}` and the row still `pending`. Then call `driver.run_issue(d, cfg)`. Result:
    - it runs the slow row again;
    - it unlinks the live run's marker (`driver.py:366`);
    - `settle_blockers(d)` returns `[]` while the live Pass B is still in flight.
  - **With worktree isolation on**, the second run's `for_gate` hits the held lane lock. It then splices in a gating `worktree-mismatch` FAIL and turns every settled row into `unverifiable` (`gates.py:362`). Those are ordinary §6 rows that a tick clears. The live run's later `_finalize` then rewrites `check-gates.json` whatever state the bundle has reached by then.
  - **Why this is new.** Single-step verbs take no drive claim (`drive_claim.py:46`). That is old, but before this diff `pdca run` on an AWAITING_SIGNOFF bundle did nothing (`driver.py:197`). Now it mutates the bundle.
  - **Fix.** Skip or refuse the backstop while `drive_claim.held(cfg, d)` is true, or put a liveness lock or pid in the marker. Reword the §6 row to say the command is for after the flow ends.
- NEEDS-HUMAN [impl] — **Leg (e) cannot fail on the regression it exists to catch.** Brief Design §3 says "Do not key it on `cfg.auto_iterate` alone … Leg (e) pins this."
  - **Mutation.** Change `template/src/pdca_harness/gates.py:234` to `defer_settled=cfg.auto_iterate`. All 14 tests stay green. Leg (e) passes because the `run_issue` backstop settles the deferred row straight away, so the counter is 1, nothing is `pending` and there is no marker.
  - **Fix, verified.** Add `self.assertEqual(self.reviews, [1])` after `template/tests/test_settled_rounds.py:286`. That assertion checks that plain `pdca run` reviewed after the row ran. It fails on the mutant (`[0] != [1]`) and passes on the fix. Rubric: "a test must be able to fail".
- NEEDS-HUMAN [impl] — **The re-decision after Pass B has no test.**
  - **Mutation.** Replace `template/src/pdca_harness/flow.py:849` (`return _maybe_auto_iterate(...)` in `_settle_round`) with `return False`. All 14 tests stay green.
  - **Why it matters.** `docs/05-check.md:593` and `template/pdca.toml.jinja` promise that "a settled gating row that fails is rebuilt within the budget". No leg puts a **gating** settled row through a flow.
  - **Same gap, lower priority.** No test goes red when any of these is mutated:
    - the resume re-review (`driver.py:347`, `_older` inverted or forced False);
    - the Pass B branches that settle every pending row: an unconfigured id becomes `unverifiable` (`gates.py:327`), the mismatch row is spliced in (`gates.py:362`), and a `target` skip becomes `none` (`gates.py:349`);
    - the `settle_blockers` refusal on an unreadable `check-gates.json`;
    - the `row_rounds` rule that an empty or duplicate id falls back to running every round.
- NEEDS-HUMAN [impl] — **The advisory pool is not told that `pending` is expected.**
  - **Gap.** Only the reviewer prompt got the line (`template/src/pdca_harness/leaves.py:7837`). `_advisory_prompt` (`leaves.py:9718`), `template/agents/adversary.md.jinja` and `template/agents/code-review.md.jinja` did not.
  - **The rendered wording reaches no leaf.** Advisory leaves receive the raw `check-gates.json` (`REVIEWER_INPUTS`, `leaves.py:75`, copied at `leaves.py:9842`), never `check-gates.md`.
  - **Consequence.** An advisory bullet such as "`[impl]` — C5 mutants never ran" becomes an IMPL item (`assemble.py:412-424`). That is the exact failure Brief Design §2 warns about: a rebuild every round, with Pass B reached only once the budget is spent.
  - **It also outlives Pass B.** Pass B does not re-run the advisory pool, so such a finding is still in the handed-over §6 after the row has run green.
  - **Fix.** Add the same sentence to `_advisory_prompt`. Whether a model actually writes such a bullet depends on the model, but the adversary lens is told to "default to refuted when uncertain".

## Lower severity (not a §6 item)

- P3, docs: `template/PCDA/quality-cycle/04-validation-tooling.md:67` still says a row's `result` "is one of `pass` / `fail` / `unverifiable` / `deferred` / `none`". That shipped vocabulary is now wrong. The result list in `02-cycle-artifacts.md:108` has the same gap.

## Refutation attempts that failed

- **Red→green evidence holds.**
  - Post-fix: 14 of 14 tests pass.
  - With the production hunks reverted: 11 of 14 fail. The three that pass are (e), plus the advisory-pending and fail-outranks-pending legs of (f). This matches `gate-logs/C4-verify.log`.
  - The red results are assertion failures, not import errors, so this is not a disguised 77.
  - The tests go through production entry points (`flow._drive_wave`, `flow.flow`, `driver.run_issue`, `cli._signoff`, `flow._apply_decision`) with real shell gate commands that count runs on disk. The C5 "production, not a copy" claim is warranted.
- **No Pass B on a round about to be rebuilt.** In the wave path, `_apply_decision(apply_now=False)` leaves the bundle at ITERATE_DO, so `_settle_round` skips it (`flow.py:4245`).
- **No Check escapes the deferral span.** Every `_build_all` and `driver.advance` call is inside `_wave_passes`. Pooled lanes are threads that share `cfg`. Outside a lane, Pass B rebuilds base + patch.diff in the serial tree, exactly as a serial Check does.
- **No false hold.** `_size_backstop` and `run_review` never write `SUMMARY.md`.
- **The splice replaces the row in place.** `_pending_row` has the same identity as the row `_run_one` writes: check label, `gating` defaulting to True, `element` and `rule_id`.
- **No import cycle.** `gates.PENDING_RENDERED` is read when `leaves` is imported, and every module imports cleanly when it is the first import.
- **Out of scope here.** The hold path, the `render_md` wording and `host_ci` survive mutation as expected. The brief makes them reviewer-only, so they are not filed.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1040 / settled-round-gate-rows

Lenses: correctness bugs the patch introduces, and reuse/simplification/efficiency. Line
numbers are from the patched target at `$PDCA_TARGET`. Overall, the diff is sound. The
pending→splice path is all-or-nothing (`template/src/pdca_harness/gates.py:293-367`). The
marker is written before any row runs (`template/src/pdca_harness/driver.py:336`).
`accept_blockers` reads the files, not §6 (`template/src/pdca_harness/flow.py:384`). The
deferral is keyed on the flow, not on `cfg.auto_iterate` (`template/src/pdca_harness/flow.py:829-834`).
The test imports only names that existed before the change, and the C4 log shows it red
before the fix (11/14 fail) and green after it. I found no P1. The P3 items are below.

- NEEDS-HUMAN [human] — `template/src/pdca_harness/flow.py:848-849`: `_settle_round` ignores whether `driver.settle` finished and always calls `_maybe_auto_iterate` again. On the "held" outcome (`template/src/pdca_harness/driver.py:357-363`, SUMMARY.md edited while the rows ran), a settled gating `fail` is an IMPL item. Auto-iterate then records `iterate-do` into the SUMMARY the human just edited, and the rebuild archives it. The hold was meant to protect that SUMMARY ("only an explicit `pdca run` re-assembles"). This follows the brief's step order literally (§4: "re-check … hold; call `_maybe_auto_iterate` once more"). Still, someone should decide whether a held round should skip the re-decision (`if not driver.settle(d, cfg): return False`).
- NEEDS-HUMAN [human] — `template/src/pdca_harness/flow.py:4246-4253` together with `template/src/pdca_harness/driver.py:255-265`: the wave's decision point uses `held_too=False`. So a bundle whose Pass B held, or whose `check-gates.json` is unreadable (`settle` returns False at `driver.py:325-328`), stays in `queue.awaiting_signoff`. It is offered a sign-off session on every pass, and `accept_blockers` refuses every accept until `pdca run` is run outside the wave. That is fail-closed and correct. But each pass spends an interactive session that cannot succeed, which is the kind of "§6 that fires every cycle" this repo avoids. Consider leaving such bundles out of `pending` the way `_parked` does, or warning once.
- `template/src/pdca_harness/cli.py:1553` (and `template/src/pdca_harness/flow.py:206`): `accept_blockers` now also returns the unwaivable settled-round blockers, but both refusal messages still say "§6 NEEDS-HUMAN still open (C6)". A human who has ticked every §6 row is told §6 is open. Each blocker line says "a §6 tick does not waive this", which reduces the confusion, so this is cosmetic (P3).
- `template/src/pdca_harness/gates.py:330-358` duplicates `_run_checks`'s tree handling at `template/src/pdca_harness/gates.py:553-623`: `ExitStack` hold, `worktree.for_gate`, the `WorktreeError` fail-closed path and the overflow teardown in `finally`. Two copies of lane-lock and teardown code can drift apart. A small context-manager helper such as `_gate_tree(d, cfg)` yielding `wt`, used by both, would keep one copy. `_mismatch_row` was already factored out this way. Reuse (P3).
- `template/src/pdca_harness/gates.py:360-366`: in the worktree-mismatch case, the synthetic C4 `worktree-mismatch` row is spliced at the first pending row's position, e.g. inside the T3 block. The record is written with `_finalize` and not re-run through `_assemble_matrix`, so this C4 row sits out of element order in `check-gates.md`/§3. The verdict is unaffected (cosmetic, P3).
- `template/src/pdca_harness/gates.py:264` and `:583`: `row_rounds` rebuilds the full id list for every row on every Check, and `driver.py:335` calls it again for every configured row on a marker-only resume. Each call also re-emits its warning. The cost is trivial at realistic row counts, and the repeated warning on each Check is what leg (g) wants. No action is needed. I note it only because it also runs on `pdca gates` and the re-gates.
- Tests (`template/tests/test_settled_rounds.py`): the legs exercise production entry points (`flow._drive_wave`, `flow.flow`, `driver.run_issue`, `cli._signoff`, `flow._apply_decision`) with real gate subprocesses and a counter on disk, and they can fail. The brief names the held/SUMMARY-edited path, `host_ci` exclusion and `gate-logs/` retention as reviewer-only surface, and none of them has a leg. I re-checked them by reading the code: `run_pending` never calls `rmtree` on `gate-logs/`, iterates only `cfg.gates_checks` (never `host_ci_checks`), and the hold branch keeps the marker. No defect found.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm no upstream equivalent makes this slice redundant — the brief records merged and closed work searched by affected path, but the one-commit target cannot corroborate that history and the proposed base-pinning work overlaps this surface (brief.md:67, docs/design/adr/0023-pinned-base-per-bundle.md:43).
- [ ] C5 Causal adequacy — Require both passes to attest one tree — on a real Git worktree, advancing the base ref between passes combined mutually exclusive gate passes into an all-green record with no accept blocker (template/src/pdca_harness/gates.py:335, template/src/pdca_harness/gates.py:367, template/src/pdca_harness/worktree.py:995).
- [ ] T5 Judgment — Withhold sign-off until Pass B completes — after an injected I/O failure, the wave opened sign-off with a row still pending, and both flow paths opened it on an edited, stale SUMMARY after Pass B held. Accept itself remained blocked (template/src/pdca_harness/flow.py:848, template/src/pdca_harness/flow.py:937, template/src/pdca_harness/flow.py:4251).
- [ ] Validation — fitness-to-purpose — Decide which slow rows can wait until hand-over — the time savings are worthwhile only where delaying the signal will not waste a rebuild or deprive the reviewer of evidence they need early (docs/05-check.md:584).
- [ ] **A `pdca run` during a live flow's Pass B starts a second Pass B and removes the live run's marker.**
- [ ] **Leg (e) cannot fail on the regression it exists to catch.** Brief Design §3 says "Do not key it on `cfg.auto_iterate` alone … Leg (e) pins this."
- [ ] **The re-decision after Pass B has no test.**
- [ ] **The advisory pool is not told that `pending` is expected.**
- [ ] `template/src/pdca_harness/flow.py:848-849`: `_settle_round` ignores whether `driver.settle` finished and always calls `_maybe_auto_iterate` again. On the "held" outcome (`template/src/pdca_harness/driver.py:357-363`, SUMMARY.md edited while the rows ran), a settled gating `fail` is an IMPL item. Auto-iterate then records `iterate-do` into the SUMMARY the human just edited, and the rebuild archives it. The hold was meant to protect that SUMMARY ("only an explicit `pdca run` re-assembles"). This follows the brief's step order literally (§4: "re-check … hold; call `_maybe_auto_iterate` once more"). Still, someone should decide whether a held round should skip the re-decision (`if not driver.settle(d, cfg): return False`).
- [ ] `template/src/pdca_harness/flow.py:4246-4253` together with `template/src/pdca_harness/driver.py:255-265`: the wave's decision point uses `held_too=False`. So a bundle whose Pass B held, or whose `check-gates.json` is unreadable (`settle` returns False at `driver.py:325-328`), stays in `queue.awaiting_signoff`. It is offered a sign-off session on every pass, and `accept_blockers` refuses every accept until `pdca run` is run outside the wave. That is fail-closed and correct. But each pass spends an interactive session that cannot succeed, which is the kind of "§6 that fires every cycle" this repo avoids. Consider leaving such bundles out of `pending` the way `_parked` does, or warning once.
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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Require both passes to attest one tree — on a real Git worktree, advancing the base ref between passes combined mutually exclusive gate passes into an all-green record with no accept blocker (template/src/pdca_harness/gates.py:335, template/src/pdca_harness/gates.py:367, template/src/pdca_harness/worktree.py:995).; T5 Judgment — Withhold sign-off until Pass B completes — after an injected I/O failure, the wave opened sign-off with a row still pending, and both flow paths opened it on an edited, stale SUMMARY after Pass B held. Accept itself remained blocked (template/src/pdca_harness/flow.py:848, template/src/pdca_harness/flow.py:937, template/src/pdca_harness/flow.py:4251).; **A `pdca run` during a live flow's Pass B starts a second Pass B and removes the live run's marker.**; **Leg (e) cannot fail on the regression it exists to catch.** Brief Design §3 says "Do not key it on `cfg.auto_iterate` alone … Leg (e) pins this."; **The re-decision after Pass B has no test.**; **The advisory pool is not told that `pending` is expected.**. Deferred, not addressed here: 14 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-11

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 11 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

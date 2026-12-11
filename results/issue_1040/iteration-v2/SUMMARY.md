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

Review issue #1040 — run opt-in settled gate rows only on the auto-iteration round handed to sign-off, with resumable settlement and an unwaivable accept guard.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm no overlapping upstream solution or rejected precedent changes the scope — the brief records merged-history and closed-unmerged searches by core affected paths, and the supplied base lacks settled scheduling, but its one-commit snapshot cannot independently verify the historical search or the additional touched paths (brief.md:67–74, template/src/pdca_harness/gates.py:241). |
| C2 Reproduction (red pre-fix) | PASS | With the tracked fix stashed and the added suite retained, both flow paths invoked the settled row three times instead of once, reproducing the cost the opt-in is meant to remove (template/tests/test_settled_rounds.py:240–271, gate-logs/C4-verify.log:249–271). |
| C3 Change | PASS | The opt-in is scoped to auto-iterating flows, so ordinary runs and instances that do not opt in retain the existing schedule. The regression test checks that plain run executes the row before review (template/src/pdca_harness/gates.py:231–247, template/tests/test_settled_rounds.py:275–285). |
| C4 Verification (red→green) | PASS | The same 30 tests ran before and after restoring the patch. The stashed leg exited 1 with 27 assertion failures and no import errors, and the restored leg exited 0 with all 30 passing, matching the frozen gate (gate-logs/C4-verify.log:10–16, gate-logs/C4-verify.log:375–378). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require both passes to attest one patch — replacing patch.diff during Pass A let mutually exclusive gates both pass on real Git worktrees and the wave reach COMPLETE with no accept blocker. The production-import check passes but does not cover this timing (template/src/pdca_harness/gates.py:292–297, template/src/pdca_harness/gates.py:637–655, gate-logs/C5-prod-path.log:10). |
| T1 Structure | PASS | Pending evidence is visibly distinct from a verdict and remains with its own attempt when archived, so readers do not mistake a skipped round for a clean one (template/src/pdca_harness/gates.py:1181–1201, template/src/pdca_harness/gates.py:1299–1305, template/src/pdca_harness/state.py:179–192). |
| T2 Shape | PASS | The docs and shipped opt-in example agree on the default and scope. Independent lint, the 76-page render and link audit, and the base CI link and ADR checkers passed (docs/09-configuration-reference.md:233, template/pdca.toml.jinja:1152–1160, gate-logs/T2-docs.log:10–16, gate-logs/host-ci-docs.log:10–15). |
| T3 Runtime | PASS | The frozen log shows 52 root tests and 3,940 offline driver tests ran successfully, with four driver skips. Both local suite paths hit the same installed-bwrap failure as the unpatched base, so it is a host caveat, not a regression (gate-logs/T3-suite.log:67–86, gate-logs/T3-suite.log:3868–3871, template/tests/test_leaf_sandbox_install.py:1293–1303). |
| T4 Contribution | N/A | The gate ran before the contribution artifacts were drafted by design. The substantive audit is owed to the publish re-gate (check-gates.json:97–105, gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the recovery boundary distinguish finished writes from unfinished work — an interruption after the final SUMMARY write stranded a clean round in HELD without any human edit, and an interruption after a completed fresh review paid for it again (template/src/pdca_harness/driver.py:425–450, template/tests/test_settled_rounds.py:504–524). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide which slow gates can wait until hand-over without postponing important rebuild feedback — the offline runs measure scheduling and recovery behavior, not whether the trade-off suits a live instance (docs/05-check.md:585–606). |

Independent edge replays

- **C5.** Using the real-Git fixture at template/tests/test_settled_rounds.py:664, Pass A required a line containing `fix`. After that gate returned, I replaced the bundle patch with one adding `other` before Pass A reached the first settled declaration. Pass B required `other`. Both gating results were `pass`, overall was `pass`, and the wave reached `COMPLETE` with no accept blockers. The comparison in Pass B used a patch digest Pass A sampled only after the early gate (template/src/pdca_harness/gates.py:393–397, template/src/pdca_harness/gates.py:646–655).
- **T5.** Interrupt immediately after the final assembly returns and before the marker snapshots the new SUMMARY. With no pending rows and no human edit, the next wave left the marker `held`, offered zero sessions, and did not rerun the gate. The shipped test interrupts at unlink, after the new digest is already recorded. Separately, interrupt before persisting `reviewed` after the real stub reviewer returns with a fresh completion trailer. On resume the observed review calls changed from `[0, 1]` to `[0, 1, 1]` while the gate counter stayed at one (template/src/pdca_harness/driver.py:425–450, template/tests/test_settled_rounds.py:504–524).
- A separate real-Git run observed the host-CI row green and the deferred-by-schedule row pending in Pass A. The final row references still resolved to all three distinct logs, including both Pass A logs (template/src/pdca_harness/gates.py:404–407, template/src/pdca_harness/gates.py:671–687).

The fresh Copier render reached its generated driver suite, which reported the same single failure as the direct driver run. This host's installed bubblewrap directory and binary are owned by `nobody`, whereas the trust check requires uid 0. I reproduced the same failing assertion using the unpatched base. The disposable target also has no release tags, so the local update-compat run honestly exited 77. The frozen T3 log shows all five update-compat tests actually executed and passed (template/src/pdca_harness/leaves.py:688–706, tests/test_update_compat.py:51–65, gate-logs/T3-suite.log:67–76).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1040 / settled-round gate rows

**Evidence re-run (not a finding).** I re-ran the red→green myself. On the patched tree, `cd template && PYTHONPATH=src python3 -m unittest tests.test_settled_rounds` gives 30/30 OK. With the nine production modules and three role bodies reverted to `HEAD` (pre-fix `ff0cedb`), 27 tests fail. The three that pass are the guard legs (e) and (f)×2, as the brief predicts. The module imports only pre-existing names, so the red is a real red and not run-verify's 77. This matches `gate-logs/C4-verify.log`. The legs go through production entry points (`flow._drive_wave`, `flow.flow`, `driver.run_issue`, `cli._signoff`, `flow._apply_decision`) and do not use a copy.

Two last-round holes are now closed:
- Leg (e) catches deferral keyed on `cfg.auto_iterate` alone, through `self.reviews == [1]` (`template/tests/test_settled_rounds.py:285`).
- Leg (a′) catches deferral set only around the first Check (`template/tests/test_settled_rounds.py:266-271`).

Findings:

- NEEDS-HUMAN [impl] — **The tree is recorded after earlier rows have run, so a row that moves `$PDCA_WORKTREE`'s HEAD blocks the settled row on every round.**
  - Pass A records the round's tree lazily, at the first deferred row (`template/src/pdca_harness/gates.py:652`). By then every earlier `[[gates.checks]]` row has already run in that worktree.
  - `tree_of` reads `worktree.head(wt)` (`gates.py:292`). Pass B reads the HEAD of a freshly rebuilt worktree before any row runs (`gates.py:393`). Any earlier row that commits, or resets HEAD, in `$PDCA_WORKTREE` therefore makes `_drift` report "the base advanced" (`gates.py:330`), even though nothing upstream moved. `unrun_all` then splices a gating `worktree-mismatch` fail (`gates.py:397`). That row is a C4 element, so it is IMPL (`assemble.py:826`) and triggers a rebuild. The next round does exactly the same thing.
  - **Concrete case, reproduced** (`work/green/tests/probe_head_move.py`, modelled on `BothPassesAttestOneTree`):
    - Row 1: `gating = true`, `cmd = git -C "$PDCA_WORKTREE" … commit --allow-empty`.
    - Row 2: `rounds = "settled"`, `max_auto_iters = 2`.
    - Result: auto-iterations = 2, settled-row runs = **0**. `iteration-v1`, `iteration-v2` and the handed-over record all show `T3-slow: unverifiable` plus `worktree-mismatch: fail — "the base advanced from <the row's own commit> to <base>"`.
  - So the whole budget goes on a defect the builder cannot fix, and the slow row never runs. The documented C4 contract makes this realistic: it says "`$PDCA_WORKTREE` — run/reset here" and resets to `$PDCA_BASE` (`template/engine/scripts/run-verify.sh:14-37`). For an `Onto branch` bundle, `PDCA_BASE` is the PR head (`gates.py:817`), not the worktree's base. A C4 row normally comes before the slow row in the config.
  - The docs line "if the base advanced … a gating `worktree-mismatch` row says why" (`docs/05-check.md:16-19`) is false in this case.
  - Fix: take `tree_of(bundle, wt)` right after `worktree.for_gate` returns in `_run_checks` (about `gates.py:622`), before any row runs. Then both passes compare the tree that was rebuilt, not what a gate did to it. Add a regression test with a HEAD-moving first row.

- NEEDS-HUMAN [impl] — **In `flow.flow`, `_isolate` around `_settle_round` also catches a crash during the rebuild after Pass B. The loop then opens a sign-off session on a bundle that has no SUMMARY.md.**
  - The `_isolate` is at `template/src/pdca_harness/flow.py:962`. `_settle_round` ends in `_maybe_auto_iterate(apply_now=True)` (`flow.py:875`), which runs `_apply_decision → driver.run_issue` (`flow.py:270`), i.e. a full Do and Check.
  - If that rebuild raises, `_isolate` returns `None`. `_settle_owed(d)` (`flow.py:965`) only matches AWAITING_SIGNOFF, so it is False. The loop falls through to `_signoff_and_apply` (`flow.py:971`) → `leaves.run_signoff`. That function has no state guard (`leaves.py:10597`).
  - **Reproduced** (`work/green/tests/probe_isolate.py`): a gating settled row fails on round 1, the re-decision rebuilds, and `do_build` raises `RuntimeError`. The sign-off session opens with the bundle at `PLANNED`. stderr shows "settled round failed … (left PLANNED)" and then "decision 'accept' but no SUMMARY.md". In production that is an interactive model session over a bundle with no SUMMARY.md.
  - Before this change, the same crash in the Pass A auto-iterate (`flow.py:958`, not wrapped in `_isolate`) aborts the flow.
  - Fix: after `_settle_round` returns, `break` unless `state.state(d) == AWAITING_SIGNOFF`. Alternatively, wrap only `driver.settle` in `_isolate`, not the re-decision.

- NEEDS-HUMAN [human] — **A real base change between Pass A and Pass B is treated as an IMPL rebuild, so it costs a full builder round.**
  - The tree check fails closed, which is right. But the resulting C4 `worktree-mismatch` fail goes back to the builder as implementation work (`assemble.py:826`), and the builder can do nothing about a moved base. `BothPassesAttestOneTree` shows this: `autoiterate.count == 1` caused only by an upstream commit (`template/tests/test_settled_rounds.py:729`).
  - Before this change the gap could not occur, because all rows ran inside one lane-lock hold. Now the window between the passes covers the reviewer, the advisory pool and, in a wave, every sibling bundle's Do. Each of those Dos refreshes the shared primary's `origin/<base>` (`worktree.py:1095`).
  - Also, in pooled-lane mode Pass B runs on the main thread, so `lane.current()` is `None`. That puts it in the un-suffixed `.pdca-wt` slot (`worktree.py:791`), not the bundle's own lane. The first time that slot is created, it fetches (`worktree.py:1006`).
  - On a busy upstream (the motivating wyrd-pdca), that is a likely way to burn the budget. An alternative that keeps "one tree" without a rebuild: build Pass B's tree at the recorded `tree["base"]` commit, which `worktree.for_publish` already does for a pinned commit. Whether drift should rebuild or pin is a design decision. The brief only prescribed a rebuild for an unbuildable tree or a busy lane.

- NEEDS-HUMAN [impl] — **Two places that say "ready to accept" still read only §6, not `settle_blockers`.** Severity: P3.
  - `pdca queue` counts only open §6 rows (`template/src/pdca_harness/queue.py:43`). A held round, or one waiting for its settled rows, whose §6 the human has ticked (the flow in `test_an_edit_during_pass_b_holds_the_wave_and_is_kept`) is listed as `[cheap: confirm]` and sorted first. Accept still refuses it (`driver.py:317`).
  - `pdca run` (`cli.py:565`) lists only §6 rows and exits 0. It does this even when `_settle_claimed` refused the round (`driver.py:361`).
  - Accept is still guarded, so this is reporting drift, not a safety hole.

Refutation attempts that failed:
- **Accept bypass.** Only two paths record an accept (`cli.py:1551`, `flow.py:221`), and both go through `settle_blockers`.
- **A harness write to SUMMARY.md between the passes, causing a false hold.** `_size_backstop` and the declining branches of `_maybe_auto_iterate` do not write SUMMARY.md.
- **Torn splice, lost marker, double Pass B beside a live flow.** Covered by tests, and I confirmed them by reading the code.
- **`_finalize` roll-up.**
- **A `run_gates` caller outside Check that defers.** Only `run_gates` passes `defer_settled`, and `cfg.in_flow` is reset by `_flow_span`'s `finally`.
- **Advisory `pending` affecting `overall`.**

I can't judge the reviewer's verdict: `check-review.md` is not among my inputs. The rows in `check-gates.json` match their logs.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1040 (settled-round gate rows)

Lens: correctness bugs the patch introduces, and reuse/simplification/efficiency.
Grounded on the patched tree at `$PDCA_TARGET` (`template/src/pdca_harness/…`).

I found no P1 or P2 correctness defect. I traced these paths and they hold:

- **Pass A deferral.** Deferral is keyed on `cfg.in_flow and cfg.auto_iterate`.
  - `_flow_span` sets `in_flow` around `flow.flow` and `_drive_wave`, and restores it on a raise.
  - Leg (e) asserts `reviews == [1]`, so it fails if deferral is keyed on `auto_iterate` alone.
- **Pass B resume.** The marker phases (OWED, RUNNING, SPLICED, REVIEWED, HELD) cover every point where a run can die:
  - a death mid-run leaves the rows `pending` (the splice is one `_finalize` write);
  - a death between the JSON write and the marker write resumes as SPLICED;
  - a death after the final assembly resumes from the new digest.
- **All-or-nothing splice.** `_finalize` now replaces each file whole (`_write_whole`), JSON first.
- **Same-process claim.** The `run_issue` backstop (`driver._settle_claimed`) runs only when `in_flow` is False. None of the callers that hold a claim reach it at AWAITING_SIGNOFF (`flow._unpark` ends UNPLANNED), so a run never refuses its own claim.
- **Unwaivable refusal.** `flow.accept_blockers` puts `driver.settle_blockers` ahead of the §6 read. It covers an unreadable `check-gates.json`.
- **Mismatch splice.** `run_pending` drops the placeholders and re-lays the rows through `_assemble_matrix`, so the C4 mismatch row sits in its element block. Placeholder rows have no `rule_id`, so the target-skip `none` rows (which carry one) survive.
- **Gates.** C4 shows a real red pre-fix: 27 of 30 tests fail with the production hunks reverted (`gate-logs/C4-verify.log`). The tree-drift leg (`BothPassesAttestOneTree`) makes real Git commits, as the rubric requires.

Minor (P3) observations. None of them gates; settle each with a follow-up issue reference if wanted:

- `template/src/pdca_harness/gates.py:292`: with `[driver].worktree = false`, `for_gate` returns `(None, None)`, so `tree_of` records `base = ""` on both passes. `_drift` (`gates.py:322`) can then catch only a changed `patch.diff`, not a primary checkout whose HEAD moved between Pass A and Pass B. That case is narrow: with isolation off, Do and Check already edit the primary checkout in place. Still, the "both passes attest one tree" invariant holds only when isolation is on. Recording the primary checkout's HEAD when `wt is None` would close the gap; check first that `worktree.head` resolves on a primary checkout, because `_lane_git_dir` may refuse it.
- `template/src/pdca_harness/flow.py:804` → `flow.py:860-875`: `_maybe_auto_iterate` declines when a sign-off decision is already recorded (#453). `_settle_round` then still pays for Pass B (the slow rows) before `_signoff_and_apply` / `_apply_recorded_decision` applies that decision. If the recorded decision is `iterate-do` or `iterate-plan`, Pass B was spent on a round that gets rebuilt, which is the cost this feature exists to avoid. It is rare (an orphaned decision from a run that died), and it errs toward running more, never less, so it is safe. Skipping Pass B when `leaves.signoff_decision(d)` names an iterate decision would avoid it.
- `template/src/pdca_harness/gates.py:648` with `gates.py:276`: `row_rounds` now runs for every applicable row on every `_run_checks` call (publish, integration, dry and host-parity re-gates too). Each call rescans every configured id. The comment says the warning on every pass is deliberate, and the cost is negligible. The effect is that a misdeclared row warns once per gate pass, including passes that could never defer it. This is noted only; no change is needed.
- `template/src/pdca_harness/driver.py:269` (`_write_marker`) calls the private `gates._write_whole` across modules, and `gates.tree_of` (`gates.py:286`) repeats `driver._digest`'s sha256 file read inline. These are small reuse nits. The repo already repeats the temp-file-plus-`os.replace` pattern in about eight places without a shared helper, so this is not new debt.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm no overlapping upstream solution or rejected precedent changes the scope — the brief records merged-history and closed-unmerged searches by core affected paths, and the supplied base lacks settled scheduling, but its one-commit snapshot cannot independently verify the historical search or the additional touched paths (brief.md:67–74, template/src/pdca_harness/gates.py:241).
- [ ] C5 Causal adequacy — Require both passes to attest one patch — replacing patch.diff during Pass A let mutually exclusive gates both pass on real Git worktrees and the wave reach COMPLETE with no accept blocker. The production-import check passes but does not cover this timing (template/src/pdca_harness/gates.py:292–297, template/src/pdca_harness/gates.py:637–655, gate-logs/C5-prod-path.log:10).
- [ ] T5 Judgment — Make the recovery boundary distinguish finished writes from unfinished work — an interruption after the final SUMMARY write stranded a clean round in HELD without any human edit, and an interruption after a completed fresh review paid for it again (template/src/pdca_harness/driver.py:425–450, template/tests/test_settled_rounds.py:504–524).
- [ ] Validation — fitness-to-purpose — Decide which slow gates can wait until hand-over without postponing important rebuild feedback — the offline runs measure scheduling and recovery behavior, not whether the trade-off suits a live instance (docs/05-check.md:585–606).
- [ ] **The tree is recorded after earlier rows have run, so a row that moves `$PDCA_WORKTREE`'s HEAD blocks the settled row on every round.**
- [ ] **In `flow.flow`, `_isolate` around `_settle_round` also catches a crash during the rebuild after Pass B. The loop then opens a sign-off session on a bundle that has no SUMMARY.md.**
- [ ] **A real base change between Pass A and Pass B is treated as an IMPL rebuild, so it costs a full builder round.**
- [ ] **Two places that say "ready to accept" still read only §6, not `settle_blockers`.** Severity: P3.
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
- [ ] C1 Spec — Confirm no upstream equivalent makes this slice redundant — the brief records merged and closed work searched by affected path, but the one-commit target cannot corroborate that history and the proposed base-pinning work overlaps this surface (brief.md:67, docs/design/adr/0023-pinned-base-per-bundle.md:43).
- [ ] `template/src/pdca_harness/flow.py:848-849`: `_settle_round` ignores whether `driver.settle` finished and always calls `_maybe_auto_iterate` again. On the "held" outcome (`template/src/pdca_harness/driver.py:357-363`, SUMMARY.md edited while the rows ran), a settled gating `fail` is an IMPL item. Auto-iterate then records `iterate-do` into the SUMMARY the human just edited, and the rebuild archives it. The hold was meant to protect that SUMMARY ("only an explicit `pdca run` re-assembles"). This follows the brief's step order literally (§4: "re-check … hold; call `_maybe_auto_iterate` once more"). Still, someone should decide whether a held round should skip the re-decision (`if not driver.settle(d, cfg): return False`).
- [ ] `template/src/pdca_harness/flow.py:4246-4253` together with `template/src/pdca_harness/driver.py:255-265`: the wave's decision point uses `held_too=False`. So a bundle whose Pass B held, or whose `check-gates.json` is unreadable (`settle` returns False at `driver.py:325-328`), stays in `queue.awaiting_signoff`. It is offered a sign-off session on every pass, and `accept_blockers` refuses every accept until `pdca run` is run outside the wave. That is fail-closed and correct. But each pass spends an interactive session that cannot succeed, which is the kind of "§6 that fires every cycle" this repo avoids. Consider leaving such bundles out of `pending` the way `_parked` does, or warning once.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Require both passes to attest one patch — replacing patch.diff during Pass A let mutually exclusive gates both pass on real Git worktrees and the wave reach COMPLETE with no accept blocker. The production-import check passes but does not cover this timing (template/src/pdca_harness/gates.py:292–297, template/src/pdca_harness/gates.py:637–655, gate-logs/C5-prod-path.log:10).; T5 Judgment — Make the recovery boundary distinguish finished writes from unfinished work — an interruption after the final SUMMARY write stranded a clean round in HELD without any human edit, and an interruption after a completed fresh review paid for it again (template/src/pdca_harness/driver.py:425–450, template/tests/test_settled_rounds.py:504–524).; **The tree is recorded after earlier rows have run, so a row that moves `$PDCA_WORKTREE`'s HEAD blocks the settled row on every round.**; **In `flow.flow`, `_isolate` around `_settle_round` also catches a crash during the rebuild after Pass B. The loop then opens a sign-off session on a bundle that has no SUMMARY.md.**; **Two places that say "ready to accept" still read only §6, not `settle_blockers`.** Severity: P3.. Deferred, not addressed here: 13 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-11

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 11 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

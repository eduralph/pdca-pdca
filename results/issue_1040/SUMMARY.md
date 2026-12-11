# Result — issue 1040 / settled-round-gate-rows

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A `[[gates.checks]]` row may declare `rounds = "settled"`. The default is `"every"`, so nothing changes until a row opts in. In a wave-driven flow (`pdca flow`, `flow._drive_wave`) that auto-iterates, a settled row is not run on a Check round the loop rebuilds. It runs once, on the round that stops for the human, against **the same pinned tree** that round's other rows ran on, before that round's SUMMARY is final. The pinned tree is the `patch.diff` snapshot, plus (where the lane exists) the base commit, plus (for the per-fix verifier row) the commit its base ref resolved to. The owner's invariant (#1040 comment 2) is that no bundle is handed to the human without every row, gating or not, having run on that exact patch. It is enforced where accept is decided: `flow.accept_blockers`, which both accept paths (`flow._apply_decision` and `cli._signoff`) take. On those two paths accept is refused, and a §6 tick cannot waive it, while any of these holds:
  - a row is still `pending`;
  - the settled-round marker exists;
  - the current `patch.diff` is not the snapshot the rows attested.

  A §9 outcome hand-written into `SUMMARY.md` bypasses these two paths, exactly as it bypasses every C6 guard today (`S/state.py:515-522` derives the state from the token alone). That is pre-existing and out of scope (see Cases, A §9 already set).
- Success criterion: In the offline driver suite, with `auto_iterate = true`, `max_auto_iters >= 2`, the size backstop off (`cfg.size_signal = {"rounds": 0}`, as `template/tests/test_autoiterate.py:619` does) and a clean stub review, the base scenario has a **gating** `every` row that fails on rounds 1 and 2 and passes on round 3, plus an **advisory** row declared `rounds = "settled"` whose `cmd` appends to a counter file. It passes if:
  - **(a) Wave path.** `flow._drive_wave(cfg, [d], …)` (the path `pdca flow <id>` takes via `flow.flow_ids`, `S/cli.py:672`) auto-iterates twice, and the settled row runs **exactly once** in total, on round 3. Pre-fix: 3.
  - **(a′) The single-bundle library loop never defers (guard).** The same scenario through `flow.flow(cfg, "<id>", …)` runs the settled row on every round (counter = 3), and no archived or current `check-gates.json` holds a `pending` row. `flow.flow` is not a CLI route (`S/flow.py:861-874`, #468), so it is left on today's path.
  - **(b)** The archived `iteration-v1/` and `iteration-v2/` `check-gates.json` record the settled row with `result = "pending"` and a non-empty `path_line` reason. It is never `pass`, and never the #401 `deferred`.
  - **(c)** The handed-over `check-gates.json` holds no `pending` row. `check-settle.patch` exists, byte-identical to `patch.diff`, and `check-settle.inprogress` does not exist.
  - **(d) Unwaivable refusal.** A bundle at AWAITING_SIGNOFF whose `check-gates.json` holds a `pending` row has a §6 item naming that row. `flow.accept_blockers(d)` still returns a blocker naming it after every §6 row in `SUMMARY.md` is rewritten `- [x]`. The same holds with no `pending` row but `check-settle.inprogress` present.
  - **(d′) The hand-over is bound to the attested bytes.** In scenario (a), after the hand-over (stub sign-off records nothing), overwrite `patch.diff` with different bytes. No row is `pending` and no marker exists. Then:
    - after ticking every §6 row, `flow.accept_blockers(d)` is non-empty and names the mismatch;
    - `SUMMARY.md` §6 holds an open item naming the mismatch and the remedy;
    - `cli._run(cfg, "<id>")` returns non-zero and names the mismatch, and the settled counter is unchanged;
    - an accept recorded through the wave's stub sign-off does not reach COMPLETE;
    - after copying `check-settle.patch` back over `patch.diff` and ticking every §6 row, `flow.accept_blockers(d)` is empty.
  - **(e) `pdca run` / a direct `run_issue` never defers.** `driver.run_issue` on a fresh PLANNED bundle with `cfg.auto_iterate = True` gives a settled counter of 1, no `pending` row and no `check-settle.*` file. The stub reviewer, which records what it sees, finds no `pending` row in `check-gates.json` when it is called. `cfg.auto_iterate` is also set from `[driver].auto_iterate` / `PDCA_AUTO_ITERATE` (`S/config.py:760-762`), which plain `pdca run` reads.
  - **(e′) A wave with auto-iterate off never defers.** `flow._drive_wave` with `cfg.auto_iterate = False` on a fresh bundle gives a counter of 1, and the stub reviewer sees no `pending` row.
  - **(f) Roll-up.** `gates._finalize` over rows that include a **gating** `pending` row returns `overall = "unverifiable"`. An **advisory** `pending` row leaves `overall` as it would be without it.
  - **(g) Fail-closed declaration.** In scenario (a), a row declared `rounds = "setled"` (typo) runs every round (counter = 3), and stderr names the row's id.
  - **(h) Pinned base (real git lane).** Two rounds with `[driver].worktree` on over a real git target, driven through `flow._drive_wave`. The gating row fails on round 1. On round 2 it passes, and while it runs during Pass A it **advances the target's base ref** with an unrelated commit and records `git -C "$PDCA_WORKTREE" rev-parse HEAD`. The settled row also declares `verifies_base = true` (`S/gates.py:486-508`). It records the same HEAD, plus the value of whichever base variable it was handed (`PDCA_BASE` / `PDCA_VERIFY_BASE` / `PDCA_BRIEF_BASE`). Expected results:
    - the settled row runs exactly once;
    - no `worktree-mismatch` row is recorded;
    - auto-iterate fires exactly once (round 1 only);
    - the HEAD the settled row saw equals the HEAD the gating row saw on round 2;
    - the base variable the settled row saw is a commit id, not a ref. It equals the commit `rev-parse` gave for the brief's base before the advance, and it is not the advanced commit.
  - **(i) Resume and the `pdca run` backstop**, via `cli._run(cfg, "<id>")` on a bundle at AWAITING_SIGNOFF left by an interrupted deferring flow:
    - **(i1)** Rows still `pending`, with or without the marker: they run once, then no `pending` row remains, the marker is gone, and the exit is 0.
    - **(i2)** The marker is present and no row is `pending` (death after the splice): the counter is unchanged, SUMMARY is re-assembled, and the marker is removed.
    - **(i3)** Another live run holds the bundle's drive claim (`drive_claim.run(cfg)` + `.take(d)`, held by the test): nothing runs, the `pending` row stays, and `cli._run` returns non-zero naming the claim.
    - **(i4) The wave settles whatever `cfg.auto_iterate` says.** The bundle from (i1), driven through `flow._drive_wave` with `cfg.auto_iterate = False`: the settled row runs once, no `pending` row remains, the marker is gone, and the stub sign-off is called for the bundle only after that.
    - In both (i1) and (i2), `"check-settle.inprogress"` and `"check-settle.patch"` are in `state.DOWNSTREAM_OF_BRIEF`.
  - **(j) A Pass B that raises does not reach the human.** In scenario (a), with the gating row passing on round 1 (no auto-iterate), patch `gates._run_one` to raise `RuntimeError` for the settled row's id only. This is an existing attribute; do not patch a new symbol. Expected results:
    - `_drive_wave` returns;
    - the stub `run_signoff_batch` is never handed that bundle;
    - `check-gates.json` still holds the settled row `pending`;
    - stderr names the bundle and `pdca run <id>`;
    - the patched `_run_one` raised exactly once for the settled id, so Pass B was not retried within the run.

  **Tree mode per leg.** Legs (a)–(g), (i) and (j) use the stub non-git target, as `test_autoiterate.py` does. There `worktree.for_gate` returns `(None, None)` (`S/worktree.py:1538-1542`), so they exercise the **no patched tree** mode (Cases). Leg (h) is the only real-git-lane leg.

  All legs are asserted by **Test file**, which is red without the production change. (a′), (e) and (e′) are guard legs and pass pre-fix. Reviewer-only surface (no test leg): the `render_md` / reviewer-prompt wording for `pending`, keeping `gate-logs/` across Pass B, `host_ci` exclusion, the overflow-tree pin, and the SUMMARY note that the review predates the settled evidence.
- Repo + branch target: eduralph/pdca-harness @ `main`. It is an enhancement, not a maintenance fix (INTEGRATION §2). Milestone 0.61.1.
- Scope (one logical fix) / out of scope: One logical change: two-pass Check scheduling for `rounds = "settled"` rows, pinned to one tree. In scope:
  - the `rounds` key;
  - Pass A deferral as `pending` and Pass B in the wave driver (`_drive_wave`) only;
  - the within-round tree pin (`check-settle.patch`, the lane's base commit, and the verifier row's base commit);
  - `pending` in `_finalize`, `render_md`, §6 and the reviewer prompt;
  - the unwaivable `accept_blockers` refusal (pending / marker / patch ≠ snapshot);
  - the single-state resume marker;
  - the claim-guarded `pdca run` backstop;
  - docs;
  - the test file.

  / out of scope:
  - re-running the reviewer after a non-green Pass B (cut at re-plan; a later issue);
  - any "SUMMARY edited during Pass B" hold;
  - re-running the size backstop in Pass B;
  - a bundle-level `base_sha` (#946);
  - opting any row in, in `template/pdca.toml.jinja` or this instance's `pdca.toml`;
  - `[gates] host_ci` rows;
  - #1041 / #1042 / #645 / #406;
  - parallel Pass B;
  - `pdca status` / `pdca queue` labels;
  - settling from `pdca signoff` or `pdca cleanup` (they call `run_issue`; the backstop lives in `cli._run` only);
  - deferral or settling in `flow.flow` (not a CLI route, `S/flow.py:861-874`; it stays on today's every-round path);
  - guarding a §9 outcome hand-written into `SUMMARY.md` (pre-existing C6 bypass; `S/state.py:515-522`).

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

Review of #1040 — defer opt-in gate rows on rebuilt wave rounds, then run them on the settled round’s pinned inputs before sign-off.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief distinguishes an intentionally skipped rebuild-round gate from a final-round verdict and gives falsifiable checks for both, including a real-Git base move and the contents the settled row reads (`template/tests/test_settled_rounds.py:734`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the test retained, the regression ran and counted three executions instead of one, and an archived row read `pass` instead of `pending` (`template/tests/test_settled_rounds.py:276`, `template/tests/test_settled_rounds.py:315`). |
| C3 Change | PASS | The patch matches the supplied target and keeps deferral opt-in and limited to the wave’s auto-iterating Check. No shipped gate is opted in (`template/src/pdca_harness/flow.py:4190`, `template/pdca.toml.jinja:1155`). |
| C4 Verification (red→green) | PASS | The same 27-test module ran with 29 failed assertions and one error pre-fix, then all 27 passed after restoring the patch. The frozen C4 log agrees. This verifies the scripted cases, not the overlap below (`template/tests/test_settled_rounds.py:271`, `gate-logs/C4-verify.log`). |
| C5 Causal adequacy | NEEDS-HUMAN | Re-enter Plan to separate manual reruns and ledger recovery, per the round-6 carry-forward — two independent processes on a real Git lane let `pdca run` clear an active rerun’s marker, after which the new gating failure was absent from SUMMARY and sign-off reached COMPLETE (`template/src/pdca_harness/gates.py:239`, `template/src/pdca_harness/driver.py:244`, `template/src/pdca_harness/cli.py:1585`). |
| T1 Structure | N/A | This bundle has no configured T1 rule, so its matrix entry is an uncovered slot, not a validator result (`check-gates.json`, `template/src/pdca_harness/gates.py:1416`). |
| T2 Shape | PASS | The target docs lint and 76-page render/link audit passed locally, as did six checker tests, the relative-link scan, and the ADR index scan. Both frozen T2 logs show successful lint and render checks (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log`, `gate-logs/host-ci-docs.log`). |
| T3 Runtime | PASS | The frozen gate records 52 root tests and 3,937 driver tests passing. Both local reruns hit the same baseline host fault in the installed-bwrap test, not a patch regression (`gate-logs/T3-suite.log`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution audit ran and deferred because the publisher’s artifacts are absent by design. The substantive T4 audit is required at publish (`template/src/pdca_harness/cli.py:1321`, `gate-logs/T4-contribution.log`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by affected path in closed or rejected work before setting the split’s scope — the brief records a merged-history path search, but only a title search and a list of neighbours for closed work, and the supplied repo has a single commit and no remote (`brief.md`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the time saved on representative rebuilds is worth receiving late advisory evidence the reviewer has not seen, and whether the no-worktree mode’s weaker evidence is acceptable for the instances that would opt in (`docs/05-check.md:623`, `docs/05-check.md:646`). |

**P2 — Recovery can clear an active manual rerun’s marker.** I paused a manual `pdca gates` in a separate process at its gating command, on an otherwise green, fully settled real Git lane. While the rerun was paused, `pdca run` returned 0 and removed the marker after reading the old ledger. I resumed the gate and let it fail. `pdca gates` returned 1 and persisted `fail`, but SUMMARY still showed `pass`. The patch bytes had not changed. After ticking §6, the guard returned no blockers and `pdca signoff --accept --no-publish` returned 0 and reached COMPLETE. No publish was attempted.

The manual entry point does not take the drive claim (`template/src/pdca_harness/cli.py:1244`). Recovery takes it, but a marker with no pending rows is enough for recovery to assemble the old ledger and unlink the marker (`template/src/pdca_harness/cli.py:590`, `template/src/pdca_harness/gates.py:307`, `template/src/pdca_harness/driver.py:244`). Manual gates then replace the ledger without a new marker (`template/src/pdca_harness/gates.py:253`). The accept guard has no remaining indicator that SUMMARY predates that ledger (`template/src/pdca_harness/gates.py:433`, `template/src/pdca_harness/flow.py:286`). The existing rerun/recovery test exercises those calls serially (`template/tests/test_settled_rounds.py:403`). The split needs an overlap regression that leaves accept refused until SUMMARY reflects the rerun that actually finished. The documented guarantee at `docs/05-check.md:637` does not hold under this interleaving.

An independent AST scan confirmed the added regression imports and exercises production modules (`template/tests/test_settled_rounds.py:37`, `gate-logs/C5-prod-path.log`). The diff adds state and input checks, not a capability probe that masks a load-time cause. All cited target lines were checked on the restored patch. The checkout has no prior release tags, so the local root retry with Copier available skipped update compatibility (`tests/test_update_compat.py:245`). The frozen log reaches and passes those cases. The local host’s `bwrap` copy was not root-owned, and the same trust assertion failed on the stashed pre-fix baseline (`template/src/pdca_harness/leaves.py:673`). No external dependency of this feature was left unexercised by the supplied gate evidence.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1040 / settled-round-gate-rows (iteration 7)

Scope: this round's patch.diff against the iteration-6 sign-off's four targeted fixes, plus the
brief's legs. All `path:line` below are on the target at `$PDCA_TARGET`. The toolchain was
available: I re-ran the suite and the probes below myself, so nothing here is provisional.

## Refutation that landed

- NEEDS-HUMAN [human] — **(P3, concurrency only) A `pdca gates` run that overlaps a settle can still clear the refusal, and accept then reaches COMPLETE on a stale SUMMARY.** Two different writers share the marker.
  - `gates.run_gates` writes `check-settle.inprogress` *before* its rows run (`template/src/pdca_harness/gates.py:239-241`) and writes its record only at the end (`gates.py:253`).
  - `driver.settle` removes the marker after its own assembly, whoever wrote it (`template/src/pdca_harness/driver.py:247-248`).
  - `pdca gates` takes no drive claim (`template/src/pdca_harness/cli.py:1244`). So the claim that `pdca run` and the wave take (`cli.py:590-592`) does not keep the two apart.

  **Reproduced** against the production code, using the suite's own `_Scenario` helpers:
  1. An interrupted wave leaves the settled row `pending`, with no marker.
  2. A flag file turns the every-round gating row red.
  3. `cli._gates` starts. While its first row runs, a `cli._run` (the backstop, which takes the claim) settles the bundle: it assembles a green SUMMARY and unlinks the marker.
  4. `pdca gates` then finishes and writes `overall: fail`, with the gating row `fail` and the pin's digest kept, since the bytes still match.
  5. Result: no marker, no `pending` row, no mismatch. `flow.accept_blockers` returns `[]` after `_tick_all`, and `cli._signoff --accept --no-publish` exits 0 at **COMPLETE**. SUMMARY still shows `C4 verify: pass`.

  This contradicts `docs/05-check.md:637` ("A `pdca gates` run afterwards cannot clear a refusal") and `docs/08-command-reference.md:290`.

  Without a lane the window is the whole of Pass B. With a lane it is narrow: the lock serializes the row runs, and only the gap after Pass B releases the lock remains. Settled rows are the slow ones by design, so a `pdca gates` started during a settle usually finishes after it.

  Possible fixes:
  - **(a)** Also re-write the marker after `_finalize` in `run_gates` whenever it was written at the start. This shrinks the window to settle's assemble→unlink gap.
  - **(b)** Have `pdca gates` on a pinned AWAITING_SIGNOFF bundle take the drive claim without waiting, as `cli._settle_backstop` does. This closes the race.
  - **(c)** Narrow the two doc lines to say `pdca gates` must not overlap a settle.

  Tagged `[human]`, not `[impl]`: the round-6 sign-off says a reopening of this "manual-rerun / ledger-recovery" class goes to iterate-plan, and making `pdca gates` take a claim is a scope change. Under the rubric's severity rule, a follow-up issue number would also settle it as a P3.

## Attempts that did not land (each tried, none refuted)

- **Red→green evidence** (`gate-logs/C4-verify.log`). Green: 27 tests OK. Red with the production hunks reverted: 29 failures and 1 error, each on an assertion and none on an import (the test imports only names that exist before the change, `template/tests/test_settled_rounds.py:37-43`). Only the guard legs (a′), (e) and (e′) pass before the fix, as the brief predicts. T3 ran the full driver suite: 3937 tests OK.
- **Production path.** The legs drive `flow._drive_wave`, `cli._run`, `cli._gates`, `cli._signoff` and `flow.accept_blockers`. The only stubs are `leaves.run_review` and `run_signoff_batch` (plus a raising `_run_one` where a leg needs one), so no copy of production logic is tested.
- **Can the new legs fail? Six mutants on a scratch copy; each turned at least one leg red:**
  - M1: no marker on `pdca gates`. Red: `test_d_prime_a_gates_rerun_leaves_accept_refused…`, both sub-tests.
  - M2: `pinned` read from the record only. Red: `…record_that_lost_its_pin…`, torn and pinless.
  - M3: `_attests` ignores file identity. Red: `…bytes_that_change…`, the A/put-back sub-test.
  - M4: Pass B ignores file identity. Red: `…edit_put_back…`.
  - M5: the wave filter dropped (`flow.py:4232`). 7 legs red.
  - M6: the marker unlinked before assembly. Red: (d) and (i2).
- **Iteration-6 fixes are in place.**
  - Fix 1: the marker on `pdca gates` (`gates.py:239`), with a leg that tests both the `pdca run` and the wave remedy.
  - Fix 2: the pin is kept when the snapshot outlives a torn or pinless record (`gates.py:238`, `:247-251`); `_mismatch` refuses a surviving snapshot with no pin.
  - Fix 3: the docs, plus `pending` added to `template/PCDA/quality-cycle/04-validation-tooling.md`.
  - Fix 4: leg (h) checks the lane's patched contents (`test_settled_rounds.py:763`, `:777`).
- **Sequential `pdca gates` cases**: bytes unchanged; bytes changed then `pdca gates`; torn record; lost pin; at CHECKED followed by `pdca run`; `pdca gates` interrupted after writing the marker. Each either re-assembles consistently or stays refused until iterate-do. A `pdca gates` overlapping Pass A fails closed: it finds the lane busy, or its digest becomes `None`.
- **Other accept or §9 writers.** `signoff.record` is called only from `cli.py:1600` (guarded at `:1585`), `flow.py:222` (guarded at `:205`) and `cleanup.py:166` (discontinue). Only `run_gates`, `run_settled` and the close gates write `check-gates.json` through `_finalize`. No pin-less overwrite path remains.
- **§6 handling.** `ensure_needs_human_item` matches rows exactly after normalizing whitespace and case, so a blocker never appears twice. A ticked blocker is still returned bare (`flow.py:286-293`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1040 (settled-round gate rows)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All line numbers are on the patched target at `$PDCA_TARGET`. Scope is this diff only.

## Summary

I found no P1 or P2 correctness defect. I traced these paths and they hold:

- **Pass A deferral and pin.** `gates.py:_run_checks`, `_snapshot_patch` and `_attests` behave as designed. `worktree.rebuild_for_gate` and `_overflow_create` record `base` on both the create branch and the reuse branch, and on the overflow branch too. So a lane tree is never recorded with `lane_base = null`, which would make Pass B run in the primary checkout.
- **Pass B.** `gates.run_settled` either resolves every pending id or discards the results and keeps the rows `pending`. The splice is one `_finalize` write, and `_finalize` now replaces each file atomically. The lane rebuild reads only the recorded commit and the verified snapshot.
- **Hand-over.** In the wave's settle step (`flow.py:4206-4232`), a settle that raises returns `None` from `_isolate`, so the bundle goes into `settle_failed`. The `awaiting_signoff` filter then keeps any unsettled bundle away from sign-off.
- **Accept guard.** `flow.accept_blockers` cannot be waived by a §6 tick. `pending_item` is the exact text `_needs_human_block` renders, so `ensure_needs_human_item` adds no duplicate row. The dedup in the returned list also matches.
- **Runtime flag.** `cfg.defer_settled_rows` is scoped with try/finally around `_build_all` only. No `dataclasses.replace` or copy of `Config` would silently drop it (checked by grep).
- **Rubric classes I checked:**
  - Partial state: the marker is written before Pass B and removed only after the re-assembly.
  - Persistence order: Pass B writes all its results once.
  - Locks: Pass B goes through `for_gate` with `hold`, so the lane lock is held for the whole row run.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/gates.py:246-252`: any non-deferring `run_gates` over a pinned record stamps each settled row `settled: True`, not only a `pdca gates` re-run after SUMMARY was assembled.
  - **How it triggers:** `pdca gates <id>` on a bundle at CHECKED. That state is reachable: the pinned `check-gates.json` is written, then the run is interrupted before the review (`state.py:531-534`).
  - **Effect:** the stamp makes `assemble._settled_review_note` (`assemble.py:782-792`) print in §5 that the review "predates" a non-green settled row. In this case the review runs after it, so the §5 line is false.
  - **Fix:** gate the stamp on the same `state.state(d) == AWAITING_SIGNOFF` test that line 239 uses for the marker.
  - **Same branch, lines 247-250:** it carries the old `lane_base` and `verify_base` forward, though this run rebuilt the tree from the current refs with no pin. Nothing reads them while no row is `pending`, so this is harmless today. It is a stale record if a later change reads them.
  - Severity: P3.
- `template/src/pdca_harness/cli.py:590`: simplification. `_settle_backstop` reads `check-gates.json` twice (`gates.unsettled` then `gates.snapshot_mismatch`). `gates.settle_due` (`gates.py:402`) exists to give both from one read, and `driver.settle` already uses it. Using it here gives the backstop one consistent view of the record and drops a parse. Not a defect: `driver.settle` re-checks both under the claim.
- `template/src/pdca_harness/cli.py:592-597`: wording. The refusal message always says "its `pending` gate rows were not settled". The backstop also runs when nothing is pending and only the marker from a `pdca gates` re-run is present (`gates.unsettled`, `gates.py:388`). In that case the message names rows that do not exist. This is cosmetic, but it is the text the operator acts on.

No other findings. The test file exercises the production entry points (`flow._drive_wave`, `cli._run`, `flow.accept_blockers`, `gates._finalize`), and leg (h) uses a real git origin and real commits. The gate logs show it red pre-fix and green post-fix (C4 pass, T3 pass).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Re-enter Plan to separate manual reruns and ledger recovery, per the round-6 carry-forward — two independent processes on a real Git lane let `pdca run` clear an active rerun’s marker, after which the new gating failure was absent from SUMMARY and sign-off reached COMPLETE (`template/src/pdca_harness/gates.py:239`, `template/src/pdca_harness/driver.py:244`, `template/src/pdca_harness/cli.py:1585`).
- [x] T5 Judgment — Confirm prior art by affected path in closed or rejected work before setting the split’s scope — the brief records a merged-history path search, but only a title search and a list of neighbours for closed work, and the supplied repo has a single commit and no remote (`brief.md`).
- [x] Validation — fitness-to-purpose — Decide whether the time saved on representative rebuilds is worth receiving late advisory evidence the reviewer has not seen, and whether the no-worktree mode’s weaker evidence is acceptable for the instances that would opt in (`docs/05-check.md:623`, `docs/05-check.md:646`).
- [x] **(P3, concurrency only) A `pdca gates` run that overlaps a settle can still clear the refusal, and accept then reaches COMPLETE on a stale SUMMARY.** Two different writers share the marker.
- [x] `template/src/pdca_harness/gates.py:246-252`: any non-deferring `run_gates` over a pinned record stamps each settled row `settled: True`, not only a `pdca gates` re-run after SUMMARY was assembled.
- [x] size backstop — this slice is behaving oversized: patch is 142 KB (threshold 125 KB); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm no upstream equivalent makes this slice redundant — the brief records merged and closed work searched by affected path, but the one-commit target cannot corroborate that history and the proposed base-pinning work overlaps this surface (brief.md:67, docs/design/adr/0023-pinned-base-per-bundle.md:43).
- [x] C1 Spec — Confirm no overlapping upstream solution or rejected precedent changes the scope — the brief records merged-history and closed-unmerged searches by core affected paths, and the supplied base lacks settled scheduling, but its one-commit snapshot cannot independently verify the historical search or the additional touched paths (brief.md:67–74, template/src/pdca_harness/gates.py:241).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-11

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up: `pdca gates` takes no drive claim, so a run overlapping a `pdca run` settle can let accept reach COMPLETE on a stale SUMMARY (reviewer P2 / adversary P3). Fix by taking the claim without waiting or re-writing the marker after `_finalize`, add an overlap regression leg, and fix or narrow `docs/05-check.md:637` / `docs/08-command-reference.md:290`. Also: the `settled: True` stamp at CHECKED (`gates.py:246-252`), and the two cosmetic items in `cli.py:590-597`.

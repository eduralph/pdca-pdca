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

Review of #1040, which lets wave-driven Check defer opted-in gates while auto-iterating and run them on the same pinned patch before sign-off.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The opt-in, wave-only scope is falsifiable, including the distinction between archiving an unfinished round and refusing accept for it. The counter, resume, and changed-patch cases make that distinction testable (`template/tests/test_settled_rounds.py:219`, `template/tests/test_settled_rounds.py:276`, `template/tests/test_settled_rounds.py:349`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed and the new test retained, all 16 tests ran and produced 15 assertion failures, including three gate invocations instead of one. This was behavioral red, not an import failure (`template/tests/test_settled_rounds.py:219`, `gate-logs/C4-verify.log:54`). |
| C3 Change | PASS | The diff addresses the planned Check, handover, and recovery surfaces without enabling the option for any shipped row or changing the single-bundle path. Correctness gaps are captured in C5 and T5 (`template/src/pdca_harness/flow.py:4190`, `template/tests/test_settled_rounds.py:228`, `template/pdca.toml.jinja:1151`). |
| C4 Verification (red→green) | PASS | Restoring the production patch made all 16 tests pass independently, including the real-Git base-ref advance. That verifies the tested scenarios, not the untested patch-byte and interruption cases below (`template/tests/test_settled_rounds.py:442`, `gate-logs/C4-verify.log:10`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Bind the bytes actually consumed by both passes to the recorded patch — two real-Git probes produced green rows on different contents and the accept guard returned no blockers (`template/src/pdca_harness/gates.py:320`, `template/src/pdca_harness/gates.py:402`, `template/src/pdca_harness/gates.py:847`). |
| T1 Structure | PASS | The scheduler and accept checks stay in deterministic driver code, with no ready/merge operation added. The template and config reference document the same opt-in, and all 12 changed Python files compiled (`template/src/pdca_harness/flow.py:4212`, `template/src/pdca_harness/flow.py:280`, `template/pdca.toml.jinja:1151`, `docs/09-configuration-reference.md:229`). |
| T2 Shape | PASS | Independent docs lint, the 76-page render and internal-link audit, and the base-tree docs and ADR checkers passed. The two frozen docs gates agree (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | Frozen production runs show 52 root tests including release-update coverage and 3,926 driver entries passing with four skips. The local reruns found only a host sandbox failure that also reproduces without the patch, and this one-commit copy has no release tags (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:3868`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | `pr-description.md` is absent by design at Check. The contribution audit is owed to the publish re-gate and was not a green verdict (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the Pass B ledger splice recoverable when interrupted mid-write — after injecting a partial write, both resume attempts failed with `JSONDecodeError` and left the marker in place (`template/src/pdca_harness/gates.py:1267`, `template/src/pdca_harness/driver.py:237`, `template/src/pdca_harness/assemble.py:577`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide which slow gates are worth opting in after the defects are fixed — fewer runs on discarded rounds buy time at the cost of the advisory reviewer not seeing Pass B results, and isolation-off mode does not pin the checkout (`docs/05-check.md:587`, `docs/05-check.md:609`, `docs/05-check.md:614`). |

**C5 — P2, incorrect patch attestation.** In a real Git lane I changed only `check-settle.patch` between passes to a different patch that still applied. Pass A read `settled`, Pass B read `different`, both rows passed, and `accept_blockers` was empty after clearing unrelated §6 items. Pass B checks the snapshot's existence but not its recorded digest. Separately, a C4-style verifier rebuilt from the pinned base but reapplied `$PDCA_BUNDLE/patch.diff`, as the documented verifier contract allows. Editing the live patch between passes gave a green on `different`. Restoring the original patch cleared the mismatch and left no accept blocker. The pin must cover the input both the worktree and verifier actually apply. The existing base-advance test observes HEAD and the base export, not the reapplied patch bytes. See `template/src/pdca_harness/gates.py:315`, `template/src/pdca_harness/gates.py:402`, `template/src/pdca_harness/gates.py:847`, `template/engine/scripts/run-verify.sh:43`, and `template/tests/test_settled_rounds.py:463`.

**T5 — P2, a torn splice strands the bundle.** I injected an interrupted write after the first 30 characters of the Pass B JSON had replaced the old contents. The marker survived, but neither resume could recover the pending rows, and both failed while reassembling SUMMARY. The promised before/after resume cases pass, but not an interruption during the splice. Persist the new ledger atomically and add a regression at that boundary. See `template/src/pdca_harness/gates.py:365`, `template/src/pdca_harness/gates.py:1267`, and `template/tests/test_settled_rounds.py:363`.

**Gate and history notes.** The instance wrappers were outside this checkout. I used their frozen logs alongside the direct test, docs checks, and AST import check, which confirmed the tests import production code (`template/tests/test_settled_rounds.py:36`, `gate-logs/C5-prod-path.log:10`). Local runtime coverage included the driver and rendered slice. The single local failure was the same installed `bwrap` trust check with and without the patch, and release-upgrade coverage was skipped locally because the harness copy has no tags. Neither limitation invalidates the corresponding frozen evidence. I checked recent merged history at the brief's base for all 17 changed paths and intersected all 14 closed-unmerged PR file lists with those paths. The overlap included confirm-once and deferred findings, not settled-round scheduling with a per-round pin. [Merged gate history](https://github.com/eduralph/pdca-harness/commits/ff0cedb9a7f933317652fc08a1c2d427781dc1a0/template/src/pdca_harness/gates.py) · [Closed confirm-once proposal](https://github.com/eduralph/pdca-harness/pull/599) · [Closed deferred-findings proposal](https://github.com/eduralph/pdca-harness/pull/600).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1040, settled-round gate rows

**Evidence re-run (`$PDCA_TARGET`, scratch copies in this sandbox).**
- **Green:** `tests.test_settled_rounds` passes 16/16 on the patched tree.
- **Red:** with `template/src` reverted to the pre-fix commit and the new test kept, I get 15 failures. That matches `gate-logs/C4-verify.log`.
- **Red for the wrong reason, partly.** Five of those failures (d, i1 ×2, i3, i4) fail inside the shared `_interrupted` fixture (`template/tests/test_settled_rounds.py:192`, state `BUILT`), not on the leg's own assertion.
- **The legs can still fail on their own.** I mutation-tested each mechanism and every mutant turned its leg red:
  - the claim in `_settle_backstop`;
  - the sign-off filter;
  - `base_pin`;
  - `lane_base`;
  - the pending, marker and snapshot blockers;
  - the backstop itself;
  - the marker unlink;
  - the no-retry set.

  So the tests run the production path and are not tautologies.

## Findings

- NEEDS-HUMAN [impl] — **(P2) Pass B settles on whatever `patch.diff` holds now, not on the snapshot, and the prescribed remedy then lets accept through.**
  - **Where.** `template/src/pdca_harness/gates.py:303-345` (`run_settled`) never compares `patch.diff` with the recorded `patch_sha256` before it runs rows. `template/src/pdca_harness/cli.py:596` settles before the mismatch check at `cli.py:600`. The wave's settle step (`flow.py:4212-4217`) does no check at all.
  - **Concrete case** (no-patched-tree mode, the mode of legs a–g/i/j):
    1. A wave leaves the settled row `pending` (the `_interrupted` fixture).
    2. `patch.diff` is overwritten with P2.
    3. `cli._run` (or a resumed `_drive_wave`) runs the settled row. The row reads `$PDCA_BUNDLE/patch.diff` and sees P2 (sha `1138…`, not the snapshot's `3a57…`), and the result is spliced in as `pass` with `settled: true`.
    4. `pdca run` returns 1 and tells the human to "Copy check-settle.patch back over patch.diff".
    5. After the human does that and ticks §6, `flow.accept_blockers(d) == []`.

    The accepted bytes are P1, but the settled verdict is for P2. That breaks the owner's invariant (#1040 comment 2). I reproduced this through both `cli._run` and `_drive_wave`.
  - **Lane mode** is only partly protected. The tree is rebuilt from the snapshot, but a row that follows the shipped verify contract ("apply `$PDCA_BUNDLE/patch.diff`", `template/engine/scripts/run-verify.sh:47`) still reads P2.
  - **Unwarranted claims.** The brief says "the accept refusal enforces the snapshot", and `docs/05-check.md:610-612` says "only the snapshot is pinned". The refusal only checks `patch.diff` at accept time, not what Pass B ran on.
  - **Suggested fix.** In `driver.settle` (`driver.py:219`), so both callers get it: while `gates.snapshot_mismatch(d)` is not None, leave the rows `pending`, run nothing, and return False with the mismatch. Add a leg for it.

- NEEDS-HUMAN [impl] — **(P3) The base-ref contract changed, but the rendered template still states the old one.**
  - **The docs claim is false.** `docs/05-check.md:606` says "The shipped `run-verify.sh` resets to either". The shipped script is a skeleton that exits 1 and resets nothing (`template/engine/scripts/run-verify.sh:90-93`).
  - **The contract text is stale.** That script's contract comment, rendered into every instance, still says each base variable "is already a fully-qualified remote-tracking ref (`<remote>/<branch>`)" (`run-verify.sh:19-21`). `template/PCDA/quality-cycle/10-adapting.md:79` says the same about `$PDCA_BASE`.
  - **Why it matters.** In a deferring round, the *every-round gating* C4 verifier also gets a commit id, not only the settled row (`gates.py:646`, `:894`). An instance script that follows the stated contract (for example, splitting the remote from the branch to fetch it) would false-fail gating C4 on every deferring round. That is an IMPL item, so it would trigger a needless auto-iterate.
  - **Rubric.** "Template and rendered output stay in step". Update both rendered texts and correct the docs-05 sentence.

- NEEDS-HUMAN [impl] — **(P3) The post-Pass-B auto-iterate re-decision has no test that can fail.** Replacing `flow.py:4223-4225` with `elif False:` leaves all 16 tests green.
  - This branch is what keeps a *gating* settled row safe inside the loop (brief, Cases, "Decision order" step 3).
  - I checked by hand that it works today: a gating settled row failing on rounds 1–2 gives two auto-iterates and is handed over on round 3. So this is a coverage gap, not a behaviour bug.
  - Fix: add a leg, or answer it with a follow-up issue.

## Attempted, could not refute

- **Both accept paths** go through `accept_blockers` (`flow.py:205`, `cli.py:1585`).
- **No copy of `cfg` resets the runtime flag.** There is no `dataclasses.replace` or copy of `cfg`, the pooled lanes share one `cfg`, and `try/finally` clears the flag.
- **`pending` rows don't block auto-iterate.** They are `no_verdict` items and are skipped (`autoiterate.py:325`).
- **The pin threads through the overflow path** as well as the lane.
- **Pass B raising leaves everything `pending`, all or nothing** (leg j).
- **Leg (h) proves the lane pin and the verifier pin against a real base move:** both mutants turn it red.
- **The other legs exercise production code, not a copy:** every mutant above (claim, filter, blockers, marker, backstop) turns its leg red.

Housekeeping: my first green run wrote gitignored `__pycache__/` directories under `$PDCA_TARGET/template`. I ran nothing else there.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1040 (settled-round gate rows)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I read the patch against `$PDCA_TARGET` (the tree with the patch applied). I checked the main risk surfaces and found them sound:

- **Pass B splice is all-or-nothing.** `_finalize` is reached only after every pending id resolved (`template/src/pdca_harness/gates.py:333-366`). A raise leaves the file untouched, and the marker stays.
- **The wave settle step uses the settle result.** `_isolate` returns the callee's value, so `not _isolate(...)` catches both a raise and a `False` from `driver.settle` (`template/src/pdca_harness/flow.py:54-73`, `:4214-4221`).
- **The deferral flag is not dropped by a copy.** `Config.defer_settled_rows` is `init=False`, and no `dataclasses.replace(cfg, …)` exists in the package to lose it.
- **`accept_blockers` does not double-list a blocker.** Its de-dup matches the `- [ ] {text}` shape that `_needs_human_block` renders (`template/src/pdca_harness/assemble.py:1105-1108`).
- **The verifier pin works with isolation off.** `worktree.commit_of` goes through `_target`, which does not require `cfg.worktree`.
- **Leg (h) is a real lane-pin test.** It moves `origin/main` between the passes, and without the lane pin the settled row's HEAD would differ.
- **The red leg is real.** `gate-logs/C4-verify.log` shows the module importing on the reverted tree, with 15 failing subtests and the guard legs green.

No P1 or P2 defects found. Advisory findings:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/gates.py:315-321`: Pass B checks only that `check-settle.patch` exists. It never checks that the snapshot still hashes to the `patch_sha256` Pass A recorded. If the snapshot alone is changed (by a leaf with Write, or by hand) while `patch.diff` is left as it was, Pass B rebuilds the lane from the changed bytes. `snapshot_mismatch` compares only `patch.diff` with the recorded digest, so accept would then pass over settled rows that ran on bytes the rest of the matrix never saw. A one-line fix closes this, in the same fail-closed spirit as the "snapshot missing" case: check `merged.patch_hash(d, SETTLE_PATCH) == pin.get("patch_sha256")` before `for_gate`, and raise `WorktreeError` on a mismatch. The risk is low, and the doctrine is fail-closed.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/gates.py:235` with `:240-269`: `_settled_ids`, and so the warning for an invalid `rounds` value or a missing/shared `id`, runs only when `defer_settled` is true. A mistyped `rounds = "setled"` therefore stays silent under `pdca run`, `pdca gates` and an auto-iterate-off wave. The operator learns the row is not settled only from a deferring wave. `docs/09-configuration-reference.md:229` says plainly "Any other value … runs every round, with a warning". Either validate on every `run_gates` and discard the result when not deferring, or scope the docs line to deferring waves.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:4223-4225`: no test reaches the re-decision after Pass B, where a gating settled row fails in Pass B and auto-iterate fires on the settled SUMMARY. Every leg uses an advisory settled row (`template/tests/test_settled_rounds.py:131-132`). The only gating settled row is the hand-built one in leg (f), which never runs. The branch is short and mirrors the Pass A call, but it is the only path where a settled verdict turns into implementation work. A sub-case of leg (a) with `gating: True` on the settled row, failing once, would pin it. The brief did not require this leg, so this is optional.
- `template/src/pdca_harness/gates.py:272-366` (reuse): `run_settled` re-implements the tree set-up and teardown of `_run_checks` (`gates.py:620-710`). That covers the `ExitStack` hold, `for_gate`, the `WorktreeError` → `_mismatch_row` handling, the `_run_one` keyword list and the overflow-remove `finally`. The patch already shares `_mismatch_row` and `_base_ladder`. A `_run_checks(only=…, pin=…)` mode, or a shared "open the gate tree" context manager, would keep the next change to one of these (a new `_run_one` kwarg, a new lane rule) from reaching only one of the two. This is a P3 maintainability point and not a defect.
- `template/src/pdca_harness/flow.py:4190` (efficiency, for information): deferral is on for every auto-iterating wave round, including a round where the bundle's budget is already spent, or one that ends up green, so the loop cannot rebuild it. Pass B then runs the slowest rows serially, per bundle, after `_build_all` instead of inside the parallel lanes. For a wave of N bundles that all pass on round 1, this costs about N× today's wall clock. That contradicts the brief's "still strictly less than paying on every round" (Impact). The brief puts parallel Pass B out of scope, so this needs a follow-up issue rather than a fix in this PR. A cheap partial fix is not to defer when `autoiterate.count(d) >= cfg.max_auto_iters`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Bind the bytes actually consumed by both passes to the recorded patch — two real-Git probes produced green rows on different contents and the accept guard returned no blockers (`template/src/pdca_harness/gates.py:320`, `template/src/pdca_harness/gates.py:402`, `template/src/pdca_harness/gates.py:847`).
- [ ] T5 Judgment — Make the Pass B ledger splice recoverable when interrupted mid-write — after injecting a partial write, both resume attempts failed with `JSONDecodeError` and left the marker in place (`template/src/pdca_harness/gates.py:1267`, `template/src/pdca_harness/driver.py:237`, `template/src/pdca_harness/assemble.py:577`).
- [ ] Validation — fitness-to-purpose — Decide which slow gates are worth opting in after the defects are fixed — fewer runs on discarded rounds buy time at the cost of the advisory reviewer not seeing Pass B results, and isolation-off mode does not pin the checkout (`docs/05-check.md:587`, `docs/05-check.md:609`, `docs/05-check.md:614`).
- [ ] **(P2) Pass B settles on whatever `patch.diff` holds now, not on the snapshot, and the prescribed remedy then lets accept through.**
- [ ] **(P3) The base-ref contract changed, but the rendered template still states the old one.**
- [ ] **(P3) The post-Pass-B auto-iterate re-decision has no test that can fail.** Replacing `flow.py:4223-4225` with `elif False:` leaves all 16 tests green.
- [ ] `template/src/pdca_harness/gates.py:315-321`: Pass B checks only that `check-settle.patch` exists. It never checks that the snapshot still hashes to the `patch_sha256` Pass A recorded. If the snapshot alone is changed (by a leaf with Write, or by hand) while `patch.diff` is left as it was, Pass B rebuilds the lane from the changed bytes. `snapshot_mismatch` compares only `patch.diff` with the recorded digest, so accept would then pass over settled rows that ran on bytes the rest of the matrix never saw. A one-line fix closes this, in the same fail-closed spirit as the "snapshot missing" case: check `merged.patch_hash(d, SETTLE_PATCH) == pin.get("patch_sha256")` before `for_gate`, and raise `WorktreeError` on a mismatch. The risk is low, and the doctrine is fail-closed.
- [ ] `template/src/pdca_harness/gates.py:235` with `:240-269`: `_settled_ids`, and so the warning for an invalid `rounds` value or a missing/shared `id`, runs only when `defer_settled` is true. A mistyped `rounds = "setled"` therefore stays silent under `pdca run`, `pdca gates` and an auto-iterate-off wave. The operator learns the row is not settled only from a deferring wave. `docs/09-configuration-reference.md:229` says plainly "Any other value … runs every round, with a warning". Either validate on every `run_gates` and discard the result when not deferring, or scope the docs line to deferring waves.
- [ ] `template/src/pdca_harness/flow.py:4223-4225`: no test reaches the re-decision after Pass B, where a gating settled row fails in Pass B and auto-iterate fires on the settled SUMMARY. Every leg uses an advisory settled row (`template/tests/test_settled_rounds.py:131-132`). The only gating settled row is the hand-built one in leg (f), which never runs. The branch is short and mirrors the Pass A call, but it is the only path where a settled verdict turns into implementation work. A sub-case of leg (a) with `gating: True` on the settled row, failing once, would pin it. The brief did not require this leg, so this is optional.
- [ ] **No patched tree (isolation off, or a target that can't be resolved) is a cell the brief doesn't cover, and the legs depend on it.**
- [ ] **A bundle whose §9 is already set before Pass B is not covered, and it gets past the "unwaivable" refusal.**
- [ ] **Snapshot mismatch with no `pending` row and no marker has no §6 item, no remedy, and no backstop.**
- [ ] **Resuming leftover `pending` rows or a marker when `cfg.auto_iterate` is now off is not covered.**
- [ ] **The "one pinned tree" promise does not hold for the base-resetting verifier row, and that is the row the owner wants settled.** The brief says Pass B "rebuilds from the recorded commit … They attest one tree by construction" and that "Pass B … never re-reads the ref" (Cases, Pass B uses the pin). But the `verifies_base` row (by default any `tier == "C4"` row, `S/gates.py:486-508`) is handed a **symbolic** ref, not a commit: `PDCA_BRIEF_BASE = f"{cfg.base_remote}/{base}"` / `PDCA_VERIFY_BASE = origin/<stack>` / `PDCA_BASE` (`S/gates.py:568-581`). `engine/scripts/run-verify.sh:14-37` resets `$PDCA_WORKTREE` to that ref itself before it applies the patch. So a settled C4-verify row in Pass B re-resolves whatever the ref points to *now*. That is exactly the base move the pin claims to neutralise, hours after Pass A. Owner comment 2 names the gating correctness row as the motivating case ("without it #1042 saves nothing, because the full correctness row is gating"). Leg (h) cannot catch this, because it only records `rev-parse HEAD` of `$PDCA_WORKTREE` before any row-level reset. The brief should either (a) export the pinned commit to verifier rows in a deferring round (Pass A and Pass B), with a leg asserting the env value, or (b) state that the pin does not cover `verifies_base` rows and drop "attest one tree by construction" from the Goal, (h) and the docs.
- [ ] **Half the driver work goes into a path the CLI never takes.** `flow.flow` is documented as "**Not a CLI route** (issue #468) … the single-bundle library driver (used by the offline slices)" (`S/flow.py:861-867`). Its only callers are tests (`test_flow_slice.py`, `test_sweep.py`, `test_signoff_orphan.py`); `pdca flow <id>` goes through `flow_ids` → `_drive_wave` (`S/cli.py:672`). Even so, the brief adds deferral around `_apply_decision → driver.run_issue` (`S/flow.py:253`, reached with `apply_now=True` only from `flow.flow`), a second Pass B + re-decision site after `S/flow.py:892`, and the dedicated leg (a′). That is a second driver implementation of the feature, which is the divergence #468 removed ("a second copy here … is precisely the divergence #468 removed", `S/flow.py:872-874`). If `flow.flow` simply never defers, it runs settled rows every round, which is safe and costs only offline tests. Recommend cutting the single-loop Pass B and leg (a′), and having (e′)-style coverage assert that `flow.flow` never defers. If the planner keeps it, the brief should say why a non-CLI path needs it.
- [ ] **In the wave, a Pass B that raises still hands the bundle to the human, against "not handed over until Pass B finishes".** The brief puts wave Pass B "inside the per-bundle `_isolate(...)`" and before `queue.awaiting_signoff` is read (`S/flow.py:4185`). `_isolate` swallows the error, and the bundle stays at AWAITING_SIGNOFF with `pending` rows and the marker. The next statement then lists it in `pending` and passes it to `run_signoff_batch`. Accept is refused, but the human's session is spent on a bundle with a non-final SUMMARY. The brief claims "neither driver opens a sign-off session first", and owner comment 2 says "Assembly must refuse to hand over a SUMMARY that still holds a `pending` row". The brief should say whether an unsettled bundle is filtered out of the sign-off queue, and how the stuck-wave check (`S/flow.py:4187-4200`) then treats it so the wave neither spins nor strands it. It should also add a leg: Pass B raises → no sign-off session for that bundle.
- [ ] **On the lane-create and fetch path, a deferring round builds a different tree than today, and the brief does not say so.** When the lane is missing, `rebuild_for_gate` fetches `cfg.base_remote` *before* it resolves `base_ref` (`S/worktree.py:1006-1011`). The brief has Pass A resolve the commit "before the tree is built" and pass it in, which on this branch lands before that fetch. Unless the order is specified, a deferring Pass A gates against the pre-fetch base while every non-deferring round gates against the post-fetch one. The brief should state where the pin is taken: after the create-branch fetch, i.e. the same commit `rebuild_for_gate` would have used. Then the pinned Pass A tree equals today's Pass A tree. A non-deferring Pass A takes today's path byte-for-byte (Cases), so the difference shows only on deferring rounds and would be invisible to the guard legs.
- [ ] **The criterion is verifiable, but the Do surface is large for a bundle whose size backstop already fired.** The success legs are concrete, with red→green counts, and the red-leg import constraint correctly addresses `run-verify.sh` exit 77. However, the slice still spans 10 files (Difficulty), and it bundles three separable mechanisms: (i) the row key + Pass A/B scheduling + `pending`; (ii) the within-round tree pin through `for_gate` / `rebuild_for_gate` / `_overflow_create`; (iii) the `cli._run` claim-guarded backstop. iteration-v3's 155 KB patch tripped the size backstop. The human confirmed "no split" at re-plan (Open questions), so this is for sign-off awareness only. If the first two findings are accepted, (ii) shrinks or gains an env-export leg, and the single-loop half of (i) goes away. That is the cheapest available size reduction.
- [ ] C1 Spec — Confirm no upstream equivalent makes this slice redundant — the brief records merged and closed work searched by affected path, but the one-commit target cannot corroborate that history and the proposed base-pinning work overlaps this surface (brief.md:67, docs/design/adr/0023-pinned-base-per-bundle.md:43).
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
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Bind the bytes actually consumed by both passes to the recorded patch — two real-Git probes produced green rows on different contents and the accept guard returned no blockers (`template/src/pdca_harness/gates.py:320`, `template/src/pdca_harness/gates.py:402`, `template/src/pdca_harness/gates.py:847`).; T5 Judgment — Make the Pass B ledger splice recoverable when interrupted mid-write — after injecting a partial write, both resume attempts failed with `JSONDecodeError` and left the marker in place (`template/src/pdca_harness/gates.py:1267`, `template/src/pdca_harness/driver.py:237`, `template/src/pdca_harness/assemble.py:577`).; **(P2) Pass B settles on whatever `patch.diff` holds now, not on the snapshot, and the prescribed remedy then lets accept through.**; **(P3) The base-ref contract changed, but the rendered template still states the old one.**; **(P3) The post-Pass-B auto-iterate re-decision has no test that can fail.** Replacing `flow.py:4223-4225` with `elif False:` leaves all 16 tests green.; `template/src/pdca_harness/gates.py:315-321`: Pass B checks only that `check-settle.patch` exists. It never checks that the snapshot still hashes to the `patch_sha256` Pass A recorded. If the snapshot alone is changed (by a leaf with Write, or by hand) while `patch.diff` is left as it was, Pass B rebuilds the lane from the changed bytes. `snapshot_mismatch` compares only `patch.diff` with the recorded digest, so accept would then pass over settled rows that ran on bytes the rest of the matrix never saw. A one-line fix closes this, in the same fail-closed spirit as the "snapshot missing" case: check `merged.patch_hash(d, SETTLE_PATCH) == pin.get("patch_sha256")` before `for_gate`, and raise `WorktreeError` on a mismatch. The risk is low, and the doctrine is fail-closed.; `template/src/pdca_harness/gates.py:235` with `:240-269`: `_settled_ids`, and so the warning for an invalid `rounds` value or a missing/shared `id`, runs only when `defer_settled` is true. A mistyped `rounds = "setled"` therefore stays silent under `pdca run`, `pdca gates` and an auto-iterate-off wave. The operator learns the row is not settled only from a deferring wave. `docs/09-configuration-reference.md:229` says plainly "Any other value … runs every round, with a warning". Either validate on every `run_gates` and discard the result when not deferring, or scope the docs line to deferring waves.; `template/src/pdca_harness/flow.py:4223-4225`: no test reaches the re-decision after Pass B, where a gating settled row fails in Pass B and auto-iterate fires on the settled SUMMARY. Every leg uses an advisory settled row (`template/tests/test_settled_rounds.py:131-132`). The only gating settled row is the hand-built one in leg (f), which never runs. The branch is short and mirrors the Pass A call, but it is the only path where a settled verdict turns into implementation work. A sub-case of leg (a) with `gating: True` on the settled row, failing once, would pin it. The brief did not require this leg, so this is optional.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-11

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

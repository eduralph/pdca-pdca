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

Review of #1040, which lets auto-iterating waves defer opt-in gates and run them on the round’s pinned patch and base before human hand-off.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm that no closed or rejected work on the affected gate and worktree paths already addresses #1040 — the brief records a merged-history path search, but the closed-work evidence is by title and neighbouring PR IDs, and the disposable target has no upstream history to check (`brief.md:200`, `brief.md:205`). |
| C2 Reproduction (red pre-fix) | PASS | With tracked production changes stashed and the regression test retained, the slow row ran on all three rounds instead of only the third, reproducing the wasted work (`template/tests/test_settled_rounds.py:256`, `gate-logs/C4-verify.log:118`). |
| C3 Change | PASS | The scheduling change stays opt-in and wave-scoped, so existing configurations and standalone Check runs do not silently acquire deferred rows (`template/pdca.toml.jinja:1156`, `template/src/pdca_harness/flow.py:4187`, `template/tests/test_settled_rounds.py:455`). |
| C4 Verification (red→green) | PASS | Independently ran all 24 tests with the same test file retained across both legs. The pre-fix run exited 1 with behavioral assertion failures and the restored patch passed all 24, matching the frozen verifier (`template/tests/test_settled_rounds.py:261`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:408`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep acceptance blocked when a surviving snapshot has lost its ledger pin, including after a manual rerun — in a real-Git probe, an unreadable ledger and a changed patch initially blocked accept, but a red `pdca gates` rewrote the ledger without its pin and `signoff --accept --no-publish` then reached `COMPLETE` on the stale SUMMARY (`template/src/pdca_harness/gates.py:230`, `template/src/pdca_harness/gates.py:235`, `template/src/pdca_harness/gates.py:419`, `template/src/pdca_harness/cli.py:1584`). |
| T1 Structure | PASS | The wave owns scheduling and no model makes a transition. The interrupted-splice test confirms the old ledger stays readable and resume finishes the pending work (`template/src/pdca_harness/flow.py:4201`, `template/src/pdca_harness/gates.py:1318`, `template/tests/test_settled_rounds.py:521`). |
| T2 Shape | PASS | The opt-in is documented in both the reference and the shipped configuration. Independent docs lint, the 76-page render and internal-link audit passed, matching both frozen checks (`docs/09-configuration-reference.md:231`, `template/pdca.toml.jinja:1156`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | PASS | The 386 related tests passed independently. The frozen run passed all 52 root tests and the 3,934-test driver run with four skips. Broad local runs hit the same `bwrap` trust failure reproduced on the pre-fix base, and the tagless review copy could not exercise update compatibility (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:3868`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:247`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check. The gate recorded `deferred` and owes its substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the real-Git test verify the files Pass B gates actually read — forcing its lane to rebuild with an empty patch still left all 24 regressions green because the main lane test checks HEAD and verifier base IDs, not patched contents (`template/tests/test_settled_rounds.py:673`, `template/tests/test_settled_rounds.py:687`, `template/src/pdca_harness/gates.py:311`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the time saved on the intended slow gates is worth handing off a final matrix whose settled verdicts were not seen by the reviewer — the offline tests establish scheduling, not that operating tradeoff (`template/tests/test_settled_rounds.py:256`, `docs/05-check.md:641`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1040 / settled-round-gate-rows (iteration 6)

Lens: refute the red→green evidence and the verdict, and find an input that breaks the fix. Every `path:line` is on the patched tree at `$PDCA_TARGET`. `S` = `template/src/pdca_harness`.

## Refutations that landed

- NEEDS-HUMAN [impl] — **(P2) A `pdca gates` re-run clears the `pending` refusal without re-assembling SUMMARY, so a gating settled `fail` reaches COMPLETE on a SUMMARY that still says the row is `pending`.** `S/gates.py:214-239`: a non-deferring `run_gates` runs every row, the settled ones included, and writes a record with no `pending` row. It keeps the old pin, and its digest too while the bytes are unchanged (`:235`). It never writes `check-settle.inprogress`. So `unsettled()` (`S/gates.py:374`) turns False, and the `pdca run` backstop (`S/cli.py:589`) neither settles nor re-assembles. `settle_blockers` (`S/gates.py:410`) then finds nothing.

  **Reproduced** with the suite's own `_Scenario` helpers. The scenario is `gating_settled=True, fail_rounds=0`, with the wave interrupted by `KeyboardInterrupt` from `driver.settle`, which is a ^C between Pass A and the settle step. That leaves a `pending` row and no marker, the "without the marker" state leg (i1) itself covers.
  1. `cli._gates(...)` returns 1: the settled gating row is `fail` and `overall` is `fail`.
  2. `cli._run` returns 0, and SUMMARY still renders `T2 slow audit: pending`.
  3. After `_tick_all`, `flow.accept_blockers(d) == []`.
  4. The wave's accept reaches **COMPLETE**.

  The §6 item the human ticks says "accept is refused until it runs. Run `pdca run <id>`" (`S/gates.py:370`). Running `pdca run` changes nothing, and the row's verdict never reaches SUMMARY.

  This is the same-bytes variant of the iteration-5 sign-off item 2 ("must not reach COMPLETE on the stale SUMMARY"). Only the changed-bytes variant was closed. The new docs also claim too much: `docs/05-check.md:637-638` says a `pdca gates` run "cannot clear a refusal", and `docs/08-command-reference.md:286-288` says the same.

  **Fix (small):** when `run_gates` replaces a prior record that held `pending` rows, write `SETTLE_MARKER`. `unsettled()` then stays true, the wave filter (`S/flow.py:4232`) and the `pdca run` backstop re-assemble before hand-over, and accept stays refused until they do. Add a leg: ^C before the settle step, then `pdca gates`, then a ticked accept, and assert it is not COMPLETE. If the owner rules this belongs to the existing `pdca gates` never-re-assembles class, it becomes a P3 follow-up issue, and the docs sentence at `docs/05-check.md:637-638` still needs narrowing.

- NEEDS-HUMAN [impl] — **(P3) The shipped process doc's result vocabulary does not list the new value.** `template/PCDA/quality-cycle/04-validation-tooling.md:115` still says a row's `result` "is one of `pass` / `fail` / `unverifiable` / `deferred` / `none`". This diff adds `pending` (`S/gates.py` `PENDING`), which `check-gates.json`, `check-gates.md` and SUMMARY all render. The rubric's MUST "Template and rendered output stay in step" applies. The instance-facing doc should name `pending` and say how it rolls up (a gating `pending` row counts as `unverifiable`) and that it refuses accept. That doc already spells out the same thing for `deferred`.

## Refutation attempts that did not land (could not refute)

- **Red→green, re-run here.**
  - Green: `tests.test_settled_rounds` passes 24/24, and 5 more runs were all green (no flake).
  - Red: in a scratch copy with every production, docs and template hunk reverted and only the new test kept, the run gives `FAILED (failures=24, errors=1)`. That matches `gate-logs/C4-verify.log`.
  - Legs (a′), (e) and (e′) pass before the fix, as the brief says guard legs should.
  - The module imports only names that exist before the fix (`template/tests/test_settled_rounds.py:37-38`), so the red leg is a real red and not a 77.
- **Production path, not a copy.** Every leg goes through `flow._drive_wave`, `flow.flow`, `driver.run_issue`, `cli._run`, `cli._gates`, `gates._finalize` or `flow.accept_blockers`. Only the leaves and `_run_one` are stubbed; gate commands are real shells, and leg (h) uses real git.
- **Mutants against the new tests:**
  - Dropping the Pass A verifier pin (`S/gates.py:665`) is killed by leg (h).
  - Dropping the Pass B verifier pin (`S/gates.py:337`) is killed by leg (h).
  - Dropping the Pass B write-identity check is killed by the put-back leg (`template/tests/test_settled_rounds.py:377`).
  - Building Pass B's lane from live `patch.diff` instead of `check-settle.patch` survives. It is equivalent, though: the snapshot-hash guard (`S/gates.py:307`) and the `_mismatch` reads before and after already force the two files to hold the same bytes. That is not a gap.
- **Gating settled row plus a failing every-round gating row.** Auto-iterate still fires on Pass A while `overall` is `unverifiable`. The settled row runs once, on round 3 (`runs == ['2']`), and the archived rounds record it `pending`.
- **Carry-forward leakage.** After two auto-iterations, no `pending` §6 item appears in the rebuilt `brief.md` or in `deferred-findings.json`.
- **`_identity` over-firing.** No shipped engine script, and no harness code outside the stub Do, writes `patch.diff`, so a normal deferring round is not wrongly marked as attesting no patch.
  - Timestamp granularity cannot be exploited in practice. An edit and restore would have to land within one clock tick of the last write before the pass.
  - The `sleep 0.1` in the put-back leg only makes the test robust; it does not hide a defect.
- **Runtime flag lost to a Config copy.** No `dataclasses.replace` or copy of `cfg` exists that would reset the `init=False` field `defer_settled_rows`, and pooled `_build_all` joins its workers before the `finally` clears the flag.
- **The `_isolate` contract.** It returns `fn()`'s value (`S/flow.py:64-65`), so when `driver.settle` returns False the bundle correctly goes into `settle_failed` and is kept off sign-off.
- **Verifier pin with `[driver].worktree = false`.** `worktree._target` does not check `cfg.worktree`, so `commit_of` still pins a real git target with lanes off, as the docs say.
- **Claims in `check-gates.json`.** No claim is unwarranted. C5's "imports the production package" is a shallow oracle, but the legs do drive production. T4 `deferred` is the expected pre-publish state.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1040 (settled-round gate rows), iteration 5 rebuild

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency.
Grounded on `$PDCA_TARGET` with the patch applied. Gates: C4 is red pre-fix and green
post-fix (24 tests), T3 passes, and host-CI docs pass.

**Verdict: no P1 or P2 correctness defect found.** I checked each of the six iteration-5
sign-off items against the code:

1. Pass B builds from the snapshot, and the snapshot is re-hashed against the pin before
   `for_gate` (`template/src/pdca_harness/gates.py:307-310`). A write to `patch.diff`
   that is later put back is caught by the inode/size/mtime/ctime identity check
   (`gates.py:292`, `:338`). The leg for it is at
   `template/tests/test_settled_rounds.py:377`.
2. A non-deferring `pdca gates` keeps the pin. It keeps the pin's digest only if its own
   rows read exactly those bytes (`gates.py:235-239`). The leg is at
   `test_settled_rounds.py:354`.
3. Leg (h) now asserts that the every-round verifier gets the pinned `before` commit
   (`test_settled_rounds.py:692`).
4. Error reasons are read through one defensive `_reason`, so an empty exception message
   cannot raise (`gates.py:478-481` in the diff; used by `_mismatch_row` and by Pass B's
   unverifiable rows).
5. `_rows_on` is now the single per-row runner both passes use, covering the `_run_one`
   kwargs, the overflow teardown and the lane hold (`gates.py` `_rows_on`, called from
   `_run_checks` and `run_settled`).
6. `settle_blockers` reads the record once and passes it to `_mismatch`
   (`gates.py:416-431`).

Nothing remaining needs a human decision. Two small P3 points:

- `template/src/pdca_harness/gates.py:643`: the verifier pin
  (`worktree.commit_of(bundle, cfg, _base_ladder(...))`) is resolved after
  `rows_on.enter_context(...)` has taken the lane lock and possibly an overflow tree. The
  `shutil.rmtree` at `:650` runs after it too. Both are outside the `with rows_on:` at
  `:652`. Before this patch, the lock and overflow teardown were guarded by the
  `try/finally` that covered everything after `for_gate`. Now, if anything in this short
  window raises (for example, a `subprocess` error from `_git_out` under
  `_commit_id`), the lane lock and the overflow tree are released only when the frame or
  traceback is garbage-collected, not deterministically. The fresh `check-settle.patch`
  is also left without a record. `publish.applied_stack_base` and `_commit_id` are written
  not to raise, so this is unlikely. The fix is to move the `verify_pin` block, and the
  `rmtree`, inside `with rows_on:`, before the row loop. The "after the tree is built,
  before any row runs" ordering stays the same. (Rubric: Locks and shared worktrees.)
- `template/src/pdca_harness/driver.py:235-248`: `driver.settle` parses
  `check-gates.json` up to four times. That is `gates.unsettled` at `:235`, `:236` and
  `:248`, `snapshot_mismatch` at `:237`, and `run_settled`'s own read at
  `gates.py:287`. It also hashes `patch.diff` twice, because `run_settled` repeats the
  mismatch check at `gates.py:293`. The pre-flight at `cli.py:589` adds two more reads.
  This is the same pattern iteration 5's fix 6 removed from `settle_blockers`, now on the
  settle path. The cost is negligible (small JSON, one hash per call) and it is off the
  hot path, so it is only a tidy-up: let `run_settled` own the mismatch check, and have
  `settle` read the record once. It is not a correctness issue: `run_settled` re-checks
  under its own identity guard, so the extra reads carry no time-of-check/time-of-use
  risk.

The rubric's other recurring defect classes came out clean:

- **Partial state:** `_finalize` writes each file to a temp sibling and renames it with
  `os.replace`, JSON last. The marker is removed only after re-assembly.
- **Persistence order:** the pin records the commit `rebuild_for_gate` actually built on
  (`worktree.py` `record["base"] = base`), not a ref read earlier.
- **Fail closed:** an unreadable pin, a snapshot that no longer matches the recorded
  bytes, or a lane that cannot be rebuilt gives the gating `worktree-mismatch` red and
  turns the owed rows `unverifiable`. A `rounds` value that cannot be read runs every
  round and warns on every `run_gates` call.
- **Stale state:** `cli._settle_backstop` and the wave re-read the files before deciding.
- **Locks:** `pdca run` takes the drive claim without waiting before settling, and
  settles nothing when it is refused.
- **Tests that can fail:** C4 shows all 24 tests red pre-fix and green post-fix.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm that no closed or rejected work on the affected gate and worktree paths already addresses #1040 — the brief records a merged-history path search, but the closed-work evidence is by title and neighbouring PR IDs, and the disposable target has no upstream history to check (`brief.md:200`, `brief.md:205`).
- [ ] C5 Causal adequacy — Keep acceptance blocked when a surviving snapshot has lost its ledger pin, including after a manual rerun — in a real-Git probe, an unreadable ledger and a changed patch initially blocked accept, but a red `pdca gates` rewrote the ledger without its pin and `signoff --accept --no-publish` then reached `COMPLETE` on the stale SUMMARY (`template/src/pdca_harness/gates.py:230`, `template/src/pdca_harness/gates.py:235`, `template/src/pdca_harness/gates.py:419`, `template/src/pdca_harness/cli.py:1584`).
- [ ] T5 Judgment — Make the real-Git test verify the files Pass B gates actually read — forcing its lane to rebuild with an empty patch still left all 24 regressions green because the main lane test checks HEAD and verifier base IDs, not patched contents (`template/tests/test_settled_rounds.py:673`, `template/tests/test_settled_rounds.py:687`, `template/src/pdca_harness/gates.py:311`).
- [ ] Validation — fitness-to-purpose — Decide whether the time saved on the intended slow gates is worth handing off a final matrix whose settled verdicts were not seen by the reviewer — the offline tests establish scheduling, not that operating tradeoff (`template/tests/test_settled_rounds.py:256`, `docs/05-check.md:641`).
- [ ] **(P2) A `pdca gates` re-run clears the `pending` refusal without re-assembling SUMMARY, so a gating settled `fail` reaches COMPLETE on a SUMMARY that still says the row is `pending`.** `S/gates.py:214-239`: a non-deferring `run_gates` runs every row, the settled ones included, and writes a record with no `pending` row. It keeps the old pin, and its digest too while the bytes are unchanged (`:235`). It never writes `check-settle.inprogress`. So `unsettled()` (`S/gates.py:374`) turns False, and the `pdca run` backstop (`S/cli.py:589`) neither settles nor re-assembles. `settle_blockers` (`S/gates.py:410`) then finds nothing.
- [ ] **(P3) The shipped process doc's result vocabulary does not list the new value.** `template/PCDA/quality-cycle/04-validation-tooling.md:115` still says a row's `result` "is one of `pass` / `fail` / `unverifiable` / `deferred` / `none`". This diff adds `pending` (`S/gates.py` `PENDING`), which `check-gates.json`, `check-gates.md` and SUMMARY all render. The rubric's MUST "Template and rendered output stay in step" applies. The instance-facing doc should name `pending` and say how it rolls up (a gating `pending` row counts as `unverifiable`) and that it refuses accept. That doc already spells out the same thing for `deferred`.
- [ ] C1 Spec — Confirm no upstream equivalent makes this slice redundant — the brief records merged and closed work searched by affected path, but the one-commit target cannot corroborate that history and the proposed base-pinning work overlaps this surface (brief.md:67, docs/design/adr/0023-pinned-base-per-bundle.md:43).
- [ ] C1 Spec — Confirm no overlapping upstream solution or rejected precedent changes the scope — the brief records merged-history and closed-unmerged searches by core affected paths, and the supplied base lacks settled scheduling, but its one-commit snapshot cannot independently verify the historical search or the additional touched paths (brief.md:67–74, template/src/pdca_harness/gates.py:241).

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
- Iteration delta (if iterating): Rejected at sign-off (round 6): the design (pin, not detect) and scope stay; round-5 fixes 1 and 3-6 are confirmed in place by code review — do not reopen them, the scope, or legs that already pass. Round-5 fix #2 is only partly closed. Targeted fixes only: 1. P2 (adversary, reproduced) — a non-deferring `pdca gates` that replaces a record holding `pending` rows must not clear the refusal: write SETTLE_MARKER (or equivalent) so unsettled() stays true, the wave filter (flow.py:4232) and the `pdca run` backstop (cli.py:589) re-assemble SUMMARY before hand-over, and accept stays refused until they do. Add a leg: ^C before driver.settle, then `pdca gates`, tick all §6, accept → must NOT reach COMPLETE; after `pdca run`, SUMMARY shows the settled verdict. 2. C5 (reviewer, real git) — same class: when the ledger is unreadable / has lost its pin and patch.diff changed, a red `pdca gates` must not rewrite the ledger pin-less and let `signoff --accept --no-publish` reach COMPLETE on the stale SUMMARY (gates.py:230/:235/:419, cli.py:1584). Keep accept blocked while a check-settle.patch snapshot survives without a matching pin. Add a leg. 3. Docs must match behaviour: docs/05-check.md:637-638 and docs/08-command-reference.md:286-288 ("pdca gates cannot clear a refusal") must be true after fixes 1-2 (or be narrowed). Add `pending` to the result vocabulary in template/PCDA/quality-cycle/04-validation-tooling.md:115 (roll-up: gating pending = unverifiable; refuses accept), as it does for `deferred`. 4. T5 test gap — leg (h) must assert the patched *contents* the Pass B row reads in its lane (not just HEAD / base ids), so building the lane with an empty patch goes red (test_settled_rounds.py:673/:687, gates.py:311). Optional P3 (code review): move the verify_pin block and rmtree inside `with rows_on:` (gates.py:643-652); have driver.settle read check-gates.json once. If this class reopens again next round, it goes to iterate-plan to split the manual-rerun / ledger-recovery handling out.
- By / date: Eduard Ralph / 2026-12-11

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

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

Review issue #1040’s opt-in settled Check rows and the requirement that both passes attest the same patch before sign-off.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art in closed or rejected work by affected path — the brief records a merged-history path search, a closed title search and a list of neighbours, but the one-commit target cannot corroborate closed diffs (`brief.md:200`). The Check contract itself is falsifiable (`brief.md:19`). |
| C2 Reproduction (red pre-fix) | PASS | With the tracked patch stashed and the new test retained, the slow row ran on all three rounds instead of only the final round. The red leg ran 21 tests and failed on assertions, not imports (`template/tests/test_settled_rounds.py:256`, `gate-logs/C4-verify.log:81`). |
| C3 Change | PASS | The change stays in the approved Check scheduling, resume and accept scope. Deferral is opt-in and limited to auto-iterating waves, with no shipped row opting in (`template/src/pdca_harness/flow.py:4187`, `template/pdca.toml.jinja:1151`). |
| C4 Verification (red→green) | PASS | After restoring the tracked patch, all 21 tests passed locally, including the real-Git base-advance case. The frozen verifier independently records red and green for the same suite (`template/tests/test_settled_rounds.py:595`, `gate-logs/C4-verify.log:344`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require both passes to attest identical patch bytes even when a temporary edit is restored — in a real-Git run, Pass A passed on the pinned bytes and the Pass B verifier passed after applying different live bytes, yet accept had no blockers (`template/src/pdca_harness/gates.py:879`, `template/src/pdca_harness/gates.py:373`). |
| T1 Structure | PASS | Wave scheduling and recovery stay deterministic. The lane lock covers the gate operation, and an interrupted ledger write preserves the previous whole JSON for resume (`template/src/pdca_harness/worktree.py:1555`, `template/src/pdca_harness/gates.py:1298`). |
| T2 Shape | PASS | Local lint, 76-page site render and link audit, relative-link and ADR checks passed. Both frozen docs gates agree on lint and render, and the shipped configuration documents the option (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`, `template/pdca.toml.jinja:1151`). |
| T3 Runtime | PASS | The frozen run passed 52 root tests including Copier update compatibility and the 3,931-test driver suite with four skips. Locally, the installed `bwrap` failed identically on the base and patched tree, and the disposable target has no release tags for update compatibility (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:3868`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:248`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The contribution gate runs the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve the accept refusal across a diagnostic rerun — after a patch change, `pdca gates` exited 1, erased the settled pin and left the old SUMMARY intact. The same wave accept went from blocked to COMPLETE despite the red gate ledger (`template/src/pdca_harness/cli.py:1243`, `template/src/pdca_harness/gates.py:247`, `template/src/pdca_harness/flow.py:205`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide where the avoided repeat gate cost warrants opt-in — advisory review precedes the final rows, checkout contents are not pinned without isolation, and instance verifiers must accept commit IDs (`docs/05-check.md:604`, `docs/05-check.md:610`, `docs/05-check.md:622`). |

The production-path scan confirmed the test imports `pdca_harness` (`gate-logs/C5-prod-path.log:10`). The local run loaded those imports from the disposable target (`template/tests/test_settled_rounds.py:40`). No external dependency is declared for the feature (`brief.md:81`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_1040 / settled-round-gate-rows (iteration 5)

**Overall: I could not refute the fix.** I found no input that makes production attest the wrong tree or bytes, or that lets accept through over a `pending` row, the marker, or a snapshot mismatch. What remains is one gap in the tests, one design point for the human, and two notes on the evidence.

**Red→green re-run at `$PDCA_TARGET`.** I copied `template/` into scratch so the target was never written. Green: 21/21 OK. Red: I replaced the 11 production modules with `HEAD` (`ff0cedb`) and kept the new test. It loads, and 21 checks fail, legs and sub-tests counted, the same as `gate-logs/C4-verify.log`. The legs reach production through `flow._drive_wave`, `cli._run`, `driver.run_issue`, `gates._finalize` and `flow.accept_blockers`, not through a copy.

**Mutation probes.** I made 22 one-line mutants of the production hunks. 15 made the suite fail. These include:
- dropping the post-Pass-B re-decision (`flow.py:4224`), last round's P3;
- dropping the hash check on the snapshot (`gates.py:335`), last round's P2;
- dropping the claim, the sign-off-queue filter, the retry guard, the marker, the post-run discard and the digest nulling;
- ignoring `base_commit` in `worktree.py:1001`, and sending Pass B to the primary checkout.

**What I tried and could not break:**
- a base that moves in the middle of Pass A (the lane base comes from `rebuild_for_gate`, and both branches set `base` before `record["base"]`, `worktree.py:1009/1026/1070`);
- a snapshot tampered with on its own;
- `patch.diff` changing during Pass A or Pass B;
- a run that dies mid-write (`gates.py` `_finalize` writes temp file + `os.replace`, JSON last), after the splice, or after Pass B raised;
- a `pdca run` racing a live claim, and the claim checked before it is taken (`driver.settle` re-reads state);
- the auto-iterate decision with `apply_now=False` (it records §9, so the bundle leaves AWAITING_SIGNOFF before the settle step: no Pass B on a round being rebuilt);
- whether the de-duplicated `accept_blockers` list can be cleared by ticking §6 (it can't: a ticked row comes back as a bare blocker; a probe showed §6 and the blockers matching);
- the flag leaking out of `_build_all` (`try/finally`, guarded by leg (e)'s wave in the same process);
- whether `worktree._target` depends on `cfg.worktree` (it doesn't, so with isolation off the verifier pin still resolves);
- something else in the harness rewriting `patch.diff` after Check (only the stub Do writes it).

## Findings

- NEEDS-HUMAN [impl] — **(P3) Nothing tests that Pass A's every-round verifier gets the pinned commit.** The production code does it (`template/src/pdca_harness/gates.py:678`, `:708`), and the brief requires it "in Pass A and in Pass B" (brief Cases, Verifier base). `docs/05-check.md:605` states it too: "the every-round C4 row included". But the mutant `base_pin=verify_pin` → `base_pin=None` at `gates.py:708` passes all 21 tests. Leg (h)'s only every-round row declares `"verifies_base": False` (`template/tests/test_settled_rounds.py:614`).
  - **Concrete case:** leg (h)'s setup, plus an every-round `C4` verifier row that runs after the base moved. On green it records `63b9488…` (the pinned commit). On the mutant it records `origin/main`, which now points at the advanced commit, so it disagrees with the lane and with the settled verifier. The suite stays green either way.
  - **Fix:** let leg (h)'s gating row also receive the ladder, and assert that the value it records is the `before` commit id.

- NEEDS-HUMAN [human] — **(P3, design) Rows are deferred even on a round that auto-iterate can no longer rebuild.** `flow.py:4190` sets `cfg.defer_settled_rows = cfg.auto_iterate` for the whole wave. It does not look at each bundle's remaining budget (`autoiterate.count(d) < cfg.max_auto_iters`).
  - **Concrete case:** probe with `auto_iterate = True`, `max_auto_iters = 0`. The round still defers (`check-settle.patch` is written), the reviewer is shown `T2-slow` as `pending`, and the row then runs once in serial Pass B.
  - **Cost:** nothing is saved. The row leaves the parallel lanes for the serial post-pass, and the review becomes blind to its result for no reason. The same holds on the final round of any bundle whose budget is spent.
  - **Why this is for the human:** the patch follows the brief's "Who defers" exactly. But the brief's Impact line "still strictly less than paying on every round" (brief:255) is false for wall-clock time in a wide wave on those rounds. Deferring per bundle only while budget remains would change the brief's scope, so a human should decide.

- **(Note on the evidence, no action.)** The C4 red count overstates what each leg proves on its own. Legs (d), (d′ owed rows), (i1), (i3) and (i4) go red pre-fix at the `_interrupted` helper's precondition (`test_settled_rounds.py:205`, state `BUILT`), not at their own assertion. The module docstring (`:20-22`) says each leg "goes red on its own assertion". The mutation probes make up for this: the claim mutant fails (i3), the queue-filter mutant fails (i4), the `accept_blockers` mutant fails (d), and the marker mutant fails (i1)/(i2). So each leg's own assertion is live.

- **(Note, brief Cases with no test, outside the legs.)** Each of these mutants also passes the suite:
  - `confirm=True` → `False` in Pass B (`gates.py:367`);
  - dropping the `target` skip in Pass B (`gates.py:361`);
  - dropping the "row no longer configured" branch (`gates.py:355`). This turns that case into an uncaught `IndexError` out of `driver.settle`/`cli._run`.

  The production code handles all three correctly. The brief says to keep the tests to legs (a)–(j), so I don't raise these as findings.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1040 / settled-round-gate-rows

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Line numbers refer to the patched target at `$PDCA_TARGET`. This review is advisory and does not gate.

**Summary.** I found no P1 or P2 correctness defect.

These paths hold up when traced against the code:
- **Pass A pin.** `_run_checks` writes the snapshot before `for_gate` and unlinks it on `WorktreeError`. It resolves `verify_pin` after the tree is built.
- **Base commit.** `rebuild_for_gate` records the commit it actually reset to on both the warm and the create branch, and the create branch skips the fetch for a pinned commit.
- **Pass B splice.** `run_settled` writes once, through `_assemble_matrix`, and keeps the pin. `_finalize` now writes through a temp file and `os.replace`.
- **Idempotent settle.** The order in `driver.settle` is marker, then run, then splice, then re-assemble, then unlink. Each step can be repeated.
- **Claim-guarded backstop.** `cli._settle_backstop` takes the drive claim and `driver.settle` re-reads the state under it.
- **Wave.** The settle step sits outside `if cfg.auto_iterate:`. The `settle_failed` set and the `unsettled` filter keep an unsettled bundle out of sign-off.
- **Accept dedup.** The dedup in `accept_blockers` normalises text the same way `signoff.ensure_needs_human_item` does, and `_needs_human_block` renders plain `- [ ] <text>`, so pending rows are not added to §6 twice.
- **No lost runtime flag.** Nothing copies `Config` (`dataclasses.replace` and `copy` are not used on it), so `defer_settled_rows` reaches every lane thread of `_build_all`.

The remaining items are low-severity.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/gates.py:344` with `:356` and `:385`: Pass B now catches `OSError` and `ValueError` as well as `WorktreeError`. It then reads the reason as `str(broken).splitlines()[0]` at `:356`, and again in `_mismatch_row` (`gates.py:751`) through `:385`. Neither call is inside a `try`. If the exception's message is empty (`OSError()`, a bare `ValueError()`), this raises `IndexError` after the lane hold is closed.
  - **Effect:** the marker stays, the rows stay `pending`, and every `pdca run <id>` hits the same error. That breaks the brief's rule that "every pending id is resolved, so the backstop never loops".
  - **Likelihood:** low. Python's I/O errors carry a `strerror`.
  - **Fix:** read the reason defensively, e.g. `(str(e).splitlines() or [type(e).__name__])[0]`, in one place used by both sites.
- `template/src/pdca_harness/gates.py:364-372` copies per-row logic from `gates.py:703-708` and `:738-740`. That logic is the `_run_one(...)` kwargs (runner, `worktree_path`, `default_timeout`, `log_dir`, `confirm`, `base_pin`) and the overflow-teardown + `hold.close()` lifecycle.
  - **Risk:** a kwarg or teardown step added to `_run_checks` later would silently not apply in Pass B, and Pass B is the run that reaches the human.
  - **Possible simplification:** a small shared `_run_row(chk, cfg, bundle, wt, log_dir, base_pin)` helper. This is a P3 reuse note and does not block.
- Efficiency nit, `template/src/pdca_harness/gates.py` `settle_blockers` / `pending_rows` / `snapshot_mismatch`: one `settle_blockers(d)` call parses `check-gates.json` up to three times and hashes `patch.diff` more than once.
  - **Callers:** the wave sign-off filter, `accept_blockers` and the `pdca run` backstop.
  - **Cost:** negligible at bundle sizes.
  - **Possible fix:** pass `rec` down from the top-level read. Not worth a round on its own.

Checked against the rubric with no finding:
- template and rendered output stay in step: `rounds` is documented in `template/pdca.toml.jinja`, `docs/09`, `10-adapting.md` and `run-verify.sh`;
- fail-closed guards: an unreadable record, a missing or altered snapshot, or an unreadable pin each refuse or turn red;
- partial state on failure: one splice write, plus the marker;
- stale state: wave and backstop decisions re-read the files;
- lane locks: Pass B takes the lane lock through `for_gate(hold=…)`.

I also confirmed the new test file now pins the post-Pass-B re-decision that iteration-v4 flagged as untestable: `template/tests/test_settled_rounds.py:260-272` uses a gating settled row that fails once.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior art in closed or rejected work by affected path — the brief records a merged-history path search, a closed title search and a list of neighbours, but the one-commit target cannot corroborate closed diffs (`brief.md:200`). The Check contract itself is falsifiable (`brief.md:19`).
- [ ] C5 Causal adequacy — Require both passes to attest identical patch bytes even when a temporary edit is restored — in a real-Git run, Pass A passed on the pinned bytes and the Pass B verifier passed after applying different live bytes, yet accept had no blockers (`template/src/pdca_harness/gates.py:879`, `template/src/pdca_harness/gates.py:373`).
- [ ] T5 Judgment — Preserve the accept refusal across a diagnostic rerun — after a patch change, `pdca gates` exited 1, erased the settled pin and left the old SUMMARY intact. The same wave accept went from blocked to COMPLETE despite the red gate ledger (`template/src/pdca_harness/cli.py:1243`, `template/src/pdca_harness/gates.py:247`, `template/src/pdca_harness/flow.py:205`).
- [ ] Validation — fitness-to-purpose — Decide where the avoided repeat gate cost warrants opt-in — advisory review precedes the final rows, checkout contents are not pinned without isolation, and instance verifiers must accept commit IDs (`docs/05-check.md:604`, `docs/05-check.md:610`, `docs/05-check.md:622`).
- [ ] **(P3) Nothing tests that Pass A's every-round verifier gets the pinned commit.** The production code does it (`template/src/pdca_harness/gates.py:678`, `:708`), and the brief requires it "in Pass A and in Pass B" (brief Cases, Verifier base). `docs/05-check.md:605` states it too: "the every-round C4 row included". But the mutant `base_pin=verify_pin` → `base_pin=None` at `gates.py:708` passes all 21 tests. Leg (h)'s only every-round row declares `"verifies_base": False` (`template/tests/test_settled_rounds.py:614`).
- [ ] **(P3, design) Rows are deferred even on a round that auto-iterate can no longer rebuild.** `flow.py:4190` sets `cfg.defer_settled_rows = cfg.auto_iterate` for the whole wave. It does not look at each bundle's remaining budget (`autoiterate.count(d) < cfg.max_auto_iters`).
- [ ] `template/src/pdca_harness/gates.py:344` with `:356` and `:385`: Pass B now catches `OSError` and `ValueError` as well as `WorktreeError`. It then reads the reason as `str(broken).splitlines()[0]` at `:356`, and again in `_mismatch_row` (`gates.py:751`) through `:385`. Neither call is inside a `try`. If the exception's message is empty (`OSError()`, a bare `ValueError()`), this raises `IndexError` after the lane hold is closed.
- [x] **No patched tree (isolation off, or a target that can't be resolved) is a cell the brief doesn't cover, and the legs depend on it.**
- [x] **A bundle whose §9 is already set before Pass B is not covered, and it gets past the "unwaivable" refusal.**
- [x] **Snapshot mismatch with no `pending` row and no marker has no §6 item, no remedy, and no backstop.**
- [x] **Resuming leftover `pending` rows or a marker when `cfg.auto_iterate` is now off is not covered.**
- [x] **The "one pinned tree" promise does not hold for the base-resetting verifier row, and that is the row the owner wants settled.** The brief says Pass B "rebuilds from the recorded commit … They attest one tree by construction" and that "Pass B … never re-reads the ref" (Cases, Pass B uses the pin). But the `verifies_base` row (by default any `tier == "C4"` row, `S/gates.py:486-508`) is handed a **symbolic** ref, not a commit: `PDCA_BRIEF_BASE = f"{cfg.base_remote}/{base}"` / `PDCA_VERIFY_BASE = origin/<stack>` / `PDCA_BASE` (`S/gates.py:568-581`). `engine/scripts/run-verify.sh:14-37` resets `$PDCA_WORKTREE` to that ref itself before it applies the patch. So a settled C4-verify row in Pass B re-resolves whatever the ref points to *now*. That is exactly the base move the pin claims to neutralise, hours after Pass A. Owner comment 2 names the gating correctness row as the motivating case ("without it #1042 saves nothing, because the full correctness row is gating"). Leg (h) cannot catch this, because it only records `rev-parse HEAD` of `$PDCA_WORKTREE` before any row-level reset. The brief should either (a) export the pinned commit to verifier rows in a deferring round (Pass A and Pass B), with a leg asserting the env value, or (b) state that the pin does not cover `verifies_base` rows and drop "attest one tree by construction" from the Goal, (h) and the docs.
- [x] **Half the driver work goes into a path the CLI never takes.** `flow.flow` is documented as "**Not a CLI route** (issue #468) … the single-bundle library driver (used by the offline slices)" (`S/flow.py:861-867`). Its only callers are tests (`test_flow_slice.py`, `test_sweep.py`, `test_signoff_orphan.py`); `pdca flow <id>` goes through `flow_ids` → `_drive_wave` (`S/cli.py:672`). Even so, the brief adds deferral around `_apply_decision → driver.run_issue` (`S/flow.py:253`, reached with `apply_now=True` only from `flow.flow`), a second Pass B + re-decision site after `S/flow.py:892`, and the dedicated leg (a′). That is a second driver implementation of the feature, which is the divergence #468 removed ("a second copy here … is precisely the divergence #468 removed", `S/flow.py:872-874`). If `flow.flow` simply never defers, it runs settled rows every round, which is safe and costs only offline tests. Recommend cutting the single-loop Pass B and leg (a′), and having (e′)-style coverage assert that `flow.flow` never defers. If the planner keeps it, the brief should say why a non-CLI path needs it.
- [x] **In the wave, a Pass B that raises still hands the bundle to the human, against "not handed over until Pass B finishes".** The brief puts wave Pass B "inside the per-bundle `_isolate(...)`" and before `queue.awaiting_signoff` is read (`S/flow.py:4185`). `_isolate` swallows the error, and the bundle stays at AWAITING_SIGNOFF with `pending` rows and the marker. The next statement then lists it in `pending` and passes it to `run_signoff_batch`. Accept is refused, but the human's session is spent on a bundle with a non-final SUMMARY. The brief claims "neither driver opens a sign-off session first", and owner comment 2 says "Assembly must refuse to hand over a SUMMARY that still holds a `pending` row". The brief should say whether an unsettled bundle is filtered out of the sign-off queue, and how the stuck-wave check (`S/flow.py:4187-4200`) then treats it so the wave neither spins nor strands it. It should also add a leg: Pass B raises → no sign-off session for that bundle.
- [x] **On the lane-create and fetch path, a deferring round builds a different tree than today, and the brief does not say so.** When the lane is missing, `rebuild_for_gate` fetches `cfg.base_remote` *before* it resolves `base_ref` (`S/worktree.py:1006-1011`). The brief has Pass A resolve the commit "before the tree is built" and pass it in, which on this branch lands before that fetch. Unless the order is specified, a deferring Pass A gates against the pre-fetch base while every non-deferring round gates against the post-fetch one. The brief should state where the pin is taken: after the create-branch fetch, i.e. the same commit `rebuild_for_gate` would have used. Then the pinned Pass A tree equals today's Pass A tree. A non-deferring Pass A takes today's path byte-for-byte (Cases), so the difference shows only on deferring rounds and would be invisible to the guard legs.
- [x] **The criterion is verifiable, but the Do surface is large for a bundle whose size backstop already fired.** The success legs are concrete, with red→green counts, and the red-leg import constraint correctly addresses `run-verify.sh` exit 77. However, the slice still spans 10 files (Difficulty), and it bundles three separable mechanisms: (i) the row key + Pass A/B scheduling + `pending`; (ii) the within-round tree pin through `for_gate` / `rebuild_for_gate` / `_overflow_create`; (iii) the `cli._run` claim-guarded backstop. iteration-v3's 155 KB patch tripped the size backstop. The human confirmed "no split" at re-plan (Open questions), so this is for sign-off awareness only. If the first two findings are accepted, (ii) shrinks or gains an env-export leg, and the single-loop half of (i) goes away. That is the cheapest available size reduction.
- [ ] C1 Spec — Confirm no upstream equivalent makes this slice redundant — the brief records merged and closed work searched by affected path, but the one-commit target cannot corroborate that history and the proposed base-pinning work overlaps this surface (brief.md:67, docs/design/adr/0023-pinned-base-per-bundle.md:43).
- [x] `template/src/pdca_harness/flow.py:848-849`: `_settle_round` ignores whether `driver.settle` finished and always calls `_maybe_auto_iterate` again. On the "held" outcome (`template/src/pdca_harness/driver.py:357-363`, SUMMARY.md edited while the rows ran), a settled gating `fail` is an IMPL item. Auto-iterate then records `iterate-do` into the SUMMARY the human just edited, and the rebuild archives it. The hold was meant to protect that SUMMARY ("only an explicit `pdca run` re-assembles"). This follows the brief's step order literally (§4: "re-check … hold; call `_maybe_auto_iterate` once more"). Still, someone should decide whether a held round should skip the re-decision (`if not driver.settle(d, cfg): return False`).
- [x] `template/src/pdca_harness/flow.py:4246-4253` together with `template/src/pdca_harness/driver.py:255-265`: the wave's decision point uses `held_too=False`. So a bundle whose Pass B held, or whose `check-gates.json` is unreadable (`settle` returns False at `driver.py:325-328`), stays in `queue.awaiting_signoff`. It is offered a sign-off session on every pass, and `accept_blockers` refuses every accept until `pdca run` is run outside the wave. That is fail-closed and correct. But each pass spends an interactive session that cannot succeed, which is the kind of "§6 that fires every cycle" this repo avoids. Consider leaving such bundles out of `pending` the way `_parked` does, or warning once.
- [x] **Pass B cannot produce a fresh row for a pending id, and the splice rule is unsaid.** Design §4 says "run **only** the pending rule ids … splice the fresh rows over the `pending` rows", keyed by rule id. Three real states break that key:
- [x] **Interruption *during* the Pass B row run is unsaid.** Cases → Interruption covers only "between Pass A and Pass B" and "inside Pass B, **after its rows ran** but before re-review/assembly finished". The third state is a death while the settled rows are still running, which is the likeliest one, since those rows are the 2 h ones. The marker is present and `check-gates.json` still holds `pending`, or a partial splice if the splice is per row. The stated resume ("skips the paid gates, re-reviews only if `check-review.md` predates `check-gates.json`") would skip rows that never ran. Say that resume re-runs any row still `pending` under the marker, and whether the splice is all-or-nothing.
- [x] **What the human does during the hand-over window is unsaid.**
- [x] **Pass B row semantics that Pass A has but the brief does not carry over:**
- [x] **Criterion (a) cannot catch a design that defers only on the first Check of a flow.** The brief's test uses 2 rounds: the gating row fails, then passes. Round 1's Check runs inside `driver.run_issue` at `S/flow.py:888`. Round 2's Check does not. `_maybe_auto_iterate(..., apply_now=True)` goes through `_apply_decision`, which calls `driver.run_issue(d, cfg)` at `S/flow.py:253` ("COMPLETE | ITERATE_* → re-loop"). That call archives, rebuilds **and re-Checks** the bundle. The next `run_issue` at `:888` then returns AWAITING_SIGNOFF at once. Suppose Do sets the "deferring" flag only around `:888`. Then round 1 defers, and round 2 runs the settled row through `:253` non-deferring, or through the §5 `run_issue` backstop. The count is 1 and (a)–(c) pass. But a 3-round loop (fail, fail, pass) would run the settled row twice, which is the defect the issue exists to fix. Add a leg with ≥3 rounds that asserts count == 1. Also state in Design §3 that the flag must cover the `_apply_decision` → `run_issue` path (`S/flow.py:253`), which is not one of the "two call sites" the brief names.
- [x] **Leg (e) is a guard only if it runs with `cfg.auto_iterate = True`, and the brief does not say so.** `cfg.auto_iterate` is not only the `--auto-iterate` CLI flag. It is also read from `[driver].auto_iterate` and from `PDCA_AUTO_ITERATE` (`S/config.py:760-762`). The simplest Do keys deferral on `cfg.auto_iterate`. That passes (a)–(d). It also passes (e) if (e) leaves the default `False`. Yet it makes plain `pdca run` (`S/cli.py:555`) defer on every instance that has `auto_iterate = true` in `pdca.toml`, which Design §3 forbids. Leg (e) must call `driver.run_issue` with `cfg.auto_iterate = True` and assert that no `pending` row is left and that the settled counter equals 1. Only then does it separate the two designs.
- [x] **The Goal promises an invariant that the Cases deliberately break, and the owner's wording is stronger than the plan.** The owner's comment says: "**no bundle is handed to the human without every gating row having run on that exact patch** … Assembly must refuse to hand over a SUMMARY that still holds a `pending` row." The brief's Goal repeats this ("No bundle reaches the human (AWAITING_SIGNOFF offered to sign-off) unless every row … has run"). But Cases › Interruption explicitly leaves the bundle "at AWAITING_SIGNOFF with `pending` rows". That bundle is visible to `pdca signoff` and the queue, and is guarded only by a §6 `- [ ]` item. C6 honours ticks: `accept_blockers` → `signoff.open_needs_human` (`S/flow.py:257-280`), "as C6 honours every other tick". So a human can tick the "NEVER RAN" box and accept a patch whose **gating** row never ran. That is exactly the outcome the owner's invariant rules out. Either make assembly refuse, or have accept refuse a `pending` row whether or not it is ticked. Otherwise reword the Goal and the Supersedes note so the human signs off on the weaker guarantee knowingly. Leg (d) currently tests only the weaker guarantee.
- [x] **A large part of the scope has no red leg at all.** Leg (d) covers the §6 item alone. These items in the "In" scope have no test leg:
- [x] **Scope is two logical changes.** The prototype itself landed as two commits: `4db16d5` (settled rows) and `ec32849` ("settle: resumable Pass B"). The brief folds the second one in, along with a new `run_issue` backstop that makes `pdca run` on an AWAITING_SIGNOFF bundle run paid gates and a reviewer leaf. Today `run_issue` returns immediately at a halted state (`S/driver.py:187-204`). The brief rates the change "Difficulty: high" across 8 modules and 2 docs. Consider splitting it: (1) the `rounds` key, Pass A/Pass B in the flow, `pending` with §6 and `overall`; (2) the resume marker and the `run_issue` backstop. (2) would stack on (1). Until (2) lands, (1)'s fail-closed §6 item is the safety net.
- [x] **The red-leg citation points at a branch that does not exist.** The brief cites "`engine/scripts/run-verify.sh`, the `LOAD_FAILED` branch". In the target the script is `template/engine/scripts/run-verify.sh`, and it contains no `LOAD_FAILED` token. The import-failure → `PDCA-UNVERIFIABLE (77)` behaviour does exist (`template/engine/scripts/run-verify.sh:52-83`), so the constraint stands. Fix the citation so Do and the reviewer can check it.
- [x] **Ignored context: on Pass A, the reviewer leaf reads a matrix that contains `pending` rows.** Design §2 runs the reviewer unchanged on Pass A. The reviewer may file a finding about a row that "never ran" (for example a C5 mutants row) under a gate element. `_failed_gating_items` and the element-based classifier turn gate-element findings into IMPL (`S/assemble.py:777-797`). An IMPL finding triggers an auto-iterate rebuild on every round. That is a self-sustaining loop that spends the budget and never reaches Pass B. The brief does not say whether the reviewer prompt or `render_md` must tell the reviewer that `pending` is expected and is not a finding. Add one line to Design §2, and ideally a stubbed-review leg.
- [ ] C1 Spec — Confirm no overlapping upstream solution or rejected precedent changes the scope — the brief records merged-history and closed-unmerged searches by core affected paths, and the supplied base lacks settled scheduling, but its one-commit snapshot cannot independently verify the historical search or the additional touched paths (brief.md:67–74, template/src/pdca_harness/gates.py:241).
- [x] **A real base change between Pass A and Pass B is treated as an IMPL rebuild, so it costs a full builder round.**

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
- Iteration delta (if iterating): Rejected at sign-off: the design (pin, not detect) is right and stays; the four [impl] gaps in the new "same bytes" guarantee must close before accept. Targeted fixes only — do not reopen the design, the scope, or the legs that already pass. 1. C5 — the Pass B verifier (and any row) must build from check-settle.patch, not re-read live patch.diff. A temporary edit to patch.diff during Pass B that is later restored must not let accept through (gates.py:879, :373). Add a leg: mutate patch.diff during Pass B, restore it, then assert accept is blocked or the verifier saw the snapshot bytes. 2. T5 — a manual `pdca gates` rerun must not erase the settled pin and so silently clear the snapshot-mismatch refusal. After a patch change plus a red `pdca gates`, the wave accept must stay blocked and must not reach COMPLETE on the stale SUMMARY (cli.py:1243, gates.py:247, flow.py:205). Either keep or carry the pin across a non-deferring rerun, or refuse accept when the ledger is newer than the SUMMARY or attests different bytes. Add a leg for it. 3. Test gap — leg (h): give the every-round gating row verifies_base and assert it receives the pinned commit (the `before` id), so that the mutant base_pin=None at gates.py:708 goes red. 4. gates.py:356/:385 (_mismatch_row): read the exception reason defensively, e.g. (str(e).splitlines() or [type(e).__name__])[0], in one shared place, so an empty-message OSError/ValueError cannot raise IndexError and leave the marker stuck. 5. Reuse — the final-round (Pass B) runner in gates.py:364-372 duplicates the per-row run of _run_checks (gates.py:703-708, :738-740): the _run_one kwargs and the overflow-teardown + hold.close() lifecycle. Pull this into one shared helper that both passes call, so a later change to Pass A cannot silently skip Pass B. Do it together with fix 1, which touches the same runner. 6. Efficiency — one settle_blockers(d) call parses check-gates.json up to three times and hashes patch.diff more than once (via pending_rows / snapshot_mismatch). Read the record once and pass it down. Not in scope this round: deferring only while auto-iterate budget remains. The human ruled at sign-off that the budget has no bearing on this issue; do not add it.
- By / date: Eduard Ralph / 2026-12-11

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

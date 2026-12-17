# Result — issue 1043 / check-leaves-concurrent

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: with `[driver] check_leaf_concurrency` set above 1 (or `0` / `"all"`), the Check beat's model leaves (the reviewer plus every selected `[[leaves.advisory]]` leaf) start together, and the beat ends when the slowest one finishes. The default `1` keeps today's sequential behaviour unchanged. `pdca doctor` warns when the concurrent leaves' memory caps, multiplied by `lanes`, exceed host RAM.
- Success criterion: the new module `template/tests/test_check_leaf_concurrency.py` passes in the offline driver suite and fails when the production change is reverted. It asserts all of the following.
  - **(a) Concurrency.** A BUILT bundle with the reviewer and ≥2 advisory leaves in `mode = "command"` (their sandboxed runners patched to block at one shared N-party rendezvous with a short timeout) passes `driver.advance(d, cfg)` with `check_leaf_concurrency = 0`. Every leaf reaches the rendezvous, so they overlapped. With `check_leaf_concurrency = 1`, the same setup runs the leaves one at a time, reviewer first, in today's order.
  - **(b) Width.** With width `k` and `n > k` leaves, no more than `k` are in flight at any moment. The width also collapses to 1 (one leaf in flight, today's order) at `check_leaf_concurrency = 0` in two cases: when `[leaves.reviewer] interactive = true`, and when two selected advisory specs resolve to the same leaf id (two identical `id`s, or two specs with no `id`, which both become `"advisory"`).
  - **(c) Same artifacts.** After a concurrent run, the bundle holds the same set of artifact paths (`check-review.md`, `check-advisory-<id>.md`, and any error logs) as a sequential run of the same setup.
  - **(d) Lane identity.** A leaf running on a worker thread sees the caller's `lane.current()` slot. Example: `advance` called under `lane.set_current(1)` records `1` inside every leaf, not `None`.
  - **(e) Cancellation.** When one leaf raises (or the run is interrupted), the siblings still in flight are cancelled and the original exception propagates out of `advance`. No sibling leaves a SETTLED error log (`state.leaf_ran_and_failed` is False for each). The next `advance` from CHECKED then re-runs exactly the unfinished leaves and no others. "Unfinished" means a leaf with neither its artifact nor a settled error log. **At least one sibling must run the real path**, not a fake that returns promptly: its patched `_run_advisory_sandboxed` calls the existing `leaves._invoke_leaf_resilient` with `LeafConfig(mode="command", family="generic", argv=["sh", "-c", "sleep 30"])` and `error_log=leaves.advisory_error_log(d, <id>)`. That path goes through the real retry loop and the real `progress.run_with_heartbeat`. `generic` is a stream-less family, so this also covers the non-sessionized spawn (see Cases → Leaf outcomes). A second sibling raises `RuntimeError` once the sleeper has spawned. The leg asserts four things: the sleeper did spawn; `advance` re-raises the `RuntimeError` within 5 s, not 30; the sleeper's process is gone; and its error log is absent or unsettled.
  - **(f) Output prefix.** When width > 1, each leaf's tee'd stderr lines and heartbeat lines start with `[<leaf-id>] `. Width 1 output is unchanged. The test checks this through `progress.run_with_heartbeat(["sh", "-c", "echo x >&2; sleep 1.5"], tee_stderr=True, interval=1, …)` with stderr captured. At width > 1 it asserts the tee'd line is exactly `[<leaf-id>] x` and the heartbeat line starts with `[<leaf-id>] `. At width 1 it asserts the captured tee'd output is exactly `x\n` and the heartbeat line has no `[` prefix.
  - **(g) Memory budget.** `doctor.run(cfg)` prints a WARN row naming `check_leaf_concurrency` when the per-lane sum of the concurrent leaves' caps, times `lanes`, exceeds host RAM. Use caps like `"1000T"` so the result does not depend on the host. It prints an OK row when the caps fit (`"1K"`). It prints a WARN when a leaf that would run concurrently has no cap, or has a cap the host cannot enforce. At width 1 it prints no `check_leaf_concurrency` row at all. To keep the test host-independent, patch the existing `leaves._resolve_memory_cap` seam: a non-empty argv stands for "enforceable", and `[]` for "this host cannot enforce it".
- Repo + branch target: eduralph/pdca-harness @ main (Milestone 0.61.1, the staged release of upstreamed wyrd-pdca harness changes, cut on `main`; INTEGRATION §1 and §2).
- Scope (one logical fix) / out of scope: in scope:
  - add `[driver] check_leaf_concurrency` (non-negative int, or the string `"all"` meaning `0` = every selected leaf at once; default `1`);
  - run the reviewer plus the selected advisory leaves through one runner that honours it, in the normal BUILT path (`driver.py:113-118`) and in the CHECKED resume (`driver.py:185-187`, `only_missing` semantics unchanged);
  - each leaf on a worker inherits the caller's lane slot, and runs in a copy of the caller's `contextvars` context (as `flow.py:1071-1074` does for lanes);
  - cancel the in-flight siblings when one raises or the run is interrupted;
  - at width > 1, run every pooled headless leaf's child in its own session (process group), so cancellation can kill it. This includes stream-less families (`generic`, `gemini`), which today are not sessionized (`progress.py:244`). At width 1, the sessionize rule is unchanged;
  - prefix each leaf's terminal lines with its id when width > 1;
  - add a `doctor` memory-budget row;
  - document the key, commented out, in `template/pdca.toml.jinja` near the memory docs. Follow the placement rule at `pdca.toml.jinja:278-284`: not adjacent to `lanes`.

  Out of scope:
  - concurrency between gates and leaves (gates still finish first; the reviewer reads `check-gates.json`);
  - Plan-beat advisory leaves (`run_plan_advisory_batch`);
  - the close and dependency-halt paths (no model leaves there);
  - changing any leaf's retry policy, sandbox, memory cap or artifact format;
  - enforcing the budget (`doctor` only warns);
  - this instance's own `pdca.toml` setting (an ordinary pdca-pdca PR after the release);
  - a `PDCA_…` environment override for the knob (unlike `lanes`/`PDCA_LANES`, there is none);
  - a run-wide Ctrl-C cancel across lane threads when `lanes > 1` (see Cases → Lanes). Today's lane behaviour is kept as it is.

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

Review of issue #1043, which adds opt-in Check-leaf concurrency, interruption recovery, and a `pdca doctor` memory budget while keeping the default serial.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm merged and closed/rejected work by affected path — the brief records searches for the core files, and the supplied base has one synthetic commit with no history to corroborate those searches or extend them to all changed paths (`brief.md:107`, `template/src/pdca_harness/leaves.py:7968`). |
| C2 Reproduction (red pre-fix) | PASS | With the tracked fix stashed and the added test retained, 19 tests ran with 23 failures, including the reviewer reaching the rendezvous alone and the sleeper never overlapping the raising leaf (`template/tests/test_check_leaf_concurrency.py:164`, `gate-logs/C4-verify.log:259`). |
| C3 Change | PASS | The patch stays within normal Check and CHECKED recovery, their subprocess support, the memory budget, and configuration documentation (`template/src/pdca_harness/driver.py:108`, `template/src/pdca_harness/driver.py:190`, `template/pdca.toml.jinja:342`). |
| C4 Verification (red→green) | PASS | Popping the stash restored the supplied patch and all 19 focused tests passed, including the real sleeper and unfinished-leaf resume case (`template/tests/test_check_leaf_concurrency.py:319`, `gate-logs/C4-verify.log:10`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make cancellation bounded through prompt I/O and process-group exit, and keep queued work and premature review claims out of interrupted rounds — independent probes reproduced all four gaps despite the production-import and red→green checks (`template/src/pdca_harness/progress.py:407`, `template/src/pdca_harness/progress.py:540`, `template/src/pdca_harness/leaves.py:9962`, `template/src/pdca_harness/leaves.py:10009`). |
| T1 Structure | PASS | The config reference, shipped driver template, and offline driver regression are present in their expected locations (`docs/09-configuration-reference.md:67`, `template/pdca.toml.jinja:342`, `template/tests/test_check_leaf_concurrency.py:164`). |
| T2 Shape | PASS | Independent lint and site render/link audit passed for 76 pages, along with both base-version docs checkers and the workflow's docs tests (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`, `.github/workflows/docs-check.yml:44`). |
| T3 Runtime | PASS | Frozen evidence shows 61 root tests green, including release update, and the 4,052-test driver suite green with five skips. Local reruns hit the same installed-bwrap trust failure reproduced on the base, and the synthetic target has no release tag for a local update rerun (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:3878`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the operator guidance match effective width and interrupt behavior — `doctor` emits a concurrency WARN for two serial fallbacks, and both config references promise Ctrl-C cancellation even on the multi-lane path (`template/src/pdca_harness/doctor.py:534`, `docs/09-configuration-reference.md:67`, `template/pdca.toml.jinja:335`, `template/src/pdca_harness/flow.py:1079`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide which widths and lane counts are worth enabling on the intended hosts — the real memory-cap probe returned no usable user scope here, so the enforceable-budget case rests on the test double (`template/src/pdca_harness/doctor.py:549`, `template/tests/test_check_leaf_concurrency.py:472`). |

- **P2 — Cancellation can block before the wait loop.** A real child that left stdin unread stayed alive and the worker remained blocked three seconds after cancellation during a prompt write. The worker returned only after the probe killed the child. `template/src/pdca_harness/progress.py:407`
- **P2 — A descendant can survive cancellation.** A TERM-ignoring grandchild inherited stderr while its leader exited on TERM. After four seconds the grandchild was still alive and the worker waited on the open pipe. Killing the descendant let the cancellation unwind. The bundled sleeper covers a group that terminates promptly. `template/src/pdca_harness/progress.py:484`, `template/src/pdca_harness/progress.py:543`, `template/tests/test_check_leaf_concurrency.py:43`
- **P2 — Interruption can change the review record.** With width two, holding the submitting thread between queueing and collecting futures let a queued stub write its artifact after the reviewer raised. On the serial interactive fallback at configured width zero, interrupting the reviewer produced a decorrelation file claiming same-vendor review with zero advisory calls. Configured width one produced no such file in the same probe. `template/src/pdca_harness/leaves.py:10009`, `template/src/pdca_harness/leaves.py:9962`, `template/src/pdca_harness/leaves.py:9831`
- **P2 — False memory warning at serial width.** With configured width zero, an interactive reviewer or two unconditional advisories sharing an ID each produced a WARN claiming three concurrent leaves. Both cases run serially and the additional WARN can make `doctor --strict` fail. `template/src/pdca_harness/leaves.py:9919`, `template/src/pdca_harness/doctor.py:561`, `template/src/pdca_harness/doctor.py:1210`

For deployment sign-off, run `systemd-run --user --scope -p MemoryMax=64M -- true` in the intended user session, then run `pdca doctor` with that instance's planned widths, lanes, and memory caps and check the reported total against available RAM.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1043 / check-leaves-concurrent

**Verdict:** I could not refute the fix or its red→green evidence. I found three gaps for the builder (one doctor/runtime mismatch, one untested cancel point, one doc overclaim) and two notes that need no action in this PR. Paths are relative to `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — **The doctor row ignores the runtime's collapse to width 1.** `template/src/pdca_harness/doctor.py:527-538` counts the command-mode reviewer and every command advisory. It never applies the two collapses the runner makes at `template/src/pdca_harness/leaves.py:9919-9928`: an interactive reviewer, and duplicate advisory ids. The brief (Cases → Doctor budget) says: "width 1 (the default, or collapsed to 1): **no row is printed**".
  - **Failing case, reproduced in a scratch copy:** set `check_leaf_concurrency = 0`, `[leaves.reviewer] mode="command", interactive=true`, two command advisories, and no `leaf_memory_max`. `_check_leaf_budget` returns `WARN "… runs 3 Check leaves at once, but reviewer (no memory_max); a …; b … — nothing bounds the concurrent total"`. At runtime the same config runs one leaf at a time. Two advisories with `id = "dup"` give `WARN "… runs 2 Check leaves at once …"` the same way.
  - **Impact:** `pdca doctor --strict` fails on a config that never fans out, and the row's text is false.
  - **How the reviewer may have been fooled:** `test_width_one_prints_no_row` (`template/tests/test_check_leaf_concurrency.py:501`) covers only a configured width of 1, not the collapsed cases.
  - **Fix:** mirror the interactive and duplicate-id collapses in `_check_leaf_budget`, and add a leg (g) case for each.
- NEEDS-HUMAN [impl] — **Two retry-loop cancel points have no test that fails without them.** They are the pre-attempt `progress.raise_if_cancelled` (`template/src/pdca_harness/leaves.py:1139`) and the backoff `cancel.wait(delay)` (`leaves.py:1185-1189`). I reverted both (deleted the check and restored a plain `time.sleep(delay)`), and all 19 tests in `test_check_leaf_concurrency` still pass. Leg (e) only cancels a leaf that is already inside `run_with_heartbeat`'s wait loop.
  - **Impact is bounded.** `run_with_heartbeat`'s check before it spawns (`progress.py:291`) still stops the next attempt, so the worst case is waiting out the backoff (4 s, then 8 s).
  - Still, the brief lists "in the transient-retry backoff … unwinds before its next attempt" as a case, and nothing guards it.
  - **Fix:** add a leg that patches `leaves._invoke` to raise a transient `LeafError` once, sets the cancel event during the backoff, and asserts:
    - the leaf unwinds well before the delay ends;
    - the error log is unsettled;
    - no second spawn happens.
- NEEDS-HUMAN [impl] — **The docs say Ctrl-C always cancels the pool, which is false when `lanes > 1`.** `docs/09-configuration-reference.md:67` and `template/pdca.toml.jinja:335` say "Ctrl-C or a leaf that raises cancels the rest" with no condition.
  - Under `lanes > 1`, the `KeyboardInterrupt` lands in the main thread's `t.join()` (`template/src/pdca_harness/flow.py:1079`), not in `_run_pooled`.
  - The lane's pool is not cancelled, and the process waits for every pooled leaf to finish. The brief (Cases → Lanes) deliberately keeps this behaviour, but the operator docs don't say so.
  - This is the same setup the doctor row multiplies by `lanes`, so operators who opt in are the ones misled.
  - **Fix:** qualify the sentence in both places ("with `lanes = 1`; under `lanes > 1` Ctrl-C lets the round's leaves finish").
- Note (P3, follow-up issue; no NEEDS-HUMAN) — **The retry note can't be attributed at width > 1.** `template/src/pdca_harness/leaves.py:1178-1181` names `workdir.name`, which is a random `pdca-review-*` / `pdca-advisory-*` temp directory, and the line has no `[<id>] ` prefix. At width > 1 an operator can't tell which leaf is retrying. Brief leg (f) limits prefixing to `run_with_heartbeat` lines, so this is within spec.
- Note (P3; no NEEDS-HUMAN) — **The driver's own memory now grows with the width, and doctor doesn't count it.** `_reviewer_repo` holds the whole `git archive` tar of the target in driver memory (`template/src/pdca_harness/leaves.py:7999`, `capture_output`). It does this once per leaf, at leaf start. At width N, N copies exist at once, outside every leaf's systemd scope and outside the doctor budget. This is negligible for small targets and real for a multi-GB tree.

## Refutation attempts that failed

- **The red→green proof reproduces.**
  - I copied the target to scratch and ran `PYTHONPATH=src python3 -m unittest tests.test_check_leaf_concurrency`: 19 OK.
  - With `config.py`, `doctor.py`, `driver.py`, `leaves.py` and `progress.py` reverted to HEAD (`a67a0a1` base), the run reports `FAILED (failures=23)`: assertion failures, not a load error. This matches `gate-logs/C4-verify.log`.
- **The test runs production code, not a copy.** Every leg drives the real `driver.advance` → `leaves.run_check_leaves` → `run_review` / `_run_advisory`. Only the `_run_*_sandboxed` seams are patched.
  - Leg (e)'s sleeper goes through the real `_invoke_leaf_resilient` → `_invoke` → `run_with_heartbeat`.
  - Mutations I reasoned through or ran — dropping the `_CANCEL_POLL` cap, `lane.set_current`, `copy_context`, the interactive or duplicate-id collapse, or stream-less sessionizing — each turn a leg red.
- **Ctrl-C on the driver thread works (`lanes = 1`), though no test covers it.** I simulated it with `_thread.interrupt_main()` from a pooled leaf beside a real `generic` `sleep 30` leaf.
  - `KeyboardInterrupt` reached `advance` after 1.0 s.
  - The sleeper's process had exited, and its error log was not SETTLED.
  - The bundle stayed CHECKED, so the next `advance` re-runs only the unfinished leaves.
- **Nothing between `Cancelled` and the pool can mistake it for a failure.** The retry loop catches only `Exception` (`leaves.py:1161`), and `_LeafHarvest.run` (`leaves.py:1295-1321`) catches nothing. `_confine_and_seed` and `_reviewer_target` run no subprocess probe that a cancel could falsely settle.
- **Shared state is safe.**
  - The rubric snapshot and the memory-cap decision are filled on the calling thread first (`leaves.py:9988-9991`).
  - The lane is thread-local and pinned in each worker (`lane.py:18`, `leaves.py:9998`).
  - No `os.environ` writes or `chdir` happen in the leaf path.
  - `hold`'s use of contextvars is confined to Do paths.
- **The default output is unchanged.** Outside a scope, `prefix == ""` and the `last_beat` branch is skipped (`progress.py:290`, `progress.py:449`). The width-1 fast path (`leaves.py:9957-9974`) makes the same two calls as before. `run_review` and `run_advisory_leaves` are now called only through `run_check_leaves`.
- **No unwarranted gate claims.** I found none in `check-gates.json`: the C4 and C5 passes and the T3 suite result (4052 tests, OK) hold up.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1043 / check-leaves-concurrent

Lens: correctness bugs the patch introduces, and reuse / simplification. Every cited line is in the patched target tree at `$PDCA_TARGET`.

**What holds.** I traced the cancel path end to end and it is sound:

- `Cancelled` is a `BaseException`. The retry loop in `_invoke_leaf_resilient` catches only `Exception` (`template/src/pdca_harness/leaves.py:1161`), so a cancelled leaf unwinds without settling its error log.
- `_run_review_sandboxed` and `_run_advisory_sandboxed` have no broad handlers, so they cannot swallow it either.
- In `run_with_heartbeat`, the cancel check sits inside the `try`, so `_terminate_group` runs before the readers are joined and the pipes closed (`template/src/pdca_harness/progress.py:479-490`).
- The pool's `except BaseException` sets the event, cancels the jobs that have not started, waits for the started ones and re-raises the original exception (`leaves.py:10012-10017`).
- Lane slots are thread-local (`lane.py:18`), so pinning them per worker is required, and the patch does it at `leaves.py:9998`.
- Selection runs once, on the calling thread, before the pool starts.

Gates C4 and T3 are green.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/doctor.py:527-539`: the doctor budget does not apply the interactive-reviewer collapse that the runner applies (`leaves.py:9919-9922`). Take `[leaves.reviewer] interactive = true` with `check_leaf_concurrency = 0` and two advisory leaves. Doctor computes width 3 and prints a "Check leaf memory budget" row. It can be a WARN, for example "nothing bounds the concurrent total". At run time the round always collapses to width 1. The brief says "width 1 (the default, or collapsed to 1): **no row is printed**". A spurious WARN also fails `doctor --strict` for a mode that can never run. The interactive flag is static config, so doctor can see it, unlike `when` or duplicate ids. Fix: return `None` when `cfg.reviewer.interactive` and the reviewer is counted. Add a case to `MemoryBudget` (`template/tests/test_check_leaf_concurrency.py:443`). Severity P3.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:1182-1189` and `leaves.py:1139`: no test can fail on two of the new cancel points. The first is the backoff wait on the event (`cancel.wait(delay)` instead of `time.sleep`). The second is the check before each attempt. Leg (e) (`test_check_leaf_concurrency.py:319`) cancels only a leaf that is inside `run_with_heartbeat`'s wait loop. If either branch reverted to `time.sleep` or lost its check, the suite would still pass. A cancelled leaf in backoff would then sleep out the delay and spawn one more attempt before unwinding. Brief → Cases → Leaf outcomes lists both points. The rubric says "a test must be able to fail". A cheap test: a generic leaf that exits non-zero with `transient=True`, with the event set during backoff, asserting that `Cancelled` arrives promptly and the record stays unsettled. The KeyboardInterrupt-in-main-thread arm of `leaves.py:10012` is also exercised only through a sibling's `RuntimeError`, which takes the same `except` branch. That is acceptable, but it is worth one line in the test docstring. Severity P3.
- `template/src/pdca_harness/leaves.py:9915`, `leaves.py:9957`, `template/src/pdca_harness/doctor.py:522`: simplification. `check_leaf_concurrency_value(getattr(cfg, "check_leaf_concurrency", 1), note=False)` re-validates a value that `Config.load` already normalised to an `int ≥ 0` (`config.py:790-791`). It does so three times on every Check beat and doctor run. This is defensible because tests set the attribute with `setattr`. A single `_check_width(cfg)` helper in `leaves.py`, which doctor already imports lazily, would remove the repetition. Not a bug.
- `template/src/pdca_harness/leaves.py:9957-9974`: note, no action needed. When a non-1 knob collapses to width 1, the round builds the job list, throws it away and calls `run_advisory_leaves`. That runs `_select_advisory` a second time, so the vendor-complement decorrelation note is unlinked and rewritten. The result is idempotent and the docstring says so (`leaves.py:9946-9949`). Running the jobs already built (`for j in jobs: j.run()`) would avoid the second selection. The cost would be the run-review/run-advisory seams that the docstring says it keeps on purpose. The current choice is reasonable.

No correctness defects in the core pooled runner, the cancel scope, the sessionize change, the line prefix or the knob parsing beyond the items above.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm merged and closed/rejected work by affected path — the brief records searches for the core files, and the supplied base has one synthetic commit with no history to corroborate those searches or extend them to all changed paths (`brief.md:107`, `template/src/pdca_harness/leaves.py:7968`).
- [ ] C5 Causal adequacy — Make cancellation bounded through prompt I/O and process-group exit, and keep queued work and premature review claims out of interrupted rounds — independent probes reproduced all four gaps despite the production-import and red→green checks (`template/src/pdca_harness/progress.py:407`, `template/src/pdca_harness/progress.py:540`, `template/src/pdca_harness/leaves.py:9962`, `template/src/pdca_harness/leaves.py:10009`).
- [ ] T5 Judgment — Make the operator guidance match effective width and interrupt behavior — `doctor` emits a concurrency WARN for two serial fallbacks, and both config references promise Ctrl-C cancellation even on the multi-lane path (`template/src/pdca_harness/doctor.py:534`, `docs/09-configuration-reference.md:67`, `template/pdca.toml.jinja:335`, `template/src/pdca_harness/flow.py:1079`).
- [ ] Validation — fitness-to-purpose — Decide which widths and lane counts are worth enabling on the intended hosts — the real memory-cap probe returned no usable user scope here, so the enforceable-budget case rests on the test double (`template/src/pdca_harness/doctor.py:549`, `template/tests/test_check_leaf_concurrency.py:472`).
- [ ] **The doctor row ignores the runtime's collapse to width 1.** `template/src/pdca_harness/doctor.py:527-538` counts the command-mode reviewer and every command advisory. It never applies the two collapses the runner makes at `template/src/pdca_harness/leaves.py:9919-9928`: an interactive reviewer, and duplicate advisory ids. The brief (Cases → Doctor budget) says: "width 1 (the default, or collapsed to 1): **no row is printed**".
- [ ] **Two retry-loop cancel points have no test that fails without them.** They are the pre-attempt `progress.raise_if_cancelled` (`template/src/pdca_harness/leaves.py:1139`) and the backoff `cancel.wait(delay)` (`leaves.py:1185-1189`). I reverted both (deleted the check and restored a plain `time.sleep(delay)`), and all 19 tests in `test_check_leaf_concurrency` still pass. Leg (e) only cancels a leaf that is already inside `run_with_heartbeat`'s wait loop.
- [ ] **The docs say Ctrl-C always cancels the pool, which is false when `lanes > 1`.** `docs/09-configuration-reference.md:67` and `template/pdca.toml.jinja:335` say "Ctrl-C or a leaf that raises cancels the rest" with no condition.
- [ ] `template/src/pdca_harness/doctor.py:527-539`: the doctor budget does not apply the interactive-reviewer collapse that the runner applies (`leaves.py:9919-9922`). Take `[leaves.reviewer] interactive = true` with `check_leaf_concurrency = 0` and two advisory leaves. Doctor computes width 3 and prints a "Check leaf memory budget" row. It can be a WARN, for example "nothing bounds the concurrent total". At run time the round always collapses to width 1. The brief says "width 1 (the default, or collapsed to 1): **no row is printed**". A spurious WARN also fails `doctor --strict` for a mode that can never run. The interactive flag is static config, so doctor can see it, unlike `when` or duplicate ids. Fix: return `None` when `cfg.reviewer.interactive` and the reviewer is counted. Add a case to `MemoryBudget` (`template/tests/test_check_leaf_concurrency.py:443`). Severity P3.
- [ ] `template/src/pdca_harness/leaves.py:1182-1189` and `leaves.py:1139`: no test can fail on two of the new cancel points. The first is the backoff wait on the event (`cancel.wait(delay)` instead of `time.sleep`). The second is the check before each attempt. Leg (e) (`test_check_leaf_concurrency.py:319`) cancels only a leaf that is inside `run_with_heartbeat`'s wait loop. If either branch reverted to `time.sleep` or lost its check, the suite would still pass. A cancelled leaf in backoff would then sleep out the delay and spawn one more attempt before unwinding. Brief → Cases → Leaf outcomes lists both points. The rubric says "a test must be able to fail". A cheap test: a generic leaf that exits non-zero with `transient=True`, with the event set during backoff, asserting that `Cancelled` arrives promptly and the record stays unsettled. The KeyboardInterrupt-in-main-thread arm of `leaves.py:10012` is also exercised only through a sibling's `RuntimeError`, which takes the same `except` branch. That is acceptable, but it is worth one line in the test docstring. Severity P3.
- [ ] **Leaf set: duplicate or missing advisory `id`.**
- [ ] **Leaf mode: interactive reviewer.**
- [ ] **Cancellation: where a leaf is when it gets cancelled.**
- [ ] **Lanes × interrupt: Ctrl-C when `advance` is not on the main thread.**
- [ ] **Doctor inputs the row cannot see or cannot trust.**
- [ ] **Knob values the peer parser treats differently.**
- [ ] **The cancellation design rests on a false premise for stream-less leaf families, and the result breaks the brief's own invariant.**
- [ ] **Leg (e) does not exercise the cancellation mechanism the brief designs.**
- [ ] **The falsifiability mechanism cites a gate script that does not exist in the target.**
- [ ] **The brief exceeds the thread's "done when" on scope, though the extra surface is declared rather than hidden.**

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make cancellation bounded through prompt I/O and process-group exit, and keep queued work and premature review claims out of interrupted rounds — independent probes reproduced all four gaps despite the production-import and red→green checks (`template/src/pdca_harness/progress.py:407`, `template/src/pdca_harness/progress.py:540`, `template/src/pdca_harness/leaves.py:9962`, `template/src/pdca_harness/leaves.py:10009`).; T5 Judgment — Make the operator guidance match effective width and interrupt behavior — `doctor` emits a concurrency WARN for two serial fallbacks, and both config references promise Ctrl-C cancellation even on the multi-lane path (`template/src/pdca_harness/doctor.py:534`, `docs/09-configuration-reference.md:67`, `template/pdca.toml.jinja:335`, `template/src/pdca_harness/flow.py:1079`).; **The doctor row ignores the runtime's collapse to width 1.** `template/src/pdca_harness/doctor.py:527-538` counts the command-mode reviewer and every command advisory. It never applies the two collapses the runner makes at `template/src/pdca_harness/leaves.py:9919-9928`: an interactive reviewer, and duplicate advisory ids. The brief (Cases → Doctor budget) says: "width 1 (the default, or collapsed to 1): **no row is printed**".; **Two retry-loop cancel points have no test that fails without them.** They are the pre-attempt `progress.raise_if_cancelled` (`template/src/pdca_harness/leaves.py:1139`) and the backoff `cancel.wait(delay)` (`leaves.py:1185-1189`). I reverted both (deleted the check and restored a plain `time.sleep(delay)`), and all 19 tests in `test_check_leaf_concurrency` still pass. Leg (e) only cancels a leaf that is already inside `run_with_heartbeat`'s wait loop.; **The docs say Ctrl-C always cancels the pool, which is false when `lanes > 1`.** `docs/09-configuration-reference.md:67` and `template/pdca.toml.jinja:335` say "Ctrl-C or a leaf that raises cancels the rest" with no condition.; `template/src/pdca_harness/doctor.py:527-539`: the doctor budget does not apply the interactive-reviewer collapse that the runner applies (`leaves.py:9919-9922`). Take `[leaves.reviewer] interactive = true` with `check_leaf_concurrency = 0` and two advisory leaves. Doctor computes width 3 and prints a "Check leaf memory budget" row. It can be a WARN, for example "nothing bounds the concurrent total". At run time the round always collapses to width 1. The brief says "width 1 (the default, or collapsed to 1): **no row is printed**". A spurious WARN also fails `doctor --strict` for a mode that can never run. The interactive flag is static config, so doctor can see it, unlike `when` or duplicate ids. Fix: return `None` when `cfg.reviewer.interactive` and the reviewer is counted. Add a case to `MemoryBudget` (`template/tests/test_check_leaf_concurrency.py:443`). Severity P3.; `template/src/pdca_harness/leaves.py:1182-1189` and `leaves.py:1139`: no test can fail on two of the new cancel points. The first is the backoff wait on the event (`cancel.wait(delay)` instead of `time.sleep`). The second is the check before each attempt. Leg (e) (`test_check_leaf_concurrency.py:319`) cancels only a leaf that is inside `run_with_heartbeat`'s wait loop. If either branch reverted to `time.sleep` or lost its check, the suite would still pass. A cancelled leaf in backoff would then sleep out the delay and spawn one more attempt before unwinding. Brief → Cases → Leaf outcomes lists both points. The rubric says "a test must be able to fail". A cheap test: a generic leaf that exits non-zero with `transient=True`, with the event set during backoff, asserting that `Cancelled` arrives promptly and the record stays unsettled. The KeyboardInterrupt-in-main-thread arm of `leaves.py:10012` is also exercised only through a sibling's `RuntimeError`, which takes the same `except` branch. That is acceptable, but it is worth one line in the test docstring. Severity P3.. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-14

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 10 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

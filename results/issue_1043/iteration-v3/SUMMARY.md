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

Issue #1043 adds opt-in concurrency for Check’s reviewer and advisory leaves, with cancellation, resume, and a per-lane memory budget in `doctor`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by affected path before adopting the port. The brief records searches for a subset of the changed files, and the disposable target has one synthetic base commit and no closed-PR corpus. `brief.md:107`, `docs/05-check.md:1135` |
| C2 Reproduction (red pre-fix) | PASS | With the source fix stashed and the new test retained, all 38 tests loaded and the reviewer timed out alone at the three-leaf rendezvous. `template/tests/test_check_leaf_concurrency.py:253`, `gate-logs/C4-verify.log:170` |
| C3 Change | PASS | The patch stays within Check dispatch, leaf execution, and the operator budget for this opt-in feature. BUILT and CHECKED share the same runner. `template/src/pdca_harness/driver.py:118`, `template/src/pdca_harness/driver.py:191` |
| C4 Verification (red→green) | PASS | Independent stash and restore produced 43 failures across 38 tests before the fix and all 38 passing after it, matching the frozen gate. `template/tests/test_check_leaf_concurrency.py:253`, `gate-logs/C4-verify.log:518` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make post-spawn setup failure tear down the child before settling the attempt, and make the decorrelation record reflect a leaf cancelled before launch. Both gaps reproduced through `advance`. `template/src/pdca_harness/progress.py:442`, `template/src/pdca_harness/leaves.py:10038` |
| T1 Structure | PASS | Gate artifacts and source paths reconcile with the patch. Check still persists deterministic gates before starting model leaves and assembles after resume. `template/src/pdca_harness/driver.py:108`, `template/src/pdca_harness/driver.py:134` |
| T2 Shape | PASS | Independent docs lint, the 76-page render and link audit, and six docs-checker tests passed. The configuration reference and rendered template both carry the new key. `docs/09-configuration-reference.md:67`, `template/pdca.toml.jinja:349`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15` |
| T3 Runtime | PASS | The frozen root and offline suites passed, including tagged update compatibility. Both local suite reruns hit the same optional Bubblewrap ownership failure reproduced on the pre-fix base. `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:3880`, `template/tests/test_leaf_sandbox_install.py:1299` |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check by design. The required publish gate reruns the substantive audit once they exist. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Budget only caps that can participate in fan-out. A conditional uncapped leaf sharing an ID with an always-selected capped leaf produced a false WARN and can fail `doctor --strict`. `template/src/pdca_harness/doctor.py:582`, `template/src/pdca_harness/doctor.py:1236` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to enable concurrency at the intended lane count and memory limits. The offline evidence demonstrates overlap and resume with command fixtures, while the actual reviewer and advisory workload determines the latency and memory tradeoff. `template/pdca.toml.jinja:326`, `template/tests/test_check_leaf_concurrency.py:253` |

## Reproduced findings

- **P2 — A pipe-thread startup failure leaves a live child and a settled record.** I injected `RuntimeError` only when starting the prompt writer, after a real headless `sleep` child was spawned. `advance` returned in CHECKED with the child still alive in its own session and its error record marked SETTLED. Pipe-thread setup is outside the teardown handler. Cover that window so resume can recover the unfinished attempt after the child has been stopped. `template/src/pdca_harness/progress.py:342`, `template/src/pdca_harness/progress.py:442`, `template/src/pdca_harness/progress.py:466`, `template/src/pdca_harness/leaves.py:1196`
- **P3 — An interrupted round claims a review that never launched.** With width `all` and vendor-complement fallback, I held the real advisory runner in target resolution while the reviewer raised. The advisory unwound before spawn, with no review artifact or settled error log, but its decorrelation record already said it had run same-vendor. Record the fallback as a selection until the review actually runs. `template/src/pdca_harness/leaves.py:9867`, `template/src/pdca_harness/leaves.py:10038`, `template/src/pdca_harness/leaves.py:10171`
- **P3 — The memory budget warns about a cap that cannot participate.** I used a 1 GiB reviewer, an unconditional 1 GiB advisory, and a conditional `memory_max = "off"` advisory sharing that advisory’s ID, with the cap probe reporting enforceable. A matching brief selected both advisory specs and ran at width 1. A nonmatching brief ran at width 2 with only the capped pair. Resume uses one settled record for the shared ID. With 8 GiB available, the budget still reported that nothing bounded the concurrent total. `template/src/pdca_harness/leaves.py:9954`, `template/src/pdca_harness/leaves.py:9973`, `template/src/pdca_harness/doctor.py:553`, `template/src/pdca_harness/doctor.py:582`

## Evidence limitations

- Prior-art evidence in the brief covers merged history for `driver.py` and `leaves.py` and lists closed PRs for those files plus `doctor.py` and `config.py`. The local path-history check reached the synthetic base only. The supplied integration template leaves its project-specific human-only list as a TODO. `brief.md:108`, `template/docs/INTEGRATION.md.jinja:87`
- The independent production-path AST check confirmed the test imports `pdca_harness`. The independent offline run executed 4,071 tests with one failure and 19 skips. The generated-suite rerun hit the same failure and its subprocess used the default temporary directory after the test replaced the environment. The installed Bubblewrap appeared under UID 65534 in this sandbox, and the same test failed against the pre-fix base. The local snapshot lacks release tags, so the five successful update-compat cases are grounded in the frozen log. `template/tests/test_check_leaf_concurrency.py:46`, `gate-logs/C5-prod-path.log:10`, `template/src/pdca_harness/leaves.py:693`, `tests/test_render_and_run.py:79`, `gate-logs/T3-suite.log:77`

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Check advisory — adversary (issue #1043, check-leaves-concurrent, iteration 3)

I tried to refute the red→green evidence, the fix and the verdict. The C4 evidence holds up. I found three gaps: two are test gaps on the width > 1 path, and one is a conflict inside the brief.

## Findings

- NEEDS-HUMAN [impl] — **No test fails if a pooled leaf loses its prompt or never gets EOF** (`template/src/pdca_harness/progress.py:436`, `progress.py:582`). At width > 1, every real leaf's prompt goes through the new `_feed_stdin` writer thread. I tried three mutations against the 38-test module:
  - drop `stdin.write(text)`, so the leaf gets an empty prompt: **38/38 pass**;
  - drop `stdin.close()`, so the leaf never gets EOF: **38/38 pass**.

  With the second mutation, a pooled child that reads stdin to EOF (as `claude -p`, `codex exec` and gemini do) hangs until it is cancelled. Probe: `sh -c 'wc -c >&2'` inside `progress.cancel_scope`. Production finishes in 0.0 s and returns `(0, '17000\n')`. The mutant is still running after 6 s, so every real Check leaf at width > 1 would hang. Every leg that feeds a prompt feeds it to a child that never reads stdin (`SLEEPER_ARGV`, `template/tests/test_check_leaf_concurrency.py:68`; `BIG_PROMPT`, `:72`).

  Fix: add one pooled real-path leg (`_real_leaf` at width 0) whose child echoes its stdin, e.g. `sh -c 'wc -c >&2'` or `cat >&2`. Assert that the leaf completes and that the tee'd or returned output matches the prompt. Rubric: "a test must be able to fail". P3.

- NEEDS-HUMAN [impl] — **No test pins the width > 1 heartbeat cadence** (`template/src/pdca_harness/progress.py:489-490`). I deleted the `continue` that holds the heartbeat at `interval` while the wait polls every `_CANCEL_POLL` (1 s). All 38 tests still pass. Effect: each pooled leaf prints `… still working` and runs its `status()` probe and memory `telemetry()` sampler every 1 s instead of every 15 s. That is 15× the heartbeat lines per leaf and 15× the `*.memory.jsonl` samples. Brief Design §5 says "the heartbeat cadence stays `interval`". Leg (f) cannot see this: it uses `interval=1` (`test_check_leaf_concurrency.py:932`), which equals `_CANCEL_POLL`.

  Fix: run leg (f)'s width > 1 half with `interval=3` and a child of about 3.5 s, and assert exactly one heartbeat line. P3.

- NEEDS-HUMAN [human] — **A sibling that always raises keeps the reviewer from ever finishing at width > 1, so the round's outcome depends on scheduling.** Probe setup:
  - The reviewer goes through the real `leaves._invoke_leaf_resilient`, running a `generic` `sh -c "sleep 1"` child.
  - One advisory leaf has `family = "gemini"` and the override `[families.gemini] temp_roots_off_argv = "x"`, which is not a list. `families.resolve` raises `ValueError` (`template/src/pdca_harness/families.py:190`), reached through `cfg.profile(leaf)` in `_check_leaf_confinement` (`leaves.py:9029`).

  Over three `advance` calls (BUILT, then two CHECKED resumes):
  - width 1: `check-review.md` is filed on the first call;
  - width 0: it is **never filed**. Each resume re-runs the reviewer, and the sibling's immediate raise cancels it (`leaves.py:10110-10111`).

  The patch does what brief Cases → Leaf outcomes asks (brief.md:70: "one raises … the siblings are cancelled"). That Case conflicts with the brief's Invariant (brief.md:27: "which leaves run, what each writes … must not depend on how the leaves are scheduled").

  When the raise comes early, little is lost: the reviewer is usually cancelled before it spawns. When it comes late, after the sibling's model run (for example an `OSError` while filing its artifact), the reviewer is killed partway through its run on every resume, and that spend is lost each time.

  Decision for the human: keep cancel-on-any-raise, or let siblings finish when a leaf raises an ordinary `Exception` and cancel only on an interruption (Ctrl-C, `BaseException`). P3.

## What I tried that held up

- **The evidence (C4).** Green on the target: 38/38. Red on a scratch copy with only the production hunks reverted and the test kept: `FAILED (failures=43)`. That matches `gate-logs/C4-verify.log`. The module imports only modules that already exist, and it exercises the real `driver.advance` → `leaves.run_check_leaves` → `_invoke_leaf_resilient` → `progress.run_with_heartbeat` path. It is not a mirror of production. The C5 claim holds.
- **Width 1 unchanged.** I diffed stdout, stderr and the artifact set of a two-`advance` stub round, pre-fix against post-fix: identical.
- **Ctrl-C scope in the docs** (`docs/09-configuration-reference.md:67`, `template/pdca.toml.jinja:349` block). The only other place `advance` runs on a thread is `flow.py:1073`, and those lane threads are non-daemon, so pool workers outlive a Ctrl-C on the main thread. The package installs no custom SIGINT handler.
- **SIGINT reaching worker-side pre-spawn git calls that are not sessionized** (`_reviewer_target` fetch at `leaves.py:7954`, `_reviewer_repo`'s `git archive`/`add`/`commit`). Each one degrades only the grounding, best-effort. The leaf then unwinds unsettled at `leaves.py:1138`. No false "ran and FAILED".
- **Shared state under concurrency.** `rubric.load` always records its snapshot before fan-out. `_MEMORY_CAP_DECISION` is decided before fan-out. `_reviewer_repo` writes only to its own sandbox copy. The leaf path has no `os.chdir`, no `os.environ` writes and no `signal.signal`. `hold._RUN` is only read there.
- **Doctor budget.** Duplicate ids, stub leaves, vendor-complement, the interactive reviewer and `"off"`/`"infinity"` bounds all agree with the runner's own `_check_width`.
- **Verdict.** I found no unwarranted claim in `check-gates.json`. C4, T2, host-ci-docs and T3 reproduce or agree with their logs. T4 is deferred to publish, as its row says.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1043 / check-leaves-concurrent

Lens: correctness bugs the patch introduces, plus reuse / simplification / efficiency.
Grounded on the patched tree at `$PDCA_TARGET` (`target/`, base `a67a0a1` plus this diff).

**Result: clean on both lenses. No NEEDS-HUMAN items.** I found no correctness defect that the
diff introduces and no duplicated helper worth folding. What I checked, so the next round does
not have to check it again:

- `template/src/pdca_harness/leaves.py` `_run_pooled` (worker/lock/`running` count). A worker
  takes a job and increments `running` under the same lock that the waiting thread reads
  under. It records a failure, sets `cancel` and decrements in one hold of that lock. So no
  job starts after a sibling has raised. Ctrl-C during `t.start()` or during the wait sets
  the event and waits for every job already taken. `raised[0]` is the first exception. A
  `Cancelled` raised by a sibling is swallowed and never masks it. `contextvars.copy_context()`
  is taken once per job on the caller's thread, so no context is entered twice. `lane` is a
  `threading.local` (`lane.py:18`), so the explicit `lane.set_current(slot)` in the worker is
  required, and it is present.
- `Cancelled` is a `BaseException`. The real runners' handlers are all `except Exception`
  subclasses: `_LeafHarvest.run`, `_invoke_leaf_resilient`, `_run_review_sandboxed`
  (`leaves.py:9436`) and `_run_advisory_sandboxed` (`leaves.py:10144`). So a cancelled leaf
  writes no §6 placeholder and no SETTLED log, as the brief requires. This holds on the real
  runners as well as on the test's `_real_leaf` stand-in.
- `template/src/pdca_harness/progress.py` `run_with_heartbeat`. A cancel at the top of the
  loop goes through the existing `except BaseException` path (`_terminate_group`, then
  `_sweep_stragglers`, then `_release`). `_await_pipes` blocks without limit only while no
  cancel is set. That matches the pre-patch behaviour: there, `stream.close()` on a pipe
  whose reader is blocked also waits for that reader, so this is not a regression. The
  heartbeat `continue` gate keeps the beat at `interval` while it polls every
  `_CANCEL_POLL`. Each change is guarded by `cancel is not None`, so width-1 behaviour is
  unchanged. `err_tail` stays unprefixed, so error logs are not polluted.
- `run_check_leaves`. With the knob ≠ 1, counting uses `_advisory_picks` (no writes). If the
  width then collapses to 1, it falls through to the same `run_review` →
  `run_advisory_leaves` calls as before, so the selection record is filed exactly where it
  was. On the pooled path `_file_selection` runs at most once, because vendor-complement
  picks at most one advisory.
- `template/src/pdca_harness/doctor.py` `_check_leaf_budget` / `_cap_bytes`. Every unit form
  that `config._MEMORY_MAX_RE` accepts (`config.py:42`) is handled: a plain byte value, a
  K–E suffix in either case, and `%`. `off` is removed upstream by `_leaf_memory_bound`
  (`leaves.py:347-358`), and `infinity` is caught before `_cap_bytes`. The width comes from
  the runtime's own `leaves._check_width`, so doctor cannot drift from the runner on the
  collapse to width 1.
- Reuse: `_advisory_done`, `_run_advisory`, `_when_needle` and `_advisory_choice` /
  `_file_selection` are extractions that both the sequential path and the pooled path
  share. They are not copies. I found no existing byte-size or `/proc/meminfo` parser in
  `pdca_harness` that `doctor._cap_bytes` / `_host_ram` should have reused.
- Tests: the C4 red leg (`gate-logs/C4-verify.log`) shows the module failing behaviourally
  (43 failures across legs a, b, f, g and the shared-state guards), not on import. Both
  carried-forward test gaps have tests that can fail:
  - the retry-backoff cancel point: `template/tests/test_check_leaf_concurrency.py:697`;
  - the shared-state guards: `test_check_leaf_concurrency.py:442`, `:458`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior art by affected path before adopting the port. The brief records searches for a subset of the changed files, and the disposable target has one synthetic base commit and no closed-PR corpus. `brief.md:107`, `docs/05-check.md:1135`
- [ ] C5 Causal adequacy — Make post-spawn setup failure tear down the child before settling the attempt, and make the decorrelation record reflect a leaf cancelled before launch. Both gaps reproduced through `advance`. `template/src/pdca_harness/progress.py:442`, `template/src/pdca_harness/leaves.py:10038`
- [ ] T5 Judgment — Budget only caps that can participate in fan-out. A conditional uncapped leaf sharing an ID with an always-selected capped leaf produced a false WARN and can fail `doctor --strict`. `template/src/pdca_harness/doctor.py:582`, `template/src/pdca_harness/doctor.py:1236`
- [ ] Validation — fitness-to-purpose — Decide whether to enable concurrency at the intended lane count and memory limits. The offline evidence demonstrates overlap and resume with command fixtures, while the actual reviewer and advisory workload determines the latency and memory tradeoff. `template/pdca.toml.jinja:326`, `template/tests/test_check_leaf_concurrency.py:253`
- [ ] **No test fails if a pooled leaf loses its prompt or never gets EOF** (`template/src/pdca_harness/progress.py:436`, `progress.py:582`). At width > 1, every real leaf's prompt goes through the new `_feed_stdin` writer thread. I tried three mutations against the 38-test module:
- [ ] **No test pins the width > 1 heartbeat cadence** (`template/src/pdca_harness/progress.py:489-490`). I deleted the `continue` that holds the heartbeat at `interval` while the wait polls every `_CANCEL_POLL` (1 s). All 38 tests still pass. Effect: each pooled leaf prints `… still working` and runs its `status()` probe and memory `telemetry()` sampler every 1 s instead of every 15 s. That is 15× the heartbeat lines per leaf and 15× the `*.memory.jsonl` samples. Brief Design §5 says "the heartbeat cadence stays `interval`". Leg (f) cannot see this: it uses `interval=1` (`test_check_leaf_concurrency.py:932`), which equals `_CANCEL_POLL`.
- [ ] **A sibling that always raises keeps the reviewer from ever finishing at width > 1, so the round's outcome depends on scheduling.** Probe setup:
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
- [ ] C1 Spec — Confirm merged and closed/rejected work by affected path — the brief records searches for the core files, and the supplied base has one synthetic commit with no history to corroborate those searches or extend them to all changed paths (`brief.md:107`, `template/src/pdca_harness/leaves.py:7968`).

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Make post-spawn setup failure tear down the child before settling the attempt, and make the decorrelation record reflect a leaf cancelled before launch. Both gaps reproduced through `advance`. `template/src/pdca_harness/progress.py:442`, `template/src/pdca_harness/leaves.py:10038`; T5 Judgment — Budget only caps that can participate in fan-out. A conditional uncapped leaf sharing an ID with an always-selected capped leaf produced a false WARN and can fail `doctor --strict`. `template/src/pdca_harness/doctor.py:582`, `template/src/pdca_harness/doctor.py:1236`; **No test fails if a pooled leaf loses its prompt or never gets EOF** (`template/src/pdca_harness/progress.py:436`, `progress.py:582`). At width > 1, every real leaf's prompt goes through the new `_feed_stdin` writer thread. I tried three mutations against the 38-test module:; **No test pins the width > 1 heartbeat cadence** (`template/src/pdca_harness/progress.py:489-490`). I deleted the `continue` that holds the heartbeat at `interval` while the wait polls every `_CANCEL_POLL` (1 s). All 38 tests still pass. Effect: each pooled leaf prints `… still working` and runs its `status()` probe and memory `telemetry()` sampler every 1 s instead of every 15 s. That is 15× the heartbeat lines per leaf and 15× the `*.memory.jsonl` samples. Brief Design §5 says "the heartbeat cadence stays `interval`". Leg (f) cannot see this: it uses `interval=1` (`test_check_leaf_concurrency.py:932`), which equals `_CANCEL_POLL`.. Deferred, not addressed here: 12 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-14

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 10 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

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

Review of #1043, which adds opt-in concurrency for Check’s reviewer and advisory leaves, preserves serial execution by default, and adds a per-host memory-budget warning.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by affected path before adopting the port — the brief records merged history for `driver.py` and `leaves.py` and closed work for four implementation paths, while the single-commit target cannot corroborate the remaining paths, including `progress.py` (`brief.md:107`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the reviewer was alone at the three-party rendezvous and `doctor` emitted zero budget rows for the over-RAM case (`template/tests/test_check_leaf_concurrency.py:284`, `template/tests/test_check_leaf_concurrency.py:1257`). |
| C3 Change | PASS | The opt-in covers normal Check and recovery of unfinished Check leaves, with serial dispatch at the default width (`template/src/pdca_harness/driver.py:118`, `template/src/pdca_harness/driver.py:191`, `template/src/pdca_harness/leaves.py:10007`). |
| C4 Verification (red→green) | PASS | Both independent red cases passed after stash pop, along with all 44 feature tests. The frozen gate also ran the full module in both states (`template/tests/test_check_leaf_concurrency.py:284`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:613`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the outcome account for prompt-write errors when the child exits first — a controlled `advance` probe harvested a completed advisory at width 0 after a real `UnicodeEncodeError`, while width 1 filed a settled failure (`template/src/pdca_harness/progress.py:474`, `template/src/pdca_harness/progress.py:562`). |
| T1 Structure | PASS | The driver finishes deterministic gates before dispatch and assembles the summary after recovery returns, so leaf scheduling cannot control acceptance (`template/src/pdca_harness/driver.py:108`, `template/src/pdca_harness/driver.py:133`). |
| T2 Shape | PASS | The template and config reference document the opt-in and its lane-specific interrupt behavior. Independent lint, rendered-site link audit and all six docs-check tests passed (`template/pdca.toml.jinja:326`, `docs/09-configuration-reference.md:67`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The frozen run passed the root and driver suites, including tagged upgrade coverage. Local direct and rendered driver runs hit the same installed `bwrap` trust failure reproduced on the base (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:3878`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve the completed advisory when vendor-complement records its selection — with the accepted ID `decorrelation`, width 0 deleted a different-vendor review and replaced a same-vendor review with a note, while width 1 retained the completed artifact at the end of Check (`template/src/pdca_harness/leaves.py:9845`, `template/src/pdca_harness/leaves.py:10053`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to require a run on the intended host before enabling concurrent Check — the review host’s user-scope bus was unavailable, so the live budget probe warned that caps were unenforceable and the enforceable-cap thresholds were tested with a mocked probe (`template/src/pdca_harness/doctor.py:571`, `template/tests/test_check_leaf_concurrency.py:1243`). |

## Independent evidence

- For C5, I used a local command advisory that writes its completion trailer and exits successfully. I injected an unencodable prompt and synchronized its writer to run after the child exited. The real writer recorded the encoding error, and the real harvest accepted the advisory. The existing encoding test keeps the child waiting for EOF, which gives the wait loop time to see the writer error. The production-import scan also passed (`template/tests/test_check_leaf_concurrency.py:1131`, `template/src/pdca_harness/leaves.py:1305`, `gate-logs/C5-prod-path.log:10`).
- For T5, I ran the BUILT transition with a stub advisory using `id = "decorrelation"` and vendor-complement selection. With a recorded Codex builder and a Claude advisory, width 0 left no `check-advisory-decorrelation.md`. With a recorded Claude builder, the same path contained the selection note and lacked the completion trailer. Width 1 produced the advisory and its trailer in both cases (`docs/09-configuration-reference.md:178`, `template/src/pdca_harness/leaves.py:9714`).
- The local Copier run rendered the instance and reached its shipped suite. The nested test runner replaced the inherited environment, including `TMPDIR`. Its sole failure was the same `bwrap` trust assertion seen in the direct suite and on the pre-fix base. The disposable target has no release tags, so the five upgrade cases are grounded in the frozen run (`tests/test_render_and_run.py:79`, `tests/test_update_compat.py:245`, `gate-logs/T3-suite.log:77`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1043 / check-leaves-concurrent (iteration 4)

I tried to refute the red→green evidence, the fix, and the `overall: pass` in `check-gates.json`. I re-ran the module at `$PDCA_TARGET`: 44 tests pass in about 19 s on Python 3.14.4. I then ran 17 targeted mutations against a scratch copy of the target source. 15 were killed. The one survivor that matters is below.

## Finding

- NEEDS-HUMAN [impl] — **No test pins the guard that keeps the Check pool from returning before its leaves start (P3).**
  - **Where:** `template/src/pdca_harness/leaves.py:10135`, `while running or (queue and not cancel.is_set()):`.
  - **The mutation:** I changed that line to `while running:`. All 44 tests still pass.
  - **Why it matters:** the `queue` clause is the only thing that stops the driver's thread from seeing `running == 0` before any worker has taken a job at `leaves.py:10110-10113`.
  - **What I observed:** I patched the existing `lane.set_current` seam (`leaves.py:10108`) to sleep 0.5 s on worker threads, then ran 3 leaves at width 0:
    - Production: `driver.advance` returned after all three leaves ran.
    - Mutant: `advance` returned with **zero leaves started**. The workers then ran the *real* `_run_review_sandboxed` after the caller had moved on. It printed "advisory review unavailable (reviewer leaf failed …)", and any exception from those leaves would have been lost.
  - **Why the existing tests miss it:** the only test that controls worker start-up (`tests/test_check_leaf_concurrency.py:983`) covers the Ctrl-C arm. That arm waits on `while running` alone (`leaves.py:10143-10145`), so the normal arm's guard is never exercised. A worker almost always takes its first job before the driver reaches the wait.
  - **Cheap fix:** add exactly the patch above as a test. Assert that every leaf has started, and every artifact exists, when `advance` returns.
  - **Related, smaller gap:** never setting `waiting = True` (`template/src/pdca_harness/progress.py:470`) also leaves the module green. That flag is what keeps a width-1, non-sessionized (`generic`/`gemini`) child out of the new `proc.kill()` branch at `progress.py:527` on Ctrl-C. Without it, today's Ctrl-C behaviour at width 1 changes and no test notices.

## Refutation attempts that failed

- **C4 evidence** (`gate-logs/C4-verify.log`):
  - The red leg loaded the module and failed 51 subtests as assertions: "waited 5s at the rendezvous alone", "want one stderr note", "width 0 must run the leaves on worker threads". It was not a load failure.
  - The legs patch only the existing seams `leaves._run_review_sandboxed` and `leaves._run_advisory_sandboxed`.
  - The cancellation legs go through the real `_invoke_leaf_resilient` (`leaves.py:1138`, `:1190`) and the real `run_with_heartbeat`.
  - I found no tautology and no mocked-away defect.
- **Mutations the module catches:**
  - field-blind or reversed `_selected_with` (`leaves.py:9754`, `doctor.py:556`);
  - no `_await_pipes` (`progress.py:611`);
  - `_release` as a no-op;
  - no `unfed` check (`progress.py:474`);
  - `_feed_stdin` closing stdin on failure (`progress.py:594`);
  - no kill of an unsessionized child on setup failure (`progress.py:527`);
  - no lane pin (`leaves.py:10108`);
  - no context copy;
  - no prior-note unlink in `_run_picked_advisory` (`leaves.py:10042`);
  - `_CANCEL_POLL = 15`;
  - no interactive collapse in `_check_width` (`leaves.py:9936`);
  - stdin flushed but not closed;
  - the prefix dropped from the sweep note and from the retry note.
- **Prompt-write divergence** (`progress.py:474`): I paired a child that exits 0 without reading stdin with a prompt that cannot be encoded. I expected width > 1 to succeed where width 1 fails. It did not: 20 of 20 runs raised `UnicodeEncodeError` at width > 1, as at width 1, because the encode fails before the wait loop's first check. No divergence.
- **Advisory `id = "decorrelation"` under vendor-complement** (`leaves.py:10053`): the post-run `_file_selection` deletes the leaf's fresh artifact at width 0. But at width 1 the CHECKED resume also unlinks it and re-runs the leaf (`leaves.py:9835`). After the second `advance`, both widths end in the same state with the same single re-run. This collision existed before the patch, so I have not filed it.
- **Shared state across workers:**
  - The rubric snapshot (`leaves.py:10090`) and `_MEMORY_CAP_DECISION` are settled before fan-out.
  - `hold._RUN` is a contextvar that nothing on the Check-leaf path writes, so the per-job context copy loses nothing.
  - `guard._SHIM_DIRS` is used only by the builder.
  - `_reviewer_repo` and `sandbox_path` only read; `families._warned` costs at most a duplicate note.
  - No race found.
- **Doctor budget** (`doctor.py:514`): I checked the interactive collapse, duplicate ids plus resume, vendor-complement, `infinity`/`off`, and whether field-name case matches how `brief.field` lowercases. I found no case where it misses a WARN.
- **Docs Ctrl-C scope:** checked against `flow.py:995` and `flow.py:1073`. The wording is accurate now.
- **Width 1 byte-identical:** the reworded retry note produces the same bytes, and `line_prefix()` returns `""` outside a scope.
- **`check-gates.json`:** I found no unwarranted claim. C4 and T3 (4077 tests OK) hold. C5's "imports the production package" is weak evidence on its own, but the legs above do drive production code.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1043 (check-leaves-concurrent), iteration 4

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Every
cited line is on the patched tree at `$PDCA_TARGET`. Gates: C4 red→green PASS, and the T3
suites are green (4077 tests OK).

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/progress.py:474-475` vs `:557-569`: when a pooled leaf's prompt write fails (anything but a broken pipe), the failure is raised only from the top of the wait loop. If the child exits before the next loop iteration, `proc.wait` breaks out of the loop. The code after the loop never looks at `unfed` again, so the write error is dropped. The attempt is then judged on the child's exit code alone, possibly as a success, for a child that never got its prompt. At width 1 the inline write at `:452-457` raises the same error before the wait and fails the attempt. So the outcome depends on scheduling, which the brief's Invariant rules out. It only happens for a child that exits without waiting for stdin EOF, and on a write error that is not a broken pipe (the lone-surrogate case in `test_check_leaf_concurrency.py:1131`). On this path `proc.stdin` is also never closed: `_feed_stdin` leaves it open on purpose (`:591-607`), and the close loop after the wait closes only stdout and stderr, so the write end of the pipe leaks. Fix: after the loop, `if unfed: raise unfed[0]` (and close `proc.stdin`). Add a variant of the test whose child exits 0 without reading stdin. Severity P3.

- `template/src/pdca_harness/progress.py:527-532`: **this changes behaviour at width 1**, though only on the error path. A setup failure after the spawn (a pipe thread that cannot start, or a prompt write that is not a broken pipe) now kills and reaps a child that has no session of its own. Before, the exception went up with the child left running. This is the iteration-3 fix and it is an improvement. It does not touch the byte-identical output promise, because nothing extra is printed. It is noted here because the sequential path's behaviour does change, and `run_with_heartbeat`'s docstring (`:299-302`) records that. No action needed.

- `template/src/pdca_harness/leaves.py:10042-10053` (`_run_picked_advisory`): under vendor-complement, a concurrent round removes the previous attempt's decorrelation note when its advisory leaf starts. If a sibling then cancels the round, no note is left at all. A sequential round in which the reviewer raises never reaches `_select_advisory`, so the previous note stays. The docstring states this, it matters only for a note that is about to be rewritten, and resume rewrites it. Recorded so it is not mistaken for an accident. No action needed.

- Reuse: `template/src/pdca_harness/doctor.py:486-512` (`_BYTE_SUFFIX`, `_host_ram`, `_cap_bytes`) duplicates no existing helper. The template has no other `MemTotal` reader and no other systemd-suffix parser. `_cap_bytes` accepts the whole grammar of `config._MEMORY_MAX_RE` (`config.py:42`): `off` and `infinity` are removed earlier, at `leaves.py:358` and `doctor.py:574`. `_check_width` (`leaves.py:9936`) is one rule shared by the runner and the doctor, rather than two copies, and the doctor's early exit for width 1 (`doctor.py:545-546`) keeps `--strict` output unchanged for instances that have not opted in.

- Concurrency review of `_run_pooled` (`template/src/pdca_harness/leaves.py:10061-10148`) found no defect. Under the one lock, a job is counted when it is taken and is never taken once the cancel event is set. A worker that raises records its exception, sets the event and lowers the count in a single hold of the lock. The waiting thread watches the count, not `Thread.join`. Each job gets its own `contextvars` copy, made on the caller's thread. Every worker is pinned to the caller's lane slot. A worker can end only when the queue is empty or the event is set, so the loop condition `running or (queue and not cancel.is_set())` cannot hang with no workers left.

Apart from the one P3 above, the diff is clean on both lenses.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior art by affected path before adopting the port — the brief records merged history for `driver.py` and `leaves.py` and closed work for four implementation paths, while the single-commit target cannot corroborate the remaining paths, including `progress.py` (`brief.md:107`).
- [ ] C5 Causal adequacy — Make the outcome account for prompt-write errors when the child exits first — a controlled `advance` probe harvested a completed advisory at width 0 after a real `UnicodeEncodeError`, while width 1 filed a settled failure (`template/src/pdca_harness/progress.py:474`, `template/src/pdca_harness/progress.py:562`).
- [ ] T5 Judgment — Preserve the completed advisory when vendor-complement records its selection — with the accepted ID `decorrelation`, width 0 deleted a different-vendor review and replaced a same-vendor review with a note, while width 1 retained the completed artifact at the end of Check (`template/src/pdca_harness/leaves.py:9845`, `template/src/pdca_harness/leaves.py:10053`).
- [ ] Validation — fitness-to-purpose — Decide whether to require a run on the intended host before enabling concurrent Check — the review host’s user-scope bus was unavailable, so the live budget probe warned that caps were unenforceable and the enforceable-cap thresholds were tested with a mocked probe (`template/src/pdca_harness/doctor.py:571`, `template/tests/test_check_leaf_concurrency.py:1243`).
- [ ] **No test pins the guard that keeps the Check pool from returning before its leaves start (P3).**
- [ ] `template/src/pdca_harness/progress.py:474-475` vs `:557-569`: when a pooled leaf's prompt write fails (anything but a broken pipe), the failure is raised only from the top of the wait loop. If the child exits before the next loop iteration, `proc.wait` breaks out of the loop. The code after the loop never looks at `unfed` again, so the write error is dropped. The attempt is then judged on the child's exit code alone, possibly as a success, for a child that never got its prompt. At width 1 the inline write at `:452-457` raises the same error before the wait and fails the attempt. So the outcome depends on scheduling, which the brief's Invariant rules out. It only happens for a child that exits without waiting for stdin EOF, and on a write error that is not a broken pipe (the lone-surrogate case in `test_check_leaf_concurrency.py:1131`). On this path `proc.stdin` is also never closed: `_feed_stdin` leaves it open on purpose (`:591-607`), and the close loop after the wait closes only stdout and stderr, so the write end of the pipe leaks. Fix: after the loop, `if unfed: raise unfed[0]` (and close `proc.stdin`). Add a variant of the test whose child exits 0 without reading stdin. Severity P3.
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
- [ ] size backstop — this slice is behaving oversized: patch is 140 KB (threshold 125 KB); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C1 Spec — Confirm merged and closed/rejected work by affected path — the brief records searches for the core files, and the supplied base has one synthetic commit with no history to corroborate those searches or extend them to all changed paths (`brief.md:107`, `template/src/pdca_harness/leaves.py:7968`).
- [ ] C1 Spec — Confirm prior art by affected path before adopting the port. The brief records searches for a subset of the changed files, and the disposable target has one synthetic base commit and no closed-PR corpus. `brief.md:107`, `docs/05-check.md:1135`
- [ ] **A sibling that always raises keeps the reviewer from ever finishing at width > 1, so the round's outcome depends on scheduling.** Probe setup:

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
- Iteration delta (if iterating): Rejected for three small, low-severity (P3) gaps; the design and all gates are fine. Keep the slice whole (production is ~60 KB of the 140 KB patch; the test is the bulk) and limit this rebuild to exactly these three changes: 1. progress.py prompt-write error (~:474 / :557-569): when a pooled leaf's prompt write fails with anything other than a broken pipe and the child exits before the wait loop checks again, the error is dropped and the attempt can be judged a success. After the wait loop, `if unfed: raise unfed[0]`, and close proc.stdin on that path. Add a variant of the lone-surrogate test whose child exits 0 without reading stdin, so width >1 fails the same way width 1 does. 2. leaves.py `_run_pooled` guard (~:10135, `while running or (queue and not cancel.is_set())`): add a test that pins it. Patch `lane.set_current` to sleep 0.5 s on worker threads, run 3 leaves at width 0, and assert every leaf started and every artifact exists when `advance` returns. The mutant `while running:` must turn the test red. 3. Cancel-on-error policy: not changed at sign-off. Keep the brief's current rule (cancel the siblings when any leaf raises). Do not redesign it. Out of scope this round: the `decorrelation` advisory-id clash under vendor-complement (pre-existing, converges after resume); the doctor row and the output prefix (no split); any other refactor. Do not grow the patch beyond these items.
- By / date: Eduard Ralph / 2026-12-14

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 10 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

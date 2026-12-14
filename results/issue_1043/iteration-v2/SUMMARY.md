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

Issue #1043 adds opt-in concurrency for the Check reviewer and selected advisory leaves, preserves the serial default, and adds a `doctor` memory budget.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The proposal defines the width, serial fallback, cancellation and resume contract, and an executable acceptance test. The prior-art check covered merged history through the frozen base by all eight affected paths and checked 14 closed, unmerged PRs by touched file. No competing implementation surfaced (`brief.md:12`, `brief.md:21`, `brief.md:107`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the new test retained, all 29 cases loaded. The rendezvous showed that the pre-fix reviewer ran alone, and the suite reported 33 assertion failures (`template/tests/test_check_leaf_concurrency.py:241`, `gate-logs/C4-verify.log:398`). |
| C3 Change | PASS | The change stays within Check and its approved configuration and diagnostics. Both normal Check and recovery use the same entry point, and the default still takes the existing reviewer-first path (`template/src/pdca_harness/driver.py:118`, `template/src/pdca_harness/driver.py:191`, `template/src/pdca_harness/leaves.py:9994`). |
| C4 Verification (red→green) | PASS | The independent stash/pop replay went from 33 failures to all 29 tests passing. The frozen gate recorded the same result (`template/tests/test_check_leaf_concurrency.py:241`, `gate-logs/C4-verify.log:13`, `gate-logs/C4-verify.log:400`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the driver wait for safe teardown in both interruption windows. A descendant holding stderr after its leader exited delayed the sibling's exception for 9.5 seconds, and SIGINT between worker start and registration returned with the leaf child still alive (`template/src/pdca_harness/progress.py:535`, `template/src/pdca_harness/progress.py:540`, `template/src/pdca_harness/leaves.py:10107`, `template/src/pdca_harness/leaves.py:10114`). |
| T1 Structure | PASS | Gates still finish before any model leaf starts, and the new driver key ships in the rendered template and the configuration reference (`template/src/pdca_harness/driver.py:108`, `template/src/pdca_harness/config.py:790`, `template/pdca.toml.jinja:346`, `docs/09-configuration-reference.md:67`). |
| T2 Shape | PASS | Local docs lint, the 76-page render and link audit, and the workflow's relative-link and ADR checks passed. Both frozen docs logs also show the clean render and audit (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`). |
| T3 Runtime | PASS | The frozen run passed 61 root cases, including real release updates, and 4,062 driver cases with five skips. Local reruns hit the same installed `bwrap` trust failure with and without the patch, and this one-commit checkout had no release tag for local update replay (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3879`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The contribution gate records the deferral and runs the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Budget the fan-out that can occur on CHECKED resume. With advisory IDs `dup`, `dup`, `x`, `y` and width `all`, `doctor` printed no budget row, yet `x` and `y` reached a two-party rendezvous after the reviewer and `dup` were settled (`template/src/pdca_harness/doctor.py:538`, `template/src/pdca_harness/leaves.py:9969`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm representative Check rounds save enough time at the chosen width and fit the host's memory budget. Real local command leaves overlapped and both artifacts landed. This host had no systemd user bus, so the enforceable-cap case used the test seam and the live probe exercised the warning path (`template/tests/test_check_leaf_concurrency.py:786`, `template/src/pdca_harness/doctor.py:553`). |

The production-path scanner passed on replay. A separate BUILT-bundle run used the actual reviewer and advisory sandbox runners with local generic commands, and both artifacts were harvested in CHECKED. The focused cancellation test keeps the leader alive while a descendant holds its pipe, which leaves the post-exit drain uncovered. Its SIGINT test delivers the signal after the worker starts the leaf, without pinning the startup registration window (`gate-logs/C5-prod-path.log:10`, `template/tests/test_check_leaf_concurrency.py:528`, `template/tests/test_check_leaf_concurrency.py:657`).

For sign-off, on a representative host with a working systemd user session, configure the intended caps and run `pdca doctor`. Use `pdca run <issue_id>` on equivalent BUILT bundles at width 1 and at the intended width. Compare Check wall time and memory telemetry, then interrupt an in-flight single-lane Check and rerun it to confirm that only unfinished leaves restart (`docs/08-command-reference.md:107`, `template/pdca.toml.jinja:320`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1043 / check-leaves-concurrent

**Verdict: I could not refute the fix.** The red→green evidence holds up. The four findings below are all P3: gaps in test pinning and in the docs. None of them breaks the Invariant.

## What I tried to refute, and could not

- **The evidence.** I re-ran `cd template && PYTHONPATH=src python3 -m unittest tests.test_check_leaf_concurrency` at `$PDCA_TARGET`: 29 tests OK, as in the green leg. The red leg in `gate-logs/C4-verify.log` is a real behavioural red: the module loaded, 29 tests ran, and there were 33 FAIL (subtests) and no load error. Each red fails for the right reason: the leaves ran one at a time, there was no doctor row, `progress.cancel_scope` was missing, or the knob was `None`.
- **The production path.** The tests drive the real `driver.advance` → `leaves.run_check_leaves` → `_run_pooled`. Leg (e) spawns real children through `leaves._invoke_leaf_resilient` (`template/src/pdca_harness/leaves.py:1074`) and `progress.run_with_heartbeat`. Only the two sandboxed runners are stand-ins, and in one test `_invoke` is too, as the brief allows. I found no parallel re-implementation.
- **Mutation testing.** I ran it in a scratch copy, one hunk reverted at a time. Each of these turns the suite red:
  - the pre-attempt `raise_if_cancelled` (`leaves.py:1138`);
  - the backoff `cancel.wait` (`leaves.py:1190`);
  - the pre-spawn cancel check (`progress.py:310-311`);
  - the straggler sweep on cancel (`progress.py:519-520`);
  - the duplicate-id collapse (`leaves.py` `_check_width`).

  So the previous round's "untestable cancel point" findings are fixed.
- **The fix.** I looked for something that could break it and found nothing:
  - Every catch on the leaf path is `except Exception`, so `Cancelled` cannot be settled by mistake. The confinement check (`leaves.py:9014-9050`) is static, with no probe a Ctrl-C could kill into a settled "not spawned" log.
  - `lane` is a `threading.local` that each worker re-pins.
  - `assemble` sorts the advisory artifacts by name (`assemble.py:408`, `:590`), so the order of the summary does not depend on scheduling.
  - The width-1 path is the old two calls, byte for byte. I checked the reworded retry `print` string and it is identical.
- **The `bpo-45274` reason for polling `done` instead of joining threads** (`leaves.py:10061-10066`, `:10110`). This cannot be told apart on Python 3.14: replacing the poll with `Thread.join()` still passes. That is not a refutation; the risk is specific to Python 3.12 and T3 runs only 3.14.

## Findings

- NEEDS-HUMAN [impl] — **Three doctor-budget cases from the brief have no test that can fail** (P3). They are listed under Brief → Cases → Doctor budget:
  - `"N%"` caps (`template/src/pdca_harness/doctor.py:504-505`);
  - `"infinity"` read as no bound (`doctor.py:554`);
  - no `/proc/meminfo` → WARN (`doctor.py:547-549`).

  A concrete case: replace the `%` branch of `_cap_bytes` with `return 0` and all 29 tests still pass. Yet `leaf_memory_max = "60%"` with a reviewer and two advisory leaves at width 0 goes from `WARN … 110.5 GiB of 61.4 GiB RAM` to OK. Deleting the `infinity` test, or turning the `ram is None` WARN into `None`, also passes. Each case can be tested without depending on the host:
  - `"60%"` × 3 leaves is always more than RAM, so it must WARN; `"1%"` × 3 must be OK;
  - a leaf with `memory_max = "infinity"` must WARN "nothing bounds";
  - `_check_leaf_budget(cfg, None)` must WARN "host RAM unknown".

  The rubric says "a test must be able to fail".
- NEEDS-HUMAN [impl] — **The pool's two shared-state guards are not pinned by any test** (P3). They are the rubric snapshot taken before fan-out (`template/src/pdca_harness/leaves.py:10068`) and the run-wide memory-cap decision made before fan-out (`leaves.py:10070-10071`). Deleting either one leaves all 29 tests green. The rubric guard matters because `rubric.load` checks and then writes without atomicity: `snapshot.exists()` at `rubric.py:188`, then a truncating `write_text` at `rubric.py:249`. When no snapshot exists yet, a leaf that reads while a sibling is mid-write gets `""`. That leaf is then judged without the rubric while its sibling gets it, which is exactly what Brief → Cases → Shared writes rules out. The same holds for `progress._release` (`progress.py:525`): removing it also passes, because the escapee test (`test_a_process_outside_the_group_cannot_hold_the_round`) never blocks on it.
- NEEDS-HUMAN [impl] — **At width > 1, the output of a stream-less leaf is not fully prefixed, although the shipped docs say it is** (P3). For `generic` and `gemini` leaves, `run_with_heartbeat` leaves stdout on the terminal (`template/src/pdca_harness/progress.py:319-320`, "stdout stays live"). The child's stdout therefore reaches the terminal raw, without the prefix and mixed with its siblings' output. I probed this inside `progress.cancel_scope(ev, prefix="[gem] ")` with `sh -c "echo model-answer-on-stdout; echo note-on-stderr >&2"`. stdout read `model-answer-on-stdout` with no prefix; stderr read `[gem] note-on-stderr`. Brief leg (f) only requires stderr and heartbeat lines, so the test is right. But `template/pdca.toml.jinja:334-335` ("at width > 1 each leaf's terminal lines start with `[<id>] `") and the `cancel_scope` docstring (`progress.py:73-75`) promise more than that. The cheap fix is to narrow the wording to "tee'd stderr and heartbeat lines". Whether to also pipe stdout and prefix it (which turns the child's stdout from a tty into a pipe) is a separate decision for the human.
- NEEDS-HUMAN [impl] — **The Ctrl-C scope in the docs is still slightly wrong** (P3). `docs/09-configuration-reference.md:67` and `template/pdca.toml.jinja:337-339` say Ctrl-C cancels the round "where the round runs on the driver's own thread (`lanes = 1`, or a single bundle)". The rule is actually per wave: serial only when `cfg.lanes <= 1 or len(bundles) <= 1` (`flow.py:995`). A concrete counterexample: `lanes = 2`, a wave of two bundles, and one of them has already reached sign-off. The remaining single bundle still takes its Check on a `pdca-lane<N>` thread (`flow.py:1027-1031`, `:1073`), so Ctrl-C does not cancel its pool. Writing "a wave of one bundle" would fix it.

Note: running the suite in place at `$PDCA_TARGET` left `__pycache__/` directories under `template/src/pdca_harness/` and `template/tests/`. Both are gitignored and the source is unchanged. Every later experiment ran on a scratch copy with bytecode writing turned off.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 1043 / check-leaves-concurrent

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on the patched tree at `$PDCA_TARGET` (base a67a0a1 + patch). The diff is **clean on both lenses**. Nothing needs a human, and nothing needs to go back to Do. The notes below are informational and none is a defect.

## What was checked and found sound

- `template/src/pdca_harness/leaves.py:10044-10120` (`_run_pooled`): the lock covers both the check of `cancel`/`queue` and the pop. `cancel.set()` happens under the same lock when a job raises, so no queued job can start after a sibling has raised. `lane.set_current(slot)` runs on the worker thread. That is correct because `lane` is a `threading.local` (`lane.py:18`). Each job runs in its own `contextvars.copy_context()`. Waiting uses per-worker `done` events rather than `Thread.join`, which sidesteps the bpo-45274 join-after-interrupt hazard. The first exception is re-raised only after every started leaf has unwound.
- `template/src/pdca_harness/progress.py:35, 310, 461, 516-528`: `Cancelled` is a `BaseException`, and nothing on the leaf path catches it. I checked the `_invoke_leaf_resilient` `except Exception` (`leaves.py:1160`), `run_review` → `_run_review_sandboxed`, and `_run_advisory_sandboxed`. None has an `except BaseException` that would write a placeholder or settle a log. The only `except BaseException` near `_invoke` (`leaves.py:875`) is in the interactive branch, and `_check_width` (`leaves.py:9949-9950`) never lets that branch run at width > 1. So a cancelled leaf unwinds unsettled, as #369 requires.
- `template/src/pdca_harness/leaves.py:1138, 1186-1190`: the pre-attempt check and the event-aware backoff are correct. A cancelled leaf in backoff wakes up, and the next loop iteration raises before it spawns. The UNSETTLED record flushed at `:1175` stays in place. Both cancel points flagged in the previous round now have a test that can fail: the 2 s bound and `len(attempts) == 1` in `template/tests/test_check_leaf_concurrency.py:586-589`.
- `template/src/pdca_harness/leaves.py:9974-10010` (`run_check_leaves`): the width-1 path is the same two calls as before, so the default stays byte-identical. Selection is computed without writing (`_advisory_choice`). The decorrelation record is filed only when the chosen leaf starts (`_run_picked_advisory`, `:10035`). The resume path keeps the `only_missing` and `review_never_ran` semantics.
- `template/src/pdca_harness/doctor.py:510-581`: the budget row now goes through the runner's own `_check_width`. The interactive-reviewer case and the duplicate-id case that the previous round flagged therefore print no row (test at `test_check_leaf_concurrency.py:819-830`). `"off"` and `"infinity"` count as unbounded through `_leaf_memory_bound` (`leaves.py:358`) plus the `infinity` check. `_cap_bytes` covers every shape that `config._MEMORY_MAX_RE` (`config.py:42`) accepts.
- Shared state under threads: `leaves.py` and `progress.py` have no module-level mutable state apart from `_MEMORY_CAP_DECISION`, and `_run_pooled` settles that before fan-out (`leaves.py:10069-10071`). There is no `os.environ` or `os.chdir` mutation. `_reviewer_repo` writes only into each leaf's own sandbox (`leaves.py:7998`). The concurrent best-effort fetch in `_reviewer_target` (`leaves.py:7954`) is the race the brief explicitly tolerates.
- Reuse: `_when_needle` (`leaves.py:2250`) is pulled out of `_when_matches` instead of being copied into `_advisory_always_applies`. `_advisory_done` replaces the inline resume predicate. I found no existing byte-size or `/proc/meminfo` parser that `doctor._cap_bytes` or `doctor._host_ram` duplicates.

## Informational (no action required)

- `template/src/pdca_harness/leaves.py:10112-10116`: after the first Ctrl-C, the except branch waits on each worker's `done` with no timeout. A second Ctrl-C there re-raises while workers are still killing their groups. This is harmless: the workers are non-daemon threads with `cancel` already set, so interpreter shutdown joins them after their cancel paths finish. Mentioned only because the class docstring promises "once every started leaf has unwound".
- `template/src/pdca_harness/progress.py:537-539`: when a pooled leaf exits normally, `writer.join(timeout=5)` can in theory return with the writer still alive, leaving stdin unclosed. The group has already been swept at `:535`, so the write ends on EPIPE in practice. This is a negligible leak, not a bug.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make the driver wait for safe teardown in both interruption windows. A descendant holding stderr after its leader exited delayed the sibling's exception for 9.5 seconds, and SIGINT between worker start and registration returned with the leaf child still alive (`template/src/pdca_harness/progress.py:535`, `template/src/pdca_harness/progress.py:540`, `template/src/pdca_harness/leaves.py:10107`, `template/src/pdca_harness/leaves.py:10114`).
- [ ] T5 Judgment — Budget the fan-out that can occur on CHECKED resume. With advisory IDs `dup`, `dup`, `x`, `y` and width `all`, `doctor` printed no budget row, yet `x` and `y` reached a two-party rendezvous after the reviewer and `dup` were settled (`template/src/pdca_harness/doctor.py:538`, `template/src/pdca_harness/leaves.py:9969`).
- [ ] Validation — fitness-to-purpose — Confirm representative Check rounds save enough time at the chosen width and fit the host's memory budget. Real local command leaves overlapped and both artifacts landed. This host had no systemd user bus, so the enforceable-cap case used the test seam and the live probe exercised the warning path (`template/tests/test_check_leaf_concurrency.py:786`, `template/src/pdca_harness/doctor.py:553`).
- [ ] **Three doctor-budget cases from the brief have no test that can fail** (P3). They are listed under Brief → Cases → Doctor budget:
- [ ] **The pool's two shared-state guards are not pinned by any test** (P3). They are the rubric snapshot taken before fan-out (`template/src/pdca_harness/leaves.py:10068`) and the run-wide memory-cap decision made before fan-out (`leaves.py:10070-10071`). Deleting either one leaves all 29 tests green. The rubric guard matters because `rubric.load` checks and then writes without atomicity: `snapshot.exists()` at `rubric.py:188`, then a truncating `write_text` at `rubric.py:249`. When no snapshot exists yet, a leaf that reads while a sibling is mid-write gets `""`. That leaf is then judged without the rubric while its sibling gets it, which is exactly what Brief → Cases → Shared writes rules out. The same holds for `progress._release` (`progress.py:525`): removing it also passes, because the escapee test (`test_a_process_outside_the_group_cannot_hold_the_round`) never blocks on it.
- [ ] **At width > 1, the output of a stream-less leaf is not fully prefixed, although the shipped docs say it is** (P3). For `generic` and `gemini` leaves, `run_with_heartbeat` leaves stdout on the terminal (`template/src/pdca_harness/progress.py:319-320`, "stdout stays live"). The child's stdout therefore reaches the terminal raw, without the prefix and mixed with its siblings' output. I probed this inside `progress.cancel_scope(ev, prefix="[gem] ")` with `sh -c "echo model-answer-on-stdout; echo note-on-stderr >&2"`. stdout read `model-answer-on-stdout` with no prefix; stderr read `[gem] note-on-stderr`. Brief leg (f) only requires stderr and heartbeat lines, so the test is right. But `template/pdca.toml.jinja:334-335` ("at width > 1 each leaf's terminal lines start with `[<id>] `") and the `cancel_scope` docstring (`progress.py:73-75`) promise more than that. The cheap fix is to narrow the wording to "tee'd stderr and heartbeat lines". Whether to also pipe stdout and prefix it (which turns the child's stdout from a tty into a pipe) is a separate decision for the human.
- [ ] **The Ctrl-C scope in the docs is still slightly wrong** (P3). `docs/09-configuration-reference.md:67` and `template/pdca.toml.jinja:337-339` say Ctrl-C cancels the round "where the round runs on the driver's own thread (`lanes = 1`, or a single bundle)". The rule is actually per wave: serial only when `cfg.lanes <= 1 or len(bundles) <= 1` (`flow.py:995`). A concrete counterexample: `lanes = 2`, a wave of two bundles, and one of them has already reached sign-off. The remaining single bundle still takes its Check on a `pdca-lane<N>` thread (`flow.py:1027-1031`, `:1073`), so Ctrl-C does not cancel its pool. Writing "a wave of one bundle" would fix it.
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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the driver wait for safe teardown in both interruption windows. A descendant holding stderr after its leader exited delayed the sibling's exception for 9.5 seconds, and SIGINT between worker start and registration returned with the leaf child still alive (`template/src/pdca_harness/progress.py:535`, `template/src/pdca_harness/progress.py:540`, `template/src/pdca_harness/leaves.py:10107`, `template/src/pdca_harness/leaves.py:10114`).; T5 Judgment — Budget the fan-out that can occur on CHECKED resume. With advisory IDs `dup`, `dup`, `x`, `y` and width `all`, `doctor` printed no budget row, yet `x` and `y` reached a two-party rendezvous after the reviewer and `dup` were settled (`template/src/pdca_harness/doctor.py:538`, `template/src/pdca_harness/leaves.py:9969`).; **Three doctor-budget cases from the brief have no test that can fail** (P3). They are listed under Brief → Cases → Doctor budget:; **The pool's two shared-state guards are not pinned by any test** (P3). They are the rubric snapshot taken before fan-out (`template/src/pdca_harness/leaves.py:10068`) and the run-wide memory-cap decision made before fan-out (`leaves.py:10070-10071`). Deleting either one leaves all 29 tests green. The rubric guard matters because `rubric.load` checks and then writes without atomicity: `snapshot.exists()` at `rubric.py:188`, then a truncating `write_text` at `rubric.py:249`. When no snapshot exists yet, a leaf that reads while a sibling is mid-write gets `""`. That leaf is then judged without the rubric while its sibling gets it, which is exactly what Brief → Cases → Shared writes rules out. The same holds for `progress._release` (`progress.py:525`): removing it also passes, because the escapee test (`test_a_process_outside_the_group_cannot_hold_the_round`) never blocks on it.; **At width > 1, the output of a stream-less leaf is not fully prefixed, although the shipped docs say it is** (P3). For `generic` and `gemini` leaves, `run_with_heartbeat` leaves stdout on the terminal (`template/src/pdca_harness/progress.py:319-320`, "stdout stays live"). The child's stdout therefore reaches the terminal raw, without the prefix and mixed with its siblings' output. I probed this inside `progress.cancel_scope(ev, prefix="[gem] ")` with `sh -c "echo model-answer-on-stdout; echo note-on-stderr >&2"`. stdout read `model-answer-on-stdout` with no prefix; stderr read `[gem] note-on-stderr`. Brief leg (f) only requires stderr and heartbeat lines, so the test is right. But `template/pdca.toml.jinja:334-335` ("at width > 1 each leaf's terminal lines start with `[<id>] `") and the `cancel_scope` docstring (`progress.py:73-75`) promise more than that. The cheap fix is to narrow the wording to "tee'd stderr and heartbeat lines". Whether to also pipe stdout and prefix it (which turns the child's stdout from a tty into a pipe) is a separate decision for the human.; **The Ctrl-C scope in the docs is still slightly wrong** (P3). `docs/09-configuration-reference.md:67` and `template/pdca.toml.jinja:337-339` say Ctrl-C cancels the round "where the round runs on the driver's own thread (`lanes = 1`, or a single bundle)". The rule is actually per wave: serial only when `cfg.lanes <= 1 or len(bundles) <= 1` (`flow.py:995`). A concrete counterexample: `lanes = 2`, a wave of two bundles, and one of them has already reached sign-off. The remaining single bundle still takes its Check on a `pdca-lane<N>` thread (`flow.py:1027-1031`, `:1073`), so Ctrl-C does not cancel its pool. Writing "a wave of one bundle" would fix it.. Deferred, not addressed here: 10 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-14

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 10 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

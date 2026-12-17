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

Review of #1043, which adds opt-in concurrency for the Check reviewer and advisory leaves, preserves interrupted-round recovery, and budgets concurrent memory in `pdca doctor`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable overlap criterion, a reviewer-first default, and explicit outcomes for serial fallback, cancellation, resume, and memory warnings (`brief.md:12`, `brief.md:67`, `brief.md:85`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed and the new test retained, the reviewer timed out at the rendezvous because the baseline ran the leaves one at a time (`template/tests/test_check_leaf_concurrency.py:293`). |
| C3 Change | PASS | The opt-in reaches both fresh and resumed Check rounds, so the width and recovery rules apply on both normal entry paths (`template/src/pdca_harness/driver.py:118`, `template/src/pdca_harness/driver.py:191`). |
| C4 Verification (red→green) | PASS | The independent run produced 54 assertion failures across 46 tests on the base, then passed all 46 after restoring the patch, matching the frozen C4 evidence (`gate-logs/C4-verify.log:13`, `gate-logs/C4-verify.log:646`). |
| C5 Causal adequacy | PASS | Real command leaves overlapped, and the real-child cancellation test confirmed that the child exits, its interrupted attempt stays unsettled, and resume runs only unfinished leaves (`template/tests/test_check_leaf_concurrency.py:680`). |
| T1 Structure | PASS | Gate evidence is persisted before leaf launch, and the deterministic driver completes recovery before assembling the summary (`template/src/pdca_harness/driver.py:108`, `template/src/pdca_harness/driver.py:133`). |
| T2 Shape | PASS | Docs lint, the 76-page render, and its link audit passed independently and in both frozen docs gates. Copier produced valid TOML with the setting commented out (`docs/09-configuration-reference.md:67`, `template/pdca.toml.jinja:349`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The frozen run passed the 61-test root suite, including prior-release update compatibility, and the 4,079-test driver suite. The local driver rerun had one baseline-reproduced host failure (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:3880`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The contribution gate deferred its substantive audit to publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | The two requested regression tests each failed when their corresponding fix was disabled in memory, and the exercised sibling-cancellation policy matches the agreed scope (`template/tests/test_check_leaf_concurrency.py:343`, `template/tests/test_check_leaf_concurrency.py:1243`, `brief.md:182`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the latency gain justifies the combined memory demand and sibling cancellation on the intended hosts — local command leaves did overlap, and whether their configured caps can be enforced is host-dependent (`template/src/pdca_harness/doctor.py:571`, `template/pdca.toml.jinja:337`). |

- **Independent checks.** Three real generic command runners reached one rendezvous, emitted labelled stderr, and harvested all three artifacts. The production-import check resolved to the target package, consistent with the frozen scanner (`gate-logs/C5-prod-path.log:10`). The patch reverse-applied cleanly in check mode after restoration.
- **Host and tooling.** The local offline suite ran 4,079 tests with 19 skips and one failure. The installed sandbox bubblewrap copy and its directory are owned by UID 65534 here, so the existing trust check rejects the copy on both the stashed base and the restored patch (`template/src/pdca_harness/leaves.py:693`). The unmocked memory probe exercised the WARN path because `systemd-run --user --scope` could not enforce the caps on this host. The disposable target has no prior release tag, so prior-release update verification comes from the frozen T3 log.
- **Prior art.** Checked merged history at `a67a0a1` for all eight affected file paths and compared those paths against the 14 closed-unmerged PR file lists. The matching upstream issue was #1043. The downstream prototype is recorded in the brief (`brief.md:107`). [Issue #1043](https://github.com/eduralph/pdca-harness/issues/1043)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1043 / check-leaves-concurrent (round 5)

Scope of this pass: the round-5 rebuild, which the sign-off limited to two changes. (1) After the wait loop, raise a failed pooled prompt write and close stdin. (2) Add a test that pins the `_run_pooled` wait guard. Before writing anything I re-ran the evidence on a scratch copy of `$PDCA_TARGET/template`.

## Evidence re-run

- The green leg reproduces: `PYTHONPATH=src python3 -m unittest tests.test_check_leaf_concurrency` → `Ran 46 tests … OK`. The two round-5 tests also passed 6 out of 6 repeated runs, so they are not flaky.
- C4's red leg (gate-logs/C4-verify.log:646-649, 54 failures) reverts the whole feature. On its own it does not show that either round-5 guard matters, so I mutated each guard by itself with the rest of the patch in place:
  - `template/src/pdca_harness/progress.py:570` `if unfed:` → `if False and unfed:` makes `test_a_prompt_write_that_fails_once_the_child_exited_still_fails_the_attempt (width=0)` (`template/tests/test_check_leaf_concurrency.py:1223`) **FAIL**. The test reaches the real production path: the real `_invoke_leaf_resilient` → `run_with_heartbeat` → `_feed_stdin`. Its `held_writer` hook only delays the writer until the wait has reaped the child. That is the same order you get in production when a child exits before the writer thread is scheduled.
  - Dropping the post-wait `proc.stdin.close()` (`progress.py:575-576`) makes the same subtest **FAIL** (`child.stdin.closed`, test :1253).
  - `template/src/pdca_harness/leaves.py:10135` `while running or (queue and not cancel.is_set()):` → `while running:` makes `test_advance_returns_only_once_every_leaf_has_run` (test :310) **FAIL**, and nothing else fails. The race the test forces is real: `Thread.start()` returns before the worker takes the lock, so the main thread can see `running == 0` while the queue is still full.

## Refutation attempts

- **Spurious failures at width > 1 from the post-wait raise (`progress.py:570-577`).** I listed every exception `_feed_stdin` (`progress.py:602-617`) can record that the inline width-1 write would not raise. Nothing closes stdin while the writer is alive: `_release` closes a pipe only after its thread has finished (`progress.py:651-659`), and the post-wait close runs only after `_await_pipes` and the joins. EPIPE is `BrokenPipeError`, which is swallowed. So I found no input where width > 1 fails an attempt that width 1 passes. When the child exits early after reading part of the prompt or none of it, the writer gets a broken pipe and the attempt succeeds, the same as width 1. **Could not refute.**
- **Timeout or cancel racing an unfed write.** In the loop, the cancel check (`progress.py:472`) comes before the `unfed` check (`:474`). So a failed write that coincides with a cancel unwinds UNSETTLED, and on the next `advance` it settles as a UnicodeEncodeError, the same outcome as width 1. On the timeout path (`:484-486`) followed by the post-wait raise, the leaf raises the write error instead of returning `TIMEOUT_RC`. Width 1 raises it before any wait, so this matches. **Could not refute.**
- **A new hang from the stronger guard (`leaves.py:10135`).** The guard keeps waiting while `queue` is non-empty and `cancel` is clear. It could hang only if every worker died without taking a job. The only statement outside the worker's `try` that could raise is `lane.set_current` (`leaves.py:10108`), and that is a plain thread-local assignment (`lane.py:21-23`). When `t.start()` fails, the `except` arm sets `cancel` and waits only on `running`. **Could not refute.**
- **Width-1 byte-identity of the round's edits.** The post-wait `unfed` block and `_feed_stdin` run only when `cancel is not None` (`progress.py:438`). At width 1, `unfed` is always empty, so the new block cannot run. **Could not refute.**

## Notes (informational, not blocking)

- `template/src/pdca_harness/progress.py:616-617`: one mutant survives all 46 tests. If `_feed_stdin` closes stdin after a non-broken-pipe failure, the docstring promise at `:608-609` ("stdin is left open, so the child never reads part of a prompt, or none, as the whole of it") is broken, and the suite stays green. In practice the mutant changes no outcome. CPython's `TextIOWrapper.write` encodes the whole string before it writes any byte, so an encoding failure never leaves part of a prompt in the pipe. The failure is still raised, in the wait loop within 1 s or after the wait. Only an `OSError` other than EPIPE part-way through a write could make the difference visible. That is P3 at most and outside the scope this round was limited to, so I am not filing it as NEEDS-HUMAN.
- The C4 red leg for the width=1 subtest of the round-5 test (`test_check_leaf_concurrency.py:1245`, gate-logs/C4-verify.log:528-535) depends on timing. Before the fix, it goes red only if the un-waited `sh -c "exit 0"` has not exited yet when the attempt settles. This does not weaken the evidence: the width=0 subtest is the one that targets the fix, and it goes red deterministically under the targeted mutant above.

## Verdict

I tried to refute the evidence (by mutating each round-5 guard on its own), the fix (spurious width > 1 failures, cancel/timeout races, a new pool hang, width-1 drift) and the gate claims in check-gates.json (C4 and C5 pass, T3 suite OK). I could not refute any of them. Both round-5 changes do what the sign-off asked, and each has a test that fails without it. I have no NEEDS-HUMAN findings for this round.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1043 / check-leaves-concurrent (round 5)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency.
Every location below was checked on the patched tree at `$PDCA_TARGET`.

**Verdict: clean on both lenses. No NEEDS-HUMAN items.**

What I checked, with nothing to report:

- `template/src/pdca_harness/progress.py:570-577` (round-4 item 1). A prompt write that
  fails while the child is still running is raised in the wait at `progress.py:474-475`,
  and the existing handler kills the group and releases the pipes. When the write fails
  after the child has exited, the error is raised after `_await_pipes`, with stdin
  closed. `TextIOWrapper.write` encodes the whole string before writing anything, so a
  lone surrogate leaves no partial prompt behind.
  `template/tests/test_check_leaf_concurrency.py:1223` holds the writer back until the
  child has been reaped (exit 0, stdin never read), so this path really runs. It asserts
  the same SETTLED `UnicodeEncodeError` outcome at width 1 and width 0. From reading the code,
  removing the post-loop raise should turn the width-0 subtest red. I did not run that
  mutation.
- `template/src/pdca_harness/leaves.py:10135` (round-4 item 2). From reading the code,
  the mutant `while running:` should fail
  `test_advance_returns_only_once_every_leaf_has_run` (`test_check_leaf_concurrency.py:310`).
  I did not run it. For 0.5 s, `running == 0` while the
  queue is still full, so `advance` would return with no leaf started. The test also
  joins the stray threads under its patches, so a red run does not leak into later
  tests.
- `leaves.py:10106-10153` `_run_pooled`:
  - A worker takes a job and counts it in the same hold of the lock, and a failing leaf
    sets cancel in the same hold. So once a sibling has raised, no job is taken.
  - The Ctrl-C branch waits on `running`, not on `Thread.join`.
  - `lane.set_current` (`lane.py:21-23`) is a plain thread-local assignment, so a worker
    cannot die before its loop and leave the wait spinning.
- `leaves.py` `_check_width`, `run_check_leaves` and `_advisory_picks`:
  - At width 1, or when a round collapses to 1, the code makes the same two calls as
    before (`run_review`, then `run_advisory_leaves`).
  - Choosing the leaves writes nothing (`_advisory_choice`), and `_file_selection` runs
    only after the chosen leaf has run.
- `leaves.py` `_selected_with` and `doctor.py` `_check_leaf_budget`:
  - The case-folded field comparison agrees with `brief.field`, which lowercases the
    labels it looks up (`brief.py:122-130`).
  - `want in have` with the same field means that any brief selecting `spec` also
    selects `other`.
  - The stub-mode specs still take part in the id-collision test, as they do at runtime.
- `doctor.py` `_cap_bytes`: covers every form `_MEMORY_MAX_RE` accepts (`config.py:42`).
  `off` and `infinity` never reach it.
- `config.py` `check_leaf_concurrency_value`: checks for `bool` before `int`, and
  `Config.load` gives the only note (the runtime re-read uses `note=False`).
- Template and docs stay in step: the new key is documented, commented out, in
  `template/pdca.toml.jinja:326-349` and in `docs/09-configuration-reference.md:67`.
- Reuse: the runner reuses `run_review`, `run_advisory_leaves`, `_memory_cap_prefix`,
  `_leaf_memory_bound` and `state.leaf_ran_and_failed`, and does not duplicate them.
  `_when_needle` puts the needle logic in one place for `_when_matches` and
  `_selected_with`. I found nothing to simplify that would not reopen a point a previous
  round settled.

Gate evidence: T3 ran 4079 tests, OK (5 skipped). C4 was green post-fix (46 tests) and
red pre-fix (54 failures).
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Validation — fitness-to-purpose — Decide whether the latency gain justifies the combined memory demand and sibling cancellation on the intended hosts — local command leaves did overlap, and whether their configured caps can be enforced is host-dependent (`template/src/pdca_harness/doctor.py:571`, `template/pdca.toml.jinja:337`).
- [x] **Leaf set: duplicate or missing advisory `id`.**
- [x] **Leaf mode: interactive reviewer.**
- [x] **Cancellation: where a leaf is when it gets cancelled.**
- [x] **Lanes × interrupt: Ctrl-C when `advance` is not on the main thread.**
- [x] **Doctor inputs the row cannot see or cannot trust.**
- [x] **Knob values the peer parser treats differently.**
- [x] **The cancellation design rests on a false premise for stream-less leaf families, and the result breaks the brief's own invariant.**
- [x] **Leg (e) does not exercise the cancellation mechanism the brief designs.**
- [x] **The falsifiability mechanism cites a gate script that does not exist in the target.**
- [x] **The brief exceeds the thread's "done when" on scope, though the extra surface is declared rather than hidden.**
- [x] size backstop — this slice is behaving oversized: patch is 147 KB (threshold 125 KB); 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm merged and closed/rejected work by affected path — the brief records searches for the core files, and the supplied base has one synthetic commit with no history to corroborate those searches or extend them to all changed paths (`brief.md:107`, `template/src/pdca_harness/leaves.py:7968`).
- [x] C1 Spec — Confirm prior art by affected path before adopting the port. The brief records searches for a subset of the changed files, and the disposable target has one synthetic base commit and no closed-PR corpus. `brief.md:107`, `docs/05-check.md:1135`
- [x] **A sibling that always raises keeps the reviewer from ever finishing at width > 1, so the round's outcome depends on scheduling.** Probe setup:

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
- By / date: Eduard Ralph / 2026-12-14

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 10 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (#1043 sign-off): at width > 1 a sibling leaf that always raises cancels the reviewer on every resume, so check-review.md is never filed (width 1 files it). Consider cancelling siblings only on interruption (Ctrl-C/BaseException) and letting them finish on an ordinary Exception. P3.

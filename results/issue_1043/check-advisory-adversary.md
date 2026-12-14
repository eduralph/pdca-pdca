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

# Build notes: #1043 check-leaves-concurrent, iteration 5 (Do)

Target: eduralph/pdca-harness @ `main` `a67a0a1`, built in the `$PDCA_WORKTREE` worktree. Every
`path:line` below is on the patched tree (base + this `patch.diff`) unless it is marked *base*
(`a67a0a1`) or *v4* (base + `iteration-v4/patch.diff`).

| file | + | − | changed this round? |
|---|---:|---:|---|
| `docs/09-configuration-reference.md` | 1 | 0 | no (= v4) |
| `template/pdca.toml.jinja` | 24 | 0 | no (= v4) |
| `template/src/pdca_harness/config.py` | 33 | 0 | no (= v4) |
| `template/src/pdca_harness/doctor.py` | 124 | 0 | no (= v4) |
| `template/src/pdca_harness/driver.py` | 16 | 12 | no (= v4) |
| `template/src/pdca_harness/leaves.py` | 331 | 23 | no (= v4) |
| `template/src/pdca_harness/progress.py` | 264 | 34 | **yes**: item 1 (+8 lines, 2 comments reworded) |
| `template/tests/test_check_leaf_concurrency.py` (new) | 1489 | 0 | **yes**: items 1 and 2 (44 → 46 tests) |

## 1. Scope of this round

- **Starting point.** `iteration-v4/patch.diff` applied cleanly to `a67a0a1`, and I took it
  unchanged. The carry-forward limits this rebuild to exactly three items and says "Do not grow
  the patch beyond these items". So:
  - item 1 (a prompt-write failure dropped when the child exits first) is the only production
    change: `progress.py:570-577`, plus two comments, `:434-436` and `:607-609`;
  - item 2 (pin `_run_pooled`'s wait guard) is a test only;
  - item 3 (the cancel-on-error policy) is no change at all.
- **Untouched.** The docs, `pdca.toml.jinja`, `config.py`, `doctor.py`, `driver.py` and
  `leaves.py` are byte-identical to v4's. Everything `iteration-v4/build-notes.md` says about
  them still holds: the design, its rejected alternatives, and its residuals. The runner is
  `leaves.run_check_leaves` (`leaves.py:9987`) and `_run_pooled` (`:10061`). The cancel scope is
  `progress.py:35-107`. The knob is parsed by `config.check_leaf_concurrency_value`
  (`config.py:64`), held at `:477` and loaded at `:790`. The driver's two call sites are
  `driver.py:118` and `:191`.
- **Explicitly out of scope** (carry-forward): the `decorrelation` advisory-id clash under
  vendor-complement, splitting off the doctor row or the output prefix, and any other refactor.
  None of them was touched.

## 2. Item 1: a pooled prompt-write failure was dropped when the child exited first

**Cause.** The wait loop (`progress.py:471-493`) is unchanged from v4 and has the same line
numbers there.
- At width > 1 the prompt goes to the child from its own thread, `_feed_stdin` (`:602`). A
  failure other than a broken pipe goes into `unfed`.
- The wait loop looks at `unfed` only at the top of each pass (`:474-475`).
- Suppose the writer records its failure after that look, and the child then exits. Here the
  child exits 0 without reading stdin. `proc.wait` (`:492`) returns, the loop breaks (`:493`),
  and nothing looks at `unfed` again.
- `run_with_heartbeat` then returns rc 0. The attempt counts as a success and its artifact is
  filed, though the child never got its prompt.
- At width 1 the inline write raises before the wait begins, and the attempt fails. Same leaf,
  different outcome by scheduling: that is what the brief's Invariant forbids.

**Fix (`progress.py:570-577`), as the sign-off asked.** After the wait, `if unfed:` closes
`proc.stdin` and raises `unfed[0]`.
- **Placement.** The block sits after `_await_pipes` (`:562`), the joins (`:563-566`) and the
  stdout/stderr close (`:567-569`), not straight after the loop. Only once the writer thread
  has ended is its outcome final. It may still be on its way to the failure when the loop
  breaks.
  - The mutant `M1-check-before-writer-joined` puts the same block straight after the
    `try`/`except`, before the sweep at `:548`. Under it the test goes red (§5.2), so the
    placement matters.
  - After the stdout/stderr close, every pipe the leaf opened is closed when it raises.
- **stdin.** On a failure, `_feed_stdin` leaves stdin open, so a child that is still waiting
  never takes part of a prompt, or none, as the whole of it (`:607-609`). This child is gone,
  so the fd is closed before the raise. That is the sign-off's "close proc.stdin on that path".
  The close uses the same `contextlib.suppress(OSError, ValueError)` as `_feed_stdin`'s own
  closes.
- **Outside the setup/wait handler (`:519`), on purpose.** By `:570` the child has been
  reaped by the wait, its group swept (`:548-556`), and its pipe threads joined. So the
  `on_spawn` docstring's contract already holds: a failure after the spawn "goes on once the
  child … has been stopped and waited for" (`:294-302`). There is nothing left for the
  handler to stop.
- **Edge windows, unchanged by this round:**
  - A cancel while the writer is still alive still makes `_await_pipes` raise `Cancelled`
    first (`:620-636`). The leaf unwinds unsettled, as any cancelled leaf does.
  - A `timeout` child whose write failed raises the write failure rather than return
    `TIMEOUT_RC`. Width 1 raises the same failure before the wait, so before any timeout. No
    leaf passes `timeout`; only gates do.
  - A broken pipe is still no failure. It never enters `unfed` (`:613-615`), so a child that
    exits without reading its whole prompt is judged by its exit code, as at width 1.
- **Comments.** The `unfed` comment (`:434-436`) and `_feed_stdin`'s docstring (`:607-609`)
  now say the failure is raised "in its wait, or after it". `run_with_heartbeat`'s own docstring
  already says, without condition, that such a write "still fails the attempt" (`:307-310`). It
  is now true in both windows, so I left it as it was.
- **Cost:** 8 added lines, 4 of them comment. Two comments reworded.

**Test:** `PromptDelivery.test_a_prompt_write_that_fails_once_the_child_exited_still_fails_the_attempt`
(`test_check_leaf_concurrency.py:1223`). The child is `sh -c "exit 0"`: it exits 0 without
reading stdin, the sign-off's variant.

- **Why it needs a hold. Without one, the variant cannot fail.** I probed v4's
  `run_with_heartbeat` directly, inside a cancel scope, with that child and the lone-surrogate
  prompt. It raised in 300 of 300 runs: 2 × 100 on 3.14.4 and 100 on 3.12.15. Probe:
  `.cache/pdca-do/probe_unfed.py`.
  - On a GIL build the writer thread reaches the encode error in its first time slice, before
    the waiting thread's first look at `unfed`.
  - The window opens only when the writer is held up: a loaded host that deschedules it, or a
    free-threaded build.
  - So a variant that waits for the race to happen by itself would pass with or without the
    fix. The rubric's "a test must be able to fail" rules that out.
- **The hold.** `PromptDelivery._round` (`:1109`) gains an opt-in `held_writer`.
  - A patched `threading.Thread.start` (`:1135-1149`) recognises the real prompt writer. It is
    the thread whose target is `progress._feed_stdin`, looked up when the test runs, as the
    module docstring requires.
  - It lets the writer go on only once the leaf's own wait has reaped the child. The wait's
    `proc.wait` sets `child.returncode` and then breaks, with no further look at `unfed`. That
    puts the race in its losing order, deterministically.
  - The write, its failure, the settle and everything after it are the production code.
- **Asserts, at width 1 and at width 0:**
  - the leaf ran on the driver's thread if and only if the width is 1;
  - the hold engaged only at width 0, and the writer went on after the child had exited 0,
    unread. If CPython ever renamed `Thread._target`, this assertion would fail; it could not
    pass vacuously;
  - no watchdog kill;
  - exactly one attempt settled, with the child already exited;
  - the log is settled and names `UnicodeEncodeError`;
  - there is no artifact;
  - at width 0, the exited child's stdin is closed.
- **The existing tests are unaffected.** `held_writer` defaults to `None`, which passes every
  start straight through, so the three existing `PromptDelivery` tests behave as before (green).

## 3. Item 2: pin `_run_pooled`'s wait guard (`leaves.py:10135`)

This item has no production change. The guard is
`while running or (queue and not cancel.is_set())`.
- `running` counts a leaf only once a worker has taken it (`:10114`).
- A worker takes one only after `lane.set_current(slot)` (`:10108`).
- So with the mutant `while running:`, a round whose workers are still starting reads as over:
  - `_run_pooled` returns;
  - `advance` returns with no leaf run;
  - the workers then run the round behind its back.

**Test:** `Concurrency.test_advance_returns_only_once_every_leaf_has_run`
(`test_check_leaf_concurrency.py:310`), as the sign-off specified it.
- `lane.set_current` is patched to sleep 0.5 s on every thread but the caller, which means the
  pool's workers.
- The round is the reviewer plus two advisory leaves at width 0.
- At the moment `advance` returns, it records which leaves have started and which artifacts
  exist. It asserts all three of each.
- It also asserts that each leaf ran on a worker that went through the slow `set_current`. That
  ties the fault to the leaves. On base every leaf runs on the driver's thread, and the test
  fails there on that assertion.
- **Safety.** On the mutant the round runs on after `advance` returns. So the test joins every
  thread started during `advance`, inside the `with` block and under the stand-ins
  (`:337-340`). Otherwise a late worker could reach the real `_run_review_sandboxed` once the
  patch is gone, and spawn the configured `codex` reviewer.
- **Mutant `while running:`** → RED: `Lists differ: [] != ['a', 'b', 'reviewer']`, "advance
  returned before every leaf of its round had started". Red in 5 of 5 runs.

## 4. Item 3: the cancel-on-error policy, unchanged

No change. `_run_pooled` still cancels the siblings when any leaf raises
(`leaves.py:10118-10127`): the brief's Cases → Leaf outcomes rule, kept at sign-off.

## 5. Evidence

### 5.1 Red first

I wrote both tests before touching production, and ran them on v4's tree:
- the prompt test was RED at width 0: "the reader's attempt never settled: a prompt that was
  never written read as a success". Width 1 passed, as it should;
- the pool test was GREEN, because v4 has the guard. Its mutant is §5.2's last row.

After the fix both were green, and so were the rest of `PromptDelivery` and `Concurrency`.

### 5.2 Mutation sweep: each fix goes red on its own

The runner is `.cache/pdca-do/mutate5.py`.
- Each row is one anchored edit made in place. Only the test that should bind it runs, with
  `PYTHONDONTWRITEBYTECODE=1` (the stale-`.pyc` trap in v4's notes §3.2), and the file is then
  restored byte for byte.
- The sha256 of `progress.py` and `leaves.py` matched before and after every sweep.

| mutant (what is put back) | binding test | result |
|---|---|---|
| `M1-no-post-wait-raise` (v4's code) | prompt test | RED: "the reader's attempt never settled: a prompt that was never written read as a success" (5/5) |
| `M1-post-wait-raise-keeps-stdin-open` | prompt test | RED: "the leaf left the exited child's stdin open" |
| `M1-check-before-writer-joined` (the same block straight after the loop) | prompt test | RED: same message as row 1 |
| `M2-pool-waits-only-on-running` (`while running:`) | pool test | RED: `[] != ['a', 'b', 'reviewer']` (5/5) |

On the fixed tree, the two new tests passed 10 of 10 repeat runs.

### 5.3 Gates on the final patch

I ran this instance's own scripts the way the driver runs them:
- cwd is the instance root, with a timeout;
- `PDCA_WORKTREE` is set;
- `PDCA_BUNDLE` is a scratch dir, `.cache/pdca-do/bundle5/`, holding exactly this `patch.diff`
  and a copy of `brief.md`.

- **C4** (`engine/scripts/run-verify.sh`): **PASS**, "red without the fix, green with it".
  - Green: `Ran 46 tests in 19.412s OK`.
  - Red (production hunks reverted, `template/tests/*` kept): `Ran 46 tests in 102.185s
    FAILED (failures=54)`. There are 0 ERRORs and no load failure. 38 of the 46 tests fail; the
    54 includes subTests.
  - The 8 that pass on base are exactly v4's 8: the width-1 order and output, the three
    `SameArtifacts` legs, no row at width 1, no selection record ahead of the leaves, and the
    heartbeat cadence. The brief allows such legs to pass pre-fix.
  - Both new tests fail on base, as assertions:
    - the pool test: "width 0 must run each leaf on a worker that pinned the lane slot first";
    - the prompt test, width 0: "width 1 runs the reader on the driver's own thread, width 0 on
      a worker";
    - the prompt test, width 1: "unexpectedly None", meaning the attempt settled with the child
      still running. Base has no arm that stops a child with no session of its own when the
      setup fails; that is v4's width-1 arm, `progress.py:527-533`.
  - After the gate, all 8 files were byte-identical to base + patch. I compared blob hashes
    against a scratch index built from `a67a0a1` + `patch.diff`.
- **C5** (`run-prod-path.py`): PASS, "1 added driver-suite test(s) import the production
  package 'pdca_harness'".
- **T3** (`run-suite.sh`): rc 1. Every failure has an environmental cause, and each is one
  v4's notes (§3.1) traced to this sandbox.
  - **Driver suite:** `Ran 4079 tests in 195.101s FAILED (failures=1, errors=1, skipped=19)`.
    4079 is v4's 4077 plus the 2 new tests. No `test_check_leaf_concurrency` test is among the
    failures. The two failures are:
    - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
      `socket(AF_UNIX)` → `PermissionError: [Errno 1] Operation not permitted`;
    - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the installed `bwrap` is not
      trusted by the leaf rule.
  - **Root suite:** `Ran 56 tests … FAILED (errors=3)`, the same three as v4. All three are
    `PermissionError`s copying the sandbox's `.mcp.json` placeholder in the worktree root
    (`test_render_then_slice`, `test_render_cli_name`, `test_update_compat` setUpClass).
  - I did not repeat v4's clean-export root run (v4 §3.3). This round changed no file the render
    or `copier update` reads: no template, config or doc. The files they read are
    byte-identical to v4's, where the clean export passed `test_update_compat` (5/5) and
    `test_render_cli_name`.
  - The rendered project's own suite, the last step of `test_render_then_slice`, is the same
    driver suite T3 ran above.
  - After T3 the 8 files were still byte-identical to base + patch.
- **T2** (`run-docs-check.sh`): not re-run. No doc or template file changed since v4, where it
  was rc 0 (76 pages).
- **Not run:** T4-contribution and host-ci-docs. They read the PR body and the pushed tree,
  which the driver produces after Do.

### 5.4 Interpreters

The module is 46/46 on:
- 3.11.15, the `requires-python` floor (`template/pyproject.toml:10`);
- 3.12.15, CI's interpreter;
- 3.13.17;
- 3.14.4, the instance venv the gates use.

Each ran under `env -i PATH=/usr/bin:/bin` with only `TMPDIR`, `PYTHONPATH=src` and
`PYTHONDONTWRITEBYTECODE=1` set. Each took about 19.4 s. The hold's `Thread._target` and the
instance-level `run` override work on all four.

### 5.5 Commit-ready

The target's hooks (`.pre-commit-config.yaml`) are `forbid-machine-local-files` and two
`gitleaks` hooks.
- **`forbid-machine-local-files`:** none of the 8 paths matches its pattern.
- **`gitleaks`:** the hook's command (`gitleaks stdin --no-banner --redact
  --ignore-gitleaks-allow`) returns rc 0 on each final file and on `patch.diff`. I ran local
  v8.21.2; the hook pins v8.30.1.
- **Formatter and linter:** the repo configures neither.
  - Every added Python line in the patch is ≤ 100 columns.
  - Both changed files parse.
  - The test's new names are all used. `subprocess` was already imported and used.
- **Template and rendered output:** no config key, template or doc changed this round.
- **The patch itself:** `git apply --check` is clean against `a67a0a1`. Base + patch is
  byte-identical to the worktree for all 8 files.
- Nothing was committed, pushed or opened.

## 6. Self-refutation

**(a) Genuine red? Yes.**
- C4's red leg reverts every production hunk and keeps the test module. 38 of 46 tests fail as
  assertions, with no ERROR and no load failure. Both new tests are among them.
- Each of this round's two items was also reverted on its own, on the final tree (§5.2):
  - the post-wait raise put back to v4's code turns the prompt test red;
  - the guard reduced to `while running:` turns the pool test red.
- The stdin close and the placement after the writer's join each have a mutant that goes red,
  too.

**(b) Production path? Yes.**
- Both tests enter through `driver.advance(d, cfg)` → `leaves.run_check_leaves`, then
  `_run_pooled` at width 0 or today's path at width 1.
- The prompt test reaches the real `leaves._invoke_leaf_resilient` → `_invoke` →
  `progress.run_with_heartbeat`, with a real `sh` child. The writer is the real
  `progress._feed_stdin`; only its start is delayed.
- The pool test's leaves are the brief's patched seams (`_run_review_sandboxed`,
  `_run_advisory_sandboxed`). The pool, its workers, its queue and its wait are the real
  `_run_pooled`. Only `lane.set_current` is slowed, and the wrapper still calls the real one.

**(c) Fixture includes the fault? Yes.**
- **Prompt test:** the fault is a write that fails after the child exited. The test asserts the
  hold engaged, that the writer went on only after the child had exited 0, unread, and that the
  prompt really cannot be encoded: width 1 fails on it too. Without the hold the fault never
  occurs on this host (§2: 0 of 300), which is why the hold is there.
- **Pool test:** the fault is workers that have not yet taken a leaf when the runner first
  looks. The test asserts that every leaf ran on a worker that went through the 0.5 s
  `set_current`. On base, with no workers, that assertion fails.

## 7. Residuals for the human (not build work)

1. **Carried from v4 §5, unchanged:**
   - a real-terminal Ctrl-C walkthrough with `check_leaf_concurrency = 0`, `lanes = 1`;
   - multi-lane Ctrl-C is out of scope;
   - a width-1 unsessionized child Ctrl-C'd during the wait behaves as at base;
   - a process that escaped the group keeps its reader thread until it exits;
   - a stream-less family's stdout is unprefixed at width > 1;
   - systemd-host fitness of the doctor row (the tests use the `_resolve_memory_cap` seam);
   - the deferred findings in `deferred-findings.json`.

   The manual Ctrl-C steps are in `iteration-v4/build-notes.md` §5, item 1.
2. **The race item 1 closes is rare on a GIL build** (0 of 300 here). It is a real parity gap
   on a loaded host or a free-threaded interpreter, and that is why the test forces the order
   instead of waiting for it.
3. **Scratch files**, left for the harness to reclaim:
   - the worktree's gitignored `.cache/pdca-do/` holds `probe_unfed.py`, `mutate5.py`, the
     scratch indexes (`idx5`, `idx-v4`, `idx-chk`, `idx-final`), the scratch bundle
     `bundle5/`, and the C4 and T3 logs;
   - T3's driver-suite leg left one untracked file in the worktree,
     `template/.local/state/gh/device-id`, at 23:02:22, inside that leg's run. It is the `gh`
     CLI's device id, written by a pre-existing suite test that runs `gh` with its home or
     state directory under `template/`. Five suites set `HOME` or XDG state for `gh`; neither
     new test runs `gh`.
     - It is not in `patch.diff`, which is built from the patch's 8 paths only.
     - I left it in place, as the role says, rather than delete it. If publish stages the
       worktree wholesale rather than applying `patch.diff`, exclude it.

No external dependency outside the brief was needed (brief: "External dependencies: none"), so
there is no NEEDS-HUMAN marker.

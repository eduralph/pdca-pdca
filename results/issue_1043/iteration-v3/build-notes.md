# Build notes: #1043 check-leaves-concurrent, iteration 3 (Do)

- **Target:** `eduralph/pdca-harness` @ `main`, base `a67a0a1` (`a67a0a1aefca67602212203b6d8b4c3a1159ffa2`).
- **`patch.diff`:** 8 files. Production is +714/−41 over 7 files; the test is +1117 in a new file.

  | file | + | − |
  |---|---|---|
  | `docs/09-configuration-reference.md` | 1 | 0 |
  | `template/pdca.toml.jinja` | 24 | 0 |
  | `config.py` | 33 | 0 |
  | `doctor.py` | 121 | 0 |
  | `driver.py` | 16 | 12 |
  | `leaves.py` | 317 | 23 |
  | `progress.py` | 202 | 6 |
  | `template/tests/test_check_leaf_concurrency.py` (new, 38 tests) | 1117 | 0 |

- **Line references:** on the patched tree (`a67a0a1` + `patch.diff`) unless marked *base*. The `.py` modules are under `template/src/pdca_harness/`, and the test is `test_check_leaf_concurrency.py` (written `test:` below).

## 1. Starting point, and what changed since iteration 2

I started from iteration-v2's `patch.diff`, applied unchanged to `a67a0a1`, and reworked it for the iteration-2 carry-forward. The three approaches the carry-forward rejects are replaced, not re-submitted. Putting any one back makes the module go red (§4.3, rows A, B and C).

| v2 (rejected) | v3 |
|---|---|
| The post-exit drain ignores the cancel (v2 `progress.py:535`, `:540`). | `_await_pipes`, a cancel-aware wait for the pipe threads: called at `progress.py:543-548`, defined at `progress.py:592-608`. |
| The driver's thread registers each worker after `start()` returns and waits only on registered workers (v2 `leaves.py:10107`, `:10114`). | Each worker counts the leaf it takes, under the pool's lock. The driver's thread waits on that count, never on a thread (`leaves.py:10082-10134`). |
| The doctor prints no row if any advisory id is duplicated (v2 `doctor.py:538`). | The doctor counts each id once. It excludes only an id that never runs beside another leaf (`doctor.py:546-560`). |

The P3 findings got 9 new tests (29 → 38), and the docs were narrowed on three points: the prefix, the Ctrl-C scope and the doctor's scope.

The rest of v2 is kept as it was. I re-checked it this iteration:

- **Knob.** The parse is `check_leaf_concurrency_value` (`config.py:64-81`). The field is at `:477`, the load at `:790` and the constructor argument at `:967`. Accepted values are a non-bool int ≥ 0 or the exact string `"all"`. Anything else gets one note and reads as 1.
- **One runner.** `run_check_leaves` (`leaves.py:9977`) is called from BUILT (`driver.py:118`) and from the CHECKED resume (`driver.py:191`, `resume=True`). The `driver.py` comments the brief asks for mention the concurrent mode (`driver.py:115-117`, `:123-125`, `:168-172`).
- **Selection on the caller's thread before fan-out.**
  - `_advisory_picks` is at `leaves.py:9961`.
  - `_select_advisory` (`:9812`) is split into `_file_selection` (`:9829`) and `_advisory_choice` (`:9840`). The vendor-complement record is filed only after the round's leaves are counted, so an interrupted round files no claim ahead of its leaves (row M7).
- **Width.** `_check_width` is at `leaves.py:9926`. It collapses to 1 for an interactive reviewer and for colliding ids in the round.
- **Cancel scope** (`progress.py:35-107`):
  - every pooled child is sessionized (`:341`);
  - there is a check before spawning (`:317`);
  - the wait loop looks at the event at least once a second (`:468`, `:484`);
  - on a cancel it kills the group, sweeps stragglers and releases the pipes within a bound (`:518-532`);
  - the prompt is written from a thread (`:436-443`, `_feed_stdin` at `:582`);
  - the `[<id>] ` prefix goes on the tee'd stderr (`:427`), the heartbeat (`:511`), the sweep note (`:680`) and the retry note (`leaves.py:1179`).
- **Retry loop.** It checks the event before each attempt (`leaves.py:1138`) and waits out its backoff on the event (`leaves.py:1190`).
- **Lane and context.** Each worker pins the caller's lane slot (`leaves.py:10083`, `:10094`), as `flow.run_slot` does (*base* `flow.py:1052-1053`). Each job runs in its own copy of the caller's context, taken on the caller's thread (`leaves.py:10088`, `:10103`).

## 2. Carry-forward, item by item

### 2.1 C5 window (i): a pipe held after the leader exited delayed the sibling's exception

**Cause.** When a pooled leaf's child exits, the leaf takes the normal-exit path. It sweeps the group (`progress.py:542`), then joins its pipe threads and closes the streams (`progress.py:549-557`).

1. A process that left the group (via `setsid`) can still hold the child's stderr. The sweep cannot reach it, so the reader stays blocked in `read()`.
2. `close()` on a stream with a blocked reader waits for that reader. The comment kept from base at `progress.py:535-541` (*base* `:402-408`) records two ~5-minute hangs from exactly this.
3. The leaf was already past `run_with_heartbeat`'s wait loop, the only place that looked at the event, so it never saw the cancel.
4. Its worker therefore stayed busy and the round waited for it. The sibling's exception waited as long as the holder lived: 9.5 s in the adversary's probe, and 29.5 s with my 30 s holder (row A).

**Fix.** The fix applies only inside a cancel scope (width > 1). After the normal-exit sweep, the leaf calls `_await_pipes(pipes, cancel, label)` (`progress.py:543-548`, defined at `:592-608`).

- `pipes` holds every thread on the child's pipes: the stdout reader, the stderr reader and the prompt writer (`progress.py:381-443`).
- It joins each of them in slices of `_CANCEL_POLL` (1 s, `progress.py:54`). A thread that has finished moves it on to the next.
- If a thread is still alive after a slice and the event is set, it calls `_release(pipes)` and raises `Cancelled`.
  - `_release` (`progress.py:611-625`) joins for 2 s in all.
  - A pipe whose thread is still blocked is closed by a daemon `_close_after` once the holder lets go (`progress.py:628-632`).
- `Cancelled` is a `BaseException`. The leaf runners catch only `Exception`, so the leaf unwinds without a retry and without settling, and #369 re-runs it.

**Why it joins before it checks the event.** A reader that is only draining what an exited child left behind finishes inside its slice, even if the event is already set.

- A leaf whose child finished therefore keeps its output and its artifact (brief, Cases → Leaf outcomes: "after `_invoke` returned successfully … the leaf finished").
- Only a reader still blocked after a full slice is treated as unfinished. That can only be a reader blocked by a process outside the group. This follows the brief's Fail-closed rule: the leaf's outcome cannot be attributed to its own completed run, because its output is not all in.

**Behaviour without a cancel is unchanged.**

- With the event never set, `_await_pipes` waits as long as base's `close()` already blocked (as long as the holder lives), only interruptibly.
- At width 1 there is no scope (`cancel is None`), and the path is base's, line for line.

**Test:** `test_a_pipe_held_after_the_child_exited_cannot_hold_the_round` (test `:679-695`).

- The sleeper's child starts a `setsid` process that holds its stderr for 30 s, waits until that process has written its pid, and exits 0.
- `boom` raises only after the child has been reaped (`_cancelled_by_a_raise(..., exited=True)`, test `:544-591`, wait at `:568-572`). So the cancel finds the leaf past its wait loop, draining a pipe that no member of its group holds.
- The test asserts:
  - the child exited 0;
  - `advance` re-raises in under `STUBBORN_SECS` = 8 s;
  - the group is gone, the child ran in its own session, and no log is SETTLED;
  - the pipe is closed within 2 s of killing the holder (`_assert_cancelled(holder=…)`, test `:593-621`);
  - the resume re-runs exactly `boom` and `sleeper`.
- v2's drain fails this test (row A), and so does an `_await_pipes` without `_release` (row K).

### 2.2 C5 window (ii): SIGINT between a worker's start and its registration

**Cause (v2).** The driver's thread recorded each worker *after* `start()` returned, and on an interrupt it waited only for recorded workers. Suppose a `KeyboardInterrupt` landed while worker *k* was being started. Worker *k* may already have taken a leaf and spawned its child, but it was not recorded, so `advance` re-raised with that child still alive.

**Fix.** `_run_pooled` (`leaves.py:10047-10134`) no longer tracks threads.

- **Taking a leaf.** A worker holds the one lock while it checks the event and the queue, pops a job and increments `running` (`:10096-10100`).
- **Finishing a leaf.** In a single lock hold, the worker records any failure, sets the event and decrements `running`, then notifies (`:10108-10113`).
- **Waiting.** The driver's thread waits on that condition until `running` is 0 and nothing is left to take (`:10120-10122`).
- **Interrupt arm** (`:10123-10132`). It sets the event first, then waits until `running == 0`.

A worker increments `running` under the same lock under which it checked the event. So whichever thread the interrupt lands in, every leaf taken before the event was set is counted and waited for, and none is taken after it.

The driver's thread never calls `Thread.join`. On Python 3.12, a Ctrl-C that interrupts `join()` marks a thread stopped while it is still running (bpo-45274). A join-based wait fails the Ctrl-C test on 3.12.15, the interpreter CI uses (row N).

**Test:** `test_ctrl_c_while_the_runner_starts_its_workers_waits_for_their_leaves` (test `:839-895`).

- It wraps `threading.Thread.start`, and the wrapper calls the real `start` first.
- On the first `pdca-check-*` start made from the driver's thread, it waits until that worker's leaf has spawned its child. That leaf is the reviewer: a real `generic` sleeper running through `_invoke_leaf_resilient`.
- It then sends SIGINT to the main thread with `pthread_kill`. The interrupt lands inside the runner's start loop, which is the exact window.
- The test asserts:
  - the reviewer did not run on the driver's own thread, so a sequential run fails an assertion rather than passing vacuously;
  - the interrupt propagates within `CANCEL_SECS` = 5 s;
  - the sleeper and its group are gone, and no log is SETTLED;
  - `later` never started;
  - the resume re-runs exactly `reviewer` and `later`.
- v2's register-after-start pool fails it with "the sleeper's process outlived the cancel" (row B).

### 2.3 T5: the doctor must budget what a CHECKED resume can fan out

**Cause (v2).** The doctor applied the runtime's duplicate-id collapse statically, so any duplicated id meant no row. But the runtime collapses per *round*: `_check_width` (`leaves.py:9926`) is applied to that round's selected ids. Take ids `dup`, `dup`, `x`, `y` at width `all`. A CHECKED resume after `reviewer` and `dup` finished selects only `x` and `y` (`driver.py:191` → `run_check_leaves(resume=True)` → `_advisory_picks`, `leaves.py:9961`), and those two run together.

**Fix.** `_check_leaf_budget` (`doctor.py:514-600`) now counts the widest round the runner can run, a resumed round included.

1. **What it counts.** The command-mode reviewer, plus every command-mode advisory leaf counted *once per id*. For an id with several specs, the largest bound stands for the id (`doctor.py:582-583`).
2. **What it excludes.** Under the default selection, an id shared by two or more specs that *every* round selects (no `when`: `_advisory_always_applies`, `leaves.py:9754`, via `_when_needle`, `leaves.py:2250`).
   - Such an id never runs beside another leaf. Any round due it is due all of its specs, because they share one artifact and one error log, and the runner keeps that round to one leaf at a time (`doctor.py:546-556`).
   - An id with only *one* unconditional spec stays counted. A round whose other specs' `when` does not match selects one leaf of that id, and it can run beside the rest.
3. **Width.** The width is the runtime's own rule, `leaves._check_width(cfg, n, [])` (`doctor.py:559-560`). With no ids passed, only the static collapses apply: an interactive reviewer, or a set of one.

With `dup`, `dup`, `x`, `y`, the doctor counts the reviewer, `x` and `y`, and prints a "3 at once" row.

**Tests:**

- `test_a_shared_id_does_not_hide_what_a_resumed_round_runs_together` (test `:1049`) expects that row. v2's collapse fails it (row C).
- The runtime side is `Width.test_a_resumed_round_the_shared_id_is_done_in_runs_the_rest_together` (test `:336`).
  - It reaches CHECKED through `gates.run_gates` and files `check-review.md` and `check-advisory-dup.md`.
  - It then asserts that `x` and `y` meet at a 2-party rendezvous on resume.
- `test_one_leaf_at_a_time_prints_no_row` still covers two unconditional specs with one id and nothing else: no row. Keeping such an id in the count fails it (row C2).
- `test_conditional_leaves_with_one_id_count_once` (test `:1039`) gained a subTest for an id with one unconditional spec: it is counted once, not dropped.

### 2.4 P3: three doctor-budget cases had no test that could fail

- **`"N%"` bounds** → `test_percent_bounds_are_shares_of_host_ram` (test `:1058`). A 60 % bound on three leaves warns; a 1 % bound is OK. Reading `%` as 0 fails it (row D).
- **`"infinity"`** → `test_an_infinity_bound_is_no_bound` (test `:1065`), which expects the "nothing bounds" WARN. Treating infinity as a bound fails it with an OverflowError (row E).
- **No `/proc/meminfo`** → `test_unknown_host_ram_warns` (test `:1071`).
  - It goes through a new module constant `doctor._MEMINFO` (`doctor.py:491`), which `_host_ram` reads (`doctor.py:494`).
  - The test patches it with `create=True`. On the base tree the module then still loads, and the leg fails on its assertion (no row at all) rather than with an AttributeError.
  - Printing no row fails it (row F).

### 2.5 P3: the two pre-fan-out guards, and `progress._release`, were unpinned

- **`SharedState`** (test `:435-506`) has two tests:
  - `test_every_leaf_finds_the_rubric_snapshot_already_filed` (`:442`). Each leaf records whether `d/SNAPSHOT` existed when it started. Deleting the snapshot taken before fan-out (`leaves.py:10076`) makes all three False (row G).
  - `test_the_memory_bound_is_decided_once_on_the_drivers_thread` (`:458`). It runs the real `_invoke_leaf_resilient` with `true` children. The probe recorder on `_resolve_memory_cap` must run exactly once, on the driver's thread. Deleting the decision taken before fan-out (`leaves.py:10077-10079`) moves the probe onto a `pdca-check-*` worker (row H).
- **`_release`.** `_assert_cancelled` (test `:593-621`) now asserts that the sleeper's stderr pipe is closed.
  - Removing `_release` from the cancel arm fails with "left its child's stderr pipe open" (row I).
  - With a holder, the helper kills the holder and requires the pipe closed within 2 s. A `_close_after` that never closes fails it (row J), and so does `_await_pipes` without `_release` (row K).

### 2.6 P3: the docs over-promised the prefix

The `cancel_scope` docstring (`progress.py:64-86`), `template/pdca.toml.jinja:335-336` and `docs/09-configuration-reference.md:67` no longer promise more than leg (f) delivers.

- `[<id>] ` starts the tee'd stderr lines and heartbeat lines; the docstring adds the harness's retry and sweep notes.
- A stream-less family's stdout (`generic`, `gemini`) reaches the terminal unprefixed.

Piping and prefixing that stdout is a separate decision for the human (§6).

### 2.7 P3: the Ctrl-C scope in the docs

Both docs (`template/pdca.toml.jinja:337-341`, `docs/09-configuration-reference.md:67`) now say Ctrl-C cancels the round "where the round runs on the driver's own thread: `{{ cli_name }} run`, lanes = 1, or a flow wave of one bundle". They add that in a wave of several bundles on several lanes, Ctrl-C reaches the main thread rather than the lane running the round, so that round's leaves run to their own end. That is the per-wave serial rule, *base* `flow.py:995`.

The doctor sentence now reads "the widest round the setup can run, a resumed one included … no row when every round runs one leaf at a time" (`pdca.toml.jinja:344-348`).

## 3. Rejected alternatives, with their cost

1. **Collapse the runtime statically on configured duplicate ids, so v2's doctor would be right.** Rejected on behaviour, not size.
   - It would hold `x` and `y` to one at a time in *every* round, which contradicts the brief: the width collapses to 1 "for that round" (Cases → Leaf set).
   - Size is about even. That route needs ~3 lines in `run_check_leaves` to pass configured ids, plus test rewrites. The exclusion I chose is 6 lines: the counter at `doctor.py:546`, `:549-550` and `:554-556`.
2. **Fix window (ii) by recording each worker *before* `start()`.**
   - It still cannot tell whether a thread interrupted inside `start()` actually started. `join()` on a never-started thread raises `RuntimeError("cannot join thread before it is started")`, and telling the two cases apart needs the private `Thread._started` event.
   - The interrupt arm would still be a join loop, which is the bpo-45274 hazard on 3.12 (row N).
   - The worker-side count needs no recording at all, and it is the same size: the pool body is `leaves.py:10082-10134`, 53 lines.
3. **Block SIGINT on the driver's thread while starting workers** (`signal.pthread_sigmask`).
   - New threads inherit the creating thread's mask, and children forked from those threads inherit it in turn. `_posixsubprocess` restores the parent's mask in the child, so every leaf child would run with SIGINT blocked unless each worker unblocks it first.
   - It only moves the window. A SIGINT held while blocked arrives at the unblock, and the waiting logic must still know which leaves were taken.
   - Cost: about 6 lines (block/unblock around the start loop, plus an unblock in the worker), and it does not work on Windows. The count removes the cause instead.
4. **Bound the post-exit drain with a fixed timeout** instead of `_await_pipes`.
   - It changes the no-cancel path. A leaf whose child exited while a holder kept its pipe would have its outcome decided without all of its output, even when nothing was cancelled.
   - That breaks the Fail-closed rule, and it is not byte-identical to base at width > 1 for a run with no cancel.
   - Size is about the same: ~6 lines against `_await_pipes`'s 8 lines of body (`progress.py:601-608`).
5. **Check the event *before* the first join in `_await_pipes`.**
   - A leaf whose child exited cleanly just before a sibling raised, with its reader still flushing the last lines, would be thrown away and re-run on resume even though it finished.
   - Joining first costs at most one `_CANCEL_POLL` (1 s) of latency, inside the 5 s and 8 s bounds the tests assert. The two orders are the same lines in a different order.
6. **Absorb a second Ctrl-C during teardown** (catch `KeyboardInterrupt` in the interrupt arm's wait and keep waiting).
   - That would make the driver deaf to Ctrl-C for the length of the teardown: about 1 s poll + 2 s sweep grace + 2 s `_RELEASE_WAIT`.
   - Not done. A second Ctrl-C re-raises out of the arm. The workers are non-daemon threads with the event already set, so the interpreter's shutdown joins them while they run their cancel paths. See §6, item 3, for what that leaves open.
7. **Pipe and prefix a stream-less family's stdout.**
   - It turns the `generic`/`gemini` child's stdout from a tty into a pipe. That is a behaviour change the brief does not ask for, and the adversary named it the human's call.
   - Cost if wanted: ~15 lines in `run_with_heartbeat` (a third reader that prefixes lines, added to `pipes`), plus whatever the vendor CLIs do differently without a tty (buffering, colour, progress bars).
8. **A test-only parameter on `_host_ram`** instead of the `doctor._MEMINFO` constant.
   - `_host_ram` is reached only through `doctor.run(cfg)` (`doctor.py:1206`). A parameter would have to be threaded through `run()`'s signature, which changes the API.
   - The constant is 1 line, and `create=True` keeps the base-tree leg an assertion.

## 4. Evidence

### 4.1 Gates

These are this instance's scripts, run as the driver runs them: `PDCA_WORKTREE` set, the instance venv (Python 3.14.4), and a timeout.

- **C4** (`pdca-pdca/engine/scripts/run-verify.sh`): **PASS**, "red without the fix, green with it".
  - Green: `Ran 38 tests in 15.808s OK`.
  - Red (production hunks reverted, `template/tests/*` kept): `Ran 38 tests in 64.046s FAILED (failures=43)`. All are assertion failures, with no ERROR and no load failure.
  - 31 of the 38 tests fail; the 43 count includes subTests.
  - The 7 that pass on base assert things base already does:
    - the width-1 order (`test_width_one_runs_them_in_todays_order`);
    - unchanged width-1 output (`test_width_one_output_is_unchanged`);
    - leg (c), three tests in `SameArtifacts`, whose runs on base are both sequential;
    - "no row at width 1" (`test_one_leaf_at_a_time_prints_no_row`);
    - "no early selection record" (`test_an_interrupted_round_files_no_selection_record_ahead_of_its_leaves`).

    The brief allows this ("Legs (d) and (f), the width-1 half of (a), and the collapse-to-1 cases of (b) may pass pre-fix"). Two of the seven are bound by mutations instead: rows C2 and M7.
  - The worktree was byte-identical to base + patch after the gate.
- **C5** (`run-prod-path.py`): **PASS**, "1 added driver-suite test(s) import the production package 'pdca_harness'".
- **T2** (`run-docs-check.sh`): rc 0, "docs lint clean, site render + link audit clean" (76 pages).
- **T3** (`run-suite.sh`): rc 1. Every failure has an environmental cause.
  - **Root suite:** 56 tests, 3 errors. All three are `PermissionError` reading the sandbox's `.mcp.json` placeholder in the worktree root: `tests/test_render_and_run.py:43`, `tests/test_render_cli_name.py:63` (`copytree`) and `tests/test_update_compat.py:103` (`copy2`). §4.2 reruns these on a clean tree.
  - **Driver suite:** `Ran 4071 tests in 190.370s FAILED (failures=1, errors=1, skipped=19)`. Both failures reproduce the same way against base production code (an earlier run this iteration against an export of base `template/src`):
    - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`: `socket(AF_UNIX)` → EPERM in the sandbox (`template/tests/test_leaf_workspace_admission.py:776`);
    - `test_leaf_sandbox_install…test_real_installed_copy_nests`: `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` exists but the leaf rule does not trust it (`template/tests/test_leaf_sandbox_install.py:1299`).

### 4.2 Root suite on a clean export (what T3's root leg could not show here)

**Setup.** `GIT_INDEX_FILE=<scratch> git read-tree a67a0a1 && git apply --cached <output>/patch.diff`, then `checkout-index` into `.cache/pdca-do/patched-export/`.

- This export is base + the shipped `patch.diff`. All 8 files compare byte-identical to the worktree, which re-confirms that `patch.diff` matches what was tested.
- For `test_update_compat`'s `git archive <prior>`, I gave the export its own `.git`: `objects/info/alternates` pointing at the repo's object store, plus the 60 `v*` tags and HEAD = `a67a0a1`.
- The repo's root `.claude/settings.json` was left out; no root test reads it.

**Run.** The gate's own root-leg command, `python3 -m unittest discover -s <export>/tests -v`, with a timeout. Result: `Ran 61 tests in 186.827s FAILED (failures=1)`.

- **`test_update_compat`, all 5 tests: ok.** The prior release renders, instance edits are applied, `copier update` runs to this tree, there are no conflict markers, the merged config loads, and no model work is newly enabled.
- **`test_render_cli_name`: ok.** No bare `pdca <subcommand>` appears in any rendered `.jinja` output, including the new `pdca.toml` block, which uses `{{ cli_name }}`.
- **`test_render_then_slice`: FAIL.**
  - The rendered `pdca.toml` is valid TOML and the answers file is written.
  - The rendered project's own suite then ran `4071 tests … FAILED (failures=2, errors=1, skipped=31)`. That suite includes the new module, and none of its tests failed.
  - Two of the failures are the environmental ones from §4.1.
  - The third is `test_flow_slice.CliSurface.test_no_pdca_toml_is_clean_error_not_traceback` (rc 0 != 2). Its cause is environmental too:
    - the render test runs the rendered suite with `env = {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"}` (*base* `tests/test_render_and_run.py:79-86`), so there is no `TMPDIR`;
    - this sandbox makes `/tmp`, `/var/tmp` and `/usr/tmp` read-only, so `tempfile` falls back to the cwd. I checked this: `env -i PATH=/usr/bin:/bin python3 -I -c 'import tempfile; print(tempfile.gettempdir())'` prints the cwd;
    - the cwd is the rendered project, which has a `pdca.toml`. So `pdca status` finds it and exits 0.
  - Same render test on base `a67a0a1` (`git archive a67a0a1` into `.cache/pdca-do/base-export/`, no patch): `Ran 1 test … FAILED (failures=1)`. Its rendered suite ran `4033 tests … FAILED (failures=2, errors=1, skipped=31)`, with the same three tests (keyring socket, bwrap trust, `test_no_pdca_toml_is_clean_error_not_traceback`). So the failure is not caused by the patch.
  - 4033 on base against 4071 patched is exactly the 38 new tests, and they pass inside the rendered project too: `PATH=/usr/bin:/bin`, `PYTHONPATH=src`, no `TMPDIR`.

### 4.3 Mutation sweep: each production fix goes red on its own

A scratch driver (`.cache/pdca-do/mutate.py`) applies one exact, single-occurrence replacement to the patched tree. It runs the module under `timeout`, then restores the file and checks it is byte-identical by sha256. Every mutation below goes red on 3.14, except N, which is a 3.12-only hazard.

| row | mutation | first red test: message |
|---|---|---|
| A | post-exit drain blind to the cancel (v2's) | `test_a_pipe_held_after_the_child_exited…`: 29.46 s not < 8 |
| B | v2's pool (record after `start()`, wait on records) | `test_ctrl_c_while_the_runner_starts…`: sleeper outlived the cancel |
| C | v2's doctor (no row on any duplicated id) | `test_a_shared_id_does_not_hide…`: no row |
| C2 | doctor keeps an id that never runs beside another | `test_one_leaf_at_a_time_prints_no_row`: spurious WARN row |
| D | `%` bound read as 0 | `test_percent_bounds…`: OK instead of WARN |
| E | `infinity` treated as a bound | `test_an_infinity_bound…`: OverflowError |
| F | unknown RAM → no row | `test_unknown_host_ram_warns`: no row |
| G | no rubric snapshot before fan-out | `test_every_leaf_finds_the_rubric_snapshot…`: all False |
| H | no memory-bound decision before fan-out | `test_the_memory_bound_is_decided_once…`: probed on `pdca-check-…-0` |
| I | no `_release` in the cancel arm | `test_raise_cancels_the_real_sleeper…`: stderr pipe left open |
| J | `_close_after` never closes | `test_a_process_outside_the_group…`: pipe open after the holder let go |
| K | `_await_pipes` raises without `_release` | `test_a_pipe_held_after_the_child_exited…`: pipe open |
| M | driver waits on the queue only, not on `running` | `test_raise_cancels_the_real_sleeper…`: RuntimeError not raised |
| N | join-based wait instead of the count | 3.12.15: `test_ctrl_c_on_the_drivers_thread…`, sleeper outlived the cancel (green on 3.14, where join is safe) |
| M1 | backoff `time.sleep` instead of `cancel.wait` | `test_a_leaf_in_its_retry_backoff…`: 3.8 s not < 2 |
| M2 | no check before each attempt | same test: 3 attempts, not 1 |
| M3 | prompt written inline | `test_a_child_that_never_reads_its_prompt…`: 29.5 s not < 5 |
| M4 | no sweep on cancel | `test_a_descendant_that_ignores_sigterm…`: group member outlived |
| M5 | `_release` as a plain join + close | `test_a_process_outside_the_group…`: 29.5 s not < 8 |
| M6 | workers take jobs after the cancel | `test_a_leaf_still_queued_never_starts`: `b` started |
| M7 | selection record filed while counting | `test_an_interrupted_round_files_no_selection_record…` |
| M8 | no interactive-reviewer collapse | `test_interactive_reviewer_runs_the_round_one_at_a_time`: 3 != 1 |
| M9 | no sessionize in the scope | `test_raise_cancels_the_real_sleeper…`: child in the driver's session |
| M10 | no check before spawning | `test_a_cancelled_leaf_spawns_nothing` |
| M11 | interrupt arm does not set the event | `test_ctrl_c_on_the_drivers_thread…`: 30.0 s not < 5 |
| M12 | doctor counts one id's leaves apart | `test_conditional_leaves_with_one_id_count_once`: '2 at once' missing |
| M14 | retry note without the prefix | `test_a_leaf_in_its_retry_backoff…` |
| M15 | no lane pin in the worker | `test_workers_carry_the_callers_slot…`: None != 1 |
| M16 | no context copy | same test: `<unset>` != `run-1` |
| M17 | tee without the prefix | `test_width_above_one_prefixes…`: `x` != `[reviewer] x` |
| M18 | sweep note without the prefix | `test_a_descendant_that_ignores_sigterm…` |
| M19 | wait loop ignores the event | `test_raise_cancels_the_real_sleeper…`: 29.5 s not < 5 |
| M20 | wait not capped at `_CANCEL_POLL` | same test: 14.5 s not < 5 |

### 4.4 Interpreters and stability

- **Interpreters.** The module is 38/38 green on 3.14.4 (system), 3.12.15 (CI's interpreter, `render-check.yml`) and 3.13.17, each under `env -i PATH=/usr/bin:/bin`.
- **Repeat runs.** Five runs on 3.14 and five on 3.12 are all OK, at about 15.8 s each.
- **After the last edits.** `test_check_leaf_concurrency` + `test_check_resume` run 48 OK.

### 4.5 Commit-ready

The target's hooks (`.pre-commit-config.yaml`) are `forbid-machine-local-files` and `gitleaks`.

- **`forbid-machine-local-files`:** none of the 8 paths match its regex.
- **`gitleaks`:** `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` (the hook's own command) returns rc 0 on all 8 files. I ran local v8.21.2; the hook pins v8.30.1.
- **Formatter and linter:** the repo configures none. Every touched `.py` compiles and has no unused imports, and every added line is ≤ 100 columns, matching the file style.
- **Template render:** base and patched `pdca.toml.jinja` both render to valid TOML with identical parsed tables. The 24 added lines are all comments, so `[driver]` gets no `check_leaf_concurrency` key (opt-in).

## 5. Self-refutation

**(a) Genuine red? Yes.**

- The C4 red leg reverts every production hunk and keeps the test. It gives `FAILED (failures=43)` in 31 of 38 tests, all as assertions.
- Beyond the whole-patch revert, each production fix was reverted *on its own* (§4.3), and each made at least one test fail.
- That includes the three iteration-2 defects put back verbatim (A, B, C) and the three unpinned guards (G, H, I).

**(b) Production path? Yes.**

- **Entry points.** Every runtime leg goes through `driver.advance(d, cfg)` → `leaves.run_check_leaves` → `_run_pooled`, the shipped code. The doctor legs go through `doctor.run(cfg)`, and the knob legs through `Config.load`.
- **Cancellation.** Every leg that needs a child calls the real `leaves._invoke_leaf_resilient` → `_invoke` → `progress.run_with_heartbeat` with real `sh` children. That covers:
  - the cancellation legs and both Ctrl-C legs;
  - the retry-backoff leg;
  - the memory-decision leg, which uses `true` children.

  The retry loop, wait loop, sweep, release and error-log writer are all the shipped ones.
- **Patched seams.** The only seams patched are the brief's: `_run_review_sandboxed`, `_run_advisory_sandboxed` and `_resolve_memory_cap` (with `_MEMORY_CAP_DECISION` cleared around it). Two more are patched, and neither replaces production behaviour:
  - `doctor._MEMINFO` (`create=True`) points the real `_host_ram` at a missing file;
  - the `threading.Thread.start` wrapper calls the real `start` and only chooses *when* the SIGINT lands.
- **Ctrl-C.** It is a real SIGINT (`signal.pthread_kill` to the main thread with `default_int_handler`). The leg does not raise `KeyboardInterrupt` by hand.

**(c) Fixture includes the fault? Yes.** Each fault is in the fixture:

- **Window (i):** a real `setsid` holder of the exited child's stderr, alive when the cancel arrives. The test asserts the child exited 0 first.
- **Window (ii):** a real SIGINT that lands inside the runner's worker-start loop, after a worker's leaf has spawned. The test asserts the round did not run sequentially, so the window really occurred.
- **Leaving the group:** a descendant that ignores SIGTERM, a `setsid` escapee, and a child that never reads a prompt larger than the pipe buffer.
- **Settlement check:** it reads the real error logs through `state.leaf_ran_and_failed`.
- **Resume check:** it re-enters the real CHECKED dispatch.
- **Doctor:** unknown RAM reads a path that does not exist. The `%` and infinity cases go through the real `_cap_bytes` and `_leaf_memory_bound`.

## 6. Residuals for the human (not build work)

1. **Real-terminal Ctrl-C (manual).**
   1. In a rendered instance, set `[driver] check_leaf_concurrency = 0` and `lanes = 1`, with a command-mode reviewer and at least one command-mode advisory leaf (`generic` family, a long-running argv).
   2. Run `pdca run <id>` on a BUILT bundle and wait for `leaves: <id> — running N Check leaves, N at a time` (`leaves.py:10080`).
   3. Press Ctrl-C once.
   4. Expect `KeyboardInterrupt` within ~5 s, and no leaf process left (`pgrep -f <argv>`). `check-review.error.log` and the `check-advisory-*.error.log` files should be absent or unsettled.
   5. Run `pdca run <id>` again. It should re-run only the leaves that have no artifact.
2. **Ctrl-C when one wave runs several bundles on several lanes** is out of scope (brief, Cases → Lanes). Those leaves run to their own end. The docs say so.
3. **A second Ctrl-C during teardown** re-raises at once. The non-daemon workers, with the event set, still run their cancel paths while the interpreter shuts down. This follows from the design and is not tested. A *third* Ctrl-C during that shutdown join could leave a sessionized child alive.
4. **A process that escaped the group** keeps its reader thread and a daemon `_close_after` thread alive until it exits. Neither holds a lock the driver needs, and the leaf has already unwound unsettled.
5. **A stream-less family's stdout stays unprefixed.** Piping it is a human decision (§3, item 7). The brief's open question, "prefix only when width > 1", is also still open.
6. **Fitness to purpose on a systemd host.** Real memory caps via `systemd-run --user --scope`, and the doctor row against them. The tests use the `_resolve_memory_cap` seam, so the probe itself is not exercised here.
7. **Scratch files.** They are in the worktree's gitignored `.cache/pdca-do/`: the mutation driver, the base and v2 copies, both exports, scratch indexes and logs. They are left for the harness to reclaim.

No external dependency outside the brief was needed (brief: "External dependencies: none"), so there is no NEEDS-HUMAN marker.

# build-notes — issue 1043 / check-leaves-concurrent (iteration 2)

Target: eduralph/pdca-harness @ main, base `a67a0a1`. Every `path:line` below is on the
**patched** tree (base + `patch.diff`) unless marked "base".

## Starting point

The carry-forward names the rejected attempt (`iteration-v1/`). I applied its `patch.diff` to the
worktree as the starting point, then reworked every part the findings touch: the cancel path in
`progress.py`, the pool in `leaves.py`, the selection split, the doctor row and both config docs.
Nothing of v1's ThreadPoolExecutor runner, its up-front `_select_advisory` call or its
re-validating width code is left. The config parser (`config.py`) and the driver call sites carry
over unchanged apart from the resume docstring.

Before reworking, I reproduced all four C5 gaps against v1 with stdin-heredoc probes (each
`timeout`-wrapped, `PYTHONPATH=src`):

| # | v1 gap | v1 measured | after rework |
|---|--------|-------------|--------------|
| 1 | prompt write blocks cancel (1 MiB prompt, child never reads) | worker still alive 15 s after cancel | 0.0 s |
| 2 | descendant ignoring SIGTERM holds the pipe (`(trap '' TERM; exec sleep 25) & exec sleep 25`) | returned 24.0 s after cancel | 2.02 s, `_group_alive` False, sweep note prefixed `[p] ` |
| 2b | 2 + a 1 MiB prompt | — | 2.0 s, group gone |
| 3 | queued stub runs after the reviewer raised (width 2: reviewer raises at 0.2 s, `a` runs 1 s, `b` stub queued) | started `reviewer, a, b(stub)`; b's artifact written after the raise | started `reviewer, a`; no b artifact; `boom` re-raised |
| 4 | collapsed interactive width-0 round files the decorrelation note before any advisory call | note at width 0 with 0 advisory calls; none at width 1 | no note at either width; one stderr note explains the collapse |

## The change

**Config.** `[driver] check_leaf_concurrency` is a non-negative int, or `"all"` (= 0); the
default is 1.
- Parser: `template/src/pdca_harness/config.py:64` (`check_leaf_concurrency_value`). `bool` is
  rejected before `int`. Anything else gives one stderr note and reads as 1.
- Field: `config.py:477`. Parsed after `lanes`: `config.py:790`, with no env override. Passed to
  the constructor: `config.py:967`.

**One runner**, `leaves.run_check_leaves` (`template/src/pdca_harness/leaves.py:9974`).
- `driver.py:118` (BUILT) and `driver.py:191` (CHECKED resume, `resume=True`) both call it.
- At width 1, or in a round `_check_width` keeps at 1, it runs the **same two calls as base**
  (`run_review`, then `run_advisory_leaves`). Order, output, spawn rules and the selection record
  are therefore byte-identical, and the callers and tests that stand in for either still do.
- Counting a round's leaves reads its selection without filing it: `_advisory_picks`
  (`leaves.py:9958`) is pure, on top of `_advisory_choice` (`leaves.py:9840`).
- `_check_width` (`leaves.py:9926`) is the single width rule, read by both the runner and
  doctor. It returns `n` for 0, else `min(k, n)`, and 1 for an interactive reviewer (static, so
  every round) or for duplicate selected advisory ids.
- `_configured_width` (`leaves.py:9919`) re-reads the knob through the parser's own rule, so a
  value `setattr` on a constructed Config gets the same validation.

**Pool**, `_run_pooled` (`leaves.py:10044`).
- It runs `width` worker threads of its own over one deque of `(job, contextvars.copy_context())`
  entries.
- Before any thread starts: the rubric snapshot (`leaves.py:10068`), pre-resolution of the
  memory-cap decision for every command leaf, and one stderr line naming the leaves and the
  width.
- Each worker pins the caller's lane slot first (`leaves.py:10084`, as `flow.run_slot` does).
- Under one lock a worker either takes the next job or stops, if the cancel event is set
  (`leaves.py:10086-10089`). A job that raises appends its exception and sets the event under
  that same lock (`leaves.py:10095-10097`). So no job starts after a sibling raised, whenever
  the waiting thread notices.
- Each worker sets its own `done` event as its last act, after its leaf has unwound
  (`leaves.py:10100`). The waiting thread waits on those events in 0.5 s polls (`_POOL_POLL`,
  `leaves.py:10041`, `:10110`), which Ctrl-C always interrupts — never on `Thread.join` (see
  "Python 3.12" below). Its interrupt arm sets the same event (`leaves.py:10113`), waits for
  every started worker's `done` and re-raises. Otherwise it joins the finished threads and
  re-raises the first job exception.
- `_run_check_job` (`leaves.py:10123`) wraps each job in
  `progress.cancel_scope(cancel, prefix="[<id>] ")`.

**Selection record.**
- `_select_advisory` (`leaves.py:9812`) is now `_advisory_choice` (pure) plus `_file_selection`
  (`leaves.py:9829`, the unlink-and-write of the vendor-complement note). Its signature and
  behaviour are unchanged, so `test_autoiterate`'s direct callers still pass.
- The pool files the record as the advisory leaf starts (`_run_picked_advisory`,
  `leaves.py:10029`), which is exactly where the sequential path files it.

**Retry loop**, `_invoke_leaf_resilient` (`leaves.py:1074`).
- A cancel check before each attempt (`leaves.py:1138`).
- The backoff waits on the event inside a scope, and uses the same `time.sleep` outside one
  (`leaves.py:1190`).
- The retry note carries the leaf's prefix in the pool (`leaves.py:1179`); it is byte-identical
  outside the pool. This fixes the P3 "can't attribute the retry note".

**progress.py.**
- `Cancelled(BaseException)` at `:35`. The thread-local scope at `:49`, with `cancel_scope`
  `:64`, `current_cancel` `:84`, `line_prefix` `:90` and `raise_if_cancelled` `:97`.
- Inside `run_with_heartbeat`, and only inside a scope:
  - a pre-spawn check (`:311`);
  - sessionized whatever the stdio (`:334`);
  - the prompt is written by a thread (`:429`, `_feed_stdin` `:569`);
  - the wait loop checks the event every iteration (`:462`) and caps each wait at
    `_CANCEL_POLL = 1.0` s (`:477`), while the heartbeat keeps `interval` (`:482`);
  - on cancel it kills the group (`_terminate_group`), then sweeps survivors (`:520`, the #372
    sweep), then releases the pipe threads within `_RELEASE_WAIT = 2.0` s (`:525`, `_release`
    `:579`). A pipe whose thread is still blocked, because a process outside the group holds it,
    is closed by `_close_after` (`:596`) once that thread ends.
- Prefixes: the tee'd stderr (`:420`), the heartbeat (`:504`) and the sweep note (`:648`).
- Outside a scope, every one of these is the base code path.

**Doctor.** `_check_leaf_budget` (`template/src/pdca_harness/doctor.py:510`); row at
`doctor.py:1189`.
- No row when the knob is 1 (`:528`). Otherwise it counts the command-mode reviewer plus the
  command-mode advisories, **one per id** (the larger bound stands for a same-id pair, which
  never runs together), or one advisory under vendor-complement.
- The width comes from the runner's own `_check_width` (`:542`), fed the ids every round selects
  (no `when`). So an interactive reviewer, or duplicate unconditional ids, gives **no row**, as
  at run time.
- An uncapped or unenforceable leaf gives a WARN; the sum of the top-`width` caps × `lanes` >
  RAM gives a WARN; otherwise OK.

**Docs.**
- `docs/09-configuration-reference.md` row after `leaf_memory_max`.
- The commented block in `template/pdca.toml.jinja` after `# leaf_memory_max = "8G"`, inside
  `[driver]` and away from `lanes`. It ends `# check_leaf_concurrency = 1`.

## Carry-forward, item by item

**C5 1, the prompt write blocks cancel.** In a scope the prompt goes through a writer thread, so
the wait loop is reached at once. Killing the group breaks the write (EPIPE, suppressed), and
`_release` joins the writer.

**C5 2, a TERM-ignoring descendant.**
- `_terminate_group` waits on the **leader** only. The cancel arm then runs `_sweep_stragglers`
  over the group (TERM, 2 s grace, KILL), so the descendant dies and the reader reaches EOF.
- A process that left the group (its own `setsid`) cannot be killed by the group, so `_release`
  bounds the wait at 2 s and leaves that pipe to `_close_after`.
- Closing a `BufferedReader` while another thread is blocked reading it blocks on the buffer
  lock; that is why the close waits for the reader.

**C5 3a, a queued job ran after the reviewer raised.** v1 noticed the raise on the waiting thread
(`future.result`), so the raiser's own worker could take the next job first. Now the raiser's
worker sets the event (`leaves.py:10095-10097`) under the lock that guards every dequeue
(`leaves.py:10086-10089`). See the rejected alternative A1 below.

**C5 3b, the note was filed before any advisory call.** Counting is pure, and the record is filed
when the advisory leaf starts. A collapsed round takes the sequential path, which files it exactly
where base does.

**C5 4 / T5 / the doctor finding, a false WARN at serial width.**
- Doctor and runner share `_check_width`.
- The interactive collapse is **static** (every round), so doctor, which has no bundle, and the
  runner agree. This was a deliberate change from v1, which collapsed only when the reviewer was
  due. The cost is that a resumed advisory-only round with an interactive reviewer runs serially.
  That is performance only, on a rare path.
- Duplicate ids: doctor collapses when ids **every** round selects collide (no `when`). For
  conditional same-id leaves it counts the id once, which is still an upper bound.

**T5, docs promised Ctrl-C cancels with `lanes > 1`.** Both docs now say Ctrl-C cancels where the
round runs on the driver's own thread (`lanes = 1`, or a single bundle: `flow.py:995` runs the
bundles serially when `cfg.lanes <= 1 or len(bundles) <= 1`). Across lanes it reaches the main
thread, and the lane's leaves run to their own end, which matches Brief → Cases → Lanes.

**Untested retry cancel points.** Both are now bound by
`Cancellation.test_a_leaf_in_its_retry_backoff_unwinds_without_another_attempt`
(`template/tests/test_check_leaf_concurrency.py:549`).
- Setup: a real `_invoke_leaf_resilient` whose `_invoke` dies transient (`LeafError(1, …,
  produced=False)`, as the reviewer suggested), with a sibling raising 0.2 s into the 4 s backoff.
- Asserts: re-raise < 2 s, exactly one `_invoke` call, an UNSETTLED log holding attempt 1, the
  retry note prefixed `[flaky] `, and resume re-runs `boom` and `flaky`.
- Measured: with `time.sleep` restored, 3.8 s (red); with the pre-attempt check removed, 3 calls
  and a settled log (red).

**The KeyboardInterrupt arm.** The reviewer accepted a docstring line, but in the new design a
raising sibling no longer reaches that arm at all, since workers catch their own job exceptions.
So I added a real test: `test_ctrl_c_on_the_drivers_thread_cancels_the_round` (`:657`).
- It installs `signal.default_int_handler` for the test and `pthread_kill`s SIGINT to the main
  thread once the real sleeper is up.
- Asserts: KeyboardInterrupt out of `advance` within 5 s, the sleeper and its group gone, its own
  session, logs unsettled, and resume re-runs only the sleeper.
- The class docstring says which leg takes which arm.
- This leg is what caught the Python 3.12 defect described under Evidence.

**Code-review simplification, one width helper.** `_configured_width` + `_check_width`, used by
the runner and doctor. The duplicated v1 re-validation is gone.

**P3, `git archive` driver memory.** Out of scope (Brief → Scope "Out of scope": no change to a
leaf's sandbox / materialisation). Not touched.

## Rejected alternatives (with costs)

- **A1: ThreadPoolExecutor (v1) plus a start check inside each submitted job.** This is correct
  only if the check and the raiser's event-set share one lock and the raiser sets the event
  inside its own worker, before that worker returns to the executor. That is the same lock
  discipline as the own pool, spread over a submit wrapper and the executor's queue. I did not
  measure v1's size against this; `_run_pooled` here is 78 lines with docstring
  (`leaves.py:10044-10121`). I chose the own pool so the take-or-stop rule sits in one place
  (`leaves.py:10086-10089`) and there are no `shutdown(cancel_futures=…)` semantics to reason
  about on the Ctrl-C path. It also made the 3.12 fix (below) a per-worker `done` event rather
  than a fight with executor internals. This was not a cost call: both are correct.
- **A2: make `_terminate_group` itself sweep the group.** It has 2 call sites at base
  (`progress.py:365` timeout, `:399` interrupt arm, base lines). Its timeout path deliberately
  skips the sweep (`if sessionize and not timed_out`), so this would change gate-timeout behaviour
  and width-1 output (a new note, up to 2 s more) for every gate, against the "width 1
  byte-identical" contract. The chosen sweep is 2 lines (`progress.py:519-520`) inside
  `if cancel is not None`.
- **A3: always write the prompt from a thread.** That would save the `elif` branch (about 8
  lines). But the only `input_text` caller at base is `_invoke` (`leaves.py:901`), which spawns
  **every** headless leaf (builder, Plan leaves, reviewer, advisories). It would change the
  sequential spawn path for all of them, so it is rejected for the same contract.
- **A4: force-close the fds of blocked pipe threads** (`os.close`) to unblock readers. Closing an
  fd another thread is blocked on is racy (fd reuse can hand it to an unrelated open), so it is
  rejected in favour of a bounded wait plus a close after the thread ends.
- **A5: call `_select_advisory` inside the advisory job,** so the note is filed at start. The job
  list must exist before fan-out (vendor-complement picks one leaf), so the choice has to precede
  the jobs anyway, and this would select twice. The split is `_advisory_choice` +
  `_file_selection`, about 25 lines.
- **A6: keep the doctor's own copy of the collapse rules (v1).** That is exactly how the false
  WARN arose. Rejected for the shared `_check_width`.

## Evidence

**C4 gate**, re-run on the final patch (instance `engine/scripts/run-verify.sh`,
`PDCA_BUNDLE` = this output dir, `PDCA_WORKTREE` set):
`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- Green: `Ran 29 tests in 12.605s OK`.
- Red (production hunks reverted, test kept): `Ran 29 tests in 53.975s FAILED (failures=33)`.
  Every red is an assertion **FAIL**, with no ERROR and no load failure. The test imports only
  pre-existing modules, sets the knob by `setattr` / `Config.load`, and looks up
  `progress.cancel_scope` / `Cancelled` only at run time, with `self.fail` if they are missing.

**Mutation sweep:** each mutation is one exact single-occurrence replacement, the target test(s)
run under `timeout`, and the file is restored. sha256 of all five production files was checked
identical afterwards. All 20 were caught.

| # | mutation (patched tree) | caught by | how |
|---|---|---|---|
| M1 | backoff `cancel.wait` → `time.sleep` (`leaves.py:1190`) | retry-backoff leg | 3.80 s ≮ 2.0 |
| M2 | drop pre-attempt check (`leaves.py:1138`) | retry-backoff leg | 3 ≠ 1 attempts |
| M3 | prompt written inline in scope (`progress.py:429`) | never-reads-prompt leg | 30.0 s ≮ 5 |
| M4 | no sweep in cancel arm (`progress.py:520`) | SIGTERM-proof leg | group member outlived cancel |
| M5 | `_release` → plain `join(5)` + `close` (`progress.py:525`) | outside-the-group leg | 29.98 s ≮ 8 |
| M6 | worker takes jobs after cancel (`leaves.py:10087`) | queued leg | `b` started after the cancel |
| M7 | note filed while counting (`leaves.py:9967`) | interrupted-round note leg | note present |
| M8 | no interactive collapse (`leaves.py:9949`) | Width interactive + doctor no-row | 3 ≠ 1 in flight; WARN row |
| M9 | no sessionize in scope (`progress.py:334`) | main leg | session 0 ≠ pid |
| M10 | no pre-spawn check (`progress.py:311`) | CancelScope leg | "spawned after the cancel" |
| M11 | interrupt arm does not set the event (`leaves.py:10113`) | Ctrl-C leg | 30.0 s ≮ 5 |
| M12 | doctor counts same-id leaves apart (`doctor.py:536`) | conditional dup leg | "3 at once" |
| M13 | doctor ignores always-selected dup ids (`doctor.py:541`) | doctor no-row | WARN row printed |
| M14 | retry note unprefixed (`leaves.py:1179`) | retry-backoff leg | no `[flaky] ` |
| M15 | worker not pinned to lane slot (`leaves.py:10084`) | LaneIdentity | `None` ≠ 1 |
| M16 | no contextvars copy (`leaves.py:10091`) | LaneIdentity | `<unset>` |
| M17 | tee'd stderr unprefixed (`progress.py:420`) | OutputPrefix | `x` ≠ `[reviewer] x` |
| M18 | sweep note unprefixed (`progress.py:648`) | SIGTERM-proof leg | no `[sleeper] ` |
| M19 | wait loop ignores the event (`progress.py:462`) | main leg | 30.0 s ≮ 5 |
| M20 | wait not capped at `_CANCEL_POLL` (`progress.py:477`) | main leg | 14.5 s ≮ 5 |

M20 first survived, because `boom` raised before the sleeper reached `proc.wait`. I added
`IN_FLIGHT_SECS = 0.5` (`test_check_leaf_concurrency.py:60`) so the raising sibling cancels a
sleeper that is in flight, as in a real round. Two first-draft legs passed for the wrong reason:
the cancel beat the descendant's `trap` / `setsid`. They now wait for a readiness file the
descendant itself writes once it is hostile (`ready=` in `_cancelled_by_a_raise`).

M6, M11, M15 and M16 were re-run after the Python 3.12 rework below (new lines, same
verdicts: all RED). The join-based waiting that rework replaced is mutation M21+M22 (both
halves restored together): **RED under Python 3.12** (`the sleeper's process outlived the
cancel`) and green under 3.14, where CPython fixed the cause. Each half alone is green on
3.12 as well, as it should be: the stale "stopped" mark needs a Ctrl-C to interrupt a
`Thread.join` (M22's wait) *and* a later `Thread.join` to trust it (M21's arm).

### Python 3.12 — CI's interpreter

The target's CI (`.github/workflows/render-check.yml`, Python 3.12) renders the template
(`copier.yml` `_subdirectory: template`, `tests/` not excluded) and runs the rendered project's
`python -m unittest discover -s tests` (`tests/test_render_and_run.py:78-87`). So it runs this
module, the whole driver suite and the production code on **3.12**, with `PATH=/usr/bin:/bin`.

Running the module that way here (`env -i PYTHONPATH=src PATH=/usr/bin:/bin`, 3.12.15) showed
one real defect the 3.14 runs could not show.
`test_ctrl_c_on_the_drivers_thread_cancels_the_round` failed: KeyboardInterrupt left `advance` in
time, but the sleeper was **still alive**.

The cause is CPython 3.12's `Thread._wait_for_tstate_lock`. When a KeyboardInterrupt interrupts
`Thread.join`, the bpo-45274 handler releases the *running* thread's tstate lock and marks it
stopped. So the interrupt arm's `t.join()` returned at once while the worker was still killing
its group. In production that lets the driver exit, and `threading._shutdown` no longer waits
for a thread marked stopped, with a leaf's child alive in its own session. That is exactly the
orphan the cancel path exists to prevent.

The fix (`leaves.py:10082-10120`): workers set a per-worker `done` event in `finally`, and the
runner waits on those events, never on a join, until every started leaf has unwound. Now green
on 3.12.15, 3.13.17 and 3.14.4 (module + `test_check_resume`, CI-like env).

**Full offline driver suite** (`cd template && PYTHONPATH=src python3 -m unittest discover -s
tests`, under `timeout`): `Ran 4062 tests in 188.137s FAILED (failures=1, errors=1,
skipped=19)`. Both failures are environmental and reproduce identically on base (I ran them with
the production hunks reverted in place, then restored; hashes checked):
- `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
  AF_UNIX `socket()` → `PermissionError` (this sandbox).
- `test_leaf_sandbox_install…test_real_installed_copy_nests`: an optional real-host cell; the
  host's installed `bwrap` is not trusted under this sandbox's ownership mapping.

The same full suite under **Python 3.12.15** (CI's interpreter; `env -i PYTHONPATH=src
PATH=/usr/bin:/bin`), on the final code: `Ran 4062 tests in 179.675s`, with the same two
environmental failures and nothing else.

Suites that import or mock the changed code all pass: `test_check_resume`, `test_autoiterate`
(decorrelation tests calling `_select_advisory` directly), the doctor suites, the
progress/heartbeat suites and `test_leaf_sandbox_install:869` (which fakes
`run_with_heartbeat`).

**T2** (`run-docs-check.sh`): `docs lint clean, site render + link audit clean`. That is the same
lint and render that host-CI parity runs.
**C5** (`run-prod-path.py`): `1 added driver-suite test(s) import the production package
'pdca_harness'`.
**T3** (`run-suite.sh`) gave rc 1, and both halves are environmental.
- Driver suite: the same 4062 / 1 F / 1 E as above.
- Root suite: `Ran 56 tests, FAILED (errors=3)`, namely
  `test_render_and_run.test_render_then_slice`, `test_render_cli_name.test_namespaced_cli_name…`
  and `test_update_compat` setUpClass. All three
  die in `shutil.copytree(REPO, …)` / `copy2` on `Permission denied` for the sandbox's own
  placeholder files in the worktree (`.mcp.json`, `.claude/*`). They never reach the template, so
  they would fail identically on base inside this sandbox.
- Because those suites could not exercise the `pdca.toml.jinja` change here, I checked it
  directly, in memory with no files written, using the instance venv's jinja2:
  - the patched template parses;
  - base and patched both render (same context, `cli_name="pdca"`) to valid TOML (`tomllib`);
  - the rendered diff is exactly the 21 added lines, every one a `#` comment, ending
    `# check_leaf_concurrency = 1`;
  - `[driver]` has no `check_leaf_concurrency` key, so it stays opt-in.
- Worth re-running T3 outside this sandbox (CI, or at Check) for the render and update-compat
  legs.
**Commit hooks:** the target has no formatter. Secret guard:
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` gives rc 0 on all 8 touched files
  and on `patch.diff`. The local binary is v8.21.2; the hook pins v8.30.1.
- No path matches the `forbid-machine-local-files` regex.
- Lines ≤ 100 cols in all added code and test lines; the docs table row is Markdown.

## Self-refutation

- **(a) Genuine red? Yes.**
  - The C4 red leg reverts every production hunk and keeps the test: 33 assertion failures over
    29 tests, module loaded.
  - Each new cancel point also goes red **individually** when reverted (M1–M20 above), so no leg
    is carried by another hunk's revert. The 3.12 rework's join-based predecessor goes red under
    3.12, CI's interpreter (M21+M22).
- **(b) Production path? Yes.**
  - Every runner leg drives `driver.advance` (BUILT, then CHECKED for resume) through the real
    `run_check_leaves` → `_run_pooled` → `_run_check_job` → `cancel_scope`.
  - Only the two pre-existing sandboxed-runner seams are patched.
  - The cancellation sleepers run the real `_invoke_leaf_resilient` → real `_invoke` → real
    `progress.run_with_heartbeat` with real `sh` children. Only the retry-backoff leg stands in
    `_invoke`, to make a transient death, and that is the seam the loop under test calls.
  - The doctor legs call the real `doctor.run` with only `_resolve_memory_cap` patched, as the
    brief prescribes. Nothing is re-implemented in the test.
- **(c) Fixture includes the fault? Yes.**
  - The killed sleeper is a real 30 s child in its own session.
  - The hostile descendants are real and are confirmed hostile before the cancel (readiness file
    written after `trap '' TERM` / after `setsid`).
  - The 1.1 MB prompt really overfills the 64 KiB pipe.
  - The queued leaf is a real stub that would file its artifact instantly.
  - Ctrl-C is a real SIGINT delivered to the main thread.
  - The transient death really enters the 4 s backoff, as shown by the flushed attempt-1 record.

## Residuals for the human

- **Real-terminal Ctrl-C** sends SIGINT to the whole foreground process group. The test covers
  the two halves separately: the driver side (`pthread_kill` to the main thread → interrupt arm)
  and the child side (asserting each pooled child runs in its own session, `os.getsid(pid) ==
  pid`, so the terminal's SIGINT cannot reach it).
  - Optional manual check: with `check_leaf_concurrency = 0`, `lanes = 1` and two command
    advisory leaves, press Ctrl-C mid-Check.
  - Expect: `advance` stops within about 2 s; `ps -eo pid,pgid,cmd` shows no leaf children; the
    next `run` re-runs only the leaves without an artifact.
- **Ctrl-C across lanes (`lanes > 1`)** does not cancel the lane's pool. Its leaves run to their
  own end. This is base lane behaviour, kept as the brief scopes it out, and both docs now say
  so.
- **Escaped processes:** a reader thread blocked on a pipe held by a process that left the group
  outlives the leaf until that process exits. It is a daemon thread, and the pipe is closed then
  (`_close_after`).
- **Thread-start window:** a Ctrl-C landing inside `Thread.start()` itself (microseconds) can
  leave that one worker unwaited. It sees the event set, so it ends at its first cancel point. The
  workers are non-daemon, so interpreter exit still waits for it.
- **Housekeeping:** the suite/gate logs and a throwaway git index (used to `git apply --cached
  --check` the patch against `a67a0a1`) were written under the sandbox's `$TMPDIR`. I did no
  cleanup, per the harness rule.
- **Stray untracked file in the worktree:** `template/.local/state/gh/device-id`. It is not in
  `patch.diff` (the patch lists its 8 files by name). An existing suite test ran the real `gh`
  during my HOME-less, CI-like (`env -i`) 3.12 run, and `gh` resolved `~/.local/state` against
  the cwd. It is `gh`'s telemetry device id, not a credential. Safe to delete; I did not, per the
  harness's no-cleanup rule. Do not commit it.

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

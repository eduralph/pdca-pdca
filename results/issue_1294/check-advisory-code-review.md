# Advisory code review — unfinished-gate-run-holds-the-bundle (#1294)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited below was checked against `$PDCA_TARGET`. The gate log shows the root and driver suites passing (4514 tests, OK).

I found **no correctness defects that need a human or another Do round.** These paths came through clean:

- **Record lifecycle.** `open_window`/`_take`/`_undo`, `Window.close`/`_drop`/`_keep`.
- **All-or-nothing settle.** `settle_all` writes back removed records on a stop or an interrupt.
- **Fail-closed reads.** `_absent`, `_now`, `found`, `_against`.
- **Fingerprint conversion.** The `_mark`/`_bare` digests agree with `do_safety._content`, and the `whole` tuples built in `gates._Watch.arm` match them.
- **Gate-watch hooks.** `close`, `refused`, `abort`, `_clean` and `_line`.
- **New-exception handling.** Every new raiser of `unfinished.Unsettled` I traced has a handler or an isolation wrapper:
  - `signoff.record` / `ensure_needs_human_item` / `reopen_needs_human_item`: handled in `cli._signoff`, in `flow._apply_decision`, and per row in `cleanup.run`'s broad `except` (`template/src/pdca_harness/cleanup.py:668`).
  - `autoiterate.write_decision`: handled in `flow._maybe_auto_iterate`.
  - `driver.advance`: handled in `driver.run_issue`.
- **Empty sign-off chunk.** A chunk that ends up empty after the `unsettled` filter is safe: `leaves.run_signoff_batch` returns early on `[]`.

Two advisory notes, neither blocking:

- `template/src/pdca_harness/unfinished.py:291-296` (`_left`), reached from `template/src/pdca_harness/hold.py:542`, so from **every** `state.state` call (`template/src/pdca_harness/state.py:522`), in a run and outside one:
  - **Problem:** `_left` runs `os.listdir()` on `<bundle root>/.unfinished-beats/` only to learn whether the directory exists, then throws the listing away.
  - **Why it grows:** no `.lock` or `.settling` file is ever deleted (module docstring, `:52-53`). The directory therefore gains two entries for each bundle that ever had a gate run and never shrinks. Every state read, including each one in `flow`'s pass loops and in `pdca status`, then lists that ever-growing directory.
  - **Suggested fix:** an `os.stat` with the same `FileNotFoundError → []` branch keeps the fail-closed answer for any other `OSError`.
  - **Caveat:** if failing to *list* an unreadable (but traversable) records directory is a deliberate signal (see `UnreadableIsNotAbsent.test_nor_is_one_in_a_bundle_root_that_is_shut`), keep `listdir`. In that case, say so in the docstring.
  - Low severity, efficiency only.
- `template/src/pdca_harness/unfinished.py:704`, `:716-719` (`settle_all`):
  - **What happens:** it holds the process-wide `_GUARD` RLock across `_claim`, which can wait up to `_PATIENCE` (5 s) for another process's `.settling` lock.
  - **Effect:** `_live` takes `_GUARD` too (`:403`). With `lanes > 1`, every other lane thread's `state.state` → `hold.held` → `found` stalls for that wait.
  - **Severity:** the stall is bounded (one shared deadline per call) and only happens when another command is settling the same record at that moment. It is correct, just a possible hiccup in throughput under contention.
  - **No change asked:** the docstring at `:109-111` gives the reason for serialising (emulated `flock` drops the process's own lock on any close), so this is noted only so nobody tunes `_PATIENCE` up without seeing this.

No NEEDS-HUMAN items. In particular, I am not filing the slice's own known gaps (dependents' lines, the post-accept commands, the archived-record naming in `_recorded`), because the brief puts them out of scope.

<!-- pdca:leaf-complete -->

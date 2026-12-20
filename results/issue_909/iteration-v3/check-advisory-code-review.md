# Advisory code review — issue #909 (gate run writes only driver-captured evidence)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All `path:line` references are on the patched target at `$PDCA_TARGET` (`template/src/pdca_harness/…`).

## Result

**I found no correctness defect the patch introduces, and nothing needs a human.** What I checked:

- **Callers.** `run_gates` is the only caller that passes `hold_inputs` / `log_dir` (`gates.py:256-260`). `run_gates_dry`, the working-tree re-gate and the integration re-gate (`gates.py:506`, `:537`, `:552`) hold nothing and write no logs, as on the base. So the `hold is None` + `log_dir` branch of `_held_rows` (`gates.py:781-789`) is never reached.
- **Order of exit steps.** `with rows_on, _held_rows(…)` (`gates.py:694`) runs the sweep first, then writes the logs, and only then releases the lane lock. A row that raises, or a `BundleChanged`, skips the log write. That matches the docs.
- **When the hold is taken.** `before_row` runs before the base-ladder read of `brief.md` and before the confirm re-run (`gates.py:1451-1452`, `:1525-1526`). The hold is taken after `_snapshot_patch` and `for_gate`, so the settled snapshot and anything the tree build wrote are held as pre-run input.
- **Driver order.** Check runs `run_gates` before the leaves, one step after another (`driver.py:108-120`). No reviewer or advisory leaf writes into the bundle while the gates run, so a legitimate artifact cannot be taken out by mistake. The shipped gate scripts (`engine/scripts/run-verify.sh`, `scripts/checks/test_exercises_production.py`) only read `$PDCA_BUNDLE`.
- **Clean run.** `_finalize` adds `bundle_writes` only when it is non-empty (`gates.py` `_finalize`), so the record and logs of a clean run keep the base's shape. The `CLEAN_EXPECTED` byte-compare cell covers this.
- **`run_settled`.** It writes the settled-round logs at `gates.py:367-369`, before the `_identity` discard check at `:370`. The base wrote those logs inside the loop anyway, so this is not a regression.
- **Edited suites.** The rewrites in `tests/test_flow_slice.py`, `tests/test_host_ci.py` and `tests/test_verify_base.py` only move each probe file beside the bundle, into the test's own `mkdtemp` root. Their assertions are unchanged, so they still fail if the export or lane contract breaks. The C4 log shows the new cells red without the fix and green with it, and T3 (root and driver suites) passed.

## Findings

- (P3, efficiency, no action needed) `template/src/pdca_harness/gates.py:1027` — `_InputHold.restore()` calls `do_safety._fingerprint` on **every** top-level entry. That hashes the full content of `iteration-v*/`, `sources/` and an earlier run's `gate-logs/`, and it runs before each row, before each confirm attempt and once more at the sweep. A bundle with many archived iterations therefore re-hashes its whole history about (rows + 2) times per Check. That is small next to the gate commands (T3 alone took 440 s here), so I'm noting it, not asking for a change. If it ever matters, one cheap pre-filter is to compare `lstat` (inode, size, mtime_ns, ctime_ns) and hash only on a mismatch. It has to stay conservative, because ctime cannot be set back.
- (P3, reuse, optional) `template/src/pdca_harness/gates.py:904` (`_lstat_or_none`) and `:912` (`_make_movable`) overlap with helpers that already live in `do_safety` (`_lmode`, `_lstat_id`, and the read-only handling around `_scrub_planted`). They are small and correct. Folding them into `do_safety` would leave one copy of the "make a row's read-only tree movable" rule for #976, #920 and #909, but that is cleanup, not a defect.

Clean on both lenses apart from the two optional P3 notes above.

<!-- pdca:leaf-complete -->

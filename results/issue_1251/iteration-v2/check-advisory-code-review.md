# Advisory code review: issue 1251

No finding needs a human decision or another build round. I found no correctness bug on a normal path, and two minor notes.

## Findings

- `template/src/pdca_harness/gates.py:654` — **minor, needs two faults at once.** `shutil.rmtree(part, ignore_errors=True)` can fail silently. If one row's log write was cut off, another row's log was kept, and this removal also fails, the function returns at `gates.py:655` with an empty note. The kept directory then still holds `.part/<id>.log`, cut off and not mentioned. I reproduced this with a write that raises ENOSPC and a stubbed `rmtree`. The branch where no log was kept does report leftovers, so the two branches differ. The effect is small: the row's `log_error` still says its log was not written, and the leftover is in a hidden subdirectory, not beside the whole logs. Optional fix: add the leftover to the note, and print the note when `log_dir` is set too.
- `template/src/pdca_harness/flow.py:2733` — **wording nit.** The extra line for another target always reads "re-gate UNVERIFIABLE on another target too". When the stop itself is FAILED, "too" suggests that the first target was also unverifiable. Dropping "too" fixes it.

## What I checked

- **Round 1 findings are both addressed.** A log cut off by a full disk is written aside and never lands among the kept files, and an earlier row's log of the same name survives. The "verdict could not be read" text and the missing-fact fallbacks are now asserted on the printed STOPPING line.
- **The tests exercise the fix.** I re-ran `tests.test_regate_evidence`: 30 tests pass on the patched target. On a scratch copy with production at the base commit, the run reports 29 failures, all assertion failures with no import errors, matching `gate-logs/C4-verify.log`. That count includes subtests, so it is consistent with the (f) regression guards passing on both sides.
- **Check's own logs are unchanged.** `_write_logs` and `_write_gate_log` default `shown` to `gate-logs`, and clearing the directory still depends on `log_dir`, so the new `collect` path never clears anything.
- **Verdict and ordering.** Logs are written after the last row and after `_finalize`, only when `overall` is not `pass`. The commit is read before the first row. The scan's ranking and early exit are unchanged.
- **Fix count.** `_fixes_on_line` counts only bundles recorded as carried, filtered to the red target, and falls back to the wording that makes no claim.
- **Reuse.** The patch extends the existing log writer and does not add a second one. I found no duplicated helper worth replacing.

Not re-run: the full driver suite. `gate-logs/T3-suite.log` records it as OK (4812 tests, 5 skipped).

<!-- pdca:leaf-complete -->

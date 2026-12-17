# Advisory code review — issue 1043 / check-leaves-concurrent

Lens: correctness bugs the patch introduces, and reuse / simplification. Every cited line is in the patched target tree at `$PDCA_TARGET`.

**What holds.** I traced the cancel path end to end and it is sound:

- `Cancelled` is a `BaseException`. The retry loop in `_invoke_leaf_resilient` catches only `Exception` (`template/src/pdca_harness/leaves.py:1161`), so a cancelled leaf unwinds without settling its error log.
- `_run_review_sandboxed` and `_run_advisory_sandboxed` have no broad handlers, so they cannot swallow it either.
- In `run_with_heartbeat`, the cancel check sits inside the `try`, so `_terminate_group` runs before the readers are joined and the pipes closed (`template/src/pdca_harness/progress.py:479-490`).
- The pool's `except BaseException` sets the event, cancels the jobs that have not started, waits for the started ones and re-raises the original exception (`leaves.py:10012-10017`).
- Lane slots are thread-local (`lane.py:18`), so pinning them per worker is required, and the patch does it at `leaves.py:9998`.
- Selection runs once, on the calling thread, before the pool starts.

Gates C4 and T3 are green.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/doctor.py:527-539`: the doctor budget does not apply the interactive-reviewer collapse that the runner applies (`leaves.py:9919-9922`). Take `[leaves.reviewer] interactive = true` with `check_leaf_concurrency = 0` and two advisory leaves. Doctor computes width 3 and prints a "Check leaf memory budget" row. It can be a WARN, for example "nothing bounds the concurrent total". At run time the round always collapses to width 1. The brief says "width 1 (the default, or collapsed to 1): **no row is printed**". A spurious WARN also fails `doctor --strict` for a mode that can never run. The interactive flag is static config, so doctor can see it, unlike `when` or duplicate ids. Fix: return `None` when `cfg.reviewer.interactive` and the reviewer is counted. Add a case to `MemoryBudget` (`template/tests/test_check_leaf_concurrency.py:443`). Severity P3.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:1182-1189` and `leaves.py:1139`: no test can fail on two of the new cancel points. The first is the backoff wait on the event (`cancel.wait(delay)` instead of `time.sleep`). The second is the check before each attempt. Leg (e) (`test_check_leaf_concurrency.py:319`) cancels only a leaf that is inside `run_with_heartbeat`'s wait loop. If either branch reverted to `time.sleep` or lost its check, the suite would still pass. A cancelled leaf in backoff would then sleep out the delay and spawn one more attempt before unwinding. Brief → Cases → Leaf outcomes lists both points. The rubric says "a test must be able to fail". A cheap test: a generic leaf that exits non-zero with `transient=True`, with the event set during backoff, asserting that `Cancelled` arrives promptly and the record stays unsettled. The KeyboardInterrupt-in-main-thread arm of `leaves.py:10012` is also exercised only through a sibling's `RuntimeError`, which takes the same `except` branch. That is acceptable, but it is worth one line in the test docstring. Severity P3.
- `template/src/pdca_harness/leaves.py:9915`, `leaves.py:9957`, `template/src/pdca_harness/doctor.py:522`: simplification. `check_leaf_concurrency_value(getattr(cfg, "check_leaf_concurrency", 1), note=False)` re-validates a value that `Config.load` already normalised to an `int ≥ 0` (`config.py:790-791`). It does so three times on every Check beat and doctor run. This is defensible because tests set the attribute with `setattr`. A single `_check_width(cfg)` helper in `leaves.py`, which doctor already imports lazily, would remove the repetition. Not a bug.
- `template/src/pdca_harness/leaves.py:9957-9974`: note, no action needed. When a non-1 knob collapses to width 1, the round builds the job list, throws it away and calls `run_advisory_leaves`. That runs `_select_advisory` a second time, so the vendor-complement decorrelation note is unlinked and rewritten. The result is idempotent and the docstring says so (`leaves.py:9946-9949`). Running the jobs already built (`for j in jobs: j.run()`) would avoid the second selection. The cost would be the run-review/run-advisory seams that the docstring says it keeps on purpose. The current choice is reasonable.

No correctness defects in the core pooled runner, the cancel scope, the sessionize change, the line prefix or the knob parsing beyond the items above.

<!-- pdca:leaf-complete -->

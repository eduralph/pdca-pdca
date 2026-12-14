# Adversarial review: issue 1043 / check-leaves-concurrent (iteration 4)

I tried to refute the red→green evidence, the fix, and the `overall: pass` in `check-gates.json`. I re-ran the module at `$PDCA_TARGET`: 44 tests pass in about 19 s on Python 3.14.4. I then ran 17 targeted mutations against a scratch copy of the target source. 15 were killed. The one survivor that matters is below.

## Finding

- NEEDS-HUMAN [impl] — **No test pins the guard that keeps the Check pool from returning before its leaves start (P3).**
  - **Where:** `template/src/pdca_harness/leaves.py:10135`, `while running or (queue and not cancel.is_set()):`.
  - **The mutation:** I changed that line to `while running:`. All 44 tests still pass.
  - **Why it matters:** the `queue` clause is the only thing that stops the driver's thread from seeing `running == 0` before any worker has taken a job at `leaves.py:10110-10113`.
  - **What I observed:** I patched the existing `lane.set_current` seam (`leaves.py:10108`) to sleep 0.5 s on worker threads, then ran 3 leaves at width 0:
    - Production: `driver.advance` returned after all three leaves ran.
    - Mutant: `advance` returned with **zero leaves started**. The workers then ran the *real* `_run_review_sandboxed` after the caller had moved on. It printed "advisory review unavailable (reviewer leaf failed …)", and any exception from those leaves would have been lost.
  - **Why the existing tests miss it:** the only test that controls worker start-up (`tests/test_check_leaf_concurrency.py:983`) covers the Ctrl-C arm. That arm waits on `while running` alone (`leaves.py:10143-10145`), so the normal arm's guard is never exercised. A worker almost always takes its first job before the driver reaches the wait.
  - **Cheap fix:** add exactly the patch above as a test. Assert that every leaf has started, and every artifact exists, when `advance` returns.
  - **Related, smaller gap:** never setting `waiting = True` (`template/src/pdca_harness/progress.py:470`) also leaves the module green. That flag is what keeps a width-1, non-sessionized (`generic`/`gemini`) child out of the new `proc.kill()` branch at `progress.py:527` on Ctrl-C. Without it, today's Ctrl-C behaviour at width 1 changes and no test notices.

## Refutation attempts that failed

- **C4 evidence** (`gate-logs/C4-verify.log`):
  - The red leg loaded the module and failed 51 subtests as assertions: "waited 5s at the rendezvous alone", "want one stderr note", "width 0 must run the leaves on worker threads". It was not a load failure.
  - The legs patch only the existing seams `leaves._run_review_sandboxed` and `leaves._run_advisory_sandboxed`.
  - The cancellation legs go through the real `_invoke_leaf_resilient` (`leaves.py:1138`, `:1190`) and the real `run_with_heartbeat`.
  - I found no tautology and no mocked-away defect.
- **Mutations the module catches:**
  - field-blind or reversed `_selected_with` (`leaves.py:9754`, `doctor.py:556`);
  - no `_await_pipes` (`progress.py:611`);
  - `_release` as a no-op;
  - no `unfed` check (`progress.py:474`);
  - `_feed_stdin` closing stdin on failure (`progress.py:594`);
  - no kill of an unsessionized child on setup failure (`progress.py:527`);
  - no lane pin (`leaves.py:10108`);
  - no context copy;
  - no prior-note unlink in `_run_picked_advisory` (`leaves.py:10042`);
  - `_CANCEL_POLL = 15`;
  - no interactive collapse in `_check_width` (`leaves.py:9936`);
  - stdin flushed but not closed;
  - the prefix dropped from the sweep note and from the retry note.
- **Prompt-write divergence** (`progress.py:474`): I paired a child that exits 0 without reading stdin with a prompt that cannot be encoded. I expected width > 1 to succeed where width 1 fails. It did not: 20 of 20 runs raised `UnicodeEncodeError` at width > 1, as at width 1, because the encode fails before the wait loop's first check. No divergence.
- **Advisory `id = "decorrelation"` under vendor-complement** (`leaves.py:10053`): the post-run `_file_selection` deletes the leaf's fresh artifact at width 0. But at width 1 the CHECKED resume also unlinks it and re-runs the leaf (`leaves.py:9835`). After the second `advance`, both widths end in the same state with the same single re-run. This collision existed before the patch, so I have not filed it.
- **Shared state across workers:**
  - The rubric snapshot (`leaves.py:10090`) and `_MEMORY_CAP_DECISION` are settled before fan-out.
  - `hold._RUN` is a contextvar that nothing on the Check-leaf path writes, so the per-job context copy loses nothing.
  - `guard._SHIM_DIRS` is used only by the builder.
  - `_reviewer_repo` and `sandbox_path` only read; `families._warned` costs at most a duplicate note.
  - No race found.
- **Doctor budget** (`doctor.py:514`): I checked the interactive collapse, duplicate ids plus resume, vendor-complement, `infinity`/`off`, and whether field-name case matches how `brief.field` lowercases. I found no case where it misses a WARN.
- **Docs Ctrl-C scope:** checked against `flow.py:995` and `flow.py:1073`. The wording is accurate now.
- **Width 1 byte-identical:** the reworded retry note produces the same bytes, and `line_prefix()` returns `""` outside a scope.
- **`check-gates.json`:** I found no unwarranted claim. C4 and T3 (4077 tests OK) hold. C5's "imports the production package" is weak evidence on its own, but the legs above do drive production code.

<!-- pdca:leaf-complete -->

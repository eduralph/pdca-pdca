# Adversarial review: issue 1043 / check-leaves-concurrent

**Verdict:** I could not refute the fix or its red→green evidence. I found three gaps for the builder (one doctor/runtime mismatch, one untested cancel point, one doc overclaim) and two notes that need no action in this PR. Paths are relative to `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — **The doctor row ignores the runtime's collapse to width 1.** `template/src/pdca_harness/doctor.py:527-538` counts the command-mode reviewer and every command advisory. It never applies the two collapses the runner makes at `template/src/pdca_harness/leaves.py:9919-9928`: an interactive reviewer, and duplicate advisory ids. The brief (Cases → Doctor budget) says: "width 1 (the default, or collapsed to 1): **no row is printed**".
  - **Failing case, reproduced in a scratch copy:** set `check_leaf_concurrency = 0`, `[leaves.reviewer] mode="command", interactive=true`, two command advisories, and no `leaf_memory_max`. `_check_leaf_budget` returns `WARN "… runs 3 Check leaves at once, but reviewer (no memory_max); a …; b … — nothing bounds the concurrent total"`. At runtime the same config runs one leaf at a time. Two advisories with `id = "dup"` give `WARN "… runs 2 Check leaves at once …"` the same way.
  - **Impact:** `pdca doctor --strict` fails on a config that never fans out, and the row's text is false.
  - **How the reviewer may have been fooled:** `test_width_one_prints_no_row` (`template/tests/test_check_leaf_concurrency.py:501`) covers only a configured width of 1, not the collapsed cases.
  - **Fix:** mirror the interactive and duplicate-id collapses in `_check_leaf_budget`, and add a leg (g) case for each.
- NEEDS-HUMAN [impl] — **Two retry-loop cancel points have no test that fails without them.** They are the pre-attempt `progress.raise_if_cancelled` (`template/src/pdca_harness/leaves.py:1139`) and the backoff `cancel.wait(delay)` (`leaves.py:1185-1189`). I reverted both (deleted the check and restored a plain `time.sleep(delay)`), and all 19 tests in `test_check_leaf_concurrency` still pass. Leg (e) only cancels a leaf that is already inside `run_with_heartbeat`'s wait loop.
  - **Impact is bounded.** `run_with_heartbeat`'s check before it spawns (`progress.py:291`) still stops the next attempt, so the worst case is waiting out the backoff (4 s, then 8 s).
  - Still, the brief lists "in the transient-retry backoff … unwinds before its next attempt" as a case, and nothing guards it.
  - **Fix:** add a leg that patches `leaves._invoke` to raise a transient `LeafError` once, sets the cancel event during the backoff, and asserts:
    - the leaf unwinds well before the delay ends;
    - the error log is unsettled;
    - no second spawn happens.
- NEEDS-HUMAN [impl] — **The docs say Ctrl-C always cancels the pool, which is false when `lanes > 1`.** `docs/09-configuration-reference.md:67` and `template/pdca.toml.jinja:335` say "Ctrl-C or a leaf that raises cancels the rest" with no condition.
  - Under `lanes > 1`, the `KeyboardInterrupt` lands in the main thread's `t.join()` (`template/src/pdca_harness/flow.py:1079`), not in `_run_pooled`.
  - The lane's pool is not cancelled, and the process waits for every pooled leaf to finish. The brief (Cases → Lanes) deliberately keeps this behaviour, but the operator docs don't say so.
  - This is the same setup the doctor row multiplies by `lanes`, so operators who opt in are the ones misled.
  - **Fix:** qualify the sentence in both places ("with `lanes = 1`; under `lanes > 1` Ctrl-C lets the round's leaves finish").
- Note (P3, follow-up issue; no NEEDS-HUMAN) — **The retry note can't be attributed at width > 1.** `template/src/pdca_harness/leaves.py:1178-1181` names `workdir.name`, which is a random `pdca-review-*` / `pdca-advisory-*` temp directory, and the line has no `[<id>] ` prefix. At width > 1 an operator can't tell which leaf is retrying. Brief leg (f) limits prefixing to `run_with_heartbeat` lines, so this is within spec.
- Note (P3; no NEEDS-HUMAN) — **The driver's own memory now grows with the width, and doctor doesn't count it.** `_reviewer_repo` holds the whole `git archive` tar of the target in driver memory (`template/src/pdca_harness/leaves.py:7999`, `capture_output`). It does this once per leaf, at leaf start. At width N, N copies exist at once, outside every leaf's systemd scope and outside the doctor budget. This is negligible for small targets and real for a multi-GB tree.

## Refutation attempts that failed

- **The red→green proof reproduces.**
  - I copied the target to scratch and ran `PYTHONPATH=src python3 -m unittest tests.test_check_leaf_concurrency`: 19 OK.
  - With `config.py`, `doctor.py`, `driver.py`, `leaves.py` and `progress.py` reverted to HEAD (`a67a0a1` base), the run reports `FAILED (failures=23)`: assertion failures, not a load error. This matches `gate-logs/C4-verify.log`.
- **The test runs production code, not a copy.** Every leg drives the real `driver.advance` → `leaves.run_check_leaves` → `run_review` / `_run_advisory`. Only the `_run_*_sandboxed` seams are patched.
  - Leg (e)'s sleeper goes through the real `_invoke_leaf_resilient` → `_invoke` → `run_with_heartbeat`.
  - Mutations I reasoned through or ran — dropping the `_CANCEL_POLL` cap, `lane.set_current`, `copy_context`, the interactive or duplicate-id collapse, or stream-less sessionizing — each turn a leg red.
- **Ctrl-C on the driver thread works (`lanes = 1`), though no test covers it.** I simulated it with `_thread.interrupt_main()` from a pooled leaf beside a real `generic` `sleep 30` leaf.
  - `KeyboardInterrupt` reached `advance` after 1.0 s.
  - The sleeper's process had exited, and its error log was not SETTLED.
  - The bundle stayed CHECKED, so the next `advance` re-runs only the unfinished leaves.
- **Nothing between `Cancelled` and the pool can mistake it for a failure.** The retry loop catches only `Exception` (`leaves.py:1161`), and `_LeafHarvest.run` (`leaves.py:1295-1321`) catches nothing. `_confine_and_seed` and `_reviewer_target` run no subprocess probe that a cancel could falsely settle.
- **Shared state is safe.**
  - The rubric snapshot and the memory-cap decision are filled on the calling thread first (`leaves.py:9988-9991`).
  - The lane is thread-local and pinned in each worker (`lane.py:18`, `leaves.py:9998`).
  - No `os.environ` writes or `chdir` happen in the leaf path.
  - `hold`'s use of contextvars is confined to Do paths.
- **The default output is unchanged.** Outside a scope, `prefix == ""` and the `last_beat` branch is skipped (`progress.py:290`, `progress.py:449`). The width-1 fast path (`leaves.py:9957-9974`) makes the same two calls as before. `run_review` and `run_advisory_leaves` are now called only through `run_check_leaves`.
- **No unwarranted gate claims.** I found none in `check-gates.json`: the C4 and C5 passes and the T3 suite result (4052 tests, OK) hold up.

<!-- pdca:leaf-complete -->

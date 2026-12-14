# Advisory code review: issue 1127 (Do-named sibling hold)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. The line numbers are for the patched target, `template/src/pdca_harness/`.

**Method.** I read the whole production diff against the target. I also ran the new module (`tests.test_flow_forged_sibling_publish`, 39/39 green in a scratch copy) and mutation-tested it: I reverted one production hunk at a time on the patched tree and reran the module. Reverting any of these 31 hunks turns at least one cell red:
- the beat-sweep and pool guards (`_advance_one`, serial, pooled `eligible`, pooled `continue`);
- `queue.awaiting_signoff(only=…)`;
- the sweep filter, the conflict-report filter, the no-PR loop, `unpublished`, the fold, `built`, `finished` and `conflict_map`;
- adoption: `runnable`, `remaining`, `rests_on` and `_adoptable.covers`;
- the stranded-children filter and its `covers` check;
- `same_wave` `checked`, `_state_or_unreadable` and the late-rewrite `held`;
- `_tell_run` on the retry path, the Act suppression and `reported`;
- in `_drive_wave`: the auto-iterate, settle and first `_warn_abandoned` loops.

The round-4 findings are closed:
- a finished id gets a hold;
- a held branch the run carried is now "unchecked";
- (d) now asserts `holds["90"]` and a hold line for `issue_90`;
- the hunks that had no failing test now have one, except the ones in the first finding below.

I found no correctness bug in the lock use, the lane paths, `_naming`'s prefix matching, `waves.compute_waves`'s edge recording or `leaves._tell_run`.

## Findings

- NEEDS-HUMAN [impl] — **Five `live()` hunks in `_drive_wave` have no test that can fail.** The rubric's "Tests CI does not run" class says "a test must be able to fail". On the patched tree I changed each of these back to `wave`, one at a time, and the module stayed 39/39 green each time:
  - `flow.py:4518`: `_same_wave_starts(live())`.
  - `flow.py:4601`, `flow.py:4639` and `flow.py:4651`: `_report_same_wave(live())`.
  - `flow.py:4647`: the `_warn_abandoned` call after the pass budget runs out.

  Which ones matter:
  - **`:4601`, `:4639`, `:4651`.** Without the filter, `_report_same_wave` reads a held bundle's `_settled`/refusal record and prints a "not published" step taken from B's files. That is the kind of read the brief's fail-closed rule forbids. A sub-cell like (h6), where A also plants a same-wave refusal record into B, would pin it.
  - **`:4647`.** This needs a budget-exhaustion variant of (h1), for example `max_passes=1` with B named while PLANNED.
  - **`:4518`.** This one cannot be reached: `_drive_and_act` already passes `holding.live(wave)` (`flow.py:5131`), and nothing names a bundle before the first statement of `_drive_wave`. Either drop it or keep it as defence in depth with a comment saying so.

- **Efficiency (P3, advisory):** `_Holding.holds` → `_held_name` (`flow.py:4378`) calls `_now()` (`flow.py:4301`) on every check. That call rebuilds the full closure: `_held()` runs `_naming` over every known name and every naming, then a fixed-point pass over all edges, all under the lock. `live()` (`flow.py:4430`) runs it once per bundle. `_drive_wave` calls `live()` about ten times per pass, and the serial and pooled sweeps call `_held_now` for each bundle in each round. The cost is O(bundles × (names × namings + edges²)) per step. That is fine at today's batch sizes, and it costs nothing until something is named (the `if not self._named` short-circuit). If large resume batches matter, the result of `_held()` could be cached and recomputed only when `_named`, `edges` or `members` grow.

- **Simplification (P3, advisory):**
  - In `_report_late_rewrites`, `flow.py:5547-5548` runs `integrate._bundle_name` again over `held` and intersects it with the names in `carried`. The caller at `flow.py:5474` already builds `held` from `carried_heads` through `_bundle_name`, so `for name in sorted(held)` is equivalent.
  - The new code also calls `integrate._takers`, another module's private helper. `flow.py` already uses `integrate._LineBroken`, so this is not a new kind of coupling.
  - At `flow.py:4574-4575`, `if e.bundle.name in names` repeats the `only=names` filter that `queue.awaiting_signoff` now applies.

No other correctness bug found by this lens.

<!-- pdca:leaf-complete -->

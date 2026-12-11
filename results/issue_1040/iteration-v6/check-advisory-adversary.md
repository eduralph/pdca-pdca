# Adversarial review — issue 1040 / settled-round-gate-rows (iteration 6)

Lens: refute the red→green evidence and the verdict, and find an input that breaks the fix. Every `path:line` is on the patched tree at `$PDCA_TARGET`. `S` = `template/src/pdca_harness`.

## Refutations that landed

- NEEDS-HUMAN [impl] — **(P2) A `pdca gates` re-run clears the `pending` refusal without re-assembling SUMMARY, so a gating settled `fail` reaches COMPLETE on a SUMMARY that still says the row is `pending`.** `S/gates.py:214-239`: a non-deferring `run_gates` runs every row, the settled ones included, and writes a record with no `pending` row. It keeps the old pin, and its digest too while the bytes are unchanged (`:235`). It never writes `check-settle.inprogress`. So `unsettled()` (`S/gates.py:374`) turns False, and the `pdca run` backstop (`S/cli.py:589`) neither settles nor re-assembles. `settle_blockers` (`S/gates.py:410`) then finds nothing.

  **Reproduced** with the suite's own `_Scenario` helpers. The scenario is `gating_settled=True, fail_rounds=0`, with the wave interrupted by `KeyboardInterrupt` from `driver.settle`, which is a ^C between Pass A and the settle step. That leaves a `pending` row and no marker, the "without the marker" state leg (i1) itself covers.
  1. `cli._gates(...)` returns 1: the settled gating row is `fail` and `overall` is `fail`.
  2. `cli._run` returns 0, and SUMMARY still renders `T2 slow audit: pending`.
  3. After `_tick_all`, `flow.accept_blockers(d) == []`.
  4. The wave's accept reaches **COMPLETE**.

  The §6 item the human ticks says "accept is refused until it runs. Run `pdca run <id>`" (`S/gates.py:370`). Running `pdca run` changes nothing, and the row's verdict never reaches SUMMARY.

  This is the same-bytes variant of the iteration-5 sign-off item 2 ("must not reach COMPLETE on the stale SUMMARY"). Only the changed-bytes variant was closed. The new docs also claim too much: `docs/05-check.md:637-638` says a `pdca gates` run "cannot clear a refusal", and `docs/08-command-reference.md:286-288` says the same.

  **Fix (small):** when `run_gates` replaces a prior record that held `pending` rows, write `SETTLE_MARKER`. `unsettled()` then stays true, the wave filter (`S/flow.py:4232`) and the `pdca run` backstop re-assemble before hand-over, and accept stays refused until they do. Add a leg: ^C before the settle step, then `pdca gates`, then a ticked accept, and assert it is not COMPLETE. If the owner rules this belongs to the existing `pdca gates` never-re-assembles class, it becomes a P3 follow-up issue, and the docs sentence at `docs/05-check.md:637-638` still needs narrowing.

- NEEDS-HUMAN [impl] — **(P3) The shipped process doc's result vocabulary does not list the new value.** `template/PCDA/quality-cycle/04-validation-tooling.md:115` still says a row's `result` "is one of `pass` / `fail` / `unverifiable` / `deferred` / `none`". This diff adds `pending` (`S/gates.py` `PENDING`), which `check-gates.json`, `check-gates.md` and SUMMARY all render. The rubric's MUST "Template and rendered output stay in step" applies. The instance-facing doc should name `pending` and say how it rolls up (a gating `pending` row counts as `unverifiable`) and that it refuses accept. That doc already spells out the same thing for `deferred`.

## Refutation attempts that did not land (could not refute)

- **Red→green, re-run here.**
  - Green: `tests.test_settled_rounds` passes 24/24, and 5 more runs were all green (no flake).
  - Red: in a scratch copy with every production, docs and template hunk reverted and only the new test kept, the run gives `FAILED (failures=24, errors=1)`. That matches `gate-logs/C4-verify.log`.
  - Legs (a′), (e) and (e′) pass before the fix, as the brief says guard legs should.
  - The module imports only names that exist before the fix (`template/tests/test_settled_rounds.py:37-38`), so the red leg is a real red and not a 77.
- **Production path, not a copy.** Every leg goes through `flow._drive_wave`, `flow.flow`, `driver.run_issue`, `cli._run`, `cli._gates`, `gates._finalize` or `flow.accept_blockers`. Only the leaves and `_run_one` are stubbed; gate commands are real shells, and leg (h) uses real git.
- **Mutants against the new tests:**
  - Dropping the Pass A verifier pin (`S/gates.py:665`) is killed by leg (h).
  - Dropping the Pass B verifier pin (`S/gates.py:337`) is killed by leg (h).
  - Dropping the Pass B write-identity check is killed by the put-back leg (`template/tests/test_settled_rounds.py:377`).
  - Building Pass B's lane from live `patch.diff` instead of `check-settle.patch` survives. It is equivalent, though: the snapshot-hash guard (`S/gates.py:307`) and the `_mismatch` reads before and after already force the two files to hold the same bytes. That is not a gap.
- **Gating settled row plus a failing every-round gating row.** Auto-iterate still fires on Pass A while `overall` is `unverifiable`. The settled row runs once, on round 3 (`runs == ['2']`), and the archived rounds record it `pending`.
- **Carry-forward leakage.** After two auto-iterations, no `pending` §6 item appears in the rebuilt `brief.md` or in `deferred-findings.json`.
- **`_identity` over-firing.** No shipped engine script, and no harness code outside the stub Do, writes `patch.diff`, so a normal deferring round is not wrongly marked as attesting no patch.
  - Timestamp granularity cannot be exploited in practice. An edit and restore would have to land within one clock tick of the last write before the pass.
  - The `sleep 0.1` in the put-back leg only makes the test robust; it does not hide a defect.
- **Runtime flag lost to a Config copy.** No `dataclasses.replace` or copy of `cfg` exists that would reset the `init=False` field `defer_settled_rows`, and pooled `_build_all` joins its workers before the `finally` clears the flag.
- **The `_isolate` contract.** It returns `fn()`'s value (`S/flow.py:64-65`), so when `driver.settle` returns False the bundle correctly goes into `settle_failed` and is kept off sign-off.
- **Verifier pin with `[driver].worktree = false`.** `worktree._target` does not check `cfg.worktree`, so `commit_of` still pins a real git target with lanes off, as the docs say.
- **Claims in `check-gates.json`.** No claim is unwarranted. C5's "imports the production package" is a shallow oracle, but the legs do drive production. T4 `deferred` is the expected pre-publish state.

<!-- pdca:leaf-complete -->

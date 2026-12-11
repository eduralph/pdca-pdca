# Adversarial review — issue 1040 / settled-round-gate-rows (iteration 7)

Scope: this round's patch.diff against the iteration-6 sign-off's four targeted fixes, plus the
brief's legs. All `path:line` below are on the target at `$PDCA_TARGET`. The toolchain was
available: I re-ran the suite and the probes below myself, so nothing here is provisional.

## Refutation that landed

- NEEDS-HUMAN [human] — **(P3, concurrency only) A `pdca gates` run that overlaps a settle can still clear the refusal, and accept then reaches COMPLETE on a stale SUMMARY.** Two different writers share the marker.
  - `gates.run_gates` writes `check-settle.inprogress` *before* its rows run (`template/src/pdca_harness/gates.py:239-241`) and writes its record only at the end (`gates.py:253`).
  - `driver.settle` removes the marker after its own assembly, whoever wrote it (`template/src/pdca_harness/driver.py:247-248`).
  - `pdca gates` takes no drive claim (`template/src/pdca_harness/cli.py:1244`). So the claim that `pdca run` and the wave take (`cli.py:590-592`) does not keep the two apart.

  **Reproduced** against the production code, using the suite's own `_Scenario` helpers:
  1. An interrupted wave leaves the settled row `pending`, with no marker.
  2. A flag file turns the every-round gating row red.
  3. `cli._gates` starts. While its first row runs, a `cli._run` (the backstop, which takes the claim) settles the bundle: it assembles a green SUMMARY and unlinks the marker.
  4. `pdca gates` then finishes and writes `overall: fail`, with the gating row `fail` and the pin's digest kept, since the bytes still match.
  5. Result: no marker, no `pending` row, no mismatch. `flow.accept_blockers` returns `[]` after `_tick_all`, and `cli._signoff --accept --no-publish` exits 0 at **COMPLETE**. SUMMARY still shows `C4 verify: pass`.

  This contradicts `docs/05-check.md:637` ("A `pdca gates` run afterwards cannot clear a refusal") and `docs/08-command-reference.md:290`.

  Without a lane the window is the whole of Pass B. With a lane it is narrow: the lock serializes the row runs, and only the gap after Pass B releases the lock remains. Settled rows are the slow ones by design, so a `pdca gates` started during a settle usually finishes after it.

  Possible fixes:
  - **(a)** Also re-write the marker after `_finalize` in `run_gates` whenever it was written at the start. This shrinks the window to settle's assemble→unlink gap.
  - **(b)** Have `pdca gates` on a pinned AWAITING_SIGNOFF bundle take the drive claim without waiting, as `cli._settle_backstop` does. This closes the race.
  - **(c)** Narrow the two doc lines to say `pdca gates` must not overlap a settle.

  Tagged `[human]`, not `[impl]`: the round-6 sign-off says a reopening of this "manual-rerun / ledger-recovery" class goes to iterate-plan, and making `pdca gates` take a claim is a scope change. Under the rubric's severity rule, a follow-up issue number would also settle it as a P3.

## Attempts that did not land (each tried, none refuted)

- **Red→green evidence** (`gate-logs/C4-verify.log`). Green: 27 tests OK. Red with the production hunks reverted: 29 failures and 1 error, each on an assertion and none on an import (the test imports only names that exist before the change, `template/tests/test_settled_rounds.py:37-43`). Only the guard legs (a′), (e) and (e′) pass before the fix, as the brief predicts. T3 ran the full driver suite: 3937 tests OK.
- **Production path.** The legs drive `flow._drive_wave`, `cli._run`, `cli._gates`, `cli._signoff` and `flow.accept_blockers`. The only stubs are `leaves.run_review` and `run_signoff_batch` (plus a raising `_run_one` where a leg needs one), so no copy of production logic is tested.
- **Can the new legs fail? Six mutants on a scratch copy; each turned at least one leg red:**
  - M1: no marker on `pdca gates`. Red: `test_d_prime_a_gates_rerun_leaves_accept_refused…`, both sub-tests.
  - M2: `pinned` read from the record only. Red: `…record_that_lost_its_pin…`, torn and pinless.
  - M3: `_attests` ignores file identity. Red: `…bytes_that_change…`, the A/put-back sub-test.
  - M4: Pass B ignores file identity. Red: `…edit_put_back…`.
  - M5: the wave filter dropped (`flow.py:4232`). 7 legs red.
  - M6: the marker unlinked before assembly. Red: (d) and (i2).
- **Iteration-6 fixes are in place.**
  - Fix 1: the marker on `pdca gates` (`gates.py:239`), with a leg that tests both the `pdca run` and the wave remedy.
  - Fix 2: the pin is kept when the snapshot outlives a torn or pinless record (`gates.py:238`, `:247-251`); `_mismatch` refuses a surviving snapshot with no pin.
  - Fix 3: the docs, plus `pending` added to `template/PCDA/quality-cycle/04-validation-tooling.md`.
  - Fix 4: leg (h) checks the lane's patched contents (`test_settled_rounds.py:763`, `:777`).
- **Sequential `pdca gates` cases**: bytes unchanged; bytes changed then `pdca gates`; torn record; lost pin; at CHECKED followed by `pdca run`; `pdca gates` interrupted after writing the marker. Each either re-assembles consistently or stays refused until iterate-do. A `pdca gates` overlapping Pass A fails closed: it finds the lane busy, or its digest becomes `None`.
- **Other accept or §9 writers.** `signoff.record` is called only from `cli.py:1600` (guarded at `:1585`), `flow.py:222` (guarded at `:205`) and `cleanup.py:166` (discontinue). Only `run_gates`, `run_settled` and the close gates write `check-gates.json` through `_finalize`. No pin-less overwrite path remains.
- **§6 handling.** `ensure_needs_human_item` matches rows exactly after normalizing whitespace and case, so a blocker never appears twice. A ticked blocker is still returned bare (`flow.py:286-293`).

<!-- pdca:leaf-complete -->

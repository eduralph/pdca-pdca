# Advisory code review — issue 1060 / gates-overall-unverifiable-rollup

Lens: correctness bugs the patch introduces, and reuse / simplification / efficiency. Grounded on `$PDCA_TARGET` (the patched tree).

**Verdict: the diff is clean on both lenses. No NEEDS-HUMAN items.** I found no correctness bug in the patch. The notes below are informational or P3.

## Correctness — checked, nothing found

- `template/src/pdca_harness/gates.py:941-945`: the three-valued rollup over gating rows (`fail` > `unverifiable` > `pass`) is correct. `deferred`, `none` and advisory rows cannot change it, and an empty row set stays `pass`. Every producer of `overall` goes through `_finalize`, including `run_integration` (`gates.py:268`), so no reader can get a dict without the key from a gate run.
- `template/src/pdca_harness/cli.py:1212-1215`: exit 0 / 1 / 77 is right and fails closed. A missing or unknown `overall` exits 1, and `test_any_other_overall_fails_closed` pins that.
- `template/src/pdca_harness/flow.py:2259-2267`: the rewrite from `next(...)` to an explicit loop behaves the same. The scan still stops at the first not-green target. The `regate_between_waves and not dry` check moved out of the loop, which is equivalent. Any value other than `"pass"` now counts as red, as the brief's fail-closed rule asks. `red` is a non-empty tuple, so the truthiness checks at `flow.py:2933` and the wave loop's `if red:` (`flow.py:4951`) still work. Neither consumer ever used `red` as a target: the carry uses its own loop `tgt`. The only other references to `_fold_lines` (`test_stack_squash_merge.py:2051`, `test_flow_conflict_partner_hold.py:154`, `test_flow_wave_mode_none.py:127`) wrap the real function, return `None`, or only spy on it, so none of them breaks.
- `template/src/pdca_harness/revalidate.py:78-79,98-101`: `lost_verification` is computed per gating row, and the verdict order is regression > lost verification > deltas > no change. The `regression` meaning that Act relies on is unchanged, and `render_md` reads the new key with `.get`, so older stamps written without it still render.
- `template/tests/test_gates_overall_unverifiable.py`: the tests can fail. Legs (a), (e), (f), (g) and (h) assert values that the old code does not produce. (g) drives the wave loop and the carry through real git, not just the mocked `_fold_lines`. The CI leg `test_f_the_ci_re_gate_of_a_gating_row_that_cannot_run_exits_77` runs a real `exit 77` gate with nothing mocked. The C4 log shows red before the fix and green after it.

## Notes (informational / P3, none needs routing)

- `template/tests/test_gates_unverifiable.py:134` (P3, not routed): this docstring still says a relayed-marker `unverifiable` "drops a genuine green out of `overall` — it does not count toward it". Under the new rule it would turn `overall` into `unverifiable`. The assertion is still correct, because the row really is `pass`, and the brief limits Do to the five listed pins plus the `GateTimeoutRow` docstring, so I'm not routing this back. It is a one-line wording fix for a follow-up.
- T3-suite (advisory row, `fail`): `gate-logs/T3-suite.log` has one real failure, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, where `PATH` differs between the probe and the leaf. It shows up in both the rendered and the driver runs, and the root `test_render_then_slice` failure comes from that same driver-suite run. The module tests leaf environment admission and imports nothing this diff changes in a way that touches `PATH`. My reading is that it's environmental, not caused by this patch. I'm noting it so the human can see why the advisory row is red; I'm not raising it as a finding against the diff.
- Simplification: none worth making. The `cli._gates` branch could be a dict lookup with 1 as the default, but the explicit form reads clearly and is already pinned by tests.

<!-- pdca:leaf-complete -->

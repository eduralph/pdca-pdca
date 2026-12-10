# Advisory code review — issue 1060 / gates-overall-unverifiable-rollup

Lenses: bugs the patch introduces, plus reuse, simplification and efficiency. The review is grounded on the patched tree at `$PDCA_TARGET` (base `7bd3061`). It is advisory and gates nothing.

**Result: clean on both lenses. There are no NEEDS-HUMAN items.** I checked these points:

- `template/src/pdca_harness/gates.py:940-947`: the `_finalize` rollup works on the set of gating results and ranks them `fail` > `unverifiable` > `pass`. `deferred` and `none` rows, advisory rows and an empty row set all stay `pass`. It agrees with brief §Cases. The record writes are unchanged, so it adds no new partial-state window.
- `template/src/pdca_harness/cli.py:1212-1215`: `_gates` fails closed. Only `"pass"` returns 0, `"unverifiable"` returns `gates.UNVERIFIABLE_RC` (77), and any other value, `None` included, returns 1. It uses `result.get`, so a record without `overall` cannot raise `KeyError`. This meets the rubric's "a gate … fails closed" rule.
- `template/src/pdca_harness/flow.py:2265-2276`: the `_fold_lines` scan is correct.
  - A failure, or any unreadable value (fail closed), ends the scan. An `unverifiable` result is remembered and the scan goes on, so a later target's `fail` outranks it. This fixes the round-1 precedence finding.
  - The guard `cfg.regate_between_waves and not dry` is now checked once, before the loop. Before, it was checked for each target inside `next(...)`; the behaviour is the same.
  - Efficiency: after an `unverifiable` result the scan still re-gates the remaining targets. Before the patch every one of those re-gates ran too, because only `== "fail"` stopped the scan, so this adds no cost.
- `template/src/pdca_harness/flow.py:2943-2953` and `:4962-4972`: both consumers of `red` index `red[1]` only after checking `red` for truthiness. The tuple shape matches every return path, including the `IntegrationError` branch, which sets `red = None` at `:2921`. The existing mocks that return `red=None` still hold.
- `template/src/pdca_harness/revalidate.py:81-84`: `lost_verification` reads `old_by[k]` only after `r["old"] == "pass"`. A row that only the current engine has has `old is None`, so the lookup is short-circuited and cannot raise `KeyError`. Requiring the row to have been gating when it froze addresses the round-1 C5 finding about promoted rows. `render_md` (`:103-107`) checks `regression` first, then `lost_verification`, then deltas, as the brief specifies.
- `template/tests/test_gates_overall_unverifiable.py`: the test can fail.
  - It uses only symbols that exist on main and reads the new key with `.get`.
  - The real-gate legs run actual `exit 77` commands: (f) at `:190-201` and (h) at `:552-569`.
  - The wave-loop and carry legs run `_drive_and_act` over real git (`:304-441`). The `C4-verify` log shows the test red without the fix and green with it.
- Gate evidence: the `T3-suite` failures (`gate-logs/T3-suite.log:83`, `:2112`, `:5924`) are a publisher `PATH` environment assertion, plus a rendered-instance run that hit transient `overloaded_error 529` leaf retries. Neither touches a module this diff changes. Earlier rounds reproduced the `PATH` failure on base. I am filing no code finding for them.

Minor observations. None needs action:

- `template/src/pdca_harness/revalidate.py:83`: `old_by[k].get("gating", False)` treats a frozen row with no `gating` key as advisory, which fails toward "no lost verification". `gates._row` always writes the key, so this matters only for hand-made or very old records. Those still appear as a delta on the row, and `current_overall` reads `unverifiable`. This is noted for completeness only; it is not a defect.
- `template/src/pdca_harness/flow.py:2947-2953`: when the carry merged the base, the hold reason for `unverifiable` reads "…reached no verdict (… `<base>` itself may be red)". That matches the wording the brief fixed in (g), `reached no verdict{said}`, so it is not a finding.

<!-- pdca:leaf-complete -->

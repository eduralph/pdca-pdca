## Summary
**User impact:** at sign-off you can be asked to clear a failed or flaky check
that has since passed cleanly. When auto-iterate rebuilds past such a finding,
it is kept for you and listed again every time, so you have to clear, or are
blocked by, a failure that is gone.

This change leaves such a row off the sign-off list while its check passes
cleanly. The finding is not deleted: it is listed again if the check stops being
clean or no longer runs under that name.

Reported in [#1253](https://github.com/eduralph/pdca-harness/issues/1253).

## What to look at
- **A deliberate behaviour change:** you can now accept a result without ever
  having acknowledged the earlier red run. This applies to flaky and to failed
  checks.
- "Passes cleanly" means every check of exactly that name passed, and none
  needed a re-run to do so.
- A row you were not shown is never removed by a tick. If the check results
  cannot be read when you iterate, no deferred finding is removed at all.
- The rule is one function, `hidden_deferrals`, in
  `template/src/pdca_harness/assemble.py`. The list and the iterate both use it.
- To try it, run from `template/`:
  `PYTHONPATH=src python3 -m unittest tests.test_deferred_gate_rows`. One of the
  tests uses real check commands that go red once and then green.

This branch is built on the fix for #1252. If that is not merged yet, its changes
also show here; merge it first, with a merge commit.

## Root cause
Assembly copied every deferred entry into §6 unless its text matched a fresh row
or a cleared plan finding. It never looked at the current round's gate results.

## Fix
- `hidden_deferrals` picks the deferred gate rows (`FLAKY`, `FAILED (gating)`,
  and `unverifiable` in older ledgers) whose check is clean in
  `check-gates.json`.
- The ledger holds plain text, so an entry can read as the row of more than one
  check. It is hidden only if every name it could hold is on record and clean.
- Assembly leaves those entries out, and `retire_cleared` protects them from
  every tick.
- A gate row without a `result` no longer makes assembly raise `KeyError`.
- The docs and the affected comments describe the new behaviour. The ledger
  format does not change.

Known limits:
- A row whose evidence text itself looks like a second gate row stays listed, so
  it still needs one tick.
- Two checks whose names differ only in case or spacing, failing with identical
  evidence, share one ledger entry. If the one it names passes and the other is
  removed, neither failure is listed. The sharing comes from how findings are
  deferred, which this change does not touch.
- Re-running checks by hand after the summary is written does not bring a hidden
  row back before accept.
- `README.md`, `template/pdca.toml.jinja` and a docstring in `flow.py` still say
  deferred findings come back at handover, without this exception.

## Verification
- **Claim:** a deferred gate row is listed unless every check it could name is
  clean.
  **Checked:** `template/src/pdca_harness/assemble.py:698-702` and `:715-752`.
- **Claim:** no tick removes a row that was not listed, and an unreadable result
  record removes nothing.
  **Checked:** `template/src/pdca_harness/autoiterate.py:428-431`, and
  `hidden_deferrals` raising before the ledger is written.
- **Claim:** hidden entries stay in the ledger and come back.
  **Checked:** `test_a_red_that_is_gone_is_left_out_until_its_gate_is_red_again`
  in the test file below.
- **Test:** `template/tests/test_deferred_gate_rows.py` (9 tests). Without the
  production change it gives 46 subtest failures and 8 errors; with it, all
  pass.
- **Suites:** the root suite (62 tests) and the driver suite (4,207 tests, 5
  skipped) pass, and docs lint, site render and link audit are clean.

Fixes #1253

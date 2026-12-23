# Advisory code review — issue #1253 (deferred gate row settled by a clean pass)

Two lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Every cited line was checked against the patched target at `$PDCA_TARGET`.

**I found no correctness defect in this diff.** Nothing needs human adjudication. The two P3 notes below are optional follow-ups and do not block.

What I checked and found sound:
- **One place for the rule.** `settled_deferred` (`template/src/pdca_harness/assemble.py:726`) is the only rule for which entries are hidden. §6 uses it (`assemble.py:704`) and so does the iterate (`template/src/pdca_harness/driver.py:384`), which reads `check-gates.json` as it is at the iterate. That is the invariant the brief asks for.
- **What a tick can retire.** `retire_cleared` treats a hidden entry the same way it treats a `fresh` row (`template/src/pdca_harness/autoiterate.py:413-414`, `:438-439`). Hidden entries stay in `rendered`, so an edited tick that could match both a hidden entry and a visible one finds two hits and retires nothing. An exact tick on a visible entry still retires it. Both match the brief's cases.
- **Fail-closed directions.**
  - At assembly, a gate record that is missing or has no `rows` hides nothing (`assemble.py:705-706`), so every entry is listed.
  - At the iterate, the same record raises, the broad handler at `driver.py:388` catches it, and nothing is retired.
  - An unreadable ledger is handled as before (`assemble.py:697-698`).
- **Prefix match.** The head match (`assemble.py:755-760`) requires `<check> <form> —` followed by a space or the end of the text. That matches the three generators: `assemble.py:822`, `:872` and `:893`. Each always writes non-empty text after ` — ` because each falls back to `'no reason given'` or `'no evidence line'`. A check whose name is a substring of another's therefore can't match by accident. The rule requires every row of every named `check` to be clean.
- **Tests.** The C4 log shows them red without the fix and green with it (`gate-logs/C4-verify.log`). They run through `assemble_summary` and `driver.advance`, not copies of the code.

Optional P3 notes:
- `assemble.py:723`: `_GATE_ROW_FORMS` repeats the form words that are hard-coded in the f-strings at `assemble.py:822`, `:872` and `:893`. If someone changes a generator's wording (say `FAILED (gating)`) without changing this tuple, its deferred rows stop being hidden without any error. This fails toward showing the row, which is the safe direction, so nothing breaks. A shared constant, or a test that checks each generator's output against `_GATE_ROW_FORMS`, would remove the drift risk. P3; if raised, a follow-up issue settles it.
- `template/tests/test_deferred_gate_rows.py:630-631`: the "no rows" case of `test_an_unreadable_gate_record_retires_nothing` never reaches the new `ValueError` in `settled_deferred` (`assemble.py:747-748`). `collect_needs_human` reads `gates_json["rows"]` first (through `_unverifiable_items` at `assemble.py:425`) and raises `KeyError` before line `driver.py:384` runs. So the test guards the iterate's result (nothing retired), as the brief asks, but it could not catch a regression where `settled_deferred` silently returns `[]` for a record with no `rows`. Only the direct `assemble.settled_deferred` assertions at `test_deferred_gate_rows.py:471-472` exercise the new function, and none of them passes a record without `rows`. A direct `assertRaises(ValueError, assemble.settled_deferred, [FLAKY], {"overall": "pass"})` would close the gap. P3.

<!-- pdca:leaf-complete -->

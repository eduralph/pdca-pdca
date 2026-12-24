# Advisory code review — issue 642 (correctness + reuse/simplification)

Scope: `patch.diff` against `$PDCA_TARGET` (base `3047b92`). I checked these against the target source: `assemble.section6` / `_one_row` / `_group_label` / `_DECLARED_DEP_RE`, `autoiterate.retire_cleared` / `_read_ticks`, and `driver._retire_cleared_deferrals`. I read the new test file and the C4 red/green log.

**Result: I found no correctness bug introduced by the patch.** Every finding below is low severity (P3 or a note). None of them needs a human decision or another Do round.

## Checked and clean

- **One normalisation for render and retire.** `assemble._norm_text` delegates to `autoiterate._norm` (`template/src/pdca_harness/assemble.py:492-497`). So the `Section6Row.findings` keys and the `_norm(t) not in cleared` filter in `retire_cleared` (`template/src/pdca_harness/autoiterate.py:378`) use the same normalisation. A re-raised finding cannot render twice or retire nothing because two normalisations differ.
- **Case-insensitive label matching.** `_CANONICAL_LABELS` is casefolded (`assemble.py:125`) and `_group_label` compares it with the casefolded key, so a label in different case still matches. The gate-row recogniser `_gate_rows_of` matches the exact `check` and one of the three shared `_*_FORM` constants. The writers (`_flaky_items`, `_failed_gating_items`, `_unverifiable_items`) now use those same constants, so the writer and the reader cannot drift apart.
- **Fails closed.** A missing or torn `check-gates.json` gives `gate_rows = []` (`assemble.py:787`), so nothing is settled and every entry is shown. An unreadable ledger gives one fixed row and no rewrite, because `kept == view.ledger == []` and the write is skipped (`autoiterate.py:378-380`). An ambiguous tick clears nothing (`autoiterate.py:465-467`).
- **Driver short-circuit.** The early return in `driver.py:381` checks for plan-advisory files first. So when the ledger is unreadable but plan advisories exist, `section6` still runs, swallows the unreadable ledger, and plan ticks are still recorded (`test_an_unreadable_ledger_adds_one_fixed_row_and_is_not_rewritten`).
- **`_DECLARED_DEP_RE`.** I traced every shape the brief lists for (c):
  - `external dependency.` → no item.
  - `: none` (any case, with or without `.`) → no item.
  - `:` with nothing after it → no item.
  - `**…:** none` → no item.
  - `**…:** foo` → item.
  - `dependency-free` → no item.

  The hyphen rule `\B-|-\B` behaves as its comment describes.
- **Persistence order.** `retire_cleared` writes the plan record first (`autoiterate.py:377`) and the ledger second (`:380`). If the second write fails, the result is still consistent: `section6` hides the ledger copy of a cleared plan finding through `shown = plan_advisory_cleared(d)`, so the outcome is the same as a full success. No partial-state hazard.
- **Tests can fail.** The C4 log shows the new suite red before the fix (118 failures across subtests) and green after. The cases the iteration-1 carry-forward asked for are now covered: the IMPL, STANDING and no_verdict kinds (`template/tests/test_deferred_rows_section6.py:398-416`) and an edited tick that could match either of two rows (`:501-521`).

## Findings (advisory, low severity)

- `template/src/pdca_harness/assemble.py:704` together with `autoiterate.py:446`: a ticked line is read as the grouped row only if it contains the string `(raised N×` **with the opening parenthesis**. `docs/07-crosscutting.md:538` only tells the human to "keep its `raised N×`". If a human keeps the words but drops the `(`, the edited line falls through to per-wording matching. It then matches several wordings, counts as ambiguous, and clears nothing. That fails closed, so no finding is lost; the cost is an extra round of re-ticking. Fix by matching on `raised N×` without the bracket, or by quoting the bracket in the docs. P3.
- `template/src/pdca_harness/driver.py:146`: `_retire_cleared_deferrals` now runs `carry_plan_advisory_ticks` at iterate-plan too. That writes `plan-advisory-cleared.json`, and the next line, `_archive_iteration(..., include_brief=True)`, moves it away, because the archive takes every `plan-advisory-*` file (`driver.py:513`). The write is harmless (the record leaves with the evidence it refers to, as the docstring says) but it does nothing. Skip `carry_plan_advisory_ticks` when the transition is iterate-plan, or accept the write as the price of having one step. Simplification only; no behaviour change.
- `template/src/pdca_harness/assemble.py:20` and `:787`: `assemble` now imports the private `gates._gates_record`, and the private `signoff._LINE_BREAKS_RE` (`assemble.py:740`). Reusing them is the right call rather than duplicating them. But a module-level, cross-module dependency on underscore names now ties these helpers to `assemble`. Making them public, or adding a short comment where they are defined, would stop a later rename from breaking §6 assembly without anyone noticing. Nit; the T3 suite would catch an ImportError.
- `template/src/pdca_harness/assemble.py:732-746` (`_one_row`): only the members' line breaks are replaced, and only for the group's text. A single-wording group returns `members[0]` unchanged, including any line break in it. Today that matches what happens to an ungrouped row, so there is no regression. I'm noting it only because the brief requires (d) "one physical line" for grouped rows, and that holds only for a row with several wordings. Not a defect.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->

# Advisory code review — issue 642 (deferred items rechecked and grouped)

I reviewed with two lenses: bugs the patch introduces, and reuse, simplification and efficiency. The line numbers below are from the patched tree at `$PDCA_TARGET`.

I found no correctness bug in the code. I traced these paths and they hold:

- **One reading of the ledger.** `assemble.section6` builds what §6 renders, and `autoiterate.retire_cleared` rebuilds the same rows from it (`template/src/pdca_harness/assemble.py:750-823`, `template/src/pdca_harness/autoiterate.py:391-442`).
- **Hidden gate rows.** A hidden row is never retired, either because it is absent or through an edited tick that resembles it.
- **Grouping.** STANDING, IMPL and `no_verdict` rows are kept out of groups by `it.kind == HUMAN and not it.no_verdict` (`assemble.py:792-793`).
- **Labels.** `_CANONICAL_LABELS` is already casefolded, so the `casefold()` prefix match in `_group_label` is sound (`assemble.py:125`, `:719-721`).
- **Duplicate ledger entries.** `defer` dedupes the ledger, so the `own[line]` multi-hit branch in `exact()` cannot be reached in practice.

The gate logs agree: C4 failed 21 times on the unpatched tree and is green with the fix, and T3 passed (4203 tests OK).

## Findings

- NEEDS-HUMAN [impl] — The docs prose in `docs/07-crosscutting.md:525-527` now says the opposite of what the code does. The new sentence inserted before "So does one whose tick the driver can't pin on that finding alone" changes what "So does" refers to. It used to mean "an entry you left unticked … stays" (one that **stays**). After the new "…still retires that entry.", it reads as "so does [it retire] one whose tick the driver can't pin". The code keeps such an entry. The fix is to move the two new sentences after the "…clears neither." sentence, or to reword the antecedent as "So does an entry whose tick…".
- NEEDS-HUMAN [impl] — The new tests cover fewer cases than the brief asks for (`template/tests/test_deferred_rows_section6.py:747-754`). Only the IMPL case of "this round's row of the same label never joins" is tested. The brief's Cases also name STANDING (`Validation — fitness-to-purpose`) and `no_verdict` rows, and neither is exercised. If the `kind`/`no_verdict` filter at `assemble.py:792-793` were loosened, no test would fail. The same gap applies to the Ticks case "ticked and edited → more than one possible row retires nothing" on a grouped row: there is no test where an edited tick matches both a grouped row and a fresh row of the same label (`autoiterate.py:438-441`). Suggested fix: add one subtest per kind, and one ambiguous-edit test.
- Retirement of a group can be partial, which the brief does not state (`autoiterate.py:442`, `retire |= hits - protected`). The brief's (e) says a ticked grouped row retires *every* entry in it. If an unrelated open row the human edited matches one member through `_same_finding`, the tick on the group retires only the other members. This fails closed (the protected entry stays visible), so I think it is acceptable. Consider one sentence in the `retire_cleared` docstring so a later reader doesn't "fix" it into all-or-nothing.
- Reuse nit: `_GATE_ROW_FORMS` (`assemble.py:692`) repeats the separators that `_unverifiable_items`, `_flaky_items` and `_failed_gating_items` hard-code in their f-strings (`assemble.py:886`, `:934`, `:955`). If one builder's wording drifts, settled-gate detection fails without any error. It fails closed (the row stays shown), so this is low priority. A shared constant used by both the builders and the matcher would remove the drift.
- Efficiency/simplification nit (no behavioural effect): `_group_label` runs twice per item in the comprehensions at `assemble.py:792-794`. In `retire_cleared`, `_norm(t)` runs up to three times per entry, and the set `{k for k, _t, _e in rows}` is rebuilt for every ledger entry (`autoiterate.py:399-406`). The ledgers are small, so this is cosmetic. Binding the label or key once with a walrus or a local would also make the code easier to read.
- The tightened parser `_DECLARED_DEP_RE` (`assemble.py:1208-1209`) no longer recognises forms the old substring test accepted. Examples are `NEEDS-HUMAN [human] external dependency: x`, `**NEEDS-HUMAN** external dependency: x` and the plural `external dependencies: x`. `agents/builder.md.jinja:112-116` says the marker must be matched exactly, so this matches the contract and I am not raising it as a defect. I note it only so the narrowing is a known effect of #642.

<!-- pdca:leaf-complete -->

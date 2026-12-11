# Advisory code review — issue_1060 (gates-overall-unverifiable-rollup)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Advisory only: none of these findings gates accept.

**Result: clean on both lenses.** No NEEDS-HUMAN items.

What I checked against `$PDCA_TARGET` with the patch applied:

- **Rollup.** `template/src/pdca_harness/gates.py:943-946`: `fail` ranks above `unverifiable`, which ranks above `pass`, and only gating rows count. `deferred`, `none`, advisory rows and an empty row set all leave it `pass`. This matches the brief's Cases. `render_md` prints the value unchanged (`gates.py:1022`).
- **CLI.** `template/src/pdca_harness/cli.py:1212-1215`: `pass` exits 0, `unverifiable` exits `gates.UNVERIFIABLE_RC`, and any other value exits 1. It fails closed as the brief asks. A repo-wide grep finds no harness or engine script that calls `pdca gates` and branches on its exit code. The only caller is `template/.github/workflows/check-gates.yml.jinja:32`, which treats any non-zero exit as a failure, and that is documented.
- **Flow re-gate.** `template/src/pdca_harness/flow.py:2265-2276`:
  - The first failure still ends the scan.
  - An `unverifiable` result does not end it. Before this patch it didn't either, so no extra re-gates run.
  - A later failure outranks an earlier `unverifiable`, which fixes the carry-forward finding that the cross-target precedence was reversed.
  - A `None` or garbled verdict now fails closed. Before, it was silently green.
  - `_fold_lines` has only two callers (`flow.py:2915` and `:4934`). Both use `red` as a truthy value plus `red[1]`, so the shape change from a bare target to a `(target, overall)` pair is safe. The `None` result in the `IntegrationError` branch (`flow.py:2921`) is unchanged.
- **Revalidate.** `template/src/pdca_harness/revalidate.py:81-84`: `old_by[k]` is only read after `r["old"] == "pass"` holds. That means a frozen row exists, so the lookup cannot raise `KeyError`. The verdict order in `render_md` (`revalidate.py:103-107`) matches the brief: regression, then lost verification, then deltas, then no change. Existing readers of `regression` are untouched.
- **Records the patch supersedes.** A grep of `template/`, `docs/` and `AGENTS.md` finds no remaining statement of the old "does not count toward `overall`" rule. The exceptions are the historical clauses the brief keeps on purpose: `template/PCDA/quality-cycle/04-validation-tooling.md:67` and `:76`, and the #329 narrative in `gates.py:878-886`, which is past tense.
- **Tests.**
  - The existing test edits stay within the five allowed pins and the `GateTimeoutRow` docstring. The `test_gate_deferred.py` edits change docstrings only, not assertions.
  - The new module can fail: `gate-logs/C4-verify.log:158-191` shows its (g) legs red without the fix.
  - `sb.StackFoldGit()` used as a standalone fixture with a manual `setUp`/`tearDown` follows the existing pattern (`template/tests/test_stack_squash_merge.py:97` and others).
  - The T3 failures (`gate-logs/T3-suite.log:2111`, `:5923`) are the publisher `PATH` assertion already carried forward, not caused by this diff.

Optional cleanups (P3, no action needed):

- `template/src/pdca_harness/revalidate.py:81-84`: `lost_verification` re-walks `zip(keys, rows)` to look up `old_by[k]`. Recording the frozen gating bit on each row in the loop at `:53-62` (for example `"old_gating": bool(o and o.get("gating"))`) would make the check a single-row expression like `regression`. It would also put the frozen bit into the dated stamp, so a reader can see why a promoted row is not flagged. This is cosmetic, and the current form is correct.
- `template/src/pdca_harness/flow.py:2947-2952`: under `unverifiable`, the carry reason still appends "`<base>` itself may be red" when the base was merged in. The brief asks for exactly this (`reached no verdict{said}`), so it conforms. The wording is a little off for a no-verdict case, but changing it would be a brief change, not an implementation fix.

<!-- pdca:leaf-complete -->

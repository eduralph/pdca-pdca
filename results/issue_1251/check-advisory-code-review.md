# Advisory code review — issue 1251

**No actionable findings.** I found no correctness bug introduced by the diff and no cleanup
worth another round. No NEEDS-HUMAN items.

## What was checked

I ran `tests.test_regate_evidence` and `tests.test_gates_overall_unverifiable` on the target:
67 tests, all passing. The other points come from reading the source, except where a run is named.

- Round-3 finding (cleanup that raises): resolved. `template/src/pdca_harness/gates.py:609-673`
  catches `Exception` around directory creation, each row's write and move, and the staging
  removal. `test_no_exception_of_any_kind_leaves_the_evidence_step` refuses each of those calls
  in turn. A flow case also checks that the STOPPING line and the sweep still happen.
- Row identity: `no_command` is decided by `id(row)` (`template/src/pdca_harness/gates.py:591-606`).
  This is sound because `_assemble_matrix` (`template/src/pdca_harness/gates.py:2242`) passes the
  same row dicts through without copying them.
- Check's own logs: `_run_checks` still clears and writes only when `log_dir` is given
  (`template/src/pdca_harness/gates.py:891`). The new `shown` parameter defaults to `gate-logs`,
  so Check's paths and messages are unchanged.
- Fix count: `_fixes_on_line` (`template/src/pdca_harness/flow.py:2703`) reads only heads the fold
  recorded after its push, so a held-out bundle is not counted. It filters by target and removes
  duplicates by name.
- Several targets: the scan ends at the first failure, so any other recorded target can only be
  unverifiable. The fixed `UNVERIFIABLE on another target` wording
  (`template/src/pdca_harness/flow.py:2718`) is therefore accurate.
- Reuse: the patch uses the existing `_write_logs` / `_write_gate_log` writer. `integrate._rev`
  is similar to `_line_and_commit` (`template/src/pdca_harness/gates.py:609`), but does not return
  the branch or reject a directory that merely lies inside another checkout, so the separate
  helper is justified.

## Observation, no action needed

- `template/src/pdca_harness/gates.py:656`: when two rows share an id, only the last row's log is
  kept, while the message names both rows and says `output kept in …`. I confirmed this with a
  small run. The brief explicitly keeps Check's file naming, last one wins, so this is not a
  defect in the patch.

<!-- pdca:leaf-complete -->

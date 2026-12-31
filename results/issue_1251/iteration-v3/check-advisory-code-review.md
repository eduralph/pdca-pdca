# Advisory code review — issue 1251

**No finding needs a human or another build round.** The diff is clean on both lenses: correctness, and reuse/simplification/efficiency. Paths are relative to `$PDCA_TARGET`.

## Checked, no defect found

- **Partial writes** (round 1 finding): `template/src/pdca_harness/gates.py:650-668` writes each log under `.part` and moves it in with `os.replace`. A cut-off log is not left among the whole ones and does not overwrite an earlier row's log of the same name. If `.part` cannot be removed, the note says so.
- **Advisory row that never ran** (round 2 finding): marked at `template/src/pdca_harness/gates.py:602-605` and reported at `template/src/pdca_harness/flow.py:2689-2693`. The `id(row)` match holds because `_assemble_matrix` (`gates.py:2237`) passes the same row objects through.
- **Unreadable verdict or missing facts** (round 1 finding): `template/src/pdca_harness/flow.py:2667` states each missing fact. `template/tests/test_regate_evidence.py` now asserts this on the STOPPING line.
- **Combination wording**: `_fixes_on_line` (`template/src/pdca_harness/flow.py:2703`) counts only bundles recorded as on the line, filtered by target. The fold fills that record only after its push (`template/src/pdca_harness/integrate.py:801-802`), so held-out bundles do not count.
- **Verdict unchanged**: logs are written after `_finalize`, `_run_checks` clears a directory only when given `log_dir`, and a green re-gate never reaches the evidence step.
- **Reuse**: the patch extends `_write_logs` / `_write_gate_log` with a `shown` argument instead of adding a second writer.

## Validation

- I ran `tests.test_regate_evidence` and `tests.test_gates_overall_unverifiable` on the target: 64 tests, OK. I did not re-run the full suite; `gate-logs/T3-suite.log` records both of its suites as OK.
- `gate-logs/C4-verify.log` shows the reverted-code failures as assertion failures in the parts I read, not import errors.
- A separate probe of `run_integration` covered two gates sharing an id (last log wins, as the brief accepts) and output that is not UTF-8 (the capture loses it, which the brief puts out of scope). Neither raised out of the evidence step.

## Optional nit (no action needed)

- `docs/11-troubleshooting.md:309` says that `no output kept` means there is no directory. In one rare case (every log write failed and `.part` could not be removed, `template/src/pdca_harness/gates.py:662-668`) a directory with an incomplete file remains. The printed message names that path itself, so an operator is not misled.

<!-- pdca:leaf-complete -->

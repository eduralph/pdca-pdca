# Advisory code review: issue 1251

No bug found that changes a verdict, a stop or an exit code. Two small findings, both fixable by iterating.
The new test file was re-run on the target: 25 tests, OK. C4's red leg fails on assertions, not on imports.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/gates.py:648-652`: a log write that fails part-way leaves a truncated file that the message denies. `_write_gate_log` writes in place (`gates.py:1986`), so a full disk leaves a cut-off `<id>.log`. When no row's log succeeded, `log_dir.rmdir()` then fails on the non-empty directory and `suppress(OSError)` hides it; the "just made here, and empty" comment is wrong in this case. Reproduced with a `write_text` that writes 20 characters and then raises ENOSPC: `log_dir` is `None` and the note says the output could not be kept, but the directory and a partial `a.log` remain. When other rows' logs succeed, the cut-off file sits beside the complete ones with no mark in the file. Low severity: the message does give the write error and the file's path. Fix: in `_keep_regate_logs`, unlink the failed row's file before the `rmdir`, taking care not to remove an earlier row's log with the same file name; or keep the directory and say that the log is partial.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:2678-2679`: no test asserts the "its verdict could not be read (…)" text, which the brief lists as a case ("the message says what it has"). The existing `None` and `"garbled"` cells (`template/tests/test_gates_overall_unverifiable.py:291-294`) check only the `red` value from `_fold_lines`, never the printed line. The fallbacks for a result with no `rows`, `commit` or `log_dir` (`flow.py:2676`, `:2686`, `:2693`) are not asserted either. One flow case with `run_integration` mocked to return `{"overall": "garbled"}`, asserting on the STOPPING line, would cover them.

## Checked, nothing to report

- **Timing of the write:** logs are collected during the rows and written only after `_finalize` gives a verdict other than `pass`. Check's own path still clears and writes only when `log_dir` is passed (`gates.py:870`).
- **Directory per re-gate:** `mkdir` without `exist_ok` plus a numeric suffix never reuses an existing directory, same-second re-gates included.
- **Commit tested:** read before the first row, and not borrowed from an enclosing checkout.
- **Fix count:** `carried_heads` is filled only after a push (`integrate.py:801-802`) and the count is filtered by target, so bundles held out of the fold and other targets' bundles are excluded. An error in the count gives the wording that makes no claim.
- **Reuse:** the patch extends `_write_logs` and `_write_gate_log` with `shown` and adds no second writer.

<!-- pdca:leaf-complete -->

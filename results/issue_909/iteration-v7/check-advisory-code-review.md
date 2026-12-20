# Advisory code review: issue 909 (gate run writes only driver-captured evidence)

What I looked at: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I read the code at `$PDCA_TARGET`, which has the patch applied. I traced each entry point (`run_gates`, `_settle_rows` / `run_settled`, `pdca gates`, `pdca run`, `pdca signoff`) through the `_Watch` lifecycle (`preflight` → `start` → `check` per attempt → `finish` / `_clean_up`). I also checked the frozen gate evidence. C4 is red on 31 assertion failures, none of them import errors, and green on 29+27 tests. T3 passed: 4136 tests, OK.

**I found no P1 or P2 correctness bug in this diff.** These points all held up:

- **Exception paths.** A `_Touched`, `_Signalled`, `KeyboardInterrupt` or row exception goes through `finish(exc)` exactly once (`self.done`), at `template/src/pdca_harness/gates.py:1490-1508`.
  - `run_gates` re-raises after the line (`gates.py:275-277`).
  - `_settle_rows` returns `rec` only for a refusal that happened after `start` (`gates.py:410-417`). A `KeyboardInterrupt` that `release()` delivers again propagates and is not swallowed.
  - The child process is killed on any `BaseException` (`progress.py:354-356`), so a `_Signalled` leaves no gate child running past the audit.
- **When the baseline is taken.** `watch.start()` runs after `_snapshot_patch`, the settle marker and the tree build, and before the first row (`gates.py:743-748`). That matches the brief's "Where before is taken" case.
- **Log handling.** Logs are written only after `finish()`, and only when `watch.started` (`gates.py:278-279`). On the stub path and the worktree-mismatch path, `gate-logs/` is left alone, the same as before the patch: there too the old clear happened inside `with rows_on`.
- **Lock.** `_run_lock` (`gates.py:1017-1048`) uses a separate `.gate-run.lock` file beside the drive claim. `flock` works per open file, and no caller nests `run_gates` and `run_settled`, so the drive claim a flow holds can't deadlock it or refuse it by mistake.
- **Tests.** Every new cell fails without the fix except `test_d_d_a_clean_settled_round_writes_each_spliced_rows_log` (`template/tests/test_gate_provenance.py:432`). That one is a regression guard for the clean path, and it is meant to pass on `main` too. New symbols are reached through `getattr` or `mock.patch.object(..., create=True)` (`test_gate_provenance.py:471,480`), so the red leg fails on assertions, as the brief requires.

## Findings

- P3 (simplification) — `template/src/pdca_harness/gates.py:418-422`: in `_settle_rows`, the old `_identity(d) != seen` check is now dead code.
  - **Why it can't fire.** `patch.diff` and `check-settle.patch` are both owned entries. The `_Watch` started at `gates.py:396` compares them by identity (inode, size, mtime_ns, ctime_ns) after every command, and again in `finish()` at `:409`. So a write to either one is refused at `:413-416` before control gets here.
  - **The one other path.** If `broken is not None`, no command runs at all, so the identity can't move.
  - **Why it matters.** The message it would print ("their results are discarded and the rows stay pending") is the pre-#909 wording that the new docs paragraph replaced (`docs/05-check.md:695-702`). If it ever fired, it would also skip the one-line contract.
  - **Suggested fix.** Drop the `_identity` half and the now-unused `seen` parameter (`gates.py:349`, `:354`, `:358`). Keep `_mismatch(d, rec)`, which still catches a record/snapshot digest mismatch that the watch does not model. This is cosmetic, so a follow-up issue is enough.

No NEEDS-HUMAN items: I found nothing that needs an architecture or scope decision, and no implementation defect that needs another Do round.

<!-- pdca:leaf-complete -->

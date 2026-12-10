# Advisory code review: issue 918 (sizer-writes-before-do-hold), iteration 6

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This review is advisory and does not gate. Line numbers are from the patched target at `$PDCA_TARGET`.

## Correctness: no defects found

I found no correctness defect in this diff that needs a human or another build round. What I checked:

- **Sealed-bundle clean-up (the one finding this round was asked to close).** `_after_sizer` (`template/src/pdca_harness/leaves.py:2831`) reads `sealed` and `unlisted` before anything opens the bundle (`leaves.py:2856-2861`). It then runs the audit, `_scrub_planted`, `hold.settle` and `_discard_verdict` inside one `_opened_to_owner` block. The `finally` in `_opened_to_owner` sets the mode back even on an interrupt. The "Do NOT trust" trigger now fires only when the shut bundle could not be opened (`(shut and not opened)`).
- **Tests for that change.** Each one fails when the change is reverted:
  - The 555 cell checks for PLANNED, the forged set gone and mode 0o555 (`template/tests/test_sizer_provenance.py:375`).
  - The sealed plus tampered `brief.md` cell checks the put-back is byte-identical (`test_sizer_provenance.py:447`).
  - The reopen-denied cell uses a mocked `os.chmod` and keeps the "could NOT be taken out … Do NOT trust" line (`test_sizer_provenance.py:470`).
  - Further cells cover a set-back the host refuses (`test_sizer_provenance.py:499`) and an unlistable 0o300 bundle (`test_sizer_provenance.py:520`).
  - I re-ran `test_sizer_provenance` and `test_evidence_provenance` here: 80 tests, all pass. Gate C4 shows the module red with the fix reverted and green with it (`gate-logs/C4-verify.log`).
- **State read for a mode set back to unsearchable.** `now = state.state(d)` (`leaves.py:2924`) runs after the mode is set back. I probed a 0o600 bundle: it reads `UNPLANNED`, which is not PLANNED, so the line still says not to trust the state. This matches the new `docs/04-do.md` paragraph.
- **Interrupt and failure paths.**
  - When the sizer fails (`except Exception`), the code cleans up and refuses before the "continuing on the structural estimate" return.
  - An interrupt runs the clean-up under `suppress(Exception)` and then re-raises. `_refuse` prints the one refusal line before it returns (`leaves.py:3329-3333`), so the line still comes out even though the `DoRefused` is suppressed.
- **Callers.** `run_sizer` has one caller, `plan_policy.py:164`, and only when `before_do=True`. So the new `DoRefused` from `_sizer_pass` cannot reach a path outside Do.
- **The stamp.** `_stamp` (`leaves.py:2506`) writes a temp file under the `.pdca-stamp-` prefix and renames it into place. No owner-table pattern matches that prefix, so a leftover after an interrupt is no state. On `OSError` the temp file is removed.

## Reuse and simplification

These are non-blocking and not routed back to Do.

- `_sizer_audit` (`template/src/pdca_harness/leaves.py:2674`) is a third version of the bundle audit, next to `_audit_bundle` (`leaves.py:3590`) and `_audit_known` (`leaves.py:3612`). The differences are deliberate and described in the brief:
  - nothing is left in place for Check;
  - Do-owned paths are audited too;
  - the named-owner fallback covers more than the close marker.

  It does reuse `_fingerprint`, `_scrub_planted`, `_take_hold`/`_Hold.settle`, `_put_back_said` and `_refuse_unreadable`. As a later follow-up, one audit with a "sizer" flag could replace the three so they cannot drift apart. This is P3 and not for this PR.
- `_after_sizer` checks whether the bundle can be listed with a bare `os.listdir(d)` (`leaves.py:2859`), and `_sizer_audit` lists it again. The extra syscall is harmless, and the separate probe is needed to record the state before the bundle is opened. Nothing to change.

## Gate evidence

- T3 failed, but not because of this diff. `test_render_then_slice` failed on an API `overloaded_error 529` (`gate-logs/T3-suite.log:83-95`). `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` failed on the publisher `PATH` mismatch that the iteration 4 sign-off already recorded as known. Neither suite touches the sizer path.
<!-- pdca:leaf-complete -->

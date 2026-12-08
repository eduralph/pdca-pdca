# Advisory code review — issue #920 (do-exit-restores-pre-existing-bundle-inputs)

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This review is advisory and does not gate.

**Verdict: no blocking correctness defect found.** I checked the paths below against the target source at `$PDCA_TARGET` and found them sound:

- **Getting past the retry wrapper.** `_RetryHalt` is a `BaseException`. It is raised from `prompt_for` (`template/src/pdca_harness/leaves.py:4571-4572`). The wrapper `_invoke_leaf_resilient` (`leaves.py:837`) has only `except Exception`, and no `finally` or `BaseException` handler, so attempt 1's record stays unsettled. `except _RetryHalt` comes before `except OSError` and `except BaseException` in `_do_build_command`, so the one line is printed once.
- **An entry is never left missing.** `_swap_in` (`leaves.py:2916`) moves the old entry aside only when a directory is involved, and moves it back on any `BaseException`. If an interrupt lands right after the rename that put the entry back, the entry is named as not put back. That errs on the safe side, and docs 04 says so.
- **The "gone" check.** It now uses `_mine` instead of `owned` (`_audit_bundle`, `leaves.py:2840`). This gives the same result for names that really are Do-owned, and closes the case where a brief lists `./brief.md` as its test file. `before` holds only audited entries and `_mine` entries, so nothing else changes.
- **Reading a bundle that cannot be listed.** `_audit_known` / `_audit_or_known` still find `patch.diff` (through `owned`) and the close marker, as the fallback they replace did. They never raise an `Exception`.
- **The 64 MiB order.** It is deterministic (`leaves.py:3157-3185`): `brief.md`, then files by name, then directories, each with its files in sorted relative-path order. A directory is held whole or not at all.
- **Tests.** The retry cells use the real wrapper (`patch="_invoke"`). Failure and unreadable conditions come from path-scoped `os.replace` / `os.open` wrappers that root cannot bypass, and they patch no symbol the base lacks. The C4 log shows a real red: 47 failures pre-fix across the new module, plus the one changed #976 cell.

## Findings

- (P3, efficiency, no action needed) `template/src/pdca_harness/leaves.py:4553`: before launch the bundle is now read in full three times. First there is an extra `_bundle_listing` just for `_refuse_unreadable`. Then the real listing at `:4562` hashes everything again, and `_take_hold` (`:4565`) reads the held files a third time and calls `_refuse_unreadable` again on `before` (`:3157`). The early call is there so Do refuses before the driver writes `loop-telemetry.json` and the rubric snapshot, which is a fair reason. For bundles with large `iteration-v*/` archives this costs one extra hashing pass per Do. Not worth changing unless Do launch latency matters.
- (P3, behaviour note, no action needed) `template/src/pdca_harness/leaves.py:3171`: files of a directory that ends up not held still count toward the 64 MiB total (because it has an over-1 MiB file or a link/FIFO). That can push later entries out of the hold sooner than strictly needed. It errs toward fail-closed and matches the brief, which exempts only over-1 MiB files. The cell `test_the_files_of_a_directory_not_held_whole_still_count_toward_the_total` pins it on purpose. Recorded so a reader does not mistake it for an off-by-one.
- (Gate note, not a finding against this diff) `gate-logs/T3-suite.log` failures: `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails on a `PATH` difference, and `test_render_and_run.test_render_then_slice` carries that same failure up from the rendered tree. Neither touches the Do put-back path or any file this patch changes. All the Do-related suites pass in the same run: `test_evidence_provenance`, `test_builder_retry`, `test_build_error_log` and others.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->

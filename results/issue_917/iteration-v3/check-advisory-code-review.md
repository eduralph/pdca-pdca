# Advisory code review: correctness and reuse/simplification (issue #917)

**Result: I found nothing to fix on either lens.** I raised no NEEDS-HUMAN items. The notes below explain what I checked and why each item is not a finding.

## Correctness: checked, no defect found

- `template/src/pdca_harness/leaves.py:5182` (`_confine_and_seed`): the order of writes is safe if any step fails. The spawn marker is written before anything else. If the marker write fails, the leaf is not spawned and a `spawned: false` record is written. If the posture write fails, the stale record is deleted, so a missing record beside the marker counts as "unknown" (`template/src/pdca_harness/assemble.py:535`). Placeholder detection runs before the record is read (`assemble.py:554`), so a refused spawn or a vendor sandbox that could not start is never also reported as a weaker posture. This matches brief cases 10, 11 and 12, and the iteration-2 carry-forward (the decision is read from the bundle, not from config that may have changed since the run).
- `leaves.py` (`_seeded_posture`): the record reads exactly the keys the #935/#936 seed writes: `sandbox.filesystem.denyRead` and `sandbox.credentials.envVars` (`leaves.py:4368-4369`), and `excludedCommands`. It reads what was seeded rather than working it out again from config, as the brief requires. Doctor's prediction (`sandbox_posture`) and the spawn build `widened_by` through the same `_widened_by`/`_network_widened` code path, so they cannot drift apart.
- `template/src/pdca_harness/state.py:363` (`posture_gap`): fails closed. Only a literal `true` or a list counts as clean. The new advisory globs (`*.posture.json`, `*.spawn`) do not collide with the existing `check-advisory-*.md` globs (`assemble.py:408`, `:708`, `size_signal.py:363`), so no new file can be mistaken for an advisory review.
- `template/src/pdca_harness/config.py:690-697`: the strict parse of `posture_reason` follows the `network_access` pattern. A non-string, empty or whitespace-only value is treated as absent and reported with a `config:` line.
- `assemble.py:586` (`_posture_line`): operator text is collapsed to one line and `<!--` is neutralised, so a reason cannot hide the rest of §5 or fake the leaf-complete marker.
- Tests: each part (record, key, doctor rows, §6/§5) has its own assertions, including the cases where the reviewer or an advisory has no record or an unreadable one, a directory sits at the record path, and the config changes before a resumed Check. C4 is red before the fix and green after it.

## Reuse, simplification and efficiency

- `assemble.py:426` and `assemble.py:724`: `_posture_leaves`/`_weaker_posture` are evaluated twice per assemble, once for §6 and once for §5. That is a few small file reads per bundle, so it is not worth the coupling it would take to share the result. Not a finding.
- The shared helpers are used instead of copies: `_leaf_family` is factored out of `_check_leaf_confinement`, `_network_widened` out of `_sandbox_argv`, and `_replace_record` is reused for atomic writes.

## Gate evidence

- The non-gating T3 "fail" (`gate-logs/T3-suite.log:1483`) is not caused by this diff. It is one test, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, failing on a `PATH` value mismatch in the publisher leaf's environment. That test touches no symbol this patch adds or changes, and the publisher is out of scope for this issue. `test_render_and_run.test_render_then_slice` failed only because it runs the same inner suite (`gate-logs/T3-suite.log:1504-1512`). Not a finding against this diff.

<!-- pdca:leaf-complete -->

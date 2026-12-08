# Advisory code review — issue_1030 (builder-sandbox-claude-seeded-policy), iteration 5

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. The `path:line` citations are on `$PDCA_TARGET` with the patch applied.

**Summary:** I found no correctness bug in the production change. I checked the five v4 carry-forward fixes: `--settings`/`--agents` with `--setting-sources ""`, shared `refs/` no longer granted, lane detach, the hook and frontmatter screens, and the per-Do seed record. Each one holds as written. Two small items follow, neither blocking, and a note on the T3 red.

- **T3 red is not caused by this patch.** The driver suite has one failure, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`['PATH'] != []`, gate-logs/T3-suite.log:1466 and :3496). That is the publisher PATH red the v2 sign-off already tracks as a follow-up. The root suite's `test_render_and_run.test_render_then_slice` (gate-logs/T3-suite.log:83) fails only because it runs that same rendered suite. The `overloaded_error 529` lines around it come from stubbed transient-retry tests, not from a real model call. Nothing to fix here.

- NEEDS-HUMAN [impl] — The detach failure path is untested and does not stop Do: template/src/pdca_harness/leaves.py:5920-5924 (`worktree.detach`, template/src/pdca_harness/worktree.py:431). If a lane still holds a branch and `git checkout --detach` fails, Do prints a warning and launches anyway, knowing every commit the builder makes in that lane will fail. Confinement is not weakened: shared refs stay unwritable. The cost is a counted attempt. Only the success path has a cell (`NoLaneMovesASharedRef.test_a_lane_that_holds_a_branch_is_detached_so_its_commit_moves_none`). Either refuse before launch, like the other pre-launch holds, or keep the warning, but add a cell that forces `detach` to return False and checks the line. Without that cell, the warning branch can silently break. This is P3.

- Reuse (P3, not a defect): template/src/pdca_harness/leaves.py:5807-5813 repeats the logic of `_note_ignored_overrides` (leaves.py:7384). Both compute `[k for k in table if k in vars(pinned) and k != "name"]` and print a "[families.X] … ignored" line. The only difference is that the existing helper's text says "for this Check leaf". A `role` parameter on the helper would remove the copy. Line 5809 is also longer than the file's usual width.

Nothing else to report on either lens. In particular:
- `_drop_output_dir` and `_builder_left` (leaves.py ~2760-2790) still keep a non-empty output directory when there is no seed. A listing error still counts as "kept".
- `_class_without` never puts `]`, `\`, `*`, `?` or `/` at the end of a range for any `_PORTABLE` character.
- `_all_but` covers shorter names, longer names and same-length names that differ in at least one character.
- The new `doctor` Linux gate (doctor.py:985) and `_builder_sandbox_expected` match the `variant:` and `escalation:` labels that `_command_leaves` produces.
- The live cell asserts `"builder" in init.agents`, so it covers the `--agents <file>` delivery.
<!-- pdca:leaf-complete -->

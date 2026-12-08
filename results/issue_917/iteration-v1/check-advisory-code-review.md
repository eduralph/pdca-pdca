# Advisory code review — issue #917 (reviewer sandbox posture visible)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited below is on the patched target at `$PDCA_TARGET`. The gates pass (C4 red→green, T3 suites OK).

- NEEDS-HUMAN [impl] — **A Check advisory with no posture record does not fail closed, but the reviewer does.** `_reviewer_spawned_unrecorded` (`template/src/pdca_harness/assemble.py:518`) checks only the reviewer. `_posture_items` (`assemble.py:535`) loops over the records that exist, so a command-mode advisory that spawned and has no record gets no §6 item. That can happen at run time. `_write_posture` (`template/src/pdca_harness/leaves.py:5092`) deletes the stale record when its write fails, and its docstring says this is safe because "no record is read as a weaker posture (`assemble`)". That holds for the reviewer only. For an advisory, a failed write followed by a codex or widened run gives a bundle that reports nothing. The brief's fail-closed rule covers anything it does not list ("a posture the harness cannot show is … un-widened is … NEEDS-HUMAN on the bundle it ran for"), and case 17 says advisories are "judged like the reviewer". Fix: add an advisory twin. The trigger is a `check-advisory-<id>.md` that is not a placeholder (or a settled `check-advisory-<id>.error.log`) with no `check-advisory-<id>.posture.json`, for an id whose configured spec is command-mode. Add a test that removes the advisory record after a spawn.

- **The same posture is computed twice per `doctor` run.** `_sandbox_expected` (`template/src/pdca_harness/doctor.py:261`) calls `_check_postures(cfg, quiet=True)`, and `_posture_rows` (`doctor.py:291`) calls `_check_postures(cfg)` again. Each call runs `_check_leaf_confinement` for every leaf. The `run()` gate at `doctor.py:876` calls `_command_leaves(cfg)` a third time. The cost is small and the output is correct. It exists only because the quiet call has to swallow the `_note_ignored_overrides` / `_names_claude_code` notes that the loud call then prints. Computing the postures once in `run()` and passing them to both would remove the `contextlib.redirect_stderr` trick. Simplification only.

- **`advisory_block` strips the same prefix three times per advisory** (`template/src/pdca_harness/assemble.py:689-694`): `p.stem.removeprefix('check-advisory-')` appears in the heading and in both `_posture_line` arguments. Binding it once, for example with a helper or by iterating over `(leaf_id, p, t)`, would make it easier to read. Cosmetic.

- **`doctor` and the spawn work out `widened_by` from different sources.** `sandbox_posture` (`template/src/pdca_harness/leaves.py:5104`) uses `cfg.leaf_unsandboxed_commands`. `_seeded_posture` (`leaves.py:5065`) uses the `excludedCommands` that was actually seeded. For a confined leaf the two agree today, because `_seed_sandbox_settings` copies the list verbatim (`leaves.py:4893-4894`). If the seed ever filters that list, the doctor row and the bundle record would disagree. This is deliberate (doctor predicts, the record observes), and the shared `_network_widened` predicate (`leaves.py:4731`) covers the network half. It needs no action now. A shared helper for the command half would stop the two from drifting apart.

I found nothing else on either lens:
- The refused-spawn path writes `spawned: false` before `unavailable()` (`leaves.py:5153`), and the vendor-sandbox placeholder is excluded by `_ran_nothing`.
- The stub paths remove stale records (`leaves.py:3686`, `:5614`).
- The archive and owner lists are updated together (`state.py`), and adding the posture glob to `DOWNSTREAM_GLOBS` correctly counts as cycle evidence in `has_cycle_evidence`.
- `posture_reason` is parsed strictly and fails closed (`config.py:690-697`).
- The §5 line collapses whitespace and neutralises `<!--`.
- The pinned doctor tests are rewritten so they can still fail.

<!-- pdca:leaf-complete -->

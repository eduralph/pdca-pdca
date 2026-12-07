# Advisory code review — issue_1052 (round 5: the round-4 ruling's three fixes)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency.
Scope: the three implementation findings in the round-4 sign-off ruling (brief "Iteration 4 —
carry-forward"), which says to touch nothing else. Every `path:line` below is on the patched
target at `$PDCA_TARGET`.

## Findings

No correctness defect and no reuse or simplification change that is worth a round. Each ruled
fix is correct as built, and each has a cell that can fail.

- **Fix 1 (`config.worktree` smudge filter after a killed driver): correct.**
  `_lane_settings_ok` (`template/src/pdca_harness/worktree.py:224-244`) runs inside
  `_lane_git_dir` (`worktree.py:275`) before the first lane git (`:277`). It does not write
  its own parser. It reuses #1029's `leaves._settings` and `leaves._inert`
  (`template/src/pdca_harness/leaves.py:4126`, `:4149`) and the shared `_small_file` reader
  (`worktree.py:150`), as the ruling asks.
  - An unreadable, linked or oversized file reads as `"?"`. Then `_settings` is None and
    `_inert` is False, so the lane fails closed.
  - The comparison copy is taken from the primary's `--absolute-git-dir`, not from the
    `common` that `_lane_git_paths` already resolved. That is right: for a primary that is
    itself a linked worktree the two differ, so the extra `rev-parse` is not redundant.
  - Cells: `template/tests/test_gate_input_integrity.py:1782` (red) and `:1883` (the
    green guard for a copied file).
- **Fix 2 (lane re-check between retries): correct.** `prompt_for`
  (`leaves.py:4893-4906`) runs `_after_builder(..., settle=False)` before attempt N > 1.
  - The wrapper calls it after the backoff sleep and right before `_invoke`
    (`leaves.py:990`, after `:1029`), so there is no window between the check and the spawn.
  - `_RetryHalt` gets past the wrapper's `except Exception`. The `finally` at `:4937` then
    settles the launch record, because the HEAD was put back detached at `launched`.
  - The second `_git_redirects` pass in that `finally` is repeated work but harmless: the
    first pass already put things back, so it finds nothing new and prints no duplicate line.
  - Cell: `test_gate_input_integrity.py:542`. It drives the real retry wrapper, faking only
    `_invoke`, with a no-plant guard that must reach BUILT.
- **Fix 3 (wrapped command that never starts): correct.** `_exec_watched`
  (`leaves.py:870-913`) with `_EXEC_PROBE` (`:859-867`) replaces round 3's
  `shutil.which` preflight (`_command_or_raise` is gone).
  - Only the write end of the pipe is passed (`pass_fds`). The read end is not inheritable
    under PEP 446.
  - The probe clears close-on-exec before `execvp`, so EOF comes on a successful exec. A
    wrapper that dies before the probe runs yields no `+`, and the code reads that correctly
    as "never started".
  - `started()` blocks until exec, which is safe because the only wrapper is
    `systemd-run --user --scope` (`leaves.py:262`), which execs in place.
  - `run_with_heartbeat` kills and reaps the child and closes its pipes before re-raising
    (`template/src/pdca_harness/progress.py:250-261`).
  - Cell: `test_gate_input_integrity.py:1060`. It covers unwrapped, `env --` and real
    `systemd-run`, for both headless and interactive.
- **Out of scope here:** the P3 cleanups the ruling declined (a shared base-tree setup
  helper; passing a checked gitdir to `attached` / `head`, which would also save the repeated
  `_lane_git_dir` → `_lane_settings_ok` probing) are not raised again, per the rubric's
  Severity rule.
- **T3 red is not this diff's:** both suites fail on the same single test,
  `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`gate-logs/T3-suite.log:1466`, `:3495`). The root suite's `test_render_then_slice`
  failure (`:83`) is the rendered copy of that suite failing on the same test. The brief
  lists this as T3's pre-existing publisher PATH red, out of scope. The C4 gate passes, red
  before the fix and green after (`gate-logs/C4-verify.log`, last line).

The diff is clean on both lenses for this round's scope.

<!-- pdca:leaf-complete -->

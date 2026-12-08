# Advisory code review — issue_1052 (round 6)

Scope: the three round-5 rebuild items: the interactive wrapper that exits before the probe, the `#!/usr/bin/env` resolution, and the `config.worktree` refusal with no exception for copied settings. I read them against `$PDCA_TARGET`, and checked how each one interacts with the earlier rounds' launch and put-back code. Per the rubric, earlier P3 items, DCO and metadata are not raised again.

## Findings

- NEEDS-HUMAN [impl] — **A headless Do whose memory wrapper exits 0 without running the probe is still taken for a launch that went normally** (`template/src/pdca_harness/leaves.py:853-859`, `:4845-4854`; `template/src/pdca_harness/progress.py:250-261`). Round-5 item 1 says: "when the builder never started, a normal return is a refused launch too". The fix is applied only in the interactive branch (`leaves.py:819`, `:825-831`, which raises `LeafError` when `started()` returns False).
  - In the headless branch, `started()` is passed to `run_with_heartbeat` as `on_spawn`, and its `False` return is dropped. So the "never started" case is caught only because the wrapper exits non-zero (`:859`). The `_exec_watched` docstring (`:902-903`) relies on the same assumption: `systemd-run` exits 1.
  - A wrapper that exits 0 before the probe would make `_invoke` return normally with `run["spawned"]` unset. `_do_build_command`'s put-back runs only under `except BaseException` (`:4847-4853`), so the held lane stays detached and Do goes on as if the builder had run.
  - The in-tree wrapper (`systemd-run`) does exit non-zero in that case, so this is P3 in practice. But the ruling is stated generally, and the new cell (`template/tests/test_gate_input_integrity.py:1168-1194`, `exit 42`) cannot show the gap.
  - Simplest fix: handle it in one place for both branches. Either raise the same `LeafError` in `_invoke` when the watched `started` returned False, whatever `rc` is, or have `_do_build_command` treat a normal return with `not run.get("spawned")` as a refused launch. Add an `sh -c 'exit 0'` wrapper subcase to the cell.

- (P3, no action required) **`_env_shebang_missing` matches the kernel's shebang behaviour and fails safe** (`template/src/pdca_harness/leaves.py:950-1011`):
  - It finds the command the way `Popen` would: from `os.get_exec_path(run_env)`, with relative entries taken from `workdir`.
  - On Linux it takes everything after `env` as one word unless that word starts with `-S`, and it returns None, so the launch goes ahead as before, for anything it cannot be sure of (`-i`/`-u`/`-C`/`-P`, `PATH=`, quoting, a file that is not a regular file, a line cut off at 256 bytes).
  - It never raises, because every path is under `except (OSError, ValueError)`.
  - The Linux-only subcases (`sh -e`, `sh\r`) in `test_gate_input_integrity.py:1112-1113` pin this down. No defect found.

- (no action) **`_lane_settings_ok` now enforces the round-4 ruling as written** (`template/src/pdca_harness/worktree.py:224-238`). It reuses `leaves._settings` / `_small_file`, so no reader is duplicated. `_added_refused` (`worktree.py:241-260`) gives the copied-from-main case its own refusal text, which names the file. The `git_copy` / `_inert` copied-settings leg that is still in `leaves.py:4247-4258` belongs to #1029's after-builder check (`:4577`), not to this lane check, so it is not dead code left behind by the patch.

- (no action, gate adjudication) **Both T3 reds come from the publisher PATH test the brief puts out of scope**:
  - `gate-logs/T3-suite.log:1466` and `:3495` are `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, failing on `['PATH']`.
  - The root suite's `test_render_then_slice` (`:83`) fails on the rendered instance's suite. The excerpt there shows the same run (3454 tests, 1 failure at `:1487-1489`).
  - No new test in `test_gate_input_integrity.py` appears among the failures.

Otherwise both lenses are clean for this round's changes. No new duplicated logic, no resource leaks (`_exec_watched` closes both pipe ends in `finally`, and `run_with_heartbeat` kills and waits for the child when `on_spawn` raises), and no hot-path cost beyond one read of up to 256 bytes per Do launch.

<!-- pdca:leaf-complete -->

# Advisory code review: issue #1099 (gemini `--include-directories` widening)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is on `$PDCA_TARGET`.

## Correctness

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5953`: `_gemini_widened` detects Windows with `os.name == "nt"` only. Sibling #1098's `_gemini_sandbox_env` in the same file also treats a Cygwin or MSYS2 Python as Windows when the environment has a `PATHEXT` (`leaves.py:6000-6009`): "which calls itself POSIX but launches a Windows binary". On such a host the new reader uses POSIX rules for a native win32 gemini-cli in three ways:
  - it takes the home directory from `$HOME`, not `%USERPROFILE%`;
  - it does not expand a `~\` prefix;
  - it normalises with `posixpath`.

  Most of these values still end up outside the bundle and output directory, so the line prints anyway (fail-closed by accident). The exception is a `%USERPROFILE%/..`-style value when the Cygwin `$HOME` and the Windows profile are laid out differently: it can be placed inside `d` when gemini-cli actually grants somewhere else, which is a missed line. P3. Suggested fix: reuse #1098's `any_case`-style test (`os.name == "nt" or PATHEXT`) here, or say in the docstring and in `docs/04-do.md` that this reading is native-Windows/POSIX only. No cell covers it, and no cell covers the `~\` expansion, which `gemini_resolve_path` gates on `windows`.
- `template/src/pdca_harness/families.py:666-670` matches the brief's `coerceCommaSeparated` description:
  - a lone `--include-directories=` keeps `""`, which resolves to the lane and prints the line (fail-closed);
  - in any other list, empty or blank elements are dropped after a JS-style trim;
  - `--no-include-directories` becomes `None`, and `leaves.py:5961-5963` reports it.

  No defect found.
- `template/src/pdca_harness/leaves.py:5956` and `:5976-5978` compare the element's real path against the real paths of `d` and `staging` using `Path.is_relative_to`, so this is a path-component check, not a string-prefix one. A symlink inside the bundle that points out of it is caught, because the comparison uses the target's real path. An ancestor such as `/` or `~` is not contained in either grant, so it prints the line, as the brief requires. No defect found.

## Tests

- `template/tests/test_builder_sandbox_gemini_include_dirs.py:328-329`: the brief's two fail-closed cells (a bare trailing flag, and a `-`-leading value after a space) do not fail when this child is reverted. The test says so itself (`:22-24`): #1098's reader already reports them as unread. The brief's Falsifiability section claims "both fail-closed cells are red" with C reverted. This child's own fail-closed coverage comes from the `=-x`, comma-list `-x` and `--worktree` cells (`:326-327`, `:330-331`), and C4 passed on those. So this is a mismatch between the brief and the test, not a bug in the test. Informational for the reviewer and the human. It is not an implementation defect.
- `template/tests/test_builder_sandbox_gemini.py:242`: replacing `--include-directories skills` with `--allowed-tools skills` is correct. Both options are `list` kind (`families.py:448`, `:452`), so the cell still tests that an option's value is not read as a subcommand. The old argv would now print the widening line, because `skills` resolves to a relative path in the lane.
- Gate evidence: T3 (`gate-logs/T3-suite.log`) shows two failures, neither in a module this patch touches. `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails on a different `PATH`. `test_render_and_run…test_render_then_slice` fails after `overloaded_error 529` transient-infra retries. I attribute neither to this diff.

## Reuse and simplification

- `template/src/pdca_harness/families.py:660-662` duplicates the one-pair-of-quotes stripping for `--x="v"` that `_gemini_parse` already does for booleans at `families.py:562`. Doing the stripping once inside `_gemini_parse` for every `=` value (where `eq` and `not short` hold) would remove the second copy. The `" " not in head` test in the copy recovers, from the `said` string, information `_gemini_parse` already had. P3, optional.
- `template/src/pdca_harness/families.py:654`, `:676` and the existing `:590` run the full second parse of the same argv three times per gemini launch (`gemini_argv_unconfined`, `gemini_include_dirs`, `gemini_cwd_moved`). This happens once per Do, not in a hot path, so the cost is negligible. Passing in one `sets` list would be simpler but is not needed.

Overall: no blocking correctness defect is introduced. The only item to send back to Do is the Windows-detection inconsistency above.

<!-- pdca:leaf-complete -->

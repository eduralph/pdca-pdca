# Advisory code review — issue_1099 (gemini `--include-directories` widening)

Two lenses: correctness bugs the patch introduces, and reuse/simplification/efficiency. Line numbers are from the patched tree at `$PDCA_TARGET`.

**Result: no NEEDS-HUMAN findings.** I traced these paths and found them correct:

- **Removing the driver's own grants.** `gemini_include_dirs` (`template/src/pdca_harness/families.py:664-682`) removes each of the driver's own grants once. It matches on the exact `(said, value)` pair that `_gemini_parse` gives for the words `_builder_launch` appends (`template/src/pdca_harness/leaves.py:216`, after the operator argv). An operator's identical `--include-directories <d>` removes the same tuple either way, which is harmless. A `--` in the operator argv hides both the operator values and the driver's values from the parse. A trailing operator option that would swallow the driver's flag is already caught as unread by `gemini_argv_unconfined` before `_gemini_widened` runs (`leaves.py:5932-5934`).
- **The iteration-1 comma `TMPDIR` regression is fixed by design.** The driver's grants are never split or classified. The `DriverGrantsWithCommaAndPercent` guard pins this (`template/tests/test_builder_sandbox_gemini_include_dirs.py:724-744`).
- **The iteration-1 non-ASCII assertion issue is fixed.** The test's `_named` and the production reason both `json.dumps` the real path, so escaping matches on both sides (`leaves.py:6017`, test `:423-425`).
- **The Cygwin/MSYS2 iteration-1 finding is addressed.** `_windows_like` (`leaves.py:5940-5945`) is extracted, reused by `_gemini_sandbox_env` (`leaves.py:6048`), and used to fail closed for every operator value.
- **Fail-closed branches.** A non-string value, a `-`-leading value, a relative value under `--worktree`, a `%` in the path, a drive-relative result and a `realpath` error (`ValueError` on NUL is caught) each print the line rather than pass silently (`leaves.py:5982-6018`).
- **Quote stripping.** The `" " not in head` test in `_gemini_include_values` (`families.py:656-659`) strips quotes only from the `=` form, even when a space-form value itself contains `=`.
- **The edit to sibling #1098's test.** In `template/tests/test_builder_sandbox_gemini.py:242`, `--include-directories skills` becomes `--allowed-tools skills`. Both options are the same `list` kind, so the cell still proves "a value after a list option is not a subcommand". Under the new reading, the old cell would have printed the widening line because it grants the relative `skills`.
- **The test can fail.** C4 is red without the fix (32 failures) and green with it (`gate-logs/C4-verify.log`). The reader cells use `getattr`, as the brief requires.

Minor notes (P3 / informational, no action needed for acceptance):

- **Efficiency/reuse nit.** One launch parses the same spawned argv with `_gemini_parse` four times: two passes in `gemini_argv_unconfined`, then `_gemini_include_values` and `gemini_cwd_moved` (`families.py:651`, `:690`, called from `leaves.py:5978` and `:5982`). One `_GEMINI_OPTIONS` parse could feed both new readers. It runs once per Do, so the cost is negligible; simplification only.
- **Edge case, fails closed.** With `HOME=""` in the builder's environment, `~` resolves to `""`, which `posixpath.normpath` turns into `.`. That is joined to the lane and reported as widening (`leaves.py:5976-5977`, `families.py:707`). This may be a false positive against Node's `os.homedir()`, but it is degenerate and fails closed. Not worth a round.
- **T3 is red, but the red rows do not touch this diff's code.** They are `test_render_and_run.test_render_then_slice` (transient `overloaded_error 529` from a live leaf, `gate-logs/T3-suite.log:83-100`) and `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` for family `claude` (`gate-logs/T3-suite.log:2106`, `:5913`). This is the same publisher `PATH` failure the iteration-1 carry-forward recorded as red on the base too. The T3 log shows no failure in the gemini suites.

<!-- pdca:leaf-complete -->

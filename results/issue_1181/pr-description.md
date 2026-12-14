## Summary
**User impact:** When `pdca doctor` warns about the secret guard, a folder, setting or program name containing unusual characters is printed straight to your terminal. It can then garble the report, overwrite part of it, or make up a line that looks like it came from doctor.

This change prints those characters as visible codes (for example `\x1b`) in all three warnings that had the problem. The wording of the warnings does not change, and ordinary names look exactly as before.

Reported in [#1181](https://github.com/eduralph/pdca-harness/issues/1181). The issue names the git directory; this also covers the configured hooks path and the pre-commit program, which had the same fault in the same check.

## What to look at
The change is in `template/src/pdca_harness/doctor.py`, in the secret guard check: three messages now pass the name they show through the escaping helper that the worktree warning already uses.

To see it, take a clone with the secret guard activated, run `git config core.hooksPath "$(printf 'rel\033[2Khooks')"`, then run `pdca doctor`. Before the change, the terminal obeys the hidden "erase line" sequence. After it, the warning shows `rel\x1b[2Khooks`.

Not covered: a `core.hooksPath` value that is not valid UTF-8 still makes doctor stop with a `UnicodeDecodeError` before it prints this row. That happens when the setting is read, not when it is printed, and is left for a separate change.

## Root cause
`secret_guard_status` inserted three values into its warning text without escaping them: the git directory, the `core.hooksPath` string and the pre-commit executable path. `_printable_path` existed for this, but only the worktree warning used it.

## Fix
- The three messages insert their value through `_printable_path`.
- `_printable_path` now accepts `Path | str` (type hint and docstring only; the body is unchanged). The two string values are escaped as written and not re-parsed with `Path(...)`, which would show `./hooks/` as `hooks`.

The warning about a failed trial activation is unchanged: it quotes the activation script's own error output, not a name that doctor inserts.

## Verification
Line numbers refer to the files with this change applied.

- **Claim:** the relative or in-work-tree hooks path warning escapes the configured value and keeps its spelling.
  - **Checked:** `template/src/pdca_harness/doctor.py:859-860`
  - **Test:** `test_a_relative_hooks_path_is_named_printably_and_as_written` (`template/tests/test_doctor.py:1443`): `./hooks/` unchanged; ESC and a right-to-left override escaped.
- **Claim:** the symlinked-file warning escapes the git directory.
  - **Checked:** `template/src/pdca_harness/doctor.py:871`
  - **Test:** `test_a_symlinked_artifact_names_the_git_directory_printably` (`template/tests/test_doctor.py:1426`): plain name unchanged; ESC, CR and a non-UTF-8 byte escaped.
- **Claim:** the pre-commit-inside-a-checkout warning escapes the executable path, whether it was found on `PATH` or recorded at activation.
  - **Checked:** `template/src/pdca_harness/doctor.py:884-886`
  - **Test:** `test_a_pre_commit_on_path_in_the_clone_is_named_printably` and `test_a_recorded_pre_commit_in_the_clone_is_named_printably` (`template/tests/test_doctor.py:1463`, `:1480`). A bad byte in a recorded path is already shown as the Unicode replacement character, and stays that way.
- **Red to green:** with the new tests kept and only the production change reverted, `tests.test_doctor` has 8 failing subtests. With the change, all 92 tests pass with none skipped. Each new case compares the whole warning string.

Fixes #1181

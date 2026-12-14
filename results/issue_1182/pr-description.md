## Summary
**User impact:** `pdca doctor` can tell you the secret guard is fine when it is not running. If the setting that tells Git where to find its hooks has a stray line break at the end, Git looks in the wrong folder, so your commits are not checked for secrets. Turning the guard on again refuses with an explanation, but doctor showed OK, or for other placements of the line break, gave a different reason.

With this change doctor warns about the line break, asks you to set a plain absolute path, and shows the command that activates the guard.

Reported in [#1182](https://github.com/eduralph/pdca-harness/issues/1182).

This branch is built on top of #1188 (the fix for #1181), which changes the same check. Until #1188 is merged, this PR also shows its changes.

## What to look at
The change is one extra check in the secret guard part of `pdca doctor`, in `template/src/pdca_harness/doctor.py`, with new tests in `template/tests/test_doctor.py`.

To see the problem, take a clone where the secret guard is active with its hook in a folder of your own, set by `core.hooksPath`. Then run `git config core.hooksPath "$(git config core.hooksPath)"$'\n'` (bash) and `pdca doctor`. Before the change the guard row is OK. After it, the row warns that `core.hooksPath` contains a newline.

Not covered, and unchanged here:
- Doctor still trims surrounding whitespace for its other hooks path checks, so for a value that is only a space it says "empty" where the guard says "relative".
- Doctor does not report the guard's "set but cannot be read" refusal as such.
- A `core.hooksPath` that is not valid UTF-8 still makes doctor stop with an error.

## Root cause
The activation script (`template/.secret-guard/activate.sh:163-166`) refuses a `core.hooksPath` that still has a newline after one trailing newline is dropped, and `secret_guard_status` did not apply that rule. It read the value as text and stripped it, so a trailing newline disappeared before any check saw it.

## Fix
- `secret_guard_status` reads the value through the existing `_hooks_path_at` helper (bytes, exactly one trailing newline removed) and warns if a newline is left.
- The check runs before the worktree, empty, relative and "not active" checks, matching the script's order.
- The warning does not quote the value, so it stays on one line.
- The design comment that named one rule doctor applies itself now names both.

`activate.sh` and the guard version are unchanged.

## Verification
Line numbers refer to the files on this branch.

- **Claim:** doctor reads the value the way activation does.
  - **Checked:** `template/src/pdca_harness/doctor.py:739-746` against `template/.secret-guard/activate.sh:152-155`.
- **Claim:** a newline in the value gives the newline warning, ahead of the other hooks path findings.
  - **Checked:** `template/src/pdca_harness/doctor.py:843-847`, before the worktree check that follows it.
  - **Test:** in `template/tests/test_doctor.py`, `test_a_trailing_newline_in_hooks_path_warns` (`:1516`), `test_a_newline_inside_hooks_path_warns` (`:1523`), `test_a_hooks_path_of_only_a_newline_warns_as_a_newline` (`:1529`) and `test_a_newline_in_hooks_path_comes_before_a_diverging_worktree` (`:1535`). Each also checks that the real activation script refuses the same clone for a newline. All four fail without the production change and pass with it.
- **Claim:** a carriage return is not reported as a newline.
  - **Test:** `test_a_carriage_return_in_hooks_path_is_not_a_newline` (`template/tests/test_doctor.py:1545`). It passes before and after by design; it failed against a trial text-mode version of the check.

Fixes #1182

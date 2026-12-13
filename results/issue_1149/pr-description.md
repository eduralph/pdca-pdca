## Summary
**User impact:** `pdca doctor` can say the secret guard is OK while one of the clone's worktrees does not actually run it, so someone committing in that worktree has no secret scan from the guard although doctor told them they were covered. Running the guard's own activation in the same clone refuses it.

This PR makes doctor apply the same worktree rule as secret guard v11: it now warns, names each worktree's git directory that differs, and says how to fix it.

Reported in [#1149](https://github.com/eduralph/pdca-harness/issues/1149).

## What to look at
The change is in doctor's secret-guard row. Some clones that showed OK before will now show a warning; these are clones the guard itself would refuse to activate.

To try it, in a clone where the guard is active:

1. `git worktree add ../linked -b linked`
2. Create a config file outside the clone containing `[core]` and `hooksPath = /some/other/dir`.
3. `git config includeIf.onbranch:linked.path /path/to/that/file`
4. Run `pdca doctor`. Before this change the row is OK; now it warns and names `.git/worktrees/linked`.

The warning asks you to write `core.hooksPath` identically in every worktree, or unset it everywhere, and then run activation again. Values are compared as written, so a trailing slash or a symlinked spelling of the same directory counts as different, as it does for the guard.

## Root cause
Doctor still used the narrower rule from the previous guard version: it checked worktrees only when `extensions.worktreeConfig` was on, and then read only their per-worktree setting. Its trial activation runs in a throwaway copy that has no worktrees, so that could not catch the difference either.

## Fix
All in `template/src/pdca_harness/doctor.py`:

- `_worktree_divergence` replaces `_worktree_overrides` and mirrors the loop in `activate.sh`. It reads the effective value through the common git directory (unless the main worktree is bare) and through every `worktrees/*` entry that has a `gitdir` file, dot-prefixed names included.
- Values are read as bytes and only Git's final newline is removed. A text-mode read would turn a trailing carriage return into a newline and fail on a value that is not UTF-8.
- The common git directory is read the same way. Previously `.strip()` could drop a trailing space from a directory name, and text mode could change a carriage return, so the rest of the row looked in the wrong place.
- Bytes that are not UTF-8 and non-printable characters in the named directories are escaped in the warning, so a name cannot break or overwrite that line.

Not covered here: later warnings in the same row still print the git directory unescaped, and doctor does not check for the guard's separate refusal of a `core.hooksPath` value containing a newline.

## Verification
- **Claim:** doctor names the git directories the guard's worktree check would name.
  - **Checked:** `template/src/pdca_harness/doctor.py:736-770` against `template/.secret-guard/activate.sh:147-209`.
  - **Test:** `template/tests/test_doctor.py:1177-1186` requires a warning naming exactly the expected directory, and requires the real activation script to refuse and name it too.
- **Claim:** conditional includes, dot-prefixed git directories, literal differences and unreadable values are flagged.
  - **Test:** `template/tests/test_doctor.py:1208-1262` (`gitdir:`, `onbranch:`, `.topic`, trailing slash, unexpandable `~user`, carriage return, non-UTF-8 value). A missing checkout is still checked.
- **Claim:** a bare repository's own directory is never named, its linked worktrees are compared, and unusual directory names are handled.
  - **Test:** `template/tests/test_doctor.py:1264-1275` and `:1291-1317`.
- **Claim:** the warning keeps its place in the row, ahead of the other `core.hooksPath` checks.
  - **Checked:** `template/src/pdca_harness/doctor.py:838-846`.
- **Red to green:** with the updated tests, all 88 tests in `tests.test_doctor` pass with the fix; with the `doctor.py` change reverted there are 11 failures and 1 error. The bare-directory test passes both ways, as a regression guard.

Fixes #1149

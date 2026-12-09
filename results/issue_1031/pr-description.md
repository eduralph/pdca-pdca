## Summary
**User impact:** if you use codex as the builder, it could write into the issue's own result folder, where later steps read and trust the files. And if its settings switched its safety sandbox off or widened it, it started without any warning.

This PR stops giving the codex builder write access to that folder, closes off the shared temporary directories, and prints a warning when its command line does not show a confined sandbox. The warning does not block the run.

Reported in [#1031](https://github.com/eduralph/pdca-harness/issues/1031).

## What to look at
- **What changes for a codex user.** The builder can still read its brief, but writes its results only to its output folder. It gets a private temporary folder that is removed when it stops. If that folder cannot be recreated empty before a retry, the retry does not start.
- **When you will see a warning.** One line containing `ran unconfined` and `codex`, with the reason. Examples: `danger-full-access`, `--yolo`, a config profile (`-p`), extra writable directories that reach the project's own folders, or no sandbox mode at all.
- **Try it.** Add `--yolo` to the codex builder's command in `pdca.toml` and run a build step: the warning appears. With the shipped `codex exec --sandbox workspace-write` it should not.
- **Other builders.** Gemini keeps the access it had. The way every agent's command line is assembled was moved into one shared function, intended to keep the same order.

## Root cause
The launch code granted the bundle directory to every non-Claude family that had a directory-grant flag (#230), codex included. The "is this builder confined?" check treated codex as sandboxed by name and never read its arguments.

## Fix
- **Grants** (`leaves.py`, `_codex_launch`): the output directory plus the git directories a commit writes, never the bundle.
- **Temp roots:** a new `temp_roots_off_argv` family setting adds `exclude_slash_tmp=true` and `exclude_tmpdir_env_var=true`. `TMPDIR` is `<output dir>/tmp`, removed before results are copied back. A non-list override raises `ValueError`.
- **One composition:** the spawn and the check both build the command line through `_spawn_argv`, so they read the same arguments.
- **The rule** (`families.py`, `codex_argv_unconfined`): confined needs at least one sandbox mode codex actually reads, every mode `workspace-write` or `read-only` in any order, both temp-root keys `true`, and no bypass, profile, output-file, remote, worktree or widening option.
- **Config keys:** a quoted or differently cased key such as `"sandbox_mode"` or `SANDBOX_MODE` counts against confinement but never for it, because codex-cli 0.172.0 ignores it.
- Docs, the config reference and the `pdca.toml` template comments are updated.

## Known limits
- `writable_roots` and other sandbox settings in `~/.codex/config.toml`, and feature toggles, are not read.
- These are not screened yet: `--approve-for-me`, `-c projects."<path>".trust_level=…` (the config form of `--trust`), and a confining `-s` placed before `exec`, which was not confirmed to reach `exec`.
- A double-quoted `-c` value containing an out-of-range `\U` escape such as `\U00110000`, even on an unrelated key, raises `ValueError` and stops the build step before the builder starts.
- The git grant is new for codex. In a worktree it includes the shared object store (`objects/info/alternates` included), which is not checked after the builder stops. The Claude builder has the same grant.

## Verification
Line numbers are for this branch (PR target: `main`). Paths under `src/` and `tests/` are inside `template/`.

| Claim | Where |
|---|---|
| Codex takes its own launch path, with no bundle grant | `src/pdca_harness/leaves.py:5787-5788`, `:5809-5830` |
| The check reads the same command line that is spawned | `src/pdca_harness/leaves.py:205-227`, `:817-819`, `:5828` |
| The confinement rule | `src/pdca_harness/families.py:337-407` |
| Extra directory grants are checked against the project's folders | `src/pdca_harness/leaves.py:5868-5898` |
| Temporary folder is removed on stop; a retry needs a fresh empty one | `src/pdca_harness/leaves.py:5845-5865`, `:6253-6258`, `:6294-6295` |
| Bad `temp_roots_off_argv` values are rejected | `src/pdca_harness/families.py:183-188` |

- **Regression test:** `template/tests/test_builder_sandbox_codex.py` (20 tests), plus the updated grant test in `template/tests/test_do_confine.py`. They fail with the production change reverted and pass with it. The Gemini guard passes both ways by design. The builder itself is faked or replaced by a stand-in script.
- **No dedicated test** covers the rule that rejects `--` followed by other words.
- **Real sandbox, manual:** with codex-cli 0.172.0 and `workspace-write` plus both temp-root flags, `codex sandbox` could read the brief, was refused a write into the bundle, and could write in its working directory. A second review environment could not start the codex sandbox, so this rests on one successful host run and no full model run.
- **Docs:** lint, site render and link audit are clean.
- **Full suites are not green:** `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails with and without this change on the build host (tracked in #1066). A review host passed that test but failed an installed-`bwrap` test, also on the unchanged code.

Fixes #1031

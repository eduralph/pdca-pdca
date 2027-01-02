## Summary

**User impact:** If you point the harness at your own check script using a
relative path, as the guide shows, the checks pass for each fix on its own and
then all fail with "not found" when the fixes are combined. The run stops and
says the combination of fixes is broken, although nothing is wrong with them.
The same can happen to the checks that mirror your project's CI, including the
last ones before publishing.

This change makes a relative script path mean the same file everywhere: the one
in your instance's folder. When the script cannot be started at all, the
messages now say that your configuration is wrong instead of blaming the code.

Reported in [#1293](https://github.com/eduralph/pdca-harness/issues/1293).

## What to look at

- **The rule:** how `[gates] runner` is looked up, in `gates.py`. The wording of
  the stop and refusal messages is in `flow.py` and `publish.py`.
- **Try it:** set `runner = "./engine/x.sh"` to an executable script in the
  instance, give a gating row `subcmd = "ci"`, and run a flow with two waves.
  Before, the re-gate between them fails with `not found`. Then remove the
  script: the stop line names a configuration error and the path it looked at.
- **Some set-ups that worked now fail** (listed in the upgrade guide):
  - a script of the target repo, such as `./gradlew`, used as the runner for
    `host_ci` rows. Give the row its own `cmd` instead;
  - a runner path with a variable or wildcard the shell would have expanded;
  - a runner starting with the shell's `.` command.
- **Also changed:** the "publish texts not ready" line in a flow run no longer
  says only "draft/T4 failed"; it points to the message above it.
- **Known gaps, left for a follow-up:** a runner that starts with a redirection
  (`2>/dev/null /x.sh`) is accepted if a program named `2` is on `PATH`, and the
  stop and hold lines collapse consecutive spaces in the looked-up path.

This builds on #1251, which carries the failing rows of a re-gate into the
flow's message.

## Root cause

A relative runner was resolved against whatever directory the row ran in, and
the re-gate and `host_ci` rows run from a tree of the target repo. A runner
without a leading `.` or `/` (`engine/x.sh`) was also checked against the driver
process's own directory.

## Fix

- The first word of the runner is read as `/bin/sh` delimits it. With a `/`, it
  is a file, a relative one taken from the instance root, and it must exist, be
  a file and be executable. Without one, it is looked up on `PATH` as before.
  A leading comment or variable assignment is refused. Nothing runs on error.
- The row records the command as configured; the shell and the log's `# cmd:`
  line get the resolved path.
- An unusable runner marks its row. The wave stop, the carried-line hold and
  publish (T4 and `host_ci`) call it a configuration error when nothing failed
  for another reason.
- No row's working directory or `$PDCA_WORKTREE` changes.
- Docs and the `pdca.toml` template comment state the rule.

## Verification

Line numbers are from the patched tree.

- **Claim:** one resolution rule serves every gate path.
  **Checked:** `template/src/pdca_harness/gates.py:1699` (the rule), `:1847`
  (gate rows) and `template/src/pdca_harness/publish.py:1573` (T4 at publish).
- **Claim:** working tree, Check, re-gate and `host_ci` (Check and publish) all
  run the instance's script, on the same tree as before.
  **Checked:** `template/tests/test_gates_relative_runner.py:162`, `:172`,
  `:495`, `:511`, `:520`, with real scripts and git repositories.
- **Claim:** the wave stop and the carried-line hold report a configuration
  error, and keep the failure wording when a real red sits beside it.
  **Checked:** `template/src/pdca_harness/flow.py:2737` and `:3456`; tests at
  `test_gates_relative_runner.py:643-675`.
- **Claim:** publish still refuses, without telling you to fix the tree or the
  texts.
  **Checked:** `template/src/pdca_harness/publish.py:1732`; tests at
  `test_gates_relative_runner.py:560-603`.
- **Test:** `template/tests/test_gates_relative_runner.py` (40 tests) fails
  without the fix and passes with it.
- **Suites:** the root suite and the offline driver suite pass; docs lint and
  the site render with its link audit are clean.

Fixes #1293

## Summary
**User impact:** If your own Claude settings block reading a folder but make an exception inside it, a sandboxed Claude step of the harness could be given that exception even when the harness itself blocks the same place. For example, an exception for `/proc/self` was passed on although the harness blocks `/proc`.

This change checks your exceptions against everything the harness blocks, not only part of it. An exception that is now left out is named in the error output.

Reported in [#1006](https://github.com/eduralph/pdca-harness/issues/1006).

## What to look at
The harness blocks reading in two ways: a list given to the sandbox, and permission rules for Claude's file-reading tool. Your exceptions were only checked against the first.

To try it, put a `denyRead` of `/proc` and an `allowRead` of `/proc/self` under `sandbox.filesystem` in your user settings, then run a sandboxed Claude review. The settings generated for the reviewer should no longer contain the exception, and the error output should say it was not carried.

Some setups get stricter. An exception is also dropped when the harness blocks its target only by way of a symlink, for example a second login profile linked in from another disk.

## Root cause
`_carry_operator_denies` passed `_operator_denies` only `sandbox.filesystem.denyRead` to compare each `allowRead` with. The `Read(...)` rules in `permissions.deny` were never consulted, and `Read(//proc/**)` is deliberately not mirrored in `denyRead`.

## Fix
- A new `_harness_read_denies` builds the comparison list from `denyRead` plus every `Read(...)` rule the harness wrote. `Edit(...)` and `Bash(...)` rules are not compared.
- A rule stands for its path up to the first `*`, and also for where that path resolves through symlinks.
- A `Read` rule that is not of the `Read(//…)` form stands for `/`, so it lets no exception through. The rules are sliced rather than matched by a regex, so a line break in a path cannot make one disappear.
- The paragraph in `docs/05-check.md` describing what is carried now names both channels.

The Claude builder's settings go through the same function, so they get the stricter check too. Denies the builder adds after this step are still not compared, as before. Which of your own denies are carried is unchanged.

## Verification
- **Claim:** an exception under, at or above a harness `Read` rule is not carried, for both the reviewer and advisory steps.
  - **Checked:** `template/src/pdca_harness/leaf_confine.py:843-877` builds the list, `:886-887` hands it over, and `:815-816` does the comparison.
  - **Test:** `template/tests/test_operator_allow_read_carry.py:117-168` covers `/proc` (also through `..` and a symlink), other rules, unusual characters in paths, linked paths and rules with no absolute path.
- **Claim:** an exception clear of every harness deny is still carried.
  - **Checked:** `template/tests/test_operator_allow_read_carry.py:170-182`.
- **Claim:** leaving out rule paths already under `denyRead`, including the wildcard ones, loses nothing.
  - **Checked:** `leaf_confine.py:876-877`; `template/tests/test_operator_allow_read_carry.py:191-204` fails if a wildcard rule ever falls outside `denyRead`.
- **Red to green:** the new test file has 7 tests. With the fix reverted it gives 52 sub-test failures; with the fix all 7 pass. The `/proc` cases need Linux and are skipped elsewhere.
- **Suites:** the root suite and the offline driver suite pass, as do the docs lint, site render and link audit.
- **Not exercised:** the tests read the settings the harness generates, with a stand-in for the `claude` program. They do not check how a live Claude Code enforces them.

Fixes #1006

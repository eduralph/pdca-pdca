## Summary
**User impact:** a required check that never finished, or could not run at all, was reported as a pass. CI went green and a multi-step run carried on building on top of work that nothing had actually checked. In one downstream project, the required CI check timed out and the report still said it passed overall.

This PR reports that case as its own result, "unverifiable", and treats it as not passing everywhere the overall result is acted on.

Reported in [#1060](https://github.com/eduralph/pdca-harness/issues/1060).

## What to look at
**This changes what passes CI.** After updating, a project whose required check cannot run on its CI runner (for example, because a tool is not installed there) will see a previously green step fail. That is intended. The way out is to install the tool or make the check advisory, and the upgrade note in the docs says so. This is meant for `main` only, not a 0.59 patch release.

What happens now when a required check reaches no verdict and none has failed:

| Where | Before | After |
|---|---|---|
| Gate report header | pass | unverifiable |
| `pdca gates` exit code, and so CI | 0 | 77 |
| Re-check between waves of a run | carries on | stops, or holds the dependent item, and says why |
| `pdca revalidate`, for a check that used to pass | an ordinary change | flagged as lost verification |

A real failure still takes priority over "unverifiable". Optional (advisory) checks never affect the overall result.

To try it: add a required, repo-wide check whose command is `exit 77`, run `pdca gates --working-tree`, then `echo $?`.

One known rough edge, left for a follow-up: when a run holds an item because the re-check of already finished work reached no verdict, the suggested next step can still talk about getting that work's PR open. The useful step is to fix the check's tool on that machine or make the check advisory. The hold itself is correct.

## Root cause
The overall result was computed as `fail` if any gating row failed, else `pass`, so a gating `unverifiable` row fell through to `pass`. The per-bundle sign-off still caught it, but the `pdca gates` exit code and the between-waves re-gate read only the overall value, and `pdca revalidate` only flagged `pass → fail`.

## Fix
- **Rollup** (`gates._finalize`): `fail` > `unverifiable` > `pass` over gating rows. `deferred`, `none` and advisory rows do not count.
- **CLI** (`cli._gates`): exit 0 on `pass`, 77 on `unverifiable`, 1 on `fail` or any unrecognised value.
- **Flow** (`flow._fold_lines`): any re-gate result other than `pass` is not green. It now returns `(target, overall)`, so the wave stop and the pre-wave hold can word the two cases differently. Across several targets, a failure outranks a missing verdict.
- **Revalidate**: new `lost_verification` key for a row that was gating when it passed, is still gating, and is now `unverifiable`. `regression` keeps its PASS → FAIL meaning. A row promoted to gating after an advisory pass shows as an ordinary change, since no gating pass was lost.
- **Docs and comments** that stated the old rule are updated, including an upgrade note for existing instances.

## Verification
- **Claim:** a gating row with no verdict never rolls up as `pass`, and a failure still wins.
  **Checked:** `template/src/pdca_harness/gates.py:943-946`.
- **Claim:** `pdca gates` exits 77 on it, both for one bundle and with `--working-tree`.
  **Checked:** `template/src/pdca_harness/cli.py:1212-1215`; one test runs a real `exit 77` check with nothing mocked.
- **Claim:** the flow stops or holds, with wording distinct from a red result.
  **Checked:** `template/src/pdca_harness/flow.py:2265-2276` (scan), `:2943-2953` (hold before the first wave), `:4962-4972` (stop between waves); covered against real git repositories.
- **Claim:** revalidation reports a lost gating pass without calling it a regression.
  **Checked:** `template/src/pdca_harness/revalidate.py:81-84` and `:103-107`.
- **Claim:** the new behaviour is documented.
  **Checked:** `docs/08-command-reference.md:278-282`, `template/PCDA/quality-cycle/04-validation-tooling.md:87-97`. Docs lint, site render and link audit pass.
- **Test:** `template/tests/test_gates_overall_unverifiable.py` (31 tests). With the production change reverted, 22 fail on assertions; with it, all pass. Five existing assertions that expected the old `pass` are updated.
- **Full suites:** on a host with the harness's `bwrap` sandbox copy installed, both the root and driver suites show one failure, `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (a `PATH` mismatch). It fails the same way on the unchanged base, and this PR does not touch that code.

Fixes #1060

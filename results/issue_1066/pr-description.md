## Summary
**User impact:** If you have run `make sandbox-install` on your machine, the test suite
fails there even though you changed nothing, while it passes on machines without that
install. Behind the failure, the safety check that confirms `git` is new enough before
the Claude publishing step starts was not searching the same places for `git` as the
publishing step itself.

This PR makes the check search exactly where the publishing step will.

Reported in [#1066](https://github.com/eduralph/pdca-harness/issues/1066).

## What to look at
The fix is one line of production code: the check now prepares its environment the same
way the launch does. The rest of the diff is an updated comment and a new test.

To reproduce on a machine where `make sandbox-install` has been run, on `main` without
this change:

```
cd template && PYTHONPATH=src python3 -m unittest tests.test_leaf_workspace_admission
```

It fails with `AssertionError: Lists differ: ['PATH'] != []`. The new test sets up its
own stand-in install, so it catches the problem on machines without one too.

Only `main` is affected. `release/0.59` does not add the sandbox directory at launch, so
no backport is needed.

## Root cause
`_invoke` spawns a leaf with `_with_sandbox_bin(_leaf_env(env, drop_env), profile)`,
which for Claude puts the trusted sandbox-bin directory first on `PATH` (added in
5f11cf1a5134afad1b3fb4621aab8360649cf5fa). `run_publish` built the environment for its
git version check, and for the no-remote copy, with `_leaf_env` alone.

## Fix
`run_publish` now builds that environment as
`_with_sandbox_bin(_leaf_env(merged, drop), profile)`, with the same overlay, drop list
and family profile as the spawn. The version check, the choice of `git` for the copy and
the copy build all read this one value. Codex and generic publishers get no extra `PATH`
entry, as before.

One gap remains: the check and the spawn each inspect the sandbox-bin directory on disk,
so a `make sandbox-install` or bubblewrap upgrade landing between them can still make
their `PATH`s differ. Closing it would mean changing `_invoke`'s interface to accept a
prepared environment, which this PR does not do.

## Verification
- **Claim:** the check uses the same composition as the spawn.
  **Checked:** `template/src/pdca_harness/leaves.py:10261` (check) against
  `template/src/pdca_harness/leaves.py:840` (spawn).
- **Claim:** the copy is built with that same environment.
  **Checked:** `template/src/pdca_harness/leaves.py:10272-10281`, where
  `_publisher_gits` and `_publisher_copy` both take `leaf_env`.
- **Claim:** for Claude, the check and the leaf see the same `PATH`, including
  sandbox-bin; for Codex, they see the same `PATH` without it.
  **Test:** `test_publisher_git_check_asks_with_the_sandbox_bin_path_the_leaf_gets` in
  `template/tests/test_leaf_workspace_admission.py:1525`. It runs a real publish against
  a stand-in install, faking only the file owner so the real trust check still runs. The
  Claude case fails without the fix and passes with it. The Codex case passes both ways
  and guards against adding the directory for every family.
- **Claim:** the reported failure is gone.
  **Test:** on a host with the install, the existing
  `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (same file, line
  1469) fails without the fix and passes with it. All 63 tests in the module pass.
- **Claim:** nothing else regresses.
  **Checked:** the root suite, including `test_render_then_slice`, and the offline
  driver suite pass with the change.

Fixes #1066

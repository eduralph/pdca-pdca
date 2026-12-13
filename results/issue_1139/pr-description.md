## Summary

**User impact:** Instances rendered or updated from the 0.60 release candidate get an older secret guard (v10) than this repository runs (v11). With v10, a worktree that a conditional include points at other hooks can commit without the guard, and on macOS or Windows a file such as `.Claude/Settings.local.json` is not refused. `copier update` can also offer to replace a hand-carried v11 with v10. With this change instances get v11, which **requires Git 2.36 or newer to activate**. An instance that already activated the guard needs to re-run activation.

The change copies the repository's two guard files into the template and adds a CI test that keeps them identical.

Reported in [#1139](https://github.com/eduralph/pdca-harness/issues/1139).

### What to look at

- `template/.secret-guard/activate.sh` and `template/.pre-commit-config.yaml`: verbatim copies of the root files, so there is no new guard logic to review.
- `tests/test_secret_guard_sync.py`: the drift check. Run it from the repository root with `python -m unittest tests.test_secret_guard_sync -v`.
- `.github/workflows/render-check.yml`: one new step that runs that test.

## Root cause

df948a560abcc316e49ae7d155c65f5bcb8a38a3 (#972) updated the root guard files and not the template's copies of them. Nothing compared the two, so CI did not notice.

## Fix

- Both template guard files are now byte-identical to their root files.
- The new test lists the two file pairs explicitly. A difference, a missing file or an unreadable file fails it.
- A deliberate difference has to be added to the test's `EXCEPTIONS` with a reason (none today). An entry waives only a content difference, and fails once the files match again.

This compares the whole `.pre-commit-config.yaml`, which today holds only guard hooks. A future repository-only hook there would need such an exception.

**Known limitation:** `pdca doctor` still checks worktree hook overrides the v10 way (`template/src/pdca_harness/doctor.py:718-723`), so it can report less than activation refuses. Aligning it is tracked in #1149.

**After merge:** this targets `release/0.60`; merge it forward to `main`. The issue should stay open until the fix is on `main`.

## Verification

| Claim | Evidence on `release/0.60` with this change |
|---|---|
| The template ships v11 | `template/.secret-guard/activate.sh:61`; same bytes as `.secret-guard/activate.sh` |
| Protected names match regardless of case | `template/.pre-commit-config.yaml:21-22` |
| Differing per-worktree hook paths are refused, including via `includeIf` | `template/.secret-guard/activate.sh:175-210` |
| Older Git is refused rather than skipping worktrees | `template/.secret-guard/activate.sh:68-71` |
| The test catches this bug | `tests/test_secret_guard_sync.py:103`: fails with the old template files, naming both (`template v10, root v11` for the script), and passes with the fix |
| CI runs the test | `.github/workflows/render-check.yml:53-55` |

The root and offline driver test suites pass, including the doctor tests that run the template's activation script (`template/tests/test_doctor.py:994`). Trial `copier update` runs delivered v11 both to an instance on the stock v10 and to one carrying v11 by hand.

Fixes #1139

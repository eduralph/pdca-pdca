## Summary
**User impact:** merge mode is meant for your own repository only, but it never
checked. If you contribute to someone else's project through a fork and turn on
`wave_mode = "merge"`, a `pdca flow` run would mark your PRs ready and, if you have
merge rights there, merge them into that project with no human looking. That
decision belongs to the upstream maintainers and to your own sign-off.

This PR makes merge mode ask GitHub, on every attempt, whether the PR comes from a
fork. Only a clear "no" lets it go on. A fork PR, or an answer it can't read, stops
the merge and leaves the PR exactly as it was.

Reported in [#806](https://github.com/eduralph/pdca-harness/issues/806).

## What to look at
- The new check in `merge.py`: one small helper that asks the host the question,
  and the refusal in the merge step that calls it, placed before anything can
  change the PR (including retargeting its base).
- The wording of the refusal: one line naming the bundle, the PR and the rule, with
  a way out that fits the cause (merge by hand or use stack mode for a fork PR; fix
  the read for a failed one).
- **Behaviour change:** someone who used merge mode to merge fork PRs into an
  upstream they hold merge rights on is now refused, and merges those by hand. The
  docs already said merge mode is own-repo only; the upgrade guide now says this
  too.

To see it: on main, a merge-mode test whose fake `gh pr view` reports
`"isCrossRepository": true` still runs `gh pr ready` and `gh pr merge`. With this
PR it stops after the one read. Against the real host, read-only:

```
gh pr view https://github.com/eduralph/pdca-harness/pull/857 --json isCrossRepository   # true  -> refused
gh pr view https://github.com/eduralph/pdca-harness/pull/888 --json isCrossRepository   # false -> merges as before
```

## Root cause
`_merge_one` readied and merged whatever PR the bundle's `publish.json` named,
going from `_target_base` straight to `gh pr ready`, the check rollup and
`gh pr merge`. Nothing asked whether the PR's head is in the base repository, so the
"own-repo only" rule in the docs was not enforced.

## Fix
- `template/src/pdca_harness/merge.py:355-377` — new `_own_repo(pr_url)`: one
  `gh pr view <url> --json isCrossRepository`, parsed the way `_pr_head` parses
  its read. Returns own-repo only on the JSON boolean `false`; `true` is a fork;
  anything else (non-zero exit, empty or non-JSON output, a non-object, a missing
  key, `"false"`, `0`, `null`) is "could not read". The host's error is joined
  onto one line, because real `gh` errors span several lines (a bad token prints
  two; a `gh` without the field prints its whole field list).
- `merge.py:877-896` — `_merge_one` calls it after the `expected_checks` refusal and
  before `_target_base`, so a fork PR is never retargeted, readied or merged and
  there is nothing to undo. It refuses through the same `_next(held, …)` ending the
  other pre-ready refusals use: STOP at a wave boundary, "<dependent> is held" in the
  pre-wave walk. Returns 1.
- The `merge_eligible` marker is written where it was, before the check. It grants
  nothing by itself, and a later run asks the host again.
- Docs: `merge.py:121-127` (module docstring), `docs/07-crosscutting.md:967-970`
  (the merge-mode bullet), `docs/10-upgrading-an-instance.md:98-100` (upgrade note).
- Tests: every merge-mode fake host now answers the new read as own-repo. Seven
  tests that pin the exact order of `gh` calls each gain that one read and nothing
  else (three were expected; `test_readies_before_merging`, one in
  `test_merge_onto_branch.py` and two in `test_merge_retarget.py` also pin order
  or "no `gh` call"). `test_batch_produced_target_is_refused_before_any_gh_call`
  is renamed `…_before_any_gh_write`, since one read now comes first.
- The old fork-checkout merge test merged a fork PR, which is the case this PR
  refuses. It is split in two: the two-remote fetch test is kept under a new name
  with the host reporting the PR own-repo, and a new test with the host reporting
  a fork asserts the refusal.

## Verification
- **Claim:** a fork PR is refused before any write: no `gh pr edit`, `ready` or
  `merge`, rc 1, one stderr line naming the bundle, PR and rule, ending in STOP.
  - **Checked:** `merge.py:877-896` on `main` + this patch.
  - **Test:** `template/tests/test_merge.py:780` (same base), `:789` (different base,
    no retarget), `:793` (the real host's fork answer). The `_refused` helper at
    `:764` asserts the full call log and a single stderr line.
- **Claim:** a read that fails or gives an unusable answer is refused the same way,
  with the error quoted on one line and no "merge by hand" advice.
  - **Checked:** `merge.py:393-409`, `:885-890`.
  - **Test:** `test_merge.py:797` (real `gh` errors: 401, unknown PR, no network,
    unknown field), `:820` (exit 1 with `false` on stdout), `:824` (seven unusable
    answers).
- **Claim:** an own-repo PR merges exactly as before, with one extra read placed
  before the head/base read.
  - **Checked:** the existing merge-mode suites; only the added read changed in any
    recorded call log.
  - **Test:** `test_merge.py:839`, plus the existing merge-mode tests.
- **Claim:** the marker stays on a refused fork PR, and a second attempt is refused
  again.
  - **Test:** `test_merge.py:848`.
- **Claim:** the check runs after the malformed-setting refusal, and not at all on
  dry runs or already-merged PRs.
  - **Test:** `test_merge.py:877`, `test_dry_run_shells_nothing`,
    `test_already_merged_skipped`.
- **Claim:** in the pre-wave walk, a fork prerequisite holds its dependent with the
  "held" wording, and following the named way out releases it.
  - **Test:** `template/tests/test_merge_resume_stranded_prereq.py:1099` (fork),
    `:1118` (unusable answer, then a good read lets it merge).
- **Red/green:** with the production change reverted and the tests kept, 31 tests
  fail on assertions (`test_merge` 21, `test_merge_retarget` 6, `test_merge_onto_branch`
  2, `test_merge_resume_stranded_prereq` 2), with no import errors. With it, the full
  driver suite passes (2958 OK, 2 skipped) and the docs check is clean.
- **Real host (read-only, `gh` 2.103.3, github.com):** the production merge path was
  driven against real PRs with every write intercepted. Fork PRs
  (eduralph/pdca-harness#857, cli/cli#14783) were refused; own-repo PRs (#888,
  cli/cli#14907) went on to the intercepted ready and merge. A bad token, no
  network, an unknown PR and an unknown field were each refused on one line. GitHub
  Enterprise and other `gh` versions were not tried; for them, an error or a
  missing field takes the refuse path.

Follow-ups, not in this PR: a backport to `release/0.59` (separate PR, same test);
the release notes should repeat the upgrade note.

Fixes #806

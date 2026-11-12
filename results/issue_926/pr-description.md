## Summary
**User impact:** when `pdca flow` accepted a fix but no pull request ended up holding it, the run still reported success (exit 0). This happened when the branch was pushed but opening the PR failed, when the fix's commit message or PR text failed the contribution check so nothing was pushed, or when a fix was reworked and the rework was never published, leaving the old PR showing the rejected version. Running the same command again said the bundle was "already complete" and suggested `rm -rf` on its folder, which would delete the accepted work.

This PR makes the run exit 3 ("finished, but held something") for such a bundle, with one line saying why and the command that fixes it, usually `pdca publish <id>`. The `rm -rf` advice is no longer printed for this case.

Reported in [#926](https://github.com/eduralph/pdca-harness/issues/926).

**Merge order:** this builds on #925 (#865, the patch digest in publish records) and #915 (#782). The branch also contains #930 (#911), which it was tested on top of. Please merge it after those.

## What to look at
- **The check itself:** a small set of rules that decide "is this accepted fix on a PR for its current target?". They look only at the bundle's files and the run's own list of pushed branches, never at GitHub.
- **Where it runs:** at the end of a run that publishes, on a re-run of a finished id, and on a finished split child picked up by a re-run of its parent.
- **What the operator sees:** a line like `flow: issue_A held — its accepted patch is on no PR against its target: …` with the step to take.

To try it: in a stack-mode project, make `gh pr create` fail (for example with a stub `gh` on `PATH`), then run `pdca flow A`. Before this change it exits 0, and a second run prints the `rm -rf` hint. After it, both runs exit 3 and name `pdca publish A`. The test file below does exactly this offline against a real local git remote.

## Root cause
Nothing compared "this bundle was accepted" with "a PR holds this exact patch for this target". The stack fold's existing `"unpushed"` hold runs only between waves and never looks at the PR, and the finished-bundle filter in `flow_ids` only skipped the id and printed the generic redo hint. `_publish_stacked` also wrote no patch digest, so an iterated `Onto branch` bundle could not be checked at all.

## Fix
- **New `"no-pr"` hold** (`NO_PR_HOLD`, `template/src/pdca_harness/flow.py:2726`). `_no_pr` (`flow.py:2794`) holds an accepted bundle with a non-empty patch and a usable target when the run accepted it but did not push it, or when its `publish.json` is missing, unreadable, names no PR, records another patch's digest, or names a repo/base other than the one publish would use now. `_check_no_pr` (`flow.py:2907`) runs it once per bundle per run, shared by every caller, so each bundle gets at most one hold line and one note.
- **The base it compares against** comes from publish's own rule, through `publish.pr_target` (`template/src/pdca_harness/publish.py:839`) and `publish.on_pr_target` (`publish.py:871`). The `--base` expression moved into `publish._pr_base` (`publish.py:791`) so publish and the check use one rule. A record with no `repo` field is read as this repo's (`publish.py:878`).
- **The step it gives** (`_publish_cmd`, `flow.py:2743`) is one publish will accept. If publish would refuse first (an archived `Stacks on` parent, merge mode's guard against a `Stacks on` base, an `Onto branch` with no open PR), the line says what to do first. If a PR from that branch is already open, GitHub won't open a second one, so the line says to put that PR's URL in `publish.json`. Publish's own message after a failed `gh pr create` says the same.
- **Where it runs:** end of run (`flow.py:4452-4455`, skipping a bundle the fold already held `"unpushed"`), the finished-id filter in `flow_ids` (`flow.py:4787-4788`, where the line replaces `_terminal_hint`'s `rm -rf` text), and `_adoptable` for a finished split child (`flow.py:3351`). Never on a dry run or `--no-publish`.
- **Dependents wait:** in stack mode, `_carry_finished` treats a finished bundle held `"no-pr"` as not clean (`flow.py:2476-2478`). It is not folded onto the integration line, and bundles that plainly `Depends on` it, directly or through another finished bundle built on it, wait.
- **`_publish_stacked` records `patch_digest`** (`publish.py:579`).
- **Docs:** the exit-3 contract and the check in `docs/07-crosscutting.md:852-901`, the exit codes in `docs/08-command-reference.md:25` and `:92-98`, and a troubleshooting entry for the new line in `docs/11-troubleshooting.md:106-127`. The `_results_rc` docstring's exit-3 bullet is updated too (`template/src/pdca_harness/cli.py:711`).

**Trust rule for old records:** a record written before patch digests existed can't be checked against the patch. On a re-run it is trusted, and stderr says once that its contents cannot be confirmed. In the run that accepted the bundle, a missing push still holds it whatever the record says. A legacy record whose merge-mode marker names a different patch is held, not trusted.

**Not in this PR:**
- `wave_mode = "none"` (#927).
- Adopting an already-open PR automatically (#928).
- Holding `Stacks on` dependents of a held bundle. Today only plain `Depends on` dependents wait; a `Stacks on: A` bundle can still be built on A's rejected branch.
- Making `merged.counts_into` read a record with no `repo` field the same way `on_pr_target` now does. Until then, a `Depends on (merged)` dependent of such a record keeps waiting.

## Verification
Line numbers are on this PR's branch.

- **Claim:** a pushed bundle whose `gh pr create` failed exits 3 as `"no-pr"`, and so does every re-run, including `pdca flow <id> <new-id>`. The line names `pdca publish <id>`, and `rm -rf` is not printed.
  **Checked:** `flow.py:4452-4455` (end of run), `flow.py:4787-4788` (re-run filter), and `flow.py:2915-2916`, where the hold line is printed. **Test:** `test_a_pushed_bundle_whose_pr_was_not_opened_holds_the_run_and_each_rerun` (`template/tests/test_flow_no_pr_hold.py:296`).
- **Claim:** an iterated bundle whose rebuild was never published is held on re-run, including the `Onto branch` kind, which now records its digest.
  **Checked:** the digest comparison in `_no_pr` (`flow.py:2794`) and `publish.py:579`. **Tests:** `:383`, `:444`, `:585`.
- **Claim:** a run that accepted but did not push a bundle holds it even over an old record with a PR URL. A later re-run trusts that record with exactly one note.
  **Test:** `:455`. One note even when the same record is also counted as a merged prerequisite: `:487`, `:490`.
- **Claim:** a record for another repo/base (brief retargeted) is held, and a record with no `repo` field is this repo's.
  **Checked:** `publish.py:871-882`. **Tests:** `:496`, `:506`.
- **Claim:** a re-run of a split parent holds a finished child with no PR, and a child named beside its parent is read once.
  **Checked:** `flow.py:3351`. **Tests:** `:547`, `:559`.
- **Claim:** a finished bundle held `"no-pr"` is not carried into its dependents, directly or through another finished bundle built on it.
  **Checked:** `flow.py:2476-2478`. **Tests:** `:391`, `:422`. Both run the real `pdca publish` afterwards and confirm the dependent's PR then holds the accepted version.
- **Claim:** merge mode holds such a bundle in the final wave (exit 3). A non-final wave still stops its merge and exits 1, as before.
  **Tests:** `:613`, `:623`.
- **Claim:** the step given is one publish accepts (already-open PR, archived or unpublished `Stacks on` parent, merge-mode base guard, `Onto branch` with no open PR).
  **Checked:** `flow.py:2743`, `publish.py:930`. **Tests:** `:324`, `:349`, `:664-838`.
- **Guards (unchanged behaviour):** close/no-fix and no-target bundles are clean (`:635`), a hand-declared `Stacks on` PR on its parent's branch is clean (`:659`), a bundle the fold held `"unpushed"` keeps that one hold (`:597`), a dry run reports nothing (`:882`), and a `--from-csv` sweep re-run does not see a finished bundle (`:898`).
- **Red/green:** with the production changes reverted, 22 of the 32 tests in `template/tests/test_flow_no_pr_hold.py` fail on assertions, not import errors. With them, all 32 pass. An independent reviewer reproduced this. The full driver suite passes (3,061 tests, 2 skipped), the root suite passes (52), and the docs lint, site render and link checks are clean.

Fixes #926

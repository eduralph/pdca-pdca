# Advisory code review — issue_1029 (builder-sandbox-base-no-root-and-git-audit)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This review is advisory and does not gate. All line numbers refer to the patched tree at `$PDCA_TARGET`.

Last round's implementation findings appear to be addressed in this patch:
- The git hold now runs again under the lane lock (`template/src/pdca_harness/leaves.py:3951`).
- The sweep's `_git` now goes through the hardened `worktree._git` (`template/src/pdca_harness/sweep.py:48-54`).
- A `gitdir` changed by `git worktree move` or `repair` is kept (`_gitdir_change`).
- A missing `commondir` is accepted outside the Do's own lane, both in the hold and at launch (`_read_entries`, `leaves.py:3594`).
- An isolation-failure refusal no longer records an attempt (`leaves.py:4026`).

## Findings

- NEEDS-HUMAN [impl] — **The post-build audit does not notice when the builder deletes this Do's own lane git dir.**
  - `_git_redirects` only visits entries that still exist under `<common>/worktrees/` (`template/src/pdca_harness/leaves.py:3874`). The lane `.git` check (`:3862-3863`) compares only the gitfile's bytes, and those do not change.
  - So an unconfined builder that runs `rm -rf <common>/worktrees/<lane>` gets `changed == []`, and copy-in goes ahead.
  - The next Do's hold then refuses on the lane `.git` as astray (`_lane_git`, `leaves.py:3574`). That fails closed, but one Do late. It also breaks the audit's own rule that a builder-caused change to git metadata refuses copy-in.
  - Fix: after the loop, if `links.lane` was recorded and `os.path.lexists(lane)` is now false, add it to `changed`.
  - Add a test cell beside `test_a_recorded_gitdir_sent_nowhere_or_deleted_is_put_back` (`template/tests/test_builder_sandbox.py:697`), which deletes only the `gitdir` file, not the whole entry.
- **Attempt-counting change goes further than the brief asks** (advisory, not NEEDS-HUMAN).
  - `_record_loop_attempt` moved from the top of `_do_build_command` to after `_git_links` and `_build_prompt` (`template/src/pdca_harness/leaves.py:4026`). The brief asked for that so an isolation-failure refusal counts no attempt.
  - As a side effect, a `WorktreeError` from `worktree.ensure` (#235, `template/src/pdca_harness/worktree.py:389-394`) and any `_build_prompt` or rubric failure now also leave no `loop-telemetry.json` entry.
  - This is probably the intended "refused before launch counts none" rule. Mention it in the PR body so nobody reading `loop-telemetry.json` across versions is surprised.
- **Pre-lock refusals leave the previous attempt's `build.error.log` in place** (advisory).
  - `_target_checkout` and the first `_git_hold_before_do` run before `error_log.unlink` and outside the try block that captures errors (`template/src/pdca_harness/leaves.py:2541-2542` vs `:2548`, `:2565`).
  - So a refusal at that point leaves the prior attempt's `build.error.log` in the bundle. An unexpected non-`DoRefused` exception from those calls (for example, from `worktree._target` → `publish._stack_base_branch`, which does not catch it) gets no bundle-local record.
  - The comment says the first part is deliberate, matching #976's `_hold_before_do`. This note just flags that an unexpected exception now escapes on this path too.
- **Simplification: two near-identical blocks** (reuse).
  - `_git_hold_before_do` (`template/src/pdca_harness/leaves.py:3630`) and `_git_links` (`:3687`) repeat the same sequence: `_static_common`, then `_git_symlinks`, then `_lane_git`, then the common `commondir` check, then `_read_entries`, then the link and found refusals.
  - They differ only in the `when` suffix, and in whether the lane comes from `_wt_dir` or from the `wt` that `ensure` returned.
  - One shared helper returning `(common, links, found, entries, ids, lane)` would remove about 40 duplicated lines. It would also remove the risk that the hold and the launch record drift apart again, which was last round's "disagree on a missing `commondir`" finding.
  - Efficiency is fine: the metadata walk runs three times before launch and once after, over a handful of tiny files with capped reads.
- NEEDS-HUMAN [human] — **T3 (non-gating) is still red, apparently for the same host-side reason as last round.**
  - The only driver-suite failure is `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude, interactive), with a `PATH` value mismatch (`template/tests/test_leaf_workspace_admission.py:1462`; `gate-logs/T3-suite.log:1466`, `:3495`). This diff does not touch that test or the publisher's environment code.
  - The root suite's `test_render_and_run.test_render_then_slice` failure (`gate-logs/T3-suite.log:83`) is the rendered-tree run of the same suite, which returns rc 1. The frozen stderr shown there is cut off, so I could not confirm from the log alone that this is its only cause.
  - Last round's carry-forward asked for this host mismatch to be resolved before relying on the full-suite result. It has not been. The human decides whether that blocks sign-off.

Nothing else found on either lens:
- No new partial-state-on-failure path: every refusal comes before the output directory exists, or is handled in the existing `except BaseException` that calls `_drop_output_dir`.
- The lock order is correct.
- `_put_back` replaces a file in one atomic rename.
- The cap in `_link_state` and its no-follow handling are sound.
- The test fixtures use real `git init`/`commit`/`worktree add`.
- C4 is red before the fix and green after it.
<!-- pdca:leaf-complete -->

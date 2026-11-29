## Summary
**User impact:** in merge mode, when a reviewer leaves open comment threads on a PR and
that blocks the merge, `pdca flow` just stops and lists the comments. To answer them you
have to fix the code by hand, outside the tool, with no checks run on the fix and no
record of what you told each reviewer.

This PR adds an opt-in setting, `[driver].remark_rounds` (default 0, off). When it is on,
the run reopens the blocked fix as a **remark round**: it rebuilds the fix on the PR's own
branch to answer the reviewers' threads, runs the usual checks, and stops for your
sign-off with a plan of what to reply to each thread. This first stage pushes, replies
and merges nothing.

Reported in [#921](https://github.com/eduralph/pdca-harness/issues/921).

**Merge order:** this is stacked on #893. Its PR, #952, must merge first. Do not merge
this one before it.

## What to look at
- **When a round opens.** Only for the bundle the merge actually stopped on, only for
  threads started by the repo's owner, members or collaborators (anyone else's thread is
  listed as ignored and never reaches the brief), and only while rounds are left under the
  cap. It is refused, with one line saying why, when the run did not push that branch,
  worktrees are off, the run has no pass left, the PR branch cannot be fetched, or the
  PR branch holds commits the run did not push (for example a reviewer's committed
  suggestion).
- **What it builds on.** The PR branch's head, fetched and pinned before anything moves.
  If that head moves before the checks run, the check fails with "PR head moved" naming
  both commits and tells you to discontinue the round and re-run.
- **What you sign off.** The round's summary gets a reply plan: for each thread, whether
  it was addressed, held by a finding from this round's checks, or declined, and the exact
  reply text. The contribution lint checks those replies like a commit message.
- **What stays blocked while a round is live.** `pdca publish`, the merge step, cleanup and
  revert all refuse the bundle, its dependents are held, and every stop prints one line
  naming the round, the PR and its state. Pushing the round and replying to threads are
  later stages.
- **To try it:** `cd template && PYTHONPATH=src python3 -m unittest
  tests.test_merge_remark_round_open`. The main case builds a real git origin, stubs `gh`
  to report two collaborator threads and one from a non-collaborator, runs `pdca flow` in
  merge mode, and follows the round through to sign-off and a re-run.

## Root cause
Nothing in the flow could act on a merge blocked by review threads: the merge branch of
the wave loop stopped on any failure, and every build base pointed at the target branch,
never at an open PR's head. The threads query also did not read who wrote each thread,
so there was no way to tell a collaborator's remark from anyone else's.

## Fix
- `merge.merge_wave` reports which bundle it stopped on, and the threads query reads
  `authorAssociation`.
- A new module, `remark_round.py`, checks the preconditions, archives the accepted attempt
  (putting every file back if anything fails or is interrupted), writes
  `remark-round.json`, and appends a `## Remark round N — carry-forward` block to the brief.
- The flow re-drives the bundle in the same wave, then stops the run whatever the
  sign-off outcome; no later wave runs.
- The build base, the verifier's base and `drift` all read the round record. A failed
  head check or a refused gate read goes to the human instead of triggering an automatic
  rebuild that could not fix it.
- Holds: publish, merge, cleanup, revert, sign-off, dependency checks and the stop and hold
  messages all recognise a live round.
- `[driver].remark_rounds` in `config.py` (anything but a whole number ≥ 0 warns and reads
  as 0), its comment in `pdca.toml.jinja`, and the merge-mode docs.

## Verification
- **Claim:** a collaborator-blocked merge reopens the fix as round 1, archived to
  `iteration-v1/`, built on the PR head, stopping at sign-off.
  **Checked:** `template/src/pdca_harness/flow.py:3560-3593` (trigger and re-drive);
  `remark_round.py:346` (`open_round`); `worktree.py:140-142` (pinned head as build base).
  **Test:** `test_a_collaborator_block_reopens_p_as_a_round_built_on_its_pr_head`
  (`template/tests/test_merge_remark_round_open.py:489`).
- **Claim:** only collaborator threads count.
  **Checked:** `merge.py:557`, `:637-638` (`authorAssociation` read).
  **Test:** same case (the non-collaborator thread is ignored and its text appears nowhere
  in the brief); `test_s_an_outdated_and_a_whole_file_thread_are_eligible` (`:1873`).
- **Claim:** the round is verified on the PR head, and fails closed if it moved or cannot
  be read.
  **Checked:** `gates.py:582-593` (head check, `PDCA_BASE=origin/<branch>`);
  `remark_round.py:631-661` (`head_check`).
  **Test:** `test_a_pr_head_moved_before_check_fails_the_verifier_naming_both_commits`
  (`:634`), `test_a_pr_head_moved_with_auto_iterate_on_is_built_once_and_handed_over`
  (`:704`).
- **Claim:** the reply plan's verdicts follow the rule (addressed only if the delta touches
  the file; held only by a row from this round naming the exact `path:line`).
  **Checked:** `remark_round.py:765` (changed files via `git apply --numstat -z`), `:812`
  (`_held`), `:827` (`record_reply_plan`), `:901` (`reply_problems`, used by the lint at
  `cli.py:1273`, `:1335`).
  **Test:** legs d, e, k and t (`:814-942`, `:1193-1226`, `:1894`).
- **Claim:** nothing is pushed or merged, and dependents stay held, while a round is live.
  **Checked:** `publish.py:163`; `merge.py:791`; `merged.py:69`, `:113`; `cli.py:1576`;
  `flow.py:1656`, `:2175`, `:3509`.
  **Test:** `test_m_after_the_rounds_accept_every_publish_refuses_with_the_round_line`
  (`:1271`), `test_a_re_run_opens_no_second_round_and_q_is_held_on_the_round_line`
  (`:563`), `test_e_a_round_that_changed_nothing_keeps_p_unmerged_and_q_unbuilt` (`:942`),
  `test_m_cleanup_and_revert_leave_a_round_with_an_empty_delta_alone` (`:1424`).
- **Claim:** `drift` checks base + patches already on the PR + the delta, and never
  fetches the PR branch.
  **Checked:** `drift.py:100-114`.
  **Test:** `test_drift_checks_base_plus_the_contribution_and_never_fetches_the_pr_branch`
  (`:727`), `test_n_an_earlier_rejected_attempt_is_not_part_of_the_contribution` (`:1453`).
- **Claim:** with the setting off (the default), behaviour is unchanged.
  **Checked:** `config.py:776-781`.
  **Test:** `test_a_rounds_off_stops_as_838_leaves_it` (`:755`),
  `test_i_a_remark_rounds_value_that_is_not_a_count_warns_and_is_off` (`:1124`).
- **Red/green:** with every production change reverted, 54 of the file's 61 cases fail;
  with the patch, all 61 pass. The 7 that pass either way are "no round opens" cases.
  Full driver suite: 3042 tests OK; root suite (template render + `copier update`): 52 OK;
  docs lint clean.

Line numbers are on this PR's branch (the patch on top of #893).

**Known limits, left for the next stages:** a round's verifier fetches the PR branch
again after the head check, so a push in that window could be tested instead of the
pinned commit; every worktree error during a live round goes to the human, including a
patch that no longer applies, which a rebuild could have fixed; and the "fix the
worktree, then re-run" hint should say to send the round back to the build step, since a
re-run at sign-off does nothing.

Fixes #921

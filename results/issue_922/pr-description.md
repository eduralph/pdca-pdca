## Summary
**User impact:** in merge mode, when a review bot such as Codex leaves comments that block
a PR, the harness does nothing with them: the remark round from #921 only opens for
comments by repo collaborators, so a bot's review just stops the run. When a person's
comment does open a round, the builder is sent to answer it, and once you accept the
round's fix the run stops with "round publish not available yet — apply patch.diff to
<branch> by hand", so you end up committing and pushing it yourself.

This PR turns it around. Rounds open only for comments from review bots you list. Any
comment or change request from a person holds the PR for you, untouched. An accepted round
is pushed to the PR as one commit, without touching your checkout.

Reported in [#922](https://github.com/eduralph/pdca-harness/issues/922).

**Merge order:** this builds on #921 (PR #967, still open). #967 must merge first.

## What to look at
- **Who can open a round.** New setting `[driver].review_bots`: a list of bot logins,
  empty by default. A comment counts as a bot's only when its author is on that list
  **and** GitHub says the author is a bot, so a person whose name matches a bot's is not
  treated as one. Case and a trailing `[bot]` are ignored. A value that is not a list of
  usable names prints a `config:` warning and is treated as empty.
- **When the PR is held for you instead.** Any open comment thread not started by a listed
  bot, any standing "changes requested" from someone else, or comments or reviews the tool
  could not read. The run stops with one line naming the threads and reviewers. Nothing is
  built, nothing is merged, and the PR's dependents wait.
- **How the round's fix reaches the PR.** `pdca publish <id>` (also run by `pdca flow` and
  `pdca signoff <id> --accept`) works out the tree the commit must have, makes the commit
  in a throwaway worktree at the PR head the round was built on, checks the tree and parent,
  and pushes with a plain `git push` (never forced). If someone moved the branch in the
  meantime, git refuses the push and nothing is recorded. Your own checkout, index, stash
  and local branches are left as they were.
- **What the run does afterwards.** It stops with a line naming the pushed commit and the
  PR. Replying to and resolving the threads, waiting for the bot to review again, and the
  merge are not part of this PR; they come in #923.
- **To try it:** `cd template && PYTHONPATH=src python3 -m unittest
  tests.test_merge_remark_round_publish tests.test_merge_remark_round_open`. The main case
  builds a real bare git origin, stubs `gh` to report two bot threads, dirties the
  operator's checkout, runs `pdca flow` in merge mode, and checks the one commit that lands
  on the PR branch.

## Root cause
#921 picked the threads to act on by GitHub's `authorAssociation`, which treats a review
app's comments as `NONE`, so a bot never qualified while a collaborator did. And no publish
path existed for a live round: `publish.publish` refused it outright.

## Fix
- **Bot rule.** The review-threads query now also reads the author's GraphQL `__typename`
  (`merge.py`). `config.review_bot_login` normalises a login (trim, lowercase, drop
  `[bot]`) for both the config check and the matcher. `remark_round._human_remarks` holds
  the PR on any non-bot or unreadable thread or change request. It runs after the
  "rounds used up" check, so a re-run on a round already pushed makes no extra API call.
  The collaborator rule and its "ignored: non-collaborator" output are removed.
- **Change requests.** New `merge.change_requests` reads `latestOpinionatedReviews` through
  `gh api graphql`, and is called only from the round trigger. A failed read, a next page,
  or a review it cannot parse returns "unknown", which holds. The existing merge-remarks
  detection (`_remarks_block`, `merge-remarks.json`) is unchanged.
- **Round publish.** New `publish._publish_round`, dispatched when a round is live. It
  reads `patch.diff` once into a snapshot. It checks both records agree on PR and branch,
  checks the PR found open is the recorded one, and drafts and checks fresh texts once,
  moving the first publish's into the round's archive. It computes the expected tree
  (pinned head + snapshot) in a temporary index, then runs host CI on that tree. Then it
  fetches the branch, commits in a throwaway worktree, checks tree, parent and that
  `patch.diff` is unchanged, and pushes. Finally it writes `pushed` to `remark-round.json`
  and appends to `round_commits` in `publish.json`, re-marking the merge marker if the PR
  was already marked.
- **Host CI on the same tree.** `worktree.for_publish` takes the snapshot and an
  `expect_tree`. It refuses to run the declared commands if a checkout hook changed the
  worktree's files, and it reads the patch as bytes, so a non-UTF-8 patch leaves no
  worktree behind.
- **Wiring and wording.** The flow's in-wave round path and `signoff --accept` call the
  round publish. `remark_round.line` says whether the round's commit is on the PR, and the
  stale "not available yet" text and comments are fixed. The template comment,
  configuration reference and merge-mode docs are updated.
- If a record write fails *after* a successful push, the stop line says not to re-run
  publish and lists each hand edit with its value.

## Verification
Line numbers are on this PR's branch (main + #921 + this change).

- **Claim:** an accepted bot round lands as exactly one commit on the PR branch, its parent
  the pinned head, its tree the pinned head + the round's patch, pushed without force.
  **Checked:** `template/src/pdca_harness/publish.py:170-171` (dispatch),
  `:611-919` (`_publish_round`), `:815-824` (expected tree), `:877-880` (plain push).
  **Test:** `test_criterion_an_accepted_bot_round_is_one_plain_commit_on_its_pr`
  (`template/tests/test_merge_remark_round_publish.py:502`).
- **Claim:** the operator's checkout is unchanged: HEAD, every local branch, the index,
  `git status` including ignored files, the stash and the worktree list. This holds after a
  push, a rejected push and a failed commit, and on a local branch named like the PR's.
  **Checked:** `publish.py:611-919` runs only fetch, rev-parse, temp-index commands and
  `worktree add/remove` against the checkout.
  **Test:** criterion case and `test_o_the_operators_checkout_is_never_touched` (`:968`).
- **Claim:** only listed bots with GitHub's Bot type open a round. Anything else holds the
  PR for the human.
  **Checked:** `remark_round.py:241-246` (`_bare`), `:270` (`_bot_thread`), `:335`
  (`_human_remarks`), `:538-546` (cap before hold); `config.py:795-802`, `:945-952`.
  **Test:** legs a–d (`:562`, `:570`, `:596`, `:609`).
- **Claim:** a human change request holds, including one followed by that person's comment,
  and an unreadable or paged answer counts as unknown.
  **Checked:** `merge.py:567-582` (query), `:686-700` (`_standing_review`), `:703-736`
  (`change_requests`).
  **Test:** legs k and n (`:854`, `:961`).
- **Claim:** a moved or deleted branch, a different open PR, a malformed record, or a commit
  hook that changes the tree stops the publish before any push, and nothing is recorded.
  **Checked:** `publish.py:611-919`.
  **Test:** legs e, h, l, m (`:625`, `:759`, `:906`, `:932`).
- **Claim:** host CI certifies the tree that is pushed, even if a hook or the publisher
  edits `patch.diff` or the CI worktree.
  **Checked:** `publish.py:826-832`; `worktree.py:598-684` (`for_publish`, `_tree_of`).
  **Test:** `test_p_host_ci_certifies_the_pinned_head_plus_the_patch` (`:1006`).
- **Claim:** an empty round, a retry after a rejected push, a second publish, and a dry run
  each do the right thing.
  **Checked:** `publish.py:611-919`; `flow.py:3590-3615`; `cli.py:1581-1592`.
  **Test:** legs f, g, i (`:667`, `:692`, `:834`) and
  `test_record_write_failing_after_the_push_lists_every_hand_repair` (`:1077`).
- **Red/green:** with every production change reverted, all 17 cases of the new test file
  fail and 52 of 61 cases of `test_merge_remark_round_open.py` fail. With the patch, all
  pass. Full driver suite: 3079 tests OK (2 skipped). Root suite (template render +
  `copier update`): 52 OK. Docs lint and site render link audit are clean. The existing
  suites for publish, merge and merge remarks are not edited.

**Known limits, left for #923 or a later decision:**
- Only a thread's first comment is read, so a person's reply inside a bot thread is not
  seen. Nothing here resolves a thread or merges, so the merge is still protected; #923
  must read every comment before it resolves or merges.
- The hold does not see comment-only reviews or PR conversation comments by people.
- A review whose state is blank or unrecognised is treated as "no change request". It
  should count as unknown and hold.
- The throwaway worktree is a linked worktree, so a commit hook that runs in it can still
  write the operator's refs (for example `refs/stash`). The harness itself never does.

Fixes #922

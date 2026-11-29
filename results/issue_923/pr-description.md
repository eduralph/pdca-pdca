## Summary
**User impact:** in merge mode, when a review bot's remarks block a PR, the harness
fixes the remarks and pushes that fix to the PR, but then stops. The person running it
has to answer every review thread by hand, merge the PR by hand, and delete a record
file to tell the harness the round is over. Until they do, everything that depends on
that PR stays blocked, and the PR's history does not show which remark was fixed by
which commit.

This PR lets the same run finish the job: it replies on and resolves the threads its fix
addressed, merges the PR, ends the round only once the host confirms the merge, and goes
on to build what was waiting on it.

Reported in [#923](https://github.com/eduralph/pdca-harness/issues/923).

**Depends on:** this builds on #967 (issue 921) and #975 (issue 922), which are not on
`main` yet. Please merge those first; this diff assumes their remark-round record and
round publish.

## What to look at
- **The reply step.** For each review-bot thread the round fixed, the harness posts one
  reply ending in `(addressed in <full commit sha>)` and resolves the thread. Threads it
  did not fix are left open and recorded as declined, for the human.
- **When it refuses to act.** It posts nothing and holds the PR if the PR is closed, the
  PR head lacks the round's commit, its records disagree, a thread's comments cannot be
  read in full, or a person (not a listed review bot) has written in a thread.
- **No double posts.** Before posting, it reads the thread on the host. If our reply is
  already there, it does not post again. The host's comments decide, not the local record.
- **When a round ends.** A successful `gh pr merge` exit is not enough. The round ends
  only when the host reports the PR merged into the bundle's own target base, at a head
  that contains the round commit. A merge that only queued is recorded, and a later run
  waits for it without merging twice or turning the PR back to draft.

To try it: run the new test module, `python -m unittest
template/tests/test_merge_remark_round_resolve.py`. It drives a whole run
(P blocked by two bot threads, sibling S, and Q depending on P) against a local git
fixture with `gh` stubbed. No live host is needed.

Not covered here, on purpose: a live merge-queue trial. That stays a manual step before
anyone turns on merge mode with remark rounds for real (checklist below).

## Root cause
After #922, a published round ends in a fixed stop line ("replying to and resolving its
threads and merging are not available yet — do them at the PR"). Nothing in the harness
replied to threads, merged a round's PR, or ended a round, so a round's record only went
away when someone deleted it by hand.

## Fix
- **`merge._merge_one`** now lets a round whose publish is done go on to a new reply
  step (`_round_replies`) before the expected-checks, target-base and ready-mark steps.
  A round whose publish is not done is still refused, as before.
- **Reply step** (`_round_commit`, `_viewer`, `_thread_state`, `_judge`,
  `_round_replies`): checks the PR is open, that the round commit in
  `remark-round.json` matches the last entry of `publish.json`'s `round_commits`, and
  that the PR head contains it. It reads each thread's comments page by page, and
  matches "our reply" by the reply suffix plus the `gh` account's login and account
  kind, before any bot filter. It then posts
  `addPullRequestReviewThreadReply` and `resolveReviewThread`, writing each status
  (`replied:<sha>`, then `resolved:<sha>`) before the next call. Other outcomes are
  recorded as `declined` or `resolved-elsewhere`.
- **End of round** (`_round_end`): after `gh pr merge` exits 0, under both
  `merge_requires` values, it reads the PR state, base and head (with one more read after
  the wait). Where the heads differ, it fetches `refs/pull/<n>/head` and runs
  `git merge-base --is-ancestor`. It then writes either an `ended` entry or a
  `merge_requested` entry. The `merge_requested` entry is written before the PR is read
  again, so a failed read never leads to a second merge.
- **`remark_round.ended()` / `end_of()`** sit beside the unchanged `live()`. The readers
  that should treat an ended round as over now do. These are the merge step,
  `merged.is_merged` / `merged_into`, `flow._runnable`, `_merge_way_out`, the pre-wave
  walk and the wave holds. Publish, revert, cleanup, drift, sign-off, worktrees and the
  gates keep today's live-round behaviour. An end counts only for the target base and
  for the PR that both records name.
- **Merge marker for round bundles** (`merged.marked_for_merge`): publish now records
  the sha256 of each round's `patch.diff`. A round bundle counts as marked only while
  today's `patch.diff` matches that hash. If no hash was recorded, it is not marked.
- **One merge path** (`flow._merge_rounds`): the wave boundary and the pre-wave merge now
  share one function that opens, drives, publishes and re-merges a round, and goes on
  to the remaining members. Pre-wave rounds draw on their own allowance and are not
  charged to the waves' pool. A refusal that opens no round still stops later waves,
  as today.
- Docs: `docs/07-crosscutting.md` and `docs/09-configuration-reference.md` now describe
  the reply step and how a round ends.

## Verification
Line numbers are in the patched tree (this PR's head).

- **Claim:** after the round's accept, one reply and one resolve are posted for the
  addressed thread and none for the declined one. P is merged with a second
  `gh pr merge` pinned to a head holding the round commit, the round gets an `ended`
  entry, S merges, Q builds, and the run exits 0.
  - **Checked:** `template/src/pdca_harness/merge.py:1196-1430` (reply step),
    `:1464-1616` (end-of-round proof), `:1742-1775` (entry in `_merge_one`);
    `template/src/pdca_harness/flow.py:1841-1927` (shared merge path).
  - **Test:** `template/tests/test_merge_remark_round_resolve.py:684`
    (`test_criterion_the_round_is_replied_resolved_and_merged_and_the_wave_goes_on`).
- **Claim:** a re-run never posts a second reply, and it trusts the host over the
  local record.
  - **Checked:** `merge.py:997-1108` (`_viewer`, `_thread_state`; paging that fails
    closed, our-reply match before the bot filter).
  - **Test:** legs (a), (b), (k) and (z), from `test_merge_remark_round_resolve.py:734`.
- **Claim:** nothing is posted unless the PR is open, the head holds the round commit,
  the records agree, the comments read in full, and no person wrote in the thread.
  - **Checked:** `merge.py:1109-1151` (`_round_commit`), `:1152-1195` (`_judge`).
  - **Test:** legs (c), (d), (g), (j), (u) and (v).
- **Claim:** a round ends only on proof of a merge into the target base at a head with
  the round commit. A queued or unproven merge holds the dependents, and is never merged
  twice or turned back to draft.
  - **Checked:** `merge.py:1432-1463` (`_merged_holds`, fetch of `refs/pull/<n>/head`),
    `:1464-1616` (`_round_end`); `remark_round.py:171-247` (`ended`, `end_of`);
    `merged.py:59-152` (`is_merged`, `merged_into`, `counts_into`).
  - **Test:** legs (l), (m), (q), (r), (w) and (aa).
- **Claim:** a round bundle is merged only while it still holds the patch its round
  published.
  - **Checked:** `merged.py:296-330` (`marked_for_merge`);
    `template/src/pdca_harness/publish.py:726-738`, `:901-915` (per-round hash writes).
  - **Test:** leg (e), at `test_merge_remark_round_resolve.py:849`, and leg (n).
- **Claim:** test-first. The test is red with the production changes reverted and green
  with them.
  - **Checked:** red with the production changes reverted: 4, 3 and 93 assertion
    failures in the three changed test modules, with no import errors. Green with them:
    61, 17 and 66 tests OK.
  - **Test:** the offline driver suite passes (3145 tests, 2 skipped). The docs lint,
    site render and link audit are clean.

**Before turning this on for real (live merge-queue trial, manual):**
1. A merge queue: a queued merge is recorded, waited on, and ends the round once the
   queue lands the PR.
2. A reply while the `gh` account has a pending (unsubmitted) review on the PR. Check
   that the reply is visible and that the duplicate check counts only submitted comments.
3. A GitHub App installation token (such as Actions' `GITHUB_TOKEN`): does
   `viewer { login __typename }` answer? If not, every round stops safely before
   replying, with nothing posted.
4. The PR URL that `gh pr create` prints must match the `pullRequest.url` that GraphQL
   reports (check GitHub Enterprise too, if used).

Fixes #923

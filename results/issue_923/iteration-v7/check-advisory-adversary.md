# Adversarial review — issue 923 (iteration 7)

Short version: I could not break the production code. The red→green proof holds, and every fail-open bug the last two sign-offs named is now fixed and pinned by a test. One check that matters is still unpinned: the "not MERGED" guard in the end-of-round proof. Two bookkeeping lines are also unpinned. The live-host question is for the human.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/merge.py:1542` (`if st != "MERGED"` in `_round_end`) is the only thing between a PR the host reports CLOSED after `gh pr merge` exits 0 and an `ended` write. No test reaches it. The CLOSED leg (`template/tests/test_merge_remark_round_resolve.py:1136`) only covers CLOSED *before* the reply step, which `_round_replies` refuses earlier (`merge.py:1252`, `st != "OPEN"`). I deleted those two lines: all 52 new tests and all 206 tests in the open, publish and stranded-prereq suites still pass. Concrete case, run on a copy of the tree: the stub's second `gh pr merge` for P sets the PR CLOSED and exits 0, as when a human closes a queued PR during `merge_wait_secs`. Real code: not ended, `merge_requested` kept, exit 1, Q not built (correct). Guard removed: `ended` written, Q built, exit 0. Fix: add that leg (`plan[(P, 2)]` closes the PR and returns `"queue"`). Assert no `ended`, Q not built, non-zero, and a line naming CLOSED. A second case would close the PR during a queued re-run's wait (`merge.py:1493` loop exit).
- NEEDS-HUMAN [impl] — The pool and hold bookkeeping of the shared merge path is untested. With `flow.py:3836` (`spent += run.spent`) deleted, all 258 round tests pass. So a round driven at a wave boundary could silently stop counting against the waves' pool (brief F: "driven from the waves' pool as today"). No test runs a later wave on a tight pool after such a round; leg (o) only checks the other direction, the pre-wave pool. The run's `"round"` hold is the same: deleting `run.rounds.update(...)` (`flow.py:1867`) or `run.rounds.add(...)` (`flow.py:1892`) leaves every test green. The new file never asserts `holds[P] == "round"` after a refused, queued or unproven round; it only asserts `holds == {}` on success (`test_merge_remark_round_resolve.py:684`, `:738`). The exit code stays non-zero in those cases through Q's hold, so the cost is the wrong end-of-run label, not a wrong merge. Lower priority than the item above.
- NEEDS-HUMAN [human] — Not testable offline; add it to the decision-8 live trial. `addPullRequestReviewThreadReply` (`merge.py:881`) sends no `pullRequestReviewId`. On GitHub's web UI, a reply made while the account has a pending (unsubmitted) review on that PR goes into that pending review. If the API does the same, the reply stays invisible to the bot and to everyone else. Yet the run records `replied:`/`resolved:`, and its own de-dup read, made as the same account, finds "ours". I have not confirmed the API does this. It is a concrete case to try on the sandbox repo: start a review as the `gh` account, leave it pending, then run a round.

## Tried and could not refute

- **Red→green evidence** (`gate-logs/C4-verify.log`): all 52 tests in the new file fail on the reverted tree. They are assertion failures that show the base's "not available yet — do them at the PR" refusal, with no import errors. The 4 + 3 red failures in the two edited test files are their updated assertions. I re-ran the new file on a copy of the patched tree: 52 OK.
- **Production path:** the tests drive `flow.flow_ids` and `merge.merge_wave` through the real driver, worktrees, publish and git, with only `gh` and the leaves stubbed. The stub refuses a `--match-head-commit` that is not the head it reports. Nothing re-implements production code.
- **Mutation pass:** I made 40 single-line breaks in `merge.py`, `merged.py`, `remark_round.py` and `flow.py`. Each was killed except the ones behind the two `[impl]` items above and four harmless ones:
  - `_gone`'s NOT_FOUND type filter (`merge.py:959`) is redundant: `_still_listed` re-proves "gone" from the whole thread list.
  - `_round_step`'s state check is backed by `_publish_round`'s own COMPLETE refusal.
  - `_viewer`'s shape check is backed by the caller's `if not login`.
  - `merged.is_merged`'s ended branch (`merged.py:76`) is not reached by any flow path today.
- **Killed mutations, by group:**
  - The iteration-6 items: strict thread list (errors, no `hasNextPage`, a thread with no id); the person's comment held only while the thread is unresolved; the dry run agreeing with the live step.
  - The iteration-5 items: unreadable threads hold the merge; `merge_requested` is written before the read; no cap line after a reply-step stop.
  - Account kind, `counts_into`, the extra read, the pin-time check, records agreeing, `end_entry`'s round, the per-round hash, the base check, a bot using our suffix, the queued-wait path, and `takes()` at MERGED.
- **Comment paging:** I called `_thread_state` directly with a two-page thread. It follows the cursor, finds our reply and a person's comment on page 2, and fails closed on a cursor it has already followed.
- **Single writer:** `remark_round.ENDED` is written in one place only (`merge.py:1570`), after state, base, `counts_into` and head proofs.

<!-- pdca:leaf-complete -->

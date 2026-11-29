# Advisory code review — issue #923 (reply/resolve step in merge mode)

Overall: no blocking correctness bug found. The reply step in `_round_replies` follows the brief's order (host, PR state, head contains the round commit, decline the rest, then de-dup → reply → record → resolve → record), stops at the first failure, and writes each status before the next call. The new test file covers the criterion and legs (a)–(k), and C4 shows all 12 tests red without the fix and green with it. The findings below are small.

## Correctness

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/merge.py:1018`: when the record already says `replied:<sha>` but the comment read finds the thread open with no comment holding the sha (for example, the reply was deleted on the host), the step skips the reply and resolves the thread anyway. The thread then gets closed with no visible answer. The brief's de-dup rule is "the host's comments decide whether our reply exists". Either re-post when the host shows no reply, or refuse. Today the record wins over the host.
- `template/src/pdca_harness/flow.py:1658`: `_still_open` labels every remarks-file thread missing from the round record as "ignored". When `open_round` declined for a reason other than the cap (no pass budget left, worktrees off, PR head drift), a new review-bot thread is also missing from the record, so the stop line calls an eligible bot thread "ignored". This only affects the wording of one stop line. Consider labelling it by author type, or skipping the line when `why` is set.
- `template/src/pdca_harness/merge.py:1058`: `_end_round`'s failure message says to add `"ended": "merged"` by hand "or its dependents stay held". The next run fixes this on its own: `_merge_one` → `_round_replies` reads the PR as MERGED → `_end_round` again. The message overstates what the human has to do. Suggest saying the next run marks it.

## Spec conformance (for the record)

- `template/src/pdca_harness/merge.py:912`, `template/tests/test_merge_remark_round_resolve.py:529`: the brief describes a per-thread `pushed:<sha>` status from #922, and leg (h) says "T1 stays `pushed:<sha>`". No such status exists in the tree. #922 landed a record-level `pushed` map, so a thread waiting for its reply reads `open`, and the tests check `open` (legs c, d, h). This is a sensible fit to what #922 shipped, but it differs from the brief's wording. The human should confirm it at sign-off. No change needed if accepted.

## Reuse / simplification

- `template/src/pdca_harness/merge.py:841`: the new `_graphql` helper (handles gh exit code, unparsable JSON, GraphQL `errors`, missing `data`) is a clean single place for these checks. `_review_threads` (`merge.py:642`) and the change-requests read (`merge.py:720`) still hand-roll the same `gh api graphql --hostname` call, and both ignore GraphQL `errors`. That code predates this patch, so it is not this diff's debt. A follow-up could move both onto `_graphql`.
- `template/src/pdca_harness/merge.py:912`: `_round_replies` reads the PR state, the head and fetches the published ref, and `_merge_one` reads the head and base again a few lines later for the rollup gate. This costs a couple of extra `gh`/`git` calls per round PR. That is acceptable for a once-per-round path, and re-reading is the safer choice here (it avoids acting on stale state).

Gates: C4 pass (12/12 red→green), T3 suites green (3091 tests OK), docs gates clean, T4 deferred to publish.

<!-- pdca:leaf-complete -->

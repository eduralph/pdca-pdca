# Advisory code review — issue #923 (merge-mode remark round: reply, resolve, merge)

Two lenses: correctness bugs the patch adds, and reuse / simpler code / efficiency. I read the
reply step (`merge._round_replies` and its helpers), the post-merge check (`_merged_round`,
`_end_round`), the `_merge_one` hooks, the `flow.py` changes (`merge_rounds`, `_picked_up`,
`_merge_prereqs`, `flow_ids`), and the `merged.py` / `remark_round.py` changes. The reply step
matches the brief's binding design: refusals before any call, record before the next call,
`gh` non-zero OR GraphQL `errors` counts as failed, paged de-duplication under
`_review_threads`' rule, and the round-commit check on every head read. I found no blocking
bug. Findings:

- NEEDS-HUMAN [human] — `template/src/pdca_harness/flow.py:3573-3588` with `flow.py:1639-1683`:
  the before-wave-0 pick-up (`_picked_up`) is not limited to remark rounds. With
  `[driver].remark_rounds = 0` (the default), a finished id whose last wave merge stopped on
  review remarks (`merge-remarks.json` present, PR marked and OPEN) is now merged again before
  wave 0 on every re-run of the same ids. While that merge keeps failing, **no wave of the
  re-run is built**, including waves that do not depend on it. Before this patch, such a
  re-run went on and held only that bundle's dependents. `docs/07-crosscutting.md:1133-1137`
  documents the new behavior ("with or without remark rounds"). Sign-off item 2 asked for the
  sibling pick-up in the remark-round setting. The brief lists only the remark-round flow as
  in scope, so a human should confirm that rounds-off runs are meant to change too. If not,
  gate the non-round branch of `_picked_up` (`flow.py:1667-1670`, the
  `stopped_on_remarks` case) on `cfg.remark_rounds > 0`.

- `template/src/pdca_harness/merge.py:958`: the de-duplication treats any comment on the
  thread that contains the full round sha as our reply. A review bot that re-reviews the
  round commit and quotes its full sha in a reply on the same thread would count as our
  reply. The thread would then be resolved with no answer posted. This is the rule the brief
  states ("a comment whose body contains the full round sha"), so it is not a defect against
  the spec. Matching the exact suffix we post, `(addressed in <sha>)`, would close the gap at
  no cost. Advisory only.

- `template/src/pdca_harness/merge.py:871`: `_errors` returns the text `"None"` when the first
  GraphQL error is an object with no `message` (`str(None)`), so the `or "?"` fallback never
  applies. Only the stop message is affected, not control flow. A small cleanup:
  `first.get("message") or first`.

- Reuse: the new `_ask` (`merge.py:843-862`) is a general `gh api graphql --hostname` helper.
  `_review_threads` (`merge.py:642-649`) and `change_requests` (`merge.py:720-722`) still build
  the same command inline. That code was there before this patch, so this is not a finding
  against the patch; a later cleanup could move both onto `_ask`.

- Efficiency, minor: one merge of a round bundle reads the PR state up to three times before
  any mutation: `_picked_up` / `_merge_prereqs.takes()` (`flow.py:1680`, `flow.py:1841`),
  `merged.is_merged` (`merge.py:1341`), and `_round_replies` (`merge.py:1065`). Each read is
  a cheap `gh pr view`, and the last one has to be fresh because it guards the mutations, so
  I recommend no change.

Tests: the 22 new tests in `template/tests/test_merge_remark_round_resolve.py` cover legs
(a) through (k), plus the sign-off items: a queued merge (`test_q`, :901), the no-change
marker hash (`test_r`, :964), and the deferred sibling (`test_f2` / `test_f3`, :637 / :657).
They drive `flow.flow_ids` and `merge.merge_wave` through the production package. In the C4
log they fail before the fix and pass after it. I found no test that passes without
exercising the fix.

<!-- pdca:leaf-complete -->

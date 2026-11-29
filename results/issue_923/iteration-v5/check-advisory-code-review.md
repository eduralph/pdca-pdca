# Advisory code review — issue 923 (remark round: reply, resolve, merge)

Scope: correctness bugs the patch adds, plus reuse and simplification. Line numbers are on the patched tree at `$PDCA_TARGET`.

All gates are green: C4 is red without the fix and green with it (35 tests), T3 ran 3114 tests OK, and C5 passes. I read all of the production diff (`merge.py`, `merged.py`, `flow.py`, `publish.py`, `remark_round.py`) and spot-checked the new test file. I found no correctness bug that blocks the change. The checks I expected to be weak hold up:

- An unreadable `remark-round.json` still fails closed in `_merge_one`. `read()` returns `{}`, so the round still counts as in progress, and `pushed_entry({})` returns None, so the merge is refused (`template/src/pdca_harness/merge.py:1588-1595`).
- `merge_wave` passes `_merge_one`'s return code through unchanged, so `NOT_ENDED` (2) reaches `flow._merge_rounds` (`merge.py:185-207`, `flow.py:1821`, `:1850`).
- The loop that merges again after a round (`flow.py:1826`) always ends. Each pass needs `open_round` to open a new round, and that is capped by `remark_rounds` and the pass pool. A refusal at the reply step leaves no `merge-remarks.json`, because `_merge_one` deletes it first (`merge.py:1604-1605`).
- The `_contains` pin check before `--match-head-commit` (`merge.py:1834-1840`) runs where `repo` is bound (`:1753`). `waited` is bound before `_round_end`'s post-merge call (`:1726`, `:1867`).

Findings, all minor:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/merge.py:937-946`, `:989-990`: `_gone` treats a `node: null` answer whose errors are all `NOT_FOUND` as "the host no longer finds the thread", even when `gh` exited non-zero. The thread is then recorded `resolved-elsewhere`, with no reply posted, and the merge goes on. GitHub also answers `NOT_FOUND` for objects the token cannot see. So a token that can read the PR but not the thread node would quietly skip that thread's reply. That is fail-open where the brief's default rule says fail closed. The PR and viewer reads succeeded just before, so the risk is low. A safer reading is to count it as gone only when `gh` exited 0 (or when a second read of the PR's thread list confirms the id is missing). Otherwise, leave the code as it is and add a short note explaining why NOT_FOUND is trusted.
- `template/src/pdca_harness/merge.py:989-998`: `_thread_state` repeats `_graphql`'s checks for an answer (`rc is None`, non-zero exit, not JSON, `errors`) instead of calling `_graphql` (`:917`). The only reason is to look at `_gone` first. A small helper that checks `_gone` and then hands off to `_graphql`'s checks would keep the failure wording in one place. Cleanup only.
- `template/src/pdca_harness/flow.py:1834-1838`: in the pre-wave branch of `_merge_rounds`, the `seen` set does nothing in practice. Its only caller, `_merge_prereqs` (`flow.py:2011`), always passes one bundle (`[p]`), and duplicates are already removed by the `order` dict there. Either drop `seen`, or keep it and say in the docstring that it only matters for other callers. Cleanup only.
- `template/src/pdca_harness/merge.py:1030-1049` and `:1306-1346`: `_round_on_head` and `_merged_holds` each look up the publish record's `repo`, turn it into a checkout path, and refuse in nearly the same words when there is none. A shared helper is optional. Cleanup only.

No other correctness, reuse or efficiency issue found in this diff.

<!-- pdca:leaf-complete -->

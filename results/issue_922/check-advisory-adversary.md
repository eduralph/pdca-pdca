# Adversarial review: issue 922, iteration 9

**Verdict: I could not refute the fix.** I tried to break each of the six iteration-8 sign-off items and the C4 evidence behind them. Each one held up. I found one small gap that is outside the scope sign-off set (ignored files, below). Nothing here needs to go back to Do.

## The evidence (C4)

- `gate-logs/C4-verify.log` is a real red→green run. Green: 61 + 17 tests pass. Red, with the production change reverted: `FAILED (failures=47, errors=5)` on `test_merge_remark_round_open.py` and `FAILED (failures=49, errors=18)` on `test_merge_remark_round_publish.py`. But the red leg reverts the **whole** production change at once. On its own, it does not show that each iteration-8 test is tied to its own fix, which is what sign-off asked for ("each with a test that goes red when the fix is reverted"). I filled that gap myself. I copied `template/` into my sandbox, reverted one fix at a time, and ran only the matching test:
  - **Host-CI tree check** (`template/src/pdca_harness/worktree.py:655-662`), disabled → `test_p … [a post-checkout hook edits a file outside the patch]` goes red (CI ran 4 times instead of 3). **Red as expected.**
  - **Worktree leak** (`template/src/pdca_harness/publish.py:849`): `wt = path` moved back after the return-code check → `test_o … [a post-checkout hook that fails]` goes red, and a `repo.pdca-wt-ovf-*` worktree is left behind. **Red as expected.**
  - **Bad change-request data counts as unknown** (`template/src/pdca_harness/merge.py:728-733`): changed to drop unreadable nodes and read a non-list `nodes` as `[]` → `test_k` subtests `[nodes are not a list]`, `[a review with no state]` and `[a review with no author]` all go red. **Red as expected.**
  - **Patch read as bytes** (`template/src/pdca_harness/worktree.py:639-641`): changed back to `read_text(encoding="utf-8")` → `test_p … [a patch with a Latin-1 line]` goes red ("round publish raised"). **Red as expected.**
  - **Whitespace in `review_bots`** (`template/src/pdca_harness/config.py:951-952`): strip and the inside-whitespace check removed → `test_c` (`" Codex-Bot[bot] "`) and `test_d` (`[a blank entry]`, `[an entry with a space inside]`) go red. **Red as expected.**
  - **Cap checked before the hold** (`template/src/pdca_harness/remark_round.py:538-542`): `_human_remarks` moved ahead of the cap check → `template/tests/test_merge_remark_round_open.py:777` (`test_b`) goes red, because a `latestOpinionatedReviews` call is now recorded (assertion at `:817`). **Red as expected.**
- C5 (`gate-logs/C5-prod-path.log`): the new tests call the real production package (`publish.publish`, `flow.flow_ids`, `worktree.for_publish`, `merge.change_requests`) through a real git fixture with `gh` stubbed. They do not test a copy. The mutations above confirm it: changing the production code turns the tests red.

## The fix: what I tried that did not break it

- **Hooks that change the CI tree.** I called the production `worktree.for_publish(..., patch=, expect_tree=)` directly on a scratch repo with three different post-checkout hooks. A hook that edits a tracked file is **refused**. A hook that creates an untracked, non-ignored file is **refused**. The fresh temporary index in `_tree_of` (`worktree.py:675-684`) also means `assume-unchanged` / `skip-worktree` bits in the worktree's own index cannot hide an edit.
- **Unreadable change-request answers.** No `pageInfo`, a missing `hasNextPage`, `resource: null`, `nodes: {}`, a node with an empty author object, a node whose author has no `__typename`: each one reads as `None` (held), at `merge.py:716-736` and `:686-700`. I found no input that reads as "no change request" when it should read as "unknown".
- **Matching bot names.** `"[bot]"`, `""`, `"codex-bot [bot]"` and `" x "` (a name with a space inside) all make the whole list fail with a warning (`config.py:796-802`). The config check and the matcher both call the same `review_bot_login` (`remark_round.py:241-246`), so the two cannot drift apart.
- **Repairing records after a push.** `publish.py:891-916`: if the `remark-round.json` write fails, the line lists all three edits. If the `publish.json` write fails, it lists the last two. If someone re-runs publish after `pushed` was written, step 3 (`:707-709`) pushes nothing. The docs say the same at `docs/07-crosscutting.md:1194` (a rewound branch is not refused) and `:1204-1210` (both records plus the merge marker).
- **Edited tests.** The edited assertions in `test_merge_remark_round_open.py` follow from the design changes: collaborator threads became bot threads, and the stop lines now name `pdca publish`. Leg (a) of the new file takes over the dropped `T9_BODY` check. The suites the brief says must not be edited (`test_publish*.py`, `test_merge.py`, `test_merge_review_remarks.py`, `test_merge_resume_stranded_prereq.py`) are not in the patch. T3 shows 3079 tests passing.

## Gap outside sign-off's scope (for information; not routed)

- `template/src/pdca_harness/worktree.py:673` and `:679`: the host-CI tree check runs `git add --all`, which skips ignored files. So a post-checkout hook that writes a gitignored file is **accepted**. Concrete case from my probe: the repo's `.gitignore` lists `local.cfg`, and the hook runs `echo CI_SKIP=1 > local.cfg`. Result: `ACCEPTED`, and `local.cfg` is in the CI worktree. The declared commands then run with a file the pushed commit and the host's CI never see. The tree they certify still equals the pushed tree, and the docstring says on purpose that ignored files are part of no tree. Sign-off asked only about "a tracked file outside the patch", and that case is refused. Every local run of host CI already differs from the host's environment in similar ways, so I am not raising this as a NEEDS-HUMAN item.

## Where the reviewer might have rationalized

- The gate summary "C4 PASS — red without the fix, green with it" is true, but it reverts everything at once, so it says nothing about each sign-off item separately. The per-fix mutations above are what support the iteration-8 claim, and they support it. I found no claim in `check-gates.json` that I think is wrong. T4 is `deferred` (the PR text has not been drafted yet). That is expected at this stage, not a pass.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->

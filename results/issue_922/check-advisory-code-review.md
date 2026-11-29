# Advisory code review — issue 922 (iteration 9)

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. Advisory only.

**No correctness bugs found, and no finding needs a human decision.** I read the round publish
(`publish.py:611-919`), the host-CI tree check (`worktree.py:597-684`), the change-request
reader (`merge.py:686-736`), the hold and cap logic (`remark_round.py`, `_human_remarks`,
`exhausted`, `open_round`), the config check (`config.py:789-802`, `:945-952`) and the
flow / sign-off wiring. I checked the iteration-8 carry-forward items against the code and the
tests:

- The host-CI tree is checked against the expected tree before any command runs
  (`worktree.py:655-662`). It is tested with a post-checkout hook that succeeds
  (`test_merge_remark_round_publish.py:1018-1058`).
- Malformed `latestOpinionatedReviews` data reads as unknown (`merge.py:722-733`, via
  `_standing_review` at `:686-700`). It is tested with `nodes: {}`, a node with no state and
  a node with no author (`test_merge_remark_round_publish.py:868-874`).
- `for_publish` now reads the patch as bytes and tears down on any exception
  (`worktree.py:639`, `:663-665`). It is tested with a Latin-1 patch, checking that no
  worktree is left behind (`test_merge_remark_round_publish.py:1059-1064`).
- A failing `worktree add` is torn down in both places (`worktree.py:629-631`;
  `publish.py:849`, where `wt` is set before the return-code check). It is tested with and
  without host CI (`test_merge_remark_round_publish.py:980-997`).
- `review_bots` normalising goes through one shared helper (`config.py:945-952`, used by
  `remark_round._bare`).
- The cap-before-hold order is tested through the flow, and the test asserts that no
  change-request read is made (`test_merge_remark_round_publish.py:748-757`).

I also suspected that the new `_tree_of` check (`worktree.py:669-684`) could falsely refuse
host CI on repos with non-normalised CRLF blobs, because `git add --all` re-hashes into a fresh
index. I tried this locally with `text=auto` and with `text`, and the trees matched both times,
so I am not filing it.

Small cleanups (optional, none of them gate anything):

- `template/src/pdca_harness/publish.py:815-824` — step 9 builds the expected tree with a
  temporary index (`read-tree`, `apply --cached`, `write-tree`). The new
  `worktree._tree_of` (`template/src/pdca_harness/worktree.py:669-684`) runs the same
  temporary-index sequence, with `add --all` added. One helper that takes an "include the
  working tree" flag would keep the two from drifting apart. The tree check depends on both
  sides building the tree the same way (for example, the same `apply` options).
- `template/src/pdca_harness/publish.py:829` — `_certified` is assigned and never read.
  `ci_ok, _ = ...` or a comment saying the pinned sha is already `pinned` would make that
  clearer.
- `template/src/pdca_harness/remark_round.py` `_bot_thread` — `bool(_tid(t)) and
  isinstance(t, dict)`: `_tid` already returns "" for a non-dict, so the `isinstance` check
  is redundant.
- `template/src/pdca_harness/publish.py:829-838` — when host CI is declared, the round
  publish fetches twice: `_pinned_base` runs a full `git fetch origin` (`publish.py`,
  `_pinned_base`), and step 11 then runs `git fetch origin <branch>`. This is harmless and
  matches the brief's step order. Skipping step 11's fetch when CI already fetched would
  save one network round trip.

<!-- pdca:leaf-complete -->

# Advisory code review — issue 922 (merge-mode remark round publish)

Scope: `patch.diff` read against the target at `$PDCA_TARGET`. Gate evidence: C4 is red without the fix and green with it (32 failures pre-fix), T3 passes (3094 tests OK), and the host-CI docs check passes. I found no blocking correctness bug in the new round publish. The step order matches the brief and the sign-off carry-forward: open-PR lookup (pinned to the recorded `pr_url`) → texts → T4 → host CI at `pinned_head` → stash → fetch / checkout / apply / commit / plain push → `remark-round.json` → `publish.json`. The checkout is restored on failure, and the flow stop line no longer contradicts the "do NOT re-run" line. The findings below are small.

## Findings

- NEEDS-HUMAN [human] — `template/src/pdca_harness/publish.py:674-686` (the empty-delta branch of `_publish_round`): a round accepted with no code change records `pushed = no-change` and returns 0 without ever running `_t4_passes`. The round's reply texts are checked only by T4 (`remark_round.reply_problems`, called from `cli.contribution_problems`), and the T4 row is deferred at Check ("runs at publish", `gate-logs/T4-contribution.log`). So the replies of an all-declined round, a likely case for bot threads, never pass T4 before #923 posts them. This follows the brief to the letter, which lists no T4 step for an empty delta. Decide whether the no-change path should T4-gate the replies, or whether #923 must do it before posting.

- `template/src/pdca_harness/publish.py:667-670` with `remark_round.py:190-202`: `pushed()` returns `"?"` for a malformed entry (for example `{"1": ""}` or `{"1": 5}`), and `_publish_round` treats any non-None value as "already done": it prints the line and returns 0. `line()` then says "round commit ? pushed to <branch>". This fails safe (nothing is pushed and the merge stays refused), but a hand-edited or corrupted record silently reads as published. Refusing with a "malformed `pushed` entry" line would be clearer. Advisory only.

- `template/src/pdca_harness/publish.py:705` (`checkout -B <branch> <pinned>`) with `:786-788` (`_discard_round` / `_restore_worktree`): if the target checkout happens to be on a local branch with the same name as the PR branch, `checkout -B` resets that local branch to `pinned_head`. "Restored to the ref it was on" then means the name only, not the commit. After a refused push, that local branch also keeps the round commit. `_publish_stacked` has the same pattern (`publish.py:509`, `checkout -B branch base_ref`), and the primary checkout normally sits on the base branch, so this is unlikely. Noted, not filed.

- `template/src/pdca_harness/publish.py:755` with `:1308-1318` (`_pinned_base`): when host CI is declared, `_pinned_base` runs a full `git fetch origin`, and then the round's own "the fetch" step fetches the branch again. That is one extra network round-trip per round publish, only with host CI on. It is harmless, and the second fetch is the one that catches a deleted branch. Efficiency nit only.

- `template/src/pdca_harness/publish.py:757-758`: when host CI fails, the line says "nothing was pushed or recorded", but `_host_ci_passes._refuse` has just written `host-ci.json` into the bundle (and the same line points the reader to that file). The wording is slightly off. Nit.

- `template/src/pdca_harness/config.py:956-960` (`bot_login`): the case and a trailing `[bot]` are normalised, but surrounding whitespace is not, so `review_bots = [" codex-bot"]` silently matches nothing. That fails closed (no round). A `.strip()`, or a warning for an entry with whitespace, would save a confusing silent miss. Nit.

- Test file `template/tests/test_merge_remark_round_publish.py` (`:479`, `test_a_a_person_thread_beside_the_bots_leaves_the_pr_to_the_human`): the "a_a" in the name is a typo. Cosmetic.

## Reuse / simplification

- `_stash_round` (`publish.py:870-897`) duplicates `_stash_worktree` (`publish.py:1442-1451`), but with checks the old helper lacks (it reads `refs/stash` to see whether an entry was made, and re-checks the tree afterwards). Those checks are needed so that `_discard_round` only ever drops the round's own leftovers. The duplication is justified. `_existing_pr`'s new `want` argument is a clean, backward-compatible way to reuse it. I see no simpler equivalent for the rest.

<!-- pdca:leaf-complete -->

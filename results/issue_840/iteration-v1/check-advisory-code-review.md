# Advisory code review — issue_840 (merge-mode remark round)

Lens: bugs the patch introduces, plus reuse / simplification. Advisory only; gates are all pass/deferred and this report blocks nothing. Line numbers are on the patched target.

## Correctness

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publish.py:659-675`: the "already appended" check only trusts a branch tip that is listed in `publish.json`'s `round_commits`. That list is written at `publish.py:696`, after the push. If the push lands but the run dies, or `_replace_record` fails before that write, the re-run sees the harness's own commit as the tip, finds it missing from `round_commits`, and returns `ROUND_HEAD_MOVED`. `flow._merge_wave_rounds` then opens a new round on the harness's own commit. That spends a round, never answers the threads, and the bundle's `round_commits` never names the commit that is really on the PR. Fix: also accept a tip whose parent is `pinned_head` and whose tree equals `pinned_head` + `patch.diff`, or record the commit sha before pushing.

- NEEDS-HUMAN [human] — `template/src/pdca_harness/merge.py:784-788`: a thread counts as "held" (never auto-resolved, as leg (d) requires) only if some §6 row contains its opaque GraphQL node id (`PRRT_…`) as text. If a reviewer raises the remark for the human by path:line or in its own words, without copying the id, the thread is resolved automatically when `addressed: true` and the file changed. The brief says that must never happen. The test (`test_d_…`) only covers the case where the row quotes the id. The human should decide whether matching by id text is enough, or whether the reviewer should be required to name the id. A stricter rule would be to hold every thread whenever §6 has any row tied to the round.

- NEEDS-HUMAN [human] — `template/src/pdca_harness/drift.py:66-68`: for a round bundle, drift fetches `origin <PR branch>` and applies the delta to `pinned_head`. There are two effects. (1) The delta was built on that exact commit, so drift always reports it as clean and never reports the PR as stale against its target base. (2) Once the PR merges and the host deletes the branch (a common repo setting), `git fetch origin <branch>` fails and `drift.sweep` reports `error` for that bundle on every run from then on. The brief asked for this base, but both effects are new. A human should decide whether drift should skip round bundles, check against the target base, or fetch only the pinned sha.

- `template/src/pdca_harness/state.py:432` (`live_remark_round`): a round never stops being "live". After the PR merges, `remark-round.json` (kept as cycle evidence, never archived) still sends `worktree._target`, `gates` `PDCA_BASE`, `drift` and `publish` to the old `pinned_head`. Any later rebuild or re-publish of that bundle would quietly base on a merged PR's head, or append to a deleted branch. This is probably out of scope, but there is no end state for a round (for example a `merged` flag, or "live" requiring an unanswered thread or a missing `round_commit`).

- `template/src/pdca_harness/flow.py:3709`: after a refused publish (`fresh=True`), `statuses = dict(known)` keeps every earlier `open` thread, even those the host no longer lists because someone resolved them on the PR in the meantime. `merge._answer_threads` then replies on and re-resolves (or declines) a thread that a human already closed. Fix: drop known `open` ids that are missing from the fresh `threads` read.

- `template/src/pdca_harness/flow.py:3672`: the id filter runs after the "no threads" check. If no listed thread has a usable `id`, the run falls through to the "every review thread … was answered or declined in an earlier round" message at `:3693-3698`, which is wrong. Apply the filter before the emptiness check.

## Reuse / simplification

- `template/src/pdca_harness/leaves.py:4019`: `_pinned_plan_target` still uses the old `base_ref.startswith("origin/")` check. The patch moved the other three copies of that check to the new `worktree._on_origin` (`worktree.py:113`), but not this one. If a plan review grounds a round bundle while `base_remote != "origin"`, the pinned sha may not be fetched, and the review quietly falls back to `_plan_fallback_target`. Use `worktree._on_origin(d, base_ref)` here too.

- `template/src/pdca_harness/merge.py:863` builds the same `path:line` string inline that `flow._thread_where` (`flow.py:3627`) builds. Put one helper in `merge` and have `flow` call it (flow already imports merge).

Nothing else found. The config parsing, the `stopped` out-parameter on `merge_wave`, the reply/resolve ordering (each status saved before the next call), the plain push, and the `ROUND_HEAD_MOVED` return code (3, which no other `publish` path returns) look correct. The tests drive the real flow, worktree, publish and merge code.

<!-- pdca:leaf-complete -->

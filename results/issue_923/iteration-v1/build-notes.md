# Build notes — issue #923 (merge mode: reply on / resolve a remark round's threads, then merge)

Target: eduralph/pdca-harness @ main, built on the integration tip `3abc3af` (main + #921 +
#922, the wave fold this bundle's `Depends on: 921, 922` gives it). "Base" line numbers below
are on `3abc3af`; "new" line numbers are on the patched tree.

## How #921/#922 actually landed vs. the brief's wording

The brief describes #922's output as "each pushed thread's `pushed:<sha>` status" and #921's
as having an `ignored: non-collaborator` status. Neither exists in the tree:

- #922 records the push once per round, in `remark-round.json`'s `pushed` map
  (`{"<round>": "<sha>" | "no-change"}`, read by `remark_round.pushed_entry`,
  base `remark_round.py:172`), and in `publish.json`'s `round_commits`
  (base `publish.py:909`). Each thread's `status` stays `"open"` after the push.
  So "a thread with a `pushed:<sha>` status" is read here as "a thread of the current round,
  in a round whose `pushed` entry is set". Leg (b) ("record still says `pushed:<sha>`") is
  therefore "the thread's status is still `open` while the round's commit is pushed".
- #922 opens a round only when every open thread is a listed review bot's; any other
  thread holds the PR for the human (base `remark_round.py:335`, `_human_remarks`). There
  is no `ignored` status. Leg (g) is therefore tested as: a person's thread that appears on
  the PR after the round opened (so it is not in the record) is never replied to or
  resolved — the reply step only ever walks the record's threads.

## What changed (new line numbers)

**`template/src/pdca_harness/merge.py`**
- `_THREAD_COMMENTS_QUERY` (`:815`), `_REPLY_MUTATION`, `_RESOLVE_MUTATION`: the new
  per-thread read (`node(id:)` → `isResolved` + paged `comments`) and the two mutations.
- `_graphql` (`:841`): one `gh api graphql --hostname <host>` call; a call fails on a
  non-zero exit OR an answer carrying GraphQL `errors` (brief: "A call counts as failed if
  `gh` exits non-zero OR the answer carries GraphQL `errors`").
- `_thread_reply_state` (`:872`): pages a thread's comments with the `_review_threads` rule
  (base `merge.py:617-683`): a cursor already followed, or a next page with no cursor, is
  "unknown", never an endless read. A comment containing the full round sha is our reply.
- `_round_replies` (`:912`): the step. Order: host from `pr_url` (none → stop); PR state via
  `merged.pr_state` (MERGED → "merged", nothing posted; CLOSED/unreadable → stop, nothing
  posted); `no-change` round → every round thread `declined`, nothing posted; PR head via
  `_pr_head`, fetched with `_fetch`/`_have` and checked with `_contains(sha, head)` (the same
  git helpers `_base_read` uses, base `merge.py:377-420`) → stop if it lacks the round
  commit; non-addressed round threads → `declined` (one write); then each addressed thread
  in thread-id order: read comments → `resolved-elsewhere` (gone / resolved with no reply of
  ours), `resolved:<sha>` (resolved with our reply), `replied:<sha>` without posting (reply
  found), else post reply → write `replied:<sha>` → resolve → write `resolved:<sha>`. Every
  failure is a plain stop through `_next` (base `merge.py:525`), not `_refuse`
  (base `:532`), because the PR is still the draft #838's refusal left.
- `_end_round` (`:1045`): after a successful `gh pr merge` (`:1407`) or when the reply step
  finds the PR already MERGED (`:1223`ff), the record gets `"ended": "merged"` and stays.
- `_round_plan` (`:1062`): dry run prints each mutation it would make (`:1194`).
- `_merge_one`: the old unconditional live-round refusal (base `merge.py:879-884`) is now
  only for a round whose `pushed` entry is not set (`:1143`ff). A pushed round skips the
  no-fix early return (a `no-change` round has an empty delta but its PR holds the accepted
  work), and runs `_round_replies` right after the #839 marker and before `_target_base` /
  `gh pr ready` (`:1223`). The merge pin is unchanged: `--match-head-commit` is the head
  `_base_read` read (base `merge.py:1101`), which contains the round commit.

**`template/src/pdca_harness/remark_round.py`**
- Status constants + `ENDED` (`:100-111`), `ended`/`blocking`/`settled`/`reply_threads`
  (`:151-180`).
- `line()` (`:239`ff): a pushed round now says the merge step replies/resolves/merges; an
  ended round says it is over. `ENDS` (`:124`) no longer says "only when deleted".
- `_this_round` (`:918`) now selects by `round == n` only (was also `status == "open"`):
  otherwise T4's `reply_problems` stopped checking a thread once the merge step set its
  status (this broke #921's `test_k_t4_checks_the_replies_of_a_round_that_changed_nothing`).
- `open_round`: `_not_only_pushed_here` takes the last `round_commits` entry as "the commit
  this run pushed" (`:440`, `:634`ff). Without it a second round can never open: the PR head
  is round commit 1, a single-parent commit on top of the first push, which the #921 check
  rejects as "commits this run did not push". Leg (f)'s second half went red on exactly that.
- `open_round` keeps the earlier rounds' `pushed` entries in the new record (`:674`ff). It
  rebuilt the record from a literal and dropped them, so after round 2 the record no longer
  named round 1's commit — against the goal "the bundle alone answers what changed on this
  PR after Check".
- Carry-forward / reply-plan texts no longer say "nothing is replied to, resolved or merged".

**`template/src/pdca_harness/merged.py`** (`:72`, `:118`) and **`flow.py`** `_runnable`
(`:833`), `_merge_way_out` (`:1686`): `live()` → `blocking()`. This is what lets Q build in
the same run: once P's PR merged and the round is marked ended, `merged_into` judges P like
any other prerequisite. Everything that builds, gates, publishes, cleans up or reverts a
round still asks `live()` (the record stays), so the "do not re-publish the delta over the
PR" guard (`publish.py:170`) is unchanged.

**`template/src/pdca_harness/flow.py`**
- The wave's merge branch (`:3603-3690`): #922's post-push stop line (base `flow.py:3616-3620`)
  is replaced by a re-run of `merge_wave` over the wave, in a loop: a re-run refused on
  remarks (its `merge-remarks.json` exists) goes back to `open_round` (#921's trigger: a new
  eligible thread with budget opens round n+1; at the cap, its "remark rounds exhausted"
  line); a re-run refused for any other reason (a failed reply/resolve, a gate) is the
  generic `wave {k} did not merge; STOPPING` (base `:3585`) without asking `open_round`
  (else it would print a misleading cap line). Any round publish short of done keeps the
  old stop line.
- `_still_open` (`:1640`): the one extra line naming `declined` and `ignored` (not in the
  record) threads still open, when no round opens and it is not the cap line.
- `_merge_prereqs` (`:1862`): the cap line is only printed for an unpushed round or a stop
  on remarks, not after a failed reply/resolve.

**`docs/07-crosscutting.md`** (the remark-round paragraph after the #838 remarks paragraph):
the "Replying to and resolving the threads and merging are not built yet" and "Nothing in
this release ends a live round" sentences replaced by what the merge step now does.

## Tests

New: `template/tests/test_merge_remark_round_resolve.py` — 12 cases: the criterion and legs
(a)–(k). Real git (`StackFoldGit`), the real flow/driver/worktrees/publish/merge; builder,
reviewer, sign-off and publisher leaves stubbed; publisher in `command` mode; `gh` stubbed
as a host that keeps per-thread state, records the two mutations, and whose `gh pr merge`
really merges `fix/<id>` into origin's `main` (checking `--match-head-commit` against the
branch tip) unless a blocking thread is still open.

Changed (leg (l) — kept green, but four assertions had to change because they pinned the
exact behaviour this issue replaces):
- `test_merge_remark_round_publish.py`: criterion (3) asserted "the run stops after the push
  with the round's stop line"; now asserts the run merges the wave again and (with that
  file's host, which answers no per-thread comment read) the reply step refuses, naming the
  commit and PR, with nothing posted. Leg (f) dropped the post-push stop-line assertion and
  checks both threads `declined`. Leg (g)'s later run asserted "refused: held until the round
  ends" + cap line; now asserts the reply step's refusal names the round commit and holds Q,
  with no cap line and no mutation. Leg (h)'s "no merge marker" subtest now reads
  `publish.json` as the round's publish left it (the wrapper snapshots it): the merge re-run
  marks P afterwards, as `merge_wave` marks every PR this run pushed.
- `test_merge_remark_round_open.py`: the `ENDS` / `NO_CHANGE` line constants updated to the
  new `line()` text; `test_m` checks both threads `declined` instead of the old post-push
  stop line (the line itself is still checked through cleanup/revert).

### Self-refutation

- **(a) Genuine red?** Yes. I saved the production diff, ran `git checkout -- src` in the
  worktree (test file kept), and ran
  `cd template && PYTHONPATH=src python3 -m unittest tests.test_merge_remark_round_resolve`:
  `Ran 12 tests … FAILED (failures=12)` — every case fails on its assertions (no mutation
  recorded, no merge after the round, the old post-push stop). Re-applied: `Ran 12 … OK`.
- **(b) Production path?** Yes. The test calls `flow.flow_ids` and nothing else of the
  harness; `merge._merge_one`, `merge_wave`, `_merge_prereqs`, `open_round`, `_publish_round`
  and the real git operations all run. Only `subprocess.run` for `gh`, the four model leaves
  and `merge._sleep` are replaced. It imports only modules.
- **(c) Fixture includes the fault?** Yes. Each fault is injected on the host model the
  production code talks to: a resolve that exits 1 (a), a reply already on the thread (b), a
  next page with no cursor (c), the PR branch force-pushed back to the pre-round head (d), a
  §6 row naming `a.py:12` (e), T2 still blocking / a new bot thread T3 (f), a person's
  thread added after the round opened (g), a reply answered exit 0 with `errors` (h), T1
  resolved on the host (i), the PR CLOSED / merged by hand (j), `remark_round._write`
  raising after the reply (k). The re-runs in (a) and (k) go through `_merge_prereqs`, as the
  brief requires (asserted on its "before wave 0, merging issue_50" line in (a)).

Runner: the project's documented offline runner (`docs/INTEGRATION.md` §2:
`cd template && PYTHONPATH=src python3 -m unittest …`) under `timeout`. The full template
suite, `PYTHONPATH=src python3 -m unittest discover -s tests`, with the patch: `Ran 3091
tests … OK (skipped=2)` — `test_merge`, `test_merge_review_remarks`, the flow and publish
suites and #921's / #922's files included. The root render/update suites were not run here
(Check's T3 gate runs them). `lint_docs.py` and `render_site.py --check` (the
target's docs CI) pass. The target has no formatter or pre-commit hooks (only DCO, which
publish's `commit -s` covers); new lines are kept under 100 columns like the surrounding
code (the three over-100 lines in `flow.py` are pre-existing).

## Ruled out / not done

- **Deriving "round ended" from the host instead of a record key.** `merged.is_merged` /
  `merged_into` could ask `gh pr view` whether a pushed round's PR reads MERGED. Rejected:
  `flow._merge_way_out` and `_runnable`'s round branch are deliberately `gh`-free for live
  rounds, and a merged-by-hand PR may lack the round commit — #921's own reason for holding
  dependents. The key is written only by the code that merged (or saw merged) a PR whose head
  the reply step checked; ~15 lines (`_end_round` + `ended` + `blocking`).
- **Ending the round by deleting `remark-round.json`.** That is what `ENDS` used to say; it
  loses the history the goal asks the bundle to keep.
- **`_merge_prereqs.takes` for a `no-change` round** (left as is): it requires
  `merged.has_patch(p) is True` and a marker for the current `patch.diff`; a `no-change`
  round has an empty delta, and its publish does not move the marker hash, so a later run's
  pre-wave merge does not pick it up. The in-wave path (the criterion's) handles it. Worth a
  follow-up if `no-change` rounds that stop mid-reply turn out to matter.
- **`pdca cleanup` / `revert` on an ended round** still treat it as a round bundle (they ask
  `live()`), so cleanup only reports it. Conservative; left as is.
- The brief's line numbers are on `main`; on the 921+922 tip they moved (e.g. `_merge_one`
  is base `merge.py:862`, the live-round refusal `:879`, the #922 stop line
  `flow.py:3616-3620`). Cited above on the tip.

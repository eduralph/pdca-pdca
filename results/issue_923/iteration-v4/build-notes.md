# Build notes — issue #923 (merge-mode remark round: reply, resolve, merge)

Target: eduralph/pdca-harness @ main, built on the wave fold `3abc3af` (#921 + #922), in the
worktree `/home/eddie/pdca/pdca-harness.pdca-wt`. Every `path:line` marked "base" is on
`3abc3af`; "now" is the patched tree.

## What the change does (by design letter of the brief)

**A — where the reply step runs.** `merge._merge_one` (base `merge.py:862`, now `:1541`).
The live-round refusal (base `:879-884`) now refuses only a round whose publish is not done
(`pushed_entry` None or unreadable) and that has not ended (now `:1559-1565`). A done round
goes past the `is_merged` skip and the marker, then `_round_replies` runs before the settings
check, `_target_base` and the ready-mark (now `:1634-1650`). The no-fix return (base
`:885-887`) skips any bundle with a round record, ended or not (now `:1566-1569`);
`merged.is_merged` (base `merged.py:71-75`, now `:59`) and `merged.merged_into` (base
`:115-118`, now `:97`) do the same, keeping `has_patch is None` fail-closed. Dry run: the
plan lines (`_round_plan`, now `merge.py:1452`) print just before the existing
`merge --dry-run` line (now `:1606-1610`); a bundle with no round prints exactly today's
line (leg s checks it byte for byte).

**B — before any mutation** (`_round_commit` now `merge.py:1109`, `_round_replies` `:1140`).
Round commit read only from `remark_round.pushed_entry` (base `remark_round.py:172-191`);
`publish.json`'s `round_commits[-1]` must be the same sha, else refuse naming both and "record
the commit by hand" (leg u). No-change round: the commit to check is `pinned_head`. Host from
`pr_url` (no host → refuse). `merged.pr_state` for state + head: OPEN goes on, MERGED → D,
CLOSED / unreadable → refuse (leg j). Head must hold the commit (`_round_on_head`, now
`:1087`: equal shas need no git; else `_fetch` + `_have` + `_contains`, the helpers
`_base_read` uses, base `merge.py:377-420`) — leg d.

**C — reply, resolve, de-duplicate.** `remark_round.reply_threads` (now `remark_round.py:194`)
walks every current-round thread in id order whatever its status; `_this_round` (base
`:856-862`) and its callers are untouched. Status table exactly as the brief: `open` by
verdict; `replied:<sha>` → host check; `resolved:<sha>` / `resolved-elsewhere` / `declined` →
no call; anything else → stop (default rule). Per-thread comment query
`_THREAD_COMMENTS_QUERY` (now `merge.py:905`) with `_review_threads`' paging rule (base
`:617-683`): cursor already followed or a next page with no cursor → unknown → refuse (leg c).
Comment nodes read `body` and `author { __typename login }` as `_THREADS_QUERY` does (base
`:559`). Our reply = ends with exactly ` (addressed in <40-hex>)` AND author login == the
`gh` viewer (`_VIEWER_QUERY`, read once per call before the first thread, `_viewer` now
`:1007`). Found → `replied:<sha>`, nothing posted (leg b); recorded but absent → posted again
(leg b, second half). Anyone neither a listed bot (`remark_round._is_bot`, base `:257`) nor
our reply → stop naming PR, thread, login, never the text (legs g, v). Mutations through
`gh api graphql --hostname <host>` (`_ask` / `_graphql`, now `:936`, `:976`); a call fails on
non-zero exit OR GraphQL `errors` (leg h) — I also require the answer to show the change
(comment id / `isResolved: true`), stricter, fail-closed. Each status is written
(`remark_round._write`) before the next call; a failed write stops with a line naming the
file (leg k). Gone / already resolved → `resolved-elsewhere` (leg i). Held / declined →
`declined` (leg e). No-change round → nothing posted on any thread.

**D — ending the round** (`_round_end` now `merge.py:1377`, `_merged_holds` `:1334`). After
`gh pr merge` exits 0 under either `merge_requires` (now `:1837-1843`): poll `pr_state` through
`merge._sleep` for what is left of `merge_wait_secs`; MERGED at a head holding the commit →
`ended` entry `{round, head, date}` written, record kept, `merge_pending` cleared. Different
shas → `git fetch <base_remote> refs/pull/<n>/head` in the target checkout, both objects must
exist, then `merge-base --is-ancestor`; fetch failure / missing object → no proof, the line
names what is missing (leg w). Still OPEN → `merge_requested {round, head, date}`, non-zero,
ready-mark kept (leg l). Re-run with `merge_requested` + every addressed thread resolved →
`_round_replies` returns "queued" and only D's wait runs: no second `gh pr merge`, no rollup,
no `_undo_ready` (leg l). MERGED at a head lacking the commit → non-zero, both shas named
(leg m, both `merge_requires` values). `remark_round.ended` (now `:161`) beside an unchanged
`live` (base `:132-135`); `round_entry` (now `:172`) reads `ended` / `merge_requested` for the
current round only. `line` / `ENDS` reworded (now `:262`, `:133`); an ended round's line names
the merged head.

Reader split, as D lists it. Treat-as-over: `merge._merge_one`, `merged.is_merged` /
`merged_into`, `flow._runnable` (base `flow.py:832`), `flow._merge_way_out` (base `:1657`), the
wave loop's round hold (base `:3517`: ended → added to `published`, no hold, no line), the
terminal-skip hold (base `:4003`, now decided after the run by `round_holds`, now
`flow.py:4305`, so a round the pick-up ends in this run is not held). The pre-wave cap line
(base `:1831`) is gone as a separate print: the shared path asks `open_round`, which returns
that same `exhausted` line (and has the ended guard), so keeping both would print it twice.
Keep-live readers unchanged: publish (`_publish_round` step 3 already returns 0 and prints the
line for a done round — leg x checks an ended one), `open_round` (now refuses an ended
record, `remark_round.py` in `open_round`), revert, cleanup, drift, sign-off, the
publish-failure lines, the terminal hint, worktree, builder_notice / head_check.

**E — what the PR holds.** `_publish_round` records `patch_sha256[<round>]` = sha256 of the
bytes it read, in the same write as `pushed`, on the push path (base `publish.py:904-912`, now
`:913-916`) and the no-change path (base `:722-735`, now `:722-741`); the by-hand line after a
failed write now lists it too. `merged.marked_for_merge` (now `merged.py:291`) is the one rule:
no round record → `merge_eligible` + `marked_for_this_patch` (base `:274-281`, unchanged);
round record → `merge_eligible` + current round's publish done + today's `patch.diff` sha256 ==
recorded hash (a missing `patch.diff` read as an empty delta, exactly as the round publish
reads it — otherwise a round with no `patch.diff` could never be picked up and its way out,
`pdca publish`, does nothing). Used by `takes` (base `flow.py:1765-1776`), `_merge_way_out`
(base `:1695`) and the pick-up. No code reads `iteration-v*/` (leg n spies on Path reads and
subprocess args).

**F — the unfinished-wave record.** `merge.PENDING = "merge_pending"` (now `merge.py:175`).
`merge_wave` (base `:161-183`, now `:187`) writes the marker + pending mark into every member
it will attempt with `mark` true before the first `_merge_one` (`_mark_pending`, now `:226`,
same preconditions `_merge_one` has before its own marker). Cleared by `_clear_pending` (now
`:257`) when `is_merged` reads MERGED, when D ends a round, and by the pick-up for a MERGED PR
with no round. Pick-up in `flow._merge_prereqs` (base `:1703-1847`, now `:1843`), before wave
0: every finished named id (`_finished_named`, base `:1428-1438`) is claimed first (exactly as
`refusal()`); unclaimable → not judged, dependents and partners held, line names the other run
(leg y); then pending + OPEN + marked (E) → taken; pending + MERGED + round not ended → taken
(D); pending + MERGED + no round → mark cleared; CLOSED / not marked / unreadable → kept, held,
each with the brief's way out (leg y, CLOSED). DISCONTINUED pending ids: one line, mark left,
exit code untouched. Held pick-ups → `holds[id] = "pending"` (exit 3), their dependents held
through `merge_notes`, their `Conflicts with` partners through a new `_runnable` parameter
`pending_partners` (now `flow.py:690`, used at `:3710`). `flow_ids` (base `:4033-4034`) now
enters `_drive_and_act` with an empty drive set when a skipped id carries the pending mark
(leg r).

**G — one merge path.** `flow._merge_in_rounds` (now `flow.py:1766`) with `_round_step`
(`:1732`, the only caller of `open_round`: open → `_drive_wave` → `publish.publish` → merge
again) and `_RoundRun` (`:1717`, allowance, pool left, spent, pushed). Wave boundary (base
`:3565-3620`, now `:3860-3890`): calls it in place of `merge_wave` + `open_round` + the
post-push stop; it goes through `merge.merge_wave` (so F's pre-mark happens), loops on the
stopped bundle while rounds open, then continues with the members the stop left unattempted
(leg p). The generic `wave {k} did not merge; STOPPING` stays for a refusal that opens no
round; a round that does not reach the PR keeps the old "stopped on X's remark round" line.
Pre-wave: `_merge_prereqs` hands it prerequisites first, then pick-ups no walk reached,
de-duplicated, with the blocker rule (base `:1807-1821`) as its `before` callback; failures
are turned into notes as they happen (`sync`), so a later bundle's blocker line can name an
earlier one's refusal (an existing test, `test_3c…`, caught my first version, which wrote
the notes only at the end). `pushed` there = round published this run, or marked for the
patch (E); `passes_left` = the pool. `remark_round.declined_open` (now `remark_round.py:413`)
adds the "declined threads still open" line when no round opens.

**H.** Pin unchanged (base `merge.py:1101`). I added one cheap check: under `"all"` the pinned
head must hold the round commit (`_round_on_head`, git only, now `merge.py:1808`) — a branch
rewritten between the replies and the pin is refused (with `_refuse`, ready-mark undone)
instead of being merged after we told the reviewer "addressed in <sha>". D still proves the
merged head under both values.

**Round 2 on a pushed round's head.** `remark_round._not_only_pushed_here` (base `:391-442`)
compared the PR head with the local branch the first publish cut; after round 1 pushed R the
head is R, so round 2 (legs f, o) was always refused. It now takes `round_commits[-1]` as the
last commit the harness pushed when there is one (as iteration v3 did). Without this G's
"repeat while `open_round` lets a new round open" cannot happen.

## Decisions a reviewer may question

1. **The pending mark of a bundle with no round is cleared lazily.** F says the mark is
   cleared once the PR reads MERGED; for a round bundle D reads it. For a plain bundle the
   only way to "read MERGED" right after `gh pr merge` is one more `gh pr view`, which breaks
   `test_merge.py::test_merge_requires_required_call_log_is_unchanged` (an exact call log)
   — and clearing on `gh pr merge`'s exit code would be the inference the invariant forbids.
   So the key stays until `_merge_one`'s `is_merged` or a later pick-up reads the PR merged;
   the pick-up then only clears it (no merge, no hold). Cost: a stale `merge_pending: true` on
   a merged plain PR until a later run names it. The brief's "not COMPLETE … its wave merge
   clears the mark" cell is therefore satisfied on the next read, not at the merge itself.
2. **C validates every addressed thread before the first mutation.** The brief says a
   person's comment means "no call on that thread"; I read every addressed thread (and the
   viewer) first and stop before any mutation on the PR if any of them has a person's
   comment, an unknown read, or an unknown status. Rationale: AGENTS.md "validate everything
   before the first write", and the PR is not merged this run either way. Records: `declined`
   / `resolved-elsewhere` are written only after validation passes.
3. **Pick-up claims every finished named id, not only pending ones.** "Claims each bundle
   before it reads it" — a pending mark can only be known by reading. So an unclaimable
   finished id holds its dependents/partners and ends the run held even if it might not be
   pending (fail closed). In practice the CLI already claims every named id up front and
   refuses the run if one is held (`flow_ids` docstring), so this only bites in the window
   after the terminal skip releases a claim.
4. **MERGED + live round pick-up is taken without the marker check.** D needs only the round
   commit (from the records) and the host's report. Requiring E there would leave a merged
   round stuck behind a way out (`pdca publish`) that cannot help.
5. **Leg (q) reading.** G keeps the generic STOP at the wave boundary for a refusal that
   opens no round, so in the first run S's refusal stops wave 0 and Q is not built. "Q (no
   edge to S) builds, the run exits non-zero naming S" is then the re-run, where S's pick-up
   is refused again and holds only its own dependents/partners (decision 1 of the brief). The
   test checks both runs, then the run after the thread is resolved.
6. `ended` / `merge_requested` dates use `datetime.date.today()` inside merge.py; `today`
   is not plumbed into `_merge_one` (it has many callers).
7. `reply_problems` (T4) still reads `_this_round` (open threads only), as the brief requires;
   so after the merge step records threads, `pdca contribcheck` no longer re-checks their
   replies. T4 at Check / sign-off (before the merge step) is unchanged.

## Existing tests I changed, and why (all are behaviour the brief replaces)

- `test_merge_remark_round_open.py`: the pinned `ENDS` / no-change line texts (brief:
  Supersedes `remark_round.py:107-113`, `:213-214`); test_k now runs `contribcheck` at the
  round's sign-off (while threads are open) instead of after the merge step recorded them;
  test_m checks the `pushed` record instead of the old post-publish stop line (that line is
  gone because the merge step now goes on).
- `test_merge_remark_round_publish.py`: its `gh` stub now fails the `viewer` read (the merge
  step after the round's publish belongs to the new test) so nothing is posted there; the
  criterion and test_g assert the reply step's refusal line instead of the removed "stopped
  on P's remark round" line after a successful publish; test_f asserts the declined statuses;
  test_h's "no merge marker" subtest reads publish.json as the round's publish left it (the
  wave merge after it now marks a PR this run pushed, as any wave merge does).

## Verification (project runners, real output kept in the worktree `.cache/`)

- C4 (`engine/scripts/run-verify.sh`, PDCA_BUNDLE = this bundle): green 61 + 17 + 25 OK; red
  leg (production hunks reverted, tests kept) FAILED 4 / 3 / 28 → `PDCA-EVIDENCE: C4 PASS`.
  All 25 methods of the new file fail on the red leg, each on an assertion about the change:
  no reply posted (criterion, a, e, f, g), base `_merge_one` refusing the live round with no
  host read (b–d, h–k, s, u, v, j), no `merge_pending` on disk (q, r, y), no second round (n,
  o, p), no `merge_requested` (l), no post-round `gh pr merge` (m, w), no `ended` (x).
- Full offline driver suite with the change: 3079 tests OK before adding the new file
  (baseline on `3abc3af`: 3079 OK). T3 (`engine/scripts/run-suite.sh`, both roots) with the
  final patch: see the end of this file.
- C5 (`run-prod-path.py`): "1 added driver-suite test(s) import the production package".
- Target docs checkers (`lint_docs.py`, `render_site.py --check`, `.github/docs-check`
  unittests): OK. No formatter or pre-commit hook is configured in the target (no
  `.pre-commit-config.yaml`, no hooksPath); lines kept within the files' 100-column style.

## Self-refutation (forced)

- **(a) Genuine red?** Yes. The C4 script reverted only the production hunks (`git apply -R
  --exclude=tests/* --exclude=template/tests/*`) and re-ran the three changed test files: the
  new file ran 25 tests and failed 28 (with subtests); every method failed, each on its leg's
  own assertion (listed above), none on import (the file imports only modules, no new
  symbol; `merge_pending` etc. are string literals in the test).
- **(b) Production path?** Yes. The criterion and resume legs run `flow.flow_ids` with the real
  driver, real lane worktrees, the real first publish and the real round publish
  (`publish._publish_round`, real git pushes to a bare origin), the real `merge._merge_one`
  / `merge_wave`, `merged`, `remark_round`; the reply-step legs call `merge.merge_wave` on a
  world such a run left. Only the model leaves (builder, reviewer, sign-off, publisher text)
  and the `gh` host are stubbed. C5 agrees.
- **(c) Fixture includes the fault?** Yes. Each leg puts the fault in the stub host or the
  records, not around it: a resolve that exits non-zero with `errors`, a reply answered with
  `errors` and exit 0, a comment page with `hasNextPage` and no cursor, a person's comment in
  T1, our suffix by another login, a thread resolved on the host, a CLOSED PR, a merge queue
  (exit 0, PR stays OPEN past a non-zero `merge_wait_secs`), gh's already-merged path at the
  pre-round head (with `refs/pull/50/head` really pushed to origin from the `human` clone), a
  real squash merge that deletes `fix/50` on origin with and without that ref (main moved
  first, so the merged head is a real `gh pr update-branch` merge commit and D must fetch), a
  failing record write after the reply (patched `remark_round._write`), a second real
  `drive_claim.Run` holding S's claim, and `round_commits` edited to disagree with `pushed`.

## Not done / for the human

- The `gh` GraphQL shapes (mutation input names `pullRequestReviewThreadId` / `threadId`,
  `viewer { login }`, `node(id:)` on a `PullRequestReviewThread`, NOT_FOUND for a deleted
  thread, `refs/pull/<n>/head` after a squash) are GitHub's documented ones but are only
  exercised against the stub here, as the brief's `External dependencies: none` says. A live
  run on the sandbox repo would be the end-to-end check.
- The brief's Supersedes asks for tracker comments on #923 and #839 recording the rulings
  "before publish". I posted nothing (no network writes from Do).
- Size: production +1379/−202 lines (flow 416/127, merge 738/14, merged 53/15, publish 14/3,
  remark_round 158/43), docs +101/−34, new test 1039 lines, existing tests +48/−18.

## Final runs (on the final tree)

- T3 `engine/scripts/run-suite.sh`: `PDCA-EVIDENCE: root suite OK, driver suite OK` — root 52
  tests OK, driver 3104 tests OK (skipped=2). After it, the only edit was moving one
  101-column assertion string in `test_merge_remark_round_publish.py` into a constant
  (`REFUSED`); that suite was re-run alone (17 OK) and again inside C4.
- C4 `engine/scripts/run-verify.sh` on the final `patch.diff`: green 61 / 17 / 25 OK, red
  FAILED 4 / 3 / 28, `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- `patch.diff` applies cleanly to `3abc3af` (`git apply --cached --check` on a scratch index).

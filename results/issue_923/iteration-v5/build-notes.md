# Build notes — issue 923 (iteration 5): reply on, resolve and merge a published remark round

Base: `pdca-integration/main-r779a4b382b38` @ `3abc3af` (the wave fold of #921 + #922), in the
worktree `$PDCA_WORKTREE`. Base citations are `path:line` on `3abc3af`; "now" citations are
`path:line` in the patched tree. All paths under `template/src/pdca_harness/` unless shown.

Input read: `brief.md` only, plus `iteration-v4/patch.diff` and v4's test file, which the brief's
"Prior attempts" section allows Do to start from (`merge._round_replies` / `_thread_state` /
`_round_end`, the per-round hash in `publish._publish_round`, `remark_round.ended`). Nothing of
v4's pick-up was carried over: no `merge_pending`, no `_mark_pending` in `merge_wave`, no
`flow._finished_named`-driven pick-up, no `picks_up` branch in `flow_ids`, no `"pending"` hold
(a grep of the diff for `merge_pending|PENDING|picks_up|_picked_up|round_patch_hash|
marked_for_this_round` finds only two untouched context lines about the check rollup's
`pending` bucket).

## What changed, by design item

**A — where the reply step runs** (`merge._merge_one`, base `merge.py:862`, now `:1567`).
- The live-round refusal (base `merge.py:879-884`) now refuses only a round whose current
  publish is not done (`pushed_entry` None or unreadable), now `merge.py:1588-1596`, in a dry
  run too, as before.
- The no-fix return (base `:886-887`) applies only to a bundle with no round record
  (`rr is None`), now `:1597-1599`.
- Dry run: `_round_plan` (now `merge.py:1464`) prints the reply step's plan just before the
  unchanged `merge --dry-run` line (now `:1636-1639`). A bundle with no round prints exactly the
  old line (leg s checks S's output equals it).
- The reply step runs after the `is_merged` skip and the marker write, before
  `expected_checks_error` / `_target_base` / `gh pr ready` (now `:1669-1679`).
- `merged.is_merged` / `merged_into` (base `merged.py:71-75`, `:115-118`): a round that has not
  ended is "not merged"; a bundle with a round record, ended or not, never reads `patch.diff` as
  a no-fix (now `merged.py:75-80`, `:121-125`).
- `flow._merge_prereqs`' `takes` (base `flow.py:1765-1776`, now `flow.py:1940-1955`): E's
  marker rule, no `has_patch` test for a round bundle, and a not-ended round is taken while its
  PR reads MERGED too.

**B — before any mutation** (`_round_replies`, now `merge.py:1084`).
- Order: round commit from `remark_round.pushed_entry` only, and `publish.json`'s
  `round_commits[-1]` must name it (`_round_commit`, now `merge.py:1052`; the refusal names both
  values and says to record the commit by hand). Then a host in `pr_url` (as `_review_threads`,
  base `merge.py:638-640`). Then one `gh pr view --json state,headRefOid,baseRefName`
  (`merged._pr_view`, base `merged.py:232`).
- MERGED → a stdout line, then D's proof only, on that same read (`first=`): no
  `expected_checks_error`, no `_target_base`, no `gh pr ready`, no rollup, no `gh pr merge`
  (leg ab asserts no `ready` / `edit` / `merge` call).
- CLOSED / unreadable / no host → refusal through `_next`, nothing posted.
- Head check: `_round_on_head` (now `merge.py:1030`), as `_base_read` fetches (`_fetch`,
  `_have`, `_contains`, base `merge.py:377-420`).
- One deviation in form, not in effect: the brief says "read the PR head (`merge._pr_head`)".
  I take state, head and base from one `gh pr view` instead of a second call. `_pr_head` (base
  `merge.py:335`) asks for `headRefOid,baseRefName` only, so it cannot give the state; one read
  avoids a race between two reads of the same PR.

**C — reply, resolve, de-duplicate.**
- `remark_round.reply_threads` (now `remark_round.py:201`): every thread of the current round,
  any status, sorted by id. `_this_round` is unchanged (base `remark_round.py:856-862`).
- `_thread_state` (now `merge.py:962`): a new per-thread query (`_THREAD_COMMENTS_QUERY`), every
  comment page under `_review_threads`' rule (base `merge.py:674-679`: a cursor already followed,
  or a next page with no cursor, is unknown). It tells "ours" FIRST: the exact suffix
  ` (addressed in <sha>)`, `_bare(login)` equal to `_bare(viewer)`, and the same `__typename`.
  Only then the bot filter (`_is_bot`, base `remark_round.py:257-261`). A comment carrying our
  suffix that is not ours is a person's, even from a listed bot.
- `_viewer` (now `merge.py:949`): `viewer { login __typename }`. A login whose `_bare` is "" is
  treated as unreadable, so "" can never match a deleted author.
- All threads are judged (statuses, verdicts, host reads) before any mutation, so a person's
  comment or an unknown status in any thread stops the PR with nothing posted on any thread.
- Per thread, the host decides:
  - gone, or resolved without our reply → `resolved-elsewhere`, no call;
  - our reply, resolved → `resolved:<sha>`, no call (the v4 audit note: not `resolved-elsewhere`);
  - our reply, open → record `replied:<sha>` if needed, then resolve;
  - no reply → post, record `replied:<sha>`, resolve, record `resolved:<sha>`.
  A record saying `replied:<sha>` with no reply on the host is first written back to `open`, so
  a re-post that then fails leaves it `open` (decision 9).
- A mutation fails on non-zero exit, GraphQL `errors`, or an answer that does not show the
  effect (no comment id / `isResolved` not true). The last one is stricter than the brief; it
  fails closed, and the re-run's de-duplication covers a reply that was in fact posted.
- I read the viewer once per bundle merge attempt, not once per host for the whole run. Caching
  it across bundles saves one `gh api` call per extra round bundle in a wave; a module-level
  cache would outlive the run inside one process (the tests, `flow_batch` callers). Not worth it.

**D — when a round ends** (`_round_end`, now `merge.py:1349`; `_merged_holds`, now `:1306`).
- Read loop: while OPEN and budget left, `_sleep(5)` and read again; then, after a requested
  merge, always one more read a poll interval later (leg r: `merge_wait_secs` used up by the
  rollup's confirm read, MERGED only on the second read → ended, no `merge_requested`).
- Right base: `baseRefName` equals `publish._resolve_target(d)` base AND
  `merged.counts_into(pub, repo, base)` (base `merged.py:139`).
- Head: equal shas need no fetch; otherwise `git fetch <base_remote> refs/pull/<n>/head` in the
  target checkout, `cat-file -e` of both objects (the line names the missing one), then
  `merge-base --is-ancestor`.
- `ended` = `{round, head, base, date}`. `merge_requested` = `{round, head, date}`, written only
  if the key is absent. A failed write of it names the file, the error and the manual step.
- Re-run with a `merge_requested` key: wait only, whatever the entry holds. An entry that is not
  one for the current round is named on stderr with "remove it if it is stale"; threads not
  finished are named; no reply step, no second `gh pr merge`, no rollup, never `_undo_ready`.
  CLOSED → B's refusal with "reopen the PR, or remove the entry".
- `NOT_ENDED = 2` (now `merge.py:173`): `_merge_one`'s return when the merge went through, or was
  found, but the end is not proven. It is non-zero, so every caller still stops or holds. The
  one merge path reads it to skip `open_round`.
  - Rejected alternative: let `open_round` run after a D outcome. It finds no remarks file and
    returns `exhausted()` (base `remark_round.py:528-532`), so a queued merge at the cap would
    print "remark rounds exhausted …", which is false for a merge that went through.
  - Rejected alternative: decide by whether `merge-remarks.json` exists. That also drops the cap
    line after a reply-step refusal, which `test_merge_remark_round_publish.test_g` pins through
    `_rounds_exhausted()`.
  - Cost of the return code: 1 constant, 2 `== merge.NOT_ENDED` tests in `flow._merge_rounds`.
    No other caller of `merge_wave` / `_merge_one` exists in `src/` (checked by grep).
- `remark_round.ended()` / `end_entry()` (now `remark_round.py:166`, `:177`). `live()` is
  unchanged. Readers that treat an ended round as over:
  - `_merge_one`;
  - `merged.is_merged` / `merged_into`;
  - `flow._runnable` (now `flow.py:837`);
  - `flow._merge_way_out` (now `flow.py:1672`);
  - `open_round` (opens nothing on an ended record, now `remark_round.py:639`; this also covers
    the pre-wave cap line, which now comes only through `open_round`);
  - the wave loop's round hold (no hold, no line);
  - the end-of-run `"round"` holds (now `flow.py:3887`);
  - `flow_ids`' terminal skip (`round_holds()`, now `flow.py:4210`, checked after the drive, so
    a round the pre-wave step ends in this run is not held).
  Every other reader (`publish.py:170`, `revert.py:41`, `cleanup.py:320`, `drift.py:94`,
  `cli.py:1581/1592`, `flow.py:499/669/2181`, `worktree.py`, `gates.py:389/583`) is untouched.
- `flow._merge_way_out` (now `flow.py:1648-1720`): publish not done → the round's line, as
  before. Publish done → the function's own checks in their order, with `marked_for_merge` in
  place of `marked_for_this_patch`. A `pr_state` of None for a round → "its PR's state could not
  be read; re-run". The round's line only when nothing applies.
- `flow._runnable` routes the way-out for a not-ended round through `merge_notes` /
  `_merge_way_out` in a publishing merge-mode run (now `flow.py:837-848`). Without this, leg y's
  second part cannot hold: base `flow.py:832-837` always took the round's line and never reached
  `_merge_way_out`. Dry runs and `--no-publish` keep the round's line and make no `gh` call.
- `line()` / `ENDS` (now `remark_round.py:136`, `:269`): the round ends by itself after a
  verified merge; an ended round's line names the base and the merged head; a queued one says so.

**E — what the PR holds.**
- `publish._publish_round` writes `patch_sha256[<round>]` = sha256 of the snapshot, in the same
  write as `pushed`, on both the push path and the no-change path (now `publish.py:726-738`,
  `:915`). The hand-repair line lists it (`:901`). The push path's `merge_eligible_patch` move is
  unchanged (base `publish.py:910-912`).
- `merged.marked_for_merge` (now `merged.py:291`) is the one rule. A missing `patch.diff` hashes
  as empty, as the round publish reads it (base `publish.py:713-716`). No `iteration-v*/` read
  (leg n's second test spies on `Path.read_*` / `open` and on every git argv).

**F — one merge path** (`flow._RoundRun` / `_round_step` / `_merge_rounds`, now
`flow.py:1724-1866`).
- Wave boundary (base `flow.py:3565-3620` replaced, now `:3765-3792`): rounds draw on
  `budget - spent`, `pushed` is the run's set (a round publish that returns 0 adds to it),
  `merge_wave`'s mark rule is kept, and after a merged round the members it left unattempted
  go on (`todo[todo.index(p):]`). A refusal that opens no round, a queued merge and an unproven
  merge all print the old `wave {k} did not merge; STOPPING` line.
  - For a round that did not reach its PR, the one line now reads `flow: wave {k} did not merge;
    STOPPING — later waves not run. It stopped on {name}'s remark round — {outcome}. Not merged
    (never attempted): …`. Starting with the generic text satisfies leg y; keeping
    "stopped on {name}'s remark round" keeps the #922 suites' `_stop_line()` checks working.
- Pre-wave (now `flow.py:3560-3576`, `_merge_prereqs` loop `:2008-2031`): one `_RoundRun` with
  `left = allowance` for every prerequisite the walk takes, never added to `spent` (decision 3).
  Leg o shows Q still driven with `max_passes = 1` after a pre-wave round. Notes per outcome
  (`error` / `round` / `unproven` / malformed settings / gates).
- `open_round`'s `pushed` there is `marked_for_merge`. A round that did not reach its PR prints
  `flow: <name> — <outcome>.`.
- The `"round"` hold: added when a round is opened or met live (wave loop, `_merge_rounds` in
  both modes); filtered by `ended()` at the end of the run.
- `remark_round.declined_open` (now `remark_round.py:422`) prints one line listing declined
  threads still open when no round opens.
- Needed for round 2 at all (legs f-second, n, o): `open_round`'s head check
  `_not_only_pushed_here` (base `remark_round.py:391-442`) compares the PR head with the local
  branch the FIRST publish cut. After round 1 pushes R1 from a throwaway worktree, that branch is
  still C1, so `rev-list R1 ^C1 ^origin/main` lists R1 as "a commit this run did not push" and
  round 2 is refused. It now takes `round_commits[-1]` (only when a round record already exists)
  as the commit the run pushed (`last_round`, now `remark_round.py:500`, caller `:697-703`). A
  record out of step with the PR still refuses (R_n then shows as an extra commit). This is the
  smallest change that lets "a new review-bot thread with round budget left opens a new round"
  hold; the trigger's other conditions are untouched.

**G**: the pin is unchanged. I added one check before `gh pr merge` under `"all"`: the pinned
head must still contain the round commit (now `merge.py:1837-1843`). The repo was already
fetched by `_base_read`, so this costs one `merge-base` and no fetch. Without it, a branch
rewritten between B and the rollup would merge after we posted "addressed in <sha>" replies,
and only D would notice, after the fact.

## Existing tests changed (they pinned behaviour this brief supersedes)

- `test_merge_remark_round_publish.py`:
  - its stub host answers `viewer` with HTTP 401, so a published round's merge step stops at its
    first read with nothing posted;
  - new `REFUSED` / `_reply_stop()`, used by the criterion and `test_g`'s later run (`test_g`
    keeps its `_rounds_exhausted()` check);
  - `test_f` (no-change) now asserts both threads `declined` plus the STOPPING line, instead of
    the removed no-change stop line;
  - `test_h`'s "no merge marker" case reads `publish.json` as the round's publish left it,
    because the merge step afterwards marks the PR, as any wave's merge does.
- `test_merge_remark_round_open.py`:
  - `ENDS` / `NO_CHANGE` constants carry the new text;
  - `test_k` stops at the round's sign-off, so T4 still checks the replies while the threads are
    `open` (after the merge step they are `declined` and `reply_problems` reads `open` ones only;
    `_this_round` stays as the brief says);
  - `test_m` asserts `pushed == {"1": "no-change"}` instead of the old stop text. Its
    cleanup/revert checks use the updated `NO_CHANGE`.

## Docs

`docs/07-crosscutting.md` (base `:1210-1221`, `:1229-1235`, plus the `pushed` sentence at
`:1204-1207`), `docs/09-configuration-reference.md:59`, and the `remark_rounds` comment in
`template/pdca.toml.jinja:219-222`, which said replying, resolving and merging are "still yours".
The `lint_docs.py` checker passes.

## Refuting my own test

- **(a) Genuine red? Yes.** I ran the project's C4 gate
  (`PDCA_BUNDLE=… PDCA_WORKTREE=… engine/scripts/run-verify.sh`). It reverts every non-test hunk
  with `git apply -R --exclude=tests/* --exclude=template/tests/*` and reruns the three test
  modules the patch touches.
  - Green leg: 61 + 17 + 35 tests OK.
  - Red leg: `test_merge_remark_round_resolve` FAILED (failures=42, errors=1; subtests counted
    one by one). Every one of the 35 methods is in the FAIL/ERROR list.
  - The one ERROR was `test_q` (`KeyError` on `merged_at`, because pre-fix the second merge
    never happens). I added an assertion before that line, so it now fails on an assertion. The
    rest fail on assertions about posted mutations, merge calls, `ended`, statuses or stop lines.
  - The re-run legs (a-second, l-second, n-second, o, aa ×3, ab, y-second) start from
    `_published()`. That first run is the same before and after the fix (its reply step stops at
    the viewer read, so nothing is posted; pre-fix it stops at #922's line). The hash and
    statuses are then set by hand, so their red is the pre-wave step refusing P as a live round
    (`merge.py:879-884` on the base), seen as "no merge / no `ended` / Q not built".
  - Gate verdict: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **(b) Production path? Yes.** Every test drives the production code:
  - `flow.flow_ids` with the real driver, real worktrees, real `publish.publish` (first publish
    and `_publish_round`), real `merge._merge_one` / `_round_replies` / `_round_end`;
  - or `merge.merge_wave` directly for the reply-step legs, which the brief allows;
  - real git against a bare `origin`.
  Only `gh` (via `subprocess.run`) and the model leaves (builder, reviewer, sign-off, publisher
  texts) are stubbed. The stub host keeps PR state, head and base, threads with every comment,
  both mutations, the viewer, the rollup and `gh pr merge`; merges really land on `origin` from
  the `human` clone, and `refs/pull/<n>/head` is really pushed there.
- **(c) Fixture includes the fault? Yes.** Each leg injects its fault into that host or record:
  - a failing resolve (a), GraphQL `errors` with exit 0 (h), a page with `hasNextPage` and no
    cursor (c);
  - a person's comment (g), our suffix by a User and by a listed Bot (v), Bot viewer
    `svc[bot]` against author `svc`, and the viewer listed as a review bot (z);
  - a head without the round commit (d), records that disagree (u), CLOSED (j, aa);
  - a queue (l), the already-merged path at the pinned head under both `merge_requires` (m), a
    merge into `release` (q), a late MERGED read (r), a squash with the branch deleted, with and
    without `refs/pull/<n>/head` (w);
  - a failing record write after the reply (k) and of `merge_requested` (aa), an unreadable
    `merge_requested` (aa), a malformed `expected_checks` (ab).
  The criterion runs under the `"bot-review"` rule with T2 really unresolved at the second
  merge (`at_merge[(P, 2)] == {"T1": True, "T2": False}`). Leg f runs under `"conversations"`.

## Other runs

- Full offline suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s tests`,
  under `timeout`), final tree: `Ran 3114 tests … OK (skipped=2)`. That includes the 35 new
  tests and every suite brief item (t) names.
- Root template suite (`python3 -m tests.run_root_suite`, the instance venv with copier):
  `Ran 52 tests … OK`, "52 executed, 0 skipped", so the `pdca.toml.jinja` comment edit renders
  and survives `copier update`.
- `docs/publishing/tools/lint_docs.py`: OK.
- No formatter or pre-commit hook is configured in the target (no ruff, black or pre-commit
  config; `CONTRIBUTING.md` asks for DCO sign-off and green suites). Added lines stay within the
  file's existing maximum line length (merge.py 98 against 97 before, the others unchanged), and
  an AST check finds no unused imports.

## Notes for sign-off

- Size: the patch is about 209 KB (131 KB code and docs, 78 KB tests), above `patch_kb = 125`,
  so the size backstop will raise a §6 item. Decision (2) ("still one slice, no further split")
  is the human ruling on that.
- The cleanup row for an ended round reads "live remark round — remark round N … ended …; no
  action while it is live". The prefix is today's text; the brief says to keep the "no action"
  row with the ended line, so I did not reword it.
- Opening round N+1 writes a fresh record (base `remark_round.py:609-616`), so `pushed` holds
  only the current round's entry; `round_commits` keeps the history. That is #922's behaviour,
  untouched; my tests assert the current entry only.
- Decision 8: a live merge-queue trial is a manual step before merge mode with rounds is
  switched on for real. It is not a gate for this PR, and the offline fixture is the criterion.

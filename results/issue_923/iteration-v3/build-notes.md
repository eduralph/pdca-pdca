# Build notes — issue #923, iteration 3 (merge mode: answer a remark round's threads, then merge)

Target: eduralph/pdca-harness @ main, built on the integration tip `3abc3af` (main + #921 +
#922, the wave fold `Depends on: 921, 922` gives this bundle). "Base" line numbers are on
`3abc3af`; "new" line numbers are on the patched tree.

This iteration starts from iteration 2's patch (`iteration-v2/patch.diff`) and fixes the four
problems the human's sign-off sent back. Items 5 and 6 of that sign-off settled spec questions;
they needed no code change, and the code already matches them (below).

## 1. Queued merge (C5): `gh pr merge` exiting 0 is not proof of a merge

The cause, in iteration 2: after `gh pr merge` exited 0, `_merge_one` ended the round straight
away under `merge_requires = "all"` (no read of the PR at all). Two things then let Q build:

- In the same run, P is in the batch, and `_runnable` judges an in-batch prerequisite by
  COMPLETE alone (base `flow.py:831`, `:849-852`), so `merge_wave` returning 0 was the only
  gate on wave 1.
- In a later run, `merged.merged_into` / `is_merged` treat an empty `patch.diff` as a
  close/no-fix and answer "merged" without reading the PR (base `merged.py:117`, `:74`). A
  round that changed nothing has an empty `patch.diff`, so once its round was marked ended, Q
  was released whatever the PR read.

The fix:

- `_merged_round` (new `merge.py:1153`) now runs after every exit-0 merge of a round PR, in both
  `merge_requires` modes (new `merge.py:1572`). It reads the PR (`merged.pr_state`). While the PR
  reads OPEN it reads it again through `_sleep`, for whatever is left of `merge_wait_secs`; that
  covers a host that is slow to show the merge. The round ends (`_end_round`) only once the PR
  reads MERGED. Under `"required"`, where nothing pinned the head, the merged head must also
  contain the round commit, as before. Otherwise `_merge_one` returns 1 with one line ("`gh pr
  merge` exited 0 for … but its remark round does not end — it reads OPEN, not MERGED (a merge
  queue holds it …)"). The round stays open, so `blocking` keeps holding Q, `held_round` keeps
  the "round" hold (exit 3), and `merge_wave` stops, so no later wave is built. The ready-mark
  is not undone: a queued PR must stay ready for the queue.
- `merged.is_merged` and `merged_into` no longer take the empty-patch shortcut for a bundle with
  a round record (new `merged.py:81`, `:128`). An ended round's PR is read like any other PR, so a
  dependent waits for the PR itself to read MERGED. `_merge_one`'s own no-fix return uses the
  same test (new `merge.py:1296`), so an ended no-change round goes on to `is_merged`, which
  reads the PR.

Every place that writes `ended` now has a MERGED read just before it: the reply step's MERGED
path (unchanged) and `_merged_round`.

Tests: `test_q_a_merge_the_host_only_queued_neither_ends_the_round_nor_builds_q` (new
`test_merge_remark_round_resolve.py:901`), with four subtests:

- **no change:** the reviewer's own repro. An empty round delta and a `gh pr merge` that exits 0
  and leaves the PR OPEN: no `ended`, Q not built, hold `{'50': 'round'}`, exit non-zero. The
  queue then merges it, and the re-run's merge before wave 0 ends the round and builds Q (exit 0).
- **a round commit:** the same, with a round that pushed a commit.
- **the queue merges it while the merge step reads it again:** `merge_wait_secs = 30`, one OPEN
  read and then MERGED. The round ends in the same run.
- **an end mark written by hand while the PR still reads OPEN:** Q is held with "not merged".
  This pins the `merged.py` part.

The stub host gained a merge queue (`queue` / `queued` / `_land`).

## 2. Deferred sibling (T5): the re-run must pick S's open PR back up

The cause: a re-run skips every finished id as terminal (base `flow.py:3997`). The merge before
wave 0 (`_merge_prereqs`, base `flow.py:1703`) only reaches prerequisites of the bundles the run
drives. S is not one of Q's prerequisites, so after S's remarks stopped run 1, run 2 skipped S,
built Q and exited 0. S's PR was never merged by any run, and its round could never open. So the
brief's "a second PR in the wave with its own round waits for the next run" (brief line 14) was
false.

The fix:

- **`_picked_up`** (new `flow.py:1639`) picks out the finished named ids (`_finished_named`,
  base `flow.py:1428`) whose merge an earlier run's wave left unfinished and that the merge
  before wave 0 did not take (`_merge_prereqs` now reports what it took through an optional
  `took` collector, new `flow.py:1752`, `:1876`). A bundle is picked when:
  - its PR is marked (`merge_eligible`) for the patch it last received, and
  - either its last merge attempt stopped on that PR's review remarks
    (`remark_round.stopped_on_remarks`, new `remark_round.py:385`), or its round is published
    and not over (`merged.marked_for_this_round`), and
  - its PR reads OPEN, or MERGED for a round. A state that cannot be read is picked too, so the
    merge step refuses it by name (fail closed).

  Each candidate is claimed before its PR is read, as `_merge_prereqs` claims what it reaches. A
  refused claim stops the run before wave 0 with a line. The claims are released after the step.
- **`merge_rounds`** (new `flow.py:3477`) is the wave's merge-and-round loop, moved out of the
  wave body (base `flow.py:3567-3620`) into a nested helper, so the pick-up and every wave run
  the same code: `merge_wave`, `open_round`, driving the round, its publish, merging again. The
  wave now calls it at new `flow.py:3763`. The only parameters are what the stop lines name and
  which members count as "pushed".
- **The pick-up step** (new `flow.py:3572-3588`) runs after `_merge_prereqs` in a publishing,
  non-dry merge-mode run. It prints "flow: before wave 0, merging issue_55 again: …" and runs
  `merge_rounds(picked, …)`. If that does not merge, no wave of the run is built (the wave loop
  iterates `[]`), as no later wave is after a wave's stop.
- **Opening S's round in the re-run:** a picked bundle counts as "pushed" for `open_round`. Its
  #839 marker hash equals its current `patch.diff`, so its PR holds the patch accepted for it,
  which is what the `pushed` guard exists to show. `_merge_prereqs` relies on the same marker to
  merge a prerequisite in a later run. The head check (`_not_only_pushed_here`) still runs
  against the local branch the earlier publish cut.
- **Results:** `flow_ids` now reports each skipped id's state as the run leaves it (new
  `flow.py:4204`), since a picked bundle may have gone through a round.
- **Run 1's sibling line** now says what happens next: "… no remark round opens for it in this
  run (one per wave per run, and this wave's was issue_50's). A re-run of the same ids takes its
  merge up again before wave 0." (new `flow.py:3511`)

Tests: `test_f3_the_rerun_takes_the_sibling_s_merge_up_before_wave_0` (new
`test_merge_remark_round_resolve.py:657`), with two subtests:

- **a review bot's thread:** run 1 as f2. Run 2 picks S up, S's round opens, its commit is
  pushed, T5 gets one reply naming the round commit and one resolve, S merges pinned to a head
  holding that commit (before Q's build), Q builds, exit 0, no holds.
- **a person's thread:** run 2 picks S up, its merge stops on remarks, the "held for the human"
  line names T5, then "STOPPING — no wave run". Q is not built, exit non-zero.

This also applies with remark rounds off: a plain #838 stop on a sibling's remarks is retried by
the re-run, which stops before wave 0 if it is still blocked. Before, the re-run built the later
waves and nothing ever merged that PR. The docs say so (#838 paragraph, new
`docs/07-crosscutting.md:1133-1137`). All 3101 tests of the offline suite stay green, so no
existing test pins the old skip.

## 3. No-change round marker hash

`merged.round_patch_hash` (new `merged.py:295`) is now the one definition of "the patch a round's
PR last received": `patch_hash(d)` for a round that pushed a commit, and the hash of the last
archive's `patch.diff` for a round that changed nothing. `marked_for_this_round` (new
`merged.py:320`) reads it, and `_merge_one`'s #839 marker block writes it for a round bundle (new
`merge.py:1354-1357`; base `merge.py:941` wrote `patch_hash(d)`, the hash of the round's empty
delta). The writer and the reader can't drift apart.

Test: `test_r_a_no_change_round_the_merge_step_marked_is_taken_up_by_the_rerun` (new `:964`).
It sets up a no-change round whose PR lost its marker before the wave's second merge, as the
#922 publish test at `test_merge_remark_round_publish.py:839` does, with T1/T2 declined and
still blocking.

- Run 1: the marker hash equals the sha256 of `iteration-v1/patch.diff`; "remark rounds
  exhausted"; not merged.
- A person resolves both threads. Run 2's merge before wave 0 takes P and merges it, the round
  ends, Q builds, exit 0.

## 4. Docs (T2): "remark rounds exhausted" on a retry of an unpublished round

The docs promised that line for "a later run that meets a live round not yet published". The
code says it in one such path only: the round is driven and accepted in one of the later run's
own waves, and that wave's merge refuses it (`open_round` → `exhausted`, pinned by #922's
`test_merge_remark_round_publish.py:745-757`). A round accepted before the run starts (the
reviewer's repro: publish failed at cap 1, then re-run) is terminal. It is skipped, nothing
merges it, and its dependents are held with the round's line ("`pdca publish <id>` pushes it").

I changed the docs to say exactly that (new `docs/07-crosscutting.md:1262-1268`), not the code:
that run merges nothing for the round, and the step the human needs is `pdca publish <id>`,
which the line already gives. I also rewrote the rest of the paragraph for items 1 and 2: the
queued merge (new `:1239-1247`) and the re-run pick-up (new `:1252-1258`).

## 5 and 6 (settled by the human): no code change

- **5 (C1):** a failed reply leaves the thread `open` (no per-comment `pushed` status). Already
  so: legs (b) and (h) assert `open`.
- **6:** no pause before the merge. Already so: the reply step, the resolve and the merge run in
  the same run, after the round's sign-off.

## Other follow-ups from iteration 2's advisory code review

- `flow._still_open` moved to `remark_round.still_open` (new `remark_round.py:393`). It is built
  on `_remarks`, so it also checks that the remarks file is for this PR, and `flow.py` no longer
  calls private `remark_round` helpers (`json` import dropped). New test
  `test_f4_with_rounds_left_and_no_new_thread_the_stop_lists_what_is_still_open` (new `:712`)
  pins the brief's "one line listing the declined and ignored threads still open". Iteration 2
  had no test for it.
- Leg (c) now also covers a later comment page whose `gh` call fails and a cursor that repeats
  (the two paths the review said no test reached): `next-page-fails` and `repeated-cursor`.
- The "`required` returns 1 for a merge the host is slow to show" note is covered by the
  bounded re-read in item 1.

## Ruled out

- **Opening S's round in the same run.** Iteration 1 did this, and Check rejected it (T5). The
  brief says one PR's round per wave per run (line 14).
- **Adding the picked-up bundles to `wave_list` as an extra wave instead of moving the loop into
  `merge_rounds`.** The wave body would need guards to skip, for COMPLETE bundles:
  `_point_at_integration`, `_drive_wave` (which would charge a pass for a no-op), the publish
  pre-pass (it would redraft S's texts), `_adopt_split_children`, and `accepted` / `wave_of`.
  That is six conditionals woven through about 230 lines of wave body, against one helper that
  both callers use. Moving the loop costs the flow.py diff about 100 moved lines (251 added / 89
  removed now, against 149 / 34 in iteration 2).
- **Only "stop with a named line" for S, no round.** `open_round`'s `pushed=False` refusal
  would say "this run pushed no branch for S, so its PR does not hold the patch accepted here".
  For a marked S that is false. And every later re-run would stop the same way, with S's round
  never reachable.
- **Picking up every marked open sibling (red CI, conflicts, …), not only remark stops and
  published rounds.** That changes #839's re-run behaviour well beyond this issue. A remarks
  stop is where something new (a round) can happen in the re-run.
- **Gating the pick-up on `remark_rounds > 0`.** The skipped-S defect is the same with rounds
  off, and the gate would be a special case to explain. The #838 paragraph now documents the
  rounds-off behaviour.
- **Applying the MERGED check to every PR, not only round PRs.** For a non-round PR, a later
  run's dependents are protected by `merged_into` reading the PR. Changing what exit 0 means
  for every merge is outside this issue.
- **Making the code print "remark rounds exhausted" for a round accepted before the run.** See
  item 4.

## Not done (said so, for the human)

- **A re-run naming only finished ids drives nothing.** `flow_ids` returns before
  `_drive_and_act` (new `flow.py:4186-4189`, comment added), so nothing is picked up in that
  case. Naming a bundle still to drive does it. This also covers iteration 2's
  "`flow_ids([P])` alone" gap.
- **An unmarked sibling is not picked up.** A sibling the wave's merge never attempted (it
  stopped on an earlier member, e.g. leg (a)'s failed resolve) has no #839 marker, and an
  unmarked PR is the human's.
- **The pass pool has no extra allowance for the pick-up's round.** The round draws from the
  run's pool like an in-wave round. With `max_passes = 1` and a single wave, the round can use
  the whole pool and leave Q's wave "budget spent" (named, exit non-zero).
- **Carried over from iteration 2:** `pdca cleanup` / `revert` still treat an ended round as a
  round bundle (they ask `live()`). `_review_threads` and `change_requests` still ignore
  GraphQL `errors` (pre-existing).

## Size

`patch.diff` is 163,491 bytes (iteration 2: 130,573). By file, added / removed:

| file | lines |
|---|---|
| `flow.py` | +251 / −89 |
| `merge.py` | +473 / −15 |
| `merged.py` | +55 / −11 |
| `remark_round.py` | +144 / −42 |
| docs | +71 / −19 |
| test module | +1005 |

The human overrode the size limit ("keep it one slice"). `sizing.json` names the seam if it is
split later: the reply step in `merge.py` on one side, the flow continuation in `flow.py` on the
other.

## Tests and runs

`template/tests/test_merge_remark_round_resolve.py` has 22 cases (24 subtests). The new ones
are f3, f4, q and r, plus two more paging modes in c. They use real git (`StackFoldGit`) and the
real flow, driver, worktrees, publish (first and round) and merge step. Builder, reviewer,
sign-off and publisher leaves are stubbed; the publisher is in `command` mode. `gh` is a stub
host with per-PR threads and comments, NOT_FOUND for a thread it no longer has, both mutations
recorded, a `gh pr merge` that really merges into origin's `main` and checks
`--match-head-commit`, and now an optional merge queue. The test imports only modules.

Runner: the offline runner `docs/INTEGRATION.md` §3 names (`cd template && PYTHONPATH=src
python3 -m unittest …`), under `timeout`, plus the instance's gate scripts.

- **C4** (`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh`, on the final
  `patch.diff`):
  - green leg: `test_merge_remark_round_open` 61 OK, `test_merge_remark_round_publish` 17 OK,
    `test_merge_remark_round_resolve` 22 OK;
  - red leg (production hunks reverted): the resolve module fails all 22 cases (32 failures
    with subtests), and the open / publish modules fail 1 and 3. No import failure.
  - `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Afterwards the worktree diff
    matched `patch.diff` byte for byte (`cmp`).
- **T3** (`./engine/scripts/run-suite.sh`): root suite `Ran 52 tests … OK`, offline driver suite
  `Ran 3101 tests … OK (skipped=2)`. That run started before three late edits: the `_merged_round`
  message text, docstrings, and the f4 case. After them I re-ran every `test_flow_*`,
  `test_merge*`, `test_merged`, `test_wave*`, `test_cleanup*`, `test_revert*` and
  `test_publish*` module: `Ran 979 tests … OK`.
- **T2** (`./engine/scripts/run-docs-check.sh`): lint clean, 70 pages rendered, link audit clean.
- **Commit-readiness:** the target has no formatter, linter or pre-commit config and no
  installed git hooks (only `*.sample`). CI is DCO, docs-check, docs-immutability and
  render-check, and `docs/07-crosscutting.md` has no frontmatter, so docs-immutability does not
  apply. `git diff --check` is clean, and no added line is over 100 columns. DCO is publish's
  `commit -s`.

## Self-refutation

**(a) Genuine red? Yes, two ways.**

- **Against the base:** the C4 red leg above. All 22 cases fail on assertions.
- **Against iteration 2's code.** This is the stronger check, because the four items are defects
  in iteration 2's code, not in the base. I put my tree in a temporary commit, swapped the
  production files for base + iteration 2's production hunks (tests kept), ran the module, then
  restored the commit and reset back (the worktree matched `patch.diff` afterwards). 5 failures,
  each on the assertion for its own item:
  - f3, both subtests: "before wave 0, merging issue_55 again" is absent, and the output shows
    S skipped and Q built.
  - q, no change and round commit: the "not MERGED" line is absent, and in both Q's Do ran in
    run 1 (the in-batch path of item 1), which is the reviewer's C5 repro.
  - r: the marker was `e3b0c442…`, the sha256 of an empty file, against
    `6362f95f…`, the archived attempt's.
- **The end-mark subtest of q:** with only the `merged_into` shortcut put back as in iteration 2,
  it fails because Q was built while P's PR read OPEN.

**(b) Production path? Yes.** The tests drive `flow.flow_ids` (and `merge.merge_wave` for the
dry-run check), and through it the real `_merge_prereqs`, `_picked_up`, `merge_rounds`,
`_merge_one`, the reply step, `_merged_round`, `open_round`, `_publish_round` and every git
operation. Replaced: `subprocess.run` for `gh` only (git runs for real), the four model leaves,
and `merge._sleep`. Legs (k) and (m) also wrap `remark_round._write` to fail one write.
`publish.publish` is wrapped only to run a hook after the real publish returns.

**(c) Fixture includes the fault? Yes.** Each fault is injected on the host the production code
talks to:

- **q:** a merge queue, `gh pr merge` exiting 0 while the PR stays OPEN; one subtest also has a
  real OPEN-then-MERGED sequence.
- **q, end-mark subtest:** a hand-written `ended` on a PR still OPEN.
- **f3:** S's own blocking thread, by a listed bot in one subtest and a person in the other,
  left open across runs.
- **r:** the #839 marker dropped from `publish.json` after the round's publish, and declined
  threads that still block.
- **f4:** a declined thread and a person's thread, both blocking.
- **c:** a failing later page and a repeated cursor.
- **Unchanged from iteration 2:** the other legs' faults (branch rewrites, deleted replies,
  NOT_FOUND threads, failed resolves and record writes, CLOSED / hand-merged PRs).

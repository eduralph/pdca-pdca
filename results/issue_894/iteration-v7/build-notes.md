# Build notes — issue 894 (stack-refresh-strict-line-level-work-guard), iteration 7

Target: eduralph/pdca-harness @ main, built on the wave's folded base
`pdca-integration/main-r779a4b382b38` at `8268424` (child-1 #893 folded on `43b112c`), in
`$PDCA_WORKTREE=/home/eddie/pdca/pdca-harness.pdca-wt-l0`. Line numbers are on that tree with
this patch applied.

This attempt starts from iteration 6's patch (`iteration-v6/patch.diff`, applied unchanged)
and fixes the two items round 6's sign-off named. The optional item is answered by making the
docstring true instead (reason and cost in §3). Two more things came out of probing:

- My first version of fix 1 dropped the refresh for any folded work the base lacks. A probe
  showed that this also refused a harmless case that round 6 kept (a branch rewritten after a
  fold), so the shipped rule is narrower (§1), and a test pins that.
- One more silent-loss case that rounds 1-6 already had: a cherry-pick reverted in repeated
  text (§4). It is documented as a known limit, not fixed, and needs a decision from you.

## 1. Folded work that may be a record-less bundle's now drops the refresh

The defect: `_owner_tips` (`integrate.py:2296-2298`) skips an owner with no publish record
before it records a PR for it, and round 6's `_squashed` asked only unnamed owners that are in
`prs`. With W's record gone, nobody was asked about W's commits (folded work main lacks), so
the count ran, and in repeated text it passes main's own `c` for W's. I re-ran the reviewer's
history as a scratch probe (`.cache/scratch-894/probe/probe_folded_content.py`): on round 6's
code, no warning and E built on `b b b b c b a z` (W's `c` gone); on this patch, one warning and
E built on `b b b c b c a z`.

What changed (`template/src/pdca_harness/integrate.py`):

- `_squashed` (`:2464-2503`). Folded work at a judged path (protected commits no owner has as
  its own and the base lacks, `:2491`) now puts every owner with a PR on record at stake for
  those paths (`:2492-2493`), not only the unnamed ones: the work may be any bundle's whose
  branch no longer holds it, and if that bundle's PR was squash- or rebase-merged, no count can
  be trusted there. The paths come back as a third list, `folded`, only while a bundle of the
  run has a patch but no publish record (`:2503`, new `_unrecorded`, `:2506-2512`): the work
  may be that bundle's, and with no record there is no PR to ask. A bundle with no patch was
  never folded, so the bundles still to be built in the run don't count.
- `_lines_lost` (`:2309`) returns `(lost, squashed, unread, folded)`; `folded` stops the count
  as the other two do (`:2395-2397`).
- `_refresh_line` (`:1878`, `:1888`) adds the new `_folded_note` (`:2644-2664`). It names each
  file "(folded work)" and the bundle with no record, says why it cannot be told whether the
  base squash-merged that work, keeps the line, and gives two ways out: restore that bundle's
  publish record and branch, then re-run (its PR is then asked); or, if the base has that work
  as you want it, delete the line on origin once the run ends, then re-run.

The real warning (`test_vi_a_squash_merged_bundle_with_no_record_left_is_folded_work_that_drops_it`):

> integrate: refresh dropped — pdca-integration/main-r7c9b67534df1 is not brought up to date
> with origin/main before its bundles: merging it changes dup.txt (folded work): work a fold
> put on pdca-integration/main-r7c9b67534df1 that origin/main lacks and no bundle on record has
> as its own, and issue_W has no publish record, so whether origin/main squash- or
> rebase-merged that work, and so whether it survives the merge, cannot be told; the line keeps
> that work: restore the publish record and branch of issue_W, then re-run: the run can then
> ask its PR; if origin/main has that work as you want it, delete
> pdca-integration/main-r7c9b67534df1 on origin once this run ends, then re-run: the re-run
> starts the line from origin/main, with that work as origin/main has it. This fold continues
> it from its tip on origin without origin/main.

The test then follows the first way out: W's record comes back and the host answers, and
re-run 3 gives the squash refusal naming W's PR (SQUASH_STEP), not "folded work". So the step
leads to the right diagnosis.

Why narrower than "any folded work drops it". My first version did that. A probe
(`.cache/scratch-894/probe/probe_rewritten_after_d.py`) built D on the line, then force-pushed
W's branch (same change, new commit, PR open), then had main edit beside W's line. The line
still holds W's old commit, which D's branch holds too, so the carry goes on; no bundle has
that commit as its own any more, so it is folded work. Round 6 kept that refresh (nothing is
lost); my first version dropped it, with a step that did not fit (W's record and branch both
exist), on every re-run. With the shipped rule, every owner on record is asked, none was
squash-merged, no bundle lacks a record, so the count judges it and keeps it. Pinned by
`test_vi_folded_work_of_a_branch_rewritten_after_a_fold_is_still_counted` (`:627`).

Where this refuses more than round 6: when the line has folded work the base lacks at a file
the merge changes, (a) a bundle of the run with a patch but no publish record drops the
refresh as folded work; (b) every owner on record is asked, so a host that fails for any of
them drops it with the host step (round 6 asked only owners whose commits it could not read).
Folded work only exists in abnormal states: a lost record, a branch deleted or rewritten after
a fold.

## 2. "Cannot tell" now says why

- `_squash_read` (`:2515-2543`) returns `(merge commit, why)`. `why` is `"read"` when the PR
  state read failed (`:2528`) or the merge-commit read failed (`:2538`); `"head"` for a MERGED
  PR with an empty `headRefOid` (`:2533`); `"merge"` for a MERGED PR whose head the base lacks
  and whose `mergeCommit.oid` is empty (`:2541`). `_squash_merged` and its callers
  (`flow.py:1018`, `:1437`, `_gone_branch`) are untouched.
- `_unread_note` (`:2605-2641`) words each cause. For `"read"` the text and step are round 6's,
  unchanged (its tests pass as they were). For `"head"` / `"merge"`: "the host says issue_W's PR
  <url> merged but gives no head commit / merge commit for it[, and origin/main lacks the head
  it merged], so whether origin/main squash- or rebase-merged it cannot be told", and the step
  "if origin/main squash- or rebase-merged issue_W's PR, <SQUASH_STEP, plus DROP_PREREQ for a
  record that never counts>; if it merged elsewhere, re-run once origin/main has the head it
  merged". It no longer says `gh pr view` failed, nor asks for `gh auth status`.
- `_squash_step` (`:2590-2602`) is the step `_squash_note` built inline, moved out so both notes
  give the same text. `_pr_of` (`:2585`) names a PR the way both notes did. `_squash_note`'s
  text is unchanged (its tests pass as they were).

Why "re-run once origin/main has the head it merged" ends the refusal: an owner is at stake
only while some of its own commits at a judged path are commits the base lacks. Once the base
has the head, it has those commits, and the count against the base's tip judges them
(`_short_on_base`).

The real warning (`test_vi_a_merged_pr_the_host_gives_no_merge_commit_for_is_not_a_failed_read`):

> integrate: refresh dropped — pdca-integration/main-r2b6926a4cf56 is not brought up to date
> with origin/main before its bundles: the host says issue_W's PR https://example.test/pr/W
> merged but gives no merge commit for it, and origin/main lacks the head it merged, so whether
> origin/main squash- or rebase-merged it cannot be told, and merging it changes shared.txt
> (issue_W), so whether that work on pdca-integration/main-r2b6926a4cf56 survives the merge
> cannot be told; the line keeps that work: if origin/main squash- or rebase-merged issue_W's
> PR, stack mode needs merge commits: update each branch built on issue_W from origin/main
> (GitHub's "Update branch") or rebuild it from origin/main, then re-issue without issue_W; if
> it merged elsewhere, re-run once origin/main has the head it merged. This fold continues it
> from its tip on origin without origin/main.

## 3. Optional item (lazy PR-state read): not done; the docstring now says when the host is read

The reviewer read the PR state as used only by `_squashed`. It is also how `_owner_tips` gets
each owner's merged head (`:2300-2301`), which leg (x) needs: W's branch is readable (h2), and
only the merged head (h1) says the line's W commits are W's. So a lazy read has to be two-phase:

```diff
-    tips, prs = _owner_tips(wt, owners)
+    tips = _published_tips(wt, owners)                 # no host read
     own = _own_by_bundle(wt, tips, since, skip)
     mine = set().union(*(commits for _n, commits in own))
+    if ((line_work | rest) & changes.keys()) - mine:   # a merged head may say whose
+        tips, prs = _owner_tips(wt, owners)
+        own = _own_by_bundle(wt, tips, since, skip)
+        mine = set().union(*(commits for _n, commits in own))
```

plus `_published_tips` (about 8 lines), a lazy `pr_state` read for an owner at stake in
`_squashed` (about 6 lines) and a test counting `gh pr view` calls (about 15 lines): about 30
lines. I did not do it because it is not "no change in behaviour". `_own_by_bundle` takes from a
bundle's commits those of any bundle whose tip one of its tips holds (`:2151-2154`), so adding a
merged head as a tip can move a commit from one bundle's set to another's, or out of every
set. When phase 1 attributes everything, phase 2 never runs, and those histories would be
judged differently than today. The saving is one `gh pr view` per owner on record, per refresh
whose merge changes a file a commit of the line changed. Instead, `_lines_lost`'s docstring
(`:2343-2348`) now says exactly when the host is read.

## 4. Found this round, not fixed: a cherry-pick reverted in repeated text (decision for you)

While checking the folded-work fix I asked what else can give the base a copy of a bundle's
lines as commits of its own. A cherry-pick can. Scratch probe
`.cache/scratch-894/probe/probe_copy_open.py`: W puts a second `c` in `dup.txt`, X changes the
last line; main gets W's change as a commit of its own while W's PR stays OPEN; re-run 1 keeps
its refresh (the merge changes nothing); main reverts that commit and adds a `b` on top; re-run
2: no warning, and E is built on `b b b b c b a z` (W's `c` gone). The host truthfully says
W's PR is open, so `_squash_read` says "not squash-merged", the count decides, and blame of the
merge gives main's old `c` to W, as in the squash case. Rounds 1-6 have this too; the squash
refusal (iteration 4) catches only the squash/rebase merge the host reports.

I documented it as a known limit (`docs/07-crosscutting.md:1065-1069`) so the docs do not claim
more than the code does. Your iteration-4 sign-off said the only accepted loss stays the
reverted removal, so this is your call. The options I see:

- (a) Patch-id check (my recommendation, as a follow-up or a re-plan). A base commit above the
  cut with the same `git patch-id --stable` as a protected commit the base lacks, or as an
  owner's whole change, means the base has that work as its own: refuse as for a squash. Catches
  clean cherry-picks, single-commit squashes, rebase merges and identical copies; misses a hand
  copy that differs. About 30-40 lines (a byte-preserving `git log -p | git patch-id` read for
  base commits above the cut that changed a judged path, and for each owner at stake, with the
  pinned diff settings), a new warning, two tests, a docs sentence.
- (b) Position-based: work out what the merge removed from its own 3-way alignment (merge base
  to each side) and refuse when a removed line is a protected one. It has to mirror the diff
  git's merge uses, or it misjudges repeated text, which is the same alignment problem the
  count has. I would not do this.
- (c) Text-based: refuse when the base removed, since the merge base, a line of its own above
  the cut with the text of a protected line the base lacks. Simple, but it refuses the base's
  own reverts of common lines (blank lines, braces) in a bundle's file, and that refusal sticks
  (the merge base does not move while refused). That goes against goal (b), so not this.
- (d) Accept it as documented now.

## Tests (`template/tests/test_flow_continued_line_refresh_guard.py`)

New, each driving `flow._drive_and_act` on real git with `gh` stubbed:

| test | what it pins | child-1 code | round-6 code | first (broad) version | this patch |
|---|---|---|---|---|---|
| `:587 test_vi_a_squash_merged_bundle_with_no_record_left_is_folded_work_that_drops_it` | the reviewer's combined history: W squash-merged, a kept refresh, revert + `b` on top, W's publish record gone and the host failing for W: one "folded work" warning naming W as the bundle with no record, both `c`s on the line E is built on; then the step followed (record back, host answers): the squash step | fail (0 warnings) | fail (0 warnings; W's `c` lost) | fail (wording: names no bundle) | pass |
| `:627 test_vi_folded_work_of_a_branch_rewritten_after_a_fold_is_still_counted` | W's branch force-pushed after D was built on the line; main edits beside W's line: kept, no warning | pass | pass | fail (dropped as folded work) | pass |
| `:648 test_vi_a_merged_pr_the_host_gives_no_merge_commit_for_is_not_a_failed_read` | `mergeCommit: null` for a MERGED PR whose head main lacks: the warning says so, gives the squash step / re-run step, never "failed" or `gh auth status`; no `gh` read failed; W's line kept | fail (0 warnings) | fail (says `gh pr view` failed) | pass | pass |
| `:663 test_vi_a_merged_pr_the_host_gives_no_head_for_is_not_a_failed_read` | MERGED with `headRefOid: ""` (W's branch deleted, no head on record): the same for the head | fail (0 warnings) | fail (says `gh pr view` failed) | pass | pass |

Helper `_incomplete` (`:181-197`); constants `THRICE` (`:72`), `EX` (`:76`), `ED` (`:77`). The
module docstring (`:24-29`) states the new rules. The two empty-field cases use the stub's own
output: it already returns `"mergeCommit": null` when no merge commit is set, and
`headRefOid: ""` when the branch is gone with no head recorded. The no-head test drives E with
`Depends on: X` only: with no head the carry cannot take W, and holds what needs it (a flow
rule, not this change).

## Evidence

- **C4 runner** (`engine/scripts/run-verify.sh` from the instance root, `PDCA_BUNDLE` and
  `PDCA_WORKTREE` set, under `timeout`), on the final `patch.diff`:
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green: child-1 module 34 OK,
  guard module 37 OK. Red (production hunks reverted, so child-1's code): child-1 module
  `failures=3` (the three child-1 tests this child changes, as in rounds 1-6); guard module
  `failures=29, errors=2`. The 3 new red tests are among the 29, each failing on an assertion
  (`0 != 1` warnings). The 6 guard tests green on child-1's code are the no-change pins: (v) ×2,
  (viii) ×2, (ix), and the new rewritten-branch test. The 2 errors are the (vii-a)/(vii-b)
  `UnicodeDecodeError`s the brief predicts. No `_FailedTest`. Afterwards the worktree's diff is
  byte-identical to `patch.diff`. Log: `.cache/scratch-894/c4-verify-r7-final.log`.
- **Against round 6's code** (a copy of its package in `.cache/scratch-894/v6pkg`,
  `pdca_harness.integrate.__file__` printed to confirm it loads, run under `timeout` with the
  runner's command shape): `Ran 37 tests — FAILED (failures=3)`: exactly the 3 new red tests;
  the other 34 pass. Log: `.cache/scratch-894/v6-red-r7.log`.
- **Against my first (broad) version** (`.cache/scratch-894/r7apkg`, checked out from that
  version's patch through a temporary index): `Ran 37 — FAILED (failures=2)`: the rewritten-
  branch test (refresh dropped) and the folded test's new wording. Log:
  `.cache/scratch-894/r7a-broad-run.log`.
- **T3** (`engine/scripts/run-suite.sh`, default `TMPDIR`) on the narrowed rule (the final
  code and tests; only the docs re-wrap of `:1052-1069` came after): root suite
  `Ran 52 tests — OK`, driver suite `Ran 3018 tests — OK` (round 6: 3014; +4 new tests),
  `PDCA-EVIDENCE: root suite OK, driver suite OK`. Final tree (after the docs re-wrap): root
  `Ran 52 tests — OK`, driver `Ran 3018 tests — OK`, the same evidence line. Two earlier runs on the
  broad version: root `Ran 52 — OK`, driver `Ran 3017 — OK` both times. Logs:
  `.cache/scratch-894/t3-suite-r7-final2.log` (narrowed rule), `t3-suite-r7-final3.log`
  (final tree), `t3-suite-r7a.log` and `t3-suite-r7-final.log` (broad version).
- **Docs** (`engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit
  clean` (70 pages). The target's other CI docs steps, run directly: `docs_links: 629 relative
  links in 76 Markdown files, 0 broken`; `adr_index: 14 ADRs, 0 problems`; checker tests
  `Ran 6 — OK`.
- **Production-import scanner** (`run-prod-path.py`, `PDCA_PROD_PACKAGE=pdca_harness`): "1
  added driver-suite test(s) import the production package".
- `git diff --check` clean (the new file included, checked through a temporary index); the
  patch applies cleanly to `8268424`; Python lines ≤ 100 (the files' own maximum); added docs
  lines ≤ 80.

## Refute-your-own-test

- **(a) Genuine red?** Yes. With the production hunks reverted (C4's red leg, child-1's code)
  each of the 3 new red tests fails on an assertion: the refresh is kept with no warning.
  Against round 6's code exactly these 3 fail: the folded-work test gets no warning (and the
  probe shows W's `c` gone from the line E is built on); the two empty-field tests get
  "`gh pr view` failed" and the `gh auth status` step. The fourth new test is a no-change pin
  (green on child-1 and round 6) and is red on my first, broad version, so it binds the
  narrowing.
- **(b) Production path?** Yes. The tests go through `flow._drive_and_act` → `integrate.fold`
  → `_refresh_line` → `_lines_lost` → `_owner_tips` / `_squashed` / `_unrecorded` /
  `_squash_read`, and the notes `_unread_note` / `_folded_note` / `_squash_note`, on real git.
  Only `gh`, the build and sign-off leaves and the PR-branch publish are stubbed (child-1's
  harness). The test imports only modules.
- **(c) Fixture includes the fault?** Yes. W's `publish.json` is really deleted (and restored
  for the follow-the-step part), the `gh` stub really fails every read for W (`gh_ok["W"] = 0`),
  the squash is a real commit on main, the revert a real `git revert`, the `b` a real commit,
  the rewritten branch a real force-push. `mergeCommit: null` is the stub's real JSON for a
  MERGED PR with no merge commit set, and `headRefOid: ""` comes from really deleting W's branch
  on origin with no head recorded.

## Considered and not done (with the cost)

- **Dropping the refresh for any folded work the base lacks** (my first version, 3 lines
  shorter: no `_unrecorded`, no asking every owner on record). Not kept: it refuses the
  rewritten-branch case above on every re-run, with a step that does not fit (§1).
- **Proving folded work survived instead of refusing** (the reviewer's "or establish its
  survival independently"). The candidate: does the merge base hold, above the cut, a line of
  the base's own with the same text as a folded line? Without the merge's own alignment that
  is either too weak (misses a copy the base moved) or, with "and the base removed it" added,
  refuses the base's own reverts of common lines, as in §4 (c).
- **The lazy PR-state read**: §3.
- **A general copy check**: §4.

## Residual risks

1. §4: a cherry-pick (or any copy of a bundle's change that the base takes as its own commit
   while the bundle's PR is open), later reverted, in repeated text, is still a silent loss.
2. Folded work the base lacks now costs the refresh, when the merge changes its file, while a
   bundle of the run has a patch but no publish record, and also while the host fails for any
   owner on record (§1). That includes a bundle that has a patch.diff but was never published
   (it failed sign-off, say): with folded work present, it counts as a bundle the run cannot
   ask about. The warning names it.
3. A host that says a PR merged but gives no head or merge commit, permanently, keeps the
   refresh refused until the user follows the squash step or the base gets the head. I don't
   know if GitHub ever does this for a PR merged through its UI; the stub does it on purpose.
4. Carried from round 6: fail-closed costs refreshes on a host outage when an open-PR bundle's
   file changes; position pairing in repeated text trusts two `git blame` pairings (too much
   refused, never work lost, if they disagree); the squash refusal over-refuses an edit beside
   a squash-merged bundle's lines by design; a follow-up commit of a bundle rewriting its own
   earlier line, merged with a merge commit, drops one run's refresh; a kept refresh can bring a
   non-UTF-8 name onto the line, which the in-run path check (`_keep_merge` → `_undone_paths` →
   `_changed`, kept strict by the brief) then raises on (docs limits); `_undone_paths`'
   `unread` argument (child-1) has no caller.

NEEDS-HUMAN brief defect (unchanged from rounds 4-6): (vii-a) re-run 2 and (vii-b) cannot be met end to end under the brief's own scope — `_keep_merge` → `_undone_paths` → `_changed` (which the brief says must NOT change) raises `UnicodeDecodeError` first; the (vii-a) test drives the second refresh as the carry's own fold and (vii-b) builds the earlier line by hand, each saying why.

## Docs (`docs/07-crosscutting.md`)

- `:1015`: an edit beside a bundle's lines is free "unless your base squash- or rebase-merged
  that bundle's PR, or the run cannot tell whether it did" (was "cannot read").
- `:1049-1062` (limits): the refusal while the run cannot tell whether the base squash-merged
  the work, with its three causes and steps: `gh pr view` fails (for the bundle's PR, or, for
  folded work, for any PR on record); the host gives a merged PR without a head or merge
  commit; a bundle with a patch but no publish record may be whose the folded work is.
- `:1063-1065` (limits): round 6's reverted-removal limit, re-wrapped only.
- `:1065-1069` (limits): the cherry-pick case of §4.
- Only lines this patch already adds were re-wrapped.

## Carried from rounds 1-6 (unchanged by this round)

Line-level judgement by blame of both tips; protected = commits a fold merged from a branch
plus owners' own commits from the base's side; removals by the path test; the squash refusal;
the put-back position check (`_short_on_base`, `_kept_from`); byte-preserving reads (`_raw`,
`_raw_changed`, `_changes`, `_shown`); gitlinks as one line; pinned diff and blame settings;
the trailing `--` on `_cut_point` and `_own_commits`; child-1 test changes in
`template/tests/test_flow_continued_line_refresh.py` (27/26 lines: the base-added-then-deleted
case expects no warning; two step texts follow the brief's (iv) step; the failed-check case
fails `_cut_point` instead of `_undone_paths`).

## Commit-readiness and housekeeping

- The target sets up no formatter, linter config or commit hook: no `.pre-commit-config.yaml`,
  `pyproject.toml`, `setup.cfg` or `tox.ini` at the root, `core.hooksPath` unset, only sample
  hooks (re-checked this round). CI checks DCO, docs lint/render/links/ADR index, docs
  immutability (only ADRs, proposals and specs; this file is none) and the root render.
  CONTRIBUTING.md asks for a `Signed-off-by` on the publish commit.
- `patch.diff` is `git diff HEAD` of the worktree (the new test file added intent-to-add, then
  un-added), against `8268424`; it applies cleanly there (checked through a temporary index).
  `git apply --numstat`: docs 72/23, integrate.py 560/42, child-1 test 27/26, new test 949/0.
  Code added to integrate.py is about 36 KB (round 6: about 30 KB). The bundle's copy of the
  test file matches the worktree's.
- Scratch work is under the worktree's git-ignored `.cache/scratch-894/`: the round-6 and
  first-version package copies, the probe scripts, temporary index files, and logs. Safe to
  remove.

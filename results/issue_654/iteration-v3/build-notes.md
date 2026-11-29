# Build notes — issue 654, iteration 3: refresh a continued line onto the current base

Target: `eduralph/pdca-harness @ main`, base commit `d68ff41` (the worktree's HEAD). `origin/main`
moved to `7e0bb97` during the build. Those commits are docs-site and CI work and touch none of the
patch's existing files. All `path:line` below are in the patched worktree. The brief's own line
numbers have drifted, so I found the code by symbol.

I started from the iteration 2 patch. I read its patch, notes and review files in `iteration-v2/`,
because the brief's carry-forward names them. I read `deferred-findings.json` only so I would not
contradict it, and did not act on it.

## The carry-forward findings

| Finding | Fix | Test (`template/tests/test_flow_continued_line_refresh.py`) |
| --- | --- | --- |
| C5: an earlier bundle's conflict hid what the refresh cost, so D went from built to held | `fold` compares real outcomes: `integrate.py:752`, message at `:1818`. The old `_refresh_cost` trial is gone | `:410`, and `:435` for keeping the refresh |
| Refresh silently removes work whose commits reached the base through a merged stack PR | `_undone_paths(whole_line=True)` judges from where the line's chain left the base's: `:1911`, `:2085` | `:820`, `:833`, `:846`, `:860`, and `:880` for no false alarm |
| Refresh loses a bundle main merged and reverted, because git counts it as merged | `_reverted_on_base`: `:1782`, called at `:1749` | `:896`, `:919`, `:940`, `:958`, `:972`, `:1116`, and `:989`, `:1011` for no false alarm |
| A wave fold accepted a merge it used to refuse (fast-forward, no batch) | `_landed` reads the line's own merges: `:1931`, used at `:2098` | `:1265` |
| A push refused because of the refresh held every carried bundle | `RefreshRefused` raised at `integrate.py:817`, retried at `flow.py:1393` | `:479`, `:496`, `:516`, `:531` |
| Work lost when a fast-forwarded PR's branch then moved | `_landed` again: it does not read current tips | `:783` |

Three smaller items from the same reviews, also fixed:

- The warning now prints after the "every bundle skipped" check (`integrate.py:806`, test `:551`).
- A failed read at that point now counts as "base not in the line" instead of raising (`:806`).
- The claim "a bundle's work counts however it reached the line" was false for a squash merge. The
  docstring (`:2042`) and docs (`docs/07-crosscutting.md:762-767`) are corrected, and `:1025` pins it.

## Two defects I found myself

**A revert inside a shared file (`:1080`, `:1098`).** W and X both changed `shared.txt` in different
places. Main merged W's PR and reverted it. I ran this: the refresh took the revert, printed no
warning, and W's line left the line while the run said W was carried. This is the same argument the
reviewer made about the limit below the cut point: a limit written for rare base merges, now hit on
every re-run. The brief says a merge that would remove a bundle's work is dropped, so I closed it for
the refresh. `_hunk_undone` (`integrate.py:2023`) asks whether a commit's patch applies to the merged
tree and not to the tree before it, on a temporary index, so nothing in the worktree moves. It uses one
line of context, not git's usual three. I ran both: with three lines, changes 2 or 3 lines apart still
lost W's line silently. With one, every case I tried was caught, because a clean merge always leaves at
least one unchanged line beside a change.

**A decode crash in my own first version.** `_chain_cut` read every commit subject down the whole
history, so an old commit with a non-UTF-8 subject would have stopped the carry with a traceback. It now
reads a subject only where it stops (`:1911`), and decodes with `errors="replace"` (`:1870`, `:1900`,
test `:258`).

My first test of this was hollow: `git commit` repairs bad bytes, so the fixture never had a bad subject,
and the test stayed green with strict decoding. It now builds the commit with `git hash-object`, and it goes red with strict decoding.

## What I chose, and what I ruled out

**Comparing real outcomes, instead of mending the trial.** When the passes on the refreshed line leave a
bundle out, the same passes run from the line as found. If those carry a bundle the refreshed line does
not, their result stands. If not, the fold goes back to the refreshed line (`integrate.py:752-773`). At
most three rounds, only when a bundle was skipped.

Rejected: making the old `_refresh_cost` skip conflicting predecessors, about 6 more lines:

```python
kept = []
for rev in then:
    if _trial(wt, branch, found, [*kept, rev])[0] is None:
        kept.append(rev)
```

It would still miss bundles skipped earlier on the refreshed line (they are not in `then`), `_keep_merge`
refusals and `_hold_work`. Each is a real difference between the two lines, and the reviewer asked for
"actual skip/carry outcomes". The cost is small: the old trial and restart were 37 lines, and the new
compare, `_forget` and message helper are about 40. The extra rounds repeat any `_gone_branch` message and
`gh` read, and that happens only when a bundle was skipped.

**Retrying a refused push in `flow._fold_lines`, not inside `fold`.** Inside `fold`, the passes, the
judging and the push would need a loop around them: lines `:680-816`, 136 lines re-indented, and the
all-skipped `continue` targets the outer `for`, which Python cannot name. Re-entering the target in `fold`
would deadlock on the lock a caller's `locks` stack still holds. In `_fold_lines` it is one `except`: 8 new
lines and 14 re-indented. The lock is released between the two attempts, and the fold's usual "origin's line
moved" check covers that gap.

**Asking the commits directly about a reverted branch, instead of a trial merge.** My first version merged
the branch onto the line as found and then merged the base (8 lines, 20 fewer than now). It could not judge a
branch that conflicts with the line as found. There W conflicts, so today W and D wait, but with the refresh
git counts W as merged and D builds with none of W's work. `:940` pins that. `_reverted_on_base` needs no
merge at all.

**Reading a merge's subject, which I rejected last round.** `_landed` (`:1931`) must tell the carry's merge of
the base from a merge of a branch that later landed on the base's chain by a fast-forward. The commits look the
same, so only the subject can say. This is against the module's "decided by commit, never by message" rule, so:

- It reads a subject only when the commit's position cannot settle it.
- Only an exact match of the carry's own subject (`:1738`) counts as the base's.
- Everything else counts as the line's own work, so a wrong answer refuses a refresh and never loses work.

Last round's objection was that a merge of the base made by hand would not match. It does not, and it counts as
the line's own, which is what today's check does (`:1042`). The alternative, reading current tips and PR heads,
covers a fast-forward with a moved branch but not the no-batch wave fold, because no bundle is known there.

**Keeping `whole_line` to the refresh.** Using it for every merge would make a wave fold refuse a merge it accepts
today, stopping the run. `:1299`, `:1193` and `:1207` pin that those routes are unchanged.

## Please check these at sign-off

1. **A vs B, and refreshing on every continued line,** are still the planner's reading, for you to confirm, as the brief says.
2. **A deferred finding stands.** I kept the rule that a refresh costing a bundle is dropped, now on real outcomes.
   Its cost is unchanged: batch W, Q, D, where D needs W and merged P, has no edge to Q, and main conflicts only with
   Q. The refresh is dropped, D is held by #655, and the line stays stale. The patch protects Q and pays with D.
   The other options are to apply the rule only when a driven bundle needs the lost one, or to remove it. Removing
   it means deleting about 20 lines at `integrate.py:752-773`, and Q's own dependents would then be held, which
   breaks "a dependent that builds today still builds".
3. **A successful refresh can still cause holds,** as the adversary's deferred item says. A prerequisite finished after
   a refresh can conflict with what the line took in (`:695`). A red re-gate after a refresh stays on origin and holds
   the carried ids (`:567`), and the hint it prints is the existing `open` one.
4. **The hold text differs from the brief's wording** (`flow.py:941`). The brief gives "if that merge conflicts, delete
   {branch} on origin, then re-run". Last round's carry-forward asked for the branch update and for covering every drop,
   so I followed that. The required substring is kept.
5. **The filter changes in-run folds too.** A change the line has only from the base is no longer protected in them, as
   it was not on a line started fresh. Fast-forwarded work and fold merges stay protected (`:1265`).
6. **Live GitHub was not exercised.** The tests use real git with `gh` stubbed. The stack-mode live check
   (`tools/live/stack_mode_live.py`) has to be started by a human, per `CONTRIBUTING.md`. It does not cover the re-issue
   scenario here, so a manual stale-line re-issue is worth doing too.
7. **This patch is large.** 2,058 lines added, 1,370 of them the new test file. `sizing.json` already offers two seams.
   The revert-check corrections could ship first: `:674`, `:1247` and `:1265` run with no refresh, and the push fallback
   could follow on its own. I kept them together because the carry-forward asks for them here.

## Known limits

- **A revert of part of one commit's change in a shared file is not seen.** Its patch applies whole or not at all. Docs say so.
- **A rename or deliberate delete on the base looks like a revert.** The refresh is dropped with a warning, as `_take_in_base`
  has always done. It repeats until the line is deleted. The warning hedges with "a revert?".
- **A merge of the base made by hand, or by `_take_in_base`, counts as the line's own.** A later revert of what it brought drops
  the refresh too often. This is today's reading, kept on purpose.
- **Deleting the line after a base revert builds without the reverted work,** as a fresh line does today. Docs say so
  (`docs/07-crosscutting.md:1002-1003`).
- **A bundle of the batch whose work reached the line only through the base is protected whole-file, by name.** Inside a shared
  file it also needs a tip or merged head git can read. A bundle whose branch is gone and whose head `gh` cannot read at that
  moment is not named.
- **The new check costs git calls on a re-run with a stale line.** `_reverted_on_base` makes about three git calls for each path of
  each commit of a branch that the line lacks and the base has. That is nothing for an open PR, and about 1,500 calls for 100 files
  across 5 merged commits. I estimated this and did not time it.
- **Existing, not mine:** `_git` decodes `git worktree add` output strictly, so a non-UTF-8 subject on the base's tip at that moment
  crashes a fold on today's main too. I left it, and the test's comment says so.

## Refuting my own test

**(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` reverted the production hunks and ran all three changed test files:
`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Red leg: `test_flow_continued_line_refresh` 62 ran, 47 failures and 1
error; `test_flow_merged_prereq_on_line` 12 ran, 5 failures; `test_stack_squash_merge` 119 ran, 2 failures. None is an import failure.
The error is the real `IntegrationError` from `_keep_merge` (`:674`).

The 14 cases green in both legs guard what must not change: no refresh between waves, the two wave-fold limits, a foreign commit, a
moved line, and so on. Two of them went red on last round's code (`:551`, `:1265`). Against iteration 2's production code, 19 cases fail, each on an
assertion, including every finding above.

I also broke the fix on purpose, 24 ways, through unittest with a timeout, in a scratch copy of the source of the final patch. Each is caught:

| Mutation | Caught by, for example |
| --- | --- |
| Refresh judged from the moved cut | `:820`, `:833`, `:846`, `:860`, `:1080` |
| Chain cut stops at what the base reaches | `:820`, `:833`, `:846`, `:860` |
| A commit a fold made is a meeting point | `:860` |
| `whole_line` for every merge | `:1299` |
| Wave folds look inside a file too | `:1207` |
| A reverted branch not judged | `:896`, `:919`, `:940`, `:958`, `:972`, `:1116` |
| PR head ignored, or tip too | `:972`, `:958` |
| A commit the branch took back itself counts | `:989` |
| Nothing counts as landed | `:766`, `:783`, `:1042`, `:1265` |
| Every merge counts as landed | `:611`, `:625`, `:640`, `:653`, `:1025`, `:1160` |
| A merge by hand reads as the base's | `:1042` |
| Never compare with the line as found | `:359`, `:410` |
| Any skip drops the refresh | `:393`, `:435`, `:454` |
| A refused push is the usual stop | `:479`, `:496` |
| Warn with every bundle skipped | `:551`, `:359` |
| Retry warns when nothing was carried | `:531` |
| No base-only filter | `:611`, `:625`, `:640`, `:653`, `:674`, `:1025` |
| A change inside a file not looked at | `:1080`, `:1098` |
| Three lines of context | `:1098` |
| A patch that also applies to the line counts | `:989`, `:1175` |
| Any commit's patch counts | `:1160` |
| Every bundle that touched the file is named | `:1080` |
| Strict decoding of a subject | `:258` |

Two gaps this found, both closed with a test: `:833` (a stack PR outside the fold) and `:1207` (the gone-branch route). "Wave folds look
inside a file" showed 0 caught at first, because the branch-merge route returns before that check.

**(b) Production path? Yes.** The tests drive `flow._drive_and_act` and the real `integrate.fold`, `_refresh_line`, `_undone_paths`,
`_reverted_on_base`, `_keep_merge` and `flow._fold_lines` against real git. `:674`, `:1193`, `:1207`, `:1247`, `:1265` and `:1299` call
`integrate.fold` directly, also on real git. Stubbed, as in the test the brief cites: the build and sign-off leaves,
`flow._publish_bundle` (the fixture's real-git publish), `gh`, and in the re-gate leg `gates.run_integration`. The exception is
`_refresh_dropped` in `test_stack_squash_merge.py:1257`, a mock of `_refresh_line`, with two no-mock cases beside it at `:1268` and `:1287`.

**(c) Fixture includes the fault? Yes.** The bare `origin` really holds the line. Reverts are real `git revert`s on main, fast-forwards are
real `update-ref`s, conflicts are real, the refused push comes from a real `pre-receive` hook on `origin`, and the bad subject is a real commit
with invalid bytes.

## Gates run on the final patch

| Check | Result |
| --- | --- |
| `engine/scripts/run-verify.sh` | rc 0, C4 PASS |
| `engine/scripts/run-suite.sh` | root 51 tests OK; driver 3013 tests OK, 2 skipped |
| `engine/scripts/run-docs-check.sh` | docs lint clean; site render and link audit clean |
| `engine/scripts/run-host-ci.sh` (from the worktree, as the gate runs it) | rc 0, docs lint clean; site render and link audit clean |
| `engine/scripts/run-prod-path.py` | 1 added driver-suite test imports `pdca_harness` |
| `git diff --check` | clean |

The target has no formatter or pre-commit config (no `.pre-commit-config.yaml`, none named in `CONTRIBUTING.md`). New lines fit 100 columns, as those
files do. The commit needs a DCO sign-off (`git commit -s`, `AGENTS.md`), which the publish step makes.

## Housekeeping I should report

- **Two slips of mine.** One gate log first went to `/tmp/pdca-654-verify.log`, outside the roots I may write to. I moved it into the worktree's `.cache/`,
  and nothing else went there. And a `pkill -f` to stop my own mutation run also matched the shell it ran in, which killed that command before its edits
  ran. I checked the tree and re-applied them.
- My scratch scripts and logs are in `.cache/` in the worktree, which git ignores, so none are in the patch. Mutations ran on copies there, so the real
  source was never mutated. The patch's checksum matches `git diff` on the tree.
- A copy of the new test is at `results/issue_654/test_flow_continued_line_refresh.py`, as the prompt asked. The patch carries the real one at
  `template/tests/test_flow_continued_line_refresh.py`. The worktree holds it as intent-to-add (`git add -N`), so `git diff` includes it.

No external dependency was missing. Nothing was pushed, and no PR was opened.

# Build notes — issue #926 (no-pr-hold), iteration 4

Base: the worktree at `665fae3` (`pdca-integrate: issue_911`): main 43b112c + #782 + #865 +
#911, the fold the brief names as `$PDCA_VERIFY_BASE`. Every `path:line` below is on that
base with `patch.diff` applied, unless it says "base". Paths are under
`template/src/pdca_harness/` unless they start with `docs/` or `template/tests/`.

This attempt starts from iteration 3's patch (`iteration-v3/patch.diff`, applied cleanly)
and changes what the iteration-3 carry-forward's two findings point at. Where the check
runs, the hold kind, the terminal-filter hold, the `_publish_stacked` digest, the target
rule, the one-note rule and the docs from iteration 3 stand; the reviews found no defect in
them.

## The two carry-forward findings, and what changed

Both findings are one class: a hold line gave a step (`pdca publish <id>`) that publish
refuses every time, so the operator follows the line and the run exits 3 again. I fixed the
class, not just the probes: the step now carries what publish needs first wherever the
files can show it, and the `_no_pr` docstring says exactly which refusals that covers and
which it leaves to publish's own line (`flow.py:2799-2807`).

### 1. A PR already open on the branch: the line now says to record it

GitHub opens no second PR from a branch into the same base, so `pdca publish <id>` pushes
the accepted patch to that branch and then fails, every time, writing `pr_url: ""` again
(`publish.py:413-459`). The check never asks the host, so it cannot see the open PR. The
empty-`pr_url` line now names the branch and base and gives both steps
(`flow.py:2841-2855`):

- record's digest is the accepted patch's (the publish that wrote it pushed this patch):
  "its publish pushed the accepted patch.diff to fix/I-fix, but its record names no PR. If
  a PR from fix/I-fix into main is open (one opened by hand, or an earlier attempt's), `gh
  pr create` opens no second one, and that PR holds the patch: put its URL in
  publish.json's `pr_url`, then re-run. If none is, publish it with `pdca publish I`, then
  re-run."
- no digest, or another patch's: "Publish it …; if a PR from <branch> into <base> is open,
  … the publish pushes the accepted patch.diff to <branch> first: then put that PR's URL in
  publish.json's `pr_url`, and re-run."
- an `Onto branch` record with no `pr_url` (publish never writes one, `publish.py:535-540`)
  keeps the plain step (`flow.py:2842-2843`).

The digest-mismatch line (`flow.py:2862-2873`) gets the same option, so an iterate during
review need not close the reviewed PR: publish, then put the PR's URL back (or close it
first, for a new one). Its old URL is in that same line.

Publish's own line after a failed `gh pr create` said "Open the draft PR by hand, or re-run
`pdca publish A`" (base `publish.py:432`). With this hold, a PR opened by hand is on no
record until its URL is in `publish.json`, so that line now says so, with the full path
(`publish.py:430-440`). This is outside the brief's named publish.py scope (only the
`_publish_stacked` digest); I changed it because it is the advice that led into probe P4,
and it is stderr text only. `test_flow_publish_raise_after_push.py:140` asserts "no draft
PR was opened", which is kept.

The `gh` stub in the test now behaves as GitHub does (`test_flow_no_pr_hold.py:172-205`):
it keeps each opened PR by (head branch, base) in `self.prs` and refuses a second create
for the same pair with gh's own message, naming the open PR (`:185-188`). That is the stub
the review asked for; it changed one existing case (below). `_publish` now keeps publish's
stderr (`:257-267`), so each case that says "publish refuses, as the line says" also checks
publish's own reason for the refusal, not just its return code.

### 2. Steps publish refuses: the step now says what must come first

`_publish_cmd` (`flow.py:2727-2775`) builds the step in publish's own refusal order, from
publish's own readers:

- **A `Stacks on` parent publish cannot chain onto** (base `publish.py:236-242`): asked with
  `publish._stack_base_branch` (`flow.py:2755`), the reader publish's refusal uses. Archived
  parent → "move <archived> back to <active>, or drop that `Stacks on`"; no branch on record
  → "publish P (or restore its publish.json), or drop that `Stacks on`". This now covers a
  **fork** bundle too: there `pr_target` says `"new-pr"` (the PR opens against the target
  base), so iteration 3's step, which looked only at `"stacked-pr"`, gave a bare
  `pdca publish S` that publish refuses. I found this while reworking the function; it is
  the same class as the review's finding, so it has a case of its own.
- **Merge mode's base guard** (#411, base `publish.py:293-297`): new
  `publish.merge_base_refusal` (`publish.py:928-948`) returns the refusal publish would
  print, from files only. For a hand-declared `Stacks on` (probe P2) the step says "merge
  mode opens no PR against a `Stacks on` parent's branch (#411): set `[driver].wave_mode =
  "stack"`, or drop that `Stacks on` from the brief" (`flow.py:2772-2774`). For any other
  base the guard refuses (a target base another bundle published, a leftover stack-base
  marker) it gives publish's own refusal text with `MERGE_BASE_FIX`.
- **`Onto branch`** (probe P3, base `publish.py:528-534`): whether an open PR is on that
  branch only the host knows, so the step always says it: "it adds a commit to the open PR
  whose head is feature/y, and refuses while none is: open that PR first, or drop the
  `Onto branch` from the brief for a PR of its own" (`flow.py:2749-2753`).

`_publish_cmd` never raises (`flow.py:2758-2759`): a precondition it cannot read is left
out, and publish's own refusal names it. It is now called only when a line is built
(`step()`, `flow.py:2830-2831`), not for every bundle checked. Iteration 3 computed it for
every bundle inside the check's `try`, and `merge_base_refusal` reads every bundle's record
(`publish._batch_branch_producer`), which can raise on a non-dict record; computed eagerly,
an unrelated corrupt record would have held a clean bundle as "could not be checked".

**One rule for `--base`.** `merge_base_refusal` needs the base publish would pass. Rather
than restating publish's expression in a second place, I moved it into `publish._pr_base`
(`publish.py:791-799`) and publish calls it (`publish.py:280`; base had it inline at
`:251` and `:280`). Cost, counted: publish.py `-1` line (`wave_stacked`), 1 line changed,
`+11` lines for the helper; behaviour unchanged (`own_repo` is `cfg.base_remote ==
"origin"`, the same test). The alternative, one copied line in `merge_base_refusal`, is
the shape the iteration-2 review flagged as drift ("Two readers … now disagree").

**What I ruled out.** The review's other option for finding 2 was to narrow the docstring
only. That leaves P2 and P3 operators with a step that fails every time, which is the
defect; I did both (the steps, and a docstring that names the covered set). For finding 1,
having publish keep the old PR's URL when `gh pr create` refuses a duplicate (or parse it
out of gh's stderr) would clear the hold with no hand edit, but that is adopting an
existing open PR, which the brief puts out of scope (#928).

## Changed existing test (fixture, not expectation)

`test_an_archived_stacks_on_parent_comes_first_in_the_step_for_a_rebuild`
(`test_flow_no_pr_hold.py:589-621`): with the realistic stub, S's old PR (on `fix/P-fix`)
is still open, so after moving P back `pdca publish S` pushes the rebuild and then gets the
duplicate refusal (iteration 3's stub opened a second PR and returned 0, which GitHub never
does). The case now follows the line's step: it checks that the first publish was refused
for the archived parent and pushed nothing (record unchanged), that the second pushed the
rebuild (`s2.txt` on origin's branch, digest on the record, `pr_url` empty) and was refused
as a duplicate of the old PR, then puts the old URL back and asserts the re-run is clean.
Its wording asserts follow the new text.

## The test file — `template/tests/test_flow_no_pr_hold.py` (29 cases)

Drives `cli._flow` on `StackFoldGit`, loaded by path as `test_flow_same_wave_conflict.py:36-39`
does. Stubbed: `flow._drive_wave` (build + accept), `publish.draft_texts` (the T4 pre-pass,
failed on demand), `leaves.do_plan_batch`, `publish._warn_if_squash_only`, and `gh` in front
of `subprocess.run`. Not stubbed: `flow._publish_bundle`, `publish.publish` /
`_publish_stacked` (real `git push` to the bare `origin`), the check, the terminal filter,
adoption, `merged.merged_into`, `cli._results_rc`. Imports are modules on the base only
(`cli, driver, flow, leaves, publish, split, state`).

New this round (six cases):

| Case | Finding | Line |
|---|---|---|
| `test_a_rebuild_published_while_its_pr_is_open_is_held_until_that_pr_is_on_record` | 1, probe P1 | `:317` |
| `test_a_pr_opened_by_hand_after_a_failed_create_clears_once_its_url_is_on_record` | 1, probe P4 | `:342` |
| `test_merge_mode_says_what_publish_needs_first_for_a_stacks_on_bundle` | 2, probe P2 | `:648` |
| `test_a_fork_stacks_on_bundle_gets_the_parent_step_publish_needs_first` | 2, same class (fork) | `:672` |
| `test_merge_mode_says_so_when_the_target_base_is_a_branch_another_bundle_published` | 2, same class | `:701` |
| `test_an_onto_branch_with_no_open_pr_is_held_with_the_step_publish_needs` | 2, probe P3 | `:719` |

Each one follows the step its line gives and shows it clears the hold, where the fixture can
do that step: P1 and P4 put the open PR's URL in `publish.json` and re-run clean (and show
`pdca publish` returns 1 while the PR is open); P2 switches back to stack mode, publishes,
and re-runs clean; P3 opens the PR on `feature/y` in the stub, publishes, and re-runs
clean. The fork and target-base cases show publish refuses (returns 1) as the line says;
they stop there, because the fixture has no `upstream` remote for a fork publish to reach.

## Evidence

All runs through the project's own scripts in `engine/scripts/` (C4, T2, T3, C5), each under
`timeout`, on the final patch.

- `run-verify.sh` (C4): `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`
  (`build-verify.log`). Green leg: 25 + 29 + 142 tests OK. Red leg: the new file
  `FAILED (failures=19)`, all 19 `FAIL` (assertions), no `ERROR`; the two fixture files OK.
- The same runner with **iteration 3's production code** under these tests (temporary swap
  in the worktree, then restored; `cmp` of `git diff` against `patch.diff` showed no
  difference): green leg `FAILED (failures=6)`, exactly the six new cases above, each on its
  finding's symptom (`build-verify-vs-v3.log`; its patch is in `build-vs-v3/patch.diff`).
  For example P1 against iteration 3: "its publish record names no PR. Publish it with
  `pdca publish I`, then re-run."
- `run-suite.sh` (T3, background, under `timeout 3000`): root suite `Ran 52 tests … OK`;
  driver suite `Ran 3058 tests … OK (skipped=2)` (iteration 3: 3052; +6 new cases);
  `PDCA-EVIDENCE: root suite OK, driver suite OK` (`build-suite.log:2372-2375`). Production
  code was final for this run. After it started I added assertions to the new test file
  (the `publish_err` reason checks) and reworded one paragraph of docs 11; the final C4
  run above executed that final test file (29 OK), and T2 was re-run after the docs edit.
- `run-docs-check.sh` (T2): `docs lint clean, site render + link audit clean` (70 pages).
  The target's two other `docs-check.yml` checkers, run from the base commit as its CI does
  (`git show 665fae3:<checker> | python3 -I -`): `docs_links: 631 relative links in 76
  Markdown files, 0 broken`; `adr_index: 14 ADRs, 0 problems`.
- `run-prod-path.py` (C5): `1 added driver-suite test(s) import the production package
  'pdca_harness'`.
- Commit-readiness: the target has no pre-commit config, no active git hooks (only
  `*.sample`) and no formatter or linter config. `git diff --check` is clean and no added
  line is over 100 columns.
- To read the hold lines as an operator sees them, I ran six of the cases once with a
  print of each hold line (an ad-hoc `python3 -` run under `timeout 300`, read-only, not
  evidence). The texts quoted above are from that run.

## Self-refutation (forced)

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks (`cli.py`,
  `flow.py`, `publish.py`) in place and re-runs: 19 of the 29 cases fail, every one an
  `AssertionError` ("Ran 29 tests"; the module loads, since it imports base modules only).
  The ten that stay green are guards ((g), (h2), the (i) guards, the archived-parent and
  `wave_mode`-switch guards, the dry run, the CSV sweep) and the two one-note cases, which
  pass on the base because the base has only #865's note. Against iteration 3's code, the
  six new cases fail (above), which is what binds this round's findings.
- **(b) Production path? Yes.** `cli._flow` → `flow.flow_ids` → `flow._drive_and_act` → the
  real `flow._publish_bundle` → the real `publish.publish` / `_publish_stacked`, with real
  `git push` to a bare `origin`. The duplicate-PR refusal comes from the real publish
  calling `gh pr create` after a real force-push (the case checks the rebuild's file on
  origin's branch). The steps are followed with the real `publish.publish`, whose return
  code the cases assert.
- **(c) Fixture includes the fault? Yes.** P1: the old PR is opened by a real flow publish
  and kept open in the stub; the rebuild is really pushed onto its branch before the
  duplicate refusal. P4: the create really fails after a real push, and the PR is then
  opened on the stub's host. P2: real merge-mode `pdca publish S` refuses it (asserted, no
  record written). P3: the `feature/y` branch really exists on origin with no open PR, and
  the flow's real publish refuses it (its "no open PR with head" line is asserted). Fork:
  the parent is really moved to `completed/`, and its record really removed.

## Not changed, and why

- **The "scope call" on shipping this hold before #928** (deferred, NEEDS-HUMAN [human]):
  the iterate-during-review case now has a step that works without closing the PR (put its
  URL in `publish.json`), but whether a hand edit is acceptable until #928 is the human's
  call. Unchanged.
- **`merged.py` docstrings** (`merged.py:288-289`) still say an `Onto branch` record has no
  digest. The brief says `merged.py` is not edited.
- **#843 annotation** (the brief's Supersedes): a tracker write at publish time, not done
  from Do.
- **A line tip a later run replaced** (`publish._line_tip_refusal`), host CI, T4 and a patch
  that no longer applies: publish refuses these too, but only git, a gate or the checkout
  can show them, so the hold leaves them to publish's own line, and the `_no_pr` docstring
  says so (`flow.py:2805-2807`).

Docs this round: the open-PR step and the publish-refusal steps in
`docs/11-troubleshooting.md:115-135` and `docs/07-crosscutting.md:876-892`.

## Files I wrote outside the three artifacts

In the bundle directory: `build-verify.log`, `build-verify-vs-v3.log`, `build-suite.log`
(the runs above) and `build-vs-v3/patch.diff` (the patch for the iteration-3 comparison
run). Earlier rounds' `build-verify-vs-v2.log` is left as it was. I deleted nothing (no `rm`
from Do). The worktree holds only the patch's files; the new test file is marked
intent-to-add (`git add -N`) so `git diff` shows it.

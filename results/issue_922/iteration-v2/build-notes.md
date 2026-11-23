# Build notes — issue #922, iteration 2 (remark round publish)

Target: `eduralph/pdca-harness` @ `main` with #921 folded in (worktree HEAD `ef54eff`,
"pdca-integrate: issue_921"). Every `path:line` below is in the patched tree (base +
`patch.diff`).

I started from the previous attempt's patch (`iteration-v1/patch.diff`; its core push path,
records and tip check were reviewed as correct and the gates passed) and changed it to
address each implementation finding in the carry-forward. The deferred findings in
`deferred-findings.json` were left alone, as the carry-forward says.

## What changed against the previous attempt, finding by finding

### C5 — trust a "pushed" record only with current branch evidence

1. **A branch deleted during the publish was created again by the push.** Cause: the push
   was `git push origin HEAD:refs/heads/<branch>` after `checkout -B <branch>`; a full
   refname destination creates a missing branch. Fix: the push is now
   `git push origin <sha>:<branch>` with the branch named bare
   (`template/src/pdca_harness/publish.py:899`). With a commit (not a ref) as the source, git
   only resolves a bare destination against a branch the remote already has, and otherwise
   refuses ("The destination you provided is not a full refname"). I checked this with real
   git 2.53 before relying on it (scratch repo under the worktree's git-ignored `.cache/`):
   push to an existing branch succeeds, push after the branch is deleted exits 1 and
   leaves it deleted. If the branch disappears between git's ref advertisement and the
   update, the server's ref transaction (old value = the advertised one) refuses it too.
   After any failed push the PR is read again (`publish.py:909-917`), so a branch that went
   is reported as gone ("cannot be fetched"), with no `pdca publish` named, instead of a
   retry that would only fail. Test:
   `test_f_a_branch_deleted_during_the_push_is_not_created_again`
   (`template/tests/test_merge_remark_round_publish.py:708`): the hook deletes origin's ref
   right before the real push runs.
   - Ruled out: keep the old refspec and detect creation afterwards (`--porcelain`
     `[new branch]`, or an `ls-remote` after the push). About 15 more lines, and it only
     detects the damage: the branch is already back on the host, and undoing that needs a
     forced or leased delete, which the brief rules out. The bare-name refspec removes the
     cause with no added lines.
2. **`pdca publish` on a pushed round returned 0 after the branch was rewound.** Fix:
   `_round_pushed` (`publish.py:933`) reads the PR and asks the fetched branch whether it
   still holds the recorded commit (`_round_head(..., pushed=sha)`, `publish.py:613`, the
   `pushed` branch at its body). Still there → rc 0 and the pushed line; PR merged → rc 0;
   rewound, closed, gone, unreadable → rc 1 with the state, nothing pushed or written.
3. **A rewound PR was merged by the driver and released Q without the round's change.**
   Fix: `merge._round_lacks` (`template/src/pdca_harness/merge.py:426`) checks that the PR
   head holds the pushed round commit. It runs on the head read first, before any
   update-branch or wait (`merge.py:973`), and again on the head the merge is pinned to with
   `--match-head-commit` (`merge.py:1046`). Under `merge_requires = "required"`, which reads
   no head, a pushed round's head is now read, checked and pinned (`merge.py:1050-1064`).
   The refusal goes through `_refuse` (ready-mark undone) and ends "resolve that, then
   re-run", so `_merge_prereqs` leaves its usual note and Q is held. Test:
   `test_a_rewound_branch_is_neither_reported_as_pushed_nor_merged` (`:824`) rewinds the
   branch with a real force push, checks `pdca publish` (rc 1, no "pushed" line), the re-run
   (no `gh pr merge`, Q held, `main` lacks the round fix), then follows "resolve that": the
   commit pushed back, a re-run merges P and builds Q.
   - Limit, for the human: a PR a human merges by hand is still trusted by
     `merged.merged_into` (`template/src/pdca_harness/merged.py:116`), as for every other
     bundle. Checking ancestry there needs a checkout and the merged head's objects, which
     `merged.py` does not have; only the driver's own merge is guarded.

### T5 — recovery lines must be followable; leave the operator's checkout alone

4. **Worktrees off, yet the line promised `pdca publish` opens the next round.** Fix:
   `_round_where` "moved" (`publish.py:717-733`) lists what must change first: no round
   left → "raise [driver].remark_rounds (now N)", worktrees off → "set [driver].worktree =
   true"; only then "run `pdca publish <id>`, which opens round N+1 on the new head; then
   `pdca flow <id>` builds it". `_round_moved` (`publish.py:962`) only calls
   `reopen_on_moved_head` when a round is left and worktrees are on; otherwise it gives that
   same line. Test: `test_a_moved_head_with_worktrees_off_says_to_turn_them_on_first`
   (`:512`) checks the stop line and Q's hold line, then follows them (worktrees on,
   `pdca publish` opens round 2, `pdca flow` lands it). This also covers the duplicate code
   review finding on `_round_where` "moved".
5. **A dirty checkout of the PR branch ended in `UU a.py` and a kept stash, reported as
   success.** Cause: `checkout -B <branch> <pinned>` moved the operator's own branch, so the
   stash was popped onto a different commit. Fix: the commit is made on a detached checkout
   of `pinned_head` (`publish.py:805`), so no local branch moves and the stash goes back onto
   the commit it came from. Also: after the stash the tree must be clean, or the publish
   refuses before `add --all` could take someone's edits into the commit (`publish.py:866-872`);
   a failing git step resets only the round's own changes so the checkout can be restored
   (`publish.py:876-883`); `_restore_worktree` (`publish.py:1592`) now returns what did not
   go back and the round publish prints it. Test:
   `test_a_dirty_checkout_of_the_pr_branch_is_left_as_it_was` (`:884`): same line edited
   by the operator; afterwards the checkout is on its branch, the branch is still at
   `pinned_head`, `git status` shows ` M a.py` with the operator's text, and the stash is
   empty.
   - Shared helper change: `_stash_worktree` (`publish.py:1578`) now returns True only
     when `git stash push` succeeded. Before, a failed stash still returned True, so the
     restore popped some other stash entry. This affects the new-PR and `Onto branch` paths
     too (they ignore `_restore_worktree`'s new return value, so nothing else changes for
     them). Flagging it because it is outside the round path.
   - Ruled out: a temporary linked worktree (`git worktree add --detach`), about 12 more
     lines plus its removal, and it drops the brief's "stash and restore as the new-PR path
     does". Also ruled out: building the commit with `git commit-tree` from the scratch
     index (no checkout at all). About 15 lines, `-s` has to be rebuilt by hand
     (`git var GIT_COMMITTER_IDENT` + `git interpret-trailers`), and `commit-tree` does not
     read `commit.gpgSign`, so "signed" would mean something different from every other
     publish path.
6. **Partial legacy archive lost the first PR text.** `remark_round.archive_old_texts`
   (`template/src/pdca_harness/remark_round.py:253`) now moves each text on its own, only
   while the archive lacks it, so a retry finishes a move that stopped part-way. Test:
   `test_a_move_of_the_first_texts_that_stopped_part_way_is_finished` (`:934`).
   Known gap, not fixed: in a legacy round (opened before #922) whose first texts were
   already deleted from the top level, a second publish attempt would move the round's own
   drafts into the archive. Closing it needs a "migrated" marker in `remark-round.json`,
   written during a publish that may then be refused; I judged that worse than the gap for
   a round that only exists across the upgrade.
7. **The success line was printed twice** (publish on stdout, flow on stderr). The flow's
   stop line now repeats the round's line only when the publish did not already say it:
   `flow._after_round_publish` (`template/src/pdca_harness/flow.py:695`) says "its publish
   said above what became of it" for a pushed round or an empty delta, and the round's
   own line (with the ENDS warning) otherwise. Used at `flow.py:3568-3571` (in-wave) and
   `flow.py:3652-3653` (after the reopen). Test (1)-(2) counts the pushed line across
   stdout and stderr together; (i) counts the no-change line the same way.

### Q's hold line named a `pdca publish` that fails (host-CI or T4 refusal)

8. `_round_needs` (`publish.py:678`) appends what the round's publish has to pass to any
   line naming it: "once its commit-msg.txt and pr-description.md pass the T4
   contribution gate" when a T4 row runs at publish, and "its host CI rows pass on
   pinned_head + patch.diff (they refused its last publish: see issue_N/host-ci.json)"
   when rows are declared (the pointer only when `host-ci.json` exists; `_host_ci_passes`
   writes it on refusal and removes it on pass). Used for "pinned" and "CLOSED"
   (`publish.py:703-714`). The refusal lines themselves now say what to fix: T4 ("fix what
   it names, then run `pdca publish N`", `publish.py:841-845`), host CI ("fix the tree or
   the command, then run `pdca publish N`", `publish.py:853-858`).
   Ordering change: the tip check now runs before the texts are drafted
   (`publish.py:826-828`), so a tip that already holds the delta is recorded and a moved
   head handled without any draft or T4 (a stale T4 failure can no longer block "`pdca
   publish N` records it"), and no model call is spent on a PR the commit cannot go to.
   Because drafting can take minutes, the PR is read again just before the commit
   (`publish.py:859-861`). The flow no longer pre-drafts a round's texts
   (`flow._publish_accepted_round`, `flow.py:676`); `_publish_round` calls `draft_texts`
   itself (`publish.py:833`), which keeps the brief's "draft_texts moves them there first".
   Tests: `test_h_a_failing_host_ci_row_refuses_and_following_the_lines_pushes` (`:726`) and
   `test_t4_failing_texts_are_named_and_following_the_lines_pushes` (`:762`) both re-run
   `[P, Q]`, check Q's hold line, fix the cause, run `pdca publish P`, and see the commit land.
   - Ruled out: record the last refusal in a new bundle file and have the hold line read
     it. About 25 lines plus archive and cleanup handling, a new state file every reader
     must know, and the brief says nothing else is written on a push failure. Running T4
     from the hold line was ruled out too: a model-backed T4 row can take minutes, per
     dependent, per run.

### `_merge_way_out` returned early for a pushed round (two reports of one defect)

9. A pushed round now falls through to the ordinary checks (`flow.py:1699-1701`): closed,
   unmarked, other base, unreadable patch each get their usual way out. Only a marked,
   open PR gets the round's own line in front ("…reply to / resolve the addressed threads,
   then re-run, and a merge-mode run merges it (it is marked) — or merge the PR by hand,
   then re-run", `flow.py:1746-1748`). The "published for a different patch.diff" line
   would have told a round to re-publish a new PR, which a round's publish never does, so
   rounds get their own wording there (`flow.py:1739-1741`). Test:
   `test_a_pushed_round_whose_pr_closed_holds_q_on_the_closed_pr` (`:856`): Q is held on
   "its PR is closed", not on the threads line; following it (merge by hand, re-run)
   builds Q.

### Docs vs `--no-publish` for a pushed round

10. I fixed the docs sentence rather than adding a hold. Once the round's commit is on its
    PR, the round is a published prerequisite like any other, and a `--no-publish` run
    holds nothing for those (`_runnable`'s `waits` needs `hold_unmerged`). #921's reason
    for always holding ("no PR holds the round's work, even merged by hand") stops being
    true at the push. New text: `docs/07-crosscutting.md` in the round paragraph ("Until
    the round's commit is on its PR, its dependents wait, with or without publishing … Once
    the commit is on the PR, they wait for that PR's merge as for any published
    prerequisite: in a run that publishes, not under `--no-publish`"). Also updated the
    comments at `flow.py:865-871` and the `held_round` comment in `_drive_and_act`. Test:
    `test_a_no_publish_run_treats_a_pushed_round_as_any_published_prerequisite` (`:873`).
    - The other option (keep the hold for non-publishing runs) is about 15 lines in
      `_runnable` plus a hold line that must not loop under `--no-publish`. It is a fair
      choice too; I picked the one consistent with every other published prerequisite.
      **The human may prefer the hold** — say so at sign-off and it is a small change.

### Code review minor notes

- Leg (b) with a round left: added `test_b_a_push_rejected_with_a_round_left_opens_the_next_round` (`:558`).
- `round_way_out` reads the host once per held dependent per `_runnable` call. Not cached:
  low priority, and a cache would have to be per call to stay correct.
- `test_b_rounds_already_used…` in #921's file stays as the previous attempt left it (direct
  calls). No run can reach "remark rounds exhausted" after a published round anymore,
  because the run stops at the round.

## Other things to know

- #921's test file: three assertions updated for the new wording ("`pdca publish 50`
  pushes it." without "to the PR", `template/tests/test_merge_remark_round_open.py:582`,
  `:1447`) and one moved-head test now expects the brief's no-budget line naming
  `pdca publish` (`:664-670`), because an accepted round is now published. That fixture
  stubs `publish.draft_texts` to return True without writing files, which is why
  `_publish_round` checks the texts exist after drafting (`publish.py:838`).
- Not changed (as in the previous attempt): `pdca signoff --accept` of a round still does
  not push; it exits non-zero with the round's line. The flow and `pdca publish` do.
- Not addressed (deferred to the human, `deferred-findings.json` item 1): a push that
  succeeded, a failed record write, and then another commit on top makes the retry see
  "moved" instead of "on-pr". The brief's tip rule ("tree equals pinned_head + patch.diff",
  intent "a hint only") is kept as written.
- The brief says a non-fast-forward push "re-reads the tip and returns the head-moved
  result". I made every failed push re-read the PR, so non-ff gives the moved result as
  required, and a branch that went or a PR that closed gives that state instead of a
  retry line that would fail. Auth, network or protected-branch failures still name
  `pdca publish <id>` with git's message (test (g)).

## Refuting my own test

**(a) Genuine red?** Yes. `./engine/scripts/run-verify.sh` (the C4 runner), final run on
the final `patch.diff`: green leg 61/61 (#921's file) and 27/27 (new file) pass; red leg,
production hunks reverted, 17/61 and 27/27 fail as assertion failures (no load failure);
`PDCA-EVIDENCE: C4 PASS`. I also ran the new file against the previous attempt's
production code (its `template/src/` hunks applied to a copy of the base): 15/27 fail,
including every test aimed at a finding: deleted during the push, rewound branch, worktrees
off, pushed round with a closed PR, dirty checkout, partial legacy archive, host-CI and T4
hold lines, and the duplicate success line.

**(b) Production path?** Yes. The tests drive `flow.flow_ids`, `publish.publish` and
`merge._merge_one` with the real driver, real worktrees and real git against a bare
`origin` (the `StackFoldGit` fixture). Only `gh` (a stub in front of `subprocess.run`) and
the model leaves (builder, reviewer, sign-off, publisher drafting) are stubbed. The host-CI
row runs through the real `_host_ci_passes`, the T4 row through the real `_t4_passes`.
`run-prod-path.py` (C5): "1 added driver-suite test(s) import the production package".

**(c) Fixture includes the fault?** Yes. Each fault is put into the real git state, not
modelled: origin's branch deleted between the tip check and the real push (the push hook
deletes it, then the real `git push` runs); the branch rewound by a real `git push --force`
from the human clone; a real uncommitted edit on the checked-out PR branch, on the same
line the round changes; real commits pushed on top of the PR head; `[driver].worktree`
really off in the config the publish reads; a host-CI row that really exits 1; a T4 row
that really greps the drafted commit message.

## Gates I ran

- C4 `./engine/scripts/run-verify.sh`: PASS (above).
- Full offline driver suite, `cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`: 3089 tests, OK (2 skipped).
- Publish, merge, merged, flow, integrate, stack, signoff, cleanup, revert and drift
  suites on their own: 1265 tests, OK.
- T2 docs `./engine/scripts/run-docs-check.sh`: lint clean, 70-page render and link audit
  clean.
- `git diff --check`: clean. The target repo has no formatter or pre-commit config
  (only the DCO check in CI, which the publisher's `commit -s` covers). Added code stays
  within the files' existing line-length habit (99 columns).

Scratch files from my checks are in the worktree's git-ignored `.cache/pdca-exp922/`
(copies of base and previous-attempt trees, logs). They are not in the patch.

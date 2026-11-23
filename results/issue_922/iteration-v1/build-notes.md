# Build notes — issue #922 (merge-mode remark round publish)

Target: `eduralph/pdca-harness @ main`, built on the wave's folded base
`pdca-integration/main-r779a4b382b38` at `ef54eff` (main + #921, per `stack-base` /
`stack-base-tip`). Every `path:line` below is on that tree: "base" lines are before the patch,
the others are after it. Paths are relative to the repo root.

## What the patch does

An accepted remark round (#921) is now published onto its PR's existing branch as one signed
commit, plainly pushed, then recorded. Before this, #921's refusal at the top of
`publish.publish` (base `template/src/pdca_harness/publish.py:158-166`) stopped every publish
of a live round with "round publish not available yet".

### `publish.py` — the round publish path

- Dispatch: `publish.py:164-171` replaces #921's refusal with `_publish_round(...)`. It sits
  ahead of the empty-patch return (base `:184-189`) and the `Onto branch` dispatch (base
  `:235-238`), as the brief asks.
- `_publish_round` (`publish.py:714-852`), in this order:
  1. Unreadable record → refuse. Not COMPLETE → refuse with the round line. Already pushed,
     or an empty `patch.diff` → print the round line and return 0 (nothing to push; records
     untouched). The empty case's line is "accepted with no change … its threads are the
     human's to answer at the PR".
  2. Records must agree (branch, pinned_head, `publish.json` `pr_url` == record `pr_url`,
     a target in the brief), else refuse (the default rule).
  3. Stub publisher (`dry_run`, the flow passes it at base `flow.py:659`/`:495`): print the
     plan (fetch, checkout at pinned_head, apply, add, `commit -s -F`, plain push) and return.
     Nothing is drafted, moved or written.
  4. Texts: unless prevalidated, `remark_round.archive_old_texts` (older rounds), then
     `_ensure_texts` (base `publish.py:56-66`) and `_t4_passes`.
  5. `_round_head` (`publish.py:613-662`): PR state first via `merged.pr_state` (as
     `flow._merge_prereqs` does, base `flow.py:1773-1774`); only OPEN goes on. Then
     `remark_round._fetch_head` (#921's fetch, base `remark_round.py:228-244`). Then the one
     tip rule: tip == pinned_head → commit; pinned_head an ancestor of tip AND
     `tree(tip) == tree(pinned_head + patch.diff)` → "on-pr" (record, push nothing); anything
     else → "moved". The expected tree is built in a scratch `GIT_INDEX_FILE`
     (`read-tree` + `apply --cached` + `write-tree`), so no checkout moves for the check.
  6. Host CI: `_host_ci_passes(cfg, d, repo, "origin", pinned)` (base `publish.py:1050-1114`)
     against pinned_head + patch.diff before anything is committed; the merge-mode base guard
     (base `:305-309`) is not applied (no PR is opened; `merge._target_base` re-checks at merge).
  7. Stash/restore the checkout as the new-PR path does (base `:402-419`); `checkout -B
     <branch> <pinned>`, `apply`, `add --all`, `commit -s -F commit-msg.txt`; the sha goes
     into `remark-round.json` as `intent` before the push (`remark_round.record_intent`);
     then `git push origin HEAD:refs/heads/<branch>`, never `--force-with-lease` (contrast
     base `:324-331`; same shape as `_publish_stacked`'s plain push, base `:514`).
  8. Push failure: "non-fast-forward"/"fetch first" → read the tip again → moved-head result
     (or "on-pr"). Anything else → one line with git's message and
     ``retry with `pdca publish <id>` ``.
  9. `_round_records` (`publish.py:875-911`): `publish.json` first (one `_replace_record`
     write; keeps mode/pr_url/base/repo; appends to `round_commits`; rewrites
     `merge_eligible_patch` only when `merge_eligible` is already True; never sets
     `merge_eligible`), then `remark_round.mark_pushed`. A failed write → a line naming
     `pdca publish <id>`; the retry's tip check finds the tip ("on-pr") and completes both.
- `_round_moved` (`publish.py:855-872`): with a round left (`rounds < [driver].remark_rounds`)
  → `remark_round.reopen_on_moved_head` and a line ending ``run `pdca flow <id>` to build
  it``; else a line with both shas: raise `remark_rounds`, then `pdca publish <id>` (which
  opens round N+1), then `pdca flow <id>`.
- `_round_where` (`publish.py:665-698`) words every state once, for the publish stop line and
  for a dependent's hold line (`round_way_out`, `publish.py:701-711`).
- `draft_texts` (`publish.py:106-111`): before `_ensure_texts`, a live round moves an older
  round's leftover texts into its archive.

### `remark_round.py`

- `pushed(d)` (`:162-173`): the current round's commit once both records are written
  (`remark-round.json` is the last write, so it alone decides).
- `line(d)` (`:195-216`): pushed → the brief's exact post-push line; accepted + empty → the
  no-change line; accepted + not pushed → `accepted_unpushed` + `ENDS`. It reads no host, so
  it never names `pdca publish`.
- `record_intent` / `mark_pushed` (`:219-246`): `mark_pushed` turns every `open` thread into
  `pushed:<sha>` and writes `pushed: {round, commit, archive}`, where `archive` is the
  `iteration-v<n>` the next reopen will create (the "archive-to-be").
- `archive_old_texts` (`:249-266`): only for records without `archive` (rounds opened before
  this patch), only when that archive holds neither text.
- `open_round`'s reopen body moved into `_reopen` (`:564-618`) unchanged in behaviour, plus
  the two texts moved into the archive with the same undo list (`moved`). New records carry
  `archive`.
- `reopen_on_moved_head` (`:621-664`): reuses `_reopen`; does NOT append the archive to
  `contribution` (that delta never reached the PR); carries the open threads to round N+1;
  carry-forward block `_redo_carry_forward` (`:767-785`) says the delta "must be redone".
- `_carry_forward`'s last bullet (base `:585-586`) said nothing is pushed; now says the
  accepted round's `patch.diff` is pushed as one commit (`_answer_lines`, `:754-764`).

### `flow.py`

- `_publish_accepted_round` (`flow.py:676-698`): draft + T4 pre-pass (as base
  `flow.py:3527-3538`), then `publish.publish(..., texts_prevalidated=True)`; a stub
  publisher goes straight to the dry run.
- In-wave path (base `flow.py:3581-3594`): after `_drive_wave([p])`, `_publish_accepted_round`
  (`:3640`); the existing stop line then carries `remark_round.line(p)`, which is the
  "round commit … pushed" line after a push.
- Publish loop (base `flow.py:3503-3513`): a live round accepted with publishing on is
  published (`:3550-3562`), then the run stops after the wave's ordinary publishes
  (`:3602-3603`).
- `_runnable` (base `:831-836` → `:856-864`): a pushed round falls through to the ordinary
  merge checks; an unpushed one in a publishing merge-mode run gets its hold line from
  `_merge_way_out`, else the offline line.
- `_merge_way_out` (base `:1653-1657` → `:1681-1695`): unpushed → `publish.round_way_out`
  (reads the PR as publish does); pushed and marked for this patch → the post-push line;
  pushed but unmarked → that line plus "merge the PR by hand".

### `merge.py` / `merged.py`

- `merge._merge_one` (base `merge.py:791` → `:793`), `merged.is_merged` (base `:69` → `:71`),
  `merged.merged_into` (base `:113` → `:116`): a live round counts as not merged / is refused
  only while its commit is not pushed. This is what lets run 2 of the success criterion merge
  P through `_merge_prereqs` (base `flow.py:1702`) and build Q. The marking code
  (`merge.py:851-858`, the brief's `:819-827`) is unchanged.

### Docs / template text

- `docs/07-crosscutting.md:1170-1196`: how a round's commit lands on the PR (replaces "a round
  pushes … nothing … apply `patch.diff` by hand").
- `template/pdca.toml.jinja:217-222`: the `remark_rounds` comment no longer says the delta is
  applied by hand.
- `template/src/pdca_harness/cli.py:1572-1576`: comment only. Behaviour unchanged (see below).

## Tests

- New: `template/tests/test_merge_remark_round_publish.py` (copy at the bundle root), 18
  cases on the real-git `StackFoldGit` fixture, real `flow.flow_ids`, real `publish.publish`
  (first publish and round publish), real `merge._merge_one`; `gh` stubbed; builder,
  reviewer, sign-off and the publisher's text drafting stubbed; publisher in `command` mode
  (not stub). It imports only modules.
  - `test_the_round_lands_as_one_commit_on_the_pr_and_a_re_run_merges_it`: criteria (1)–(3)
    exactly as written, including the tree == base + `iteration-v1/patch.diff` + `patch.diff`
    check (built with a scratch index) and run 2 calling `gh pr merge` once for P and building Q.
  - Legs: (a) two tests (round left → round 2 opens on the new head, carry-forward says
    "must be redone", then `pdca flow 50` is followed and lands it; no round left → raise
    the cap + `pdca publish 50` is followed and opens round 2, then `pdca flow 50` lands it);
    (b) a real non-fast-forward rejection; (c) two tests (`publish.json` / `remark-round.json`
    write failing once via `os.replace`, then `pdca publish 50` followed); (d); (e); (f) three
    tests (MERGED, CLOSED + reopen-then-`pdca publish` followed, branch deleted); (g) auth
    failure, then a run whose Q hold line (from `_merge_way_out`) names `pdca publish 50`,
    then following it; (h); (i); (j); (k); plus the older-round texts fallback and a re-run
    with the threads still open (Q held, one `gh pr merge`, no new round).
  - (l) is covered by following every command the tested lines name.
- Changed: `template/tests/test_merge_remark_round_open.py` (#921's). Its assertions encoded
  "nothing is ever pushed after a round's accept", which this issue replaces:
  - `ACCEPTED` constant → the new accepted-unpushed wording; new `NO_CHANGE` constant for the
    empty-delta wording (the cleanup/revert helpers take the line as a parameter).
  - Two Q-hold assertions in publishing re-runs now expect the PR-reading way out
    (`` `pdca publish 50` pushes it to the PR ``) instead of "no `pdca publish`". In that
    file the round's push is refused (its `draft_texts` stub writes no texts), so the round
    really is unpushed with the PR open at pinned_head — the line is correct there.
  - `test_m_after_the_rounds_accept_every_publish_refuses_with_the_round_line` is renamed
    `test_m_after_the_rounds_accept_no_publish_cuts_a_new_branch_over_the_pr` and now checks
    that `pdca publish P` adds one commit on pinned_head with a plain push, no PR created,
    no branch cut from the base.
  - `test_b_rounds_already_used_open_none_and_say_exhausted`: it drove a live round through a
    wave and expected the merge step to stop on it. After this change the run stops right
    after the round's publish, before any merge, so that path cannot be reached in one run.
    The cap check is kept by calling `remark_round.open_round` directly with the same
    remarks.

## Alternatives considered

- **Stop the run only after a successful push, otherwise continue to the merge step.** Ruled
  out: an unpushed round must never be merged, and `_merge_one` refuses it anyway, which
  only adds a second stop line. The brief also wants one line after a round publish.
- **Keep `_runnable`'s round hold on the offline `remark_round.line` and never name a
  command.** Would satisfy the "never suggest `pdca publish` where it fails" rule trivially,
  but the brief's "Hold lines" bullet asks `_merge_way_out` for "the matching stop line", and
  a hold that never says how to push the round leaves the human guessing. Cost of the chosen
  way: one `gh pr view` and one `git fetch` per unpushed round per hold line, only in
  publishing merge-mode runs (`in_merge_mode and hold_unmerged`), which already make the same
  kind of reads (`merged.merged_into`, base `flow.py:855`).
- **Reuse `open_round` as is for the moved head.** Not possible: it requires a new
  `merge-remarks.json`, new thread ids and a head holding only this run's pushes
  (`_not_only_pushed_here`), none of which hold for a moved head. Splitting the reopen body
  into `_reopen` (pure move, about 60 lines, no behaviour change; #921's 61 tests pass
  unchanged on it) lets both callers share the archive/undo logic instead of copying it.
- **Decide "pushed" from `publish.json` `round_commits` instead of the record.** Ruled out:
  the brief orders `publish.json` first, so `round_commits` alone would call a round pushed
  while its threads are still `open`; `remark-round.json` is the last write, so it is the
  completion marker.
- **Publish the round from `pdca signoff --accept` too.** Not done: out of the brief's scope
  (flow wiring only), and #921's signoff tests run with a `command` publisher whose drafting
  would launch a real model. `pdca signoff --accept` on a round still stops with the round
  line and "nothing was pushed" (exit 1), which names no command. Only the stale comment in
  `cli.py` was corrected.

## Known limits (not in scope here)

- After a pushed round's PR merges, the bundle still has `remark-round.json`, so `flow_ids`
  still reports it as held `"round"` (#921 behaviour, base `flow.py:3974-3978`) and its
  skip hint still shows the post-push line. Ending a round is #923's / the human's
  (`ENDS`).
- A round opened on a moved head keeps `contribution` as the archives on the PR; the new head
  may hold someone else's commits, which `drift` (base + archives + `patch.diff`) does not
  know about. Said in the round's carry-forward; changing drift is outside this issue.
- The Check-time PR-head guard (`remark_round.head_check`) still says "discontinue and
  re-run" for a head that moved before Check; only the publish opens the next round.

## Commit-readiness

No formatter or lint hook is configured in the target (no ruff / pre-commit config; CI runs
the unittest suites and the docs checks). Checked: `py_compile` on every changed module, no
unused imports in the touched files (an AST check), no added line over 100 columns,
`docs/publishing/tools/lint_docs.py` OK, `.github/docs-check/adr_index.py` and
`docs_links.py` OK. `docs/07-crosscutting.md` has no frontmatter, so `docs-immutability`
does not apply.

## Runs (all through the project's runners, under `timeout`)

- `engine/scripts/run-verify.sh` (`PDCA_BUNDLE` = this bundle, `PDCA_WORKTREE` = the cycle
  worktree), on the final `patch.diff`:
  - green leg: `test_merge_remark_round_open` 61 tests OK; `test_merge_remark_round_publish`
    18 tests OK.
  - red leg (production hunks reverted, both test files kept): `..._open` FAILED
    (failures=16), `..._publish` FAILED (failures=18, errors=0). Verdict line:
    `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - The worktree was checked identical to `patch.diff` after the script's restore.
- `engine/scripts/run-suite.sh`: root suite 52 tests OK; driver suite 3080 tests OK
  (skipped=2), `PDCA-EVIDENCE: root suite OK, driver suite OK`. This run predates two late
  edits (the stub plan now lists the fetch; the new test's hooks fail cleanly), so the
  affected suites were re-run after them: every `tests/test_publish*`, `test_merge*`,
  `test_flow*`, `test_merged`, `test_cleanup`, `test_revert*` module — 931 tests OK.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverted every production hunk (all of
  `template/src`, `pdca.toml.jinja`, the docs) and re-ran the new test: all 18 cases ran and
  failed on assertions (18 failures, 0 errors, no loader failure). Example: criterion case
  `test_the_round_lands_as_one_commit_on_the_pr_and_a_re_run_merges_it` fails at the first
  check — `git rev-list pinned_head..origin/fix/50` is empty, because #921's code stops with
  "round publish not available yet" and pushes nothing. The hook-driven legs fail on "no
  round publish ran" (the round's texts are never drafted before the fix). An earlier
  version raised `AttributeError` in 10 of those cases on the red leg; I changed the test so
  each fails on an assertion instead.
- **(b) Production path? Yes.** The test drives `flow.flow_ids` (real driver, real Do
  worktrees on the PR head, real Check), the real `publish.publish` for both the first
  publish and the round (real `git checkout/apply/commit/push` into a bare `origin`), the
  real `merge._merge_one` (pre-wave merge in run 2), and `merged.marked_for_this_patch` on
  the real record. Stubbed only: `gh` (the host), the builder/reviewer/sign-off leaves, and
  `leaves.run_publish` (the model that drafts the two texts). `pdca publish` is exercised as
  the CLI calls it (`publish.publish(cfg, id, dry_run=False, open_pr=True, by="",
  pending_id=False)`, cli.py:496-497). The test imports modules only, no symbol the patch
  adds.
- **(c) Fixture includes the fault? Yes.** Each leg puts the failing element in the real
  repo or host: a real commit pushed onto `origin/fix/50` from a second clone (moved head,
  a tip on pinned_head with another change, the human's hand-applied delta), a real
  non-fast-forward rejection (a commit pushed between the tip check and the push, then the
  real `git push`), a real deleted branch on `origin`, a host-CI row that really exits 1 in
  the materialised tree, a real empty `patch.diff`, `os.replace` failing once on the named
  record after the real push, and the host stub answering MERGED / CLOSED / a 403 push. The
  success-criterion case uses the real two-bundle P → Q batch, with Q held in run 1 and
  built in run 2 after the real merge of P's branch into `main`.

No NEEDS-HUMAN external dependency: everything ran offline with local git and the `gh` stub,
as the brief's `External dependencies: none` says.

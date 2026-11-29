# Build notes — issue 922 / merge-mode-remark-round-publish (attempt 4)

Target: eduralph/pdca-harness @ main, folded base `ef54eff` (main + #921), worktree
`/home/eddie/pdca/pdca-harness.pdca-wt`. All `path:line` below are on the patched tree.

## What this attempt is

The v3 sign-off kept the design and the brief and asked for six fixes in the round publish,
plus a test for each of the first three. So I started from `iteration-v3/patch.diff` (it
applies cleanly on `ef54eff`) and changed only what the carry-forward names, plus the
test-file edits those changes force. Everything else (the review-bot rule, `review_bots`,
the hold line, `line`, `pushed`, the record writes, the dry run, the docs) is v3's, as
described in `iteration-v3/build-notes.md`; it is not re-described here.

## The six carry-forward items

1. **The open-PR lookup must find the round's own PR.**
   `template/src/pdca_harness/publish.py:596-619` — `_existing_pr` gets an optional
   `want=""`: when set, only an open PR whose `url` equals it counts (`:617`). The stacked
   path passes nothing, so it behaves as before. The round passes the record's `pr_url`
   (`:739`). I chose "the round's PR is among the open PRs from the branch" over "the first
   PR `gh` lists is the round's": `gh pr list` lists the newest first by default, so with the round's PR
   and a second PR both open from the branch the strict form would refuse a push that
   reaches the round's PR, and the brief's default rule says a state that fails no step runs
   the steps as written. The record must also name a `pr_url` now (`:687`), so a record
   without one stops at "reading remark-round.json" instead of failing the lookup with `?`.
   The failure line names the recorded PR (`:740-742`).
2. **Restore the target checkout when a step after the stash fails.**
   `publish.py:760-788`. In the `finally`, when the publish stopped before its push
   succeeded, it first drops the round's own leftovers (`_discard_round`, `:900-907`:
   `git reset --hard` then `git clean -d --force`); then `_restore_worktree` goes back to
   the original ref and pops the stash, as before. `reset --hard`/`clean` destroy work, so they only run when the
   stash left the checkout clean: everything uncommitted is then the publish's own. That is
   why the stash is now `_stash_round` (`:870-897`) and not `_stash_worktree`:
   - it checks the checkout is clean after the stash (`_changes`, `:858-867`, which reads
     `git status --porcelain --untracked-files=normal`, so `status.showUntrackedFiles=no`
     cannot hide an untracked file that `clean` would then delete). Not clean → the step
     "stashing the target checkout" fails before any other step runs (`:764-765`), and
     nothing is discarded;
   - it says whether it made a stash entry by comparing `refs/stash` before and after, not
     by the exit code: `git stash push` can exit 0 having made none (only a dirty submodule,
     say), and `_restore_worktree` would then pop someone else's entry. `_stash_worktree`
     returns "the tree was dirty", which has that hole; I left it alone for the other two
     paths (see "Ruled out").
3. **The flow's stop line after a failed round publish.**
   `template/src/pdca_harness/flow.py:3594-3611`. The in-wave path keeps `_isolate`'s
   return code. When it is not 0 (or `None`, publish raised), the stop line says "its publish
   stopped; the publish line above says what to do" instead of `remark_round.line(p)`. That
   covers the write-failure case (publish said "do NOT re-run `pdca publish`") and every
   failed step (publish said "Retry with `pdca publish <id>`"); the success line still
   carries `line(p)`, which names the sha and the PR (criterion 3). The two comments that
   explain why the generic "run `pdca publish`" line is skipped for a live round got the
   same reason (`flow.py:497-499`, `:668-670`).
4. **PR lookup before the texts.** `publish.py:734-751`: `_check_repo`, then the lookup,
   then `_round_texts` / `_ensure_texts` / `_t4_passes`, then host CI. The dry-run plan
   prints them in that order too (`:714-732`).
5. **Dead `texts_prevalidated` path.** Dropped: `_publish_round` no longer takes it
   (`publish.py:622`), the call no longer passes it (`:167`), and a round always drafts and
   gates its own texts. The reason is written at the call (`:159-167`) and in `publish`'s
   docstring (`:153-154`).
6. **Stale comments.** `flow.py:497-499` (was "publish refuses a round"),
   `merged.py:62-66` (docstring), `:72` and `:116` (were "its work has reached no PR"). I
   also fixed the same claim in `flow_ids`' docstring (`flow.py:3945-3947`), which said "its
   round's work has reached no PR".

`docs/07-crosscutting.md:1180-1198` now says the round's own PR is looked up first, that a
commit hook is one of the failing steps, that a failure leaves the checkout as found, and
what the line says when a record write fails after the push.

## Tests

`template/tests/test_merge_remark_round_publish.py` (v3's file plus):

- item 1: `test_l_another_pr_open_from_the_branch_does_not_take_the_round_commit` (`:691`):
  P's PR closed, PR 99 open from `fix/50` → the lookup step fails, origin unchanged, nothing
  recorded, no publisher run. And `test_l_the_rounds_pr_open_beside_another_from_the_branch_takes_the_commit`
  (`:706`): PR 99 listed first, P's still open → pushed. That second one guards against the
  strict "first PR listed" reading; it passes on v3 too, which is expected.
- item 2: `test_e_a_refused_commit_leaves_the_target_checkout_as_it_was_found` (`:611`): a
  real `pre-commit` hook (via a local `core.hooksPath`, so a global hooks path on a CI box
  cannot hide it) and real local edits (a changed tracked file, an untracked note). The
  checkout must come back on `main` with the same `git status`, nothing staged, both files
  as they were; then, hook removed, `pdca publish` pushes one commit and leaves it as found
  again. Plus `test_e_a_stash_that_fails_runs_no_step_and_pops_no_one_elses_entry` (`:647`)
  for the new stash check: a real mid-merge checkout (git refuses to stash an unmerged
  index) with someone else's stash entry on top → the stash step fails, no checkout/apply/
  commit/pop runs, the entry is still on top, the checkout is unchanged.
- item 3: `test_g_the_flow_does_not_contradict_a_failed_write_after_its_push` (`:866`):
  through `flow.flow_ids`, the round record's write fails after the real push (`_write`
  raises only for a record carrying `pushed`); the commit is on origin, publish says "do NOT
  re-run", and no later line says "pushes it" or "Retry with"; the stop line points at the
  publish line.
- item 4: `test_l_a_pr_no_longer_open_pushes_nothing` (`:680`) now also checks
  `_texts_untouched` (`:671`): no publisher run for the round, the first publish's texts
  still at the top level, nothing moved to `iteration-v1/`.
- `_pushes` (`:327`) no longer counts `git stash push` as a push (the new checkout cases
  stash real edits).
- The `gh pr list` stub can list other open PRs from P's branch (`other_prs`, `:153`,
  `:190-198`).

`template/tests/test_merge_remark_round_open.py` (#921's test): its `gh` stub lists no open
PR, so its accepted rounds stop at the lookup. Four cases read the round's line on the stop
line, which item 3 removes when the publish fails; they now check, through one helper
`_stopped_at_the_open_pr_lookup` (`:464`), that publish's own line names `pdca publish 50`
and the stop line points at it (`:573`, `:1434`, `:1508`, `:1543`). The module docstring
says so.

## Ruled out (with cost)

- **Fixing `_stash_worktree` / `_restore_worktree` for every path** instead of a round-only
  `_stash_round` + `_discard_round`. Not cheaper: the same helper logic (the round helpers
  are `publish.py:858-907`, 50 lines, mostly docstrings) would replace `_stash_worktree`
  (`:1442-1451`), and each of the other two callers would need the same two additions the
  round has (`if left: fail` before its steps, the discard in its `finally`), about 6 lines
  each at `:403-420` (new PR) and `:559-572` (stacked), plus their tests. It would also
  change those paths' behaviour (they would start refusing a stash that leaves the tree
  dirty), which the carry-forward did not ask for, in a file the brief lists #843, #844
  and #782 as conflicting on. If the human wants the other paths fixed, it is a small
  follow-up with its own test.
- **`url != pr_url` on `_existing_pr`'s first match** (no new parameter): 1 line instead of
  3, but it refuses when the round's PR and another are both open and the other is listed
  first (`test_l_the_rounds_pr_open_beside_another…` fails with it).
- **`gh pr view <pr_url> --json state,headRefName`** to check the round's PR directly: as
  small, but the brief names `gh pr list --head <branch> --state open` and `_existing_pr`,
  and the test stub and dry-run plan already model that call.
- **Keeping `line(p)` on the stop line and only changing `line` when a write failed**: there
  is no record of the push to key it on (no recovery code, human decision), so `line` cannot
  tell; dropping it from the stop line is the only place the contradiction can be removed.
- **Refusing `texts_prevalidated=True` for a round** (the other option the sign-off gave):
  it would add a failure path no caller can reach; ignoring the flag is 2 lines fewer and
  always right.

## Refuting my own test

- **(a) Genuine red? Yes, two ways.**
  - Against the base (C4's red leg: production hunks reverted, tests kept): see "Runs".
    The criterion and every publish case fail at `_opened` (no round opens for bot threads
    on `ef54eff`, the brief's falsifiability); the hold cases fail on the stop-line wording.
  - Against v3's production code with my tests (each new test must bind its item): I
    swapped `iteration-v3/patch.diff`'s production hunks in, ran both files, and restored
    (tree byte-checked equal to `patch.diff` after). 8 failures, each for the reason the v3
    reviewers reported: the refused-commit case ended on `fix/50` with `a.py`/`b.py`
    staged; the in-wave write-failure case printed "`pdca publish 50` pushes it" after "do
    NOT re-run"; the closed-PR case ran the publisher for the round before the lookup; the
    PR-99 case had no lookup failure (v3 pushed); and #921's four stop-line cases. The
    stash-failure case is new code with no v3 counterpart.
- **(b) Production path? Yes.** `flow.flow_ids` with the real driver, worktrees, merge step,
  `open_round` and `publish.publish` → `_publish_round` running real git against a bare
  origin; `cli.main` for `publish`. Stubbed: the model leaves, `gh` (the host), the first
  attempt's publish (`flow._publish_bundle`, a plain push of a new branch), `merge._sleep`.
- **(c) Fixture includes the fault? Yes.** Another PR on the branch: the `gh pr list` answer
  the host would give. Refused commit: a real `pre-commit` hook in the target checkout.
  Failed stash: a real conflicted merge in the target checkout. Write failure after the
  push: the real push to the bare origin, then `OSError` from the real `remark_round._write`
  only for the record that carries `pushed`.

## Runs (the instance's gate scripts, with `PDCA_WORKTREE` / `PDCA_BUNDLE` set)

- C4 `./engine/scripts/run-verify.sh` on the final `patch.diff` → `PDCA-EVIDENCE: C4 PASS —
  red without the fix, green with it`. Green: `test_merge_remark_round_open` 61 OK,
  `test_merge_remark_round_publish` 32 OK. Red (production hunks reverted, tests kept): 61
  ran, 47 failures + 5 errors; 32 ran, 32 failures. No load failure. Worktree checked
  byte-equal to base + `patch.diff` after the gate.
- T3 `./engine/scripts/run-suite.sh` → `PDCA-EVIDENCE: root suite OK, driver suite OK`
  (root 52 OK, so copier rendered the changed `pdca.toml.jinja`; driver 3094 OK, 2
  skipped). That run was before a 2-line readability edit to the test's `gh pr list` stub;
  C4 above ran after it.
- T2 `./engine/scripts/run-docs-check.sh` → `docs lint clean, site render + link audit
  clean` (70 pages).
- During the work, the two round test files were run directly the way `run-verify.sh` runs
  them (`cd template && PYTHONPATH=src python3 -m unittest tests.<module>`, under
  `timeout`), to iterate.

Commit-ready: the target has no formatter, linter or commit-hook config (no
`.pre-commit-config.yaml`, no `core.hooksPath`, no hooks in `.git/hooks`, no ruff/flake8
in CI; its workflows are docs, DCO, render and triage checks). Every added Python line is
within the 100-column convention (checked with awk over the added lines); the changed
modules byte-compile. Publish signs off with `-s`, which the DCO workflow needs.

Size: `patch.diff` is about 169 KB (v3: 148 KB), over `[driver.size_signal] patch_kb =
125`. Per file (numstat): the new test +943, #921's test +134/-114, `publish.py` +302/-10,
`remark_round.py` +169/-95, everything else under 50 lines each. The v3 sign-off already
chose to keep one bundle.

## For the human at sign-off

- No external dependency was missing; nothing to declare.
- Still open from v3 and not in this carry-forward: `pdca signoff <id> --accept` with a
  stub publisher does not reach the round's dry run (`cli.py:1577` returns before the
  publish call); only `pdca publish <id> --dry-run` does (leg i tests that). The brief's
  sentence about the sign-off path does not hold for a live round.
- After a push whose record write failed, later readers of `remark_round.line` (Q's hold
  line in a later run, `merge._merge_one`'s refusal, `pdca signoff`) still say "`pdca
  publish <id>` pushes it": nothing records the push (no recovery code, human decision).
  A re-run is refused by git (non-fast-forward on `pinned_head`) and records nothing. Only
  the flow's own stop line was asked for and changed.
- The brief asks for #840 and #922 to be annotated on the tracker before publish — not done
  here (not the builder's step).
- The `merge-remarks.json` hold for COMMENTED human reviews / PR conversation comments, and
  the change-request-only case having no handoff line, are #923's per the sign-off.

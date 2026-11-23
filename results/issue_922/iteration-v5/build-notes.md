# Build notes — issue 922 / merge-mode-remark-round-publish (attempt 5)

Target: eduralph/pdca-harness @ main, folded base `ef54eff` (main + #921), worktree
`/home/eddie/pdca/pdca-harness.pdca-wt`. Every `path:line` below is on the patched tree.

## What this attempt is

The v4 sign-off kept the design and the brief and named five gaps in the round publish,
each to get a test that goes red when it is broken. So I started from
`iteration-v4/patch.diff` (it applies cleanly on `ef54eff`) and changed only what those five
items need, plus one small safeguard (below) and the test edits the changes force.
Everything else (the review-bot rule, `review_bots`, the hold line, `line`, `pushed`, the
record writes, the no-change round, the docs) is v4's, described in
`iteration-v4/build-notes.md` and `iteration-v3/build-notes.md`.

## The five carry-forward items

1. **Restore the target checkout fully after a failed step.**
   - *No branch moves.* The round now commits on a detached HEAD:
     `git checkout --detach <pinned_head>` instead of `checkout -B <branch> <pinned_head>`
     (`template/src/pdca_harness/publish.py:712-715`). The push is unchanged,
     `git push origin HEAD:<branch>` (`:722`), a plain push. So the first publish's local
     `fix/<id>`, or the one `gh pr checkout` makes (with a commit of its own on it), is
     never moved, after a failure or after a push. Why this and not "move the branch, then
     put it back" is under "Ruled out".
   - *Staged edits come back staged.* The restore is now `_restore_round`
     (`publish.py:924-949`): back to the original ref only if a step moved HEAD (`:933`),
     then `git stash pop --index` (`:941`). `_stash_round` returns the stash entry it made
     (its commit, `:887-911`) instead of a bool, so the restore can check it is popping its
     own entry (see the safeguard below). The finally block calls it (`:797-799`).
   - The docstrings (`:638-645`, `:914-919`) and the dry-run plan (`:736-738`, and the
     detached checkout line it prints) say the same. Docs:
     `docs/07-crosscutting.md:1189-1197`.
2. **`pdca signoff <id> --accept` reaches the round's publish.**
   `template/src/pdca_harness/cli.py:1572-1590`. For an accepted live round, without
   `--no-publish`, the sign-off now calls `publish.publish(cfg, id,
   dry_run=cfg.publisher.mode == "stub", ...)` (`:1584`), the same call the brief cites at
   `cli.py:1585` on the base. Under a stub publisher that prints the round's plan; under a
   real one it pushes the round, as `pdca publish <id>` does. A publish that stops returns
   its own code with its own line and nothing added (`:1586-1587`), because after a failed
   record write that line says "do NOT re-run `pdca publish`", which "fix and re-run
   `pdca publish`" would contradict. Otherwise the sign-off prints the round's line and
   exits 1 (`:1588-1590`), as #921 did: the round's threads are not answered yet. "; nothing
   was pushed" is added only while the record has no `pushed` entry. Discontinue and
   `--no-publish` behave as before. Docs: `docs/07-crosscutting.md:1207-1210`.
3. **A T4 row failing on the round's `commit-msg.txt`.** No production change (the check is
   at `publish.py:760`); a test was added (see Tests).
4. **`git stash push` exits 0 but leaves changes behind.** No production change (the refusal
   is at `publish.py:775-776`, and the discard is skipped then, `:797`); a test was added
   with a real case: a submodule with an edit inside it, which `git stash` ignores while
   still exiting 0.
5. **`publish.json` readable before anything is pushed.** `publish.py:692-696`, right after
   the `remark-round.json` check: `_publish_record(d)` must return a dict, or the step
   "reading publish.json" fails, before the PR lookup, the texts, host CI or the stash.
   Before, an unreadable record was found only after the push (`_record_round_commit`
   raising), leaving a pushed commit no record named.

## One addition the sign-off did not ask for

`_restore_round` pops the stash only while the entry this publish made is still the top of
the stash (`publish.py:938`). Otherwise it pops nothing and prints one line naming the kept
entry and `git stash apply --index <sha>` (`:945-949`). Without it, a hook that stashes
during the publish (some pre-push test hooks stash the tree first) and then fails would
leave its entry on top, and the restore would pop that entry into the checkout while ours
stayed in the stash. It is 3 lines plus the message. The same line is printed if the
checkout cannot go back to its ref or the pop fails, since those were silent before.

## Two calls the human should confirm

- **The detached checkout is a second difference from `_publish_stacked`.** The brief's
  step list says `checkout -B <branch> <pinned_head>`. The commit, its parent, the pushed
  tree and the push command are the same; only the local branch ref is no longer created or
  moved. I took the v4 sign-off ("that branch must point where it did before") as overriding
  the literal verb.
- **`pdca signoff --accept` with a real publisher now pushes the round.** The carry-forward
  named only the stub case. I made both go through the same call because a dry run that
  shows a push the real path never makes would be misleading, and because "accept →
  publish by default" (#97) is that call's contract. If the human wants the sign-off never
  to push a round, the change is one more condition at `cli.py:1582-1583` (publish only
  when `cfg.publisher.mode == "stub"`), and the real-publisher test would flip.

## Tests

`template/tests/test_merge_remark_round_publish.py` (v4's file, extended):

- `_checkout()` (`:617-632`) now returns HEAD's ref, every local branch with its commit,
  the index entry by entry (`ls-files --stage`), `git status`, the stash list, and the
  edited files. `_local_edits()` (`:634-643`) makes one staged edit (in `a.py`, which the
  round's patch also changes), one unstaged edit and an untracked note.
  `_in_checkout()` (`:354-359`) picks the git calls made in the target checkout, so the
  flow's own worktree sweep after the run does not count as a reset or clean there.
- Item 1: `test_e_a_refused_commit_leaves_the_target_checkout_as_it_was_found` (`:658`):
  checkout on `main` with the edits above, a pre-commit hook refuses the commit → checkout
  as found (staged still staged, `fix/50` where the first publish left it); after the hook
  is gone, `pdca publish` pushes and the checkout is again as found. And
  `test_e_a_refused_push_leaves_a_pr_branch_checkout_where_it_was` (`:694`): checkout on
  `fix/50` as `gh pr checkout` leaves it, with a commit of its own and the edits, the host
  refuses the push → `fix/50` still at its own commit, edits staged or not as found; the
  retry pushes a commit whose parent is `pinned_head` (not the checkout's own commit) and
  leaves `fix/50` where it was.
- Item 2: `test_i_signoff_accept_with_a_stub_publisher_prints_the_rounds_plan` (`:1069`)
  and `test_i_signoff_accept_with_a_real_publisher_pushes_the_round` (`:1090`). The flow
  leaves the round at its sign-off (`round_decided = False`, `:1054-1067`), then
  `cli.main(["signoff", "50", "--accept", ...])` runs. Stub: the plan is printed (shared
  `_the_plan`, `:1038`), nothing is drafted, stashed, checked out, committed, pushed or
  written, exit 1 with the round's line. Real: one commit on `pinned_head`, both records
  written, exit 1, the line names the commit.
- Item 3: `test_t4_refusing_the_rounds_commit_message_pushes_nothing` (`:934`; the row is
  `T4_CHECK`, `:108`, declared at the round's sign-off so only the round's publish runs it):
  the row is shown the round's freshly drafted message (it logs the subject), refuses it →
  stop line names the T4 gate, nothing stashed, checked out, committed or pushed, no
  `pushed` entry; with the row passing it, `pdca publish` pushes that same text, not
  drafted again.
- Item 4: `test_e_a_stash_that_exits_0_and_leaves_edits_stops_before_any_reset_or_clean`
  (`:800`, set-up `:783`): a real submodule with an edit inside, plus the edits above. The
  stash exits 0 (the line says "it still holds M lib", which is only said after an exit 0),
  no step runs in the checkout (no fetch, detached checkout, apply or commit) and nothing
  is reset or cleaned, the edits the stash took are popped back as found, the submodule's
  edit is still there, nothing recorded.
- Item 5: `test_l_a_publish_record_that_cannot_be_read_pushes_nothing` (`:872`):
  `publish.json` cut short at the round's sign-off → "reading publish.json" fails, nothing
  pushed, no `pushed` entry, `publish.json` byte-identical, no publisher run.
- The addition: `test_e_a_stash_entry_no_longer_on_top_is_kept_not_someone_elses_popped`
  (`:730`): a real pre-push hook stashes a file of its own and refuses → the hook's entry
  stays on top, ours under it, one line names ours and how to apply it, nothing of the
  hook's lands in the checkout; doing what the line says puts the edits back as found.
- Changed for the detached checkout: `test_m_host_ci_certifies_pinned_head_and_the_delta_even_with_the_branch_moved`
  (`:905`) finds the round's commit in the checkout's reflog instead of reading `fix/50^`;
  the dry-run checks (`_the_plan`) look for `checkout --detach <pinned_head>` and the
  `--index` restore; the mid-merge case (`:769`) looks for any step (`fetch`, `--detach`,
  `-B`, `apply`, `commit`) or a reset, clean or pop, where it looked for `-B`, `apply`,
  `commit` and `pop`.

`template/tests/test_merge_remark_round_open.py` (#921's test): the case that said the
sign-off never publishes a round is now
`test_m_signoff_accept_on_a_live_round_publishes_it_as_pdca_publish_does` (`:1397`): its
`gh` stub lists no open PR, so the sign-off's publish stops at the open-PR lookup, its line
names `pdca publish 50`, the sign-off adds no line of its own, nothing is pushed or checked
out. The module docstring says so (`:15-31`).

## Ruled out (with cost)

- **Keep `checkout -B <branch> <pinned_head>` and put the branch back afterwards.** About
  15 more lines than the detached checkout (which is one changed step plus a 3-line
  comment): read `refs/heads/<branch>` before the steps (2 lines), and in the finally a
  helper that leaves the branch (`checkout --detach`), then `update-ref` it to the old commit
  or `update-ref -d` it when it did not exist (about 12 lines with its docstring), called
  before `_restore_round`. It would also have to run after a successful push, or the
  extended `_checkout()` check after the retry fails (the branch would sit at the pushed
  commit). And it only puts back what it moved: while the publish runs, hooks see the
  branch moved, a kill between the checkout and the finally leaves `fix/50` at
  `pinned_head` (the checkout's own commit dropped from it), and `checkout -B` fails
  outright when `<branch>` is checked out in another worktree of the same repo. The
  detached checkout removes the cause instead of undoing it.
- **Fix `_restore_worktree` for every publish path** (`--index` there too). One word at
  `publish.py:1502`, but it changes the new-PR and stacked paths, which the
  carry-forward did not ask for, in a file the brief lists #843, #844 and #782 as
  conflicting on. The round has its own `_restore_round`.
- **Testing item 4 with a stubbed `git stash`** (the `gh`/`git` stub answering 0 and doing
  nothing). Simpler, but a dirty submodule is the real case git has, so the test uses it.
- **Signoff dry run only under a stub publisher, nothing under a real one**: see "Two calls
  the human should confirm".

## Refuting my own test

- **(a) Genuine red? Yes, three ways.**
  - C4's red leg (production hunks reverted to `ef54eff`, tests kept): see Runs. Every case
    of the publish file fails (the round never opens for bot threads on the base, the
    brief's falsifiability).
  - Against v4's production code with these tests (production files swapped to
    `iteration-v4/patch.diff`'s, then restored and checked byte-equal to `patch.diff`): 7
    failures + 1 error in the publish file and 1 failure in #921's file, each at the
    assertion the item is about. Refused commit and the submodule case: the staged `a.py`
    came back unstaged (index entry differs). PR-branch checkout: `fix/50` no longer at
    the checkout's own commit. Both sign-off cases and #921's sign-off case: the sign-off
    exits before any publish. Unreadable `publish.json`: v4 pushed, then failed the write.
    Stash-top case: v4 popped the hook's entry (one entry left). Plan check: `checkout -B`,
    no `--index`. The T4 case passes on v4, which already had that check (the next point
    shows the case binds it). The mid-merge case is v4's own, and passes on v4 as it should.
  - One-change mutations of my code, each reverted after: no refusal when the stash left
    edits → the submodule case fails; discard even then → it fails; the round's T4 check
    removed → the T4 case fails; `pop` without `--index` → both checkout cases fail;
    `checkout -B` back → both checkout cases fail; no `publish.json` check → its case
    fails; pop whatever is on top → the stash-top case errors.
- **(b) Production path? Yes.** `flow.flow_ids` with the real driver, worktrees, merge step,
  `open_round` and `publish.publish` → `_publish_round` running real git against a bare
  origin; `cli.main` for `publish` and `signoff`. Stubbed: the model leaves, `gh` (the
  host), the first attempt's publish (`flow._publish_bundle`, a plain push of a new branch),
  `merge._sleep`.
- **(c) Fixture includes the fault? Yes.** Staged edits and a PR-branch checkout with its
  own commit: real git state in the target checkout. Refused commit and push: a real
  pre-commit hook and a real pre-receive hook. A stash that exits 0 but leaves edits: a
  real submodule with an edit in it. A stash entry no longer on top: a real pre-push hook
  that stashes. Unreadable `publish.json`: the real file cut short. T4: a real row run by
  `_t4_passes` on the round's own text.

## Runs (the instance's gate scripts, `PDCA_WORKTREE` / `PDCA_BUNDLE` set)

- C4 `./engine/scripts/run-verify.sh` on the final `patch.diff` → `PDCA-EVIDENCE: C4 PASS —
  red without the fix, green with it`. Green: `test_merge_remark_round_open` 61 OK,
  `test_merge_remark_round_publish` 39 OK. Red (production hunks reverted, tests kept): 61
  ran, 47 failures + 5 errors; 39 ran, 39 failures. No load failure. Worktree checked
  byte-equal to base + `patch.diff` after the gate. Log: `.c4-run.log` in the bundle.
- T3 `./engine/scripts/run-suite.sh` → `PDCA-EVIDENCE: root suite OK, driver suite OK`
  (root 52 OK in 190 s, so copier rendered the changed `pdca.toml.jinja`; driver 3101 OK,
  2 skipped). It ran before two last edits: a docs wording change in
  `docs/07-crosscutting.md` (no suite reads that page) and two narrowed assertions in the
  submodule and mid-merge cases (both green in the C4 run above). No production code
  changed after it. Log: `.t3-run.log` in the bundle.
- T2 `./engine/scripts/run-docs-check.sh`, after the docs edit → `docs lint clean, site
  render + link audit clean` (70 pages).
- While working, the two round test files and single cases were run the way
  `run-verify.sh` runs them (`cd template && PYTHONPATH=src python3 -m unittest
  tests.<module>`), always under `timeout`.

Commit-ready: the target has no formatter, linter or commit-hook config (no
`.pre-commit-config.yaml`, no `core.hooksPath`, no hooks in `.git/hooks`, no ruff, flake8 or
black in its workflows, which are docs, DCO, render and triage checks). Every added Python
line is within the 100-column convention (checked with awk over the added lines). The round
publish signs off its commit with `-s`, which the DCO workflow needs.

Size: `patch.diff` is 193,754 bytes, about 189 KB (v4: 169 KB), over `[driver.size_signal]
patch_kb = 125`; the v3 and v4 sign-offs chose to keep one bundle. Per file (numstat): the
new test +1212 (v4: +943), #921's test +144/-117, `publish.py` +344/-10 (v4: +302/-10),
`remark_round.py` +169/-95, `cli.py` +17/-6, everything else under 50 lines each. This
attempt's own growth over v4: 269 lines in the new test (seven new cases and their
set-ups) and 10 in #921's, 54 production lines (`publish.py` +42, `cli.py` +12), 7 docs
lines.

## For the human at sign-off

- No external dependency was missing; nothing to declare.
- The two calls above (detached checkout; sign-off pushing under a real publisher).
- After a push whose record write failed, later readers of `remark_round.line` (Q's hold
  line in a later run, `merge._merge_one`'s refusal) still say "`pdca publish <id>` pushes
  it": nothing records the push (no recovery code, human decision). A re-run is refused by
  git (non-fast-forward on `pinned_head`) and records nothing. Unchanged from v4.
- The brief asks for #840 and #922 to be annotated on the tracker before publish. Not done
  here (not the builder's step).
- The two gate logs of this attempt are in the bundle as `.c4-run.log` and `.t3-run.log`.

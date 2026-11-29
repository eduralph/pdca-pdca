# Build notes — issue 922 / merge-mode-remark-round-publish (attempt 6)

Target: eduralph/pdca-harness @ main, folded base `ef54eff` (main + #921), worktree
`/home/eddie/pdca/pdca-harness.pdca-wt`. Every `path:line` below is on the patched tree.

## What this attempt is

The v5 sign-off kept the design and the brief and named three gaps in the round publish,
each to get a test that goes red when it is broken. So I started from
`iteration-v5/patch.diff` (it applies cleanly on `ef54eff`) and changed only what those three
items need, plus the test edits they force. Everything else (the review-bot rule,
`review_bots`, the hold line, `line`, `pushed`, the record writes, the detached checkout, the
stash and restore, the sign-off publish, the no-change round) is v5's, described in
`iteration-v5/build-notes.md` and the earlier notes. This attempt's own change over v5
(`git diff --numstat` from v5's tree to this one): `publish.py` +73/-15, `flow.py` +13/-2,
`docs/07-crosscutting.md` +19/-10, the test +172/-13.

## The three carry-forward items

1. **Certified tree == pushed tree (C5).**
   - After the commit and before the push, the commit is checked
     (`template/src/pdca_harness/publish.py:805-810`) by the new `_round_commit_problem`
     (`publish.py:893-924`): the commit must have exactly one parent, `pinned_head`, and the
     tree of `pinned_head` + `patch.diff`. That tree is made in a scratch index
     (`GIT_INDEX_FILE` in a temporary directory: `read-tree <pinned>`, `apply --cached
     patch.diff`, `write-tree`, `:912-919`). It is the same tree `worktree.for_publish` gives
     host CI (a worktree at the pinned commit plus `git apply patch.diff`,
     `worktree.py:597-642`), and no hook and no file in the checkout can reach it. If the
     commit differs, the step "checking the round's commit" fails like any other step:
     nothing is pushed or recorded, and the `finally` block drops the round's leftovers and
     restores the checkout (`:816-823`). The stop line names both trees.
   - It always runs, host CI declared or not: the pushed tree must be the accepted one either
     way. It also catches other ways the commit could drift from `patch.diff` that the hook
     test does not exercise: a new file at an ignored path (`git add --all` skips it), a
     mode change lost to `core.fileMode = false`, a gitlink change (worktree `git apply`
     skips those). Each now fails closed instead of being pushed short.
   - The parent check is about 7 lines (`publish.py:900-906`). The brief's criterion is
     "parent is `pinned_head`", and it also stops a commit some hook rewrote after the fact.
   - The dry-run plan shows the check (`publish.py:753-755`). The comment above host CI no
     longer says the commit holds the certified tree by construction (`:780-783`), and the
     docstring lists the check (`:637-650`).
2. **An ignored file at a path the pinned commit tracks (T5).**
   - The checkout step is now `git checkout --detach --no-overwrite-ignore <pinned_head>`
     (`publish.py:720-724`). By default git overwrites ignored files on checkout. The
     restore's checkout back to the original ref then deletes the file, because the round's
     commit tracks it and that ref does not. With the flag, git refuses ("The following
     untracked working tree files would be overwritten by checkout: … Aborting") before
     changing anything. The step fails with that message, nothing is pushed or recorded,
     and the checkout is restored. I chose refusing over saving and restoring the file (cost
     under "Ruled out"), which the sign-off allowed ("Refuse before checkout … or save and
     restore it").
   - Untracked files that are not ignored were already safe at such a path (`git stash -u`
     takes them, the pop puts them back). The test keeps one (`e.txt`) as a guard. An ignored
     file at a path the round's patch creates was already safe too: `git apply` refuses
     ("already exists in working directory"), and `clean` without `-x` never removes ignored
     files.
   - The wording the sign-off named: the push comment (`publish.py:730-732`) and the
     dry-run's push line (`:757-759`) now say the host takes a plain push only as a
     fast-forward, so only while the branch ends at `pinned_head` or an older commit of it.
     The docstring says the same (`:645-646`), and so does `docs/07-crosscutting.md:1208-1211`
     (the line the sign-off cited, `:1201` on v5): changes by others show up only as a
     failure, except a branch reset back to an earlier commit of the round's head, which the
     push moves forward. The docs paragraph also gains the ignored-file refusal and the
     commit check (`:1193-1201`), and "a branch someone moved" became "moved on".
3. **The flow's stop line when the round publish raises.**
   - `flow.py:3604-3616`: `rc is None` (what `_isolate` returns after printing the error) now
     has its own text: "its publish raised an error (see above), so its commit may or may
     not be on the PR: check the `pushed` entry in issue_<id>/remark-round.json, and the PR's
     branch, before running `pdca publish <id>`". A non-zero code keeps "the publish line
     above says what to do" (every non-zero return of `_publish_round` prints a line).
   - I added "and the PR's branch" to the sign-off's wording. A raise between the push and
     the first record write (inside `_restore_round`, say, or a record write raising
     something other than `OSError`/`ValueError`, which is the test's case) leaves the commit
     on the PR with no `pushed` entry, so the entry alone cannot tell. A re-run then builds a
     second commit on `pinned_head`; git refuses it as a non-fast-forward and nothing is
     recorded. That is harmless, but confusing without the hint.
   - Docs: one sentence (`docs/07-crosscutting.md:1205-1207`).

## Tests

`template/tests/test_merge_remark_round_publish.py` is v5's file plus three cases (42 in all):

- Item 1: `test_c5_a_formatter_commit_hook_cannot_change_what_is_pushed` (`:717`). Host CI is
  declared (a command that records the tree it ran in). At the round's sign-off a real
  formatter pre-commit hook (`FORMAT_HOOK`, `:124-133`: rewrites the round's line in `a.py`
  and runs `git add a.py`; a `/bin/sh` hook running that script, `:703-715`) is set through
  `core.hooksPath`, and the checkout gets edits of its own. Checked: host CI's tree is
  `pinned_head` + `patch.diff`. The commit the publish made
  (read from the reflog) is on `pinned_head`, its tree is not the certified one, and its
  `a.py` holds the formatted line. Origin's tip is still `pinned_head` and no `git push` ran.
  The stop line names "checking the round's commit" and both trees, nothing is recorded, and
  the checkout is as found. With the hook removed, `pdca publish` pushes a commit whose tree
  is `pinned_head` + `patch.diff`, without the formatted line, and the checkout is again as
  found.
- Item 2: `test_t5_an_ignored_file_where_the_pr_head_has_one_is_never_overwritten` (`:799`).
  P's first fix adds `d.txt` and `e.txt`, so P's PR head tracks both and main does not. The
  build stub now writes a new file when an edit is a string, with `git add -N` so that
  `git diff HEAD` shows it (`:264-267`). At the round's sign-off the checkout (on main) gets
  `d.txt*` in `.git/info/exclude`, its own `d.txt` (ignored) and `e.txt` (untracked), and the
  usual local edits. Checked: `git check-ignore` says `d.txt` is ignored and `e.txt` is not;
  the checkout is as found, both files with their own text; nothing is pushed; the stop line
  names the checkout step and git's "would be overwritten by checkout: / d.txt /"; nothing is
  recorded. Then `d.txt` is moved to `d.txt.mine` (still ignored, and at a path no commit
  has): through a push the host refuses and then the push that goes through, the checkout
  stays as found, `d.txt.mine` and `e.txt` included.
- Item 3: `test_g_a_round_publish_that_raises_gets_a_stop_line_of_its_own` (`:1298`).
  `remark_round.record_pushed` raises `RuntimeError` in the flow's own round publish, after
  the push. Checked: the commit is on the PR on `pinned_head` with no `pushed` entry;
  `_isolate`'s line is printed once; publish printed no `publish: issue_50 — …` line at all;
  the stop line after it says the publish raised, "may or may not be on the PR", and names
  the `pushed` entry in `issue_50/remark-round.json` and `pdca publish 50`; it does not say
  "the publish line above" or "pushes it"; the run is non-zero and Q is not built.
- `_the_plan` (`:1161`), used by the dry-run and stub sign-off cases, now wants the
  `--no-overwrite-ignore` checkout, the commit-check line, and a fast-forward line naming the
  older commit, and no longer accepts "still ends at pinned_head".
- `_checkout()` (`:637-653`) also reads `d.txt`, `d.txt.mine` and `e.txt` when they exist.
- In the two new checkout cases the outcome is asserted before the stop line, so a broken
  fix fails on the damage itself (a pushed commit, a deleted file), not on a missing line.

`template/tests/test_merge_remark_round_open.py` (#921's test) is unchanged from v5.

## Ruled out (with cost)

- **Save and restore the ignored file instead of refusing.** It would need: the ignored
  files left after the stash (`git ls-files --others --ignored --exclude-standard -z`);
  those at a path `pinned_head` tracks, or under a path it tracks as a file
  (`git ls-tree -r --name-only -z <pinned>`, plus each listed path's parent directories, for
  a tracked `build` against an ignored `build/x`); stashing them as a second entry
  (`git stash push --all --pathspec-from-file=- --pathspec-file-nul`); and popping both
  entries in order in `_restore_round`, each with v5's top-of-stash check, and a message for
  each way that fails. My estimate is 35 to 45 lines, plus a second stash entry to reason
  about after a kill. The refusal is one flag and a 4-line comment, and git's own check also
  covers the file-against-directory cases the path matching would have to get right by hand.
  The brief's default rule (stop at the failing step, never repair) points the same way.
- **`git stash push --all` for the whole checkout** (ignored files too). One word, but it
  would stash every ignored file of the target checkout (build output, virtualenvs,
  `node_modules`), which can be gigabytes and in use by running tools, and pop them all back
  afterwards.
- **Item 1 against the real index** (`git write-tree` just before the commit, compared with
  `HEAD^{tree}` after it). About 6 lines fewer, no scratch index. It catches a hook that
  stages files, but not a new file `git add --all` drops as ignored, a lost mode change or a
  skipped gitlink: the commit would still differ from what host CI certified. The scratch
  index takes the tree from `patch.diff` itself.
- **Reading the certified tree from host CI's run.** It exists only when host CI is
  declared, and the check must hold without it.
- **Pushing `<sha>:refs/heads/<branch>` instead of `HEAD:<branch>`.** git resolves the
  pushed commit before a pre-push hook runs, so the checked commit is the pushed one either
  way, and the brief names `HEAD:<branch>`. No change.
- **Running `_discard_round` after a successful push too.** A hook that leaves unstaged edits
  after a good commit would make the restore's checkout fail, loudly, with the stash entry
  named. That is v5's behaviour and outside the three items, so I left it.

## Refuting my own test

- **(a) Genuine red? Yes, three ways.**
  - C4's red leg (production hunks reverted to `ef54eff`, tests kept): 61 ran, 47 failures
    + 5 errors in #921's file; 42 ran, 41 failures + 1 error in this file; no load failure;
    `PDCA-EVIDENCE: C4 PASS`. On the base the round never opens for bot threads, so this
    leg alone does not show the three new cases bind their items. Hence the next two.
  - Against v5's production code with these tests. I built a patch from v5's tree to this
    one (git trees only, nothing written to the checkout's files) and ran it through
    `run-verify.sh`, so its red leg reverts exactly this attempt's production hunks. 5 of 42
    fail, each at the assertion it is about; the other 37 pass on v5:
    - formatter case: origin's tip is the hook-changed commit, not `pinned_head`
      (`'0dde816…' != 'c296247…'` at `:732`). v5 pushed what the hook made.
    - T5 case: the checkout is not as found, `d.txt` is gone (`:815`). v5's checkout
      overwrote the ignored file and the way back deleted it.
    - raise case: v5's stop line says "its publish stopped; the publish line above says what
      to do" (`:1321`).
    - the two plan cases (refused push retried; stub sign-off): v5's plan has
      `checkout --detach <sha>` without the flag (`:1170`).
  - One-change mutation: only the old push wording put back (the checkout flag kept). Only
    the two plan cases fail, at the fast-forward assertion; 40 pass. (Run before the last
    test edits, which did not touch `_the_plan`.)
- **(b) Production path? Yes.** `flow.flow_ids` with the real driver, worktrees, merge step,
  `open_round` and `publish.publish` → `_publish_round`, running real git against a bare
  origin; `cli.main` for `publish`. Stubbed: the model leaves, `gh` (the host), the first
  attempt's publish (`flow._publish_bundle`, a plain push of a new branch), and
  `merge._sleep`. The hook runs inside real git. In the raise case only
  `remark_round.record_pushed` is replaced, to make it raise; the code under test there is
  the flow's handling of that raise.
- **(c) Fixture includes the fault? Yes.** A real pre-commit hook that formats and stages:
  the commit it produced really holds the formatted line, asserted from the reflog. A real
  ignored file (`git check-ignore` asserted) at a path the real pinned head tracks (`git show`
  asserted). A real exception inside the real round publish after a real push (the commit
  asserted on origin).

## Runs (the instance's gate scripts, `PDCA_WORKTREE` / `PDCA_BUNDLE` set)

All on the final files unless noted.

- C4 `./engine/scripts/run-verify.sh` on the final `patch.diff` → `PDCA-EVIDENCE: C4 PASS —
  red without the fix, green with it`. Green: `test_merge_remark_round_open` 61 OK,
  `test_merge_remark_round_publish` 42 OK. Red (production hunks reverted to `ef54eff`, tests
  kept): 61 ran, 47 failures + 5 errors; 42 ran, 41 failures + 1 error. No load failure. The
  worktree was checked byte-equal to base + `patch.diff` after the gate. Log: `.c4-run.log`.
- The v5 comparison above: the same script with the v5-to-final patch as the bundle's
  `patch.diff` for that one run, then `patch.diff` regenerated from the worktree and checked
  byte-equal to `git diff ef54eff` there.
- T3 `./engine/scripts/run-suite.sh` → `PDCA-EVIDENCE: root suite OK, driver suite OK`. Root
  52 OK in 184 s, so copier rendered the template (unchanged `pdca.toml.jinja` here, changed by
  v5). Driver 3104 OK, 2 skipped (v5: 3101; the 3 new cases). Log: `.t3-run.log`.
- T2 `./engine/scripts/run-docs-check.sh` → `docs lint clean, site render + link audit clean`
  (70 pages), after the last docs edit.
- C5 `./engine/scripts/run-prod-path.py` → `1 added driver-suite test(s) import the production
  package 'pdca_harness'`.

Commit-ready: the target has no formatter, linter or commit-hook config (no
`.pre-commit-config.yaml`, no `core.hooksPath`, only sample hooks in `.git/hooks`, and no
ruff, flake8, black, pylint or mypy in `.github/workflows/`). No added Python line is over
100 columns. The only added lines over 100 are the two `docs/09-configuration-reference.md`
table rows from v5; that file already has 84 such lines (single-line table rows). The round
publish signs its commit off with `-s`, which the DCO workflow needs.

Size: `patch.diff` is 208,913 bytes, about 204 KB (v5: 189 KB), over `[driver.size_signal]
patch_kb = 125`; the v3, v4 and v5 sign-offs chose to keep one bundle. Of this attempt's
growth, about three quarters is the three new cases and their set-ups.

## For the human at sign-off

- No external dependency was missing; nothing to declare.
- Two judgment calls: refusing (not saving) an ignored file in the way, and adding "and the
  PR's branch" to the raise line (both reasoned above).
- I wrote one file outside the roots by mistake: `/tmp/.c4-v5-unused`, the log of the first
  v5-comparison gate run (I meant a dry check and ran the gate). It is only a log. I did not
  remove it, since cleanup is not mine to do.
- To run the v5 comparison I briefly overwrote this bundle's `patch.diff` with the comparison
  patch (a copy of mine was kept as `patch.diff.mine-tmp`, then moved back over it, so no
  extra file is left). The final `patch.diff` was regenerated from the worktree after, and
  checked byte-equal to `git diff ef54eff` there.
- Left as the v5 sign-off said: the records-PR push / `gh pr create` under
  `[records].mode = "pr"`, relying on the host's conversation-resolution rule for the merge,
  and login-only bot matching.
- The brief asks for #840 and #922 to be annotated on the tracker before publish. Not done
  here (not the builder's step).
- Gate logs of this attempt are in the bundle as `.c4-run.log` and `.t3-run.log`.

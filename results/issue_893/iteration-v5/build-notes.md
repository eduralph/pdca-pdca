# Build notes — issue 893, iteration 5: the carry brings a continued line up to date with the base

Target: `eduralph/pdca-harness` @ `main`, worktree base `43b112c` (= `origin/main`). All
`path:line` below are on the patched tree unless marked otherwise.

This round starts from iteration 4's patch (`iteration-v4/patch.diff`, which applies cleanly to
`43b112c`) and does only what the iteration-4 carry-forward asks: the three round-4 findings,
each with a regression test. The design, the two-attempt rule and the existing tests are
unchanged. `flow.py`, `merged.py`, `test_flow_merged_prereq_on_line.py` and
`test_stack_squash_merge.py` are byte-identical to iteration 4. Everything the iteration-1 to
iteration-4 notes say about the mechanism still holds.

## 1. Buffered output lost when the switch to the line as found fails

Cause: iteration 4 emptied the buffer (`kept.said = []`) before it read the refreshed tip,
reset the tree and checked out the line as found. If that checkout failed, `_Kept.stopped`
printed an empty buffer, so a line the refreshed passes had already said (for example
`merged: could not read PR state for G …`) was lost.

Fix: `kept.said = []` now runs only after the checkout of the line as found succeeds
(`template/src/pdca_harness/integrate.py:909-911`). Until then `kept.said` is still the
refreshed attempt's list (`:894`), so a stop anywhere in the switch (the tip read `:903-907`,
the tree reset `:908`, the checkout `:909-910`) prints what that attempt said. No warning is
printed in that case when the refresh was not yet judged (`note` empty), as before. Net code
change: one line moved, one comment reworded.

Test: `test_a_fold_that_stops_leaving_the_refreshed_line_says_what_it_heard`
(`template/tests/test_flow_continued_line_refresh.py:921`). The reviewer's setup: W and G on
the line, X conflicting with W on any line, G's PR merged with a merge commit and its branch
deleted, the host answering the carry's own check of G once and then failing. The refreshed
line leaves X and G off, so the line as found is tried next. `integrate._git` (through the
file's existing `_fails_once` helper, `:588`) returns 1 for exactly one call: the
`checkout -B <line> <old>` made while HEAD has `origin/main`, i.e. the switch off the
refreshed line. The test asserts that call was hit once, that the host failed for G exactly
once (on the refreshed line), that every clean id is held with `could not start <line> off
<old>` and nothing is pushed, and that ONE `merged: could not read PR state for G` line is
printed, with no warning.

## 2. The "refresh dropped" warning printed before the push

Cause: the warning said "This fold continues it …" before `git push`. When origin then
refused the push (#591), the fold raised, nothing was pushed, and `_Kept.stopped` stayed
silent because `warned` was already True. That contradicts the docs
(`docs/07-crosscutting.md:985-987`: a fold that stops still prints that one line, saying the
fold stops and pushes nothing).

Fix (`integrate.py`):

- The all-skipped case still warns before its `continue` (`:977-980`): nothing is pushed
  there, so there is no push to fail.
- Otherwise the warning is printed after the push succeeds (`:996-1001`). When the push is
  refused (`:987-995`), the exception leaves through the target's exit stack, and
  `_Kept.stopped` (`:449-455`, registered at `:880`) prints the one warning ending "This fold
  stops on an error and pushes nothing."
- The same applies to anything that raises after the passes (`_built_on_skipped`, the clash
  judgement): those already went through `stopped`.
- Net: +1 line. `has` and `behind` are still computed before the push, unchanged.

Test: `test_a_refused_push_after_a_dropped_refresh_says_the_fold_stops` (`:550`). The (ii)
conflict: W's change to base.txt is on the line, and main changes base.txt, so the refresh is
dropped up front. A fixup on W's PR gives the line as found a real new merge, so the push is
a real update that origin could refuse. The test's `subprocess.run` stub returns 1 for a push
of the line's branch (`self.refuse`, `:90`, `:159-160`); everything else is real git. The test
asserts a line push was tried, ONE warning naming `base.txt (issue_W)` that ends with the stop
sentence, W held with `could not push <line> to origin`, nothing carried, origin's tip still
`old`, and D held.

Why the stub refuses at the process boundary and not with a real `pre-receive` hook in the
bare origin: a hook would also work for this update, but it depends on hook execution in the
test environment (a global `core.hooksPath` would silently switch it off). The stub returns
exactly what a refused `git push` returns to `_git`, and the production `_git` → raise →
`stopped` path runs unchanged.

## 3. The removal warning when the removed file came from the base

Cause: a refresh merges the base onto the line, but the line's cut point (`_cut_point`) never
moves past it. So when the base later deletes or renames a file it added after the cut (or
reverts another change of its own made after it), the next refresh's merge puts that file back
to its content at the cut point, and `_undone_paths` reports it as removed work. Iteration 4
worded this exactly like a reverted PR: "(a revert on origin/main?) … drop the bundle whose
work it is … deleting <line> on origin would build on origin/main without that work". No
bundle owns that file, it was no revert, and deleting the line is the only way out, which the
warning told the user to avoid.

Fix (`integrate.py:1867-1885`): when no undone path is attributed to any bundle (`whose`
empty), the warning says the file came onto the line from origin/main, not from a bundle,
that origin/main has since deleted, renamed or reverted it, and that deleting `<line>` on
origin loses no bundle's work and is the way out. The cut-point mechanism is not touched
(that stays with sibling #894).

### A guard I added, and why: `whose` empty does not always mean "the base's"

The carry-forward describes `whose` empty as "the removed path came from the base". That is
true when every bundle's commits could be read, but not always. `_owned` (`:2112-2129`) names a
bundle only if it can read its tip: its branch on origin, or, for a gone branch, the head its
PR merged with, which comes from the host (`merged.merged_head`). When the host fails, that
bundle's commits are not read, and its paths are named for no bundle.

Concrete case (pinned by a test, below): G is on the line; main merged G's PR with a merge
commit, G's branch was deleted, and main then reverted that merge. The host answers the
carry's own check of G, then fails. The refresh's removal check cannot read G's commits, so
`g.txt` has no bundle and `whose` is empty. Without a guard, the new wording tells the user
that `g.txt` came from origin/main and that deleting the line loses no bundle's work. Both are
false: `g.txt` is G's work, and deleting the line loses it. That is the #623 loss the brief's
"Invariant to restore" forbids. I checked this by mutation (below): with the guard removed the
warning says exactly that.

So the new wording is used only when `whose` is empty and every owner's commits were read:

- `_owned` gets an optional `unread` list (`:2112-2115`), filled with each owner whose tip
  could not be read (`:2128-2129`).
- `_undone_paths` passes it through (`:2068-2071`, `:2088-2089`, `:2109`).
- `_refresh_line` passes a list and checks it (`:1867-1869`, `:1879`).
- Otherwise the cautious wording from iteration 4 stands (`:1886-1893`). That includes an
  unread owner that never touched the path. This is too cautious but never false. `unread`
  also catches a gone branch whose PR closed without merging (`merged_head` returns None for
  it). Deleting the line would lose that bundle's work too, so the cautious wording is right
  there.

Cost: 6 lines of code. Nothing reads `unread` except `_refresh_line`; every other caller
(`_take_in_base`, `_keep_merge`, `_last_changed`) passes nothing, so the judgement of what is
removed and whose it is does not change. The brief says to judge with "the existing
`_undone_paths` (:1565, unchanged)". The judgement is unchanged; the function only reports one
more fact it already computes. The reviewer may want to weigh that reading.

Alternatives I ruled out:

- **Trigger on `whose` empty alone.** This is the literal carry-forward, and it gives the false
  "loses no bundle's work" claim above.
- **Treat any owner whose branch is gone as unknown.** A cheaper host-free check (about 2
  lines in `_refresh_line`), but too cautious: after merges, gone branches are common, and then
  the base-file case would fall back to the old misleading wording in ordinary use.
- **Judge provenance on the line.** Use the first-parent commit that brought the path, and
  call it the base's when that commit is a base merge. This is about 12 lines and still wrong
  in a narrower case: an unread bundle's file the base later edited and then removed.

### Docs

- `docs/07-crosscutting.md:996-1000`: a sentence for the case where the file came from the
  base, with the way out. It says this wording appears only when the run could read every
  bundle's commits (the guard above).
- `docs/07-crosscutting.md:1020-1026`, the known limits:
  - The trigger is any delete or rename of a file the base added after the cut point, or a
    revert of another of its own changes, not only "a revert".
  - Every later refresh of that line is dropped, not only the next, until that point moves
    (#894) or the line is deleted.
  - The warning says the file came from the base and gives deleting the line as the way out.

### Tests

- `test_a_file_the_base_added_then_deleted_is_said_to_come_from_the_base` (`:372`). This is
  the adversary's sticky setup.
  - Main adds tmp.txt after the line was started. Re-run 1 (drives D) keeps the refresh: no
    warning, and D is built on a tip that has main's add.
  - Main then deletes tmp.txt with a plain `git rm` (no revert). Re-run 2 (drives E; same
    batch `[W, D, E]`, so same line) drops the refresh.
  - The test asserts ONE warning naming tmp.txt with "came onto the line from origin/main,
    not from a bundle" and "deleting <line> on origin loses no bundle's work and is the way
    out", and none of the revert wording. W is carried and E is built.
- `test_a_path_whose_bundle_the_host_cannot_name_keeps_the_revert_steps` (`:402`). This is the
  guard's case above. It asserts the cautious wording ("would remove folded work", "deleting
  <line> on origin would build on origin/main without that work"), no "loses no bundle's
  work", D built on the line as found, and `g.txt` still on that tip.

Conflict with the brief, recorded for sign-off: the brief's Test-file field says "Do NOT pin
the over-refusal cases listed as known limits (a base reverting its own post-cut change …) —
child-2 changes them". The iteration-4 carry-forward asks for exactly such a test (main
adds a file, re-run keeps the refresh, main deletes it, re-run 2 drops it with the new
wording). I followed the carry-forward, since it is the later and more specific instruction.
The test's comment says #894 will change the drop itself. When #894 moves the cut point past a
kept refresh, re-run 2 will keep the refresh, and #894's patch must update this test: the
wording assertions would then move to a case that still drops, or go.

## Proof the new tests bind this round's fixes

All runs used the gate's own invocation (`cd template && PYTHONPATH=src
<instance venv>/python3 -m unittest <module>`), each under `timeout`.

- Against iteration 4's production code (this round's tests, iteration 4's `integrate.py`):
  3 of the 4 new tests fail, each on its own finding.
  - Switch failure: `0 != 1` lines of `merged: could not read PR state for G`. Its earlier
    assertions passed there, so the fixture really reached the failing switch: the switch was
    hit once, the host failed once for G, and every clean id was held with the checkout
    error.
  - Refused push: the warning ends "This fold continues it from its tip on origin without
    origin/main."
  - Base file: the old revert wording.
  - The guard test passes there, as it should: iteration 4 only has the cautious wording.
- Each fix undone alone, on this round's code, then restored from a saved copy (checked with
  `cmp`). Each turns exactly its own test red, and the other 33 stay green:
  - `kept.said = []` moved back before the switch → only the switch-failure test fails
    (`0 != 1`).
  - The warning moved back before the push → only the refused-push test fails (no stop
    sentence).
  - The guard removed (`if not whose:`) → only the guard test fails. Its warning then reads
    "merging it would remove g.txt (…): it came onto the line from origin/main, not from a
    bundle, … deleting <line> on origin loses no bundle's work", the false claim this guard
    prevents.

## Runs (the project's gate scripts, from the instance root, `PDCA_BUNDLE` / `PDCA_WORKTREE` set, each under `timeout`)

- **C4 `run-verify.sh` on the final `patch.diff`: C4 PASS.**
  - Green leg: 34 / 10 / 117 OK (the new file, `test_flow_merged_prereq_on_line`,
    `test_stack_squash_merge`).
  - Red leg (production hunks reverted): 31 of 34 fail, 2 of 10, 12 of 117. All are
    assertion failures: 0 `ERROR:` lines and no `_FailedTest`, so no import failure.
  - All 4 new tests are among the 31.
  - The 3 new-file cases green on the red leg are the same ones as in iteration 4, the ones
    the brief pins as unchanged: (vi) `test_a_line_that_has_the_base_gets_no_new_commit`,
    (x) `test_a_re_run_with_no_carry_starts_the_line_fresh_with_no_refresh`, and
    `test_a_line_not_known_to_lack_the_merge_keeps_the_delete_step_alone`.
- **T2 `run-docs-check.sh`:** docs lint OK, 70 pages rendered, link audit OK. `run-host-ci.sh`
  runs the same two checkers. I also ran the target CI's other two docs checks directly:
  `.github/docs-check/docs_links.py` (629 relative links, 0 broken) and `adr_index.py`
  (14 ADRs, 0 problems).
- **C5 `run-prod-path.py`:** the added test imports `pdca_harness`.
- **T3 `run-suite.sh`:** root suite 52 OK; driver suite 2981 OK (skipped=2), which is
  iteration 4's 2977 plus this round's 4. It ran before my last edit, a one-clause docs
  change (`docs/07-crosscutting.md:998`). No test reads that file; only
  `template/src/pdca_harness/drive_claim.py` and `tools/live/stack_mode_live.py` name it. So
  I re-ran T2, the CI link checker and C4 after the edit, all on the final `patch.diff`.

## Existing tests that moved

Unchanged from iterations 2 to 4. The fourteen base cases the brief lists move, and no
others:

- `test_flow_merged_prereq_on_line.py`: base `:291`, `:315`.
- `test_stack_squash_merge.py`: base `:1286`, `:1289`, `:1292`, `:1295`, `:1303`, `:1318`,
  `:1486`, `:1529`, `:1572`, `:1589`, `:1616`, `:1778`.

Those two files are byte-identical to iteration 4, and T3 runs every other existing case
unchanged.

## Refute-your-own-test (forced answers)

- **(a) Genuine red? Yes.**
  - C4's red leg reverts every production hunk: all 4 new tests fail on assertions (31 of 34
    in the file).
  - Against iteration 4's code, the 3 finding tests fail, each on its finding.
  - Each of this round's three code changes, undone alone, turns exactly its own test red:
    switch, push, and guard. The fourth, the base-file wording, is red on iteration 4.
- **(b) Production path? Yes.**
  - Every case drives `flow._drive_and_act` → `_carry_finished` → `_fold_lines` → the real
    `integrate.fold` against the `StackFoldGit` fixture's real bare origin.
  - The switch-failure case fails one `integrate._git` call (the production function's own
    return code) for exactly the switch.
  - The refused-push case returns git's failure for the one push at the `subprocess.run`
    boundary.
  - The host cases fail only `gh` itself. `merged.merged_head`, `_owned`, `_undone_paths`,
    `_refresh_line`, the buffering and `_Kept.stopped` all run as shipped.
- **(c) Fixture includes the fault? Yes.**
  - The switch really fails while the tree sits on the refreshed line. HEAD has
    `origin/main` there, which the injector checks, and `hit` has one entry. The host really
    fails for G on that line (`gh_refused == ["G"]`).
  - The push is a real update: W's fixup is merged onto the line as found. It really
    reaches `git push`, which the test records, before the refusal.
  - main really adds and then `git rm`s tmp.txt, and re-run 1 really kept the refresh: D's
    tip has the add.
  - G's PR really merged and was reverted on main, G's branch is really deleted, and the
    host really fails for G during the removal check (`"G" in gh_refused`).

## Size

`patch.diff` is 148,488 bytes, against iteration 4's 138,991 (+9,497).

- `integrate.py`: +16 added and +2 removed lines against iteration 4:
  - fix 1: 0 net;
  - fix 2: +1;
  - the base-file wording: +7;
  - the `unread` guard: +6;
  - docstrings: reflowed in place.
- The new test file: +93 lines (4 tests and the 3-line refusal in the stub).
- Docs: +7 lines.

I compacted the switch-failure test by reusing the file's `_fails_once` instead of a
hand-written `_git` wrapper (−6 lines). I kept the explicit `git rm` in the base-file test
(5 lines) instead of reusing `_revert_on_main`: the finding is about an ordinary delete, not a
revert.

## Commit-readiness

The target has no formatter and no commit hooks: no `.pre-commit-config.yaml`, no
`core.hooksPath`, only `*.sample` hooks, and no ruff/flake8/black/mypy config. Its CI has no
Python lint job (`.github/workflows/`: dco, docs-check, render-check, and others). `AGENTS.md`
asks for a DCO sign-off and a conventional subject, which publish handles.

- `git diff HEAD --check`: clean.
- No added line in the patch is over 100 columns. The base's `integrate.py` maximum is 100.
- pyflakes is not installed. The only new name is the local `unread` list; no import changed
  this round.

## Housekeeping

Scratch files are inside the worktree, in `.scratch/`, untracked and not in `patch.diff`:

- iteration 4's `integrate.py` and test copies used for the red checks, and this round's copy
  used to restore after the mutations;
- the gate logs (`C4.log`, `T2.log`, `C5.log`, `T3.log`) and the red-leg test lists
  (`red-fails.txt`, `all-new.txt`);
- iteration 4's docs file rebuilt from base plus its patch (`docs.base.md`, `docs.v4.md`,
  `docs-v4.diff`, `v4docs/`), used to diff this round's docs change;
- a temporary index (`idx`) used to check that `patch.diff` applies to a clean `43b112c`
  tree.

I deleted nothing; the harness reclaims the worktree. The new test file is intent-to-add in
the worktree's index (`git add -N`) so `git diff` includes it; nothing is committed, nothing
pushed, no PR opened.

No external dependency was needed beyond the brief's "none": git and python3 only.

# Build notes — issue 893, iteration 4: the carry brings a continued line up to date with the base

Target: `eduralph/pdca-harness` @ `main`, worktree base `43b112c` (= `origin/main`). All
`path:line` below are on the patched tree unless marked "base".

This round starts from iteration 3's patch (`iteration-v3/patch.diff`, which applied cleanly to
`43b112c`) and fixes the two findings in the iteration-3 carry-forward. Everything the
iteration-1 to iteration-3 notes say about the mechanism still holds unless this file says
otherwise. Only `integrate.py`, the new test file and one docs paragraph changed this round;
`flow.py`, `merged.py` and the two existing test files are byte-identical to iteration 3.

## The two carry-forward findings, and what changed for each

### 1. A host read the refresh's own check made was printed a second time

Cause: `_refresh_line` ran outside any buffer (iteration 3's `integrate.py:820`). On a
conflict it names whose change each path is (`_last_changed` → `_owned`), and on a clean
merge it checks for removed work (`_undone_paths` → `_owned`). `_owned` asks the host for every
owner whose branch is gone (`merged.merged_head`, `integrate.py:2113` here). When the host
fails, that printed "merged: could not read PR state for G …" straight away. The passes on the
line as found then ask about G again (`_gone_branch`) and print the same line. Two lines where
the fold without a refresh prints one.

Fix (`template/src/pdca_harness/integrate.py`):

- The refresh's own steps now run inside `_said_into(kept.pre)` (`:881-888`), so what they
  say is kept back like the passes' lines.
- When the refresh is on, the passes on the line as found are kept back too, also when they
  run alone after a dropped refresh (`:889-891`). Iteration 3 printed that case directly.
- `kept.lines()` (`:926`, defined `:433-438`) prints the refresh's lines, then the standing
  passes' lines with `_once` (`:458-469`): each line of the passes that repeats one of the
  refresh's lines is dropped once per time the refresh said it. So a line both say is printed
  once, and a line the passes say more often than the refresh (say, in two #672 passes) is
  printed as often as the passes say it, which is what the fold without a refresh prints.
- Only `merged.merged_head`'s failure line can reach `pre`: `_refresh_line` calls `_merge`,
  `_last_changed`, `_undone_paths`, `_reset_line`, `_removed` and `_rev`, and of their callees
  only `merged_head` prints. So `_once` can only ever merge identical host-failure lines.

Why print the refresh's line at all, rather than drop it (the adversary's first option)? Its
check asks about every owner, and `owners` includes the whole batch, not just the bundles
this fold carries (`integrate.py:772-775`). For a batch member that is not carried in this
fold, the refresh's check is the only place the host is asked. Dropping its line would leave a
warning that names a path without its bundle and nothing saying why. Dropping costs about one
line (`with _said_into([]):`); keeping and de-duplicating costs `_once` (12 lines) and the
`pre` list.

Why not stop the refresh asking the host (the adversary's second option)? The naming
(`_last_changed`) could skip it with a flag through `_owned` (about 4 lines), but the removal
check is `_undone_paths`, which the brief says to use unchanged, and it asks too. The removal
path would still print twice.

Tests (`template/tests/test_flow_continued_line_refresh.py`):

- `test_a_host_read_the_conflict_check_and_the_passes_both_make_is_said_once` (`:700`): the
  adversary's probe. W's change to base.txt is on the line, main changes base.txt (the refresh
  conflicts), G merged with a merge commit and its branch is gone, the gh stub answers the
  carry's own check of G once, then fails.
- `test_a_host_read_the_removal_check_and_the_passes_both_make_is_said_once` (`:714`): the
  removal path the adversary also named. main merged and then reverted W's PR, with the same G.
- Both use `_host_failure_said_once` (`:690`): the host failed for G at least twice (once in
  the refresh's check, once in the passes; so the fault is really there), exactly one
  "merged: could not read PR state for G (" line, printed before the one warning, G held as
  "not known to be merged", W carried, D built on the line as found.

### 2. Lines kept back were lost when the fold stopped

Cause: in iteration 3 the kept-back lines were printed only after both attempts finished
(iteration 3's `integrate.py:858-859`), and the warning only after the clash judgement. If
anything raised in between (a plain `IntegrationError` in the passes on the line as found, a
tree or line-broken error in the passes on the refreshed line, a failed checkout), both were
lost. The fold without a refresh prints its lines as it goes, so a refresh-enabled carry said
less on the error path than the same carry used to.

Fix (`integrate.py`):

- The kept-back state moved into one small object, `_Kept` (`:415-455`): `pre` (the
  refresh's own steps), `said` (the passes that stand, or the ones the fold stopped in),
  `note` (why the refresh was dropped, with the step), and `lines()` / `warn()` that each
  print at most once.
- `fold` registers `kept.stopped` on the target's own `ExitStack` (`scope.push`, `:880`).
  `scope` already wraps the whole per-target fold (`:736`). On the way out by an exception,
  `stopped` (`:449-455`) prints what is still kept back and then, if the refresh was dropped,
  the warning ending "This fold stops on an error and pushes nothing." It returns False, so the
  exception still propagates, and the carry holds every clean id as before
  (`flow.py:1943-1947`). On a normal exit it does nothing.
- Which attempt's lines are printed on a stop: `kept.said` always points at the attempt the
  fold is in. The refreshed attempt writes into it first (`:894`). When the line as found is
  tried after it, `kept.said` becomes a fresh list (`:903`), so the abandoned attempt's lines
  are never printed. If the refreshed attempt then stands, `kept.said` points back at its list
  (`:918`). Between the two attempts (the tip read and the checkout) nothing is in the fresh
  list, so a stop there prints only the refresh's own lines.
- No warning when the fold stops before the refresh was judged (the refreshed attempt left a
  bundle off and the line-as-found attempt then raised): `note` is still empty, so `warn` says
  nothing. The refresh was neither kept nor dropped; the next run decides again.
- With the refresh off (`kept is None`, every wave fold, `:876-878`) nothing is registered and
  the passes print as they go, as today.

Cost of the alternative I did not take: a `try/except` around the region instead of the exit
hook. The region runs from the refresh to the warning and includes the unchanged
`_built_on_skipped` call and clash judgement (`:929-955`, 27 lines) and the `has` block. All
of that would be re-indented, about 50 lines of diff that change nothing. The hook is one line.
Catching in each `except` instead would mean a flush at five raise points (the re-raise at
`:897-898`, the tip read `:905`, the two checkouts `:910` / `:920`, and the passes themselves)
plus `_built_on_skipped` and the clash judgement after them.

Tests (all with the real fold, real git, and `integrate._work` failing only on the line
named; `_work_fails`, `:745`, which also records the line of every read, so each case pins
which attempts ran):

- `test_a_fold_that_stops_in_the_passes_on_the_line_as_found_says_what_they_said` (`:774`):
  the reviewer's case. A fixup on W conflicts with main, so the refreshed line leaves W off;
  the line as found is tried and stops when it reads X's work. The first read is on the
  refreshed line (so both attempts really ran), G's "already carries that commit" line is
  printed once, no warning, every clean id held with the error, nothing pushed. Without the
  "first read on the refreshed line" check this case was green on base (base prints as it
  goes and has no second attempt), so it proved nothing about the two-attempt path; with it,
  it is red on base and on iteration 3, each for its own reason.
- `test_a_fold_that_stops_after_a_dropped_refresh_still_warns` (`:792`): the "note lost too"
  part. The refresh conflicts up front (every read is on the line as found), the line as
  found stops. G's line, then ONE warning naming base.txt (issue_W) and ending with the stop
  sentence.
- `test_a_fold_that_stops_in_the_passes_on_the_refreshed_line_says_what_they_said` (`:811`):
  the reviewer's other case, a tree error in the passes on the refreshed line (the only
  read). Its G line is printed once; no warning.
- `test_a_fold_that_stops_after_the_refreshed_passes_failed_says_only_the_last` (`:825`): the
  two attempts say different things about G here (G is not on the line as found: the
  refreshed passes say "already carries", the passes on the line as found take main in and
  say "the merged work reaches … through origin/main"). A plain failure in the refreshed
  passes drops the refresh, and the line as found then stops. Only the "reaches" line is
  printed, then the warning naming the refreshed line's failure and the stop sentence. This
  pins that the attempt the fold stopped in is the one heard, which the same-text cases above
  cannot tell apart.

Shared fixture: `_w_x_g` (`:730`). W and G on the line; X's branch conflicts with W's w.txt on
any line, so every pass skips X and reads its work, which gives `_work` a call on each line;
G's PR then merges into main with a merge commit and its branch is deleted.

### Also from round 3's code review (not in the carry-forward)

- Leg (ix) was tested only with `_LineBroken`. Added
  `test_a_refresh_merge_that_cannot_read_the_line_stops_the_fold` (`:944`): the refresh's own
  `_merge` raises `IntegrationTreeError` (asserted hit once); nothing pushed, every clean id
  held with the error, no warning. `_fails_once` (`:513`) gained an `error=` argument for it.
  This passes on iteration 3's code too (the behaviour was there, the test was not); it fails
  on base, where the refresh's merge is never called.
- `_last_changed` repeats the cut-point setup of `_undone_paths`: not changed. A shared helper
  would edit `_undone_paths` (the brief: "judge it with the existing `_undone_paths`,
  unchanged") and the third copy sits in the bundle-branch path (`_keep_merge` side), which
  is out of scope.
- `held_out` is not per attempt (`integrate.py:829` writes the caller's dict): not changed.
  No caller passes both: the carry passes no `held_out` (`flow.py:1938-1942`) and the wave
  folds pass no `refreshed` (`flow.py:1385-1390`, `refreshed` is None there). An attempt-local
  copy would be about 6 lines (a `passes` argument, a `_Passes` field, the copy back) of code
  no caller reaches. If the human wants it closed, that is the shape.

A small test-only cleanup: the "G's PR merged, branch deleted" setup that appeared three times
is now `_gone` (`:114`).

## Proof the new cases bind this round's fixes

I ran this round's test file against iteration 3's production code (base + iteration 3's
`integrate.py` hunks; `flow.py` and `merged.py` are the same in both rounds), then restored
this round's `integrate.py` and checked `git diff` was byte-identical to before.

- 6 of the 7 new cases fail, each on its finding (failing lines in the test file):
  - both host-read cases: `2 != 1` "merged: could not read PR state for G" lines (`:711`,
    `:725`, in `_host_failure_said_once`);
  - stop after a dropped refresh: `0 != 1` warnings (`:807`; G's line was printed, the
    warning lost);
  - the other three stop cases: `0 != 1` lines about G's gone branch (`:788`, `:821`,
    `:838`; the kept-back lines were lost). The first of them gets past its new
    "first read on the refreshed line" check there, since iteration 3 has both attempts.
- The 7th, the tree-error case, passes there (see above) and fails on base.
- The other 23 cases pass on iteration 3's code, as before.

## Runs (all through the project's runners, each under `timeout`)

The gate scripts are pdca-pdca's `engine/scripts/run-*.sh` / `run-prod-path.py`, run from the
instance root with `PDCA_BUNDLE` / `PDCA_WORKTREE` set, as `pdca.toml`'s gate rows run them.

- C4 `run-verify.sh` on the final `patch.diff`: **C4 PASS**.
  - Green leg: 30 / 10 / 117 OK (the new file, `test_flow_merged_prereq_on_line`,
    `test_stack_squash_merge`).
  - Red leg (production hunks reverted): the new file fails 27 of 30,
    `test_flow_merged_prereq_on_line` 2 of 10, `test_stack_squash_merge` 12 of 117. All are
    assertion failures: no `ERROR:` line and no `_FailedTest` (no import failure).
  - The 3 new-file cases green on the red leg are the ones the brief pins as unchanged:
    (vi) `test_a_line_that_has_the_base_gets_no_new_commit`, (x)
    `test_a_re_run_with_no_carry_starts_the_line_fresh_with_no_refresh`, and
    `test_a_line_not_known_to_lack_the_merge_keeps_the_delete_step_alone`.
- T2 `run-docs-check.sh`: docs lint OK, 70 pages rendered, link audit OK.
- C5 `run-prod-path.py`: the added test imports `pdca_harness`.
- T3 `run-suite.sh` on the final tree: root suite 52 OK; driver suite 2977 OK (skipped=2),
  which is iteration 3's 2970 plus this round's 7.

A mistake of mine on the way, so the logs make sense: my first T3 run set `TMPDIR` inside the
worktree (to keep temp files in my root). The root suite's render tests copy the whole
repository into a temp folder, so the copy landed inside what it was copying and recursed
until Python's recursion limit (3 errors), and two driver tests that check their temp paths do
not contain `.pdca-` failed because the worktree's own path does. Neither has anything to do
with the patch. The re-runs above use the default temp location, as the gate does.

## Iteration 3's runs that still hold

Iteration 3's notes record the red leg of its 23 cases and the 14 moved existing cases; those
cases are unchanged here and their results are inside the C4 numbers above.

## Existing tests that moved

Unchanged from iterations 2 and 3, and the reconciliation in iteration 2's notes still holds.
Fourteen base cases move, exactly the brief's list:

- `test_flow_merged_prereq_on_line.py`: base `:291`, `:315`.
- `test_stack_squash_merge.py`: base `:1286`, `:1289`, `:1292` (the `_assert_older_line_is_named`
  callers), `:1295`, `:1303`, `:1318`, `:1486`, `:1529`, `:1572`, `:1589`, `:1616`, `:1778`.

No other existing test is edited, and T3 passes with all of them. That includes every case in
`test_flow_resume_stack_prereqs.py`, `test_flow_reissue_after_conflict_hold.py`,
`test_flow_cross_wave_fold_holds.py` and `test_flow_dependency_scoped_bases.py`.

## Refute-your-own-test (forced answers)

- **(a) Genuine red? Yes.**
  - C4's red leg reverts every production hunk: 27 of the 30 cases fail on assertions, for
    the reasons the brief's Falsifiability field gives, and the 3 that pass are the ones it
    pins as green today (above). All 7 cases added this round are among the 27.
  - Against iteration 3's production code, exactly the 6 cases aimed at this round's two
    findings fail, each on its own assertion (above). So they bind this round's fix, not only
    the refresh in general.
- **(b) Production path? Yes.**
  - Every case drives `flow._drive_and_act` → `_carry_finished` → `_fold_lines` → the real
    `integrate.fold`, with real git against a bare origin.
  - The host-read cases run the real `merged.merged_head`; only `gh` itself is stubbed, and
    it answers once, then exits 1.
  - The stop cases fail one production helper, `integrate._work`, and only on the line they
    name (decided by the line the read measures from, not by call order). Each asserts which
    reads failed and on which lines the reads ran, so each pins which attempts ran.
    Everything around it is real: the buffering, the exit hook, the carry's hold.
- **(c) Fixture includes the fault? Yes.**
  - Host-read cases: the host really fails for G (asserted at least twice, so the refresh's
    check did ask), `fix/G` is really deleted, and the refresh really conflicts (base.txt on
    both sides) or would really remove W's work (main merged and reverted it).
  - Stop cases: G really merged and its branch is really gone, so each pass really says a
    line about it before the failing read; X really conflicts with W on every line, so the
    failing read is really reached; in the dropped case main's base.txt really conflicts with
    W's; in the "refreshed line leaves W off" case W's fixup really conflicts with main.

## Commit-readiness

The target has no formatter and no commit hooks: no `.pre-commit-config.yaml`, no
`core.hooksPath`, only `*.sample` hooks, and no ruff/flake8/black/mypy config. `AGENTS.md`
asks for a DCO sign-off and a conventional subject; publish handles both.

- `git diff --check`: clean.
- No added line in a `.py` file is over 100 columns.
- Every changed `.py` file compiles.
- pyflakes is not installed, so I checked by hand: the one new import, `Counter`
  (`integrate.py:84`), is used in `_once` (`:462`).

## Not done, on purpose

- The adversary's two [human] findings and the other deferred findings (`deferred-findings.json`)
  are for the human at handover, not build work.
- The `_last_changed` cleanup and an attempt-local `held_out` (above).
- A test for both reads of "does the line have the base" failing: unchanged from iteration 3
  (it falls back to today's hold text; a test would need a fault on the second read only).

## Housekeeping

Scratch output is inside the worktree (the root the harness gives me), in `.scratch/`: the
saved diffs used for the iteration-3 comparison, this round's `integrate.py` copy used to
restore after it, and the gate logs (`C4b.log`, `T3d.log` are the final runs). It is untracked
and not in `patch.diff`. I did not delete anything; the harness reclaims the worktree.

One thing in there needs a word: `.scratch/__pycache__/` is the temp folder of my first T3 run
(the `TMPDIR` mistake above). It holds a partial copy of the repository nested about 490
levels deep, which the root suite's render tests then walked into on the next run. I could
not delete it, so I renamed it (a move inside the worktree) to `__pycache__`, a name all three
of those tests skip when they copy the repository (`tests/test_render_and_run.py:43`,
`tests/test_render_cli_name.py:63`, `tests/test_update_compat.py:96-101`). The final T3 run
above ran with it in place and passed. If the driver runs the gates in this worktree without
cleaning untracked files first, it is skipped the same way; `git clean -fdx` or removing the
worktree clears it.

The new test file is marked intent-to-add in the worktree's index (`git add -N`) so that
`git diff` includes it; nothing is committed.

No external dependency was needed beyond the brief's "none": git and python3 only.

# Build notes — issue 893, iteration 2: the carry brings a continued line up to date with the base

Target: `eduralph/pdca-harness` @ `main`, worktree base `43b112c` (= `origin/main`). All
`path:line` below are on the patched tree unless marked "base".

This round starts from iteration 1's patch (`iteration-v1/patch.diff`, which applied cleanly to
`43b112c`) and fixes the four implementation findings in the carry-forward. Everything iteration
1's notes say about the mechanism still holds unless this file says otherwise.

## The four carry-forward findings, and what changed for each

### 1. The warning said "without origin/main" when the pushed line had it

Cause: the last sentence was fixed text. In (iv-c) V's branch was updated from main, so the line
as found (A) gets main through V, but the warning said the fold goes on without it.

Fix (`template/src/pdca_harness/integrate.py:851-867`): after the standing attempt is checked
out, the fold asks whether that tip has the base (`has`):

- The refreshed attempt stood: yes, by construction (`run.start == up`), no git call.
- Otherwise, when the line as found lacked the base (`behind`) or a refresh warning is due
  (`note`): `_in_line(wt, base_ref, base_ref, branch)` on the standing tip. If that read fails
  (a plain `IntegrationError`), `has` is `None`.

The warning now ends with one of three tails:

- `has` False: "This fold continues it from its tip on origin without origin/main."
- `has` True: "This fold continues it from its tip on origin; origin/main reaches it through a
  carried bundle instead."
- `has` None: "This fold continues it from its tip on origin." (no claim either way)

I also changed the warning's opening to `integrate: refresh dropped — <line> is not brought up to
date with <base> before its bundles: <cause and step>.` Two reasons: "before its bundles" keeps
the opening true when a carried bundle brings the base in later, and the #655 hold text
(`flow.py:942-947`) and the #626 sentence (`flow.py:908-911`) both tell the user to look for a
run that "reports that refresh dropped". The warning now uses those words, so the user can find
it.

Test: (iv-c) `test_a_hold_inside_the_refreshed_attempt_names_only_the_bundle_left_off`
(test :397) now checks that main's tip is an ancestor of D's tip and that the warning ends with
the "reaches it through a carried bundle" tail. Every other drop case checks for the "without"
tail.

### 2. No test covered the refresh's own failure branches

Three new cases, each driving the real carry with one helper failing once
(`_fails_once`, test :465), on a line that is behind main with nothing else wrong (`_behind`,
test :447):

- `test_a_failed_read_of_whether_the_line_has_the_base_drops_the_refresh` (test :480):
  `_in_line` raises for the base.
- `test_a_base_merge_that_fails_with_no_conflict_drops_the_refresh` (test :487): `_merge`
  returns `(1, [])` for the base.
- `test_a_failed_check_for_removed_work_puts_the_line_back` (test :496): `_undone_paths`
  raises a plain `IntegrationError` after the base merged cleanly. This is the case the
  reviewer asked for. It checks that origin's line is still at `old` and that no
  `pdca-integrate: origin/main` commit reached it. So if someone removes the `_reset_line` at
  `integrate.py:1784`, the fold would push the base merge (the passes do not check out `begin`
  first) and this case goes red.

All three use `_as_found` (test :455): one warning naming the error and the step, W carried,
D built on `old`, origin's tip still `old`. Each also asserts its fake was actually hit.

Code change for this finding: the base check moved from `_refresh_line` into `fold`
(`integrate.py:805-812`), because the fold now needs `behind` for finding 4. `_refresh_line`
(`integrate.py:1752-1802`) now assumes the line lacks the base. Its other branches are
unchanged.

I did not add a runtime guard (for example, "after a dropped refresh, HEAD must be `start_ref`")
because the reviewer asked for tests, and each drop path already resets: `_merge` resets
itself (`integrate.py:2089`), and `_reset_line` raises `_LineBroken` when it cannot reset.

### 3. The abandoned attempt's stderr was printed

This was worse than a duplicate. In the new gone-branch case the refreshed attempt prints
"issue_G's branch … is gone … — <line> already carries that commit; skipped." (twice, once per
#672 pass). The line-as-found attempt prints "… the merged work reaches <line> through
origin/main." Iteration 1's code printed all three, so they contradicted each other.

Fix (`integrate.py:383-407`, `:813-850`):

- `_SAID` is a `contextvars.ContextVar` holding a list or `None`.
- `_say(line)` prints to stderr, or appends to the active list.
- `_said_into(lines)` is a context manager that sets and resets the list.
- The two fold-path prints now call `_say`: `_gone_branch` (`:1615-1616`, base :1446-1448)
  and `_take_in_base` (`:1747-1749`, base :1579-1581). With no capture open, `_say` prints at
  once, exactly as before. Wave folds and `build_bundle_base` (`:1055`) see no change.
- In `fold`, each attempt runs inside `_said_into`. Only the standing attempt's lines are
  printed (`:849-850`), before the warning. When the refresh is dropped at the merge step, or
  is off, A runs uncaptured: today's code path.
- An attempt that raises is not heard. Its lines were about a line that is never pushed, and
  the error that stops the fold is what the carry reports (`flow.py:1943-1947` holds every
  clean id with it).

Alternatives I ruled out, with costs:

- `contextlib.redirect_stderr` around each attempt. About 6 lines, and it would catch every
  print, including `merged.py`'s. But it swaps `sys.stderr` for the whole process. Today that
  happens to be safe: the carry runs at `flow.py:3306`, before the wave loop. Lane threads start
  and join inside `_run_beat_round_pooled` (`flow.py:614`), and progress drain threads only live
  while a leaf subprocess runs. Safety would rest on that call order, and a later change that
  folds while a lane runs would lose that lane's output with no error. The `ContextVar` costs
  about 25 lines and is per thread by construction.
- Threading a `say=` parameter. That needs 3 signature changes (`_merge_published` :1504,
  `_gone_branch` :1579, `_take_in_base` :1705) and 4 call-site edits (`:744`, `:1055`, `:1522`,
  `:1647`), including `build_bundle_base`'s, which never runs two attempts. Roughly the same line
  count as the `ContextVar`, but it changes signatures that other code shares. Not done.

Not caught: `merged.merged_head`'s gh-failure line (`merged.py:159-160`), "merged: could not
read PR state for X …; treating as not merged". The brief accepts the host read running once
per attempt ("may run once per attempt — accepted"), so when gh fails the line can print once
per attempt. Both copies say the same true thing. Catching it would need either a stderr sink in
`merged.py`, which only reads PR state, or the process-wide redirect above. I left it and am
recording it here.

Tests: `test_a_gone_branch_is_reported_once_by_the_attempt_that_stands` (test :524). The
fixture is `_v_updated_then_g_gone` (test :510): (iv-c) plus G, cut from main after V's update,
merged with a merge commit and then its branch deleted. The gh stub reports a deleted branch's
head from `merged_at` (test :130-147). The case asserts exactly one G line, the "reaches …
through origin/main" one, no "already carries", and the "reaches it through a carried bundle"
tail.

### 4. A red re-gate got the `open` hint when a carried bundle brought the base in

Fix: `refreshed` is now a `set[tuple[str, str]]` (`integrate.py:423`, `flow.py:1350`,
`:1898`, `:1936`). After the push the fold adds a target when the line as found lacked the base
(`behind`) and the pushed tip has it (`has`) (`integrate.py:916-917`). That covers a kept refresh
and a dropped one whose pushed line got the base through a carried bundle (V's update, or a gone
branch's `_take_in_base`). The flow's red re-gate hold (`flow.py:1961-1968`) was already keyed
on `tgt in refreshed`. Only its comment changed.

I changed the value from "the merge commit" to set membership because nothing read the value:
the flow only tests membership, and in the carried-bundle case there is no single refresh
merge commit to store.

This is a deliberate reading of the brief. The brief says "without a kept refresh, today's
text". The carry-forward says to set `refreshed` from `_in_line(base_ref)` on the standing tip.
I followed the carry-forward because the hold's sentence ("this run merged origin/main into
<line> before the re-gate — origin/main itself may be red") is true in that case, and the
`open` step (re-open a PR) cannot help there either. If the base check on the line as found
failed, `behind` stays False and the hold text is today's.

Test: `test_a_red_re_gate_of_a_line_a_carried_bundle_brought_the_base_to` (test :541). Same
fixture, a red re-gate, and the hint checked before the warning, so on iteration 1's code this
case fails on the hint itself.

## Proof that the new cases catch the four findings

I ran the new test file against iteration 1's production code: base, plus `iteration-v1`'s
`template/src` hunks, with my tests. Then I restored and checked that `git diff` was again
byte-identical to `patch.diff`.

- With this round's warning marker, 10 of 19 cases fail. Most fail only because the wording
  changed.
- With the marker pointed at iteration 1's wording, exactly three fail, one per finding:
  - gone branch: `3 != 1` G lines (finding 3);
  - (iv-c): the tail (finding 1);
  - red re-gate via a carried bundle: the hint (finding 4).
- The three failure-path cases pass on iteration 1's code. That matches the reviewer's probe:
  finding 2 was missing coverage, not a bug.

## Runs (all through the project's runners unless noted)

- `engine/scripts/run-verify.sh` (C4, `PDCA_BUNDLE`/`PDCA_WORKTREE` set): **C4 PASS**.
  - Green leg: 19 / 10 / 117 OK.
  - Red leg (production hunks reverted): the new file fails 16 of 19;
    `test_flow_merged_prereq_on_line` fails 2; `test_stack_squash_merge` fails 12. All are
    assertion failures; no module failed to import.
  - The 3 new cases that stay green on the red leg are the ones the brief pins as unchanged:
    (vi) `test_a_line_that_has_the_base_gets_no_new_commit`, (x)
    `test_a_re_run_with_no_carry_starts_the_line_fresh_with_no_refresh`, and
    `test_a_line_not_known_to_lack_the_merge_keeps_the_delete_step_alone`.
- `engine/scripts/run-docs-check.sh` (T2): docs lint OK, 70 pages rendered, link audit OK.
- `engine/scripts/run-suite.sh` (T3): root suite 52 OK; driver suite 2966 OK (skipped=2).
  That is iteration 1's 2961 plus my 5 new cases.
- Diagnostics run by hand, as `cd template && PYTHONPATH=src timeout 300 python3 -m unittest …`
  (the same command `run-verify.sh` runs, with a timeout): the iteration-1 comparison above and
  the reconciliation below. Each swapped hunks with `git apply` and restored them, and each ended
  with a check that `git diff` equals `patch.diff`.

## Existing tests that moved (reconciled on this round's production code)

I ran the base versions of the two existing test files against the patched production code.
14 failed, exactly the brief's list:

- `test_flow_merged_prereq_on_line.py`: base :291
  `test_a_carried_prerequisite_whose_head_is_on_the_line_counts` and :315
  `test_the_way_out_is_to_delete_the_line_then_re_run`.
- `test_stack_squash_merge.py`:
  - base :1286, :1289, :1292 (the three `_assert_older_line_is_named` callers; helper at :1272);
  - :1295, :1303, :1318, :1486, :1529, :1572, :1589, :1616, :1778.

Their updates are iteration 1's, unchanged this round. The full T3 run passes with no other
existing test edited. That includes every case in `test_flow_resume_stack_prereqs.py`,
`test_flow_reissue_after_conflict_hold.py`, `test_flow_cross_wave_fold_holds.py` and
`test_flow_dependency_scoped_bases.py`, and the squash cases the brief listed as unchanged.

## Other test changes this round

- The (iv) family's setup became `_v_updated_from_main` (test :384), with the author's "Update
  branch" in `_updated_from_main` (test :116). (iv-c) and the gone-branch fixture share it.
- The default-rule case (test :418) now fails `_work` only on the refreshed line
  (`ends[-1] != old`), not on "the first call". The code reviewer called the first-call version
  brittle: a change in call order could move the fault into the line-as-found attempt without
  anyone noticing. It also asserts the fault was hit and the "without" tail.

## Refute-your-own-test (forced answers)

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks
  (`git apply -R --exclude=tests/* --exclude=template/tests/*`) and re-runs. 16 of the 19 new
  cases fail on assertions, for the reasons the Falsifiability field predicts:
  - (i): D not built.
  - (ii), (iii), (iv), (iv-c), the git-step and gone-branch cases: `0 != 1` warnings.
  - (iv-b): main not an ancestor.
  - (v) and the carried-bundle re-gate: the base-merge sentence is missing.
  - (vii): no plan line.
  - (viii): "re-run with the same ids" is missing.
  - (ix) and the three failure-path cases: the fake was never hit (`[] is not true` /
    `False is not true`).

  Separately, three cases fail on iteration 1's code, one per finding (above).
- **(b) Production path? Yes.** Every case drives `flow._drive_and_act` → `_carry_finished` →
  `_fold_lines` → the real `integrate.fold` → `_refresh_line`, with real git against a bare
  origin.
  - Stand-ins: the leaves (`_drive_wave`, `_publish_bundle`, `draft_texts`) and `gh`, the same
    ones `test_flow_merged_prereq_on_line.py` uses.
  - Injected faults: five cases make one production helper fail (`_reset_line`, `_work`,
    `_in_line`, `_merge`, `_undone_paths`). Each wrapper calls the real function on every other
    call, and each case asserts the fault was hit. The fault is the thing under test; the code
    around it is real.
- **(c) Fixture includes the fault? Yes.** The line on origin really is behind main, and it is
  never deleted or hand-picked:
  - (i)/(v): P really merged after the cut.
  - (ii): `base.txt` really conflicts.
  - (iii): main really merged and reverted W.
  - (iv)/(iv-c): W's fixup really conflicts with main, and V really holds W's fixup and was
    really updated from main.
  - Gone-branch case: G's PR really merged with a merge commit, `fix/G` is really deleted on
    origin, and the fold really reads it as gone (the pruning fetch). Both attempts really run:
    the refreshed one leaves W and V off.

## Commit-readiness

The target has no formatter and no commit hooks: no `.pre-commit-config.yaml`, no
`core.hooksPath`, no installed hooks (only `*.sample`), and no ruff/flake8/black/mypy config. CI
workflows: `dco.yml` (sign-off), `docs-check.yml` (T2 matches it, and is clean),
`docs-immutability.yml` (only `docs/design/*`, which this patch does not touch), and
`render-check.yml` (the T3 root suite, OK). `AGENTS.md:33-35` asks for a DCO sign-off and a
conventional subject; publish handles both.

- `git diff --check`: clean.
- No added line is over 100 columns.
- `py_compile`: OK.

## Deferred, not built (in `deferred-findings.json`, for the human)

The carry-forward lists these as needing human judgment. Two touch this code:

- **Following the conflict step brings the warning back once.** The refresh is tried on the
  line as found, which still has W's old head. After this round the second run's warning at
  least ends with "origin/main reaches it through a carried bundle instead", and D builds. The
  run after that finds main on the line and prints nothing. Changing the step's wording, or
  retrying the refresh after the passes, is a brief-level choice.
- **The #655 hold's order.** It says "re-run" before "if that run reports that refresh
  dropped". This is the brief's wording.

## Housekeeping

During the first C4 run I saved its output to `/tmp/claude-c4-run1.log`, which is outside the
roots the harness gives me. I cannot delete it (no `rm`), so it is still there. It is a test
log with nothing sensitive in it. Every later run piped its output through a filter and saved
nothing.

No external dependency was needed beyond the brief's "none": git and python3 only.

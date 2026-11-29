# Build notes — issue 861 / squash-recovery-names-every-line (iteration 3)

Target: eduralph/pdca-harness @ `main`, worktree at `origin/main` 43b112c. Line numbers are on
the patched tree unless marked "base". This build starts from iteration 2's patch
(`iteration-v2/patch.diff`), applied unchanged, and changes it as below.

## What changed from iteration 2 (the carry-forward)

### Finding 1 — the "or wait" choice (adversary, leg (a) depends on print order)

The adversary was right. A "name O" hold (`flow._runnable`, the `todo` text at
`flow.py:972-973`) offers two choices: name O in the re-run, or wait for O's PR to merge and
re-run without naming it. Iteration 2's record (`integrate.Reissue`) treated every named id as
part of *the* re-run, so once C's line asked to name O, D's step named only the line of the
batch plus O. The "wait" re-run continues the batch's own line, which nothing named. I
reproduced the adversary's exact case before changing anything: with iteration 2's code, D was
built on `pdca-integration/main-r7f6a244aa164` (the same line name the adversary reported)
without P's merge.

The fix: the record now gives **two** re-runs, not one — the batch without every id a line asks
to re-issue without, then (a) naming none of the ids a line asks to name (the "wait" choice) and
(b) naming all of them (`integrate.reissue_batches`, `integrate.py:1560`). Every site that names
"the re-run's line" now names the line of each:

- D's own step in `_runnable` (`flow.py:914-959`): each re-run's line on D's target
  (`nxt`, `:914`); this run's own line stands in for the unchanged batch, as before. A stale
  line names the others "as well" (`:917-934`); otherwise each line no one judged is named as
  not checked when the forecast says that re-run may put D on a line (`:938-956`). The forecast
  (`_on_a_line_next`) now runs once per re-run with that re-run's own batch, so a re-run that
  cannot put D on a line adds no line (this keeps the pinned single-line text of base `:1553`
  and `:1595` cases, see "(d)" below).
- The fold's stop: `DROP_PREREQ`'s `{next_line}` (`reissue_line`, `integrate.py:1584`) lists
  both lines: `(for this batch without issue_A: L1; naming issue_O too: L2)`.
- A line that changes the advice (a "name O" hold, a fold's stop) names, on every target where
  an earlier line asked for a drop, the line of each re-run **the change adds** that no line
  has named yet (`Reissue.delete_step`, `integrate.py:1692`; `since`, the record's re-runs
  before the change, `Reissue.keys()`, `:1667`, taken at `flow.py:900` and
  `integrate.py:1476`). Re-runs that were there before the change are the earlier lines' to
  name: each line that asks for a drop names every re-run there is when it prints, or rules one
  out for its own dependent by the forecast. This "only what the change adds" rule is what
  keeps iteration 2's pinned texts (e.g. `test_a_conflicts_with_on_the_named_ids_side_printed_after_the_drop_names_it`,
  `:2183`) unchanged; without it F's line would also re-name the batch's own line, which D's
  forecast had already ruled out.

**Two or more ids to name.** With O (from C's line) and Q (from F's line), naming only one of
them is a third batch, with its own line. Covering every mix means 2^k lines for k ids. I built
that first (all subsets via `itertools.combinations`), and it worked on the shapes here, but I
replaced it before handing off, for cost:

- It enumerated 2^k batches in `Reissue.keys()` at every hold that names ids, **in every stack
  run**, squash merge or not: a `--from-csv` sweep whose dependents wait on k = 20 finished,
  unmerged prerequisites would build about a million batches per such hold.
- A delete step named 2^k lines: 4 for two ids, 8 for three, 1024 for ten.

The shipped version names two re-runs per target, always, and when there are two or more ids to
name, the lines that name them say so: "Name all of issue_O, issue_Q in the re-run or none of
them: naming only some gives another batch, whose line no line of this run names."
(`integrate.all_or_none`, `:1573`; appended by `reissue_line` `:1600`, `delete_step` `:1716`,
and D's step `flow.py:957-959`). The rule is printed only in squash-recovery messages (where a
line is named for a dropped edge), so a run without a squash merge never prints it.
This is the adversary's own proposed fix ("also name the line of `reissue_batch(batch,
without)`"), plus the rule that closes the mixed-choice gap the proposal would have left. Cost
of the all-subsets alternative, for the record: same number of call sites; `reissue_batches`
2 lines longer; no rule text; message size and enumeration 2^k.

### Finding 2 — `_on_a_line_next` with no brief (code review)

`flow.py:1245-1246` now returns `True` when `d`'s brief is gone, as the docstring said and the
brief's fail-closed rule asks. The docstring (`:1239-1242`) now also says why another bundle
with no brief is skipped: it declares no edge, exactly as `waves.conflict_map` reads it
(`waves.py:199-216`), so skipping it is not an under-count. No test drives this branch:
`_runnable` fills `squashed` only from deps read off that same brief (`flow.py:809`,
`if bp.exists()`), so no production path reaches it, and a direct unit test would have to call
`flow._on_a_line_next`, a symbol this patch adds, which the test file's rule forbids (on C4's
red leg it would die with `AttributeError`, not fail an assertion).

### Code review, minor — the "capitalise the first letter" idiom

Done: `flow._capital` (`flow.py:1043`), used for both sentences.

## What the change does (whole patch)

- **One record of the advice** (`integrate.Reissue`, `integrate.py:1604`), made once per run
  in `_drive_and_act` (`flow.py:3400`) and passed to the carry, `_runnable`,
  `_bundle_bases` → `build_bundle_base`, and the in-run fold → `_merge_published` →
  `_gone_branch`. It holds `without` (ids a line asks to re-issue without), `named` (ids a line
  asks to name, or wait for), `dropping` (target → ids whose edge a line asked to drop there)
  and `told` (lines some line asked to delete).
- **One computation of "batch − without, with or without the named ids"**: `reissue_batch`
  (`:1531`) and `reissue_batches` (`:1560`), beside the peer the brief named;
  `reissue_line` (`:1584`) renders it for `DROP_PREREQ`.
- **Carry** (`flow._carry_finished`): judges every target before folding or printing any
  (`flow.py:1980-2018`), puts every `squashed`/`squashed_drop` id of every target into the
  record (`:2022-2028`), then folds and prints; each drop line names the record's lines for
  its target (`:2073-2074`). Fixes base `flow.py:1868`, `:1946-1947`, `:1957`.
- **Fold stop** (`integrate._gone_branch`, `:1470-1490`): records its bundle as left out, a
  drop on its own target when the record never counts, names the lines (`next_line`), then
  `delete_step` for re-runs the stop adds on other targets. Fixes base `integrate.py:1462`.
- **`_runnable`** (`flow.py:896-963`): `here` (D on this run's line now) and `judged` (that line
  had a recorded tip and was read) replace base `unjudged`, which meant both "no recorded tip"
  and "not on the line" (base `flow.py:865-873`). Base `:915-925`, which named
  `asked | carryable` with nothing taken out, is gone.
- **Docs** (`docs/07-crosscutting.md:835-855`, `:953-975`): which lines the steps name (the
  lines of the two re-runs the advice gives — every id named, or none — across every target,
  with every "re-issue without" id left out), the all-or-none rule, "delete every line the run
  names", what is left to the operator (a batch put together some other way is not covered; no
  run checks a continued line for a merge whose edge was dropped), and how a dependent is
  judged to be on a line in a re-run.

## Why the union of named lines covers every target

Take a target T where some line asks for an edge to be dropped, and R, one of the (at most two)
re-runs the run's advice gives at the end of the run.

1. R came into the record at some change c (the carry before wave 0, a "name" hold, a fold
   stop), or was there from the start.
2. Every drop line on T printed after c names R's line on T, or (D's own hold only) rules R out
   because the forecast says R cannot put D on a line, or skips it because R's line is this
   run's own line and was judged to have the merge. The carry's and the stop's drop lines
   name every re-run's line; D's own step goes by the forecast, which never says no where R's
   `_closure_members` could find a seam: every seam it finds other than D's own `Stacks on` /
   `Onto branch` is reached through an edge between D and a bundle of R's batch, in either
   direction (`_on_a_line_next` docstring, `flow.py:1228`).
3. Every drop line on T printed before c: T was in `dropping` when c printed, and c's line
   called `delete_step`, which names R's line on T because R is one of the re-runs c added.

So the union holds R's line for every T and both choices. Over-naming is possible (a line that
does not exist, or one D would not be put on); under-naming is not, for the re-runs the advice
gives. A mixed choice (name some, wait for others) is not one of them: the lines say not to.

## The test

`template/tests/test_stack_squash_merge.py`, appended to `ReissueCarry`. Only modules are
imported; no symbol the change adds is used, so with the production hunks reverted every case
loads and fails on its assertions. `_every_step` (`:1852`) follows the run's printed steps
mechanically from its stderr: drops every edge any line asks to drop, deletes every line any
line names (now read from every "(for this batch without …)" group, `:1878`, and every
"delete X and Y" step), and re-runs the batch minus every "re-issue without" id, plus the
"name" ids. New in this iteration: `name=` (`:1865`) takes the "wait" choice for every named
id it leaves out (`[]`: wait for all). The outcome is asserted before the wording, so the red
comes from the end result wherever the end result is affected.

New cases (iteration 3), with how each behaved on the base and on iteration 2's code (I swapped
in each tree's production files and ran them; outputs in "Refuting my own test"):

| Case | Base | Iteration 2 |
|---|---|---|
| `test_a_wait_offered_before_the_drop_is_a_re_run_whose_line_is_named_too` `:2243` (the adversary's exact case, "wait") | red, outcome | red, outcome |
| `test_a_name_offered_before_the_drop_is_followed_onto_the_merge` `:2259` (same shape, "name") | red, outcome | green |
| `test_a_wait_offered_after_the_drop_is_followed_onto_the_merge_too` `:2269` (naming bundle prints after D) | red, outcome | green |
| `test_a_folds_stop_after_a_wait_offered_names_the_line_of_the_wait_too` `:2303` | red, wording only | red, outcome |
| `test_a_folds_stop_after_a_name_offered_names_the_line_naming_it_too` `:2310` | red, outcome | red, wording only |
| `test_two_ids_to_name_are_named_all_or_none_and_waiting_for_both_is_covered` `:2316` | red, outcome | red, outcome |
| `test_two_ids_to_name_both_named_are_followed_onto_the_merge` `:2333` | red, outcome | green |

The stop-after-wait case is green on the base's outcome: the base stop named only the line of
the batch without A, which is the "wait" re-run's line. Iteration 2 lost it (it named only the
line of the batch plus O); this case guards that, and on the base it is red only on the new
two-line wording.

Iteration 2's cases are all kept unchanged; with this iteration's code they still pass, and on
the base they are red as before (leg table in iteration 2's notes; current lines:
(a) `:1952`, `:1963`; (b) `:1977`; (b2) `:2024`; stop with a counting record `:2045`; (c)
`:2064`; P2 `:2092`, `:2119`; adversary-1 `:2176`, `:2183`; carry removal `:2191`).

### (d) Existing assertions

- **Changed (iteration 2, kept):** `test_a_target_with_no_line_has_none_to_delete_and_no_recorded_tip_is_not_checked`
  (`:1740`, base `:1732`): its `{TARGET: (sb.LINE, None)}` subcase now expects the "not
  checked" step. Reason in iteration 2's notes: a line with no recorded tip that D is on is
  "this run did not check that line", the brief's required split of `unjudged`.
- **Not changed:** the brief's candidates `:1443`, `:1449`, `:1547`, `:1589` (base numbering)
  and the `:1553`/`:1595` pinned texts ("that line, the line of a re-run naming issue_O too, for
  that merge", "not as well"; "Naming issue_O too gives the re-run another line: delete … as
  well if it is there.") all pass unchanged. The per-re-run forecast is what keeps `:1553`'s
  single line: the "wait" re-run there is D alone, which nothing puts on a line.

## Refuting my own test

- **(a) Genuine red? Yes.** The project's gate,
  `PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh` (it reverts only the
  production hunks and keeps the test), on the final `patch.diff`: green leg `Ran 135 tests …
  OK`; red leg `Ran 135 tests … FAILED (failures=19)`; `PDCA-EVIDENCE: C4 PASS — red without
  the fix, green with it`. Of the 19, 16 fail on the end result, e.g. `D built on
  pdca-integration/main-r7f6a244aa164 at 67bc8a1dd6ef, which lacks 9aceeec14a2b` (the line name
  is fixed by the batch; commit ids change per run); 3 fail on the missing wording (the literal
  shape-1 batch `:1952`, the `:1740` subcase, the stop-after-wait case `:2303`). After the gate
  the worktree diff hashes the same as `patch.diff`
  (`bcc38633b3d654f4ae5401fb411dde94bf51f12c11f75dd2d581d1fc3278ea66`). I also ran the seven
  new cases with each other tree's production files swapped in (`git checkout HEAD --` the two
  files, plus `git apply --include='template/src/*' iteration-v2/patch.diff` for iteration 2),
  then put mine back (same hash): iteration 2 `Ran 7 tests … FAILED (failures=4)`, three on the
  outcome, e.g. `D built on pdca-integration/main-r7f6a244aa164 … which lacks …` (the
  adversary's case); base `Ran 7 tests … FAILED (failures=7)`, six on the outcome. Those are the
  two columns of the table above.
- **(b) Production path? Yes.** Every new case drives `flow._drive_and_act` the way the existing
  `ReissueCarry` cases do (`_run`, `:589-605`): the real carry, `_base_plans`, `_runnable`,
  `_bundle_bases`, `integrate.fold`, `_gone_branch`, `merged`. Stubbed: the leaves
  (`_drive_wave`, `_publish_bundle`, `publish.draft_texts`) and `gh` (the module's
  `subprocess.run` stub). `integrate.fold` is mocked to fail only in run 1 of the
  `_told_to_name_or_wait` cases (the brief's leg-(a) device, as `:1509` does). Each re-run is a
  second real `_drive_and_act` on the edited briefs and the real origin.
- **(c) Fixture includes the fault? Yes.** A real bare `origin` (`sb.StackFoldGit`); real squash
  merges pushed to `main`; the older lines are made by the real `integrate.fold` and hold R
  without P's (or A's) merge, one per re-run the case follows; the records are real `Onto
  branch` records `merged.counts_into` rejects; the merged branches are deleted. Which lines are
  deleted and which batch is re-run come from what the run printed, not from the test.

## Other runs

- `template/tests/test_stack_squash_merge.py`: 135 OK (128 before this iteration's cases).
- All `tests.test_flow_*`, `tests.test_integrate*`, `tests.test_merge*` (36 modules):
  `Ran 814 tests … OK`.
- T3 runner (`engine/scripts/run-suite.sh`) on the final tree: root suite `Ran 52 tests … OK`;
  driver suite (all of `template/tests`) `Ran 2964 tests … OK (skipped=2)`;
  `PDCA-EVIDENCE: root suite OK, driver suite OK`.
- Docs (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`; `render_site`: 70 pages, link
  audit OK. `docs/07-crosscutting.md` has no frontmatter, so `docs-immutability.yml` does not
  apply.
- Commit-ready: the target configures no Python formatter or linter (no pre-commit config, no
  ruff/flake8/black settings, no installed hooks; its workflows lint docs and check DCO, which
  publish adds). `git diff --check` is clean; no added Python line is over 100 columns, no added
  docs line over 82, matching the files; all three Python files compile.

## What I ruled out, with costs

- **Naming every mix of named ids (2^k re-runs).** Built, then replaced; costs above
  (enumeration at every naming hold of every run; 2^k lines per delete step). The shipped two
  re-runs plus the all-or-none rule is bounded at two lines per target.
- **An end-of-run line naming every re-run's line on every target.** Covers every print order
  too, but `_drive_and_act` leaves its wave loop five ways and can raise `PreflightError` after
  a wave's holds printed, so it needs a `try/finally` around the loop (about 15 lines plus the
  rewrap) and adds a new kind of output; the brief scopes the fix to the three sites ("the later
  stop names the full set instead"; no reprint). Possible follow-up.
- **The exact forecast (ask `_closure_members` against each re-run's batch).** Needs the
  re-run's `built` and `finished` sets, which this run cannot know while it is still printing
  (later waves may complete more); a wrong guess of "not finished" under-names.
  `_on_a_line_next` is 30 lines and a proven superset.
- **Modelling the carry's #694 `off_line` hint** ("re-issue once those bundles are carried, or
  out of the batch", `flow.py:1573`). That second choice is a re-run without the bundles the
  fold took back off the line, which the hint does not name ("see their lines"). Modelling it
  needs the carry to pass the fold's `holds` into the record as optional leave-outs (about 6
  lines in `_carry_finished`, a third kind in `Reissue`) and a fixture combining
  `test_flow_reissue_after_conflict_hold.py:701-745`'s shape (about 40 lines of setup) with a
  squash drop. Not done: it is #694's conflict advice, not one of the three squash-recovery
  sites the brief scopes, and the docs now say a batch put together any other way is not
  covered. Flagged below.

## For you to decide

- **The all-or-none rule is new advice.** With two or more ids to name, the run now tells the
  operator to name all of them or none; before, each hold offered "name or wait" on its own.
  Nothing is lost (naming an id is always possible), but it is a constraint the brief did not
  spell out. The alternative is the 2^k naming above.
- **Fitness for purpose (the reviewer's standing NEEDS-HUMAN).** Still advice: safe only for
  the re-runs the advice gives, with every named line deleted. A batch put together differently,
  or a skipped delete, can still build a dependent on a line without the merge, silently. The
  docs say so. Closing that needs the root-cause option (recording dropped prerequisites).
- **A delete step can sit in another bundle's line** (deferred adversary finding, unchanged):
  when a "name" hold or a stop adds a re-run after D printed, that re-run's line is named in the
  later line, not in D's. The brief's "delete the union" reading covers it.
- **The forecast over-approximates on purpose**, per re-run; worst case an extra
  "delete … if it is there".
- **The `off_line` hint's "or out of the batch"** is the one other printed choice that changes
  the batch and is not modelled (above).
- `Conflicts with: 865` stands: this patch rewrites `_runnable`'s hold lines and both
  `docs/07-crosscutting.md` paragraphs. Open PRs #907 and #906 touch the same doc.

## Housekeeping

Scratch files I left inside the worktree, untracked and not in `patch.diff`, under
`.scratch-861/`: copies of my two production files (taken before each swap and restored from),
copies of the base files, an intermediate diff, and the C4, T3 and docs logs
(`c4-run.log`, `t3-run.log`, `docs-run.log`). I created nothing outside the worktree and the
bundle.

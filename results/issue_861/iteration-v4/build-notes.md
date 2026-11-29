# Build notes — issue 861 / squash-recovery-names-every-line (iteration 4)

Target: eduralph/pdca-harness @ `main`, worktree at `origin/main` 43b112c. Line numbers are on
the patched tree unless marked "base". This build starts from iteration 3's patch
(`iteration-v3/patch.diff`), applied unchanged, and changes it as below. Iteration 3's own
notes stay true for everything not listed here; the parts that matter are repeated below with
current line numbers.

## What changed from iteration 3 (the carry-forward)

### The finding: two call sites of the shared record had no test

The adversary deleted `reissue=reissue` at the own-base call (`_bundle_bases` →
`integrate.build_bundle_base`, now `flow.py:1321`), and separately `reissue=rerun` at the
carry's own fold (now `flow.py:2041`). Every test stayed green both times. The finding was
right: the only own-base squash test (`test_a_bundles_own_base_stops_with_the_same_step`,
`test_stack_squash_merge.py:518`) calls `build_bundle_base` directly with no record, and no
test reached the carry's fold with a squash merge, because the carry's own check
(`_finished_head`, `flow.py:1499`) catches one first.

I added three end-to-end cases to `ReissueCarry` (`test_stack_squash_merge.py:2345-2446`). All
drive `flow._drive_and_act` through the existing `_run` (`:590`), on the real-git fixture, and
then follow every printed step with the existing `_every_step` (`:1853`). Each asserts the end
result first (no dependent COMPLETE on a tip without the merge), then the wording.

- **`_merged_once`** (`:2347`): a context manager. Inside it, `flow._fold_lines` is a thin
  wrapper that calls the real `_fold_lines` and, at the first fold that takes bundle `iid`,
  has the maintainer squash-merge `iid`'s PR (real git: `_squash`), delete its branch and
  change its record. That happens either just after the real fold pushes (`folded=True`) or
  just before it fetches (`folded=False`). Nothing in production is replaced; the wrapper only
  picks the moment a person outside the harness acts, the way `after_publish` already does
  for the in-run fold stop (`_fold_stops_on_a`, `:2009`).
- **`test_a_base_hold_after_the_carry_names_the_line_without_both`** (`:2405`, helper
  `_base_hold_on_b`, `:2372`): batch `P, B, R, D, F`. The carry asks to re-issue without P
  (squash-merged, record never counts). B is built in wave 0 and folded, then squash-merged
  (record never counts), so wave 1 cannot build D's own base (D `Depends on: B`). D's hold
  must name the line of the batch without P and B. F (`Depends on: R, P`) is on the line in
  the re-run (R finished), and an older line of `R, D, F` holds R without P's merge.
- **`test_a_base_hold_that_asks_for_no_drop_names_the_line_it_changes`** (`:2414`): the
  `_runnable` variant the adversary also named. P is out of the batch, so F's hold
  (`_runnable`) asks for P's drop. B's record counts, so D's base hold asks for no drop of its
  own; it must still name the line of the batch without B (`Reissue.delete_step`), because
  P's edge is gone.
- **`test_the_carrys_own_fold_names_the_line_without_every_id_too`** (`:2423`): batch
  `P, X, R, D`, D `Depends on: R, P, X`. The carry judges X clean (PR open), then X's PR is
  squash-merged and its branch deleted before the carry's fold fetches: the real fold stops
  on X in `_gone_branch` and the carry prints that as X's reason. Both X's line and P's line
  must name the line of the batch without P and X.

This is not a contrived window. The carry reads each PR (`gh`) and fetches, then folds; a
maintainer who merges in between gives exactly this. It is narrow, which is why no test
reached it.

**Mutation sweep on the final tree** (`.scratch-861/mutate.py`): for each of the ten call
sites that pass the record on, cut that one keyword, run the whole module, put the file back.
Every one of the ten is now caught:

| Site cut (final tree) | Cases that fail | On |
|---|---|---|
| `flow.py:1321` `_bundle_bases` → `build_bundle_base` | both base-hold cases | end result |
| `flow.py:3522` `_drive_and_act` → `_bundle_bases` | both base-hold cases | end result |
| `integrate.py:897` `build_bundle_base` → `_merge_published` | both base-hold cases | end result |
| `flow.py:2041` the carry → its `_fold_lines` | the carry's-own-fold case | end result |
| `flow.py:1474` `_fold_lines` → `fold` | 5: the carry's-own-fold case, 4 fold-stop cases | end result, 1 on wording |
| `integrate.py:663` `fold` → `_merge_published` | the same 5 | end result, 1 on wording |
| `integrate.py:1366` `_merge_published` → `_gone_branch` | 7 | end result, 1 on wording |
| `flow.py:3403` `_drive_and_act` → the carry | 7 | end result |
| `flow.py:3465` `_drive_and_act` → `_runnable` | 7 | end result, 1 on wording |
| `flow.py:3640` `_drive_and_act` → the in-run fold | 4 | end result, 1 on wording |

The first four rows are caught only by this iteration's cases: the two sites the adversary
named, and the two others on the same paths (`flow.py:3522` hands the record to
`_bundle_bases`; `integrate.py:897` hands it on inside `build_bundle_base`). The one wording
failure is the stop-after-wait case (`:2304`), whose base outcome was already right (iteration
3's notes). Log: `.scratch-861/mutation-sweep-final.log`. The script copies the fixed file back after
each cut; after the sweep both production files hash as before it.

**On the base** (C4's red leg, below), all three new cases fail on the end result: the
dependent is built on the older line, which lacks P's merge commit.

What each run prints, with the fix (first run of each case, printed by
`.scratch-861/show.py` into `.scratch-861/show.log`):

- carry + base hold: D's hold ends `… re-issue without issue_B, after dropping issue_B from
  the brief … (for this batch without issue_P, issue_B: pdca-integration/main-r4a39f6b10c29):
  with the edge gone nothing checks that line for the merge.` The carry's P line printed
  before wave 0 names the smaller set (`for this batch without issue_P: …`), which the brief
  allows ((b2)).
- `_runnable` drop + base hold: F's hold says `drop issue_P from issue_F's brief, then
  re-run`; D's hold ends `… re-issue without issue_B; leaving out issue_B gives the re-run
  another line on main, and with the edge to issue_P dropped nothing checks it for that
  merge: once this run ends, delete pdca-integration/main-r4a39f6b10c29 on origin if it is
  there.`
- carry's own fold: P's line and X's line both say `(for this batch without issue_P,
  issue_X: pdca-integration/main-ref1376602881)`.

### Smaller changes, from iteration 3's review notes

- **One `_capital`** (code review): moved to `integrate._capital` (`integrate.py:1580`), used
  by `Reissue.delete_step` (`:1727`) and by `_runnable` (`flow.py:931`, `:962`, `:980`);
  `flow._capital` is gone.
- **One dedupe rule** (code review): `reissue_batch` (`integrate.py:1544`) is now the batch
  without `without` plus `_to_name` (`:1531`), so the "add each named id once" loop exists
  once. Same output: both computed "not already in batch ∪ without".
- **"Record only what you print"** (code review's trap note): the `Reissue` docstring
  (`integrate.py:1605-1622`) now lists every site that prints the advice, the base hold and
  the carry's own fold included, and says a step records what its line asks before the line
  prints (`_gone_branch` before it raises), so each caller prints that line in full. All
  three callers do today (the carry's line `flow.py:2083`, with the reason from `skipped`;
  the base hold through `_base_hold_why`, `flow.py:1367`; the fold stop, `flow.py:3645`).
- **Stale docstring** (adversary's note): `_runnable`'s last sentence (`flow.py:788-791`) now
  says the "no line or no recorded tip: judged as before" rule is for a merged prerequisite,
  and that for a never-counting squash merge a line with no recorded tip is not judged and
  the step says so.
- **Docs** (`docs/07-crosscutting.md:833-858`): the hold of a bundle whose own base was to
  hold the merged prerequisite is named beside the fold's stop, as giving the same two steps
  and leaving out the bundle that merged, like a fold's stop. The paragraph is re-wrapped to
  the file's width (81 columns).
- **Test module docstring** (`:20-27`): lists the sites the cases cover.
- **Not done**: the code review's nit that `_on_a_line_next` turns ids into names two ways.
  It uses `cfg.bundle(x).name` for ids read off briefs, exactly as `_closure_members` does
  (`flow.py:1199-1200`), whose answer it forecasts, and `integrate._bundle_name` for batch
  ids, which may carry the prefix. Both give `issue_<id>` here; making them one would make
  the forecast read briefs differently from the thing it forecasts.

## What the change does (whole patch)

- **One record of the advice** (`integrate.Reissue`, `integrate.py:1605`), made once per run
  in `_drive_and_act` (`flow.py:3398`) and passed to the carry (`:3403`), `_runnable`
  (`:3465`), `_bundle_bases` (`:3522`) → `build_bundle_base` (`:1321`, `integrate.py:897`),
  and the in-run fold (`flow.py:3640`) → `_fold_lines` (`:1474`) → `fold` (`integrate.py:663`)
  → `_merge_published` → `_gone_branch` (`:1366`). It holds `without` (ids a line asks to
  re-issue without), `named` (ids a line asks to name, or wait for), `dropping` (target → ids
  whose edge a line asked to drop there) and `told` (lines some line asked to delete).
- **One computation of "batch − without, with or without the named ids"**: `reissue_batch`
  (`:1544`) and `reissue_batches` (`:1556`), beside the peer the brief named; `reissue_line`
  (`:1585`) renders it for `DROP_PREREQ`.
- **Carry** (`flow._carry_finished`): judges every target before folding or printing any
  (`flow.py:1980-2016`), records every `squashed`/`squashed_drop` id of every target
  (`:2020-2026`), then folds (`:2041`, with the record) and prints; each drop line names the
  record's lines for its target (`:2071`). Fixes base `flow.py:1868`, `:1946-1947`, `:1957`.
- **Fold stop and base hold** (`integrate._gone_branch`, `:1470-1490`): records its bundle as
  left out, a drop on its target when the record never counts, names the lines
  (`next_line`), then `delete_step` for re-runs the stop adds on targets with a drop. Fixes
  base `integrate.py:1462`.
- **`_runnable`** (`flow.py:898-966`): `here` (D on this run's line now) and `judged` (that
  line had a recorded tip and was read) replace base `unjudged`, which meant both "no recorded
  tip" and "not on the line" (base `flow.py:865-873`). Base `:915-925`, which named
  `asked | carryable` with nothing taken out, is gone. `_on_a_line_next` (`:1226`) is the
  forecast of whether a re-run puts D on a line.
- **Docs** (`docs/07-crosscutting.md:833-858`, `:954-976`): which lines the steps name (the
  lines of the two re-runs the advice gives — every id named, or none — across every target,
  with every "re-issue without" id left out), the all-or-none rule, "delete every line the run
  names", what is left to the operator, and how a dependent is judged to be on a line in a
  re-run.

## Why the union of named lines covers every target

Unchanged from iteration 3, with the base hold as one more site of the fold-stop kind (it
goes through the same `_gone_branch`). Take a target T where some line asks for an edge to be
dropped, and R, one of the (at most two) re-runs the advice gives at the end of the run.

1. R came into the record at some change c (the carry before wave 0, a "name" hold, a fold
   stop or base hold), or was there from the start.
2. Every drop line on T printed after c names R's line on T, or (D's own hold only) rules R out
   because the forecast says R cannot put D on a line, or skips it because R's line is this
   run's own line and was judged to have the merge.
3. Every drop line on T printed before c: T was in `dropping` when c printed, and c's line
   called `delete_step`, which names R's line on T because R is one of the re-runs c added.

So the union holds R's line for every T and both choices. Over-naming is possible;
under-naming is not, for the re-runs the advice gives.

## The test

`template/tests/test_stack_squash_merge.py`, appended to `ReissueCarry`. Only modules are
imported (`contextmanager` is stdlib); no symbol the change adds is used (`flow._fold_lines`
is on the base, same positional signature), so with the production hunks reverted every case
loads and fails on its assertions.

### (d) Existing assertions

- **Changed (iteration 2, kept):** the `{TARGET: (sb.LINE, None)}` subcase of
  `test_a_target_with_no_line_has_none_to_delete_and_no_recorded_tip_is_not_checked`
  (`:1741`, base `:1732`) now expects the "not checked" step: a line with no recorded tip
  that D is on is "this run did not check that line", the brief's required split of
  `unjudged`.
- **Not changed:** the brief's candidates `:1443`, `:1449`, `:1547`, `:1589` (base
  numbering), and the pinned texts of base `:1553`/`:1595`, all pass unchanged.

## Refuting my own test

- **(a) Genuine red? Yes.** The project's gate,
  `PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh` (it reverts only the
  production hunks and keeps the test), on the final `patch.diff`: green leg `Ran 138 tests …
  OK`; red leg `Ran 138 tests … FAILED (failures=22)`; `PDCA-EVIDENCE: C4 PASS — red without
  the fix, green with it`. Of the 22, 19 fail on the end result, the 3 new cases among them
  (`F built on pdca-integration/main-r4a39f6b10c29 at 100f548048e3, which lacks 9650f27d7157`
  for both base-hold cases; `D built on pdca-integration/main-ref1376602881 at 1a3be8534843,
  which lacks 9ab9a53b1d8e` for the carry's own fold). 3 fail on wording only, the same 3 as
  in iteration 3 (the literal shape-1 batch `:1953`, the `:1741` subcase, the stop-after-wait
  case `:2304`). After the gate the worktree diff hashes the same as `patch.diff`
  (`cb700e16c0cc34fb970e51116ee4b4e773c24c0f8f5f9770dc08012a1bd98cdf`). Each new case also
  fails on the end result under each cut of a site it pins (the sweep above).
- **(b) Production path? Yes.** Every new case runs `flow._drive_and_act` as the other
  `ReissueCarry` cases do (`_run`, `:590-606`): the real carry and its fold, `_base_plans`,
  `_runnable`, `_bundle_bases` → `integrate.build_bundle_base` → `_merge_published` →
  `_gone_branch`, `_announce_base_holds`, `integrate.fold`, `merged`. Stubbed: the leaves
  (`_drive_wave`, `_publish_bundle`, `publish.draft_texts`) and `gh` (the module's stub over
  `subprocess.run`). `flow._fold_lines` is wrapped, not replaced: the real one runs every
  time, and the wrapper only times the maintainer's merge. Each re-run is a second real
  `_drive_and_act` on the edited briefs and the real origin.
- **(c) Fixture includes the fault? Yes.** A real bare `origin` (`sb.StackFoldGit`); real
  squash merges pushed to `main` mid-run; real deleted branches; `Onto branch` records that
  `merged.counts_into` rejects (and a counting record in the second case); the older line is
  made by the real `integrate.fold` and holds R without P's merge. Which lines are deleted
  and which batch is re-run come from what the run printed, not from the test. The mutation
  sweep shows each case fails when the record is cut at the site it pins.

## Other runs

- `tests.test_stack_squash_merge`: 138 OK (135 in iteration 3).
- All `tests.test_flow_*`, `tests.test_integrate*`, `tests.test_merge*` (36 modules), on the
  final production code: `Ran 814 tests … OK`.
- T3 runner (`engine/scripts/run-suite.sh`) on the final tree: root suite `Ran 52 tests …
  OK`; driver suite (all of `template/tests`) `Ran 2967 tests … OK (skipped=2)`;
  `PDCA-EVIDENCE: root suite OK, driver suite OK`.
- Docs (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`; `render_site`: 70 pages, link
  audit OK. `docs/07-crosscutting.md` has no frontmatter, so `docs-immutability.yml` does not
  apply.
- C5 (`engine/scripts/run-prod-path.py`): `patch adds no new test file — nothing to assert`,
  empty as before, since the patch extends an existing module; (b) above is the real answer.
- Commit-ready: the target sets up no Python formatter or linter (no pre-commit config, no
  ruff/flake8/black settings, only sample hooks in `.git/hooks`); its CI lints and renders
  the docs, runs the root suites and checks DCO, which publish adds. `git diff --check` is
  clean; no added Python line is over 100 columns and no added docs line over 81, matching
  the files; all three Python files compile.

## What I ruled out, with costs

- **Timing the race by mocking the carry's read** (`_finished_head` or `merged.pr_state`
  returning OPEN while `gh` says MERGED): about the same length as the `_fold_lines` wrapper,
  but it replaces production judging with a stand-in. The wrapper keeps every production
  call real and changes only when the maintainer acts.
- **A unit test of `build_bundle_base` with a `Reissue`** (extend `:518`): about 12 lines, but
  it would call `integrate.Reissue`, a symbol this patch adds, which the module's rule
  forbids (on C4's red leg it dies with `AttributeError`, not an assertion), and it would not
  pin `flow.py:1321` or `:3522`.
- From iteration 3, still ruled out: naming every mix of named ids (2^k lines); an
  end-of-run line naming every re-run's line (a `try/finally` around the wave loop, about 15
  lines plus a rewrap, and a new kind of output); the exact forecast via `_closure_members`
  (needs the re-run's `built`/`finished`, unknown while the run prints); modelling the
  carry's `off_line` "or out of the batch" choice (about 6 lines in `_carry_finished`, a third
  kind in `Reissue`, about 40 lines of fixture).

## For you to decide

- **A carry line whose own fold stopped on a squash merge gives two steps that disagree.**
  In the third new case, X's line gives the full squash step in its reason (re-issue without
  X, drop it, delete the named line), then ends with the generic hint for a skipped fold:
  `— holding issue_D this run; get issue_X's PR open with its branch on origin (re-open it,
  `pdca publish X`, or re-drive issue_X), then re-issue.` A merged PR cannot be re-opened, so
  the first step is the one to take. This is older than the patch: base `flow.py:1923` (now
  `:2048`) gives every id the fold skipped the `open` hint, whatever the reason. Changing it
  changes which step is printed, not which line is named, so it is outside this brief.
  Possible follow-up: give a skipped id that `_gone_branch` left out (it is in
  `reissue.without`) no extra hint.
- **The docs sentence "That covers the re-runs the advice gives, and only those"** and the
  carry's `off_line` hint ("re-issue once those bundles are carried, or out of the batch")
  — the deferred adversary finding from iteration 3 — is still open for you: model that
  choice in `Reissue`, or narrow the sentence. Not changed here.
- **The all-or-none rule is new advice** (iteration 3): with two or more ids to name, the run
  says to name all of them or none. The alternative is 2^k named lines.
- **Fitness for purpose** (the reviewer's standing NEEDS-HUMAN): still advice. Safe only for
  the re-runs the advice gives, with every named line deleted. Closing that needs the
  root-cause option (recording dropped prerequisites), out of scope.
- **A delete step can sit in another bundle's line** (deferred, unchanged): a later line that
  adds a re-run names its line there, not in D's. The brief's "delete the union" covers it.
- `Conflicts with: 865` stands: this patch rewrites `_runnable`'s hold lines and both
  `docs/07-crosscutting.md` paragraphs. Open PRs #907 and #906 touch the same doc.

## Housekeeping

Scratch files I left inside the worktree, untracked and not in `patch.diff`, under
`.scratch-861/`: copies of the base and fixed production files (used for the swaps and
restored from; hashes checked after each), `mutate.py` and `show.py`, the reflowed docs
paragraph, and the logs (`c4-run.log`, `t3-run.log`, `docs-run.log`, `flow-suites.log`,
`show.log`, `mutation-sweep*.log`, `mutation-why.log`). I created nothing outside the worktree and the bundle.

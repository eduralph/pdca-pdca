# Build notes — issue 894 (stack-refresh-strict-line-level-work-guard), iteration 2

Target: eduralph/pdca-harness @ main, built on the wave's folded base
`pdca-integration/main-r779a4b382b38` at `8268424` (child-1 #893 folded on `43b112c`), in
`$PDCA_WORKTREE=/home/eddie/pdca/pdca-harness.pdca-wt-l0`. Line numbers are on that tree
with this patch applied, unless marked "base" (the folded base, `8268424`).

This attempt keeps iteration 1's design (its notes: `iteration-v1/build-notes.md`) and
fixes what the carry-forward found, plus the rest of the same class of bug. Iteration 1's
content that still holds is restated in short at the end.

## The carry-forward, and what else was wrong in the same way

The finding: `_dropped_lines` read the dropped lines from the hunk headers of
`git diff -U0`, and `diff.interHunkContext` joins nearby hunks, so the old-side range took in
unchanged lines and leg (v) turned into a false refusal. Confirmed in a scratch repo (5-line
file, lines 1 and 4 changed: `@@ -1 +1 @@` / `@@ -4 +4 @@` plain, one `@@ -1,4 +1,4 @@` with
`-c diff.interHunkContext=3`).

The judgement must give the same answer on every machine, so I checked every user/repo git
setting that reaches these two reads (git 2.53.0 here; release notes in
`/usr/share/doc/git/RelNotes`). Measured against iteration 1's own `_dropped_lines` /
`_blamed` (a scratch copy of its production code):

| setting | iteration 1 result | effect |
|---|---|---|
| `diff.interHunkContext=3` | range `(1, 4)` for changes at 1 and 4 | false refusal (the finding) |
| `GIT_DIFF_OPTS=--unified=3` (env) | range `(1, 5)` | false refusal; it beats `-U0` AND `--inter-hunk-context=0`, so the suggested flag alone does not fix this |
| a file line holding `\x0c@@ -1,9 +1 @@` | ranges `(2, 1), (1, 9)` | `str.splitlines()` splits on `\x0c`, `\r`, `\x85`, … and the tail reads as a hunk header |
| `blame.ignoreRevsFile` naming a missing file | `IntegrationError` (`git blame` exited 128) | every refresh dropped, every re-run |
| `blame.ignoreRevsFile` listing W's commit | W's edited line given to the commit before | silent loss |
| a textconv driver on the path | blame reads converted lines (it applies textconv by default; the diff passed `--no-textconv`), numbers shift | silent loss |
| `diff.algorithm=histogram` | `git diff` follows it; `git blame` follows it only from git 2.53 | silent loss in an equal-lines history (below); on older git also a diff/blame mismatch |
| `.gitattributes` `diff=<drv>` + `diff.<drv>.algorithm` | `git diff` follows it, `git blame` never does | same, and diff/blame read different alignments |
| `diff.indentHeuristic=false` | both reads follow it | no wrong answer seen, but the verdict depends on the machine |

## What changed in this iteration (`template/src/pdca_harness/integrate.py`)

- `_raw` (:2146) takes `config=` (`name=value` pairs passed as `git -c`, :2153), so the
  error text still names the git command (`args[0]`).
- `_LINE_DIFF` (:2182) = `("diff.algorithm=myers", "diff.indentHeuristic=true")` — git's
  default diff, given to BOTH reads so they align equal lines the same way. Given as
  config, not options: `git blame --diff-algorithm` exists only from git 2.53 ("git blame
  learns --diff-algorithm", 2.53.0 release notes), and from 2.53 blame reads
  `diff.algorithm`. A `-c` setting beats repo/global config and config from
  `GIT_CONFIG_COUNT` / `GIT_CONFIG_PARAMETERS` (checked).
- `_dropped_lines` (:2185) returns line numbers, not ranges. Call (:2192):
  `-U0 --inter-hunk-context=0 --diff-algorithm=myers` plus `config=_LINE_DIFF`
  (`--diff-algorithm` is the only thing that beats a `.gitattributes` driver's algorithm;
  `-c diff.algorithm` does not — checked). The `-` rows are counted from the hunk body
  (:2196-2206): each header sets the old start and the old-side line count, and rows are
  counted until that many old lines are read. So context from any source (`GIT_DIFF_OPTS`,
  joined hunks) is skipped, an empty context row (`diff.suppressBlankEmpty`) still counts,
  rows after the old side (the next section's `--- a/…` header of a type change) are never
  read as body, and the output is split on `"\n"` only.
- `_blamed` (:2209) takes those line numbers, joins neighbours into `-L first,last` ranges,
  and runs (:2223-2226) `blame --porcelain --no-textconv --no-ignore-revs-file … before
  ^cut` with `config=_LINE_DIFF`. `--no-ignore-revs-file` (2.23+) clears config-listed files
  before any is opened; the documented `--ignore-revs-file=""` still opens a missing
  configured file and dies (checked). Output split on `"\n"` only.
- `^cut` bounds the blame walk at the line's cut point. Lines older than the cut go to a
  boundary commit, which is never line work (`line_work` is built from `rev-list before
  --not cut`, :2262-2272), and blame's attribution to commits inside the range does not
  change (it still compares each commit with its parents, an outside parent included). This
  is for cost only: without it, blame of a dropped base line walks that file's whole
  history. No test needs it; the tests pass with and without it.
- `_lines_lost` (:2292-2293) passes `cut` through. Nothing else in the judgement changed.

`docs/07-crosscutting.md`: the refresh rule now says the count reads each file as stored
with git's default diff, whatever the user's git setup says (:995-998); "Known limits"
gains one accepted loss (:1033-1035): a bundle line the base removes while adding a line of
the same text close by, which the diff can pair. That limit is real with the pinned diff
too: scratch search, C = `a b a a a c`, W inserts `x` at line 5, main reverts and adds its
own `x` at line 4, myers drops line 4 (an `a`) and pairs W's `x` with main's. The brief's own
"blame both tips" rule has the same limit (blame of HEAD pairs the same way).

## Tests added this iteration (`template/tests/test_flow_continued_line_refresh_guard.py`)

All drive `flow._drive_and_act` → carry → `integrate.fold` → `_refresh_line` (:1841) →
`_lines_lost` (:2230) on real git. Settings go into the primary checkout's own
`.git/config` (`_git_setup`, :221); the fold's worktree is a linked worktree of it
(`_prepare_worktree`, integrate.py:2878-2888), so git reads them as a repo's config.

- `test_v_a_git_setup_that_widens_hunks_still_keeps_the_refresh` (:227): W on line 5, main
  edits 3 and 7; `diff.interHunkContext=3`, a missing `blame.ignoreRevsFile`, and
  `GIT_DIFF_OPTS=--unified=3` in the process env → kept, no warning, all four edits on the tip.
- `test_i_a_git_setup_that_moves_ws_line_to_another_commit_still_drops` (:244): W edits
  `s2` → `s2w` (blame's ignore heuristic only moves a line whose new text shares something
  with the old: `s2`→`w` stays with W, `s2`→`s2w` moves — checked), main reverts W and edits
  the line above; ignore file lists W's commit; a textconv driver adds a line on top →
  dropped naming W, `s2w` kept.
- `test_ii_a_diff_algorithm_the_setup_picks_does_not_choose_the_line_that_went` (:287) and
  `test_ii_blame_reads_ws_lines_with_the_diff_that_finds_what_went` (:292), via
  `_diff_algorithm_case` (:267) with `diff.algorithm=histogram` and a `.gitattributes`
  driver set to histogram. Histories found by a scratch search over small files and checked
  against git's real output: (1) `a a b a c`, W puts `d` on top, main turns the 2nd `a` into
  `d` — histogram drops `[2, 3]` and pairs W's `d` with main's, myers drops `[1, 2]`;
  (2) `c a b c a a a b`, W moves the last `b` up, main moves it elsewhere — myers puts W's
  line at 6, histogram at 7-8, and the myers diff drops 6. Both → dropped naming W.

Which test holds which part (each pin taken out in turn by filtering `_raw`'s arguments in a
scratch harness; "red" = that test fails):

| taken out | widens-hunks | moves-line | algorithm (diff) | blame algorithm |
|---|---|---|---|---|
| nothing | pass | pass | pass | pass |
| `--diff-algorithm=myers` on the diff | pass | pass | **red** | pass |
| `diff.algorithm=myers` on blame | pass | pass | pass | **red** |
| `--no-ignore-revs-file` | **red** | **red** | pass | pass |
| `--no-textconv` on blame | pass | **red** | pass | pass |
| iteration 1's code (all of it) | **red** | **red** | **red** | **red** |

Each setting alone also turns iteration 1 red where it should (scratch run: `diff.interHunkContext`
alone red, `GIT_DIFF_OPTS` alone red, missing ignore file alone red, ignore-revs alone red,
textconv alone red; `diff.algorithm` + `diff.indentHeuristic=false` with no equal-lines
history: green, as expected).

Not held by any test, on purpose: `--inter-hunk-context=0` (the body count already skips
context; kept because it is cheap and is what the finding asked for), `diff.indentHeuristic=true`
(both reads switch together, so no single run shows it; it only makes machines agree), the
`"\n"` splits (shown in the scratch probe above, too contrived for a flow test), `^cut`.

## Run results

- Project runner `engine/scripts/run-verify.sh` (with `PDCA_BUNDLE`, `PDCA_WORKTREE`):
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green: child-1 module
  `Ran 34 … OK`, guard module `Ran 18 … OK`. Red (production hunks reverted = child-1's
  code): child-1 module `failures=3` (the three cases this child changes, as in iteration 1),
  guard module `failures=11, errors=2`; the two errors are `UnicodeDecodeError` from (vii-a)
  and (vii-b), not load failures (no `_FailedTest` in the log). The new widens-hunks test is
  green on child-1's code, like leg (v): the path check never reads hunks.
- Full offline suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s tests`,
  CONTRIBUTING.md:26), run under `timeout`: `Ran 2999 tests in 140.947s — OK (skipped=2)`.
- `engine/scripts/run-docs-check.sh`: `lint_docs: OK`, site render + link audit OK.

## Refute-your-own-test

- **(a) Genuine red?** Yes. The project runner reverted the production hunks and the guard
  module went red (11 failures, 2 `UnicodeDecodeError` errors). For this iteration's change
  specifically: all four new tests fail against iteration 1's production code (scratch copy
  of `8268424` + `iteration-v1/patch.diff`'s `template/src` hunks, put first on
  `PYTHONPATH`), e.g. the widens-hunks test fails with iteration 1's own text "could not read
  who wrote the lines of shared.txt … `git blame` exited 128", and the pin table above shows
  each pin is needed by some test.
- **(b) Production path?** Yes. No stand-in for the readers or for git: the tests run the
  real `_dropped_lines` / `_blamed` through the real fold; only `gh`, the build/sign-off
  leaves and the PR-branch publish are stubbed (child-1's harness). The settings are real git
  config in the real checkout and a real environment variable.
- **(c) Fixture includes the fault?** Yes. The hostile setup is what the real `git` binary
  reads (iteration 1's failure text proves git opened the missing ignore file; the
  ignore-revs and textconv cases were first checked by hand to move the line in plain
  `git blame`). The histories carry the real revert and edits on `main`.

## Considered and not done

- `git blame --diff-algorithm=myers` instead of `-c diff.algorithm=myers`: on any git before
  2.53 blame exits 129 ("unknown option"), `_raw` raises, and every refresh is dropped with
  a warning on every re-run — a regression for most installs (Debian 12 ships 2.39). The
  config form is a no-op there (old blame is always myers) and pins it from 2.53.
- `--ignore-revs-file=` (empty name, the documented reset): checked, still dies on a missing
  configured file. `--no-ignore-revs-file` does not.
- Stripping `GIT_DIFF_OPTS` from the environment: would fix one source of context; counting
  body rows fixes every source, in ~10 lines, without an `env=` path in `_raw`.
- Blaming both tips (the brief's "blame both tips and compare"): the same answer (blame of
  HEAD hands each line unchanged from `before` to `before`, aligned by the same pinned
  diff), at the cost of a full blame of HEAD per judged path. Iteration 1's notes argue this
  at length; the pin makes it hold on every machine.
- A text-multiset count (no alignment at all): refuses whenever the base drops any line
  whose text a bundle line also has (`}`, blank lines), so ordinary base edits beside a
  bundle would stop every refresh; rejected.

## Residual risks (for the human)

- If a future git makes `git blame` follow a `.gitattributes` diff driver's algorithm (it
  does not in 2.53), `-c diff.algorithm` would not beat it; `--diff-algorithm` would, but
  only from 2.53. Not handled; speculative.
- Equal-text pairing (the new known limit above) can hide a loss; the policy says refuse
  more often, but nothing short of rename/move tracking tells the two lines apart.

## Carried from iteration 1 (unchanged by this iteration)

- Design: `_refresh_line` (:1841) judges with `_lines_lost` (:2230; base :1869 called
  `_undone_paths`); line work = commits a fold merged onto the line from a non-base side
  (:2262-2272); paths from `diff-tree -c` over line work, only those the merge changed; per
  path the dropped lines are blamed and line-work lines lost → refuse, else the removal
  check (path back to cut content) for bundle-touched paths; owners named from published
  tip AND merged head (`_own_by_bundle`, :2127); `_lost_note` (:2317) gives the brief's step.
  `_out` (:1970, base :1985), `_changed` (:1997, base :2012) and `_undone_paths` (:2053,
  base :2068) are untouched.
- Departures from the brief's letter (iteration 1 notes, "Where I departed"): the protected
  set (b) read as "commits a fold merged onto the line from a non-base side" (the literal
  reading fails leg (xi)); blame of `before` on the dropped lines instead of blaming both
  tips; (x)'s base edit 3 lines from W's; (vii-b) as W adding a line to an existing file.
- Child-1 tests changed in `template/tests/test_flow_continued_line_refresh.py`: the
  base-added-then-deleted case now expects no warning; two step texts follow the brief's (iv)
  step; the failed-check case fails `_cut_point` instead of `_undone_paths`.

NEEDS-HUMAN brief defect: (vii-a) re-run 2 and (vii-b) cannot be met end to end under the brief's own scope — `_keep_merge` → `_undone_paths` → `_changed` (which the brief says must NOT change) raises `UnicodeDecodeError` first.

Unchanged from iteration 1 (and listed in `deferred-findings.json` item 1): the refresh
never raises on a non-UTF-8 name, but after a kept refresh brings one in, the next merge
of a bundle branch onto that line stops in `_keep_merge` (a traceback, not an
`IntegrationError`). The (vii-a) test drives the second refresh as the carry's own fold
(`integrate.fold`, test :316-336) and (vii-b, :350) builds the earlier line by hand
(`_line_by_hand`, :338), both saying why. The follow-up is `_changed` reading through `_raw`
(sketch in iteration 1's notes), which the brief keeps out of scope. Decide: accept as is,
or ask for that follow-up here or in a new issue.

## Commit-readiness and housekeeping

- The target configures no formatter or commit hook (no `.pre-commit-config.yaml`, no
  `core.hooksPath`, no ruff/black/flake8 config); CI runs docs lint, DCO and render checks.
  Python lines ≤ 100 (the file's own maximum), the touched docs paragraph ≤ 80 columns,
  `lint_docs: OK`. The publish commit needs a DCO `Signed-off-by`.
- `patch.diff` was generated with `git diff HEAD` on the worktree (new test file added
  intent-to-add, then un-added); `git apply --numstat`: docs 38/23, integrate.py 226/35,
  child-1 test 27/26, new test 469/0. The worktree matches it byte for byte.
- Scratch work (probe scripts, scratch repos, a scratch copy of iteration 1's code, logs)
  is under the worktree's git-ignored `.cache/scratch-894/`; none of it is in the patch.
  `prod-only.diff.tmp` in the bundle is iteration 1's leftover, not part of this delivery.

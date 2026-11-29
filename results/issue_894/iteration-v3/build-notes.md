# Build notes — issue 894 (stack-refresh-strict-line-level-work-guard), iteration 3

Target: eduralph/pdca-harness @ main, built on the wave's folded base
`pdca-integration/main-r779a4b382b38` at `8268424` (child-1 #893 folded on `43b112c`), in
`$PDCA_WORKTREE=/home/eddie/pdca/pdca-harness.pdca-wt-l0`. Line numbers are on that tree
with this patch applied, unless marked "base" (the folded base, `8268424`).

This attempt starts from iteration 2's patch (`iteration-v2/patch.diff`, applied unchanged)
and fixes what round 2's Check found. The design is iteration 1/2's; their notes
(`iteration-v1/build-notes.md`, `iteration-v2/build-notes.md`) still hold and are summed up
at the end.

## The carry-forward

Finding (C5): `_lines_lost` read which line commits changed which paths from
`git diff-tree --stdin --name-only -z`. That output is one NUL-separated stream of commit
ids and path names with nothing to tell them apart, and the parser took any token equal to
a line commit's id as a commit header. A file whose name is another line commit's id was
therefore never recorded as a path; with no other path recorded, `_lines_lost` returned
`[]` before any blame ran, the refresh was kept, and the bundle's line was lost while the
run said `carried issue_W, issue_X`.

Reproduced first, before any fix: the new test
`test_i_a_file_named_like_a_commit_of_the_line_is_still_judged`
(`template/tests/test_flow_continued_line_refresh_guard.py:164`) follows the reviewer's
probe (X adds a file named after W's commit id on the line with `x\n`; main merges X,
reverts it, writes the file afresh as `main\n`; D re-issued with `Depends on: W, X`,
`Stacks on: W`). On iteration 2's code it fails with
`AssertionError: 0 != 1 : flow: carried issue_W, issue_X … before wave 0` — no warning, the
refresh kept: the reviewer's result.

## What changed in this iteration (`template/src/pdca_harness/integrate.py`)

1. **The parse** (`_lines_lost`, :2276-2293). `diff-tree` now runs in its raw form (no
   `--name-only`; still `--stdin -r -c --root --no-renames -z`, :2283). In raw `-z` output
   each commit's id is a token, and each changed path comes as a record that starts with
   `:` (one `:` per parent, `::` for a combined merge record) followed by exactly one path
   token (`--no-renames`: never the two-path rename/copy record). The loop reads a token
   as a path only right after such a record (`path_next`, :2282-2289), so a name equal to
   a commit id, or one that starts with `:`, is still a path, and a record is never a
   name. Checked in a scratch repo (`.cache/scratch-894/rawfmt`) with a file named after
   the root commit's id and one named `:colon`: the raw parse reads both as the paths of
   the commit that added them; the old parse took the id-named file for a commit header
   and gave `:colon` to the wrong commit. Also checked: with `diff.renames=copies` in
   config, `diff-tree` (plumbing) still gives one path per record; an empty commit prints
   nothing.

   Same answer on normal history: both forms over the last 400 commits of the harness
   repo itself (many merges, so the `-c` records are exercised) give identical per-commit
   path lists (399 commits with output, 1165 paths).

2. **A `--` after the revisions of every revision-only `rev-list` / `diff` the judgement
   runs.** Once (1) was in, the regression test still failed, now with the refresh dropped
   for a failed git step: `could not read issue_W's commits … `git rev-list` exited 128`.
   With a file named like W's tip checked out in the fold's worktree (the merged tree),
   `git rev-list <W's tip> …` dies with "ambiguous argument: both revision and filename".
   The line was safe (the refresh dropped) but the warning named a git failure and told
   the user to "check that checkout, then re-run", which fails the same way on every
   re-run. The brief's invariant also asks that the harness "says so, with the way out".
   Checked in a scratch repo which git calls do this check: `rev-list` and `diff` without
   `--` do (exit 128); `rev-parse --verify`, `merge-base --is-ancestor`, `cat-file -e`,
   `diff-tree --stdin`, `blame … -- path` and `merge` do not; `reset --hard <id>` does.
   Changed:
   - `_own_commits` (:2013; base :2027) — the call the regression hit;
   - `_cut_point`, both `rev-list` calls (:1988, :1992; base :2003, :2007);
   - `_raw_changed` (:2167) — `diff before HEAD` dies on a root file named `HEAD`;
   - `_lines_lost`'s two `rev-list` calls (:2261, :2263).

   `--` with no path after it ends the revisions and limits nothing, so every history
   without such a name gives byte-identical output. `_cut_point` and `_own_commits` are
   shared with `_undone_paths` (so with `_take_in_base` / `_keep_merge`, leg viii); `_out`,
   `_changed` and `_undone_paths` themselves are untouched, as the brief requires. The (viii)
   tests and the whole suite pass unchanged.

Both changes are needed; scratch copies of the production package, each with one part
taken out, run against the regression test:

| production code | regression test |
|---|---|
| iteration 2 (name-only parse, no `--`) | red: refresh kept, no warning, `carried issue_W, issue_X` (the loss) |
| new parse, no `--` | red: refresh dropped, but the warning is "could not read issue_W's commits … `git rev-list` exited 128" |
| `--` added, old name-only parse | red: refresh kept, no warning (the loss) |
| both (this patch) | green: one warning, `<id> (issue_X) would lose 1 line`, X's step; X's `x\n` on the tip D is built on |

## Tests added this iteration

Both in `template/tests/test_flow_continued_line_refresh_guard.py`, on real git through
child-1's helpers; only modules imported.

- `test_i_a_file_named_like_a_commit_of_the_line_is_still_judged` (:164): above. Asserts
  one warning naming the line, origin/main, `<W's id> (issue_X)`, "would remove
  issue_X's work" and X's step; not naming issue_W; `carried issue_W, issue_X`; X's `x\n`
  kept on the tip D was built on.
- `test_files_named_like_the_revisions_the_check_reads_never_stop_it` (:381): main adds
  files named `HEAD`, `origin/main`, the cut commit's id and the line's first commit above
  the cut (the names the judgement passes to git as revisions). No bundle touched them →
  kept, no warning, main's tip in the line, the files and W's work on it. Driven as the
  carry's own fold (`integrate.fold(…, refreshed=set(), folded_this_run=…)`), as vii-a's
  second refresh is, because the in-run check of a bundle's branch (`_keep_merge` →
  `_undone_paths` → `_changed`, unchanged) cannot run with a root file named `HEAD` (see
  residuals). On iteration 2's code it fails with "could not read the paths changed between
  … and HEAD … `git diff` exited 128"; on child-1's code with "could not read the
  first-parent chain of … `git rev-list` exited 128".
- Module docstring (:15-17) says names are never taken for commits or revisions.

Which test holds each `--` (each taken out in turn in a scratch copy,
`.cache/scratch-894/pins.py`; "red" = that test fails):

| `--` taken out | id-named file (:164) | revision-named files (:381) |
|---|---|---|
| `_cut_point` first `rev-list` (:1988) | pass | **red** |
| `_cut_point` second `rev-list` (:1992) | pass | **red** |
| `_own_commits` (:2013) | **red** | pass |
| `_raw_changed` (:2167) | pass | **red** |
| `_lines_lost` base-chain `rev-list` (:2261) | pass | **red** |
| `_lines_lost` line `rev-list` (:2263) | pass | **red** |

## Run results

- Project runner (`engine/scripts/run-verify.sh`, from the instance root with
  `PDCA_BUNDLE` and `PDCA_WORKTREE` set, under `timeout`):
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  Green: child-1 module `Ran 34 … OK`, guard module `Ran 20 … OK`.
  Red (production hunks reverted = child-1's code): child-1 module `failures=3` (the three
  child-1 cases this child changes, as in iterations 1-2: :351, :373, :400); guard module
  `failures=13, errors=2`. The two errors are `UnicodeDecodeError` from (vii-a) and (vii-b),
  as before; no `_FailedTest` (no load failure). Both new tests are among the 13 failures,
  each an assertion failure.
- Full offline suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`, CONTRIBUTING.md), under `timeout`: `Ran 3001 tests in 133.860s — OK (skipped=2)`
  (iteration 2: 2999; +2 new).
- `engine/scripts/run-docs-check.sh`: `lint_docs: OK`, render 70 pages, link audit OK.
  The docs are unchanged from iteration 2: nothing there describes the parse.

## Refute-your-own-test

- **(a) Genuine red?** Yes. The runner's red leg (child-1's code) fails both new tests on
  assertions. Against iteration 2's code (a scratch copy of `8268424` +
  `iteration-v2/patch.diff`'s `integrate.py` hunk, first on `PYTHONPATH`; its diff against
  this patch is exactly this iteration's change) both fail too, the first with the
  reviewer's own result. The tables above show each part of the change is needed by a test.
- **(b) Production path?** Yes. The tests drive the real `flow._drive_and_act` (the id test)
  and the real `integrate.fold` (the revision-names test) on real git; the real
  `_refresh_line` → `_lines_lost` → `diff-tree` / `rev-list` / `blame` run. Only `gh`, the
  build/sign-off leaves and the PR-branch publish are stubbed (child-1's harness). No
  symbol this change adds is imported.
- **(c) Fixture includes the fault?** Yes. The colliding name is the real id of W's real
  commit on the line, written by X's real commit, merged, reverted and rewritten on the
  real base; the revision-named files are real files on the real base, named with the real
  cut and line commit ids read from origin. The failures on the old code are git's own
  "ambiguous argument" exits and the real misparse, not simulated.

## Considered and not done

- **One `diff-tree --no-commit-id <commit>` per line commit** (no shared stream, so nothing
  to tell apart): about the same diff (~8 lines), but one git process per line commit
  instead of one in all — 2 in these tests, tens to hundreds on a long-lived line. The raw
  stream fixes the ambiguity in the one process.
- **One `rev-list before --not cut -- :(literal)<path>` per changed path** (as `_owned`
  does): one process per path the base merge changed (hundreds when the base moved a lot),
  and git's history simplification can pick a different set of commits than `-c` (which
  matches what blame gives a merge). Rejected.
- **Keep `--name-only` and guess better** (say, a token equal to a line commit counts as a
  header only when it was not seen before): a path token and a header token can be the
  same bytes; any guess can be fooled by a name chosen for it. Only the raw form's structure
  (a path always follows a `:` record) cannot be forged by a name, since a commit id never
  starts with `:`.
- **An in-band marker (`--format=%x00…`)**: a path may hold any byte but NUL, so any marker
  text can also be a path. Rejected for the same reason.
- **Running the judgement's git calls without a work tree** (`--git-dir` only, so git has
  no files to confuse with revisions): would need a second runner beside `_out` / `_raw`
  and changes how every call finds the repository. `--` is git's own separator: one token
  in each of six calls.

## Residual risks (for the human)

- Not changed, outside the judgement, same "ambiguous argument" class (base or child-1 code;
  each fails loudly, none loses a line):
  - `_reset_line` (:2349) runs `git reset -q --hard <tip>`. If the merged tree has a file
    named like the line's tip as found and the refresh is dropped, the reset fails and the
    fold stops with `_LineBroken`. Needs a file named after the line's own tip on the base.
    `git reset -q --hard <tip> --` works (checked).
  - `_changed` (:1997) and `_undone_paths`' own `rev-list` (:2088-2089) have no `--`, and
    the brief keeps them unchanged. A root file named `HEAD`, or a path equal to the base
    ref (`origin/main`), stops `_keep_merge` / `_take_in_base` (a plain `IntegrationError`).
    That is the case today for any stack-mode line, fresh or continued: with this patch the
    refresh no longer stops on such a name, but the next bundle-branch merge still does.
  - `_last_changed`'s `rev-list` (:1923; conflict naming only, falls back to no names) and
    `_unowned_work` (:1297, :1303; the #723 bundle-base check).
  A follow-up could add the same `--` to those; this patch keeps to the refresh judgement.
- A path name holding a newline is shown raw in the warning (as child-1's `_removed` shows
  its paths), so the one-line warning would wrap. Cosmetic.

## Carried from iterations 1-2 (unchanged by this iteration)

- Design: `_refresh_line` (:1841) judges with `_lines_lost` (:2231, called :1870; base
  :1869 called `_undone_paths`). Line work = commits a fold merged onto the line from a
  non-base side (:2266-2273). Paths from `diff-tree -c` over line work, only those the merge
  changed. Per path, the dropped lines (`_dropped_lines`, :2186) are blamed (`_blamed`,
  :2210) at `before`; line-work lines lost → refuse; else the removal check (path back to
  its cut content) for line-work-touched paths. Owners named from published tip AND merged
  head (`_own_by_bundle`, :2128). `_lost_note` (:2326) gives the brief's step. One pinned
  diff for diff and blame (`_LINE_DIFF`, :2183) whatever the user's git config says
  (iteration 2's fix).
- Departures from the brief's letter (iteration 1's notes): protected set (b) read as
  "commits a fold merged onto the line from a non-base side"; blame of `before` on the
  dropped lines instead of blaming both tips; (x)'s base edit 3 lines from W's; (vii-b) as
  W adding a line to an existing file.
- Child-1 tests changed in `template/tests/test_flow_continued_line_refresh.py`: the
  base-added-then-deleted case now expects no warning (:373); two step texts follow the
  brief's (iv) step (:351, :400); the failed-check case fails `_cut_point` instead of
  `_undone_paths` (:618).
- Docs (`docs/07-crosscutting.md`): the refresh rule (:992), the "both checks" sentence
  (:763), Known limits (:1028), the non-UTF-8 sentence (:1047).

NEEDS-HUMAN brief defect: (vii-a) re-run 2 and (vii-b) cannot be met end to end under the brief's own scope — `_keep_merge` → `_undone_paths` → `_changed` (which the brief says must NOT change) raises `UnicodeDecodeError` first.

Unchanged from iterations 1-2 (and in `deferred-findings.json`): the refresh never raises
on a non-UTF-8 name, but after a kept refresh brings one in, the next merge of a bundle
branch onto that line stops in `_keep_merge` (a traceback, not an `IntegrationError`). The
(vii-a) test drives the second refresh as the carry's own fold and (vii-b) builds the
earlier line by hand (`_line_by_hand`), both saying why. The follow-up is `_changed`
reading through `_raw` (sketch in iteration 1's notes); together with the `--` residuals
above it would make the in-run check name-proof too.

## Commit-readiness and housekeeping

- The target sets up no formatter, linter config or commit hook (no
  `.pre-commit-config.yaml`, no `core.hooksPath`, no `[tool.*]` sections); CONTRIBUTING.md
  asks for a DCO `Signed-off-by`, which the publish commit needs. Python lines ≤ 100 (the
  file's own maximum); `git diff --check` clean; docs lint clean.
- `patch.diff` is `git diff HEAD` of the worktree (the new test file added intent-to-add,
  then un-added); `git apply --numstat`: docs 38/23, integrate.py 240/40, child-1 test
  27/26, new test 522/0. The worktree matches it byte for byte, and the bundle's copy of
  the test file matches the worktree's.
- Scratch work (probe repos, scratch copies of iteration 2's and child-1's code, the pin
  script, run logs) is under the worktree's git-ignored `.cache/scratch-894/`; none of it is
  in the patch.
- One slip: an early probe wrote its stderr to `/tmp/err.3763983` (70 bytes, the text of
  one git "ambiguous argument" error). It is outside the roots I was given; I left it
  rather than run a delete command. Safe to remove.

# Build notes — issue 894 (stack-refresh-strict-line-level-work-guard), iteration 4

Target: eduralph/pdca-harness @ main, built on the wave's folded base
`pdca-integration/main-r779a4b382b38` at `8268424` (child-1 #893 folded on `43b112c`), in
`$PDCA_WORKTREE=/home/eddie/pdca/pdca-harness.pdca-wt-l0`. Line numbers are on that tree with
this patch applied unless marked "base" (`8268424`).

This attempt starts from iteration 3's patch (`iteration-v3/patch.diff`, applied unchanged)
and replaces its line count, which is what round 3's Check rejected. Everything else of
iterations 1-3 stands (summed up at the end).

## The carry-forward, and what changed

### 1. C5: the deleted-line proxy (replaced, not patched)

Round 3 judged a path by diffing the line tip against the merge (`git diff -U0`), blaming
only the `-` rows. With repeated text that diff can pick the base's copy of a line as the
one deleted and pair the bundle's line with another copy, so W's blame count fell 1 → 0
while the refresh was kept (the reviewer's `dup.txt` probe).

Checked in a scratch repo first (`.cache/scratch-894/probe1.sh`), on the reviewer's history:
`git blame` of the line tip gives W 1 line, of the merge 0 — the merge takes main's file
whole, and blame passes a file whose content equals a parent's straight to that parent.

Now (`template/src/pdca_harness/integrate.py`):

- **Both tips are blamed and counted per (path, protected commit)** (`_lines_lost`, :2256;
  the loop at :2321-2349), as the brief's rule says: `_written` (:2190) runs
  `git blame --porcelain` on the line tip and on the merge commit and counts header rows per
  commit (`_BLAMED`, :2182). A count lower after the merge is a loss. `_dropped_lines`,
  `_blamed` and `_HUNK` are gone, so no diff is parsed any more.
- **A third count, on the base's tip** (:2326-2340): for a protected commit the base also
  has (its PR merged with a merge commit; `based` = `rev-list base_ref --not cut`, :2328),
  the base tip's blame count must not be lower than the line's. Found while checking the
  fix: when the line also changed the file, the merge takes the file from neither side whole,
  `git blame` of the merge pairs lines with the line's side first, and of two equal lines it
  can give the base's copy to W. Scratch repo (`probe1.sh … both`): blame of the merge gives
  W 1 line though main reverted it; blame of main gives W 0. The merge can keep no more of a
  commit's lines than the base kept, so a lower base count is a loss.
- **Protected commits now include (a) as the brief defines it** (:2304-2312): an owner's own
  commits (`_own_commits` from its published tip AND merged head, `_owner_tips`, :2238) among
  the commits the line has from the base's side (`rest`). Round 3 protected only commits a
  fold merged from a branch, so a bundle whose PR merged into main, came onto the line
  through a refresh, and was then reverted on main lost its lines silently. Reached in a real
  flow: `test_a_bundles_work_a_refresh_brought_onto_the_line_is_its_own` (test file :603).
  `_owner_tips` (a `gh pr view` per owner) runs only when such a commit changed a path the
  merge changed (:2310), or on the refusal path to name owners (:2352-2355).

### 2. Submodules (gitlinks)

- `_written` gives a gitlink (mode 160000) one line, attributed to the commit that last set
  it (`git rev-list -n 1 <rev> --not <cut> -- :(literal)<path>`, :2202-2205), so blame is
  never run on it. Scratch check (`probe2.sh`): `git blame` on a gitlink exits 128 ("no such
  path"); `rev-list -n 1` names the commit that set it.
- `_raw_changed` (:2164) now reads `git diff-tree -r -z --no-renames --ignore-submodules=none`
  and returns each path's mode on both sides, which `_written` needs.
- **`--ignore-submodules=none` on every diff the judgement reads** (:2171, :2224). Found while
  building the test (`probe4.sh`): a tracked `.gitmodules` with `ignore = all` hides a
  gitlink change from `git diff` AND from plumbing `git diff-tree`, so round 3's code
  never even judged the path and kept the refresh silently. `rev-list` path history is not
  affected (checked).

Regression: `test_a_submodule_commit_a_bundle_set_is_one_line_it_put_there` (:473): W moves
`sub` on, main merges W and moves it on again, with `.gitmodules` `ignore = all`. Refused
as `sub (issue_W) would lose 1 line` with the step; `sub` stays at W's commit on the tip D
is built on.

### 3. Settings that could change the count, each now pinned by a test

- `_LINE_DIFF` (`-c diff.algorithm=myers -c diff.indentHeuristic=true`, :2187): checked
  (`probe3.sh`) that git 2.53's blame follows `diff.algorithm` but not a `.gitattributes`
  driver's algorithm, and that `-c` overrides the user's setting. No round-3 test bit on it
  under the new count, so I searched small random histories (`search_alg.py`, the fixture's
  own steps) for one where the user's histogram setting flips the verdict: t165 —
  `test_ii_blame_counts_with_one_diff_whatever_the_setup_says` (:355). With the pin: dropped;
  with the user's histogram: kept, W's move lost.
- `--no-textconv`: the round-3 textconv test (a driver that adds a line on top) no longer
  bit, since both tips shift alike. Reworked to a driver that strips spaces at line ends
  while W only adds trailing spaces (:301): blame through it sees no change by W.
- `--no-ignore-revs-file`: pinned by :283 and :301 as before.

## Evidence

All test runs below are the project's runner shape (`cd template && PYTHONPATH=… python3 -m
unittest tests.<module>`) under `timeout`, or `engine/scripts/run-verify.sh` itself.

- **C4 runner** (`engine/scripts/run-verify.sh`, instance root, `PDCA_BUNDLE` and
  `PDCA_WORKTREE` set, under `timeout`) on the final patch:
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green: child-1 module 34 OK,
  guard module 25 OK. Red (production hunks reverted = child-1's code): child-1 module
  `failures=3` (the three child-1 tests this child changes, as in rounds 1-3), guard module
  `failures=18, errors=2`. The two errors are `UnicodeDecodeError` from (vii-a) and (vii-b),
  as before; no `_FailedTest`.
- **Each part of the fix is needed by a test.** Scratch copies of the package with one part
  taken out (`.cache/scratch-894/mkvariant.py`; each copy differs from the final file only
  there), whole guard module each (`pins.log`):

  | taken out | guard tests that fail |
  |---|---|
  | the whole fix (child-1's code) | 18 failures + 2 errors |
  | round 3's code (its `integrate.py` hunk) | the 4 new tests: :222, :228, :473, :603 — each "0 != 1 … carried issue_W, issue_X": refresh kept, no warning |
  | the base-tip count | :228 |
  | `--ignore-submodules=none` | :473 (refresh kept silently) |
  | gitlink handling in `_written` | :473 ("could not read who wrote the lines of sub … `git blame` exited 128": round 3's finding) |
  | owners' own commits from the base's side | :603 |
  | the `diff.algorithm` pin | :355 |
  | `--no-ignore-revs-file` | :283, :301 |
  | `--no-textconv` | :301 |

  One slip, corrected: my first "round 3" copy was built with `git apply` run inside the
  worktree's `.cache/` subfolder, which silently skipped the patch, so it was child-1's code.
  I noticed because its results matched child-1's row exactly, rebuilt it with `patch -p1`
  from the `integrate.py` part of `iteration-v3/patch.diff`, and checked it (it has
  `_dropped_lines`). The row above is the rebuilt one.
- **Full offline suite** (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`, CONTRIBUTING.md), under `timeout`: `Ran 3005 tests in 138.840s — OK (skipped=2)`
  (round 3: 3001; +4 new tests).
- **Root suite** (`python3 -m tests.run_root_suite` with the instance venv's python, which has
  copier): `Ran 52 tests — OK`. The first run errored 3 times in `shutil.copytree` on a
  dangling symlink in one of my scratch repos (`.cache/scratch-894/p2a/repo/link -> b.txt`;
  the suite copies the whole worktree). I gave it the missing target instead of deleting
  anything; no dangling link is left under `.cache` (`find .cache -xtype l` is empty).
- **Docs**: `lint_docs: OK`; `render_site: link audit OK` (70 pages); `docs_links: 629
  relative links … 0 broken`; `adr_index: 14 ADRs, 0 problems`; docs-check checker tests OK.
- **Production-import scanner** (`template/scripts/checks/test_exercises_production.py`,
  `PDCA_PROD_PACKAGE=pdca_harness`): "added test(s) import the production package".

## Refute-your-own-test

- **(a) Genuine red?** Yes. The runner's red leg (child-1's code) fails 18 guard tests on
  assertions and errors 2 on `UnicodeDecodeError`; the new tests fail on round 3's code with
  the reviewer's own symptom ("refresh kept, W carried"); and the table shows each part of
  the change is needed by at least one test.
- **(b) Production path?** Yes. The tests drive the real `flow._drive_and_act` → `integrate.fold`
  → `_refresh_line` → `_lines_lost` → `git blame` / `diff-tree` / `rev-list` on real git; only
  `gh`, the build/sign-off leaves and the PR-branch publish are stubbed (child-1's harness).
  The test module imports only `integrate` (and loads child-1's test module by path); no
  symbol this change adds.
- **(c) Fixture includes the fault?** Yes. The reverts are real `git revert -m 1` on the real
  base; the repeated-text files, the gitlinks (`update-index --cacheinfo 160000,…`) and the
  `.gitmodules` with `ignore = all` are real commits; the setups (`diff.algorithm`, textconv,
  ignore-revs) are real git config on the checkout the fold's worktree belongs to. The
  failures on old code are the real keep/drop decisions, not simulated.

## Considered and not done (with the cost)

- **Blame of both tips only, no base-tip count.** The brief's letter. Misses :228 (red in
  the table). The base-tip count costs 15 lines (:2326-2340), one `rev-list base_ref --not
  cut` per judgement, and one more blame per judged path, only where a protected commit
  with a line there is in the base. It only ever adds a refusal, so it is in the direction
  the brief's Default rule and the sign-off's "refuse more often" point.
- **Counting a squash or rebase merge's commit as the bundle's** (to fix the two squash
  limits below). Sketch: per owner, `merged.merge_and_head` → the PR's merge commit `S`;
  `_carries` S on the base and not the head; credit lines blame gives `S` on the merge to
  that owner, and for the base-side check blame the merge base too. About 40 lines, plus a
  `gh pr view` per owner with lines in a judged path on every refresh (not only on refusal),
  and a rebase merge is only partly covered (`mergeCommit` names only the last rebased
  commit). Not done: the brief says "the squash commit is the base's" (Cases 3), and its
  Default rule says "it never keeps a refresh on a guess"; crediting S's lines to W is a
  keep on a guess about whose lines they are.
- **A text multiset check (copies of a text on the merge base vs the base tip).** Refuses
  when the base drops its own blank line next to a bundle's blank line. Checked
  (`explore_test.py`, "merge commit + base drops its own blank line"): the shipped count
  keeps that refresh, as (v) wants.
- **Blaming the merge with the base's side first** (a commit with the parents swapped).
  Catches :228 too, but for every unmerged bundle it lets xdiff pair the last line of an
  inserted block (`}`) with an equal line of the base's: a refusal on ordinary edits beside
  a bundle's lines. Rejected for (v).
- **Advisory from round 3: call `gh` only for commits the published tips leave unexplained.**
  Not done: the brief asks for both tips for (x), and the call is now made only on the
  refusal path or when the base-side commits matter.

## Residual risks (for the human)

1. **Squash/rebase merges (documented, docs/07-crosscutting.md Known limits).** Checked in
   `explore_test.py`:
   - False alarm: after main squash-merges W, any later main edit of a file only W changed on
     the line drops every refresh (blame gives the line to the squash commit, the base's).
     The step works: delete the line, re-run; the re-run then refuses W as squash-merged
     (#626's `SQUASH_STEP`, "stack mode needs merge commits"). Round 3's code kept these.
   - Miss: main squash-merges W (kept refresh), then reverts the squash, the line changed
     the same file, and the reverted line's text is on another line of the file → kept,
     W's line lost (`b b b c b c a z` → `b b b b c b a z`). Needs all four together.
2. **Reverted moves among repeated text** (not in the docs: by the brief's definition, a line
   blame still gives to W is held). W swaps or moves equal-text lines, main reverts W and
   edits the same file elsewhere; git's diff can pair the revert's lines so that blame still
   gives W a line on main and on the merge. The search found such histories under myers
   (t30: `a c a b a c` → W `a a c b a c` → main reverts and edits line 3 → kept). With the
   whole file reverted the path test still refuses; with an edit beside, not.
3. `_undone_paths`' `unread` argument (child-1, #893) now has no caller; left as is, since
   the brief keeps `_undone_paths` unchanged (base :2068-2109, here :2054-2095). A follow-up
   can drop it.
4. Unchanged from round 3: `_reset_line` (:2382) and the in-run path check (`_changed`,
   `_undone_paths`, `_keep_merge`) have no `--` and decode strictly; a file named like the
   line's tip, or a non-UTF-8 name among the line's changes, stops the fold loudly there
   (never a lost line).

NEEDS-HUMAN brief defect: (vii-a) re-run 2 and (vii-b) cannot be met end to end under the brief's own scope — `_keep_merge` → `_undone_paths` → `_changed` (which the brief says must NOT change) raises `UnicodeDecodeError` first.

(Unchanged from rounds 1-3, also in `deferred-findings.json`: the (vii-a) test drives the
second refresh as the carry's own fold and (vii-b) builds the earlier line by hand, each
saying why.)

## Carried from rounds 1-3 (unchanged by this round)

- `_refresh_line` (:1841) judges with `_lines_lost` (call :1870; base :1869 called
  `_undone_paths`) and words a refusal with `_lost_note` (:2359), the brief's (iv) step.
- The raw `diff-tree` record parse (now `_changes`, :2212) that never takes a path for a
  commit id (round 2's finding), and the trailing `--` on the judgement's revision-only
  `rev-list` calls, `_cut_point` (:1981) and `_own_commits` (:2004) (both shared with
  `_take_in_base` / `_keep_merge`; output byte-identical for any history without such a name;
  the (viii) tests pin their wording).
- `_owned` (:2098) shares `_own_by_bundle` (:2128) with the judgement; same result for one
  tip per owner.
- Child-1 tests changed in `template/tests/test_flow_continued_line_refresh.py`: the
  base-added-then-deleted case now expects no warning; two step texts follow the brief's (iv)
  step; the failed-check case fails `_cut_point` instead of `_undone_paths`.
- Departures from the brief's letter (round 1, still): protected set (b) read as "commits a
  fold merged onto the line from a non-base side" (it has to include W's commits main
  merged, for (xi)); (x)'s base edit 3 lines from W's; (vii-b) as W adding a line to an
  existing file. This round adds the brief's (a) for commits from the base's side, and the
  base-tip count (above).

## Commit-readiness and housekeeping

- The target sets up no formatter, linter config or commit hook (no `.pre-commit-config.yaml`,
  no `pyproject.toml`, no active hooks in `.git/hooks`, no `core.hooksPath`). CI checks DCO,
  docs lint/render/links/ADR index and the root render; all run clean above. CONTRIBUTING.md
  asks for a `Signed-off-by`, which the publish commit needs. Python lines ≤ 100 (the
  files' own maximum); docs paragraphs re-wrapped at 80 with code spans kept whole;
  `git diff --check` clean.
- `patch.diff` is `git diff HEAD` of the worktree (the new test file added intent-to-add,
  then un-added); `git apply --numstat`: docs 48/23, integrate.py 273/40, child-1 test 27/26,
  new test 628/0. The worktree reverse-applies it cleanly (= base + patch), and the bundle's
  copy of the test file matches the worktree's.
- Scratch work (probe repos, package copies, search repos, logs) is under the worktree's
  git-ignored `.cache/scratch-894/` (about 48 MB outside its `.git` folders). Safe to remove;
  while there, the root suite copies it (that run took 167 s).

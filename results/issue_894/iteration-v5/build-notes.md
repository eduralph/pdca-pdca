# Build notes — issue 894 (stack-refresh-strict-line-level-work-guard), iteration 5

Target: eduralph/pdca-harness @ main, built on the wave's folded base
`pdca-integration/main-r779a4b382b38` at `8268424` (child-1 #893 folded on `43b112c`), in
`$PDCA_WORKTREE=/home/eddie/pdca/pdca-harness.pdca-wt-l0`. Line numbers are on that tree with
this patch applied unless marked "base" (`8268424`).

This attempt starts from iteration 4's patch (`iteration-v4/patch.diff`, applied unchanged)
and adds what round 4's sign-off asked for. Nothing else of round 4 changed.

## The carry-forward: refuse a squash- or rebase-merged bundle, never lose it silently

Round 4 kept a refresh silently when main squash-merged W, a refresh was kept, and main then
reverted the squash and edited beside it, with X also changing that file and the reverted
line's text still elsewhere in the file. I replayed the reviewer's history in a scratch repo
(`.cache/scratch-894/probe-dup`): the merged `dup.txt` is `b b b b c b a z`, and
`git blame` of the merge gives line 5 (main's own `c`) to W's commit, so W's count stays at
1 though W's `c` is gone. Round 4's base-tip count could not catch it: W's commit is not on
main after a squash.

### What changed (`template/src/pdca_harness/integrate.py`)

- **The check** (`_lines_lost`, :2330-2335): once the merge changes a path a protected
  commit changed (`touched`), the owners' own commits are read (`_own_by_bundle` over
  `_owner_tips`, :2333), and `_squashed` (:2374-2392) asks, for each owner whose own commits
  changed one of those paths, whether its PR was squash- or rebase-merged into the base. It
  reuses `_squash_merged` (:1771, base :1769) unchanged: the PR is MERGED, the base has its
  merge commit, the base lacks its head. Any such owner → `_lines_lost` returns it and counts
  nothing (`(lost, squashed)` is now its result, :2262-2273).
- **Where it sits**: after the two "nothing to judge" exits (:2319-2320, :2330-2331), so a
  merge that changes no path a protected commit changed is still kept with no blame run and
  now also no host read (brief Cases (6)); before the count, so a refused refresh runs no
  blame.
- **The warning** (`_squash_note`, :2418-2441; picked in `_refresh_line`, :1881-1884): for
  each such bundle, its PR, the merge commit the base has, and the files with the bundle
  (`dup.txt (issue_W)`), then `SQUASH_STEP` (:1744, base :1742) and, for a record that never
  counts (`merged.counts_into`), `DROP_PREREQ` (:1755) naming the re-issued batch's line
  through `reissue_line` (:1760). This is how `_gone_branch` composes it (:1710-1720, base
  :1708-1718; on `origin/main` 43b112c it is :1451-1462, the ":1459" the sign-off cites).
  `_refresh_line` now takes `base` and `batch` for that last part (:1842-1844); `fold`
  passes them (:888-890).
- **Why the refresh needs its own check**: the carry already names a squash-merged bundle
  (`flow._finished_head`, flow.py:1415-1447), but only when the PR's head is on neither the
  base nor the line (flow.py:1433-1437). W's head is on the line here, so the carry carries W
  and nothing else says "squash".

Example warning (leg (vi), from a real run):

> integrate: refresh dropped — pdca-integration/main-r2b6926a4cf56 is not brought up to date
> with origin/main before its bundles: issue_W's PR https://example.test/pr/W was squash- or
> rebase-merged (origin/main has its merge commit b3626a706487, not the head it merged), so
> origin/main has issue_W's work only as commits of its own; merging it changes dup.txt
> (issue_W), and whether issue_W's work on pdca-integration/main-r2b6926a4cf56 survives that
> cannot be told; stack mode needs merge commits: update each branch built on issue_W from
> origin/main (GitHub's "Update branch") or rebuild it from origin/main, then re-issue
> without issue_W. This fold continues it from its tip on origin without origin/main.

### Docs (`docs/07-crosscutting.md`)

- :1038-1045 — the "second accepted loss" (a reverted squash copy passing unseen) is replaced
  by the refusal: after a squash or rebase merge of a bundle's PR, every merge that changes a
  file the bundle changed on the line is refused, even an edit beside its lines, and the
  warning names the PR and gives the squash step. The only accepted loss left is the reverted
  removal beside another base edit (:1045-1047), as the brief says.
- :1010-1011 — "nor does an edit of your base beside a bundle's lines" now adds "unless your
  base squash- or rebase-merged that bundle's PR (see the limits below)", so the two
  sentences do not contradict.
- Two spots re-wrapped where round-4 text had short leftover lines (only lines this patch
  already adds).

### Tests (`template/tests/test_flow_continued_line_refresh_guard.py`)

- `_squashed` helper (:145-156): ONE warning naming W's PR, "squash- or rebase-merged", the
  squash commit, `<path> (issue_W)` and `integrate.SQUASH_STEP` (an existing symbol, not one
  this change adds), NOT the removed-line step, ending on the line as found.
- :402 `test_vi_a_squash_reverted_after_a_kept_refresh_drops_the_next` — brief leg (vi), now
  expecting the squash step: the sign-off's leg "squash-merge, kept refresh, revert +
  adjacent edit → dropped with SQUASH_STEP, W's line kept". Built by `_squash_w` (:382, which
  asserts W's head is not on main) and `_squash_kept_then_reverted` (:390).
- :423 `test_vi_a_squash_reverted_where_the_file_still_holds_its_text_drops_the_refresh` —
  the reviewer's probe (`b b b c b a a`, W adds a second `c`, X changes the last line).
- :444 `test_vi_a_squash_merged_bundle_costs_the_refresh_once_the_merge_changes_its_files`
  — the scope: re-run 1 changes only X's file → kept; re-run 2 edits beside W's line in W's
  file (nothing lost) → refused with the squash step.
- :410 `test_vi_the_step_drops_the_edge_too_for_a_record_that_never_counts` — W's record
  names an old repo name, so the step ends with `DROP_PREREQ` and the line of `[X, D, E]`.
- Module docstring (:17-22) says the rule.

Red/green, each run through the runner's command shape (`cd template && PYTHONPATH=<src>
python3 -m unittest …`) under `timeout`:

| code under test | the four squash legs |
|---|---|
| this patch | all pass |
| child-1's code (the C4 red leg) | all fail |
| round 4's code (scratch package, `integrate.py` = base + `iteration-v4` hunk, import path checked) | all fail; :423 fails with NO warning (`0 != 1`): refresh kept, W's line lost — the reviewer's symptom; :402, :410, :444 fail on the old removed-line wording |
| this patch, squash check on every owner (variant "allowners") | only :444 fails (its re-run 1 is refused) |
| this patch, no `DROP_PREREQ` part (variant "nodrop") | only :410 fails |

One slip, corrected: my first run "against round 4's code" printed the new wording. My
scratch runner had put the worktree's `src` first on `sys.path`, overriding `PYTHONPATH`. I
removed that, printed `pdca_harness.__file__` to confirm the scratch copy loads, and re-ran:
the table's row is that second run.

## Evidence

- **C4 runner** (`engine/scripts/run-verify.sh`, instance root, `PDCA_BUNDLE` and
  `PDCA_WORKTREE` set, under `timeout`) on the final `patch.diff`:
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green: child-1 module 34 OK,
  guard module 28 OK. Red (production hunks reverted = child-1's code): child-1 module
  `failures=3` (the three child-1 tests this child changes, as in rounds 1-4), guard module
  `failures=21, errors=2` (round 4: 18 + 2; +3 for the new legs). The two errors are the
  (vii-a)/(vii-b) `UnicodeDecodeError`s, as before; no `_FailedTest`. After the run the
  worktree diff is byte-identical to `patch.diff`.
- **T3** (`engine/scripts/run-suite.sh`): root suite `Ran 52 tests — OK`; driver suite
  `Ran 3009 tests — OK (skipped=2)` (the reviewer counted 3006 for round 4; +3 new tests).
- **Docs**: `run-docs-check.sh` → `docs lint clean, site render + link audit clean` (70
  pages); `docs_links: 629 relative links in 76 Markdown files, 0 broken`;
  `adr_index: 14 ADRs, 0 problems`; docs-check checker tests `Ran 6 — OK`. TMPDIR for the
  render was set inside the worktree's `.cache`.
- **Production-import scanner** (`run-prod-path.py`, `PDCA_PROD_PACKAGE=pdca_harness`): "1
  added driver-suite test(s) import the production package".
- `git diff --check` clean; Python lines ≤ 100 (the files' own maximum); added docs lines
  ≤ 80.

## Refute-your-own-test

- **(a) Genuine red?** Yes. With the production hunks reverted (the C4 red leg) all four
  squash legs fail on assertions; on round 4's code they fail too, and :423 fails exactly as
  the sign-off describes (no warning, refresh kept, W's line lost). Each new part is needed
  by a test (the variant rows above).
- **(b) Production path?** Yes. The legs drive `flow._drive_and_act` → `integrate.fold` →
  `_refresh_line` → `_lines_lost` → `_squashed` → `_squash_merged` → `merged.merge_and_head`,
  on real git; only `gh`, the build/sign-off leaves and the PR-branch publish are stubbed
  (child-1's harness). The test imports only modules; `integrate.SQUASH_STEP`,
  `integrate.DROP_PREREQ` and `integrate.integration_branch` exist on the base.
- **(c) Fixture includes the fault?** Yes. The squash is a real single commit on main with
  W's head never on main (asserted, :387); the revert is a real `git revert` of it; the edits
  are real commits; the `gh` stub reports the PR MERGED with that squash commit as its merge
  commit, per `merge_and_head`'s contract. The repeated-text history is the reviewer's own.

## Considered and not done (with the cost)

- **Check every owner, not only those whose files the merge changes** (the sign-off's words
  read literally: "when an owner's PR is recorded merged but its merged head is not an
  ancestor of base_ref"). Sketch, replacing :2332-2335:

      if squashed := [(o, oid, sorted(touched)) for o in owners
                      if (oid := _squash_merged(cfg, o, wt, base_ref))]:
          return [], squashed

  and deleting `_squashed` (−19 lines). Not chosen: it refuses refreshes that cannot lose
  any of the squash-merged bundle's work, because the merge leaves all of that bundle's files
  alone (variant "allowners": :444's re-run 1 is refused). The shipped check refuses whenever
  the merge changes a file the bundle's own commits changed, which covers every history in
  which its work could go, removals included. Cost of the shipped version: `_owner_tips` (one
  `gh pr view` per owner with a record) now runs on every refresh that has a path to judge,
  plus one `gh pr view` per owner at stake; round 4 ran `_owner_tips` only on a refusal or
  for base-side commits. **For the human:** if the literal reading is wanted, it is the
  one-hunk change above, and :444's first half flips to "refused".
- **Crediting the squash commit's lines to the bundle** (so the count could see a reverted
  squash). About 40 lines (round 4's sketch) plus a host read per owner on every refresh.
  Not done: the sign-off chose the refusal, and stack mode does not support squash merges.

## Residual risks (for the human)

1. **A host failure hides a squash merge.** `_squash_merged` is fail-closed: a PR state it
   cannot read counts as no squash merge, and the lines are counted as before. Round 4's
   silent loss then needs all of: a squash-merged bundle, its revert on main, the line
   changing that file, the reverted text elsewhere in the file, AND `gh` failing for that PR
   during the refresh. Refusing on a host failure would drop the refresh on any `gh` hiccup
   for any bundle at stake, which the brief's rule (5) asks only for a git failure.
2. **The squash refusal over-refuses by design**: after a squash merge of W, a harmless edit
   on main beside W's lines in W's file drops the refresh (pinned by :444, documented at
   docs :1038-1045). Round 4 dropped these too, with the removed-line step, which was the
   wrong way out; now the step is the right one.
3. Unchanged from round 4 and still open in its §6 (not part of this round's change):
   - a bundle whose PR got a follow-up commit rewriting its own earlier line, merged into main
     with a merge commit while the line still holds the older head: W1's count drops, so one
     run drops the refresh with the removed-line step (the reviewer's policy question:
     offset counts within one bundle?). Not run end to end, no test;
   - a kept refresh can bring a non-UTF-8 file name onto the line, and the in-run path check
     (`_keep_merge` → `_undone_paths` → `_changed`, which the brief keeps strict) then raises
     `UnicodeDecodeError` on a later fold (docs :1059-1062). Scope decision: accept, or a
     follow-up issue giving `_changed` a byte-preserving reader;
   - `_undone_paths`' `unread` argument (child-1) has no caller (here :2060-2101).
4. Reverted moves among repeated text (round 4's note 2, unchanged): with an edit beside,
   blame can still give W a line on main and on the merge for a merge-committed W.

NEEDS-HUMAN brief defect (unchanged from round 4): (vii-a) re-run 2 and (vii-b) cannot be met end to end under the brief's own scope — `_keep_merge` → `_undone_paths` → `_changed` (which the brief says must NOT change) raises `UnicodeDecodeError` first; the (vii-a) test drives the second refresh as the carry's own fold and (vii-b) builds the earlier line by hand, each saying why.

## Carried from rounds 1-4 (unchanged by this round)

- Line-level judgement: `_lines_lost` blames both tips per (path, protected commit) with
  `_written` (:2196) and a base-tip count for protected commits the base has (:2345-2359);
  protected = commits a fold merged from a branch, plus owners' own commits from the base's
  side; removals by the path test (:2363-2368); `_lost_note` (:2395) words a loss with the
  brief's (iv) step.
- Byte-preserving reads (`_raw`, `_raw_changed`, `_changes`, `_shown`), gitlinks as one
  line, `--ignore-submodules=none`, and the diff/blame settings pinned (`_LINE_DIFF`,
  `--no-textconv`, `--no-ignore-revs-file`).
- The trailing `--` on `_cut_point` and `_own_commits`' revision-only `rev-list` calls (shared
  with `_take_in_base` / `_keep_merge`; output identical for any history without such a
  name; the (viii) tests pin their wording).
- Child-1 tests changed in `template/tests/test_flow_continued_line_refresh.py` (27/26 lines):
  the base-added-then-deleted case expects no warning; two step texts follow the brief's (iv)
  step; the failed-check case fails `_cut_point` instead of `_undone_paths`.

## Commit-readiness and housekeeping

- The target sets up no formatter, linter config or commit hook (no `.pre-commit-config.yaml`,
  `pyproject.toml`, `setup.cfg` or `tox.ini`; no `core.hooksPath`; only sample hooks). CI
  checks DCO, docs lint/render/links/ADR index and the root render, all run clean above.
  CONTRIBUTING.md asks for a `Signed-off-by` on the publish commit.
- `patch.diff` is `git diff HEAD` of the worktree (the new test file added intent-to-add,
  then un-added); `git apply --numstat`: docs 50/23, integrate.py 337/42, child-1 test 27/26,
  new test 716/0. The worktree reverse-applies it cleanly, and the bundle's copy of the test
  file matches the worktree's.
- Scratch work is under the worktree's git-ignored `.cache/scratch-894/` (about 12 MB: the
  round-4 package copy, the two variants, the dup probe repo, logs, the docs render's TMPDIR).
  No symlinks. Safe to remove; the root suite copies it while it is there.

# Build notes — issue 894 (stack-refresh-strict-line-level-work-guard), re-plan build

Target: `eduralph/pdca-harness @ main`, built on the folded base
`origin/pdca-integration/main-r779a4b382b38` = `8268424` (child-1 #893 folded on `43b112c`),
in the worktree `$PDCA_WORKTREE` = `/home/eddie/pdca/pdca-harness.pdca-wt-l0` (HEAD `8268424`).
Built from the folded base, not from `iteration-v7/patch.diff`, as the Re-plan says. No `git
blame` anywhere.

Line numbers below are `base:NNNN` on `8268424` and `new:NNNN` in the patched tree.

## What changed

### `template/src/pdca_harness/integrate.py` (+211 / −46)

- `_refresh_line` (base:1840-1898 → new:1840-1881). The `_undone_paths` call
  (base:1867-1874) is replaced by `_lost_work` (new:1867-1873); a loss is worded by
  `_lost_step` (new:1874-1876). The base-only refusal (base:1879-1885) is gone: under the new
  rule a file no fold changed is never judged, so that branch can no longer be reached. The
  removal wording at base:1886-1893 moves into `_lost_step`. The conflict path, the
  `_step_failed` path for a failed read (base:1872-1874 → new:1871-1873) and the re-raise of
  `IntegrationTreeError` / `_LineBroken` are unchanged. Docstring updated (new:1847-1855).
- `_LOST` + `_lost_step` (new:1891-1918), after `_step_failed` (base:1901-1905, unchanged).
  The warning keeps child-1's shape: whose work (`issue_W's work`, or `folded work` as
  `_removed` words it, base:1954-1955), each path with its bundles or `(folded work)`, what
  the merge does to it, then the ways out: "the line keeps that work: put it back on
  {base_ref} (revert the revert) if that was a mistake; if it was meant, drop {bundles} from
  the briefs that name {it} and re-issue without {it}; if {base_ref} changed only its own copy
  of the same text, delete {branch} on origin once this run ends, then re-run: the re-run
  starts the line from {base_ref}". "would go back to how {base_ref} had it before the line
  changed it" is said only for a file back to its cut content; a count loss says "the lines a
  bundle put in {paths} would be gone or changed"; a removed text coming back says "lines a
  bundle took out of {paths} would come back" (the brief names only the first two; the third
  is for (ix-b), where "put in" would be wrong). child-1's old last clause ("deleting {branch}
  on origin would build on {base_ref} without that work") is dropped: next to the new
  conditional delete step it read as a contradiction.
- `_undone_paths` (base:2068-2109 → new:2081-2120) and `_owned` (base:2112-2146 →
  new:2123-2139): the `unread` parameter is removed. Only the refresh's base-only refusal
  used it (base:1867, 1879), and that refusal is gone. No other caller passes it, so the
  behaviour for `_take_in_base` (base:1821), `_keep_merge` (base:1650) and `_last_changed`
  (base:1940) is unchanged. The (viii) tests pin the two messages byte for byte.
- `_bundle_commits` (new:2142-2165): the owner walk of `_owned` (base:2120-2137) moved out
  word for word, so `_lost_work` names bundles exactly as `_owned` does (published branch,
  else `merged.merged_head`, `_own_commits`, less a held tip's commits). `_owned` now calls
  it (new:2130). A pure move: same reads, same order.
- `_Entry`, `_ABSENT`, `_GITLINK` (new:2168-2170) and `_lost_work` (new:2173-2255), the rule:
  1. `merged_in` = `_tree_diff(before, HEAD)`: what the merge changed. Empty → kept, no
     further reads (Cases 11).
  2. `cut, chain = _cut_point(...)` (base:1996-2009, unchanged); `since` as at base:2095;
     `base` = the base's first-parent commits since the cut, as at base:2102-2103.
  3. Folded work = `_own_commits(wt, before, since, base) − chain`. This is the brief's walk:
     walking from `before` with only the base's first-parent commits as stops reaches every
     chain commit (first-parent links) plus exactly what the brief's walk reaches from the
     chain commits' non-first parents, stopping at chain or base first-parent commits. Any
     path through a chain commit is a chain commit's own non-first-parent walk again. So
     removing `chain` gives the brief's set, with `_own_commits` (base:2019-2037) reused
     unchanged and no second walk written.
  4. For each folded commit and each of its parents (an empty tree for a root commit):
     `_tree_diff(parent, commit)`. A file counts as changed by that commit only if it differs
     from every parent. Only files also in `merged_in` are kept.
  5. Back-to-cut test: `_tree_diff(cut or empty tree, HEAD)`. A judged file not in it is back
     to its cut content → `"cut"`. This is today's `undone` test (base:2097-2099), now only
     for files folded work changed.
  6. Otherwise count line texts (`_line_texts`): texts a commit has more of than every parent
     are added, fewer than every parent are removed. Added text with fewer copies after the
     merge than before → `"gone"`; removed text with more → `"back"`.
  7. Only when something is lost: `_bundle_commits` names each path's bundles from the
     commits that caused that loss (see "Naming" below).
- `_raw`, `_tree_diff`, `_line_texts` (new:2258-2311): byte readers. `_raw` is `_out`
  (base:1985-1993) without `text=True`; `_out` itself is untouched (it also does universal
  newlines, so making `_out` call `_raw` would not be a pure refactor). `_tree_diff` is
  `git diff-tree -r -z --no-renames --ignore-submodules=none`: names come back as raw bytes
  and are never handed back to git (contents are read by object id with one
  `git cat-file --batch`). `--ignore-submodules=none` overrides a `.gitmodules`
  `ignore = all`, which plumbing `diff-tree` otherwise honours for gitlinks; leg (xv) pins
  it. A gitlink is its commit id as one line, an absent file has no lines, and blank or
  whitespace-only lines are skipped. A gitlink id is never passed to `cat-file`: the
  submodule's objects are not in the repo.
- `fold` docstring, `refreshed` paragraph (base:638-639 → new:638-639): now says
  `_lost_work`, by line counts.

### `docs/07-crosscutting.md` (child-1's refresh paragraphs, base:975-1035)

- base:991-1000 → new:991-1009: states the new rule (line counts on files a fold's commits
  changed, blank lines not counted, no record or host read needed, the base's own changes do
  not drop the refresh unless a bundle has the same text, a base edit of a bundle's line
  drops it on every re-run) and the three ways out. The base-only sentence (base:996-1000)
  is dropped.
- Known limits (base:1017-1035 → new:1026-1050): drops the missed revert beside a base edit
  and the sticky refusal. Keeps, reworded, that the fold's own branch check (unchanged
  `_keep_merge`) can still refuse a branch for a base change a refresh put on the line.
  Rewrites the non-UTF-8 sentence instead of dropping it, as the brief asks. Adds the new
  limits: a base deleting or editing its own copy of a bundle's text (or adding a copy of a
  removed text) drops the refresh, blank lines are not protected, a moved line counts as
  kept, a moved file is a removal plus an addition. Also adds one limit the brief did not
  list, see "Residual gap" below.
- `run-docs-check.sh` (T2): `lint_docs: OK`, `render_site: link audit OK`.

### `template/tests/test_flow_continued_line_refresh.py` (child-1's module), each change

1. `test_a_base_that_would_remove_work_drops_the_refresh_and_keeps_the_work` (base:351 →
   new:351): asserts "if that was a mistake" (was "if the revert was a mistake") and the new
   conditional delete step in place of "deleting … would build on origin/main without that
   work".
2. `test_a_file_the_base_added_then_deleted_is_said_to_come_from_the_base` (base:372) →
   renamed `test_a_file_the_base_added_then_deleted_does_not_cost_the_next_refresh`
   (new:373): the base-only refusal is gone, so the second refresh is now kept with no
   warning. It asserts E is built on a line with main's tip, without tmp.txt, with W's w.txt.
3. `test_a_path_whose_bundle_the_host_cannot_name_keeps_the_revert_steps` (base:402 →
   new:402): asserts "g.txt (folded work)" (was "g.txt (last changed by") plus the new
   steps. It keeps `assertNotIn("loses no bundle's work")`.
4. `test_a_failed_check_for_removed_work_puts_the_line_back` (base:619 → new:622): not on the
   brief's list. It patched `_undone_paths`, which the refresh no longer calls, so its
   `assertTrue(hit)` failed. It now fails `_cut_point` for the line as found's tip, which the
   check reads in both the old and the new code. So the test stays valid on both legs, and
   no new symbol is patched.
5. Module docstring (base:13-14): the base-only sentence now says such a file never costs a
   later refresh.

All other 30 tests of that module pass unchanged.

### `template/tests/test_flow_continued_line_refresh_guard.py` (new, 20 tests)

One test per leg (i has two variants, viii has two). It loads child-1's module by path, as
child-1's module loads `test_integrate_stack_bases.py` (base tests:48-51), and uses
`ContinuedLineRefresh` as a helper object. That way the re-issue scenario (the
`_drive_and_act` run, the stubs, `_one_warning`, `_built_on_line`) is child-1's own and is
not copied. It reaches `StackFoldGit` through that module's `sb`. It imports only
`pdca_harness.integrate`, a module, and uses no symbol this change adds. Fixture histories
were mined from the round-7 file (the `_on_main_raw`, `_line_by_hand` and `_sub_at` helpers
and the (viii) messages). Its squash, host-read and record assertions were not reused.

## Naming: why the loss's commits, not every commit that touched the file

The brief says "each path with the bundle(s) whose folded-work commits changed it — named as
`_owned` names them". Taken literally (every folded commit that changed the file), leg (i)
names both W and X for shared.txt, since both changed it. The warning would then say "drop
issue_W, issue_X from the briefs", which is wrong advice for X. The brief's own leg (i) wants
the first variant to name W and the second "naming X". So a path is named for the bundles
whose own commits (as `_owned` reads them, via `_bundle_commits`) include a commit that
*caused* the loss: one whose added text lost copies or whose removed text came back. For a
file back to its cut content, that is every folded commit that changed it. Cost against the
literal reading: about 4 lines (the `gone` / `back` commit sets, new:2239-2250). Tests (i),
(ii), (ii-b), (vi) and (vii-b) assert the other bundle is not named.

## Leg-by-leg fixture choices (where I had to pick)

- Batch `[W, X, D]`; a leg with two re-runs uses `[W, X, D, E]` (D, then E). The line is keyed
  by batch, so both re-runs must share one. D/E: `Depends on: W, X` plus child-1's
  `Stacks on: W` seam, so they build on the run's line.
- (ii-b): `cherry-pick -x`. A plain cherry-pick made in the same second by the same test
  identity produced the identical commit (same tree, parent, people, time and message), so
  main "had W's head". `-x` adds the "cherry picked from" line. Expected tip
  `b b b c c b a z` and merge `b b b b c b a z`, as the brief replayed.
- (vi): `gh_ok["W"] = 1` before re-run 2 (the carry's own `_finished_head` read). The test
  asserts `gh_refused == []`, which pins "no `gh pr view` call is needed" for the refresh.
- (vii-a): D's PR is set CLOSED before re-run 2. Otherwise re-run 2 carries D, and D's merge
  onto the refreshed line goes through `_keep_merge` → `_undone_paths` → `_changed`, which
  still decodes strictly and raises on `caf\xe9.txt`. That is Defect (c), the documented
  limit (viii) keeps. With D off, `_keep_merge` is never reached, as the Falsifiability note
  says. The test also checks git holds the raw bytes (`ls-tree -z`).
- (vii-b): the earlier run's line is built by hand (same merges, signed off). The real fold
  of W would run `_keep_merge` on the `n\xff.txt` change and raise (same limit). W's file is
  written through Python's surrogateescape path; the test asserts `fix/W`'s tree has the
  bytes `n\xff.txt`.
- (x): main's edit is three lines from W's (W_LINE + 3). With an adjacent edit, the old code
  drops the refresh for a different reason (W's rewritten branch h2 conflicts with the
  refreshed line, the `_left_off` warning). The pre-fix red would then not be the brief's
  "refresh is kept". With +3, pre-fix keeps the refresh (red: no warning), and post-fix drops
  it as `folded work`. Right after the run, before any warning assertion, the test asserts
  that `refs/remotes/origin/fix/W` in the fold's checkout (the primary repo, whose refs the
  integration worktree shares) is h2. The `gh` stub reports W merged at h1, per the brief.
- (xi): W has no publish record, so the carry cannot carry W ("no PR with a pushed branch
  on record"). D therefore depends on X only (`Depends on: X`, `Stacks on: X`) and
  `carried issue_X` is asserted, not `carried issue_W, issue_X`. The success criterion's
  "Dropped" wording cannot hold for W here. W's line is still on the tip D is built on.
- (xiv): main's edit is three lines from W's. With an adjacent edit, main's "revert the
  revert" conflicts (adjacent changes), so the recovery step itself could not be pushed.
- (xiii): f.py has a second function between main's `return None` and W's addition. With
  them adjacent, the refresh merge conflicts and never reaches the count.
- (ix): green before and after. It asserts only what both wordings say (both paths, W, "would
  go back to how origin/main had it…", "the line keeps that work", the drop step).

## Red → green (the project's C4 script, `engine/scripts/run-verify.sh`)

Run as the driver runs it (`PDCA_BUNDLE`, `PDCA_WORKTREE` set, from the instance root), on
the final patch:

- Green leg: child-1's module `Ran 34 … OK`; guard `Ran 20 … OK`.
- Red leg (production hunks of integrate.py and the docs reverted, both test files kept):
  child-1's module 3 failures (items 1-3 above); guard `failures=13, errors=2`. The 13
  failures are (i)×2, (ii), (ii-b), (iii), (iv), (vi), (ix-b), (x), (xi), (xiii), (xiv) and
  (xv), all assertion failures: "0 != 1" warnings where the refresh was kept, and for (iii)
  "Lists differ" for the false base-only warning. The 2 errors are (vii-a) and (vii-b),
  `UnicodeDecodeError` from `_out` ← `_changed` ← `_undone_paths` ← `_refresh_line`. No
  `_FailedTest` (import) anywhere. Green both ways, as the brief predicts: (v), (viii)×2,
  (ix), (xii).
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.

Other gates, run locally through the project's scripts on the final tree:

- T3 (`engine/scripts/run-suite.sh`): root suite `Ran 52 tests … OK`; driver suite
  `Ran 3001 tests … OK (skipped=2)`.
- T2 (`engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit clean`.

## Refute your own test

- **(a) Genuine red?** Yes. With the production change reverted by the C4 script itself
  (`git apply -R --exclude=…tests/*`), 15 of the 20 new tests and 3 of child-1's changed
  tests fail, each for the reason the brief predicts (listed above). The five
  "green today" legs pass on both legs by design; they pin no-change.
- **(b) Production path?** Yes. Every leg except (viii) runs `flow._drive_and_act` → the
  carry (`flow._carry_finished`) → `integrate.fold` → `_refresh_line` → `_lost_work` against
  real git: a bare origin, the primary checkout and the fold's own integration worktree. Only
  `gh` (in `subprocess.run`), the build/sign-off leaves, `_publish_bundle` and `draft_texts`
  are stubbed, exactly as child-1's tests stub them. (viii) calls `integrate.fold` directly
  with real git, as child-1's fixture does for in-run folds.
- **(c) Fixture includes the fault?** Yes. Each red fixture pushes the real fault to the bare
  origin before the run: the merge plus revert on main (`git revert -m 1`), the adjacent
  edit, the squash commit and its revert, the real cherry-pick and its revert, the
  force-pushed branch (asserted: h1 is not an ancestor of h2, and the fold's checkout reads
  h2), the deleted `publish.json` with the host failing, file names committed as raw bytes
  (asserted with `ls-tree -z`), and a gitlink move behind `.gitmodules ignore = all`. No
  fixture leaves out the failing element.

## Rejected alternatives (with cost)

- **Keep `_undone_paths` in the refresh and add the count check on top.** Same added code;
  it only keeps base:1867-1893 (27 lines) instead of removing them, so it is not smaller in
  any way that matters. Rejected on behaviour: the path check's cut point never moves past a
  refresh, so (iii)'s sticky false refusal (Defect b) stays. The brief also says the refresh
  no longer calls it.
- **Write a second walk instead of `_own_commits(before, since, base) − chain`.** About 10
  more lines duplicating base:2027-2037, for the same set (argued above).
- **Per-path blob reads (`git rev-parse <rev>:<path>` / `ls-tree <rev> -- <path>`).** These
  hand names back to git, which is exactly what bytes-safety must avoid, and cost one call
  per path per revision. `diff-tree` entries give the object ids directly: one call per
  (parent, commit) pair, plus one `cat-file --batch`.
- **Walking through the base's merges into their second parents**, so a bundle whose PR main
  merged counts as folded work even if it reached the line only by a refresh. This makes
  every PR merged into main (other people's too) "folded work". (iii) and "the base's own
  changes are never protected" would break. Rejected; see the gap below.

## Residual gap: a judgement call for sign-off

A bundle whose work reached the line **only through a kept refresh** (main merged its PR
before any fold merged its branch onto the line, e.g. its first publish failed) is the
base's work under the brief's walk: the walk from the refresh merge's second parent stops at
once on main's first-parent tip. If main later reverts that PR, the next refresh is kept and
the line loses that work, while the carry still prints `carried issue_W` (its head is on the
line via the refresh). For a file only that bundle touched, child-1's path check *did* catch
this: the file went back to its cut content, and `_owned` named W through the commits the
refresh brought. So for that narrow history this rule is weaker than child-1. I followed the
brief's definition, which explicitly needs no record or host read. Widening it needs the
bundle records (see the alternative above). I documented the gap in the known limits
(new docs:1038-1041). There is no test for it, because a test would pin a loss. If the human
wants it closed, a follow-up could treat the commits of a carried bundle's PR head that a
refresh brought in as folded work (a record read, so a scope decision).

## Other limits, unchanged and documented

- Defect (c) for later merges: once a refresh puts a non-UTF-8 name on the line, a bundle
  branch merged onto that line still raises from `_keep_merge` → `_undone_paths` →
  `_changed` (base:1650, 2098; `fold` catches only `IntegrationError`, base:900). That is
  per the brief, which keeps `_out` / `_changed` strict for (viii). The docs say so.
- The accepted false alarm (xiii), and its mirror (main adding its own copy of a text a
  bundle removed), drop the refresh with the delete step as the way out.

## Sign-off reminders (not the builder's to do)

- Supersedes (1): #894 needs a tracker comment that the blame-based Goal / Out-of-scope
  text is replaced by the text-count rule, before accept.
- Expect a textual conflict in `docs/07-crosscutting.md` with other open docs PRs (Prior-art
  check).

## Environment notes

- No Python formatter or linter is configured in the target (no ruff/black/flake8 config, no
  pre-commit, no git hooks; CI runs docs checks, render/update suites, DCO). New lines stay
  within the file's existing 100-column maximum. The commit needs `Signed-off-by` (DCO);
  publish adds it.
- My mistake: one local C4 run wrote its log to `/tmp/c4-894.log`, outside the harness's
  roots. Later runs piped to the terminal only. The file is harmless and is left for the
  harness to reclaim; I did not delete it.
- No external dependency beyond git and the instance venv was needed.

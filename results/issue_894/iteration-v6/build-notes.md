# Build notes — issue 894 (stack-refresh-strict-line-level-work-guard), iteration 6

Target: eduralph/pdca-harness @ main, built on the wave's folded base
`pdca-integration/main-r779a4b382b38` at `8268424` (child-1 #893 folded on `43b112c`), in
`$PDCA_WORKTREE=/home/eddie/pdca/pdca-harness.pdca-wt-l0`. Line numbers are on that tree with
this patch applied unless marked "base" (`8268424`).

This attempt starts from iteration 5's patch (`iteration-v5/patch.diff`, applied unchanged)
and fixes the two defects round 5's sign-off named. Everything else of round 5 stands.

## 1. An unreadable host answer is no longer a safe answer

Round 5's `_squashed` asked `_squash_merged` (`integrate.py:1771`, unchanged), which returns
"" both for "not squash-merged" and for "the mergeCommit read failed" (`:1778-1783`). So with
the host failing on that read, the refresh was counted as if no squash had happened, and in
the repeated-text squash history the count passes main's own `c` for W's: refresh kept, W's
line lost, `carried issue_W` printed.

What changed (`template/src/pdca_harness/integrate.py`):

- `_squash_read` (`:2490-2514`, new) answers the same question with three outcomes: the merge
  commit (squash- or rebase-merged), "" (not: no PR on record, PR not merged, head on the
  base, or merge commit not on the base), or None (cannot be told: the PR state was not
  given, a merged PR came back without a head, or its merge commit was not given). The
  merge commit is read (`merged.merge_and_head`, `:2509`) only for a merged PR whose head
  the base lacks. `_squash_merged` itself is untouched: flow.py:1018 and :1437 and
  `_gone_branch` (`:1710`) keep their fail-closed "".
- `_owner_tips` (`:2281-2303`) now reads each owner's PR with `merged.pr_state` (`:2297`)
  instead of `merged.merged_head`, and returns it (`prs`) alongside the tips, so a failed
  read is told apart from "not merged" and the same answer feeds `_squash_read`. The merged
  head it uses for the tips is the same value as before (the head when the state is
  MERGED). One host read per owner, as before; `pr_state` is silent where `merged_head`
  printed "merged: could not read PR state ...", which only mattered when the read decided
  something, and now that case gets its own warning.
- `_squashed` (`:2454-2487`) returns `(squashed, unread)`. It asks about an owner only when
  the owner's own commits at a judged path include one the base lacks (`based`, now read
  before the squash check, `:2383`): for commits the base has, the count against the base's
  tip judges them, so a merge-committed bundle costs no host read and no refusal on a host
  failure. It also asks about owners with a PR on record whose commits could not be read,
  when a judged path has protected commits that are no owner's and the base lacks them
  (`:2476-2478`): with the branch deleted and the host down, a squash-merged bundle's lines
  would otherwise be "folded work" that nobody asks about (test below).
- `_lines_lost` returns `(lost, squashed, unread)` (`:2306`); squashed or unread stops the
  count, as squashed did in round 5. `_refresh_line` (`:1876-1886`) joins the squash note and
  the new `_unread_note` (`:2566-2584`), else the lost note. Docstring updated (`:1857-1861`).

The warning (real run, `test_vi_a_squash_merge_the_host_does_not_give_drops_the_refresh`):

> integrate: refresh dropped — pdca-integration/main-r2b6926a4cf56 is not brought up to date
> with origin/main before its bundles: the host does not say whether origin/main squash- or
> rebase-merged issue_W's PR https://example.test/pr/W (`gh pr view` failed), and merging it
> changes dup.txt (issue_W), so whether that work on pdca-integration/main-r2b6926a4cf56
> survives the merge cannot be told; the line keeps that work: once `gh pr view` can read
> that PR (check `gh auth status`), re-run. This fold continues it from its tip on origin
> without origin/main.

## 2. The "put the lines back" step now ends the refusal

Round 5's check for a protected commit the base also has counted that commit's lines on the
base's tip (`has[c] < held[c]` → lost). After a revert of the revert, `git blame` on main
gives W's line to the new commit, so the count stayed short forever.

The first fix I wrote counted, per text, lines the base's own commits wrote that the line
does not have yet as "written back". It made the step work, but a probe showed it also kept
a refresh where main reverted W and wrote its own `c` at the top of the file (repeated
text): the merge still has two `c`s and blame gives W one of them. I checked in a scratch
repo (`.cache/scratch-894/probe/blame_positions.sh`) which line that is: on main it is main's
older `c` (blamed to the cut), not the new one. After a real revert of the revert, the line
blame gives W in the merge is, on main, the revert-of-revert's line. So the check is now by
position:

- `_kept_from` (`:2234-2253`, new) pairs each line of the path on the base with its line in
  the merge, from `git blame --porcelain --reverse <base>..HEAD` (same `_LINE_DIFF`,
  `--no-textconv`, `--no-ignore-revs-file` as the other reads; in that range the base's only
  child is the merge, since the line lacks the base's tip). Gitlinks: one line, paired when
  both name the same commit. `_BLAMED` (`:2195`) now captures the two line numbers; in `--reverse`
  output the second field is the line in the merge and the third the line on the base
  (checked: `.cache/scratch-894/probe/reverse_fields.sh`).
- `_short_on_base` (`:2425-2451`, new; called from `:2404-2412`): a line the merge gives to
  a shared protected commit counts as kept only if its paired base line is blamed to that
  commit, or to one of the base's own commits above the cut, beyond what the line before the
  merge already has of that commit's lines with that text (a line the base wrote back; each
  stands for one line). Not counted: a base line older than the cut, one the line has too,
  or a merge line with no base line paired.
- `_written` (`:2203-2231`) now returns `(commit, text)` per line (a gitlink's text is the
  commit it names), and `_raw_changed` (`:2172-2185`) returns each entry's object id with its
  mode, for that.

## Tests (`template/tests/test_flow_continued_line_refresh_guard.py`)

New, each driving `flow._drive_and_act` on real git with `gh` stubbed:

| test | what it pins | child-1 code | round-5 code | this patch |
|---|---|---|---|---|
| `:203 test_i_putting_ws_line_back_on_main_ends_the_refusal` | leg (i) refused, then main reverts its revert, re-run kept with W's and X's lines and main's tip | fail | fail (refused again) | pass |
| `:303 test_ii_putting_ws_line_back_where_its_text_repeats_ends_the_refusal` | same in the repeated-text file | fail | fail | pass |
| `:311 test_ii_a_line_main_writes_with_ws_text_elsewhere_is_not_ws_line_back` | main writes its own `c` on top instead: still refused | fail | pass | pass |
| `:514 test_vi_a_squash_merge_the_host_does_not_give_drops_the_refresh` | the sign-off's outage (`gh_fail_merge_commit` on re-run 2): one warning naming W's PR and the host step, W's line kept, X (open) not named | fail | fail (0 warnings: the silent loss) | pass |
| `:537 test_vi_a_squash_merge_of_a_bundle_whose_commits_cannot_be_read_drops_the_refresh` | squash-merged X with its branch deleted and the host failing after the carry's check: named through the "no owner" path | fail | fail (0 warnings) | pass |

Helpers: `_unread` (`:161`), `_dup_refused` (`:289`). Module docstring (`:10-33`) states both
rules. The successful-read squash legs (`:472`, `:480`, `:493`, `:564`) are unchanged and
pass, so the read paths that work are not weakened.

Under the round-5 code (scratch package `.cache/scratch-894/v5pkg`, `pdca_harness.__file__`
printed to confirm it loads), the two sign-off tests fail with exactly the reported symptoms:
the put-back test gets the "would lose 1 line" warning again; the outage test gets no
warning. The history of `:311`, run as a scratch probe
(`.cache/scratch-894/probe/probe_dup_recovery.py`) against my first, text-only version of
fix 2, kept the refresh with no warning, which is why the position check exists.

## Evidence

- **C4 runner** (`engine/scripts/run-verify.sh` from the instance root, `PDCA_BUNDLE` and
  `PDCA_WORKTREE` set, under `timeout`), on the final `patch.diff`:
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green: child-1 module 34
  OK, guard module 33 OK. Red (production hunks reverted = child-1's code): child-1 module
  `failures=3` (the three child-1 tests this child changes, as in rounds 1-5), guard module
  `failures=26, errors=2`. The 5 guard tests green on child-1's code are the brief's
  no-change pins: (v) ×2, (viii) ×2, (ix). The 2 errors are the (vii-a)/(vii-b)
  `UnicodeDecodeError`s the brief predicts. No `_FailedTest`. After the run the worktree diff
  is byte-identical to `patch.diff`. Log: `.cache/scratch-894/c4-verify-final.log`.
- **T3** (`engine/scripts/run-suite.sh`, default `TMPDIR`): root suite `Ran 52 tests — OK`;
  driver suite `Ran 3014 tests — OK (skipped=2)` (round 5: 3009; +5 new tests).
  `PDCA-EVIDENCE: root suite OK, driver suite OK`. Log: `.cache/scratch-894/t3-suite-final.log`.
- **Docs** (`engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit
  clean`. The target's other CI docs
  steps, run directly: `docs_links: 629 relative links in 76 Markdown files, 0 broken`;
  `adr_index: 14 ADRs, 0 problems`; checker tests `Ran 6 — OK`.
- **Production-import scanner** (`run-prod-path.py`, `PDCA_PROD_PACKAGE=pdca_harness`): "1
  added driver-suite test(s) import the production package".
- `git diff --check` clean; Python lines ≤ 100 (the files' own maximum); added docs lines
  ≤ 80, code spans kept on one line.
- A mistake of mine, fixed, and why it does not count against the patch: my first T3 run set
  `TMPDIR` inside the worktree. The root suite copies the whole worktree, so it copied into
  itself (`RecursionError` in `copytree`, 3 errors) and two driver tests that refuse a temp
  path containing `.pdca-wt` failed. The second run used the default `TMPDIR`: driver suite
  `Ran 3014 tests — OK (skipped=2)`, but the root suite still recursed into the 1.5 GB of
  nested copies the first run had left. I renamed that folder to
  `.cache/scratch-894/__pycache__` (a name the suite's copy skips; nothing deleted), then ran
  the final T3 above.

## Refute-your-own-test

- **(a) Genuine red?** Yes. With the production hunks reverted (C4's red leg) every new
  test fails on an assertion. Against round 5's code the two sign-off tests fail with the
  symptoms the sign-off reports (refusal repeated; no warning, W's line lost). `:311` is
  green on round 5 (round 5 over-refused) and red on my text-only draft, so it binds the
  position rule.
- **(b) Production path?** Yes. The tests go through `flow._drive_and_act` → `integrate.fold`
  → `_refresh_line` → `_lines_lost` → `_owner_tips` / `_squashed` / `_squash_read` /
  `_short_on_base` / `_kept_from`, on real git. Only `gh`, the build and sign-off leaves and
  the PR-branch publish are stubbed (child-1's harness). The test imports only modules.
- **(c) Fixture includes the fault?** Yes. The outage is the fixture's own
  `gh_fail_merge_commit` switch (HTTP 502 for every `mergeCommit` read) and `gh_ok` (answer
  once, then fail), with a real squash commit on main, a real `git revert`, real edits, and
  for `:537` a really deleted branch. The put-back is a real `git revert` of main's revert
  commit; the "own `c`" case is a real commit on main.

## Considered and not done (with the cost)

- **Text-only restoration** (count a shared commit's missing texts against new base lines,
  anywhere in the file; the sign-off's first suggestion). About 10 lines shorter: no
  `_kept_from` (20 lines) and a simpler `_short_on_base`. Not chosen: it keeps `:311`
  (verified, the test fails on it), where main's own older line stands in W's place.
- **`git blame --contents -` of the merge's file on the base, or a scratch commit with the
  base as first parent**, instead of `--reverse`. Either gives the same pairing. `--contents`
  needs an extra blob read piped through stdin; the scratch commit writes an object into the
  user's repository. `--reverse` reads both sides from stored commits with the same diff
  settings. (I checked `--contents` for line-end conversion under `core.autocrlf=true` and
  saw none, so that is not the reason.)
- **Counting losses even when a PR is unread or squash-merged**, to name a real loss in the
  same warning. About 6 lines. Not done: the removed-line step is the wrong advice for a
  squash-merged bundle (round 5's finding), and for an unread one it may be; round 5's
  precedence (squash/unread first, no count) stays.
- **Asking the host about every owner at stake, as round 5 did.** Not kept: an owner whose
  commits at the judged paths the base already has is judged by the count against the
  base's tip, so a host read for it can change nothing; skipping it means a host failure for
  a merge-committed bundle does not drop the refresh.

## Residual risks (for the human)

1. **Fail-closed costs refreshes on a host hiccup.** Any owner at stake whose PR state (or,
   for a merged PR whose head the base lacks, its merge commit) the host does not give now
   drops the refresh, with the host step. That is what the sign-off asked for; a bundle not
   yet merged (PR open) is at stake whenever the merge changes its file, so a `gh` outage
   during a re-run drops that run's refresh.
2. **Position pairing in repeated text.** The rule trusts two `git blame` pairings (the line
   before the merge → the merge; the base → the merge). In the histories I ran they agree.
   If they ever paired equal lines differently, a put-back line could still be refused (too
   much refused, never work lost; the delete step still works).
3. **Owners with no PR on record** (publish.json gone, as in (xi)) cannot be asked; their
   lines are protected by the count only, so a squash-merged one in repeated text is not
   caught. Same as round 5.
4. Unchanged from round 5 and still open: the squash refusal over-refuses by design (an edit
   beside a squash-merged bundle's lines drops the refresh); a follow-up commit of a bundle
   rewriting its own earlier line, merged with a merge commit, drops one run's refresh; a kept
   refresh can bring a non-UTF-8 name onto the line, which the in-run path check
   (`_keep_merge` → `_undone_paths` → `_changed`, kept strict by the brief) then raises on
   (docs limits paragraph); `_undone_paths`' `unread` argument (child-1) has no caller.

NEEDS-HUMAN brief defect (unchanged from rounds 4-5): (vii-a) re-run 2 and (vii-b) cannot be met end to end under the brief's own scope — `_keep_merge` → `_undone_paths` → `_changed` (which the brief says must NOT change) raises `UnicodeDecodeError` first; the (vii-a) test drives the second refresh as the carry's own fold and (vii-b) builds the earlier line by hand, each saying why.

## Docs (`docs/07-crosscutting.md`)

- `:999-1002`: a line your base writes back in its place counts as the bundle's line again;
  one with that text written elsewhere does not.
- `:1013-1015`: an edit beside a bundle's lines is free "unless your base squash- or
  rebase-merged that bundle's PR, or the run cannot read whether it did".
- `:1020-1021`: the put-back step now says "(revert the revert, say)".
- `:1049-1053` (limits): the host-failure refusal and its step.
- Re-wrapped only lines this patch already adds.

## Carried from rounds 1-5 (unchanged by this round)

Line-level judgement by blame of both tips; protected = commits a fold merged from a branch
plus owners' own commits from the base's side; removals by the path test; the squash
refusal and `_squash_note`; byte-preserving reads (`_raw`, `_raw_changed`, `_changes`,
`_shown`); gitlinks as one line; pinned diff and blame settings; the trailing `--` on
`_cut_point` and `_own_commits`; child-1 test changes in
`template/tests/test_flow_continued_line_refresh.py` (27/26 lines: the base-added-then-deleted
case expects no warning; two step texts follow the brief's (iv) step; the failed-check case
fails `_cut_point` instead of `_undone_paths`).

## Commit-readiness and housekeeping

- The target sets up no formatter, linter config or commit hook (no `.pre-commit-config.yaml`,
  `pyproject.toml`, `setup.cfg` or `tox.ini`; no `core.hooksPath`; only sample hooks), as in
  round 5 (re-checked: no such file at the root, `core.hooksPath` unset, only sample hooks;
  `template/pyproject.toml.jinja` is for rendered instances). CI checks DCO, docs
  lint/render/links/ADR index and the root render. CONTRIBUTING.md asks for a
  `Signed-off-by` on the publish commit.
- `patch.diff` is `git diff HEAD` of the worktree (the new test file added intent-to-add,
  then un-added). `git apply --numstat`: docs 58/23, integrate.py 480/42, child-1 test
  27/26, new test 836/0. Logic added to integrate.py is about 30 KB (round 5: about 21 KB).
  The bundle's copy of the test file matches the worktree's.
- Scratch work is under the worktree's git-ignored `.cache/scratch-894/`: the round-5 and
  child-1 package copies, probe scripts and small probe repos, logs, and
  `__pycache__/` (1.5 GB: the first T3 run's leftover temp tree, renamed as above). Safe to
  remove; until then the root suite's copy skips `__pycache__/` but copies the rest.

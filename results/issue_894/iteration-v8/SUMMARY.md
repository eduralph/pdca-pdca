# Result — issue 894 / stack-refresh-strict-line-level-work-guard

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: child-1 (#893) refreshes a continued integration line by merging `base_ref` into it, and judges that merge with the path-level #623 check (`_refresh_line` → `_undone_paths`, `template/src/pdca_harness/integrate.py:1867-1893` → `:2068-2109` on the folded base): a path counts as "undone" only when its whole content is back to what it was at the line's cut point (`_cut_point`, `:1996-2009`). Two failures follow. (a) **Silent loss:** when `main` merged bundle W's PR, reverted it, and also edited the same file elsewhere — or a kept refresh already put W's merge on the line and the revert arrives later — the path differs from the cut point, the refresh is kept, W's lines are gone from the tip, and the run prints `carried issue_W`. That is the loss #623 exists to prevent. (b) **False refusal that sticks:** the cut point never moves past a refresh, so every path `main` changed after the cut counts as the line's own; once `main` reverts one of its own post-cut changes, every later refresh is dropped ("merging it would remove … it came onto the line from origin/main, not from a bundle", `:1879-1885`), and the line stops following the base until deleted by hand. (c) A path name on `main` that is not valid UTF-8 makes the refresh raise `UnicodeDecodeError` from `_changed` (`:2012-2016`, via `_out`, `:1985-1993`, which decodes strictly). This bundle fixes (c) for the refresh's own judgement only. Once a kept refresh puts such a path on the line, the next bundle branch merged onto the line still raises from `_keep_merge` → `_undone_paths` → `_changed(wt, cut, "HEAD")` (`:1650`, `:2098`), and `fold` catches only `IntegrationError` (`:900`). That stop stays, as a documented limit (Scope, **Docs**), because (viii) pins the strict readers for `_keep_merge`. Fixing it is a separate change to `_out` / `_changed` for every caller.
- Success criterion: On `StackFoldGit` (real git, `gh` stubbed), on child-1's folded result, driving child-1's re-issue scenario through `flow._drive_and_act` with batch `[W, X, D]` unless a leg says otherwise: an earlier run left W's and X's heads on the line; the re-run drives D (`Depends on: W, X`), the line is still on origin, so the carry carries W and X and refreshes. `origin/main` is the fixture's `base_ref`. "Dropped" means: exactly one `integrate: refresh dropped — …` warning naming the file(s) and W (or `folded work` where a leg says so) and the ways out (see Scope, **Warning**); the tip D is built on still has every line W and X put on the line; `carried issue_W, issue_X` is printed. "Kept" means: no refresh warning, and the tip D is built on has `origin/main`'s tip as an ancestor.
  **(i) Revert plus adjacent edit:** W and X both changed `shared.txt` on the line (different lines); `main` merged W's PR with a merge commit, reverted it, then edited a line next to W's → dropped. The same with X's PR merged, reverted and edited beside → dropped naming X.
  **(ii) Duplicate text in repeated context:** `rep.txt` is nine identical `alpha`/`beta` pairs; W inserts one more `alpha` inside pair 2; X changes `beta` of pair 8 to `gamma`; `main` merges W (merge commit) and reverts it, nothing else → dropped (the merged file still holds nine `alpha`s, so a test of "is the text present" would pass; the count is ten before the merge, nine after).
  **(ii-b) The round-7 history:** `dup.txt` on `main` is `b b b c b a a` (one per line); W inserts a second `c` after the first; X changes the last `a` to `z`; W's PR stays OPEN; `main` gets W's change as a cherry-pick (a new commit of its own); re-run 1's refresh is kept; `main` reverts the cherry-pick and adds a `b` at the top; re-run 2 → dropped, the tip D is built on is `b b b c c b a z` (replayed at Plan in a scratch repo: the merge result is `b b b b c b a z`, `c` counts 2 before and 1 after; this is round 7's reviewer probe history).
  **(iii) The base's own revert:** `main` changes `x.txt` (no bundle touched it) → refresh of re-run 1 kept; `main` reverts that change → re-run 2's refresh kept too.
  **(iv) A deliberate base edit of a bundle's line:** `main` merged W, then changed the text of W's line → dropped, the warning giving the ways out (see Scope, **Warning**); a second re-run with nothing changed → dropped again with the same warning (stable, never silent).
  **(v) A base edit beside a bundle's lines:** `main` edits another line of a file W changed (a text no bundle added), W's lines intact → kept.
  **(vi) Squash-merged W, reverted after a kept refresh:** `main` squash-merged W's PR; re-run 1 → kept; `main` reverts the squash and edits a line beside W's; re-run 2 → dropped naming W. No `SQUASH_STEP` text and no `gh pr view` call is needed for this (the squash commit is the base's; W's own commits on the line are folded work).
  **(vii-a) Non-UTF-8 path on the base:** a file `caf\xe9.txt` committed on `main` via `git hash-object`/`update-index` (raw bytes, not through an encoding that repairs it) → re-run 1 does not raise and is kept; `main` then edits that file → re-run 2 does not raise and is kept. **(vii-b)** `n\xff.txt` (raw bytes, as in vii-a) is on `main` before the cut with the line `base1`; W appends `w1`; `main` merged W, reverted it, and changed `base1` to `base2` → dropped, the warning names W and that path (a replacement character in the printed name is fine).
  **(viii) Unchanged elsewhere:** `_take_in_base` (`:1793-1837`) and a wave fold's `_keep_merge` (`:1635-1664`) still judge by `_undone_paths` with today's wording — one test each pins that a reverted merged PR is still refused byte-identically, so the new rule does not widen to in-run folds (the parent's round-3 T5 objection, upheld at sign-off).
  **(ix) A bundle whose work is a removal:** W deleted a line of `del.txt` and deleted `gone.txt`; `main` merged W (merge commit) and reverted it → dropped naming both paths and W. **(ix-b) A reverted removal beside another base edit** (the loss the round-7 brief accepted): W deleted line `old` from `del2.txt`; `main` merged W, reverted it, and edited another line of `del2.txt` → dropped (the text `old` comes back).
  **(x) A rewritten branch:** `main` merged W's PR at head `h1`; W's branch is then force-pushed to `h2` (no commit of `h1` on it), the PR still recorded merged at `h1`; `main` reverts W and edits beside → dropped, the warning says `folded work` and does not name W; W's line kept. (The naming is deterministic: `_owned` reads W's tip as `h2`, `:2125`, and `_own_commits(h2)` holds none of `h1`'s commits, so W cannot be named. The test first asserts that W's branch resolves to `h2` in the fold's checkout; if it does not, fix the fixture, not this assertion.)
  **(xi) An owner with no record:** W's `publish.json` is gone and the `gh` stub fails for W; `main` merged and reverted W plus an edit beside → dropped, the warning says `folded work`, W's line kept.
  **(xii) Whitespace-only lines are not counted:** W added a paragraph to `doc.md` (with blank lines); `main` deletes a blank line elsewhere in `doc.md`, W's non-blank lines intact → kept.
  **(xiii) The accepted false alarm is deliberate:** W added a line `return None` to `f.py`, which already held one `return None` from the base; `main` deletes its own `return None` (not W's) → dropped. This pins the documented cost; it is not a bug.
  **(xiv) The recovery step works:** after (i)'s refusal, `main` reverts its revert (puts W's lines back) → the next re-run's refresh is kept.
  **(xv) A submodule pointer:** W moved gitlink `sub` from `A` to `B` (`git update-index --cacheinfo 160000,…`); `main` merged W, then moved `sub` to `C` → dropped with the normal warning naming `sub` and W, never a "git step failed" warning.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review issue #894’s continued-line refresh guard for silent loss of folded work, sticky refusals after base-only reverts, and non-UTF-8 file names.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief distinguishes a partial revert that loses folded work from a base-only revert and defines the count threshold for repeated text (`brief.md:6`, `brief.md:30`, `brief.md:31`). |
| C2 Reproduction (red pre-fix) | PASS | With the production change stashed, 54 tests ran with 16 assertion failures and two path-decode errors, including the partial revert and base-only revert cases (`template/tests/test_flow_continued_line_refresh_guard.py:208`, `template/tests/test_flow_continued_line_refresh_guard.py:280`, `review-red.log:469`). |
| C3 Change | NEEDS-HUMAN | Decide whether the refresh may contact GitHub to name the owner of a deleted branch — the brief requests the existing owner lookup and excludes host reads during refresh, and availability affects how precisely the warning identifies the work (`brief.md:33`, `brief.md:35`, `template/src/pdca_harness/integrate.py:2154`). |
| C4 Verification (red→green) | PASS | After restoring the production change, the same 54 tests all passed, including the repeated-text cherry-pick revert and both non-UTF-8 histories (`review-green.log:3`, `gate-logs/C4-verify.log:498`, `template/tests/test_flow_continued_line_refresh_guard.py:256`, `template/tests/test_flow_continued_line_refresh_guard.py:344`, `template/tests/test_flow_continued_line_refresh_guard.py:360`). |
| C5 Causal adequacy | PASS | The production-path rerun exercises the lost text count and the base-only revert through the real fold, and the guard derives protection from folded commits bounded by the base history (`template/tests/test_flow_continued_line_refresh.py:223`, `template/src/pdca_harness/integrate.py:2203`, `template/src/pdca_harness/integrate.py:2243`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The refresh uses its own loss check, and two real Git regression cases pin the existing in-run refusal text and resulting tip (`template/src/pdca_harness/integrate.py:1868`, `template/tests/test_flow_continued_line_refresh_guard.py:378`, `template/tests/test_flow_continued_line_refresh_guard.py:394`). |
| T2 Shape | PASS | Local docs lint, the 70-page render and link audit, and the six checker tests passed. The frozen docs and host-parity logs agree (`.github/workflows/docs-check.yml:44`, `gate-logs/T2-docs.log:12`, `gate-logs/host-ci-docs.log:12`). |
| T3 Runtime | PASS | The local offline driver suite ran 3,001 tests with two skips. The local root suite ran 47 tests and skipped the release-update class because the snapshot has no release tags. The frozen root run passed all 52 tests, including release updates (`review-suite.log:1975`, `review-root-suite.log:5`, `tests/test_update_compat.py:244`, `gate-logs/T3-suite.log:67`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The deferred audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Escape line breaks in displayed Git paths — a real file named `break\nname.txt` kept the old tip but split the refusal and its recovery instructions across two output lines (`template/src/pdca_harness/integrate.py:1909`, `template/src/pdca_harness/integrate.py:2254`, `review-path-probe.log:1`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that refusing same-text changes and leaving the later branch-fold encoding failure for separate work are acceptable for operators continuing integration lines (`docs/07-crosscutting.md:1026`, `docs/07-crosscutting.md:1047`). |

- **Deleted-branch probe.** With W’s published branch gone, the real Git refresh attempted `gh pr view --json state,headRefOid` with either stubbed host outcome. It rolled back to the old tip in both cases and named W only when the host returned its merged head (`review-host-probe.log:1`, `review-host-probe.log:2`, `template/src/pdca_harness/merged.py:150`).
- **Prior art.** Checked merged `main` history by all four changed paths and inspected the affected file patches in closed-unmerged PRs #649, #648, #639, #637, #600, #599 and #598. The merged and rejected changes inspected contain no line-count refresh rule. Both refresh test paths have no merged history on `main`. PR #952 remains open and supplies the refresh prerequisite. The tracker already carries the re-plan comment required for sign-off. [Merged production history](https://github.com/eduralph/pdca-harness/commits/main/template/src/pdca_harness/integrate.py), [Prerequisite PR #952](https://github.com/eduralph/pdca-harness/pull/952), [Issue #894 re-plan comment](https://github.com/eduralph/pdca-harness/issues/894#issuecomment-6963894637).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 894 (refresh judged by line-text counts)

Scope: the production hunks in `template/src/pdca_harness/integrate.py` (`_refresh_line`, `_lost_step`, `_bundle_commits`, `_lost_work`, `_raw`, `_tree_diff`, `_line_texts`), the edited child-1 tests and the new guard test file. Line numbers are on the patched tree at `$PDCA_TARGET`.

I found no correctness bug the patch introduces. Things I checked and found sound:

- The folded-work walk: `_own_commits(before, since, base)` minus `chain` (`integrate.py:2207-2208`) matches the brief. The walk goes through the line's first-parent merges, stops at the base's first-parent commits (refresh parents, "Update branch" base sides, squash and cherry-pick commits), and then drops the chain itself.
- The `-z` parsing in `_tree_diff` (`integrate.py:2274-2285`). The trailing NUL is dropped by `zip`, empty output gives `{}`, `--no-renames` keeps every record at 5 columns, and anything unexpected raises `IntegrationError`, which the caller turns into a drop.
- The `cat-file --batch` framing in `_line_texts` (`integrate.py:2297-2306`). A `missing` header fails the 3-field check and raises instead of misreading the stream. Absent files and gitlinks are handled without a blob read.
- The "against every parent" rule for merges (`integrate.py:2220-2223`, `:2243-2244`). It uses `Counter`'s zero default, so a text missing from a parent counts as 0.
- Root commits diffed against the empty tree (`:2220`). The short exits at `:2201`, `:2209` and `:2224` give the brief's "no reads when nothing folded changed" case.
- Dropping `unread` from `_undone_paths` / `_owned` (`:2081`, `:2123`). Only the old refresh code passed it; `_take_in_base`, `_keep_merge` and `_last_changed` call without it and behave the same. Test (viii) pins the wording byte for byte.
- The tests drive the real path through `flow._drive_and_act` against real git, and each leg asserts the warning, the tip D is built on, and the file content. The rewritten `test_a_failed_check_for_removed_work_puts_the_line_back` now injects the failure at `_cut_point` filtered to `tip == old` (`test_flow_continued_line_refresh.py:629`), which hits `_lost_work`'s read. That is still a real failure inside the refresh check.

Advisory notes (no human decision needed; fix only if cheap):

- **Efficiency:** `integrate.py:2219-2223` starts one `git diff-tree` per parent of every folded-work commit, and each of those diffs the whole tree, not just the paths the merge changed. The folded set grows with every fold on a long-lived line (every bundle commit since the cut), so each refresh that changes any file costs O(folded commits) extra git processes. Two simpler options: feed the commits to a single `git diff-tree --stdin -m -r -z --no-renames --ignore-submodules=none` call (it prints each merge's diff per parent), or first narrow the commits with `git rev-list ... -- <paths>`. The second needs the paths as raw bytes, which the `str`-typed `_raw` args don't allow today. This affects speed, not results, so it can wait.
- **Reuse:** `_lost_step` (`integrate.py:1906-1907`) recomputes `whose` / `work` exactly as `_removed` does (`:1967-1968`). Pulling those two lines into a small shared helper would keep the "`folded work` when no bundle is known" wording in one place. Minor.
- **Wording, same as before the patch:** when one refusal mixes named and unnamed paths (e.g. `a (issue_W); b (folded work)`), the "drop …" step names only the named bundles (`integrate.py:1915`). `_removed` has always worked this way, so this is not new debt and I'm not filing it against this diff.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C3 Change — Decide whether the refresh may contact GitHub to name the owner of a deleted branch — the brief requests the existing owner lookup and excludes host reads during refresh, and availability affects how precisely the warning identifies the work (`brief.md:33`, `brief.md:35`, `template/src/pdca_harness/integrate.py:2154`).
- [x] T5 Judgment — Escape line breaks in displayed Git paths — a real file named `break\nname.txt` kept the old tip but split the refusal and its recovery instructions across two output lines (`template/src/pdca_harness/integrate.py:1909`, `template/src/pdca_harness/integrate.py:2254`, `review-path-probe.log:1`).
- [x] Validation — fitness-to-purpose — Confirm that refusing same-text changes and leaving the later branch-fold encoding failure for separate work are acceptable for operators continuing integration lines (`docs/07-crosscutting.md:1026`, `docs/07-crosscutting.md:1047`).
- [x] **Defect (c) is only moved, not fixed. Leg (vii-a) cannot see this, and the docs would claim the fix anyway.**
- [x] **The conflict list from the tracker was edited without saying so.**
- [x] **Leg (x)'s pass condition accepts two different outputs, so one of them goes untested.**
- [x] **Thread vs. brief (noted, not a fault).** The tracker body's Goal is a `git blame` line attribution. The brief replaces it with per-file text counts. This is recorded under Supersedes (1) and the Re-plan section, with a promise to comment on the issue before publish. Sign-off should check that the comment was actually posted, because the issue's published success criterion (blame-based (i)–(viii)) otherwise disagrees with what gets built.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Codex: refresh crashes on a non-UTF-8 path with core.quotePath=false (#966 r: integrate.py:1857, make _merge byte-safe); refresh silently loses a folded file-mode change (#975 r: integrate.py:2245,_lost_work must count mode changes)
- By / date: Eduard R. / 2026-12-08

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- issue_894 follow-up: escape line breaks in Git paths shown in refresh warnings — a file named `break\nname.txt` splits the refusal and its ways out across two output lines (review-path-probe.log; integrate.py:1909, :2254).

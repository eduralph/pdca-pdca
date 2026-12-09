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
- C4 Verification (worktree mismatch): fail — issue_894: patch.diff did not apply onto 'origin/pdca-integration/main-r779a4b382b38' in /home/eddie/development/pdca-harness/pdca-harness.pdca-wt. Failing clos
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 Shape: none — (no gate configured)
- T3 Runtime: none — (no gate configured)
- T4 Contribution: none — (no gate configured)
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #894’s continued-line refresh guard, which must keep folded work intact without refusing reverts of the base’s own changes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief distinguishes loss of folded work from base-only reverts, names the exact folded base, and limits the byte-safety promise to refresh rather than the later bundle fold (`brief.md:6`, `brief.md:25`, `brief.md:34`, `brief.md:62`). |
| C2 Reproduction (red pre-fix) | PASS | Both test modules executed on `8268424` with only the test changes present. Of 60 tests, 18 failed assertions and five hit the expected decoding errors, including the silent-loss and sticky-refusal histories (`red-run.log:498`, `red-run.log:573`, `red-run.log:800`). |
| C3 Change | PASS | The shared byte-safe merge read is justified by the carry-forward crash, and the two exact-message tests still pin the existing refusal outside refresh. No workflow or acceptance change was needed (`brief.md:62`, `patch.diff:469`, `patch.diff:1045`, `patch.diff:1061`). |
| C4 Verification (red→green) | PASS | Independent replay on the brief’s pinned base went from 23 failures or errors to 60 passes. The deterministic worktree gate still reports a separate ref mismatch and has no captured log (`green-run.log:63`, `check-gates.json:33`). |
| C5 Causal adequacy | PASS | Counting work from the fold’s commit history addresses the lost distinction between base and bundle changes. Real histories reproduced both duplicate-text loss and a base-only revert, with no capability probe hiding the cause (`patch.diff:333`, `patch.diff:376`, `patch.diff:882`, `patch.diff:906`). |
| T1 Structure | PASS | Both legs run the same tests against real Git history through the carry fixture. Removing the production fix does not remove any symbol the tests need to import (`patch.diff:602`, `patch.diff:706`, `red-run.log:800`). |
| T2 Shape | PASS | The tests distinguish dropping and keeping a refresh by what the next bundle actually builds on, not by warning text alone (`patch.diff:812`, `patch.diff:825`, `patch.diff:834`). |
| T3 Runtime | PASS | The full patched offline suite ran 3,007 tests with no failures or errors and two skips. The brief declares no external service dependency (`full-green.log:1975`, `brief.md:37`). |
| T4 Contribution | PASS | The repeated-text cherry-pick, restored removal, raw-path merge and mode-only loss become executable regressions, while both in-run refusals remain pinned (`patch.diff:882`, `patch.diff:1002`, `patch.diff:1045`, `patch.diff:1112`, `patch.diff:1257`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep the dropped-refresh warning on one physical line for valid Git filenames containing a newline. A real rerun with `shared\nfile.txt` preserved W’s work but moved the owner and recovery steps onto a second line (`patch.diff:199`, `patch.diff:397`, `pathname-probe.log:1`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the deliberate duplicate-text false refusals and the remaining strict-path failure in the later bundle fold are acceptable operational costs for protecting work during refresh (`brief.md:21`, `brief.md:34`, `patch.diff:57`). |

**Deterministic gate caveat.** The gate’s named ref now resolves to `3abc3af`, which already contains the earlier #894 integration `3db1eca`. A read-only apply check reproduced the mismatch there, including the new test file already existing. The three preimage blobs match `8268424`, where the full patch applies cleanly. The supplied reconstruction row has no `log` key and there is no `gate-logs/` directory. I left the shared target untouched and replayed the two test legs in isolated copies of its pinned commit, so the advisory C4 pass does not clear the deterministic gate. Patch citations refer to the supplied candidate where the worktree differs.

**Prior art and scans.** I checked `origin/main` history by all four affected paths and checked the file lists and relevant hunks for the seven closed, unmerged PRs named in the brief. I found no competing merged or rejected line-count implementation. The earlier implementation on the integration ref is the open #966 for this same issue, and #894’s re-plan comment records the move away from blame. The whitespace check, docs lint, rendered-site link audit, tracked Markdown link scan, ADR index scan, and workflow-pin tests passed. No deferred rows were reported.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_894 (iteration 9)

Line numbers in `integrate.py` are for the patched tree: the brief's folded base `8268424` with `patch.diff` applied. I built it in a scratch index, and the patch applies cleanly there. The `$PDCA_TARGET` checkout is currently at `3abc3af`, where these lines sit elsewhere (see the first finding).

- NEEDS-HUMAN [human] — **C4 `worktree-mismatch` is a base problem, not a code defect** (`check-gates.json:37`, `brief.md:25`). `patch.diff` applies cleanly to `8268424`, the folded base the brief names. But `origin/pdca-integration/main-r779a4b382b38` now points to `3abc3af`. That branch already holds the previous attempt's fold of this same bundle: `3db1eca pdca-integrate: issue_894`, whose second parent is `64e9c75` (iteration-v8). So iteration 9's diff against `8268424` can never apply to that line. You need to decide how C4 should rebuild the tree: on `8268424`, or on a line rebuilt without the stale v8 fold. Until that is fixed, C4 gives no red/green evidence for this round. Compared with v8 (`64e9c75`), the code change is small: the mode check, `_git` reading bytes, and `_merge` using `-z`.
- **Efficiency (P3): one `git diff-tree` subprocess per folded commit and parent** (`template/src/pdca_harness/integrate.py:2218-2228`). This loop runs on every refresh, over all folded work since the cut. On a long-lived line that means hundreds of `git` processes. It also does not fully meet the brief's Case (11), "kept, no reads", because every folded commit is diffed before the code knows whether any of them touches a merged path. A simpler equivalent: a single `git diff-tree --stdin -r -z -m --no-renames --ignore-submodules=none -- <merged_in paths>` call fed with the folded commits, parsed the way `_tree_diff` parses. That keeps the same semantics and limits the reads to the paths the merge changed.
- **Wording (P3): a file with both a lost added text and a returned removed text is reported only as "gone"** (`template/src/pdca_harness/integrate.py:2262-2263`). `gone | back` is filed under `"gone" if gone else "back"`, so the warning never says "lines a bundle took out of … would come back" for that path. The refusal is still correct and nothing is lost silently. Appending one entry per kind, as the `"mode"` entry already does at `:2264-2265`, would give an accurate message at no cost.
- **Note (no action needed): the `_merge` / `_git` byte-safety change also applies to in-run folds** (`template/src/pdca_harness/integrate.py:207-211`, `:2368-2372`). `_take_in_base` and `_keep_merge` share `_merge`. Their conflict lists now show non-ASCII names raw: `café.txt` instead of git's C-quoted `"caf\303\251.txt"`. A raw name now also matches the `:(literal)` pathspec in `_owned`, so this is a fix. Brief item (viii) pins only the removed-work refusal text, and the patch leaves `_undone_paths`, `_out` and `_changed` unchanged, so (viii) still holds. The carry-forward asked for this change, so it is not a scope breach.
- Correctness of the new mode rule (`:2259-2261`) checks out. It fires only when the line as found has the mode that folded work set, which is `was_mode == mine[0]`, and the merge changes it. The rule ignores modes the base changes on its own (xvi-c) and modes a later folded commit overrides. A merge commit claims no mode that either parent already has. Tests xvi-a/b/c each start with a fixture that would fail without the rule. I found no other correctness bug the diff introduces. The `unread` removal has no caller left on the base (`git grep` on `8268424`).
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Keep the dropped-refresh warning on one physical line for valid Git filenames containing a newline. A real rerun with `shared\nfile.txt` preserved W’s work but moved the owner and recovery steps onto a second line (`patch.diff:199`, `patch.diff:397`, `pathname-probe.log:1`).
- [ ] Validation — fitness-to-purpose — Decide whether the deliberate duplicate-text false refusals and the remaining strict-path failure in the later bundle fold are acceptable operational costs for protecting work during refresh (`brief.md:21`, `brief.md:34`, `patch.diff:57`).
- [ ] **C4 `worktree-mismatch` is a base problem, not a code defect** (`check-gates.json:37`, `brief.md:25`). `patch.diff` applies cleanly to `8268424`, the folded base the brief names. But `origin/pdca-integration/main-r779a4b382b38` now points to `3abc3af`. That branch already holds the previous attempt's fold of this same bundle: `3db1eca pdca-integrate: issue_894`, whose second parent is `64e9c75` (iteration-v8). So iteration 9's diff against `8268424` can never apply to that line. You need to decide how C4 should rebuild the tree: on `8268424`, or on a line rebuilt without the stale v8 fold. Until that is fixed, C4 gives no red/green evidence for this round. Compared with v8 (`64e9c75`), the code change is small: the mode check, `_git` reading bytes, and `_merge` using `-z`.
- [ ] C4 Verification (worktree mismatch) FAILED (gating) — issue_894: patch.diff did not apply onto 'origin/pdca-integration/main-r779a4b382b38' in /home/eddie/development/pdca-harness/pdca-harness.pdca-wt. Failing clos
- [ ] **Defect (c) is only moved, not fixed. Leg (vii-a) cannot see this, and the docs would claim the fix anyway.**
- [ ] **The conflict list from the tracker was edited without saying so.**
- [ ] **Leg (x)'s pass condition accepts two different outputs, so one of them goes untested.**
- [ ] **Thread vs. brief (noted, not a fault).** The tracker body's Goal is a `git blame` line attribution. The brief replaces it with per-file text counts. This is recorded under Supersedes (1) and the Re-plan section, with a promise to comment on the issue before publish. Sign-off should check that the comment was actually posted, because the issue's published success criterion (blame-based (i)–(viii)) otherwise disagrees with what gets built.

## 7. Proven / not proven
- Proven by which oracle: gates overall = fail (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): blocked by 893 re-plan/split; rebuild was on 893's superseded base (patch does not apply); keep the two Codex fixes (non-UTF-8 _merge, mode change in _lost_work) in the re-plan
- By / date: Eduard R. / 2026-12-08

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

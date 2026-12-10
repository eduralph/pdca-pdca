# Result — issue 894 / stack-refresh-strict-line-level-work-guard

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: child-1 (#893, accepted, folded at `2338783` on `origin/pdca-integration/main-r081297d086a9`) refreshes a continued integration line. As the LAST merge of the carry's fold it merges `base_ref` into the line (`integrate.fold`, `template/src/pdca_harness/integrate.py:799-803` on `2338783`), then judges that merge in `_refresh` (`:2177-2246`) with the path-level #623 check `_undone_paths` (`:2369-2432`). That check counts a path as undone only when its whole content is back to how it was at the line's cut point (`_cut_point`, `:2297-2310`). Four failures follow:
  - **(a) Silent loss.** `main` merged bundle W's PR, reverted it, and also edited the same file elsewhere. Or an earlier kept refresh already put W's merge on the line, and the revert arrives later. The path differs from its cut-point content, so the refresh is kept. W's lines are gone from the tip and the run prints `carried issue_W`. That is the loss #623 exists to prevent.
  - **(b) A false refusal that sticks.** The cut point never moves past a kept refresh (`_refresh`'s docstring, `:2196-2200`, names this "#894"). So every path `main` changed after the cut counts as the line's own. Once `main` reverts one of its own post-cut changes, every later refresh is dropped, naming a file no bundle touched. The line stops following the base until it is deleted by hand.
  - **(c) A crash on a non-UTF-8 file name, in every fold.**
    - `_git` (`:216-219`) and `_git_stderr` (`:222-227`) decode output with `text=True`. `git merge` prints raw names in "Auto-merging …" / "CONFLICT … in …" even under default config.
    - `_merge`'s conflict list (`:2473-2475`) is read without `-z` and with `text=True`, so under `core.quotePath=false` it gets raw bytes.
    - `_out` (`:2286-2294`, `text=True`) is behind `_changed` (`:2313-2317`), `_cut_point` and every `_undone_paths` read. So after any clean merge, `_keep_merge` (`:1798-1827`) and `_take_in_base` raise when a changed path is not UTF-8.
    - `fold` catches only `IntegrationError`, so the run stops with `UnicodeDecodeError`.
    - The tracker comment of 2026-12-04 says #952 fixed `_out`. #952 was #893's superseded round-5 draft and is not on `main` or on the folded base. So the decoding is in this bundle's scope.
  - **(d) A lost file mode.** A commit that only changes a file's mode adds and removes no line text. A base that merged W, took W's executable bit off and edited the file keeps the refresh, and nothing is said.
- Success criterion: Every leg runs on `StackFoldGit` (real git, `gh` stubbed), on #893's folded result. Unless the leg says otherwise, each one drives #893's re-issue scenario through `flow._drive_and_act`, as `template/tests/test_flow_continued_line_refresh.py` drives it (`_run`, :167-200 on `2338783`), with batch `[W, X, D]`. An earlier run left W's and X's heads on the line. The re-run drives D (`Depends on: W, X`) with the line still on origin, so the carry carries W and X, and the refresh runs. `origin/main` is the fixture's `base_ref`.
  - "**Dropped**" means all of the following:
    - stderr has exactly ONE line starting `integrate: refresh dropped — `. It names each lost file with W (or with `folded work` where the leg says so), and the ways out (Scope, **Warning**).
    - The tip D is built on still has every line W and X put on the line.
    - `carried issue_W, issue_X` is printed.
    - `origin/main`'s tip is NOT an ancestor of the line's tip.
  - "**Kept**" means: no `refresh dropped` line, and the tip D is built on has `origin/main`'s tip as an ancestor.

  The legs:
  - **(i) Revert plus an edit beside it.** W and X both changed `shared.txt` on the line (different lines). `main` merged W's PR with a merge commit, reverted it, then edited a line next to W's → dropped, naming W. The same with X's PR → dropped, naming X.
  - **(ii) Duplicate text in repeated context.** `rep.txt` is nine identical `alpha`/`beta` pairs. W inserts one more `alpha` inside pair 2, and X changes pair 8's `beta` to `gamma`. `main` merges W (merge commit) and reverts it, nothing else → dropped. Asking "is the text present" would pass, because the file still has nine `alpha`s after the merge. The count is ten before the merge and nine after.
  - **(ii-b) The round-7 history.** `dup.txt` on `main` is `b b b c b a a` (one per line). W inserts a second `c` after the first, and X changes the last `a` to `z`. W's PR stays OPEN, and `main` gets W's change as a cherry-pick. Re-run 1 → kept. `main` then reverts the cherry-pick and adds a `b` at the top. Re-run 2 → dropped, and the tip D is built on is `b b b c c b a z`.
  - **(iii) The base's own revert.** `main` changes `x.txt` (no bundle touched it) → re-run 1 kept. `main` reverts that change → re-run 2 kept too, with no warning.
  - **(iv) A deliberate base edit of a bundle's line.** `main` merged W, then changed the text of W's line → dropped, with the ways out. A second re-run with nothing changed → dropped again with the same warning (stable, never silent).
  - **(v) A base edit beside a bundle's lines.** `main` edits another line (a text no bundle added) of a file W changed, and W's lines are intact → kept.
  - **(vi) Squash-merged W, reverted after a kept refresh.** `main` squash-merged W's PR → re-run 1 kept. `main` reverts the squash and edits a line beside W's → re-run 2 dropped, naming W. No `SQUASH_STEP` text and no `gh pr view` call is needed for this.
  - **(vii) Non-UTF-8 and odd file names in the refresh.** Every name below is committed as raw bytes with `git hash-object`/`update-index`, never through an encoding that repairs it.
    - **(vii-a)** `caf\xe9.txt` on `main` → re-run 1 does not raise and is kept. `main` then edits it → re-run 2 does not raise and is kept.
    - **(vii-b)** `n\xff.txt` holds `base1`, on `main` before the cut. W appends `w1`. `main` merged W, reverted it, and changed `base1` to `base2` → dropped. The warning names W and that file (a replacement character in the printed name is fine).
    - **(vii-c)** `core.quotePath=false` in the fold's checkout, and `main` adds `caf\xe9.txt` → kept, no raise (Codex's #966 repro).
    - **(vii-d)** W and `main` change the same line of `caf\xe9.txt`, with `core.quotePath=false` → one `refresh dropped` line with #893's conflict cause; the line as found is kept.
    - **(vii-e)** Git defaults. W and `main` change different lines of `n\xff.txt` (git auto-merges them) → kept, and the merged content has both changes.
    - **(vii-f)** A file named `shared\nfile.txt` (a newline in the name) is in (i)'s position → dropped. The warning is still ONE physical stderr line: the newline in the printed name is escaped, and the owner and the ways out are on that same line.
  - **(viii) Unchanged elsewhere.** `_take_in_base` (`:2130-2174`) and a wave fold's `_keep_merge` (`:1798-1827`) still judge by `_undone_paths` with today's wording. One test each pins that a reverted merged PR is still refused, with byte-identical text for an ASCII name. So the new rule does not widen to in-run folds (the parent's round-3 T5 objection, upheld at sign-off).
  - **(viii-b) Byte-safe reads in a wave fold.** This pins the module-wide half of Scope **Decoding**. It is an in-run wave fold (`integrate.fold` with no refresh; `StackFoldGit`, as `test_integrate_stack_bases.py` drives its folds), with `n\xff.txt` on the base.
    - **Auto-merge.** Bundle P and the line change different lines of the file → P merges onto the line, and the line's content has both changes. Wrap `integrate._keep_merge` with a spy that calls through, and assert it ran for P: the judgement must run and pass, not be skipped. In iteration 10 this test passed either way; this assertion closes that.
    - **Conflict.** Bundle P and the line change the same line → P is skipped with today's `_Conflict` text ("does not merge cleanly … (conflicts in …)"), naming the file. The name is the original bytes, rendered without C-quoting (a replacement character is fine). No `UnicodeDecodeError`.
    - **(viii-c) Refusal with a non-UTF-8 name.** (viii)'s `_keep_merge` refusal repeated with the reverted file named `n\xff.txt` → still refused (the bundle is skipped and the line keeps the work), no raise, and the file is named on one line.
    - For an ASCII name, the conflict and refusal texts stay byte-identical to today's.
  - **(ix) A bundle whose work is a removal.** W deleted a line of `del.txt` and deleted `gone.txt`. `main` merged W (merge commit) and reverted it → dropped, naming both files and W.
  - **(ix-b) A reverted removal beside another base edit.** W deleted the line `old` from `del2.txt`. `main` merged W, reverted it, and edited another line of `del2.txt` → dropped (the text `old` comes back).
  - **(x) A rewritten branch.** `main` merged W's PR at head `h1`. W's branch is then force-pushed to `h2`, which holds no commit of `h1`, while the PR stays recorded merged at `h1`. `main` reverts W and edits beside it → dropped. The warning says `folded work` and does not name W, and W's line is kept. The test first asserts that W's branch resolves to `h2` in the fold's checkout; if it does not, fix the fixture, not this assertion.
  - **(xi) An owner with no record.** W's `publish.json` is gone and the `gh` stub fails for W. `main` merged and reverted W, plus an edit beside it → dropped, the warning says `folded work`, and W's line is kept.
  - **(xii) Uncounted lines.** W added a paragraph with blank lines to `doc.md`. `main` deletes a blank line elsewhere in `doc.md`, and W's other lines are intact → kept.
  - **(xiii) The accepted false alarm is deliberate.** W added a line `return None` to `f.py`, which already held one `return None` from the base. `main` deletes its own `return None` (not W's) → dropped, and the warning carries the way out for this case (Scope, **Warning**). This pins the documented cost; it is not a bug.
  - **(xiv) The recovery step works.** After (i)'s refusal, `main` reverts its revert (putting W's lines back) → the next re-run is kept.
  - **(xv) A submodule pointer.** W moved gitlink `sub` from `A` to `B` (`git update-index --cacheinfo 160000,…`). `main` merged W, then moved `sub` to `C` → dropped with the removal warning naming `sub` and W, never with the failed-git-step cause.
  - **(xvi) File modes.**
    - **(xvi-a)** W makes `run.sh` executable (a mode-only commit). `main` merges W, takes the bit off and adds a line → dropped, naming `run.sh` and W; the tip keeps `100755`.
    - **(xvi-b)** W creates `new.sh` as executable. `main` merges W, takes the bit off and adds a line → dropped.
    - **(xvi-c)** W only edits `run.sh`, and `main` makes it executable → kept.
    - **(xvi-d)** W makes `run.sh` executable. `main` merges W, then deletes `run.sh` and adds another file → dropped, and the warning has a clause for `run.sh`'s mode as well as its lines (the iteration-10 "mode clause missing on delete" defect).
  - **(xvii) Fast-forwarded W.** Set up as #893's leg (iii-b) (`_w_reverted_on_main(fast_forward=True)`, `test_flow_continued_line_refresh.py:114-135`): `main` is FAST-FORWARDED to W's own commit, then reverts it, and `main` also edits another line of the same file → dropped, naming W. W's line is on the tip D is built on. W's publish record has its `cut_from`, as the fixture's `_publish` writes it (`test_integrate_stack_bases.py:153-175`).
    - **(xvii-b) A git failure in the owner's cut-point read.** (xvii)'s history. While `integrate._refresh` runs (wrap it to set a flag, calling through), a spy on `integrate.subprocess.run` (calling through otherwise) makes every `git merge-base --is-ancestor` call whose first rev is W's recorded `cut_from` exit 128 → dropped with #893's failed-step cause ("a git step failed (…)"). The line as found is kept, with W's line on the tip D is built on. It must not be kept, and must not be dropped with the removal cause (the owner was not read, so nothing is attributed).
    - **(xvii-c) A refused cut point adds nothing.** (xvii)'s history, but W's `publish.json` has no `cut_from` and no `host_ci_base`, no stack-base record, and no `"mode": "stacked-pr"` (`_member_cut_point`'s refusal 5) → kept, with no warning and no raise. This pins the documented limit, so the refusal path cannot be read as a git failure either.
  - **(xviii) A bundle cut from a newer base (iteration-10 flaw 1).**
    - The line is cut from `main` at `c0`: an earlier run of `[X, D]` left X on it.
    - `main` then commits `c1`, adding the line `m1 = 1` to `f.txt`.
    - W is published cut from `main` at `c1` (its `cut_from` is `c1`) and appends `w1 = 1` to `f.txt`. A run of `[X, W, D]` folds W onto the line.
    - `main` then changes `m1 = 1` to `m1 = 2` (an edit, not a revert).
    - The re-run → kept, with no warning.
    - **(xviii-b)** The same history, but `main` then reverts `c1` → kept too.
  - **(xix) Punctuation-only lines are not counted (iteration-10 flaw 3).**
    - **(xix-a)** W removed from `blk.py` a call whose last line is `    )`. `main` adds a new call ending in `    )` elsewhere in `blk.py` → kept.
    - **(xix-b)** W added to `blk2.py` a call ending in `    )`. `main` deletes a call of its own ending in `    )` → kept.
    - **(xix-c)** `main` merged W from (xix-b) and reverts it → dropped: the call's other lines are counted.
  - **(xx) The documented position limit is deliberate (iteration-10 flaw 2).** W added `import os` as the first line of `mv.py`. `main` merged W, reverted it, and appended `import os` as the last line of `mv.py` → kept. This pins the documented limit (the rule guarantees counts per file, not positions). If a later issue catches this case, it changes this leg.
  - **(xxi) Git reads are bounded by what the merge changed (iteration-10 defect).** Use (v)'s setup twice. In run A, W also adds 20 files `w/f000.txt`…`w/f019.txt` (fixed-width names). In run B it adds 200 (`w/f000.txt`…`w/f199.txt`). As in (v), `main` changes only another line of the file W changed, so the judgement does read one folded-work file. Both runs → kept. While `integrate._refresh` runs, a spy on `integrate.subprocess.run` (calling through) records each call's argv and the length of its captured stdout. Assert both of these:
    - no recorded argv names a `w/` path;
    - run B's total captured stdout is less than 1 KB larger than run A's. Listing the 180 extra names once is about 2 KB, so a read that lists every path of a commit or of the cut diff fails this.
  - **(xxii) Any error after the merge resets the line (iteration-10 defect).** (v)'s history. While `integrate._refresh` runs, a spy on `integrate.subprocess.run` lets the refresh's base merge (`git merge --no-ff …`) run. The next call it sees raises `UnicodeEncodeError("ascii", "x", 0, 1, "injected")`, and every later call goes through. Assert:
    - the `UnicodeEncodeError` propagates out of `integrate._refresh` (record it with the wrapper that sets the flag), never turned into a kept or dropped refresh (Cases 11). `flow` may catch it further up (`flow.py:66`); whatever the drive then prints is not asserted here. If `_run`'s no-`Traceback` assertion gets in the way, drive this leg through `integrate.fold` directly;
    - the fold's line checkout has its HEAD back at the tip the passes built, with no `MERGE_HEAD`;
    - origin's line was not pushed with the merge.

  #893's test module (`template/tests/test_flow_continued_line_refresh.py`) passes on the patched tree. Any of its cases this change inverts is changed in this patch and listed in build-notes; its (iii-b) forbidden phrases ("loses no", "no bundle's work", "came onto the line from") stay forbidden in every refresh warning.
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
- T3 runtime: render/update-compat + offline driver suites: fail — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: pass — ./scripts/pdca contribcheck
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #894’s continued-line refresh guard, which must keep folded work intact without blocking unrelated base edits or crashing on raw Git filenames.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior-art coverage for the changed test paths and the status of the cited superseded drafts — `brief.md:220–226` records the production/docs path search and names #952/#966, but the disposable target has one synthetic commit and no PR refs, so it cannot settle those gaps. |
| C2 Reproduction (red pre-fix) | PASS | With the production file stashed, the real-Git revert-plus-edit case carried W without the required warning, and raw-name cases hit decode errors rather than import errors (`template/tests/test_flow_continued_line_refresh_guard.py:311`, `review-red.log:540`). |
| C3 Change | PASS | The refresh policy remains in the carry, while ordinary wave merges and missing-branch merges still use the path-level guard (`template/src/pdca_harness/integrate.py:1834`, `template/src/pdca_harness/integrate.py:2179`, `template/src/pdca_harness/integrate.py:2253`). |
| C4 Verification (red→green) | PASS | Stash/pop reproduced 24 failures and 8 errors before the fix and 59/59 passing after it, matching the frozen gate’s two test modules (`review-red.log:895`, `review-green.log:3`, `gate-logs/C4-verify.log:10`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make fatal cut-point reads fail closed — a `cat-file -e` I/O failure on W’s existing cut point was treated as a refusal, so a refresh silently removed W’s fast-forwarded work (`template/src/pdca_harness/integrate.py:1428`, `template/src/pdca_harness/integrate.py:2146`, `review-cut-read.log:1`). |
| T1 Structure | PASS | The exact patch reverse-checks against the restored target, the tracked diff passes the whitespace check, and all three changed Python files parse, including the discoverable regression module (`template/tests/test_flow_continued_line_refresh_guard.py:49`). |
| T2 Shape | PASS | Docs lint, the 76-page render and internal-link audit, the link and ADR checkers, and their six tests passed locally, confirming the frozen docs gates on this change (`docs/07-crosscutting.md:1183`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Confirm broader runtime evidence on a clean gate host — the frozen root and driver suites fail on the same Claude publisher `PATH` assertion, while the local suites’ only failure is the installed `bwrap` trust check, not the refresh (`gate-logs/T3-suite.log:2107`, `gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The frozen row is a silent exit 0 and does not show an audit. Running the real checker on the supplied bundle declared deferral because the contribution drafts are absent at Check. The hard audit runs at publish (`gate-logs/T4-contribution.log:7`, `template/src/pdca_harness/cli.py:1298`, `template/src/pdca_harness/publish.py:1408`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep reads bounded even when a changed filename was historically a directory — with only file `d` changed by the refresh, 20→200 historical descendants drove captured diff output from 4,684→44,284 bytes, a case the current unrelated-path test misses (`template/src/pdca_harness/integrate.py:2676`, `template/src/pdca_harness/integrate.py:2737`, `template/tests/test_flow_continued_line_refresh_guard.py:1097`, `review-path-bound.log:1`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that per-file counts are enough for continued lines — the guard can accept the loss of a line’s position or refuse an edit to the base’s own duplicate, and an unreadable fast-forward owner may not be protected (`docs/07-crosscutting.md:1235`). |

**Independent checks behind the findings**

- **C5.** I used the real-Git fast-forward history also used by the existing failed-read test. The regression injects failure into `merge-base --is-ancestor`. I instead injected exit 128 with a fatal object-read error into the preceding `cat-file -e` call for W’s recorded cut point, only while reading W. With the patch applied, the refresh emitted no drop warning, took in the base, and the next bundle built on a line missing W’s work. A regression should distinguish an actual Git read failure from a genuinely missing or refused cut point. `template/tests/test_flow_continued_line_refresh_guard.py:931`, `review-cut-read.log:1`.
- **T5.** In a real Git history, folded work changed `d` from file to directory and back to file. The proposed refresh changed only the resulting file `d` and was correctly kept. But the historical `:(literal)d` pathspec also matched every `d/fNNN.txt` descendant. Add this history to the bounded-read regression to pin the volume limit as well as the keep/drop outcome. `template/src/pdca_harness/integrate.py:2700`, `review-path-bound.log:1`.
- **Runtime caveat.** The frozen log shows prior-release Copier update tests ran and passed. The one-commit reviewer target has no release tags, so the local Copier run exercised fresh rendering but could not repeat the prior-release update. The frozen publisher PATH test passed in isolation locally with both the inherited and minimal PATH. Both local broader runs instead reached the same unrelated host `bwrap` trust assertion. Three raw-name tests also passed with an ASCII filesystem locale. `gate-logs/T3-suite.log:67`, `review-root-copier.log:2029`, `review-driver.log:3777`.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 894 (refresh guard: line text and file mode per file)

**Verdict: partly refuted.** I found no silent loss outside the documented limits. But four concrete inputs make the patched refresh refuse when the pre-fix code kept the merge, and the refusal repeats on every re-run. Each probe below ran on `StackFoldGit` (real git), driven through `flow._drive_and_act` with #893's `_run` helpers. Each ran twice: once against the patched tree, and once against `9fc26b0`'s `integrate.py` with all else equal.

## Findings

- NEEDS-HUMAN [human] — **Part 2 trusts a stale `cut_from` after the bundle's branch is rebased. This brings back Re-plan 4 flaw 1 (a refusal that sticks, blamed on a bundle).** Code: `template/src/pdca_harness/integrate.py:2536-2540`, feeding `:2607`.
  - **The case (reproduced):**
    1. W is published with `cut_from` = c0.
    2. `main` commits c1, adding `m1 = 1` to `g.txt`. W never touches `g.txt`.
    3. W's branch is rebased onto `origin/main`, by GitHub's "Update with rebase" or `git rebase`. The refresh's own conflict step asks the human to "update the PR branch … from origin/main". `publish.json` keeps c0.
    4. A fresh line folds W. `main` then changes `m1 = 1` to `m1 = 2`.
    5. Result: `refresh dropped — … the lines put in g.txt (issue_W) would be gone or changed`.
  - **Why:** `rev-list --first-parent <w1'> --not c0` returns `{w1', c1}`, so `main`'s own c1 counts as W's folded work.
  - **Controls:** the pre-fix code keeps this merge, and so does the same history with a merge-style update.
  - **The way out doesn't clear it.** With the line cut after c1, `main` editing another line c1 added still drops the refresh. Part 2 is bounded neither by the line's cut nor by `stops`.
  - (xviii) pins only the shape that was never rebased.
  - **Options:**
    - Add `--not <line cut>` to part 2. This fixes both probes, but not a rebase onto a commit above the line's cut.
    - Or count part-2 commits only when the owner's tip is itself on the base's first-parent chain (the fast-forward case part 2 exists for).
  - This is a rule change to the brief's part 2, so it is the human's decision.

- NEEDS-HUMAN [human] — **`main` making a bundle-created file executable drops the refresh, and the drop repeats.** Code: `integrate.py:2640`.
  - **The case (reproduced):**
    1. W creates `tool.sh` as a plain file.
    2. `main` merges W, then runs `chmod +x` on it. That is `main`'s own change; no text is touched.
    3. Result: `the file mode set on tool.sh (issue_W) would be lost or changed`.
  - The pre-fix code keeps this merge. The line is reset to 100644, so every re-run drops again.
  - **It is the brief's rule:** "when the commit creates the file", a creation "gives" 100644.
  - **But three things disagree with it:**
    - It contradicts (xvi-c)'s intent that the base's own mode change of a bundle's file is kept.
    - The docs say "a file mode it **set**" (`docs/07-crosscutting.md:1191-1192`), and their limits (`:1240ff`) don't mention this case.
    - The way-out sentence speaks only of "lines", so it doesn't cover a mode.
  - **Option:** count a creation's mode only when it is not 100644. (xvi-b) still passes; otherwise, document the case.

- NEEDS-HUMAN [human] — **"Flaw 3 resolved" is overstated.** Re-plan 4 item 3 (brief "Re-plan 4") lists `fi` among the common closing lines the decision fixes. But `_COUNTED` (`integrate.py:2550`) counts any line holding a letter, so `fi`, `done`, `esac`, `end`, `else:`, `pass` and `return None` still count.
  - **The case (reproduced):**
    1. W changes `return None` to `return 0` in `f.py`.
    2. `main` adds a function of its own ending in `return None`, elsewhere in `f.py`.
    3. Result: `the lines taken out of f.py (issue_W) would come back`, on every re-run.
  - The pre-fix code keeps this merge.

- NEEDS-HUMAN [impl] — **(P3) The documented limits leave out the `back` false alarm.** `docs/07-crosscutting.md:1240-1242` and `_refresh`'s docstring (`integrate.py:2230-2231`) say only a base that "deletes or edits its own copy" drops the merge.
  - The rule at `integrate.py:2638` also drops when the base **adds** a copy of a text a bundle removed (the `return None` case above).
  - The way-out sentence already says "only added, removed or changed". Add "adds" to the limit sentence in both places.

## Evidence I re-checked

- **Red/green.** With the production change reverted, `gate-logs/C4-verify.log` shows the red the brief expects, with the right cause per leg: assertion failures, and `UnicodeDecodeError` for (vii-a)–(vii-e), (viii-b) and (viii-c). The patched guard module also passed here.
  - (xvii-b) and (xxii) can fail: each is red pre-fix for the brief's reason.
  - (viii-b)'s auto-merge test now spies on `_keep_merge` and asserts it ran.
- **(xxi) is red pre-fix** (`C4-verify.log:900-908`, 3960 B growth), although `brief.md:102` lists it as "expected green today". The red is genuine: the base's `_undone_paths` lists the whole cut diff (`_changed(wt, old, before)`, now `integrate.py:2463`). The leg is valid; the brief's table was wrong.
- **T3 red is environmental, not a refutation.** The only failure (`gate-logs/T3-suite.log:2107-2136`) is a `PATH` mismatch in `test_leaf_workspace_admission`, which does not import `integrate`. Every suite that imports `integrate` passed.
- **Attacks I tried and could not land:**
  - **Folded merges:** a folded "Update branch" merge whose combined diff touches the judged file parses. `main`'s own edit is kept, and a revert is dropped naming W. `diff-tree -c --stdin -z` (git 2.53) prints full SHAs and commit lines ending in NUL, as `_entries` expects.
  - **Decoding:** no `text=True` is left in `integrate.py`.
  - **Conflict names** (`_conflict_name`) are display-only: `exc.paths` never reach git.
  - **Merges:** every fold merge is `--no-ff` (`integrate.py:2823`, `:2868`), so no folded work hides on the line's first-parent chain.
  - **Owner cut point:** a git failure there reaches #893's failed-step cause after the line is reset.
- **Housekeeping.** One early test run from inside `$PDCA_TARGET` wrote gitignored `__pycache__` directories under `template/src/pdca_harness` and `template/tests`. Every later run used `PYTHONDONTWRITEBYTECODE=1` from my scratch directory.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_894 (stack-refresh-strict-line-level-work-guard)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This review is advisory and gates nothing. Every `path:line` below is on the target tree at `$PDCA_TARGET`.

**Result: I found no correctness defect in the diff, and I raise nothing for a human to decide (no NEEDS-HUMAN items).** The notes below are informational or P3 cleanups. None of them blocks the patch.

## What I checked, and why it holds

- **How `_entries` / `_edits` parse `diff-tree` output** (`template/src/pdca_harness/integrate.py:2683-2744`). I ran `git diff-tree -r -z --no-renames -c --root --stdin` on a scratch repo. Its commit-header lines end in NUL, not newline, so `_entries` splitting on `\0` and reading a non-`:` token as a commit header is sound. A path is always consumed with `next(tokens)`, so a name that starts with `:` cannot be misread as an entry. The field count `2*parents+3` is right for plain entries (5 fields) and for `-c` merge entries (7 fields).
- **The mode clause** (`integrate.py:2638`). `_ABSENT != mc == mb != ma` reads as: the commit gave the file a mode, the line as found still has that mode, and the merge changes it or deletes the file. That covers (xvi-a), (xvi-b) and (xvi-d), and correctly ignores a file the merge creates.
- **Error reset** (`integrate.py:2252-2256`). A `BaseException` raised by `_lost_work` resets the line through `_put_back_after` and is then re-raised. A failed reset is chained as `_LineBroken`, which the outer `except` re-raises. A `^C` is never replaced by the reset's error. An `IntegrationError` still becomes #893's failed-step warning, and the line is already back at `before`. This matches Cases 11.
- **Refusal vs. git failure** (`integrate.py:1369-1433`, `_recorded_cut`). The five refusals return `(None, (why, how))`. `_carries` still raises when git fails. `_member_cut_point` rebuilds the same refusal text, so the wording is byte-identical. `_owners_first` (`integrate.py:2529-2551`) never swallows a git failure.
- **Byte safety.**
  - `_git` discards its output without decoding it.
  - `_git_stderr`, `_out` and `_rev` decode with `os.fsdecode` (surrogateescape), so a name that comes back from them round-trips to its original bytes as argv.
  - `_merge` reads the conflict list with `-z`, and `_merge_over` builds its index-info as bytes.
  - I followed the one new place where surrogate text can reach output: `_git_stderr`'s `said` in `_would_be` (`integrate.py:1030-1033`). It ends up only in stderr (backslashreplace) or in `json.dumps` (`flow.py:468`, ASCII-escaped), so it cannot raise on write.
- **Test imports.** The new test module (`template/tests/test_flow_continued_line_refresh_guard.py:49`) imports only modules. The private symbols it touches (`_refresh`, `_keep_merge`, `_integ_worktree`) already existed before this patch. `_shown` in the tests is a local helper. The (viii-b) auto-merge leg now spies `_keep_merge` with `wraps=` and asserts it ran for P (`:609-612`), so that leg can now fail, which iteration 10's version could not.

## Findings

- `template/src/pdca_harness/integrate.py:2612-2613` and `template/src/pdca_harness/integrate.py:2460-2461`: **reuse, P3.** The empty-tree fallback (`cut or _out(wt, "hash-object", "-t", "tree", "--stdin", stdin="", …)`) is now copied verbatim in `_lost_work` and `_undone_paths`. The "base first-parent chain since the cut" read is also duplicated: `_lost_work`'s `stops` at `:2601` versus `_undone_paths`' `skip` at `:2466` and the same read again at `:3186`. A small `_cut_old(wt, cut)` / `_base_chain(wt, base, since)` helper would leave one copy of each. This changes no behaviour, so it fits a follow-up.
- `template/src/pdca_harness/integrate.py:2541-2542`: **simplification, P3.** `_owners_first` re-reads `_published_ref(o)` for every owner, although `_owner_tips` (`:2493-2495`) has just read it and skipped the owners without one. Returning `pub` alongside the tip, or passing it in, would drop the second read of each `publish.json`. The result is the same either way.
- `template/src/pdca_harness/integrate.py:2752-2774` (`_blobs`): **efficiency, P3 note.** One `cat-file --batch` buffers every blob version the judgement needs. That covers both sides of the merge plus every parent and child version from each folded commit that touched a judged file. The read is bounded by the files the merge changed, as (xxi) requires. But a large binary that many folded commits touched is held in memory several times over, and each version is also split into lines by `_counted`. That is acceptable at today's scale. If it matters later, read the blobs per path, or skip `_counted` for blobs whose id is the same on both sides.
- `gate-logs/T3-suite.log:2106-2130, 5913-5937`: **observation, not a diff defect.** T3 is red with a single real failure, and that same failure shows up in both suites: `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (a `PATH` value mismatch). The root suite's `test_render_then_slice` (`:83-89`) fails because it runs that same driver suite in a rendered instance. The test checks the leaf environment and does not use `integrate.py`, so it looks environmental rather than caused by this patch. Each suite reports `failures=1` (`:2130`, `:5937`), so no refresh-guard test failed (the driver suite prints dots, not test names), and C4 is green.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm prior-art coverage for the changed test paths and the status of the cited superseded drafts — `brief.md:220–226` records the production/docs path search and names #952/#966, but the disposable target has one synthetic commit and no PR refs, so it cannot settle those gaps.
- [x] C5 Causal adequacy — Make fatal cut-point reads fail closed — a `cat-file -e` I/O failure on W’s existing cut point was treated as a refusal, so a refresh silently removed W’s fast-forwarded work (`template/src/pdca_harness/integrate.py:1428`, `template/src/pdca_harness/integrate.py:2146`, `review-cut-read.log:1`).
- [x] T3 Runtime — Confirm broader runtime evidence on a clean gate host — the frozen root and driver suites fail on the same Claude publisher `PATH` assertion, while the local suites’ only failure is the installed `bwrap` trust check, not the refresh (`gate-logs/T3-suite.log:2107`, `gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [x] T5 Judgment — Keep reads bounded even when a changed filename was historically a directory — with only file `d` changed by the refresh, 20→200 historical descendants drove captured diff output from 4,684→44,284 bytes, a case the current unrelated-path test misses (`template/src/pdca_harness/integrate.py:2676`, `template/src/pdca_harness/integrate.py:2737`, `template/tests/test_flow_continued_line_refresh_guard.py:1097`, `review-path-bound.log:1`).
- [x] Validation — fitness-to-purpose — Confirm that per-file counts are enough for continued lines — the guard can accept the loss of a line’s position or refuse an edit to the base’s own duplicate, and an unreadable fast-forward owner may not be protected (`docs/07-crosscutting.md:1235`).
- [x] **Part 2 trusts a stale `cut_from` after the bundle's branch is rebased. This brings back Re-plan 4 flaw 1 (a refusal that sticks, blamed on a bundle).** Code: `template/src/pdca_harness/integrate.py:2536-2540`, feeding `:2607`.
- [x] **`main` making a bundle-created file executable drops the refresh, and the drop repeats.** Code: `integrate.py:2640`.
- [x] **"Flaw 3 resolved" is overstated.** Re-plan 4 item 3 (brief "Re-plan 4") lists `fi` among the common closing lines the decision fixes. But `_COUNTED` (`integrate.py:2550`) counts any line holding a letter, so `fi`, `done`, `esac`, `end`, `else:`, `pass` and `return None` still count.
- [x] **(P3) The documented limits leave out the `back` false alarm.** `docs/07-crosscutting.md:1240-1242` and `_refresh`'s docstring (`integrate.py:2230-2231`) say only a base that "deletes or edits its own copy" drops the merge.
- [x] **The supersession the brief relies on is not in the tracker record.** Brief line 219 says the changes were "Recorded on the tracker, 2026-12-08: …#issuecomment-7525421304. This brief governs wherever it differs from the thread". Supersedes 2 (line 220) also leans on "The 2026-12-08 comment above". `notes.json` has only two comments: 2026-11-17 and 2026-12-04. The 2026-12-04 comment still says: "treat that decoding as already in place and drop it from scope rather than redoing it." So, on the record Plan was given, the thread's latest maintainer instruction contradicts the brief on module-wide Decoding. The thread also says nothing of the three Re-plan 4 weakenings: part 2 bounded at the owner's cut point, punctuation-only lines not counted, and (xx) position loss accepted as kept. Either the comment was never posted or the snapshot is stale. Check that the comment exists before Do, or post it. Otherwise sign-off cannot trace scope back to the tracker.
- [x] **The "no readable cut point → adds nothing, never raises" rule conflicts with the Default rule, and the code cannot tell the two cases apart.** Brief line 122: "any case `_member_cut_point` refuses, or a tip that cannot be read → the owner adds nothing here, and never raises." Brief line 192: "When it cannot read what it needs, it drops the refresh and warns with the failed-step cause. It never keeps a refresh on an unread or unjudged file." `_member_cut_point` raises the same `IntegrationError` for a deliberate refusal (`refuse()`, `integrate.py:1364-1368`) and for a real git failure. Its docstring says "A git failure raises" (`:1361`), and that comes through `_carries` → `_in_line`, which raises `IntegrationError(..., cause=cause)` on exit 128 (`:2453-2456`). If Do catches the refusal as "adds nothing", a git failure during the owner read will quietly drop that owner's part-2 commits. A fast-forwarded bundle's (xvii) lines then go unprotected and the refresh is kept on an unjudged file. That breaks the Default rule. The brief should say how to tell the two apart (for example, the `cause` attribute is set only by `_in_line`) and add a leg: a failing git read in the owner cut point → dropped with the failed-step cause.
- [x] **Module-wide Decoding is a second logical change that can be split off, and the thread asked for it to be dropped.** Scope **Decoding** (lines 137-146) changes `_git`, `_git_stderr`, `_out` and `_merge`'s conflict list. Those are shared by every fold's `_merge_published`, `_keep_merge`, `_take_in_base` and the trial merges (line 144 says so). This is the #952 change the 2026-12-04 comment scoped out, and it touches the same readers as #1037 (line 226). It has its own red legs, separate from the text-count rule: (vii-a), (vii-c), (vii-e) and (viii-b). It could land as its own bundle first, which would shrink the 30+-leg review surface of a bundle that has failed to converge over ten iterations. The human already declined a split on size (line 241), but that decision was about size, not about whether the change is one logical fix. Ask the human to confirm that keeping the decoding inside this bundle was a deliberate choice.
- [x] **The brief weakens the issue's Goal and Default rule, and does so only through accepted-loss legs.** The tracker body's Default rule: "when the harness cannot show a bundle's line survived the merge, it drops the refresh … it never keeps a refresh on a guess." The brief now keeps on purpose in three cases. (xx) a reverted bundle `import os` re-added elsewhere. (xix) any punctuation-only line, so a lost `}` or `)` closing a bundle's block is never protected, and a lost closer still breaks the code. The (xvii)/line 165 limit, where a bundle fast-forwarded with no readable cut point is "not protected". Each is pinned as green-by-design, so no gate will ever flag the loss. That is a fair trade only if the human signs off on these specific silent losses against #623's invariant. Today that sign-off exists only in the brief's own "Re-plan 4" section, not in the thread (see finding 1).
- [x] **Two parts of the success criterion give no gate anything to check.** (a) Line 4 cites a "29 KB" production-change budget and line 136 says "no read lists every path of a commit or of the cut diff (iteration-10 defect)". No leg checks the second, so a regression of that iteration-10 defect passes every gate. A leg could spy on `_out`/`subprocess.run` argv during a refresh over a large cut diff, or the brief could say plainly that this is reviewer-only. (b) Scope **Error reset** (line 146) says "any exception type … resets the line before it leaves `_refresh`". No leg injects a non-`IntegrationError` (for example the `LC_ALL=C` `UnicodeEncodeError` from iteration 10, line 244) and asserts the tip is back at `before`. Iteration 10 shipped exactly this defect, so it needs a red→green leg, not a prose requirement.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-08

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Sign-off follow-up (issue_894, C5): fatal `cat-file -e` read of an owner's cut point is treated as a refusal (`_carries`), so a fast-forwarded bundle goes unprotected on I/O failure — make it fail closed.
- Sign-off follow-up (issue_894, T5): refresh git reads grow with the history of a path that was once a directory (`:(literal)d` matches old `d/*`) — bound them and extend leg (xxi).
- Sign-off follow-up (issue_894, adversary): a bundle branch rebased after publish keeps a stale `cut_from`, so part 2 blames base commits on it — a refusal that sticks; bound part 2 by the line's cut or only count fast-forwarded owners (rule change, Plan).
- Sign-off follow-up (issue_894, adversary): `main` making a bundle-created file executable drops every refresh — count a creation's mode only when it is not 100644, or document it; the way-out text covers only lines.
- Sign-off follow-up (issue_894, adversary): `_COUNTED` still counts closing lines with letters (`fi`, `done`, `end`, `else:`, `pass`, `return None`) — false alarms that stick; revisit the "flaw 3 resolved" claim.
- Sign-off follow-up (issue_894, P3 docs): the documented limits (`docs/07-crosscutting.md:1240-1242`, `_refresh` docstring) omit the base *adding* a copy of a text a bundle removed — add "adds".
- Sign-off follow-up (gate host): T3 root + driver suites fail on `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`PATH` mismatch), unrelated to #894 — fix the test or the gate host env.

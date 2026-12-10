# Brief — issue 894 / stack-refresh-strict-line-level-work-guard

- **Slug:** stack-refresh-strict-line-level-work-guard
- **Kind:** bug (the guard of child-1's refresh). Re-plan 3 (2026-12-08), after iteration 9 was sent back to Plan because #893 was re-planned. See "Re-plan" below.
- **Defect:** child-1 (#893, re-planned 2026-12-08) refreshes a continued integration line. As the LAST merge of the carry's fold (after the bundle passes, before the push) it merges `base_ref` into the line, then judges that merge with the path-level #623 check `_undone_paths` (`template/src/pdca_harness/integrate.py:2267-2331` on `main` `29717f1`). That check counts a path as undone only when its whole content is back to how it was at the line's cut point (`_cut_point`, `:2195-2208`). Three failures follow:
  - **(a) Silent loss.** `main` merged bundle W's PR, reverted it, and also edited the same file elsewhere. Or an earlier kept refresh already put W's merge on the line, and the revert arrives later. The path differs from its cut-point content, so the refresh is kept. W's lines are gone from the tip and the run prints `carried issue_W`. That is the loss #623 exists to prevent.
  - **(b) A false refusal that sticks.** The cut point never moves past a kept refresh (#893 names this as a known limit and says "Sibling #894 owns this"). So every path `main` changed after the cut counts as the line's own. Once `main` reverts one of its own post-cut changes, every later refresh is dropped with #893's removal warning, naming a file no bundle touched. The line stops following the base until it is deleted by hand.
  - **(c) A crash on a non-UTF-8 file name.**
    - A file name on `main` that is not valid UTF-8 makes the refresh raise `UnicodeDecodeError`: from `_changed` (`:2211-2215`) through `_out` (`:2184-2192`, `text=True`); from `_git` (`:214-217`, `text=True` on output it throws away; `git merge` prints raw names in "Auto-merging …" / "CONFLICT … in …" even under default config); and from `_merge`'s conflict list (`:2371-2373`, no `-z`, `text=True`: raw bytes under `core.quotePath=false`).
    - `fold` catches only `IntegrationError`, so the run stops.
    - The tracker comment of 2026-12-04 says #952 fixed `_out`. #952 was child-1's round-5 draft, which the 2026-12-08 re-plan replaced. It is not on `main`, where `_out` and `_git` still decode strictly. So this is back in scope.
  - **(d) A lost file mode** (iteration-8 Codex finding, #975). A commit that only changes a file's mode adds and removes no line text. A base that merged W, took W's executable bit off and edited the file keeps the refresh, and nothing is said.
- **Goal (the rule to implement):** the refresh is kept iff, in every file the merge changed that folded work changed, three things hold:
  - each line text folded work added appears at least as many times after the merge as on the line before it;
  - each line text folded work removed appears no more times;
  - the mode folded work gave the file, which the line as found still has, survives.

  Also, no file that folded work changed may go back to its cut-point content. Changes the base made to its own lines, reverts included, are never a reason to drop the refresh. A bundle's line that the base deleted or edited always is, even when the base did it on purpose (refuse more often: the policy the parent #654's sign-off set on 2026-11-02).
- **Success criterion:** Every leg runs on `StackFoldGit` (real git, `gh` stubbed), on child-1's folded result. Each drives child-1's re-issue scenario through `flow._drive_and_act`, as `template/tests/test_flow_merged_prereq_on_line.py` drives it (`_run`, :147-175), with batch `[W, X, D]` unless the leg says otherwise. An earlier run left W's and X's heads on the line. The re-run drives D (`Depends on: W, X`) with the line still on origin, so the carry carries W and X, and the refresh runs. `origin/main` is the fixture's `base_ref`.
  - "**Dropped**" means all of:
    - stderr has exactly ONE line starting `integrate: refresh dropped — `. It names each lost file with W (or with `folded work` where the leg says so), and the ways out (Scope, **Warning**);
    - the tip D is built on still has every line W and X put on the line;
    - `carried issue_W, issue_X` is printed;
    - `origin/main`'s tip is NOT an ancestor of the line's tip.
  - "**Kept**" means: no `refresh dropped` line, and the tip D is built on has `origin/main`'s tip as an ancestor.

  The legs:
  - **(i) Revert plus an edit beside it.** W and X both changed `shared.txt` on the line (different lines). `main` merged W's PR with a merge commit, reverted it, then edited a line next to W's → dropped, naming W. The same with X's PR → dropped, naming X.
  - **(ii) Duplicate text in repeated context.** `rep.txt` is nine identical `alpha`/`beta` pairs. W inserts one more `alpha` inside pair 2; X changes pair 8's `beta` to `gamma`. `main` merges W (merge commit) and reverts it, nothing else → dropped. The file still has nine `alpha`s after the merge, so asking "is the text present" would pass; the count is ten before the merge and nine after.
  - **(ii-b) The round-7 history.** `dup.txt` on `main` is `b b b c b a a` (one per line). W inserts a second `c` after the first; X changes the last `a` to `z`. W's PR stays OPEN, and `main` gets W's change as a cherry-pick. Re-run 1 → kept. `main` then reverts the cherry-pick and adds a `b` at the top. Re-run 2 → dropped; the tip D is built on is `b b b c c b a z`. (The merge result would be `b b b b c b a z`: `c` counts 2 before it and 1 after.)
  - **(iii) The base's own revert.** `main` changes `x.txt` (no bundle touched it) → re-run 1 kept. `main` reverts that change → re-run 2 kept too, with no warning.
  - **(iv) A deliberate base edit of a bundle's line.** `main` merged W, then changed the text of W's line → dropped, with the ways out. A second re-run with nothing changed → dropped again with the same warning (stable, never silent).
  - **(v) A base edit beside a bundle's lines.** `main` edits another line (a text no bundle added) of a file W changed, and W's lines are intact → kept.
  - **(vi) Squash-merged W, reverted after a kept refresh.** `main` squash-merged W's PR → re-run 1 kept. `main` reverts the squash and edits a line beside W's → re-run 2 dropped, naming W. No `SQUASH_STEP` text and no `gh pr view` call is needed for this.
  - **(vii) Non-UTF-8 and odd file names.** Every name below is committed as raw bytes with `git hash-object`/`update-index`, never through an encoding that repairs it.
    - **(vii-a)** `caf\xe9.txt` on `main` → re-run 1 does not raise and is kept. `main` then edits it → re-run 2 does not raise and is kept.
    - **No bundle merge runs on these re-runs.** W's and X's branches do not move between runs in (vii-a), (vii-c) or any (vii) leg. So every carried bundle pass returns at `_in_line` (`_merge_published`, `integrate.py:1746-1747` on `main`) before `_merge` / `_keep_merge`, and D is the last wave, so nothing is folded after it. The strict `_changed` read in `_keep_merge` (out of scope) is therefore never reached in these legs. Assert this: patch `integrate._keep_merge` with a spy that fails the test if called. If child-1's folded fold does reach `_keep_merge` here, STOP and say so in build-notes. Do not make `_changed` byte-safe to get past it.
    - **(vii-b)** `n\xff.txt` holds `base1`, on `main` before the cut. W appends `w1`. `main` merged W, reverted it, and changed `base1` to `base2` → dropped. The warning names W and that file (a replacement character in the printed name is fine).
    - **(vii-c)** `core.quotePath=false` in the fold's checkout, and `main` adds `caf\xe9.txt` → kept, no raise (Codex's #966 repro).
    - **(vii-d)** W and `main` change the same line of `caf\xe9.txt`, with `core.quotePath=false` → one `refresh dropped` line with #893's conflict cause; the line as found is kept.
    - **(vii-e)** Git defaults. W and `main` change different lines of `n\xff.txt` (git auto-merges them) → kept, and the merged content has both changes.
    - **(vii-f)** A file named `shared\nfile.txt` (a newline in the name) is in (i)'s position → dropped, and the warning is still ONE physical stderr line. The newline in the printed name is escaped, and the owner and the ways out are on that same line.
  - **(viii) Unchanged elsewhere.** `_take_in_base` (`:2100-2144`) and a wave fold's `_keep_merge` (`:1768-1797`) still judge by `_undone_paths` with today's wording. One test each pins that a reverted merged PR is still refused, with byte-identical text for an ASCII name. So the new rule does not widen to in-run folds (the parent's round-3 T5 objection, upheld at sign-off).
  - **(viii-b) The byte-safe `_git` / `_merge` in a wave fold.** This pins the module-wide half of Scope **Decoding**. It is an in-run wave fold (`integrate.fold` with no refresh; `StackFoldGit`, as `test_integrate_stack_bases.py` drives its folds), with `n\xff.txt` on the base.
    - **Auto-merge.** Bundle P and the line change different lines of the file → P merges onto the line, and its content has both changes. Today `git merge` prints `Auto-merging n\xff.txt` raw even under default config (checked 2026-12-08), so `_git` raises `UnicodeDecodeError`.
    - **Conflict.** Bundle P and the line change the same line → P is skipped with today's `_Conflict` text ("does not merge cleanly … (conflicts in …)"), naming the file. The name is the original bytes, shown with a replacement character; it is not C-quoted. No `UnicodeDecodeError`.
    - For an ASCII name, the conflict text stays byte-identical to today's.
  - **(ix) A bundle whose work is a removal.** W deleted a line of `del.txt` and deleted `gone.txt`. `main` merged W (merge commit) and reverted it → dropped, naming both files and W.
  - **(ix-b) A reverted removal beside another base edit.** W deleted the line `old` from `del2.txt`. `main` merged W, reverted it, and edited another line of `del2.txt` → dropped (the text `old` comes back).
  - **(x) A rewritten branch.** `main` merged W's PR at head `h1`. W's branch is then force-pushed to `h2`, which holds no commit of `h1`, while the PR stays recorded merged at `h1`. `main` reverts W and edits beside it → dropped. The warning says `folded work` and does not name W; W's line is kept.
    - The test first asserts that W's branch resolves to `h2` in the fold's checkout. If it does not, fix the fixture, not this assertion.
    - `h2` is not on the line, so W's own commits cannot be found for it, and the topology walk alone protects `h1`.
  - **(xi) An owner with no record.** W's `publish.json` is gone and the `gh` stub fails for W. `main` merged and reverted W, plus an edit beside → dropped, the warning says `folded work`, and W's line is kept.
  - **(xii) Whitespace-only lines are not counted.** W added a paragraph with blank lines to `doc.md`. `main` deletes a blank line elsewhere in `doc.md`, and W's non-blank lines are intact → kept.
  - **(xiii) The accepted false alarm is deliberate.** W added a line `return None` to `f.py`, which already held one `return None` from the base. `main` deletes its own `return None` (not W's) → dropped. This pins the documented cost; it is not a bug.
  - **(xiv) The recovery step works.** After (i)'s refusal, `main` reverts its revert (putting W's lines back) → the next re-run is kept.
  - **(xv) A submodule pointer.** W moved gitlink `sub` from `A` to `B` (`git update-index --cacheinfo 160000,…`). `main` merged W, then moved `sub` to `C` → dropped with the removal warning naming `sub` and W, never with the failed-git-step cause.
  - **(xvi) File modes.**
    - **(xvi-a)** W makes `run.sh` executable (a mode-only commit). `main` merges W, takes the bit off and adds a line → dropped, naming `run.sh` and W; the tip keeps `100755`.
    - **(xvi-b)** W creates `new.sh` as executable. `main` merges W, takes the bit off and adds a line → dropped.
    - **(xvi-c)** W only edits `run.sh`, and `main` makes it executable → kept.
  - **(xvii) Fast-forwarded W (#893's (iii-b) case, made harder).** Set up as #893's leg (iii-b): `main` is FAST-FORWARDED to W's own commit (from the `human` clone, push `origin/fix/W`'s tip to `main`). Then `_revert_on_main(<that commit>)`, and `main` also edits another line of the same file → dropped, naming W (the file is not back to its cut-point content, so only this bundle's rule can catch it). W's line is on the tip D is built on. #893's own (iii-b) test, with no edit beside, still passes unchanged.

  #893's test module (`template/tests/test_flow_continued_line_refresh.py`) passes on the patched tree. Any of its cases this change inverts is changed in this patch and listed in build-notes; #893's brief told its Do not to pin the over-refusal limits this child removes.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Repro instruction:** On child-1's folded result (the wave-0 fold of #893's re-planned build; it does not exist yet, and Do reads it as `$PDCA_VERIFY_BASE`):
  - leg (i): kept, no warning, `git show <tip>:shared.txt` lacks W's line, and stderr says `carried issue_W, issue_X`;
  - leg (iii): re-run 2 prints `integrate: refresh dropped — …` naming `x.txt` with `folded work`, and the tip lacks `origin/main`;
  - leg (ii-b): kept, and the tip is `b b b b c b a z`;
  - leg (vii-a): `UnicodeDecodeError` escapes `_drive_and_act`.
- **Falsifiability:** RED offline on `StackFoldGit` (`template/tests/test_integrate_stack_bases.py:126`), against child-1's folded result.
  - **Base.** This bundle is in the wave after #893, so the driver exports `$PDCA_VERIFY_BASE` (the wave's integration branch) and the verify script resets to it (pdca-pdca `engine/scripts/run-verify.sh:31-53`). The C4 red leg reverts the production hunks, keeps both test files, and requires red then green; iteration 9's C4 log shows this working for this test path.
  - **Red today, refresh kept:** (i), (ii), (ii-b), (iv), (vi), (vii-b), (ix-b), (x), (xi), (xiii), (xv), (xvi-a), (xvi-b), (xvii). The file differs from its cut-point content, or only its mode changed.
  - **Red today, other causes:** (xiv), because its first refusal never comes; (iii), because the false warning prints (#893 judges the refresh with `_undone_paths` unchanged, and its brief lists this over-refusal as a known limit it hands to #894); (vii-a), (vii-c), (vii-e) and (viii-b), because they raise `UnicodeDecodeError` (assert the run returns; an error is a red all the same); (vii-d), because it raises or names a quoted path; (vii-f), because the refresh is kept.
  - **Re-check against the real #893 before writing production code.** #893 is still PLANNED, so every "red today" claim above was derived from #893's brief, not from its code.
    - Once `$PDCA_VERIFY_BASE` holds #893's fold, write the test file first and run it against that base unpatched. Record each leg's actual result in build-notes.
    - A leg listed red that is green, or red for a different cause (for example #893 words or suppresses the (iii) warning differently), is reported there with the actual cause. Keep its assertion: the criterion is the behaviour after the fix, not the cause of the red. Never loosen an assertion to make the table hold.
    - If more than the (iii) wording differs (the refresh is not the fold's last merge, or it is not judged with `_undone_paths`), STOP and send the bundle back to Plan.
  - **Green today, pinning no change:** (v), (viii), (ix), (xii), (xvi-c).
  - Every red is an assertion failure or the decode error, never an import failure.
  - **Stale line.** `origin/pdca-integration/main-r779a4b382b38` still holds the superseded #893 round-5 fold (`8268424`), this bundle's iteration-8 fold (`3db1eca`) and 921/922, all on old `main` `43b112c`. Iteration 9's C4 failed on it ("patch did not apply").
    - This bundle's leftover `stack-base` / `stack-base-tip` markers still name that line at `8268424`. That is the tree the plan review saw.
    - The wave driver re-stamps them before Do (`flow._point_at_integration`, pdca-pdca `src/pdca_harness/flow.py:770-790`). It points them at this run's line (a batch of 893 + 894 gets `…-r081297d086a9`), or clears them when this target is not integrated.
    - **Precondition, checked by Do before it edits anything.** The base Do is given (`$PDCA_VERIFY_BASE` if set, else the worktree's base) must have no `def _refresh_line`, no `def _lost_work` and no `issue_894` fold commit, and must contain #893's re-planned refresh. Check with `git grep` / `git log --grep=issue_894`. If any check fails, STOP: build nothing and say so in build-notes. Then delete the stale line on origin (a human step). Never weaken the gate.
- **Invariant to restore:** The integration line never loses a line, or a file mode, that work folded onto it put there, through a merge the harness makes on the bundles' behalf (#623; `_take_in_base`'s docstring, `integrate.py:2107-2111`). Where the harness cannot tell a lost bundle line from the base changing its own copy of the same text, it keeps the line as found and says so, with the way out (refuse more often). The base's own changes are never protected. No file name stops the judgement (a read of git output never decodes strictly).
- **Scope (one logical fix) / out of scope:** How child-1's refresh step decides whether to keep its merge, in `template/src/pdca_harness/integrate.py`: its warning, the byte-safety of the reads it makes, child-1's docs paragraph, and the tests.
  - **Folded work** is made of two parts:
    1. **Topology.** Every commit reachable from a non-first parent of a commit on the line's first-parent chain since the cut, walking parents until it reaches a commit on the line's first-parent chain or on `base_ref`'s first-parent chain since the cut. This is the walk, `since` bound and stop set `_own_commits` already uses (`:2218-2236`), with `since` and the skip set built as in `_undone_paths` (`:2291-2300`). It needs no publish record and no host read. A squash commit, a cherry-pick, and the base side of an "Update branch" merge are the base's.
    2. **Owners' own first-parent commits** (chosen 2026-12-08, option A). For each owner the fold knows (`owners`, `fold`, `:652-659`) whose tip can be read as `_undone_paths` reads it (`:2304-2312`: the published branch tip in the checkout, else the merged head), and whose tip is an ancestor of the line tip as found: the commits on that tip's first-parent chain since the cut, minus the line's first-parent chain.

       This covers a bundle `main` was fast-forwarded to (xvii), whose commits sit on the base's first-parent chain. The base side of an "Update branch" merge is not on the bundle's first-parent chain, so it stays the base's. A tip that cannot be read adds nothing.
  - **What folded work added and removed, per file.** For each folded-work commit that changed the file, compare how many times each line text appears in the commit's version with how many times it appears in its parent's. Line position is never used.
    - Texts whose count rose were added; texts whose count fell were removed.
    - For a merge commit, a text counts only if it rose (or fell) against EVERY parent.
    - Empty and whitespace-only lines are never counted. A missing file has no lines. A gitlink counts as a one-line file whose line is its commit id. A binary file is counted by byte lines.
    - The mode a commit gives a file is its work too: when the commit creates the file, or when the file's mode differs from every parent's (an executable bit, a symlink, a submodule).
  - **The rule.** Judge each file the merge changed (line tip as found → merge result) that a folded-work commit changed. Drop the refresh if any of these hold:
    - a text folded work added appears fewer times after the merge than before it;
    - a text folded work removed appears more times;
    - the line as found has a mode folded work gave the file, and the merge result does not;
    - the file is back to its cut-point content (today's `undone` test, now only for files folded work changed: that is what fixes (b)).

    Files only the base changed are never judged. When the merge changed no file folded work changed, the refresh is kept with no further reads. The git reads stay bounded by the files the merge changed, not by one subprocess per folded commit (the iteration-9 code review's P3).
  - **Decoding.**
    - The judgement reads file names and contents as bytes (`-z` where git offers it; the repo's own rule, `AGENTS.md:92`), so no byte raises, and a name handed back to git is the original bytes.
    - The refresh's `_merge` call (iteration-9 carry-forward: Codex #966) must not decode git output strictly. `_git` decodes output it throws away (`:214-217`), and `_merge`'s conflict list (`:2371-2373`) is read without `-z`; neither may raise, under default config or `core.quotePath=false`.
    - Both are shared by `_take_in_base`, `_keep_merge`, the bundle merges of every fold (`_merge_published`) and the trial merges. For them this removes a crash and nothing else. For a non-ASCII conflict name, the C-quoted form becomes the name itself (accepted at the iteration-9 review). ASCII wording stays byte-identical ((viii)). The non-UTF-8 wave-fold path is pinned by (viii-b).
    - Make `_git` byte-safe by not decoding output it discards (for example, drop `text=True`). Do not change its signature or what it returns.
    - `_out`, `_changed`, `_undone_paths` and `_own_removals` are NOT changed ((viii)).
  - **Warning.** Keep child-1's single line and its cause wording (#893 Scope, **Warning**: prefix `integrate: refresh dropped — `, printed only after a successful push).
    - For the removal cause, each file is named with the bundle(s) whose folded work it held: named as `_undone_paths` / `_removed` name owners (`:2147-2157`, `:2314-2330`). An owner whose first-parent commits (folded work, part 2) include a commit whose work is lost is named too (xvii). Otherwise the file says `folded work`.
    - A file is reported for each kind of loss it has: lines gone or changed, removed lines coming back, its mode, back to its cut content. Two kinds in one file means two clauses, not one.
    - Keep #893's removal step verbatim, and add the way out of the accepted false alarm: "if {base_ref} only removed or changed its own copy of the same text, no bundle's line is gone: delete {line} on origin once this run ends, then re-run, and the re-run starts the line from {base_ref}". This is conditional advice. It must not contain "loses no", "no bundle's work" or "came onto the line from", the phrases #893's (iii-b) forbids.
    - Every printed file name escapes control characters (vii-f) and shows non-UTF-8 bytes as a replacement character.
    - A failed git read keeps child-1's failed-step cause. `IntegrationTreeError` and `_LineBroken` still stop the fold (child-1).
  - **Docs** (`docs/07-crosscutting.md`, the refresh paragraphs child-1 writes, rewriting today's `:1157-1171`):
    - State this rule in place of the path-level removal check.
    - Drop child-1's "known limits" this fixes: a revert missed when the base also edits that file (#673's per-path limit, for the refresh only); the cut point never moving past a kept refresh, so a base reverting its own post-cut change drops every later refresh; a non-UTF-8 name raising in the refresh.
    - Keep that `_take_in_base` and `_keep_merge` still read through `_changed` strictly, so a non-UTF-8 name on a refreshed line can still stop a later bundle merge in the fold's removed-work check.
    - State the new limits:
      - a base that deletes or edits its own copy of a text a bundle also added drops the refresh (with the way out);
      - whitespace-only lines are not protected;
      - a bundle line moved within its file counts as kept;
      - a moved file is judged as a removal (no rename detection);
      - a bundle fast-forwarded into the base whose published branch and merged head both cannot be read is the base's, and is not protected;
      - a bundle cut from a newer base than the line counts the base commits on its first-parent chain as its own (a false alarm when the base later reverts them).
  - **Out of scope:**
    - `_take_in_base`, `_keep_merge`, the wave folds and `_undone_paths` itself keep the path-level check (viii);
    - any `SQUASH_STEP` refusal in the refresh (decided 2026-11-17);
    - a bundle `main` merged and reverted that was never on the line (child-1's documented limit);
    - rename detection;
    - any change to where the refresh runs, its conflict / failed-step causes, the push, the re-gate text, the hold texts, the dry-run plan or the carry (child-1);
    - the `-z` quoting of warning names elsewhere (#1037);
    - `git blame` (do not use it: see Re-plan).
- **Cases:** Inputs: who made a line (folded work by topology, an owner's first-parent commit, or the base), what the merge does to its text count or mode, how the bundle reached the base, and what can be read.
  1. **A text folded work added.** Count lower after the merge → dropped (i, ii, ii-b, iv, vi, vii-b, x, xi, xv, xvii). Count unchanged → kept (v), even if the base moved the line within the file (documented).
  2. **A text folded work removed.** Count higher after the merge → dropped (ix, ix-b).
  3. **Back to cut content.** A file folded work changed is back to its cut-point content → dropped (ix: covers an emptied or deleted file with no countable lines).
  4. **The base's own text.** A text only the base added, changed or reverted → never judged (iii). The base lowering the count of its OWN copy of a folded-work text → dropped (xiii, the accepted false alarm).
  5. **Whitespace.** Whitespace-only lines → never counted (xii).
  6. **How the bundle reached the base, then reverted:**
     - merged with a merge commit, squash-merged, rebase-merged or cherry-picked → its commits on the line are folded work by topology, so the revert lowers the count → dropped (i, vi, ii-b);
     - fast-forwarded → folded work through its owner's first-parent commits → dropped (xvii);
     - fast-forwarded, with that owner's tip unreadable → the base's, not protected (documented limit).
  7. **No record or a rewritten branch.** No publish record, no readable merged head, or a rewritten branch → still folded work by topology. The warning names the bundle when it can, else `folded work` (x, xi). An owner tip that is readable but not on the line adds nothing (x).
  8. **Modes.** A mode folded work gave, which the line as found has, missing after the merge → dropped (xvi-a, xvi-b). A mode only the base changed on a file a bundle edited → kept (xvi-c).
  9. **File names.** A non-UTF-8 name, a name with a control character, or `core.quotePath=false` → never raises in the refresh (vii), nor in a fold's bundle merge (viii-b). A later `_keep_merge` on the refreshed line still reads strictly (documented limit). The (vii) re-runs never reach it.
  10. **A git read fails** → dropped with child-1's failed-step cause. `IntegrationTreeError` / `_LineBroken` → the fold stops (child-1).
  11. **Nothing to judge.** The merge changed no file folded work changed → kept, with no further reads.
  12. **A bundle merged in this same fold** (child-1's (iv)) is on the line's first-parent chain before the refresh, so it is folded work like any other.

  **Default rule:** when the harness cannot show that every text folded work added or removed kept its count, and every mode folded work gave survived, it drops the refresh and warns with the ways out. It never keeps a refresh on a guess.
- **External dependencies:** none
- **Test file:** `template/tests/test_flow_continued_line_refresh_guard.py` (new), one test per leg above.
  - Import only modules (`from pdca_harness import cli, flow, integrate, publish, state`), never a symbol this change adds.
  - Load `StackFoldGit` by path, as `template/tests/test_flow_merged_prereq_on_line.py:46-49` does. Helpers: `_push_from_human` :178, `_merge_pr` :192, `_ancestor` :217, `_show` :220, `_revert_on_main` :463 in `test_integrate_stack_bases.py`. You MAY load child-1's module `template/tests/test_flow_continued_line_refresh.py` by path too, for its run helpers.
  - The previous attempt's test file (pdca-pdca `results/issue_894/test_flow_continued_line_refresh_guard.py`, and `iteration-v9/patch.diff`) MAY be mined for fixture histories. Its run helpers target #893's superseded two-attempt design: rewrite them against child-1's new code, and drop any assertion about a two-attempt fold or the removed base-only wording.
- **Citations expected:** Do cites path:line on the folded base (child-1's lines included) for every change. Below, `main` `29717f1` lines; re-pin each on the folded tree.
  - **Child-1's refresh step:** in `integrate.fold`, between the all-skipped `continue` (`:776-777` on `main`) and the push (`:783-792`); cite it from the folded tree, along with its warning and causes.
  - **Folded-work walk:** `_own_commits` (`:2218-2236`); in `_undone_paths`, `since` / the skip set (`:2291-2300`) and the owner-tip read (`:2304-2312`), mirrored for part 2 of folded work.
  - **Owners and naming:** `fold`'s `owners` (`:652-659`); `_published_ref` (`:245`); `merged.merged_head` (`merged.py:163`); `_removed` (`:2147-2157`).
  - **Decoding:** the strict readers `_out` (`:2184-2192`) and `_changed` (`:2211-2215`), which stay as they are; `_git` (`:214-217`) and `_merge` (`:2357-2375`), made byte-safe.
  - **Other helpers:** `_cut_point` (`:2195-2208`); `_reset_line` (`:2333-2340`).
  - **Unchanged peers:** `_take_in_base` (`:2100-2144`) and `_keep_merge` (`:1768-1797`).
- **Prior-art check (triage cycles):** by path, 2026-12-08.
  - **Merged history:** `git -C ../pdca-harness log --oneline origin/main -- template/src/pdca_harness/integrate.py docs/07-crosscutting.md` up to `29717f1` (#646 carry, #655 hold, #653, #912, #926, #844). None judges a merge by line text.
  - **Open PRs touching these paths:**
    - #952 (child-1 round 5, superseded by #893's re-plan);
    - #966 (this issue's iteration-8 draft, built on #952: superseded, rebuild from the folded base);
    - #975 and #983 (#922/#923 merge-mode remark rounds: `docs/07-crosscutting.md` only, textual).
  - **Earlier attempts:** this bundle's rounds 1–7 (`git blame` counts, did not converge) and rounds 8–9 (text counts on #952's base; rejected for the Codex findings, then for the base). The parent's rounds 2–3 tried path/hunk heuristics (`_hunk_undone`, `_reverted_on_base`, `_landed`). Do not re-use blame or those heuristics. The text-count rule plus the mode and byte-safety fixes of rounds 8–9 IS this design, re-based.
- **Supersedes:**
  1. The tracker body of #894, Goal ("attributed by `git blame`") and its out-of-scope note on fast-forwards. Replaced by the text-count rule (comment of 2026-11-17) and option A for fast-forwards (this Plan session, 2026-12-08). The human posts a tracker comment saying so at Plan sign-off, before Do. Until it is posted, this brief governs wherever it differs from the thread.
  2. The tracker comment of 2026-12-04 ("treat that decoding as already in place"). False now that #952 is superseded. The same Plan-sign-off comment says the decoding is back in this bundle's scope.
  3. The previous brief's out-of-scope "a PR fast-forwarded into the base by hand … not protected". Now protected through the owners' first-parent commits, except when the owner's tip is unreadable.
  4. Child-1's known-limits sentences on the refresh (#893 brief, **Known limits**: the #673 per-path miss, the cut point never moving, the non-UTF-8 raise). Rewritten as in Scope **Docs**.
  5. `integrate.py`'s `_undone_paths` docstring "accepted limit (#673)" (`:2288-2290`) stays true for `_take_in_base` / `_keep_merge` and is not edited.
- **Depends on:** 893
- **Conflicts with:** 740
- **Ordering note:** child-2 of the #654 split. It builds on #893's folded result: it replaces #893's refresh judgement and rewrites #893's docs paragraph, so it is in the wave after it. #740 (planned) rewrites `integrate.py` docstrings and `docs/07-crosscutting.md`, so it goes in a different wave. #921, #922 and #923 are complete (PRs #967, #975, #983) and share only `docs/07-crosscutting.md` in other paragraphs: a textual conflict at merge, not a scheduling one. #844 is merged.
- **Surfaces:** data
- **Difficulty:** high
  - Why: the change reaches module-wide `_git` / `_merge` (every fold's merges), the refresh judgement, #893's tests and the docs. Nine iterations have not converged. Set the iteration budget knowingly (plan review, 2026-12-08).
- **Disposition hint:** likely-fix

## Re-plan (2026-12-08)

Iteration 9 was sent back to Plan: "blocked by 893 re-plan/split; rebuild was on 893's superseded base (patch does not apply); keep the two Codex fixes (non-UTF-8 `_merge`, mode change in `_lost_work`) in the re-plan".

#893 now merges the base LAST in the fold, with no two-attempt machinery, and judges it with `_undone_paths`. Its new leg (iii-b) protects a bundle `main` was fast-forwarded to. This bundle's 2026-11-17 rule (folded work = the topology walk only) treats such a commit as the base's, and would silently lose it. The human chose option A on 2026-12-08: also count each owner's own first-parent commits, read as `_undone_paths` reads owner tips. Rejected alternatives:
- B: classify refresh merges by message (no precedent in `integrate.py`);
- C: drop the protection and invert #893's (iii-b).

Kept from 2026-11-17: text counts per file, never `git blame` or line position; whitespace-only lines are not counted; removals are counted the same way; no `SQUASH_STEP` refusal; no split. Kept from iterations 8–9: mode changes and byte-safe `_merge` / `_git`. From the iteration-9 review: a one-line warning for names with control characters, a clause per kind of loss, and bounded reads.

Start from the folded base, not from `iteration-v9/patch.diff`. That patch is built on #952's superseded refresh (`_refresh_line`, the two-attempt fold), which the new #893 does not have.

Plan-review response (2026-12-08, plan-reviewer findings 1–6):
1. **Stale tree.** The reviewer read the leftover `stack-base` marker (`8268424`). The driver re-stamps that marker before Do, so Do does not get this tree, but the brief now makes the right base a checked precondition for Do (Falsifiability, **Stale line**).
2. **#893 unbuilt.** Added a "re-check against the real #893" step before production code, with a STOP if #893's design differs. The (iii) claim now cites #893's own known limit.
3. **`_keep_merge` on re-run 2.** It is unreachable: carried heads return at `_in_line` (`integrate.py:1746-1747`). This is now asserted with a spy, and Do STOPs if the spy fires.
4. **Module-wide `_git` / `_merge`.** Added leg (viii-b), a non-UTF-8 auto-merge and conflict in a wave fold, red today. It was checked against real git.
5. **Size.** `Difficulty` is raised to `high`.
6. **Thread.** The superseding tracker comment moves to Plan sign-off, before Do. The human posts it.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Iteration 10 — carry-forward (from the previous attempt)
- Sign-off rationale: Resolve group B at Plan: these are design flaws in the brief's text-count rule, and a rebuild cannot fix them. - Sticky false refusal: owner part 2 (first-parent commits since the line's cut) counts base commits between the line's cut and the owner's fork point as the bundle's work. Any later base EDIT (not only a revert) of those lines drops every re-run and blames the bundle (integrate.py `_owners_work` `first`, `folded.update(*first.values())`). The docs understate it as "reverting". Candidate: bound part 2 at the owner's publish.json `cut_from`. - Silent loss: the base reverts a bundle's line and adds the same text elsewhere in the file, so the per-file count is unchanged and the refresh is kept while the run says carried. This breaks the default rule "never keep on a guess". Decide: change the rule, or at least document it as a limit. - False alarm on common closing lines: a bundle that removed a block (`}`, `end`, `fi`) makes any later base block in that file trip "lines taken out would come back", and it repeats until the line is deleted. The way-out text does not cover it and it is not documented. Decide the rule, or accept it and document it with its own way out. - Validation: settle whether the duplicate-text refusals and the unreadable-owner limit are acceptable, once these are resolved. Carry into the next Do as well (implementation defects found this round): the LC_ALL=C UnicodeEncodeError in the "cut" naming rev-list (`path.decode` passed as argv; not an IntegrationError, so no `_reset_line`, which leaves the merge checked out); the mode clause missing when the merge deletes the file; git reads not bounded to the files the merge changed (`_edits` and the from_cut diff read every path); `_conflict_name` not escaping control characters in non-ASCII names; `_owners_work` duplicating `_undone_paths`' owner-tip read; the (viii-b) wave-fold non-UTF-8 auto-merge still crashing in `_keep_merge` (the test passes either way).
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Resolve group B at Plan: these are design flaws in the brief's text-count rule, and a rebuild cannot fix them.
  - Sticky false refusal: owner part 2 (first-parent commits since the line's cut) counts base commits between the line's cut and the owner's fork point as the bundle's work. Any later base EDIT (not only a revert) of those lines drops every re-run and blames the bundle (integrate.py `_owners_work` `first`, `folded.update(*first.values())`). The docs understate it as "reverting". Candidate: bound part 2 at the owner's publish.json `cut_from`.
  - Silent loss: the base reverts a bundle's line and adds the same text elsewhere in the file, so the per-file count is unchanged and the refresh is kept while the run says carried. This breaks the default rule "never keep on a guess". Decide: change the rule, or at least document it as a limit.
  - False alarm on common closing lines: a bundle that removed a block (`}`, `end`, `fi`) makes any later base block in that file trip "lines taken out would come back", and it repeats until the line is deleted. The way-out text does not cover it and it is not documented. Decide the rule, or accept it and document it with its own way out.
  - Validation: settle whether the duplicate-text refusals and the unreadable-owner limit are acceptable, once these are resolved.
  Carry into the next Do as well (implementation defects found this round): the LC_ALL=C UnicodeEncodeError in the "cut" naming rev-list (`path.decode` passed as argv; not an IntegrationError, so no `_reset_line`, which leaves the merge checked out); the mode clause missing when the merge deletes the file; git reads not bounded to the files the merge changed (`_edits` and the from_cut diff read every path); `_conflict_name` not escaping control characters in non-ASCII names; `_owners_work` duplicating `_undone_paths`' owner-tip read; the (viii-b) wave-fold non-UTF-8 auto-merge still crashing in `_keep_merge` (the test passes either way).
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v10/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

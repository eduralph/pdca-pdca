# Brief — issue 894 / stack-refresh-strict-line-level-work-guard

- **Slug:** stack-refresh-strict-line-level-work-guard
- **Kind:** bug (the guard of child-1's refresh). Re-plan 4 (2026-12-08), after iteration 10 was sent back to Plan for design flaws in the text-count rule. See "Re-plan 4" below. The human chose not to split (production change about 29 KB, under the 150K threshold the human set).
- **Defect:** child-1 (#893, accepted, folded at `2338783` on `origin/pdca-integration/main-r081297d086a9`) refreshes a continued integration line. As the LAST merge of the carry's fold it merges `base_ref` into the line (`integrate.fold`, `template/src/pdca_harness/integrate.py:799-803` on `2338783`), then judges that merge in `_refresh` (`:2177-2246`) with the path-level #623 check `_undone_paths` (`:2369-2432`). That check counts a path as undone only when its whole content is back to how it was at the line's cut point (`_cut_point`, `:2297-2310`). Four failures follow:
  - **(a) Silent loss.** `main` merged bundle W's PR, reverted it, and also edited the same file elsewhere. Or an earlier kept refresh already put W's merge on the line, and the revert arrives later. The path differs from its cut-point content, so the refresh is kept. W's lines are gone from the tip and the run prints `carried issue_W`. That is the loss #623 exists to prevent.
  - **(b) A false refusal that sticks.** The cut point never moves past a kept refresh (`_refresh`'s docstring, `:2196-2200`, names this "#894"). So every path `main` changed after the cut counts as the line's own. Once `main` reverts one of its own post-cut changes, every later refresh is dropped, naming a file no bundle touched. The line stops following the base until it is deleted by hand.
  - **(c) A crash on a non-UTF-8 file name, in every fold.**
    - `_git` (`:216-219`) and `_git_stderr` (`:222-227`) decode output with `text=True`. `git merge` prints raw names in "Auto-merging …" / "CONFLICT … in …" even under default config.
    - `_merge`'s conflict list (`:2473-2475`) is read without `-z` and with `text=True`, so under `core.quotePath=false` it gets raw bytes.
    - `_out` (`:2286-2294`, `text=True`) is behind `_changed` (`:2313-2317`), `_cut_point` and every `_undone_paths` read. So after any clean merge, `_keep_merge` (`:1798-1827`) and `_take_in_base` raise when a changed path is not UTF-8.
    - `fold` catches only `IntegrationError`, so the run stops with `UnicodeDecodeError`.
    - The tracker comment of 2026-12-04 says #952 fixed `_out`. #952 was #893's superseded round-5 draft and is not on `main` or on the folded base. So the decoding is in this bundle's scope.
  - **(d) A lost file mode.** A commit that only changes a file's mode adds and removes no line text. A base that merged W, took W's executable bit off and edited the file keeps the refresh, and nothing is said.
- **Goal (the rule to implement):** the refresh is kept iff, in every file the merge changed that folded work changed, four things hold:
  - each **counted** line text folded work added appears at least as many times after the merge as on the line before it;
  - each counted line text folded work removed appears no more times;
  - the mode folded work gave the file, which the line as found still has, survives;
  - the file is not back to its cut-point content.

  A **counted** line has at least one letter or digit: blank lines, whitespace-only lines, and lines of only punctuation (`}`, `)`, `]);`, `"""`) are never counted. Changes the base made to its own lines, reverts included, are never a reason to drop the refresh. A counted text of a bundle's that the base deleted or edited always is, even when the base did it on purpose (refuse more often: the policy the parent #654's sign-off set on 2026-11-02).

  **What the rule guarantees**, stated in the docs as written here: per file, how many times each counted text folded work added or removed appears. It does not guarantee where a line sits. A bundle line that the base moved within its file, or deleted while another copy of the same text exists or is added in that file, counts as kept.
- **Success criterion:** Every leg runs on `StackFoldGit` (real git, `gh` stubbed), on #893's folded result. Unless the leg says otherwise, each one drives #893's re-issue scenario through `flow._drive_and_act`, as `template/tests/test_flow_continued_line_refresh.py` drives it (`_run`, :167-200 on `2338783`), with batch `[W, X, D]`. An earlier run left W's and X's heads on the line. The re-run drives D (`Depends on: W, X`) with the line still on origin, so the carry carries W and X, and the refresh runs. `origin/main` is the fixture's `base_ref`.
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
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Repro instruction:** On #893's folded result (`origin/pdca-integration/main-r081297d086a9` at `2338783`, which Do reads as `$PDCA_VERIFY_BASE`), with iteration 10's test file as a guide:
  - leg (i): kept, no warning, `git show <tip>:shared.txt` lacks W's line, and stderr says `carried issue_W, issue_X`;
  - leg (iii): re-run 2 prints `integrate: refresh dropped — …` naming `x.txt`, and the tip lacks `origin/main`;
  - leg (vii-a): `UnicodeDecodeError` escapes `_drive_and_act` from `_refresh` → `_undone_paths` → `_changed` → `_out`.
- **Falsifiability:** RED offline on `StackFoldGit` (`template/tests/test_integrate_stack_bases.py:126`), against #893's folded result.
  - **Base.** This bundle runs in the wave after #893, so the driver exports `$PDCA_VERIFY_BASE` (the wave's integration branch) and the verify script resets to it (pdca-pdca `engine/scripts/run-verify.sh`, the `$PDCA_BASE > $PDCA_VERIFY_BASE > … > $PDCA_BRIEF_BASE` order). The C4 red leg reverts the production hunks, keeps the test file, and requires red then green. This bundle's markers (`stack-base` = `pdca-integration/main-r081297d086a9`, `stack-base-tip` = `2338783`) name that base.
  - **Measured, not derived.** Iteration 10's C4 red leg ran this test path on `2338783` with the production change reverted (`iteration-v10/gate-logs/C4-verify.log`).
    - Assertion failures: (i), (ii), (ii-b), (iii), (iv), (vi), (vii-f), (viii-b) auto-merge, (ix), (ix-b), (x), (xi), (xiii), (xiv), (xv), (xvi-a), (xvi-b), (xvii).
    - `UnicodeDecodeError` from `_refresh` → `_undone_paths`, or from `_merge`: (vii-a) to (vii-e) and (viii-b) conflict.
    - Expect the same reds now.
  - **New legs.** Before writing production code, run them on the unpatched base and record each result in build-notes:
    - expected green today: (xviii), (xviii-b), (xix-a), (xix-b), (xix-c), (xx), (xvii-c), (xxi);
    - expected red today: (viii-c), (xvi-d), (xvii-b) (today's path-level check keeps it, with no warning), and (xxii) (today's `_refresh` resets only on `IntegrationError`, `:2218-2222`, so the line stays merged).
    - (xvii-c) and (xxi) pin a limit and a bound that iteration 10's design would break, not a fix to today's code. (xvii-b) is red against a design that swallows `_member_cut_point`'s errors.
    - These pin the design: (xviii) is red against iteration 10's unbounded owner rule, and (xix-a)/(xix-b) against its count of punctuation-only lines.
  - **Green today, pinning no change:** (v), (viii), (xii), (xvi-c).
  - Every red is an assertion failure or the decode error, never an import failure. A leg listed red that is green, or red for another cause, is reported in build-notes with the actual cause. Its assertion is kept: never loosen an assertion to make this table hold.
  - **Precondition, checked by Do before it edits anything.** The base Do is given (`$PDCA_VERIFY_BASE` if set, else the worktree's base) must:
    - contain `def _refresh(` and the commit `pdca-integrate: issue_893`;
    - contain no `issue_894` fold commit;
    - contain no `def _owners_work` / `def _lost_work`.
    - Check with `git grep` / `git log --grep`. If any check fails, STOP: build nothing and say so in build-notes.
- **Invariant to restore:**
  - **Per file, counted texts and modes.** The integration line never loses, through a merge the harness makes on the bundles' behalf, any of these:
    - a counted line text that work folded onto it put there, counted per file;
    - the absence of a counted text that work folded onto it took out;
    - a file mode it gave.
    - Sources: #623, and `_take_in_base`'s docstring (`integrate.py:2130-2142`).
  - **Ambiguous text.** Where the harness cannot tell a lost bundle text from the base changing its own copy of the same text, it keeps the line as found and says so, with the way out (refuse more often).
  - **Base changes.** The base's own changes are never protected.
  - **File names.** No file name stops any fold: a read of git output in `integrate.py` never decodes strictly, and a name handed back to git is its original bytes (the repo's rule, `AGENTS.md:92`).
- **Scope (one logical fix) / out of scope:** How #893's refresh decides whether to keep its merge, in `template/src/pdca_harness/integrate.py`: its warning, the byte-safety of `integrate.py`'s git reads, #893's docs paragraph, and the tests.
  - **Folded work** is made of two parts:
    1. **Topology.** Every commit reachable from a non-first parent of a commit on the line's first-parent chain since the cut, walking parents until it reaches a commit on the line's first-parent chain or on `base_ref`'s first-parent chain since the cut.
       - This is the walk, `since` bound and stop set `_own_commits` already uses (`:2320-2338`), with `since` and the skip set built as in `_undone_paths` (`:2393-2402`).
       - It needs no publish record and no host read.
       - A squash commit, a cherry-pick, and the base side of an "Update branch" merge are the base's.
    2. **Owners' own first-parent commits, bounded at each owner's recorded cut point** (chosen 2026-12-08, iteration-10 flaw 1).
       - **Which owners.** Each owner the fold knows (`owners`, `fold`, `:677-680`), with a tip that can be read as `_undone_paths` reads it (`:2408-2415`) and is an ancestor of the line tip as found.
       - **Its cut point** is read as `_member_cut_point` reads it (`:1332-1413`): its applied stack-base tip; else `publish.json`'s `cut_from`, else `host_ci_base`. The point must be an ancestor of the tip.
       - **What it adds.** The commits on the tip's first-parent chain, down to that cut point (exclusive), minus the line's first-parent chain.
       - **No readable cut point** (one of `_member_cut_point`'s five refusal cases, `:1347-1360`, or no tip as the owner-tip read finds none) → the owner adds nothing here, and never raises.
       - **A git failure while reading it is not a refusal** (plan review, 2026-12-08). A git step that fails during the owner's cut-point read (`_carries` → `_in_line` exiting other than 0/1, `:2121-2127`, `:2445-2456`; any other failed read) → the refresh is dropped with #893's failed-step cause, per the **Default rule**. It never makes the owner add nothing.
       - **How to tell them apart.** Do NOT catch `_member_cut_point`'s `IntegrationError` and read it as "refused". A refusal (`refuse()`, `:1364-1368`) and a git failure raise the same type, and `cause` cannot separate them: `IntegrationError.__init__` sets `cause` on every instance (`:103-105`). Instead, factor the five refusal decisions into ONE reader that returns "no cut point" without raising and lets a git failure raise. `_member_cut_point` uses that reader and raises its refusal texts unchanged for its existing callers (byte-identical). The owner cut-point read must use that reader too, reading ancestry through `_carries` as `_member_cut_point` does. Pinned by (xvii-b) and (xvii-c).
       - This covers a bundle `main` was fast-forwarded to (xvii). It does not count base commits that a bundle cut from a newer base carries below its cut point (xviii).
       - Use ONE reader of owner tips, shared with `_undone_paths` (iteration 10 duplicated it).
  - **What folded work added and removed, per file.** For each folded-work commit that changed the file, compare how many times each counted line text appears in the commit's version with how many times it appears in its parent's. Line position is never used.
    - Texts whose count rose were added; texts whose count fell were removed.
    - For a merge commit, a text counts only if it rose (or fell) against EVERY parent.
    - A line is counted iff it has at least one letter or digit, judged on the line decoded as UTF-8 with replacement. A missing file has no lines. A gitlink counts as a one-line file whose line is its commit id. A binary file is counted by byte lines.
    - The mode a commit gives a file is its work too: when the commit creates the file, or when the file's mode differs from every parent's (an executable bit, a symlink, a submodule).
  - **The rule.** Judge each file the merge changed (line tip as found → merge result) that a folded-work commit changed. Drop the refresh if any of these hold:
    - a counted text folded work added appears fewer times after the merge than before it;
    - a counted text folded work removed appears more times;
    - the line as found has a mode folded work gave the file, and the merge result does not, including when the merge deletes the file (xvi-d);
    - the file is back to its cut-point content (today's `undone` test, now only for files folded work changed: that is what fixes (b)).

    Files only the base changed are never judged. When the merge changed no file folded work changed, the refresh is kept with no further reads. Every git read the judgement makes is bounded by the files the merge changed: no read lists every path of a commit or of the cut diff (iteration-10 defect).
  - **Decoding (module-wide, `integrate.py`).**
    - No read of git output in `integrate.py` raises on a byte:
      - `_git` does not decode output it discards; keep its signature and return value;
      - `_git_stderr` and `_out` decode without raising (a decoding that round-trips, as #952 did with `surrogateescape`);
      - `_merge`'s conflict list is read with `-z`;
      - the refresh judgement reads names and contents as bytes (`-z` where git offers it).
    - **Names back to git.** A file name handed back to git is the original bytes: from git's own output, or a string that round-trips to them. Never a name decoded with replacement (iteration 10's "cut" naming `rev-list` passed such a name as argv and raised `UnicodeEncodeError` under `LC_ALL=C`).
    - **Shared readers.** `_out`, `_changed` and `_merge` are shared by `_take_in_base`, `_keep_merge`, every fold's bundle merge (`_merge_published`, `:1753-1796`) and the trial merges. For them this removes a crash and nothing else ((viii), (viii-b), (viii-c)).
    - **Wording.** ASCII wording stays byte-identical. A non-ASCII name in a conflict or refusal text is rendered on one line, without C-quoting.
    - **Error reset.** Any error raised inside the refresh judgement after its merge (any exception type, not only `IntegrationError`) resets the line to the passes' tip (`_reset_line`, `:2435-2442`) before it leaves `_refresh`. `IntegrationTreeError` and `_LineBroken` still stop the fold.
  - **Warning.** Keep #893's single line and its cause wording (prefix `integrate: refresh dropped — `, printed only after a successful push; `_refresh` `:2201`, `:2229-2246`).
    - **Naming.** For the removal cause, each file is named with the bundle(s) whose folded work it held, as `_removed` names owners (`:2249-2259`). An owner whose part-2 commits include a commit whose work is lost is named too (xvii). Otherwise the file says `folded work`.
    - **Clauses.** A file gets a clause for each kind of loss it has: lines gone or changed, removed lines coming back, its mode, back to its cut content. Two kinds in one file means two clauses.
    - **Steps and the way out.** Keep #893's removal step verbatim, and add the way out of the accepted false alarms, worded exactly: `If {base_ref} only added, removed or changed its own copies of these lines, the line lost nothing of a bundle's: delete {line} on origin once this run ends, then re-run, and the re-run starts the line from {base_ref}.` It must not contain "loses no", "no bundle's work" or "came onto the line from".
    - **Printed names.** Every printed file name escapes control characters (vii-f) and shows non-UTF-8 bytes as a replacement character (`_conflict_name`-style rendering must escape control characters in non-ASCII names too; iteration-10 defect).
    - A failed git read keeps #893's failed-step cause.
  - **Docs** (`docs/07-crosscutting.md`, #893's paragraphs at `:1183-1222` on `2338783`), plus `_refresh`'s docstring (`:2177-2200`):
    - State this rule in place of the path-level removal check for the refresh, with the guarantee worded as in **Goal**.
    - Drop the known limits it fixes:
      - for the refresh only, a revert missed when the base also changed that file;
      - the cut point never moving, so a base undoing its own post-cut change drops every later refresh;
      - "A path on your base that is not valid UTF-8 can still stop the check with an error".
    - Keep that a bundle's branch merge (`_keep_merge`) and a gone branch's base merge (`_take_in_base`) still judge per path from the cut point, with the per-path miss and the over-refusal that brings.
    - State the new limits:
      - a base that deletes or edits its own copy of a counted text a bundle also added or removed drops the refresh (with the way out);
      - blank, whitespace-only and punctuation-only lines are not protected;
      - a bundle line moved within its file, or removed while another copy of its text exists or is added in that file, counts as kept;
      - a moved file is judged as a removal (no rename detection);
      - a bundle fast-forwarded into the base with no readable tip or recorded cut point is the base's, and is not protected.
  - **Out of scope:**
    - the judgement of `_take_in_base`, `_keep_merge`, the wave folds and `_undone_paths` itself: they keep the path-level check (viii). Only their reads become byte-safe.
    - any `SQUASH_STEP` refusal in the refresh (decided 2026-11-17);
    - a bundle `main` merged and reverted that was never on the line (#893's documented limit);
    - rename detection; any line-position check;
    - any change to where the refresh runs, its conflict / failed-step causes, the push, the re-gate text, the hold texts, the dry-run plan or the carry (#893);
    - the `-z` quoting of warning names elsewhere (#1037);
    - `git blame` (do not use it: see Re-plan history).
- **Cases:** Inputs: who made a line (folded work by topology, an owner's part-2 commit, or the base), whether the line is counted, what the merge does to its count or mode, how the bundle reached the base, and what can be read.
  1. **A counted text folded work added.** Count lower after the merge → dropped (i, ii, ii-b, iv, vi, vii-b, x, xi, xv, xvii, xix-c). Count unchanged → kept (v), even if the base moved it within the file or re-added the same text elsewhere in it (xx, documented).
  2. **A counted text folded work removed.** Count higher after the merge → dropped (ix, ix-b).
  3. **Back to cut content.** A file folded work changed is back to its cut-point content → dropped (ix: covers an emptied or deleted file with no counted lines).
  4. **An uncounted line** (blank, whitespace-only, punctuation-only) → never judged (xii, xix-a, xix-b).
  5. **The base's own text.** A text only the base added, changed or reverted → never judged (iii). The base lowering the count of its OWN copy of a folded-work text → dropped (xiii, the accepted false alarm, with the way out).
  6. **How the bundle reached the base, then reverted:**
     - merged with a merge commit, squash-merged, rebase-merged or cherry-picked → its commits on the line are folded work by topology → dropped (i, vi, ii-b);
     - fast-forwarded, with its cut point readable → folded work through part 2 → dropped (xvii);
     - fast-forwarded, with its tip unreadable or its cut point refused → the base's, not protected (documented limit, xvii-c);
     - fast-forwarded, and a git step fails while reading its cut point → dropped with the failed-step cause (xvii-b).
  7. **A bundle cut from a newer base than the line.** Base commits below its cut point are the base's; a base edit or revert of them → kept (xviii, xviii-b).
  8. **No record or a rewritten branch.** Still folded work by topology. The warning names the bundle when it can, else `folded work` (x, xi). An owner tip that is readable but not on the line adds nothing (x).
  9. **Modes.** A mode folded work gave, which the line as found has, missing after the merge (including the file deleted) → dropped (xvi-a, xvi-b, xvi-d). A mode only the base changed on a file a bundle edited → kept (xvi-c).
  10. **File names.** A non-UTF-8 name, a name with a control character, or `core.quotePath=false` → never raises: in the refresh (vii), nor in a fold's bundle merge, its removal check or its conflict text (viii-b, viii-c).
  11. **A git read fails**, including in an owner's cut-point read → dropped with #893's failed-step cause (xvii-b). Any other error in the judgement → the line is reset first, then it propagates (xxii). `IntegrationTreeError` / `_LineBroken` → the fold stops (#893).
  12. **Nothing to judge.** The merge changed no file folded work changed → kept, with no further reads.
  13. **A bundle merged in this same fold** (#893's (iv)) is on the line's first-parent chain before the refresh, so it is folded work like any other.

  **Default rule:** the refresh is kept only when the harness has read everything the rule needs and every condition of the rule holds. When it cannot read what it needs, it drops the refresh and warns with the failed-step cause. It never keeps a refresh on an unread or unjudged file. What "holds" guarantees is stated in **Goal**: counts per file, not positions.
- **External dependencies:** none
- **Test file:** `template/tests/test_flow_continued_line_refresh_guard.py` (new), one test per leg above.
  - Import only modules (`from pdca_harness import cli, flow, integrate, publish, state`), never a symbol this change adds.
  - Load `StackFoldGit` by path, as `template/tests/test_flow_merged_prereq_on_line.py:47-50` does. Helpers in `test_integrate_stack_bases.py`: `_publish` :153, `_push_from_human` :178, `_merge_pr` :192, `_ancestor` :217, `_show` :220, `_revert_on_main` :463. You MAY load #893's module `template/tests/test_flow_continued_line_refresh.py` by path too, for its run helpers (`_run` :167, `_dropped` :224, `_removal_step` :235, `_w_reverted_on_main` :114).
  - The `subprocess.run` spies in (xvii-b), (xxi) and (xxii) chain on top of whatever stub is already installed (`_run` patches `subprocess.run` with its `_gh_stub`, :183). They wrap only existing symbols (`integrate._refresh`, `integrate.subprocess.run`).
  - Iteration 10's test file (pdca-pdca `results/issue_894/test_flow_continued_line_refresh_guard.py`, and `iteration-v10/patch.diff`) was built on this same base and MAY be reused. Fix its (viii-b) auto-merge leg (it passed either way) and add the new legs.
- **Citations expected:** Do cites path:line on the folded base `2338783` for every change.
  - **The refresh:** `fold`'s call (`integrate.py:799-803`) and warning print (`:819-820`); `_refresh` (`:2177-2246`): judgement `:2214-2225`, warnings `:2229-2246`, docstring limits `:2196-2200`; module docstring `:36-39`.
  - **Folded-work walk:** `_own_commits` (`:2320-2338`); in `_undone_paths`, `_cut_point` / `since` / the skip set (`:2393-2402`) and the owner-tip read (`:2408-2415`).
  - **Peer for the owner cut point:** `_member_cut_point` (`:1332-1413`, its stack-base / `cut_from` / `host_ci_base` read at `:1374-1412`); publish's `cut_from` (`publish.py:443-447`, `:513-514`).
  - **Owners and naming:** `fold`'s `owners` (`:677-680`); `_published_ref` (`:247`); `merged.merged_head`; `_removed` (`:2249-2259`).
  - **Decoding:** `_git` (`:216-219`), `_git_stderr` (`:222-227`), `_out` (`:2286-2294`), `_changed` (`:2313-2317`), `_merge` (`:2459-2477`).
  - **Unchanged judgements:** `_take_in_base` (`:2130-2174`), `_keep_merge` (`:1798-1827`), `_merge_published`'s `_in_line` return (`:1776-1777`).
  - **Docs:** `docs/07-crosscutting.md:1183-1222`.
- **Prior-art check (triage cycles):** by path, 2026-12-08.
  - **Merged history:** `git -C ../pdca-harness log --oneline origin/main -- template/src/pdca_harness/integrate.py docs/07-crosscutting.md` up to `29717f1`, plus #893's fold `9cf278e`. None judges a merge by line text.
  - **Open / superseded PRs on these paths:** #952 (#893 round 5, superseded; its `surrogateescape` `_out` is the precedent for Decoding); #966 (this issue's iteration-8 draft, superseded); #893's new PR (`enhancement/893-stack-refresh-continued-line-onto-current-base`).
  - **Earlier attempts:**
    - Rounds 1–7 used `git blame` and did not converge.
    - Rounds 8–10 used text counts. Round 10, on this base, failed on three design flaws now resolved here (see Re-plan 4).
    - The parent's rounds 2–3 tried path/hunk heuristics (`_hunk_undone`, `_reverted_on_base`, `_landed`). Do not reuse blame or those heuristics.
- **Supersedes:**
  1. The tracker body of #894, Goal ("attributed by `git blame`") and its out-of-scope note on fast-forwards. Replaced by:
     - the text-count rule (comment of 2026-11-17);
     - part 2 of folded work, bounded at the owner's cut point (this session);
     - counted lines only (this session);
     - the per-file guarantee (this session).
     - Recorded on the tracker, 2026-12-08: https://github.com/eduralph/pdca-harness/issues/894#issuecomment-7525421304. This brief governs wherever it differs from the thread.
  2. The tracker comment of 2026-12-04 ("treat that decoding as already in place"). It is false: #952 was superseded and never merged. The 2026-12-08 comment above says so, and that the decoding, now module-wide, is in this bundle's scope.
  3. The previous brief's frozen `_out` / `_changed`. They are now made byte-safe, which removes the (viii-b) contradiction.
  4. #893's known-limit sentences on the refresh (docs `:1210-1222`, `_refresh` docstring `:2196-2200`). Rewritten as in Scope **Docs**.
  5. `_undone_paths`' docstring "accepted limit (#673)" stays true for `_take_in_base` / `_keep_merge` and is not edited.
- **Depends on:** 893
- **Conflicts with:** 740
- **Ordering note:** child-2 of the #654 split. It builds on #893's folded result (it replaces #893's refresh judgement and rewrites #893's docs paragraph), so it runs in the wave after it. #740 (planned) rewrites `integrate.py` docstrings and `docs/07-crosscutting.md`, so it goes in a different wave. #921/#922/#923 are complete and share only other paragraphs of `docs/07-crosscutting.md`: a textual conflict at merge, not a scheduling one. #1037 (the `-z` quoting of names in other warnings) touches the same readers; it is not in this batch.
- **Surfaces:** data
- **Difficulty:** high
  - Why: module-wide `_git` / `_git_stderr` / `_out` / `_merge` decoding (every fold's merges and checks), the refresh judgement, #893's tests and the docs. Ten iterations have not converged; the three design flaws that sent round 10 back are decided here.
- **Disposition hint:** likely-fix

## Re-plan 4 (2026-12-08)

Iteration 10 (built on the real #893 fold `2338783`) was sent back to Plan for three design flaws in the text-count rule, which a rebuild could not fix. The human chose, in this Plan session:

1. **Sticky false refusal through owner part 2.** Part 2 counted every first-parent commit of an owner's tip since the line's cut. That included base commits below a bundle cut from a newer base, so any later base edit of them dropped every re-run, blaming the bundle. **Decision:** bound part 2 at the owner's recorded cut point, read as `_member_cut_point` reads it. An owner with no readable cut point adds nothing (documented limit). Pinned by (xviii).
2. **Silent loss when the base reverts a bundle line and the same text is elsewhere in the file.** **Decision:** document it as a limit, and state what the rule guarantees: counts per file, not positions. Catching it needs line positions, which rounds 1–7 could not make reliable. The default rule is reworded so it no longer claims more. Pinned by (xx).
3. **False alarms on common closing lines** (`}`, `)`, `fi`). **Decision:** lines with no letter or digit are not counted, like whitespace-only lines today. The way-out text is widened to cover removed lines coming back and texts the base added. Pinned by (xix).
4. **Validation.** The (xiii) duplicate-text refusal and the unreadable-owner limit are accepted as documented costs.

Also decided: **no split**. The production change is about 29 KB, under the human's 150K threshold. The (viii-b) contradiction in the previous brief is resolved by making `_out` / `_changed` / `_git_stderr` byte-safe in this bundle: (viii-b) required a wave-fold auto-merge of a non-UTF-8 name to pass, while `_keep_merge` read through a frozen strict `_changed`.

Iteration-10 implementation defects, carried into Do:
- the `LC_ALL=C` `UnicodeEncodeError` from a replacement-decoded name passed as argv, which escaped without resetting the line (Scope **Decoding**: names back to git, error reset);
- the mode clause missing when the merge deletes the file (xvi-d);
- git reads not bounded to the files the merge changed (Scope **The rule**);
- `_conflict_name` not escaping control characters in non-ASCII names (Scope **Warning**);
- `_owners_work` duplicating `_undone_paths`' owner-tip read (Scope **Folded work**);
- the (viii-b) auto-merge test passing either way (now spied).

Re-plan history: 2026-11-17, text counts replaced `git blame` (tracker comment). 2026-12-08 (re-plan 3): option A for fast-forwarded bundles (owners' first-parent commits); B (classify merges by message) and C (drop the protection) rejected.

## Plan review (2026-12-08, re-plan 4 revision)

Plan-review response: finding 1 (supersession not on the tracker): the brief stands. The comment exists. `gh api repos/eduralph/pdca-harness/issues/comments/7525421304` returns it, created 2026-12-08T17:34:20Z. It says the 2026-12-04 comment no longer holds and puts module-wide decoding back in scope. It records all three Re-plan 4 rule changes: part 2 bounded at the owner's cut point, positions not guaranteed, and punctuation-only lines not counted. It also lists the documented costs (the base's own copy deleted → dropped; a fast-forwarded bundle with an unreadable tip or cut point not protected) and "Not split". The bundle's `notes.json` is a snapshot taken before that comment was posted. Re-scrape it if sign-off needs the thread in the bundle.

Plan-review response: finding 2 (refusal vs. git failure in the owner cut point): revised. Scope **Folded work** part 2 now separates `_member_cut_point`'s five refusals (→ the owner adds nothing) from a git failure during that read (→ dropped with the failed-step cause, per the Default rule). It names how to tell them apart. The reviewer suggested using `cause`, but `cause` cannot do it: `IntegrationError.__init__` sets it on every instance (`integrate.py:103-105`). So the brief requires a shared non-raising refusal reader instead. New legs: (xvii-b) is red under a design that swallows the error, and (xvii-c) pins the refusal limit. Cases 6 and 11 are updated.

Plan-review response: finding 3 (split off module-wide decoding): the brief stands. The human decided this on the tracker in the 2026-12-08 comment: decoding is "back in this issue's scope, now across `integrate.py`", and the bundle is "Not split". It is also not separable in practice. The refresh's own reads go through `_out` / `_changed` (failure (c), leg (vii-a)). The previous brief's (viii-b) contradiction came from freezing those shared readers while the refresh needed them byte-safe.

Plan-review response: finding 4 (accepted-loss legs weaken #623's Default rule): the brief stands. Each of the three accepted losses is the human's recorded decision, made in this Plan session and posted on the tracker (comment 7525421304, items 1–3 and "Kept as documented costs"). The brief states what the rule guarantees (Goal) and lists each limit in Scope **Docs**. The (xx), (xix) and (xvii-c) legs pin those decisions so a later change to them is deliberate. The reviewer notes that a lost `}`/`)` is not protected on its own. That is the punctuation trade-off as decided, and the docs must say so (Scope **Docs**, "punctuation-only lines are not protected").

Plan-review response: finding 5 (criterion parts no gate checks): revised. (a) New leg (xxi) checks that git reads are bounded: no argv names a path only the cut diff holds, and captured output does not grow with the bundle's file count. The "about 29 KB" figure is a planning estimate behind the no-split decision, not a criterion. (b) New leg (xxii) injects a `UnicodeEncodeError` after the refresh's merge and asserts the line is back at the passes' tip. It is red today (`_refresh` resets only on `IntegrationError`, `:2218-2222`).

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

- **Slug:** stack-refresh-continued-line-onto-current-base
- **Kind:** enhancement
- **Defect / goal:** When a re-issued stack-mode run's pre-wave carry (`flow._carry_finished`, `template/src/pdca_harness/flow.py:2708`) continues the integration line an earlier run left on origin (#646), the line keeps the base it was cut from (`docs/07-crosscutting.md:1157-1160`). Dependents then build on an old `main`. Since #655, a dependent whose prerequisite merged into the base after the line was cut is held (`flow.py:1472-1483`), and the only way out is "delete {branch} on origin, then re-run". That is a hand step, and it throws away the line's fold history. Goal: before wave 0, the carry's fold brings a continued line up to date with `base_ref` (`{cfg.base_remote}/{base}`, `flow.py:2817`; `origin/main` in every leg below is the fixture's value of it). It does this with ONE append-only merge commit, made as the fold's LAST merge (after the bundle passes, before the one push), under the same lock, push and re-gate, so the dependent builds. When that merge cannot be kept, the carry pushes exactly what it pushes today and says so once, with the step that gets out of it.
- **Success criterion:** Every leg uses the `StackFoldGit` real-git fixture with `gh` stubbed and drives `flow._drive_and_act` as `template/tests/test_flow_merged_prereq_on_line.py` does (`_run` :147-175). `old` means the line's tip on origin before the re-run. "**Dropped**" means all four of these hold:
  - stderr has exactly ONE line starting `integrate: refresh dropped — `, naming the line, `origin/main`, the cause and the step the leg gives;
  - the line's tip on origin after the run is the tip today's carry would push: `old` when nothing new is merged, and `origin/main`'s tip is NOT an ancestor of it;
  - `carried issue_<id>` is printed for each carried id;
  - a dependent that builds today still builds.

  "**Kept**" means all four of these hold:
  - no `refresh dropped` line;
  - the line's tip `t` on origin has both `old` and `origin/main`'s tip as ancestors, and `t != old`;
  - the push was unforced (`old` stays reachable from `origin/<line>`);
  - every commit in `git rev-list t --not old origin/main <carried heads>` is a merge commit. Exactly one of them has a message starting `pdca-integrate: origin/main`, and any others are `pdca-integrate: issue_*` merges of bundles this fold merged.

  The legs:
  - **(i) Main case — kept.**
    - Setup: an earlier run of batch `[W, D]` left `pdca-integration/main-r<key>` on origin with W's head on it. P's PR then merged into `main` with a merge commit (`_merge`, test :92). The re-run drives D (`Depends on: W`, `Depends on (merged): P`, `Stacks on: W`) with the line still on origin and nothing deleted.
    - Expected: kept; `carried issue_W`; D is COMPLETE, built on `t` (`_built_on_line`); no stderr line holds D for P ("does not have that merge" is absent).
  - **(ii) Textual conflict — dropped.**
    - Setup: after the line was cut, `main` edits a file the line also changed, so `origin/main` does not merge onto the line.
    - Expected: dropped; the warning names the conflicting path(s) and the step "update the PR branch that changed {paths} from origin/main (resolving the conflict), then re-run".
    - A dependent E with `Depends on: P` whose head is on the line, set up as `test_a_carried_prerequisite_whose_head_is_on_the_line_counts` (:291-311) sets it up, still builds.
    - A dependent the #655 check holds is held with the #655 text (viii).
  - **(iii) Would remove a named bundle's work — dropped.**
    - Setup: W is on the line. `main` merged W's PR with a merge commit (`_merge_pr`, `test_integrate_stack_bases.py:192`) and then reverted that merge (`_revert_on_main`, `test_integrate_stack_bases.py:463`).
    - Expected: dropped; the warning names the path and `issue_W`, as `integrate._removed` (`integrate.py:2147-2157`) names them, and gives the removal step (Scope, **Warning**). W's file is on the tip the run builds on.
  - **(iii-b) Would remove work no bundle is named for (the round-6 C5 case) — dropped.**
    - Setup: as (iii), but `main` is FAST-FORWARDED to W's own commit: from the fixture's `human` clone, push the tip of `origin/fix/W` to `main`. W's branch is cut from `main`, so this is a fast-forward. Then `_revert_on_main(<that commit>)`.
    - Expected: dropped. The warning says the line keeps that work, and says that deleting the line on origin would build on `origin/main` WITHOUT it. It does NOT contain "loses no", "no bundle's work" or "came onto the line from". W's file is on the tip D is built on.
  - **(iv) The base conflicts with a bundle this fold merged — dropped.**
    - Setup: an earlier run folded only X (`integrate.fold(cfg, [x], folded_this_run={}, batch=…)` as :302 does). W is finished and published but not on the line. `main` then changes W's file incompatibly. The re-run drives D (`Depends on: W, X`) with batch `[X, W, D]`.
    - Expected: dropped; the warning names W's path; W and X are carried and D is built on the tip today's carry pushes (`old` plus W's merge, no `origin/main`).
  - **(iv-b) A skip the refresh did not cause — kept.**
    - Setup: as (iv), but W's file is untouched on `main`. A third finished id Y's branch conflicts with the line as found.
    - Expected: Y is skipped and held with its #694 clash text as today; W and X are carried; kept; NO refresh warning.
  - **(v) Red re-gate after a kept refresh.**
    - Setup: `regate_between_waves` on, and `gates.run_integration` stubbed red.
    - Expected: every carried id is held with a text that still contains `re-gate` and the line's name. It now also says that this run merged `origin/main` into the line before the re-gate, and it gives the `line` hint's step (`_CARRY_HINTS["line"]`, `flow.py:2320`) instead of the `open` hint's (`:2317`).
    - With no refresh (the base already in the line), a red re-gate keeps today's text and the `open` hint.
  - **(vi) Line already current.** `origin/main`'s tip is already an ancestor of the line → no new commit, tip unchanged, no warning.
  - **(vii) Dry-run (stub publisher, as `test_flow_resume_stack_prereqs.py:335-345` drives one).**
    - The carry's printed plan (stdout) has ONE line naming the merge of `origin/main` into the line, worded as conditional, like the `auto` plan at `integrate.py:603-604` (for example "… if origin has it and it lacks origin/main").
    - The wave fold's dry-run plan has no such line, so the whole stdout holds exactly one. Nothing is pushed.
  - **(viii) Hold text.** The #655 `off_line` hold (`flow.py:1472-1483`) changes in the `does not have` case only:
    - It still contains `delete {branch} on origin, then re-run`. The shared `_held` helper (test :184-199) and its callers :232, :240, :269 and :277 pass unchanged.
    - It no longer says a re-run "may continue it and hold {d.name} again".
    - It says that a re-run with the same ids brings `{branch}` up to date with `{base}` before wave 0 and builds `{d.name}` once the line has the merge. It also says that if that run reports the refresh dropped, its warning gives the step (or delete `{branch}` on origin, then re-run).
    - The `is not known to have` case keeps today's text.
  - **(ix) A drop that cannot be made.**
    - Setup: as (ii), with `integrate._reset_line` mocked to raise `integrate._LineBroken` while the refresh is being undone.
    - Expected: the fold stops, nothing is pushed and origin's tip stays `old`. Every clean id is held through the carry's `except` (`flow.py:2876-2881`), as a failed fold holds them today, and the run goes on. Assert the mock was called.
  - **(x) A re-run with no carry.**
    - Setup: D with only `Depends on (merged): P`, held in run 1 on a line cut before P's merge.
    - Expected: the re-run has no carry, so its first fold starts fresh from `origin/main` (force-pushed, as today) and D builds; no refresh warning.
  - **(xi) A refused push after a dropped refresh.**
    - Setup: as (ii), with the line's push refused (make origin's line move between the carry's read and the push, as #591's tests do, or stub the push's `git` call to fail).
    - Expected: today's #591 `IntegrationError` holds every clean id with the `open` hint, and NO `refresh dropped` line is printed (the warning prints only once the push succeeded).

  **Existing tests that change (update them in this patch):**
  - `test_flow_merged_prereq_on_line.py`:
    - The header docstring :11-14 ("the line does not follow the base … so the line is deleted on origin first") is rewritten.
    - :291-311: `assertEqual(tip, old)` (:308) and `assertFalse(_ancestor(merge_oid["P"], tip))` (:310) become: `old` is an ancestor of `tip`, `tip != old`, and `merge_oid["P"]` IS an ancestor. D and E still build.
    - :315-335: the middle re-run (:326-328, line still on origin) now builds D on a tip that has `merge_oid["P"]`, `fix/W` and `old` as ancestors. Rename the test, and either drop the delete step or keep it as "deleting the line still works".
  - `test_stack_squash_merge.py`: in each re-run that continues an origin line after P's squash moved `main`, the refreshed line has the merge commit. So the hold gives the plain drop step without `delete {line}`. The cases that move are the ones round 6 reconciled by a run on this same file (unchanged on main since `cce6652`):
    - the helper `_assert_older_line_is_named` (:1293) with the `delete {delete} on origin` assertion it reaches (:1143);
    - its four callers :1307, :1310, :1313 and :1316;
    - :1324, :1339, :1507, :1550, :1655, :1672, :1699 and :1868.

    Reconcile this list against a full run of `cd template && PYTHONPATH=src python3 -m unittest discover tests` on the patched tree, and say in build-notes which cases moved. Every case in `test_flow_resume_stack_prereqs.py`, `test_flow_reissue_after_conflict_hold.py`, `test_flow_cross_wave_fold_holds.py` and `test_flow_dependency_scoped_bases.py` is expected unchanged.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** Run `template/tests/test_flow_merged_prereq_on_line.py:315-335` on `main` (`29717f1`). After the first run holds D, `_run([d], ["W", "D"])` with the line still on origin holds D again (`_held("does not have that merge", "may continue it")`, :328) and leaves the line at `old` (:327). That middle step is the defect.
- **Falsifiability:** This goes RED offline on `StackFoldGit` (`template/tests/test_integrate_stack_bases.py:126`), on the brief's base. This is an ordinary single-wave bundle, so neither `$PDCA_BASE` nor `$PDCA_VERIFY_BASE` is set, and the driver prepares the tree (pdca-pdca `engine/scripts/run-verify.sh:9-13`). The C4 red leg reverts the production hunks and runs every changed `template/tests/*.py` (`run-verify.sh:136`, `:186`, `:217`). What fails on the red leg, and why:
  - (i) fails because the middle re-run holds D and the tip stays `old`. `_carry_finished` folds with `folded_this_run={tgt: tip}` (`flow.py:2872`), so `fold` continues from `line` as found (`integrate.py:633-651`) and merges only the bundles.
  - (ii), (iii), (iii-b) and (iv) fail because no `refresh dropped` line exists.
  - (iv-b) fails because the tip lacks `origin/main`.
  - (v) fails because the hold has the `open` text.
  - (vii) fails because the plan names no base merge.
  - (viii) fails because the text is the old one.
  - (ix) fails because nothing calls `_reset_line` (assert the mock was hit).
  - The changed squash cases fail on their inverted assertions.
  - (vi), (x) and (xi) are green today and pin that nothing changes there.

  No network and no `gh`. Round 6 verified the same red/green split on this fixture (46 assertion failures on the red leg, 0 import errors).
- **Invariant to restore:** A dependent is built on a base that has every prerequisite's merged work (#655, `flow.py:1230-1236`), and the line it is cut from never loses work a bundle put on it (#623, `integrate.py:2107-2112`). Where both cannot hold, keep the bundle's work, warn with a way out that does not lose that work, and leave the base stale. No warning may call deleting the line safe: the fold cannot prove whose work a removed path is once a bundle's commit sits on the base's first-parent chain (round-6 C5).
- **Scope (one logical fix) / out of scope:**
  - **Where.** The refresh is a step of `integrate.fold`, turned on only by the pre-wave carry: its real fold through `_fold_lines` (`flow.py:2871-2875`, `:2226-2231`) and its dry-run fold (`flow.py:2812`). The in-run wave folds (`flow.py:4881-4887`) and every other caller never refresh, and with the refresh off, `fold` behaves exactly as today. Inside a target's fold the refresh runs once, after:
    - the bundle passes (`integrate.py:668-748`);
    - `_built_on_skipped` (:749-752);
    - the #694 clash judgement (:753-775), so `clashes` is judged on the line today's fold builds;
    - the all-skipped `continue` (:776-777): a target whose every bundle was skipped pushes nothing and refreshes nothing, as today;

    and before the push (:783-792). The bundle passes, `_keep_merge`, #672, #653 and #694 all run on the line as found, exactly as today. The refresh never runs on a fresh line (`fresh`, :643): a fresh line is cut from `base_ref` already.
  - **What.** If `base_ref` is not already in the line (`_in_line`, :2343), merge it in the way `_take_in_base` does (:2113-2141): `_merge` (:2357) with a signed-off message starting `pdca-integrate: {base_ref}`, then judge the merge with the existing `_undone_paths` (:2267, unchanged). Keep it when the merge is clean and `_undone_paths` is empty. Otherwise undo it with `_reset_line` (:2333) back to the post-bundle tip (`_merge` resets a conflicted merge itself, :2374) and drop it. The push then sends whatever tip stands. That is still a fast-forward of `old`, since the refresh only adds a merge commit on top (#593).
  - **Failures.** A plain `IntegrationError` from the refresh's own steps (`_in_line`; `_merge` returning rc≠0 with or without conflicting paths; `_undone_paths`) drops the refresh, with the warning naming the error and "check that checkout, then re-run". `IntegrationTreeError` (:106, from `_merge`'s tip read) and `_LineBroken` (:115, from `_reset_line`) are NOT absorbed: they stop the fold, and the carry's `except` (`flow.py:2876-2881`) holds every clean id (ix). Any non-`IntegrationError` exception propagates.
  - **Warning.** Every dropped refresh prints exactly ONE stderr line, after the push succeeded (nothing when the push raises, xi). The line starts `integrate: refresh dropped — ` and names the line, `base_ref`, the cause and the step for that cause:
    - **a conflict:** the paths, and "update the PR branch that changed {paths} from {base_ref} (resolving the conflict), then re-run";
    - **a removal:** `_removed`'s naming (bundles where known, else `folded work` with the line commit) and the step: "the line keeps that work. If {base_ref} removed it by mistake, put it back on {base_ref} (revert the revert), then re-run. If the removal was meant, re-issue without the bundle whose work it is; deleting {line} on origin builds on {base_ref} without that work". This wording is the same whether or not a bundle is named, and there is no "safe to delete" branch (iii-b);
    - **a failed git step:** the error and "check that checkout, then re-run".

    No other refresh output, and no suppression for any cause. The "carried …" line (`flow.py:2906-2908`) is unchanged.
  - **`foreign_commit`.** `foreign_commit` (`flow.py:2837`) is still judged on the tip as found. A kept refresh adds a merge commit and base commits, both of which `foreign_commit` already accounts for (`--no-merges`, and anything reachable from `base_ref`, `integrate.py:302-313`), so the next re-run trusts the line.
  - **Red re-gate.** When the carry's fold for a target put `base_ref` on the line (it was not in `old`, and is in the pushed tip) and that line's re-gate is red, the hold at `flow.py:2899-2901` keeps `re-gate` and the line's name. It adds "this run merged {base_ref} into {line} before the re-gate — {base_ref} itself may be red" and uses the `line` hint. Otherwise it keeps today's text and the `open` hint.
  - **Dry-run.** The carry's dry-run plan (`integrate.py:598-613`) gets one conditional line naming the merge of `base_ref` into the line. The force wording (:608-611) is unchanged. Other dry-run folds print nothing new.
  - **Hold texts.**
    - The #655 `off_line` hold: see (viii).
    - The #626 squash hold's `after` sentence (`flow.py:1424-1426`, "A re-run that finds the line on origin may continue it and build {d.name} without that merge") becomes: "A re-run that finds the line on origin continues it and merges {base} into it before wave 0; only if it reports that refresh dropped does it build {d.name} there without that merge; one that does not find it starts from {base}, which has the merge commit". Its `stale` / `reruns` branches (:1437-1463) keep their delete steps.
    - `integrate.DROP_PREREQ` (:1909-1911) is unchanged.
  - **Docs and docstrings.**
    - Extend the carry paragraph `docs/07-crosscutting.md:948-955`: the carry merges the base into a continued line as the fold's last merge.
    - Reword :991-993 to match the #626 sentence above.
    - Rewrite :1157-1171: the line now follows the base at the carry; what a dropped refresh looks like per cause, and what to do; a kept refresh cannot be undone.
    - Update the `_runnable` docstring `flow.py:1230-1236` and the `fold` docstring (`integrate.py:393-550`) to match.
    - Name the limits below as limits.
  - **Size.** Round 6's design (refresh first, two attempts) cost 150 KB, about 45 KB of it in `integrate.py`. This design needs no second attempt, no per-attempt state, no stderr buffering, no `Rerun` copy/adopt and no `merged.py` change. Keep the patch well under the 100 KB size backstop. If it will not fit, stop and say so in build-notes; do not re-grow the old machinery.

  **Known limits (document, do not fix):**
  - The removal check misses a revert of a bundle's lines when the base also edits that file (docs on `_undone_paths`' per-path limit, #673).
  - The cut point (`_cut_point`, `integrate.py:2195`) never moves past a kept refresh. So a base that later deletes, renames or reverts one of its OWN post-cut changes drops every later refresh of that line with a "would remove folded work" warning, and `_keep_merge` can refuse a branch for the same reason (over-refusal, never loss). Sibling #894 owns this.
  - A prerequisite `main` merged and reverted that was never on the line arrives through the refresh with its work absent, as on a fresh line today.
  - A kept refresh is pushed before the re-gate, so a red base makes every carry of that line red until the base is fixed or the line is deleted (v).
  - A refused push is today's #591 refusal, not retried.
  - A non-UTF-8 path on `main` can still raise from `_changed` (:2211) through `_undone_paths`, as from `_take_in_base` today.

  **Out of scope:**
  - the cut-point / line-level guard (#894);
  - any per-path "who changed this" attribution in the conflict warning, and any "came from the base, deleting is safe" wording (round 4's request 3, withdrawn at this re-plan because of C5; #894 removes the false drop it worked around);
  - a line-delete command;
  - refreshing between waves, merge mode and `wave_mode = "none"`;
  - the `line` carry hint and `foreign_commit` holds;
  - `_take_in_base`, `_keep_merge`, `_gone_branch` and the wave folds' judgement;
  - `merged.py`;
  - `DROP_PREREQ`;
  - rename detection;
  - any docs claim about PRs whose branch was deleted on merge.
- **Cases:** Inputs: the line on origin, the base vs the line, the carried bundles and their skips, the refresh's failures, the push, the re-gate, the dependent's edge, the batch shape, and dry-run.
  1. **The line.**
     - Absent on origin → `fresh`: the fold starts from `base_ref` (`integrate.py:643-651`). No refresh, unchanged (x).
     - Present at the tip `carry_view` read → refreshed.
     - Moved since that read → the #591 refusal (:633-642), unchanged.
  2. **The carry before the fold.**
     - `foreign_commit` finds an unaccounted commit (`flow.py:2841-2844`) → every id is held with the `line` hint; no fold, no refresh, unchanged.
     - `clean` is empty → no fold, line untouched.
     - No drive-set bundle's plain `Depends on` reaches a finished id → no carry, so the first fold starts fresh (x).
  3. **The base vs the line.**
     - Base already in the line, including when `_take_in_base` put it there during this fold's passes (a gone branch) → no commit, no warning (vi).
     - Clean merge and `_undone_paths` empty → kept (i).
     - Textual conflict → dropped (ii, iv).
     - `_undone_paths` non-empty, bundle named → dropped (iii); no bundle named → dropped, same step (iii-b).
     - A plain `IntegrationError` from `_in_line`, `_merge` (rc≠0, paths or none) or `_undone_paths` → dropped, the warning names the error.
     - `IntegrationTreeError` or `_LineBroken` → the fold stops and every clean id is held (ix).
     - Any other exception propagates.
  4. **The bundle passes.**
     - Unchanged.
     - A bundle skipped or held in them stays skipped or held with today's reason, and never drops or keeps the refresh by itself (iv-b).
     - Every bundle skipped → the `continue` at :776-777 runs, nothing is pushed, no refresh, no warning.
  5. **The push.**
     - Succeeds → the warning (if dropped) prints.
     - Refused → today's #591 `IntegrationError`; every clean id is held with the `open` hint; no refresh warning (xi).
  6. **The re-gate.**
     - Red after a fold that put the base on the line → (v).
     - Red with no refresh → today's text.
     - Off → nothing new.
  7. **The dependent's edge.**
     - `Depends on (merged): P`, P merged after the cut → built after a kept refresh (i); held with the #655 text after a dropped one.
     - `Depends on: P` with P's head on the line → built either way (ii).
     - A squash- or rebase-merged finished id is still judged by `_finished_head` (#626, `flow.py:2826`) → unchanged.
     - A squash-merged out-of-batch P whose record never counts → after a kept refresh the line has its merge commit, and the hold gives the drop step without a delete (the squash cases above).
  8. **Two targets in one carry** → `_carry_finished` folds each target (`flow.py:2859`). Each gets its own refresh and, if dropped, its own warning.
  9. **Dry-run** → the carry's plan names the merge, a wave's does not, nothing is pushed (vii). Merge mode, `wave_mode = "none"`, no line, or a fold between waves → no refresh.

  **Default rule:** anything not listed drops the refresh with one warning naming what happened, and the carry then pushes exactly what it pushes today. The two fold-stopping errors in (3) are the exception: they stop the fold as they do today. Nothing the carry does today for a case the refresh does not touch changes.
- **External dependencies:** none
- **Test file:** `template/tests/test_flow_continued_line_refresh.py`, new in the target. Write it fresh: the rounds 1-6 drafts (pdca-pdca `results/issue_893/test_flow_continued_line_refresh.py`, `iteration-v*/patch.diff`) test the two-attempt design and are outside the target tree.
  - Import only modules (`from pdca_harness import cli, flow, integrate, publish, state`), never a symbol this change adds. Then the red leg imports the file and fails on assertions; an import failure is UNVERIFIABLE, not red.
  - Build it like `test_flow_merged_prereq_on_line.py`: the `_prereq` :76, `_planned` :87, `_merge` :92, `_run` :147, `_held` :184 and `_built_on_line` :201 helpers, and the `StackFoldGit` fixture loaded by path at :46-49.
  - Do NOT pin the over-refusal limits (a base deleting or reverting its own post-cut change; a base editing a bundle's line): #894 changes them.
  - The existing tests named in the criterion are updated in the same patch.
- **Citations expected:** Do must cite path:line on `main` (`29717f1`) for every change. Peer callsites to mirror:
  - `integrate._take_in_base` (`template/src/pdca_harness/integrate.py:2100-2144`): `_in_line` :2113, `_merge` :2117-2118, its conflict / no-path wording :2119-2126, `_undone_paths` with `_reset_line` on raise :2127-2131, the removal reset and `_removed` naming :2132-2141.
  - The fold: the dry-run plan :598-613, the continue check :633-642, `fresh` / `start_ref` :643-651, `owners` :656-659, the bundle passes :668-748 and their error split :718-720, `_built_on_skipped` :749-752, the clash judgement :753-775, the all-skipped `continue` :776-777, the push :783-792.
  - The error classes :106 and :115; `_reset_line` :2333-2340; `_merge` :2357-2375.
  - The carry: its dry-run (`flow.py:2809-2813`), `foreign_commit` (:2837-2844), the fold call (:2871-2875) and its `except` (:2876-2881), the red re-gate hold (:2899-2901), the "carried" line (:2906-2908), `_CARRY_HINTS` (:2316-2321).
  - `_fold_lines` (`flow.py:2176-2240`) and the wave fold (:4881-4887).
  - The hold texts: #655 `off_line` (`flow.py:1472-1483`) and the #626 `after` sentence (:1424-1426).
  - The `_runnable` docstring (`flow.py:1230-1236`).
  - The docs (`docs/07-crosscutting.md:948-955`, :991-993, :1157-1171).
- **Prior-art check (triage cycles):** Re-run by affected path on 2026-12-08:
  - **Merged history:** `git -C ../pdca-harness log --oneline origin/main -- template/src/pdca_harness/integrate.py template/src/pdca_harness/flow.py docs/07-crosscutting.md template/tests/test_flow_merged_prereq_on_line.py template/tests/test_stack_squash_merge.py` shows #646 carry, #655 hold, #626 squash naming, #653 moved-branch refusal (`bbf13e3`), #912 `Rerun`, #926 no-PR hold, #844 `wave_mode = "none"` hold (`b2ee671`). None refreshes a continued line.
  - **Open PRs touching those paths:** #952 (this bundle's own round-5 draft, the two-attempt design, superseded by this re-plan), #966 (#894's guard, which builds on this one), #975 and #983 (merge-mode remark rounds, #922/#923: no carry code).
  - **Closed-unmerged since 2026-11-01:** #967 (#921, merge-mode remark round). None is prior art for the refresh.
  - **Earlier attempts:** the parent #654's three rejected rounds, and this bundle's rounds 1-6 (`iteration-v1..v6`), all built the refresh before the bundle passes. Round 6 was sent back to Plan for size, and for the C5 deletion advice. This brief changes the design (base merged last, no "safe to delete" claim) and does not re-attempt that one.
- **Supersedes:**
  - `docs/07-crosscutting.md:1157-1171` and the #655 hold text `flow.py:1480-1483` ("delete {branch} on origin, then re-run" as the only way out) — rewritten in this patch.
  - The "may … build {d.name} without that merge" sentences at `flow.py:1424-1426` and docs :991-993 — reworded in this patch.
  - Round 4's sign-off item 3 (base-origin "deleting loses no bundle's work" wording) — withdrawn at this re-plan (round-6 §9, 2026-12-08: C5 showed it false after a fast-forward and revert).
  - PR #648's "Known limits" entry (pdca-pdca `results/issue_646`) — superseded by the tracker comment at publish.
- **Conflicts with:** 740, 921, 922, 923
- **Ordering note:** This is child-1 of the #654 split. Sibling 894 `Depends on` this one, and its brief must be re-checked against this design: there is no two-attempt fold here, but the `integrate: refresh dropped — ` warning prefix it pins is kept. 740 (stack-mode docs), 921, 922 and 923 (merge-mode remark rounds in `flow.py`) are open or planned work sharing `flow.py` / `docs/07-crosscutting.md`; none builds on this one. 782, 843 and 844, conflicts in round 6, have since merged or closed, so they are on `main`.
- **Surfaces:** data
- **Difficulty:** high
- **Disposition hint:** likely-fix

Re-plan (2026-12-08, after round 6's iterate-to-Plan): the human chose one re-planned brief over a split. The sizing leaf found no clean seam in the round-6 design. Its size came from merging the base BEFORE the bundle passes, which forced a second attempt on the line as found, per-attempt state, stderr buffering and a `Rerun` copy. Rounds 1-4 were all spent on those. Merging the base LAST gives the same kept/dropped outcome for every round-6 leg except (iv-c), which needed the two attempts and is gone. It also leaves every bundle judgement on today's line. The round-6 §6 brief gaps are addressed as follows:
- **exception rules:** Scope **Failures**, and Cases (3) and the default rule;
- **#626 hold scope:** Scope **Hold texts**;
- **`test_stack_squash_merge` blast radius:** the criterion's run-reconciled list;
- **drifted citations:** re-pinned on `29717f1`;
- **C5:** leg (iii-b), with no safe-delete wording.

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

# Result — issue 893 / stack-refresh-continued-line-onto-current-base

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: Every leg uses the `StackFoldGit` real-git fixture with `gh` stubbed and drives `flow._drive_and_act` as `template/tests/test_flow_merged_prereq_on_line.py` does (`_run` :147-175). `old` means the line's tip on origin before the re-run. "**Dropped**" means all four of these hold:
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

Review #893 — Refresh a continued stack integration line before wave 0 so dependents can build on newly merged prerequisites without deleting the line.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief distinguishes a stale line from an unreadable merge and makes the kept, dropped and stopped outcomes falsifiable with real Git (`template/tests/test_flow_continued_line_refresh.py:270`, `template/src/pdca_harness/flow.py:1479`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production changes stashed, the same-batch re-run left the origin line at its old tip and held D for P's missing merge (`template/tests/test_flow_continued_line_refresh.py:280`, `gate-logs/C4-verify.log:307`). |
| C3 Change | PASS | The patch limits the change to pre-wave carry and its operator guidance. Ordinary wave folds still use the existing behavior (`template/src/pdca_harness/flow.py:2892`, `template/src/pdca_harness/flow.py:4908`). |
| C4 Verification (red→green) | PASS | The three changed-file suites produced 24 assertion failures with production stashed and passed all 159 tests after restore, matching the frozen run (`template/tests/test_flow_continued_line_refresh.py:282`, `gate-logs/C4-verify.log`). |
| C5 Causal adequacy | NEEDS-HUMAN | Decide whether to extend or defer the guard scope — when main already contains the old integration tip and then reverts W, I reproduced D building without W's file and no drop warning. With refresh disabled, D kept the file (`template/src/pdca_harness/integrate.py:2297`, `template/src/pdca_harness/integrate.py:2393`). |
| T1 Structure | PASS | The line is still built, pushed and re-gated under one lock, and failure to restore it stops the fold before push (`template/src/pdca_harness/flow.py:2241`, `template/src/pdca_harness/integrate.py:797`, `template/src/pdca_harness/integrate.py:2225`). |
| T2 Shape | PASS | The updated recovery docs passed the local lint, 76-page render, link audit and host link/ADR checkers, corroborating the frozen docs logs (`docs/07-crosscutting.md:1173`, `gate-logs/T2-docs.log`, `gate-logs/host-ci-docs.log`). |
| T3 Runtime | NEEDS-HUMAN | Confirm broad runtime coverage on a clean gate host — the frozen root and driver runs shared a publisher `PATH` mismatch, while both local runs hit a sandbox-helper trust failure that also reproduces pre-fix (`template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`, `gate-logs/T3-suite.log:5914`). |
| T4 Contribution | N/A | The contribution text is drafted after Check and audited at publish. A direct run declared the deferral, while the frozen silent exit 0 does not show a substantive audit (`template/src/pdca_harness/cli.py:1298`, `template/src/pdca_harness/publish.py:1422`, `gate-logs/T4-contribution.log`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep the recovery step on the promised warning line — a valid newline in a removed path split the warning in a real-Git run, so a reader consuming the prefixed line misses the recovery step (`template/src/pdca_harness/integrate.py:2232`, `template/src/pdca_harness/integrate.py:2257`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether saving a manual restart is worth making the base merge persistent before re-gating — if it introduces a red base, later carries remain blocked until the base is fixed or the line is replaced (`docs/07-crosscutting.md:1203`). |

- **C5 real-Git reproduction.** Carry W, whose branch adds `w.txt`. Cut another PR branch S from that integration tip. Merge W and then S into main, then revert W's merge. Main now contains the old integration tip but lacks `w.txt`. Reissue D with `Depends on: W`. With refresh enabled, W was reported carried, D built without `w.txt`, and no drop warning appeared. With refresh disabled, D built on the old tip with `w.txt` intact. The old tip itself becomes the cut point, leaving no pre-refresh path delta to protect. The brief excludes cut-point guard changes under #894, but its no-loss invariant does not make an exception for work already carried in this topology.
- **T5 real-Git reproduction.** Repeat the removal case at `template/tests/test_flow_continued_line_refresh.py:329` with a filename containing a literal newline, such as `line\nbreak.txt`. The old tip was preserved and D built on it, but the prefixed warning ended at `line` and the recovery instructions appeared on the next line.
- **Runtime evidence.** The frozen publisher test failed on a `PATH` value mismatch in both the driver run and the rendered slice. It passed in isolation locally with and without the patch. In each local 3,679-test driver run, the sole failure was trust of the installed sandbox helper. The local checkout has no prior-release tags, so Copier update compatibility was not rerun here. All five update cases passed in the frozen log (`gate-logs/T3-suite.log:67`).
- **Prior art and target.** The brief records the affected-path merged-history query and the closed and rejected work, including #967 and the earlier refresh-first attempts. The disposable target matched the patch, but contains only the synthetic base commit and no remote, so the prior-art search was checked against the brief's record rather than independently replayed (`brief.md:188`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_893 (continued-line refresh)

## Evidence (C4): attempted to refute, could not

- **Re-ran red→green myself:** `template/tests/test_flow_continued_line_refresh.py`.
  - On the patched tree, all 15 cases pass.
  - On a sandbox copy with the patch's `template/src` hunks reverse-applied, the same 10 cases fail, all on assertions. This matches `gate-logs/C4-verify.log`.
  - The 5 cases that pass before the fix are the ones the brief says are green today: (vi), (x), (xi), (v) with no refresh, and (viii) "not known to have".
- **The tests use production code, not a copy.** They drive `flow._drive_and_act` → `integrate.fold` → `_refresh` (`template/src/pdca_harness/integrate.py:801-803`, `:2177`) on real git.
- **(ix) is not a false pass.** Its `_reset_line` mock can only be reached from the refresh: the red leg shows nothing else calls it in that scenario.
- **(xi) pins the order.** A warning printed before the push (`integrate.py:810-820`) would fail it.

## Findings

- NEEDS-HUMAN [human] — **A kept refresh silently removes a carried bundle's work, a regression from today.** Cited: `template/src/pdca_harness/integrate.py:2219`, `:2393-2398`.
  - **When it happens:** `origin/main` already holds a commit on the line's first-parent chain, and `main` then reverts a bundle's work. Stack mode reaches this normally: a later wave's PR is cut from the line, carries every earlier branch, and opens against `main` (`docs/07-crosscutting.md:718`, `:1473`).
  - **Repro (real git, `StackFoldGit`, the new test's own helpers):**
    1. Batch `[W, D, E]`. W is finished; `fold([W])` leaves the line at `old`.
    2. D is published cut from `origin/<line>` and its PR is merged into `main` with a merge commit, so `main` contains `old`.
    3. `git revert <fix/W tip>` on `main`.
    4. A re-run drives E (`Depends on: W`).
  - **Patched tree:** the refresh is kept and no `refresh dropped` line prints. The pushed tip ≠ `old`, `w.txt` is absent from it, and E is COMPLETE, built on that tip.
  - **Production hunks reverted:** the tip keeps `w.txt` and E is built with W's work. So this patch causes the loss.
  - **Cause:** `_cut_point(before, base)` (`integrate.py:2393`) moves up to `old`, because `main` has it. W's path is then below the cut, `_changed(cut, before)` (`:2398`) never sees it, `undone` is empty, and the merge is kept.
  - **Why it matters:** this breaks the brief's invariant that a line never loses work a bundle put on it (#623). It is the same intent as legs (iii) and (iii-b): `main` took W's work and reverted it, but here it arrived through a stacked PR instead of W's PR or commit.
  - **Claims it falsifies:**
    - `docs/07-crosscutting.md:1183-1184` ("keeps that merge only when it is clean and takes no work off the line");
    - the `fold` docstring (`integrate.py:559-561`).
  - **Not listed as a limit:** `_undone_paths` does note "a revert of work below the cut point" as accepted (`integrate.py:2390-2392`). But neither `_refresh`'s Known limits (`:2196-2200`) nor the docs (`docs/07-crosscutting.md:1210-1222`) name it. Before this patch the carry never merged `main` into a continued line, so that limit could not drop a carried bundle's work.
  - **Why `[human]`:** the brief requires `_undone_paths` unchanged. Someone has to choose: (a) a refresh-specific check, such as judging from the cut of `start` (the tip the carry continued) or checking each carried head's paths survive; (b) moving it to #894; or (c) accepting it and documenting it as a limit, rewording :1183.

- NEEDS-HUMAN [human] — **Low priority (P3): after a kept refresh, the red re-gate's step ("delete the line") does not help when the base itself is red.** Cited: `template/src/pdca_harness/flow.py:2924-2928`, the `line` hint at `:2336`, and `docs/07-crosscutting.md:1210-1212`.
  - **Concrete case:** `main` is red.
    1. A re-run keeps the refresh, the re-gate is red, and W is held with the `line` hint ("delete {line} on origin … then re-issue").
    2. The operator deletes the line. The re-issue starts a fresh line from the same red `main` (`integrate.py:664`, where `_refresh` is skipped).
    3. The re-gate is red again, and the hold now gives the `open` hint ("get issue_W's PR open"), which does not apply.
  - **Docs:** :1211 says carries stay red "until your base is fixed or the line is deleted", which suggests deleting the line helps. It doesn't while the base is red.
  - **Why `[human]`:** the brief prescribes the `line` hint for (v). Changing that wording is a scope decision, so this is not a rebuild item.

## Notes (not routed)

- **Repeated text in the warning (cosmetic).** When `_undone_paths` raises, its `_out` error has no `cause`, so `exc.cause` is the whole message, already ending "check that checkout, then re-run" (`integrate.py:2290-2293`). The "a git step failed" warning (`integrate.py:2228-2230`) then says "check that checkout, then re-run" twice.
- **T3 red is not from this diff.** The only failure is `test_leaf_workspace_admission.PublisherLeafEnvironment` (PATH differs, `gate-logs/T3-suite.log:5914-5933`, the same in the root suite at :2106). It fails the same way on my pre-fix copy, and that module references neither `flow` nor `integrate`. It is an environment fault; T3 does not gate.
- **The non-UTF-8 path limit now applies to more runs.** It is the brief's documented limit: `_changed` → `UnicodeDecodeError` escapes `_refresh` (`integrate.py:2218-2222`) and `_carry_finished`'s `except IntegrationError` (`flow.py:2898`), so the run stops. Before, only the rare gone-branch `_take_in_base` path reached it. Now any refreshing carry whose `main` changed such a path since the cut does. Documented, so not filed.

## Attempted, could not refute

- **Push stays a fast-forward.** The refresh merge sits on the passes' tip, and a drop resets to `before`, which `_reset_line` checks (`integrate.py:2435-2442`).
- **Ordering.** The warning prints and `refresh.add` runs only after a successful push (`:819-822`).
- **Fold-stopping errors.** `IntegrationTreeError` and `_LineBroken` are re-raised (`:2226-2227`), and a reset failure inside the `_undone_paths` handler still propagates as `_LineBroken`.
- **Target keys match.** `took_base` uses `tgt`, the same `(repo, base)` key from `_fold_candidates` that `fold` adds (`flow.py:2816-2817`, `integrate.py:593-594`).
- **Dry-run.** A dry-run carry has start `auto`, so the conditional line prints (`:613`, `:625-628`); in-run folds pass `refresh=None`.
- **Base merged during the passes.** If `_take_in_base` already merged the base, `put` is True and no second merge is made (`:2208-2209`).
- **Edited tests.** The edits to `test_stack_squash_merge.py` and `test_flow_merged_prereq_on_line.py` match the brief's list. Each changed assertion reverses for the reason the patch gives, and none was dropped without a replacement.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_893 (stack-refresh-continued-line-onto-current-base)

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every citation is on the patched tree at `$PDCA_TARGET`.

**Overall:** I found no correctness bug in the production change. `integrate._refresh` (`template/src/pdca_harness/integrate.py:2177-2246`) runs at the point the brief names: after the all-skipped `continue` (`:797-798`) and before the push (`:808-818`). It never runs on a fresh line (`:801-803`). It prints its warning only after a successful push (`:819-820`). It reports the base as put only once pushed (`:821-822`). It re-raises `IntegrationTreeError` and `_LineBroken` (`:2226-2227`), and turns a plain `IntegrationError` into a dropped refresh. It reuses `_in_line`, `_merge`, `_undone_paths`, `_reset_line` and `_removed` and duplicates none of them. With `refresh=None`, the other `fold` callers are unchanged. In the carry, `based` is filled before `red` is read (`template/src/pdca_harness/flow.py:2891-2897`, `:2921-2928`), and its keys match `tgt`.

**Gate evidence:** T3 failed (`gate-logs/T3-suite.log`) in two tests, and neither traces to this diff:
- `test_render_and_run.test_render_then_slice` failed on a leaf's `overloaded_error 529`.
- `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` failed on a `PATH` difference.

The patch touches neither area. C4, C5, T2 and T4 pass.

## Findings

- NEEDS-HUMAN [impl] — `template/tests/test_flow_continued_line_refresh.py:443-457` (leg ix) does not test the undo that matters.
  - **What the test hits:** it mocks `integrate._reset_line` for the whole run on the conflict setup. The only call it reaches is `_refresh`'s reset after a conflict (`integrate.py:2225`). By then `_merge` has already put the tree back itself (`_reset_tree(wt, before)` inside `_merge`), so this second reset is a no-op.
  - **What is never tested:** the two undos that must actually remove a merge commit are never made to fail:
    - the reset after a clean merge that `_undone_paths` judged a removal (`:2225`, reached with `rc == 0`);
    - the reset when `_undone_paths` raises (`:2221`).
  - **Weak assertion:** `reset.assert_called()` (`:450`) only proves that some `_reset_line` call happened, not that it was the refresh's.
  - **Fragile:** dropping the redundant post-conflict reset, a natural simplification, would make this leg fail even though production behaviour would not change.
  - **Suggested fix:** drive (ix) on the (iii) removal setup (`_w_reverted_on_main`) and assert the mock's call arguments (`merged_in == "origin/main"`).
- NEEDS-HUMAN [impl] — The "a git step failed" drop has no test: `integrate.py:2228-2230` (a plain `IntegrationError` from `_rev`, `_in_line` or `_undone_paths`) and `:2245-2246` (`_merge` with rc≠0 and no conflicting path). Brief Cases (3) list this as a dropped refresh whose warning names the error. One leg would pin both the drop and the wording, for example with `integrate._undone_paths` mocked to raise `IntegrationError`.
- NEEDS-HUMAN [impl] — The warning can give the same step twice: `integrate.py:2229` wraps `exc.cause` and then appends "; check that checkout, then re-run." Errors from `_undone_paths`/`_cut_point` come through `_out` (`integrate.py`, `def _out`), which sets no `cause=`. So `cause` is the whole message, which already ends "a git step failed: check that checkout, then re-run", and the line reads "a git step failed (… a git step failed: check that checkout, then re-run); check that checkout, then re-run." This is P3 wording only. A fix could pass a short `cause=` from `_out`, though `_out` is shared, or trim the step from `cause` in `_refresh`.
- NEEDS-HUMAN [impl] — No test pins the reworded #626 `after` sentence (`template/src/pdca_harness/flow.py:1429-1433`). It is still reached from the `stale` and `reruns` branches (`:1443-1466`). The patch removed the only assertion that read it: `"starts from main, which has the merge commit"`, which was in the old `_assert_older_line_is_named` in `test_stack_squash_merge.py`. The surviving `reruns` assertion stops at "for that merge". This is the one hold text the brief changes that is now unpinned. One `assertIn` on "merges main into it before wave 0; only if it reports that refresh dropped" would pin it.
- Simplification (P3, no action required) — The post-conflict `_reset_line` at `integrate.py:2225` repeats the reset `_merge` already made. It is harmless, and it does check that HEAD is back at `before`, so I'm noting it rather than asking for removal. If it stays, a one-line comment saying it re-checks the tip would explain why it is there. That would also explain why leg (ix) depends on it (see the first finding).

Nothing else to report. I found no partial-state, persistence-order or lock regressions: the refresh runs under the fold's lock in the same tree, and nothing is written before the push.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Decide whether to extend or defer the guard scope — when main already contains the old integration tip and then reverts W, I reproduced D building without W's file and no drop warning. With refresh disabled, D kept the file (`template/src/pdca_harness/integrate.py:2297`, `template/src/pdca_harness/integrate.py:2393`).
- [x] T3 Runtime — Confirm broad runtime coverage on a clean gate host — the frozen root and driver runs shared a publisher `PATH` mismatch, while both local runs hit a sandbox-helper trust failure that also reproduces pre-fix (`template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`, `gate-logs/T3-suite.log:5914`).
- [x] T5 Judgment — Keep the recovery step on the promised warning line — a valid newline in a removed path split the warning in a real-Git run, so a reader consuming the prefixed line misses the recovery step (`template/src/pdca_harness/integrate.py:2232`, `template/src/pdca_harness/integrate.py:2257`).
- [x] Validation — fitness-to-purpose — Decide whether saving a manual restart is worth making the base merge persistent before re-gating — if it introduces a red base, later carries remain blocked until the base is fixed or the line is replaced (`docs/07-crosscutting.md:1203`).
- [x] **A kept refresh silently removes a carried bundle's work, a regression from today.** Cited: `template/src/pdca_harness/integrate.py:2219`, `:2393-2398`.
- [x] **Low priority (P3): after a kept refresh, the red re-gate's step ("delete the line") does not help when the base itself is red.** Cited: `template/src/pdca_harness/flow.py:2924-2928`, the `line` hint at `:2336`, and `docs/07-crosscutting.md:1210-1212`.
- [x] `template/tests/test_flow_continued_line_refresh.py:443-457` (leg ix) does not test the undo that matters.
- [x] The "a git step failed" drop has no test: `integrate.py:2228-2230` (a plain `IntegrationError` from `_rev`, `_in_line` or `_undone_paths`) and `:2245-2246` (`_merge` with rc≠0 and no conflicting path). Brief Cases (3) list this as a dropped refresh whose warning names the error. One leg would pin both the drop and the wording, for example with `integrate._undone_paths` mocked to raise `IntegrationError`.
- [x] The warning can give the same step twice: `integrate.py:2229` wraps `exc.cause` and then appends "; check that checkout, then re-run." Errors from `_undone_paths`/`_cut_point` come through `_out` (`integrate.py`, `def _out`), which sets no `cause=`. So `cause` is the whole message, which already ends "a git step failed: check that checkout, then re-run", and the line reads "a git step failed (… a git step failed: check that checkout, then re-run); check that checkout, then re-run." This is P3 wording only. A fix could pass a short `cause=` from `_out`, though `_out` is shared, or trim the step from `cause` in `_refresh`.
- [x] No test pins the reworded #626 `after` sentence (`template/src/pdca_harness/flow.py:1429-1433`). It is still reached from the `stale` and `reruns` branches (`:1443-1466`). The patch removed the only assertion that read it: `"starts from main, which has the merge commit"`, which was in the old `_assert_older_line_is_named` in `test_stack_squash_merge.py`. The surviving `reruns` assertion stops at "for that merge". This is the one hold text the brief changes that is now unpinned. One `assertIn` on "merges main into it before wave 0; only if it reports that refresh dropped" would pin it.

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
- (empty is the common case)
- issue_893 sign-off: silent-loss finding (C5 / adversary #1) deferred to #894 — add the stacked-PR topology as a named leg there: a PR cut from the line merges into main (main contains the old line tip), then main reverts W; today the kept refresh drops W's file with no warning and still prints `carried issue_W`. Land #894 with/soon after #893.
- issue_893 follow-up: missing tests — leg (ix) should fail the undo after a clean-but-removing merge (drive on `_w_reverted_on_main`, assert `_reset_line` args), add a leg for the "a git step failed" drop (`_undone_paths` raising `IntegrationError`), and pin the reworded #626 `after` sentence.

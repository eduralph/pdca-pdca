# Result — issue 893 / stack-refresh-continued-line-onto-current-base

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: On the `StackFoldGit` real-git fixture with `gh` stubbed, driving `flow._drive_and_act` as `template/tests/test_flow_merged_prereq_on_line.py` does. **(i) Main case:** an earlier run of batch `[W, D]` left `pdca-integration/main-r<key>` on origin with W's head on it; P's PR then merged into `main` with a merge commit (`_merge`, test :92); the re-run drives D (`Depends on: W`, `Depends on (merged): P`, `Stacks on: W`) with the line still on origin, nothing deleted → stderr has `carried issue_W`; D is built (COMPLETE) on a line tip `t` such that `origin/main`'s tip is an ancestor of `t`, the line's previous tip `old` is an ancestor of `t`, `t != old`, and the fold pushed without force (`old` still reachable from `origin/<line>`); no line of stderr holds D for P ("does not have that merge" is absent). **(ii) Textual conflict:** `main` edits a file so the base does not merge onto the line (a real conflict) → ONE stderr warning names the line, `origin/main`, the conflicting path(s) and the step (update the PR branch that changed those paths on the line from `origin/main`, then re-run); the line's tip on origin after the run has `old` as an ancestor and NOT `origin/main`'s tip (unless a carried branch itself brings it in); a dependent that builds today still builds (E with `Depends on: P` whose head is on the line, as `test_a_carried_prerequisite_whose_head_is_on_the_line_counts` :291-311 builds it); a dependent the #655 check holds is held with the #655 message. **(iii) Would remove work:** W is on the line; `main` merged W's PR with a merge commit and then reverted it (the fixture's `_revert_on_main`, `test_integrate_stack_bases.py:463`) → the refresh is dropped with ONE warning naming the path and W (the path/bundle naming of `_removed`, `integrate.py:1584-1595` — NOT the `_take_in_base` sentence at :1572-1578, which says the run is not building and W's branch is gone, both false here) and the step for a removal (below); W's file is still on the tip the run builds on; the carry's result is today's. **(iv) A carried branch the refresh would leave off:** W merges onto the line as found but conflicts with the refreshed line (main changed a file W changed, incompatibly) → the refresh is dropped, ONE warning names W, `origin/main`, the path and the step (update W's PR branch from `origin/main`, resolving the conflict, then re-run); W is carried and D built exactly as today (same tip the carry would push today). **(iv-b) A skip the refresh did not cause:** `clean = [W, X]`, X's branch conflicts with the line as found AND with the refreshed line, W merges on both → the refresh is KEPT (D built on a tip with `origin/main`), X is held with its own reason (the #694 clash text), and NO refresh warning is printed. **(iv-c) A #672 hold inside the refreshed attempt:** `clean = [W, V]`, V's branch was cut from W's and holds W's work; W conflicts only with the refreshed line → the refreshed attempt skips W and takes V back off (#672); the found-line attempt takes both → the refresh is dropped, W and V are carried, D is built on today's tip, ONE warning names W (the bundle left off) and not V; the caller's `skipped`/`holds` hold nothing from the abandoned attempt (no "built on W" hold is printed for V). **(v) Red re-gate after a kept refresh:** with `regate_between_waves` and `gates.run_integration` stubbed red → the carried ids are held with a text that still contains `re-gate` and `{line}`, now says this run merged `origin/main` into the line before the re-gate, and gives the `line` hint's step (`delete {line} on origin … then re-issue`, `flow.py:1454-1455`) instead of `open`'s; the line on origin is at the pushed tip (no other fold of that target runs in this test). **(vi) Line already current:** `origin/main`'s tip is already an ancestor of the line → no new commit; tip unchanged; no warning. **(vii) Dry-run** (stub publisher, `flow.py:1871-1874`): the carry's printed plan has a line naming the merge of `origin/main` into the line, worded as conditional like the `auto` plan at `integrate.py:566-568` ("if origin has it and it is behind"); nothing is pushed; a wave fold's dry-run plan (`_fold_lines(dry=True)`, `flow.py:3504-3507`, driven as `test_flow_resume_stack_prereqs.py:331` drives a dry run) has NO such line. **(viii) Hold text:** the #655 hold line (`flow.py:931-942`) still contains the substring `delete {branch} on origin, then re-run` (the shared `_held` helper, test :184-199, and its callers :232, :240, :269, :277 pass unchanged), and in the `does not have` case now says that a re-run with the same ids brings `{branch}` up to date with `{base}` before wave 0 and builds `{d.name}` when the line then has the merge, and that the delete step is for when the run reports that refresh dropped (that warning line gives the step for its cause); the `is not known to have` case (`flow.py:933-934`, tests :269/:277) keeps today's wording. **(ix) A drop that cannot be made:** `integrate._reset_line` mocked to raise `integrate._LineBroken` while the refresh is being dropped → the fold stops (nothing pushed, origin's tip unchanged), every clean id is held through `flow.py:1917-1921` as a failed fold holds them today, and the run goes on. **(x) A re-run with no carry:** D with only `Depends on (merged): P` (no plain `Depends on` to a finished id), held in run 1 on a line cut before P's merge → the re-run has no carry, so the target's first fold starts fresh from `origin/main` (force-pushed, as today) and D builds: no refresh, no warning. **Existing tests that change (update them in this patch; the C4 gate runs every changed `template/tests/*.py` in both legs, and T3 runs the whole suite):** `test_flow_merged_prereq_on_line.py` :315-330 — the middle re-run (line still on origin) now builds D on a tip with `merge_oid["P"]`, `fix/W` and `old` as ancestors; the delete step is no longer needed (rename, or keep as "deleting the line still works"); :291-311 — `assertEqual(tip, old)` (:308) and `assertFalse(_ancestor(merge_oid["P"], tip))` (:310) become: `old` is an ancestor of `tip`, `tip != old`, `merge_oid["P"]` IS an ancestor; D and E still build; its header docstring :11-14 ("the line does not follow the base … so the line is deleted on origin first") is rewritten. `test_stack_squash_merge.py` — every case whose re-run continues an origin line after P's squash moved `main` now finds the merge commit on the refreshed line, so `stale` (`flow.py:907-914`) is empty and the hold gives the plain drop step with no `delete {line}`: `_assert_older_line_is_named` (:1272-1284) and its three callers (:1286-1293), :1295, :1303 (the first hold no longer asks for the delete; the drop alone builds on the merge), :1318 and :1486 and :1572 (pinned negatives — D is now built on a tip that HAS `oid`; invert them, they pin the docs' new sentence), :1529 (the last assert, `# hence the step`, flips to True), :1589 (only the other line's "if it is there" step remains; the `Naming issue_O too … as well` sentence from `stale and carryable` goes), :1616 (E's hold no longer asks to delete `line`), :1778 (no delete, and the "which has the merge commit" phrase is not in the plain step). Unchanged by this reading, and worth confirming by running the suite: :1333, :1353, :1383, :1424, :1443-1466, :1467, :1501, :1510 (asserts only `re-gate` and the not-checked step), :1521, :1677, :1689, :1705, :1751, :1787; every case in `test_flow_resume_stack_prereqs.py`, `test_flow_reissue_after_conflict_hold.py`, `test_flow_cross_wave_fold_holds.py` and `test_flow_dependency_scoped_bases.py` (there `main` moves only before a fresh line or inside a run, never before a continued carry). This list comes from reading, not from a run: reconcile it against `cd template && PYTHONPATH=src python3 -m unittest discover tests` on the patched tree and say in build-notes which cases moved.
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
- C4 Verification (worktree mismatch): fail — issue_893: lane pdca-harness.pdca-wt is busy (another Do or gate run holds it) — refusing to reconstruct under a live run; retry when it finishes.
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

Review of #893, which refreshes a continued stack-mode integration line from the current base before wave 0 without discarding carried work.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines success for the dependent and a falsifiable fallback that preserves the old line when the refresh would undo work (`brief.md:4`, `brief.md:8`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, D was held again because its continued line lacked P’s merge. All 180 tests executed and 46 failed on assertions (`template/tests/test_flow_continued_line_refresh.py:288`, `review-red.log:666`). |
| C3 Change | PASS | The patch matches the supplied target and confines the refresh to pre-wave carry, leaving ordinary wave folds opted out (`template/src/pdca_harness/flow.py:2032`, `template/src/pdca_harness/flow.py:2694`). |
| C4 Verification (red→green) | NEEDS-HUMAN | Retry the deterministic gate once the lane is free — it stopped before worktree reconstruction and supplied no log, although the exact local patch passed all 180 tests after restoration (`check-gates.json:37`, `review-green.log:334`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Correct the deletion advice after a carried change is fast-forwarded into the base and reverted — following the warning made a dependent build without the prerequisite’s file (`template/src/pdca_harness/integrate.py:2460`, `template/src/pdca_harness/integrate.py:2683`, `review-attribution.log:4`). |
| T1 Structure | PASS | The change belongs in the shipped harness modules and the new real-Git regression is discoverable in the existing suite without new registration (`template/tests/test_flow_continued_line_refresh.py:46`, `AGENTS.md:37`). |
| T2 Shape | PASS | The diff whitespace check, changed Python syntax checks, docs lint, link and ADR scanners, and site link audit passed (`.github/workflows/docs-check.yml:40`, `review-scanners.log:12`, `review-docs-lint.log:1`). |
| T3 Runtime | NEEDS-HUMAN | Confirm the full runtime suite on a host with trusted `bwrap` — the source and rendered suites each had the same installed-copy test failure, independently reproduced on the pre-fix source (`template/tests/test_leaf_sandbox_install.py:1299`, `review-suite.log:2358`, `review-root-suite.log:1583`, `review-host-baseline.log:10`). |
| T4 Contribution | N/A | Commit and PR text do not exist at this beat. Their contribution audit belongs at publish (`template/pdca.toml.jinja:1147`). |
| T5 Judgment | NEEDS-HUMAN | Confirm current prior art by affected path and decide whether to keep this as one slice — the recorded search covers only three of seven paths and the 150 KiB patch exceeds the shipped 100 KiB size backstop (`brief.md:14`, `template/src/pdca_harness/size_signal.py:72`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether append-only refresh with fallback and re-gating after push meets operators’ needs — a red base can keep the continued line red until the base is fixed or the line is replaced (`docs/07-crosscutting.md:1214`). |

### C5 finding

I used the same real-Git fixture as the new regressions, with `gh` stubbed as specified. W added `w.txt` and was folded onto the line before main fast-forwarded to W and reverted that commit. The next carry kept `w.txt` on the old line but claimed the file came from the base and deleting the line would lose no bundle work. I followed that advice on the fixture’s bare origin. The next dependent built with W marked carried and W’s commit still reachable, but without `w.txt` (`review-attribution.log:1`, `review-attribution.log:2`, `review-attribution.log:4`, `review-attribution.log:5`).

The attribution walk excludes first-parent base commits, which can include a bundle’s own commit after a fast-forward. An empty owner list therefore does not establish that the work came only from the base. Reserve the safe-deletion advice for an established base-only case and cover the fast-forward/revert case without changing the #894 cut-point mechanism. The existing revert fixture uses a merge commit and does not exercise this exclusion (`template/src/pdca_harness/integrate.py:2683`, `template/src/pdca_harness/integrate.py:2711`, `template/tests/test_flow_continued_line_refresh.py:345`, `docs/07-crosscutting.md:1183`).

### Evidence limits

- The frozen input contains no `gate-logs/worktree-mismatch.log` and the row has no `log` key. The only recorded failure was a busy lane. I stashed the production and docs hunks in the disposable target, kept the same three changed test modules in both legs, then popped the stash and checked the supplied diff against the restored target. The central green test verifies both the old line and the new base are ancestors and the push is unforced (`check-gates.json:33`, `review-red.log:666`, `review-green.log:334`, `template/tests/test_flow_continued_line_refresh.py:290`, `template/tests/test_flow_continued_line_refresh.py:300`).
- The template suite executed 3,613 tests with one failure and 18 skips. The rendered suite executed 3,613 with the same failure and 28 skips. The installed `bwrap` was owned by UID 65534, while the unchanged trust check requires root ownership. These are not clean full-suite runs and the failure is not introduced by the patch. Prior-release Copier update also skipped because this disposable target has no release tags (`review-suite.log:2367`, `review-root-suite.log:57`, `review-root-suite.log:1592`, `template/src/pdca_harness/leaves.py:621`).
- The brief records a merged-history and closed/rejected-work search for `flow.py`, `integrate.py`, and `docs/07-crosscutting.md`, including the three rejected parent attempts. I ran `git log` by all seven affected paths. The disposable checkout exposes only its synthetic base commit and no remotes, so it cannot independently confirm the current history or closed PRs, and the brief does not record a check for `merged.py` or the three changed test files (`brief.md:14`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_893 (refresh a continued stack line onto the current base)

**Verdict: I could not refute the fix.** I re-ran the red→green proof myself and attacked the two-attempt fold, the stderr buffering, the `Rerun` copy/adopt that is new in this rebuild, and the hold texts. No input broke it. The only item for the human is the gating C4 red. The lane was busy, so that red is an environment fault, not evidence against the patch.

**Grounding note.** `$PDCA_TARGET` is detached at `3abc3af`. That lane is the one another run holds (C4's reason), and it already carries an older #893 build (`d62b167`) plus #894 (`64e9c75`), so this patch does not apply there. The patch's base blobs (`flow.py` d041aed, `docs` fbdde78, `integrate.py` 34647a9, `merged.py` 1d18431, the two test files) all match `cce6652`, which is an `origin/main` commit. I took that tree with `git archive` (read-only) into my sandbox and applied `patch.diff`. Every `path:line` below is the post-image of `cce6652` + `patch.diff`.

- NEEDS-HUMAN [human] — **The C4 red is an environment fault, so the gate verdict is provisional.** `check-gates.json` row C4 says `lane pdca-harness.pdca-wt is busy … refusing to reconstruct under a live run`, and no `gate-logs/` were frozen. I reproduced C4 and T3 on `cce6652` instead:
  - **Red leg** (production hunks reverted, the three changed test files kept): 46 FAILs, 0 ERRORs, so every module imported. The only new tests that pass on red are the ones the brief says should: (vi) `test_a_line_that_has_the_base_gets_no_new_commit`, (x) `test_a_re_run_with_no_carry_starts_the_line_fresh_with_no_refresh`, and the `is not known to have` wording, `test_a_line_not_known_to_lack_the_merge_keeps_the_delete_step_alone`.
  - **Green leg:** 180/180.
  - **Full suite:** 3613 tests, 3 failures. Two are in `test_settings_permissions` and one in `test_leaf_workspace_admission`. They fail the same way on the unpatched base because they read repo files outside `template/`, which my extract left out.
  - **Current `origin/main` (`10f2ae2`):** the patch applies cleanly and the suite gives the same result (3661 tests, the same 3 failures).

  C4 should be re-run when the lane is free; I expect it to pass.
- **Attempted: a test that only mirrors production. Could not.** `template/tests/test_flow_continued_line_refresh.py:196-227` drives the real `flow._drive_and_act`. It wraps `integrate.fold` only with a pass-through hook (:203-208) and stubs just `gh` (`subprocess.run`), `_drive_wave`, `_publish_bundle` and `draft_texts`. The git work is real, on the `StackFoldGit` fixture. Leg (i), at :272-303, asserts every part of the criterion: `main` is an ancestor of the tip, `old` is an ancestor, `t != old`, exactly one new commit (`pdca-integrate: origin/main (brings … up to date)`), no `--force` push, and no `does not have that merge` in stderr. Leg (ix), at :1026-1035, asserts that the `_reset_line` mock was hit (`broken.called`), as the brief requires.
- **Attempted: state leaking from the attempt that is thrown away. Could not.**
  - `held_out` is still a closure shared by both attempts (`integrate.py:869-883`), but the carry never passes it (`flow.py:2694-2698`), so `ours` is always False there.
  - `moved` is shared, but both attempts write the same value, since it reads only `read` and `pr` (`integrate.py:859-861`).
  - **New in this rebuild:** each attempt records into `rerun and rerun.copy()` (`integrate.py:952-953`, `:969-970`), and only the attempt that stands is adopted (`:983-984`). `Rerun` defines no `__bool__` or `__len__` (`integrate.py:2182-2225`), so an empty record is still copied, never aliased.
  - A #626 squash stop is decided by `_carries` on the head, against the line and against the base (`integrate.py:2113-2142`). A squash-merged head is on neither, refreshed or not, so a stop fires in both attempts or in neither, with the same message.
- **Attempted: output of the discarded attempt reaching stderr. Could not.** No function on the pass path calls `print` directly any more (`_merge_published`, `_gone_branch`, `_keep_merge`, `_hold_work`, `_work`, `_built_on_skipped`, `_squash_merged`). `_take_in_base` and `_gone_branch` now use `_say` (`integrate.py:2114`, `:2416`). The host-read failure goes through `merged.SAY` (`merged.py:189-196`). `merge_and_head` and `_pr_view` print nothing (`merged.py:210-263`). `merged.is_merged` and `merged.merged_into` do print, but `integrate.py` never calls them.
- **Attempted: pushing a base merge that was never checked for removed work. Could not.** `passes()` never checks out `begin` itself, so every drop path must leave HEAD at `before`, and each does:
  - a conflict, through `_merge`'s `_reset_tree` (`integrate.py:2771`);
  - a removal or a failed check, through `_reset_line` (`:2735-2737`), which raises `_LineBroken` unless HEAD really is back at the tip;
  - `_reset_tree` itself raises `IntegrationTreeError` if it fails (`:3273-3278`).

  `conflicting` is now recorded without the `clashes is not None` guard (`:887-888`), but its only consumer is still guarded (`:999`), so the wave folds behave as before.
- **Attempted: the next re-run distrusting a refreshed line. Could not.** `foreign_commit` lists with `--no-merges` and excludes everything reachable from `base_ref` (`integrate.py:315-316`). The refresh merge commit and the base commits it brings are therefore accounted for. Two consecutive re-runs with a kept refresh are exercised at `test_flow_continued_line_refresh.py:372-400`.
- **Attempted: the hold text. One imprecision, not raised as a finding.** The wording is the brief's and the outcome is right. At `flow.py:1445-1452` the `does not have` hold says the re-run "brings {branch} up to date with {base} before wave 0 (… starting from {base} when origin has none)". A re-run with no carry (case (x)) instead starts the line fresh at its first fold, even though origin has the line. D still builds on a line that has the merge, which is what the sentence promises.
- **Informational, outside this diff: sibling #894 needs its own rebuild.** The lane's #894 change (`8268424..64e9c75`) applies cleanly on top of this rebuild. But one of its tests fails there: `test_flow_continued_line_refresh_guard.py::test_x_a_rewritten_branch_is_folded_work_no_bundle_is_named_for`. The cause is #653's moved-branch refusal (`6e3dc01`, which is in `cce6652` and not in lane `3db1eca`): it now holds W with "not the PR head that was judged". That comes from main moving on, not from this patch. It is a step for #894's rebuild, not a defect in #893.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_893 (stack refresh of a continued line), round 6

**Grounding.** `$PDCA_TARGET` (`pdca-harness.pdca-wt`) is held by another run: its HEAD is at an older base (43b112c) with uncommitted changes that are not in this patch. That is also why C4 reports `worktree-mismatch` / "lane … is busy". So I did not cite from that checkout. I applied `patch.diff` to `git archive origin/main` (10f2ae2, which has #952) in my scratch directory. It applied cleanly. Every `path:line` below refers to that base+patch tree.

**Gate stand-in (C4/T3 could not run):** on that tree, `test_flow_continued_line_refresh`, `test_flow_merged_prereq_on_line` and `test_stack_squash_merge` pass (180 tests, OK). The full suite gives 3661 tests with 1 failure, `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets`. That failure also happens on unpatched `origin/main` and comes from the environment, so it is not caused by this diff.

**Round-4 sign-off items:** all three are addressed.
1. The found-line `checkout -B` now runs before `kept.said = []` (`template/src/pdca_harness/integrate.py:964-967`). The test is `test_a_fold_that_stops_leaving_the_refreshed_line_says_what_it_heard`.
2. The warning now prints after the push (`integrate.py:1055-1060`). The idle path says "pushes nothing", and a refused push goes through `_Kept.stopped` and says "stops … pushes nothing". The test is `test_a_refused_push_after_a_dropped_refresh_says_the_fold_stops`.
3. When `whose` is empty and every owner was read, the removal warning gives the base-origin wording (`integrate.py:2461-2467`). The docs are updated, and the test is `test_a_file_the_base_added_then_deleted_is_said_to_come_from_the_base`.

## Findings

Correctness lens: I traced the two-attempt fold (`integrate.py:927-987`) case by case:
- base already in the line (`behind` False);
- the first read fails (`behind` None, then re-read at `:1028-1035`);
- the refresh is dropped inside `_refresh_line`;
- attempt B raises a plain `IntegrationError` (`on is None`);
- B leaves off a superset of what A leaves off, or the same set;
- a tree or line error in either attempt;
- the all-skipped `idle` path;
- the refused push.

I also checked these pieces:
- `tgt`/`(repo_spec, base)` keying of `refreshed` against `flow.py:2704-2734`.
- The `Rerun` copy and `adopt` isolation. `Rerun` defines no `__bool__`/`__len__`, so `rerun and rerun.copy()` always copies.
- The per-target `scope` that `_Kept.stopped` is pushed onto (`integrate.py:775`, `:933`).
- `_merge` resetting the tree before `_last_changed` reads it (`integrate.py:2772`).
- That the comprehension-scoped `known` in `flow.py:1418-1473` does not leak.
- The carry dry-run start being `auto`, so the plan line prints (`integrate.py:748-749`, `:755-757`).

I found no bug that this diff introduces.

Reuse and simplification lens. These are P3 nits only, none of them blocking, and neither needs a human:

- `template/src/pdca_harness/integrate.py:834`: inside the nested `passes`, the local `kept: list[tuple[str, str]]` (the wave's merged bundles) has the same name as the enclosing `kept = _Kept(...)` (`:928`) that the code right after the call uses. Python scoping keeps it correct, because `passes` assigns it and so it is a local. But in a 180-line block where both meanings sit within a screen of each other, the shared name is a trap for the next editor. Renaming one of them (for example `wave_kept`) would remove it. This is a nit; fix it only if the patch is touched again.
- `template/src/pdca_harness/integrate.py:888`: `conflicting[d.name]` is now recorded whether or not `clashes` was passed, because the old `clashes is not None` guard is gone. The change is correct and needed, since `_left_off` (`:1004-1020`) reads `on.conflicting` to name the bundle and its files. Its only consumer that writes to `clashes` is still gated at `:999`. I note it only so nobody "restores" the guard and silently breaks the (iv) warning's file list.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C4 Verification (red→green) — Retry the deterministic gate once the lane is free — it stopped before worktree reconstruction and supplied no log, although the exact local patch passed all 180 tests after restoration (`check-gates.json:37`, `review-green.log:334`).
- [ ] C5 Causal adequacy — Correct the deletion advice after a carried change is fast-forwarded into the base and reverted — following the warning made a dependent build without the prerequisite’s file (`template/src/pdca_harness/integrate.py:2460`, `template/src/pdca_harness/integrate.py:2683`, `review-attribution.log:4`).
- [ ] T3 Runtime — Confirm the full runtime suite on a host with trusted `bwrap` — the source and rendered suites each had the same installed-copy test failure, independently reproduced on the pre-fix source (`template/tests/test_leaf_sandbox_install.py:1299`, `review-suite.log:2358`, `review-root-suite.log:1583`, `review-host-baseline.log:10`).
- [ ] T5 Judgment — Confirm current prior art by affected path and decide whether to keep this as one slice — the recorded search covers only three of seven paths and the 150 KiB patch exceeds the shipped 100 KiB size backstop (`brief.md:14`, `template/src/pdca_harness/size_signal.py:72`).
- [ ] Validation — fitness-to-purpose — Decide whether append-only refresh with fallback and re-gating after push meets operators’ needs — a red base can keep the continued line red until the base is fixed or the line is replaced (`docs/07-crosscutting.md:1214`).
- [ ] **The C4 red is an environment fault, so the gate verdict is provisional.** `check-gates.json` row C4 says `lane pdca-harness.pdca-wt is busy … refusing to reconstruct under a live run`, and no `gate-logs/` were frozen. I reproduced C4 and T3 on `cce6652` instead:
- [ ] C4 Verification (worktree mismatch) FAILED (gating) — issue_893: lane pdca-harness.pdca-wt is busy (another Do or gate run holds it) — refusing to reconstruct under a live run; retry when it finishes.
- [ ] **The default rule and the "other exception" rule give opposite answers for git failures.** Case (3) says only `_undone_paths` raising `IntegrationError` drops the refresh, and "Any other exception → propagates". The default rule says "anything not listed drops the refresh". These failures fit both rules:
- [ ] **The drop-and-redo leaves the fold's multi-pass state unsaid.** Case (4) says "dropped, redone on the line as found", and Scope says "After the bundle passes… redo the bundle merges". `fold` holds per-pass state the brief never assigns:
- [ ] **The recovery step after a dropped refresh is not per cause, and for leg (iii) it loses the work the brief's invariant protects.** Scope's hold text says that if the refresh is dropped, "update the conflicting PR's branch from `{base}` or delete `{branch}` on origin, then re-run". That wording only fits a conflict.
- [ ] **The new hold text makes promises the code paths behind it do not keep, and sibling texts stay stale.** Scope rewrites only `flow.py:933-942`.
- [ ] **The dry-run cells do not fit the stated mechanism.** Scope says the refresh is "turned on only by the carry's `_fold_lines` call (`flow.py:1913-1916`)" and that the dry-run "prints the base merge in the plan". The dry-run does not use that call:
- [ ] **A red re-gate leaves a refresh in place that nothing can undo, with advice that does not fit.** Leg (v) keeps the pushed refresh and holds the carried ids with today's text and the `open` hint (`flow.py:1936`).
- [ ] **Base-state cells: a rewritten base, and a base remote that is not `origin`.**
- [ ] **Line citations have drifted on the target, which matters because Do must cite path:line.** Scope places the refresh by line number, but these differ on the target:
- [ ] **The brief's test blast radius is wrong: at least eight more tests in another file pin the behaviour it changes.** The criterion says "**Two existing tests change**", and Do and the C4 gate will trust that. `template/tests/test_stack_squash_merge.py` drives the same shape: an earlier run's line, then a squash-merge moves `main`, then a re-run carries onto the line, and a clean refresh puts the merge on the line.
- [ ] **Hidden second behaviour change: the #626 squash-merge hold and its docs change too, and the brief does not scope them.** The brief treats the refresh as a #655 fix and rewrites only the hold at `flow.py:933-942` and the docs at `docs/07-crosscutting.md:806-813` and :949-958. The same refresh also changes the "drop the edge" path:
- [ ] **A kept refresh can make a green carry red with no way back, and the hold gives the wrong step.** Cases (6) and leg (v) keep the refreshed line after a red re-gate, because `_fold_lines` re-gates after the push (`flow.py:1369-1381`). This conflicts with the brief's own promise that "nothing the carry does today for a case the refresh does not touch changes".
- [ ] **The "drop on any skip" rule blames the refresh for skips it didn't cause.** Scope and case (4) drop the refresh if "any bundle of `clean` was skipped on the refreshed line", with a warning that it is "the bundle left off". The fold also skips for reasons unrelated to the base: a gone branch whose PR isn't merged (`integrate.py:1440-1444`), or a branch that conflicts with the line as found.
- [ ] **"Redo the bundle merges" under-specifies a fold that keeps per-attempt state, and only part of that state is tested.** `integrate.fold` fills the caller's `skipped`, `holds`, `clashes` and `carried` in place (:678, :669-696, :727, :748). It also keeps `dropped`, `failed`, `work` and `conflicting` locally (:626-630), and its #672 restart goes back to `start_ref` (:701).
- [ ] **Several line citations don't match the target source, although the brief requires Do to mirror them.** In `template/src/pdca_harness/integrate.py`:
- [ ] **The tracker record and the dependency declarations could not be checked, so the human must judge the thread.** This sandbox holds only `brief.md`: there is no `notes.json`, `sources/` or `dependency-state.json`. As a result:
- [ ] size backstop — this slice is behaving oversized: patch is 150 KB (threshold 125 KB); 5 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): size backstop (150 KB, round 6): split in re-plan; C5 deletion advice after fast-forward+revert; brief gaps: exception rules, #626 hold scope, test_stack_squash_merge blast radius, drifted citations
- By / date: Eduard R. / 2026-12-08

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 15 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

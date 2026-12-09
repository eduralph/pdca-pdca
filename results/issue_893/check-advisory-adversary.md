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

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

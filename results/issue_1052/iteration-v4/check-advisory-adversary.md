# Adversarial review: issue_1052 (builder-gate-input-integrity), iteration 4

Lines are cited on the patched tree at `$PDCA_TARGET` (git 2.53.0, Python 3.14). I copied the tree into my sandbox to run experiments, so nothing ran against the target itself, apart from one test run noted at the end.

## Finding

- NEEDS-HUMAN [impl] — **A smudge filter that a builder plants in its lane's own `config.worktree` still runs as the driver once a driver is killed mid-build. Severity P2.**
  - **Why the checks miss it.** `_lane_git_dir` (`template/src/pdca_harness/worktree.py:224`) checks the lane's `.git`, `commondir`, `gitdir`, `HEAD` and `reftable`. It never reads `<common>/worktrees/<lane>/config.worktree`, which is in the lane git dir #1054 grants the builder. Git reads that file whenever `extensions.worktreeConfig=true`, which `git sparse-checkout init` sets. The only pre-launch check is the #1029 hold (`leaves.py:4691`). For the lane, it tests only `core.worktree` (`_moves_work_tree`, `leaves.py:4182`), so a `filter.<x>.smudge` or `core.attributesFile` there passes. In a live driver, #1029 puts the file back after the builder. After a SIGKILL, nothing does, and the next Do records the planted file as the launch state, so it stays.
  - **Reproduced on the patched code.**
    1. Make a repo with `extensions.worktreeConfig=true` and a lane `proj.pdca-wt` made by `worktree add --detach`.
    2. Write into the lane git dir an `attrs` file holding `* filter=x`.
    3. Write a `config.worktree` holding `[filter "x"] smudge = sh -c 'touch MARKER && cat'` and `[core] attributesFile = <gitdir>/attrs`.
  - **Result.**
    - `leaves._scan_git(..., made=False)`, the hold before Do, passes.
    - `worktree._reset(wt, base, "-ffdq")`, as `ensure` and `rebuild_for_gate` call it, returns True and `_not_base` returns `''`. `MARKER` is written by the plumbing `read-tree --reset -u` at `worktree.py:418`.
    - `worktree.sweep_lane(wt)` (`worktree.py:1185`) returns `(True, '')` and also writes `MARKER`.
  - **Who runs it.** The next Do's reset, any gate read in that lane and the end-of-flow sweep all run a builder-chosen command outside every sandbox.
  - **What it contradicts.** The brief's invariant (2), "honours no builder-writable lane state". The patch's own claim, "Nothing a builder can write in its lane drives the driver's git" (`docs/04-do.md:471`). The killed-driver residual (`docs/04-do.md:621`), which says only that HEAD and porcelain git are exposed.
  - **Suggested fix.**
    - Have `_lane_git_dir` refuse a lane whose `config.worktree` holds any setting other than sparse-checkout's. #1029's `_settings` / `_inert` already parse these. Every lane git call goes through `_lane_git_dir`, so this one check covers all the call sites.
    - Alternatively, treat an unsettled `<lane>.launch` as "no check ran" and run no git in that lane until the operator removes it.
    - Either way, add a red cell like the brief's `.git` / `commondir` smudge cell.
    - If the human rules this belongs to #1029 or #1054 instead, the docs claim at `:471` and the residual at `:621` still need correcting.

## Attempted refutations that failed

- **Red→green evidence holds.**
  - With the fix, all 42 tests pass.
  - With `template/src` reverted to the base, 39 of 42 tests fail, 96 failures counting subtests.
  - The 3 that pass on the base are designed guards: the never-detached put-back guard (`test_gate_input_integrity.py:1016`), the non-canonical-mode cell (`:1416`) and the cell for trees git checked out correctly (`:1360`).
  - The cells drive `driver.advance` / `worktree.for_gate` / `stage` / `for_publish` / `sweep.sweep` on real repos and real loose-object swaps. They do not use a copy of the production code.
- **T3 red is not this patch.** `test_leaf_workspace_admission.PublisherLeafEnvironment` (PATH mismatch, `gate-logs/T3-suite.log:1466`, `:3495`) fails the same way on the reverted base copy. The brief lists it as out of scope.
- **Round-3 fixes hold against the cases I tried.**
  - A detached HEAD at a missing object fails `rev-parse HEAD^{commit}`, and `_lane_head_kept` (`leaves.py:4531`) puts it back.
  - `sweep_lane` reports "changed" from the detach onward, so its owner stamp is dropped.
  - `_command_or_raise` (`leaves.py:855`) resolves the command the same way `Popen` does: relative `PATH` entries from `workdir`, a directory on `PATH` skipped, `EACCES` vs `ENOENT`.
  - The `<lane>.launch` sidecar files are filtered out by the `is_dir()` globs in `sweep._lane_dirs` and `doctor._footprint_counts`.
  - Reftable in-progress refs are deleted with `update-ref --no-deref --stdin`.
- **Object store.**
  - A forged `objects/info/commit-graph` that steers `read-tree` to another tree would still be refused. `_not_base` compares the written index against tree objects it hashes from the true root itself (`worktree.py:672`, against `_stored_tree` at `:509`). I reasoned this through but did not test it.
  - A filtered file must survive the private-store round trip. CRLF-under-`autocrlf`, `eol=lf` and `ident` swaps all fail that round trip.
- **Leftover files.** A planted non-repo `sub/.git/` directory, and a `.git` file pointing nowhere, are both removed by git 2.53's `clean -ffdxq`. I tested this; neither survives into the gated tree.

Housekeeping: my first test run happened inside `$PDCA_TARGET/template` before I made my sandbox copies. It left git-ignored `__pycache__/` directories under `template/src/pdca_harness/` and `template/tests/`. No tracked file was changed.

<!-- pdca:leaf-complete -->

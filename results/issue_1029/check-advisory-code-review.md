# Advisory code review — issue_1029 (builder-sandbox-base-no-root-and-git-audit)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I ground every citation on `$PDCA_TARGET` (the patched tree). I do not repeat the adequacy questions that belong to the reviewer leaf.

**Verdict: no correctness bug found on either lens. No NEEDS-HUMAN items.** What I checked, and the minor non-blocking notes:

## Verified (no finding)

- **`--work-tree` on every `worktree._git` call** (`template/src/pdca_harness/worktree.py:101`). I ran `git -c core.hooksPath=/dev/null -c core.fsmonitor= -C <repo> --work-tree <abs repo> …` with git 2.53 in a scratch repo. `worktree add --force`, lane `clean -ffdxq`, `reset --hard`, `worktree remove --force`, `prune` and a status from a subdirectory all exit 0. The `.git` and `gitdir` they write are the same as without the flag. Every caller passes a checkout top:
  - the primary, gated by `(primary / ".git").exists()` at `worktree.py:121` and `leaves.py:6703`;
  - a lane, overflow or pinned tree.

  So the flag cannot move a caller's work tree.
- **`sweep._git` now goes through `worktree._git`** (`template/src/pdca_harness/sweep.py:48-54`). The lane `clean` and `reset --hard` stay behind `_registered_worktree` and the lane lock (`sweep.py:333-368`). If a lane's `.git` was redirected, `--work-tree` confines the reset and clean to the lane directory. The bare call let a discovered or redirected repository reach its own work tree. So the change narrows what can go wrong.
- **Refusal ordering and partial state:**
  - The pre-lock checks (`_target_checkout`, `_git_hold_before_do(lane=False)`, `leaves.py:2542-2543`) run before the error log is cleared. A refusal there writes nothing, as the #976 hold does.
  - The in-lock hold, `_builder_edit_root` and `_git_links` all run before `_record_loop_attempt` (`leaves.py:4161`) and before the pre-launch listing. The output directory is dropped on any raise. An isolation failure therefore counts no attempt, and the test cell checks this.
- **`_after_builder` runs in a `finally` around `_invoke_leaf_resilient`** (`leaves.py:4196`) and never raises. The original exception still propagates. The audit verdict reaches `_bring_in(refuse_with=…)` only when `err is None`. The refusal runs after the planted-file take-out and before the `no_patch` branch, so a redirect plus no patch still refuses.
- **The new test file creates real commits** in a real clone with an `origin` (the rubric's "needs real Git history" rule). It imports only `main` symbols. C4 shows it red without the fix and green with it, and C5 shows it runs the production package.
- **T3 (non-gating, red)** has one underlying failure: `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude, interactive), a `PATH` mismatch. It appears twice: in the driver suite (`gate-logs/T3-suite.log:1466`, `:3495`) and inside the root suite's rendered run (`test_render_then_slice`, `:83`). The iteration-2 human ruling already classed it as a host problem that fails the same way before the patch. The patch does not touch that test or the publisher env path, so I file nothing.

## Minor, non-blocking (P3 or nit — no NEEDS-HUMAN)

- `template/src/pdca_harness/leaves.py:3349` — a lane worktree is checked only for *holding* a fenced path (`_inside(protected, wt)`), never for *lying inside* one. A target that is under `cfg.root` and gets a lane is accepted. The lane is then `<root>/…/<name>.pdca-wt`, inside the instance (`worktree._wt_dir`, `worktree.py:137-142`), and that becomes a codex or generic builder's cwd. The no-worktree path refuses that layout at `leaves.py:3283-3300`. The brief asks for the refusal only in the no-worktree case. The practical impact is small: codex's writable root is the lane, not the bundles, and generic is unconfined anyway. If anything is done, it should be a follow-up issue, not an in-PR change.
- `template/src/pdca_harness/leaves.py:4061` — the "ran unconfined" line is printed only after the builder stops. That meets "one line per Do". An operator watching a long unconfined build sees nothing until it ends, and a driver killed mid-build never prints it. Printing at launch would tell them sooner. This is a suggestion, not a defect.
- `template/src/pdca_harness/sweep.py:48-54` — `sweep._git` is now a pure pass-through to `worktree._git`. It is fine to keep it as a seam for mocks, but the docstring could just say "see `worktree._git`" rather than restate the hardening.
- `template/src/pdca_harness/leaves.py:3294-3295` — `_inside(target, protected)` is computed twice per fenced label: once in the condition, once for `where`. Each call does two `realpath`s per side, four labels, once per Do. The cost is negligible; this is cosmetic only.

<!-- pdca:leaf-complete -->

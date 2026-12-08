Bash was unavailable in this run (every command failed with `apply-seccomp: ... Permission denied`); this review used Read, Grep and Glob only.

# Plan review — builder-gate-input-integrity

The inputs held only `brief.md` and `dependency-state.json`. There was **no `notes.json` and no `sources/`**, so I could not check the problem statement against the tracker thread. Every finding below is checked against the target source only.

The core framing holds up against the code. `worktree.py:290`, `:360` and `:410` run porcelain `reset --hard <base_ref>` in the lane with nothing protecting HEAD or the index. Under the default-branch fallback, `_target` returns a bare branch name (`worktree.py:123`), and `worktree add --force <wt> <branch>` then attaches the lane to that branch. `leaves.py:4106-4120` runs claude at `cfg.root`. #920 resolves as COMPLETE. The findings:

- NEEDS-HUMAN — **The tracker record was not provided, so the "ignored context" check could not be done.** `notes.json` and `sources/` are missing from the bundle. The brief's main justifications come from outside the target: "Human-ruled constraints (v5–v7 §9)", "v7 Check reproduced red-to-green …", and "v7 build-notes 'Read this first' 2". None of these can be checked against the thread. A human should confirm that the four human-ruled constraints (keep `objects/` writable; filter-normalised match only via a private object dir; stale-file list from the previous HEAD tree; a refused launch leaves a held lane whole) are quoted faithfully.

- NEEDS-HUMAN — **The reuse artifacts are not on the target branch.** The brief says "start from … `results/issue_1030/iteration-v7/patch.diff`" and "`iteration-v7/test_builder_sandbox_claude.py`", and cites `results/issue_1030/iteration-v7/SUMMARY.md` as evidence. Searching the target for `results/issue_1030/**` returns no files. Do must be told where these files live (the harness instance? which path?), or the Reuse clause cannot be followed and the "Fix the v7 P2 and the two v7 §6 items" instruction has no checkable referent.

- NEEDS-HUMAN — **The claim that the sweep moves refs is wrong, so one Refs sub-assertion is not red on base.** The Defect bullet lists the sweep (`sweep.py:367-368`) among the resets that "move or create that branch". The sweep actually runs `reset --hard` **with no commit** (`sweep.py:368`), which resets to HEAD and cannot move a branch to the base. On an unborn `refs/heads/<new>`, it fails instead of creating the branch. Each Refs cell runs "the gate read, the next Do's `ensure`, the sweep and a put-back". So the cell as a whole is red only because of `for_gate`/`ensure`, and the sweep leg passes on `main`. Two fixes are needed. Correct the defect framing for the sweep: its real risk is honouring the index, sparse patterns and links, not moving refs. And mark the sweep leg in Falsifiability as a guard rather than a red leg, the same way the brief already treats the stale-file cell.

- NEEDS-HUMAN — **The base, the citations and the falsifiability base disagree.** The target is "`main` @ `0304352`", and every `leaves.py` citation (`:3912`, `:4055`, `:4067`, `:4092`) is a `main` line. Yet the Ordering note says #920 "rewrite[s] the Do launch block in `leaves.py`", and Falsifiability reverts "on `main` plus #920". `dependency-state.json` shows #920 as COMPLETE, but the brief still calls it "(PR #1051, open)". If #920 lands first, the cited launch-block lines will be wrong. The brief should state which tree Do builds on (main, or main+#920 via `$PDCA_VERIFY_BASE`), and either refresh the citations or mark them "on `0304352`, pre-#920".

- NEEDS-HUMAN — **The scope is several logical fixes, not one.** The invariant is "over every lane-git call site", and the brief itself concedes: "The self-test fails by design: no single module can satisfy this". The in-scope list combines at least four separately-falsifiable changes:
  - (a) ref safety: detaching during the build, and putting HEAD back;
  - (b) object-store integrity: re-hashing base blobs, plus the private-object-dir filtered fallback, which also changes a cost ("every gate read hashes the base");
  - (c) ignoring lane state (index flags, sparse patterns, links, in-progress files);
  - (d) the stale-file algorithm, which moves off `reset --hard` ("this child's own move away from `reset --hard`").

  Item (d) is a refactor that the brief admits may be green on base, so it is review surface with no red. The brief's Difficulty is "high", but nothing in it shows a split was considered. A human should confirm whether (b) can be split from (a)+(c), since it touches `for_publish`, which has its own separate pinned-commit contract (`worktree.py:566-616`).

- NEEDS-HUMAN — **The overflow tree is not tampered with in any cell.** The invariant names "overflow" among the gate reads, and `_overflow_create` (`worktree.py:535`) is in scope. But the object-swap cells cover only `for_gate`, `stage` and `for_publish`, and no cell sets a foreign owner stamp with `cfg.overflow > 0`. That leaves the `worktree add` + `apply` path in a fresh overflow tree untested (`for_gate` at `worktree.py:658-659` routes into it). Add one object-swap cell through the overflow branch, or drop overflow from the invariant.

- NEEDS-HUMAN — **Two citations are slightly off.** The "default-branch fallback" is at `worktree.py:123` (`… else cfg.default_branch`), not `:124`, which is the stacking comment. Also, `_invoke_leaf_resilient` (`leaves.py:837`), which the test monkeypatches, is not in the Citations list. These are minor, but Do is told to cite `path:line` exactly.

The success criterion itself is concrete and mechanically checkable: byte-identical `for-each-ref`, `symbolic-ref -q HEAD` exiting 1, `bash gate.sh` not exiting 0, and the marker file never written. I could not fault it as vague.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->

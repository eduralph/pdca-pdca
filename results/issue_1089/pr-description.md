## Summary
**User impact:** A builder running without a sandbox could cause the harness to destroy the git history of an unrelated repository, including your harness instance's own. If the builder moved its working folder aside and left a link to that repository in its place, the clean-up that runs after the builder deleted the repository's `.git` folder. The run was refused only after the damage was done.

This PR makes that clean-up check that each folder is still the one that was there when the builder started. If one is not, nothing is changed through it, and the run is refused with a message naming it.

Reported in [#1089](https://github.com/eduralph/pdca-harness/issues/1089).

## What to look at
- **The rule:** "is this still the same folder as at launch?", not "is this a link?". Links that were already part of your paths at launch (such as `/var` on macOS, or a linked source folder in your home directory) keep working.
- **What you see when it triggers:** the build's output is not accepted, and the message names the folder that changed and how to recover.
- **A trade-off to weigh:** if a person or a second harness process removes some other git worktree and adds one back under the same name while a builder is running, the build is now refused, although nothing malicious happened. A worktree that is only removed does not trigger this. The stricter rule is deliberate, because a replaced folder with identical contents cannot be told apart by reading it. Loosening it for folders the harness never writes to is a possible follow-up.
- **To try it:** the new tests swap real directories under a temporary repository:
  `cd template && PYTHONPATH=src python3 -m unittest tests.test_builder_sandbox`

## Root cause
The post-build restore (`_git_redirects` and `_lane_head_kept`, restore code from 9078dfee67f19732feeb25f7589baa786394a2c0 and later) guarded only the last component of each path, while the filesystem follows every directory above it. With the lane worktree replaced by a link, restoring `<lane>/.git` reached the other repository's `.git` directory, and `_put_back` (`template/src/pdca_harness/leaves.py:4603` before this change) removed it and wrote the lane's `gitdir:` file there.

## Fix
- At launch, `_scan_git` records the identity (device, inode, type, and for a link its target) of every step of the way to the common dir, `worktrees/` and each entry in it, the lane worktree and the lane's git dir.
- After the builder stops, every put-back is preceded by a comparison against that record. A step that differs or cannot be read is named, nothing beyond it is touched, and copy-in is refused.
- `worktrees/` and its entries are also checked before they are listed or read. An entry that git removed in the meantime is left to git.
- If the lane, its git dir or the common dir moved, the lane `HEAD` check runs no git and keeps the launch record. A retry is not spawned.
- That check's git calls are now given the common dir recorded at launch, so they no longer run git in the target checkout (`worktree.py`).
- `docs/04-do.md` describes the behaviour and how to recover.

Not covered: a process the builder leaves running could still swap a directory between the check and the write. This targets `main` only; `release/0.59` does not have the restore code and needs this together with its backport.

## Verification
Line numbers are in the files as changed by this PR.

| Claim | Where | Test in `template/tests/test_builder_sandbox.py` |
|---|---|---|
| A lane swapped for a link leaves the other repository's `.git` byte-identical, and the run is refused naming the lane | `leaves.py:4848-4850`, `6255-6265` | `:1081`, and `:1188` (builder exits 0, launch record kept) |
| The same holds between retries, and no second attempt starts | `leaves.py:6565` | `:1157` |
| A swapped common dir is not written or deleted through | `leaves.py:4848` | `:1098` |
| A lane or lane git dir replaced by a real directory, or a lane renamed away, is refused | `leaves.py:4654-4680` | `:1118`, `:1129`, `:1145` |
| A replaced `worktrees/` or other entry is refused without being listed or read, even with identical contents | `leaves.py:4855-4868` | `:1248`–`:1271` |
| Another worktree being removed during a build is still accepted | `leaves.py:4855-4868` | `:1275` |
| No git runs in a replaced target checkout, and the lane `HEAD` is still restored | `worktree.py:192-213` | `:1291` |
| A link present at launch and unchanged is followed as before | `leaves.py:4654-4670` | `:1322` |

- **Regression test:** with the production changes reverted, 16 of the 17 new tests fail on assertions; the 17th is the removed-worktree control, which is meant to pass both ways. With the fix, all 73 tests in the module pass.
- **Neighbouring modules:** `test_gate_input_integrity`, the four `test_builder_sandbox_{claude,codex,gemini,gemini_include_dirs}` modules and `test_driver_slice` pass.
- **Docs:** lint, site render and link audit pass.
- **Full suite:** not fully green on the machine used. `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails on a `PATH` difference both with and without this change, and `test_render_then_slice` fails when the suite it renders hits that same test.

Fixes #1089

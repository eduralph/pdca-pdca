# Advisory code review — issue_1052 (builder-gate-input-integrity)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency.
Every `path:line` below is on the patched target at `$PDCA_TARGET`.

## Correctness

I found no correctness bug in the diff. These are the paths I traced against the round-3 rulings:

- `_reset` (`template/src/pdca_harness/worktree.py:426`) sets `record["base"]` only after `detach_at` succeeds. So `_put_back_branch` (`template/src/pdca_harness/leaves.py:4639`) does nothing for a lane the driver never touched. `reattach` (`worktree.py:1156`) runs `symbolic-ref` only as its last step, after `_checkout`, `clean` and `_not_base` all succeed. A put-back that fails part-way therefore leaves the lane detached.
- `_lane_head_kept` (`leaves.py:4531`) runs after `_git_redirects` whatever that returned. It also handles a HEAD that is detached but names no commit (`now == ""` with `at is None`). The launch record is settled only once the lane reads detached at a commit git can read.
- If the spawn fails, `on_spawn` never fires. In `_invoke` the Popen path kills the child and re-raises if the wait is interrupted, as `subprocess.run` does. Under a memory cap, `_command_or_raise` (`leaves.py:855`) looks up `argv[len(cap)]` the way Popen would, with relative PATH entries resolved from `workdir`.
- `_not_base` (`worktree.py:624`) fails closed on any parse error. A malformed tree raises `ValueError` in `_canon_mode` or `bytes.index`, and the outer `except Exception` turns that into a mismatch. A missing object shows up as a two-field `cat-file --batch` header and is caught as well. `hash-object --stdin-paths` reads the C-quoted paths from `_c_quoted` back exactly.
- `for_publish` (`worktree.py:1406`) raises its new `_not_base` refusal inside the existing `try … except WorktreeError: overflow_remove`, so the overflow tree is not leaked. `_overflow_create` (`worktree.py:1347`) removes its tree before declining.
- T3 (`gate-logs/T3-suite.log:1466`, `:3495`) fails on one test, the publisher PATH test the brief puts out of scope, plus the transient 529 in `test_render_then_slice` (`:83`). No worktree, sweep or leaves test that this diff touches fails. C4 is red pre-fix and green post-fix.

## Reuse / simplification / efficiency

- Three functions now repeat the same base-tree setup: resolve `base = _commit_id(primary, base_ref)`, then `_reset(...)` if the lane exists or `worktree add --force --detach` with `_FULL` off `base` if it does not, then `_not_base`, then drop the owner stamp on failure. They are `rebuild_for_gate` (`template/src/pdca_harness/worktree.py:942-964`), `stage` (`worktree.py:1029-1045`) and `ensure` (`worktree.py:1099-1123`). The add-plus-`_not_base` half is repeated again in `_overflow_create` (`worktree.py:1343-1347`) and `for_publish` (`worktree.py:1397-1407`). One helper returning `(base, why)` would keep the five fail-closed paths in step. The next fix to this sequence would then be made once rather than five times. This is a P3 cleanup that changes no behaviour, and not a blocker. Ruling P5(a) asked for this shape at each site but did not ask for a helper, so it can be a follow-up.
- Every call to `attached()` (`worktree.py:1138`) or `head()` (`worktree.py:1150`) re-runs `_lane_git_dir` (`worktree.py:224`). That is two `rev-parse` processes plus the file reads each time. `_lane_head_kept` (`leaves.py:4552-4570`) runs the validation up to five times on one lane, and the launch check (`leaves.py:4791`) runs it twice. None of these is a hot path, so the cost is small. Still, an `attached`/`head` pair that takes an already-checked `gitdir`, the way `detach_at` and `_checkout` already do, would remove the repeats. It would also close the small window between checks.

No NEEDS-HUMAN items: both findings above are optional P3 cleanups, and I found no correctness defect.

<!-- pdca:leaf-complete -->

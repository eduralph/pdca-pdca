# Advisory code review: builder-gate-input-integrity (#1052)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Lines are cited on the patched target at `$PDCA_TARGET`.

**Verdict: no P1 or P2 correctness defect found in this diff, and nothing here needs a human.** I traced these paths against the brief's case table:

- `_reset`, `detach_at` and `_checkout` (worktree.py:228-350): detach first, then index-less `read-tree --reset -u --no-sparse-checkout`, with `_LANE_STATE` unlinked.
- `_not_base` and `_not_as_checked_out` (worktree.py:401-495).
- `_remove_gone`: it skips `..` and `.git` paths, does not follow symlinked directories, and checks for paths that differ only by case.
- `_lane_git_dir`: it reads `.git`, `gitdir` and `commondir` without following links before any git runs in the lane.
- `ensure`, `rebuild_for_gate`, `stage`, `_overflow_create` and `for_publish`.
- The put-back paths in leaves.py: `_lane_head_kept` and `_put_back_branch`.

The things I checked all hold:

- The tree-id sort rule (a subtree's name compares as if it ended in `/`; a gitlink compares as a plain name).
- C-quoting for `hash-object --stdin-paths`.
- `ls-files -s -t` parsing.
- Self-filtered `.gitattributes` swaps, which the re-checkout round trip catches.
- Both `except BaseException` put-back paths in `_do_build_command`.

C4 is red→green, and its log shows the base fails with AssertionError, not ImportError. T3's one red, `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, is the pre-existing publisher PATH red that the brief puts out of scope. `test_render_then_slice` runs that same suite on the rendered tree.

Findings (all P3, advisory, none blocking):

- template/src/pdca_harness/sweep.py:376-377 — The order changed from `clean` then `reset --hard` to `_checkout(HEAD)` then `clean`, and `or` short-circuits. A lane whose HEAD is unborn or unreadable is now not cleaned at all; the old order cleaned it first. Such a lane keeps its full build footprint on every sweep, reported as "clean/reset failed (left as is)". Skipping `clean` is correct when `_lane_git_dir` fails (a redirected lane must run no git). But for a valid git dir with an unresolvable HEAD, `clean -ffdxq` would still be safe and would free the disk the sweep exists to free. This is a small fail-closed regression in what the sweep reclaims, not a safety issue. Worth a follow-up issue if lanes with a broken HEAD turn out to be common.
- template/src/pdca_harness/worktree.py:345, :232, :319 (and :903 in `reattach`) — One `_reset` validates the lane git dir three times: in `_reset`, again in `detach_at` and again in `_checkout`. Each check reads three files and spawns two git processes (`rev-parse` in the primary and in the lane). Do's launch adds `attached()` and `head()` (leaves.py, `_do_build_command`), and each validates again. A simpler shape is to validate once in the caller and pass `gitdir` down to `detach_at` and `_checkout` (the `_x(wt, ..., gitdir=None)` pattern). This is cheap next to the full-base hash, so it is a cleanup, not a defect.
- template/src/pdca_harness/worktree.py:425 — `_not_as_checked_out` spawns one `git cat-file --filters --path=… <oid>` per file that a checkout filter rewrites. Docs 04 already states this cost. In a repository where every file goes through `eol=crlf`, `core.autocrlf` or LFS, a single `git cat-file --batch --filters` process (`<oid> <path>` per input line) would do the round trip in one process instead of N. It would read the same private object directory and give the same result. This is an efficiency cleanup only.

<!-- pdca:leaf-complete -->

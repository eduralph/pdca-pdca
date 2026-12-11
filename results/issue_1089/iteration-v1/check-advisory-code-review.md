# Advisory code review — issue 1089 (lane-git-restore-through-aliased-ancestor)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All citations are to the patched tree at `$PDCA_TARGET`.

## Correctness

No blocking defect found. What I checked:

- **The identity record is safe to compare.** `_chain` (`template/src/pdca_harness/leaves.py:4184`) stores `(dev, ino, S_IFMT, readlink)` for each step, then a final `stat`. It leaves out size and mtime on purpose, so files the builder legitimately creates inside the lane don't trip the check. `_moved` (`leaves.py:4650`) fails closed when a step could not be read, either at launch or now (`was[i] is None` / `None not in now`). `_aliased` (`leaves.py:4663`) also fails closed: with no record it returns the common dir (`:4675`), and on any exception it returns every recorded directory (`:4680`). That meets the brief's "an lstat error must refuse, never fall through" requirement.
- **Every write in `_git_redirects` is guarded.** The guards are `common_ok` and `through()` (`leaves.py:4794`). They cover `commondir`, `config.worktree`, the `worktrees/` listing and link removal, each entry's put-backs, and the gitfile. The aliased directories go into `changed` before the `try`, so the refusal holds even if the loop raises. `_lane_head_kept` returns before any git call or `_settle_launch` (`leaves.py:6235`), and `_after_builder` feeds both the retry and the final callsite, so the retry path is covered too.
- **Removing duplicates is correct.** `dict.fromkeys` keeps the original order, so the refusal line still names the aliased path once and first.
- **The tests can fail.** C4's red leg (`gate-logs/C4-verify.log`) shows 5 real assertion failures with the production hunks reverted. None is an import error: `_aliased` is reached through `getattr`. The spy on `worktree._git_out` really does see the lane's git calls. `attached` goes through it (`template/src/pdca_harness/worktree.py:1207`), so the "no git ran in the lane" assertion is not vacuous.
- **T3 failed, but not because of this patch.** The two failures are:
  - `test_render_and_run.test_render_then_slice`: a transient `overloaded_error 529`.
  - `test_leaf_workspace_admission…publisher_git_check…`: a `PATH` mismatch in the probe environment.

  Neither touches `_scan_git`, `_git_redirects`, `_lane_head_kept` or the sandbox grants. The five neighbouring modules the brief names under (d) are not among the failures. Not raised as a finding.

## Minor findings (P3, advisory, no NEEDS-HUMAN)

- `template/src/pdca_harness/leaves.py:4623`: `_scan_git` now computes `_chain` for up to four paths on every call. That includes the pre-launch hold (`_git_hold_before_do`, `:4638`), which builds a `_GitLinks` and throws it away. There the lane may not exist yet, so the walk records `None` for nothing. It is cheap (a few `lstat`s), but it is wasted work on a shared path. An optional `chains=` flag, or computing chains only in `_git_links` (`:4647`), would keep the hold exactly as it was, which the brief asks for ("must leave `_git_hold_before_do` behaving as today"). Behaviour is unchanged today, so this is a tidy-up only.
- `template/src/pdca_harness/leaves.py:4791` and `leaves.py:6235`: `_aliased(links)` runs twice per `_after_builder`, once in `_git_redirects` and once in `_lane_head_kept`. Both readings come after the builder stopped and nothing in between changes a chain, so the result is the same. Passing the first result into `_lane_head_kept` would save the second walk and guarantee both functions act on one reading. This is simplification only.
- `template/src/pdca_harness/leaves.py:4891`: when the lane's git dir is itself the aliased step (gone), `not through(lane)` is still true, because `through` only tests strict parents. So the older "git dir … was deleted" line prints as well as the alias line. The path is deduplicated in `changed`, so the only effect is two stderr lines naming the same path. This is cosmetic.
- `template/tests/test_builder_sandbox.py:1058` (cell f): this cell asserts only the refusal and the lane named. Unlike cell (a), it does not assert that no `put back` line or lane git call ran under the replacement directory. The brief asks only for the refusal in (f), so this is not a gap against the spec. Reusing `_put_back_under(err, self.wt)` and the `_git_after_the_swap` spy here would cost two lines.

## Rubric checks

- **Fail closed:** satisfied. Every unreadable or uncomparable state is treated as aliased.
- **Partial state on failure:** the alias check runs before the first write in `_git_redirects`. Nothing is written through a path that differs from launch.
- **Template and rendered output in step:** `docs/04-do.md` has no copy under `template/`, and no config key was added.
- **Tests CI does not run:** the changed code is exercised by the six modules the brief names, and T3 runs them.

Nothing on either lens needs a human decision.

<!-- pdca:leaf-complete -->

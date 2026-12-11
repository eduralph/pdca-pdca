# Adversarial review — issue 1089 / lane-git-restore-through-aliased-ancestor

Lens: try to refute the red→green proof and the fix. Every `path:line` below is on the
patched target at `$PDCA_TARGET`. Probes ran under this leaf's scratch dir, against the
patched tree and against a `git archive HEAD` copy of the base (`7bd3061`).

## Finding

- NEEDS-HUMAN [human] — **A person's or a second `pdca` process's ordinary git activity now gets a whole Do refused that main accepted (P2/P3: it fails closed, but the build is thrown away).** The record keeps each `worktrees/` entry's inode (`template/src/pdca_harness/leaves.py:4620-4627`). After the build, `_moved` treats any recorded step with a new inode as moved (`leaves.py:4667-4669`). `_git_redirects` then names `worktrees/` itself, or any other worktree's git dir, as moved before it reads either (`leaves.py:4863-4867`). But git reuses a git-dir name once it is free, and the harness re-adds fixed names itself:
  - every plan-advisory leaf adds and removes `<mkdtemp>/target`, so its git dir is always `worktrees/target` (`leaves.py:9194`, `:9235`);
  - drift adds `<tmp>/wt` (`template/src/pdca_harness/drift.py:34`).

  Within one driver, Plan stays serial (`template/pdca.toml.jinja:30-32`), so this needs either a second `pdca` process against the same target (a plan review of another bundle, or `drift`, while a flow builds) or a person's own `git worktree remove` + `add` that reuses a name. Both are exactly the "another lane's or a person's git meanwhile" that the unchanged contract promises is "neither undone nor refused" (`docs/04-do.md:437-439`, `leaves.py:4750-4752`).

  **Concrete failing case** (probed in the `_Case` fixture):
  1. After `_new_lane_then_bundle()`, run `git worktree add --detach <tmp>/a/target origin/main` before the Do.
  2. The builder's act runs `git worktree remove --force <tmp>/a/target`, then `git worktree add --detach <tmp>/b/target origin/main`. That is two `_pinned_plan_target` lifetimes in a row.
  3. Patched: `DoRefused` naming `<common>/worktrees/target`. Base `7bd3061`: **BUILT**.

  A second variant: set `cfg.worktree = False` with a single other worktree `<tmp>/a/wt`. The act removes it (git deletes the emptied `worktrees/`) and adds `<tmp>/b/wt`. Patched: refused naming `<common>/worktrees`. Base: BUILT.

  Nothing is written or aliased in either case. Both are real directories that git made inside the recorded common dir. The new paragraph (`docs/04-do.md:483-485`) excuses only a git dir that was *removed*, not one removed and re-added, and the control cell `test_another_worktree_removed_meanwhile_is_left_to_git` tests removal only.

  This needs a human because it is a scope conflict, not a slip. Round 2 asked that a recorded git dir replaced by identical bytes on a new inode be refused, and in content that case cannot be told apart from git's own remove-then-add. Someone has to choose one of two rules:
  - keep "differs from launch" for other worktrees' git dirs and `worktrees/`, and reword the concurrency contract in both places; or
  - apply the identity test only where the driver writes or runs git (the common dir, the lane, the lane's git dir and their ancestors). For other entries, keep the existing content and back-link judgement plus the final-component link check.

## Refutation attempts that did not land

- **Red→green evidence holds.** I re-ran `tests.test_builder_sandbox` on the patched tree: 73/73 OK. The C4 red leg (`gate-logs/C4-verify.log`) has 16 failures among the 17 new cells. The 17th, `test_another_worktree_removed_meanwhile_is_left_to_git`, is a control that is meant to pass on red. The red failures are real assertion failures, not load errors. For example, `(a)`/`(g)` fail with "the stand-in's .git is no directory any more" and `(e)` with "None != b'/elsewhere/.git\n'". The `PUT_BACK` regex (`template/tests/test_builder_sandbox.py:71-72`) is live: it matched the base's `"<lane>/.git" … could NOT be put back` line, so `(c)` is not vacuous.
- **The cells run production code.** They drive `driver.advance` with only `leaves._invoke_leaf_resilient`, or for (g) and the exit-0 cell only `leaves._invoke`, faked. The git spy wraps `worktree._git_out` (`template/src/pdca_harness/worktree.py:119`), which every lane git (`_git`, `_commit_id`) goes through, so "no git ran in the lane" means something. The C5 row's "pass" proves nothing ("patch adds no new test file — nothing to assert"); this is my own check in its place.
- **Writes into lane git-dir children through a link.** I tried `logs/` swapped for a link to the instance's `.git/logs`. `_clear_head_log` already removes the link rather than following it (`worktree.py:310-331`, pre-existing #1052). `update-ref --no-deref HEAD` writes only `HEAD`, `HEAD.lock` and `logs/HEAD` in the lane git dir, whose chain is checked (`leaves.py:6256-6265`). I found no write into common-dir children such as `refs/` or `objects/`.
- **The launch sidecar.** `_settle_launch` removes `<lane>.launch` beside the lane (`worktree.py:814-818`). Its parent is a recorded step of `wt`, and all of `_lane_head_kept` is skipped while any step has moved (`leaves.py:6256-6265`).
- **`_GitLinks` consumers.** No test or source unpacks it by position any more (`leaves.py:4788`, `:5326`, `:5350`). `_git_hold_before_do` passes `made=False`, so `dirs` stays `None` and the hold is unchanged. The new `common=` keyword on `attached`/`head`/`detach_at`/`_lane_git_paths` defaults to the old behaviour. The one test mock (`tests/test_driver_slice.py:303`) uses `return_value`, so it accepts the new keyword.
- **The error path.** `_dir_id` returns `None` on any exception (`leaves.py:4185-4199`). A recorded `None` or a current `None` both count as moved (`leaves.py:4667`). An `lstat` error therefore refuses, and never falls through to a put-back, as the brief requires.
- **A builder process still running after the check.** The check and the put-back act on paths (`fix`: `through(f.parent)` then `_put_back`), so a descendant still alive afterwards could swap a directory between them. That breaks the brief's premise that the builder has stopped, and such a process can already damage the instance directly. It isn't a refutation of this diff.
- **T3 red is not from this patch.** `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`template/tests/test_leaf_workspace_admission.py:1462`, `['PATH'] != []`) fails identically here on the patched tree and on the base. `test_render_and_run` only wraps that same driver-suite failure. The 3795-test driver run (`gate-logs/T3-suite.log`) shows no other failure, which covers the five neighbouring modules (d) names.
<!-- pdca:leaf-complete -->

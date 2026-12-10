# Adversarial review — issue 1089 / lane-git-restore-through-aliased-ancestor

The fix does what the brief asks: a lane or common dir swapped for a link no longer gets anything written into the repository the link leads to. The red→green evidence holds up when re-run. One narrow, confirmed regression, in the lane HEAD check:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6235-6236`: `_lane_head_kept` stops early when **any** recorded path has moved, including the target checkout. When the target's `.git` is a gitfile (the target is a linked worktree, a `--separate-git-dir` checkout or a submodule), git in the lane never goes through the target checkout. The function's own docstring (`:6232-6234`) says it stops only "while a directory it would go through" has moved. **Failing case** (probed on the patched tree, everything under a tmp dir):
  - Setup: the target `repo-feature` is a linked worktree of `repo`, and the lane is `repo-feature.pdca-wt`.
  - Builder: runs `git symbolic-ref HEAD refs/heads/main` in the lane, renames `repo-feature` aside, makes a new `repo-feature/` and copies its `.git` file into it.
  - Patched: `changed == ["/repo-feature"]`, the lane HEAD stays `ref: refs/heads/main`, and no line names the lane HEAD.
  - Main `7bd3061`: the HEAD is put back detached at launch, and the line names it. A `--separate-git-dir` target gives the same result.

  So for these layouts the patch undoes #1052's HEAD put-back, even though the lane, its `.git`, its git dir and the common dir are all unchanged. What limits the damage:
  - copy-in is still refused;
  - the launch record (`:6486`) is never settled, so the next Do's `_held_branch` detaches the lane where it is (`:6304-6312`), and the driver never moves `main`.

  Until that next Do, the refusal names only the target, and anyone running porcelain git in the lane (a reset) would move `main`. Fix: run the `_moved` check only on what git in the lane goes through, the recorded chains of `wt`, `links.lane` and `links.common`. Add a cell with a linked-worktree target. I'd rate it P3; under the rubric a follow-up issue number also settles it.

- **Evidence (C4): could not refute.** I re-ran it in a copy of the target:
  - With the fix, `test_builder_sandbox` passes 61/61.
  - With only `leaves.py` reverted, exactly the 5 new cells fail (`template/tests/test_builder_sandbox.py:1022`, `:1041`, `:1058`, `:1072`, `:1111`), each on a real assertion:
    - (a) and (g): the stand-in's `.git` became a file.
    - (e): the planted `commondir` was removed through the link.
    - (f): no `DoRefused` was raised.
    - `:1111`: `_aliased` is missing. The cell reaches it through `getattr`, so this is an assertion failure, not a load failure.
  - The cells run the production path. `_do` / `_copy_in_refused` (`test_builder_sandbox.py:224-262`) fake only `leaves._invoke_leaf_resilient`. The retry cell fakes only `leaves._invoke` and calls `driver.advance`.
  - The regression net (d) passes on the patched copy: the five neighbouring modules ran 191 tests, OK, 2 skipped.
- **The T3 failure is not this diff, and `overall: pass` is not a rationalization.** The failing cell (`test_leaf_workspace_admission`, `PublisherLeafEnvironment`, `PATH` differs) fails the same way on a tree with the production hunk reverted. It comes from the host environment. C5's "patch adds no new test file — nothing to assert" means C5 checked nothing about the new cells. The claim that they exercise production rests on my inspection above, not on that gate.
- **Ancestor walk (`_chain` / `_moved`, `leaves.py:4184`, `:4650-4660`): attempted, could not break.**
  - Swapping the directory that holds both the target and the lane for a link to a directory of stand-in repos (`checkout/`, `checkout.pdca-wt/`): the patched tree names that directory, leaves the stand-ins byte-identical and prints no put-back line. Main turns the stand-in lane's `.git` directory into a file.
  - A link on the way at launch (`via → real`) is not treated as aliased. Retargeting it afterwards (`via → alt`) is named, and nothing is written.
  - No new cell swaps an intermediate step: each swaps the last directory of a chain. Checking that directory's identity alone already keeps writes in the same directory, so I don't count this as a gap.
- **Other attempts, each failed:**
  - A link at `common/worktrees`: `_worktree_entries` lists nothing for a link (`:4258`), and with a lane the lane's chain names it and `through()` skips every entry (`:4866`).
  - The lane's git dir replaced by a link: `fix(p, None)` removes only the link, then `_lane_head_kept` finds it gone and runs no git.
  - `<lane>/.git` replaced by a link: `_put_back` replaces the link itself and never follows it (`:4692-4702`).
  - `_lane_head_kept` recomputes `_aliased` after `_git_redirects` has written. Those writes only remove a path's last component, so they can never make a moved chain read as unchanged again.
  - A step that cannot be read becomes `None` and `_moved` returns that step (`:4655-4660`), so the code never falls through to a put-back.
  - `chains is None`: `_GitLinks` is built in one place only (`:4624`), which always sets it.
  - Different spellings of `lane`: `_walk` builds it absolute and resolves `..` lexically (`:4232-4250`), and `mine and through(lane / …)` (`:4866`) covers a spelling that differs from the entry's.
  - A `logs/` link inside the lane's git dir: `worktree._clear_head_log` already removes it (#1052).
  - Cosmetic, not a finding: on the retry path `_after_builder` runs twice (`:6534`, then the `finally` at `:6590`), so the `_GIT_ALIASED` line is printed twice.
- **Template sync (rubric): not triggered.** `docs/04-do.md:470-482` has no twin under `template/`; `template/docs` holds only three `.jinja` files.
<!-- pdca:leaf-complete -->

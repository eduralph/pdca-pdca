# Adversarial review — issue_1030 (iteration 6: the v5 sign-off's three fixes)

Scope: the v5 rulings (1: a builder-attached lane HEAD moved through the driver's own git;
2: the shared `objects/` grant and the new gate-read hash check; 3: a failed lane detach and
the put-back after a refused Do), attacked against the patched tree at `$PDCA_TARGET`. I
reproduced each finding below against the production functions, on git 2.53, in a scratch
repository in my cwd.

- NEEDS-HUMAN [impl] — **The new gate-read check (`_not_base`) passes a lane that is missing a base file. The builder sets this up through its own lane index.** `template/src/pdca_harness/worktree.py:204` hashes a skip-worktree (`S`) entry only when its file exists. That flag lives in the lane's `index`, and the sandbox grants the lane's whole git dir (`template/src/pdca_harness/leaves.py:4895-4896`), so the builder writes it.
  - **Failing case.** Inside the lane, the builder runs `git update-index --skip-worktree tests/test_fail.py && rm tests/test_fail.py`. Then `rebuild_for_gate` runs `_reset(wt, base, "-ffdxq")` and `_not_base(wt, base)` (`worktree.py:420`, `:425`).
    - `reset --hard` keeps an index entry that matches the tree, flags included, so it does not re-create the file. `clean` leaves it alone, and `git status --porcelain` is empty.
    - The tree id `_not_base` computes from the index matches the commit's tree.
    - The `S` entry with no file on disk is never hashed.
    - Reproduced: the production `worktree._reset(...)` returns `True` and `worktree._not_base(...)` returns `''`, with `tests/test_fail.py` absent.
  - **Effect.** The gate runs on base minus that file plus `patch.diff`. A builder can hide a suite file its patch breaks, or a `conftest.py` / `pyproject.toml` / lint config, from its own bundle's Check gates.
    - This hits every gate except the bundle test the patch adds (C4).
    - `stage()` has the same hole (`worktree.py:501`, `:505`).
    - Fresh trees are safe: the overflow and host-CI trees start from a new index.
  - **Why it belongs to this diff.** The diff adds this verifier and documents full coverage: `worktree.py:393-397` ("hashed against … every file's id") and `docs/04-do.md:539` ("each file against its entry … A mismatch refuses"). The exception in `worktree.py:183-185` depends on index state the builder controls, not on whether the repository actually uses sparse checkout.
  - **Fix.** Either:
    - throw away the lane's index before the reset, so no flag or stat data the builder wrote survives; or
    - treat any `S` entry as a mismatch unless sparse checkout is turned on in a config the builder cannot write.
  - **Red cell.** In the fake's `act`, set skip-worktree and delete a tracked file; then `worktree.for_gate` must raise.

- NEEDS-HUMAN [impl] — **Low severity (P3 candidate). A refused Do puts back only the lane's HEAD, not its files.** By the time `_put_back_branch` runs (`template/src/pdca_harness/leaves.py:5902-5917`), `worktree.ensure` has already reset the reused lane's index and files to the base (`worktree.py:559`). `reattach` then points HEAD at the branch's old tip.
  - **Reproduced** with the production `_reset` and `reattach` on a lane holding `lane-own` with a commit of its own: the branch tip is unchanged, but `git status` shows `D  own` staged. A plain `git commit` in that lane would revert the branch's own commit.
  - **Test gap.** The cell's `_on_its_branch` (`template/tests/test_builder_sandbox_claude.py:1206-1211`) checks only the branch HEAD names and the branch tip, so it cannot fail on this. `docs/04-do.md:636` says the lane "is put back on it".
  - This is the rubric's "partial state on failure" class. **Fix:** after `reattach`, run `git reset --hard` with no revision (it moves no ref), and assert a clean status in the cell.
  - **Related.** `held` is read from a HEAD a previous builder may have written:
    - An unconfined builder's HEAD is never put back.
    - A sandboxed builder's HEAD is not put back when `_git_redirects` fired (`leaves.py:5861`).
    - A refused Do then re-attaches the lane to the branch that builder chose. While the lane holds it, `git checkout -B <branch>` in the primary checkout (`publish.py:300`) fails with "already used by worktree" (verified on git 2.53), until the next lane reset detaches it.

- Attempted to refute the red→green evidence; could not.
  - **C4 red leg** (`gate-logs/C4-verify.log`): every v5 cell is red before the fix.
    - `NoBranchMovesThroughItsLaneHead`: 9 + 3 + 1 failures.
    - `AGateReadTrustsNoObjectItReads`: 3 + 1.
    - `ARefusedLaunchPutsItsLaneBackOnItsBranch`: 2.
    - The pre-fix failure is the real defect: `reset --hard base_ref` moves the attached branch.
  - **Green re-run here:** the four v5 classes ran 9 tests, OK.
  - **T3's only red** is the PATH assertion at `template/tests/test_leaf_workspace_admission.py:1462-1464`. It fails in both suites; the root suite's `test_render_then_slice` fails through that same inner test. This is the publisher PATH red already ruled out of scope and tracked at the v2 sign-off.

- Attempted to refute v5 #1 (a branch moved through the lane HEAD); could not.
  - **Cells:** a HEAD the builder pointed at `main`, at another lane's branch, or at a new name, and a garbled HEAD.
  - **Tried by hand:**
    - A HEAD replaced by a symlink: `update-ref --no-deref` renames over the link instead of writing through it.
    - `sweep.py:368`: `reset --hard` with no revision moves no ref.
    - `publish.py:300` and `revert.py:110`: `checkout -B` runs in the primary checkout, never a lane.
  - Every reset the driver runs in a lane goes through `_reset` (`worktree.py:127-135`): from `ensure` (`:559`), `rebuild_for_gate` (`:420`) and `stage` (`:501`).

- Attempted to refute v5 #2 (shared objects); could not, beyond the skip-worktree finding above.
  - A replaced loose blob is caught by the per-file hash.
  - So is a modified file whose index stat data the builder forged so `reset --hard` skips rewriting it: `hash-object` reads the bytes on disk.
  - `for_publish` gets a full SHA peeled to a commit (`publish.py:1056-1061`), so the length-keyed hash choice works there.
  - No false refusal on the target's own tree (486 entries, 7 executable).
  - Not raised as a finding: the reviewer copy's `git archive HEAD` (`leaves.py:6473`) also reads objects without a check, after the gate read. `docs/04-do.md:546`'s list of unchecked readers leaves it out, but the reviewer sandbox is out of scope (#855).

- Attempted to refute v5 #3 (detach failure, refused before launch); could not.
  - The argv screen and host probe run in `do_build` before the lane lock and any git (`leaves.py:2543-2548`).
  - A failed `detach` refuses at `leaves.py:5996-6005`, before `_record_loop_attempt` (`:6021`), so no attempt is counted.
<!-- pdca:leaf-complete -->

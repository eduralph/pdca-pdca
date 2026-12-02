# Advisory code review — issue_932 (publisher grounded on a no-remote copy)

Lens: correctness bugs the patch introduces, and reuse/simplification. Grounded on `$PDCA_TARGET` (post-patch tree). Advisory only.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6744` vs `:6755`: `run_publish` builds the copy (`_publisher_copy`, a local `git clone`, an optional shallow `fetch`, `checkout`, `apply`, `reset`) **before** it runs the old-git refusal (`_publisher_git_refusal`, `_PUBLISHER_MIN_GIT = (2, 32)` at `:6415`). On a git older than 2.32 the driver's own build steps ignore the empty `GIT_CONFIG_GLOBAL`/`GIT_CONFIG_SYSTEM`, so they read the operator's `~/.gitconfig` (its global `core.hooksPath`, which `checkout` runs as a `post-checkout` hook in the copy, plus filters and the credential helper the shallow `fetch` may reach). Then the leaf is refused and the copy is deleted. That contradicts the `_publisher_copy` docstring at `leaves.py:6535` ("the operator's git config, hooks and credential helpers play no part"), and the clone is wasted work on that path. Simplest fix: run the refusal check first, on `_leaf_env(merged, drop)` without `PDCA_TARGET`, and build the copy only once it passes. `PDCA_TARGET` plays no part in the PATH lookup of `git`, so the comment's "PDCA_TARGET included" adds nothing. Severity: low (old git only), but the fix is a cheap reordering.
- `template/src/pdca_harness/sweep.py:282`: the comment says "In every mode a proven orphan goes", but `sweep()` returns early under `mode == "off"` (`sweep.py:251-252`). The behaviour is correct and the explicit CLI passes its mode, so only the wording is off ("in clean and remove mode"). P3 wording nit, no action required.
- Checked and clean on the rubric's defect classes:
  - **Partial state on failure:** `_publisher_copy` validates `cut_base`, `.git` and the ref resolution before its first write (`mkdtemp`). Its `finally` removes the holder on any non-returning path, `KeyboardInterrupt` included, and the caller's `finally` removes it after the leaf.
  - **Fail closed:** every failure ends in `None`, with no fallback to the real checkout, and `PDCA_TARGET` is set only when there is a copy (931's drop still removes the inherited value).
  - **The sweep** refuses symlinks, unmarked non-empty directories and live or out-of-range pids. Unknowable pids read as alive (`worktree._pid_alive`).
  - **Import cycle:** the new top-level `from . import leaves` in `sweep.py` creates none: `leaves` does not import `sweep`, and both modules import standalone.
  - **Tests:** the new cells run through the real `_invoke` and each one first proves that its forbidden state can be reached. C4's red log shows them failing pre-fix.

No other correctness or reuse findings in this diff.
<!-- pdca:leaf-complete -->

## Summary
**User impact:** When you accept a fix and run publish, a model session writes the
commit message and PR description. Until now that session was pointed at your real
project checkout, which is the copy publish pushes from. The model writing the texts
could therefore push to your remote, even though only the driver is supposed to push
and open the PR, after a human has accepted the change.

This PR gives that session a throwaway local copy of the project with no remote. The
copy is at the commit the fix will be built on, with the fix applied on top. If no
good copy can be made, the session gets no project directory at all. It never falls
back to the real checkout.

Reported in [#932](https://github.com/eduralph/pdca-harness/issues/932).

## What to look at
- **The change:** the publish step now builds a disposable clone beside your checkout,
  `<checkout>.pdca-publish-<pid>-*`. It hands only that clone to the session and
  deletes it when the session ends, including on Ctrl-C. `pdca sweep` removes one that
  a killed run left behind.
- **To try it:** with a command-mode publisher whose script runs
  `git -C "$PDCA_TARGET" remote`, `log --oneline -3` and `diff --stat`, run
  `pdca publish <id>` on an accepted bundle. `remote` prints nothing, `log` starts at
  the base branch's commit, and `diff --stat` lists every file the fix touches. On
  `main`, `$PDCA_TARGET` is unset and the session is granted the real checkout, whose
  `remote` prints `origin`.
- **What it does not do:** a session with a shell can still reach the real checkout by
  its path. This PR removes the push-capable remote from what the session is *given*.
  Hardening publish's own git calls against config planted there is tracked separately
  (#933). The docs say this plainly.
- **Builds on** the merged change that removed the publisher's forge and git logins,
  8d0a447b1bb815e9de77f1eff2799224e8a95706 (#995).

## Root cause
`run_publish` granted the publisher the bundle's target checkout, so the leaf could cite
source lines. The leaf only reads the base and the patch, but it was given the working
tree whose `origin` the driver pushes from.

## Fix
- `template/src/pdca_harness/leaves.py`: new `_publisher_copy` creates a marked holder
  directory beside the primary checkout. In it, it runs
  `git clone --no-checkout --no-hardlinks` and removes every remote. It then checks out
  detached at the commit publish's base ref resolves to, with no fetch (a shallow
  primary is grafted there), and refuses a partial clone that is missing an object of
  that commit. Last, it applies `patch.diff` uncommitted with intent-to-add, so plain
  `git diff --stat` lists added files. Each added or bumped submodule gets a HEAD-only
  stand-in repository. Identity is pinned. Every step uses the absolute git the old-git
  check approved, run from the same directory.
- `run_publish` runs the old-git refusal first and builds the copy only after it
  passes. It sets `PDCA_TARGET` to the copy through the existing environment overlay
  and grants only the copy, or nothing. Removal happens in a `finally`: the clone
  first, made writable where needed but never through a hard link, and the marker last
  so the sweep can still find a partial leftover.
- `_publish_prompt` and `template/agents/publisher.md.jinja` now tell the leaf it works
  in `$PDCA_TARGET`, has no remote there, and sees the base as last fetched with the
  patch uncommitted on top.
- `template/src/pdca_harness/sweep.py`: `_publisher_copies` removes a marked copy (or an
  empty holder) whose creator pid is dead. It leaves a live one, an unmarked one ("not
  ours") and a symlink. `cli.py` help, docs 03/07/08 updated.

## Verification
- **Claim:** the publisher is handed a no-remote copy, never the checkout.
  **Checked:** `template/src/pdca_harness/leaves.py:6918-6932` on `main` + this patch
  (`_invoke` gets `_grant_argv([copy] …)` or an empty grant). **Test:**
  `test_publisher_is_handed_a_no_remote_copy_never_the_checkout`
  (`template/tests/test_leaf_workspace_admission.py:1887`), and the re-pointed
  `test_publish_admits_the_bundles_own_checkout` (`:293`).
- **Claim:** the copy is at the resolved base for each base rule: plain, stack tip,
  merge mode, `Stacks on`, `Onto branch`, an unrelated checked-out branch, and a shallow
  primary. **Checked:** `leaves.py:6589-6780` (`_publisher_copy`). **Test:** `:2123`
  through `:2221`, one cell per rule.
- **Claim:** every path the patch adds is visible in `git diff --stat`, submodules
  included, and nothing is staged. **Checked:** `leaves.py:6741-6766`. **Test:** `:1910`,
  `:1932` (adds, bumps, SHA-256 repository).
- **Claim:** fail closed. No patch, no checkout, no base, an unresolvable ref, a patch
  that does not apply, or a partial clone missing a blob each give no copy and leave
  `PDCA_TARGET` unset. **Checked:** `leaves.py:6714-6720` (completeness check via
  `rev-list --missing=print`) and the `return None` paths of `_publisher_copy`.
  **Test:** `:2250` through `:2349`. The partial-clone cell first shows that a copy
  missing a blob is reachable without the check.
- **Claim:** removing the copy never changes the checkout's files, and the copy is gone
  after the leaf returns, including on Ctrl-C during the clone or the session.
  **Checked:** `leaves.py:6504-6551` (`_writable`, `_rmtree_writable`,
  `_remove_publisher_copy`), and `:6705` (`--no-hardlinks`). **Test:** `:2022`, `:2057`,
  `:2066` (object modes and bytes compared before and after), `:2607`.
- **Claim:** old git is refused before any of the copy is built, and the copy is built by
  the git that check approved. **Checked:** `leaves.py:6903-6917`. **Test:** `:2373`, and
  `:2395` (a relative `PATH` entry and a directory-picking shim).
- **Claim:** sweep reclaims only a dead driver's marked copy. **Checked:**
  `template/src/pdca_harness/sweep.py:98-138`, `:287`. **Test:** `:2494`, `:2557`.
- **Claim:** the driver still commits, pushes and opens the draft PR. **Test:**
  `template/tests/test_publish_slice.py` unchanged and green, plus `:1510`.
- **Red → green:** with the production hunks reverted to `main`, 39 of the module's
  cells fail on assertions (no errors). With the patch, all 62 pass. The full offline
  suite passes (3225 tests; the 2 skips are pre-existing and in other modules), and the
  docs check passes.
- **Not run natively on Windows:** choosing `git.exe` by absolute path, clearing Git for
  Windows' read-only objects, and the case of a read-only file the leaf hard-linked into
  its copy. Docs 03 residual 8 lists all three.

**Known limitations, left for follow-ups:**
- When a tracked directory is replaced by a submodule, `git diff --stat` in the copy
  does not list the new gitlink.
- The submodule stand-in's `git init` should pass `--ref-format=files` so it still works
  once Git 3.0 makes reftable the default.
- `--no-hardlinks` copies the whole object store on every publish; `--shared` would
  avoid that but changes the docs' "copied, not hardlinked" wording.
- `sweep` imports all of `leaves` just for two constants.
- After a SIGKILLed driver, the sweep can remove the copy of a publisher that is still
  running, because ownership is the driver's pid.

https://claude.ai/code/session_01Kp2ALcr6rUjVVBdJ6bSM1L

Fixes #932

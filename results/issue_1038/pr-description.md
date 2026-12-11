## Summary
**User impact:** if your builder runs without a sandbox, it can make a different work item look finished and approved when it was never built or checked. Nothing warns you, and that item is skipped from then on.

This PR makes the harness notice. If anything outside the item being built changes while an unsandboxed builder runs, the build is refused and each affected item is named so you can check it by hand. It reports the change; it does not undo it.

Reported in [#1038](https://github.com/eduralph/pdca-harness/issues/1038).

**Depends on #1123** (the fix for #1089), which should merge first. This change was built and tested on `main` plus the open #1121, #1122, #1123 and #1124.

## What to look at
Who is affected: only builds that print `ran unconfined` (the `generic` builder family, `[leaves.builder] sandbox = false`, or a sandbox gap). Sandboxed builders behave as before.

To try it: with a `generic` builder, have it write `patch.diff`, a passing `check-gates.json` and an accepted `SUMMARY.md` into another planned bundle. Before this change your build succeeds and the other bundle reads `COMPLETE`. After it, your build is refused and the other bundle is named.

Behaviour changes for unsandboxed builds:

- **Run them one at a time.** A legitimate write elsewhere under the bundle root (a sign-off in another shell, another parallel lane) refuses the build too. With `lanes` above 1, a batch of unsandboxed builds can be refused on every pass until `max_passes`. Use `[driver].lanes = 1`, with no `PDCA_LANES` or `--lanes` above 1.
- **Some setups are refused before the builder starts:** the bundle root is missing or cannot be read in full, the bundle being built is not under it, it keeps changing while being recorded, or it holds a symbolic link to a directory (for example a linked `completed/`).

Limits that remain:

- A named bundle can still read `COMPLETE`. In particular, an unattended `flow` run with publishing on can go on to open a draft PR for that bundle in the same run. This was found by reading the code, not by running it. Skipping such bundles at publish is left as a follow-up.
- The refusal is not remembered: a later build records the changed bundle as its new starting point and does not name it again.
- A change made after the last check has finished walking (for example by a process the builder left running), or when the driver is killed before checking, is not reported.
- A builder able to override file permissions (root), or one writing through a pre-existing hard link into a directory closed to your user, can change files there unseen.
- Detection relies on file change times that an ordinary process cannot set back. That holds on POSIX systems; it is not established for Windows.

## Root cause
The driver compared only the bundle being built against its state at launch. An unconfined builder has the operator's write access to the whole bundle root, and a bundle's state is read from the files in it, so planted files in a sibling were taken as that sibling's real results.

## Fix
All production code is in `template/src/pdca_harness/leaves.py`:

- For an unconfined launch only, record the identity (device, inode, mode, size, mtime, ctime) of every entry under the bundle root except the current bundle. File contents are not read. A symbolic link is recorded with the identity of what it leads to.
- Compare before each retry and after the builder stops, including when it failed or raised. Print one stderr line per changed bundle, then refuse with `DoRefused` wherever the build would otherwise continue. A failed builder's own error still propagates.
- Fail closed: if the tree cannot be read in full, or changes while being walked, the bundle root is reported as not checked. At launch, a walk that raced another writer is retried up to three times.
- Nothing is written in any other bundle.

`docs/04-do.md`, `docs/09-configuration-reference.md` and the comments in `template/pdca.toml.jinja` describe the new behaviour. Two existing tests are adjusted: one for the extra return value of `_after_builder`, and one fixture now places its bundle under the bundle root.

## Verification
Line numbers are for this change applied on top of the prerequisite branches listed above.

- **Claim:** only unconfined builds walk the bundle root.
  **Checked:** `template/src/pdca_harness/leaves.py:7417`.
  **Test:** `template/tests/test_unconfined_sibling_bundles.py:1096` (sandboxed codex builder; controls).
- **Claim:** forged results, edited or deleted planning files, new bundles, and moved, archived or symlinked siblings refuse the build and are named, with nothing undone.
  **Checked:** `leaves.py:7008` (`_siblings_changed`), `leaves.py:7608` (refusal text at copy-in).
  **Test:** `test_unconfined_sibling_bundles.py:388-527`.
- **Claim:** the check runs before a retry, and a failed or crashed builder still has the sibling named.
  **Checked:** `leaves.py:7477-7478`, `leaves.py:7537-7538`.
  **Test:** `test_unconfined_sibling_bundles.py:671-731`.
- **Claim:** a tree that cannot be read in full, or changes during the walk, is never treated as unchanged.
  **Checked:** `leaves.py:6787` (`_sibling_walk`, including the second read of every entry at `:6899`), `leaves.py:6909` (`_sibling_record`).
  **Test:** `test_unconfined_sibling_bundles.py:575-669` and `:739-993`.
- **Claim:** an untouched bundle root, including a sibling with mode 000, does not block a build.
  **Test:** `test_unconfined_sibling_bundles.py:529-557`.
- **Red/green:** the new module has 51 tests. All pass with the change. With the production code reverted, 45 fail on assertions and the 6 `test_control_*` tests pass.
- **Suites:** the offline driver suite (3910 tests, 4 skipped) and the render/update-compat suite (52 tests) pass. Docs lint, site render and link audit are clean.

Fixes #1038

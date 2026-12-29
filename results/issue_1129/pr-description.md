## Summary
**User impact:** a finished build could be refused, and its result not taken in, only because someone else did some ordinary git housekeeping in the same repository while it was running, such as removing a worktree and adding it again. That someone can be you, a second `pdca` run or a quality gate.

This PR lets such a build through. Replaced directories that the harness itself runs git in are still refused, and so is another worktree's replaced metadata when it does not look like something git wrote.

The issue offered two ways out: document the refusal, or loosen the check. This PR loosens the check.

Reported in [#1129](https://github.com/eduralph/pdca-harness/issues/1129).

## What to look at
The change is in the safety check that runs after the builder stops and before its result is copied in. The question it asks is now split in two:

- **Directories the harness runs git in:** they must be the very same directories as at launch.
- **Another worktree's metadata:** what matters is what it contains. If the directory was replaced, nothing is ever written into it.

To reproduce on `main`: while the builder is running, run `git worktree remove --force <other>` and then `git worktree add --detach <other> origin/main` on a worktree that is not the builder's. Do refuses with "no longer the directory that stood there". The filesystem may give the new directory the old one's inode, and then `main` accepts it. The tests hold the old directory open so that this cannot happen.

**Behaviour change on hosts that cannot open a directory (Windows):**
- A changed file in another worktree's entry is now named and left, where `main` put it back.
- With no lane, a stray file or link left in place of such an entry is named for manual removal, not removed.

That code path was tested only by simulating such a host on Linux. It has **not** been run on native Windows.

## Root cause
After the builder stopped, every entry under `<common>/worktrees/`, and `worktrees/` itself, had to have the same device and inode as at launch, and this was checked before anything in it was read. `git worktree add` makes a new directory, so ordinary git by another owner looked like a swapped directory.

## Fix
All paths are in `template/src/pdca_harness/`.

- **Held to the launch record:** the common dir, the lane worktree, the lane's git dir, the target's own git dir when the target is itself a linked worktree (now recorded), and `worktrees/` while either git dir is in it.
- **Everything else in `worktrees/`:** judged by its contents, by the rules for an entry made since launch. If it was replaced, launch readings count neither for nor against it.
- **Git running during the check:** each directory is opened once, and reads and writes go through that handle. On Linux the recorded directories also stay open from launch to the last check, so a freed inode cannot be reused. `leaves.py` closes them.
- `worktree.py`: the small-file reader can now read relative to an open directory.
- `docs/04-do.md`: updated to match.

Known limits:
- A builder that swaps another worktree's git dir for a copy that reads as git's is no longer named. It could already add such an entry under another name, or edit the old one's `HEAD`.
- A check that lands while another `git worktree add` is part-way through writing its link files can still refuse the build. Running Do again is the remedy.
- macOS does not hold the directories open from launch, so a reused inode is still possible there.
- Follow-up work: if `worktrees/` itself is replaced during the check, findings from the replaced one can still be reported, which refuses the build. If file descriptors run out, the Linux hold-open is dropped without a message.

## Verification
- **Claim:** another worktree removed and added again, with a lane or without one, no longer refuses Do, and nothing is written into its entry.
  **Test:** `template/tests/test_builder_sandbox.py:1540` and `:1543`, using real git through `driver.advance`. Both fail without the fix and pass with it.
- **Claim:** a replaced entry that does not read as git's is still refused, named and left as it is.
  **Test:** `template/tests/test_builder_sandbox.py:1570`.
- **Claim:** the harness's own directories are still refused when replaced, even by a byte-identical copy.
  **Checked:** `template/src/pdca_harness/do_safety.py:1981-1984` picks out the lane's and target's entries.
  **Test:** `template/tests/test_builder_sandbox.py:1350`, `:2259` and `:2266`, among others.
- **Claim:** what was read in an entry counts only if its path still leads to it.
  **Checked:** `template/src/pdca_harness/do_safety.py:2074-2130`.
  **Test:** `template/tests/test_builder_sandbox.py:1943` and `:2013` run real git during the check.
- **Changed expectations:** three existing tests that pinned the old refusal for another worktree's byte-identical replacement now expect acceptance.
- **Suites:** the `test_builder_sandbox` module passes (110 tests). With the source changes reverted it fails. The root suite (62 tests) and the driver suite (4,434 tests, 5 skipped) pass, as do the docs lint and link audit.

Fixes #1129

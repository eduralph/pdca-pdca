## Summary
**User impact:** if the tool is stopped hard (out of memory, a closed terminal, a
reboot) while it is building or sizing an item, files that the automated worker
planted can later be taken as real results. An unbuilt item can show as built, or
even as complete, and is never built. The same can happen after a refused build
that could not undo, or deliberately left, something the builder wrote.

This PR makes the tool remember on disk that such a run was not yet checked. The
item then shows as `HELD`, with the differing files named, until a person puts
them right or accepts them.

Reported in [#1295](https://github.com/eduralph/pdca-harness/issues/1295).

It builds on #1294 (PR #1305), which added this record for gate runs, and on
#1129 (PR #1291).

## What to look at
- **Try it:** use a builder command that writes `patch.diff`, `check-gates.json`
  and an accepted `SUMMARY.md` into the item's folder, then sleeps. Kill
  `pdca run` with `kill -9`, then ask `pdca status`. Before: `COMPLETE`. After:
  `HELD`.
- **Nothing planted:** a killed run that changed nothing is not held. The next
  `pdca run` builds it as usual.
- **Behaviour changes to agree with:**
  - A refusal now lasts until it is put right. This includes a changed file too
    large to restore, which a later round used to build on.
  - If you edit `brief.md` after a killed build, the item is held, because your
    edit cannot be told from the builder's. Deleting the record accepts it.
  - A builder that runs unconfined is also refused if another item's record, or
    the folder holding the records, changes while it runs.
- **Size:** the diff is large. Much of it is tests (one new file of about 1,200
  lines) and documentation.

## Root cause
The before/after comparison around the builder (`do_safety`) and around the sizer
(`leaves._after_sizer`) lived only in the driver's memory. A killed driver, or a
refusal that ended with something still changed, left nothing for a later command
to check against, and a bundle's state is read from its files.

## Fix
- The unfinished-run record now has `do` and `sizer` windows beside `gates`. It is
  written as the last step before the process starts. If it cannot be written, the
  process is not started.
- The record is removed only after comparison, copy-in and put-back are over and
  the bundle reads as recorded. Otherwise it stays and holds the bundle.
- A record that was judged clean but could not be removed says so, and leaves out
  what the driver copied in. The messages then ask only to delete that file.
- For unconfined builders, the check of the bundle root names a changed record, or
  a changed record directory, as what it is.
- Records written by the #1294 version are still read.

## Verification
Paths are under `template/`, with line numbers as of this patch on top of #1294
and #1129.

- **Claim:** the builder and each sizer pass are recorded before they start.
  **Checked:** `src/pdca_harness/leaves.py:5875-5882` (builder),
  `src/pdca_harness/leaves.py:2766-2767` (sizer).
- **Claim:** the sizer's record is settled even if its clean-up raises.
  **Checked:** `src/pdca_harness/leaves.py:3005-3008`.
- **Claim:** the ways a build ends judge the record after clean-up.
  **Checked:** `src/pdca_harness/do_safety.py:605-611`, and its callers at
  `:769`, `:1050-1084` and `:1126`.
- **Claim:** a held bundle whose files would call for a build is refused.
  **Checked:** `src/pdca_harness/driver.py:48-49`.
- **Claim:** each window compares what its live check covers.
  **Checked:** `src/pdca_harness/unfinished.py:251-262`.
- **Test:** `tests/test_unfinished_do.py` (51 tests). It runs the real CLI in
  child processes and really sends SIGKILL. With the production change reverted,
  47 tests fail on assertions; the other 4 are controls. With it, all pass.
- **Suites:** the driver suite (4,605 tests, 5 skipped) and the root suite (62
  tests) passed, and docs lint, site render and link audit were clean.
- **Not run:** Windows, and a network file system.

## Known limits
- Not covered yet: a killed sign-off session (#1296) and the commands after the
  accept (#1297).
- A process that outlives a killed driver is seen only until a re-run has made its
  own comparison (#1289).
- In one `pdca flow` run, if one build changes a third item and a later build
  touches only that item's record, the later stop line says the item changed.
- A test file that was already unreadable before the build makes a failed or
  killed build hold the item, although nothing changed.
- A record whose name does not identify its item makes `pdca flow` hold every
  item, and say that the bundle root could not be checked.

Fixes #1295

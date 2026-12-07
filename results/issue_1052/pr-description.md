## Summary
**User impact:** When an AI builder works on a fix, it can tamper with the scratch
checkout it was given. The harness then did its own cleanup and checking in that
checkout without first making sure it was safe. As a result it could silently move
one of your real branches (for example, reset `main` to an older commit), or report
green checks for code that differs from the patch it shows you. In both cases nothing
told you. A worktree you had parked on a branch could also be left switched off it
after a run that never actually started.

This PR makes the harness check that scratch checkout before every git step it runs
there. It never moves a branch it does not own, and it either checks exactly "base +
the patch" or refuses and names the file that is wrong.

Reported in [#1052](https://github.com/eduralph/pdca-harness/issues/1052).

> **Depends on #1051** (Do restores bundle inputs, still open), which rewrites the same
> Do launch block in `leaves.py`. This branch was built and verified on `main` + #1051.
> Merge #1051 first, or expect conflicts in `_do_build_command`.

## What to look at
- **The crux:** the lane-git helpers at the top of `worktree.py`. Every lane reset
  writes the base commit's tree itself and refuses state it did not check. Every tree
  handed to a gate, to `pdca try` or to publish is proved to be the base (+ patch)
  before use. In `leaves.py`, the Do launch block detaches the lane during the build
  and puts it back afterwards.
- **Try it:** in a scratch repo with a lane, make a fake builder that runs
  `git -C "$PDCA_WORKTREE" symbolic-ref HEAD refs/heads/victim`, then run Do and the
  gate read. On `main`, the `victim` branch moves to the base. With this PR it does
  not, and Do refuses copy-in, naming the lane's HEAD.
- **Behaviour you will notice:**
  - Every lane reset rewrites all files, so their mtimes change.
  - Every gate read hashes the base tree.
  - A main checkout with per-worktree config settings of its own (`config.worktree`)
    now gets no lane. The refusal names the file and gives the way out:
    `git config --worktree --unset …`, then `git worktree remove --force <lane>`.
  - All of these are written up in `docs/04-do.md` §Isolated in a worktree.
- **Size:** most of the diff is the new test file (about 2,100 lines) and docs. The
  production change is about 120 KB, across `worktree.py`, `leaves.py`, `sweep.py`
  and `progress.py`.

## Root cause
The builder can write its lane's git directory (`HEAD`, `index`, `ORIG_HEAD` /
`MERGE_*`, `info/sparse-checkout`, `logs/`, `commondir`, `gitdir`), the lane's `.git`
file and the shared `objects/`. The driver then ran porcelain git there, outside any
sandbox, and trusted all of it. A `reset --hard <base_ref>` under a planted symbolic
HEAD moves that branch. A swapped loose object behind a base blob id is checked out as
if it were the base. Index flags, sparse patterns and links decide what the reset
writes and where. A redirected `.git` or `commondir` makes the driver run another
repository's smudge filter.

## Fix
- **Refs.**
  - Do detaches the lane at the base for the whole build, also when the lane was
    attached to a branch (the default-branch fallback).
  - After the builder stops, `_lane_head_kept` puts a HEAD that names a branch, cannot
    be read, or names no commit back detached at the launch commit, and refuses
    copy-in, naming the path. This also runs after #1029's `.git` put-back, and before
    each retry.
  - A launch record (`record_launch` / `settle_launch`) means a killed driver's next Do
    never treats a planted branch as the held one.
- **Resets** (`_checkout` / `_reset`) move no ref but the lane's HEAD. They:
  - write the commit's tree from a fresh index;
  - remove `ORIG_HEAD`, `MERGE_*`, `REBASE_HEAD`, `rebase-*/`, `sequencer/` and the
    other in-progress state with `update-ref --no-deref -d`, which also works under
    reftable;
  - drop index flags, sparse patterns and links;
  - find stale files from the previous HEAD commit's tree (`ls-tree`), never the index.

  `ensure`, `rebuild_for_gate`, `stage`, `sweep_lane` and the put-back (`reattach`)
  all use them. `reattach` attaches the branch only as its last step, so a failed
  put-back leaves the lane detached, not half-attached.
- **Proving the tree.** `_not_base` hashes each stored tree object from the root
  down. It then compares the index with the parsed entries using canonical modes and
  hashes the checked-out files.
  - A file a checkout filter rewrites (`eol`, `ident`) is accepted only if checking
    it out from a private object directory reproduces the bytes on disk. Otherwise
    the read refuses, naming the real cause.
  - Binary hunks are applied from the patch's own data, never from the shared store.
  - This covers `rebuild_for_gate`, `stage`, `_overflow_create` and `for_publish`.
- **No git elsewhere.** `_lane_git_dir` refuses a lane whose `.git`, `commondir` or
  `gitdir` point elsewhere, or whose `config.worktree` sets anything but sparse
  checkout's own keys, including settings `git worktree add` copied from the main
  checkout. Fresh lanes name that file in the refusal (`_added_refused`).
- **Refused launch.** A builder counts as started only once its process really ran:
  - an exec probe through the memory wrapper;
  - a preflight for a missing command, `#!` interpreter or `#!/usr/bin/env X`.

  Until then, a Do failure puts a lane held on a branch back on that branch, whole.
  That covers a normal return from an interactive Do whose wrapper exited first.
- **Docs.** `docs/04-do.md` and `docs/07-crosscutting.md` now describe the lane-trust
  guarantee, the sweep and the refused-launch rule. The `rebuild_for_gate` docstring's
  "attests exactly base + patch.diff" is corrected. docs 04 "What it still does not
  cover" lists what remains (see below).

## Verification
Base lines are on `main` @ `0304352`. Patched lines are on `main` + #1051 + this PR.

- **Claim:** no lane git moves a ref except that lane's own HEAD.
  - **Checked:** on `main`, `rebuild_for_gate` resets to the base ref with
    `reset --hard` (`template/src/pdca_harness/worktree.py:290`). `stage` and `ensure`
    do the same (`:360`, `:410`). The default-branch fallback attaches the lane
    (`:123`).
  - **Now:** `detach_at` / `_checkout` / `_reset` (`worktree.py:327`, `:441`, `:470`)
    and `_lane_head_kept` (`leaves.py:4675`).
  - **Test:** `NoRefMovesThroughTheLane` (`test_gate_input_integrity.py:328`). It
    covers a planted HEAD for `main`, another lane's branch and a new name; a planted
    `ORIG_HEAD`; a detached build under the fallback; a retry; a killed driver; and a
    HEAD planted beside a `.git` redirect. It also runs `NoPlantedInProgressRefSurvives`
    on both ref backends (`:707`, `:771`). Primary `for-each-ref` output must be
    byte-identical before and after.
- **Claim:** the gated tree is exactly base + `patch.diff`, or the read refuses,
  naming the path.
  - **Checked:** `_not_base` (`worktree.py:668`) runs after every reset, and
    `_stored_tree` (`:553`) hashes each tree object.
  - **Test:**
    - `ASwappedObjectNeverReachesAGate` (`:1269`) covers a plain swap, a CRLF swap under
      `*.sh text eol=lf` (the script must not exit 0), an `ident` swap, a swapped
      subtree, the overflow path and the sweep.
    - `ABinaryHunkIsAppliedFromItsOwnData` (`:1491`).
    - Green guards: `WhatGitCheckedOutRightStillGates` (`:1558`, `* text=auto` CRLF and
      an untouched `ident` file) and `ATreeStoringModesGitReadsOtherwiseStillGates`
      (`:1601`, `100664` and zero-padded `040000`).
    - `AnExpandedIdentIsRefusedForWhatItIs` (`:1666`) checks the refusal names the real
      cause.
- **Claim:** no builder-written lane state drives the driver's git.
  - **Test:** `NoLaneStateIsHonoured` (`:1712`) covers skip-worktree plus `rm`, a
    narrowed sparse pattern, an `index` link, a `logs/HEAD` link and `MERGE_AUTOSTASH`
    (`git stash list` must be unchanged). It also covers a `.git` / `commondir`
    redirect to a repo with a smudge filter, and a `config.worktree` filter after a
    killed driver; in both, the marker file must never be written. Finally it covers a
    copied `config.worktree` (`:1987`), which must be refused, naming the file.
- **Claim:** a refused launch leaves a held lane whole, and a stale tracked-then-ignored
  file is removed.
  - **Test:**
    - `ARefusedLaunchLeavesAHeldLaneWhole` (`:856`) covers failures after the reset; an
      interrupt; a command, interpreter or `env` interpreter that is not there (24
      subtests: unwrapped, `env --` and real `systemd-run`, each headless and
      interactive); and a wrapper that exits before the probe. It also checks that a
      failed put-back stays detached and that an untouched lane is left as found. Each
      asserts HEAD is on the branch, index and files match its tree, and
      `git status --porcelain --ignored` is empty.
    - `AStaleTrackedThenIgnoredFileGoes` (`:2050`).
- **Red without the fix:** `engine/scripts/run-verify.sh` reverts every production
  hunk and keeps the test.
  - Without the fix, `test_gate_input_integrity` fails 131 cells (stale-file and
    "starts" guards are green by design).
  - With the fix, it passes (49 tests), and `test_driver_slice` passes (118).
  - The most recent fixes (interactive wrapper exit, `env` shebang, `config.worktree`)
    were also reverted one at a time on top of the full patch, and each one's cell
    turned red.
- **Full suite:** 3454 tests. The one failure is
  `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`['PATH'] != []`), which fails the same way on the base without this PR. The docs
  check passes.

**Known gaps, not fixed here (follow-ups):**
- `_overflow_create` and `for_publish` do not yet apply the `config.worktree` refusal.
  The overflow and pre-push trees accept a copied non-sparse setting the reusable lane
  refuses. Either extend the refusal or narrow the claim in `docs/04-do.md`.
- `_env_shebang_missing` does not judge GNU `env -S --` / `--split-string=` lines. A
  missing interpreter there leaves a held lane detached.
- A headless Do whose memory wrapper exits **0** before the probe returns normally and
  leaves a held lane detached. Only a non-zero exit, or the interactive case, is
  handled. The driver's only wrapper (`systemd-run`) exits non-zero when it runs
  nothing. `docs/07-crosscutting.md` and `docs/04-do.md` currently over-state this.
- Other remaining gaps are listed in docs 04 "What it still does not cover":
  - files written inside a submodule (gitlink) directory;
  - a FIFO in the shared object store (a liveness issue);
  - launchers that start even though the builder they run does not (`#!/bin/sh` →
    `exec node`, a bwrap argv with a missing inner command).

Fixes #1052

https://claude.ai/code/session_01Kp2ALgRC1uB2WWcBajiXpV

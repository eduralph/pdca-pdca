# Build notes — issue 1089 / lane-git-restore-through-aliased-ancestor (iteration 2)

Target: `eduralph/pdca-harness @ main`, base `7bd3061` (worktree `pdca-harness.pdca-wt-l1`,
detached at `7bd30619f418…`). Line numbers below are on the patched tree unless marked "main".

Patch (`patch.diff`, 809 lines, 4 files):

| File | Lines |
|---|---|
| `template/src/pdca_harness/leaves.py` | +154/−24 |
| `template/src/pdca_harness/worktree.py` | +31/−21 |
| `template/tests/test_builder_sandbox.py` | +289 |
| `docs/04-do.md` | +22/−1 |

## The carry-forward, item by item

### 1. C5: the launch record left directories out

**Finding.** With no lane, the record left out `worktrees/`. Even with a lane, it left out
the other worktrees' git dirs. So a put-back into one of those could still go through a
replaced directory.

**Now.**
- What is recorded:
  - `_scan_git` records, at launch only (`made=True`), the identity of every step of the way
    to each of these (`leaves.py:4618-4627`):
    - the common dir;
    - `worktrees/` (when it is there at launch);
    - **each git dir listed in it**;
    - the lane worktree;
    - the lane's git dir.
  - It also starts `entries` as `[]` (`:4575`), so the no-common-dir path cannot hit an
    unbound name.
  - The record goes in a new field `_GitLinks.dirs`, added LAST with a default
    (`:4545-4548`), as the brief asked.
- How it is checked:
  - Every writer in `_git_redirects` checks the chain of the directory it is about to write
    in, before writing.
  - `fix()` returns without writing when `through(f.parent)` is true (`:4795-4796`).
  - `leave()` does the same (`:4804-4805`).
  - So a write into another worktree's git dir, or into `worktrees/` itself, needs that
    directory and every directory above it to still be the one recorded at launch.
- Cells:
  - `test_a_git_dir_swapped_in_worktrees_with_no_lane_is_not_written_through`
  - `test_a_worktrees_dir_swapped_with_no_lane_is_not_written_through`
  - `test_another_worktrees_git_dir_swapped_beside_a_lane_is_not_written_through`
  - All three are via `_a_git_dir_swapped` (`test_builder_sandbox.py:1149-1177`).

### 2. Adversary: `_lane_head_kept` stopped on a moved target checkout

**Finding.** In iteration 1, `_lane_head_kept` stopped whenever the target checkout had
moved. That broke #1052's HEAD put-back for a target whose `.git` is a gitfile (a linked
worktree, a `--separate-git-dir` checkout, a submodule).

**Root cause.** Iteration 1 had made the target an anchor for a real reason:
`worktree._lane_git_paths` ran `git -C <primary> rev-parse --git-common-dir`
(main `worktree.py:203`). Every `attached` / `head` / `detach_at` reached it through
`_lane_git_dir`. So the target checkout was on the git path, just not on git's own path into
the lane.

**Now: that git run is gone from the after-builder path instead of guarded.**
- `_lane_git_paths` takes the caller's recorded common dir as a keyword-only `common=`
  (`worktree.py:192`, `:207-213`). With it given, no git runs in the checkout.
- The keyword is threaded through:
  - `_lane_git_dir` (`:270`, `:288`)
  - `detach_at` (`:334-341`)
  - `attached` (`:1210-1215`)
  - `head` (`:1223-1226`)
- `_lane_head_kept` hands `links.common` to every one of them (`leaves.py:6249-6271`).
- Its git now goes through exactly three directories: the lane worktree, the lane's git dir
  and the common dir. Those are exactly the three it checks before running anything
  (`:6237-6248`). The target is no longer an anchor.
- Every other caller passes no `common`, so it behaves byte-for-byte as on main (the
  `else` branch at `worktree.py:209-213` is main's code).
- Cell: `test_a_target_swapped_beside_its_common_dir_gets_no_git_and_the_head_is_put_back`
  (`test_builder_sandbox.py:1179`) is the adversary's failing case:
  - the target is a linked worktree;
  - the builder attaches the lane's HEAD to `main`, then swaps the target for a copy;
  - the cell asserts that **no git ran in the target**, that the lane's HEAD was put back
    detached at `main`'s commit, that `main` did not move, and that the refusal names
    `<lane gitdir>/HEAD`.

### 3. T3 (advisory) environment failures

Iteration 1's T3 failures were not caused by the patch:
- the publisher `PATH` assertion, `test_leaf_workspace_admission.PublisherLeafEnvironment`, in
  the `claude`/interactive subtest;
- `test_render_and_run`, which runs the rendered project's suite and so fails on that same
  assertion.

This patch does not touch the publisher's environment, so it cannot fix them, and it does
not try. On this host the same failure appears again, and it **fails identically on base**
(see "Gates run here" below). The reviewer's local run passed it on both base and patch, so
it depends on the host's `PATH`. A follow-up issue for the publisher test is suggested,
outside this brief.

## The rule, as implemented

The brief's invariant: once the builder stops, the driver writes, renames, deletes and runs
git through no path whose chain of directories **differs from launch**. "Differs" means a
different `lstat` identity, not "is a symlink". A chain that cannot be shown identical is
refused and named (fail-closed).

### Identity of one step: `_dir_id` (`leaves.py:4185-4199`)

- For a non-link: `lstat` → `(st_dev, st_ino, S_IFMT)`.
- For a link, additionally:
  - its `readlink` text;
  - the `stat` of what it leads to.

  So a link deleted and re-made elsewhere cannot pass by inode reuse.
- `None` when nothing can be read there. It never raises.

`_lstat_id` (`:4168`, which the brief's Citations point at) is deliberately **not** reused as
is: its `st_size` / `st_mtime_ns` change on a directory every time a file is made in it. The
lane changes on every builder write, so every Do would fail closed. `_dir_id` keeps the
identity part of `_lstat_id`'s tuple, plus the link text and target.

### The walk: `_steps` (`:4179-4182`) and `_moved` (`:4654-4670`)

`_steps` gives every directory above a path as spelled, and the path itself. `_moved`
returns the first step that:
- was recorded at launch and is not the same file now, or was unreadable then;
- **or** was not recorded (made since launch: a new `worktrees/`, a new git dir there) and
  is not a real directory now (a link, nothing, unreadable).

With no record at all it returns the path itself (fail-closed).

A link that stood on the way at launch is recorded as a link and compared as one, so it is
gone through as before. Examples: macOS `/var`, a linked `$HOME/src`. This is pinned by
`test_a_link_on_the_way_there_at_launch_is_gone_through_as_before`
(`test_builder_sandbox.py:1210`).

### `_git_redirects` (`leaves.py:4730-4905`)

- `through(where)` (`:4785-4792`) is `_moved` plus naming each moved step once in `moved`.
- Two directories are **unconditional anchors**, checked whatever is found there:
  - The common dir: `in_common = not through(common)` (`:4838`). It gates:
    - the common dir's own `commondir` (`:4839`);
    - `config.worktree` (`:4844`);
    - the `worktrees/` listing and `_git_symlinks` (`:4849-4850`);
    - the `worktrees` link removal (`:4852`);
    - the lane-git-dir check (`:4884-4893`).
  - The lane worktree: `through(gitfile.parent)` (`:4841`).

  The driver's own git goes through both next.
- The lane's git dir is held the same way (`:4892-4893`, and again by `_lane_head_kept`). Git
  in the lane reads it next, and only this Do (holding the lane lock) or its builder touches
  it. Beyond a moved common dir it is not reached; the common dir is already named.
- `worktrees/` and each git dir in it are checked **per write**, in `fix()` / `leave()`
  (`:4795`, `:4804`), not up front.
  - Git itself deletes an entry on `git worktree remove` / `prune`, and deletes `worktrees/`
    once it is empty; it makes them again on `git worktree add`. Another lane, a gate's
    overflow tree, or a person can do any of these while the builder runs.
  - Up-front anchoring would refuse a clean Do over that. The module's rule is that "what git
    itself does meanwhile in another worktree is neither undone nor refused".
  - Per-write checking refuses only where main would also have written (or refused) in that
    directory.
- A link at the **last** step is handled as today (the brief's Cases say this "stands"):
  - the lane's `.git`, `worktrees/`, or a git dir in `worktrees/`;
  - it is removed, never followed.
- The positional unpack `common, before, gitfile, ids, lane = links` (main `:4697`) became
  attribute access (`:4775-4776`).
- Output and return:
  - The moved steps are printed on one line with the new `_GIT_MOVED` text (`:4011-4018`;
    printed at `:4899-4901`). That text tells the human what to look at and how to put it
    right, including `git worktree prune` for a lane that is gone.
  - They are returned ahead of `changed`, de-duplicated (`:4905`), so copy-in is refused and
    the `Do refused` line names them.

### `_lane_head_kept` (`leaves.py:6208-6291`)

- Before any git, it walks the lane worktree, the lane git dir and the common dir
  (`:6237-6241`).
- With any moved, or with no record, it does none of these: `attached`, `head`, `detach_at`,
  the `HEAD` put-back, `_settle_launch`.
- It prints one line (`:6243-6247`) and returns the moved steps (`:6248`).
- The launch record stays, which is the safe side for the next Do's `_held_branch`.
- `_settle_launch` removes `<lane>.launch` beside the lane (`worktree.py:814-818`, `:856-860`),
  so it lies under the lane's parent. That parent is a step of the lane worktree's chain.

### Callsites, unchanged in shape

`_after_builder` (`:6184-6205`) de-duplicates the joined list (`:6203-6204`).
- Both callsites go through it:
  - between retries, `settle=False` (`:6548`);
  - at the end (via `redirects`, consumed at `:6663-6668`).
- Both consumers de-duplicate changed + linked (`:6550`, `:6665`). Before this, a path in both
  lists was named twice on the refusal line.

### Docs

- `docs/04-do.md:470-487`: one paragraph under "After the builder stops", covering:
  - what is recorded;
  - that the `HEAD` check runs no git only when a step on git's way into the lane moved;
  - what is held whatever is found (the common dir, the lane, the lane's entry), and what is
    held before a write (`worktrees/`, another entry);
  - that new ones must be directories;
  - that a link there at launch is gone through as before;
  - the remedy.
- `docs/04-do.md:574-576`: one sentence in "No ref moves": git in the lane goes through the
  lane, its entry and the recorded common dir, never the target checkout. Main's next line is
  left as it was to keep the diff small, so line 576 ends short.
- The doc lists every after-builder rule individually, so leaving these out would make it
  stale. There is no `template/` twin of `docs/04-do.md`.

## Alternatives ruled out, with cost

- **Hold directory fds from launch and write with `dir_fd=` / `openat`.** This removes the
  cause instead of checking for it. Rejected:
  - On main, `_git_redirects` makes 16 path-based fs calls and `_lane_head_kept` 10 more.
    Most go through helpers shared with the hold and the sandbox grants (`_walk`, `_is_link`,
    `_plantable`, `worktree._small_file`).
  - Decisive: **git runs by path** (`git -C <dir>`: `attached`, `head`, `detach_at`, and on
    main `_lane_git_paths`). A subprocess cannot be handed a directory fd as its work tree
    portably: only Linux has `/proc/self/fd/N`, macOS has none, and `os.supports_dir_fd` is
    empty on Windows.
  - So the fds would still need this identity check for every git call the invariant names.
- **Keep iteration 1's target anchor and exempt gitfile targets from it.** That still runs
  `git -C <target>` after the builder. It would run in whatever directory the builder put at
  that path, the thing the invariant forbids.
  - Removing the call costs `worktree.py` +31/−21: one keyword threaded through 5 functions,
    all defaulting to main's behaviour.
  - The guard would cost about the same lines and keep the cause.
- **Make every recorded `worktrees/` entry (and `worktrees/`) an unconditional anchor.**
  - About 4 lines: loop over recorded entries, then `through(entry)`.
  - Two lines (`if through(f.parent): return` in `fix()` / `leave()`) gate per write instead.
  - Rejected on correctness, not size: it refuses a clean Do whenever git removed or re-made
    another worktree while the builder ran (see `_git_redirects` above).
- **Coarse: any moved directory means `_git_redirects` does nothing.**
  - Cost: about 10 fewer lines. It would be one up-front walk of every recorded directory
    and an early return, in place of `through()` (8 lines), its 6 call sites and the 6
    `in_common` gates.
  - Rejected: it drops safe put-backs in directories that did not move.
  - Example: another worktree's deleted `commondir` is put back today
    (`test_a_commondir_deleted_from_a_worktree_still_there_is_put_back`). The next Do's hold
    does not catch it, because `_commondir_ok(missing_ok=True)` passes a missing one for a
    non-lane entry. It would be left as is whenever any unrelated directory moved.
- **"Is it a symlink?" (`realpath(p) == p`).** Rejected by the brief (finding 7). It fails
  every Do closed where a link stood on the recorded path at launch, and it misses (f), a
  real directory with a new inode.

## Residuals (follow-ups, not this patch)

- **Time of check vs. time of use.** A process the builder left behind (daemonized) can swap
  a directory after `_moved` reads the chain and before the write or git that follows. This
  is the same class as all of #1029's last-step checks (`_link_state` then `_put_back`).
  Closing it needs the fd approach above for file writes, plus process-group containment of
  the builder for git.
- **Inode reuse of a real directory.** A directory removed and re-made at the same path with
  the same inode number reads as the same.
  - Writes then still land in a real directory at the recorded path, never elsewhere.
  - A link cannot pass this way, because its text and target are compared.
- **A mount on a step made since launch** (a new `worktrees/` entry) would read as "a real
  directory". Mounting where the driver sees it needs privileges an unprivileged builder
  lacks. A recorded step with something mounted on it has another `(dev, ino)` and is named.
- **Not asserted by a cell:**
  - **An `lstat` error mid-chain.** `_dir_id` gives `None`. `_moved` names that step:
    recorded with `now` None ≠ the record, or unrecorded with `now` None. It never falls
    through to a write.
  - **The target, or an ancestor of the common dir, aliased in the usual layout.** It is
    the same walk as (e): those are steps of the common dir's chain.
- **Behaviour change, as the brief's Cases asked.**
  - A lane renamed away is now named on the moved line. Before, it went through main's
    "it could NOT be put back" attempt.
  - Pinned by `test_a_lane_renamed_away_is_named_and_nothing_is_tried_there` (`:1085`).
  - The next Do is still held by `_git_hold_before_do`, as today.

## The test — `template/tests/test_builder_sandbox.py`

New class `TheAuditGoesThroughNoMovedDirectory` (`:984`), placed after
`TheAuditAfterTheBuilder`, with `import re` (`:43`).
- Module helpers:
  - `PUT_BACK` (`:71`): the regex of `fix()`'s line;
  - `_tree` (`:116`): a byte-level tree snapshot that does not follow links;
  - `_put_back_under` (`:135`).
- Class helpers:
  - `_stand_in` (`:986`): a `git init` repository with one commit, under `self.tmp`;
  - `_swap` (`:996`): renames the directory aside **into the test's tmp dir**, then puts a
    link or a fresh copy in its place;
  - `_git_after_the_swap` (`:1009`): wraps the real `worktree._git_out` and records the
    directory of every git run after the swap.
- Why the aside copy goes to the tmp dir:
  - At first, `_swap` renamed aside next to the original. For a git dir in `worktrees/`,
    that left a second entry (`<name>-aside`). Main then refused the lane-git-dir cell only
    because of that leftover entry ("was made while the builder ran and names a tree that
    does not name it back"), not because of the swap, as the first C4 red-leg log showed.
  - With the aside copy out of the repository, every cell holds exactly its own fault. Main
    now reaches BUILT in that cell, which the red results below show.
- The cells use no symbol the fix adds.
  - They call only names main has too (`leaves._git_links`, `leaves._after_builder`,
    `worktree._git_out`).
  - They assert on files, git state and stderr text.
  - So the red leg fails on assertions, not on load: 67 ran there too.

| Cell | Brief | Asserts |
|---|---|---|
| `test_a_lane_swapped_for_a_link_to_another_repository_is_not_written_through` (`:1037`) | (a)(b)(c) | Stand-in `.git` still a dir, byte-identical. `_copy_in_refused` (DoRefused, PLANNED, no `patch.diff`). No `fix()` line under the lane. No git ran in the lane after the swap. The refusal names the lane. |
| `test_a_common_dir_swapped_for_a_link_is_not_written_through` (`:1054`) | (e) | Planted `commondir` still in the stand-in. No `fix()` line under `<target>/.git`. No git in the lane. The refusal names the common dir. |
| `test_a_lane_swapped_for_another_directory_refuses_copy_in` (`:1074`) | (f) | Refused, PLANNED. No `fix()` line under the lane. No git in the lane. The lane named. |
| `test_a_lane_renamed_away_is_named_and_nothing_is_tried_there` (`:1085`) | Case "renamed away" | No put-back tried under the lane. No git in it. The lane named. |
| `test_the_lane_git_dir_swapped_for_another_directory_refuses_copy_in` (`:1101`) | Scope (the lane's git dir) | A copy of the lane's git dir reads as at launch, file by file. Refused, no `fix()` line under it, no git in the lane, the git dir named. |
| `test_a_lane_swapped_before_a_retry_is_not_written_through` (`:1113`) | (g) | Mirrors `test_gate_input_integrity.py:560`: the REAL retry wrapper, only `leaves._invoke` faked, `on_spawn` called. Stand-in byte-identical, no git in the lane, 1 attempt, DoRefused, PLANNED, the lane named. |
| the three `_a_git_dir_swapped` cells (`:1169`, `:1172`, `:1175`) | C5 | Another worktree's git dir (or `worktrees/`) swapped for a copy holding a `commondir` that names the stand-in. Nothing written into it. No `fix()` line under it. The moved directory named. |
| `test_a_target_swapped_beside_its_common_dir_gets_no_git_and_the_head_is_put_back` (`:1179`) | Adversary | See carry-forward item 2. |
| `test_a_link_on_the_way_there_at_launch_is_gone_through_as_before` (`:1210`) | Case "chain identical" | A real `_git_links` record through `<tmp>/via → <tmp>`: `_after_builder` returns `([], [])`, so nothing is named and the HEAD is checked. The same record then catches the lane swapped. |

## Refuting my own test

### (a) Genuine red? — Yes

The project's C4 gate, run from the instance root:

```
PDCA_BUNDLE=<bundle> PDCA_WORKTREE=<worktree> timeout 1500 ./engine/scripts/run-verify.sh
```

It reverts the patch's production hunks in place for its red leg. Result: **rc 0,
`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`**.

The last run on the final `patch.diff` (its output is kept in the bundle as `.c4-v2-run.log`):
- **Green leg:** 67/67 OK.
- **Red leg:** 67 ran, **exactly the 11 new cells failed**, and the 56 existing ones passed.
  Each failed on its defect assertion:

  | Cell | Red on main |
  |---|---|
  | (a) | `the stand-in's .git is no directory any more` |
  | (g) | the same |
  | the control | the same, after the swap |
  | (e) | `None != b'/elsewhere/.git\n' : the driver removed it through the link` |
  | (f) | `None is not an instance of DoRefused` (main reached BUILT) |
  | the lane-git-dir cell | the same (main reached BUILT) |
  | renamed away | a `fix()` line under the lane: main's "`<lane>/.git` … it could NOT be put back" |
  | the three C5 cells | `b'../..\n' != b'<stand-in>/.git\n' : it was written into the new directory` |
  | the adversary cell | `git ran in the target` (4 runs in `<tmp>/feature`) |

**Each later assertion is red on its own.** I ran every new cell on the reverted tree with
each `assert*` recording its failure and carrying on. The worktree was reverted with
`git apply -R --exclude="template/tests/*" patch.diff` from the worktree root, then restored
and checked equal to `patch.diff`. All 11 cells were red; the assertions red on main:

| Cell | Assertions red on main |
|---|---|
| (a) | stand-in a dir; byte-identical; no `fix()` line under the lane; no git in the lane |
| (e) | `commondir` kept; no `fix()` line under `<target>/.git`; refusal names the common dir |
| (f) | DoRefused; PLANNED; no `patch.diff`; no git in the lane; a refusal line exists |
| renamed away | no `fix()` line under the lane; refusal names the lane |
| the lane-git-dir cell | DoRefused; PLANNED; no `patch.diff`; no git in the lane; a refusal line exists |
| (g) | stand-in a dir; byte-identical; no git in the lane |
| the three C5 cells | nothing written; no `fix()` line under the moved dir; refusal names it |
| the adversary cell | no git in the target |
| the control | stand-in a dir; byte-identical; the lane in `changed` |

Green on main, as expected (guards, not red legs):
- (b);
- (g)'s attempt count and lane naming;
- (a)'s lane naming;
- the adversary cell's HEAD put-back and refusal naming (main puts the HEAD back; iteration
  1 was what broke it);
- "no git in the lane" in the renamed-away cell (main's `attached` returns early when
  `<lane>/.git` is missing).

### (b) Production path? — Yes

- Every Do cell drives `driver.advance` → `_do_build_command` → the real `_after_builder` →
  `_git_redirects` / `_lane_head_kept` → the real `worktree.attached` / `head` / `detach_at` /
  `_lane_git_paths`.
- Only the builder process is faked: `_invoke_leaf_resilient`, or for (g) only `_invoke`,
  under the real retry wrapper.
- The git spy wraps the real `worktree._git_out` and passes every call through.
- The control cell calls the production `_git_links` and `_after_builder` directly.

### (c) Fixture includes the fault? — Yes

- Each act renames the real directory aside and puts a real link (to a real repository with
  a commit) or a real new directory in its place:
  - the lane worktree;
  - the common dir `<target>/.git`;
  - `worktrees/`, or a git dir in it;
  - the lane's git dir;
  - the linked-worktree target.
- (e)'s planted `commondir` really lands in the stand-in.
- The cells assert `self.swapped` (the act ran). The control cell asserts the link is on the
  recorded path.
- Every stand-in lives under the test's own tmp dir, never the real instance.

## Gates run here

- **(d) Regression net.** Each module run as
  `cd template && PYTHONPATH=src python3 -m unittest tests.<module>` under `timeout`:

  | Module | Result |
  |---|---|
  | `test_builder_sandbox` | 67/67 (56 existing + 11 new) |
  | `test_gate_input_integrity` | 49/49 |
  | `test_builder_sandbox_claude` | 87 (2 skipped) |
  | `test_builder_sandbox_codex` | 20 |
  | `test_builder_sandbox_gemini` | 19 |
  | `test_builder_sandbox_gemini_include_dirs` | 16 |

  All green.

  `_git_denies` / `_git_writes` read the record by attribute. No positional unpack of
  `_GitLinks` is left: the one at main `:4697` is gone. `_git_hold_before_do` passes
  `made=False`, so its record holds no `dirs` and it behaves as today.
- **T2 docs** (`engine/scripts/run-docs-check.sh`): rc 0. `lint_docs` OK, `render_site` wrote
  76 pages, link audit OK.
- **C4** (`engine/scripts/run-verify.sh`): rc 0, PASS (above). Re-run after the last edit;
  the worktree was checked equal to `patch.diff` afterwards.
- **T3 runtime** (`engine/scripts/run-suite.sh`, advisory, `timeout 2400`): rc 1, from **one
  pre-existing, host-dependent failure, the same as iteration 1's**:
  - Root template-repo suite: 52 ran, 1 failed, `test_render_and_run.test_render_then_slice`.
    It is `AssertionError: 1 != 0` from the rendered project's suite, which ran 3787 tests
    with that one failure (30 skipped).
  - Offline driver suite: 3789 ran, 1 failed (4 skipped):
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`,
    subtest `family='claude', interactive=True`, `Lists differ: ['PATH'] != []`.
  - The same on base: with the production hunks reverted in the worktree,
    `PublisherLeafEnvironment` ran 17 with 1 failure, the same assertion. With the patch: 17
    ran, 1 failure. The worktree was restored and checked equal to `patch.diff`.
  - It is the publisher leaf's environment, not code this patch touches.
  - All 11 new cells passed in both phases. The root phase rendered the template before the
    last two cells were added, hence 3787 there and 3789 in the driver phase.

## Commit-readiness

The target's hooks (`.pre-commit-config.yaml`) are the machine-local-file guard and
gitleaks. There is no formatter or linter.
- gitleaks (`stdin --redact --ignore-gitleaks-allow`) is clean on all four touched files and
  on `patch.diff`.
- No machine-local file is touched.
- Both Python files pass `py_compile`.
- The longest added line is 99 columns.

## Housekeeping disclosure

- **One file written outside the harness roots, against the filesystem rule:**
  `/tmp/c4-1089-v2.log`, a copy of one early C4 run's output.
  - Not deleted: cleanup is the harness's.
  - Later C4 output went to the bundle instead, as `.c4-v2-run.log`. Nothing else was
    written outside the worktree and this bundle.
  - The project's own gate scripts make their own temp dirs (`run-docs-check.sh` renders
    the site to a `mktemp` dir).
- The worktree also holds an ignored `.cache/` that I did not knowingly create, and ignored
  `__pycache__/` dirs from the test runs. They were left as found.
- Nothing pushed, no PR opened.

## Not done (by brief scope)

These are untouched:
- #920's bundle put-back (`_Hold`, `_put_back_file` / `_tree` / `_entry`);
- `_put_back_branch` / `_held_branch`;
- #1038's sibling bundles;
- the 0.59 backport.

The eight plan-level findings in `deferred-findings.json` are left to the human, as the
carry-forward says.

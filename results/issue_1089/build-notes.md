# Build notes — issue 1089 / lane-git-restore-through-aliased-ancestor (iteration 3)

Target: `eduralph/pdca-harness @ main`, base `7bd3061` (worktree `pdca-harness.pdca-wt-l1`,
detached at `7bd30619f418…`). Line numbers are on the patched tree unless marked "main".

Patch (`patch.diff`, 940 lines, 4 files):

| File | Lines |
|---|---|
| `template/src/pdca_harness/leaves.py` | +171/−24 |
| `template/src/pdca_harness/worktree.py` | +31/−21 (same as iteration 2) |
| `template/tests/test_builder_sandbox.py` | +401 |
| `docs/04-do.md` | +24/−1 |

This iteration keeps iteration 2's design. Neither advisory reviewer refuted it, and the code
review found no defect in it. Iteration 3 closes the one gap Check sent back: where the check
looks at `worktrees/` and the other git dirs in it.

## The carry-forward, item by item

### 1. C5 (iteration 2): `worktrees/` and sibling git dirs were checked only before a write

**Finding.** A recorded `worktrees/`, or another worktree's recorded git dir, replaced by a
byte-identical copy (a new inode) still produced `BUILT` and copied in `patch.diff`. Iteration
2 checked identity only inside `fix()` / `leave()`. Identical bytes need no put-back, so that
check never ran, and the entry loop had already read through the replacement.

**Root cause.** The identity check was attached to the write, not to the directory. A
replacement that needs no write was never looked at.

**Now: both are checked before anything in them is listed or read** (`leaves.py:4858-4868`):
- `listed` (`:4863-4864`): `worktrees/` is listed only if the common dir checked out, it is
  there, it is no link, and `through(wts)` passes. For a recorded `worktrees/`, `through`
  means same `(dev, ino, type)` as at launch. For one made since, it must be a real
  directory. A replaced `worktrees/` is named and never `scandir`ed.
- The entries filter (`:4866-4867`): every git dir in it is held to `through(entry)` before
  it is handed to `_git_symlinks` (`:4868`) or the entry loop. A replaced one (another
  directory, even with the same bytes) is named, and none of its files is read.
- A link entry keeps main's final-step handling: `fix(p, None)` removes the link and never
  follows it. A link at `worktrees/` itself is still removed by `fix(wts, None)`
  (`:4870-4871`). The brief's Cases say both "stand".
- The per-write `through(f.parent)` in `fix()` / `leave()` (`:4805`, `:4814`) stays as a
  last check right before each write.

**Red on iteration 2 too, not only on main.** I put iteration 2's production hunks in the
worktree, kept this iteration's tests, and ran the module (worktree restored and checked
equal to `patch.diff` afterwards). 7 cells failed, 66 passed:
- three of the same-bytes cells: `None is not an instance of DoRefused`. Iteration 2 reached
  BUILT, exactly the reviewer's finding;
- `…worktrees_dir_swapped_for_the_same_bytes_beside_a_lane…`: iteration 2 refused, but only
  after listing inside the replaced `worktrees/`;
- iteration 2's own three planted cells: they now also assert nothing was listed or read
  inside the replacement, and iteration 2 read it.

### 2. Recorded but gone is not the same as replaced (a design decision, stated)

The brief's fail-closed rule is over "each path the after-builder check writes or runs git
in" (Cases). A recorded `worktrees/` entry that is **gone** at check time is not such a path:
- nothing is listed or read there, and nothing is written there;
- main writes nothing there either: it only walks the entries it lists, `leaves.py:4751-4785`
  on main.

So a gone sibling git dir, or a gone `worktrees/` with no lane, is left to git, not named.
Git itself deletes both:
- `git worktree remove` / `prune` delete the git dir;
- both also delete `worktrees/` once it is empty.

Another run does exactly this while a builder runs. A gate's overflow tree is torn down with
`git worktree remove --force` (`worktree.py:1340-1345`, called from `gates.py:438` and
`publish.py:1560`) in another lane. The contract this module already documents is that such
git "is neither undone nor refused" (`leaves.py:4751-4752`, main `:4671-4672`;
`test_builder_sandbox.py:21-23`). The new control cell
`test_another_worktree_removed_meanwhile_is_left_to_git` (`:1275`) pins it, both with no lane
(where `worktrees/` itself goes) and beside a lane.

What git in the lane goes through is held whatever is found there, as iteration 2 had it:
- the common dir (`:4848`);
- the lane worktree (`:4850`);
- the lane's git dir (`:4902-4911`);
- in `_lane_head_kept`, all three (`:6255-6265`).

So a lane, lane entry or common dir that is gone is named. So is `worktrees/` with a lane,
since it is a step on the way to the lane's entry (a lane cannot be removed by another run:
this Do holds its lock).

**Cost of the alternative, "gone counts as moved" for every recorded entry:** about 4 lines
(iterate the recorded entries from `links.dirs` and `through()` each). That makes every
`git worktree remove` / `prune` by another lane during a build refuse this Do, which is the
false positive the module's contract rules out. Nothing it would refuse could have been
read or written. Rejected on correctness, not on size.

**Accepted false positive (fail-closed), for the human's Validation item:** a recorded sibling
git dir that git itself removes and re-adds under the same name while the builder runs gets a
new inode and refuses the Do. Overflow trees never reuse a name
(`<name>.pdca-wt-ovf-<pid>-<seq>`, `worktree.py:1317`, `:1332-1337`), and lanes are reused,
not re-added. So in this harness that takes a person doing it by hand. The same holds for a no-lane `worktrees/` that git empties and makes
again during one build.

### 3. The two P3s the advisories raised on iteration 2

- **"nothing was read" was untrue** (both advisories).
  - The `_worktree_entries` / `_git_symlinks` reads they cited no longer happen; item 1
    covers that.
  - One harmless read can still reach a *lane* worktree replaced by a real directory:
    `_git_symlinks` follows the lane entry's `gitdir` to `<lane>/.git` with
    `_walk` + `_link_state`, which is capped and `O_NOFOLLOW`.
  - So the wording now promises only what holds everywhere:
    - `_GIT_MOVED` (`:4011-4018`) and `docs/04-do.md:470` say nothing was "put back, removed
      or run through" it;
    - "listed or read" is promised only for `worktrees/` and its git dirs (`:4776-4785`,
      `docs/04-do.md:481-485`), and the cells assert it;
    - "nothing … read" is promised only for a moved common dir.
- **Duplicate "first moved step" logic** (code review): now one module helper, `_name_moved`
  (`:4673-4680`). `_git_redirects`' `through()` (`:4798-4802`) and `_lane_head_kept`
  (`:6255-6258`) both call it.
- **"The launch record stays" was pinned by no cell** (adversary).
  - (g) now asserts `worktree.launch_unsettled(self.wt)` after the refusal (`:1184`).
  - A new cell drives (a) through the REAL wrapper with `on_spawn` called and the builder
    exiting 0: `test_a_lane_swapped_by_a_builder_that_exits_0_keeps_its_launch_record`
    (`:1188`).
  - So the final callsite (`:6621`) is exercised with a builder counted as spawned, and no
    "no builder started" clean-up settles anything. It is red on main (the stand-in's `.git`
    is destroyed there).

### 4. T3 (advisory) failures

Same as the last two rounds: they come from the host, not the patch. See "Gates run here".

## The rule, as implemented (unchanged from iteration 2 unless noted)

- `_dir_id` (`:4185-4199`):
  - `lstat` → `(st_dev, st_ino, S_IFMT)`;
  - a link also gets its `readlink` text and its target's `stat`;
  - `None` if it cannot be read.
  - It is not `_lstat_id`: a directory's size and mtime change on every file made in it, so
    every Do would fail closed.
- The record:
  - `_scan_git` (`:4618-4628`) records, only when `made=True`, every step of the way to: the
    common dir, `worktrees/` if present, each listed entry, the lane worktree, and the lane's
    git dir.
  - It is kept in `_GitLinks.dirs`, added LAST with a default (`:4545-4548`), as the brief
    asked.
  - `_git_hold_before_do` passes `made=False`, so the hold, `_git_denies` and `_git_writes`
    are unchanged.
- `_moved` (`:4654-4670`) returns the first step that differs from launch, or that was not
  recorded and is not a real directory now. With no record at all it returns the path itself
  (fail-closed). A link that stood on the way at launch is compared as that link, so it is
  gone through as before.
- `_lane_head_kept` (`:6226`):
  - Before any git or read, it checks the lane worktree, the lane git dir and the common dir
    (`:6255-6265`).
  - Its git is handed the recorded common dir (`common=`, `worktree.py:192`, `:207-213`,
    threaded through `:270`, `:334`, `:1210`, `:1223`). So no git runs in the target
    checkout (iteration 1's adversary finding, fixed in iteration 2).
- Both callsites go through `_after_builder`:
  - between retries, `settle=False` (`:6565`);
  - at the end (`:6621`).

## Alternatives ruled out, with cost

- **Iteration 2's per-write check alone.** Rejected by Check (item 1): a replacement that
  needs no put-back is never looked at.
- **"Gone counts as moved" for siblings / a no-lane `worktrees/`.** About 4 lines; rejected
  on correctness (item 2).
- **Directory fds from launch with `dir_fd=` writes.** Iteration 2's reasoning stands:
  - main makes 16 path-based fs calls in `_git_redirects` and 10 in `_lane_head_kept`, most
    through helpers shared with the hold;
  - the git calls run by path (`git -C`), which a directory fd cannot replace portably
    (`/proc/self/fd` is Linux-only);
  - so the identity walk would still be needed for every git call the invariant names.
- **Skip only the lane's `.git` read in `_git_symlinks` for a moved lane** (to keep the
  "nothing read" wording everywhere).
  - It needs a new `skip=` parameter on a function shared with the hold, plus a filter in its
    loop: about 6 lines.
  - It would buy only a wording claim about a capped, `O_NOFOLLOW` read; the brief's
    invariant is over writes, renames, deletes and git.
  - Rejected; the wording was narrowed instead (item 3).

## The test — `template/tests/test_builder_sandbox.py`

Class `TheAuditGoesThroughNoMovedDirectory` (`:986`), after `TheAuditAfterTheBuilder`. Its
helpers:
- `_stand_in` (`:990`): a real repository with one commit under the test's tmp dir;
- `_swap` (`:1000`): renames the directory aside into the tmp dir, then puts a link, or a
  byte-identical copy, in its place;
- `_git_after_the_swap` (`:1013`): a spy over the real `worktree._git_out`;
- **new** `_reads_after_the_swap` (`:1027`): spies over the real `os.scandir` and
  `worktree._small_file`, which `leaves._link_state` reads through. It records each path
  listed or read once the swap is done;
- **new** `_advance` (`:1053`): the REAL retry wrapper, only `leaves._invoke` faked, as
  `test_gate_input_integrity.py:560` drives it;
- module helpers `_tree` (`:116`) and `_put_back_under` (`:135`, with `PUT_BACK` at `:71`).

The cells use no symbol the fix adds. They reach only names main has: `leaves._git_links`,
`leaves._after_builder`, `worktree._git_out`, `worktree._small_file` and
`worktree.launch_unsettled`. So the red leg fails on assertions, not on load.

| Cell | Brief | Asserts |
|---|---|---|
| `…lane_swapped_for_a_link_to_another_repository…` (`:1081`) | (a)(b)(c) | Stand-in `.git` a byte-identical dir; refused, PLANNED, no `patch.diff`; no `fix()` line under the lane; no git in the lane; the lane named |
| `…common_dir_swapped_for_a_link…` (`:1098`) | (e) | Planted `commondir` still in the stand-in; no `fix()` line under `<target>/.git`; no git in the lane; the common dir named |
| `…lane_swapped_for_another_directory…` (`:1118`) | (f) | Refused, PLANNED; no `fix()` line; no git in the lane; the lane named |
| `…lane_renamed_away…` (`:1129`) | Case "renamed away" | No put-back tried, no git, the lane named |
| `…lane_git_dir_swapped_for_another_directory…` (`:1145`) | Scope | Refused, no `fix()` line, no git, the git dir named |
| `…lane_swapped_before_a_retry…` (`:1157`) | (g) | Stand-in byte-identical; no git in the lane; 1 attempt; DoRefused; PLANNED; **launch record kept**; the lane named |
| **new** `…lane_swapped_by_a_builder_that_exits_0_keeps_its_launch_record` (`:1188`) | (a) at the final callsite, real spawn | Stand-in byte-identical; no git; refused; PLANNED; no `patch.diff`; launch record kept; the lane named |
| `_a_git_dir_swapped` planted ×3 (`:1248`, `:1251`, `:1254`) | Scope | Planted `commondir` not overwritten; no `fix()` line; the moved dir named; **new: nothing listed or read inside it** |
| **new** same-bytes ×4 (`:1260`, `:1263`, `:1267`, `:1271`) | C5 (iteration 2) | A sibling git dir, or `worktrees/`, with no lane and beside a lane, replaced by a byte-identical copy: refused, PLANNED, no `patch.diff`, nothing listed or read inside it, its bytes untouched, it is named |
| **new, control** `test_another_worktree_removed_meanwhile_is_left_to_git` (`:1275`) | Item 2 | `git worktree remove` meanwhile, with no lane (where `worktrees/` goes too) and beside a lane: BUILT |
| `…target_swapped_beside_its_common_dir…` (`:1291`) | iteration 1 adversary | No git in the target; HEAD put back detached; `main` unmoved; HEAD named |
| `…link_on_the_way_there_at_launch…` (`:1322`) | Case "chain identical" | A real `_git_links` record through `<tmp>/via → <tmp>`: `([], [])`; the same record then catches the lane swapped |

## Refuting my own test

### (a) Genuine red? — Yes

I ran the project's C4 gate from the instance root:

```
PDCA_BUNDLE=<bundle> PDCA_WORKTREE=<worktree> timeout 1500 ./engine/scripts/run-verify.sh
```

Its output is kept as `.c4-v3-run.log` in the bundle. rc 0, `PDCA-EVIDENCE: C4 PASS — red
without the fix, green with it`.
- **Green leg:** 73/73 OK.
- **Red leg** (production hunks reverted in place by the gate): 73 ran, **16 failed**. That
  is exactly the 17 new cells less the control, which passes on main by design. The 56
  existing cells passed, and nothing failed to load (0 `_FailedTest`).

Every red is an `AssertionError` on the defect:

| Cell | Red on main |
|---|---|
| (a), (g), the real-spawn cell, the link-on-the-way control's second half | `the stand-in's .git is no directory any more` |
| (e) | `None != b'/elsewhere/.git\n' : the driver removed it through the link` |
| (f), the lane-git-dir cell, the four same-bytes cells | `None is not an instance of DoRefused` (main reached BUILT) |
| renamed away | a `fix()` line under the lane ("it could NOT be put back") |
| the three planted cells | the new read assertion: main listed and read the replaced directory |
| the target cell | `git ran in the target` |

The gate restored the worktree afterwards; `git diff` was checked byte-equal to `patch.diff`.

There is also a second red leg, against iteration 2's code: 7 red (item 1).

### (b) Production path? — Yes

- Every Do cell drives `driver.advance` → `_do_build_command` → `_do_build_launch` → the real
  `_after_builder` → `_git_redirects` / `_lane_head_kept` → the real `worktree` functions.
- Only the builder process is faked: `_invoke_leaf_resilient`; or, for (g) and the real-spawn
  cell, only `_invoke`, under the real retry wrapper with `on_spawn` called.
- The spies wrap the real `worktree._git_out`, `os.scandir` and `worktree._small_file`, and
  pass every call through.
- The control cell runs real `git worktree remove`.

### (c) Fixture includes the fault? — Yes

- Each act really renames the directory aside (into the test's tmp dir, so no stray
  `worktrees/` entry is left) and puts a real link, or a real byte-identical copy, in its
  place. The directories swapped are:
  - the lane worktree;
  - `<target>/.git`;
  - `worktrees/`;
  - a sibling git dir;
  - the lane's git dir;
  - a linked-worktree target.
- Every cell asserts `self.swapped`.
- The same-bytes cells copy with `shutil.copytree(symlinks=True)`, so the content matches
  launch exactly and only the inode differs. Main and iteration 2 reach BUILT there, which
  shows the fault is real and invisible to a content check.
- The control asserts the git dir really is gone, and `worktrees/` too with no lane.
- Every stand-in lives under the test's own tmp dir.

## Gates run here

- **(d) Regression net.** Each module run as
  `cd template && PYTHONPATH=src python3 -m unittest tests.<module>` (the brief's repro form,
  and the C4 script's) under `timeout`:

  | Module | Result |
  |---|---|
  | `test_builder_sandbox` | 73/73 (56 existing + 17 for #1089) |
  | `test_gate_input_integrity` | 49 OK |
  | `test_builder_sandbox_claude` | 87 OK (2 skipped) |
  | `test_builder_sandbox_codex` | 20 OK |
  | `test_builder_sandbox_gemini` | 19 OK |
  | `test_builder_sandbox_gemini_include_dirs` | 16 OK |
  | `test_driver_slice` (mocks `worktree._lane_git_dir`) | 118 OK |

- **C4** (`engine/scripts/run-verify.sh`): rc 0, PASS (above).
- **T3** (`engine/scripts/run-suite.sh`, advisory): rc 1, from **one pre-existing,
  host-dependent failure, the same as in both earlier rounds**. Output kept as
  `.t3-v3-run.log` in the bundle.
  - Root suite: 52 ran, 1 failed, `test_render_and_run.test_render_then_slice`. It fails
    only because the rendered project's suite (3795 ran, 30 skipped) hits the failure below.
  - Offline driver suite: **3795 ran** (iteration 2's 3789 plus this iteration's 6 new
    cells), 1 failed, 4 skipped:
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`,
    subtest `family='claude', interactive=True`, `Lists differ: ['PATH'] != []`.
  - **The same on base:** I reverted the production hunks in place and ran
    `PublisherLeafEnvironment`: 17 ran, the same 1 failure. With the patch: 17 ran, the same
    1 failure. Then I restored the worktree and checked it with `git diff | cmp` against
    `patch.diff`.
  - Likely cause, observed and not fixed (out of scope): the claude leaf's `PATH` gets
    `/usr/local/lib/pdca-harness/sandbox-bin` (`leaves.py:659`, `:689-702`) when that
    directory exists. It exists on this host, and the git probe is not asked with it. On a
    host without it the test passes, which matches the reviewer's local green on base and
    patch. A follow-up issue for the publisher test or its probe is suggested.
  - Every test that touches the patched code passed, including `test_driver_slice` (118 OK),
    which mocks `worktree._lane_git_dir`.
  - Order: T3 ran on the patch before one last docs-only rewording (`docs/04-do.md:484-485`,
    which makes "a git dir git removed is not named" explicit). The three modules that read
    `docs/04-do.md` (`test_builder_sandbox_claude`, `_gemini`, `_gemini_include_dirs`) and
    T2 were re-run after it, all green, and C4 was re-run on the final `patch.diff`.
- **T2 docs** (`engine/scripts/run-docs-check.sh`): rc 0 — `lint_docs` OK, `render_site`
  wrote 76 pages, link audit OK (re-run on the final patch).

## Commit-readiness

- The target's hooks (`.pre-commit-config.yaml`) are the machine-local-file guard and gitleaks;
  there is no formatter or linter configured, and no `ruff`/`flake8` config in the repo.
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` (the hook's own policy flags)
  is clean on all four touched files and on `patch.diff`; the machine-local-file pattern
  matches none of them.
- No machine-local file is touched.
- `py_compile` passes on both Python files.
- Every added line is ≤ 99 columns.
- `docs/04-do.md` has no `template/` twin, and no `pdca.toml` key changed.

## Residuals (follow-ups, not this patch)

- **Time of check vs. time of use.** A process the builder left running can swap a directory
  between the identity walk and the write or git that follows. This is the same class as all
  of #1029's final-step checks. Closing it needs fd-based writes plus containing the
  builder's process group.
- **Inode reuse of a real directory** (`rm -rf` then `mkdir` getting the same inode number)
  reads as unchanged. The brief's identity definition is the same. Writes then still land in
  a real directory at the recorded path; a link cannot pass this way (its text and target are
  compared).
- **The final step stays main's.** A `<lane>/.git` that is now a real directory is renamed
  aside and removed by `_put_back`, as on main. If a builder `mv`s another repository's
  `.git` directory into the lane as its `.git`, the driver deletes that moved copy. The
  builder has already taken it out of its repository; no alias is followed, and the brief
  keeps final-step handling as is. Worth a follow-up issue if a softer put-back (rename aside
  only) is wanted.
- **Not asserted by a cell:**
  - an `lstat` error mid-chain: `_dir_id` → `None` → named, never a fall-through to a write;
  - the target or an ancestor of the common dir moved: the same walk as (e). Iteration 2's
    adversary probed it.

## Housekeeping disclosure

- Written outside the worktree only in this bundle:
  - `patch.diff`, `build-notes.md`, `template/tests/test_builder_sandbox.py`;
  - `.c4-v3-run.log` (C4 output) and `.t3-v3-run.log` (T3 output).
- The tests made their own `tempfile.mkdtemp()` dirs and removed them (`addCleanup`). The
  harness's background-task output file is the harness's own.
- The worktree holds the patch as `patch.diff` says (checked with `git diff | cmp`), plus
  ignored `__pycache__/` from the test runs.
- Nothing pushed, no PR opened.

## Not done (by brief scope)

These are untouched:
- #920's bundle put-back;
- `_put_back_branch` / `_held_branch`;
- #1038's sibling bundles;
- the 0.59 backport.

The eight plan-level findings in `deferred-findings.json` are left to the human.

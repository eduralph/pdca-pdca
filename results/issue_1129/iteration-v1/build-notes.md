# Build notes — issue 1129 / do-accepts-another-worktree-readded

Target: eduralph/pdca-harness @ main, base `02a45db`. Line numbers below are on the patched
worktree unless marked "base".

## What changed and why

The invariant in the brief: identity decides where the driver may write or run git, and
content decides whether anything else is git's. On base, `_moved` (base `do_safety.py:1692`)
held **every** recorded directory to identity: the common dir, `worktrees/`, every entry and
the lane. So `git worktree remove` followed by `add` of another worktree (new inode) was
refused before anything in it was read.

1. **Record what the driver's own git goes through.** `_GitLinks.held`
   (`template/src/pdca_harness/do_safety.py:1593`) is filled in `_scan_git`
   (`:1676-1692`). It holds every step to the common dir, the lane worktree, the lane's git
   dir, and the **target's own git dir** (`own`). It also holds, as `worktrees/` lists them,
   the entries that `_same()` matches to the lane's or the target's git dir (`theirs`,
   `:1689`), plus their steps, so `worktrees/` is held whenever either of those entries is
   in it. The brief notes that nothing recorded at launch said which entry is the target's,
   so `own` now comes from `_static_git_dirs` (`:1323`). That function is split out of
   `_static_common`, which stays as a thin wrapper (`:1348`) because
   `test_do_safety_boundary.py` lists it as a moved name.
2. **`_standing` / `_moved` / `_replaced`** (`:1719`, `:1742`, `:1760`). Each walks the
   steps once:
   - A held step whose identity differs (or was `None`) is still "moved", as on base.
   - A non-held recorded step that is now a **real directory** with another identity is
     "replaced", and the walk goes on.
   - A link, nothing, or a non-directory still counts as moved.
   - `held is None` means everything is held: fail closed for any `_GitLinks` built without
     it.
3. **`_git_redirects`** (`:1988-2004`). A non-dir entry under a replaced `worktrees/` is
   named instead of removed. The per-entry checks then run the same way, with two
   differences:
   - If the entry is replaced (`fresh = not mine and (fresh_wts or _replaced(links, p))`),
     every launch reading is masked to `None`. That covers `cd_was` and `gd_was`, plus
     `fresh` passed into `commondir_kept` (`:1942`) and `settings_kept` (`:1930`), so the
     entry is judged exactly as a git dir made since launch, the brief's cited peer.
   - Every "fix" for a replaced entry becomes `unwritten` (`:1922`): named, nothing
     written, not even `../..`.
   The "put back" path does the same, and the "name" verdict already wrote nothing (`leave`).
4. Docstrings for `_GitLinks.held`, `_scan_git`, `_moved` and `_git_redirects` (`:1872`)
   are updated. So are `docs/04-do.md:457-461` (the "neither undone nor refused" line now
   names remove-then-add) and `:503-528` (the rule plus the residual the brief asks for).

### Brief cases → code
- same dir → `_standing` returns `(None, False)`: unchanged path, put-backs included.
- gone → not listed: unchanged.
- link / no directory → still moved or removed (`real` is False in `_standing`).
- replaced, git's content → `fresh`. `commondir_kept` accepts exactly `../..` or a missing
  one. `_gitdir_change(..., was=None)` keeps "back" or "gone".
- caught part-way through `add` → `cd`/`gd` are `None` and `was` is `None`: kept. The old
  entry's launch reading is masked, so a missing `gitdir` is not "deleted from a worktree
  still there".
- `config.worktree` → `settings_kept(fresh=True)`. `was` is `None`, so the `"?"` same-file
  branch is skipped (no pass for having been unreadable), and `copies` is git's copy of the
  launch readings.
- not git's → `unwritten`, refusal names the file.
- identity `None` at launch, or the entry was no dir at launch (recorded type differs) → id
  mismatch → replaced, judged by content.
- `gitdir` naming an existing tree that does not name it back → `_gitdir_change` gives
  `"name"` → `leave`, nothing written.
- `worktrees/` replaced with no held entry → `listed` true, `fresh_wts` makes every entry
  fresh. New entries under it are fresh too: nothing is written under a replaced
  `worktrees/`. This is stricter than "judged as above" for a new entry, which on base gets
  `../..`. I chose it to keep "never writes into a directory that is not the one recorded".
- `worktrees/` replaced with the lane's or the target's entry in it → held → moved → named
  before listing.
- linked target's own git dir replaced → held → moved, with or without a lane.
- a directory above the common dir → held (steps of common).

## Existing cells this changes (`template/tests/test_builder_sandbox.py`)
- base `:1260` `test_a_git_dir_swapped_for_the_same_bytes_with_no_lane_refuses_copy_in` →
  now `test_a_git_dir_swapped_for_the_same_bytes_with_no_lane_is_accepted` (`:1269`).
- base `:1263` `…worktrees_dir…_with_no_lane_refuses_copy_in` → `…_is_accepted` (`:1272`).
- base `:1267` `test_another_git_dir_swapped_for_the_same_bytes_beside_a_lane_refuses_copy_in`
  → `…_is_accepted` (`:1276`). All three go through the new helper `_swapped_for_a_copy`
  (`:1284`): BUILT, not named, nothing written.
- base `:1248`, `:1251`, `:1254` (`…is_not_written_through`) stay refused. Their helper
  `_a_git_dir_swapped` (`:1219`) still asserts "not written" and "nothing put back under
  it". For the planted case it now asserts the refusal names the file, its git dir or the
  replaced dir. The "nothing read" assertion is kept only for the `plant=False` call (base
  `:1271`), where the held `worktrees/` must still be refused before anything is read.
- base `:1271` (`worktrees/` beside a lane, same bytes) and `:1275` (removed meanwhile) pass
  unchanged (`:1280`, `:1302`).

## New cells, mapped to the success criterion
- (a) `test_another_worktree_re_added_beside_a_lane_reaches_built` (`:1411`), via
  `_re_added` (`:1379`).
- (b) `test_the_only_other_worktree_re_added_with_no_lane_reaches_built` (`:1415`).
- `_re_added` does the following:
  - Runs the real `git worktree remove --force` then `add --detach` inside the builder's act.
  - Holds `os.open(entry)` and `os.open(worktrees/)` across both commands.
  - Asserts the inode really changed: the entry with a lane, and the entry plus
    `worktrees/` with no lane. It also asserts `worktrees/` went away with no lane, so a
    fixture that lost the fault fails instead of passing.
  - Checks that Do reaches BUILT, that no stderr line names the entry, and that the
    entry's `_tree` is byte-identical to right after the `add`.
- (c) `_a_git_dir_swapped(plant=True)` cells (`:1254`, `:1257`, and the lane variant right
  after): the git dir or `worktrees/` replaced by a real directory whose `commondir` names
  the stand-in repository. Refused, the file or directory named, the planted bytes left
  alone (no `../..`).
- (d) Each directory the driver's git goes through still refuses when replaced:
  - common dir as a same-bytes copy: new `test_a_common_dir_swapped_for_a_copy_of_itself_refuses_copy_in` (`:1419`);
  - lane worktree: existing `test_a_lane_swapped_for_another_directory_refuses_copy_in`;
  - lane's git dir: existing `test_the_lane_git_dir_swapped_for_another_directory_refuses_copy_in`;
  - `worktrees/` with the lane in it: `:1280`;
  - linked target's own git dir, with a lane (`:1456`) and without one (`:1460`), plus the
    `worktrees/` holding it with no lane, refusal naming `worktrees/` (`:1464`). These use
    `_linked_target_swapped` (`:1433`), the `:1291` fixture: no git run in the target,
    nothing listed or read in the replaced dir.

## Refuting my own test
- **(a) Genuine red? Yes.** I restored `do_safety.py` to `HEAD` (base `02a45db`), kept the
  test, and ran `tests.test_builder_sandbox` from `template/`. 5 failures: both re-added
  cells (a)/(b) and the three same-bytes `…is_accepted` cells. The (a)/(b) failure is the
  real refusal: `DoRefused` with `Do refused: … [".../worktrees/other-lane"]` (the "no
  longer the directory" path). With the patch: 79/79 OK.
- **(b) Production path? Yes.** Every cell drives `driver.advance` from PLANNED. Only the
  builder spawn is faked (`_Fake`, as in the rest of the suite). `_scan_git`, `_moved` and
  `_git_redirects` run unmodified. The fault is made with real `git worktree remove/add`
  against a real repository.
- **(c) Fixture includes the fault? Yes.** The open fds keep the kernel from reusing the
  inodes, and the cell asserts the `(st_dev, st_ino)` change before it accepts the result.
  With nothing open, the brief measured 20/20 inode reuse, which would make (a)/(b)
  vacuous. The assertion turns that into a failure, not a silent pass.
- **Guards against loosening too far, checked by mutation:**
  - `held = frozenset()`, so nothing is held: 7 failures. Those are the common dir copy, the
    lane copy, the lane git dir copy, `worktrees/` beside a lane, and all three
    linked-target (d) cells.
  - `put = fix`, so a replaced entry is written into: 3 failures, all three (c) cells.

## Runs
- `cd template && PYTHONPATH=src python3 -m unittest tests.test_builder_sandbox` (the
  INTEGRATION.md reproduction command, with `timeout`): 79 OK.
- The whole offline suite (`unittest discover -s tests` from `template/`): 4403 run. The
  only failures are `test_leaf_workspace_admission…os_keyring_either` and
  `test_leaf_sandbox_install…test_real_installed_copy_nests`. Both also fail on the
  unpatched `do_safety.py` in this sandbox: OS keyring and nested user namespaces are not
  available here. Unrelated.
- `docs/publishing/tools/lint_docs.py`: OK. I could not run `render_site.py --check` here:
  it fetches from cdn.jsdelivr.net, which the sandbox denies. The docs change adds no links.
- Commit hooks: `.pre-commit-config.yaml` has only the secret guards (machine-local files,
  gitleaks). There is no formatter. Added lines are at most 100 columns.

## Ruled out
- **Dropping `worktrees/` and entries from `dirs` entirely.** That removes the identity
  check for the lane's and the target's entries, which (d) forbids.
- **Comparing the entry's bytes with launch instead of judging by git's rule.** A
  re-added entry has a new `gitdir`/`locked`/`HEAD` and may differ, so it would still
  refuse. The brief's peer, the new-entry rule, is what `git worktree add` produces.
- **Keying "held" on lexical paths only.** `_lane_git` / `_static_git_dirs` spell the
  lane's and the target's git dirs from their `.git` files, which could differ from the
  `worktrees/<name>` spelling. A replaced lane entry would then pass `through(entry)`, and
  `mine` (by `samefile`) would write into it. So `theirs` adds the `worktrees/` spelling of
  each, matched by `_same` at launch. Cost: 4 lines (`:1689-1692`).

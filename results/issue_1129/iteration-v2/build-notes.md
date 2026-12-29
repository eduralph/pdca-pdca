# Build notes — issue 1129 / do-accepts-another-worktree-readded (iteration 2)

Every `path:line` is on the target branch, `main` @ `02a45db`. "New" marks a line after the
patch.

## What this does

At launch Do records every `worktrees/` entry by device and inode, and `_moved`
(`template/src/pdca_harness/do_safety.py:1692`) refused any other directory afterwards. That
one test answered two different questions: may the driver **write or run git** here, and may
it **look** in here. The patch separates them.

- **Writing and running git** is as strict as before. `_moved` stays strict unless a caller
  asks for `reading=True`, so a caller added later is strict by default.
- **Looking** is allowed at another worktree's entry that is a different real directory now,
  and at a `worktrees/` that holds neither the lane's entry nor the target's own. What
  stands there goes down the very code path an entry made since launch already takes, with
  no launch readings behind it, and nothing is written there.

## The carry-forward, point by point

1. **C5, "Preserve strict identity at put-back time".** The rejected attempt loosened
   `_moved` itself, and `_moved` is also the guard in front of every write. A re-add between
   reading a file and putting it back therefore got the put-back. Now `fix`, the only place
   that writes, asks the strict question right before it writes. If the directory is not the
   recorded one, it names the file and writes nothing.
   `test_a_git_dir_re_added_while_it_is_checked_is_never_written_into` re-adds the worktree
   (real git) after the 1st, 2nd, … last read the check makes, with and without a lane. Run
   against the rejected attempt's `do_safety.py`, it fails: the old `commondir` had been
   written into the new git dir.
2. **P3, cases with no test.** Each has a cell now (table below): a `gitdir` naming a tree
   that does not name it back, a `config.worktree` that is not inert, one read as `"?"` at
   launch, and an entry recorded as `None` or as a file.
3. **A write the reviewers did not name as such.** The rejected attempt also removed a link
   found inside a replaced `worktrees/`. That is a write into the replacement. It is named
   now, not removed.

The 9 deferred findings are left for you, as the brief says. The brief names no external
dependency, and I met none.

## Changes, by line on the target branch

`template/src/pdca_harness/do_safety.py`

| Base line | Change |
|---|---|
| `:1323-1344` `_static_common` | also returns the checkout's own git dir, from the same single read of `.git`; its one caller is `:1616` |
| `:1583-1586` `_GitLinks` | `dirs` comment says what identity decides; new field `others`: the recorded directories that are another worktree's |
| `:1605-1608`, `:1614-1616`, `:1656-1666` `_scan_git` | records the target's own git dir like the lane's, and fills `others` by comparing the identities just recorded |
| `:1692-1708` `_moved` | `reading=True`: a step in `others` need only be a real directory |
| `:1711-1718` `_name_moved`, `:1836-1840` `through` | pass `reading` on |
| `:1842-1844` `fix` | strict check right before writing; otherwise names the file and leaves it |
| `:1851-1853` `leave` | asks with `reading=True`, so the file is named, not only its directory |
| after `:1840` `read_in` (new) | the launch readings of a directory, or none if another one stands there |
| `:1859-1866`, `:1868-1883`, `:1892`, `:1913`, `:1919`, `:1931`, `:1934` | take the readings from `read_in` |
| `:1896-1905` | `worktrees/` and its entries are listed with `reading=True` |
| `:1814-1824` | docstring rule, as the brief asks |

`docs/04-do.md`: `:459` (the promise now names the re-add), `:501-502` (which directories
stay strict), and a new paragraph after `:510` with the exception and the residual the brief
wants stated. The other lines of that passage are untouched, since #1287 edits this file next.

## The brief's cases, and what pins each

All in `template/tests/test_builder_sandbox.py`, class `TheAuditGoesThroughNoMovedDirectory`.

| Case | Outcome | Cell |
|---|---|---|
| (a) re-added beside a lane | accepted | `another_worktree_re_added_beside_a_lane_is_accepted` |
| (b) the only one, no lane | accepted | `the_only_other_worktree_re_added_with_no_lane_is_accepted` |
| (c) not git's | refused, named, not written | the three `…_is_not_written_through` cells; `a_re_added_git_dir_that_does_not_read_as_gits_is_named_and_left` (6 rows × lane or not, incl. the `gitdir` and `config.worktree` ones) |
| (d) common dir, or one above it | refused unread | `the_common_dir_or_one_above_it_swapped_for_a_copy_refuses_copy_in` |
| (d) lane worktree, its git dir | refused | existing: `a_lane_swapped_for_another_directory…`, `the_lane_git_dir_swapped…` |
| (d) `worktrees/` with a lane in it | refused unread | existing `:1271`, unchanged |
| (d) a linked target's own entry (lane or not); its `worktrees/` (no lane) | refused unread | `a_linked_targets_own_git_dir_swapped_for_a_copy_refuses_copy_in` |
| part-way through `add` | accepted | `a_re_add_caught_part_way_is_accepted` (4 states) |
| `config.worktree`: `"?"` at launch / git's copy | no pass / accepted | `a_config_worktree_over_the_cap…`, `gits_copy_of_the_settings…` |
| identity `None` at launch | by content | `a_git_dir_removed_while_it_was_recorded_is_judged_once_re_added` |
| no directory at launch | by content | `a_git_dir_added_where_a_file_stood_at_launch…` |
| `worktrees/` replaced: file, link, new entry in it | named, not written | `what_is_not_gits_in_a_worktrees_dir_made_anew…` |
| `worktrees/` replaced and unlistable | refused | `a_worktrees_dir_made_anew_that_cannot_be_listed…` |
| a link there | removed or named, never followed | `a_link_where_another_worktrees_directory_stood…`, `a_link_where_a_git_dir_stood_when_it_was_listed…` |
| gone | left to git | existing `:1275`, unchanged |

## Existing cells this changes

- `:1260`, `:1263`, `:1267` (`…swapped_for_the_same_bytes…`): now accepted, renamed
  `…_is_accepted`.
- `:1248`, `:1251`, `:1254` (`…is_not_written_through`): still refused. Their helper
  `_a_git_dir_swapped` (`:1219-1246`) keeps "not written" and "named", and drops "not read"
  for the planted case only.
- `:1271` and `:1275`: text unchanged, pass on both trees.
- Comments that stated the old rule: `:22-25`, `:982-984`.

## Is the test binding?

**(a) Does it go red without the fix? Yes.** The C4 gate script (`run-verify.sh`) on these
artifacts: 90 tests pass with the fix. With only the production hunks reverted, 42 checks in
15 tests fail, every one on an assertion (0 errors):

- 21 are the defect itself: Do refused what it should accept, (a) and (b) among them.
- 20 stay refused and are red only because base named the directory, not the file in it.
- 1 is the spot where base accepted and this is stricter (see "To know at sign-off").

The other new cells are guards that pass on both trees. To show that they can fail, I broke
the new logic 25 ways, one at a time: 24 were caught. The one that was not is a condition I
kept from base (`dirs[step] is None`, `:1705`), which base's own tests do not pin either.

**(b) Does it drive production code? Yes.** Every cell goes through `driver.advance` from
PLANNED into the real `_scan_git`, `_git_redirects` and `_lane_head_kept`. Only the builder
process is faked, as the brief asks. The remove and add are real git.

**(c) Does the fixture hold the fault? Yes.** `_re_add` keeps the old directories open across
the remove and the add, so their inodes cannot come back, and compares identities afterwards.
The cells assert exactly which directories are new, and fail if none is.

## Runs

- `tests.test_builder_sandbox`: 90 OK. C4 script: PASS, and it left the worktree as it was.
- `tests.test_builder_sandbox`, 12 more times in a row under load: all OK.
- Full driver suite, twice (this worktree, and a clean clone with the patch): 4414 run each
  time, the same 2 not passing. Both fail the same way on an unpatched clone, because of the
  sandbox I run in: `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (no Unix
  sockets here) and `test_real_installed_copy_nests` (it does not trust the installed
  `bwrap` here).
- Root suite, on the clean clone with the patch: 62 run, 61 pass. `test_render_then_slice`
  fails, and fails on an unpatched clone too. It runs the driver suite inside a rendered
  project, where the same 2 fail plus `test_no_pdca_toml_is_clean_error_not_traceback`: it
  passes no `TMPDIR` on, and `/tmp` itself is not writable in my sandbox, so temporary
  directories land inside the project. In the worktree itself the 3 tests that copy the
  working tree could not run at all here, because the sandbox puts unreadable placeholder
  files into it.
- **So I have no fully green root suite to show you.** Check runs it outside this sandbox;
  that result is the one to go by.
- Docs lint, site render and link audit: clean.
- Commit hooks: the target configures no formatter or linter, only secret guards
  (`.pre-commit-config.yaml:14-36`). `gitleaks`, run as the hook runs it, on the three changed
  files and the patch: no leaks. No changed path is one the other hook forbids.

## Ruled out

- **Loosening `_moved` itself** (the rejected attempt): it is the write guard too. One more
  check in that attempt's `fix` would have closed the race, but left the strict rule as
  something each new caller has to remember.
- **Reading the target's `.git` a second time** to learn its own git dir, which would leave
  `_static_common` alone (14 replaced lines saved). If the target's entry vanished between
  the two reads, it would count as someone else's.
- **Telling the lane's and the target's entries by path or `samefile`**: the same line count,
  but a branch that only matters on case-insensitive filesystems, which CI never runs.
- **Holding the parent directory by descriptor in `_put_back`** (`:1721-1745`), to close the
  last few microseconds between the check and the write. All 11 file-system calls in it would
  take a `dir_fd`, both its callers (`:1846`, `leaves.py:5436`) would pass the recorded
  identity, and Windows, which has no `dir_fd`, would need the present body as a fallback: the
  25-line function twice. Base has the same gap for the lane and the common dir, so it is not
  this issue's.

## To know at sign-off

- **The residual from the brief, now in docs 04:** a builder that swaps another worktree's
  entry for a copy that reads as git's is not named. I checked the claim that this gains it
  nothing: on both trees, neither an entry under a new name nor an edited `HEAD` in the old
  one is refused.
- **Slightly stricter than base in one spot.** If a linked target's own entry vanishes in the
  instant before `worktrees/` is listed at launch, base did not record it and later accepted
  whatever was there. It is recorded now, so that is refused.
- **Two short races stay, as on base.** A `gitdir` read while the tree's `.git` is not yet
  written is refused (the brief keeps this on purpose), and an entry removed between the
  check's listing and its look at it (`:1904-1905`) is named.
- **`leaves.py:5352`** says neither check "goes through" a moved directory. I left it. It
  still holds for writing and running git, the brief does not list it, and it says 982 shares
  no file with this bundle.
- **A stray scratch directory of mine:** early on I made a small throwaway git repository in
  the shared temp dir (`$TMPDIR/order/`) to trace the order in which `git worktree add` writes
  its files. That was outside the places I may write. It holds nothing of yours, and I left
  it, since clean-up is not mine to do. All later scratch is in the worktree's git-ignored
  `.cache/` (about 90 MB, with two clones). The root tests that copy the working tree pass
  with such leftovers in place.

# Build notes: issue 1129 (third attempt)

Line numbers are on `main` at `02a45db`, in `template/src/pdca_harness/do_safety.py` unless another
file is named. "new" marks a line of the patched file. Test names are given without `test_`.

## Result

- A finished build is no longer refused because another worktree was removed and added again under
  the same name meanwhile, with a lane (a) or with none (b). No line names that worktree's git dir,
  and nothing is written into it.
- One replaced by something that does not read as git's is still refused, named and left (c).
- Every directory the driver's own git goes through is still refused once replaced, even by a copy
  holding the same bytes (d).
- The C4 gate passes: 100 of 100 cells with the change. Without it, 51 failures and no errors, (a)
  and (b) among them.

Left for you: the nine deferred findings, which I did not touch, and the note on #1129 the brief
wants before publish (the check was loosened, rather than the refusal documented).

## What was wrong, and what changed

`_git_redirects` asked `_moved` about every directory in `worktrees/` before reading it
(`:1901-1905`), and again before each put-back (`:1843`, `:1852`). A git dir that git makes anew has
another inode, so it was refused unread.

Now the recorded identity decides only where the driver may write or run git; the code of that test,
`_moved` (`:1692`), is unchanged. What a directory holds decides whether anything else in
`worktrees/` is git's. That took three changes:

1. **The launch record says which entry is the target's own.** `_static_common` (`:1323-1344`)
   already found the target's git dir on its way to the common dir, and dropped it. It now returns
   both, and `_GitLinks` has a field `target` for it. The lane's entry, the target's, and a
   `worktrees/` holding either are held to the launch record before anything in them is read, and
   the two entries are asked about again once all is read.
2. **Any other entry is judged by what it holds** (the new `look`, in place of the loop at
   `:1909-1939`). In the directory recorded at launch, the launch readings count and put-backs
   happen, as before. In another one, no launch reading counts for it or against it, and nothing is
   written.
3. **A put-back goes into the very directory that was read, or nowhere** (`fix`, `:1842-1849`, and
   `_put_back`, `:1721-1744`).

## The findings carried forward

**Round 2, the false refusal.** Attempt 2 read some files of an entry, asked which directory it was
in, then read the rest. A re-add in between mixed two directories. Now `look` holds the directory
open, reads everything, and then asks whether the path still leads to that directory (new `:1989`).
If not, nothing it read counts, not even a clean result, and what stands there now is looked at.
Git never brings a deleted directory back, so the same directory before the first read and after
the last means every read was in it. Holding it open matters: the inode of an open directory is not
handed out again, so an equal identity cannot be a newer directory.

There are at most eight looks. One takes about 0.15 ms here; git's `remove` and `add` take 2.4 ms on
a one-file repository. So a second look nearly always holds. An entry replaced under all eight is
named and copy-in is refused.

**Rounds 1 and 2, the put-back.** The identity check and the write each looked the path up, so git
could put a new directory in between. Now `fix` opens the directory once, compares that open
directory with the one that was read, and makes every step of the put-back through its descriptor.
After a re-add the new directory stays untouched, the line says "so nothing was put back", and
copy-in is refused, because the builder did change the file.

I ran the owner's real git before each single call the check makes, on each version (no lane, then
with a lane). The old entry spelled this repository another way in its `commondir`, so a reading
mixed from the two directories would show:

| Code | Clean build refused after a re-add | Clean build refused after a `remove` | Builder tampered, re-add: driver wrote into the new git dir |
|---|---|---|---|
| `main` | 7 of 32, 8 of 38 | 4 of 32, 3 of 38 | 1 of 37, 1 of 43 |
| attempt 1 | 0 of 35, 0 of 41 | 4 of 35, 3 of 41 | 12 of 40, 12 of 46 |
| attempt 2 | 3 of 34, 3 of 41 | 7 of 34, 6 of 41 | 1 of 39, 1 of 46 |
| this patch | 0 of 34, 0 of 46 | 0 of 34, 0 of 46 | 0 of 38, 0 of 50 |

Two cells do the same in the suite: `another_worktrees_owner_may_run_git_at_any_point_of_the_check`
and `what_is_put_back_goes_into_the_git_dir_it_was_read_in_or_nowhere`. The final test file fails 9
times on attempt 1's code and 8 times on attempt 2's; both cells are among them each time.

**Round 1, cases with no test.** Each case the brief lists now has a cell:

| Case in the brief | Cell |
|---|---|
| the same directory | existing put-back cells; `a_directory_where_a_git_file_belongs_is_replaced_whole`; `a_file_in_worktrees_is_left_there_only_when_it_was_there_at_launch`; `a_lane_that_was_a_link_at_launch_is_put_back_through_it` |
| gone | `another_worktree_removed_meanwhile_is_left_to_git` (existing); `a_linked_targets_own_git_dir_gone_meanwhile_is_left_to_git` |
| a link, or no directory | `a_link_where_another_worktrees_directory_stood_is_removed_not_followed`; `a_link_where_a_git_dir_stood_when_it_was_listed_is_not_read_through`; `a_file_where_another_worktrees_directory_stood_is_removed_or_named` |
| another directory that reads as git's | (a) `another_worktree_re_added_beside_a_lane_is_accepted`; (b) `the_only_other_worktree_re_added_with_no_lane_is_accepted`; `a_new_worktree_beside_the_re_added_one_is_accepted_too`; `another_worktree_re_added_beside_a_linked_target_is_accepted` |
| caught part-way through the `add` | `a_re_add_caught_part_way_is_accepted` (four states, with and without a lane) |
| its `config.worktree` | `a_config_worktree_over_the_cap_at_launch_counts_for_nothing_in_a_re_added_git_dir`; `gits_copy_of_the_settings_in_a_re_added_git_dir_is_accepted` |
| another directory that does not read as git's, or whose `gitdir` names a tree that does not name it back | (c) `a_re_added_git_dir_that_does_not_read_as_gits_is_named_and_left` (six kinds, with and without a lane); the three `…_is_not_written_through` cells |
| identity unread at launch, or no directory then | `a_git_dir_removed_while_it_was_recorded_is_judged_once_re_added`; `a_git_dir_added_where_a_file_stood_at_launch_is_judged_by_what_it_holds` |
| `worktrees/` replaced, holding neither the lane's entry nor the target's | (b); `what_is_not_gits_in_a_worktrees_dir_made_anew_is_named_and_left`; `a_worktrees_dir_made_anew_that_cannot_be_listed_refuses_copy_in` |
| `worktrees/` replaced with a lane in it | (d) `a_worktrees_dir_swapped_for_the_same_bytes_beside_a_lane_refuses_copy_in` (existing) |
| the lane worktree or its git dir replaced | (d) the existing `a_lane_swapped_…` and `the_lane_git_dir_swapped_…` cells |
| a linked target's own git dir, or the `worktrees/` holding it, replaced | (d) `a_linked_targets_own_git_dir_swapped_for_a_copy_refuses_copy_in` (three rows); `…_re_added_at_any_point_of_the_check_is_refused`; `…_removed_while_it_was_recorded_refuses_copy_in` |
| the common dir, or a directory above it, replaced | (d) `the_common_dir_or_one_above_it_swapped_for_a_copy_refuses_copy_in` |

Two more cells cover the code rather than a case: `a_git_dir_replaced_under_every_look_is_named_and_left`
and `a_host_that_opens_no_directory_decides_by_path`.

## Existing cells changed

All in `template/tests/test_builder_sandbox.py`:

- `:1260`, `:1263`, `:1267` (`…_swapped_for_the_same_bytes_…_refuses_copy_in`) pinned the refusal
  this removes. They are now `…_is_accepted`.
- `:1248`, `:1251`, `:1254` (`…_is_not_written_through`) are unchanged themselves. Their helper
  `_a_git_dir_swapped` (`:1219-1246`) still asserts "not written" and "named" for them, but no longer
  "not read"; reading is now how they are judged. The refusal may name the file or its directory.
- `:1271` and `:1275` pass unchanged.

## Does the test prove it?

**(a) Does it go red without the fix? Yes.** The C4 gate reverts `do_safety.py` alone: 100 tests ran,
51 failures, 0 errors, in 19 cells. (a) fails with `DoRefused` and
`["<tmp>/checkout/.git/worktrees/other-lane"]: each no longer the directory that stood there when the
builder launched`; (b) fails the same way, naming `…/.git/worktrees`.

Most (d) cells, and the three `…_is_not_written_through` cells of (c), pass on `main` as well, as the
brief expects of guards. What shows that they bind is breaking the new code. I made 27 one-spot
breaks, and 26 turned the module red. For example, not recording the target's git dir fails 3 cells,
listing a replaced `worktrees/` that holds the lane's entry or the target's fails 2, and loosening
`_moved` fails 21. The survivor drops the question about the lane's git dir at the end
(`:1948-1949`), which is `main`'s own code and unchanged here.

**(b) Does it drive the production path? Yes.** Every cell of (a) to (d) goes through
`driver.advance` from PLANNED with only the builder faked, and git is the real one. The cells that run
git between two calls wrap `os` functions and `open`, and pass each call on. Two cells are special:

- `a_lane_that_was_a_link_at_launch_…` calls the production `_git_links` and `_git_redirects`
  directly, as its neighbour (`template/tests/test_builder_sandbox.py:1322`) does with
  `_after_builder`: the driver records real paths today and would not make that record itself.
- `a_host_that_opens_no_directory_…` patches `os` to behave as on Windows. It shows that the by-path
  branch works, not that Windows does.

**(c) Does the fixture hold the fault? Yes.** `_re_add` keeps the old git dir and `worktrees/` open
across the real `remove` and `add`, and returns which of them are another directory now. (a) asserts
that this is exactly the git dir, (b) the git dir and `worktrees/`. A fixture that lost the fault
fails; nothing skips. The cells that run git between two calls assert a new directory each time and
that more than ten calls were counted. With a builder that tampered, they also assert that the first
run ends in BUILT, the last in PLANNED, and that "so nothing was put back" was said.

## Ruled out

- **Asking for the identity once more right before a put-back by path** (attempt 2). It would save the
  20 added and 13 removed lines in `_put_back`, and the 18-line `held`. The gap stays, though: in the
  table above it still wrote into the new directory at one place per lane mode.
- **Reading through the open directory as well.** It costs 11 changed lines in two files
  (`template/src/pdca_harness/worktree.py:150`, `:163`, `:166`; here `:1185`, `:1192`, `:1200`, `:1208`
  and the four reads of an entry's files) and removes none of the new ones. A finding about a
  directory that is gone must still be dropped, so the second identity question stays, and Windows
  opens no directory at all.
- **Helpers at the top level of the module.** Each would add a name to the lists at
  `template/src/pdca_harness/leaves.py:83-103` and `template/tests/test_do_safety_boundary.py:44-64`,
  two more files in the patch. They are nested instead. The price is that `_git_redirects` grows from
  184 to 259 lines, 53 of them docstring.
- **Working out the target's git dir after the build** instead of recording it. That saves the
  four-line field, but the builder can rewrite the target's `.git`, and the check would then ask about
  whatever that names.
- **Locking the other worktrees, or waiting for their git.** `git worktree lock` writes a file into
  each entry and makes the owner's own `remove` fail. A wait would only narrow the `gitdir` race,
  which the brief keeps on purpose.

## What stays open

- **The `gitdir` race the brief keeps.** While `git worktree add` writes the tree's `.git`, a check can
  see a tree that does not name the entry back, and refuses. With real git re-adding a worktree
  without a pause, 11 of 59,444 checks were refused, all for this reason.
- **The same inode.** ext4 usually gives a git dir made right after a removal the old one's inode. The
  driver then takes it for the old one, and the launch readings count, as on `main`. A finished re-add
  is accepted. Two rarer situations are still refused, here and on `main` (I ran both on each):
  - the old `config.worktree` was over the size cap at launch (or unreadable, which is recorded the
    same way);
  - the check falls between git's writing the tree's `.git` and its writing `commondir`, and then
    `../..` is also put into the new git dir. This never came up in the 59,444 checks above, where
    nothing kept the old directories open from the record to the check.

  Telling the two directories apart means keeping every entry open from launch on. That is the launch
  record, not this check.
- **A link file read while empty**, between git's open and its write, is refused, as for a new entry
  today. It did not happen in the runs above.
- **On Windows put-backs still go by path**, after the same identity check.
- **The `_after_builder` docstring in `leaves.py`** (`template/src/pdca_harness/leaves.py:5352-5353`) says
  the check goes through no directory that moved. That still holds for writing and running git, but
  no longer for reading another worktree's git dir. I left the file out of the patch; the docstrings
  the brief lists say it.
- **The builder's own swap**, the residual the brief asks for, is stated in `docs/04-do.md`. I
  confirmed that `main` does not name its two alternatives either: an entry under another name, and
  the old entry's `HEAD` edited in place.

## Every change, by line

`template/src/pdca_harness/do_safety.py`:

| Lines | Change |
|---|---|
| `:1323-1344` | `_static_common` returns the common dir and the checkout's own git dir |
| `:1585-1586` | comment of `_GitLinks.dirs` restated; new field `target` after it |
| `:1608`, `:1614`, `:1616`, `:1662`, `:1666` | `_scan_git` records the target's own git dir and its identity |
| `:1699`, `:1714` | docstrings of `_moved` and `_name_moved`: they decide where the driver may write or run git, not whether copy-in is refused |
| `:1721-1744` | `_put_back` can work inside a directory held open |
| `:1815-1823` | docstring of `_git_redirects`: the old rule replaced |
| `:1827`, after `:1834` | the recorded identities, and the text for a file in another directory |
| `:1842-1849` | `fix` writes through the open directory; new `ours` and `held` before it |
| `:1852-1853` | `leave` only names, so it no longer asks `through` |
| `:1859-1863`, `:1868-1875` | `settings_kept` and `commondir_kept` take the launch reading that applies |
| after `:1881`, `:1909-1939` | the loop's body is now `look`, with the identity asked again after the last read |
| `:1888`, `:1891-1894` | the put-backs in the common dir and the lane name the directory they go into |
| `:1896-1905` | which `worktrees/` is listed, and which entries are held to the launch record |
| after `:1949` | the target's own git dir is asked about again |

`docs/04-do.md`:

| Lines | Change |
|---|---|
| `:459` | the promise now includes a worktree removed and added again |
| `:496`, `:501-502` | which directories are held to the launch record; the linked target's own is new there |
| after `:510` | three paragraphs: another worktree's entry is judged by what it holds; its owner's git may run while the check does; the residual |

`template/tests/test_builder_sandbox.py` (73 cells before, 100 now):

| Lines | Change |
|---|---|
| `:22-25`, `:53`, `:982-984` | module docstring, one import, section comment |
| after `:804` | two control cells |
| `:1223-1225`, `:1241-1242`, `:1246`, `:1258-1269` | the changed cells above |
| after `:1270` | why a `worktrees/` with a lane in it stays refused |
| after `:1345` | the other new cells and their helpers |

## Runs

| Run | Result |
|---|---|
| The module, Python 3.14 | 100 tests pass in about 9 s (it took 3 s before) |
| The module and `test_do_safety_boundary`, 3.11 to 3.14 | 108 tests pass on each |
| C4 gate on these three outputs | pass: 100 green; 51 failures and 0 errors without the fix |
| Driver suite | 4,424 tests, 23 skipped, 2 not passing: `publisher_gh_finds_no_login_in_the_os_keyring_either` and `real_installed_copy_nests` |
| Root suite | 57 tests, 3 errors: `render_then_slice`, `namespaced_cli_name_reaches_every_rendered_command`, and the setup of `UpdateCompat` |
| Docs gate | clean: 81 pages, link audit OK |
| The target's commit-hook checks on the staged patch | gitleaks finds nothing, no machine-local file, no whitespace errors. I ran the hooks' own commands with gitleaks 8.21.2; the target pins 8.30.1. The target has no formatter or linter hook |

The five that do not pass are this sandbox's doing, not the patch's. It blocks Unix sockets (the
keyring test), does not trust the installed `bwrap` copy (the nesting test), and puts an unreadable
`.mcp.json` in the worktree (the three in the root suite). The two driver tests fail on `main`'s code
here too. In a clean clone the root suite has one failure, with the patch and without:
`render_then_slice`, which runs the whole driver suite. Inside it the same three tests fail both
times: the two above and `no_pdca_toml_is_clean_error_not_traceback`.

I met no dependency that the brief does not name. My probes and logs are in `.cache/w1129/` of the
worktree. Git ignores that folder, and none of it is in the patch. Nothing was committed or pushed.

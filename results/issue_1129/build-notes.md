# Build notes: issue 1129 (fourth attempt)

Line numbers are on `main` at `02a45db`, in `template/src/pdca_harness/do_safety.py` unless another
file is named. "new" marks a line of the patched file. Test names are given without `test_`. An
*entry* is a git dir in `<common>/worktrees/`. A *re-add* is `git worktree remove`, then `add` of
the same name.

## Result

- A finished build is no longer refused because another worktree was re-added meanwhile, with a lane
  (a) or without one (b). No line names its entry, and nothing is written into it.
- An entry replaced by something that does not read as git's is still refused, named and left as it
  is (c).
- Every directory the driver's own git goes through is still refused once replaced, even by a copy
  holding the same bytes (d).
- The C4 gate passes on these files: 110 of 110 tests with the change. Without it 29 of them fail,
  (a) and (b) among them.

Left for you:

- **A native Windows run.** There is no Windows host here, so round 3's T3 stays open. See "Native
  Windows".
- The deferred findings (`deferred-findings.json`), which I did not touch. For the one about prior
  art of the test file: four merged commits touch it on `main` (`9078dfe`, `781599d`, `d8b89ec`,
  `90cac18`). I did not look on GitHub for closed pull requests.
- The note on #1129 the brief wants before publish: the check was loosened, rather than the refusal
  documented.
- The size item will show at sign-off, because three rebuilds are spent (`rounds = 3`). The patch is
  121 KB in 5 files, half of it tests.
- The patch also touches `leaves.py` and `worktree.py`, which the brief did not foresee. So check
  its "982 shares no file with this one" before 982 builds.

## What was wrong, and what changed

`_git_redirects` asked `_moved` about every directory in `worktrees/` before reading it
(`:1901-1905`), and again before each put-back (`:1843`, `:1852`). An entry that git makes anew is
another directory, so it was refused unread.

Now which directory it is decides only where the driver may write or run git. What it holds decides
whether anything else is git's.

1. **The driver's own directories** are the common dir, the lane worktree, the lane's entry, the
   target checkout's own entry when that checkout is a linked worktree, and a `worktrees/` holding
   either entry. Each must be the directory recorded at launch. That is asked before anything in it
   is read, and once more at the end. The record now says which entry is the target's
   (`_static_common`, `:1323-1344`, and the new field `_GitLinks.target`).
2. **Any other entry** is judged by what it holds (`entry_checked`, new `:2074`). If it is still the
   directory recorded at launch, the launch readings count and files are put back, as before. If
   not, no launch reading counts for it or against it, and nothing is written.
3. **Each directory is opened once** (`_open_dir`, new `:1253`). Its identity is taken from the open
   directory, and all in it is listed, read and written through that, whatever stands at its path by
   then. What was read in an entry counts only if the path still leads there afterwards. If not,
   what stands there now is looked at, at most eight times; after that it is named and refused.
4. **On Linux the recorded directories stay open** from launch until the last check (new
   `:1706-1717`), and are closed however the Do ends (`template/src/pdca_harness/leaves.py`, new
   `:5577-5580`). "Two more holes" below says why.

## The findings carried forward

**The put-back by path wrote into a re-added entry (round 3, C5).** A host that opens no directory
(Windows) has only the path. There attempt 3 still put files back by path in any entry, so a re-add
right before the write got the old entry's `commondir`. Now such a host puts nothing back in another
worktree's entry: the file is named and left. It still puts files back in the common dir, the lane
worktree, the lane's entry and the `worktrees/` that is in, because no other git makes one of those
anew. That is `main`'s own `_put_back` (`:1721-1745`), unchanged, after asking once more where the
path leads.

**The Linux check read a replaced linked target (round 3, C5).** Attempt 3 asked by path which
directory it was, then read by path. A re-add in between was read, and only then refused. By point 3
above, the directory that is asked about is now the very one that is read, so a replaced one is
never read. With only paths it may be read before it is named, and `docs/04-do.md` says so.

**Rounds 1 and 2** asked for the same binding of put-backs and readings, and for a test of each
case. The cells are listed further down.

To measure this I ran the owner's real git right before a file-system call of the check, one run for
each call it makes. The two figures are without a lane, then with one:

| What went wrong | `main` | attempt 3 | attempt 3, by path | this patch | this patch, by path |
|---|---|---|---|---|---|
| Nothing but a re-add, and copy-in refused | 81 of 81, 126 of 142 | 0 of 77, 0 of 162 | 0 of 77, 0 of 162 | 0 of 75, 0 of 147 | 0 of 72, 0 of 142 |
| Builder changed the old entry, and the driver wrote into the new one | 1 of 98, 1 of 159 | 0 of 87, 0 of 172 | **1 of 87, 1 of 172** | 0 of 84, 0 of 156 | 0 of 79, 0 of 149 |
| Linked target re-added, and accepted | 53 of 80, 108 of 141 | 0 of 102, 0 of 178 | 0 of 102, 0 of 178 | 0 of 98, 0 of 163 | 0 of 95, 0 of 158 |
| Linked target re-added, and its new entry read | 34 of 80, 68 of 141 | **64 of 102, 98 of 178** | 64 of 102, 98 of 178 | 0 of 98, 0 of 163 | 32 of 95, 32 of 158 |

"By path" is Linux with directory descriptors switched off. Round 3's two findings are in bold.

Three cells do the same in the suite:
`another_worktrees_owner_may_run_git_at_any_point_of_the_check`,
`what_is_put_back_goes_into_the_git_dir_it_was_read_in_or_nowhere` and
`a_linked_target_re_added_at_any_point_of_the_check_is_refused_unread`. On attempt 3's code the
final test file has 19 failures and 6 errors.

## Native Windows

NEEDS-HUMAN external dependency: native-windows-host — no native Windows run backs how the check reads and puts back files by path (round 3, T3); it only ran on Linux with directory descriptors switched off. The steps are in build-notes.md under "Native Windows".

On a Windows machine with git and Python 3.11 or later, save this as `check.py` in `template/` of
the patched tree. In PowerShell there, run `$env:PYTHONPATH = "src"; py check.py`.

```python
import subprocess as sp
import tempfile
from pathlib import Path

from pdca_harness import leaves

tmp = Path(tempfile.mkdtemp()).resolve()
repo, other, lane = tmp / "repo", tmp / "other", tmp / "lane"
repo.mkdir()


def git(*a):
    sp.run(["git", "-C", str(repo), *a], check=True)


git("init", "-q")
git("-c", "user.name=x", "-c", "user.email=x@example.invalid", "commit", "-q", "--allow-empty",
    "-m", "x")
git("worktree", "add", "-q", "--detach", str(other))
git("worktree", "add", "-q", "--detach", str(lane))
links = leaves._git_links(tmp, lane, repo)

git("worktree", "remove", "--force", str(other))
git("worktree", "add", "-q", "--detach", str(other))
print("1. re-added, expect nothing named:", leaves._git_redirects(tmp, links))

entries = repo / ".git" / "worktrees"
for name in ("lane", "other"):
    (entries / name / "commondir").write_bytes(b"/elsewhere/.git\n")
changed, linked = leaves._git_redirects(tmp, links)
print("2. both named:", sorted(p.parent.name for p in changed), linked)
print("   lane put back, other left:", (entries / "lane" / "commondir").read_bytes(),
      (entries / "other" / "commondir").read_bytes())
```

It must print the following, besides two `leaves:` lines on stderr. On Linux it does.

```
1. re-added, expect nothing named: ([], [])
2. both named: ['lane', 'other'] []
   lane put back, other left: b'../..\n' b'/elsewhere/.git\n'
```

The suite's own cells for (a) and (b) cannot run there, because they open directories.

What is new on such a host only reads and names: the check writes there only where `main` writes
today. If you would still rather not ship it unproven, two more lines keep `main`'s refusal of a
re-add on such a host. I tried them. The only tests they turn red are the by-path rows of four
cells, which would have to be restated:

```diff
     driven = {lane_entry, target_entry} - {None}
+    if not os.supports_dir_fd:  # no native run: held to the launch record, as before #1129
+        driven |= {p for p in dirs if p.parent == wts}
```

This is the row for `pdca.toml` that the builder contract asks for:

```
[[doctor.checks]]
id    = "native-windows-host"
cmd   = "python -c \"import sys; sys.exit(sys.platform != 'win32')\""
hint  = "on a Windows machine with git and Python 3.11+, run the check in build-notes.md"
level = "WARN"
```

I left the `toml` tag off that block on purpose. The driver runs a row it finds in a tagged one
(`template/src/pdca_harness/dependency_halt.py:97-114`). It would find no Windows here and skip
Check, for a patch whose criterion is checked on this host. This way the full Check runs, and the
item above still reaches §6.

## Two more holes, on `main` too

Both break the brief's invariant. Attempt 3 had them as well. Both are fixed.

1. **A new entry could pass for the old one.** ext4 usually gives a deleted directory's inode to the
   next one made. With nobody holding the old entry open, that happened in 40 of 40 re-adds in each
   lane mode, on `main` and on attempt 3. A re-add caught before git wrote its `commondir` was then
   held to what the old entry read as: it was refused, and `../..` was written into it. An open
   directory's inode is not handed out again, so the recorded directories now stay open: 0 of 40.
   Cell: `a_re_added_git_dir_is_told_from_the_old_one_with_only_the_driver_holding_that`.
2. **A new entry could be deleted.** Where the builder had left a file or a link in an entry's
   place, the check renamed and deleted whatever stood there by then. If the owner ran `git worktree
   prune` and `add` in between, that was the new entry. Now the file or link is unlinked, which
   cannot remove a directory, and what stands there since is looked at. Cell:
   `a_git_dir_made_where_a_file_or_a_link_was_found_is_not_removed_for_it`.

## Every case in the brief, and its cell

| Case | Cell |
|---|---|
| the same directory | the existing put-back cells; `a_directory_where_a_git_file_belongs_is_replaced_whole`; `a_file_in_worktrees_is_left_there_only_when_it_was_there_at_launch`; `a_lane_that_was_a_link_at_launch_is_put_back_through_it`; `a_lane_git_dir_that_git_spells_another_way_is_still_the_lanes` |
| gone | `another_worktree_removed_meanwhile_is_left_to_git` (existing); `a_linked_targets_own_git_dir_gone_meanwhile_is_left_to_git`; for the lane's own, `a_lane_git_dir_gone_meanwhile_is_named` |
| a link, or no directory | `a_link_where_another_worktrees_directory_stood_is_removed_not_followed`; `a_file_where_another_worktrees_directory_stood_is_removed_or_named`; `a_git_dir_made_where_a_file_or_a_link_was_found_is_not_removed_for_it` |
| another directory that reads as git's | (a) `another_worktree_re_added_beside_a_lane_is_accepted`; (b) `the_only_other_worktree_re_added_with_no_lane_is_accepted`; `a_new_worktree_beside_the_re_added_one_is_accepted_too`; `another_worktree_re_added_beside_a_linked_target_is_accepted`; the three `…_same_bytes_…_is_accepted` |
| caught part-way through the `add` | `a_re_add_caught_part_way_is_accepted`; `a_re_added_git_dir_is_told_from_the_old_one_with_only_the_driver_holding_that` |
| its `config.worktree` | `a_config_worktree_over_the_cap_at_launch_counts_for_nothing_in_a_re_added_git_dir`; `gits_copy_of_the_settings_in_a_re_added_git_dir_is_accepted` |
| another directory that does not read as git's, or whose `gitdir` names a tree that does not name it back | (c) `a_re_added_git_dir_that_does_not_read_as_gits_is_named_and_left` (six kinds, with and without a lane); the three `…_is_not_written_through` |
| identity unread at launch, or no directory then | `a_git_dir_removed_while_it_was_recorded_is_judged_once_re_added`; `a_git_dir_added_where_a_file_stood_at_launch_is_judged_by_what_it_holds`; `a_re_add_while_the_launch_is_recorded_is_accepted` |
| `worktrees/` replaced, holding neither the lane's entry nor the target's | (b); `what_is_not_gits_in_a_worktrees_dir_made_anew_is_named_and_left`; `a_worktrees_dir_made_anew_that_cannot_be_listed_refuses_copy_in` |
| `worktrees/` replaced with a lane in it | (d) `a_worktrees_dir_swapped_for_the_same_bytes_beside_a_lane_refuses_copy_in` (existing) |
| the lane worktree, or its entry, replaced | (d) the existing `a_lane_swapped_…` and `the_lane_git_dir_swapped_…`; `a_directory_of_the_drivers_own_swapped_at_any_point_of_the_check_is_refused_unread`; `a_lane_swapped_right_before_its_dotgit_is_read_has_its_own_put_back` |
| a linked target's own entry, or the `worktrees/` holding it, replaced | (d) `a_linked_targets_own_git_dir_swapped_for_a_copy_refuses_copy_in` (three rows); `a_linked_target_re_added_at_any_point_of_the_check_is_refused_unread`; `a_linked_targets_own_git_dir_removed_while_it_was_recorded_refuses_copy_in` |
| the common dir, or a directory above it, replaced | (d) `the_common_dir_or_one_above_it_swapped_for_a_copy_refuses_copy_in`; `a_link_put_above_the_common_dir_gets_nothing_put_back_beyond_it` |

The other new cells cover the code rather than a case:
`another_worktrees_owner_may_run_git_at_any_point_of_the_check`,
`what_is_put_back_goes_into_the_git_dir_it_was_read_in_or_nowhere`,
`a_directory_replaced_under_every_look_is_named_and_left`,
`a_directory_opened_while_another_stood_there_is_not_gone_through`,
`the_directories_held_open_for_that_are_let_go_however_the_do_ends` and the two
`a_host_that_opens_no_directory_…`.

## Existing cells changed

All in `template/tests/test_builder_sandbox.py`:

- `:1260`, `:1263`, `:1267` (`…_swapped_for_the_same_bytes_…_refuses_copy_in`) pinned the refusal
  this removes. They are now `…_is_accepted`.
- `:1248`, `:1251`, `:1254` (`…_is_not_written_through`) are unchanged themselves. Their helper
  `_a_git_dir_swapped` (`:1219-1246`) no longer asserts "not read" for them, because reading is now
  how they are judged. It still asserts "not written" and "named"; the refusal may name the file or
  its directory.
- `:962` (`a_worktrees_dir_that_cannot_be_listed_afterwards_refuses_copy_in`) now also fails a
  listing made through a descriptor, and asserts that it is this error that refuses.
- `:1027`, the helper `_reads_after_the_swap`, sees such a listing too.
- `:1271` and `:1275` pass unchanged.

## Does the test prove it?

**(a) Does it go red without the fix? Yes.** The C4 gate reverts the three source files and keeps
the test: 110 tests ran, with 74 failures and 8 errors in 29 of them. (a) fails with `DoRefused` and
`["<tmp>/checkout/.git/worktrees/other-lane"]: each no longer the directory that stood there when
the builder launched`; (b) fails the same way, naming `…/.git/worktrees`.

Most cells of (c) and (d) pass on `main` as well, as the brief expects of guards. To see whether
they bind, I broke the new code in 56 places, one at a time. The module went red for all 56.
Refusing any replaced entry again, which is the defect, fails 20 cells. Taking only the lane's entry
for the driver's own, and not a linked target's, fails 3.

**(b) Does it drive the production path? Yes.** The cells for (a) to (d) go through `driver.advance`
from PLANNED with only the builder faked, and git is the real one. Some of the others are more
direct:

- The cells that run something between two calls of the check call the production `_git_links` and
  `_git_redirects` themselves, and wrap `os` functions and `open`. Each call is passed on.
- The cells for a host that opens no directory change `os` on Linux. They show that the by-path
  branch works, not that Windows does.

**(c) Does the fixture hold the fault? Yes.** `_re_add` holds the old entry and `worktrees/` open
across the real `remove` and `add`, and returns which of them are another directory now. (a) asserts
that this is exactly the entry, (b) the entry and `worktrees/`. A fixture that lost the fault fails;
nothing skips. In the one cell where only the driver holds them open, the identity is asserted to
differ as well.

## Ruled out

- **No put-back by path at all on such a host.** It saves two lines in `fix`. But a `commondir`
  planted in the common dir, which `main` takes out today, would then stay there for every later
  git.
- **Directory handles on Windows, through `ctypes`.** Five foreign functions with their structures
  (`CreateFileW`, `NtCreateFile` to open relative to a handle, `GetFileInformationByHandleEx` to
  list, `SetFileInformationByHandle` to rename and delete, `CloseHandle`), so 100 lines or more, and
  nothing here could run them.
- **Telling a reused inode by its birth time or generation number.** On Linux, Python 3.11 to 3.14
  give the birth time only through `statx` in `ctypes`, about 30 lines, and only some filesystems
  have the generation number. Holding the directories open took about 20 lines.
- **One `_put_back` for both ways, as in attempt 3.** That added 20 lines to it and removed 13; the
  separate `_put_back_in` is 28 new ones. In return the by-path put-back stays `main`'s line for
  line, also for the lane's `HEAD` (`template/src/pdca_harness/leaves.py:5436`).
- **Holding directories open on macOS too.** One condition less (`hasattr(os, "O_PATH")`), but the
  usual limit there is 256 open files.
- **Looking again when an entry reads wrong**, to close the `gitdir` race. One or two lines, but the
  brief keeps that race on purpose, and refuses what it does not list.
- **Splitting `do_safety.py`** or moving the nested helpers out: out of scope (#1221).

## What stays open

- **The `gitdir` race the brief keeps**, and a `commondir` caught between git's opening and writing
  it. With an owner re-adding without a pause, 379 of 211,121 checks were refused with no lane (245
  for the `gitdir`, 134 for the `commondir`), and 109 of 75,817 with one (all for the `gitdir`).
  Nothing was written into an entry.
- **One open descriptor per worktree while the builder runs.** When none is left, all are let go and
  the Do goes on; the inode question is then open again. There is no cap, so with about a thousand
  worktrees and the usual limit of 1024, the driver itself could run short.
- **By path, asking and writing are two steps.** One of the driver's own directories swapped between
  them can still be written into, as on `main`. No git makes one of those anew.
- **A lane worktree replaced during the check** may still have its `.git` read, never written. One
  replaced after the check's last question is left to the `HEAD` check, which asks again right
  after.
- **macOS.** I ran nothing there. It opens directories as Linux does, but holds none open from
  launch on, so a reused inode is still possible.
- **The builder's own swap**, the residual the brief asks for, is stated in `docs/04-do.md`.

## Every change, by line

`template/src/pdca_harness/do_safety.py`:

| Lines | Change |
|---|---|
| `:1185-1192`, `:1200-1212`, `:1256-1262`, `:1285-1296` | `_link_state`, `_lstat_id`, `_is_link` and `_worktree_entries` can work in a directory held open (`at`) |
| after `:1239` | new `_OpenDir` and `_open_dir` |
| `:1299-1320` | `_git_symlinks` likewise; its part for one entry (`:1311-1319`) is now `_entry_symlinks` |
| `:1323-1344` | `_static_common` returns the common dir and the checkout's own git dir |
| `:1583-1586` | comment of `_GitLinks.dirs` restated; new fields `target` and `kept` |
| `:1589-1590`, `:1606-1608`, `:1614-1616`, after `:1631`, `:1656-1666` | `_scan_git` records identities before contents, holds the directories open, and records the target's entry |
| `:1684-1689` | `_git_links` keeps them open only if there is a record |
| `:1699`, `:1714` | docstrings of `_moved` and `_name_moved` |
| after `:1747` | new `_put_back_in` |
| `:1814-1823` | docstring of `_git_redirects`: the old rule replaced |
| `:1827`, after `:1834` | recorded identities, the driver's own entries, `stands` |
| `:1842-1849` | `fix` is now `said`, `fix` and `take_out` |
| `:1851-1853` | `leave` only names |
| `:1859-1866`, `:1868-1880` | `settings_kept` and `commondir_kept` take the launch readings that apply |
| `:1882-1939` | the pass over the directories: `entry_checked` and `entries_checked` |
| `:1940-1949`, after `:1957` | each of the driver's own directories asked about again; links named once |

Other files:

| Lines | Change |
|---|---|
| `template/src/pdca_harness/worktree.py:150-166` | `_small_file` can read in a directory held open |
| `template/src/pdca_harness/leaves.py:87-101` | the import list, which names all that `do_safety` defines: four new names |
| `template/src/pdca_harness/leaves.py:3372-3373`, `:5352`, `:5583-5584` | a comment and two docstrings |
| `template/src/pdca_harness/leaves.py:5649`, after `:5575` | the launch record is kept in `run`, and its directories are closed at the end |
| `docs/04-do.md:459` | the promise now includes a worktree removed and added again |
| `docs/04-do.md`, after `:496`, `:501-509` | which directories are held to the launch record; new paragraphs on other entries with the residual, on git running during the check, and on hosts that open no directory |

`template/tests/test_builder_sandbox.py` (73 cells before, 110 now):

| Lines | Change |
|---|---|
| `:22-25`, `:39-53`, `:982-984` | module docstring, imports, section comment |
| after `:277` | helper `_is_worktrees` |
| after `:804` | two control cells |
| `:963-974`, `:1031`, `:1036`, `:1223-1225`, `:1241-1246`, `:1258-1270` | the changed cells and helpers above |
| after `:1345` | the other new cells and their helpers |

## Runs

| Run | Result |
|---|---|
| C4 gate on these files | pass: 110 green; 74 failures and 8 errors without the fix |
| The module and `test_do_safety_boundary`, Python 3.11 to 3.14 | 118 tests pass on each, in about 17 s. The module alone took 3 s on `main` |
| Driver suite | 4,434 tests, 23 skipped, 2 not passing: `publisher_gh_finds_no_login_in_the_os_keyring_either` and `real_installed_copy_nests` |
| Root suite | 57 tests, 3 errors: `render_then_slice`, `namespaced_cli_name_reaches_every_rendered_command`, and the setup of `UpdateCompat` |
| Docs gate | clean: 81 pages, link audit OK |
| The target's commit-hook checks on the staged patch | gitleaks finds nothing, no machine-local file, no whitespace errors. I ran them with gitleaks 8.21.2; the target pins 8.30.1. It has no formatter or linter hook |

The five that do not pass are this sandbox's doing, not the patch's. It blocks Unix sockets (the
keyring test), does not trust the installed `bwrap` copy (the nesting test), and puts an unreadable
`.mcp.json` in the worktree (the three in the root suite). In a clean clone the root suite has one
failure, `render_then_slice`, which runs the whole driver suite. I ran that one on `main`'s code
too: inside it the same three tests fail with the patch and without it. They are the two above and
`no_pdca_toml_is_clean_error_not_traceback`.

My probes, logs and copies of the tree are in `.cache/w1129/` of the worktree. Git ignores that
folder, and none of it is in the patch. Nothing was committed or pushed.

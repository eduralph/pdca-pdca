# Build notes: issue 1297, every command respects an unfinished beat (iteration 4)

Base: `2aaa156` (`main` plus the slices #1294, #1295, #1296 as integrated here). A `path:line` with no
directory is in `template/src/pdca_harness/`. "a → b" is the line on the base (for an insertion, the
line it stands before) and the line after the patch. One number alone is a line after the patch. Tests
are in `template/tests/test_unfinished_commands.py`.

All four items are done, 1 and 2 with tests. The design, the slice and the fixes of the earlier rounds
are unchanged. The reasons for those are in `iteration-v3/build-notes.md` and still hold. Their line
numbers have moved, and the table below has the new ones.

This round changes 5 code files (+88 −41 lines), 5 docs and the new test module.

## The four items

1. **`publish` keeps the leftover record when it has pushed but could open no PR.** It tells
   `record_step` that the command is to be run again (`publish.py` 549 → 619, `again=pr_failed`). The
   last settle there (`unfinished.py:1176`) then leaves the record in place, with only `publish.json`
   left out. `publish.json` is written, and the exit code is 1, as before.
   - `test_so_does_one_that_opens_no_pr_once_its_push_is_done`: a killed `pdca gates` whose row still
     runs, the push works, `gh pr create` fails, and the record stays. Then the row writes
     `patch.diff`, the bundle reads `HELD`, and a second `publish` pushes nothing. Where the row writes
     nothing, the second `publish` opens the PR and takes the record away. It runs with both texts there,
     with one that `publish` corrects, with texts that it has to draft, and in none mode.
   - `test_one_on_no_pr_yet_is_held_by_what_a_row_writes_next`: the same through `flow`.
   - `test_one_that_finds_that_pr_open_is_done`: in none mode `publish` looks for an open PR after the
     failed create. If it finds one, it is done, and the record goes as after any other `publish`.
   - `revert` needed no change: it returns before its record is written. A test pins that now
     (`test_nor_does_a_revert_whose_pr_is_not_opened_take_it_away`).
2. **A held prerequisite is asked for before its files are read, and once more afterwards.**
   `build_bundle_base` reads its members inside `_none_held` only (`integrate.py` 1209 → 1217, the
   function itself 1304 → 1315). That asks before and after, and also where the read failed. The second
   read of the members, after the fetch, has the same guard (1263 → 1272).
   You asked for a check of the other reads on the way. Three more ended `flow` in a traceback:
   - `_has_patch` (`integrate.py:219`): a patch that cannot be read counts as a patch now, as in merge
     mode since #839 (`merged.has_patch`).
   - `_targeted` (`integrate.py` 342 → 344), which the fold and the carry read targets with: a held
     bundle whose `brief.md` cannot be read stays in the list, with its target unknown.
   - `conflict_map` (`waves.py` 351 → 358): for a held bundle whose `brief.md` cannot be read, the
     `Conflicts with` ids are those the run scheduled it with.

   Tests: `test_so_it_does_where_the_files_of_that_one_cannot_be_read` is your case. 9 builds on 8, and
   8 on the held 7, in stack mode. The row leaves a `patch.diff`, `brief.md` or `stack-base` that is not
   UTF-8, or an empty patch, at five moments of the run. The line for 9 names the record and the
   release each time. `test_nor_is_a_file_of_it_read_for_the_base_of_another` checks that nothing of a
   held member is read, and `test_nor_is_a_patch_that_cannot_be_read_taken_for_none` the new answer of
   `_has_patch`.
3. **Docs, exit status of `flow`.** Both summaries say now that a run exits 1, not 3, if it had to stop
   at a bundle for the record of an unfinished beat, or if one of its bundles reads `HELD` at its end
   (`template/PCDA/quality-cycle/03-cycle-automation.md:246`, `08-glossary.md:275`).
4. **ADR-0026, the known limit** (`docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:77`). It
   names your two cases, and a third that comes with item 1: `publish.json` after a `publish` that
   could open no PR.

For item 1, `docs/05-check.md:714`, ADR-0026 (`:69`) and `docs/design/architecture/06-runtime-view.md:127`
say how long `publish` keeps the record.

## Worth a look at sign-off

- **One traceback is left, as on the base.** If the bundle that is held is one that this run itself is
  still to build, in a later wave, and its `brief.md` is not UTF-8, `flow` ends in a traceback with
  exit 1 (`flow.py:2406` in stack mode, 1625 in the other two). The run ends there, so nothing more is
  built or pushed. It is not one of your items, so I left it. To close it, the wave loop would ask for
  the hold before it plans the bases (`flow.py:5226`), about 5 lines and a test. I suggest a follow-up
  issue.
- **Item 2 goes a little further than `patch.diff`.** A member's `brief.md` and `stack-base` are read
  on the same way, and crashed in the same way.
- **`hold.scheduled_conflicts` has a new parameter** (`unread`, `hold.py` 612 → 613), although the brief
  puts the `scheduled*` readers out of scope. Without it they answer as before. `conflict_map` needs it:
  where only the held brief names 9 as a partner, 9 would otherwise be built without the held bundle's
  work. A test case shows that ("nor can its brief be read, which alone names that partner").
- **`_has_patch` also changes what happens to a bundle that nothing holds.** One with an unreadable
  patch used to end a stack-mode run in a traceback. Its dependent waits now, with a line.

## The rule, and where it lives

One rule for every command, in `unfinished.py`:

1. **Ask at intake** (`stopped` / `stop_line`, there since #1294). Changes nothing, exit 1.
2. **Judge once more right before a host step that cannot be undone** (`may_act`, 1134). The record is
   rewritten as it is, which shows that it can go. It stays, as the step can fail. What the step sends
   was read before.
3. **Settle right before the first write** (`may_write` / `before_write`, there since #1294). What has
   to be written before such a step is only left out of the record (`only=`).
4. **After a host step that is done, write the step's own record whatever the bundle reads by now**
   (`record_step`, 1159; `step_done`, 1196, for a merge), and say that the step is done. New in this
   round: if a later step of the same command failed, the leftover record stays.

The record's format, place, lock and judging are untouched.

## Changes per file, all rounds

| File | base → new | What |
|---|---|---|
| `publish.py` | 184 → 214 | intake, before the not-COMPLETE guard; does not settle |
| | 86 → 112, 1823 → 1951 | the record stays, without the texts that are written here |
| | 139 → 169, 238 → 275, 1515 → 1607 | T4 returns the texts that it passed (`Texts`, 65) |
| | 376 → 423, 468 → 528, 600 → 677, 656 → 736 | the commit takes its message from them |
| | 405 → 452, 491 → 556 | so does the PR its body, from a private copy |
| | 538 → 483, 548 → 484, 669 → 727 | `by` and `stacks_on` are read before the last judgement |
| | 467 → 525, 655 → 733 | judge once more before each push (new PR, and onto a PR's branch) |
| | 549 → 619, 674 → 754 | `publish.json` through `record_step`; **with no PR opened, the record stays** |
| | 292 → 336 | a bundle that `Stacks on` a held one: the record, and how to release it |
| | 1177 → 1258 | `held_base_refusal(cfg, d, branch)` also asks the disk, in a run and outside |
| | 1583 → 1699, 1613 → 1731 | `host-ci.json`: not written or removed in a held bundle |
| `revert.py` | 38 → 41 | intake |
| | 133 → 134, 167 → 172 | judge once more before the push and before the PR is closed |
| | 152 → 155, 173 → 180 | `revert.json` through `record_step`; the old `_record` (89) is gone |
| `merge.py` | 809 → 823 | intake of one attempt; the state is read first, then the hold |
| | 723 → 724, 819 → 836, 866 → 885, 923 → 946 | each write leaves out of the record what it writes |
| | 971 → 840 | where the PR's branch is, read before the mark |
| | 764 → 766, 785 → 789 | target base: own hold first; judge before the PR is retargeted |
| | 934 → 967, 1049 → 1085, 1070 → 1110 | judge before the ready-mark and before the merge; the record goes after it |
| `flow.py` | 4005 → 4093, 5705 → 5860 | `unfinished_named`, for the CLI and for `flow_ids` |
| | 1220, 1398 → 1428, 5277 → 5401 | a publish that stopped for a record, or has none of its push, is not told "run `pdca publish`" |
| | 1825 → 1854, 1830 → 1862, 2892 → 2957, 3747 → 3823 | the "not ready", partner, wave boundary and "left un-terminal" lines name the record |
| | 2845 → 2898, 3635 → 3707 | so do merge mode's way out and the no-PR line, for a bundle that needs a held one |
| | 5310 → 5434, 5332 → 5456 | the fold and the merge boundary say why they left one out (`_no_branch`, 2947) |
| | 2271 → 2320, 2276 → 2326, 2304 → 2356 | base planning goes by no file of a held bundle, and reads no brief of one that is gone |
| | 4100 → 4201, 4727 → 4841 | a split's held child: not adopted, with the line; named as in flight at the end |
| | 4665 → 4774 | the end-of-run list of split children does not go by a held parent's files |
| | 5265 → 5388, 5275 → 5398 | the texts that passed go along to `publish` |
| | 5405 → 5531 | no "on no PR" line for a bundle that publish stopped at |
| | 5419 → 5546 | the look at the end of the run (`_report_held_by_now`, 5565) |
| `integrate.py` | 1209 → 1217, 1263 → 1272, 1304 → 1315 | **no file of a held member is read for a base, and no base is built with one** |
| | 219, 342 → 344 | **an unreadable patch counts as one; a held bundle's unreadable brief leaves its target unknown** |
| `waves.py` | 150 → 152, 531 → 547 | an unmet prerequisite that is held: its record, and how to release it |
| | 267 → 273 | none mode reads no brief of a held prerequisite |
| | 345 → 354, 351 → 358 | **the partners of a held bundle whose brief cannot be read** |
| `cleanup.py` | 459, 688, 708 | a held bundle's row; asked again before each action; a named held one makes it exit 1 |
| | 158, 229, 254 | asked again right before each write or close |
| `split.py` | 899, 950, 1307 | accept: intake; settle parent and children together, all or none; judge before the first issue is filed |
| `leaves.py` | 3188 | `do_split` settles before its first write |
| `cli.py` | 509 → 511, 1702 → 1729 | exit 1 and no false "NOT published" for a push with no record |
| | 554 → 556 | `init-issue` settles what stood there before, or makes nothing |
| | 675 → 681, 935 → 946 | `flow <ids>` with a held one; `split`, both halves |
| | 1181, 1205 | `waves`: a named one exits 1, a scan leaves it out |
| | 1481, 1490 | `revalidate`: intake, and the line |
| `revalidate.py`, `manual_test.py`, `record.py` | 89; 42; 57 | settle before the stamp; intake of `try`; the "excluded" line names the record of one that reads `HELD` |
| `hold.py`, `state.py` | 587 → 592, 610; 35 | `unheld` answers from the disk too, `scheduled` stays the run's own; a comment |
| | 612 → 613, 617 → 621 | **`scheduled_conflicts(unread=)`, for `conflict_map`** |

Bold: new in this round.

## Ruled out in this round

- **Item 1: return from `record_step` right after `publish.json` is written** (2 lines, in place of the
  `only=` at 1176). A row that writes `patch.diff` beside that write would hold the bundle, but this
  command would not say so, which is (g). `test_so_it_is_where_the_row_writes_beside_that_record` tells
  the two apart.
- **Item 1: let the record go and write a new one if the PR fails.** In between there would be none, and
  the new one would take what the row had just written for the good state.
- **Item 2: ask only afterwards, also where the read failed** (1 line less in `_none_held`). The files of
  a held bundle would still be read first, and you asked for the question to come first.
- **Item 2: `finally:` in place of `except Exception:` in `_none_held`** (2 lines less). On Ctrl-C the
  refusal would take the place of the interrupt, and the run would go on.
- **Item 2: leave a held bundle out of `_fold_candidates`** (one condition there, and no `_none_held`).
  The line would then say that it has a patch but no target. Where a row emptied that patch, the
  dependent would be built without its work.
- **`conflict_map`: take a held bundle with no readable brief as one with no partners** (1 line less there,
  and no change in `hold.py`, which has +8 −4). My first version did that, and it built 9 without the
  work of 7. Taking it as a partner of every bundle, at the same saving, spreads the hold to bundles
  that have nothing to do with it, which the brief rules out.

What the earlier rounds ruled out is in `iteration-v3/build-notes.md`.

## Known limits

New: the traceback above. The first limit of the last notes, that what the driver wrote itself is left
out of the record, is in ADR-0026 now. The others are as before:

- A bundle that was swapped for a link to another one during the step is noticed only while a leftover
  record stands (#1289, accepted at sign-off).
- A text that changes during T4 and changes back before it ends is not noticed (accepted at sign-off).
- A driver that is killed while it writes a step's record can leave a `.writing-…` file in the bundle.
- A finished bundle that was named to `flow` is looked at when the run starts, not again at its end: the
  run does nothing with it, and does not fail for it.
- A T4 command that writes evidence files into the bundle (the shipped one does not) holds the bundle
  while a leftover record stands.
- A `gh` that cannot read the driver's temporary directory fails to open the PR. That comes out like any
  failed `gh pr create`: the pushed branch is recorded, exit 1.
- `pdca waves 8` names the record that holds the prerequisite, but prints no way out. It prints none for
  any other cause either.
- `publish._others_build_on` still reads the briefs of held bundles. It only decides whether to print a
  warning about squash merges.
- Ids filed by `split --accept` with a stuck leftover record are resumed with `--ids` (accepted).

## Evidence

All runs are of the final patch. The `run-*` rows are the project's own runners. The guards and the
`flow` runs went through a scratch script, which makes the same `unittest` call as `run-verify.sh`,
with a time limit.

| Check | Result |
|---|---|
| `run-verify.sh`, with the change | 73 tests, all pass (117 s) |
| `run-verify.sh`, production change reverted | 279 assertions fail, in 67 of the 73 tests; no errors |
| `run-verify.sh` with this round's change alone as the patch, so its red leg is the code of iteration 3 | green with it; on the code of iteration 3, 32 cases fail in 8 tests, 3 of them for item 1 and 5 for item 2 |
| 17 guards of this round taken out or weakened, one at a time | at least one test notices every one |
| 264 `flow` runs with one unreadable file in a held prerequisite (4 driver settings, 11 files, 6 moments) | iteration 3 ends in a traceback in 26 of them, this patch in none |
| 384 more, where the held bundle is one that the run itself is to build | a traceback in 10, all for `brief.md` (see above) |
| `run-suite.sh`, driver suite | 4731 tests; 2 do not pass, both because of the sandbox (below) |
| `run-suite.sh`, root suite, with the suite of the rendered instance | the same 2, and 1 more for the same reason |
| `run-docs-check.sh`, `run-prod-path.py`, `run-host-ci.sh` | pass |
| Commit hooks: gitleaks as the hook runs it, on all 30 files | no findings (8.21.2 here, the hook pins 8.30.1); the target has no formatter |

The three that do not pass here have nothing to do with the change, and fail in the same way without it:
- `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: the sandbox I run in forbids `AF_UNIX`
  sockets (`PermissionError`).
- `test_real_installed_copy_nests`: the installed `bwrap` copy is not trusted from inside the sandbox.
- `test_no_pdca_toml_is_clean_error_not_traceback`, in the rendered instance only: `/tmp` cannot be
  written here, and the render test does not hand on `TMPDIR`. So the test's directory is made in the
  rendered instance, where a `pdca.toml` is found.

The root suite ran over a clean clone of the same commit with the patch applied. In the worktree the
sandbox puts files that cannot be read (`.mcp.json`), and the three test classes that copy the whole
checkout stop at them.

Please let Check's own run, outside this sandbox, confirm these.

**(a) Genuine red? Yes.** The runner reverted the production change and ran the tests again: 67 of 73 go
red, all on assertions. The other six are green without the change too, on purpose. They check what has
to stay as it is:
- `test_the_same_commands_act_on_it_once_the_record_is_deleted`: the control for (a). Each command does
  act on the bundle when nothing holds it.
- `test_no_command_removes_or_rewrites_the_record_of_a_live_run`: (j).
- `test_a_batch_goes_on_without_it_and_its_partners_are_driven`: (b), for a bundle that was not named.
- `test_the_schedule_of_a_run_is_the_run_s_own`: `hold.scheduled` answers for the run alone.
- `test_one_that_the_run_holds_too_is_named_once_for_the_run_s_own_cause`: a hold of the run itself.
- `test_nor_does_a_record_fail_a_run_whose_publish_did_not_stop_at_it`: such a run still exits as before.

With only this round's change reverted, 8 tests go red: six of the nine new ones, and two older ones that
have new cases. Of the 32 cases, 31 fail on assertions. One is an error of the test: the run ended in a
traceback, so the line that the test looks for is not there. The other three new tests are green on that
code, on purpose. They pin what item 1 must not change: `revert`, a `publish` that finds its PR open, and
a row that writes beside `publish.json`.

**(b) Production path? Yes.** Each command is the real one, `python -m pdca_harness.cli` in a process of
its own, or a merge attempt through `merge.merge_wave`. Some tests need something to happen at one moment
of a run. For those, a few lines wrap a production function, do that thing, and then call the function
itself. The scans and base guards of (d), one plan of a base (`flow._base_plans`) and one `flow.flow_ids`
are called directly. New in this round is one direct call of `integrate.build_bundle_base`: there
`_fold_candidates` is replaced, only to see that it is not called for a held member. The runs of `flow`
in the other tests go through the real one. Two things are scripts of the test: `gh`, which notes each
command and answers for the host, as no test may open a PR, and in some tests a `git` that first does
something and then calls the real one. The repository and its origin are real.

**(c) Fixture includes the fault? Yes, with one point to know.** Every record comes from a real gate run
whose driver is killed with SIGKILL while a row still runs. In the tests for items 1 and 2 that row itself
goes on and writes the `patch.diff`, or the file that is not UTF-8, after the driver is dead.

The point: where the moment has to be exact, the write is not the row's but a stand-in that the driver
cannot tell from it. That is the test's `git` or `gh` script in the tests about what happens during a
push, a merge, a closed PR or a filed issue. In the `flow` test of item 1 it is one line in the driver's
own process, at its last sweep.

(h) holds: the patch touches no existing test file. No dependency was needed beyond the brief's "none".

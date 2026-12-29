# Build notes: issue 1297, every command respects an unfinished beat (iteration 3)

Base: `2aaa156` (`main` plus the slices #1294, #1295, #1296 as integrated here). All `path:line`
are in `template/src/pdca_harness/`. "a → b" is the line on the base (for an insertion, the line it
stands before) and the line after the patch. One number alone is a line after the patch. Tests are
in `template/tests/test_unfinished_commands.py`.

The design and the slice are those of iterations 1 and 2, as the sign-off asked. The five fixes of
the last round are unchanged, and `_normalize_tracker_refs` still settles with `only=(PR_BODY,)`
(`publish.py:1948`).

## The five fixes

1. **Merge mode keeps the record until the merge has worked.** Each write on the way leaves out only
   the one file it writes: the stale remarks (`merge.py` 820 → 836) and new ones (723 → 724), the
   mark (866 → 885) and the base (923 → 946). The record goes after `gh pr merge` has worked
   (1070 → 1110, `unfinished.step_done`). If the bundle is held by then, a line says that the merge
   is done. The wave goes on, as the PR is merged, and what depends on the bundle waits.
   Test: `test_an_attempt_to_merge_leaves_it_until_the_merge_has_worked` crosses your three starts
   (stale `merge-remarks.json`, an unmarked PR, a retargeted one) with four ends (nothing to do,
   `gh pr ready` refused, the merge refused, the row changes `patch.diff` during `gh pr ready`).
   In the last one nothing is merged and the bundle reads `HELD`. The old assertion that the record
   is gone after such an attempt went with it.
2. **`record_step` never writes through a link, and never ends in a traceback**
   (`unfinished.py:1157`, `_replace_entry` 1199). It writes a new file beside the old entry and moves
   it over that entry, so a link is replaced and what it leads to is not touched. If that fails, the
   line says that the step is done, why the record could not be written, and holds the record's JSON
   with the PR's URL, to be put there by hand. The exit code is 1.
   For this case `record_step` answers `UNWRITTEN` (134). `flow` and `signoff` then no longer say "NOT
   published; run `pdca publish`", which would push a second time (`flow.py` 1220, 1398 → 1428, 5278
   → 5401; `cli.py` 1702 → 1729).
   Tests: `test_where_its_own_record_cannot_be_written_the_line_holds_it` (publish, publish onto
   another PR's branch, both kinds of revert; a directory, no bundle, a link to another bundle in its
   place; with and without a leftover record). It then does what the line says, and the bundle can be
   reverted. `test_nor_is_the_record_of_another_bundle_written_through_a_link`,
   `test_so_does_one_whose_push_has_no_record`,
   `test_no_other_caller_of_publish_says_that_nothing_was_published`.
3. **`flow` names a bundle that is held as the run ends** (`flow.py` 5419 → 5546,
   `_report_held_by_now` 5565), as the last check of the run:
   `flow: issue_7 reads HELD at the end of this run (held by the record "….json" that an unfinished
   gate run left), so the run fails. Release issue_7 (["patch.diff"] changed): first make sure that
   the row …, then re-run.`
   Test: `test_one_that_is_held_as_the_run_ends_is_named_with_its_record_and_the_way_out`, for a row
   that writes at the sweep, at the Act step and after it. It checks that line, does what it says and
   runs again, which exits 0.
4. **`publish` commits and sends the texts that passed T4.** `_through_t4` (`publish.py:1604`) reads
   both files before and after the gate and returns what it passed (`Texts`, 65). The commit gets its
   message from there by stdin (376 → 422, 600 → 674), the PR its title and body (405 → 451, 491 →
   554). The flow's check beforehand hands the same `Texts` on (`publish.py` 139 → 168, `flow.py`
   5265 → 5388, 5275 → 5398).
   Tests: `test_what_stands_there_after_the_check_is_not_sent` (both texts replaced or removed after
   T4 and before the push, through `publish` and through `flow`, for drafted, existing and corrected
   texts, with and without a leftover record), `test_nor_is_it_committed_onto_the_branch_of_another_pr`.
5. **None mode does not read the brief of a held prerequisite** (`waves.py` 267 → 273). The dependent
   waits, and its line names the hold, the record and the release.
   Test: `test_nor_is_a_branch_in_its_brief_believed_where_a_merge_is_waited_for`, with a CSV batch and
   with `flow 8`, and another target or an `Onto branch` planted in the held brief.

## What else came up

- **A text that changes while T4 runs.** Then nobody can tell which text passed. T4 runs once more,
  and if a text changes again, nothing is pushed. Test:
  `test_a_text_that_changes_while_it_is_checked_is_checked_once_more`.
- **A bundle with nothing to publish when the flow checked the texts, and something when it
  publishes** (a row rewrites `patch.diff`, say). Its texts were never checked, so it is refused
  (`publish.py:285`). Test: `test_a_text_that_no_check_has_seen_is_not_sent`.
- **In stack mode, a dependent two steps away was built on what a held bundle's files said.** 9 builds
  on 8, and 8 on 7, and 7 is held only once 8 is accepted. If 8 needs no patch, and a row empties the
  `patch.diff` of 7 or gives its brief another target, 9 was built on `main` without the work of 7.
  This is your fix 5 for the default mode. I found it with an experiment, no review had named it. A
  held bundle now counts as one whose work is needed, whatever its files say. No base is built with
  it, and the line for 9 names the hold, the record and the release (`flow.py` 2271 → 2320, 2276 →
  2326, 2304 → 2356; `integrate.py` 1215 → 1216). Tests:
  `test_what_builds_on_it_through_another_one_waits_too`,
  `test_nor_is_what_depends_on_it_built_on_what_its_files_say`.
- **`flow 7 8` ended in a traceback in stack mode when bundle 7 was removed during its push.** The
  push's line was out by then, but planning the base of 8 read the brief of 7. That is so on the base
  too. The walk stops at a bundle that is gone, as at a held one (`flow.py` 2276 → 2326). Test:
  `test_so_does_one_whose_push_has_no_record`.
- **The line for a `Conflicts with` partner** said that the held bundle "pushed no branch this run",
  which can be false, and sent you to `pdca publish 7`, which refuses. It names the record and the
  release now (`flow.py` 1828 → 1862). Whether a partner waits is as before. Test:
  `test_a_run_that_stops_at_one_for_its_record_fails`.
- **Four more lines were false or did not name the record.** They are corrected. For all but the
  first, the test also does what the line says and then goes on:
  - `flow` said "publish stopped for the record" also where publish failed for another reason (T4,
    say) while a record was in its way. It says now that a record is in the way, and whether the
    branch was pushed (`_publish_said`, `flow.py:1379`). Test: the case "nor do they pass the check" in
    `test_a_run_that_stops_at_one_for_its_record_fails`.
  - For a bundle that `Stacks on` a held one, `publish` said that the parent "must publish first"
    (`publish.py` 292 → 335), and the no-PR line of `flow` said "Publish 7" (`flow.py` 3634 → 3707).
    The parent's own `publish` refuses that. Test:
    `test_so_does_what_it_says_of_one_that_stacks_on_it`.
  - In merge mode, where a prerequisite itself waits for a held bundle, the line said of the held one
    "finish its cycle", and named no record (`flow.py` 2845 → 2898). Test:
    `test_so_does_what_it_says_of_one_that_needs_it_through_another_one`.
- **After its mark, a merge attempt read the PR's branch from `publish.json` again**, which no record
  covers by then. It is read before the mark now (`merge.py` 971 → 840). Test:
  `test_nor_does_it_go_by_what_a_row_writes_over_its_mark`.
- **A base that merge mode could not write to `publish.json`** gave a traceback, after the PR had been
  moved on the host. It is one line now (`merge.py` 924 → 950). Test:
  `test_a_base_that_cannot_be_recorded_stops_the_attempt_in_one_line`.
- **A bundle that is released while the Act step runs** made the run exit 1 with no line that says
  why. What it reads at the end counts now (`flow.py:5565`). Test:
  `test_one_that_was_released_by_then_does_not_fail_it`.
- **The hint `gh pr edit … --body-file <the bundle's file>`** in none mode says so if that file no
  longer holds the text that passed (`publish.py` 509 → 574). Test:
  `test_a_body_to_send_by_hand_is_named_as_another_one_where_it_is`.

## Decisions worth a look at sign-off

- **A T4 command that rewrites a text every time it runs is refused now.** One that corrects a text
  and leaves a correct one alone still passes in one `publish`, at the cost of a second run. It is in
  the upgrade notes (`docs/10-upgrading-an-instance.md`).
- **A text that a row has replaced stays in the bundle as it is.** The driver sends the text that
  passed, but does not restore the file, as the change can be the operator's own edit. Only where it
  corrects the tracker link in the body does it write that file, as before.
- **A merge that is done stops no wave, even if the bundle is held by then.** The run still exits 1
  at its end and names the bundle.
- **`publish.publish` can return 2** (`UNWRITTEN`), inside the driver only. The command exits 1.

Unchanged from iteration 2:
- `flow 8`, where 8 depends on a held 7 that was not named, exits 2 in stack mode, as for every
  unresolved prerequisite today. The line names the record and how to release 7.
- `held_base_refusal` takes `cfg`, since outside a run nothing else tells which root to look under.
- `host-ci.json` does not settle the record. It is no evidence (`state.EVIDENCE_OWNERS`), and a
  refusal must leave the record, (e).
- After (g), the way out can be "delete the record" only: when the record also covers
  `publish.json`, which the driver has just written.

## The rule, and where it lives

One rule for every command, in `unfinished.py`:

1. **Ask at intake** (`stopped` / `stop_line`, there since #1294). Changes nothing, exit 1.
2. **Judge once more right before a host step that cannot be undone** (`may_act`, 1132). The record
   is rewritten as it is, which shows that it can go. It stays, as the step can fail. What the step
   sends was read before.
3. **Settle right before the first write** (`may_write` / `before_write`, there since #1294). What
   has to be written before such a step is only left out of the record (`only=`).
4. **After a host step that is done, write the step's own record whatever the bundle reads by now**
   (`record_step`, 1157; `step_done`, 1191, for a merge), and say that the step is done.

The record's format, place, lock and judging are untouched.

## Changes per file

| File | base → new | What |
|---|---|---|
| `publish.py` | 183 → 213 | intake, before the not-COMPLETE guard; does not settle |
| | 86 → 111, 1823 → 1948 | the record stays, without the texts that are written here |
| | 139 → 168, 238 → 274, 1515 → 1604 | T4 returns the texts that it passed |
| | 376 → 422, 468 → 526, 600 → 674, 656 → 733 | the commit takes its message from them |
| | 405 → 451, 491 → 554 | so does the PR its body, from a private copy |
| | 538 → 482, 548 → 483, 669 → 724 | `by` and `stacks_on` are read before the last judgement |
| | 467 → 523, 655 → 730 | judge once more before each push (new PR, and onto a PR's branch) |
| | 549 → 617, 674 → 751 | `publish.json` through `record_step` |
| | 292 → 335 | a bundle that `Stacks on` a held one: the record, and how to release it |
| | 1177 → 1255 | `held_base_refusal(cfg, d, branch)` also asks the disk, in a run and outside |
| | 1583 → 1696, 1613 → 1728 | `host-ci.json`: not written or removed in a held bundle |
| `revert.py` | 38 → 41 | intake |
| | 133 → 134, 167 → 172 | judge once more before the push and before the PR is closed |
| | 152 → 155, 173 → 180 | `revert.json` through `record_step`; the old `_record` (89) is gone |
| `merge.py` | 809 → 823 | intake of one attempt; the state is read first, then the hold |
| | 723 → 724, 820 → 836, 866 → 885, 923 → 946 | each write leaves out of the record what it writes |
| | 971 → 840 | where the PR's branch is, read before the mark |
| | 764 → 766, 785 → 789 | target base: own hold first; judge before the PR is retargeted |
| | 934 → 967, 1049 → 1085, 1070 → 1110 | judge before the ready-mark and before the merge; the record goes after it |
| `flow.py` | 4005 → 4093, 5705 → 5860 | `unfinished_named`, for the CLI and for `flow_ids` |
| | 1220, 1398 → 1428, 5278 → 5401 | a publish that stopped for a record, or has none of its push, is not told "run `pdca publish`" |
| | 1825 → 1854, 1828 → 1862, 2892 → 2957, 3751 → 3823 | the "not ready", partner, wave boundary and "left un-terminal" lines name the record |
| | 2845 → 2898, 3634 → 3707 | so do merge mode's way out and the no-PR line, for a bundle that needs a held one |
| | 5310 → 5434, 5332 → 5456 | the fold and the merge boundary say why they left one out (`_no_branch`, 2947) |
| | 2271 → 2320, 2276 → 2326, 2304 → 2356 | base planning goes by no file of a held bundle, and reads no brief of one that is gone |
| | 4098 → 4201, 4727 → 4841 | a split's held child: not adopted, with the line; named as in flight at the end |
| | 4665 → 4774 | the end-of-run list of split children does not go by a held parent's files |
| | 5265 → 5388, 5275 → 5398 | the texts that passed go along to `publish` |
| | 5405 → 5531 | no "on no PR" line for a bundle that publish stopped at |
| | 5419 → 5546 | the look at the end of the run |
| `integrate.py` | 1215 → 1216 | no base is built with a held member, whatever its files say |
| `waves.py` | 150 → 152, 531 → 540 | an unmet prerequisite that is held: its record, and how to release it |
| | 267 → 273 | none mode reads no brief of a held prerequisite |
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
| `hold.py`, `state.py` | 586 → 591, 609; 35 | `unheld` answers from the disk too, `scheduled` stays the run's own; a comment |

Docs: `05-check.md` has the rule in one place ("What commands do with a held bundle"); 07, 08, 10,
11, ADR-0026, architecture 04, 06, 08, 09, 10 and `template/PCDA/quality-cycle/` 03, 08 follow the
brief's list. New in this round: 05, 08, 10, 11, ADR-0026 and architecture 06. In ADR-0026, "Once
#1295 is built, the same goes for a Do" lost its first half, as #1295 is in this tree. What stays open
is stated in the docs: #1289, a write into another bundle, a row that edits the record, who approved a
tick or a decision.

## Ruled out

- **Run T4 on a private copy of the bundle**, so that nothing can change it meanwhile (one run, about
  10 lines instead of the loop's 15). A T4 command may write its report into the bundle, and may go by
  the bundle's place: this instance's own host CI row calls `$PDCA_BUNDLE/../../engine/scripts/…`. On a
  copy, the report is lost and that path is wrong.
- **Read the texts only once T4 is over** (3 lines less). The gate can run for minutes, and a text
  replaced after the gate has read it would be sent.
- **Refuse as soon as a text changed during T4** (2 lines less, no second run). A T4 command that
  corrects texts itself would fail the first `publish` every time.
- **Return 1 for a push that has no record, too** (no constant, about 6 lines less in the callers).
  Then `flow` cannot tell it from a publish that stopped before the push, and prints "NOT published;
  run `pdca publish`". An exception instead needs a handler in all four callers.
- **Open `publish.json` without following links and write into it** (about 4 lines less). A link is
  then an error, and the push has no record at all. You asked to replace the entry.
- **Compute all results of the run again after Act** instead of a look at its end (1 line instead of
  20). The exit code would be right, but no line would say why, which is what you asked for.
- **Settle at intake, once per command**, or **let the record go at merge mode's first write**. Both
  break (e): the record is gone while the row still runs.
- **Send the PR body on stdin or as an argument** instead of from a private copy (about 5 lines less).
  The fake host of an existing test tells bundles apart by the path after `--body-file`
  (`template/tests/test_merge_resume_stranded_prereq.py:186`), and (h) forbids changing it.

## Known limits

- **What the driver has written itself is left out of the record, so a later change to it is not
  seen.** For the texts this no longer matters, as only what passed T4 is sent. In merge mode it is
  `publish.json`: after an attempt that marked the PR and failed, a row can change that file, and the
  next attempt goes by it. To see it, the record would have to take in what the driver wrote, about 20
  lines in `unfinished.py`. That changes how a record is judged, which is out of scope. A possible
  follow-up issue.
- A bundle that was swapped for a link to another one during the step is noticed only while a leftover
  record stands. Without one, the step's record goes to where the link leads. That is a write after
  the driver's last comparison, so #1289.
- A driver that is killed while it writes a step's record can leave a `.writing-…` file in the bundle.
- A finished bundle that was named to `flow` is looked at when the run starts, not again at its end:
  the run does nothing with it, and does not fail for it.
- A T4 command that writes evidence files into the bundle (the shipped one does not) holds the
  bundle while a leftover record stands. The driver writes nothing there then.
- A `gh` that cannot read the driver's temporary directory fails to open the PR. That comes out like
  any failed `gh pr create`: the pushed branch is recorded, exit 1.
- `pdca waves 8` names the record that holds the prerequisite, but prints no way out. It prints none
  for any other cause either.
- `publish._others_build_on` still reads the briefs of held bundles. It only decides whether to print
  a warning about squash merges, and it is not among the brief's scans.
- If ids filed by `split --accept` cannot be used, as a leftover record at one of them does not go,
  the operator resumes with `--ids` (accepted as is at sign-off).

## Evidence

All runs are of the final patch, with the project's own runners.

| Check | Result |
|---|---|
| `run-verify.sh`, with the change | 64 tests, all pass (95 s) |
| `run-verify.sh`, production change reverted | 237 assertions fail, in 58 of the 64 tests; no errors |
| The same tests on the code of iteration 2 | 103 assertions fail, in 24 tests, at least one for each of the five fixes; no errors |
| 51 guards of the change taken out or weakened, one at a time | at least one test notices every one |
| `run-suite.sh`, driver suite | 4722 tests; 2 do not pass, both because of the sandbox (below) |
| `run-suite.sh`, root suite with the rendered instance | the same 2, and 1 more for the same reason |
| `run-docs-check.sh`, host CI rows, `run-prod-path.py` | pass |
| Commit hooks: gitleaks as the hook runs it, on all 30 files | no findings (8.21.2 here, the hook pins 8.30.1); the target has no formatter |

The three that do not pass here have nothing to do with the change:
- `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: the sandbox I run in forbids `AF_UNIX`
  sockets (`PermissionError`). Fails on the unchanged base too.
- `test_real_installed_copy_nests`: the installed `bwrap` copy is not trusted from inside the sandbox.
  Fails on the unchanged base too.
- `test_no_pdca_toml_is_clean_error_not_traceback`, in the rendered instance only: `/tmp` cannot be
  written here, and the render test does not hand on `TMPDIR`. So temporary directories are made in the
  rendered instance, where a `pdca.toml` is found. I reproduced that on the unchanged base, and it passes
  there with `TMPDIR` set.

Please let Check's own run, outside this sandbox, confirm these three.

**(a) Genuine red? Yes.** The runner reverted the production change and ran the tests again: 58 of 64 go
red, all on assertions. The other six are green without the change too, on purpose. They check what has
to stay as it is:
- `test_the_same_commands_act_on_it_once_the_record_is_deleted`: the control for (a). Each command does
  act on the bundle when nothing holds it.
- `test_no_command_removes_or_rewrites_the_record_of_a_live_run`: (j).
- `test_a_batch_goes_on_without_it_and_its_partners_are_driven`: (b), for a bundle that was not named.
- `test_the_schedule_of_a_run_is_the_run_s_own`: `hold.scheduled` answers for the run alone.
- `test_one_that_the_run_holds_too_is_named_once_for_the_run_s_own_cause`: a hold of the run itself.
- `test_nor_does_a_record_fail_a_run_whose_publish_did_not_stop_at_it`: such a run still exits as before.

**(b) Production path? Yes.** Each command is the real one, `python -m pdca_harness.cli` in a process of
its own, or a merge attempt through `merge.merge_wave`. Some tests need something to happen at one moment
of a run. For those, a few lines wrap a production function, do that thing, and then call the function
itself. The scans and base guards of (d), one plan of a base (`flow._base_plans`) and one `flow.flow_ids`
are called directly. Two things are scripts of the test: `gh`, which notes each command and answers for the
host, as no test may open a PR, and in some tests a `git` that first does something and then calls the real
one. The repository and its origin are real.

**(c) Fixture includes the fault? Yes, with one point to know.** Every record comes from a real gate run
whose driver is killed with SIGKILL while a row still runs. Where a test is about a record that cannot be
read or removed, it then damages or blocks that one. In the tests for (e) and for fix 1 the row itself goes
on and writes, for example during `gh pr ready`.

The point: where the moment has to be exact, the write is not the row's but that of the test's `git` or
`gh` script. For fix 4 that is at the first git command after T4. In the tests about a push, a merge, a
closed PR or a filed issue, it is as that command runs. The driver cannot tell such a write from a row's,
but it is a stand-in for one.

(h) holds: the patch touches no existing test file. No dependency was needed beyond the brief's "none".

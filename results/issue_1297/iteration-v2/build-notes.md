# Build notes: issue 1297, every command respects an unfinished beat (iteration 2)

Base: `2aaa156` (`main` plus the slices #1294, #1295, #1296 as integrated here). All `path:line`
are in `template/src/pdca_harness/`. "a → b" is the line on the base (for an insertion, the line
before it) and the line after the patch. One number alone is a line after the patch. Tests are in
`template/tests/test_unfinished_commands.py`.

The design and the slice are those of iteration 1, as the sign-off asked. This is that patch plus
the five fixes, and a few small things that testing them brought up.

## The five fixes

1. **`publish` keeps the record until its push is done.** `_ensure_texts` (`publish.py` 86 → 90)
   and `_normalize_tracker_refs` (1823 → 1884) removed it when they wrote the texts. They now settle
   with `only=`: the record stays, and only those texts are left out of it. It goes in
   `record_step` (549 → 584), after the push.
   Tests: `test_so_does_a_publish_that_first_had_to_write_its_texts` (no texts and `LINKED`, each
   with a failing push, a failing check of the host and `--dry-run`; the row then writes, and the
   bundle reads `HELD`) and `test_what_is_planted_while_the_texts_are_drafted_is_not_pushed`.
   **One tuple differs from your wording, see the next section.**
2. **The PR gets the body that was judged.** `publish` reads it (448) before the last judgement
   (495) and sends it from a private temporary copy (521), no longer from the bundle's file (491 on
   the base). The finished push is recorded all the same (584).
   Test: `test_a_body_that_changes_during_the_push_is_not_sent`, for a body that was there, one that
   was corrected and one that was drafted. In the first case the record is of the body, so the
   bundle is held and the command exits 1. In the other two the driver wrote it, the record leaves
   it out, and the command exits 0. The PR has the judged body in all three.
3. **`cleanup` with no ids does not fail for a hold that appears after planning.** The bundle is
   asked again before every action (`cleanup.py` 667 → 688), right before an issue is closed
   (220 → 229) and right before `notes.json` is written or set aside (153 → 158, 243 → 254). Held by
   then, it prints its line and is left out (694). The exit code is 1 only if ids were named (708),
   or for something else: a close that `gh` refuses, a record that holds nothing but cannot be
   removed.
   Test: `test_nor_does_it_fail_for_one_that_is_held_since_its_row_was_planned`, nine cases over all
   four actions of `cleanup`.
4. **The advice for another bundle that is held is complete in the line.** The old one pointed to
   `pdca run` or `pdca publish`, which do not find an archived bundle by its id. Now:
   `Release completed/issue_7 (["build-notes.md"] changed; ["tracker-comment.md"] appeared): first
   make sure that the row the driver had started has ended, …; then put each entry named here right
   by hand (take out what appeared, restore what changed or went), or delete "….json" to accept the
   bundle as it now stands.`
   It comes from `unfinished.told` (967) and `told_of_all` (976), in the base guards (`publish.py`
   1177 → 1216), both dependency checks (`waves.py` 149 → 152, 531 → 536) and the "not ready" line
   (`flow.py` 1824 → 1850).
   Test: `test_what_it_says_releases_that_one` reads the line, does what it says and nothing else,
   and runs the same command again, which then works. It does so for `publish` in merge and none
   mode, `flow 8` in stack and none mode and `flow --from-csv`, each with an archived and an active
   bundle: one is released by putting its files right, the other by deleting the record. Three more
   tests: an archive that cannot be listed, records that cannot be read, and an active bundle with
   the id of the archived one.
5. **`flow` and `waves` ask once.** `flow` calls `in_the_way` only if publish did not complete
   (`flow.py` 1220, 1398 → 1422, 5278 → 5352, all through or beside `_stopped_for_record`, 1379).
   `pdca waves` judges each named id once (`cli.py` 1161 → 1180); after that it reads only what the
   files say (1170 → 1190).
   Tests: `test_nor_does_a_record_fail_a_run_whose_publish_did_not_stop_at_it`, and
   `test_status_and_waves_show_it_and_read_nothing_of_it`, which counts the looks.

## One deviation from your wording: please look at it

`_normalize_tracker_refs` settles with `only=(PR_BODY,)`, not `(COMMIT_MSG, PR_BODY)`. It writes the
body only. With both names left out, a commit message that the old row writes after that would be
committed and pushed, and nothing would notice. `_ensure_texts` has both names, as you asked,
because the publisher writes both.

If you want both in both places, change the tuple at `publish.py:1884`. Only
`test_nor_is_a_commit_message_that_is_planted_once_the_body_was_corrected` then fails (tried).

## What else came up while testing the five

- **A push could go unrecorded**, against (g). `publish` read `SUMMARY.md` and the brief for `by`
  and `stacks_on` after the push (538, 548, 669 on the base). A `SUMMARY.md` that was no text any
  more by then gave a traceback and no `publish.json`. Both are read before the push now (454, 455,
  685). Test: `test_nor_does_a_push_go_unrecorded_for_what_the_record_of_it_says`.
- **A body that is gone before it is read** gave a traceback with my first version of fix 2. It is
  one line now, the bundle's own where the record is of that text (447-453). Test:
  `test_a_body_that_is_gone_before_it_is_read_stops_a_publish_in_one_line`.
- **Merge mode's line at a wave boundary** took its advice from the held bundle's files
  (`flow._unpushed_way_out`, 2892 → 2921). It says to release the bundle first (2929). Test: the
  merge mode case of `test_a_run_that_stops_at_one_for_its_record_fails`.
- **An archive that cannot be listed** was reported as if the records were unreadable. The advice
  now names what the error names (`unfinished.py`: `_untold` 646, `Held.shut` 192, `ways_out` 1308).

## The rule, and where it lives

One rule for every command, in `unfinished.py`:

1. **Ask at intake** (`stopped` / `stop_line`, there since #1294). Changes nothing, exit 1.
2. **Judge once more right before a host step that cannot be undone** (`may_act`, 1127). The record
   is rewritten as it is, which shows that it can go. It stays, as the step can fail. What the step
   sends was read before.
3. **Settle right before the first write** (`may_write` / `before_write`, there since #1294). What
   has to be written before such a step is only left out of the record (`only=`).
4. **After a host step that is done, write the step's own record whatever the bundle reads by now**
   (`record_step`, 1142), and say that the step is done and that this file is the driver's.

`settle_all` is split into judging (`_settle_all`, 964 → 1047) and wording, because (g) needs the
reasons and not the finished sentence, which says "goes no further". Its output is unchanged. The
record's format, place, lock and judging are untouched.

## Changes per file

| File | base → new | What |
|---|---|---|
| `publish.py` | 183 → 192 | intake, before the not-COMPLETE guard; does not settle |
| | 86 → 90, 1823 → 1884 | the record stays, without the texts that are written here |
| | 430 → 447-455 | body, `by` and `stacks_on` are read before the last judgement |
| | 466 → 495, 654 → 691 | judge once more before each push (new PR, and onto a PR's branch) |
| | 491 → 521 | the PR body goes from a private copy |
| | 549 → 584, 674 → 712 | `publish.json` through `record_step`; exit 1 if held by then |
| | 1177 → 1216 | `held_base_refusal(cfg, d, branch)` also asks the disk, in a run and outside |
| | 1583 → 1636, 1612 → 1668 | `host-ci.json`: not written or removed in a held bundle |
| `revert.py` | 37 → 41 | intake |
| | 132 → 134, 166 → 172 | judge once more before the push and before the PR is closed |
| | 152 → 155, 173 → 180 | `revert.json` through `record_step`; the old `_record` (89) is gone |
| `merge.py` | 808 → 822 | intake of one attempt; the state is read first, then the hold |
| | 722 → 724, 819 → 835, 865 → 883, 921 → 944 | each write settles for itself |
| | 763 → 766, 784 → 789 | target base: own hold first; judge before the PR is retargeted |
| | 933 → 957, 1048 → 1076 | judge before the ready-mark and before the merge |
| `cleanup.py` | 443 → 456 | a held bundle's row: nothing asked, planned, closed or written |
| | 153 → 158, 220 → 229, 243 → 254, 667 → 688 | asked again before each action, and before its write or close |
| | 676 → 708 | a named held one makes it exit 1 |
| `split.py` | 894 → 899, 940 → 950, 1288 → 1307 | accept: intake; settle parent and children together, all or none; judge before the first issue is filed |
| `leaves.py` | 3186 → 3188 | `do_split` settles before its first write |
| | 1784, 7947 → 7950 | comments of the root scans (behaviour comes through `hold.unheld`) |
| `revalidate.py`, `cli.py` | 86 → 89; 1459 → 1480, 1466 → 1490 | settle before the stamp; intake, and the line |
| `manual_test.py` | 40 → 42 | intake of `try` |
| `record.py` | 56 → 57 | the "excluded" line names the record |
| `waves.py` | 149 → 152, 531 → 536 | an unmet prerequisite that is held: its record, and how to release it |
| `cli.py` | 553 → 555 | `init-issue` settles what stood there before, or makes nothing |
| | 674 → 680 | `flow <ids>`: a named held bundle stops the run before the first write |
| | 934 → 945 | `split`, both halves |
| | 1161 → 1180, 1184 → 1204 | `waves`: a named one exits 1, a scan leaves it out |
| `flow.py` | 4004 → 4050, 5704 → 5790 | `unfinished_named`, for the CLI and for `flow_ids` |
| | 1220, 1398 → 1422, 5278 → 5352 | a publish that stopped for a record is not told "run `pdca publish`" |
| | 1824 → 1850, 2898 → 2929, 3746 → 3780 | "not ready", wave boundary and "left un-terminal" lines name the record |
| | 3859 → 3896, 4099 → 4158, 4727 → 4793 | a split's held child: not adopted, with the line; named as in flight at the end |
| | 5332 → 5407, 5405 → 5482 | the fold says why it left one out; a run that stopped at one for its record exits 1 |
| `hold.py` | 586, 601 → 600 | `unheld` answers from the disk too; `scheduled` stays the run's own |
| `state.py` | 35 | comment on `HELD` |

Source: +614 −163 lines in 15 modules. Docs: 13 pages. `05-check.md` has the rule in one place
("What commands do with a held bundle"); 07, 08, 10, 11, ADR-0026, architecture 04, 06, 08, 09, 10
and `template/PCDA/quality-cycle/` 03, 08 follow the brief's list. What stays open is stated there:
#1289, a write into another bundle, a row that edits the record, who approved a tick or a decision.

## Decisions worth a look at sign-off

- **`flow 8` when 8 depends on a held 7 that was not named.** In stack mode this refuses to start
  (exit 2, `DependencyGraphError`), as for every unresolved prerequisite today. The line now names
  the record and how to release 7. I did not change the exit code: that rule is older than this
  issue.
- **`held_base_refusal` takes `cfg` now.** Outside a run nothing else tells which root to look
  under. Both callers are in `publish.py`; no existing test names the function.
- **The base guards go by the records and by the bundles** (`unfinished.under`, 1002). By the
  bundles alone the guard failed open where `completed/` cannot be listed. By the records alone it
  misses a root that is itself named `completed`, whose records are one level up.
- **`host-ci.json` does not settle the record.** It is no evidence (`state.EVIDENCE_OWNERS`), so the
  record is not of it, and a refusal must leave the record, (e).
- **`cleanup`'s line for a bundle that was held when its row was planned is on stdout**, as the text
  of that row in the report. For one held since, it is on stderr.
- **After (g), the way out can be "delete the record" only.** When the record also covers
  `publish.json`, putting files right cannot release the bundle, as the driver has just written it.
  The line says so.

## Ruled out

- **Send the PR body on stdin (`--body-file -`) or as an argument (`--body`)** instead of from a
  private copy. About 5 lines less, and `record.py`, `revert.py` and `split.py` pass short texts
  that way. But the fake host of an existing test tells which bundle it is asked for by the path
  after `--body-file` (`template/tests/test_merge_resume_stranded_prereq.py:186`), and I did not
  want to change an existing test for this, (h). So the copy keeps that path's shape
  (`<temp>/issue_7/pr-description.md`). As an argument, a long body would also run into the limit on
  a command line on Windows.
- **Compare the bundle's file once more, then send its path.** 2 lines instead of 5. The row can
  still write between that look and the read by `gh`.
- **Do not open the PR if the body changed.** Then a pushed branch has no PR although nothing on the
  host is wrong.
- **Settle at intake, once per command** (about 10 calls instead of the 24 for steps 2 to 4). It
  breaks (e): a `publish` that the host refuses would have taken the record away while the row still
  runs. Fix 1 is about two places where iteration 1 did just that.
- **Refuse (g) with the ordinary line and do not write the step's record.** Saves `record_step` and
  `_after_step` (about 50 lines). Then a pushed branch or a closed PR is recorded nowhere, and the
  line claims that the command "goes no further".
- **Make `hold.holding()` answer from the disk**, so that `held_base_refusal` needs no change (about
  15 lines less). The end-of-run sweep and the Act check use it too, and the brief keeps it the
  run's own.
- **An attribute on `Unsettled` that says why a bundle is held**, for `cleanup` (fix 3). For that
  `before_write` had to go around `settle`, and four existing tests that stand in for `settle` then
  failed. `cleanup` asks `found` instead, one line.
- **A guard in each CLI function only.** `flow`'s merge mode, `flow_ids` and the split's walk do not
  pass there.

## Known limits

- **A text that is left out of the record is no longer watched.** If the old row changes a drafted
  text between the T4 gate and the read of the body, or a drafted commit message before the commit,
  that is sent. Taking the texts back into the record once they are drafted would close it: about 20
  lines in `unfinished.py` plus tests. It changes how a record is judged, which the brief puts out
  of scope. A possible follow-up issue.
- **Merge mode removes the record at its first mark** in `publish.json`, before the merge. That is
  the brief's case for merge mode. If the merge then fails, what the old row writes after that is no
  longer noticed.
- A T4 command of an instance that itself writes evidence files into the bundle (the shipped one
  does not) holds the bundle, while a leftover record stands. The driver writes nothing there then.
- The hint for an open PR in none mode (`gh pr edit … --body-file <the bundle's file>`) is run by
  the operator later. It sends what the file holds then.
- A `gh` that cannot read the driver's temporary directory fails to open the PR. That comes out like
  any failed `gh pr create`: the pushed branch is recorded, exit 1.
- `publish` of a bundle that `Stacks on` a held one says that the parent "must publish first"
  (`publish.py:304`), not that it is held. The parent's own `pdca publish` then says it. Such a
  parent is always an active one.
- `pdca waves 8` names the record that holds the prerequisite, but prints no way out. It prints none
  for any other cause either.
- `publish._others_build_on` still reads the briefs of held bundles. It only decides whether to
  print a warning about squash merges, and it is not among the brief's scans.
- If ids filed by `split --accept` cannot be used, as a leftover record at one of them does not go,
  the operator resumes with `--ids` (accepted as is at sign-off).

## Evidence

**(a) Genuine red? Yes.** The project's C4 runner (`engine/scripts/run-verify.sh`) reverts the
production change and runs the new file: 44 tests, 137 failures (subtests counted), no errors. With
the change: 44 tests, OK, 61 s. 38 of the 44 fail without the change. Six stay green on purpose:
- `the_same_commands_act_on_it_once_the_record_is_deleted`: the control. The same commands do act,
  so the refusals are not vacuous.
- `no_command_removes_or_rewrites_the_record_of_a_live_run`: leg (j).
- `a_batch_goes_on_without_it_and_its_partners_are_driven`: the CSV part of (b), given by #1294.
- `nor_does_a_record_fail_a_run_whose_publish_did_not_stop_at_it`: fix 5. It fails on iteration 1.
- `one_that_the_run_holds_too_is_named_once_for_the_run_s_own_cause` and
  `the_schedule_of_a_run_is_the_run_s_own`: what must not change.

Each of the five fixes is bound on its own too. I ran the same test file on the production code of
iteration 1: 37 failures and no errors, in 14 tests. They are the ones named or described above for
the fixes and for what else came up. The other 30 pass there. I also took out 23 guards of this
iteration one at a time. 22 made a test fail at once. "`waves` judges a named id twice" did not, so
that test now counts the looks, and fails for it. (Iteration 1 had 42 such checks of its own. I did
not repeat them.)

**(b) Production path? Yes.** Every leg runs `python -m pdca_harness.cli` (or a merge attempt
through `merge.merge_wave`) in a new process, on a real git repository with a real `origin`. The
base guards and root scans are called directly, in a run and outside one. Three snippets wrap
production code without replacing it: `GATES` calls `gates.run_gates` on a path, as an archived
bundle has no drive claim; `KILLED_MEANWHILE` has a second gate run killed when the command comes to
a chosen function, which then runs as it is; `SEEN_ONCE` notes each look at a record and removes a
record right after the first. The host is a script (`gh`), as the brief says. Where something has to
happen at a git step, a wrapper on the PATH does it and then runs the real `git`, or fails in its
place, as for a push that the host refuses.

**(c) Fixture includes the fault? Yes.** The driver process gets a real SIGKILL in an open window,
before or after its row planted the accept. The row then goes on by itself and writes. No record is
written by hand. The fixture is imported from `test_unfinished_gate_run.py`.

**Full suites** (`engine/scripts/run-suite.sh`): red in my session, for causes in my sandbox and not
in the patch. Check's T3 row runs them without it. I ran them on a clean checkout of the base with
`patch.diff` applied. My sandbox puts unreadable placeholder files into the worktree, and the tests
that render the template copy those too.
- Driver suite: 4702 tests, 1 error, 1 failure, 23 skipped.
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either` ends in `PermissionError`, as the
  sandbox forbids the socket it opens. `test_real_installed_copy_nests` does not trust the installed
  `bwrap` copy, which belongs to `nobody` as seen from inside the sandbox.
- Root suite: 62 tests, 1 failure. The update check and both renders work. After its render,
  `test_render_then_slice` runs the suite of the rendered project: 4702 tests, with the same two and
  `test_no_pdca_toml_is_clean_error_not_traceback`. That one passes in the driver suite. The render
  test does not hand on `TMPDIR`, and the sandbox has no writable `/tmp`, so the directory that the
  test wants outside any project is made inside the rendered one.

**Docs** (`engine/scripts/run-docs-check.sh`): lint clean, site render and link audit clean.
**Host CI parity** (`engine/scripts/run-host-ci.sh`): lint clean, site render and link audit clean.
**Commit hooks**: the target has no formatter, only a secret guard. `gitleaks` over `patch.diff` and
over each changed file: no leaks. `git diff --check`: clean.

No existing assertion was changed, and no existing test file was touched (h). No external dependency
beyond the brief's.

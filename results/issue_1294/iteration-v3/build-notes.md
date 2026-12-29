# Build notes — issue 1294, an unfinished gate run holds the bundle (third attempt)

Base: `main` @ `02a45db`. Every `path:line` is a line of that base, unless it says "new".

This is the second attempt's patch, with its design and slice kept, plus the four points of the
carry-forward. On top of it: +223/-98 lines in source files, all but about 40 of them in
`template/src/pdca_harness/unfinished.py` (new). All 71 tests are kept; 16 of them now check more, and 41
are new.

## The four points

I ran the final tests on the second attempt's source: 30 failures, counting subtests, in 17 tests, all on
assertions.

**1. A hold could be lost when a row swapped `tests/` for a link.** The record now also notes what on the
way to each watched path is no real directory (`unfinished.py:192` new). A path counts as changed when
something else stands there now, whatever it reads through it (`:207` new). That goes for every directory
above the path, for a link that leads elsewhere than before, and for a file in a directory's place. The line
says `["tests/test_x.py"] changed with "tests", which is a link to "…" now`.
- A change of mode alone does not hold. Nor does a `tests/` that was the same link before the run.
- Tests, killed: `test_so_is_one_whose_test_directory_it_swapped_for_a_link`,
  `test_so_is_one_that_got_something_else_where_a_test_directory_can_be_made`. Refused:
  `test_a_test_directory_that_a_row_swapped_for_a_link`. No hold:
  `test_nor_does_one_that_only_changed_the_mode_of_a_test_directory`,
  `test_nor_does_one_whose_test_directory_was_a_link_all_along`.

**2. A refused batch deleted records.** `settle_all` (`:678` new) first takes the locks of every record,
which shows most that cannot go, and only then removes the first. Some failures show only on the removal
itself (an immutable file), or a row writes in between, or you press Ctrl-C: then those already removed are
written again. One line names every record in the way. The CSV batch (`flow.py:5350`) and `--from-briefs`
(`cli.py:668-676`) both use it.
- Tests: `test_nor_does_a_command_for_several_bundles_remove_one_it_then_stops_beside` (only the second
  fails, both fail, and the second fails only as it is removed, for both commands),
  `test_nor_one_of_the_two_that_a_link_to_a_bundle_answers_for`,
  `test_nor_does_a_command_that_is_interrupted_on_the_way`,
  `test_one_that_cannot_be_written_again_there_is_said_to_be_gone`.

**3. Rewrites and removals take turns.** Whoever removes or rewrites a leftover record holds an exclusive
lock on a second file, `.settling`, until it is done (`_claim`, `:446` new). No reader asks for that one, and
the `.lock` file is still only locked shared, so a reader never takes such a command for a live run. A
command waits up to five seconds for its turn, then stops with "another command is settling it".
- Tests: `test_a_record_that_an_accept_would_remove_is_not_written_back_by_a_gate_run` (your case),
  `test_nor_is_one_written_back_over_what_a_command_did_that_found_it_gone`,
  `test_such_a_command_waits_a_while_for_the_other_one`,
  `test_two_commands_at_the_same_two_records_do_not_wait_for_each_other`,
  `test_no_window_opens_beside_it_while_it_judges_them_where_flock_is_emulated`.

**4. Tests and wording.**
- `sources.py:194`: `test_nor_does_what_a_flow_sets_aside_when_the_tracker_opens_the_issue_again`.
- `flow.py:685`: `test_a_flow_leaves_the_re_plan_parked_in_it_alone`.
- The lock is shared: `test_nor_is_a_command_that_is_about_to_remove_or_replace_the_record`.
- These three cover code the second attempt had, so they pass there. Each fails once I break that code.
- "another live run has a window open" is now said only when one has. Otherwise: "another command is just
  comparing the bundle with it". Test:
  `test_nor_is_one_called_a_live_run_that_keeps_a_window_from_opening`.
- The module docstring says that nothing warns you before you revise a `brief.md`.
- Docs 05 and ADR-0026 name `pdca split` and `pdca init-issue` as not covered yet (#1297), with what happens.
  I checked both on the real CLI. Neither command is changed.

## Found on the way

- **One record was reported up to three times.** With auto-iterate on, `flow` named a record it could not
  remove in every pass. Now once (`flow.py:931`). Test: a new case in
  `test_a_leftover_record_that_cannot_be_removed_stops_the_command`.
- **Untested code.** I broke each hunk of the whole patch in turn. At first 57 of 155 such defects passed
  unnoticed, most because a traceback also exits 1. Now all 155 are caught. That is where most of the new tests
  come from. Four pieces that turned out to do nothing are gone.

## What you may notice

- `pdca gates` now also refuses a row that moves `tests/` away and leaves a link to it. The driver's own
  survey sees no change there, but the record does. The test file then lies outside the bundle.
- A link or a file put where `tests/` could be made holds the bundle even if there is no test file. A new,
  real directory does not.
- A record the driver cannot read, of a bundle that is gone, is no longer removed silently but named, as it
  could not be put back.

## Decisions worth a look

- **Five seconds** is my choice (`unfinished.py:94` new). The command says nothing while it waits.
- **A batch that is SIGKILLed between two removals** has lost the first record. That one held nothing when it
  went. Closing this would need a journal.
- **A command that goes on without the bundles it cannot settle** (a sign-off session for several bundles, a
  Plan session for given ids) still removes the records of the others, since it does write to those.
- From the second attempt, unchanged: a held line always mentions your own edit when entries differ; a CSV batch
  removes the records well before its gates run; a bundle name over 100 characters is not recognised by the CSV
  batch; `flow` exits 1 when a record that holds nothing cannot go; `flow._warn_abandoned` still tells a held
  bundle to "resume with `pdca flow <id>`"; docs 09 does not list the new directory.

## Ruled out

- **An exclusive lock on `.lock` itself for point 3.** 1 line instead of about 10, but a reader that meets it
  takes the command for a live run, and reads a held bundle as its files say.
- **Telling the record that the run could not put everything back, for point 1.** 1 line, but it covers only the
  refused run, and a later process compares again and finds nothing.
- **Holding on any link on the way, without noting it before.** About 3 lines less, but a bundle whose `tests/`
  was a link from the start would be refused at every gate run.
- **Asking the host first whether a file can be removed, instead of writing records again.** I had it, 3 lines
  (`os.access`). An immutable file or a sticky directory shows only when it is tried, so it changed nothing.
- **One turn for the whole directory instead of one per record.** It saves the second file per bundle, but one
  stopped command would then keep every bundle under the root from being settled.
- From the earlier attempts: removing the record when C6 refuses (breaks (h)); taking a changed `SUMMARY.md` or
  `brief.md` for yours (breaks (a)); settling once at each command's intake (breaks (h)); a pid as proof of life.

## What the whole change does, and where

Just before the first gate row starts, the driver writes one small file beside the bundle
(`<bundle root>/.unfinished-beats/<bundle>-<digest>.json`): the kind and a content digest of each entry its own
comparison covers. When that comparison is over and clean, the file goes. If the driver dies first, or cannot
undo a change, it stays, and `state.state` gives `HELD` in every later process while something differs.

- **The record**: `unfinished.py` (new, 889 lines).
- **The window**, in `gates.py`: `:1183`, `:1190`, `:1221`, `:1238` open it as the last step before the rows;
  `:1255`, `:1258`, `:1262`, `:1268`, `:1278`, `:1294`, `:1304`, `:1378`, `:1419`, `:1436`, `:1461` close it, or keep
  it and say why. `:239-241`, `:268` (`run_gates`), `:321`, `:395` (`run_settled`), `:936`: a held bundle is refused
  first, and an old record stays until the new one takes its place. `:96`, `:909`: import, comment.
- **The hold**: `hold.py:44`, `:47`, `:51`, `:65`, `:77`, `:133`, `:521`, `:525`; `state.py:33`, `:516`.
- **The writers up to the accept**, each settling right before its first write and behind its refusals:
  - `driver.py:20`, `:39`, `:71`, `:85`, `:132`, `:138`, `:145`, `:240`, `:243`, `:249`; `:202-203`, `:211`, `:217`:
    the one line of `pdca run`;
  - `leaves.py:74`, `:1862`, `:2660-2661`, `:2670`, `:3089`, `:3353`; `signoff.py:14`, `:361`, `:395`, `:447`, `:518`;
    `autoiterate.py:72`, `:480`, `:484`; `sources.py:42`, `:194`;
  - `flow.py:35`, `:132`, `:148`, `:271`, `:309`, `:596`, `:685`, `:851`, `:931`, `:935`, `:1049`, `:3814`, `:3838`,
    `:4430-4431`, `:4981`, `:5344`, `:5350`, `:5383`, `:5386`, `:5521`, `:5523`; and `:4296`, `:4332-4333`, `:4379`,
    `:4392`, `:4764`, `:5037`, `:5228`, `:5235` carry a bundle whose record will not go into the run's report.
- **What the commands print and exit with**: `cli.py:24`, `:43`, `:477`, `:561`, `:576`, `:668`, `:676`, `:757`,
  `:831-832`, `:1104`, `:1605`, `:1615`, `:1619`, `:1632`, `:1652`. `drive_claim.py:272`, `:275`: docstring only.
- **Render and docs**: `template/.gitignore.jinja:50`; `docs/05-check.md:653`, `:656`, `:664`, `:1660`;
  `docs/08-command-reference.md:76`, `:81`, `:122`, `:157`, `:221`, `:294`; `docs/10-upgrading-an-instance.md:121`;
  `docs/11-troubleshooting.md:51`, `:58`; ADR-0025 `:55`; ADR-0026 (new); `docs/design/adr/README.md:81`.

## For you, before publish

#1287's "Done when" 2 (a write after the last comparison) moves to #1289. **Note that on #1287 before
publishing.** ADR-0025's sentence is edited, as that ADR is still Proposed. ADR-0003 is not touched.

No external dependency beyond the brief's "none".

## Refuting my own test

**(a) Red with the fix reverted? Yes.** `engine/scripts/run-verify.sh`: C4 PASS. With the production hunks
reverted, 111 of the 112 tests fail, all on assertions, and the module loads. The one that passes checks that
an ordinary gate run is not refused. With the fix all 112 pass, none skipped. For this attempt's points I also
ran them on the second attempt's source, as said above.

**(b) Production path? Yes.** The driver is `python -m pdca_harness.cli` over a real `pdca.toml`, a local git
target and `sh` scripts as rows, planner, builder, sizer and sign-off session. Small child programs wrap one or
two functions each, to force an order or a fault; everything around them is the shipped code. No model runs.

**(c) Fixture includes the fault? Yes.** The driver gets a real SIGKILL while its row runs, and exit status -9 is
asserted. In point 1 the row really swaps `tests/` for a link, to a copy and to the moved directory itself. In
point 2 the second record's lock really cannot be taken. Only the immutable file is an injected `EPERM`, as
marking one takes root. In point 3 the gate run is paused right before it writes the record, and a real
`signoff --accept` runs in between.

## Other checks

- **No existing test file is changed.**
- **Driver suite** (`engine/scripts/run-suite.sh`): 4509 tests, 1 failure and 1 error. The sandbox causes both: it
  refuses Unix sockets (`test_publisher_gh_finds_no_login_in_the_os_keyring_either`), and the installed `bwrap` is
  not trusted in it (`test_real_installed_copy_nests`). The second attempt's notes record both as failing without
  the patch too.
- **Template-repo suite**: in the worktree, 3 tests stop on files the sandbox puts there (`.mcp.json`), so the T3
  row is red here. In a clean local clone with the patch, 61 of 62 pass, the update tests included. The last one,
  `test_render_then_slice`, runs the driver suite in a rendered instance, and 3 of those 4509 fail: the two above,
  and `test_no_pdca_toml_is_clean_error_not_traceback`, because the sandbox leaves no temp directory to a process
  without `TMPDIR`. **Please check that this test is green in Check or CI.**
- **Docs**: lint, site render with link audit, relative links and the ADR index are clean; so is the host-CI row.
- **Commit hooks**: the target has no formatter. `gitleaks` finds nothing in the 21 files, and none is a
  machine-local file.
- **Load**: twelve copies of the test module at once, all green.
- **NFS**: with `flock` replaced by per-process record locks in every process, as NFS does it, all 112 pass.
- **Not tested**: Windows, a real NFS mount, and Python older than 3.14. The changed files parse with the 3.11
  grammar.
- **Working files**: mutation scripts, probes, logs, a scratch git index and the clone are in the worktree under
  `.cache/do-scratch/`, which git ignores. One early log and a copy of the second attempt's patch are in
  `$TMPDIR/v2`. None is in the patch.

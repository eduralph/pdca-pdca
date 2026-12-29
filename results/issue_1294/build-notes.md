# Build notes — issue 1294, an unfinished gate run holds the bundle (fourth attempt)

Base: `main` @ `02a45db`. Every `path:line` is a line of that base, unless it says "new".

This is the previous attempt's patch, with its design and slice kept, plus the three points of the
carry-forward. On top of it: +39/-23 lines of source (`gates.py`, `unfinished.py`), +28/-15 of docs
(05, 11, ADR-0026) and +125/-5 in the test file: 5 new tests, 3 changed ones, 117 in all. What did not
change is explained in `iteration-v3/build-notes.md`.

## The three points

On the previous attempt's source the tests for points 1 and 3 fail: 27 failures, counting subtests, in 5
tests, all on assertions.

**1. A test path that is a directory.** The record now notes only that it is one (`gates.py:1221`, new
`:1242-1247`; `unfinished.py:99`, `:161`, `:192` new), so it sees as much of it as the run's own comparison.
- A row that writes in it: a run that ends normally reads CHECKED and leaves no record. A SIGKILLed one reads
  BUILT, and `pdca run` then takes it to sign-off. Test:
  `test_nor_does_one_that_wrote_in_a_directory_its_brief_names_as_the_test`.
- Swapped for a link (to a copy, or to the moved directory) or for a file, or removed: HELD, after a refusal and
  after a kill. The line says `["MyApp.Tests"] is no directory now`, or `went`. Test:
  `test_so_is_one_whose_test_was_a_directory_and_is_none_now`.
- The previous attempt also started no row when a file in that directory could not be read. The base does start it,
  and so does this patch now. The first test covers that too.
- A directory a beat owns (`sources/`) is still compared with all that is in it, also when the brief names a
  directory in it as the test. Test: `test_so_is_one_in_which_it_wrote_in_a_directory_that_a_beat_owns`.

**2. A link that stood there before the run.** The behaviour is unchanged. `test_what_a_link_in_the_bundle_leads_to`
pins it, for the test file and for `notes.json`, each after a refusal and after a kill. It passes on the previous
attempt, as you expected. It fails on the base, and when I drop what a link leads to from the record. Docs 05 (covered
case 5) and ADR-0026 now state the rule.

**3. The HELD line** now says, before the ways out: "First make sure that the row the driver had started has ended, as
it can still be running and write to the bundle." (`unfinished.py:876` new). If the record cannot be read, it says "what
the driver had started", since nothing then shows that it was a row. It is still one line, 824 characters instead of
709 for two planted files. Tests: `test_its_line_says_first_that_the_row_has_to_have_ended` asks while the orphaned
row really still runs; two older tests now check the sentence for `run`, `gates`, `signoff` and `flow`, and for a
record that cannot be read.

Left alone, as you asked: comparison by content and kind, the rollback in `settle_all`, a `--from-briefs` seed that is
a directory.

## What you may notice

- **One test has another fixture.** `test_no_row_runs_beside_a_test_that_cannot_be_read_to_begin_with` used a test
  directory with an unreadable file in it, which is no reason to refuse any more. It now uses an unreadable FIFO at
  the test path. That refusal is from the previous attempt; the base runs its rows there.
- **What a row changes inside a test directory goes unnoticed**, killed or not. So it does on the base, and what the
  comparison looks at is out of scope.
- **A test directory replaced by another real directory** is refused by a live run, as on the base, but leaves no hold.
  That follows from "content and kind, not inode".
- **The line for a record that cannot be removed** (`unfinished.py:880` new, "Delete that file by hand") does not say
  to make sure that the old row has ended. Your point 3 is about the HELD line, so I left it. It would take one more
  sentence, if you want it there too.

## Ruled out

- **Letting the run's own comparison look into the test directory**, so that both agree the other way round. Every run
  whose test runner writes there would be refused, where the base exits 0. The brief also puts what the comparison
  looks at out of scope.
- **Keeping the digest, and skipping what differs while both are directories.** 2 lines in `_compare` instead of about
  10, but it also drops a change in `sources/` or any other directory a beat owns, and a hold with it. I tried that rule
  as a deliberate defect: `test_so_is_one_in_which_it_wrote_in_a_directory_that_a_beat_owns` catches it.
- **Noting every input that is no regular file by its kind**, not only a directory. About as many lines, but it loses
  point 2 for a test file that is a link.
- **Putting the new sentence into `_ways_out`**, which the HELD line shares with the refusal by a run that is still
  alive. The same number of lines, but out of place there: a driver that lives has already ended what the row left
  running, all but a process that detached itself.
- From the earlier attempts: an exclusive lock on `.lock` (a reader takes the command for a live run); holding on any
  link on the way without noting it before (a bundle whose `tests/` was always a link would be refused at every
  run); removing the record when C6 refuses (breaks (h)); taking a changed `SUMMARY.md` or `brief.md` for yours
  (breaks (a)); settling once at each command's intake (breaks (h)); a pid as proof of life.

## Decisions from the earlier attempts that still stand

- A command waits up to **five seconds** for another that is at the same record (`unfinished.py:94` new), and says
  nothing while it waits.
- **A batch that is SIGKILLed between two removals** has lost the first record. That one held nothing when it went.
- A command that goes on without the bundles it cannot settle still removes the records of the others, since it does
  write to those.
- A CSV batch removes the records well before its gates run, and does not recognise a bundle name over 100 characters.
- `flow` exits 1 when a record that holds nothing cannot be removed. `flow._warn_abandoned` still tells a held bundle to
  "resume with `pdca flow <id>`". Docs 09 does not list the new directory.

## What the whole change does, and where

Just before the first gate row starts, the driver writes one small file beside the bundle
(`<bundle root>/.unfinished-beats/<bundle>-<digest>.json`): the kind and a content digest of each entry its own
comparison covers. When that comparison is over and clean, the file goes. If the driver dies first, or cannot undo a
change, it stays, and `state.state` gives `HELD` in every later process while something differs.

- **The record**: `unfinished.py` (new, 902 lines).
- **The window**, in `gates.py`: `:1183`, `:1190`, `:1221`, `:1238` open it as the last step before the rows; `:1255`,
  `:1258`, `:1262`, `:1268`, `:1278`, `:1294`, `:1304`, `:1378`, `:1419`, `:1436`, `:1461` close it, or keep it and say
  why. `:239-241`, `:268` (`run_gates`), `:321`, `:395` (`run_settled`), `:936`: a held bundle is refused first, and an old
  record stays until the new one takes its place. `:96`, `:909`: import, comment.
- **The hold**: `hold.py:44`, `:47`, `:51`, `:65`, `:77`, `:133`, `:521`, `:525`; `state.py:33`, `:516`.
- **The writers up to the accept**, each settling right before its first write and behind its refusals:
  - `driver.py:20`, `:39`, `:71`, `:85`, `:132`, `:138`, `:145`, `:240`, `:243`, `:249`; `:202-203`, `:211`, `:217`: the one
    line of `pdca run`;
  - `leaves.py:74`, `:1862`, `:2660-2661`, `:2670`, `:3089`, `:3353`; `signoff.py:14`, `:361`, `:395`, `:447`, `:518`;
    `autoiterate.py:72`, `:480`, `:484`; `sources.py:42`, `:194`;
  - `flow.py:35`, `:132`, `:148`, `:271`, `:309`, `:596`, `:685`, `:851`, `:931`, `:935`, `:1049`, `:3814`, `:3838`,
    `:4430-4431`, `:4981`, `:5344`, `:5350`, `:5383`, `:5386`, `:5521`, `:5523`; and `:4296`, `:4332-4333`, `:4379`, `:4392`,
    `:4764`, `:5037`, `:5228`, `:5235` carry a bundle whose record will not go into the run's report.
- **What the commands print and exit with**: `cli.py:24`, `:43`, `:477`, `:561`, `:576`, `:668`, `:676`, `:757`, `:831-832`,
  `:1104`, `:1605`, `:1615`, `:1619`, `:1632`, `:1652`. `drive_claim.py:272`, `:275`: docstring only.
- **Render and docs**: `template/.gitignore.jinja:50`; `docs/05-check.md:653`, `:656`, `:664`, `:1660`;
  `docs/08-command-reference.md:76`, `:81`, `:122`, `:157`, `:221`, `:294`; `docs/10-upgrading-an-instance.md:121`;
  `docs/11-troubleshooting.md:51`, `:58`; ADR-0025 `:55`; ADR-0026 (new); `docs/design/adr/README.md:81`.

## For you, before publish

#1287's "Done when" 2 (a write after the last comparison) moves to #1289. **Note that on #1287 before publishing.**
ADR-0025's sentence is edited, as that ADR is still Proposed. ADR-0003 is not touched.

No external dependency beyond the brief's "none".

## Refuting my own test

**(a) Red with the fix reverted? Yes.** `engine/scripts/run-verify.sh`: C4 PASS. With the production hunks reverted, 116
of the 117 tests fail, all on assertions, and the module loads. The one that passes
(`test_nor_does_one_whose_brief_names_a_test_under_what_is_a_file`) checks that an ordinary gate run is not refused, which
holds on the base too, so it proves nothing about the fix. With the fix all 117 pass.

**(b) Production path? Yes.** The driver is `python -m pdca_harness.cli` over a real `pdca.toml`, a local git target and
`sh` scripts as rows, planner, builder, sizer and sign-off session. Small child programs wrap one or two functions
each, to force an order or a fault; everything around them is the shipped code. No model runs. The C5 row passes.

**(c) Fixture includes the fault? Yes.** The driver gets a real SIGKILL while its row runs. In point 1 the row really
writes in the test directory, or really swaps it. In point 2 it really appends to the file the link leads to. In
point 3 the row is still running when the line is asked for.

## Other checks

- **Deliberate defects**: 14, which between them break every rule this attempt changes in the source, and the one point 2
  relies on. Each is caught by at least one test.
- **31 kinds of test path**, on the base and on this patch, live and killed (empty, nested, unreadable, swapped, links,
  dangling links, FIFOs). A live run differs from the base in three cases only: a swapped or removed test directory
  is held, a changed link target is held, and the unreadable FIFO is refused.
- **Existing tests**: no existing test file is changed.
- **Driver suite**, on the final patch in a clean local clone: 4514 tests, 1 failure, 1 error
  (`test_real_installed_copy_nests`, `test_publisher_gh_finds_no_login_in_the_os_keyring_either`). The unpatched base
  fails the same two here: in this sandbox the installed `bwrap` is not trusted, and Unix sockets are refused.
- **Template-repo suite**, same clone: 61 of 62 pass. `test_render_then_slice` runs the driver suite in a rendered instance,
  where three tests fail: the two above and `test_no_pdca_toml_is_clean_error_not_traceback`, because the sandbox leaves no
  temp directory to a process without `TMPDIR`. The unpatched base fails the same way with the same three. **Please
  check that these are green in Check or CI.**
- **Docs**: lint, site render with link audit, relative links, ADR index and the checkers' own tests are clean; so is the
  host-CI row.
- **Commit hooks**: the target has no formatter. `gitleaks` finds nothing in the 21 files, and none is a machine-local file.
- **Load**: twelve copies of the test module at once, all green.
- **Not tested**: Windows, a real NFS mount, Python older than 3.14 (the files parse with the 3.11 grammar). The previous
  attempt also ran all its tests with `flock` emulated per process, as on NFS. I did not repeat that, as no lock code
  changed; the module's own tests for it pass.
- **Working files** are in the worktree under `.cache/do-scratch/`, which git ignores. None is in the patch.

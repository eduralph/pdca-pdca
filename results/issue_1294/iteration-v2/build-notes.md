# Build notes — issue 1294, an unfinished gate run holds the bundle (second attempt)

Base: `main` @ `02a45db`. Every `path:line` is a line of that base, unless it says "new".

This is the first attempt's patch, with its design and slice kept, plus the four points of the
carry-forward. On top of it: +430/-39 lines, of which +110/-14 in source files. All of its tests are kept.

## Needs your decision: `pdca split` is not covered

I found this while looking for more cases of point 2. The first attempt did not touch `split` either. You
asked for the four points only, so I changed nothing here. Reproduced on the real CLI, with this patch:

- **A leftover record that holds nothing**, on a PLANNED bundle, then `pdca split 7 --accept --ids 8,9`:
  exit 0, "issue_7 marked split", and the parent reads `HELD`: `["build-notes.md", "close-disposition",
  "split-lineage.json"] appeared`. Without the record it reads `BUILT`. Deleting the record gets out.
- **A bundle that reads `HELD`**, then the same command: exit 0. It archives the attempt, planted files
  included, and marks the bundle split. The bundle still reads `HELD` afterwards.

A fix is about 4 lines plus two tests: `unfinished.stopped(d, "split")` after `cli.py:912`, and
`unfinished.may_write(d, "split")` before `split.accept`. What needs a decision is where that second line
goes, because `--accept` without `--ids` first files real tracker issues (`cli.py:973`):
- before the filing, a filing that fails has removed the record for nothing, against criterion (h);
- after it, a record that cannot be removed leaves filed issues without bundles.

I would put it before the filing, since issues cannot be withdrawn. If you leave `split` for later, the
"Not covered yet" list in docs 05 and the consequences in ADR-0026 each need a clause about it.

A smaller case of the same kind: `pdca init-issue` at the path of a removed bundle whose record is still
there makes a bundle that reads `HELD`. Docs 11 already says so for a bundle made by hand. A fix is 2
lines before `cli.py:549`.

## The four points

Each has tests that fail on the first attempt's source. I ran this test file on that source: 23
failures, counting subtests, in 10 of the 11 new or extended tests, each on the assertion meant for it.
The 11th guards the new code and passes there, as that attempt's CSV batch touched no record.

**1. Ticking §6 beside a leftover record.** The hold stays, and so does the record on a refusal.
- `cli.py:1619`: C6's refusal now names the record, says that a tick beside it holds the bundle, and what
  to do in which order: make sure the old row has ended, delete the file, then edit.
- `cli.py:576` and `:831-832`: `pdca run` and the report of `pdca flow <id>` say the same. They list the
  open rows too, so they led into the same trap. No other place does: `flow` settles the record before
  its sign-off session, and before it adds a §6 row of its own.
- `unfinished.py` (new), `_line`: when entries differ, the held line also says that your own edit can be
  the cause, and that deleting the record is then the way out.
- Docs 05 (held section and C6 section), 11 (both entries), 08, 10; ADR-0026 (decision, two rejected
  alternatives, consequences).
- Nothing is named while a live run has the window open. If a row changed something in between, the held
  line comes instead. A bundle that is a link names both its records.
- Tests: the four in `TheOperatorsOwnEdit`.

**2. The Plan session of a CSV batch.** `flow.py:5350`: right before `do_plan_batch(cfg, csv)`,
`unfinished.before_session` removes each leftover record that holds nothing. It goes by the records, not
by the bundles, so a removed bundle that the planner makes again is covered, also when it was held before
or its record is torn.
- Left alone: the record of a COMPLETE or DISCONTINUED bundle, and of one another live run drives. The
  batch has no business with those, so (h) asks for the record. Removing the second kind would also open
  the gap which that run closes for its own next gate run.
- If a record cannot be removed, or their directory cannot be read, no session starts and the command
  exits 1 (`cli.py:697`).
- `drive_claim.py:272`: docstring only. It said that `held` only words a report; the batch now asks it too.
- Tests: `test_nor_does_what_the_planner_of_a_csv_batch_writes`,
  `test_so_does_a_csv_batch_for_a_bundle_it_has_no_business_with`,
  `test_nor_does_a_csv_batch_plan_beside_records_it_cannot_read`, and a new case in
  `test_a_leftover_record_that_cannot_be_removed_stops_the_command`.

**3. `TypeError` in `found()`.** Caught around `Path(d)` alone, which is narrower than the `_split(d)` you
named. Any other one ends in the held answer. A fault while a record is judged names that record.
- Test: `test_so_does_a_fault_in_the_look_itself`: seven steps of the look, each made to fail.

**4. `flow --from-briefs`.** `cli.py:668-678`: first every path is looked at, which changes nothing and
names each one that is refused. Then the leftover records go. Only then is the first bundle made.
- Tests: `test_a_run_refused_for_one_brief_makes_no_bundle_of_the_others` and
  `test_nor_does_one_whose_leftover_record_cannot_be_removed`.

## What the whole change does, and where

Just before the first gate row starts, the driver writes one small file beside the bundle
(`<bundle root>/.unfinished-beats/<bundle>-<digest>.json`): the kind and a content digest of each entry its
own comparison covers. When that comparison is over and clean, the file goes. If the driver dies first, or
cannot undo a change, it stays, and `state.state` gives `HELD` in every later process while something
differs.

- **The record**: `template/src/pdca_harness/unfinished.py` (new, 765 lines).
- **The window**: `gates.py:1186` `_Watch.arm` opens it as its last step. `:1253` `close`, `:1260`
  `refused`, `:1270` `abort`, `:1287` `_clean` and `:1372` `_line` close it. `:239` `run_gates` refuses a
  held bundle first and keeps an old record until its own takes its place; `:395` `run_settled` settles
  before it writes logs. `:1221`: `arm` also refuses when a file inside an input that is a directory
  cannot be read.
- **The hold**: `hold.py:77`, `:133`, `:521`, and the docstring at `:44-51`; `state.py:33`, `:516`.
- **The writers up to the accept**, each settling right before its first write and behind its refusals:
  - `driver.py:71`, `:85`, `:132`, `:138`, `:145`, `:243`, `:249`; `:211` prints the one line of `pdca run`;
  - `leaves.py:1862`, `:2661`, `:2670`, `:3089`, `:3353`;
  - `signoff.py:361`, `:395`, `:518`; `autoiterate.py:484`; `sources.py:194`;
  - `flow.py:132`, `:271`, `:309`, `:596`, `:685`, `:851`, `:931`, `:3814`, `:3838`, `:4431`, `:4981`, `:5350`,
    `:5521`; `:4379`, `:4764`, `:5235` carry a bundle whose record will not go into the run's report.
- **What the commands print and exit with**: `cli.py:43`, `:477`, `:561`, `:576`, `:668`, `:676`, `:697`,
  `:757`, `:831`, `:1104`, `:1605`, `:1615`, `:1619`, `:1632`, `:1652`.
- **Render and docs**: `template/.gitignore.jinja:50`; `docs/05-check.md:653`, `:656`, `:664`, `:1660`;
  `docs/08-command-reference.md:76`, `:81`, `:122`, `:157`, `:221`, `:294`;
  `docs/10-upgrading-an-instance.md:121`; `docs/11-troubleshooting.md:51`, `:58`; ADR-0025 `:55`; ADR-0026
  (new); `docs/design/adr/README.md:81`.

## Decisions worth a look

- **The held line always mentions your own edit when entries differ**, whatever the entry. It is worded as a
  condition ("if that is all that changed"), so it does not invite deleting the record of a planted accept.
- **In point 4 the records go in a second step, all before the first bundle.** If the second record cannot
  be removed, the first is gone already. It belonged to a bundle that is no longer there, and no bundle was
  made.
- **A CSV batch removes the records well before its gate runs.** A row that outlived its driver can write
  unseen in between. That follows from settling before the session, as before a sign-off session. Docs 05
  and 11 tell the operator to make sure the old row has ended first.
- **A bundle name over 100 characters is cut short in its record's name**, so the CSV batch does not
  recognise it and leaves that record. The bundle is then held if the planner revises it.
- From the first attempt: `settle(only=…)` leaves the driver's own files out per write, not by a fixed list;
  `.unfinished-beats` being a file, or unreadable, holds every bundle under that root; `flow` exits 1 when a
  record that holds nothing could not be removed.
- **Left as they were**, as you asked for four changes: `flow._warn_abandoned` still tells a held bundle to
  "resume with `pdca flow <id>`", and docs 09 does not list the new directory under `bundle_root`.

## Ruled out

- **Removing the record when C6 refuses.** 1 line instead of about 30, but it breaks (h): a row of the dead
  run can still be running, and what it plants next would be believed.
- **Taking a changed `SUMMARY.md` or `brief.md` for yours.** About 2 lines in `_compare`. A planted accept is a
  changed `SUMMARY.md`, so criterion (a) would fail.
- **Printing the note in `flow.accept_blockers`**, which every accept path shares: 1 call instead of 3. After a
  C6 refusal `flow` opens a session and removes the record itself, so the note would be wrong there.
- **Settling inside `leaves.do_plan_batch`** (`leaves.py:2035`). Same line count, but it also runs with ids
  (`flow.py:728`, `:5527`), where each one is settled already, and it knows nothing of drive claims.
- **Point 4 by undoing what was made.** About 6 lines more and a path that deletes bundles. Looking first
  needs neither.
- From the first attempt: settling once at each command's intake (4 call sites instead of about 20, but it
  breaks (h)); a pid as proof of life (pids are reused); counting `HELD` in `driver.held()` (`pdca run` then
  printed two lines).

## For you, before publish

#1287's "Done when" 2 (a write after the last comparison) moves to #1289. **Note that on #1287 before
publishing.** ADR-0025's sentence is edited, as that ADR is still Proposed. ADR-0003 is not touched.

No external dependency beyond the brief's "none".

## Refuting my own test

**(a) Red with the fix reverted? Yes.** `engine/scripts/run-verify.sh`: C4 PASS. With the production hunks
reverted, 70 of the 71 tests fail (121 failures counting subtests, no error), and the module loads. The one
that passes checks that an ordinary gate run is not refused. With the fix all 71 pass, none skipped. For the
four points I also ran it on the first attempt's source, as said above.

**(b) Production path? Yes.** The driver is `python -m pdca_harness.cli` over a real `pdca.toml`, a local git
target and `sh` scripts as rows, planner, builder, sizer and sign-off session. Six child programs replace or
wrap one or two functions each to force an order or a fault; everything around them is the shipped code. For
point 3 the `TypeError` itself is injected that way: I know of no input that raises one there. No model runs.

**(c) Fixture includes the fault? Yes.** The driver gets a real SIGKILL while its row runs, and its exit status
-9 is asserted. In the CSV tests a real planner process rewrites `brief.md`; in point 1 the kill comes before
the tick, the order the first attempt missed. Permission cases use real modes, as a non-root user.

I also put 22 defects into the new code, one at a time: each note, the own-edit sentence, the call before the
CSV session, each bundle it leaves alone, each refusal, the wide `TypeError`, and making bundles while still
looking. All 22 were caught.

## Other checks

- **No existing test file is changed.**
- **Driver suite** (`engine/scripts/run-suite.sh`): 4468 tests, 1 failure and 1 error. I ran those two without the
  patch, and both fail there too. The sandbox causes them: it refuses Unix sockets
  (`test_publisher_gh_finds_no_login_in_the_os_keyring_either`), and the installed `bwrap` is not trusted in it
  (`test_real_installed_copy_nests`).
- **Template-repo suite: not shown green here.** 3 of its 57 tests stop on files the sandbox puts into the
  worktree (`.mcp.json`, `.claude/*`): `test_render_then_slice`,
  `test_namespaced_cli_name_reaches_every_rendered_command` and the set-up of `test_update_compat`. Please look
  at the T3 row in Check for those.
- **Docs**: lint, site render with link audit, relative links and the ADR index are clean; so is the host-CI row.
- **Commit hooks**: the target has no formatter. `gitleaks` finds nothing in the 21 files, and none is a
  machine-local file.
- **Load**: four copies of the test module at once, all green.
- **Not tested**: Windows, a real NFS mount (an emulated lock is), and Python older than 3.14. The changed files
  parse with the 3.11 grammar.
- **The brief**: a permission rule refused a second look at `brief.md` late in the session. My last comparison
  with its criteria rests on the first reading, and the carry-forward was in front of me word for word.
- **Working files outside the two roots**: a probe test, a mutation script, logs and a temporary git index are in
  the sandbox's `$TMPDIR`, and a few unreachable objects in the repository's `.git/objects`. None is in the patch.

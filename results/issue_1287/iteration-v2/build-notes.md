# Build notes: issue 1287 / unfinished-beat-holds-the-bundle (attempt 2)

`file:line` is at the HEAD the patch is written on, `4ce2f8c` (`02a45db` plus #1129), so before
the change. `new:` marks a line in a file as patched. Bare `*.py` names are under
`template/src/pdca_harness/`; `T` is the new test file. The brief's own line numbers are at
`02a45db`: in `docs/04-do.md` they are about 40 lower.

## What the last sign-off asked for

| # | Done | Shown by (in `T`) |
|---|---|---|
| 1 | `settle` judges the record under its lock and removes it before giving the lock back (`_leftover`, new: `unfinished.py:377`). No recursion is left: the only loop is `_judge`'s (new: `:359`), capped by `_READ_AGAIN`, and it answers "held" when it runs out. | `test_a_window_that_closes_while_a_command_settles_it_still_holds` (the other run refused, and killed), `test_a_record_that_is_written_again_at_each_read_is_still_answered` |
| 2 | Every command asks `stop_line` at intake, which changes nothing. `settle` sits in the function that writes, after its last refusal. All callers were checked, not only the ones named: `run`, `signoff`, `revalidate`, `split`, `publish`, `revert`, `merge`, `cleanup`, `flow`, `sources`, the driver's beats. | `WhatOutlivesTheDriver` (16 tests); your scenario is `test_a_command_that_refuses_a_built_bundle_leaves_the_record` |
| 3 | The record is keyed by the bundle's path under its root (`_place`, `_stem`). `leads_to` is that path too; for a link, its target both relative to the root and whole. | `test_an_instance_renamed_or_reached_by_another_path_keeps_its_holds`, `test_nor_does_the_rename_alone_hold_a_bundle_that_is_a_link`, `test_a_bundle_the_row_swapped_for_a_link_is_held` |
| 4 | The row now waits until after the read. With the lock handle made inheritable and passed to the row, the test goes red: `COMPLETE != HELD`. | the test you named; `test_a_record_that_the_row_took_away_or_rewrote_is_written_again`; the link test above; `MergeModeAndCleanup` (7 tests) |
| 5 | Copy-in and the gate run use what `close()` returned: "was judged, and nothing there is wrong, but the record … could not be removed … Delete that file by hand". The sizer and the sign-off session had the same fault and got the same fix. | `test_a_beat_judged_clean_is_not_called_unfinished_when_only_its_record_stays`, all four windows |
| docs | `docs/05-check.md` item 1 now says that after a SIGKILL any plain row runs on, names #1289, and tells the operator to end the old process first. So do 04, 08, 11 and ADR-0026. | |

## Three things I decided beyond that list

- **A beat that starts one of the four processes again keeps the old record until its own takes its
  place.** "Remove just before the first write" left a gap there: a Do writes its logs, then can
  wait for a lane and build a tree, and what the dead run's builder planted meanwhile would have
  been seen by neither record. So on that way the driver only leaves the files it writes itself out
  of the old record (`settle(d, only=…)`), and `open_window` judges that record once more and
  replaces it in one step.
- **Before a step on the host that cannot be undone** (publish's push, revert's push or PR close,
  the first issue `split --accept` files) the bundle is judged again and the record is shown to be
  one that can go, but it stays until that step has worked.
- **A bundle a run stops at because of its record makes `pdca flow` exit 1**, whatever state it
  reads. A single id that read `AWAITING_SIGNOFF` would otherwise have exited 0.

## What changed

New module `unfinished.py` (732 lines: 433 of code, 203 of docstrings and comments): one JSON file
per open window in `<bundle root>/.unfinished-beats/`, with a `.lock` beside it. `open_window`
writes it last before the process starts, `Window.close` removes it once the bundle reads as
recorded, `found` compares a leftover by the rules of that window's own live comparison. Peers
mirrored: `checkout_baseline.py:687`, `:729`, and `drive_claim.py`.

| Where | Change |
|---|---|
| `hold.py:44-77, 133, 521-551` | `held` and `unheld` also ask the record, in a run or outside one; new cause `UNFINISHED`, known to `is_cause`. A run's own cause wins. `holding()` and the `scheduled*` readers do not see the record. Module contract rewritten. |
| `hold.py:402, 475` | The `UNRESTORED` line no longer says that nothing on disk records the hold. |
| `state.py:33, 516` | Comment and docstring only: `state()` already asked `hold.held` first. |
| `do_safety.py:555, 599, 999-1045, 1069` | Do's window: closed after the audit, after copy-in is read back, or after the clean-up of a failed or stopped builder. |
| `do_safety.py:725, 766-787`, `leaves.py:3538`, `gates.py:1378-1461` | The refusals' advice: "the next Do builds on them", for one, was no longer true. |
| `leaves.py:2662-2755, 2993, 3083-3090` | The sizer's window, and what is settled before its own first write. |
| `leaves.py:3331-3354, 5708, 5873` | Do's intake, its settling, and the window, opened after every pre-launch check. |
| `leaves.py:5251, 5262, 5303` | #1038's check of the root does not report this Do's own record. |
| `leaves.py:1863, 2128, 2293`, `cli.py:548, 676`, `split.py:940`, `flow.py:5521` | Whoever makes a bundle where a record is left removes it first, or stops. |
| `gates.py:239-268, 395, 1183-1311` | The window of both `_Watch` sites, and the refusal of a held bundle. |
| `flow.py:167-287, 853, 4430-4446` | Sign-off windows, single and batch. A bundle that cannot be recorded is left out of the session with a line. A session can cover a bundle and a link to it (`pdca flow 7 9`): each name then has a record, and the one they share is written once (`open_window(beside=…)`). |
| `flow.py:271, 596, 690, 928, 4981`, `driver.py:39-166, 243-249` | `settle` before the first write of each step of the driver. |
| `flow.py:1029, 3836-3940, 5383, 5521`, `cli.py:666` | A named held bundle stops the run; one the run came across is skipped with its line. |
| `flow.py:4392-4446, 4764, 5037, 5228-5235`, `cli.py:757` | A bundle the run stopped at for its record is not taken up again, and the run exits 1. |
| `flow.py:1668, 3590, 4538-4576`, `waves.py:149, 531`, `record.py:56` | "Not ready" and similar lines name the record. |
| `publish.py:85, 183, 405, 466, 654`, `:549, 674, 685` | Intake, texts, push, `publish.json`. |
| `publish.py:1171-1199, 1327` | Both base guards refuse while a held bundle is under the root. |
| `merge.py:722, 818, 865, 922`, `revert.py:37-166`, `cleanup.py:153, 445, 657-676`, `sources.py:194`, `revalidate.py:86`, `autoiterate.py:480`, `leaves.py:3163` | The other writers, each before its own write. |
| `cli.py:559, 912, 1104-1159, 1434, 1605-1632`, `manual_test.py:40` | The remaining ways in, and `status`. |
| `signoff.py:361, 395, 518, 533` | The three writers of SUMMARY.md, and a digest of exactly what `put_back_signoff` goes by. |

Docs: 00, 04, 05, 08, 09, 10, 11, README; architecture 04, 06, 08, 09, 10; ADR-0026 (Proposed)
with its index row; three sentences in ADR-0025 (Proposed); the rendered quality-cycle pages 03
and 08. ADR-0003 is untouched.

## Existing assertions that changed

All go from `PLANNED` or `COMPLETE` to `HELD`. The brief named those marked *. **A** is the Case "A
refused Do that leaves a planted Check or sign-off file in place on purpose"; **B** is "Not all put
back … the record stays", with criterion (d).

| Test file | Lines at HEAD | Case |
|---|---|---|
| `test_evidence_provenance.py` | 553, 579, 613, 634, 643, 665, 779 | A |
| `test_evidence_provenance.py` | 527 (a file behind a link is never taken out), 679 *, 682 * | B |
| `test_sizer_provenance.py` | 495 * | B |
| `test_sizer_provenance.py` | 854, only where another file stands behind the link | B |
| `test_do_input_hold.py` | 1021 | A |
| `test_do_input_hold.py` | 750, 799, 845 (lasting failure only), 926, 1042, 1077, 1129, 1143, 1161, 1220, 1244, 1258, 1286 for its caller at 1326 | B |
| `test_do_input_hold.py` | 1165: a re-run is refused until the entry is put right; it used to build on it | B |

`test_do_safety_boundary.py:203` calls the sizer's set-up itself, so it now also closes the window
that opens. No assertion there changed.

## Refuting the test

**(a) Genuine red?** Yes. C4 (`run-verify.sh`) takes every hunk but the tests out of the tree, and
passes. With the change, 214 tests are green. Without it, 85 of `T`'s 88 tests go red, none of them
on load: 84 on an assertion, one on the missing record directory. Each changed test file goes red
too (`test_do_safety_boundary.py` only because it names a new attribute). The three that stay green
pin what must not change: a killed session's ticks, notes and decision stay; one that left no
SUMMARY.md holds nothing; a summary moved aside to reassemble leaves no record.

**(b) Production path?** Yes. The driver is the real CLI over a real `pdca.toml` in a child process,
with `sh` scripts as builder, sizer, row and session, and a local git target. Another new process
reads the state. In-process calls are production functions: the base guards, the root scans, one
live-window test, the settled round's set-up, and `merge_wave` with only the host's answers faked.
Six small drivers in `T` run that CLI and, at one point in it, wait, interrupt it, or do what
another run could do at that moment. None replaces what it does.

**(c) Fixture includes the fault?** Yes. A script writes the forged files, says it is ready and
waits. The driver then gets SIGKILL, and its exit status is checked to be exactly that. In
`WhatOutlivesTheDriver` the script lives on past the driver and plants later. The (d) cases are
real: an entry over the 1 MiB cap, directories made read-only.

**Mutation check.** I broke the source in 127 ways, one at a time, and ran `T` on each: every guard
named above removed or weakened, and each v1 behaviour put back. `T` catches each of them. Where one
survived at first, I added the test that catches it.

**Random check.** 1,200 rounds, not shipped: a bundle in a random state, its driver killed (at times
twice), up to eight random commands, and then what still ran planted something. In 591 rounds the
record still stood: the bundle read `HELD` each time, and the three commands tried on it refused and
changed nothing. In the other 609 a command had written to the bundle first, so a later plant is
#1289's. Nothing read `HELD` before anything was planted. In 450 more rounds, two to four commands
ran on one bundle at once, none of them killed, while two readers asked for its state 1.2 million
times: it never read `HELD`, and no record was left.

## Suites

| Run | Result |
|---|---|
| Driver suite, through `run-suite.sh` | 4,522 tests, 23 skipped, 2 fail |
| Root suite, on a clean clone with the patch as it was before the FIFO fix below | 61 of 62 pass |
| `run-docs-check.sh`, `run-host-ci.sh`, `adr_index.py`, `docs_links.py` | clean |
| gitleaks, on the patch and on each of the 45 changed files | no findings |

What fails comes from the sandbox I run in, not from the patch. T3 at Check runs outside it, and
there attempt 1 passed them all.

- `test_publisher_gh_finds_no_login_in_the_os_keyring_either` opens a Unix socket, which the sandbox
  refuses. `test_real_installed_copy_nests` wants the installed `bwrap` to belong to root; seen from
  the sandbox it belongs to `nobody`. Both fail here without the patch too.
- `test_render_then_slice` runs the whole suite again in a rendered copy, where the same two fail.
  So does `test_no_pdca_toml_is_clean_error_not_traceback`: that run gets no `TMPDIR`, `/tmp` cannot
  be written to here, and so its temp directory lands inside the instance it means to be outside of.
- In the worktree itself three root tests stop with an error, because the sandbox keeps unreadable
  placeholder files there (`.mcp.json` and others) and those tests copy the whole tree. Hence the
  clone.

**An older flaw that T3 may trip over.** `test_check_leaf_concurrency.py:1208` and `:1236` leave a
child's pipes open (`progress.py:454`, when the prompt cannot be encoded), without the patch too.
Python warns about that on stderr at some later moment. In one of my seven suite runs that was during
`test_config_wave_mode.py:79`, which wants exactly one line there, and it failed. Should you see
that test red, run it again. I left the leak alone, as `progress.py` is not part of this slice.

**Two faults found late, both fixed.** `pdca flow 7 9`, with `issue_9` a link to `issue_7`, refused
its own sign-off session for the second name (`test_flow_single_driver.py:687` went red): now
`open_window(beside=…)`. And a FIFO in place of the lock file made every command that asked for the
bundle's state wait for ever, `pdca status` too: `_live` now opens it without waiting. Each has a
test of its own in `T`, and its part in the 127 changes above.

## Ruled out

- **A digest of all evidence the driver writes (#854 step 3).** It would remove the cause and see
  late writes too. The brief counts some 40 writers that would each have to keep it, plus rules for
  a human's edits and for bundles without one. The human put it at #1289.
- **Holding on any leftover record.** Saves `_compare` (33 lines) and its imports, but every crash
  would need a human, against ADR-0003.
- **Taking the lock exclusively to remove a record.** The same amount of code, and wrong: a reader
  asking at that moment would take the command for the live run and read a held bundle as its files
  say.
- **A session's record that carries on a wider leftover's list.** After a killed gate run whose row
  still runs, a sign-off session replaces that record with one of §9 alone, so what the row plants
  during the session is not seen. Closing it takes about 10 lines in `_take` and `_compare` and a
  second kind of record. I left it: the brief says "Sign-off → §9 only", and a row that outlives its
  driver is #1289. Docs 05 says so in as many words.
- **Keeping the bytes too, so that a later command could put things back.** Up to 64 MiB for each
  window, and put-backs are out of scope.

## Worth a look at sign-off

- `driver.advance` raises on a held bundle and does not return: with a plain return, `run_issue`'s
  caller could not tell "refused" from "nothing to do".
- `pdca signoff --iterate-*` typed in another shell while a session is open archives the bundle as
  before, but the rebuild is refused, as the bundle has a window open already.
- An exact copy put in the bundle's place is not held: nothing in it differs. A link is.
- Deleting Do's own files is not counted, as the live comparison does not count it: Do writes them
  anew.
- `pdca size` is unchanged, being a read-only estimate from the brief.
- `T` starts about 760 driver processes and took 54 seconds here, longer when the machine was busy.

## What stays open (docs 05, ADR-0026)

A write after the last comparison (#1289); a write into another bundle; a row that rewrites the
record; who approved a tick or a decision; leaves the driver does not compare (planner, reviewers,
publisher). No external dependency was missing.

To note on #1287 before publish, as the brief asks: its "Done when" 2 moves to #1289.

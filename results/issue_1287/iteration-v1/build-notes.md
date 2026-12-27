# Build notes — issue 1287 / unfinished-beat-holds-the-bundle

Line numbers are of the worktree HEAD the patch was written on (`4ce2f8c`, the run's
integration line: `02a45db` plus #1129). Numbers the brief gives are at `02a45db`; in
`docs/04-do.md` they are about 40 lines lower. Bare `*.py` names are under
`template/src/pdca_harness/`.

## What changed, and why this way

**The record: new module `unfinished.py` (524 lines).** One JSON file per open window in
`<bundle root>/.unfinished-beats/`, with a `.lock` beside it. `open_window` writes it as the
last thing before the process starts; `Window.close` removes it once the bundle reads as
recorded again, and otherwise leaves it. One reader, `found`, compares a leftover record with the
bundle, by the rules of the window's own live comparison. Every line and guard is built on it:
`stop_line`, `note`, `short`, `under`, and `settle`, the guard before a write.

Peers mirrored: `checkout_baseline.py:687` / `:729` (written before a session, kept when it ends
badly, released by deleting it) and `drive_claim.py` (a lock the OS drops).

| Where | Change |
|---|---|
| `hold.py:47-52, 65, 77, 133, 521-534` | `held` and `unheld` also ask the record, in a run or outside one; new cause `UNFINISHED`, known to `is_cause`. A run's own cause is asked first. `holding()` and the `scheduled*` readers do not see it. Module contract rewritten. |
| `hold.py:402, 475` | The `UNRESTORED` line no longer says that nothing on disk records the hold. |
| `state.py:33, 516` | Comment and docstring only: `state()` already asked `hold.held` first. |
| `do_safety.py:555, 599` | `_Hold.window` and `judged()`: where Do's comparison is over. |
| `do_safety.py:999, 1029, 1037, 1069` | Copy-in and the clean-up after a failed or stopped builder close the window. |
| `do_safety.py:725, 746-787` | The refusal line: the "next Do builds on them" advice was no longer true. |
| `leaves.py:2712-2755, 2993-2996, 3083` | The sizer's window. |
| `leaves.py:3338, 5708, 5873` | Do: `settle` before the first write; window opened after every pre-launch check. |
| `leaves.py:5262, 5303` | #1038's root walk does not report this Do's own record. |
| `leaves.py:1863, 2293`, `cli.py:548`, `split.py:895, 908` | Whoever makes a bundle at a record's path removes a leftover first, or stops. |
| `gates.py:239, 331, 1183-1268, 1278-1305` | The window of both `_Watch` sites; refusal of a held bundle. |
| `flow.py:167-248, 853, 4432-4446` | Sign-off windows, single and batch chunk. One bundle that cannot be recorded is left out of the session; the others go on. |
| `flow.py:301, 928, 1029`, `driver.py:39, 243` | `settle` before the first write of each driver step. |
| `flow.py:3697-3845, 3940, 4538-4576, 5376, 5497`, `cli.py:666` | A named bundle stops the run before its first write; one the run came across is skipped with its line. |
| `flow.py:1668, 3590`, `waves.py:149, 531`, `record.py:56` | "Not ready" and similar lines name the record. |
| `publish.py:183, 1177-1199, 1327` | `publish` settles first; both base guards refuse while a held bundle stands under the root. |
| `cli.py:44, 559, 912, 1104-1159, 1434, 1605`, `cleanup.py:445, 657-676`, `revert.py:37`, `manual_test.py:40`, `merge.py:810` | The remaining ways in, and `status`. |
| `signoff.py:533` | `signoff_digest`: a digest of exactly what `put_back_signoff` goes by. |

Choices worth a look at sign-off:

- **`driver.advance` raises on a held bundle, and does not return.** With a plain return,
  `run_issue`'s caller could not tell "refused" from "nothing to do".
- **`publish --dry-run` settles too**, as a dry run drafts the texts into the bundle.
- **`pdca size` is unchanged**: a read-only estimate from the brief.
- **`pdca signoff --iterate-*` from another shell while a session is open** archives the bundle
  as before, but the rebuild is refused: the bundle has a window open already.
- **A few docs beyond the brief's list** name `HELD`, because they list the states `pdca status`
  can show: `docs/README.md`, `docs/00-introduction.md`, `docs/09-configuration-reference.md`,
  and the rendered `template/PCDA/quality-cycle/03-cycle-automation.md` and `08-glossary.md`.
- **ADR-0025** (Proposed) got a third edit: its Decision said the run holds an unrestored
  bundle "for as long as it lives". ADR-0003 is untouched.

## Existing assertions that changed

All go from `PLANNED` or `COMPLETE` to `HELD`. The brief named the ones marked *; the rest follow
from the same Cases. **A** = "A refused Do that leaves a planted Check or sign-off file in place on
purpose". **B** = "Not all put back … → the record stays" and criterion (d).

| Test file | Lines at HEAD | Case |
|---|---|---|
| `test_evidence_provenance.py` | 553, 579, 613, 634, 643, 665, 779 | A |
| `test_evidence_provenance.py` | 527 | B: a file behind a link is never taken out |
| `test_evidence_provenance.py` | 679, 682 * | B |
| `test_sizer_provenance.py` | 495 * | B |
| `test_sizer_provenance.py` | 854 | B, only where another file stands behind the link; else still `PLANNED` |
| `test_do_input_hold.py` | 750, 799, 845 (lasting failure only), 926, 1021, 1042, 1077, 1129, 1143, 1161, 1220, 1244, 1258, 1326 | B |
| `test_do_input_hold.py` | 1165 | B: the re-run is refused until the entry is put right; before, it built on the changed entry |

The helpers `_refused_held` and `_assert_held_line` in `test_do_input_hold.py` are new;
`_refused_planned` stands for every case where all was put back.

## Refuting the test

**(a) Genuine red?** Yes. Run through `engine/scripts/run-verify.sh` with this output directory as
`PDCA_BUNDLE`. It reverts only the production hunks. Green leg 38 + 48 + 32 + 36 tests, all OK. Red
leg: 32, 25, 2 and 42 failures, no errors, so nothing failed on load. In the new file 33 of 36 tests
are red. The three green on both sides guard Cases that read "as today":
`test_a_killed_session_that_left_no_summary_is_not_held`,
`test_a_summary_moved_aside_to_reassemble_leaves_no_record`,
`test_ticks_notes_and_the_decision_of_a_killed_session_stay`. My first version had release tests
that were green without the fix as well; they now show `HELD` first.

**(b) Production path?** Yes. The driver is the real CLI over a real `pdca.toml` in a child process,
with real `sh` scripts as builder, sizer, row and session and a local git target. State is read by
another new process (`pdca status`). In-process calls are the settled round's set-up, one live-window
test, and the root scans and base guards, all production functions.

**(c) Fixture includes the fault?** Yes. The script writes the forged files, says it is ready and
waits. The driver then gets SIGKILL and its exit status is checked to be exactly that. One test keeps
the row alive after the driver died. The (d) cases are real: an entry over the 1 MiB cap, and
directories the script made read-only.

## Suites

- **Driver suite:** 4470 tests, 1 failure, 1 error. Both also occur on the unmodified tree here and
  come from the sandbox and host: `test_real_installed_copy_nests` (the host's `bwrap` copy) and
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (AF_UNIX sockets are blocked).
  After that run only docs and the new test file changed, and one print in `record.py` was
  re-wrapped.
- **Root suite:** 62 tests, 1 failure: `test_render_then_slice`, which runs the driver suite in a
  rendered instance and so meets the same two. **Look at this one:** that run also had a third
  failure, `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback` (exit 0, not 2). The
  test needs no `pdca.toml` above the temp dir. It passes in the driver suite and twice alone, and
  this host's temp dir is shared with other runs, so I take it for interference, but I did not
  prove that. Later re-runs of the render test stopped at its first step, because the sandbox puts
  unreadable placeholder files in the worktree. Check runs it outside that sandbox.
- **Docs:** `adr_index.py` 0 problems, `docs_links.py` 0 broken, `run-docs-check.sh` clean.
- **Commit hooks:** gitleaks finds nothing in the patch. The repository has no formatter.

## Ruled out

- **A digest of all evidence the driver writes (#854 step 3).** It would remove the cause and cover
  late writes too. The brief counts some 40 places that write evidence, each of which would have
  to keep it, plus rules for a human's edits and for bundles with no digest. The human put that
  at #1289.
- **Hold on any leftover record without comparing.** Saves `_compare` (about 40 lines), but every
  crash would need a human, against ADR-0003 and Case "nothing differs".
- **A process id for "still alive".** Ids are reused, and a row's own process can outlive the
  driver. A lock on a handle no child inherits needs neither check.
- **Four records, one per beat's module.** Each reader would need all four; one that knew only some
  would call the others clean.
- **Keeping the bytes too, so that a later command could put things back.** Up to 64 MiB per window,
  and put-backs are out of scope.

## What stays open (stated in docs 05 and ADR-0026)

A write after the last comparison (#1289); a write into another bundle; a row that rewrites the
record; who approved a tick or a decision; and leaves the driver does not compare (planner,
reviewers, publisher). Nothing here needed an external dependency.

To note on #1287 before publish, as the brief asks: its "Done when" 2 moves to #1289.

# Adversarial review: issue_1295

The core claim holds with one exception: after a killed driver, a re-run that includes a sizer pass can still end with a planted file believed (second finding). That comes from two Cases of the brief that contradict each other. I also found one implementation defect, in what the operator is told. All runs were in scratch copies of the target.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3573` (with `do_safety.py:1083`, `unfinished.py:621`): when a Do is judged clean but its record cannot be removed, everything after the refusal line contradicts it. The brief's Case says to name the file to delete, not to say the driver died, and not to name the files Do itself copied in. Reproduced with a builder that runs `chmod 500 results/.unfinished-beats` and then does the following:
  - **Builds normally.** The refusal line is right ("nothing there is wrong … Delete that file by hand"). The `next:` line of the same Do then says "Put each entry named in the lines above right by hand (take out what appeared…)", though no line named one. The next `pdca run 7` prints "the driver died before it could check … `["build-notes.md", "patch.diff"]` appeared. None of it is evidence … take out what appeared". An operator who follows that throws away the accepted output. The cause is that `_drop` leaves the record as it was opened, without the `left_out=copied` names.
  - **Fails (`exit 3`).** `next:` says "a plain re-run starts Do again" (`leaves.py:3595`). That re-run exits 1 on the record.
  - **Stages no patch.** `next:` says a re-run "builds again in a fresh output directory" (`leaves.py:3591`). That re-run exits 1 too.
  - **Why the test stays green.** `template/tests/test_unfinished_do.py:412-420` checks only the one line containing "was judged, and nothing there is wrong", and deletes the record before it asks another process. It never looks at `next:` or at a later command.
  - **Possible fixes.** Have `_report_failed_do` know that the record stayed although nothing differed. For the built case, also undo the copy-in, or get the copied names into the record that stays.

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:3012` and `leaves.py:5797`: two Cases of the brief conflict when the new Do runs a sizer pass, and the code follows the one that leaves a gap. One Case says that what a dead run's process plants while the new Do waits for a lane or builds its tree "is seen, and that Do is refused". The other says a sizer window that closed clean leaves no record. The sizer's window replaces the leftover record and then removes it, so nothing on disk covers the bundle until the builder's window opens.
  - **Reproduced with `brief.md`.** Kill the driver during its sizer pass and leave that old sizer running. Re-run, and let the old sizer append to `brief.md` when the new Do runs its first `git` command. Result: exit 0, `AWAITING_SIGNOFF`, a changed `brief.md`, no record and no warning. An orphaned builder gives the same result when no reusable sizer verdict is stored.
  - **Reproduced with `patch.diff`.** An orphaned builder plants a forged `patch.diff` at that same moment, and the new builder then fails or stages no patch. The bundle reads `BUILT` with the forged patch and no record, and `next:` says a plain re-run "runs CHECK on that unfinished patch.diff".
  - **Control.** The same orphaned-builder runs without a sizer pass, for both files, are refused and read `HELD`, as intended. `test_what_is_planted_while_it_builds_its_tree_is_seen` covers only runs without a sizer.
  - **Decision needed.** Either accept this as #1289 (`docs/04-do.md:1155-1157` does say "seen until a re-run has made a check of its own", and tells the operator to end the old process first), or keep the sizer's clean record until the builder's record takes its place.

## Minor, no decision needed

- `template/src/pdca_harness/hold.py:166` and `hold.py:531`: `_recorded` is kept per bundle, not per Do that named it. If one Do in a flow changes `issue_9`'s files and another changes only its record, the `flow:` stop line of the second says it "named issue_9 as changed", which (e) rules out. I showed this by calling `hold.Run` directly, not in a full flow. Each Do's own refusal line is still right.
- `template/src/pdca_harness/leaves.py:5753`: the comment "nothing the driver writes from here to the spawn lies there" is no longer true. `_open_window` now writes under the bundle root between that point and the spawn.
- **Untested exits.** I removed the closing call for a copy-in that is undone (`do_safety.py:1074`) and for one that is refused (`do_safety.py:1059`), and `only=` at `leaves.py:2669`, one at a time. The new test file and the four edited Do and sizer test files stayed green each time. The code itself was right on each of these exits when I ran it.
- `template/tests/test_unfinished_gate_run.py:1183`: this existing assertion changed (no record, now one record) and is not in the brief's list. The brief then wants it in build-notes with its Case, and I cannot see build-notes. The change itself follows from (b).

## Attempted and not refuted

- **Red→green.** All 37 new tests pass with the fix. With only `template/src` reverted, the two classes I re-ran (`WhatAKilledDoLeft`, `SeenButNotUndone`) fail on assertions such as `'COMPLETE' != 'HELD'` and `'BUILT' != 'HELD'`. The C4 log shows the same for the whole file, and the tests drive the real CLI under SIGKILL.
- **Kill timing.** I sent 120 SIGKILLs spread across a whole Do, half of them with a builder that plants a full forged set. No forged file was ever read as `BUILT` or `COMPLETE`. These kills had no process left running into a re-run, which is what the second finding needs.
- **Ways a Do can end.** I tried a missing builder command, a builder that deletes its bundle, a link in place of `tests/`, a copy-in undone with and without something left behind, a sizer refused before launch with a leftover record, and a second-attempt bundle. Each left the record or removed it as the brief says.
- **False refusals under (e).** A serial flow of two unconfined bundles, with sizer and gate rows, completed both and left no record.
- **Not covered.** I did not re-run the full suite and relied on the T3 log (4591 tests, OK). I tested on Linux only, as a non-root user.

<!-- pdca:leaf-complete -->

# Adversarial review: issue_1295, iteration 3

**Verdict: could not refute the fix.** I found one low-severity edge case and one point I could not verify. Neither needs another build round, so no bullet is tagged NEEDS-HUMAN.

## Findings

- **P3, no tag: a bundle can be held although the builder changed nothing.** `template/src/pdca_harness/unfinished.py:284`
  - **Case:** Do's own test file is already in the bundle and unreadable at launch (`chmod 000 results/issue_7/tests/test_x.py`). The builder then exits 3, or the driver is killed with nothing planted.
  - **Result:** the bundle reads `HELD` and a plain re-run exits 1. On the pre-fix source both variants read `PLANNED`, and the re-run builds through to `AWAITING_SIGNOFF`.
  - **Cause:** the live comparison leaves such a file to Do (`_unreadable`, `do_safety.py:654`), and unreadable before and after counts as equal. The record's comparison calls any unreadable entry a difference.
  - **Message:** in the exit-3 variant one line says the driver "found nothing in the bundle to take out or put back" (`do_safety.py:1129`), then that the bundle is held because `["tests/test_x.py"] cannot be read`.
  - **Why no tag:** read literally, this goes against criterion (b). But the brief's fail-closed rule covers unlisted cases, the line names the record and the way out, and a test file with no read permission is rare. No test covers it. A follow-up issue is enough.
- **Not verifiable from my inputs, no tag: one changed assertion is not on the brief's list.** `template/tests/test_unfinished_gate_run.py:1187`
  - It went from `(PLANNED, [])` to `(PLANNED, [self._record()])`.
  - The change follows from the design, as a killed Do now leaves a record. Criterion (g) allows it only if `build-notes.md` lists it with its Case, and that file is withheld from me.

## What I tried and could not refute

- **Red to green evidence.** I re-ran `tests.test_unfinished_do` on both sides.
  - Patched target: 51 of 51 pass.
  - Scratch copy with only `template/src` reverted: 103 failures, the same count as `gate-logs/C4-verify.log`, all assertion failures and no import errors.
  - Four tests pass on both sides: `test_a_stub_has_no_window`, `test_only_its_permission_bits_changed`, `test_a_gate_run_s_of_the_version_before_is_read_too` and `test_what_else_keeps_the_driver_from_looking_into_it_is_no_change_to_it`. They guard existing behaviour, so they are not evidence for the fix. None of them is the proof for (a), (c) or (d).
  - The tests run the real CLI in child processes and really send SIGKILL.
- **Killing the driver at random moments.** I ran 400 Dos with a sizer and a builder that planted `patch.diff`, `check-gates.json` and an accepted `SUMMARY.md` in various mixes, and killed each after 0.1 to 0.9 s.
  - A new process never read a forged file as evidence: all 122 bundles that still held one read `HELD`.
  - No half-copied `patch.diff` was seen.
- **The case rounds 1 and 2 were rejected for** (`template/src/pdca_harness/leaves.py:5403`, `_records_changed`). The tests now cover it with the records' directory already there at launch, after a sizer pass, and in `pdca flow 7 8` (`template/tests/test_unfinished_do.py:487`, `:893`, `:920`). I also had the *sizer* shut that directory during `flow 7 8`: bundle 8 was not held, and its own line gave the true reason it could not start.
- **The sizer's window when its clean-up fails** (`template/src/pdca_harness/leaves.py:3007`, `_after_sizer`). It closes in a `finally`, and the test makes `_sizer_audit` raise (`template/tests/test_unfinished_do.py:441`).
- **Other ways a Do can end.** These gave a correct state and a true message:
  - a builder command that does not exist
  - a driver killed during the second attempt
  - files planted before a retry
  - a FIFO, a link to `/dev/zero` and a name with invalid UTF-8 and a newline as planted evidence
  - an over-cap entry and an archive directory set to mode 000
- **Parallel lanes** (`lanes = 3`, unconfined builders). There was no deadlock and no leftover record. All three Dos were refused before the patch too; there are now extra lines for the records.

## Gate rows worth reading narrowly

- **C5** shows only that the new test file imports `pdca_harness`, not that it exercises production code. My own runs above support that part.
- **T4** is deferred, not passed.

## Disclosure

- I ran the new test module inside `$PDCA_TARGET`. Git-ignored `__pycache__` directories are there now, probably from that run.
- I also ran `git add -N template/tests/test_unfinished_do.py` there by mistake and undid it with `git reset` on that path. `git status` matches what I saw at the start, nothing is staged, and no source file was changed.
- All other experiments ran in copies under my working directory.

<!-- pdca:leaf-complete -->

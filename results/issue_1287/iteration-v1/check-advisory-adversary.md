# Adversarial review: issue 1287

The red→green proof reproduces. On the patched tree the 36 new tests pass. With `template/src` reverted, 42 assertions fail, none of them on load, as in `gate-logs/C4-verify.log`. The fix itself is still refuted in two places, and one new test does not test what its name says. All cases below were run with the real CLI and a real SIGKILL, in scratch copies of the target.

- NEEDS-HUMAN [impl] — **A command that writes nothing still throws the record away, and a planted accept is then believed.** `template/src/pdca_harness/publish.py:187` calls `unfinished.settle(d)`, which deletes a clean record, before the `COMPLETE` guard at `:194` refuses.
  - Failing case: `pdca gates 7` is SIGKILLed while its row still runs and has planted nothing yet. `pdca publish 7` exits 1 ("is BUILT, not COMPLETE") and leaves the bundle byte-identical, but the record count goes from 1 to 0. The row then writes `check-gates.json` and an accepted `SUMMARY.md`. The bundle reads `COMPLETE`, and `pdca publish 7 --dry-run` exits 0.
  - The same happens with a sign-off session and `pdca run 7` at AWAITING_SIGNOFF (`template/src/pdca_harness/cli.py:565`): it exits 0, changes nothing in the bundle and removes the record. The session's own `- Outcome: accepted` then reads `COMPLETE`.
  - Control: without that command in between, the bundle reads `HELD`.
  - The brief's Case, and `docs/05-check.md:698`, say the record is removed by "the first command that goes on to write to" the bundle. Refuse on `stop_line` at intake and call `settle` just before the first write. By reading, `cli.py:1463` (revalidate), `cli.py:1640` (signoff, before the C6 refusal) and `revert.py:39` have the same order.

- NEEDS-HUMAN [impl] — **The test for "proof of life must not pass to the row" cannot fail for that reason.** In `template/tests/test_unfinished_beat_hold.py:279-284`, `_killed(outlives=True)` returns from inside `_live` (`:205`), whose exit touches `go` (`:175`). That releases the row, so it has already finished when `_reads()` starts a new process. I checked: `done` exists by the time the state is read.
  - Mutant: make the lock handle inheritable and spawn with `close_fds=False`, so the row does keep the lock. All 5 `AKilledGateRun` tests stay green, three runs out of three. With a row that is really still alive, the mutant reads the planted bundle as `COMPLETE`; the shipped code reads `HELD`.
  - So the shipped code is right today, but nothing guards it. Every other killed-driver test waits for the script to end before it asks, so no test reads a bundle while the orphan is alive, which is also why the finding above was missed. Keep the script waiting until after the read.

- NEEDS-HUMAN [impl] — **Renaming the instance directory releases every held bundle silently.** `_records` (`template/src/pdca_harness/unfinished.py:175-188`) puts a hash of the bundle's absolute path in the record's file name.
  - Failing case: a held bundle with a planted accept reads `HELD`. Rename the instance directory. The record moves along and is still in `results/.unfinished-beats/`, but its name no longer matches. The bundle reads `COMPLETE`, and `pdca publish 7 --dry-run` exits 0. By reading, the same instance seen through another mount path has the same problem.
  - This is not the documented case of moving a bundle away from its record: here the record is still beside the bundle. The brief does not list it, so its fail-closed rule applies ("the bundle is held, and the line names the record"). Keying by the path relative to the bundle root would find the record; `leads_to` (`:144`) would then need the same treatment, or it holds every leftover after a rename.

- NEEDS-HUMAN [impl] — **Four stated behaviours have no test.** With all four of these removed at once, the full driver suite (4,470 tests) gives only 4 failures, and the same 4 occur without the mutants in this sandbox:
  - rewriting a record that a row deleted while the driver lives (`_keep`, `unfinished.py`), which `docs/05-check.md` promises. Without it, a gate run refused with an entry left changed reads `BUILT`, not `HELD`;
  - holding a bundle that a row swapped for a link (`unfinished.py:144-145`), item 3 of the new list in `docs/05-check.md`. Without it the bundle reads `BUILT`;
  - `settle` before the first write in `merge.py:811`;
  - `settle` before the first write in `cleanup.py:672`, a Case in the brief.

- NEEDS-HUMAN [human] — **Even with the first finding fixed, an ordinary re-run beside a surviving process loses the hold.** A killed driver never stops its row, and captured rows run in a session of their own (`template/src/pdca_harness/progress.py:349`).
  - Failing case: SIGKILL `pdca gates 7`, then run `pdca run 7` at once while the old row lives. It reaches AWAITING_SIGNOFF with no record left. The old row then writes an accepted `SUMMARY.md`, and the bundle reads `COMPLETE`.
  - Decide whether this belongs to #1289 (a write after the last comparison) or to this slice, for example by recording the process group and refusing while it lives. Either way `docs/05-check.md:674-677` understates it: it says the driver kills what is left of a row and only one that forked twice gets away. After a SIGKILL any plain row gets away, and re-running at once is exactly what the docs advise.

- Attempted to refute, and could not:
  - **§9 digest:** about 306,000 mutated `SUMMARY.md` texts gave no disagreement between `signoff_digest` and `put_back_signoff`, and no accept went unseen.
  - **Concurrent readers:** a shared lock held by another reader does not hide the hold.
  - **Live windows:** `pdca gates` from another shell during a live sign-off session is refused by the drive claim exactly as before the patch.
  - **Exit codes:** `pdca flow 7` exits 1 and names the record when its own Do or gate run leaves the bundle held.
  - **Pre-fix green tests:** three of the 36 new tests pass without the fix. They guard behaviour that must not change, so they are not false evidence.

- Not checked: Windows and NFS locking (no such host here). `build-notes.md` is withheld from this review, so I could not confirm that every changed assertion in `test_do_input_hold.py`, `test_evidence_provenance.py` and `test_sizer_provenance.py` is listed there with its Case, as success criterion (h) requires.

<!-- pdca:leaf-complete -->

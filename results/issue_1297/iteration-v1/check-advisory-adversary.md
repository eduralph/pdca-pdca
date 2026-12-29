# Adversarial review: issue_1297

Two findings, both fixable by the builder. The red→green evidence holds up.

- NEEDS-HUMAN [impl] — **`publish` drops the record long before its push whenever it has to draft or correct its texts, so a failed or refused publish releases the bundle.** `template/src/pdca_harness/publish.py:87` (`_ensure_texts`) and `publish.py:1857` (`_normalize_tracker_refs`) call `may_write(d, "publish")` without `only=`, which deletes the record. T4, host CI and the push all come after that. Missing texts are the normal case for a first `pdca publish <id>`.
  - **What it breaks:** leg (e) (`publish` leaves the record when it refuses or fails on the host), and the brief's Case for `publish`'s push, "The record itself goes only once that step has worked". `docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:61-62` makes the same promise. Leg (f), "right before its first write", can be read the builder's way, but both legs can be met (see Fix).
  - **Failing cases**, run on the patched target with the suite's own fixture (COMPLETE bundle, SIGKILLed `pdca gates`, row still alive, then the row plants a forged `patch.diff`):

    | Case | Record left | Bundle then reads |
    |---|---|---|
    | texts present, `git push` fails (the only one tested) | yes | `HELD` |
    | no texts, `git push` fails | **no** | **`COMPLETE`** |
    | no texts, host CI fails | **no** | **`COMPLETE`** |
    | body needs its tracker link corrected, `git push` fails | **no** | **`COMPLETE`** |
    | no texts, or body needs correcting, with `--dry-run` | **no** | **`COMPLETE`** |

  - **Worst case:** the row writes while the publisher leaf is drafting. The re-check before the push (`publish.py:478`) then finds no record and passes. `pdca publish 7` exited 0, pushed `fix/7-hold` with the forged content (`f` = `forged`) and opened the PR.
  - **Why the gates missed it:** the (e) tests always write `TEXTS` first (`template/tests/test_unfinished_commands.py:608` and `:691`), so neither early settle runs. The "its texts first" and "a corrected text first" rows of `GoingOnSettlesFirst` only check a publish that succeeds, or a record that cannot go.
  - **Fix:** pass `only=(COMMIT_MSG, PR_BODY)` at both calls, as the sizer does at `template/src/pdca_harness/leaves.py:2670`. In a scratch copy this kept the record in every row above, stopped the forged push with the `HELD` line, and all 32 tests of the new file still passed. Add (e) cases without texts and with `LINKED`.

- NEEDS-HUMAN [impl] — **For an archived held bundle, two new messages send the operator to a command that cannot help.** The base guard says "`pdca publish <id>` over each says what changed in it and how to release it" (`template/src/pdca_harness/publish.py:1215`). The dependency remedy says "release 7, as `pdca run 7` says how" (`template/src/pdca_harness/waves.py:151`). Both checks find archived bundles, but `publish` and `run` look only at the active path.
  - **Failing case:** `results/completed/issue_7` is held. `pdca publish 7` answers "issue_7 is UNPLANNED, not COMPLETE — accept it at sign-off first", and `pdca run 7` answers "no such bundle". Neither names a changed file or a way out.
  - **Impact:** low. The refusal does name the record, but the operator is not told which files to check before deleting it. `pdca cleanup 7` does resolve the archive and prints the full line.
  - **Fix:** print the bundle's own line (`unfinished.stop_line`) or point at a command that resolves archived bundles. `test_the_base_guards_refuse_while_there_is_one` checks the archived refusal's text but never follows its advice.

## Attempted and could not refute

- **Red→green.** I re-ran the new file on the patched target: 32 tests, OK. I did not re-run the red leg; `gate-logs/C4-verify.log` shows 98 assertion failures and no import errors without the fix. The tests run the real CLI in new processes against a really killed driver, not a copy of the logic.
- **Full suite.** `gate-logs/T3-suite.log` shows 62 and 4690 tests OK (5 skipped). The patch edits no existing test file, which fits leg (h).
- **Other host steps.** I read the order of check, write and host step in `revert`, `split --accept`, `cleanup` and merge mode, and found no unguarded step. Merge mode also drops the record at its first mark, before the ready-mark, but the brief's merge-mode Case asks for that order.
- **Exit code of a run stopped for a record.** I looked for a route to exit 0 or 3 through the publish, merge and end-of-run paths in `flow.py` and found none.
- **`hold.unheld` now also applies outside a run.** Its callers are the Plan scans and Plan's fallback list of readable checkouts. Leaving a held bundle out narrows that list; it does not loosen any confinement.

<!-- pdca:leaf-complete -->

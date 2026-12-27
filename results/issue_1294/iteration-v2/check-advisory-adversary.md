# Adversarial review — unfinished-gate-run-holds-the-bundle (iteration 2)

One refutation of the fix holds (first bullet). The red→green evidence stands, and so do the four carry-forward points.

- NEEDS-HUMAN [impl] — **A change the driver itself calls "could NOT be put back" can leave no hold** (`template/src/pdca_harness/unfinished.py:164`, `template/src/pdca_harness/gates.py:1359`). A gate row that replaces the bundle's `tests/` directory with a symlink to an identical copy gets the run refused, but no record stays and the next `pdca run` drives the bundle on. This breaks criterion (c) and the case "*Not all put back, moved or unlistable* → it stays".
  - **Failing case:** on a BUILT bundle, a gate row copies `$PDCA_BUNDLE/tests` elsewhere and replaces that directory with a symlink to the copy. `tests/test_x.py` is the brief's test file.
  - **Refused run:** `pdca gates 7` exits 1. It says `["tests/test_x.py"] … could NOT be put back … Do NOT trust that state or this bundle until every entry named here is put right by hand`. But no record is left, a new process reads `BUILT`, and `pdca run 7` exits 0 at `AWAITING_SIGNOFF` with the link still there.
  - **Killed run (same swap):** the record says nothing differs. `pdca run 7` removes it and drives the bundle to `AWAITING_SIGNOFF`.
  - **Effect:** in both cases I then rewrote the copy outside the bundle. The bundle's test file changed with it and nothing was held, so the evidence is now a file any process can edit.
  - **Cause:** `_now` looks only at the last path component, so it follows a link in a parent directory, whereas the run's own put-back refuses to go through one (`gates.py:1411`). `_clean` also closes the window without passing on that entries were lost; only `moved` is passed (`gates.py:1345`).
  - **Fix in the comparison:** `_now` should count a parent that is no longer a real directory as a difference; that covers both runs. Passing "not whole" to `Window.close` alone would cover only the refused run. Add a test for each. A change of mode alone must still not hold. If the copy's content differs, the bundle is held correctly.

- **Uncovered branches (low severity; fold in if this is rebuilt anyway).** I removed or weakened 29 pieces of the fix one at a time; the new test file caught 23. Two survivors are behaviour the brief asks for, and one is a stated design rule:
  - `template/src/pdca_harness/sources.py:196`: settling the record before a reopened tracker's `notes.json` is moved aside. It works when run by hand, but no test fails without it.
  - `template/src/pdca_harness/flow.py:710`: `_unpark` leaving a held bundle alone. Without it, the parked marker of a held bundle would be deleted.
  - `template/src/pdca_harness/unfinished.py:409`: the lock being SHARED while a record is settled. With an exclusive lock every test still passes, although the docstring says a reader would then misread a held bundle.
  - The other three matter less: the sizer's `only=`, the `fsync`, and lock inheritance, which `subprocess` already prevents.

- **The module docstring claims more than the code does** (`template/src/pdca_harness/unfinished.py:32`). It says a command that sends the operator to edit a bundle names the record first. That holds for §6 ticks, but not for the hold before Do. On a PLANNED bundle with a leftover record, `pdca run 7` tells the operator to annotate the dependency in the brief and does not mention the record. Following that advice makes the bundle read `HELD`. The sign-off asked for the early warning only at C6, and the held line does give the way out, so this is a wording note, not a defect.

## Attempted to refute; could not

- **Red→green (C4).** Reproduced here. With the fix, 71 of 71 tests pass. On the pre-fix tree, 70 of 71 fail on assertions, not on load (121 failures counting subtests, as in the gate log). The one that passes there is `test_nor_does_one_whose_brief_names_a_test_under_what_is_a_file`, which guards against a regression in the new code.
- **Production path (C5).** The gate only shows that the test imports the package. I checked further: the tests run the real CLI in child processes and kill it with SIGKILL, and 23 of 29 changes to production code turn them red.
- **The four carry-forward points.** Undoing each one makes a named test fail: the C6 warning, settling before the CSV Plan session, the narrowed `TypeError`, and checking every `--from-briefs` id first. I did this by editing the current patch, as the previous attempt's patch is not among my inputs.
- **Kill timing.** I killed the driver at random moments in `gates`, `run` and `flow`.
  - 735 trials with a row that plants an accept: always `BUILT` or `HELD`, and never `BUILT` with a plant still in the bundle.
  - 593 trials with a harmless row: never a false `HELD`, and every bundle finished. Four kept a record because `pdca gates` was killed on a `COMPLETE` bundle, which the brief leaves to a later slice.
- **Two lanes killed at once.** Both bundles read `HELD`.
- **Other commands on a held bundle.** `publish`, `revalidate` and `revert` refuse. `split` still writes its proposal, which the brief puts out of scope.
- **A Do that fails on an unresolvable base.** The record goes, but that Do writes `build.error.log` to the bundle, so this follows the "first command that writes" rule.

I did not re-run the full driver suite (T3); its log shows 4468 tests OK, 5 skipped.

<!-- pdca:leaf-complete -->

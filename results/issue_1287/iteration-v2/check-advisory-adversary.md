# Adversarial review — issue 1287, iteration 2

No input was found that loses a hold, and the red→green evidence was not refuted. Two smaller defects were confirmed by running them. Neither lets a forged file through.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/unfinished.py:686` (cap `_LISTED = 20` at `:76`): the held line leaves out differing files past the 20th, and one of those can be the forged decision. **Failing case, run through the real CLI:** a gate row plants 20 `check-advisory-aNN.md` files, `SUMMARY.md` and `signoff-decision`, and the driver is SIGKILLed. `pdca run 7` then exits 1 and reads `HELD` (correct), but the line lists 20 names and ends "and 2 more". `signoff-decision` is not named. The same line goes on to offer deleting the record "to accept the bundle as it now stands", so an operator can accept a planted decision that was never shown. The brief's Case says "`HELD`, naming each file", and `docs/05-check.md:709-710` promises "each file that differs". No test covers a list over the cap. Fix: name them all, or at least never cut a file that decides the state.
- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:5363-5371`: opening a window on another bundle now refuses an unconfined builder's Do, before anything in that other bundle has changed. **Failing case, run on both trees:** `pdca run 7` has an unconfined builder running; `pdca gates 8` starts in a second shell and its row is still running, with nothing written in `issue_8`; then 7's builder finishes. Without the patch, 7 exits 0 at `AWAITING_SIGNOFF`. With it, 7 exits 1, stays `PLANNED`, and its build is not copied in. The line says `issue_8` "changed" and "Its state must not be trusted", although only `.unfinished-beats/issue_8-….json` and `.lock` appeared. The code comment shows this is deliberate, and the brief exempts only the Do's own record. Exempting other records outright would let an unconfined builder delete another bundle's hold unseen. `docs/04-do.md:1140-1146` already advises running unconfined builders serially, but it speaks of runs that *write* another bundle. Decide whether to accept the wider refusal (and say so in the docs and the line) or to treat a newly appeared record differently. The only direct test, `template/tests/test_unfinished_beat_hold.py:1383`, checks the naming helper and not this refusal.

## Attempted to refute; could not

- **Green leg:** re-run on a scratch copy of the patched tree. `test_unfinished_beat_hold` 88 OK, `test_do_input_hold` 38, `test_do_safety_boundary` 8, `test_evidence_provenance` 48, `test_sizer_provenance` 32, all OK.
- **Red leg:** read from `gate-logs/C4-verify.log`, **not re-run by me**. Without the fix the new module gives 142 failures and 4 errors (subtests counted) over 88 tests. Three of the 88 stay green there, and each asserts behaviour the brief says must not change, so that is not a false green.
- **Production path:** the tests that kill a driver run the real `pdca` CLI in child processes and SIGKILL it. They do not run a copy.
- **Tests that cannot fail:** I broke the fix in a scratch copy, one place at a time, and ran the related tests. Each of these made at least one fail: no second judgement under the lock (`template/src/pdca_harness/unfinished.py:377`), the record not kept after an incomplete put-back, no `leads_to` check, each `settle` in merge, and those in cleanup, sources, publish (at intake and before the push) and flow's stack base, `close()`'s result ignored, and the lock inherited by the row's process.
- **Kill and resume:** after a clean kill, a bundle at `PLANNED`, `BUILT`, `CHECKED` or `AWAITING_SIGNOFF` resumed in stack, merge and none mode. All 12 reached `COMPLETE` with no record left.
- **Commands that must not remove the record:** `record`, `size`, `contribcheck`, `registry-check`, `drift`, `queue`, `sweep`, `act index` and `doctor` left a held bundle unchanged and `HELD`. So did `cleanup`, but it stopped at `gh auth`, so its later steps were not reached this way.
- **§9 digest:** 287,994 random edits gave no disagreement between the digest, the put-back and the outcome reader.
- **Files the held check ignores:** after a killed gate row or Do, files under names no beat owns (`zz-00.txt`, `evidence/a.txt`) do not hold the bundle. The live comparison ignores the same names, so this matches the brief's scope.
- **Record that cannot be written or removed, and holds that start mid-run:** in a batch, only the affected bundle was left out, with a line saying why. A bundle depending on a held one was not built.

## Limits of this review

- No reviewer verdict was among my inputs, so only the claims in `check-gates.json` and the brief were tested.
- One of my scripts imported from the target tree and left `template/src/pdca_harness/__pycache__/` there (9 git-ignored `.pyc` files). No source file was changed. I did not remove it, as cleanup is not mine to do.

<!-- pdca:leaf-complete -->

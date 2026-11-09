# Adversarial review — issue 861 / squash-recovery-names-every-line

One concrete failing case, reproduced on the real-git fixture against the patched tree. Everything else I tried held.

## Refutations

- NEEDS-HUMAN [impl] — **A `Conflicts with` declared on the named id's side is missed. Following every printed step still builds D on a line without P's merge.** `template/src/pdca_harness/flow.py:937-940` guesses whether the re-run puts D on a line (`on_next`) from D's own edges only (`ties` = D's `declared_deps` + D's own `brief.conflicts_with`). The real placement, `_closure_members` (`flow.py:1187`, `:1198-1200`), reads `waves.conflict_map`, which is symmetric (`waves.py:199-216`). So an O whose brief says `Conflicts with: D` is a seam for D once O is named, but `ties & adds` is empty. The other site that could catch this is the "name O" bundle's added sentence at `flow.py:909` (`if carryable and rerun.dropped and not squashed`). It only fires if a drop was already printed, so it depends on print order.
  **Failing case** (`ReissueCarry` fixture, `_drive_and_act`, stack mode):
  - O and P finished. O's brief: `- **Conflicts with:** D`.
  - `_earlier_run_folds(["C","D","O"], o)` runs before P is squash-merged.
  - P is squash-merged, `fix/P` deleted, record `_onto_record("P")` (never counts).
  - C: `Depends on: O`. D: `Depends on: P`. Batch `["C","D"]`, drive `[c, d]`.

  Run 1 prints C's "name issue_O in the same `pdca flow <ids>` command … then re-run." with no delete step, because `rerun.dropped` is still empty when C prints. It then prints D's "drop issue_P from issue_D's brief, then re-run." with no delete step either. After dropping P, `_every_step` gives `['C','D','O']` and deletes nothing. The re-run carries O onto the older line `pdca-integration/main-r6bd411cce6bc` and builds D there at `54a59aafc1bf`, which **lacks P's merge `a506a06e4ef8`**. The `_assert_built_on("D", oid)` assertion fails, with no warning in the output.
  **Control:** rename C to F, so it sorts after D. Then F's message ends "…delete pdca-integration/main-r382994217fdf, the line of a re-run naming issue_O too, on origin if it is there", the line is deleted, and D is built with the merge.
  **What this breaks:** brief Cases line 38 says the batch-minus-gone-plus-named line "is named too, in the message that asks for the drop". D's drop message does not name it. The fail-closed rule (brief line 42) is broken the same way.
  The same gap covers a seam reached through a walked bundle, e.g. D → an in-batch finished no-patch N whose `Depends on` reaches the added O (`flow.py:1188-1197`). I did not reproduce that variant. Brief line 34 calls the direct-edge test an "over-approximation", but it isn't one; the builder followed that wording.
  **Simplest fix that stays fail-closed:** `on_next = … or bool(adds)`, so any re-run that adds an id gives D the "not checked … delete <nxt> if it is there" step. Or ask `_closure_members` against the re-run's batch. Add the case above as a test.

- NEEDS-HUMAN [impl] — **Two docs sentences claim more than the code does, for the same case.**
  - `docs/07-crosscutting.md:955-957` says a dependent the re-run "builds on a base of its own, or on the base, is told only to drop the edge". In the case above the re-run builds D on the line, and D was still told only to drop.
  - `docs/07-crosscutting.md:957-959` says a dependent "told to name another prerequisite while the run asks for an edge to be dropped is told to delete the line naming it gives". That holds only when the drop line printed first (`flow.py:909`). C above was told to name O while the run asked for P's drop, and got no delete step.
  - The same wording is in the `_runnable` docstring at `flow.py:723-732`.

  Fix these along with the item above.

## Attempts that did not refute

- **C4 red→green is real and runs the production code.** `gate-logs/C4-verify.log:321-426`: 7 new or changed tests red with the production change reverted, 123/123 green with it. 5 of the 7 fail on the outcome ("D built on … which lacks <merge>"), not just on message text. `_run` (`test_stack_squash_merge.py:587-603`) drives `flow._drive_and_act` and stubs only `_drive_wave`, `_publish_bundle`, `draft_texts` and `gh`. I re-ran the module on the patched target: 123 OK. C5's "patch adds no new test file — nothing to assert" is a vacuous pass, but the test does exercise production, so no substance is lost.
- **Shape 1 at batch `R, D` alone.** `test_a_conflicts_with_seam_is_told_its_line_was_not_checked` goes red pre-fix only on the message (`C4-verify.log:335`). Its own comment says nothing carries R there, so the re-run starts from main. The brief's Plan-time claim that `R, D` alone reached COMPLETE without the merge is not what this fixture shows. The outcome red for shape 1 comes from the `R, D, E` test, which is enough.
- **Splitting `_carry_finished` into a judge loop and a fold/print loop** (`flow.py:1928-2029`). The second loop does not reuse `repo`, `bad` or a stale `base_ref` from the first. `partners` is now per-target in the second loop and is never written in the first. Print order per target is unchanged.
- **`_runnable`'s `asked` vs the carry's `run_batch`** (`flow.py:3246-3249`, `:3369-3370`). Both are the requested batch, normalized the same way `batch_key` normalizes (`integrate.py:173-179`), so the two sites hash the same batch.
- **A prerequisite built this run that becomes a finished seam in the re-run** (R, Q, D, E; D `Depends on: Q, P`; E keeps the carry continuing the older line). Probed: it does not break. Q's branch is cut from main after the merge, so run 1's fold brings P's merge onto the line, and run 2 builds D on a tip that has it.
- **Fold stop after carry lines (b2), and two targets (b).** Both pinned by outcome tests that went red pre-fix. `_gone_branch` records the id in `reissue` before it formats `DROP_PREREQ` (`integrate.py:1468-1479`), so the stop names the full set.
- **Wider suite.** `gate-logs/T3-suite.log:86-2064` ran all of `template/tests` (2952 tests, OK), so brief item (d) holds.

<!-- pdca:leaf-complete -->

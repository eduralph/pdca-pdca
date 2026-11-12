# Adversarial review: issue #912 (squash-recovery-names-the-rerun-line)

Short version: I could not break the fix. I found one test gap the builder can close.

## What I re-ran

- **Green leg.** I re-ran it at `$PDCA_TARGET`: `PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge` from `template/` gives 133 tests, OK.
- **Red leg.** I took this from the frozen `gate-logs/C4-verify.log`: 12 failures and 1 error on the base. All 12 failures are the behavioral assertion: the dependent is COMPLETE on a line without the merge (`_assert_built_with`). None is a text-only assertion. Leg (f) passes on both sides, as the brief says it should.
- **Production path.** The C5 gate passed without checking anything ("patch adds no new test file"), so I read the tests myself. The legs drive `flow._drive_and_act` with only the leaves stubbed (Do, publish, `gh`). `_merged_once` wraps `flow._fold_lines` only to time a merge, and it calls the real function. Nothing here copies production code.
- **Helper leniency.** `_every_step` deletes every line name it sees, whatever the sentence around it, including "carried … onto L" lines. That could let a leg pass on a line no message told the operator to delete. I checked every leg: each one also asserts that the line that matters appears in a delete sentence. So no leg passes only because the helper deletes too much.

## Findings

- NEEDS-HUMAN [impl] — **Nothing tests the edge drop that a dependent's own hold records.** The line is `template/src/pdca_harness/flow.py:1382`, `rerun.drop_on((repo, base), …)` in `_runnable`. I replaced it with `pass` in a scratch copy and all 133 tests in `test_stack_squash_merge.py` still pass. They pass because every leg either has the carry record the drop (P is in the batch), or has the dependent's own message name the line. The one leg where a later hold asks to name an id, `tests/test_stack_squash_merge.py:2217`, prints C's naming hold *before* D's drop hold, because C sorts first. So the later message never depends on the recorded drop. The code itself is correct. I ran this probe against it, and it passes with the line in place and fails with it removed:
  - Batch `A, Z`, one target.
  - A has `Depends on: P` and `Conflicts with: O`. Z has `Depends on: O`.
  - O is finished, with its PR open, so it can be carried. P is squash-merged, its branch is deleted, and its record is `_onto_record("P")`, which never counts.
  - An older line of `A, Z, O` holds O but not P's merge.
  - A's hold prints first: "drop issue_P from issue_A's brief, then re-run". It names no line.
  - Z's hold then names O. With `:1382` in place, it adds "Naming issue_O too gives the re-run another line, pdca-integration/main-re9deaddf732d … delete it on origin if it is there", because `lines_unchecked` (`integrate.py:2041`) finds the drop A's hold recorded.
  - With `:1382` removed, Z says nothing about lines. Following every printed step gives the re-run `A, Z, O`, and A is COMPLETE on `pdca-integration/main-re9deaddf732d`, which lacks P's merge.
  - A second probe with two naming holds (Y names O1, Z names O2, then the all-or-none rule) shows the same pattern.

  Fix: add a leg shaped like this, where the hold asking for the drop prints before the hold asking to name an id. A variant where a later counting stop (base hold or fold) leaves an id out after a hold-recorded drop would pin the `but=None` branch too.

- **One "red" in C4 is a missing symbol, not a failed assertion.** `test_a_drop_asked_on_another_repo_with_the_same_base_is_named_with_that_repo` (`tests/test_stack_squash_merge.py:546`, `:554`) calls `integrate.Rerun(...)` and `fold(..., rerun=…)` directly. On the base it errors with `AttributeError: module 'pdca_harness.integrate' has no attribute 'Rerun'`. So C4's "red without the fix" is only a behavioral red for the other 12. This bends the brief's test rule ("import only modules, never a symbol the change adds"), so that the base run fails on assertions. The builder says so in the file docstring (`:38`), and the one-origin fixture cannot build a two-repo run. Still, the repo-keyed `lines_unchecked` fix from the iteration-2 finding has no end-to-end evidence, only a hand-built record. This is advisory only, and I don't think it needs a rebuild.

## Refutation attempts that failed

- **Soundness of `_rerun_puts_on_line` (`flow.py:1768`).** Compared with `_closure_members` (`flow.py:1705`), every seam is reached through a first-hop edge to a bundle of the re-run's batch (built, finished or bare), or through `d`'s own `Stacks on` / `Onto branch`. The function checks exactly those, plus the symmetric `conflict_map`. I found no way for a re-run to put `d` on a line that it misses. `on_line is None` (no own bases) only happens with publishing off or a stub publisher, where no squash hold prints.
- **Ordering of record changes.** Every later change to the record names lines on every base with a recorded drop, with no filter:
  - a naming hold, via `lines_unchecked(naming=True)`, `flow.py:1362`
  - a counting stop, via `but=None`
  - a non-counting stop, via `reissue_line` plus the other bases
  
  A drop hold names its own base's lines for its dependent. So whichever message last changes the re-run names its line on every drop base. Probes P1 and P2 confirm this when the naming hold prints after the drop.
- **The iteration-4 rule.** In-run fold stops always raise (`skipped is None`) and print as "wave k did not integrate". Base-build stops go straight into `held` (`flow.py:1868`), and `_announce_base_holds` always prints them, including on the stopping path. Carry stops are taken only while their message survives, then rebuilt from the final record.
- **Surviving mutants, both harmless:**
  - Dropping `judged` from `now` (`flow.py:1393`). `_rerun_puts_on_line` already covers it.
  - Recording carry-fold stops into a fresh `Rerun` instead of `rerun.copy()` (`flow.py:2607`). `take` plus `again` rebuild every kept message from the shared record anyway.
- **Mutants the tests do catch:** removing `take`, removing `again`, `_rerun_puts_on_line → False`, ignoring conflict edges, not passing `rerun` to `build_bundle_base`, always skipping the stop's own target, dropping the carry's `drop_on`, dropping the naming-hold lines, and removing the judged-but-left-out rule. Each turns at least one leg red.
- **Suite.** T3's driver suite (3043 tests, `gate-logs/T3-suite.log`) passed, so `test_flow_*` and the existing message assertions are intact. The test diff changes no existing assertion, only the module docstring.

<!-- pdca:leaf-complete -->

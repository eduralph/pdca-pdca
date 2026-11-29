# Adversarial review — issue 861 (squash-recovery-names-every-line), round 3

**Verdict: I could not refute the core fix.** I found one test gap at a fourth site that prints the advice, and one docs sentence that claims more than the code covers. Neither is a demonstrated wrong outcome.

## Findings

- NEEDS-HUMAN [impl] — **No test covers the own-base hold site; removing its shared record leaves every test green.** `template/src/pdca_harness/flow.py:1323` passes `reissue=reissue` into `integrate.build_bundle_base`, which hands it to `_merge_published` → `_gone_branch` (`integrate.py:896`, `:1475-1483`). In a scratch copy I deleted that one keyword. `tests.test_stack_squash_merge` and `tests.test_integrate_stack_bases` (197 tests) stayed OK. The full-suite failure set was identical to the unmutated copy: 169 failures, all environment-only, none in flow or integrate modules. The only own-base squash test, `test_stack_squash_merge.py:517-530`, calls `build_bundle_base` directly with no `Reissue`. The same is true of the carry's fold at `flow.py:2043`: removing `reissue=rerun` there also stays green. That path is hard to reach, because `_finished_head` catches squashes first. The own-base path is reachable, though not run by me:
  - D `Depends on: B`. B is built in wave 0 and folded.
  - B's PR is then squash-merged and its branch deleted before wave 1 builds D's own base.
  - `_gone_branch` raises through `_bundle_bases`, and `_announce_base_holds` prints the advice in full (`flow.py:1375`: the cause matches no `_BASE_HOLD_STEPS` prefix).
  - If that wiring were lost, this line would name only the line of the batch without B. It would ignore the carry's ids and any ids the operator is told to name. That is the shape-2 defect at a site the brief's self-test does not list.
  
  **Fix:** add one end-to-end case where a base hold is the site, after a carry or `_runnable` drop. Assert that its line names the line of the batch without every id.

- NEEDS-HUMAN [human] — **The new docs sentence "That covers the re-runs the advice gives, and only those" (`docs/07-crosscutting.md:853`) is not true for one existing carry hint.** The `off_line` hint (`flow.py:1573`) says "re-issue once those bundles are carried, **or out of the batch**". That is a re-run without that id. `Reissue` never records it, because only the `squashed`/`squashed_drop` hints call `leave_out` (`flow.py:2025-2028`).
  - **Concrete case (not reproduced):** on one target, the carry asks to drop P (`squashed_drop`, record never counts) and holds X with `off_line`. The operator takes X's "out of the batch" choice and re-runs the batch without P and X. No message names that batch's line, so an older line of it that lacks P's merge gets continued.
  - It needs a #672 take-back-off and a never-counting squash on the same target in one run, so it is rare. The `off_line` wording is older than this patch; only the docs claim is new.
  - **Decision needed:** record that choice in `Reissue`, or narrow the docs sentence to the squash re-issue and the name-or-wait choice.

## Notes (not findings)

- `flow.py:789`: the docstring still says a target "with no line (or no recorded tip: a dry-run) is judged as before". For a squashed prerequisite, a no-tip line now gets the "not checked … delete it if it is there" step (`flow.py:877-880`; the rewritten test at `test_stack_squash_merge.py:1740-1754`). This has no runtime effect, because only a dry-run records no tip and `_uncounted_squash` returns "" in stub mode (it starts at `flow.py:1048`). The docstring is just stale.
- C5's pass is empty ("patch adds no new test file — nothing to assert"), so it is not evidence. I checked by hand instead: `_run` (`test_stack_squash_merge.py:589-602`) drives the real `flow._drive_and_act`, stubbing only `_drive_wave`, `_publish_bundle`, `gh` and `draft_texts`. The new cases do go through production code.
- The outcome check in `test_a_conflicts_with_seam_is_told_its_line_was_not_checked` can't fail: its own comment says nothing carries R, so D is built from main whatever is deleted. Only the message assertion makes it fail without the fix. The E variant (`..._on_a_line_the_re_run_continues_is_built_on_the_merge`) supplies the real outcome check, so leg (a) is still covered.
- Two other mutations survived but are not gaps. Removing the `Stacks on`/`Onto branch` check in `_on_a_line_next` (`flow.py:1250`) is covered in practice by `here`, since such a D is a seam now. Returning False for a missing brief (`flow.py:1245`) can't be reached, as round 2 noted.

## Refutation attempts that failed

- **Red→green evidence.** I re-ran `tests.test_stack_squash_merge` on the patched tree: 135 OK. The C4 log (`gate-logs/C4-verify.log`) shows 19 of the new cases red on the base and green with the fix. Those 19 cover legs (a), (b), (b2) and (c), plus the round-1/2 order and wait cases.
- **Can the "on a line in the re-run" guess miss a case?** Every way `_closure_members` (`flow.py:1165-1225`) puts D on a line starts from one of three things:
  - D's own `Stacks on`/`Onto branch`;
  - one of D's direct edges into the batch;
  - or a `Conflicts with` naming D in a batch bundle's brief (`waves.conflict_map` is limited to the batch).
  
  `_on_a_line_next` (`flow.py:1228-1260`) says yes to every one of these. The case where B, built this run, becomes a finished seam in the re-run is caught by the edge check. I could not find a case where the guess says no but the real placement says yes.
- **Print order.** I tried name-hold, drop-hold, fold stop and base hold in different orders. Any later line that changes the set of re-runs calls `Reissue.delete_step` on every target in `dropping`, with no filter (`integrate.py:1692-1723`). Each drop line names every re-run known when it prints. So the union of all named lines still covers every re-run. I found no order that leaves a line unnamed.
- **Bookkeeping drift.** `_gone_branch` records `leave_out` before it raises. Every caller prints that error:
  - the carry's `skipped` reason (`flow.py:2050`, `:2085`);
  - the base hold (`flow.py:1375`);
  - the fold stop (`flow.py:3647`).
  
  So the shared record never holds an id that no printed line asked for.
- **Side effects of the new delete steps.** Deleting the run's own line does not orphan open PRs: stack-mode PRs target the real base (`publish.py:266`). Line names hash normalised ids (`integrate.batch_key`), so mixed `R`/`issue_R` forms from `reissue_batch` name the same line.
- **Carry restructure.** The carry now judges every target before folding any (`flow.py:1982-2028`). Nothing in the judging reads state that an earlier target's fold changes, and T3 (2964 tests) is green.

<!-- pdca:leaf-complete -->

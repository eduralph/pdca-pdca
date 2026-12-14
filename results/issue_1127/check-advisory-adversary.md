# Adversarial review: issue 1127 (flow holds a Do-named sibling)

**Verdict: refuted on one concrete path.** With `[driver].wave_mode = "none"`, a split child adopted after the naming that depends on B makes the run open B's `patch.diff` and `brief.md`. That breaks the success criterion ("that run never again reads B's files"). The rest of the design stood up to every attack listed at the end.

How I checked:
- **The red→green evidence holds.**
  - The suite runs 55/55 green on `$PDCA_TARGET`.
  - In `gate-logs/C4-verify.log`, 54 of 55 cells are red on the reverted tree. Only (g), the control, stays green, as the brief requires.
  - The 4 red-leg ERRORs come from production code reading B (`IsADirectoryError` / `UnicodeDecodeError` / `FileNotFoundError` on `issue_2/brief.md` and `issue_10/brief.md`). None is a harness or import fault.
- **Mutation testing.** I ran 39 single-hunk mutants on a scratch copy: 22 were caught, and 17 survived. The survivors are covered under findings 2 and 3.
- **Scratch cells.** I wrote extra cells that reuse the shipped `_Run` fixture and its (Z) hook.

## Findings

- NEEDS-HUMAN [impl] — **None-mode split adoption reads the held bundle.**
  - **Path:** after the naming, `flow._adopt_split_children` (`template/src/pdca_harness/flow.py:4096`) → `_reschedule` (`flow.py:3894`) → `waves.partition_schedulable` (`template/src/pdca_harness/waves.py:516`) → `never_land` (`waves.py:254-256`) → `_never_lands`. That function opens the prerequisite's `patch.diff` through `merged.has_patch(p)` (`waves.py:267`, before it asks `state.state` at `:269`). It then opens the prerequisite's `brief.md` through `brief.repo_target` / `onto_branch` (`waves.py:274-275`). None of these consult `hold`.
  - **Failing case:** the shipped `AChildAdoptedAfterTheNaming` cell (`template/tests/test_flow_forged_sibling_publish.py:984-1015`) with `self.cfg.wave_mode = "none"`. A=1 names B=2, and P=7 splits into C=5 with `Depends on: 2` (also `Depends on (merged): 2` and `Stacks on: 2`).
    - (Z) records 6 `open` events on `results/issue_2/patch.diff` and `results/issue_2/brief.md`, on MainThread, in all three variants.
    - The stack-mode and merge-mode controls record none.
  - **Why the cells missed it:** `never_land` runs only in none mode, and every adoption cell runs in stack mode. The brief lists `none` among the wave modes in scope.
  - **Claims this falsifies:**
    - `docs/04-do.md:1046-1047`: "the run reads, writes and decides nothing more from it".
    - The `waves.declared_deps` docstring (`waves.py:63`): "the one place a prerequisite edge is read". `never_land` reads `_DEP_FIELDS` itself.
    - The `hold.py:25` premise that every decision reads `state.state` first.
  - **Fix direction:** have `_never_lands` ask the hold (or `state.state`) before `has_patch` / `repo_target`, or make `never_land` skip a held prerequisite. Add the none-mode adoption cell.

- NEEDS-HUMAN [impl] — **The transitive "held with" rule has no cell that can fail.**
  - **Code:** the recursion at `template/src/pdca_harness/hold.py:198-199` (`or self._with(k, seen) is not None`) is what holds a dependent of a *held-with* bundle.
  - **Mutation:** deleting it leaves all 55 cells green.
  - **Concrete leak under that mutant:** B=10 in wave 0; C=15 `Depends on: 10` in wave 1; D=17 `Depends on: 15` in wave 2; A=20 (`Conflicts with: 17`) names B in wave 3. All are command-mode stand-ins, and every one before A is pushed.
    - With the recursion removed, `issue_17` is handed to **both** stack folds after the naming (`late_folds = [['issue_17'], ['issue_17','issue_25']]`), and it is missing from `holds`.
    - With the patch as shipped it is held (`holds['17'] = 'held with issue_15'`) and folded no more.
  - **Why it matters:** this is the iteration-9 carry-forward item 4 ("dependents accepted in an earlier wave that would otherwise go into later stack folds"). `ADependentAcceptedInAnEarlierWave` (`test_flow_forged_sibling_publish.py:1021-1063`) covers only a direct dependent.
  - **Same gap, smaller:** the fail-closed branch for a scheduled bundle whose brief did not read (`hold.py:193-194`, kept by the same carry-forward) also survives deletion with 55/55 green.
  - **Ask:** add a transitive accepted-earlier cell and an unread-brief cell.

- **Other hunks no cell can fail (advisory, P3):** these guards can each be deleted alone with 55/55 green:
  - the `_isolate` hold check (`flow.py:68-69`; `state.state` already answers HELD);
  - the `_publish_record` guards (`merged.py:309-310`, `publish.py:774-775`);
  - `hold.unheld` in `_known_targets` and `_fresh_plan_briefs` (`leaves.py:1668`, `:10529`);
  - the by-name progress check (`flow.py:4223`, `:4283`; it became redundant once the namer is stopped).

  They are reasonable as defence in depth, but the suite does not show that any of them is load-bearing. Any build-notes claim that one of them is "the one place" for its class of access is not backed by a failing cell.

- **Exponential hold query (P3, follow-up issue):** `Run._with` (`hold.py:182-207`) recurses through every dependency path with no memo. It runs on every `state.state` call while anything is held, whenever the queried bundle is not held.
  - Measured on `hold.Run` directly, with one unrelated named bundle:
    - 20 bundles, each depending on all earlier ones: 0.38 s per `cause()`;
    - 30 bundles, each depending on the previous two: 1.6 s per `cause()`.
  - Plans that dense are unusual, but the fix (memoise per query) is cheap.

## Attacks that failed

- **Exit code:** `results[A]` is A's state from before its Do, so the run exits 1.
- **Root case with two Dos:** the v8 fail-open is closed; the v8-style mutant is caught.
- **Lane threads:** they inherit the run's context, and the lane pool is the only thread spawn in `src/`.
- **In-flight beat (lanes = 2):** `driver.advance` dispatches nothing on HELD.
- **Drive claims:** they live under `process_dir`, outside every bundle.
- **Root scans:** the scans in `queue`, `record`, `act.frozen_bundles` and `gates.promotion_candidates` all call `state.state` first.
- **Same-wave snapshot:** `same_wave` is an unpruned tuple, but `_same_wave_siblings` filters it by state first (`flow.py:347-348`).
- **Late-rewrite check:** it iterates the pruned `accepted` list, not the `carried` keys.
- **End-of-run sweep:** it is given `[]`, not `None`, so it rediscovers no bundles.
- **In-run re-plan:** a bundle re-planned after the naming to `Depends on` / `Stacks on` B reads nothing of B. It is built from the edges it was scheduled with, as the brief prescribes.
- **Mutants caught:** each of the following was caught by at least one cell: root fail-open, the `_running` re-check, the CLI `is_cause` check, the sweep, base guards, `_child`, the empty edge set for out-of-run bundles, `_last`, the Act check, and each pruning list.
- **Pooled beat sweep:** the `_running(d)` re-check (`flow.py:1063`) is a state check in the pooled sweep, and the (m1) cell needs it. I judge it within the review bar, because it is the same check the serial sweep makes.
<!-- pdca:leaf-complete -->

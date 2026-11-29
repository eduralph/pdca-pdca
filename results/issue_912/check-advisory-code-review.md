# Advisory code review — issue #912 (squash-recovery-names-the-rerun-line)

Lens: bugs the patch adds, plus reuse/simplification. Line numbers are on the patched tree at `$PDCA_TARGET`.

**Overall:** I found no correctness bug in the production change. Things I checked that hold up:
- Record keys are all `(repo_spec, base)` from `publish._resolve_target` (`_runnable` `flow.py:1249`, carry `tgt` from `_fold_candidates`, `_gone_branch` `integrate.py:1835-1837`).
- Batch names are normalised the same way everywhere (`_bundle_name`, `batch_key`).
- The in-run fold passes no `skipped`, so a stop there always raises and gets printed (`flow.py:4283-4286`). That makes recording straight into the shared record safe.
- The carry's keep check (`flow.py:2644`) compares `str(exc)` with the stop's own message, so it is exact.
- `reissue_line` has no callers left on the old signature.
- Merge mode is unaffected, because `_uncounted_squash` returns "" outside stack mode (`flow.py:1601`).

C4 is red on the base for 15 legs, all on the intended assertion, and green with the fix.

Mutation probes (a scratch copy with one line removed, then `tests.test_stack_squash_merge` re-run): the new tests catch removal of
- the carry's `again` re-make loop (`flow.py:2650`),
- the conflict-edge and dependency-edge checks in `_rerun_puts_on_line`,
- the `but=None if counts` choice in `_gone_branch`,
- the carry's phase-2 `drop_on`,
- the `rerun.without and x != mine` clause,
- the unmerged hold's `lines_unchecked`.

Two lines were not caught:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:1781`: no test covers the `Stacks on` / `Onto branch` early return in `_rerun_puts_on_line`. I replaced it with `pass` and all 135 tests in `test_stack_squash_merge.py` still pass. This return is what makes a dependent with a stacked parent get the delete step when it has no edge into the re-run's batch. If it regresses, that dependent gets only "drop P, then re-run", which is the under-approximation the brief calls the defect. A leg is needed with D `Stacks on` (or `Onto branch`) and with no `Depends on` / `Conflicts with` edge to the re-run's batch, held for a never-counting squash-merged P, where an older line of the re-run's batch is on origin.
- `template/src/pdca_harness/integrate.py:1977-1980` (simplification): `Rerun.take` copies `said` and `says` from the copy. But every id the carry takes is then re-made by `again` (`flow.py:2650-2651`), which overwrites `said[name]`. The only other read of `rerun.said` is the `name not in rerun.said` guard (`flow.py:2644`), and that cannot see the same id from two targets. So the `said` copy has no effect: removing it changes no test result. It does no harm. Either drop it, or keep it and say in the docstring that it is there for the guard.
- `template/src/pdca_harness/flow.py:1410`, `:1427`, `template/src/pdca_harness/integrate.py:2055` (reuse): the same "capitalise the first letter of a clause" expression (`x[:1].upper() + x[1:]`) is written out three times. A small helper next to `all_or_none` would remove the copies. This is cosmetic.
- `template/src/pdca_harness/flow.py:1361` (note, not a defect): `rerun.name_too(carryable)` records ids in the shared record from a hold that offers "name them … or wait". From then on, every later line names both re-runs' lines (with and without the named ids). That matches the brief's all-or-none decision 2 and is fine under the union-only reading. I list it only so the human knows that a run with an `unmerged` hold now makes later squash messages longer.

The test helpers look sound. `LINE_NAME` skips bundle-base names: I checked it against `bundle_base_branch` output and it returns no match. `_every_step` fails closed as the brief requires. No test imports a symbol the patch adds.

<!-- pdca:leaf-complete -->

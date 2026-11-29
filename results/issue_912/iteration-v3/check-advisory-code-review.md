# Advisory code review — issue #912 (squash-recovery-names-the-rerun-line)

Lenses: bugs the patch introduces, and reuse / simplification / efficiency. Line numbers are
on the patched target at `$PDCA_TARGET`. I found no logic bug in the production change. I
traced the shared record (`integrate.Rerun`) through all four places that write to it: the
carry, the `_runnable` hold, the in-run fold stop and the own-base build stop. In each place
an id goes into the record only next to a message that is printed. The in-run fold passes
`skipped=None`, so a gone-branch stop always re-raises and gets printed
(`integrate.py:701-703`). A carry stop is taken from its copy only while its message still
stands, and `again` then rebuilds it from the full record. The gates are green: C4 is red
before the fix and green after, and T3 passes with 3043 tests.

- NEEDS-HUMAN [impl] — `template/tests/test_stack_squash_merge.py:554` builds
  `integrate.Rerun(batch)` and calls `rerun.drop_on(...)`. `:566-567` then checks the private
  `rerun.drops` dict. The brief's test rule says "import only modules, never a symbol the
  change adds". On the base this test fails with `AttributeError: module
  'pdca_harness.integrate' has no attribute 'Rerun'` (`gate-logs/C4-verify.log:327`) instead
  of failing on what it checks. It is the only C4 red-run ERROR. Every other new leg fails on
  "built on … which lacks <merge>". The test also ties itself to the record's internal
  layout. Fix: drive the two-repo case through `flow`, or, since the fixture has one origin,
  check only the printed message. Drop the `rerun.drops` assertion. If the test has to seed
  the record, say in build-notes that it breaks the import rule.

- `template/src/pdca_harness/flow.py:1406-1427` (the `stale` and `elif reruns` branches of
  `_runnable`), `integrate.py:2046-2055` (`lines_unchecked`) and `integrate.py:2014-2028`
  (`reissue_line`) each build their own "delete X and Y on origin if it is / they are there"
  sentence. Each handles singular vs plural by hand and uses the same
  `f"{s[:1].upper()}{s[1:]}"` capitalising trick (`flow.py:1410`, `:1427`;
  `integrate.py:2055`). One small helper for "name these lines to delete" plus one
  capitalise helper would cut about 20 lines and stop the three wordings from drifting
  apart. `_every_step` reads branch names by pattern, so the tests would not catch a wording
  drift. Simplification only, not a defect.

- `template/src/pdca_harness/integrate.py:1896-1985` (`Rerun`): the record keeps message
  closures (`says`) and their last output (`said`) next to the plain data (`without`,
  `named`, `drops`). It needs the closures so `_carry_finished` can rebuild a carry-fold stop
  after all folds finish (`flow.py:2650-2651`). That use stays inside the carry. In-run and
  own-base stops write `says`/`said` into the run's record, and nothing reads them back. A
  carry-local map of `name → say` would keep `Rerun` as plain data. Optional cleanup, no
  behaviour change.

- `template/src/pdca_harness/flow.py:1768-1788` (`_rerun_puts_on_line`) reads every batch
  member's brief (`waves.conflict_map` over `[d, *others]`) once per line candidate per held
  dependent. It only runs on the squash-hold path, behind `now or …`, which skips it in the
  common case. The cost is negligible, so no change is needed.

The diff is otherwise clean on both lenses. I found no off-by-one, leaked resource, or
missed error path. The `_carry_finished` loop split keeps the per-target `why`/`causes`
dicts by reference (`flow.py:2584`, used again at `:2650`), so the in-place updates in step 3 reach
the prints in step 4. `partners` moved from per-target to shared, which is safe because
bundle names are unique across targets.

<!-- pdca:leaf-complete -->

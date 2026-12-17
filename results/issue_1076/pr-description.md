## Summary
**User impact:** you should see no difference in what any command does. The
cost falls on maintainers: the code that finds and counts the harness's leftover
working trees is meant to be lightweight, but using it also loaded the large
model-running and publishing code.

This PR moves the few small helpers that code needs into their own modules, so
it no longer pulls in the rest.

**Depends on #1203** (#1195), which adds the `publisher_confine` module used
here. Please merge that first.

Reported in [#1076](https://github.com/eduralph/pdca-harness/issues/1076).

## What to look at
This is an import-structure change. The moved functions keep their code, and the
places they came from still offer them under the same names. What `sweep`
removes or keeps is unchanged.

To try it:

```
cd template && PYTHONPATH=src python3 -c "import sys, pdca_harness.sweep; \
print('pdca_harness.leaves' in sys.modules, 'pdca_harness.publish' in sys.modules)"
```

It prints `True True` without this change and `False False` with it.

The scope is narrow. The `doctor` command as a whole still loads `leaves` for
its own leaf checks, and a full sweep over real lanes can still reach it.

## Root cause
`sweep` imported `leaves` directly, and also reached it through `integrate`,
which imports `publish`, which imports `leaves`. Separately,
`sweep.target_checkouts` imported `publish` on every call for two small target
helpers, so both of `doctor`'s footprint probes loaded it even with no target to
resolve.

## Fix
- New `targets.py`: `_resolve_target`, `_slugify` and `_checkout_path`, moved
  from `publish.py`, which imports them back.
- New `integ_tree.py`: `INTEG_INFIX` and `integ_lock`, moved from
  `integrate.py`, which imports them back.
- `sweep.py` uses those two modules and `publisher_confine`, and no longer
  imports `leaves`, `integrate` or `publish`.
- `doctor._footprint_counts` takes `INTEG_INFIX` from `integ_tree`.

One consequence for tests: patching `integrate.integ_lock` or
`publish._resolve_target` no longer affects `sweep`. Patches of
`integrate.integ_lock` still reach `fold` and the re-gate.

## Verification
All paths are under `template/`.

- **Claim:** importing `sweep` loads neither `leaves` nor `publish`.
  **Checked:** `src/pdca_harness/sweep.py:47`, the only sibling-module import
  besides `config`.
- **Claim:** target lookup and both footprint probes stay light too.
  **Checked:** `src/pdca_harness/sweep.py:76-86` and
  `src/pdca_harness/doctor.py:94-102`.
- **Claim:** existing callers and patch points of the old homes still work.
  **Checked:** `src/pdca_harness/publish.py:43` and
  `src/pdca_harness/integrate.py:97` bind the same objects, not copies.
- **Test:** `tests/test_sweep_import_light.py` runs each probe in a fresh
  interpreter and checks both its result and the modules loaded. It fails
  without the change and passes with it.
- **Existing behaviour:** `tests/test_sweep.py` passes unmodified, including
  publisher-copy removal and integration-tree locking. The root and offline
  driver suites pass.

Fixes #1076

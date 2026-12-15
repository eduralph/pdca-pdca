## Summary
**User impact:** Nothing changes for people running the tool. The affected group
is contributors and security reviewers: the code that keeps the publish step away
from forge logins and git credentials was buried in one huge file, so checking
that it is safe meant reading, or loading, far more than it needed.

This PR moves that code into a file of its own, with no change in behaviour or
messages.

Reported in [#1195](https://github.com/eduralph/pdca-harness/issues/1195).

## What to look at
The new file `template/src/pdca_harness/publisher_confine.py`. Apart from the
imports and a short docstring at the top, it is the old code moved verbatim.
`leaves.py` loses that code and imports it back.

To try it: run `cd template && PYTHONPATH=src python -m unittest
tests.test_publisher_confine_boundary`. On the base commit all 7 tests fail.
With this change they pass.

## Root cause
The publisher's environment scrub, git-version refusal and no-remote copy of the
target were defined in `leaves.py` (base `leaves.py:11147-11621`), and
`_primary_checkout` was defined at base `leaves.py:1627`. `sweep.py:45` imports
all of `leaves` only to read `PUBLISH_COPY_INFIX`, `PUBLISH_COPY_MARKER` and
`_remove_publisher_copy`.

## Fix
- New `template/src/pdca_harness/publisher_confine.py` defines all 18 names:
  the 17 from the cluster plus `_primary_checkout`. The #931/#932 trust-boundary
  comment moves to its head, and `leaves.py` keeps a one-line pointer at the old
  spot.
- `_primary_checkout` moves with them, so the target-resolution rule has one
  copy. It keeps its function-level `from . import publish`.
- `leaves.py` imports all 18 names (`leaves.py:76-86`). The 11 it does not call
  are re-exports, so `leaves.<name>` still resolves for every existing caller.
- `docs/03-plan.md:508-511` names the new file for the drop lists.
- `sweep.py`, `integrate.py`, `run_publish`, `_publish_prompt` and `_stub_publish`
  are untouched. No existing test changes.

## Verification
- **Claim:** `publisher_confine` defines all 18 names. `leaves.py` has no
  top-level definition of any of them, only imports.
  - **Checked:** `template/src/pdca_harness/publisher_confine.py:43-553`, and the
    import at `template/src/pdca_harness/leaves.py:76-86`.
  - **Test:** `test_the_module_defines_every_name_of_the_cluster` and
    `test_leaves_binds_none_of_them_but_by_importing_them` in
    `template/tests/test_publisher_confine_boundary.py` fail pre-fix and pass
    post-fix.
- **Claim:** each `leaves.<name>` is the new module's own object, so callers such
  as `sweep.py:120,133,334` still get the moved code.
  - **Test:** `test_each_leaves_name_is_the_modules_own_object` covers all 18
    names. It does not depend on `sweep`, so a later switch of `sweep.py` to
    direct imports needs no test change.
- **Claim:** the new module never reaches `leaves`, even lazily, and imports
  `publish` only inside functions.
  - **Checked:** the lazy imports are at `publisher_confine.py:304` and `:545`
    of the patched file. The new module has no import of `leaves`.
  - **Test:** `test_its_source_never_reaches_leaves_not_even_lazily`,
    `test_nothing_it_runs_at_load_imports_publish` and
    `test_a_fresh_import_loads_neither_leaves_nor_publish`. A self-test,
    `test_the_audit_catches_a_leaves_import_in_every_function`, adds each of 16
    ways of reaching `leaves` to every function and checks the audit reports it.
- **No regression:** the existing publisher, sweep and provenance suites pass
  (205 focused tests). The full suite's remaining failures reproduce identically
  on the base: a sandbox that forbids Unix sockets, and a bwrap ownership check.
  The new test passes on Python 3.11 to 3.14.

Fixes #1195

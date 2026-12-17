## Summary
**User impact:** nothing changes in how a run behaves or what it prints. The
problem is for people maintaining the harness: the safeguards that stop a
builder from planting files among its results, or from pointing git somewhere
else, were buried in one very large file and could not be reviewed or tested on
their own.

This PR moves those safeguards, unchanged, into a module of their own.

Reported in [#1197](https://github.com/eduralph/pdca-harness/issues/1197).

## What to look at
- The new module, `do_safety.py`. It holds the protection of the result bundle
  while the builder runs, the copying in of the builder's output, and the git
  checks on the checkout the builder edits. It is meant to read as a straight
  move out of `leaves.py`.
- What stays in `leaves.py`: deciding when and how the builder is launched, and
  reporting a failed run.
- One rule changes for test authors. To replace a function that is called from
  inside the new module, patch it on `pdca_harness.do_safety`, not on `leaves`.
  A patch left on `leaves` would silently stop taking effect.
- To try it, run `test_do_safety_boundary` and `test_evidence_provenance` from
  `template/tests`.

## Root cause
The input hold, copy-in, audit, scrub and git-link checks grew inside
`leaves.py` next to the code that launches the leaves. Nothing separated the
safety rules from their callers.

## Fix
- `template/src/pdca_harness/do_safety.py` (new) takes 106 top-level
  definitions from `leaves.py`, their code unchanged. It has no `import` of
  `leaves`.
- `leaves.py` imports all 106 back, so existing `leaves.<name>` readers keep
  working, including `worktree.py`.
- `test_evidence_provenance.py` has one `mock.patch` retargeted to the new
  module, because the caller of `_copy_in` moved. Its assertions and inputs are
  unchanged.

Two limits, neither changed by this move:
- The independence from `leaves` holds at import time. At run time,
  `_lane_expected` calls into `worktree`, whose existing lazy import of
  `publish` loads `leaves`.
- The new boundary test checks `import` statements and what a fresh interpreter
  loads. It would not catch an `importlib` call written inside a function.

## Verification
- **Claim:** the moved names are defined in the new module and no longer in
  `leaves.py`, and the launch helpers stay.
  **Checked:** `template/tests/test_do_safety_boundary.py:135-148` checks both
  lists by name.
- **Claim:** the code moved without edits.
  **Checked:** the syntax trees of all 106 definitions match the originals, and
  the definitions left in `leaves.py` are unchanged.
- **Claim:** importing the new module does not load `leaves`.
  **Checked:** `template/tests/test_do_safety_boundary.py:150-162`.
- **Claim:** old names resolve to the same objects, `DoRefused` included.
  **Checked:** `template/tests/test_do_safety_boundary.py:164-178`; the existing
  readers are at `template/src/pdca_harness/worktree.py:243-245`.
- **Claim:** patches still intercept, both for callers that moved and for callers
  that stayed.
  **Checked:** `template/tests/test_do_safety_boundary.py:180` onward, and
  `template/tests/test_evidence_provenance.py:480`. Pointing that patch back at
  `leaves` makes the test fail with `DoRefused not raised`.
- **Test:** `template/tests/test_do_safety_boundary.py`: all 8 tests fail
  without the change and pass with it.
- **Suites:** render/update-compat (61 tests) passes; the offline driver suite
  (4101 tests, 5 skipped) passes.

Fixes #1197

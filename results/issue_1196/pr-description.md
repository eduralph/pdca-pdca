## Summary
**User impact:** nothing changes for people running the harness. The cost fell on
maintainers: the rules that keep the review leaves away from your credentials were
buried in one very large file, so a change to them was hard to review or test on
its own.

This PR moves those rules into a module of their own,
`pdca_harness.leaf_confine`. It is a move only: what is denied, how a leaf is
started and the messages printed all stay the same.

Reported in [#1196](https://github.com/eduralph/pdca-harness/issues/1196).

## What to look at
- **The new module** holds the confinement rules for the review, advisory and
  plan-advisory leaves. The code below its imports is carried over unchanged, so
  the diff is large but there is little new to read.
- **One function stays behind.** The step that records a leaf the harness refused
  to start remains with the code that runs the leaves, although the issue's text
  includes it in the move. Moving it would have dragged unrelated helpers along.
- **Test patching changes.** A test that replaces a function called from inside
  the new module must now replace it there. Four existing test patches are
  retargeted for this, with their inputs and assertions unchanged.
- **One limit of the new comment in `leaves.py`.** A few moved names are called
  from both modules (for example `_unconfinable_argv`). Replacing one of those
  everywhere takes a patch on both modules. No current test does this.
- **Order.** This was written and tested on top of the publisher confinement move
  (#1195). That change should land first.

To try it, from `template/`:
`PYTHONPATH=src python3 -m unittest tests.test_leaf_confine_boundary`

## Root cause
The confinement policy grew inside `leaves.py`, next to the prompts and leaf
runners. Its only ties back to the rest of that file were in the runner-side
function `_confine_and_seed`, so the rest could be separated cleanly.

## Fix
- `template/src/pdca_harness/leaf_confine.py` (new): the 68 top-level names of the
  confinement cluster, moved verbatim, plus a module docstring and imports.
- `template/src/pdca_harness/leaves.py`: removes those definitions and imports all
  68 names back. `_confine_and_seed` and its helpers are untouched.
- `template/tests/test_driver_slice.py`, `template/tests/test_plan_advisory.py`:
  four `mock.patch` targets now name `leaf_confine` and drop `create=True`, so a
  mistyped target raises. Two adjacent comments are updated to match.

## Verification
- **Claim:** the policy is defined in its own module and `leaves.py` defines none
  of it.
  **Checked:** `template/tests/test_leaf_confine_boundary.py:108-118`.
- **Claim:** the dependency runs one way.
  **Checked:** `test_leaf_confine_boundary.py:120-132`: no import in the new
  module names `leaves`, and a fresh interpreter importing it does not load
  `pdca_harness.leaves`.
- **Claim:** existing `leaves.<name>` references still work.
  **Checked:** `template/src/pdca_harness/leaves.py:80-100`, and
  `test_leaf_confine_boundary.py:134-138` compares all 68 objects by identity.
- **Claim:** patches still intercept the calls they are meant to.
  **Checked:** `test_leaf_confine_boundary.py:140-173`. Each of the four
  retargeted patches, pointed back at `leaves`, makes its test fail.
  `test_plan_advisory.py:142` stays on `leaves`, because both callers of the
  function it patches are still there (`leaves.py:6240` and `:8085`).
- **Test:** `template/tests/test_leaf_confine_boundary.py`. All 7 tests fail with
  the production change reverted and pass with it.
- **Suites:** the root and offline driver suites pass, as do the docs lint and the
  site render and link audit.

Fixes #1196

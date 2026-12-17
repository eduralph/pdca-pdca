# Adversarial review: #1196 `leaves-leaf-confine-module`

Verdict: **could not refute.** I tried to break the evidence, the move and the retargets.
Every attempt failed. The only findings are a P3 comment nit and a hazard that no test or
code path hits today. Neither is a NEEDS-HUMAN item.

## Attacks on the evidence (could not refute)

- **The red leg is real and fails the way the brief says** (`gate-logs/C4-verify.log:141-467`).
  All 7 tests in `template/tests/test_leaf_confine_boundary.py:108-169` fail with an
  assertion, not an import error. That includes `:116`, which lists the 68 names `leaves.py`
  still defines. The 4 retargeted patches fail at runtime, inside `mock._patch.__enter__`
  (`AttributeError: module 'pdca_harness' has no attribute 'leaf_confine'`), not when the
  file loads, so C4 does not become 77.
- **I reproduced the green leg myself.** I ran `test_leaf_confine_boundary`,
  `test_driver_slice`, `test_plan_advisory`, `test_publisher_confine_boundary` and
  `test_doctor` (doctor reads `leaves._check_leaf_confinement` and `leaves._unconfinable_env`
  at `template/src/pdca_harness/doctor.py:258,350`) on a scratch copy of the patched tree:
  264 tests, OK. T3 ran the full suites: `gate-logs/T3-suite.log:93,3890-3892`, 61 root tests
  and 4093 driver tests, OK.
- **The retargets are load-bearing, shown empirically.** I pointed
  `template/tests/test_driver_slice.py:1842`, `:2143`, `:2145` and
  `template/tests/test_plan_advisory.py:427` back at `pdca_harness.leaves.<name>`. `leaves`
  still holds the imported binding, so no `create=True` is needed. Result: the 4
  `table='refused'` subtests of `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned`,
  `test_a_seed_that_fails_while_building_the_deny_is_a_failed_seed_too` and
  `test_a_plan_seed_that_fails_while_building_the_deny_takes_the_same_fallback` all FAIL:
  the injected fault never reaches the code. Each retarget is therefore needed, and the
  retargeted tests can fail. None of them is a tautology.
- **The tests run the production code, not a copy.** `test_leaf_confine_boundary.py:100-106`
  finds the module with `importlib.util.find_spec` and imports it from `src/`. `:162-169`
  drives the real `leaves._confine_and_seed`. `:147-149` drives the real
  `leaf_confine._carry_operator_denies`. C5's claim holds.

## Attacks on the fix (could not refute)

- **The move changes no code.** The removed block, HEAD `template/src/pdca_harness/leaves.py:8049-9385`,
  is identical line for line to `template/src/pdca_harness/leaf_confine.py:43-1377`. The only
  difference is the trailing blank lines. Messages, `except` breadth and the deny contents
  are unchanged.
- **No moved name is left unresolved.** An AST pass over `leaf_confine.py` finds no
  undefined free name. Its only imports are stdlib, `families`, `state` and `config`
  (`leaf_confine.py:29-40`). The cluster really had no leaves-internal dependency except
  through `_confine_and_seed`, which stays (`leaves.py:8074`).
- **The name sets match.** The 68 top-level names in the HEAD range equal the 68 that
  `leaf_confine.py` defines. They also equal the 68 that `leaves.py:80-100` imports and the
  test's `MOVED` list. `leaves.py` defines none of them, and nothing rebinds one through a
  `global`.
- **The two import blocks don't collide.** `leaf_confine` and `publisher_confine` share no
  top-level name, and no name in `leaves.py` is bound by more than one import. The new block
  at `:80` therefore cannot shadow, or be shadowed by, the one at `:104`.
- **No other patch seam was silently orphaned.** I searched the whole repo for
  `patch.object(leaves, "<moved>")`, `"pdca_harness.leaves.<moved>"`, `leaves.<moved> =`,
  `setattr(leaves`, `patch.multiple(leaves` and patches on `leaves.{os,sys,shutil,Path,state,families}`.
  The only hit is `template/tests/test_plan_advisory.py:142` (`_seed_sandbox_settings`).
  Both of that function's callers stay in `leaves` (`leaves.py:6240`, `:8085`), so the
  patch still intercepts them, as the brief says. Variable-name patches at
  `test_leaf_workspace_admission.py:1533`, `test_evidence_provenance.py:222` and
  `test_do_input_hold.py:320` target names that did not move.
- **No source-scanning test lost coverage.** No test reads the text of `leaves.py` to assert
  an absence (for example with `inspect.getsource(leaves)`), so no such guard quietly lost
  the 1335 moved lines.

## Residual observations (P3, not NEEDS-HUMAN)

- **The new comment's patching rule is incomplete for names called from both modules**
  (`template/src/pdca_harness/leaves.py:76-79`). The comment says "A name a function there
  calls is patched there (`pdca_harness.leaf_confine.<name>`), not on this module". That is
  incomplete for the 7 moved names that still have callers on both sides. Example:
  `_unconfinable_argv` is called from `leaf_confine.py:1010` (`_check_leaf_confinement`)
  and from `leaves.py:5607` (builder admission) and `:8537` (complement pick). Before the
  move, one patch on `leaves` reached all three callers. Now a patch on either module
  reaches only that module's callers. The same holds for `_unconfinable_env`
  (`leaf_confine.py:1023` and `leaves.py:5715`) and for `_quoted`, `_value`, `_rule_path`,
  `_names_claude_code` and `_LEAF_VALUE_KEYS`. No current test patches any of these, so
  nothing is broken. The comment should say that a name with callers on both sides needs a
  patch on both modules. Per the rubric this P3 gets a follow-up issue, not a rebuild.
- **The negative assertion at `template/tests/test_plan_advisory.py:142`** (`seed.assert_not_called()`
  on `leaves._seed_sandbox_settings`) can no longer see a regression introduced inside the
  moved `_seed_plan_sandbox_settings` (`leaf_confine.py:1320`). Before the move it could.
  This is unlikely, because that function has no `cfg` to pass to `_seed_sandbox_settings`.
  The more likely regression, a call added in the runner at `leaves.py:9382`, is still
  caught. The brief deliberately leaves this line untouched, so there is nothing to fix
  here. It is recorded only so the seam is known.

## On the verdict

- **I found no unwarranted claim in `check-gates.json`.** C4 pass, C5 pass and T3 pass are
  each backed by the frozen logs and by my own runs. T4 is `deferred`, which is honest. The
  brief's own NEEDS-HUMAN item, whether #1059's relaxation of #505's "green unmodified"
  still stands, is already open for sign-off. I add no second tag for it. My evidence for
  that decision: the 4 changed lines are the minimum, because each one, left on `leaves`,
  turns its test red.

<!-- pdca:leaf-complete -->

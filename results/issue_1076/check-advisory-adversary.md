# Check advisory: adversary (issue 1076 / sweep-import-light)

**Result: I tried to refute the evidence, the fix and the verdict, and could not.** None of the bullets below is a NEEDS-HUMAN item. Each one records an attack I ran and why it failed.

## The evidence (red→green)

- `template/tests/test_sweep_import_light.py:102-151`: **I re-ran both legs myself.** On the patched target the test gives `Ran 6 … OK`. On a pre-fix copy (`git archive HEAD template/src`, which already has #1195's `publisher_confine`, plus the new test) it gives `FAILED (failures=7)`. That matches `gate-logs/C4-verify.log`.
  - The four tests on the main path fail with `AssertionError: 'pdca_harness.leaves' unexpectedly found`. So the red is a real assertion, not an import error, as the brief's falsifiability clause requires.
  - Only the `targets`/`integ_tree` subtests and the rebinding test fail on `ModuleNotFoundError`, and only inside the child process.
- `template/tests/test_sweep_import_light.py:107`, `:116`: **I checked that each path is caught on its own** with two mutants of the patched tree:
  - M1 puts `from . import publish` back at the top of `sweep.target_checkouts`. The `target_checkouts`, `_footprint_counts` and `_space_roots` tests go red.
  - M2 adds `integrate` back to the lazy import in `doctor._footprint_counts`. Only the footprint test goes red.
  - The tests therefore catch each of the three paths separately. Restoring just one hunk is enough to turn them red.
- `template/tests/test_sweep_import_light.py:86-95`: **I tried to show the test checks a copy rather than production, and it does not.**
  - The child process imports `pdca_harness` from `PYTHONPATH=<this checkout>/src`, with every `PDCA_*` variable removed.
  - It then asserts that `pdca_harness.__file__` lives in the package `find_spec` located (`:95`).
  - The `C5-prod-path` "unverifiable" row is a false alarm caused by the design: the test runs production in a fresh interpreter on purpose, so this process never imports `pdca_harness`.
- `template/tests/test_sweep_import_light.py:116-140`: **I looked for a test that passes for the wrong reason.** Each probe checks a concrete result as well as the absence of the heavy modules:
  - `target_checkouts` must return `[checkout]`;
  - the footprint count must be `[1, 1, 0]`, so the integration tree is found through `integ_tree.INTEG_INFIX`;
  - `_space_roots` must ask about `[root, checkout.parent]`.
  
  An empty run cannot pass, because `_resolve_target` and `_checkout_path` have to run for these values to come out.

## The fix

- `template/src/pdca_harness/targets.py:21-49`, `template/src/pdca_harness/integ_tree.py:20-57`: **I tried to find drift in the moved code.** I diffed the removed lines (`publish.py`, `integrate.py`) against the added ones mechanically. Apart from the module docstrings and the comment/docstring cross-references (`fold` → `integrate.fold`, `IntegrationError` → `integrate.IntegrationError`, and the lazy-import reason), every line is identical.
- `template/src/pdca_harness/targets.py:8-9`, `template/src/pdca_harness/integ_tree.py:10`: **I tested each module docstring's claim about its imports in a fresh interpreter.**
  - Importing `targets` loads only `{brief, config}`.
  - Importing `integ_tree` loads nothing from the harness.
  - Actually taking `integ_lock` adds only `{config, lane, worktree}`.
  - Importing `sweep` loads `{brief, config, hold, integ_tree, lane, publisher_confine, sweep, targets, worktree}`, with no `leaves` and no `publish`.
- `template/src/pdca_harness/publish.py:43`, `template/src/pdca_harness/integrate.py:97`: **I looked for broken patch points.**
  - No test or production code patches the globals the moved functions read (`publish.brief`, `publish.re`, `integrate.worktree`). A grep across `template/tests`, `tests` and `tools` finds nothing.
  - Patches of `integrate.integ_lock` (`test_integrate.py:247`, `:279`, `:309`; `test_integrate_stack_bases.py:1339`), `gates.py:512` and `mock.patch("pdca_harness.publish._resolve_target")` (`test_rubric.py:280`) still reach their targets.
  - There is one real change in behaviour. A patch of `integrate.integ_lock` or `publish._resolve_target` no longer reaches `sweep` (`sweep.py:81`, `:357`). Nothing depends on that, and the brief only requires that `fold` is still intercepted.
- `template/src/pdca_harness/sweep.py:47`: **I looked for leftover references and name clashes.**
  - `sweep.py` and `doctor.py` no longer reach `integrate.`, `leaves.` or `publish.` attributes except in comments, and nothing reads `sweep.integrate`, `sweep.leaves` or `sweep.publish`.
  - No local variable or parameter named `targets` or `integ_tree` hides the new module names.
  - `publish.py` still uses `re`, and `integrate.py` still uses `contextlib`. The `_slugify` re-export is needed by `triage.py:117`.
- `template/tests/test_sweep.py:270-287`: **I checked that sweep's integration-tree lock still works for real.** This existing, unmodified test takes the real `.lock` sidecar and checks that `sweep` leaves a busy tree alone, then removes it once the lock is released. It passes, and so do 418 related tests (`test_sweep*`, `test_integrate*`, `test_doctor*`, `test_rubric`, `test_publish_slice`, `test_publisher_confine_boundary`, `test_gate_input_integrity`). T3's 4092-test driver suite also passed (`gate-logs/T3-suite.log`).

## The verdict

- `check-gates.json` (C4 row): **No claim looks unwarranted.** C4's "red without the fix, green with it" matches what I reproduced.
- I kept two observations out of NEEDS-HUMAN on purpose:
  1. The light-module test (`test_sweep_import_light.py:142`) checks `targets` and `integ_tree` only when they are imported and through the three named probes. A later lazy `from . import publish` inside `integ_tree.integ_lock` would not be caught, unlike #1195's source audit in `test_publisher_confine_boundary.py`. That would only matter for a future regression. It is not a defect of this diff, and the brief explicitly does not claim a full `sweep()` run.
  2. The whole `pdca doctor` command still loads `leaves` through its deliberate leaf probes (`doctor.py:82`, `:248`, `:267`, `:348`, `:544`). So no user-facing command gets lighter, and the gain is structural (#505 §1). The brief already rules this out of scope, and the human set the labels to "no user-visible impact" on 2026-12-15.

<!-- pdca:leaf-complete -->

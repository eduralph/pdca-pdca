# Adversarial review — issue 1197 (`leaves-do-input-safety-module`)

**Verdict: I could not refute the move.** I re-ran the evidence and attacked the patch seams, the closure and identity of the moved code, and the one-way dependency. The only things I found are two P3 gaps in what the new test guards. Neither is a defect in the moved code.

## Findings

- NEEDS-HUMAN [impl] — P3, the "never imports `leaves`" test is weaker than the repo's own audit. `template/tests/test_do_safety_boundary.py:104-111` (`_names_leaves`), used at `:150-153`, only sees `import` / `from … import` statements, and the fresh-interpreter test at `:155-162` only sees what runs at load time. I appended a function body holding each lazy form to `do_safety.py`'s source and ran it through `_names_leaves`. It caught `from . import leaves` and missed all 6 of the others:
  - `importlib.import_module('pdca_harness.leaves')`
  - `importlib.import_module('.leaves', __package__)`
  - `__import__('pdca_harness.leaves', …)`
  - `sys.modules['pdca_harness.leaves']`
  - `pkgutil.resolve_name('pdca_harness.leaves:do_build')`
  - `exec('from pdca_harness import leaves')`

  With any of them inside a function, both tests stay green, even though the brief's criterion is "the module source names `leaves` in no import". The repo already has the stronger audit, with a self-test that proves it catches every form: `_REACHES_LEAVES` / `_reaches` in `template/tests/test_publisher_confine_boundary.py:70-87,113`. The new test copies the weaker #1196 form instead (`template/tests/test_leaf_confine_boundary.py:88`). The code as it stands is clean: `do_safety.py` names `leaves` only in docstrings and in the `leaves:` message prefix. Fix: reuse `_reaches` plus the probe list here. Under the rubric's P3 rule, a follow-up issue number also settles it.
- NEEDS-HUMAN [human] — P3, "never depends on `leaves`" holds at load time only. `template/src/pdca_harness/do_safety.py:1158-1161` (`_lane_expected`) calls `worktree._target`. That function imports `publish` lazily (`template/src/pdca_harness/worktree.py:762`), and `publish` imports `leaves` at module level (`template/src/pdca_harness/publish.py:34`). I reproduced it:
  - After `import pdca_harness.do_safety` in a fresh `-I` interpreter, `'pdca_harness.leaves' in sys.modules` is `False`.
  - After calling `do_safety._lane_expected(d, SimpleNamespace(worktree=True))`, it is `True`.

  The reverse seam also remains: `worktree.py:243-245` still imports `leaves` lazily to read `_settings` / `_CONFIG_READ_MAX`, which now live in `do_safety`. The brief puts repointing it out of scope. A `mock.patch("pdca_harness.do_safety._settings")` will therefore not reach worktree's `_lane_settings_ok`, and a patch on `leaves._settings` will not reach the callers inside `do_safety`. The diff did not create any of this: it is the existing worktree↔publish↔leaves cycle. The criterion as written (a fresh-interpreter import) is met, and the #1195 precedent is also load-time-only. A human should decide whether the #505 §1 invariant ("can be tested apart from the leaf logic") is satisfied by load-time independence, or whether this needs a follow-up issue.

## Refutation attempts that failed (evidence holds)

- **Red→green, re-run myself.** I took the pre-fix source with `git archive HEAD template/src` and ran the new test file against it: 8 of 8 fail on assertions (`F`, no `E`), which matches `gate-logs/C4-verify.log`. On the patched tree, `tests.test_do_safety_boundary` plus `tests.test_evidence_provenance` gives 56 OK.
- **The retarget carries the load.** I pointed `template/tests/test_evidence_provenance.py:480` back at `mock.patch.object(leaves, "_copy_in", …)` (no `create=True`) in a scratch copy. It FAILS with `DoRefused not raised`, so the string-form retarget is required. That one-line change is the only edit to an existing test in the diff.
- **No behaviour change.** All 106 moved top-level definitions in `do_safety.py` are AST-identical (`ast.dump`) to their originals in base `leaves.py`. Every definition left in `leaves.py` is unchanged. `do_safety.py` defines no other names.
  - The Move list equals the 93 top-level names in base `leaves.py:3379-5413` minus the 7 Stay names, plus the 13 named earlier ones. Nothing in that range was missed.
  - The `leaves:` message prefix is kept (`do_safety.py:110`, `:397`, `:1012`, …).
- **The moved set is closed.** A `symtable` pass over `do_safety.py` finds no unresolved global name, so no moved function still reaches a name that stayed in `leaves`.
- **No patch went silently dead.** I did an AST scan of every `mock.patch.object` / `patch.multiple` / `setattr` / string `mock.patch` / `leaves.<x> =` in `template/tests` and `tests`. It finds 11 static patches on moved names (`_take_hold`, `_new_output_dir`, `_bundle_listing`, `_git_links`). Every caller of those names is still in `leaves` (`leaves.py:2683`, `:5519`, `:5569`, `:5578`, `:5611`, `:5615`), so each patch still intercepts. The dynamic `patch=` helpers only pass `_invoke` / `_invoke_leaf_resilient`, which did not move. There is no `global` rebinding of a moved name in either module.
- **Module identity.** `DoRefused.__module__` is now `pdca_harness.do_safety`. Nothing in `src` reads `__module__` / `__qualname__` or pickles the moved classes. `leaves.DoRefused is do_safety.DoRefused`, which the test asserts.
- **Gate rows.** C4, T3 (4101 tests OK, 5 skipped) and host-ci-docs are consistent with their logs. C5 is true: the new test imports `pdca_harness`. I found no `check-gates.json` claim that is unwarranted.
<!-- pdca:leaf-complete -->

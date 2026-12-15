# Advisory code review: issue_1195 (leaves-publisher-confine-module)

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on `$PDCA_TARGET` (pre-fix base `cb43aad` with the patch applied in the working tree).

**Verdict: clean on both lenses. No NEEDS-HUMAN items.**

What I checked:

- **The move is verbatim.** I extracted the removed lines of `leaves.py` and the added lines of `template/src/pdca_harness/publisher_confine.py` from `patch.diff` and diffed them. The only differences are the new module docstring, the import block (`publisher_confine.py:24-36`) and the position of `_primary_checkout` (`publisher_confine.py:90-116`, now after the constants and not before the banner). No code or message text changed, which matches the brief.
- **No dangling names.** An AST pass over `publisher_confine.py` finds no loaded name that the module leaves unbound, so nothing in the cluster still depends on a `leaves` global. The one cross-cluster call, `_publisher_copy` → `_primary_checkout` (`publisher_confine.py:324`), now resolves inside the module. `_primary_checkout` keeps its lazy `from . import publish` (`publisher_confine.py:109`), and that still matters: `publish` → `leaves` → `publisher_confine` would cycle at load.
- **`leaves` callers are unchanged.** `_bundle_targets` and its sibling (`leaves.py:1640`, `leaves.py:1667`) and `run_publish` (`leaves.py:11116`, `_publisher_drop_keys()`) resolve through the re-export at `leaves.py:76-83`. Every stdlib import in `leaves.py` (`contextlib`, `stat`, `shutil`, `tempfile`, `re`, `subprocess`, `sys`) still has other uses there, so the move leaves no dead import.
- **Monkeypatch drift.** No test patches a cluster name on `leaves`, so a re-export could not silently stop a patch from taking effect. The only `patch.object(leaves, "subprocess", …)` stubs (`tests/test_leaf_sandbox_install.py:868`, `tests/test_leaf_memory_cap.py:109`) drive `leaves._invoke`, not the moved functions. T3 is green: 4084 tests OK (`gate-logs/T3-suite.log`).
- **Banner split.** `leaves.py:11099-11104` keeps the separator and the Leaf 5 header and adds a one-line pointer to `publisher_confine`. The #931/#932 rationale appears once, at `publisher_confine.py:8-22`. Nothing is duplicated.
- **The new test can fail, and it exercises the production package.** `template/tests/test_publisher_confine_boundary.py` loads `pdca_harness.publisher_confine`, `pdca_harness.leaves` and `pdca_harness.sweep` through `importlib` inside each test, and C4 shows it red before the fix and green after. C5 returned `unverifiable` (`gate-logs/C5-prod-path.log`) because its static scan looks for an `import pdca_harness` statement and these imports are strings passed to `importlib`. The test does run against production, so this is a false alarm and does not need a human.

Optional nits (P3; no action needed this round):

- `publisher_confine.py:42`, `:44`, `:93-100` and `:315`: the moved comments and docstrings still use bare Sphinx-style references (`:func:\`run_publish\``, `:data:\`_DENIED_ENV_VARS\``, `:func:\`_plan_fallback_target\``, `:func:\`_reviewer_target\``) to names that now live in `leaves`, not in this module. Nothing breaks: T2 docs and host-CI docs pass, and the brief asks for a verbatim move. A later pass could qualify them as `leaves.…`. This is not raised as NEEDS-HUMAN.
- `test_publisher_confine_boundary.py:69-81` (`_imported_modules`) catches `import` statements only. It would miss a dynamic `importlib.import_module("pdca_harness.leaves")` inside the new module. The subprocess probe at `:128-140` does catch a load-time import of either module, so the remaining gap is only a lazy dynamic import. That is acceptable for this scope.

<!-- pdca:leaf-complete -->

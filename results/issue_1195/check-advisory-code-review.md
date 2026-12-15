# Advisory code review: issue 1195 (leaves-publisher-confine-module)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Lines are cited on the patched target at `$PDCA_TARGET`.

**Verdict: clean on both lenses. No NEEDS-HUMAN items.**

What I checked:

- **The move is verbatim.** I compared every line the patch removes from `leaves.py` with the lines it adds in `template/src/pdca_harness/publisher_confine.py`. The only differences are:
  - the new module docstring and stdlib imports (`publisher_confine.py:1-24`);
  - two separator rules around the moved #931/#932 rationale (`publisher_confine.py:27,42`);
  - a three-line lead-in comment above `_primary_checkout` (`publisher_confine.py:525-527`), which correctly names its other callers `_bundle_targets` and `_known_targets` (`leaves.py:1643,1670`).

  Behaviour and messages are unchanged, including the `leaves:` prefixes at `publisher_confine.py:236,423`. There is still only one copy of `_primary_checkout`.
- **No unresolved globals.** I ran an AST pass over the new module. Every name it loads is bound locally, comes from the stdlib or `.config`, or comes from the lazy `publish` import (`publisher_confine.py:304,545`). The banner split is done as the brief asks: the header stays in `leaves.py:11103-11109`, and a one-line pointer replaces the rationale.
- **Patches still reach the moved code.** No test patches a cluster name on `leaves`, either with `patch.object` or with a `"pdca_harness.leaves.<name>"` string. If one did, it would no longer reach calls made inside the cluster. The existing patches on `leaves.subprocess`, `leaves.shutil`, `leaves.tempfile` and `leaves.os` change attributes of shared stdlib module objects, so they still reach the moved functions. For example, `tests/test_driver_slice.py:2160` patches `leaves.tempfile.TemporaryDirectory`. T3 ran 4086 tests: OK.
- **Re-exports in `leaves.py:76-86`.** `leaves` imports eight of the names only so that `leaves.<name>` still resolves. One example is `_rmtree_writable`, whose only occurrence in `leaves.py` is the import. No lint workflow in `.github/workflows/` would flag these as unused imports, and the comment at `leaves.py:76-78` explains why they are there. This is not a defect.
- **The test can fail.** The C4 log shows 7/7 tests failing before the fix and passing after it. Each test loads the module with `importlib`, so before the fix the run fails on assertions, not on an import error. The audit at `template/tests/test_publisher_confine_boundary.py:113-146` errs towards false positives: a bare `leaves` name or a string that is exactly a module name counts as reaching `leaves`. Lines 224-240 prove the audit can catch an added import in every function body and at module level. The subprocess probe at 257-272 checks that the fresh interpreter loaded this copy of the module (268), so another installed copy cannot mask a failure.
- **Not a finding (stale cross-references).** The moved comments still use Sphinx-style references to `leaves` symbols that the new module does not bind: `:data:_DENIED_ENV_VARS` and `:func:run_publish` (`publisher_confine.py:47,49,292`), and `:func:_plan_fallback_target` and `:func:_reviewer_target` (531-538). The brief requires the text to move verbatim, and nothing renders these references, so I'm noting it here only.
- **Out of scope (not a finding).** `sweep.py:120,133,334` still reads these names through `leaves`. Repointing it is left to #1076 under the brief.

<!-- pdca:leaf-complete -->

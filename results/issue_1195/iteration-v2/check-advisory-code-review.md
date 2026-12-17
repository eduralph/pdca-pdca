# Advisory code review — #1195 leaves-publisher-confine-module

Lenses: bugs the patch introduces, and reuse, simplification and efficiency. Every citation is against the patched tree at `$PDCA_TARGET`.

## Verdict: clean on both lenses. No NEEDS-HUMAN items.

What I checked:

- **The move is verbatim.** I diffed the `-` lines of both `leaves.py` hunks against the `+` lines of `publisher_confine.py`. The only differences are the new module docstring and imports (`template/src/pdca_harness/publisher_confine.py:1-24`), the two `# ---` separators around the #931/#932 banner (`:27`, `:42`), and the 3-line lead-in comment above `_primary_checkout` (`:525-527`). Every function body, constant and message is byte-identical, so the patch changes no behaviour or message, as the brief requires.
- **No undefined names in the new module.** An AST pass over `publisher_confine.py` finds no load of a name it does not bind or import. The cluster's only dependency on the rest of `leaves` was `_primary_checkout`, and it moved too. The two `publish` imports are both lazy, inside functions (`publisher_confine.py:304`, `:545`), so the module docstring's "imported only inside the two functions that call it" is accurate.
- **One copy of the target-resolution rule.** `leaves` imports `_primary_checkout` back (`template/src/pdca_harness/leaves.py:82`), and its two callers are unchanged (`leaves.py:1643`, `:1670`). `sweep.py:120,133,334` still resolve through `leaves.` via the re-import block (`leaves.py:76-86`).
- **No monkeypatch is silently bypassed.** The tests that patch `leaves.subprocess` (`template/tests/test_leaf_memory_cap.py:109`, `template/tests/test_leaf_sandbox_install.py:868`) cover `_invoke` only, not the moved code. `template/tests/test_evidence_provenance.py:447` patches `leaves.shutil.rmtree`, which is an attribute of the shared `shutil` module, so it still reaches `_rmtree_writable`. No test patches a cluster name on `leaves`.
- **Banner split as scoped.** The Leaf 5 header stays above `run_publish`, with a one-line pointer to the moved rationale (`leaves.py:11105-11110`). The #494 admission comment stays in `leaves` above `_bundle_targets` (`leaves.py:1602-1637`). The docs pointer is updated (`docs/03-plan.md:508`).
- **The test can fail.** In C4, all 7 tests fail on assertions on the base (`gate-logs/C4-verify.log`), not on an import error. The audit's self-check (`template/tests/test_publisher_confine_boundary.py:215-236`) inserts each way of reaching `leaves` into every function body and at module level, and asserts that the audit reports it. This closes the lazy-`from pdca_harness import leaves` gap that iteration 1 was sent back for.

Non-blocking nits, for information only:

- Some cross-references in the moved comments now point into another module: `:data:\`_DENIED_ENV_VARS\`` and `:func:\`run_publish\`` (`publisher_confine.py:47`, `:49`, `:292`), and `_plan_fallback_target` / `_reviewer_target` in `_primary_checkout`'s docstring (`:531-536`). All of these live in `leaves`. They are unqualified because the brief requires a verbatim move. A `leaves.` qualifier could be added in a later pass; there is no functional effect.
- Efficiency: `test_the_audit_catches_a_leaves_import_in_every_function` (`template/tests/test_publisher_confine_boundary.py:215`) re-parses the whole module once for each pair of snippet (16) and insertion site. That is a few hundred `ast.parse` calls on a 553-line file. It is acceptable for an offline suite (T3 green), and it is the cost of the "a test must be able to fail" property, so I am not filing it.

<!-- pdca:leaf-complete -->

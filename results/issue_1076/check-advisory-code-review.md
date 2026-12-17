# Check advisory — code review (issue_1076 / sweep-import-light)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Every
line cited below is on the patched target at `$PDCA_TARGET`.

**Result: the diff is clean on both lenses. I found no NEEDS-HUMAN items.**

What I checked:

- **The move keeps behaviour, and the patch seams still work.** `integ_tree.integ_lock` and
  `INTEG_INFIX` are copied from the old `integrate` versions without change
  (`template/src/pdca_harness/integ_tree.py:20`, `:24-57`). `integrate` binds them again
  at `template/src/pdca_harness/integrate.py:97`. `fold` and the re-gate look the name up in
  `integrate`'s namespace (`integrate.py:613`, `:883`, `:1246`), and so does
  `gates.py:512`. That means `mock.patch.object(integrate, "integ_lock", …)` still
  intercepts them. `publish` binds `_checkout_path`, `_resolve_target` and `_slugify` again
  at `template/src/pdca_harness/publish.py:107`, so the many `publish._…` callers
  (`integrate.py:310`, `worktree.py:764`, `rubric.py:170`, `triage.py:117`, …) and
  `test_rubric.py:280`'s `mock.patch("pdca_harness.publish._resolve_target")` resolve as
  before. `publish.py` still uses `re` at `:1373` and other lines, and `integrate.py`
  still uses `contextlib` at `:349`, `:611` and `:881`, so neither import is left unused.
- **No import is left behind in the light layer.** `targets.py` imports only `brief` and
  `config`, and both import only the standard library (`brief.py:12-13`,
  `config.py:10-15`). `integ_tree.py` imports `worktree` lazily and gives a reason
  (`integ_tree.py:39`), which follows the brief's peer convention.
- **The sweep makes the same decisions.** In `sweep.py:78-85`, `:101`, `:122`, `:135`, `:336`
  and `:357`, only the module the names are looked up in changes. The functions are
  the same objects, as `test_the_old_homes_bind_the_moved_objects` checks. The docstring
  references updated at `sweep.py:107` and `:112` point to names that exist
  (`publisher_confine.py:204`, `:242`).
- **The test can fail, and it exercises production code.** C5 reports `unverifiable`
  because the test file never imports `pdca_harness` itself. That is by design: each probe
  runs in a child interpreter. `_child` checks that the child imported this checkout's
  package (`template/tests/test_sweep_import_light.py:94-95`). It also asserts on real
  results: the resolved checkout (`:112`), the counts `[1, 1, 0]` (`:121`), and the paths
  `_space_roots` was asked about (`:138`). So the code paths really ran, and the test does
  not just pass because nothing was loaded. Stripping the `PDCA_*` environment variables
  (`:86`) keeps the child on the test fixture. The C4 log shows the red leg failing on
  assertions rather than on an import error, as the brief requires. Whoever signs off can
  treat the C5 `unverifiable` as the documented child-interpreter case.
- **Efficiency.** The patch removes a `publish` import from each `target_checkouts` call
  (old `sweep.py:67`), and adds no new work on any hot path.

Scope observation (not a finding, no action needed): `sweep` now calls
`integ_tree.integ_lock` directly (`sweep.py:357`). A future test that patches
`integrate.integ_lock` would therefore not intercept the sweep's lock. No current test
depends on that, and it is the split the brief asks for.

<!-- pdca:leaf-complete -->

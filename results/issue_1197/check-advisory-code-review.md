# Advisory code review: issue 1197 (`do_safety` extraction)

Two lenses: (1) correctness bugs the patch introduces; (2) reuse, simplification and efficiency.
I checked everything against the patched tree at `$PDCA_TARGET`.

## Result: no correctness findings on this diff

What I checked:

- **The move changes no code.** I compared the lines removed from `leaves.py` with the lines added in `do_safety.py`. They match exactly. The only additions are the module docstring, the import block (`template/src/pdca_harness/do_safety.py:33-53`) and two `# ---` banner lines. No behaviour or message changed, as the brief requires.
- **Imports are sound.** `do_safety.py:35-53` has no unused imports, and it does not import `subprocess`, `time` or `leaves`. So the existing tests that replace module bindings on `leaves` (`mock.patch.object(leaves, "subprocess", …)`, `leaves.time`) did not intercept moved code before and don't now. Patches on shared module objects (`leaves.os.replace`, `leaves.shutil.copytree`, `leaves.worktree.ensure`, `leaves.rubric_mod.for_builder`) still reach the moved code, because both modules hold the same module object.
- **Patch seams still work.** Every remaining `mock.patch.object(leaves, "<moved name>")` in `template/tests` targets one of `_take_hold`, `_new_output_dir`, `_git_links` or `_bundle_listing`:
  - `test_builder_sandbox_claude.py:1422`
  - `test_builder_sandbox_gemini_include_dirs.py:229`
  - `test_do_input_hold.py:1242`
  - `test_gate_input_integrity.py:489, 535, 916, 926, 954, 1222, 1240`

  All of their callers stayed in `leaves`, so the patches still take effect. The one seam whose caller moved (`_copy_in`, called from `_bring_in`) was retargeted at `template/tests/test_evidence_provenance.py:480`, without `create=True`. The C4 red leg in `gate-logs/C4-verify.log` shows that test erroring with `AttributeError: module 'pdca_harness' has no attribute 'do_safety'` before the fix, so the retarget is checked by the test.
- **Old names still resolve.** `leaves.py:82-102` re-imports all 106 names. `worktree.py`'s lazy reads of `leaves._settings` / `leaves._CONFIG_READ_MAX` still work. `autoiterate.py:71` imports only `SIGNOFF_DECISION`, which did not move.
- **Gates.** T3 ran 4101 tests, all passing (5 skipped). C4 is green with the fix and red without it.
- **Rubric classes.** Partial state, persistence order, locks, Markdown parsing and workflow paths are not touched: the diff only moves code.

## Minor notes (advisory, not NEEDS-HUMAN)

- `template/tests/test_do_safety_boundary.py:104-111`: the static check `_names_leaves` sees only `import` / `from … import` statements. An `importlib.import_module("pdca_harness.leaves")` written in a function body would pass both it and the fresh-interpreter probe at `:155-162`, which only covers import time. Nothing does this today. It's a possible hardening, not a defect in this patch.
- `template/tests/test_do_safety_boundary.py:136`: `assertEqual((len(MOVED), len(set(MOVED))), (106, 106))` checks only the test's own constant. It does catch a duplicate or a dropped entry in the tuple, which is useful. It does not check the brief's claim that the move set is closed. That claim rests on the planner's AST pass, plus the checks that the module never imports `leaves` and that importing it in a fresh interpreter doesn't load `leaves`. Those two checks are enough.
- `docs/design/architecture/05-building-block-view.md:24` lists the Effects modules with line counts as of `ff0cedb`, and `do_safety.py` is not among them. The document is a dated snapshot and nothing generates it from the code, so leaving it unchanged breaks no template-sync rule. Add the module next time the view is refreshed.

## Reuse / simplification / efficiency

Nothing to report. The patch adds no logic, so there is no duplication, no simpler equivalent and no hot-path cost. The 106-name re-import at `leaves.py:82-102` is long, but the brief requires it so that every `leaves.<name>` still resolves.
<!-- pdca:leaf-complete -->

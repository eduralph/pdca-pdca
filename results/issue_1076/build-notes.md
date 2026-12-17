# Build notes — issue 1076 / sweep-import-light

Target: `eduralph/pdca-harness @ main`. Built in `$PDCA_WORKTREE` on `85dd521`
("pdca-integrate: issue_1195"), the wave's folded line: `3192c44` (`origin/main`) plus #1195
(`4660ca2`). Every `path:line` below is on that tree with `patch.diff` applied, unless it says
"base". `patch.diff` sha256 `e1ec1592c905cfba42c85a40e4c9480870380edf088fd85e785379e511105424`
applies cleanly to `85dd521` (checked with a throwaway index, `--whitespace=error-all`).

## Precondition (brief: "Do, before editing")

`cd template && PYTHONPATH=src python3 -c "import sys, pdca_harness.publisher_confine as m; print(hasattr(m, '_remove_publisher_copy'), 'pdca_harness.leaves' in sys.modules, 'pdca_harness.publish' in sys.modules)"`
printed **`True False False`**. #1195 landed as planned, with `PUBLISH_COPY_INFIX` and
`PUBLISH_COPY_MARKER` at `publisher_confine.py:91-92` and `_remove_publisher_copy` at `:204`.
I reused it and re-extracted nothing.

Repro before the fix: `True True`. After: **`False False`**. `import pdca_harness.sweep` now loads 10
harness modules (`brief, config, hold, integ_tree, lane, publisher_confine, sweep, targets,
worktree` plus the package), down from 29.

## What changed, path by path

Two new light modules, each named for one concern. The brief allowed one module for both groups.

- **`template/src/pdca_harness/targets.py`** (new, 49 lines) resolves a bundle's target.
  `_resolve_target` (`:21`), `_slugify` (`:37`) and `_checkout_path` (`:41`) moved verbatim
  from base `publish.py:728-745` and `:759-767`; I checked their AST against the base, docstrings
  included. It loads only `brief` and `config`.
- **`template/src/pdca_harness/integ_tree.py`** (new, 57 lines) holds the integration tree's name
  and lock. `INTEG_INFIX` (`:20`) and `integ_lock` (`:24`) moved from base `integrate.py:324-326`
  and `:337-370`; the code is AST-identical. It loads nothing of the harness. `integ_lock` keeps
  its lazy `worktree` import (`:39`) with the peer's reason, worded for its new home:
  `# lazy: keep integ_tree importable without the lock helpers`, mirroring base `integrate.py:353`.
  The docstring changed in two places only: `:func:`fold`` became `:func:`integrate.fold`` and
  `:class:`IntegrationError`` became `:class:`integrate.IntegrationError``, because the bare
  names would dangle in the new module. The infix comment now says what creates the trees
  (`integrate._integ_worktree`) instead of "this module".
- **`integrate.py:93-97`** re-binds `from .integ_tree import INTEG_INFIX, integ_lock` at module
  level. `fold` and the re-gate look the name up in `integrate`'s globals, and
  `_integ_worktree` (`:329-334`) reads `INTEG_INFIX` the same way. So these all still
  intercept: `mock.patch.object(integrate, "integ_lock", …)` (`test_integrate.py:247`, `:279`,
  `:309`; `test_integrate_stack_bases.py:1339`) and `gates.py:512` (`integrate.integ_lock`). The
  eager `publish` import at `:91` stays, as the brief requires.
- **`publish.py:39-43`** re-binds `from .targets import _checkout_path, _resolve_target, _slugify`.
  So the ~50 in-package `publish.<name>` callers, `triage.py:117` (`publish._slugify`) and
  `mock.patch("pdca_harness.publish._resolve_target")` (`test_rubric.py:280`) are unchanged.
  `re`, `brief` and `Path` are all still used in `publish.py`: 6, 12 and 40 uses.
- **`sweep.py`**:
  - **direct path:** `:47` now reads `from . import hold, integ_tree, publisher_confine, targets, worktree`,
    which drops `leaves` and `integrate`. A two-line comment at `:45-46` says why.
    `publisher_confine.PUBLISH_COPY_INFIX` is at `:122`, `.PUBLISH_COPY_MARKER` at `:135` and
    `._remove_publisher_copy` at `:336`. The stale docstring references (base `:105`, `:110`)
    now name `publisher_confine._publisher_copy` and `publisher_confine._remove_publisher_copy`
    (`:106-114`, reflowed to stay under the file's width).
  - **transitive path:** `integ_tree.INTEG_INFIX` is at `:101` and `integ_tree.integ_lock(integ, wait=False)`
    at `:357`.
  - **call-time path:** the lazy `from . import publish` at the top of `target_checkouts` (base
    `:67`) is **removed, not deferred** (principles §3.1). `targets._checkout_path` and
    `targets._resolve_target` are at `:78`, `:81` and `:85`. The import of `targets` is now
    module-level, which creates no cycle: `targets` loads only `brief` and `config`.
- **`doctor.py:94`** imports `integ_tree` in place of `integrate`, still lazily with its existing
  reason. `:102` reads `integ_tree.INTEG_INFIX`. `_space_roots` (`:106`) needed no edit, because
  it becomes light once `sweep` is.

What `sweep` removes or keeps is unchanged. It calls the same function objects:
`publisher_confine._remove_publisher_copy is leaves._remove_publisher_copy`, per #1195's
re-import at `leaves.py:79-86`. The integration lock is the same `flock` on the same sidecar.

## The test: `template/tests/test_sweep_import_light.py`

All `pdca_harness` code runs in a **fresh child interpreter** (`sys.executable`). The parent
imports nothing from the package and locates it with `find_spec` (`:59`). So without the fix the
red leg is an assertion failure (`FAIL`), never a load error. I confirmed this with
`run-verify.sh`, whose `LOAD_FAILED` marker did not fire. This mirrors #1195's
`test_a_fresh_import_loads_neither_leaves_nor_publish`. Each child also proves it imported
**this checkout's** package (`:95-96`), and its environment drops `PDCA_*` (`:84-86`), because
`Config.load` honours `PDCA_BUNDLE_ROOT` and a gate runs with the driver's environment.

The fixture (`setUp`, `:58-79`) is what the criterion asks for: a minimal `Config`
(`pdca.toml` with `[project] default_branch`) whose `bundle_root` holds ONE `issue_1076` bundle
whose `brief.md` names `Repo + branch target: org/checkout @ main`. I went one step further: the
sibling-convention checkout `<tmp>/checkout/.git` exists, with a lane (`checkout.pdca-wt`) and an
integration tree (`checkout.pdca-integ-main`) beside it. Then each probe's **result** proves
the production path ran, and not just that nothing was imported:

| test | what it calls | proof the path ran | light assertion |
|---|---|---|---|
| `:102` | `import pdca_harness.sweep` | `sweep` in `sys.modules` | leaves, publish absent |
| `:107` | `sweep.target_checkouts(cfg)` | returns `[<tmp>/checkout]`, so `_resolve_target` then `_checkout_path` ran | same |
| `:116` | `doctor._footprint_counts(cfg)` | returns `(1, 1, 0)`; the `1` integration tree was found via the moved `INTEG_INFIX` | same |
| `:124` | `doctor._space_roots(cfg, dev=…)` | `dev` is the function's own default (`p.stat().st_dev`) with a recorder. It was asked about `[root, checkout.parent]`, so the target was resolved; the roots equal a plain call's `[root]` (one filesystem) | same |
| `:142` | each of `publisher_confine`, `targets`, `integ_tree` imported alone | module in `sys.modules` | same (the brief: "each one loads neither") |
| `:151` | `integrate.{INTEG_INFIX,integ_lock}` and `publish.{_checkout_path,_resolve_target,_slugify}` | `is` the moved object: a re-bind, never a second copy, so the existing patch seams keep working | — |

About `_space_roots`: I pass `dev=` because on one filesystem the plain call's return value cannot
show the target was resolved, so a hollow fixture (zero bundles found) would pass silently. The
recorder keeps the production default `p.stat().st_dev`, so the result is the plain call's.

## Refutation (forced): the three questions

**(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` (the C4 gate) ran with
`PDCA_BUNDLE=$PDCA_DO_OUTPUT` and `PDCA_WORKTREE` set, under `timeout`, on the final patch:
green leg `Ran 6 tests … OK`. The red leg reverts the production hunks only and keeps the test:
`Ran 6 tests … FAILED (failures=7)`, all `FAIL`, no `ERROR`, ending `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The
worktree was checked as base + patch afterwards. I also ran it by hand on `85dd521` before
writing any production code: 7 failures, each a `'pdca_harness.leaves' unexpectedly found in […]`
or a missing new module.

I also checked that each of the four production changes, put back **alone**, turns the
test red. This was a mutation run, with the file restored from its in-memory patched text
afterwards:

| reintroduced alone | red tests |
|---|---|
| `sweep` imports `leaves` again (direct path) | import, target_checkouts, footprint, space_roots |
| `sweep` imports `integrate` again (transitive path) | import, target_checkouts, footprint, space_roots |
| `target_checkouts` imports `publish` again (call-time path) | target_checkouts, footprint, space_roots |
| `doctor._footprint_counts` imports `integrate` again (`doctor.py:94`) | footprint only |

No hunk is unpinned. The title's suggested fix (move the two constants) alone would leave the
transitive and call-time rows red, which matches the Plan's measurement.

**(b) Production path? Yes.** The children call the production `sweep.target_checkouts`,
`doctor._footprint_counts` and `doctor._space_roots` on a real `Config.load`, and import the real
modules. Nothing is mocked or stubbed. `_space_roots`'s `dev` is its own documented parameter, given
the production default behaviour plus a recorder.

**(c) Fixture includes the fault? Yes.** The fault is "resolving a bundle's target loads
`publish`". The fixture holds a bundle whose brief names a target, and the probes' return values
prove it was resolved. A real `.git` checkout plus its lane and integration siblings proves
`_checkout_path` and the moved `INTEG_INFIX` glob ran. It does not curate the resolution out.

## Other suites and the environment

- The suites that import or mock the changed code all pass: `test_sweep`
  (unmodified; publisher-copy recognition/removal and integration-tree locking),
  `test_integrate`, `test_integrate_stack_bases`, `test_doctor`, `test_rubric`,
  `test_publish_slice`, `test_publisher_confine_boundary` and the new test. That is `Ran 304 … OK`.
- The full project runner `engine/scripts/run-suite.sh` (T3): driver suite `Ran 4092`, with
  1 failure and 1 error; root suite `Ran 56`, with 3 errors. **All five reproduce identically on
  the unpatched base** (I reversed the patch, ran them, then re-applied and re-checked). They are
  this builder sandbox, not the patch:
  - `tests/test_render_and_run.py:43`, `tests/test_render_cli_name.py:63` and
    `tests/test_update_compat.py:103` fail because `shutil.copytree` of the worktree gets `EACCES`
    on the sandbox's placeholder files (`.mcp.json`, `.claude/*`). Those are untracked, and I may
    not remove them.
  - `template/tests/test_leaf_workspace_admission.py:776` gets `EPERM` creating an `AF_UNIX` socket.
  - `template/tests/test_leaf_sandbox_install.py:1299` fails because the host's installed
    `bwrap` reads as untrusted from inside this bubblewrap.

  Check's T3 gate re-runs these in the driver's environment.

## Commit-ready

The target's commit hooks (`.pre-commit-config.yaml`) are a secret guard only. There is no
formatter or linter.
- `forbid-machine-local-files`: no path in the patch matches its pattern.
- `gitleaks` (installed at `~/.local/bin`), run per file over stdin the way the staged-blobs hook
  does: all 7 touched files are clean.
- Style: no new line over 100 columns. The only lines over 100 predate this patch
  (`doctor.py:1092`, `publish.py:442`). There are no whitespace errors, and every file parses.
- The package is auto-discovered (`pyproject.toml.jinja`: `packages.find where=["src"]`), so the
  new modules need no registration. No `pdca.toml` key or rendered doc changes, so `template/` and
  its rendered output stay in step.

## Ruled out, with costs

- **Defer instead of remove** (lazy imports in `sweep`): this keeps `leaves` loading at call time,
  and the call-time row above is exactly that defect. Principles §3.1 and the brief both say to remove.
- **Move only the two constants** (the issue's title): measured red on two of the three paths (see (a)).
- **Put `INTEG_INFIX`/`integ_lock` into `worktree.py`** (already light, and already home to
  `WT_SUFFIX`, `_OVF_SUFFIX` and the lane lock): no new file, but it contradicts the brief's
  expected shape ("keep `integ_lock`'s own lazy `worktree` import", which is meaningless inside
  `worktree.py`), and it adds ~40 lines to a 1,595-line module.
- **One module for both groups:** allowed by the brief. Two modules cost about 12 extra lines (a second
  docstring and import header; 57 + 49 lines against ~94 for one). I chose two because they are two
  concerns (a bundle's target versus the integration tree's lifecycle), and each name says what is in it.
- **Import the light names into `sweep`** (`from .targets import _resolve_target, …`): rejected for
  module-qualified access, which matches the file's existing style (`worktree.X`, `hold.X`) and
  keeps `sweep.<name>` from gaining private aliases. I named the module `targets` (plural) so
  `from . import targets` does not collide with the local `target` at `sweep.py:170`.

## Left alone (per the brief's out-of-scope list) and caveats for the human

- Other callers still go through `publish` for the target helpers: `integrate.py:305`,
  `publisher_confine._primary_checkout` (`publisher_confine.py:545`, as #1195 left it),
  `worktree._target` (`worktree.py:762`) and `rubric`. All keep working through the re-bind.
- `worktree.py:243`'s lazy `leaves` import is untouched, so a full `sweep.sweep()` over real lanes
  can still reach `leaves`. As the brief says, this is not claimed.
- **Patch seams that move with the code:** a patch of `publish._resolve_target` no longer
  intercepts `sweep.target_checkouts`, and a patch of `publish._slugify` no longer reaches
  `_resolve_target`'s slug. `git grep` finds no test relying on either: the only patch,
  `test_rubric.py:280`, targets `rubric._target_root`, which still calls `publish._resolve_target`.
  The full driver suite agrees.
- `sweep.py:184` and `:213` (`from . import worktree as wt_mod`, inside `_lane_busy_guard` and
  `_lock_busy`) are pre-existing function-level imports with no reason comment. They are not
  deferrals in effect, because `sweep` already imports `worktree` at module level, and the diff
  does not touch them. They are a candidate for a follow-up tidy, not this scope.
- `docs/design/architecture/05-building-block-view.md` is a dated snapshot ("at `ff0cedb`": module
  line counts, "eighteen `# avoid an import cycle` sites"). This patch removes one such site
  (base `sweep.py:67`) and adds two modules; #1195's module is not listed there either. Docs are
  outside this brief's file list, so I did not update it.

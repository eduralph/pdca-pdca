# Build notes — issue 1196 (leaves-leaf-confine-module)

## Base the patch is written against

The worktree base is `35ee750` ("pdca-integrate: issue_1195"): the wave's folded integration
line, i.e. `origin/main` `3192c44` plus #1195 (the publisher-confine move). #1195 added an
11-line import block at `leaves.py:76-86` and removed 28 lines at origin `1624-1651`, so
everything the brief cites past line 1624 sits **17 lines earlier** on this base:

| brief (origin/main) | this base (`35ee750`) | what |
|---|---|---|
| `leaves.py:8066-9402` | `leaves.py:8049-9385` (defs `8049-9383`, `9384-9385` the two blank separators) | the cluster |
| `:9403-9432` | `:9386-9415` | `_confine_and_seed` (stays) |
| `:9436` | `:9419` | `_run_review_sandboxed` (stays) |
| `:9529` / `:438` / `:1554` | `:9512` / `:449` / `:1565` | `_FAIL_STARTUP` / `_memory_log_for` / `_replace_record` (stay) |
| `:6206` | `:6189` (def), call at `:6215` | `_seed_builder_settings` → `_seed_sandbox_settings` (stays) |

`patch.diff` applies to `35ee750` (C4 applied and reverted it there). All `path:line` below
are on `35ee750` ("base") or on the patched tree ("post").

## What changed

1. **New `template/src/pdca_harness/leaf_confine.py`** (post `:1-1377`).
   - `:1-24` module docstring: what the module owns, the one-way dependency, and where a test
     patches a name a function here calls.
   - `:27-40` imports. Exactly the module-level names the cluster reads from `leaves`'
     namespace on base (AST pass over base `leaves.py:8049-9385`): `contextlib`, `json`, `os`,
     `re`, `shutil`, `sys`, `Path`, `NamedTuple`, `families`, `state`, `Config`,
     `LeafConfig`. A `symtable` pass over the new file finds no undefined global and no
     unused import. `families`, `state` and `config` do not import `leaves` (checked in a
     fresh interpreter), so importing the new module never loads it.
   - `:43-1377` is base `leaves.py:8049-9383` **byte for byte** (`cmp` of the two ranges is
     clean): no behaviour, message or deny-list change. The stderr prefix stays `leaves:` on
     purpose (brief: no message change).
2. **`template/src/pdca_harness/leaves.py`**
   - base `:8049-9385` deleted (1337 lines). Base `:8047-8048` (two blank lines) now separate
     `review_never_ran` from `_confine_and_seed` (post `:8074`).
   - post `:76-100`: a comment and `from .leaf_confine import (...)` of all 68 names, between
     `.config` (post `:75`) and the #1195 `publisher_confine` block (post `:101-111`).
     Alphabetical module order; same convention and wording as #1195's block.
   - `_confine_and_seed` (post `:8074-8103`) and its helpers are untouched. It calls
     `_check_leaf_confinement`, `_seed_sandbox_settings`, `_sandbox_argv` and
     `_LeafNotSpawned` through `leaves`' namespace (the imported bindings), so a
     `mock.patch.object(leaves, …)` on them still intercepts. The same holds for the builder
     block (`_seed_builder_settings` post `:6240`, `_unconfinable_builder_argv`,
     `_builder_sandbox_hold`, `_builder_launch`) and the runners (`_run_review_sandboxed`,
     `_run_advisory_sandboxed`, `_run_plan_advisory_sandboxed`, `_advisory_choice`).
   - All of base `leaves.py`'s remaining stdlib imports are still used (AST check), so none
     were dropped.
3. **Test retargets: exactly the brief's four, string form, `create=True` dropped,
   assertions and inputs unchanged.**
   - `template/tests/test_driver_slice.py:1842` `_entries`
   - `template/tests/test_driver_slice.py:2143` `_entries`
   - `template/tests/test_driver_slice.py:2145` `_operator_denies`
   - `template/tests/test_plan_advisory.py:427` `_entries`

   **Flag for the human:** at `test_driver_slice.py:1841` and `:2142` the comment line just
   above each retarget explained the `create=True` flag ("the red leg runs this against code
   with no deny builder at all"). With the flag dropped the comment would be false, so each is
   replaced in place by one line saying why the patch targets `leaf_confine` and why it has no
   `create=True`. These two comment lines are the only test-file edits besides the four patch
   calls. Line numbers are unchanged.

   `test_plan_advisory.py:142` (`mock.patch.object(leaves, "_seed_sandbox_settings")`) is
   **not** retargeted, per the brief. An AST scan of every `template/tests/*.py` and
   `tests/*.py` for `mock.patch` / `patch.object` / `patch.multiple` on `leaves` finds 5 that
   target a moved name: the 4 above and `:142`. None rebinds a module `leaves` imports (`os`,
   `json`, `sys`, `families`, …) and no test assigns `leaves.<moved> = …`.
4. **New test `template/tests/test_leaf_confine_boundary.py`** (7 tests). It locates the
   module with `importlib.util.find_spec` inside each test and never imports it at load.
   - every one of the 68 names is DEFINED (AST) in `leaf_confine`; `_confine_and_seed` is not;
   - `leaves.py`'s AST defines none of the 68 and still defines `_confine_and_seed`;
   - no import statement in `leaf_confine` names `leaves`, at any depth (lazy imports too);
   - `python -I` with only `template/src` on `sys.path` imports `leaf_confine` and
     `pdca_harness.leaves` is not in `sys.modules`;
   - `leaves.<name> is leaf_confine.<name>` for all 68;
   - seam, moved caller: a patch on `pdca_harness.leaf_confine._operator_denies` reaches the
     real `_carry_operator_denies`;
   - seam, glue that stayed: patches on `leaves._check_leaf_confinement` /
     `_seed_sandbox_settings` / `_sandbox_argv` reach the real `leaves._confine_and_seed`.
     This is the `test_plan_advisory.py:142` guarantee.

## Evidence

### C4 — `engine/scripts/run-verify.sh` (the project's gate; `PDCA_BUNDLE` = my output dir)

`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it` (rc 0). It ran all three
test files the patch touches:

| leg | test_driver_slice | test_leaf_confine_boundary | test_plan_advisory |
|---|---|---|---|
| green (patch applied) | Ran 118, OK | Ran 7, OK | Ran 35, OK |
| red (production reverted) | Ran 118, errors=5 | Ran 7, **failures=7** | Ran 35, errors=1 |

On the red leg all 7 boundary tests fail on an **assertion** (`find_spec` is `None`, or
`leaves.py still defines these`), not on a load error, so the leg counts as a real red and
not 77. The 6 retargeted subtests/tests error **at runtime**
(`AttributeError: module 'pdca_harness' has no attribute 'leaf_confine'` from
`mock.patch.__enter__`), not at load, as the brief predicted.

### Each retarget is load-bearing (brief requirement)

Production fixed. Each line in turn pointed back at `leaves`
(`mock.patch("pdca_harness.leaves.<name>", …)`, only that line changed), then its test run
with the documented command (`cd template && PYTHONPATH=src python3 -m unittest <id>`,
under `timeout 300`, a fresh `PYTHONPYCACHEPREFIX` per run):

| retargeted line | test | pointed back at `leaves` | as retargeted |
|---|---|---|---|
| `test_driver_slice.py:1842` `_entries` | `AdvisoryReviewResilience.test_a_seed_that_fails_while_building_the_deny_is_a_failed_seed_too` | **FAIL** (failures=1): `{'exists': True, 'content': {'sandbox': …}} != {}`. The seed was written: the RecursionError never reached `_deny_credentials` | OK |
| `test_driver_slice.py:2143` `_entries` | `AdvisoryReviewResilience.test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` | **FAIL** (failures=2): subtests `refused / building the deny raises / review` and `/ advisory`: `Lists differ: [['claude', '-p', …]] != []`. The leaf was spawned | OK |
| `test_driver_slice.py:2145` `_operator_denies` | same test | **FAIL** (failures=2): subtests `refused / building the carry-over raises / review` and `/ advisory`: spawned, same diff | OK |
| `test_plan_advisory.py:427` `_entries` | `PlanAdvisory.test_a_plan_seed_that_fails_while_building_the_deny_takes_the_same_fallback` | **FAIL** (failures=1): `{'sandbox': {'enabled': True, …}} is not None`. The plan seed was written: the fault never reached it | OK |

**A pitfall I hit, recorded so nobody trusts the first numbers.** My first pass reported the
`:2143` and `:2145` variants as **OK**. That was wrong. Each loop iteration rewrote
`test_driver_slice.py` to the same byte size within the same second, so CPython reused the
previous iteration's `__pycache__` `.pyc` (it checks mtime + size) and ran the 1842 variant
instead. An instrumented re-run, and then all four with a fresh `PYTHONPYCACHEPREFIX` each,
gives the table above. The C4 legs are not exposed to this: the test files are identical in
both legs, and the reverted production files differ in size (`leaves.py` +1312 lines,
`leaf_confine.py` gone).

### T3 / suites

`engine/scripts/run-suite.sh` (T3) on the worktree reported
`root suite FAILED (rc 1), driver suite FAILED (rc 1)`. **No failure involves this
patch.** Each one reproduces on the unpatched base in the same environment:

- **Driver suite** (`template/tests`, 4093 run, failures=1, errors=1, skipped=19). The two
  failures are environmental, and both fail identically on base `35ee750` (run there with
  the patch reverse-applied):
  - `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    `PermissionError: [Errno 1]` creating an `AF_UNIX` socket. My builder sandbox forbids it.
  - `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests`:
    "`/usr/local/lib/pdca-harness/sandbox-bin/bwrap` exists but the leaf rule does not trust
    it". This reads the host's real install (`sandbox_bin_dir`, #711/#1079, out of scope).
  - Everything else passes, including every suite that patches or reads `leaves`
    (`test_driver_slice`, `test_plan_advisory`, `test_doctor`, `test_builder_sandbox*`,
    `test_do_confine`, `test_publisher_confine_boundary`, …).
- **Root suite on the worktree** (56 run, errors=3): `test_render_then_slice`,
  `test_namespaced_cli_name_reaches_every_rendered_command` and `UpdateCompat.setUpClass`
  each die in `shutil.copytree(REPO, …)` with `PermissionError` on `.mcp.json` and
  `.claude/{agents,commands,hooks,…}`. Those are the empty, unreadable placeholders my
  Bash sandbox puts in the session's directories. They are not part of the tree, and the
  driver's own T3 run outside my sandbox does not see them.
- **Root suite on a clean tree instead**: a `git clone --shared` of the target at `35ee750`
  in `$TMPDIR`, `patch.diff` applied, run from outside the clone so no placeholder lands in
  it. Result: 61 run, failures=1. All root tests pass (`test_update_compat`,
  `test_render_cli_name`, `test_workflows`, …) except `test_render_then_slice`. That test
  fails only because the rendered instance's own suite (4093 run) hits the two
  environmental failures above plus
  `test_flow_slice.CliSurface.test_no_pdca_toml_is_clean_error_not_traceback` (rc 0 ≠ 2
  when run under this sandbox's `$TMPDIR`). The **same clone with the patch reverse-applied**
  gives the identical three failures (4086 run). The +7 in the patched run is
  `test_leaf_confine_boundary`, which shows a rendered instance ships `leaf_confine.py` and
  runs the new test green.
- `PDCA_PROD_PACKAGE=pdca_harness engine/scripts/run-prod-path.py` (C5, advisory):
  `1 added driver-suite test(s) import the production package 'pdca_harness'`.

The brief's "both target suites pass" therefore holds up to these pre-existing,
host-environment failures. Check's own T3 run, outside my sandbox, is the authoritative
read.

### Commit-readiness

- The target's only commit hooks are `.pre-commit-config.yaml`'s secret guard: gitleaks, plus
  `forbid-machine-local-files`. There is no formatter or linter, and CI runs none.
  `gitleaks stdin --redact --ignore-gitleaks-allow` (8.21.2 locally; the hook pins v8.30.1)
  is clean on all 5 touched files. No touched path matches the machine-local pattern.
- Line lengths: every new or edited line is ≤ 100 columns. The one 101-column line in
  `leaf_confine.py:1160` is moved verbatim (base `leaves.py:9166`).
- `docs/publishing/tools/test_docs_permission_mode.py` (docs-check CI) parses `leaves.py` by
  AST for `_BUILDER_PERMISSION_MODES`. That constant is not in the cluster and stays at post
  `leaves.py:5517` (base `:5492`). The test runs green (6 tests OK).
- Template vs rendered output: the module is under `template/src`, and
  `pyproject.toml.jinja` finds packages under `src`, so a rendered instance ships it with
  nothing else to change. No doc cites a moved name by its `leaves.py` location (grep over
  every tracked non-`.py` file). The one mention,
  `template/tests/fixtures/README.md:284` `_seed_plan_sandbox_settings`, names no file.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** C4's red leg reverted only the production hunks and kept the
  tests: `test_leaf_confine_boundary` ran 7 and failed 7, all on assertions. Reverting by
  hand gives the same: the module is absent and `leaves.py` defines the 68 names.
- **(b) Production path? Yes.** The test reads the real `leaf_confine.py` (located through
  `find_spec(...).origin`, i.e. `template/src/pdca_harness/leaf_confine.py`) and the real
  `leaves.py` (`leaves.__file__`). It imports the real module in a fresh `python -I`
  interpreter and compares identities of the real objects. The two seam tests call the
  production `leaf_confine._carry_operator_denies` and `leaves._confine_and_seed`, with only
  their collaborators patched. Nothing is copied or re-implemented.
- **(c) Fixture includes the fault? Yes.** The fault is structural: the policy coupled into
  `leaves`. The red-leg fixture is the real base tree that has it, not a curated one. For
  the patch seams, the injected fault is the real one the existing tests inject
  (`RecursionError` from `_entries`, `RuntimeError` from `_operator_denies`). The
  "pointed back at `leaves`" runs show that the fault, placed on the old seam, no longer
  reaches the code.

## Alternatives ruled out

- **Import back only what is used** (14 names `leaves` calls + 8 read as `leaves.<name>` by
  tests/`doctor.py`, 16 distinct) instead of all 68. That is about 6 import lines instead of
  21, so it saves about 15 lines. The cost is that any reader of the other 52
  (`getattr(leaves, …)`, a string `mock.patch("pdca_harness.leaves.<name>")`, an instance's
  own code) breaks on an `AttributeError`. It would also contradict the convention #1195
  just set two lines below (`leaves.py` post `:101-103`: "Every name it defines is imported
  here, the ones this module does not call as well"). Two blocks with different rules in
  one import section would be a review finding.
- **Retarget `doctor.py`** (`leaves._check_leaf_confinement` base `doctor.py:258`,
  `leaves._LeafNotSpawned` `:259`, `leaves._unconfinable_env` `:350`) to `leaf_confine`.
  Out of scope (the brief names `leaves` and the tests only). It is also unnecessary: the
  names still resolve through `leaves` to the same objects, and a patch on `leaves` keeps
  reaching `doctor`'s calls. Changing it would move that seam with no gain.
- **Move `_confine_and_seed` too.** Rejected by the brief (plan-review option (a)). It would
  pull `_FAIL_STARTUP`, `_memory_log_for` and `_replace_record` along, and `merge.py:723/869`
  reads `leaves._replace_record`.
- **`mock.patch.object(leaf_confine, …)` with a module-top `from pdca_harness import
  leaf_confine`.** Forbidden by the brief. On the red leg the test module would fail to
  import, which turns C4 into a 77.

## For sign-off

- The brief's own NEEDS-HUMAN stands. #505 asks for the instance tests to stay "green
  unmodified", and this slice relies on #1059's relaxation: the 4 retargeted `mock.patch`
  lines, plus the 2 comment lines replaced beside them (above).
- Conflicts with 1195 and 1197 (brief). This patch already sits on top of 1195. 1197 adds
  its own import block in the same region of `leaves.py` (post `:75-111`), so expect a
  trivial textual merge there.

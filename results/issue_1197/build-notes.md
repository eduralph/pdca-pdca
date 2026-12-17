# Build notes — issue 1197: `leaves-do-input-safety-module`

## Base the patch is cut against

The worktree's base is `e1cf318` ("pdca-integrate: issue_1196"), the folded integration line
with the siblings #1195 (`publisher_confine`) and #1196 (`leaf_confine`) already in. It is not
`origin/main` (`3192c44`). The brief's line numbers are `origin/main`'s, so on this base the
cluster sits a few lines lower. Every `path:line` below cites the base (`e1cf318`) or the
patched tree, as labelled.

| Brief (`origin/main`) | Base `e1cf318` `leaves.py` | What |
|---|---|---|
| 89, 95 | 122-131 | `BUILD_ERROR_LOG`, `BUILD_MEMORY_LOG` (with their comments) |
| 3310-3361 | 3306-3345, 3364-3368 | the #976 banner, `DO_OUTPUT_ENV` … `_PAST_PLAN`, `DoRefused`, `_refuse` |
| 3339, 3363 | 3347, 3371 | `_RetryHalt`, `_hold_before_do` (stay) |
| 3379-5413 | 3387-5420 | the cluster (`_mine` … `_git_redirects`) |
| 5414 | 5422 | "Where a cwd-discovery builder runs…" banner (stays, not touched) |

An AST pass on the base gives exactly the brief's sets. There are 100 top-level definitions
in base `leaves.py:3387-5420`. Minus the 7-name Stay list, 93 remain; plus the 13 earlier
names, 106 move. The set is **closed**: no moved definition reads a `leaves` top-level name
outside it, so `do_safety` needs only stdlib, `brief`, `hold`, `lane`, `rubric`, `state`,
`worktree` and `config.Config`. None of those imports `leaves` at load time: `worktree`'s
import is lazy (base `worktree.py:243`), and `state` imports only `brief`, `hold` and
`signoff`.

## The change (patched-tree lines)

1. **New `template/src/pdca_harness/do_safety.py`** (1961 lines).
   - `do_safety.py:1-31`: the module docstring. It covers what the module holds, the one-way
     dependency, and the patch-seam rule ("patch it on THIS module").
   - `do_safety.py:33-53`: the imports.
   - `do_safety.py:55-64`: `BUILD_ERROR_LOG` and `BUILD_MEMORY_LOG`, from base `leaves.py:122-131`.
   - `do_safety.py:67-112`: the #976 banner, the constants, `DoRefused` (`:98`) and `_refuse`
     (`:108`), from base `leaves.py:3306-3345` and `:3364-3368`.
   - `do_safety.py:115-1961`: the cluster, from base `leaves.py:3387-5420` minus the Stay list,
     in its original order. Key definitions: `_take_hold` (`:658`), `_copy_in` (`:882`),
     `_bring_in` (`:961`), `_scan_git` (`:1589`), `_git_links` (`:1684`), `_put_back`
     (`:1721`) and `_git_redirects` (`:1778`).
   - **Byte-identical move.** I checked each of the 106 top-level definitions: its source
     segment in `do_safety.py` equals the one in base `leaves.py`. Counting non-blank lines,
     what left `leaves.py` is exactly the module body after its import block. The only
     exception is the two `# ---` banner rules, which the leaves-side pointer banner reuses.
     No message, docstring or comment inside the moved code changed. That includes comments
     that name things still in `leaves`, such as `_siblings_changed` in the #976 banner and
     `:func:`do_build`` in docstrings. I left them verbatim so the move stays diffable as a
     move.
2. **`template/src/pdca_harness/leaves.py`**
   - `leaves.py:76-102` (patched): a comment and
     `from .do_safety import (...)` with all 106 names, sorted the same way as the sibling
     blocks (#1195, #1196). I import every name, not only the ones `leaves` calls, so each
     `leaves.<name>` a test, `worktree.py:244-245` (`leaves._settings`,
     `leaves._CONFIG_READ_MAX`) or `state.py`'s comments read still resolves to the same object.
   - `leaves.py:147-149` (patched): `SIGNOFF_DECISION`, a blank line, `VALID_DECISIONS`. On
     the base, `VALID_DECISIONS` sat directly under `BUILD_MEMORY_LOG` (base `:131-132`).
     Without the blank line it would hug `SIGNOFF_DECISION`.
   - `leaves.py:3323-3329` (patched): a pointer banner where the cluster was, above
     `_RetryHalt`.
   - The Stay list and `_RetryHalt` / `_hold_before_do` are untouched and byte-identical.
     They are at patched `leaves.py:3330` (`_RetryHalt`), `:3347` (`_hold_before_do`), `:3363`
     (`_seed_record`) … `:3540` (`_unconfined_why`). An AST pass confirms their only callers
     are `do_build`, `_do_build_launch`, `_builder_launch` and `_seed_claude_builder`.
   - Every other top-level definition in `leaves.py` is unchanged (AST segment compare), and
     no `leaves` import went unused.
3. **`template/tests/test_evidence_provenance.py:480`**: the one retarget.
   - Before: `mock.patch.object(leaves, "_copy_in", copy_in_then_lock, create=True)`
   - After: `mock.patch("pdca_harness.do_safety._copy_in", copy_in_then_lock)`, the string
     form with `create=True` dropped, so a wrong path raises.
   - The test's `real = getattr(leaves, "_copy_in", None)` (`:471`) is left alone: it
     resolves to the same function object.
   - Nothing else in that file changed. I did not add the explanatory comment that #1196 added
     beside its retargets, because the brief allows only the retarget.
4. **New `template/tests/test_do_safety_boundary.py`**: the brief's test.

### Retargets: the complete list

Every `mock.patch` on a moved name in `template/tests` and `tests` is checked here. I matched
`patch.object(leaves, "<name>"`, `"pdca_harness.leaves.<name>"`, `setattr(leaves, …)`,
`leaves.<name> =`, `patch.multiple` and module aliases. For each I checked the AST callers
in base `leaves.py`.

| Test site | Name | Caller(s) | Action |
|---|---|---|---|
| `test_evidence_provenance.py:480` | `_copy_in` | `_bring_in` (moved) | **retargeted** to `pdca_harness.do_safety._copy_in` |
| `test_builder_sandbox_claude.py:1422` | `_take_hold` | `_sizer_hold`, `_do_build_launch` (stay) | unchanged |
| `test_builder_sandbox_gemini_include_dirs.py:229` | `_new_output_dir` | `_do_build_launch` (stays) | unchanged |
| `test_do_input_hold.py:1242` | `_bundle_listing` | `_do_build_launch` (stays) | unchanged |
| `test_gate_input_integrity.py:489, 535, 916, 1222, 1240` | `_new_output_dir` | `_do_build_launch` | unchanged |
| `test_gate_input_integrity.py:926` | `_take_hold` | `_do_build_launch` | unchanged |
| `test_gate_input_integrity.py:954` | `_git_links` | `_do_build_launch` | unchanged |

Patches of `leaves.subprocess` and `leaves.time` are unaffected: no moved definition uses
either module.

## Retarget is load-bearing (brief: "show that test FAILING with the patch pointed back at leaves")

With the move applied, I put `test_evidence_provenance.py:480` back to the original line,
`mock.patch.object(leaves, "_copy_in", copy_in_then_lock, create=True)`. Then I ran the C4
runner (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` = this output directory):

```
== C4 green leg: bundle test(s) with the fix applied: template/tests/test_evidence_provenance.py template/tests/test_do_safety_boundary.py
FAIL: test_a_copy_in_left_in_the_bundle_is_not_reported_as_nothing_copied (tests.test_evidence_provenance.CopyInBringsOnlyDoOwnedNames.test_a_copy_in_left_in_the_bundle_is_not_reported_as_nothing_copied)
AssertionError: DoRefused not raised
Ran 48 tests in 2.238s
FAILED (failures=1)
PDCA-EVIDENCE: C4 FAIL — bundle test red WITH the fix applied
```

The patch on `leaves._copy_in` sets a binding that `_bring_in` (now in `do_safety`) never
reads. So the real copy-in ran, nothing locked the bundle, and the refusal the test asserts
never came. With the retarget restored, the same file is green (below).

## Red → green (project runner: `engine/scripts/run-verify.sh`, the C4 gate)

Run from the instance root with `PDCA_BUNDLE` pointing at this output directory, which holds
`patch.diff`:

```
== C4 green leg: bundle test(s) with the fix applied: template/tests/test_evidence_provenance.py template/tests/test_do_safety_boundary.py
Ran 48 tests in 2.241s
OK
Ran 8 tests in 0.067s
OK
== C4 red leg: bundle test(s) with the production change reverted
ERROR: test_a_copy_in_left_in_the_bundle_is_not_reported_as_nothing_copied (...)
Ran 48 tests in 2.194s
FAILED (errors=1)
FAIL: test_a_fresh_interpreter_imports_it_without_loading_leaves
FAIL: test_a_patch_on_leaves_still_reaches_a_caller_that_stayed
FAIL: test_a_patch_on_the_module_reaches_a_caller_that_moved
FAIL: test_a_refusal_raised_there_is_leaves_do_refused
FAIL: test_every_leaves_name_still_resolves_to_the_moved_object
FAIL: test_leaves_defines_none_of_them_and_keeps_the_stay_list
FAIL: test_the_module_defines_every_moved_name
FAIL: test_the_module_never_imports_leaves
Ran 8 tests in 0.051s
FAILED (failures=8)
PDCA-EVIDENCE: C4 PASS — red without the fix, green with it
```

All 8 boundary tests fail on **assertions** in the red leg, not on an import error. The
module is found with `importlib.util.find_spec` inside each test, and the file imports only
`pdca_harness.leaves`, which exists on the base.

## T3 (`engine/scripts/run-suite.sh`, both target suites)

I ran `engine/scripts/run-suite.sh` twice on the patched tree, inside this Do beat's
bubblewrap sandbox.

**Driver suite:** `Ran 4101 tests … FAILED (failures=1, errors=1, skipped=19)`. Every test
that exercises the moved code passed, including:

- `test_do_input_hold`, `test_gate_input_integrity`, `test_evidence_provenance`;
- `test_builder_sandbox*`, `test_unconfined_sibling_bundles`, `test_sizer_provenance`;
- `test_driver_slice`, `test_flow_*`.

The two failures come from this sandbox, not from the patch:

- `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`
  is an ERROR at `socket.socket(AF_UNIX, …)`: `PermissionError: [Errno 1] Operation not
  permitted`. The sandbox forbids the fake D-Bus socket. This is publisher code, no moved
  name.
- `test_leaf_sandbox_install…test_real_installed_copy_nests` is a FAIL:
  "`/usr/local/lib/pdca-harness/sandbox-bin/bwrap` exists but the leaf rule does not trust
  it". Inside the sandbox, `stat` shows that directory and its `bwrap` as
  `nobody:nogroup 755`, so `leaves.sandbox_bin_dir`'s uid-0 check fails. An AST check shows
  `sandbox_bin_dir` uses no moved name.

**Root suite:** `Ran 56 tests … FAILED (errors=3)`. All three errors are
`shutil.copytree(REPO, …)` / `shutil.copy2` hitting the sandbox's own read-only placeholder
`$PDCA_WORKTREE/.mcp.json` (`[Errno 13] Permission denied`):

- `test_render_and_run.test_render_then_slice`;
- `test_render_cli_name.test_namespaced_cli_name_reaches_every_rendered_command`;
- `test_update_compat` `setUpClass`.

That file is not in the patch and does not exist outside the sandbox. **So the
render/update-compat suite could not run here at all.** The criterion's "both target suites
pass" is proven for the driver suite (bar the two sandbox failures) but **not** for the root
suite. The T3 gate at Check runs it outside this sandbox and is the evidence for it. Nothing
in the patch touches `copier.yml`, the template file list or packaging.
`[tool.setuptools.packages.find]` picks up the new module.

## Self-refutation (forced)

- **(a) Genuine red? Yes.** The C4 red leg reverts the production hunks (`leaves.py`, and
  `do_safety.py` deleted) and keeps the tests. All 8 tests in `test_do_safety_boundary.py`
  then FAIL on assertions. `test_the_module_defines_every_moved_name` fails on
  "pdca_harness.do_safety does not exist". `test_leaves_defines_none_of_them…` fails on
  "First list contains 106 additional elements". The runner's verdict is
  `C4 PASS — red without the fix, green with it`. Separately, pointing the one retarget back
  at `leaves` turns `test_evidence_provenance` red (above).
- **(b) Production path? Yes.** The test parses the real `do_safety.py` and `leaves.py`
  (`find_spec(...).origin`, `leaves.__file__`). It imports the real module in a fresh `-I`
  interpreter and compares `leaves.<name> is do_safety.<name>` on the real objects. It also
  drives real code through both seams:
  - `do_safety._bring_in` on a real temp bundle, with a real listing and hold from
    `_bundle_listing` and `_take_hold`, and only `_copy_in` patched;
  - `leaves._sizer_hold`, with only `leaves._take_hold` patched.

  Nothing in the test re-implements the code under test.
- **(c) Fixture includes the fault? Yes.** The fault is "the cluster lives in `leaves`, or
  `do_safety` reaches back into it", and the fixture is the real source files:
  - the definition checks run over the actual ASTs;
  - the import check walks every import in `do_safety`, lazy ones at any depth included;
  - the fresh-interpreter probe catches a transitive load of `leaves`.

  For the seam tests, the patched call is the one at risk. In `_bring_in` the call to
  `_copy_in` is reached only after the real audit, scrub and hold pass on a clean bundle
  whose staged `patch.diff` exists. The test asserts that the patched binding was called
  with `(d, staging, owned, [])` and that the real copy-in did NOT run: no `patch.diff`
  lands in the bundle.

## What I considered and ruled out

- **Importing back only the names `leaves` still calls.** This would be a shorter import
  block. But the criterion asks that every `leaves.<name>` the existing tests read still
  resolves, and that `worktree.py:244-245` keeps reading `leaves._settings` and
  `leaves._CONFIG_READ_MAX`. The siblings (#1195, #1196) import every name for the same
  reason. So I import all 106 names.
- **Updating comments and docstrings in the moved code that name things still in `leaves`**
  (e.g. `_siblings_changed`, `do_build`). I ruled this out because it would break the
  byte-identical move for no behaviour gain. Repointing `worktree.py` and the `state.py`
  comments (`leaves._copy_in`, `leaves._audit_bundle`) is also out of scope, and they still
  resolve.
- **Docs.** No doc names any moved symbol by file. `docs/design/architecture/*` quotes
  `leaves.py` line counts as of the review, and the siblings left those alone too.
- **Template/rendered sync.** No `pdca.toml` key, workflow pin or rendered doc is touched.
  The new module is picked up by `[tool.setuptools.packages.find]`
  (`template/pyproject.toml.jinja:19`).

## Commit-readiness

The target's hooks (`.pre-commit-config.yaml`) are the machine-local-file guard and gitleaks
(diff and staged blobs). The repo configures no formatter or linter. None of the touched
paths matches the forbidden pattern, and `gitleaks stdin --redact --ignore-gitleaks-allow`
is clean on all four files. New lines are ≤ 99 columns, and `leaves.py` already has lines up
to 110.

## Housekeeping note

The "pointed back at `leaves`" run above wrote its log to an untracked file in the worktree,
`$PDCA_WORKTREE/.git-c4-leaves-seam.log`. It is not part of `patch.diff`. I did not remove it,
because cleanup is the harness's job.

## Carried NEEDS-HUMAN from Plan (not a new dependency)

Plan flagged that #505's "tests green unmodified" constraint is relaxed here by #1059's
ruling, which allows one retarget. This patch uses exactly that one retarget
(`test_evidence_provenance.py:480`). Confirm at sign-off that the ruling stands.

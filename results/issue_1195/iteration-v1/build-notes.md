# Build notes: issue 1195, leaves-publisher-confine-module

Target: eduralph/pdca-harness @ main (worktree base `3192c44`). Line numbers marked
"base" are `HEAD:template/src/pdca_harness/leaves.py`. Line numbers marked "post" are the
patched files in `$PDCA_WORKTREE`.

## What changed

1. **New `template/src/pdca_harness/publisher_confine.py`** (545 lines)
   - post :1-7 is a module docstring: what the module is, that it was split out of `leaves`
     (#505 §1), and that it never imports `leaves` and imports `publish` only lazily.
   - post :8-23 is the #931/#932 trust-boundary rationale, moved **verbatim** from base
     leaves.py:11125-11138 and framed by the same separators.
   - post :24-36 holds the imports: stdlib only (`contextlib os re shutil stat subprocess
     sys tempfile`, `pathlib.Path`), plus `from .config import Config` for the
     annotations. `config.py` imports only stdlib (config.py:8-15), so ADR-0008 holds and
     `leaves` is not loaded. An AST pass found no undefined name and no unused import in
     the new module.
   - post :37-87 holds the seven constants, verbatim from base 11140-11189
     (`_PUBLISHER_DROP_NAMES` … `PUBLISH_COPY_MARKER`, the `PUBLISH_COPY_*` comment block
     included).
   - post :90-115 is `_primary_checkout`, verbatim from base 1627-1652, with its
     function-level `from . import publish  # lazy: …` (post :107, base :1644). There is
     one copy: nothing in `leaves` re-implements it.
   - post :118-545 holds the ten functions, verbatim from base 11190-11619
     (`_publisher_drop_keys` … `_publisher_git_refusal`). This includes `_publisher_copy`'s
     own lazy `from . import publish` (post :327).
   - I checked that the move is verbatim mechanically: each base range (1627-1652,
     11125-11138, 11140-11189, 11190-11619) is a substring of the new file. No messages
     changed. The stderr prefix `leaves:` in `_discard_publisher_copy` / `_publisher_copy`
     stays as it was, since the brief requires "no behaviour or message change".
2. **`template/src/pdca_harness/leaves.py`**
   - post :77-83 (hunk `@@ -73,6 +73,14 @@`): `from .publisher_confine import (…)  # noqa:
     F401` brings in all 18 names, so every existing `leaves.<name>` still resolves. That
     covers sweep.py:105,110,120,133,334, `run_publish`, `_bundle_targets` (post :1635),
     `_known_targets` and the tests.
   - Base 1627-1654 is removed (`_primary_checkout` plus its two trailing blanks). The
     section comment at base 1592-1626 stays, so it now sits directly above
     `_bundle_targets` (post :1635).
   - Banner split (hunk `@@ -11121,502 +11101,8 @@`): base 11120-11123 (the separator and
     the "Leaf 5 — Publish …" header) stays at post :11100-11103. Base 11124-11138 (the
     rationale) is replaced by a one-line pointer at post :11104 that names
     `publisher_confine`. The closing separator stays. Base 11140-11619 (the cluster) is
     removed. `run_publish` follows at post :11108.
3. **`template/tests/test_publisher_confine_boundary.py`** (new, 5 tests).
   - It loads the module only inside tests, through `importlib.util.find_spec` /
     `importlib.import_module`. The file's top level imports only stdlib.
   - (1) the new module's AST DEFINES all 18 names.
   - (2) `leaves.py`'s top-level AST defines none of the 18, and imports all 18 from
     `.publisher_confine`.
   - (3) `leaves.<name> is publisher_confine.<name>` for each name, and `sweep.leaves.*`
     resolves for the three names sweep uses.
   - (4) the module's source imports `leaves` nowhere (not even lazily), and imports
     `publish` nowhere at load.
   - (5) a fresh `sys.executable` subprocess, with the package's parent on `PYTHONPATH`,
     imports the module and has neither `pdca_harness.leaves` nor `pdca_harness.publish` in
     `sys.modules`.

## What I ruled out

- **Re-exporting only the names `sweep`/tests use** (3 + `_primary_checkout` + the ones
  `run_publish` calls) instead of all 18. That is fewer names in the import, but the
  criterion says "every `leaves.<name>` the existing tests … use still resolves". A full
  re-export rules out a miss for about 6 extra import lines. Python does not care about
  unused names. The target has no ruff/flake8 gate (its `.pre-commit-config.yaml` runs
  gitleaks and a forbidden-file hook only), so `# noqa: F401` just documents intent.
- **Importing `Config` under `TYPE_CHECKING`**: not needed. `config` is stdlib-only and
  does not import `leaves`, and test (5) proves the fresh import stays clean.
- **Updating `docs/design/architecture/05-building-block-view.md:24`**, which lists module
  line counts. It is a dated snapshot (it says `leaves.py` has 11,470 lines; base has
  11,797). The brief's scope is the move only, so I left it.
- `sweep.py` is not touched. #1076 repoints it, as the brief says.

## Refutation of my own test (forced)

- **(a) Genuine red? Yes.** I ran the project's C4 gate `engine/scripts/run-verify.sh`
  (PDCA_BUNDLE = my output dir holding `patch.diff`). It reverts the production hunks
  (new module + `leaves.py` cut) and keeps the test. Red leg: "Ran 5 tests … FAILED
  (failures=5)", every one an `AssertionError: … publisher_confine does not exist`, not
  an import failure (no `_FailedTest`). Green leg: "Ran 5 tests … OK". Verdict:
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **(b) Production path? Yes.** The tests parse and import the real
  `src/pdca_harness/publisher_confine.py`, `leaves.py` and `sweep.py`, found through
  `importlib.util.find_spec`. The subprocess imports the real package. Nothing is copied
  or mocked.
- **(c) Fixture includes the fault? Yes.** There is no fixture: the "fault" is the
  definitions living in `leaves.py` and the module being absent. The tests assert all 18
  names on both sides, against the real files. The second-copy check (test 2) would catch
  a half-done move where the module exists but `leaves` still defines a name.

## No-regression (T3)

I ran `engine/scripts/run-suite.sh` (both suites) inside my builder sandbox.

- **Driver suite: 4084 tests, 1 failure, 1 error.** Neither is a regression. I extracted
  the unpatched base (`git archive HEAD template`) and ran both there; they fail
  identically.
  - `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_gh_finds_no_login_in_the_os_keyring_either`
    fails with `PermissionError: [Errno 1]` from `socket.socket(AF_UNIX, …)` inside the
    test's own `_FakeSessionBus` (test_leaf_workspace_admission.py:776). My sandbox
    forbids that socket, and the failure comes before any production code runs.
  - `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests` fails
    because the host's `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` is not trusted.
    That is host state, unrelated to this move.
- **Root suite: 3 errors**, all `PermissionError` copying `.mcp.json` / `.claude/*` from
  the worktree. Those are the sandbox's unreadable placeholder files, not files this
  patch touches.
- The publisher-heavy suites (`test_leaf_workspace_admission`, `test_publish_slice`:
  130 tests) are otherwise green with the patch. They drive `run_publish` →
  `_publisher_copy` / `_publisher_git_refusal` / `_remove_publisher_copy` through
  `leaves`.
- No existing test file is modified.

Check's T3 re-runs the real suite outside my sandbox.

## Commit-readiness

The target's `.pre-commit-config.yaml` runs only gitleaks and the forbidden-file hook.
There is no formatter or linter. The patch adds no secrets and no machine-local files.
`git diff --check` is clean. The new code keeps the repo's style: a ≤92-column wrap on
new lines, and `from __future__ import annotations` first after the docstring and
comments.

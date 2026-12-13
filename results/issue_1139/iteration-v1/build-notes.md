# Build notes — issue 1139 / template-secret-guard-v11

Target: eduralph/pdca-harness @ `release/0.60` (`479b82f`), worktree
`pdca-harness.pdca-wt-l1`. Citations are line numbers on the patched tree unless marked "base".

## What changed

1. **`template/.secret-guard/activate.sh`**: replaced with a byte-for-byte copy of the root
   `.secret-guard/activate.sh` (`cp`, not re-edited). The source is the root `:61`
   `mark="# secret-guard managed hook v11"`. Base template `:53` read `… v10`, and the
   patched template `:61` reads `… v11`. The mode stays 100755, so the diff has no mode
   change. `cmp` with the root file is clean.
2. **`template/.pre-commit-config.yaml`**: replaced with a byte-for-byte copy of the root
   `.pre-commit-config.yaml`. The source is root `:21-22` (the `(?i)` comment and the
   `files: '(?i)…'` line). The diff is exactly those two lines, replacing base template
   `:21`. `cmp` is clean.
3. **`tests/test_secret_guard_sync.py`** (new). It has the shape of the peer
   `tests/test_workflows.py:94` `test_template_uses_the_repos_pins`: a module docstring
   stating what it guards and how to run it, `REPO = Path(__file__).resolve().parents[1]`
   at `:25`, and it reads files only (no copier, git or network).
   - `PAIRS` (`:28`) is the literal two-pair list. There is no glob, so a renamed file fails.
   - `EXCEPTIONS` (`:34`) is the named-exception escape hatch with a reason. It is empty.
     `test_exceptions_name_a_listed_pair_with_a_reason` (`:78`) keeps it honest.
   - `drift()` (`:45`) returns None only when the two copies are byte-equal. A missing or
     unreadable file (any `OSError`) gives a failure string, never a skip. On a mismatch it
     names the template path and its root counterpart. For `activate.sh` it also names both
     `managed hook vN` marks (`mark()`, `:39`). Bytes are compared, so a decode error cannot
     happen.
   - `SecretGuardSync` checks the real repo (`:63`, `:69`). `DriftCases` (`:86-117`) drives
     the same production `drift()` on a scratch tree for each Case in the brief: equal → pass;
     different → message with both paths and both marks; root missing → fail; template
     missing → fail.
4. **`.github/workflows/render-check.yml:53-55`**: a new step,
   `python -m unittest tests.test_secret_guard_sync -v`. It mirrors the `Workflows pin their
   actions…` step at `:49-51`, with the same comment about plain unittest being truthful for
   a copier-free module. Without this step CI never runs the module (brief, Test file).

The root guard is unchanged, as are `test-activate.sh` and doctor (out of scope per the
brief; doctor alignment is #1149). `copier.yml` names neither file, and neither is `.jinja`,
so they render verbatim. "Template and rendered output stay in step" is the point of this
change: a template file is brought in step with the repo's own copy.
`render-check.yml` is the repo's own workflow, not a template-shipped one, so it has no
`template/` counterpart to update.

## Red → green (project runner: pdca-pdca `engine/scripts/run-verify.sh`, the C4 gate)

Run with `PDCA_BUNDLE=$PDCA_DO_OUTPUT PDCA_WORKTREE=<worktree>`:

- Green leg: `Ran 7 tests … OK`.
- Red leg (`git apply -R --exclude=tests/*` restores the v10 template files): `FAILED
  (failures=2)`, with these messages:
  - `template/.secret-guard/activate.sh differs from .secret-guard/activate.sh (template v10, root v11)`
  - `template/.pre-commit-config.yaml differs from .pre-commit-config.yaml`
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, exit 0.

Other checks with the patch applied:
- `template/tests/test_doctor.py`: 78 OK. Its `GUARD_SCRIPT` fixtures copy the template
  `activate.sh`, so this confirms v11 does not break it, matching Plan's baseline.
- `tests.test_workflows`: OK.

## Self-refutation

- **(a) Genuine red?** Yes. The gate's red leg reverted only the two template files, kept the
  test, and the run went red with 2 failures, one per template file, each named. Those are
  the C4 gate's own red/green legs above.
- **(b) Production path?** Yes. The test reads the actual `template/.secret-guard/activate.sh`
  and `template/.pre-commit-config.yaml` that copier renders verbatim into instances, and
  compares them with the actual root files. The `DriftCases` scratch-tree tests call the
  same `drift()` the repo check uses, not a copy of it.
- **(c) Fixture includes the fault?** Yes. The red-leg fixture is the real unpatched
  `release/0.60` template (v10 and the non-`(?i)` pattern), not a curated sample. The
  scratch cases also cover the missing-file faults the brief lists.

## Commit-readiness

The target's hooks are the guard hooks in `.pre-commit-config.yaml`: `forbid-machine-local-files`
plus two gitleaks hooks. The repo configures no formatter or linter (no ruff, black or flake8 config).
- `pre-commit run --files …` could not run in the sandbox. It needs to fetch
  `https://github.com/gitleaks/gitleaks` (Proxy CONNECT aborted), and that is an environment
  limit, not a patch fault. Instead I ran the installed `gitleaks dir` over each of the 4
  touched files: "no leaks found" for each.
- `forbid-machine-local-files` is a path regex. No touched path matches it.
- `py_compile` passes, and no line exceeds 100 characters (the peer test's width).
- The untracked `.claude/*` and `.mcp.json` in the worktree are sandbox placeholders. They are
  not part of the patch and must not be staged.

## Considered / ruled out

- **Comparing only the hook block of `.pre-commit-config.yaml`.** Ruled out. The brief's
  Success criterion asks for byte-identity, and Plan-review settled this. A future repo-only
  hook goes into `EXCEPTIONS` with its reason.
- **Discovering pairs by glob over `template/.secret-guard/`.** Ruled out. The brief requires
  a literal list, so a rename fails loudly.
- **Running the module through `tests/run_root_suite.py`.** Not needed: that wrapper exists
  for copier-skipping suites. This module has no skips, so it uses plain unittest, like
  `test_workflows`.

## For the PR (user impact)

Instances rendered or updated from this release get guard v11. v11 refuses Git < 2.36
(root `.secret-guard/activate.sh:71`). Doctor will report an already-activated v10 hook as
stale until activation is re-run, which is the intended upgrade path. Use `Refs #1139`, not
`Closes`, because the target is `release/0.60`. Then merge forward to `main`.

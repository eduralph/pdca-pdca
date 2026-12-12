# Advisory code review — issue 1139 / template-secret-guard-v11

Lenses: correctness bugs introduced by the patch, and reuse/simplification/efficiency.
Grounded on `$PDCA_TARGET` (patched `release/0.60` tree).

**Verdict: clean on both lenses. No NEEDS-HUMAN findings.**

What I checked (no findings raised):

- `template/.secret-guard/activate.sh` and `template/.pre-commit-config.yaml` are byte-identical to the root `.secret-guard/activate.sh` and `.pre-commit-config.yaml` (`cmp` on the target tree). These are verbatim copies, not re-edits, as the brief requires.
- `tests/test_secret_guard_sync.py:53-72` (`drift`) reads both files before it looks at `EXCEPTIONS`. So an exception can never cover a missing file or a read error (`OSError`, including `IsADirectoryError` and `PermissionError`). This fixes the round-1 T5 finding. `tests/test_secret_guard_sync.py:163-185` proves it at the module level and at the repository-check level. The nested `SecretGuardSync(...).run(result)` collects subTest failures into `result.failures`, so that test can fail. The test does no text decoding (it compares bytes, and `mark()` decodes only an ASCII `v\d+` match), so the brief's "decode error" fail-closed case cannot come up.
- The pair list at `tests/test_secret_guard_sync.py:36-39` is literal, with no glob, as the brief's Cases require. `exception_problems` (`:75-85`) rejects an entry that names an unlisted copy or gives a blank reason.
- The red leg works: `gate-logs/C4-verify.log` shows both pairs failing on the reverted tree. The failures name the template path, the root path and `template v10, root v11`. With the patch, 9 of 9 tests pass. I re-ran the module on the target and got `OK`.
- CI coverage (rubric: "Tests CI does not run"): the new step at `.github/workflows/render-check.yml:53-55` runs the module by name. The workflow has no `paths:` filter (`render-check.yml:10-13`), so a change to only the root guard still triggers the check. That meets the invariant that "a root change not carried to the template fails CI". The step uses plain `python -m unittest`, which is correct here: the module never skips, so the run_root_suite "all-skips is green" wrapper isn't needed.
- Reuse/simplification: `filecmp.cmp(shallow=False)` could replace the byte compare, but the test also needs the bytes for the `managed hook vN` message the brief requires, so the hand-rolled read is justified. The test follows the peer shape (`REPO = Path(__file__).resolve().parents[1]`, read-only, module docstring) from `tests/test_workflows.py`. Nothing here sits in a hot path.
- The template↔rendered-output rule doesn't apply: the two files are not `.jinja` and `copier.yml` names neither. No new `pdca.toml` key is added.

<!-- pdca:leaf-complete -->

Review #1139 — sync the release/0.60 template’s secret guard to the root v11 copies and prevent future drift in CI.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Byte parity for the two named files and a CI test that fails for either mismatch give the release a falsifiable success criterion (`brief.md:10`, `brief.md:25`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed and the new test retained, seven tests ran and the parity test failed on both files, naming the v10/v11 script marks and both config paths (`tests/test_secret_guard_sync.py:76`). |
| C3 Change | PASS | Both template files match the unchanged root bytes and the same v11 files reached a real Copier output, so the fix stays within the release sync scope (`template/.secret-guard/activate.sh:61`, `template/.pre-commit-config.yaml:22`). |
| C4 Verification (red→green) | PASS | On restoring the patch, the same seven tests passed with no skips and both byte comparisons succeeded, independently corroborating `gate-logs/C4-verify.log:40` (`tests/test_secret_guard_sync.py:69`). |
| C5 Causal adequacy | PASS | Restoring parity removes the source of the downgrade rather than masking it at activation. The Git capability check refuses unsupported versions and does not guard a path where support was already guaranteed (`copier.yml:13`, `template/.secret-guard/activate.sh:68`). |
| T1 Structure | PASS | The check compares a literal pair list against the actual source tree, and the pull-request render job names the module explicitly, so neither file can disappear from coverage by discovery or omission (`tests/test_secret_guard_sync.py:28`, `.github/workflows/render-check.yml:55`). |
| T2 Shape | PASS | Shell syntax, pre-commit config validation, workflow checks, docs lint, the 76-page render/link audit and both host docs checkers passed on rerun, consistent with `gate-logs/T2-docs.log:16` and `gate-logs/host-ci-docs.log:15` (`.github/workflows/docs-check.yml:40`). |
| T3 Runtime | PASS | All 78 doctor tests passed locally, and `gate-logs/T3-suite.log:90` and `gate-logs/T3-suite.log:3877` show 59 root tests including update compatibility and 3,910 driver tests with four skips (`template/tests/test_doctor.py:994`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check, so the substantive audit must rerun at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the named exception waive only content differences — an injected PermissionError on an existing template file failed without an exception but all three repository checks passed with one, contrary to the brief’s fail-closed rule (`tests/test_secret_guard_sync.py:63`, `tests/test_secret_guard_sync.py:72`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm whole-file parity and the inherited Git ≥ 2.36 floor are right for 0.60, with doctor alignment left to #1149, and clear the affected-path prior-art check whose merged and closed/rejected results cannot be replayed from this bundle (`template/.secret-guard/activate.sh:71`, `template/src/pdca_harness/doctor.py:718`, `brief.md:27`). |

The brief records a merged-history query by all four guard paths and no closed-unmerged matches for those same paths. An independent path-scoped Git query returned only the synthetic base commit for the six reviewed paths, including the two root reference files. The target has no remote or tags, so it cannot corroborate the tracker search or replay prior-release update compatibility. The frozen T3 log shows the update tests ran. The C5 production-path log marks this root-suite test out of scope for its driver-import scan, so the C5 verdict rests on byte comparisons and the actual Copier render instead.

<!-- pdca:leaf-complete -->

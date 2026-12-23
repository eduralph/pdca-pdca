# Check gates — issue_1252

**Overall (gating): fail**

The Check 5/5/1: 5 correctness · 5 conformance · 1 validation.

## Correctness (5)

| Check | Result | Oracle | Rule | Evidence | Gating |
|---|---|---|---|---|---|
| C1 Spec | none | brief.md | — | — | no |
| C2 Reproduction (red pre-fix) | none | (no gate configured) | — | — | no |
| C3 Change | none | patch.diff | — | — | no |
| C4 fix verified: bundle test red pre-fix, green post-fix | unverifiable | ./engine/scripts/run-verify.sh | C4-verify | could not allocate a fresh bytecode cache for the C4 red leg (mktemp -d failed — is TMPDIR='' missing, unwritable or ful | yes |
| C5 added test exercises production, not a copy | pass | PDCA_PROD_PACKAGE=pdca_harness ./engine/scripts/run-prod-path.py | C5-prod-path | 1 added driver-suite test(s) import the production package 'pdca_harness' | no |

## Conformance (5)

| Check | Result | Oracle | Rule | Evidence | Gating |
|---|---|---|---|---|---|
| T1 Structure | none | (no gate configured) | — | — | no |
| T2 shape: docs lint + site render link audit | fail | ./engine/scripts/run-docs-check.sh | T2-docs | docs lint clean, site render + link audit FAILED (rc 1) | no |
| T2 host CI parity: target docs-check.yml on the pushed tree | fail | "$PDCA_BUNDLE/../../engine/scripts/run-host-ci.sh" | host-ci-docs | host CI parity on the patched tree — docs lint clean, site render + link audit FAILED (rc 1) | yes |
| T3 runtime: render/update-compat + offline driver suites | pass | ./engine/scripts/run-suite.sh | T3-suite | root suite OK, driver suite OK | no |
| T4 PR body has a user-impact opener + tracker id in both artifacts | deferred | ./scripts/pdca contribcheck | T4-contribution | pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish | yes |
| T5 Judgment | none | reviewer + human sign-off | — | — | no |

## Validation (1)

| Check | Result | Oracle | Rule | Evidence | Gating |
|---|---|---|---|---|---|
| Validation — fitness-to-purpose | none | human at sign-off | — | — | no |

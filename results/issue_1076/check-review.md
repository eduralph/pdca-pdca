Review of #1076, which keeps sweep imports, checkout discovery, and the two doctor footprint probes from loading the leaf and publishing machinery.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines four entry points, two forbidden modules, and a bundle with a resolvable checkout so an empty lookup cannot satisfy the criterion (`brief.md:30`, `brief.md:48`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, a fresh sweep import loaded both forbidden modules and all four scoped probes reached the forbidden-import assertion (`template/tests/test_sweep_import_light.py:98`, `gate-logs/C4-verify.log:16`). |
| C3 Change | PASS | The moved lock and target helpers retain their executable bodies and existing caller bindings, and the busy integration tree test still exercises the same lifecycle lock (`template/src/pdca_harness/integrate.py:97`, `template/src/pdca_harness/publish.py:43`, `template/tests/test_sweep.py:270`). |
| C4 Verification (red→green) | PASS | After stash pop, all six regression tests and all 20 existing sweep tests passed. The frozen C4 log independently records the six-test green leg and the reproduced red leg (`template/tests/test_sweep_import_light.py:102`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:148`). |
| C5 Causal adequacy | PASS | Both the eager and checkout-time import paths are removed. The production-path scanner misses imports inside subprocess strings, while the tests check the child’s package location, checkout result, and loaded modules (`template/src/pdca_harness/sweep.py:47`, `template/src/pdca_harness/sweep.py:76`, `template/tests/test_sweep_import_light.py:88`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The supplied diff matches the restored tree, and the regression and both helper modules are present in a fresh Copier render (`template/tests/test_sweep_import_light.py:142`, `template/tests/test_sweep_import_light.py:151`). |
| T2 Shape | PASS | All seven changed Python files compiled. Docs lint, the 76-page site link audit, and the host relative-link and ADR checks passed locally (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`, `.github/workflows/docs-check.yml:60`). |
| T3 Runtime | PASS | The frozen run passed 61 root tests including release-update cases and ran 4,092 driver tests with five skips. The sole local driver failure also reproduced on the base (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3879`, `template/tests/test_leaf_sandbox_install.py:1295`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm whether merged or closed/rejected work on the affected paths already supplies or rules out this fix — the one-commit review copy has no upstream history and the brief omits `publish.py` from its recorded search (`brief.md:122`, `template/src/pdca_harness/publish.py:43`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether removing leaf and publish imports from the four scoped paths warrants shipping the shared-helper refactor — the demonstrated benefit is reduced import coupling for checkout discovery and footprint inspection (`brief.md:48`, `template/tests/test_sweep_import_light.py:102`). |

Verification notes

- The red leg also reported three failures for helper imports and aliases that become available with the patch. The scoped probes independently failed their module-list assertions (`gate-logs/C4-verify.log:31`, `gate-logs/C4-verify.log:67`).
- In a disposable Git fixture, the patched sweep removed the marked orphan publisher copy and preserved both the live copy and the unmarked directory (`template/src/pdca_harness/sweep.py:322`, `template/src/pdca_harness/sweep.py:336`).
- The local driver ran 4,092 tests with 19 skips and one failure. The sandbox binary’s ownership failed the same trust assertion on both trees (`template/src/pdca_harness/leaves.py:689`, `template/tests/test_leaf_sandbox_install.py:1299`).
- The review copy has no release tags and system Python could not import the CLI-only Copier installation. Running the actual Copier CLI produced a fresh render where the 26 scoped tests passed. Release-update evidence comes from the frozen run (`tests/test_update_compat.py:55`, `gate-logs/T3-suite.log:77`).

<!-- pdca:leaf-complete -->

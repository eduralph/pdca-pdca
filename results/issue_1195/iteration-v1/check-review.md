Extract the publisher’s checkout-copy, environment-scrubbing and Git-refusal logic into an independently importable module while preserving the existing behavior and callers.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable import boundary, all 18 names, and the behavior and caller compatibility the extraction must preserve. `brief.md:8`, `brief.md:39`. |
| C2 Reproduction (red pre-fix) | PASS | On the stashed base, Git found the confinement code in `leaves.py` and no separate module. All five tests ran and failed on the missing-module assertion. `template/tests/test_publisher_confine_boundary.py:85`, `gate-logs/C4-verify.log:16`. |
| C3 Change | PASS | All 18 moved definitions match the base line for line, the trust-boundary rationale moved verbatim, and the retained leaf and sweep callers still resolve the same objects. `template/src/pdca_harness/publisher_confine.py:9`, `template/src/pdca_harness/leaves.py:77`, `template/tests/test_publisher_confine_boundary.py:107`. |
| C4 Verification (red→green) | PASS | The same five tests produced five assertion failures with the patch stashed and passed after it was restored. The frozen verifier recorded the same outcomes. `template/tests/test_publisher_confine_boundary.py:82`, `gate-logs/C4-verify.log:82`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the regression test reject a lazy `from pdca_harness import leaves` — an in-memory insertion passed the source audit because it recorded only the package name, and a fresh import cannot observe an uncalled function. `template/tests/test_publisher_confine_boundary.py:74`, `template/tests/test_publisher_confine_boundary.py:120`. |
| T1 Structure | PASS | The confinement module can be imported independently. A fresh process loaded neither leaf orchestration nor publishing, and the moved code added no capability probe or guard. `template/src/pdca_harness/publisher_confine.py:24`, `template/tests/test_publisher_confine_boundary.py:130`. |
| T2 Shape | PASS | Local docs lint and the 76-page render and internal-link audit passed, as did the workflow’s relative-link and ADR checks. Both frozen docs logs show passing lint and render audits. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`. |
| T3 Runtime | PASS | All 88 focused tests passed locally, including publisher copy, environment and sweep coverage. The frozen suites report 61 root tests and 4,084 driver tests, with five driver skips. `template/tests/test_leaf_workspace_admission.py:927`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3879`. |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The substantive audit runs at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN | Confirm the affected-path prior-art search rules out an earlier extraction — the brief records merged and closed-unmerged work for `leaves.py` and `sweep.py`, but the single-commit target cannot corroborate the history or PR search. `brief.md:75`, `template/docs/INTEGRATION.md.jinja:90`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the independently importable confinement module meets this slice of #505 §1 with the sweep migration scheduled under #1076. `template/src/pdca_harness/publisher_confine.py:1`, `brief.md:55`. |

The production-path scanner reported no static `pdca_harness` import. I reproduced that result and confirmed separately that the test’s `importlib` calls load the production module from the target source tree. The brief declares no external dependencies. `gate-logs/C5-prod-path.log:10`, `template/tests/test_publisher_confine_boundary.py:109`, `brief.md:63`.

<!-- pdca:leaf-complete -->

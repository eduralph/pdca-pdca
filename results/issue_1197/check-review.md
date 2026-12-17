Extract Do’s bundle input checks and Git-link safeguards from `leaves.py` into `pdca_harness.do_safety` while preserving behavior and existing callers.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm that #1059’s one-mock exception to #505’s unmodified-suite rule still applies — the provenance regression needs the retarget to keep checking Do’s refusal (`template/tests/test_evidence_provenance.py:480`, brief’s Plan-review response). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, all eight boundary tests failed assertions, including the missing module and the 106 definitions still in `leaves` (`template/tests/test_do_safety_boundary.py:128`, `template/tests/test_do_safety_boundary.py:144`). |
| C3 Change | PASS | The 106 moved definitions and the retained definitions matched the base AST, preserving the copy-in and recovery logic and leaving launch responsibility with `leaves` (`template/src/pdca_harness/do_safety.py:961`, `template/src/pdca_harness/leaves.py:5498`). |
| C4 Verification (red→green) | PASS | All 56 focused tests passed after stash pop. The frozen run corroborates the result and shows the retargeted provenance test’s expected missing-module error in the production-reverted leg (`template/tests/test_evidence_provenance.py:480`, [C4 gate log](gate-logs/C4-verify.log)). |
| C5 Causal adequacy | PASS | The production tests cover the moved and retained call sites. Restoring the old mock against patched production failed with `DoRefused not raised`, proving the retarget matters. The moved capability checks match the base (`template/tests/test_do_safety_boundary.py:180`, `template/tests/test_do_safety_boundary.py:196`, [production-path gate log](gate-logs/C5-prod-path.log)). |
| T1 Structure | PASS | A fresh interpreter loaded `do_safety` without `leaves`. All 106 compatibility bindings resolved to the moved objects, including `DoRefused` and the settings used by the worktree reader (`template/tests/test_do_safety_boundary.py:155`, `template/tests/test_do_safety_boundary.py:164`, `template/src/pdca_harness/worktree.py:244`). |
| T2 Shape | PASS | Local lint, the 76-page render, link and ADR audits, and docs checker tests passed. Both frozen runs also show clean lint and render link audits (`.github/workflows/docs-check.yml:40`, [docs gate log](gate-logs/T2-docs.log), [host CI parity log](gate-logs/host-ci-docs.log)). |
| T3 Runtime | PASS | The gate host passed 61 root cases including render and update compatibility, and the 4,101-case offline run reported five skips. The local host caveat is recorded below (`.github/workflows/render-check.yml:49`, [T3 suite log](gate-logs/T3-suite.log)). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit reruns at publish ([deferred T4 gate log](gate-logs/T4-contribution.log)). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed/rejected prior art for the existing provenance-test path — the brief records the `leaves.py` search and the one-commit snapshot cannot establish whether the retarget revisits declined work (`template/tests/test_evidence_provenance.py:480`, brief’s Prior-art check). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether this module boundary makes Do’s bundle and Git safeguards sufficiently reviewable on their own while keeping launch concerns in `leaves` (`template/src/pdca_harness/do_safety.py:4`, `template/src/pdca_harness/leaves.py:5498`). |

The independent red leg held the two patched test files in memory while reverting production. The 48 original provenance tests also passed against the pre-fix tree with their original mock binding. [C4 gate log](gate-logs/C4-verify.log)

The local root render and direct offline runs failed only the installed-`bwrap` trust assertion. An isolated rerun reproduced the same failure against both base and patched code (`template/tests/test_leaf_sandbox_install.py:1295`). The local root run skipped update compatibility because the snapshot lacks release tags. The frozen log shows all five update cases executed and passed. [T3 suite log](gate-logs/T3-suite.log)

<!-- pdca:leaf-complete -->

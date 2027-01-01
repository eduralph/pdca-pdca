Review of fail-closed Claude publisher confinement for inherited environment variables, named credential files, and writes to existing harness inputs.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an observable launch contract, the required fail-closed behavior, and the limits of recorder evidence. `brief.md:11`, `brief.md:25` |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the recorded publisher started without a `--settings` file and cases that require refusal still launched. `template/tests/test_publisher_leaf_sandbox.py:290`, `gate-logs/C4-verify.log:537` |
| C3 Change | PASS | The publisher launch, doctor, and shipped config agree on sandboxing by default and the explicit opt-out. `template/src/pdca_harness/leaves.py:8316`, `template/src/pdca_harness/doctor.py:507`, `template/pdca.toml.jinja:797` |
| C4 Verification (red→green) | PASS | The same 354-test selection produced 572 assertion failures on the base, then passed after restoring the patch. Both runs skipped the four opt-in live tests. The recorder verifies policy handoff. `template/tests/test_publisher_leaf_sandbox.py:339`, `gate-logs/C4-verify.log:7634` |
| C5 Causal adequacy | PASS | The production spawn receives a policy based on its inherited environment and refuses to launch on policy setup failure. This covers unknown variable names as well as known credentials. `template/src/pdca_harness/publisher_confine.py:1037`, `template/src/pdca_harness/leaves.py:8400`, `gate-logs/C5-prod-path.log:10` |
| T1 Structure | PASS | The driver makes the launch decision deterministically, and the import-boundary tests passed. `template/src/pdca_harness/leaves.py:8363`, `template/tests/test_publisher_confine_boundary.py:219` |
| T2 Shape | PASS | Independent docs lint, the 82-page render and link audit, and the workflow's permission-mode and ADR checks passed. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15` |
| T3 Runtime | PASS | The frozen run passed 62 root tests and 4,901 driver tests with six skips. The targeted runtime reruns also passed, including the keyring and installed bubblewrap checks. The disposable clone has no release tags for an update-compat rerun. `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3903` |
| T4 Contribution | N/A | The contribution texts are drafted after Check. Publish reruns the substantive audit. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN | Confirm the merged and closed or rejected work searches by affected path before sign-off. The brief records both searches. The local check covered all 34 paths and found only the synthetic base and no remote. `brief.md:58` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Verify that real Claude Code enforces the policy while the operator can still publish interactively. The nested namespace preflight passed, and the isolated review environment had no Claude login, so sign-off still needs both live runs. `brief.md:25`, `template/tests/test_publisher_leaf_sandbox.py:1881` |

For live sign-off on the intended Linux host with a test login:

1. From `template/` in the patched checkout, run `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_publisher_leaf_sandbox.RealClaudePublisher`. Require the confined and opt-out control sessions to execute and the test to pass.
2. On the patched instance at its normal bundle count, use a disposable accepted bundle with both contribution texts absent and set the Claude publisher to `interactive = true`. Run `pdca publish <id> --dry-run` from the instance root. Verify login, both texts, Read access to a saved oversized tool result, and completion of `/handoff`. Use a disposable forge target with no write-capable credential to observe the STOP hook rejecting a ready request.

<!-- pdca:leaf-complete -->

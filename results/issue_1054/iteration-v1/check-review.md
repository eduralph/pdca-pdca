Review of #1054, which moves the Claude Do builder to its own output directory and confines it with a driver-owned, fail-closed seed.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the writable roots, the zero-spawn refusal contract and the separate live acceptance check, so offline launch-policy evidence cannot be mistaken for real enforcement (`brief.md:17`, `brief.md:93`, `brief.md:160`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed and the new test retained, 16 focused tests produced 20 assertion failures, including the builder still starting in the instance root and receiving no settings-source flag (`template/tests/test_builder_sandbox_claude.py:497`, `template/tests/test_builder_sandbox_claude.py:544`). |
| C3 Change | PASS | The patch stays within the approved Do launch, seed, opt-out and coverage scope and relies on the existing lane-git guarantees for the shared object store (`template/src/pdca_harness/leaves.py:5041`, `template/src/pdca_harness/leaves.py:5457`, `brief.md:116`). |
| C4 Verification (red→green) | PASS | I restored the patch and reran all ten C4 test modules. They reported 356 tests with no failures and 15 skips, including the live cell. This verifies the offline regression, not live enforcement (`gate-logs/C4-verify.log:75`, `gate-logs/C4-verify.log:6062`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make an unreadable generated settings file refuse Do before spawn — injecting `EACCES` during seed readback still reached the fake builder once and left the bundle `BUILT`, so a seed the driver could not verify passed preflight (`template/src/pdca_harness/leaves.py:2949`, `template/src/pdca_harness/leaves.py:2993`, `template/src/pdca_harness/leaves.py:5449`). |
| T1 Structure | PASS | The launch remains deterministic and under the existing lane lock, and failures before spawn retain the output cleanup and lane rollback paths (`template/src/pdca_harness/leaves.py:2760`, `template/src/pdca_harness/leaves.py:5716`, `template/src/pdca_harness/leaves.py:5831`). |
| T2 Shape | PASS | The opt-out is documented in both the template and config reference. I reran the docs lint, the 72-page render and link audit, and the six checker tests successfully (`template/pdca.toml.jinja:518`, `docs/09-configuration-reference.md:166`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Confirm full-suite parity on a startable host — the frozen wrapper was red only on the out-of-scope publisher `PATH` assertion, which passed here before and after the patch. Local rendered and offline suites each reported 3,519 tests and failed only the installed-`bwrap` trust check, which also failed on the stashed base. Frozen update-compat passed, but this copy has no release tags (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1295`, `tests/test_update_compat.py:55`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The substantive audit is deferred to publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Clear prior art by affected file path against merged history and closed/rejected PRs — the path-scoped Git query returned only the synthetic base commit and the supplied evidence contains no closed-PR changed-file lists (`docs/05-check.md:1058`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Require a non-skipped `RealClaudeSandbox` pass before sign-off — the declared `claude-builder-sandbox-start` dependency was not exercised end to end because `bwrap` could not create a nested namespace here, and the gated launch uses a fake builder (`template/src/pdca_harness/doctor.py:198`, `template/tests/test_builder_sandbox_claude.py:364`, `template/tests/test_builder_sandbox_claude.py:1535`, `brief.md:111`). |

The production-path scanner’s frozen result matches an independent import check and the `driver.advance` calls in the tests (`gate-logs/C5-prod-path.log:10`, `template/tests/test_builder_sandbox_claude.py:65`, `template/tests/test_builder_sandbox_claude.py:439`). The focused pre-fix run reached its policy assertions, unlike some companion cases in the frozen C4 red leg that stopped during mock setup (`gate-logs/C4-verify.log:98`). The required host probe protects launch before any sandbox is assumed to exist. It is not a guard around an eager load-time side effect.

For live sign-off, run the following from the patched checkout’s `template/` directory on a host where the sandbox starts. Require a completed pass, including the permitted read and commit, denied writes, and STOP-hook result. A skip is not evidence.

```sh
PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox
```

<!-- pdca:leaf-complete -->

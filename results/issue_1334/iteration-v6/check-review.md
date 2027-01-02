Review #1334, which confines Claude Code publisher commands and file tools while preserving CLI login and contribution drafting.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an observable launch contract, the approved boundary, and the separate live evidence owed for vendor enforcement (`brief.md:11`, `brief.md:25`, `brief.md:31`). |
| C2 Reproduction (red pre-fix) | PASS | On the stashed pre-fix tree the recording process started without its required settings file. The three test modules produced 552 assertion failures across 246 tests (`template/tests/test_publisher_leaf_sandbox.py:294`, `gate-logs/C4-verify.log:7373`). |
| C3 Change | PASS | The patch delivers the approved publisher boundary at launch, with a refusal before spawn when policy setup fails, a matching doctor check, and the shipped opt-out (`template/src/pdca_harness/leaves.py:8400`, `template/src/pdca_harness/doctor.py:499`, `template/pdca.toml.jinja:809`). |
| C4 Verification (red→green) | PASS | After restoring the patch, the same three modules plus the confinement boundary suite reported OK across 253 tests with three skips. The frozen gate also ran both legs and recorded the live publisher skip (`gate-logs/C4-verify.log:74`, `gate-logs/C4-verify.log:7374`). |
| C5 Causal adequacy | PASS | The production spawn tests cover both loaded deny sources, both linked path resolutions, and the linked-worktree case against real Git. They exercise the launch boundary identified in the brief, including fail-closed refusal (`template/tests/test_publisher_leaf_sandbox.py:243`, `template/tests/test_publisher_leaf_sandbox.py:769`, `template/tests/test_publisher_leaf_sandbox.py:1013`, `template/tests/test_publisher_leaf_sandbox.py:1529`). |
| T1 Structure | PASS | The confinement module still passes the import-boundary suite, and the driver makes the launch decision before the model runs (`template/tests/test_publisher_confine_boundary.py:9`, `template/src/pdca_harness/leaves.py:8363`). |
| T2 Shape | PASS | Local lint, the 82-page render and internal-link audit, the docs checker tests, and the permission-mode tests passed. The two frozen docs logs agree, and the shared-folder deadline is documented (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`, `docs/03-plan.md:617`). |
| T3 Runtime | PASS | The frozen root and offline driver suites reported OK across 62 and 4,898 tests respectively. Targeted reruns passed, including the real nested sandbox and publisher keyring cells (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3890`, `template/tests/test_leaf_sandbox_install.py:1301`, `template/tests/test_leaf_workspace_admission.py:1251`). |
| T4 Contribution | N/A | The contribution texts are drafted after Check. The gate recorded the expected absence and reruns the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded prior-art pass is sufficient for sign-off — the brief identifies affected source paths and merged and rejected work, while the review copy has one synthetic commit and no remote for independent corroboration (`brief.md:58`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm authenticated Claude Code enforces the policy and the interactive publisher remains usable — Linux sandbox preflight passed, and the offline recorder establishes the driver's handoff to the CLI. Vendor enforcement, login, saved outputs, `/handoff`, and the STOP hook still need live evidence (`template/tests/test_publisher_leaf_sandbox.py:1761`, `brief.md:25`). |

For sign-off, run the headless cell from `template/` on a sandbox-capable host with a logged-in Claude Code and dummy test credentials. Confirm the confined run blocks the protected reads and writes and produces both texts, and the opt-out control establishes that the dummy values are reachable where expected. A skipped cell leaves the decision open.

```sh
PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_publisher_leaf_sandbox.RealClaudePublisher
```

For the interactive leg, use a fresh accepted test bundle with both contribution texts absent in the patched instance, with its normal bundle inventory. Set `[leaves.publisher]` to the Claude publisher agent with `interactive = true` and run `pdca publish --dry-run <test-issue-id>`. Confirm login, creation of both texts, Read access to a saved oversized output from a harmless command, and successful `/handoff`. Exercise the STOP hook with a recording `gh` stand-in and no real PR, and confirm the hook blocks `gh pr ready` before the stand-in runs. The launch configuration and dry-run entry point are in `template/pdca.toml.jinja:797` and `docs/08-command-reference.md:179`.

<!-- pdca:leaf-complete -->

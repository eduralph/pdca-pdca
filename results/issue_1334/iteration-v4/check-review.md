Review issue #1334’s fail-closed Claude publisher sandbox for operator credentials and existing files used after the session.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by affected path before accepting the scope. The brief records searches for the core modules, and a local history query across all 33 changed paths found only the synthetic base commit. Merged history and closed or rejected work cannot be independently checked from this bundle (`brief.md:58`). |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed and tests retained, 406 assertions failed across 233 cases, including the missing `--settings` policy on a real recorder spawn (`template/tests/test_publisher_leaf_sandbox.py:206`, `gate-logs/C4-verify.log:77`). |
| C3 Change | PASS | The publisher-only launch change and rendered opt-out match the agreed slice. The existing deterministic publish flow still owns contribution and Git operations (`brief.md:31`, `template/src/pdca_harness/leaves.py:8303`, `template/pdca.toml.jinja:797`). |
| C4 Verification (red→green) | PASS | Restoring the production patch made the same 233 cases pass with three skips. This confirms policy delivery and the tested refusals through `run_publish`, as the frozen C4 log also shows (`template/tests/test_publisher_leaf_sandbox.py:206`, `gate-logs/C4-verify.log:74`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the operator’s credential-file deny when composing read exceptions. A recorder spawn emitted both a dummy credential’s `denyRead` and a covering `allowRead`, which the code treats as taking precedence for sandboxed commands (`template/src/pdca_harness/leaf_confine.py:1020`, `template/src/pdca_harness/leaf_confine.py:1136`, `template/src/pdca_harness/publisher_confine.py:969`). |
| T1 Structure | PASS | Publisher policy remains outside the launch orchestration, doctor and launch share the same refusal check, and the confinement dependency tests passed (`template/src/pdca_harness/doctor.py:518`, `template/src/pdca_harness/leaves.py:8364`). |
| T2 Shape | PASS | Independently reran docs lint, the 82-page render and link audit, both docs test sets, the base link and ADR checkers, and `git diff --check` (`.github/workflows/docs-check.yml:40`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | An additional 242 related cases passed locally with 19 skips. The frozen full-suite output records 62 root and 4,885 driver cases passing with six driver skips (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3890`). |
| T4 Contribution | N/A | The contribution texts are drafted after Check. The gate deferred by design and runs the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Require policy discovery to agree with Git or refuse launch. In a linked worktree with an incomplete nested `.git`, Git resolved the enclosing common directory and the recorder received a policy whose write denies omitted it (`template/src/pdca_harness/leaf_confine.py:863`, `template/src/pdca_harness/publisher_confine.py:860`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm live Claude enforcement and the interactive workflow on the intended instance. The Linux namespace probe passed and the real CLI launched, then reported `Not logged in` in the isolated review environment. The recorder verifies policy delivery, so the authenticated tool outcomes and interactive checks remain owed (`brief.md:25`, `template/tests/test_publisher_leaf_sandbox.py:1498`). |

For authenticated headless sign-off, run this from `template/` on a host where the Claude sandbox starts. Expect the dummy-marker and write checks to pass, including the control leg.

```sh
PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_publisher_leaf_sandbox.RealClaudePublisher
```

For interactive sign-off, configure `[leaves.publisher]` with `family = "claude"` and `interactive = true` on the intended instance. Run `pdca publish <accepted-test-bundle-id>` against a disposable draft target. Verify login, both contribution texts, Read access to a large saved tool output, a passing `/handoff`, and the STOP guard’s denial of `gh pr ready`. `brief.md:25`, `docs/08-command-reference.md:179`, `template/pdca.toml.jinja:797`.

<!-- pdca:leaf-complete -->

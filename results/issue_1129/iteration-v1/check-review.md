Review #1129, which lets Do accept another owner's Git worktree re-add while preserving the launch-time directory identity required for driver writes and Git operations.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief distinguishes ordinary Git recreation from changes that must refuse copy-in and gives reproducible cases with and without a lane (`brief.md:8`, `template/tests/test_builder_sandbox.py:1411`). |
| C2 Reproduction (red pre-fix) | PASS | The independent pre-fix run rejected both real Git re-add cases, naming the peer entry beside a lane and `worktrees/` without one, as the frozen run also recorded (`gate-logs/C4-verify.log:103`, `gate-logs/C4-verify.log:126`). |
| C3 Change | PASS | The three-file patch matches the supplied checkout and stays within the Do audit, its tests, and its documentation (`template/src/pdca_harness/do_safety.py:1711`, `template/tests/test_builder_sandbox.py:1379`, `docs/04-do.md:503`). |
| C4 Verification (red→green) | PASS | The same 79 tests produced five expected failures with the fix stashed and passed after it was restored, including the refusal controls for the driver's own directories (`template/tests/test_builder_sandbox.py:1419`, `template/tests/test_builder_sandbox.py:1456`, `gate-logs/C4-verify.log:134`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve strict identity at put-back time. A concurrent Git re-add after inspection can leave a repair aimed at the new directory. A mocked identity check reported the replacement while the write guard still allowed it (`template/src/pdca_harness/do_safety.py:1905`, `template/src/pdca_harness/do_safety.py:2003`, `docs/04-do.md:492`). |
| T1 Structure | PASS | The shipped Do implementation and discoverable driver tests carry the change in their existing locations, alongside the user-facing audit contract (`template/src/pdca_harness/leaves.py:5367`, `template/Makefile:95`, `docs/04-do.md:458`). |
| T2 Shape | PASS | The independent docs lint, 81-page render and link audit, workflow checker tests, and base link and ADR checkers all passed, matching the relevant frozen evidence (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | An additional 105 related tests passed independently. The frozen full suite reports 62 root tests passing and 4,403 offline driver tests run with five skips (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3890`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The gate deferred the audit to its required publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the merged and closed or rejected work search covered `template/tests/test_builder_sandbox.py` so sign-off accounts for prior decisions behind the changed refusal tests. Plan records searches for the production and docs paths but omits the test path (`brief.md:51`, `docs/05-check.md:1375`, `template/tests/test_builder_sandbox.py:1269`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | At sign-off, decide whether the exercised cases cover the concurrent worktree use this fix is meant to support, including the brief's intentional refusal window while Git writes a backlink (`brief.md:33`, `template/tests/test_builder_sandbox.py:1379`). |

The production-path scanner covers new test files and this patch edits an existing one (`gate-logs/C5-prod-path.log:10`). The independent replay drove the production `driver.advance` path and checked the transition to BUILT (`template/tests/test_builder_sandbox.py:224`, `template/tests/test_builder_sandbox.py:238`).

<!-- pdca:leaf-complete -->

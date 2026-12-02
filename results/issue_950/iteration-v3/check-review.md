Issue #950 adds an opt-in installer and a `doctor` check so Claude Code leaves can start their sandbox on Ubuntu hosts with AppArmor-restricted user namespaces.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a narrow host opt-in and a separate live acceptance test, with an explicit requirement to keep the stock sandbox policy in force (`brief.md:14`, `brief.md:17`, `docs/05-check.md:1036`). |
| C2 Reproduction (red pre-fix) | PASS | Stashing production changes while retaining both test files reproduced assertion failures for the missing installer output, managed PATH and required doctor row (`template/tests/test_leaf_sandbox_install.py:159`, `template/tests/test_leaf_sandbox_install.py:767`, `template/tests/test_leaf_sandbox_install.py:963`). |
| C3 Change | PASS | The reviewed changes stay within the installer, launcher, doctor and documentation scope. Host changes require the dedicated sudo target (`template/Makefile:53`, `template/Makefile:77`). |
| C4 Verification (red→green) | PASS | The independent red leg found 62 assertion failures in the new suite. After restoring the patch, 100 tests ran successfully with one live-host skip, consistent with `gate-logs/C4-verify.log:10` and `gate-logs/C4-verify.log:727`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the trusted installation usable when the leaf has no other `bwrap` on PATH — the reproduced launch resolves no executable despite a trusted copy, and doctor skips the namespace probe in that case (`template/src/pdca_harness/leaves.py:675`, `template/src/pdca_harness/doctor.py:808`, `template/tests/test_leaf_sandbox_install.py:843`). |
| T1 Structure | PASS | The refresh helper lives outside the PATH directory, so the shipped layout keeps command lookup confined to the managed binary (`template/scripts/install-leaf-sandbox.sh:38`, `template/scripts/install-leaf-sandbox.sh:185`). |
| T2 Shape | PASS | Bash syntax and AppArmor policy compilation passed. Docs lint, the 72-page render and link audit, and the host workflow's two docs checkers also passed independently (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The independent offline driver run completed 3,247 tests with three skips. The frozen gate also shows 52 passing root tests, including render and release-update coverage (`gate-logs/T3-suite.log:10`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2079`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Serialize host changes through rollback — a paused reinstall that failed after a successful concurrent uninstall restored the AppArmor profile and apt hook while leaving the copy and refresher absent (`template/scripts/install-leaf-sandbox.sh:223`, `template/scripts/install-leaf-sandbox.sh:251`, `template/scripts/install-leaf-sandbox.sh:274`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm on restricted Ubuntu that the one-path grant lets a fail-closed Claude sandbox execute Bash and that uninstall reverses it — the managed copy was absent here, so the live installed-copy test skipped (`brief.md:14`, `template/tests/test_leaf_sandbox_install.py:1070`). |

### Evidence and prior art

- The production-path scanner confirmed the new suite imports `pdca_harness`. The suite also exercised the relocated installer and the real launcher with fake host state. On the red leg the existing doctor suite separately raised a setup `AttributeError` when it tried to mock the new helper. C4 rests on the new suite's assertion failures and the restored green run. `gate-logs/C5-prod-path.log:10`, `gate-logs/C4-verify.log:24`, `template/tests/test_doctor.py:346`.
- The reviewed tree matches the patch, and the disposable base matches upstream `main` at `6e3dc018835f`. I checked merged history by all nine affected paths and compared them with the changed-file lists for all ten closed, unmerged PRs. Three rejected PRs touched the review docs or launcher and concerned review-cycle behavior. Relevant merged work covered dependency detection, sandbox refusal, and the manual workaround. The open #917 has planned overlap assigned to #950 in the brief. [Merged history](https://github.com/eduralph/pdca-harness/commits/main/) · [PR #290](https://github.com/eduralph/pdca-harness/pull/290) · [PR #563](https://github.com/eduralph/pdca-harness/pull/563) · [Issue #917](https://github.com/eduralph/pdca-harness/issues/917)
- The single-commit review checkout lacks historical release tags. I used the frozen log for the release-update leg. `gate-logs/T3-suite.log:83`.
- Here AppArmor was enabled and the restriction sysctl was `1`. The stock probe exited 1 at namespace creation and the production doctor probe returned MISSING with the install hint. The generated profile compiled with the real `apparmor_parser` in compile-only mode. Loading the profile, exercising the managed copy, and running Claude's sandbox with it still require the host check.

### Live host confirmation

From a rendered instance configured for a headless Claude Check or Plan advisory leaf, run `pdca doctor` as the leaf user and confirm the required `nested user namespaces (bwrap)` row says MISSING and names the installer. Run `make sandbox-install` and then `pdca doctor` again as the leaf user. Expect the row to say OK.

Run a headless Bash smoke test using the launcher's PATH rule and fail-closed sandbox settings.

```bash
leaf_path="$(PYTHONPATH=src python3 -c 'import os; from pdca_harness.leaves import sandbox_path; print(sandbox_path(os.environ["PATH"]))')"
PATH="$leaf_path" claude -p --setting-sources project \
  --settings '{"sandbox":{"enabled":true,"allowUnsandboxedCommands":false,"failIfUnavailable":true}}' \
  --allowedTools 'Bash(echo ok)' --output-format stream-json --verbose \
  -- 'Use the Bash tool to run echo ok exactly once.'
```

Check the Bash tool result for `ok`. Run `make sandbox-uninstall` followed by `pdca doctor` and confirm the row returns to MISSING while the sysctl stays at `1`. Record the three doctor outcomes and Bash result in the bundle's `MANUAL-VERIFICATION.md`.

<!-- pdca:leaf-complete -->

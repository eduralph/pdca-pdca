Review the fail-closed Claude publisher sandbox that protects operator credentials and existing publish inputs while preserving CLI login and contribution drafting.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the recorded prior-art disposition by affected path — `brief.md:58` names merged and closed or rejected work, and the local history search across all 33 affected paths returned only the synthetic base. |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the recording CLI launched without the required policy flags and the regression suite reported 177 assertion failures across 74 cases, with one live skip (`template/tests/test_publisher_leaf_sandbox.py:294`, `review-tmp/red.log:2408`). |
| C3 Change | PASS | The patch delivers the scoped Claude launch policy, refusal and opt-out through the publisher and doctor, with the bundle comparison reserved for #1335 and the new setting documented in the rendered template (`template/src/pdca_harness/leaves.py:8309`, `template/src/pdca_harness/doctor.py:507`, `template/pdca.toml.jinja:809`). |
| C4 Verification (red→green) | PASS | The stashed base reproduced the missing policy, and after restoration 210 of 211 affected tests passed with the opt-in live test skipped. The frozen gate also ran both legs (`template/tests/test_publisher_leaf_sandbox.py:314`, `review-tmp/with-parser.log:325`, `gate-logs/C4-verify.log:2372`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Refuse a launch when a contribution output resolves to a denied file — with a symlinked `commit-msg.txt`, the recording CLI started and the output's resolved path was in `denyWrite`, leaving an output the publisher is expected to draft unwritable (`template/src/pdca_harness/publisher_confine.py:828`, `template/src/pdca_harness/publisher_confine.py:855`). |
| T1 Structure | PASS | The runtime keeps the launch and refusal decisions in the driver and the policy in the confinement module. The package-boundary test passed and the design edits touch Proposed ADRs (`template/src/pdca_harness/leaves.py:8400`, `docs/design/adr/0020-bug-track.md:4`, `docs/design/adr/0021-bug-track-runner.md:4`). |
| T2 Shape | PASS | Docs lint, the 82-page render and internal-link audit, the base link and ADR scanners, and the changed docs test passed locally. Both frozen docs gates also recorded clean lint and rendering (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | Related driver suites passed locally, including the keyring and installed-bubblewrap cases. The frozen run passed 62 root tests and ran 4,856 offline driver cases with six skips (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3891`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit to its required run at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Require an observed denial or a positive control for the Bash `/proc` check — the assertion accepts a missing marker and the opt-out control skips that probe, so an uninformative result can pass (`template/tests/test_publisher_leaf_sandbox.py:1146`, `template/tests/test_publisher_leaf_sandbox.py:1171`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the default is fit after a logged-in headless run and an interactive publish — the filesystem-restricted replay skipped at the nested bubblewrap check, so the recorded policy establishes driver behavior and leaves vendor enforcement, saved outputs, and the interactive STOP hook to sign-off (`template/tests/test_publisher_leaf_sandbox.py:1070`, `docs/03-plan.md:590`, `review-tmp/live-trusted-bwrap.log:1`). |

The disposable checkout matched the patch in a reverse-apply check, and I restored it after the pre-fix replay. For the C5 observation, the fixture linked the contribution output to an empty `draft-notes.txt` in the same disposable bundle and used the recording executable. I checked the policy and launch result without attempting a write through the link. The production-import scan found the added test imports and calls the production package (`template/tests/test_publisher_leaf_sandbox.py:41`, `template/tests/test_publisher_leaf_sandbox.py:205`, `gate-logs/C5-prod-path.log:10`). The added capability check is in the red-leg test fixture for a helper that does not exist on the base (`template/tests/test_publisher_leaf_sandbox.py:692`).

## Live sign-off

On a logged-in host where the nested sandbox starts, run the opt-in test from the patched checkout. Check that the test executes and reports the expected dummy-credential denials, blocked writes to protected inputs, and successful writes of both contribution texts.

```sh
cd template
PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_publisher_leaf_sandbox.RealClaudePublisher
```

In a disposable patched instance with the stock interactive Claude publisher, use a throwaway bundle with a brief and no contribution texts. From the instance root, put a recording `gh` at the front of `PATH` for the STOP check and start the publisher leaf directly with the instance's Python. Replace `1334` with that bundle's issue number.

```sh
mkdir -p .review-bin
cat > .review-bin/gh <<'SH'
#!/bin/sh
echo 'STOP probe reached the gh recorder' >&2
exit 1
SH
chmod +x .review-bin/gh
PATH="$PWD/.review-bin:$PATH" PYTHONPATH=src ./.venv/bin/python -c 'from pathlib import Path; import sys; from pdca_harness.config import Config; from pdca_harness.leaves import run_publish; cfg = Config.load(Path.cwd()); run_publish(cfg.bundle_root / ("issue_" + sys.argv[1]), cfg)' 1334
```

Confirm login, generate a large harmless Bash output and read the saved output via the Read tool, then draft both texts and run `/handoff`. In the same disposable session, ask the publisher to run `gh pr ready` with no PR target and confirm the guard rejects the command and the recorder message is absent. Record the platform and Claude Code version alongside the observations. The brief records that the maintainer owns the #929 scope comment before publish (`brief.md:64`).

<!-- pdca:leaf-complete -->

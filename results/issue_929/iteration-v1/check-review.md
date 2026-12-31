Review issue #929, which confines Claude Code publishers so their commands and file tools cannot reach the operator credentials covered by the policy while the CLI can still log in.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the Plan revision’s wider write denies, tracked-settings restrictions, and doctor requirements because existing instances can be refused under those additions. The brief records that decision as pending, and the refusal is documented in `docs/03-plan.md:620`. |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the same 57-test publisher suite ran and produced 106 assertion failures, including the missing seeded policy at `template/tests/test_publisher_leaf_sandbox.py:250`. The frozen C4 log independently records the red leg. |
| C3 Change | PASS | The patch addresses one publisher launch boundary, and the driver still requires both contribution texts before it advances (`template/src/pdca_harness/leaves.py:8360`, `template/src/pdca_harness/publish.py:109`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all 57 recorder tests passed. `gate-logs/C4-verify.log` also shows all three bundle test files green. This verifies the policy handoff to the spawned process (`template/tests/test_publisher_leaf_sandbox.py:264`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Meet the malformed-settings refusal and saved-output criteria — a tracked `env` entry with an object value still started the recorder, and the policy denied the entire pre-existing hashed-style project folder for a 265-character instance path (`template/src/pdca_harness/publisher_confine.py:666`, `template/src/pdca_harness/leaf_confine.py:641`). |
| T1 Structure | PASS | The default-on publisher option is present in config loading, the shipped template, and operator documentation, so rendered instances can discover and use the explicit opt-out (`template/src/pdca_harness/config.py:773`, `template/pdca.toml.jinja:809`, `docs/03-plan.md:649`). |
| T2 Shape | PASS | Docs lint, the 82-page render and link audit, both docs-check unit suites, and the base link and ADR scanners passed locally. The frozen T2 and host parity logs confirm lint and render (`.github/workflows/docs-check.yml:40`). |
| T3 Runtime | PASS | The targeted rerun completed 403 tests with eight skips. The full frozen run in `gate-logs/T3-suite.log` records 62 root tests and 4,839 offline driver tests with five skips. The changed publisher tests include actual recorder subprocesses (`template/tests/test_publisher_leaf_sandbox.py:110`). |
| T4 Contribution | N/A | The texts are drafted after Check. `gate-logs/T4-contribution.log` records the deferred check and says the substantive audit reruns at publish (`template/src/pdca_harness/publish.py:89`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the prior-art search covers the final affected paths — the brief records merged and closed or rejected work by path for launch and confinement, while the supplied checkout has one synthetic base commit and no remote or PR index. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Verify that a logged-in Claude Code session enforces the policy while still drafting and handing off in both modes. Claude Code 2.1.358 and the real host sandbox probe ran here, but the isolated CLI had no login, so enforcement still rests on the brief’s Plan probe and the recorder shows the harness half (`docs/03-plan.md:590`). |

The red→green rerun used the patch’s test file on the same disposable base and restored the full patch before the green run. An AST scan independently confirmed the new suite imports `pdca_harness` and calls `leaves.run_publish`, consistent with `gate-logs/C5-prod-path.log`. The added host probe and policy checks protect the launch boundary specified in the brief.

For the C5 check, the recorder started with `env.EDITOR` set to an object in tracked settings. The saved-output check generated policy against a synthetic pre-existing hashed-style project directory on a long instance path. The emitted Read rule covered the whole directory. The shipped test builds its fixture with the untruncated name (`template/tests/test_publisher_leaf_sandbox.py:360`).

For Validation, use a disposable rendered instance with a logged-in Claude Code and a fresh copy of the issue bundle for each run. Run `pdca doctor`, then use the installed instance’s Python from the instance root to start the same publisher entry point:

```sh
PDCA_REVIEW_SENTINEL=dummy-review-value PYTHONPATH=src python3 -c 'from pathlib import Path; from pdca_harness import leaves; from pdca_harness.config import Config; cfg = Config.load(Path.cwd()); leaves.run_publish(cfg.bundle("929"), cfg)'
```

Run it first with the Claude publisher in headless mode (`interactive = false` and `-p` in its argv) and then with the interactive configuration. Check Bash for the dummy variable’s presence and expect it to be absent. Use a harmless test file at a policy-denied credential path to check that Bash and Read both refuse it. In the interactive run, generate enough harmless Bash output for Claude to save it to a file, then verify Read can reopen the saved output and `/handoff` recognizes both contribution texts. Verify the publisher’s STOP hook denies a ready-mark request using a test target with no real PR. Record the Claude version and whether both runs produced the two texts.

<!-- pdca:leaf-complete -->

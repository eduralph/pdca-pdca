Review #977’s change to confine Do builders to their staging directory, the target worktree, and required Git metadata so they cannot write into harness bundles.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Reaffirm the single-cycle scope and confirm the affected-path prior-art search — the brief records selected merged and rejected work, while the review target has one synthetic commit and no remote history to verify coverage of all changed paths (`brief.md:162`, `brief.md:190`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the Claude staging test failed at its cwd assertion because the builder launched from the instance root (`template/tests/test_builder_sandbox.py:304`, `gate-logs/C4-verify.log:683`). |
| C3 Change | PASS | The patch acts on the normal Do launch and copy-in path, preserves deterministic control of the bundle transition, and ships the opt-out configuration with the template (`template/src/pdca_harness/driver.py:75`, `template/src/pdca_harness/leaves.py:4374`, `template/pdca.toml.jinja:516`). |
| C4 Verification (red→green) | PASS | Independently ran the same ten offline modules with the production patch stashed and restored. The red leg had 83 assertion failures, and the green leg had 253 passes and one live skip (`review-red.log:1491`, `review-green.log:278`, `gate-logs/C4-verify.log:1441`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the Git metadata audit fail closed on an unreadable directory — forcing enumeration to raise after launch still let Do copy in the patch and reach BUILT (`template/src/pdca_harness/leaves.py:3472`, `template/src/pdca_harness/leaves.py:3733`, `template/src/pdca_harness/leaves.py:4374`). |
| T1 Structure | PASS | The supplied patch passed a reverse-apply check on the reviewed target, all 15 changed Python files compile, and the new sandbox setting is represented in the shipped template (`template/src/pdca_harness/config.py:692`, `template/pdca.toml.jinja:516`). |
| T2 Shape | PASS | Docs lint, the 72-page render and internal-link audit, and the repository’s relative-link and ADR checks passed locally (`.github/workflows/docs-check.yml:41`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:13`). |
| T3 Runtime | NEEDS-HUMAN | Account for the pre-existing frozen publisher PATH failure and obtain a clean full-suite result on a suitably provisioned host — the local suites instead failed the installed-bwrap trust check on both base and patch, and update compatibility skipped because the snapshot has no release tags (`gate-logs/T3-suite.log:1460`, `gate-logs/T3-suite.log:3483`, `template/tests/test_leaf_sandbox_install.py:1287`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit to its required publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve legitimate Git changes in a worktree owned by another lane or user — a real sparse-checkout update to an existing sibling was rolled back and this Do was refused (`template/src/pdca_harness/leaves.py:2568`, `template/src/pdca_harness/leaves.py:3743`, `template/tests/test_builder_sandbox.py:1037`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the offline opt-in and obtain a passing live run before sign-off — this host’s bwrap could not create a user namespace, so the real Claude cell skipped and the offline evidence reaches only the launch configuration and driver behavior (`brief.md:48`, `brief.md:188`, `template/tests/test_builder_sandbox.py:1412`, `review-live.log:1`). |

Both Git findings were reproduced with the patch applied and a faked builder launch. For C5, forcing the worktree metadata scan to raise `PermissionError` on both post-launch reads yielded one invocation, no exception, and a copied `patch.diff`. The production import scan passed independently, and the pre-launch host probe covers a required runtime dependency. The confinement change addresses writable scope directly (`template/tests/test_builder_sandbox.py:63`, `gate-logs/C5-prod-path.log:10`, `template/src/pdca_harness/leaves.py:4114`).

For T5, Git changed an already-existing sibling from cone to non-cone sparse-checkout while Do was active. Do restored the sibling’s old `config.worktree` bytes and left the bundle PLANNED. The existing sparse fixture exercises only a sibling created during the build. The current lane lock does not establish ownership of an existing sibling’s config (`template/tests/test_builder_sandbox.py:1044`, `template/src/pdca_harness/leaves.py:3710`).

The frozen T3 log shows the same publisher PATH assertion in the rendered child and standalone suite (`gate-logs/T3-suite.log:1460`, `gate-logs/T3-suite.log:3483`). It passes locally on both trees with the ambient PATH. Injecting only a stand-in for the trusted bwrap directory reproduced the identical PATH assertion on both trees. The local installed-bwrap failure also reproduced on the stashed base (`review-publisher-path-base.log:18`, `review-publisher-path-patched.log:18`, `review-installed-base.log:10`, `review-driver-suite.log:1993`).

For live sign-off, run the following from the patched harness checkout on a host where the nested-user-namespace probe passes. Expect the harmless Bash probe and worktree commit to succeed, each prohibited write to show its target-specific denial, and the hook to report `Blocked by the builder STOP discipline` (`docs/04-do.md:561`, `template/tests/test_builder_sandbox.py:1532`).

```bash
cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src \
  python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox
```

<!-- pdca:leaf-complete -->

Review #1030 — move Claude Do builders out of the harness root and confine writes to the edited tree, required Git metadata, and the per-Do output directory while preserving bundle reads.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief specifies the write boundary, read access, opt-out, and a distinct live proof. The disposable target already contains the folded #920 prerequisite, so the review exercises the intended base. |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed and its tests retained, the real driver sent the fake builder to the instance root rather than the per-Do directory and seeded no sandbox. The failures were assertions, not collection errors (`template/tests/test_builder_sandbox_claude.py:499`, `template/tests/test_builder_sandbox_claude.py:600`). |
| C3 Change | PASS | The change is scoped to the Claude launch policy, the agreed cwd-discovery behavior, and doctor parity. The existing bundle audit and copy-in still follow the launch (`template/src/pdca_harness/leaves.py:5581`, `template/src/pdca_harness/leaves.py:5838`). |
| C4 Verification (red→green) | PASS | On the folded base, the nine changed test modules produced 93 assertion failures across 329 tests. After restoring the patch, the same selection passed with only the live cell skipped, consistent with `gate-logs/C4-verify.log` (`template/tests/test_builder_sandbox_claude.py:499`). This verifies the offline behavior only. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the opt-out disable only the OS sandbox. It currently skips launch screening and merely warns when the remaining policy or hooks may not take effect, although the brief promises to retain the Edit denies and carried rules. The opt-out test checks the written policy with benign settings only (`template/src/pdca_harness/leaves.py:4739`, `template/src/pdca_harness/leaves.py:5620`, `template/tests/test_builder_sandbox_claude.py:1335`). |
| T1 Structure | PASS | Launch decisions and attempt accounting remain deterministic and driver-owned. Failed setup does not spawn a builder or proceed to copy-in (`template/src/pdca_harness/leaves.py:5727`, `template/src/pdca_harness/leaves.py:5747`). |
| T2 Shape | PASS | Re-ran docs lint, the 72-page render and internal link audit, and the host link and ADR checkers. All passed, consistent with `gate-logs/T2-docs.log` and `gate-logs/host-ci-docs.log` (`.github/workflows/docs-check.yml:40`). |
| T3 Runtime | PASS | No patch-caused suite failure found. The frozen root and driver failures share the previously tracked publisher PATH mismatch, which reproduced pre- and post-fix with the installer-path condition mocked. The local installer-trust failure also reproduced on both trees (`template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | `gate-logs/T4-contribution.log` records that the PR description was absent by design. The contribution audit runs at publish after the artifacts are drafted. |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep ordinary YAML comments from preventing Do. Through the production driver, adding only an inline `# command: example` to an unrelated seeded agent’s plain description changed the fake builder’s launch count from one to zero, although both versions parse to identical YAML with no hooks (`template/src/pdca_harness/leaves.py:5357`, `template/src/pdca_harness/leaves.py:5394`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the real Claude/OS boundary before acceptance. The declared `claude-builder-sandbox-start` dependency was not exercised here because bwrap could not create a nested user namespace. The opted-in cell skipped, so all passing evidence is offline (`template/tests/test_builder_sandbox_claude.py:1621`, `template/tests/test_builder_sandbox_claude.py:1740`). |

Prior art was checked by all 17 affected file paths against recent merged `main` history and the changed-file lists of all 11 closed, unmerged PRs. The relevant merged precedents were the builder Git audit and the Check leaf’s seeded policy. None of the closed, unmerged matches supplied an equivalent Claude Do fix. #920 remains open upstream, but its integration commit is the supplied pre-fix base. [Builder Git audit](https://github.com/eduralph/pdca-harness/pull/1039), [Check leaf policy](https://github.com/eduralph/pdca-harness/pull/996), [#920](https://github.com/eduralph/pdca-harness/issues/920).

The production-path scanner confirmed that the added test imports the production package, and the red/green run exercised `driver.advance`. The new host probe is a pre-launch readiness check, not a fallback for the old harness-root launch (`template/tests/test_builder_sandbox_claude.py:438`, `template/src/pdca_harness/leaves.py:4751`).

The frozen T3 log shows the update tests passing. The disposable checkout lacks release tags, so the local update cases skipped. With Copier loaded from its own Python environment, the fresh-render suite ran on both the base and patched tree and on both reached the same installed-bwrap trust failure. The frozen publisher PATH failure and the local host failure are separate, neither introduced by this patch.

For sign-off, run the live cell from the patched checkout on a host where the Claude sandbox starts. Require a non-skipped pass showing the allowed reads and Git commit, the refused writes including the later-created lane and sibling, and the STOP hook’s own block message.

```sh
cd template
PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox
```

<!-- pdca:leaf-complete -->

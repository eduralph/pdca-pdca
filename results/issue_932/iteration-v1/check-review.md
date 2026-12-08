Issue #932 gives the publisher leaf a disposable, no-remote copy of the bundle’s Git base while the deterministic driver continues to publish from the real checkout.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a testable admission boundary, base selection, and fail-closed behavior while assigning the push and PR to the driver (`brief.md:4`, `brief.md:11`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, the updated test saw the publisher grant the actual checkout and failed on that assertion (`template/tests/test_leaf_workspace_admission.py:299`, `gate-logs/C4-verify.log:38`). |
| C3 Change | PASS | The eight changed paths stay within publisher grounding, its tests and prompts, and holder reclamation. The shared publish-base helper is already in the pre-fix tree (`template/src/pdca_harness/publish.py:769`, `template/src/pdca_harness/leaves.py:6765`). |
| C4 Verification (red→green) | PASS | The same 56 tests produced 27 assertion failures with the fix stashed and all 56 passed after restoring it, matching the frozen gate (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:343`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve added submodules in the publisher’s view so the contribution text describes the submitted change. In a real spawn with a Git-generated submodule addition, intent-to-add lost the gitlink commit ID and `git diff` showed a deleted empty file (`template/src/pdca_harness/leaves.py:6611`, `template/tests/test_leaf_workspace_admission.py:1859`). |
| T1 Structure | PASS | The marker precedes clone creation and sweep classifies holders by ownership and creator liveness, preserving live and unowned holders in the tested cases (`template/src/pdca_harness/leaves.py:6582`, `template/src/pdca_harness/sweep.py:125`). |
| T2 Shape | PASS | The independent docs lint and 72-page rendered link audit passed, matching both frozen docs checks (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The admission, publish, and sweep suites passed all 143 local tests. The frozen host ran 52 root cases, including release updates, and 3,219 driver cases with two skips (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2079`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check, and the required substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether sign-off requires confirmation against a live forge — the push reached a real local origin, and draft PR creation was exercised through a recording `gh` stand-in (`template/tests/test_leaf_workspace_admission.py:1503`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that removing the real checkout from the publisher’s grant satisfies #932’s threat scope — the leaf retains filesystem access to that checkout, and driver-side Git hardening is tracked in #933 (`docs/03-plan.md:591`). |

The prior-art check covered merged history by all eight changed paths plus `publish.py` and compared the changed-file lists of all 10 closed, unmerged PRs. The overlapping rejected work concerned stack, gate, or iteration behavior. The merged credential scrub and base helper are present in the reviewed base. [Credential scrub #995](https://github.com/eduralph/pdca-harness/pull/995) · [Base helper #915](https://github.com/eduralph/pdca-harness/pull/915)

<!-- pdca:leaf-complete -->

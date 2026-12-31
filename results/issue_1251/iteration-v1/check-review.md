Review #1251, which preserves evidence from failed or unverifiable integration re-gates after worktree cleanup and identifies the cause in wave-stop and carry messages.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable outcomes for full log retention, repeated runs, both reporting paths, and the existing stop and exit behavior. Each can be exercised offline with Git and real shell gate rows. `brief.md:10` |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the 25-case evidence suite ran and produced 22 assertion failures, including missing post-sweep logs and the false one-fix combination message. `template/tests/test_regate_evidence.py:291` |
| C3 Change | PASS | Evidence reaches both the wave-stop and carry paths within the planned scope, with the existing fail-over-unverifiable ranking and stop decisions intact. `template/src/pdca_harness/flow.py:2654`, `template/src/pdca_harness/flow.py:3428`, `template/src/pdca_harness/flow.py:5591` |
| C4 Verification (red→green) | PASS | All 56 focused tests passed after restoring the patch, including the 5,000-line capture, timeout, post-sweep retention, and carry cases. The frozen gate also recorded red and green legs for both test modules. `template/tests/test_regate_evidence.py:90`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:26` |
| C5 Causal adequacy | PASS | Both callers now retain the captured output from the shared integration re-gate, so the evidence survives the checkout it came from. The tests execute the production gate with real shell commands. `template/src/pdca_harness/gates.py:589`, `template/tests/test_regate_evidence.py:83`, `gate-logs/C5-prod-path.log:10` |
| T1 Structure | PASS | The shipped driver owns the evidence, the existing test discovery picks up the new suite, and the operator documentation covers the new output. `template/src/pdca_harness/gates.py:618`, `template/Makefile:95`, `docs/11-troubleshooting.md:300` |
| T2 Shape | PASS | Local reruns passed docs lint, the 82-page render and internal-link audit, and the workflow's additional docs checks. Both frozen docs logs also show clean lint and rendering. `.github/workflows/docs-check.yml:36`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15` |
| T3 Runtime | PASS | The local related suites passed 284 tests. The frozen full run reports 62 root tests passed and 4,807 driver tests run with five skips. `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3890` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The deferred gate records that the substantive audit runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN | Confirm the prior-art search covers the changed test and documentation paths before sign-off — the brief records merged and closed-unmerged work by production path, and the supplied one-commit checkout has no history or PR records to verify the remaining paths. `brief.md:48` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the named gate, its evidence, the tested commit, and the retained log are enough for an operator to diagnose either a stopped wave or a held carry after the sweep. `docs/11-troubleshooting.md:300`, `template/tests/test_regate_evidence.py:418` |

An independent run against two local Git remotes used the same `main` base and the same integration line name. The failed target supplied the STOPPING line, and the unverifiable target got its own line. Both messages identified the correct target, matched its pushed commit, and pointed to separate directories containing the corresponding shell output. `template/src/pdca_harness/flow.py:2650`, `template/src/pdca_harness/flow.py:2727`

<!-- pdca:leaf-complete -->

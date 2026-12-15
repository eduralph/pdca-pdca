Extract the publisher leaf’s checkout copy, environment scrubbing, and Git checks into an independently importable module while preserving the publish contract.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The 18 named exports, the fresh-import boundary, and existing caller compatibility give the extraction measurable acceptance criteria (`brief.md:8`, `template/tests/test_publisher_confine_boundary.py:48`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, all seven tests executed and failed by assertion. The `leaves` ownership check found all 18 original bindings (`template/tests/test_publisher_confine_boundary.py:193`, `gate-logs/C4-verify.log:54`). |
| C3 Change | PASS | All 18 moved definitions and the remaining `leaves` function bodies match the base source. The operator guide points to the new location of the environment rules (`template/src/pdca_harness/leaves.py:11110`, `docs/03-plan.md:509`). |
| C4 Verification (red→green) | PASS | Restoring the patch changed seven assertion failures to seven passes on the same tests, matching the frozen verification (`template/tests/test_publisher_confine_boundary.py:180`, `gate-logs/C4-verify.log:127`). |
| C5 Causal adequacy | PASS | The standalone import removes the load-time coupling. Reintroducing the prior lazy `leaves` import failed the source test, and all seven tests stayed green with `sweep.leaves` absent (`template/tests/test_publisher_confine_boundary.py:204`, `template/tests/test_publisher_confine_boundary.py:219`, `template/tests/test_publisher_confine_boundary.py:257`). |
| T1 Structure | PASS | Existing package discovery includes the new module. The 18 compatibility exports resolve to its objects, including the three used by `sweep` (`template/pyproject.toml.jinja:19`, `template/src/pdca_harness/leaves.py:79`, `template/src/pdca_harness/sweep.py:120`). |
| T2 Shape | PASS | The operator-guide correction passed local docs lint, the 76-page render, and link checks, agreeing with both frozen docs gates (`docs/03-plan.md:509`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The frozen run passed 61 root tests and the 4,086-test driver suite with five skips. Both local suite reruns hit the same installed-bwrap failure, which reproduced on the base as well as the patch (`gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3891`, `template/tests/test_leaf_sandbox_install.py:1293`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The substantive audit re-runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | Merged history and changed-file lists for all 14 closed-unmerged PRs showed no equivalent extraction. The patch addresses one scoped part of #505, with `sweep`’s existing callers still supported (`brief.md:75`, `template/docs/fork-discipline.md.jinja:133`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm this module is the right boundary for auditing publisher confinement under #505 §1 — that boundary determines where maintainers review future changes to the publisher’s checkout and environment (`template/src/pdca_harness/publisher_confine.py:4`). |

The snapshot matched `main` at `3192c4459d3a`. The changed-path check confirmed #932 introduced the copy code and found seven closed-unmerged PRs touching the reviewed paths, including the `sweep` caller. None introduced this extraction.

The snapshot has no release tags, so the local update-compatibility check recorded zero executed tests. The frozen T3 log shows all five update cases passing (`tests/test_update_compat.py:243`, `gate-logs/T3-suite.log:77`). The optional local bwrap test failed at the host installation trust check on both trees. The rendered-suite child replaced its environment and used system temp for its own fixtures (`template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_render_and_run.py:79`).

<!-- pdca:leaf-complete -->

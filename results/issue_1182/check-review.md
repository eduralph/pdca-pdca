Issue #1182 makes `pdca doctor` warn when the secret guard refuses a newline in the effective `core.hooksPath`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable warning for the guard’s first hooks-path refusal, with clear precedence and carriage-return controls. `brief.md:32`, `template/.secret-guard/activate.sh:152` |
| C2 Reproduction (red pre-fix) | PASS | The base returned `OK` for the trailing newline and gave the wrong warning for the embedded newline, lone newline, and diverging-worktree cases. `template/tests/test_doctor.py:1516`, `gate-logs/C4-verify.log:16` |
| C3 Change | PASS | The change is confined to the agreed Doctor diagnostic and its tests. The warning supplies the activation command without exposing the configured path. `template/src/pdca_harness/doctor.py:845`, `template/tests/test_doctor.py:1504` |
| C4 Verification (red→green) | PASS | Stashing only production code gave four failures in 97 tests. Restoring it gave 97 passes, including both carriage-return controls. All five new tests also passed with installed pre-commit. `template/tests/test_doctor.py:1516`, `gate-logs/C4-verify.log:73` |
| C5 Causal adequacy | PASS | Doctor and activation recognize the same LF bytes before competing hooks-path warnings. The tests call production Doctor and run real activation against the same clone, including a genuinely diverging worktree. `template/src/pdca_harness/doctor.py:739`, `template/.secret-guard/activate.sh:163`, `template/tests/test_doctor.py:1535` |
| T1 Structure | PASS | The patch updates the shipped Doctor module and the existing discoverable test module. The working diff matched the supplied patch and passed `git diff --check`. `template/src/pdca_harness/doctor.py:971`, `template/tests/test_doctor.py:1516` |
| T2 Shape | PASS | Docs lint, the 76-page render, and its link audit passed independently and in both frozen docs logs. The relative-link and ADR scanners also passed locally. `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | PASS | The frozen run passed the 61-test render and update suite and the 3,978-test driver suite with five skips. The local driver rerun had one baseline-reproducible host failure in the installed-bwrap test. `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`, `template/tests/test_leaf_sandbox_install.py:1295` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit to its required publish rerun. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | PASS | The change addresses one refusal within the agreed scope. The path-based prior-art check found the merged worktree diagnostic and zero matches among 14 closed-unmerged PRs. `template/src/pdca_harness/doctor.py:845`, `brief.md:155` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the one-line warning gives operators enough information to choose a plain absolute hooks path and rerun activation. `template/src/pdca_harness/doctor.py:845` |

The frozen C5 scanner covers new test files and reported zero in this patch. I checked the appended tests through their production entry point and the real activation script. `gate-logs/C5-prod-path.log:10`, `template/tests/test_doctor.py:1026`, `template/tests/test_doctor.py:1042`

The disposable checkout has no prior release tag, so update compatibility relies on the frozen log, which shows the update tests running successfully. The optional local sandbox test failed with and without the production patch because the host exposed the installed `bwrap` and its directory under UID 65534. The trust check requires UID 0. `gate-logs/T3-suite.log:77`, `template/tests/test_leaf_sandbox_install.py:1295`, `template/src/pdca_harness/leaves.py:692`

The upstream path histories corroborate the brief’s worktree precedent on both changed files. I checked current and previous filenames in all 14 closed-unmerged PRs and found neither file. [Doctor history](https://github.com/eduralph/pdca-harness/commits/main/template/src/pdca_harness/doctor.py), [Doctor test history](https://github.com/eduralph/pdca-harness/commits/main/template/tests/test_doctor.py), [Closed-unmerged PRs](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged)

<!-- pdca:leaf-complete -->

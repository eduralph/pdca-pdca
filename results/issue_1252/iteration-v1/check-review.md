Fix #1252 so wrapped prose and empty or “none” dependency markers stop creating spurious §6 items while genuine declarations still reach §6 and the Do-exit check.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The four declaration forms and the next-line exception give testable rules for what reaches §6 and Do-exit, with explicit examples of the ambiguous prose the maintainer chose to retain (`brief.md:19`, `brief.md:27`, `brief.md:50`). |
| C2 Reproduction (red pre-fix) | PASS | Stashing the production change reproduced 30 assertion failures across six tests, including 18 open dependency rows where exactly one was expected (`template/tests/test_dependency_marker_prose.py:175`, `gate-logs/C4-verify.log:578`). |
| C3 Change | PASS | The diff stays within declaration eligibility, its regression coverage, and the guide update (`template/src/pdca_harness/assemble.py:1152`, `template/tests/test_dependency_marker_prose.py:157`, `docs/04-do.md:295`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all 94 focused tests passed, including the six new tests and the three existing suites named in the brief (`template/tests/test_dependency_marker_prose.py:157`, `gate-logs/C4-verify.log:14`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve `(sdk:)` and the code span containing `sdk:`, and reject an empty marker before a Setext heading — the production rerun dropped both declared names from §6 and Do-exit and emitted an empty §6 item before `Next section` underlined with dashes (`template/src/pdca_harness/assemble.py:1117`, `template/src/pdca_harness/assemble.py:1122`). |
| T1 Structure | PASS | Both entry points share one deterministic eligibility rule, and the tests call the production readers directly (`template/src/pdca_harness/assemble.py:441`, `template/src/pdca_harness/dependency_halt.py:87`, `template/tests/test_dependency_marker_prose.py:19`, `gate-logs/C5-prod-path.log:10`). |
| T2 Shape | PASS | Local docs lint, the 80-page render and internal-link audit, and the host workflow’s checker tests and base checkers all passed (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The local driver suite ran 4,189 tests with 35 skips. The frozen gate records 4,189 driver tests with five skips and 62 passing root tests including render and update compatibility. The local root runner returned 77 because its Python could not import Copier (`template/Makefile:95`, `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3895`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed or rejected work by path for `docs/04-do.md` and the new test — Plan records both checks for `assemble.py`, and the one-commit target cannot corroborate the remaining paths (`brief.md:57`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the declaration rules fit real build notes — the maintainer owns the trade-off between extra sign-off items and overlooked dependency claims (`brief.md:50`). |

<!-- pdca:leaf-complete -->

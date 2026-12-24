Review the fix that keeps prose, empty markers, and `none` placeholders out of §6 and Do-exit while preserving real dependency declarations.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines red and green outcomes for both readers and §6, and explicitly accepts the ambiguous prose shapes that can still cost a sign-off tick (`brief.md:5`, `brief.md:19`, `brief.md:50`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the nine regression tests reported 57 assertion failures, including bogus prose and `none` rows in the assembled §6 (`template/tests/test_dependency_marker_prose.py:238`, `gate-logs/C4-verify.log:990`). |
| C3 Change | PASS | The patch addresses classification at the common entry point for §6 and Do-exit, within the brief's parser, documentation, and regression-test scope (`template/src/pdca_harness/assemble.py:441`, `template/src/pdca_harness/dependency_halt.py:87`, `docs/04-do.md:300`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all 97 focused and adjacent tests passed, including the §6 integration assertion, and the nine new tests passed in a rendered instance (`template/tests/test_dependency_marker_prose.py:237`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1082`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve literal names inside code spans so Do-exit and §6 retain real dependencies, and recognize linked Setext headings and ATX headings after commented fences so empty markers stop creating false §6 items (`template/src/pdca_harness/assemble.py:1077`, `template/src/pdca_harness/assemble.py:1108`, `template/src/pdca_harness/assemble.py:1134`, `template/src/pdca_harness/assemble.py:1177`). |
| T1 Structure | PASS | A single production parser serves both readers, and CI's rendered-suite discovery reaches the new regression file (`template/src/pdca_harness/dependency_halt.py:87`, `template/tests/test_dependency_marker_prose.py:22`, `tests/test_render_and_run.py:81`). |
| T2 Shape | PASS | The documentation passed local lint, an 80-page render and internal-link audit, and the workflow's relative-link and ADR checks (`docs/04-do.md:300`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | Local driver discovery passed with 4,192 tests and 35 skips. The frozen run passed the 62-test root suite and the 4,192-test driver suite with five skips. Release-update compatibility relies on the frozen run because the scratch target has no release tags (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3895`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check and the substantive audit re-runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | Affected-path history and PR checks showed no competing parser fix, and upstream `main` matched the verified base (`brief.md:57`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm at sign-off that the four declaration forms cover real build notes and that the accepted ambiguous prose rows are worth the cost of retaining legitimate declarations (`brief.md:20`, `brief.md:50`, `brief.md:52`). |

### Production probes

- A single-backtick code span containing `_none_` or `none``tool` produced one item and one name on the base. Both readers returned `[]` on the patch. Markdown renders each entire name as literal code (`template/src/pdca_harness/assemble.py:1077`, `template/src/pdca_harness/assemble.py:1134`).
- `NEEDS-HUMAN external dependency:\n\n[Setup](https://example.com)\n-----` produced `- [ ] external dependency:` in the real summary. The link text is a valid Setext heading. An HTML comment containing a fence opener before the empty marker also caused a false row when the marker was followed by `# Next section` (`template/src/pdca_harness/assemble.py:1089`, `template/src/pdca_harness/assemble.py:1103`, `template/src/pdca_harness/assemble.py:1177`, `template/src/pdca_harness/split.py:78`).
- The added test imports the production package, and its control declaration produced exactly one §6 row and one Do-exit name in the independent probe (`template/tests/test_dependency_marker_prose.py:22`, `gate-logs/C5-prod-path.log:10`).

### Prior art

I checked merged history by affected path and inspected the changed files of closed-unmerged PRs #983, #975, #967, #600, #599, and #598 and open PRs #1254 and #1256. None of those patches changed the dependency parser. The archived rejection of the stricter dash rule is recorded in the brief, and the current tests retain a dash-only declaration (`brief.md:57`, `template/tests/test_dependency_marker_prose.py:97`). [Original parser](https://github.com/eduralph/pdca-harness/pull/254), [Do-exit integration](https://github.com/eduralph/pdca-harness/commit/6f32bd59f4739cfa4310739f26d7a50eeeca8453).

<!-- pdca:leaf-complete -->

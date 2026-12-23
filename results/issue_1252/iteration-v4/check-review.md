Review #1252’s fix so wrapped prose and explicit no-dependency markers create no §6 item or Do-exit dependency, while supported declarations still surface.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines what both consumers must retain, what they must discard, and when an empty separator can take a continuation, giving the regression a falsifiable outcome (`brief.md:5`, `brief.md:19`, `brief.md:50`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the production-path regression reproduced the false dependency items from prose and `none`, including spurious rows in the assembled §6 (`template/tests/test_dependency_marker_prose.py:203`, `template/tests/test_dependency_marker_prose.py:291`, `reviewer-red.log:2094`). |
| C3 Change | PASS | The diff stays within the shared declaration filter, its tests and the matching documentation (`template/src/pdca_harness/assemble.py:1181`, `template/src/pdca_harness/dependency_halt.py:84`, `docs/04-do.md:300`). |
| C4 Verification (red→green) | PASS | The same 11 tests produced 116 failures on the stashed base and passed after the patch was restored, matching the frozen C4 evidence (`reviewer-red.log:2181`, `reviewer-green.log:4`, `gate-logs/C4-verify.log:2199`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Fix the empty-marker lookahead so a real heading after `</pre>` cannot open a false §6 row and a continuation naming `needs-human-check` cannot silently lose its §6 row. Both outcomes reproduced through `assemble_summary` (`template/src/pdca_harness/assemble.py:1174`, `template/src/pdca_harness/assemble.py:1210`). |
| T1 Structure | PASS | Both §6 and Do-exit still use one deterministic declaration classifier, so decisions about which lines qualify have a single source (`template/src/pdca_harness/assemble.py:441`, `template/src/pdca_harness/dependency_halt.py:87`). |
| T2 Shape | PASS | The changed documentation passed local lint, render, relative-link and ADR checks. The host-parity log also records a clean render and link audit (`.github/workflows/docs-check.yml:40`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | All 88 tests in the three named companion suites passed locally. The frozen T3 log records that the root suite passed 62 tests and the offline driver suite completed 4,194 tests with five skips (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3882`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate recorded deferral and runs the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior-art coverage by changed path before sign-off. The brief records the merged and closed/rejected work checked for the parser, including the rejected dash rule. The single-commit target cannot corroborate that history or establish coverage of the docs and new test paths (`brief.md:57`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the declaration boundary and documented treatment of ambiguous wrapped prose keep dependency gaps visible with an acceptable sign-off burden (`brief.md:26`, `brief.md:50`, `docs/04-do.md:300`). |

### C5 reproductions

The production `assemble_summary` calls used the same bundle setup as the §6 regression test (`template/tests/test_dependency_marker_prose.py:291`).

- `<pre>\nexample\n</pre>\nNEEDS-HUMAN external dependency:\n# Next section\n` produced `- [ ] external dependency:`. The project’s Markdown parser recognizes `# Next section` as a heading after `</pre>`, so §6 should be empty. The lookahead keeps the HTML block open until a blank line (`template/src/pdca_harness/assemble.py:1174`).
- ``NEEDS-HUMAN external dependency:\n`needs-human-check` — unavailable\n`` produced an empty §6. The next line is the value, so §6 should contain one dependency row. The lookahead matches the start of the code span as another marker (`template/src/pdca_harness/assemble.py:1212`).

An independent AST scan confirmed the added regression test imports the production package (`template/tests/test_dependency_marker_prose.py:23`, `gate-logs/C5-prod-path.log:10`). The brief declares no external dependencies for this fix (`brief.md:54`).

<!-- pdca:leaf-complete -->

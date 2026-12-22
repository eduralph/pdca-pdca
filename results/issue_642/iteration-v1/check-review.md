Review of issue #642, which keeps only open deferred findings in §6, groups related reviewer wordings, and prevents prose from declaring dependencies.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines when a gate settles a finding, when wordings can share a checkbox, and what a tick clears, including older summaries (`brief.md:12`, `brief.md:28`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the 20-case production-path suite produced 21 assertion failures covering stale gate rows, false dependency declarations, and grouping (`template/tests/test_deferred_rows_section6.py:110`, `gate-logs/C4-verify.log:556`). |
| C3 Change | PASS | The patch stays within §6 assembly, iterate-time clearance, dependency declarations, and their tests and documentation (`template/src/pdca_harness/assemble.py:604`, `template/src/pdca_harness/driver.py:377`, `template/src/pdca_harness/assemble.py:1212`). |
| C4 Verification (red→green) | PASS | Restoring the patch turned all 20 new tests green and all four suites named for compatibility passed locally. The frozen gate also ran both legs (`template/tests/test_deferred_rows_section6.py:274`, `gate-logs/C4-verify.log:146`, `gate-logs/C4-verify.log:559`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make a tick clear only the findings its checkbox represents. An identically worded IMPL tick erased a deferred HUMAN question, and a tick on a group containing a Plan advisory let that advisory reopen on the next round (`template/src/pdca_harness/assemble.py:786`, `template/src/pdca_harness/assemble.py:551`). |
| T1 Structure | PASS | The driver keeps iteration deterministic and retains atomic ledger replacement (`template/src/pdca_harness/driver.py:136`, `template/src/pdca_harness/autoiterate.py:292`). |
| T2 Shape | PASS | Local docs lint, the 80-page render and link audit, and the workflow's additional docs checks passed. Both frozen shape logs show clean lint and link audits (`docs/07-crosscutting.md:505`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The focused runtime suites passed locally. The frozen full run reports 62 root tests, including release update compatibility, and 4,203 driver tests with five skips (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3894`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The required publish gate runs the substantive audit (`check-gates.json:101`, `gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by affected path before sign-off. Plan records merged and closed-unmerged work for the assembly and ledger code, while the one-commit review checkout leaves that search and coverage of the driver, docs, and tests unverified (`brief.md:44`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether one checkbox should consent to every distinct question under a label, including questions from different reviewers, and whether a clean gate should hide a dormant question until the gate regresses (`brief.md:45`, `docs/07-crosscutting.md:505`). |

### Reproduced clearance defects

- With two T5 wordings deferred and a fresh IMPL verdict identical to the first, ticking the fresh row and running `iterate-do` removed the first ledger entry. Exact-text matching assigns the entry to the fresh row before the deferrable-kind check. The existing IMPL test uses a different wording and checks only layout (`template/src/pdca_harness/assemble.py:782`, `template/src/pdca_harness/assemble.py:819`, `template/tests/test_deferred_rows_section6.py:255`).
- With one fresh Plan-advisory wording grouped with one deferred wording, ticking the group and running `iterate-do` emptied the ledger but recorded zero Plan clearances. Reassembling the next round showed the Plan wording open again. The carry-forward matches only the Plan wording on its own, so it misses the grouped tick (`template/src/pdca_harness/driver.py:140`, `template/src/pdca_harness/assemble.py:544`).

### Evidence limits

The reviewer target represents the brief's base and the supplied patch. Its synthetic history lacks the release tags needed for the local update-compatibility run and the history needed for independent prior-art confirmation. The frozen T3 log shows the update tests ran. The added test imports and calls the production package, consistent with the production-path scanner (`template/tests/test_deferred_rows_section6.py:25`, `gate-logs/C5-prod-path.log:10`, `gate-logs/T3-suite.log:77`). The live-bundle outcome is for Act to assess (`brief.md:21`).

<!-- pdca:leaf-complete -->

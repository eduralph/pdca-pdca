Review of #642, which keeps recovered gates and dependency prose out of §6 and groups deferred questions while preserving what each checkbox clears.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines exactly when a passing gate hides a row, which wordings share a checkbox, and what an iterate may retire, with offline acceptance cases (`brief.md:13`, `brief.md:34`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, the 36-test regression suite ran and reported 161 assertion failures, including a clean gate still appearing in §6, prose appearing as a dependency, and same-label questions split across checkboxes (`template/tests/test_deferred_rows_section6.py:208`, `template/tests/test_deferred_rows_section6.py:377`, `template/tests/test_deferred_rows_section6.py:518`). |
| C3 Change | PASS | The changes address the three specified §6 faults, including the iterate path needed to preserve clearance when Plan findings and ledger entries share a row (`template/src/pdca_harness/assemble.py:622`, `template/src/pdca_harness/assemble.py:1182`, `template/src/pdca_harness/driver.py:142`). |
| C4 Verification (red→green) | PASS | After restoring the fix, all 36 regressions and 236 adjacent tests passed locally. The frozen gate also ran the new suite in both states and recorded the same red-to-green result (`gate-logs/C4-verify.log:146`, `gate-logs/C4-verify.log:2455`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make an edited tick retire only the findings its checkbox represents. A tick on a rewritten row retired a hidden gate finding, and a tick on an edited group retired a removed wording that survived only as a nested quotation (`template/src/pdca_harness/autoiterate.py:418`, `template/src/pdca_harness/autoiterate.py:489`). |
| T1 Structure | PASS | Summary assembly and iteration use the same deterministic row builder, and the driver retires ticks within the two iterate transitions (`template/src/pdca_harness/assemble.py:622`, `template/src/pdca_harness/autoiterate.py:380`, `template/src/pdca_harness/driver.py:136`). |
| T2 Shape | PASS | Local docs lint, the 80-page render and link audit, and the workflow’s Markdown and ADR checks passed. Both frozen docs logs also show clean renders and link audits (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The local driver suite ran 4,219 tests with 35 skips. The frozen run passed 62 root tests, including the tagged-release update tests, and ran 4,219 driver tests with 5 skips. The disposable checkout has no release tags for a local update rerun (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3893`). |
| T4 Contribution | N/A | The gate ran before the contribution artifacts were drafted. Publish reruns the substantive audit (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by affected path — Plan lists merged changes and closed PRs for the core files, and the target has one synthetic commit and no remote, so the review could not independently check that coverage against merged or rejected work (`brief.md:44`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that a clean gate pass can hide its old row, and that findings from different rounds or reviewers under one label may share a single tick — this changes what the reader sees and what their sign-off clears (`brief.md:45`, `docs/07-crosscutting.md:507`). |

## Reproduced clearance failures

Both cases ran through `assemble_summary` and `driver.advance` on the patched target.

- **Hidden gate finding.** Start with a deferred `C4 verify FLAKY` entry and an unrelated visible entry. Let `C4 verify` pass cleanly, replace the visible entry’s checkbox text with the exact hidden entry, tick it, then iterate. The ledger kept the visible entry and lost the hidden one. The compatibility branch accepts exact text from any ledger entry without establishing that an older summary displayed it. The existing test expects deletion in a summary freshly assembled by this patch, which also reproduces the failure on a current attempt (`template/src/pdca_harness/autoiterate.py:418`, `template/tests/test_deferred_rows_section6.py:281`).
- **Removed wording inside a quotation.** Group three T5 entries. Make the second quote the third as `also worded: “<third wording>”`. Remove the third entry’s own quotation from the rendered group, edit a few words outside the nested quote in the second entry, tick the group, then iterate. The resulting ledger was empty. The matcher read the nested quote as a separate wording, so the removed third entry cannot return for clearance (`template/src/pdca_harness/autoiterate.py:477`).

<!-- pdca:leaf-complete -->

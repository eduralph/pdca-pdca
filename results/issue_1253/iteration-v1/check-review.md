Fix stale deferred gate findings in SUMMARY §6 so a clean pass hides them and sign-off ticks preserve the hidden ledger entries.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm by affected file path that upstream and closed work leave this fix outstanding — Plan records a search for the ledger files, and the supplied target has one synthetic commit and no remote (`brief.md:37`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, a clean-pass gate's deferred row still appeared in §6, and an exact tick removed it from the ledger on both iterate actions (`template/tests/test_deferred_gate_rows.py:145`, `template/tests/test_deferred_gate_rows.py:282`). |
| C3 Change | PASS | The patch stays within deferred-row visibility, consent at iterate, and the accompanying docs and tests (`template/src/pdca_harness/assemble.py:604`, `template/src/pdca_harness/driver.py:384`, `docs/07-crosscutting.md:519`). |
| C4 Verification (red→green) | PASS | The submitted suite reproduced the stale-row failure before the fix and passed all 14 tests after restoration. A separate exact-tick replay retained the hidden entry on both iterate actions (`template/tests/test_deferred_gate_rows.py:282`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:315`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve exact gate identity — a clean `C4 Verify` alone hid the historical `C4 verify` row, so a different gate's pass can suppress an open sign-off item (`template/src/pdca_harness/assemble.py:752`, `template/src/pdca_harness/assemble.py:768`). |
| T1 Structure | PASS | Assembly and iterate share one deterministic visibility rule, and a valid tick remains the prerequisite for ledger retirement (`template/src/pdca_harness/assemble.py:704`, `template/src/pdca_harness/driver.py:384`, `template/src/pdca_harness/autoiterate.py:435`). |
| T2 Shape | PASS | Local CI-equivalent docs checks passed, including lint, the 80-page render and internal-link audit, relative links, and the ADR index (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The 239 related tests passed locally. The frozen full-suite output records 62 root tests and 4,212 driver tests with five skips (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3895`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check, and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep §6 available when a matching gate row lacks `result` — assembly raised `KeyError` before writing SUMMARY, and the regression exercises only the matching helper for that case (`template/src/pdca_harness/assemble.py:802`, `template/tests/test_deferred_gate_rows.py:171`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether a current clean pass is enough to omit an unacknowledged historical failure at sign-off — the ledger keeps the finding available if the gate regresses (`docs/07-crosscutting.md:505`, `docs/07-crosscutting.md:519`). |

The regression imports the production package and calls its gate runner, SUMMARY assembler, and iterate driver (`template/tests/test_deferred_gate_rows.py:30`, `template/tests/test_deferred_gate_rows.py:89`, `template/tests/test_deferred_gate_rows.py:256`, `gate-logs/C5-prod-path.log:10`). I exercised those entry points in the disposable target and used the frozen log for the full T3 run.

Two additional assembly probes used the regression's bundle fixture. A case-only rename with a clean pass hid the old row. An exact passing row beside a differently capitalized failing gate left the old row visible. Omitting `result` from the exact gate row stopped assembly before SUMMARY was written (`template/tests/test_deferred_gate_rows.py:79`, `template/src/pdca_harness/assemble.py:752`, `template/src/pdca_harness/assemble.py:802`).

<!-- pdca:leaf-complete -->

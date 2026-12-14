Review of #1181 to escape paths in three `pdca doctor` secret-guard warnings while preserving their status, wording, and printable path spelling.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether #1181 should cover the hooks and pre-commit hints alongside the Git-directory hint — the brief extends the original ticket to address the same terminal-output defect at all three sites (`template/src/pdca_harness/doctor.py:859`, `:871`, `:884`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production change stashed, 8 subcases failed across all three hints because the returned names contained raw control characters, a bidi override, or lone surrogates (`template/tests/test_doctor.py:1436`, `:1449`, `:1472`, `:1486`). |
| C3 Change | PASS | The three warnings preserve their status and remediation text. The exact-string regression cases confirm that printable values, including `./hooks/`, keep their spelling (`template/tests/test_doctor.py:1436`, `:1443`, `:1472`, `:1486`). |
| C4 Verification (red→green) | PASS | The same 92-test doctor suite went from 8 failed subcases to all passing after the stash was restored. The restored diff matches the bundle, and `gate-logs/C4-verify.log` records the same result. |
| C5 Causal adequacy | PASS | Escaping at the three interpolation sites removes the raw-path output directly. The cases call production code through real Git fixtures, and the CLI smoke check confirmed the warnings reach stdout as printable UTF-8 (`template/src/pdca_harness/doctor.py:660`, `:859`, `:871`, `:884`, `:967`). |
| T1 Structure | PASS | The formatting stays in the existing helper and warning branches. The regression cells extend the shipped `SecretGuard` fixture and are discoverable by the rendered suite (`template/src/pdca_harness/doctor.py:654`, `template/tests/test_doctor.py:1423`, `tests/test_render_and_run.py:81`). |
| T2 Shape | PASS | `git diff --check` and the target's docs workflow commands passed locally, including the 76-page render and link audit. The frozen `gate-logs/T2-docs.log` and `gate-logs/host-ci-docs.log` also record clean lint and rendering (`.github/workflows/docs-check.yml:40`). |
| T3 Runtime | PASS | `gate-logs/T3-suite.log` records 61 root tests passing and 3,973 driver tests run with 5 skips. The additional local runtime run had one optional sandbox test failure that reproduced identically on the pre-fix tree (`template/tests/test_leaf_sandbox_install.py:1295`). |
| T4 Contribution | N/A | `gate-logs/T4-contribution.log` records the expected deferral because the PR description had yet to be drafted. The contribution audit runs at publish. |
| T5 Judgment | NEEDS-HUMAN | Decide whether the recorded prior-art check is sufficient for sign-off — the brief reports a closed-unmerged PR search for both affected paths and documents merged history for `doctor.py` alone. A two-path `git log` in the supplied target returned only the synthetic base. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the escaped names remain clear enough for operators to find and repair the reported path — local `pdca doctor` printed one printable UTF-8 `WARN` line for each affected hint and preserved `./hooks/` exactly (`template/src/pdca_harness/doctor.py:967`). |

The production-path scanner logged that it had no new test file to inspect (`gate-logs/C5-prod-path.log`). The independent red→green run exercised the appended tests through `secret_guard_status` (`template/tests/test_doctor.py:1042`).

The disposable target has no prior-release tags. The frozen T3 log supplies the render and release-update evidence. In the 72-test local runtime selection, 71 tests passed and the optional installed-`bwrap` test failed because the sandbox exposes a copy that the leaf's ownership check distrusts. The same test failed at the same assertion with the production diff stashed.

<!-- pdca:leaf-complete -->

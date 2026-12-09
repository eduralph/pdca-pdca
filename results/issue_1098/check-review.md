Review #1098, which makes the Do harness report Gemini CLI sandbox-off launches and protect the two sandbox-switch variables when the pinned CLI is asked to sandbox.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by affected file path before sign-off — the brief records an inherited keyword check, but querying all four changed paths in the one-commit snapshot returned only the synthetic base and there are no remotes or closed/rejected records to confirm coverage (`brief.md:68`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed and the new tests retained, cases failed on the missing warning and the unchanged effective sandbox variables, not on setup or imports (`template/tests/test_builder_sandbox_gemini.py:285`, `template/tests/test_builder_sandbox_gemini.py:369`, `gate-logs/C4-verify.log:537`). |
| C3 Change | PASS | The fix stays within argv diagnosis and the two environment switches, preserves the existing grants, and leaves directory widening and other sandbox inputs to their documented scope (`template/src/pdca_harness/leaves.py:5925`, `docs/04-do.md:1213`, `docs/04-do.md:1224`). |
| C4 Verification (red→green) | PASS | The same 19 tests independently produced 52 assertion failures with the patch stashed and passed with it restored, matching the frozen gate (`template/tests/test_builder_sandbox_gemini.py:193`, `gate-logs/C4-verify.log:13`, `gate-logs/C4-verify.log:683`). |
| C5 Causal adequacy | PASS | The scoped environment protection holds at process launch — real Gemini CLI 0.73.0 started Docker for both `-s` and `-s --prompt models` with both disabling values in the lane’s loaded `.env`, while an explicit-off smoke run started no container (`template/src/pdca_harness/families.py:587`, `template/src/pdca_harness/leaves.py:5927`, `template/src/pdca_harness/leaves.py:5975`). |
| T1 Structure | PASS | The warning stays advisory and uses the same deterministic argv composition as the spawn, so the change does not add a competing launch path or change acceptance control (`template/src/pdca_harness/leaves.py:205`, `template/src/pdca_harness/leaves.py:6367`). |
| T2 Shape | PASS | The patched docs passed local lint, site rendering and link audit, and the workflow’s relative-link and ADR checks also passed (`.github/workflows/docs-check.yml:40`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Confirm broad-suite parity on a clean runner — the frozen Claude publisher `PATH` failure passed locally on both trees, local rendered and offline suites instead hit the same installed `bwrap` trust failure confirmed on base, and release-tag update cases ran only in the frozen gate (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:5915`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are intentionally absent in Check, and publish reruns the substantive audit (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Limit assertion diagnostics to relevant key names and make the docs test recognize rendered headings — the expected C4 red leg logs the runner’s entire environment, which can contain secrets, and a section hidden entirely in an HTML comment passed the docs test (`template/tests/test_builder_sandbox_gemini.py:396`, `gate-logs/C4-verify.log:678`, `template/tests/test_builder_sandbox_gemini.py:430`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to accept the two-key Linux/Docker result with the documented boundaries — the Windows-like fixture does not establish that a native Windows launch keeps an empty `SANDBOX`, and other variables can still affect confinement (`template/tests/test_builder_sandbox_gemini.py:390`, `docs/04-do.md:1213`, `docs/04-do.md:1221`). |

For the native Windows residual, run this Python-to-Node check in PowerShell with both runtimes on PATH. The expected output is `[true,""]`, which is what the equivalent command returned on Linux.

```powershell
py -c "import os,subprocess; subprocess.run(['node','-p','JSON.stringify([Object.hasOwn(process.env, process.argv[1]),process.env[process.argv[1]]])','SANDBOX'],env={**os.environ,'SANDBOX':''},check=True)"
```

<!-- pdca:leaf-complete -->

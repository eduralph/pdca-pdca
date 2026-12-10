Review #1098 — detect when a Gemini Do builder runs unconfined and keep inherited and `.env` values for the two sandbox switches from defeating a sandbox-on launch.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The pinned CLI, sandbox-on and explicit-off cases, effective environment and Windows-like control make the two-switch fix testable (`template/tests/test_builder_sandbox_gemini.py:226`, `template/tests/test_builder_sandbox_gemini.py:328`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed and the new test retained, an off/absent argv failed to warn and inherited `SANDBOX=1` survived launch (`template/tests/test_builder_sandbox_gemini.py:265`, `template/tests/test_builder_sandbox_gemini.py:337`). |
| C3 Change | PASS | The launch-path changes stay within the argv and two-key environment scope, keep the bundle grant, and leave `.env` parsing and directory widening out of production (`template/src/pdca_harness/leaves.py:5924`, `docs/04-do.md:1174`, `docs/04-do.md:1208`). |
| C4 Verification (red→green) | PASS | The independent stash/pop run matched the frozen C4 log: 38 assertion failures across 19 tests on the base, then all 19 passed with the patch restored (`gate-logs/C4-verify.log:13`, `gate-logs/C4-verify.log:523`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Distinguish option values from subcommands so valid sandbox-on launches still get both environment protections — the driver warned and left both keys unset for `-s --prompt models`, while Gemini v0.73.0 started Docker with that prompt under the intended environment (`template/src/pdca_harness/families.py:527`, `template/src/pdca_harness/leaves.py:5927`). |
| T1 Structure | PASS | The deterministic spawn path shares argv composition and passes an empty drop list for other builders, with no new config key or change to STOP decisions (`template/src/pdca_harness/leaves.py:205`, `template/src/pdca_harness/leaves.py:4912`, `template/src/pdca_harness/leaves.py:6367`). |
| T2 Shape | PASS | Local docs lint, the 76-page render and internal-link audit, and all six docs-check tests passed, consistent with the frozen shape and pushed-tree logs (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | NEEDS-HUMAN | Require a clean render/update and offline CI run before calling broad parity verified — frozen runs failed on a Claude publisher `PATH` mismatch that passed here on both base and patch, while local suites hit the same host `bwrap` trust failure on both, and the snapshot has no release tag for update compatibility (`gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:248`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check, so the required substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to accept the two-key guarantee or reopen Plan for a reliable container-confinement claim — the documented container image override can still prevent a sandbox from starting without triggering this warning (`docs/04-do.md:1197`, `template/src/pdca_harness/leaves.py:5930`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the observed Linux Docker startup is sufficient for the intended rollout or to require a native Windows launch first — the `PATHEXT` fixture never proves Windows preserves an empty `SANDBOX` at process creation (`template/tests/test_builder_sandbox_gemini.py:366`, `docs/04-do.md:1205`). |

**Evidence and scope.** `git apply --reverse --check` matched the supplied patch against the restored target. The target's advertised base `f2a472e604` matched current `main` and merged #1096 on all four affected paths, including absence of the new test on the base. I checked merged history by each affected path and inspected the overlapping closed/merged PR file diffs, including rejected #1088 and merged #1039, #1065 and #1096. None supplies the same Gemini argv and environment fix. [Merged prerequisite #1096](https://github.com/eduralph/pdca-harness/pull/1096) · [Closed #1088](https://github.com/eduralph/pdca-harness/pull/1088/files)

The production-path scan confirmed the test imports the actual package and calls `_leaf_env` and `driver.advance` (`template/tests/test_builder_sandbox_gemini.py:120`, `template/tests/test_builder_sandbox_gemini.py:194`), consistent with `gate-logs/C5-prod-path.log:10`. The present-empty overlay removes the two-key cause directly and reads no `.env`, so the C5 finding is a missed argv case, not a capability-probe concern. The login-independent Linux smoke used a disposable lane and home, a real `.env` supplying both off values, the patch's effective environment, and pinned Gemini CLI 0.73.0. Docker recorded container `create` and `start`. The session timed out before any model result. A separate `--prompt models` run also started Docker, then stopped at in-container authentication. The driver-side fixture separately observed its incorrect warning for that argv. [Pinned CLI argument definitions](https://github.com/google-gemini/gemini-cli/blob/v0.73.0/packages/cli/src/config/config.ts#L298-L341) · [Pinned environment loader](https://github.com/google-gemini/gemini-cli/blob/v0.73.0/packages/cli/src/config/settings.ts#L788-L791) · [Pinned container configuration](https://github.com/google-gemini/gemini-cli/blob/v0.73.0/packages/cli/src/config/sandboxConfig.ts#L151-L167)

**Native Windows verification.** From the patched checkout in PowerShell, with native Python and Node, run the probe below. Expect `[true,"","true"]`. If accepting native Windows operation, follow it with a v0.73.0 Do run in a disposable lane with the intended runtime available and an ignored `.env` holding `SANDBOX=1` and `GEMINI_SANDBOX=false`. Observe that the driver gives no unconfined warning and that the configured sandbox actually starts. A launch through `gemini.cmd` is documented as unclassified (`docs/04-do.md:1205`).

```powershell
$env:PYTHONPATH = 'template/src'
@'
import os
import subprocess
from pdca_harness import leaves

os.environ['SANDBOX'] = '1'
os.environ['GEMINI_SANDBOX'] = 'false'
overlay = {}
drop = leaves._gemini_sandbox_env(overlay)
subprocess.run(
    ['node', '-p', "JSON.stringify([Object.hasOwn(process.env, 'SANDBOX'), process.env.SANDBOX, process.env.GEMINI_SANDBOX])"],
    env=leaves._leaf_env(overlay, drop), check=True,
)
'@ | python -
```

<!-- pdca:leaf-complete -->

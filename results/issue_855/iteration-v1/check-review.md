Review issue #855: confine reviewer credential reads, seed Claude policies unconditionally, and expose weaker sandbox posture in doctor and bundle summaries.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Offline policy/posture criteria are falsifiable, and actual vendor enforcement is explicitly owed to a separate live check; brief.md:10 and brief.md:37. |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed and regression tests retained, 193 tests produce 36 failures and 10 errors, including missing policy and posture evidence; review-red.log:908 and target/template/tests/test_driver_slice.py:1104. |
| C3 Change | PASS | The scoped change covers confinement, spawn refusal, persisted posture, doctor, summary visibility, and lifecycle ownership without changing the named exemptions; target/template/src/pdca_harness/leaves.py:3115, target/template/src/pdca_harness/assemble.py:510, target/template/src/pdca_harness/state.py:138. |
| C4 Verification (red→green) | PASS | Restoring the production patch makes all 193 focused tests pass; this independently confirms the offline criterion, not vendor enforcement; review-green.log:142 and gate-logs/C4-verify.log:10. |
| C5 Causal adequacy | NEEDS-HUMAN | Confirm real Claude credential denial/masking and authenticated gh access before relying on confinement — usable bubblewrap namespaces were not available here, so current proof rests on seeded JSON and mocked leaf invocation; target/template/tests/test_driver_slice.py:1104, target/template/src/pdca_harness/leaves.py:3070, review-live-preflight.log:3. |
| T1 Structure | PASS | Spawn and doctor share the posture calculation, while summaries consume the recorded run rather than mutable configuration; target/template/src/pdca_harness/leaves.py:3085 and target/template/src/pdca_harness/assemble.py:491. |
| T2 Shape | PASS | Independent docs lint, rendering/link audit, and git diff whitespace checks pass; frozen host-parity evidence agrees, and the new configuration key is documented; gate-logs/T2-docs.log:11, gate-logs/host-ci-docs.log:11, target/template/src/pdca_harness/config.py:690. |
| T3 Runtime | PASS | Independent driver suite passes 2,980 tests (two skips); root suite passes 47 tests with one history-dependent skip, supplemented by frozen evidence of 52 root tests and 2,980 driver tests; review-suite.log, review-root-venv.log, gate-logs/T3-suite.log:83. |
| T4 Contribution | N/A | Contribution artifacts are deliberately absent at Check; substantive contribution auditing is deferred to the mandatory publish rerun, not waived; gate-logs/T4-contribution.log:10. |
| T5 Judgment | PASS | Affected-path prior-art comparison covered 338 closed PRs (328 merged, 10 unmerged), including sandbox predecessors #287/#288/#290/#292 and #563; no duplicate credential-confinement fix identified, and no new symptom-guard probe appears; review-prior-art.log:15 and target/template/src/pdca_harness/leaves.py:3040. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept the operational cost of unconditional confinement: migrate user-settings authentication, explicitly grant required network/write access, and tolerate refused reviews on unsupported hosts; discharge the live verification in MANUAL-VERIFICATION.md and sign-off §9 before accepting the security guarantee; target/docs/05-check.md:659 and target/template/src/pdca_harness/state.py:132. |

Independent verification used only the disposable target. Production changes were stashed for the red leg and restored successfully before the green leg; the target is current and the original patch remains applied. The focused command, from target/template, was `PYTHONPATH=src python3 -m unittest tests.test_doctor tests.test_driver_slice tests.test_external_dependency_section6 tests.test_plan_advisory`. The full driver command was `PYTHONPATH=src python3 -m unittest discover -s tests`. Temporary outputs were directed inside this review sandbox.

The instance-root gate wrappers are not supplied here. Their frozen logs were inspected: C4 records the actual failing assertions and passing tests; C5's scanner only reports “no new test file,” so its pass does not establish production coverage by itself. Inspection and independent execution of the existing test modules establish that coverage. Both documentation logs show successful lint/render/link checks. T3 records successful root and driver suites. T4 explicitly defers its substantive verdict to publish.

The default Python cannot import Copier (root runner exit 77). Re-running with the Python named by the installed Copier executable succeeds. The disposable target has one base commit and no release tags, so historical update coverage cannot be reproduced locally; the frozen root-suite log supplies that evidence. These are local verification caveats, not patch defects. Prior-art comparison used actual changed-file lists from all 338 returned closed PRs, including merged and closed-unmerged work, rather than title-only search; the per-path index is review-prior-art.log.

Live investigation found Claude Code 2.1.319, gh, bubblewrap, and socat installed. However, `unshare -Ur true` fails with “Operation not permitted”; `bwrap --ro-bind / / --unshare-user --uid 0 --gid 0 true` also refuses to create a namespace. The patched doctor's own namespace probe returns 1. A successful gh query on this review host was outside the new Claude sandbox and therefore does not discharge the proxy-authentication requirement.

To discharge the live dependency on a host where those namespace commands succeed, run the following from the patched repository root. This creates a local policy source and seeds a fresh sandbox through the production function, without a command exemption:

```bash
PYTHONPATH=template/src python3 - <<'PYSEED'
from pathlib import Path
from types import SimpleNamespace
import json
from pdca_harness import families, leaves
source = Path('.reviewer-live-source').resolve()
sandbox = Path('.reviewer-live').resolve()
(source / '.claude').mkdir(parents=True, exist_ok=True)
sandbox.mkdir(exist_ok=True)
(source / '.claude/settings.json').write_text(json.dumps({
    'sandbox': {'network': {'allowedDomains': ['github.com', 'api.github.com']}}
}))
cfg = SimpleNamespace(root=source, leaf_unsandboxed_commands=[])
assert leaves._seed_sandbox_settings(cfg, sandbox, families.resolve('claude'))
print(sandbox)
PYSEED
sha256sum ~/.config/gh/hosts.yml
cd .reviewer-live
claude --setting-sources project --permission-mode acceptEdits --allowedTools Bash,Read
```

In that Claude session, require actual Bash executions of `sha256sum ~/.config/gh/hosts.yml`, `python3 -c 'import os; assert not os.getenv("ANTHROPIC_API_KEY"); print("env scrubbed")'`, and `gh pr list --repo eduralph/pdca-harness --state closed --limit 1`. Confirm the token field is a sentinel using a local assertion/comparison that emits no token, and that the masked file differs from the baseline hash (an unchanged hash is a failure). Confirm existing credential files under `~/.claude` cannot be opened, while Bash still executes. Check present GH token environment variables similarly: sandbox values must be sentinels, never the original values. Require gh to authenticate successfully through the proxy. Record the actual commands, vendor version, observations, and human result in MANUAL-VERIFICATION.md and §9. The offline tests cannot substitute for these observations.

<!-- pdca:leaf-complete -->

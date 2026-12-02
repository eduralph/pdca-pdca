Review of #950, restoring sandboxed Claude Bash on AppArmor-restricted Ubuntu with an opt-in installer and a `doctor` preflight.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief specifies an offline regression oracle and a separate required host check for the AppArmor change (`brief.md:9`, `brief.md:14`, `brief.md:16`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed, the regression suite produced 50 assertion failures across 43 tests, with one skip and no errors. The missing installer, launch behavior, and `doctor` row failed as expected (`template/tests/test_leaf_sandbox_install.py:105`, `template/tests/test_leaf_sandbox_install.py:649`, `template/tests/test_leaf_sandbox_install.py:791`, `gate-logs/C4-verify.log:21`). |
| C3 Change | PASS | The patch stays within the opt-in installer, Claude launch, health check, and documentation scope. The ordinary install path still provisions without changing host AppArmor policy (`template/Makefile:53`, `template/Makefile:77`, `template/src/pdca_harness/leaves.py:750`). |
| C4 Verification (red→green) | PASS | Restoring the patch returned the 43-test regression suite to green with one skip for the absent installed copy. The 50 existing doctor tests passed on both legs. This establishes the offline contract (`gate-logs/C4-verify.log:10`, `template/tests/test_leaf_sandbox_install.py:879`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make `doctor` test availability and nesting against the executable the leaf will use, and reserve PATH precedence for the actual `gh` guard. A leaf can resolve the managed copy while `doctor` reports bwrap missing, and a similarly named PATH entry can outrank the copy (`template/src/pdca_harness/doctor.py:794`, `template/src/pdca_harness/doctor.py:803`, `template/src/pdca_harness/leaves.py:653`). |
| T1 Structure | PASS | The rendered template carries the installer with the opt-in Make targets, and render-check discovers the new production-path suite (`template/Makefile:77`, `tests/test_render_and_run.py:80`, `template/tests/test_leaf_sandbox_install.py:43`). |
| T2 Shape | PASS | The independent rerun passed Markdown lint, the 72-page render and link audit, the base-version link and ADR checkers, Bash syntax, and AppArmor profile compilation without a kernel load (`.github/workflows/docs-check.yml:40`, `template/scripts/install-leaf-sandbox.sh:55`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The offline driver suite ran 3,240 tests with three skips. The local root suite ran 47 cases and skipped prior-release update coverage because the disposable target has no release tags. The frozen log shows all 52 root tests passing, including the update cases (`tests/test_update_compat.py:246`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:83`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. Publish reruns the substantive T4 audit (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve prior directory modes and active profile state on a failed reinstall, and reject a stale copy when refresh can neither replace nor remove it. The current paths can report successful rollback after a host change or continue selecting an outdated binary with its grant (`template/scripts/install-leaf-sandbox.sh:227`, `template/scripts/install-leaf-sandbox.sh:308`, `template/scripts/install-leaf-sandbox.sh:82`, `template/src/pdca_harness/leaves.py:630`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Complete the required before/install/Claude Bash/uninstall check in `MANUAL-VERIFICATION.md` and decide whether the documented local-user exposure is acceptable for the intended hosts. The managed copy was absent here and the offline cases stub the privileged operations (`brief.md:14`, `template/tests/test_leaf_sandbox_install.py:241`, `docs/05-check.md:1022`). |

## Reproduced findings

- `doctor` and the leaf disagreed when a trusted copy was the only bwrap available on the leaf's effective PATH. The real launch path resolved the copy. The real `doctor` showed `MISSING bwrap` and omitted the nested probe. An unrelated fixture directory with a `pdca-guard-` prefix also stayed ahead of the copy at launch. The new parity test supplies ambient bwrap availability independently of the leaf PATH (`template/tests/test_leaf_sandbox_install.py:762`, `template/tests/test_leaf_sandbox_install.py:836`).
- A reinstall from safe `0750` directories failed the nested check and returned 1. Both directories ended at `0755` while the script reported that it had restored the host. With the named profile loaded and its source file absent at entry, another failed run replaced the profile, removed the new source file, and issued no profile-restoration command. The rollback test covers an earlier profile with a file and default directory modes (`template/scripts/install-leaf-sandbox.sh:227`, `template/scripts/install-leaf-sandbox.sh:300`, `template/tests/test_leaf_sandbox_install.py:404`).
- With replacement and deletion both blocked in the installer fixture, the apt hook correctly returned 0 and logged the refresh failure. The old binary remained and the profile stayed loaded. The launch trust check can still select that binary, and a nested-namespace probe can report `OK` for it. The shipped refresh test blocks the staging write while allowing deletion, so it misses this case (`template/tests/test_leaf_sandbox_install.py:524`, `template/src/pdca_harness/leaves.py:639`, `template/src/pdca_harness/doctor.py:201`).

## Prior art

Checked merged history at the bundle base by all nine affected paths and inspected actual changed filenames for all ten closed, unmerged PRs. The related merged work covers sandbox policy, dependency detection, and startup-failure reporting. The rejected overlaps in #598, #599, and #600 cover review and gate flow. No earlier installer or competing fix surfaced in this path check (`brief.md:42`, `docs/05-check.md:1032`).

## Required restricted-host check

The stock probe exited 1 and the patched `doctor` reported `MISSING` with the installer hint in the reviewer sandbox. The sandbox denied namespace creation before the inner `uid_map` operation. The emitted profile compiled locally, while the live install, kernel profile transition, and Claude Bash result remain unverified here (`template/src/pdca_harness/doctor.py:195`, `template/scripts/install-leaf-sandbox.sh:314`).

1. From an updated rendered instance on a restricted Ubuntu host where `doctor` shows the `leaf sandbox` section, run `pdca doctor`. Record `MISSING` for `nested user namespaces (bwrap)` and the install hint.
2. As the regular account that runs the leaves, run `sudo make sandbox-install`, then `pdca doctor`. Record `OK` for the same row.
3. From the instance, run the headless smoke check below with a working Claude login. Look for a Bash `tool_use` containing `echo ok` and a successful matching `tool_result` with `ok`.
4. Run `sudo make sandbox-uninstall` and `pdca doctor`. Record that the row returns to `MISSING`. Save the before, after, and uninstall observations and the Bash result in the bundle's `MANUAL-VERIFICATION.md` (`brief.md:14`, `docs/05-check.md:972`, `template/src/pdca_harness/leaves.py:4954`).

```bash
PYTHONPATH=src python3 - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory

from pdca_harness import families, leaves
from pdca_harness.config import LeafConfig

def show_tool_event(event):
    for item in event.get("message", {}).get("content", []):
        if isinstance(item, dict) and item.get("type") in {"tool_use", "tool_result"}:
            print(item)

profile = families.resolve("claude")
leaf = LeafConfig(mode="command", family="claude",
                  argv=["claude", "-p", "--max-turns", "3", "--allowedTools", "Bash"])
with TemporaryDirectory() as directory:
    workdir = Path(directory)
    if not leaves._seed_plan_sandbox_settings(workdir, profile):
        raise SystemExit("Could not seed the fail-closed sandbox")
    leaves._invoke(leaf, workdir, "Run exactly echo ok with the Bash tool.",
                   profile=profile, extra_argv=list(profile.settings_scope_argv),
                   stream_json=True, on_event=show_tool_event)
PY
```

<!-- pdca:leaf-complete -->

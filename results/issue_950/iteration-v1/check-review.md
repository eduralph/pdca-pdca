Review of #950, the opt-in installer and preflight for sandboxed Claude leaves on Ubuntu hosts that restrict unprivileged user namespaces.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an offline regression, a restricted-host acceptance check, and an opt-in host change with a path-specific grant (`brief.md:9`, `brief.md:17`, `brief.md:24`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed and the tests retained, the new suite produced 20 assertion failures across the missing installer, launch, doctor and Makefile behavior (`template/tests/test_leaf_sandbox_install.py:69`, `gate-logs/C4-verify.log:314`). |
| C3 Change | PASS | The change stays within the installer, leaf launch, doctor, tests and documentation scope, and the operator must invoke the dedicated install target (`template/Makefile:53`, `template/Makefile:76`, `docs/05-check.md:984`). |
| C4 Verification (red→green) | PASS | Stash and restore reproduced the offline transition from 20 failures to 25 passes and one installed-copy skip, with all 50 doctor tests passing on both legs (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:21`, `template/tests/test_leaf_sandbox_install.py:429`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the prepended directory safe for command lookup and have doctor probe the executable the leaf can actually resolve. An extra executable survives install, and a non-executable copy causes doctor and PATH lookup to diverge (`template/scripts/install-leaf-sandbox.sh:163`, `template/src/pdca_harness/leaves.py:620`, `template/src/pdca_harness/doctor.py:187`). |
| T1 Structure | PASS | Host changes are isolated behind the explicit Make targets, with refresh outside the directory injected into leaf PATH and launch shared by both spawn modes (`template/Makefile:76`, `template/scripts/install-leaf-sandbox.sh:26`, `template/src/pdca_harness/leaves.py:727`). |
| T2 Shape | PASS | Independent lint, site render, internal and relative-link audits, ADR check and AppArmor profile compilation passed, consistent with both frozen docs verdicts (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The rendered slice, workflow tests and 3,223-test driver suite passed on rerun. The disposable target has no release tags, so the compatibility verdict rests on the five passing update tests in the frozen log (`tests/test_update_compat.py:246`, `gate-logs/T3-suite.log:68`, `gate-logs/T3-suite.log:2079`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check, and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve existing state on failed reinstall and report a failed profile unload. A first-write failure requested removal of the prior install, and an unload error still produced exit 0 and a success message (`template/scripts/install-leaf-sandbox.sh:112`, `template/scripts/install-leaf-sandbox.sh:126`, `template/scripts/install-leaf-sandbox.sh:151`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Complete and record brief item (f) in the bundle's `MANUAL-VERIFICATION.md` — the stock doctor leg reported the expected MISSING row and hint, while the installed AppArmor transition and actual Claude Bash call require the privileged host leg (`brief.md:14`, `template/src/pdca_harness/doctor.py:796`, `docs/05-check.md:972`). |

### Evidence for the implementation findings

- In an unprivileged fixture with the installer paths redirected into the scratch directory, installation exited 0 with both `bwrap` and an unrelated executable still in `sandbox-bin`. The installer applies the directory mode over existing contents, and the launch check considers only the directory and `bwrap` metadata. The additional executable would acquire precedence on Claude leaf PATH. Validate the installation path and its single-binary invariant before activating it. `template/scripts/install-leaf-sandbox.sh:163`, `template/src/pdca_harness/leaves.py:609`, `template/src/pdca_harness/leaves.py:645`.
- With root owner metadata simulated and a real mode-0644 copy, the resulting leaf PATH resolved `bwrap` to `/usr/bin/bwrap`. Doctor tried to execute the unusable copy directly and returned MISSING with EACCES. Resolve doctor’s executable with the same effective PATH lookup as the leaf. `template/src/pdca_harness/leaves.py:616`, `template/src/pdca_harness/doctor.py:187`.
- In a fixture seeded with an existing install, forcing the first `install -d` operation to fail before any writes made the EXIT trap request deletion of the pre-existing profile, copy, refresh script and apt hook. In the same fixture, an AppArmor removal stub returning 43 still yielded a successful uninstall and a claim that the profile was unloaded. The existing assertions check the presence of the trap and parser command, so both behaviors pass those assertions. `template/scripts/install-leaf-sandbox.sh:112`, `template/scripts/install-leaf-sandbox.sh:149`, `template/tests/test_leaf_sandbox_install.py:135`.

### Prior art

Queried merged history by each of the nine affected paths at the frozen base and on upstream `main`. Neither new file had prior history. The earlier sandbox checks and plan-reviewer fallback covered detection and survival. The file lists of all 10 closed unmerged PRs overlapped only on `docs/05-check.md` and `leaves.py` in #598–#600, and their overlapping hunks addressed gate and iteration behavior. No equivalent installer or launch fix surfaced. [Canonical history](https://github.com/eduralph/pdca-harness/commits/main/) · [Closed PR #598](https://github.com/eduralph/pdca-harness/pull/598/files) · [Closed PR #599](https://github.com/eduralph/pdca-harness/pull/599/files) · [Closed PR #600](https://github.com/eduralph/pdca-harness/pull/600/files)

### Restricted-host acceptance

In the reviewer environment the restriction sysctl was 1, the installed copy was absent, and the real `doctor.run` with a Claude reviewer printed the required MISSING row with the install hint and returned 1. The stock bwrap stopped at namespace creation in that environment. Compiling the printed profile without loading it passed. The installed-copy test skipped and the offline launch tests use simulated ownership. The host check still needs to demonstrate the privileged AppArmor install, the real headless Bash result and the uninstall transition. `template/tests/test_leaf_sandbox_install.py:429`, `gate-logs/C4-verify.log:20`.

1. On a restricted Ubuntu test host with the corrected patch in a rendered instance configured for a sandboxed Claude leaf, run `pdca doctor` as the leaf user. Record MISSING and the install hint for `nested user namespaces (bwrap)`.
2. Run `sudo make sandbox-install` from that instance, then run `pdca doctor` again as the leaf user. Record OK for the same row and run the headless Bash check below. The streamed Bash tool result should contain `ok` without a sandbox startup error.
3. Run `sudo make sandbox-uninstall`, then rerun `pdca doctor` as the leaf user. Record MISSING again and save the three observations and Bash result in `MANUAL-VERIFICATION.md`.

Run the headless check from the same instance as the leaf user. It uses the harness launch path and the fail-closed plan-reviewer policy (`template/src/pdca_harness/leaves.py:727`, `template/src/pdca_harness/leaves.py:4968`).

```bash
PYTHONPATH=src python3 - <<'PYTHON'
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from pdca_harness import families, leaves
from pdca_harness.config import LeafConfig

profile = families.resolve("claude", None)
with TemporaryDirectory() as directory:
    workdir = Path(directory)
    assert leaves._seed_plan_sandbox_settings(workdir, profile)
    leaf = LeafConfig(mode="command", family="claude",
                      argv=["claude", "-p", "--tools", "Bash",
                            "--allowedTools", "Bash(echo ok)"])
    leaves._invoke(leaf, workdir, "Run exactly echo ok using the Bash tool.",
                   profile=profile, extra_argv=list(profile.settings_scope_argv),
                   stream_json=True, on_event=lambda event: print(json.dumps(event)))
PYTHON
```

<!-- pdca:leaf-complete -->

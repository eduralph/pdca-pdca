# Result — issue 950 / leaf-sandbox-installer-for-userns-restricted-hosts

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: On Ubuntu with `kernel.apparmor_restrict_unprivileged_userns = 1` (the default since 24.04; this host runs 26.04.1), no sandboxed Claude leaf can run a Bash command. Ubuntu's `bwrap-userns-restrict` AppArmor profile lets `/usr/bin/bwrap` create a user namespace, but runs everything bwrap starts under the `unpriv_bwrap` sub-profile, which has `audit deny capability`. Claude Code's seccomp helper needs a capability inside a NESTED user namespace, so every call dies with `apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted …): Permission denied`. A local override cannot loosen a `deny`. The harness has no remedy: `make install` (`template/Makefile:46`) does not cover it, and `doctor` only checks that `bwrap` / `socat` exist (`template/src/pdca_harness/doctor.py:166-170`, `:487-497`). Leaves hit today: the plan reviewer (works only through #526's Write fallback) and the Check reviewers whenever a sandbox is seeded. #919 adds a fail-closed builder sandbox, which would make Do refuse to start on such hosts.
- Success criterion: In the offline driver suite (run from `template/`, `PYTHONPATH=src`), the new test file shows:
  (a) **Installer, print mode.** `bash scripts/install-leaf-sandbox.sh --print` (no root, writes nothing, exit 0) prints every file it would install with full contents: the bwrap copy's path `/usr/local/lib/pdca-harness/sandbox-bin/bwrap`; an AppArmor profile at `/etc/apparmor.d/pdca-harness-bwrap` containing `profile pdca-harness-bwrap /usr/local/lib/pdca-harness/sandbox-bin/bwrap flags=(unconfined)` and `userns,` and no other permission rule; a root-owned refresh script OUTSIDE `sandbox-bin/` (so `sandbox-bin/` holds only `bwrap`); an apt `DPkg::Post-Invoke` hook that runs only that refresh script. The test asserts these strings.
  (b) **Installer, refusals.** Run as a non-root user without `--print`, the script exits non-zero, prints a line naming `sudo`, and creates nothing (cell `skipIf(os.geteuid() == 0)`). The script text (asserted by reading it) runs the nested-namespace check as `$SUDO_USER`, not root, and on a failed check removes everything it installed and exits non-zero. `--uninstall` exists.
  (c) **Launch.** For a leaf whose family's sandbox is Claude Code's (`profile.settings_scope_argv` non-empty), the env `leaves._invoke` passes to the spawn (`leaves.py:644`) has the `sandbox-bin` directory FIRST on `PATH`, iff that directory and its `bwrap` are owned by uid 0 and not group- or other-writable. Otherwise `PATH` is unchanged, and so is `run_env` being `None` when no env was given. A codex / generic leaf is never changed. The `gh` guard shim (`guard.shim_env`) still comes first when both apply. The directory is a module-level constant the test points at a temp dir with `setattr`; ownership is faked by patching `os.stat` for those two paths (tests never run as root).
  (d) **doctor.** In `== leaf sandbox ==` (shown when `_sandbox_expected`, `doctor.py:173`), on Linux with `bwrap` present, a required row probes a nested user namespace with the bwrap the leaves will use (the rule in (c) applied to the doctor's own environment): `<bwrap> --ro-bind / / --dev /dev --proc /proc --unshare-user unshare --user --map-root-user true`, with a timeout. Exit 0 → OK. Non-zero → MISSING, with a hint naming `sudo scripts/install-leaf-sandbox.sh` (or `make sandbox-install`) and, as the alternative, the sysctl. `unshare` not found → MISSING "could not probe". Non-Linux → no row. `bwrap` absent → only the existing `bwrap` row, no probe. The test fakes the probe's `subprocess.run`.
  (f) **By hand, BLOCKING** (moved from #917's old (e)): the bundle ships a `MANUAL-VERIFICATION.md` item. On a restricted host (this one), `pdca doctor` before the install shows the namespaces row MISSING with the install hint; after `sudo make sandbox-install` it shows OK, and a headless claude leaf's Bash call (`echo ok`) succeeds inside its sandbox; after `sudo make sandbox-uninstall` it is MISSING again.
  (e) `template/Makefile` has `sandbox-install` and `sandbox-uninstall` targets that run the script through `sudo`. `make install` does NOT call it. `test_doctor.py` passes unmodified except for any test that pins the old `== leaf sandbox ==` row count (rewritten, listed in build-notes).
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Sandboxed Claude leaves can start their sandbox on AppArmor hosts that restrict unprivileged user namespaces, by an opt-in host install the human runs once with `sudo`, plus the harness using it and `doctor` reporting it. In scope: `template/scripts/install-leaf-sandbox.sh` (new; install / `--print` / `--uninstall`, check-then-keep-or-roll-back, idempotent); the `PATH` rule in `leaves._invoke`; the doctor row; the two Makefile targets; docs 05 (sandbox section: the cause, the install, its cost), docs 08 (the make targets), docs 09 if a key is added (none is planned). / **Out of scope:** running the installer from `make install` or any non-interactive path; changing the system `sysctl`; any AppArmor change to `/usr/bin/bwrap` or `unpriv_bwrap`; Claude Code's `sandbox.bwrapPath` (honoured only from admin-managed settings, which would change every Claude session on the host); non-AppArmor hosts (the script says so and exits 0 when `/usr/bin/bwrap` already passes the nested check); macOS; the gate sandbox (it does not nest); what the sandbox seeds (#934–#936); builder confinement (#919).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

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

### Advisory — code-review

# Advisory code review — issue #950 (leaf sandbox installer for userns-restricted hosts)

Scope: `patch.diff` against `$PDCA_TARGET` (patched head). Gates: C4/T2/T3/host-ci pass, T4 deferred. I checked the diff for correctness bugs and for reuse/simplification. I found nothing at P1/P2. These P3 notes are all advisory:

- NEEDS-HUMAN [impl] — `template/scripts/install-leaf-sandbox.sh:56` and `:72`: the refresh script runs under `set -eu`. The apt hook `test ! -x $REFRESH || $REFRESH` passes the refresh script's exit status straight to `DPkg::Post-Invoke`. If the refresh ever fails (for example `install`/`mv` into `/usr/local/lib/pdca-harness` fails on a full or read-only filesystem), every later apt/dpkg run reports `E: Problem executing scripts DPkg::Post-Invoke`. That turns an opt-in leaf-sandbox helper into a host-wide apt failure. Suggest making the hook non-fatal (`… || $REFRESH || true`, or log and exit 0 inside the refresh script). Then a failed refresh shows up as doctor's `nested user namespaces` row going MISSING, not as broken package management.
- `template/scripts/install-leaf-sandbox.sh:152-161` (rollback → `uninstall`, `:112-119`): the rollback removes every installed path whether or not this run created it. On a re-run over a working install, a transient failure (for example `apparmor_parser -r` at `:167`) deletes the earlier good copy, profile and hook. The brief's case "check still fails after install → everything removed" allows this, and re-running the installer recovers. I'm only noting it; no change needed unless the human wants re-runs to keep a prior install.
- `template/src/pdca_harness/leaves.py:609-628` (`sandbox_bin_dir`): the trust check stats `sandbox-bin/` and `sandbox-bin/bwrap` with `os.stat`, which follows symlinks. It does not check the parent directories (`/usr/local/lib/pdca-harness`, `/usr/local/lib`), and it does not check that the directory holds only `bwrap`. This meets the brief's rule in (c) as written, and with the installer's 0755 root-owned parents it can't be exploited. But a non-root user who can write an ancestor could swap in a symlink to another root-owned directory that holds a `bwrap`. I'm noting this for #919, which inherits this rule for a fail-closed builder sandbox. This PR needs no change.
- `template/src/pdca_harness/leaves.py:644`: `base = out.get("PATH", os.environ.get("PATH", ""))` falls back to the parent's `PATH` when the leaf env has no `PATH`. The only way that happens is a `drop_env` that names `PATH`, so this would quietly put a dropped key back. No leaf drops `PATH` today, and `out` comes from `_leaf_env`, which already merged the inherited env. `out.get("PATH", "")` is simpler and respects the drop.
- `template/tests/test_leaf_sandbox_install.py:431-441` (`test_real_installed_copy_nests`, the optional real cell): it skips only on `os.path.exists(_COPY)`, and it doesn't restore `SANDBOX_BIN_DIR` when the attribute was missing. If the copy exists but `sandbox_bin_dir()` doesn't trust it (wrong owner or mode), the probe silently falls back to the system `bwrap`, and the cell fails on a restricted host with a misleading hint. Asserting `leaves.sandbox_bin_dir()` is not None first would make the failure point at the real cause. It is ungated (skipped in CI), so this is low priority.

Reuse / simplification: no issues. `guard.SHIM_DIR_PREFIX` is pulled out properly and reused (`guard.py:39`, `leaves.py:647`). `_nested_userns_probe` reuses `leaves.sandbox_bin_dir()` instead of copying the trust rule, so `_invoke` and doctor can't drift apart. `_with_sandbox_bin` copies the env and never mutates it, matching `guard.shim_env`. The two `os.stat` calls per `_invoke` cost almost nothing.

Rubric surfaces: this is a fail-closed guard (an untrusted or unprovable copy is not used, and the doctor row is REQUIRED). The installer validates root, `$SUDO_USER`, `bwrap` and `unshare` before its first write, and the rollback trap is set before `install -d` at `:163`. The Makefile change sits in `template/`, and no `pdca.toml` key was added. The suites that touch the changed code (`test_doctor`, `test_leaf_sandbox_install`) are in the driver suite that T3 runs.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make the prepended directory safe for command lookup and have doctor probe the executable the leaf can actually resolve. An extra executable survives install, and a non-executable copy causes doctor and PATH lookup to diverge (`template/scripts/install-leaf-sandbox.sh:163`, `template/src/pdca_harness/leaves.py:620`, `template/src/pdca_harness/doctor.py:187`).
- [ ] T5 Judgment — Preserve existing state on failed reinstall and report a failed profile unload. A first-write failure requested removal of the prior install, and an unload error still produced exit 0 and a success message (`template/scripts/install-leaf-sandbox.sh:112`, `template/scripts/install-leaf-sandbox.sh:126`, `template/scripts/install-leaf-sandbox.sh:151`).
- [ ] Validation — fitness-to-purpose — Complete and record brief item (f) in the bundle's `MANUAL-VERIFICATION.md` — the stock doctor leg reported the expected MISSING row and hint, while the installed AppArmor transition and actual Claude Bash call require the privileged host leg (`brief.md:14`, `template/src/pdca_harness/doctor.py:796`, `docs/05-check.md:972`).
- [ ] `template/scripts/install-leaf-sandbox.sh:56` and `:72`: the refresh script runs under `set -eu`. The apt hook `test ! -x $REFRESH || $REFRESH` passes the refresh script's exit status straight to `DPkg::Post-Invoke`. If the refresh ever fails (for example `install`/`mv` into `/usr/local/lib/pdca-harness` fails on a full or read-only filesystem), every later apt/dpkg run reports `E: Problem executing scripts DPkg::Post-Invoke`. That turns an opt-in leaf-sandbox helper into a host-wide apt failure. Suggest making the hook non-fatal (`… || $REFRESH || true`, or log and exit 0 inside the refresh script). Then a failed refresh shows up as doctor's `nested user namespaces` row going MISSING, not as broken package management.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the prepended directory safe for command lookup and have doctor probe the executable the leaf can actually resolve. An extra executable survives install, and a non-executable copy causes doctor and PATH lookup to diverge (`template/scripts/install-leaf-sandbox.sh:163`, `template/src/pdca_harness/leaves.py:620`, `template/src/pdca_harness/doctor.py:187`).; T5 Judgment — Preserve existing state on failed reinstall and report a failed profile unload. A first-write failure requested removal of the prior install, and an unload error still produced exit 0 and a success message (`template/scripts/install-leaf-sandbox.sh:112`, `template/scripts/install-leaf-sandbox.sh:126`, `template/scripts/install-leaf-sandbox.sh:151`).; `template/scripts/install-leaf-sandbox.sh:56` and `:72`: the refresh script runs under `set -eu`. The apt hook `test ! -x $REFRESH || $REFRESH` passes the refresh script's exit status straight to `DPkg::Post-Invoke`. If the refresh ever fails (for example `install`/`mv` into `/usr/local/lib/pdca-harness` fails on a full or read-only filesystem), every later apt/dpkg run reports `E: Problem executing scripts DPkg::Post-Invoke`. That turns an opt-in leaf-sandbox helper into a host-wide apt failure. Suggest making the hook non-fatal (`… || $REFRESH || true`, or log and exit 0 inside the refresh script). Then a failed refresh shows up as doctor's `nested user namespaces` row going MISSING, not as broken package management.
- By / date: auto-iterate / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)

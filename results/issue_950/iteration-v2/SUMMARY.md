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

### Advisory — code-review

# Advisory code review — issue 950 (leaf sandbox installer for userns-restricted hosts)

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line I cite is on the patched target at `$PDCA_TARGET`. Round 1's findings are fixed in this round, and the new cells cover each fix:
- an extra file in `sandbox-bin/` is refused (`install-leaf-sandbox.sh:160-164`, `leaves.py:637`);
- a copy that is not executable is not trusted (`leaves.py:640`);
- doctor and the leaf resolve `bwrap` through one rule (`doctor.py:192-194`);
- the install takes a snapshot and restores it (`install-leaf-sandbox.sh:277-305`, `:213-240`);
- the profile unload is verified (`install-leaf-sandbox.sh:180-193`);
- the apt hook cannot fail apt (`install-leaf-sandbox.sh:98`).

I found no P1 or P2 correctness bug. What remains is minor:

- NEEDS-HUMAN [human] — `template/tests/test_doctor.py:344-347`: brief (e) allows `test_doctor.py` to change only in a test that pins the old `== leaf sandbox ==` row count. `test_present_deps_pass` is not such a test, but it now patches out `_nested_userns_probe`. The change is needed: on an AppArmor-restricted host the real probe would return MISSING and the test's `rc == 0` would fail. A human should still accept this as a deviation from the brief's letter. Separately, the patch uses `create=True`. If the probe is ever renamed, the mock then creates a dead attribute without any error, and the real probe runs again (host-dependent, up to 15 s). Dropping `create=True` is safe here because the test runs only on the patched tree.
- NEEDS-HUMAN [impl] — `template/scripts/install-leaf-sandbox.sh:227-232`: this covers a run that finds our profile loaded in the kernel (`was_loaded=1`) but no `/etc/apparmor.d/pdca-harness-bwrap` on disk (for example, someone deleted the file without unloading it). `restore` removes the file this run wrote (`:218`) and skips the reload because of the `[ -e "$PROFILE" ]` guard. The profile this run loaded stays in the kernel, yet `restore` returns 0 and `on_exit` prints "the host is back as this run found it" (`:286`). Rare and low impact (P3). To fix it, either warn and set `ok=1` in that branch, or snapshot the loaded profile's text.
- `template/src/pdca_harness/leaves.py:610-619`, `:633-635`: `_root_owned_unwritable` uses `os.stat`, which follows symlinks, and the parent `/usr/local/lib/pdca-harness` is not checked. So a `sandbox-bin` that is a symlink to another root-owned directory holding only `bwrap` would be trusted, while the installer refuses that layout (`install-leaf-sandbox.sh:153`). Only root can create that symlink, so it is not exploitable as shipped, and it is within the brief's rule (c). Using `os.lstat` for the directory would make the Python rule refuse what the installer refuses. Advisory nit (P3), no action required.
- Efficiency and reuse: nothing to raise.
  - `sandbox_bin_dir()` runs two `stat` calls, a `listdir` and an `access` per `_invoke`, which costs nothing next to a model spawn.
  - `sandbox_path` mirrors `guard.shim_env`'s copy-not-mutate rule, and the new `guard.SHIM_DIR_PREFIX` constant (`guard.py:41`, used at `:54`) replaces a duplicated string literal rather than adding one.
  - The probe argv appears three times: in `doctor.py:195-196`, `install-leaf-sandbox.sh:133-134` and the test. Those copies are in two languages and are pinned by the tests, so sharing one definition is not worth it.
- Tests: the cells can fail. C4 shows red on the reverted tree and green on the fix. The installer cells run the real script against a relocated fake host, and they compare the whole fake tree before and after, which also catches partial state on failure. `T3-suite` ran the full offline driver suite, which includes `test_doctor.py`.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make `doctor` test availability and nesting against the executable the leaf will use, and reserve PATH precedence for the actual `gh` guard. A leaf can resolve the managed copy while `doctor` reports bwrap missing, and a similarly named PATH entry can outrank the copy (`template/src/pdca_harness/doctor.py:794`, `template/src/pdca_harness/doctor.py:803`, `template/src/pdca_harness/leaves.py:653`).
- [ ] T5 Judgment — Preserve prior directory modes and active profile state on a failed reinstall, and reject a stale copy when refresh can neither replace nor remove it. The current paths can report successful rollback after a host change or continue selecting an outdated binary with its grant (`template/scripts/install-leaf-sandbox.sh:227`, `template/scripts/install-leaf-sandbox.sh:308`, `template/scripts/install-leaf-sandbox.sh:82`, `template/src/pdca_harness/leaves.py:630`).
- [ ] Validation — fitness-to-purpose — Complete the required before/install/Claude Bash/uninstall check in `MANUAL-VERIFICATION.md` and decide whether the documented local-user exposure is acceptable for the intended hosts. The managed copy was absent here and the offline cases stub the privileged operations (`brief.md:14`, `template/tests/test_leaf_sandbox_install.py:241`, `docs/05-check.md:1022`).
- [ ] `template/tests/test_doctor.py:344-347`: brief (e) allows `test_doctor.py` to change only in a test that pins the old `== leaf sandbox ==` row count. `test_present_deps_pass` is not such a test, but it now patches out `_nested_userns_probe`. The change is needed: on an AppArmor-restricted host the real probe would return MISSING and the test's `rc == 0` would fail. A human should still accept this as a deviation from the brief's letter. Separately, the patch uses `create=True`. If the probe is ever renamed, the mock then creates a dead attribute without any error, and the real probe runs again (host-dependent, up to 15 s). Dropping `create=True` is safe here because the test runs only on the patched tree.
- [ ] `template/scripts/install-leaf-sandbox.sh:227-232`: this covers a run that finds our profile loaded in the kernel (`was_loaded=1`) but no `/etc/apparmor.d/pdca-harness-bwrap` on disk (for example, someone deleted the file without unloading it). `restore` removes the file this run wrote (`:218`) and skips the reload because of the `[ -e "$PROFILE" ]` guard. The profile this run loaded stays in the kernel, yet `restore` returns 0 and `on_exit` prints "the host is back as this run found it" (`:286`). Rare and low impact (P3). To fix it, either warn and set `ok=1` in that branch, or snapshot the loaded profile's text.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Make `doctor` test availability and nesting against the executable the leaf will use, and reserve PATH precedence for the actual `gh` guard. A leaf can resolve the managed copy while `doctor` reports bwrap missing, and a similarly named PATH entry can outrank the copy (`template/src/pdca_harness/doctor.py:794`, `template/src/pdca_harness/doctor.py:803`, `template/src/pdca_harness/leaves.py:653`).; T5 Judgment — Preserve prior directory modes and active profile state on a failed reinstall, and reject a stale copy when refresh can neither replace nor remove it. The current paths can report successful rollback after a host change or continue selecting an outdated binary with its grant (`template/scripts/install-leaf-sandbox.sh:227`, `template/scripts/install-leaf-sandbox.sh:308`, `template/scripts/install-leaf-sandbox.sh:82`, `template/src/pdca_harness/leaves.py:630`).; `template/scripts/install-leaf-sandbox.sh:227-232`: this covers a run that finds our profile loaded in the kernel (`was_loaded=1`) but no `/etc/apparmor.d/pdca-harness-bwrap` on disk (for example, someone deleted the file without unloading it). `restore` removes the file this run wrote (`:218`) and skips the reload because of the `[ -e "$PROFILE" ]` guard. The profile this run loaded stays in the kernel, yet `restore` returns 0 and `on_exit` prints "the host is back as this run found it" (`:286`). Rare and low impact (P3). To fix it, either warn and set `ok=1` in that branch, or snapshot the loaded profile's text.. Deferred, not addressed here: 1 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)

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

Issue #950 adds an opt-in installer and a `doctor` check so Claude Code leaves can start their sandbox on Ubuntu hosts with AppArmor-restricted user namespaces.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a narrow host opt-in and a separate live acceptance test, with an explicit requirement to keep the stock sandbox policy in force (`brief.md:14`, `brief.md:17`, `docs/05-check.md:1036`). |
| C2 Reproduction (red pre-fix) | PASS | Stashing production changes while retaining both test files reproduced assertion failures for the missing installer output, managed PATH and required doctor row (`template/tests/test_leaf_sandbox_install.py:159`, `template/tests/test_leaf_sandbox_install.py:767`, `template/tests/test_leaf_sandbox_install.py:963`). |
| C3 Change | PASS | The reviewed changes stay within the installer, launcher, doctor and documentation scope. Host changes require the dedicated sudo target (`template/Makefile:53`, `template/Makefile:77`). |
| C4 Verification (red→green) | PASS | The independent red leg found 62 assertion failures in the new suite. After restoring the patch, 100 tests ran successfully with one live-host skip, consistent with `gate-logs/C4-verify.log:10` and `gate-logs/C4-verify.log:727`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the trusted installation usable when the leaf has no other `bwrap` on PATH — the reproduced launch resolves no executable despite a trusted copy, and doctor skips the namespace probe in that case (`template/src/pdca_harness/leaves.py:675`, `template/src/pdca_harness/doctor.py:808`, `template/tests/test_leaf_sandbox_install.py:843`). |
| T1 Structure | PASS | The refresh helper lives outside the PATH directory, so the shipped layout keeps command lookup confined to the managed binary (`template/scripts/install-leaf-sandbox.sh:38`, `template/scripts/install-leaf-sandbox.sh:185`). |
| T2 Shape | PASS | Bash syntax and AppArmor policy compilation passed. Docs lint, the 72-page render and link audit, and the host workflow's two docs checkers also passed independently (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The independent offline driver run completed 3,247 tests with three skips. The frozen gate also shows 52 passing root tests, including render and release-update coverage (`gate-logs/T3-suite.log:10`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2079`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Serialize host changes through rollback — a paused reinstall that failed after a successful concurrent uninstall restored the AppArmor profile and apt hook while leaving the copy and refresher absent (`template/scripts/install-leaf-sandbox.sh:223`, `template/scripts/install-leaf-sandbox.sh:251`, `template/scripts/install-leaf-sandbox.sh:274`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm on restricted Ubuntu that the one-path grant lets a fail-closed Claude sandbox execute Bash and that uninstall reverses it — the managed copy was absent here, so the live installed-copy test skipped (`brief.md:14`, `template/tests/test_leaf_sandbox_install.py:1070`). |

### Evidence and prior art

- The production-path scanner confirmed the new suite imports `pdca_harness`. The suite also exercised the relocated installer and the real launcher with fake host state. On the red leg the existing doctor suite separately raised a setup `AttributeError` when it tried to mock the new helper. C4 rests on the new suite's assertion failures and the restored green run. `gate-logs/C5-prod-path.log:10`, `gate-logs/C4-verify.log:24`, `template/tests/test_doctor.py:346`.
- The reviewed tree matches the patch, and the disposable base matches upstream `main` at `6e3dc018835f`. I checked merged history by all nine affected paths and compared them with the changed-file lists for all ten closed, unmerged PRs. Three rejected PRs touched the review docs or launcher and concerned review-cycle behavior. Relevant merged work covered dependency detection, sandbox refusal, and the manual workaround. The open #917 has planned overlap assigned to #950 in the brief. [Merged history](https://github.com/eduralph/pdca-harness/commits/main/) · [PR #290](https://github.com/eduralph/pdca-harness/pull/290) · [PR #563](https://github.com/eduralph/pdca-harness/pull/563) · [Issue #917](https://github.com/eduralph/pdca-harness/issues/917)
- The single-commit review checkout lacks historical release tags. I used the frozen log for the release-update leg. `gate-logs/T3-suite.log:83`.
- Here AppArmor was enabled and the restriction sysctl was `1`. The stock probe exited 1 at namespace creation and the production doctor probe returned MISSING with the install hint. The generated profile compiled with the real `apparmor_parser` in compile-only mode. Loading the profile, exercising the managed copy, and running Claude's sandbox with it still require the host check.

### Live host confirmation

From a rendered instance configured for a headless Claude Check or Plan advisory leaf, run `pdca doctor` as the leaf user and confirm the required `nested user namespaces (bwrap)` row says MISSING and names the installer. Run `make sandbox-install` and then `pdca doctor` again as the leaf user. Expect the row to say OK.

Run a headless Bash smoke test using the launcher's PATH rule and fail-closed sandbox settings.

```bash
leaf_path="$(PYTHONPATH=src python3 -c 'import os; from pdca_harness.leaves import sandbox_path; print(sandbox_path(os.environ["PATH"]))')"
PATH="$leaf_path" claude -p --setting-sources project \
  --settings '{"sandbox":{"enabled":true,"allowUnsandboxedCommands":false,"failIfUnavailable":true}}' \
  --allowedTools 'Bash(echo ok)' --output-format stream-json --verbose \
  -- 'Use the Bash tool to run echo ok exactly once.'
```

Check the Bash tool result for `ok`. Run `make sandbox-uninstall` followed by `pdca doctor` and confirm the row returns to MISSING while the sysctl stays at `1`. Record the three doctor outcomes and Bash result in the bundle's `MANUAL-VERIFICATION.md`.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #950 (round 3)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on `$PDCA_TARGET` (patched tree). Gate evidence: C4 PASS, T3 `Ran 3247 tests … OK (skipped=3)` (gate-logs/T3-suite.log).

**Verdict: clean on both lenses.** I found nothing at P1 or P2, and no NEEDS-HUMAN items.

What I checked:

- **The PATH rule** (`template/src/pdca_harness/leaves.py:700-764`, call site `:776`):
  - It fails closed on every stat, listdir and read error.
  - It returns a copy and never mutates its input. `None` stays `None` when nothing changes.
  - A dropped `PATH` is left dropped.
  - It changes only claude leaves (`settings_scope_argv`).
  - The `gh` shim goes first only when its directory was registered by `guard.shim_env` (`template/src/pdca_harness/guard.py:41-46`, `:69`). That registration happens after the shim directory is put at the head of `PATH` (`leaves.py:3251`), so the ordering holds.
- **The doctor row** (`template/src/pdca_harness/doctor.py:580-607`, `:807-810`):
  - The row is gated by `_sandbox_expected`, which is claude-only, so a codex leaf is never blocked by it.
  - The probe resolves `bwrap` on the same `sandbox_path` that a leaf gets.
  - A timeout or an `OSError` from the probe reports MISSING, so it fails closed.
  - The other `SandboxDeps` tests all use `_deps(False)` and never reach the real probe. The one test that would reach it is mocked (`template/tests/test_doctor.py:792-793`), so the suite stays hermetic.
- **The installer** (`template/scripts/install-leaf-sandbox.sh`):
  - All validation runs before the first write (`:477-492`). This includes the loaded-profile-without-file refusal, which closes the round-2 P3.
  - It snapshots the host before arming rollback (`:497-528`). `restore` covers the profile states this run can produce, including the refresh's own grant-withdraw path. If the refresh unloads the profile, `restore` sees `was_loaded=1`, `loaded_by_run=0` and the file back, and reloads it.
  - The copy is restored by rename (`:435`).
  - The uninstall refuses to remove anything while the profile is still loaded (`:400`).
  - The apt hook cannot fail apt (`:292`).
  - Finding the round-1 and round-2 items fixed is what I observed in the code, not a ruling that they are closed.
- **Partial state, persistence order, workflow paths**: no tracker, branch or worktree state is touched, and no workflow is changed. The rubric classes that apply here are covered by the installer's validate-then-write order and its rollback.

Non-blocking notes (P3 or lower; no action needed):

- `template/src/pdca_harness/doctor.py:595`: the `or "bwrap"` fallback cannot run. The caller has already required `_have("bwrap")` (`:807`), and `sandbox_path` only adds an entry in front of a `PATH` that already resolves a `bwrap`. It is harmless and could be dropped.
- `template/src/pdca_harness/leaves.py:688-697`: `_same_bytes` reads both `bwrap` binaries in full on every `_invoke` (about 100 KB per spawn). Next to the cost of a leaf spawn this is negligible, so I am not recommending a change.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make the trusted installation usable when the leaf has no other `bwrap` on PATH — the reproduced launch resolves no executable despite a trusted copy, and doctor skips the namespace probe in that case (`template/src/pdca_harness/leaves.py:675`, `template/src/pdca_harness/doctor.py:808`, `template/tests/test_leaf_sandbox_install.py:843`).
- [ ] T5 Judgment — Serialize host changes through rollback — a paused reinstall that failed after a successful concurrent uninstall restored the AppArmor profile and apt hook while leaving the copy and refresher absent (`template/scripts/install-leaf-sandbox.sh:223`, `template/scripts/install-leaf-sandbox.sh:251`, `template/scripts/install-leaf-sandbox.sh:274`).
- [ ] Validation — fitness-to-purpose — Confirm on restricted Ubuntu that the one-path grant lets a fail-closed Claude sandbox execute Bash and that uninstall reverses it — the managed copy was absent here, so the live installed-copy test skipped (`brief.md:14`, `template/tests/test_leaf_sandbox_install.py:1070`).
- [ ] `template/tests/test_doctor.py:344-347`: brief (e) allows `test_doctor.py` to change only in a test that pins the old `== leaf sandbox ==` row count. `test_present_deps_pass` is not such a test, but it now patches out `_nested_userns_probe`. The change is needed: on an AppArmor-restricted host the real probe would return MISSING and the test's `rc == 0` would fail. A human should still accept this as a deviation from the brief's letter. Separately, the patch uses `create=True`. If the probe is ever renamed, the mock then creates a dead attribute without any error, and the real probe runs again (host-dependent, up to 15 s). Dropping `create=True` is safe here because the test runs only on the patched tree.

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the trusted installation usable when the leaf has no other `bwrap` on PATH — the reproduced launch resolves no executable despite a trusted copy, and doctor skips the namespace probe in that case (`template/src/pdca_harness/leaves.py:675`, `template/src/pdca_harness/doctor.py:808`, `template/tests/test_leaf_sandbox_install.py:843`).; T5 Judgment — Serialize host changes through rollback — a paused reinstall that failed after a successful concurrent uninstall restored the AppArmor profile and apt hook while leaving the copy and refresher absent (`template/scripts/install-leaf-sandbox.sh:223`, `template/scripts/install-leaf-sandbox.sh:251`, `template/scripts/install-leaf-sandbox.sh:274`).
- By / date: auto-iterate / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)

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

Issue #950 adds an opt-in bubblewrap installer and a doctor check so sandboxed Claude leaves can start on Ubuntu hosts that restrict unprivileged user namespaces.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an observable before/install/after/uninstall sequence and requires the stock bubblewrap policy to stay in force (`brief.md:14`, `brief.md:17`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the new suite produced 74 assertion failures, including the missing installer, the unresolved managed copy and the missing namespace diagnostic (`template/tests/test_leaf_sandbox_install.py:164`, `template/tests/test_leaf_sandbox_install.py:1011`, `template/tests/test_leaf_sandbox_install.py:1140`). |
| C3 Change | PASS | The opt-in targets keep normal setup free of privileged host changes, and the AppArmor grant is scoped to the managed executable (`template/Makefile:69`, `template/scripts/install-leaf-sandbox.sh:64`). |
| C4 Verification (red→green) | PASS | Restoring the patch cleared the regression failures and both focused suites finished green, with 109 tests reported and one live-host skip (`review-green.log:123`, `gate-logs/C4-verify.log:10`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Reject replaceable managed PATH directories — the leaf still trusted a copy under a writable parent that the installer refused, so the leaf cannot rely on its ownership and contents staying fixed (`template/src/pdca_harness/leaves.py:649`, `template/scripts/install-leaf-sandbox.sh:229`). |
| T1 Structure | PASS | The explicit Make targets separate privileged host writes from normal setup, and both Claude spawn modes share the same environment decision (`template/Makefile:76`, `template/src/pdca_harness/leaves.py:773`). |
| T2 Shape | PASS | The changed operator docs passed lint, the 72-page render and link audit, and the base CI link and ADR checkers (`docs/05-check.md:972`, `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The driver rerun reported 3,256 tests with three skips, and the fresh Copier render passed locally. The disposable target has no release tags, so the five passing prior-release update cases come from the frozen run (`review-driver.log:1993`, `review-root-copier.log:29`, `review-root-copier.log:57`, `gate-logs/T3-suite.log:67`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The deferred row records that the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve existing host state on a failed install — the relocated installer moved a pre-existing staging directory and, in a separate case, changed the fixture's active AppArmor policy while claiming full rollback (`template/scripts/install-leaf-sandbox.sh:168`, `template/scripts/install-leaf-sandbox.sh:242`, `template/scripts/install-leaf-sandbox.sh:317`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to accept the per-path grant after recording the live install and uninstall in `MANUAL-VERIFICATION.md` — the runner blocks privileged AppArmor changes, and an actual sandboxed Claude Bash result is still owed (`brief.md:14`, `docs/05-check.md:1045`, `template/tests/test_leaf_sandbox_install.py:1281`). |

## Reproduced findings

- In the relocated installer fixture, changing only the managed library directory to mode `0777` left the leaf's copy selected. The installer returned exit 1 and reported the writable parent. Protecting the final directory and executable leaves the directory's name replaceable through that parent. The existing lock and sole-bubblewrap tests passed. (`template/tests/test_leaf_sandbox_install.py:467`, `template/src/pdca_harness/leaves.py:649`, `template/tests/test_leaf_sandbox_install.py:681`, `template/tests/test_leaf_sandbox_install.py:1011`)
- A directory already at `.bwrap.new` was moved to `sandbox-bin/bwrap` during an attempted install, including its pre-existing contents. The installer exited 1, and its rollback could not remove the resulting directory or restore the original path. Validate or exclusively allocate the staging path before writing and cover the case on both copy paths. (`template/scripts/install-leaf-sandbox.sh:47`, `template/scripts/install-leaf-sandbox.sh:99`, `template/scripts/install-leaf-sandbox.sh:168`, `template/scripts/install-leaf-sandbox.sh:242`, `template/scripts/install-leaf-sandbox.sh:305`)
- With different policies on disk and in the fixture's simulated kernel, a deliberately failed reinstall restored the disk file and loaded its contents into the kernel. It then reported that the host was back as it found it. Preserve the active policy where it can be recovered, or refuse a replacement if the previous state cannot be restored. (`template/tests/test_leaf_sandbox_install.py:281`, `template/scripts/install-leaf-sandbox.sh:317`, `template/scripts/install-leaf-sandbox.sh:382`)

## Evidence limits and prior art

- The target matched the supplied patch, and the stash was restored. The red leg of the existing doctor suite separately raised `AttributeError` on its mock of the new probe, so the C2 verdict rests on the new suite's assertion failures. The same setup error appears in the frozen log. The production-import check confirmed that the new suite imports the shipping package. (`template/tests/test_doctor.py:346`, `gate-logs/C4-verify.log:24`, `template/tests/test_leaf_sandbox_install.py:51`, `gate-logs/C5-prod-path.log:10`)
- Queried merged history at the supplied base for all nine affected paths. Checked the changed-file lists for all 10 closed, unmerged PRs returned by GitHub. Three overlapped these paths and covered deferred-gate iteration, gate retry, or finding routing. The two new files had no prior merged or rejected changes. Earlier merged work added dependency reporting and handled sandbox startup failures. [Closed PR search](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged), [PR #290](https://github.com/eduralph/pdca-harness/pull/290), [PR #563](https://github.com/eduralph/pdca-harness/pull/563), [PR #996](https://github.com/eduralph/pdca-harness/pull/996)

## Live sign-off on a restricted Ubuntu host

The patched doctor printed `MISSING nested user namespaces (bwrap)` with the install hint here. Stock bubblewrap could not create a namespace in this runner, and `sudo` was blocked by the no-new-privileges flag. The printed profile compiled with `apparmor_parser -QKS`, and the optional test skipped because the managed copy was absent. The positive live leg and post-uninstall check still need a sudo-capable host. (`template/src/pdca_harness/doctor.py:203`, `template/tests/test_leaf_sandbox_install.py:1281`)

1. In a patched, rendered instance on a restricted Ubuntu host, use the same non-root account for all doctor and Claude runs. Use an instance with a command-mode Claude plan advisory, which makes the current doctor emit the leaf sandbox section. Run `pdca doctor` and record `MISSING nested user namespaces (bwrap)` with the install hint. (`template/src/pdca_harness/doctor.py:251`)
2. Run `sudo make sandbox-install`, then `pdca doctor` as the non-root user. Record `OK nested user namespaces (bwrap)`. While the copy is installed, run `/usr/bin/bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user unshare --user --map-root-user true` and confirm the stock binary still fails.
3. From that same instance, run this headless smoke check with an authenticated Claude CLI. Look for an assistant Bash tool invocation of `echo ok` and its matching successful tool result with output `ok`.

   ```bash
   PYTHONPATH=src python3 - <<'PY'
   import json
   import tempfile
   from pathlib import Path

   from pdca_harness import families, leaves
   from pdca_harness.config import LeafConfig

   profile = families.BUILTIN["claude"]
   leaf = LeafConfig(mode="command", family="claude",
                     argv=["claude", "-p", *profile.settings_scope_argv,
                           "--allowedTools", "Bash(echo ok)"])
   with tempfile.TemporaryDirectory() as workdir:
       sandbox = Path(workdir)
       if not leaves._seed_plan_sandbox_settings(sandbox, profile):
           raise SystemExit("Could not seed the fail-closed sandbox")
       leaves._invoke(leaf, sandbox, "Use the Bash tool to run exactly: echo ok",
                      profile=profile, stream_json=True,
                      on_event=lambda event: print(json.dumps(event)))
   PY
   ```

4. Run `sudo make sandbox-uninstall`, then `pdca doctor` again as the non-root user. Record the return to `MISSING` and capture the outcome in the bundle's `MANUAL-VERIFICATION.md`. The Check inputs do not include that attachment.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 950 (leaf sandbox installer for userns-restricted hosts)

Lens: correctness bugs the patch introduces, and reuse/simplification/efficiency. All
citations are to the patched target at `$PDCA_TARGET`.

## Findings

- (P3, docs, not blocking) `docs/10-upgrading-an-instance.md:22`: the "template owns these"
  table lists the shipped scripts (`scripts/bootstrap-tools.sh`, `scripts/install.ps1`,
  `scripts/size-calibrate`, `scripts/checks/`), but the patch does not add the new
  template-owned `scripts/install-leaf-sandbox.sh` (`template/scripts/install-leaf-sandbox.sh:1`).
  An instance owner reading the upgrade guide won't learn that `copier update` owns and
  overwrites this script. The rubric's "template and rendered output stay in step" rule
  covers this. It is a one-row fix; a follow-up issue reference would also settle it.

## Checked and found clean

- **Launch PATH rule** (`template/src/pdca_harness/leaves.py:600-696`, call site `:773`).
  `_with_sandbox_bin` copies the env and never mutates it. `None` stays `None` when nothing
  changes. A dropped `PATH` is left dropped. The rule applies only when
  `settings_scope_argv` is non-empty, so codex and generic leaves are untouched. Shim
  precedence uses the real set of `guard.shim_env` directories
  (`template/src/pdca_harness/guard.py:42-70`), not name matching. `sandbox_bin_dir` fails
  closed when it hits an error, a symlink, a wrong owner or mode, an extra entry, a
  non-executable file or a stale copy.
- **doctor** (`template/src/pdca_harness/doctor.py:65-78`, `:187-219`, `:813-821`). The
  `bwrap` row, the probe's lookup and the leaf all use the same `PATH` (`_leaf_path`). The
  probe has a timeout. `OSError` and `SubprocessError` map to MISSING. The row is Linux-only
  and is skipped when no `bwrap` is present. The `unshare` miss reports "could not probe".
  Each run re-reads the copy and `/usr/bin/bwrap` a few times through `sandbox_bin_dir()`.
  These are small files and this is not a hot path, so it isn't worth caching.
- **Installer** (`template/scripts/install-leaf-sandbox.sh`).
  - Every refusal happens before the first write (`:353-369`, `check_paths` `:225-252`).
  - The rollback is armed before `phase=writing` (`:376-405`), restores the snapshot and
    directory metadata, and handles the kernel profile state (`:301-335`).
  - The lock is held across the rollback, and the descriptor is closed for the
    `$SUDO_USER` check (`:177-178`).
  - The apt hook cannot fail apt (`:130`).
  - `--uninstall` unloads the profile before it removes anything (`:271-285`).
  - The earlier rounds' carry-forward items (non-fatal hook, stale or unremovable copy,
    restoring modes and profile on a failed re-install, a copy that is the only `bwrap`,
    serialising under the lock) are all addressed in the current text. I found no new
    defect in them.
- **Makefile** (`template/Makefile:69-81`). `SANDBOX_SUDO` skips a second `sudo` when the
  caller is already root, which keeps `$SUDO_USER` intact. `make install` does not
  reference the script.
- **Tests.** C4's log shows the new suite red on the reverted tree (74 assertion failures,
  not errors) and green with the fix. The non-root refusal cell is `skipIf(euid == 0)` as
  the brief requires.

No NEEDS-HUMAN items: neither lens found an implementation defect or an architectural
question in this diff.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Reject replaceable managed PATH directories — the leaf still trusted a copy under a writable parent that the installer refused, so the leaf cannot rely on its ownership and contents staying fixed (`template/src/pdca_harness/leaves.py:649`, `template/scripts/install-leaf-sandbox.sh:229`).
- [x] T5 Judgment — Preserve existing host state on a failed install — the relocated installer moved a pre-existing staging directory and, in a separate case, changed the fixture's active AppArmor policy while claiming full rollback (`template/scripts/install-leaf-sandbox.sh:168`, `template/scripts/install-leaf-sandbox.sh:242`, `template/scripts/install-leaf-sandbox.sh:317`).
- [x] Validation — fitness-to-purpose — Decide whether to accept the per-path grant after recording the live install and uninstall in `MANUAL-VERIFICATION.md` — the runner blocks privileged AppArmor changes, and an actual sandboxed Claude Bash result is still owed (`brief.md:14`, `docs/05-check.md:1045`, `template/tests/test_leaf_sandbox_install.py:1281`).
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] `template/tests/test_doctor.py:344-347`: brief (e) allows `test_doctor.py` to change only in a test that pins the old `== leaf sandbox ==` row count. `test_present_deps_pass` is not such a test, but it now patches out `_nested_userns_probe`. The change is needed: on an AppArmor-restricted host the real probe would return MISSING and the test's `rc == 0` would fail. A human should still accept this as a deviation from the brief's letter. Separately, the patch uses `create=True`. If the probe is ever renamed, the mock then creates a dead attribute without any error, and the real probe runs again (host-dependent, up to 15 s). Dropping `create=True` is safe here because the test runs only on the patched tree.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)

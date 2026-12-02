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

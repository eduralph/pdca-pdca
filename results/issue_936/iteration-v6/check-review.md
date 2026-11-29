Review of #936, which requires Claude Code Check reviewers and advisories to run under the harness-seeded deny policy or be refused before launch.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable outcomes for the seeded file, launch arguments, and refusal record, with a separate live criterion for actual enforcement. `brief.md:3`, `brief.md:10` |
| C2 Reproduction (red pre-fix) | PASS | With the revised tests on the stashed base, the no-grant case had no seed, and each Check entry point requested a launch after an injected seed-write failure. `template/tests/test_driver_slice.py:1781`, `template/tests/test_driver_slice.py:1863` |
| C3 Change | PASS | The patch stays within the approved Check slice. An actual Copier update between the supplied base and patched template preserved and loaded an instance-owned `[families.other]` table. `template/src/pdca_harness/families.py:133`, `template/pdca.toml.jinja:609` |
| C4 Verification (red→green) | PASS | The same 117 bundle tests ran on both legs, with symptom-specific assertion failures before the fix and all 117 passing after the stash was restored. The frozen gate agrees. `template/tests/test_driver_slice.py:1781`, `gate-logs/C4-verify.log:3489` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep credential values out of refusal diagnostics. At both Check entry points, an inert OAuth value expanded from the environment appeared in the settled error log and startup placeholder. `template/src/pdca_harness/leaves.py:4572`, `template/src/pdca_harness/leaves.py:5041` |
| T1 Structure | PASS | Both launch paths share confinement, seeding, and refusal handling, so a seed-write failure reaches the same settled startup outcome for reviewer and advisory. `template/src/pdca_harness/leaves.py:5081`, `template/src/pdca_harness/leaves.py:5508` |
| T2 Shape | PASS | Re-ran docs lint, the 70-page site render and link audit, and the workflow's link and ADR checkers. All passed, consistent with both frozen docs logs. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15` |
| T3 Runtime | PASS | The independent driver run completed 2,991 tests with two skips. The root re-run exercised rendering and skipped prior-release update coverage because this snapshot has no release tags. The frozen root run passed 52 tests, including all five update tests. `tests/test_update_compat.py:243`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2068` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check by design. The substantive `contribcheck` runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Validate the options the leaf will actually receive. Both Check entry points refused a Claude launch on account of a family network argument even though the disabled network grant kept it out of the spawn argv. `template/src/pdca_harness/leaves.py:4603`, `template/src/pdca_harness/leaves.py:4695` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the real CLI starts with the harness-generated seed and enforces #935(h) on the build host. Both `bwrap` binaries were denied user namespaces here, so the available #936 evidence stops at the subprocess boundary. `brief.md:9`, `docs/05-check.md:1053` |

The frozen production-path scanner had no new test file to examine. The revised tests use both production Check entry points and the actual argv builder, substituting the process start. The red run also hit one error because the old tree lacks the new shell reader patched by a fault-injection test. The missing-seed and unexpected-launch assertions ran and failed independently. `gate-logs/C5-prod-path.log:10`, `template/tests/test_driver_slice.py:599`, `template/tests/test_driver_slice.py:2558`

- NEEDS-HUMAN — Carry forward or reconfirm the merged and closed/rejected prior-art clearance by affected file path. The brief records the check and the earlier human clearance. A path-filtered `git log --all` over all seven changed paths returned only the synthesized base commit, and the supplied evidence has no closed-PR file lists. `brief.md:12`, `brief.md:65`, `docs/05-check.md:1074`

### Live verification on the build host

1. In the build host shell, prepend a directory containing a symlink named `bwrap` to `/usr/local/lib/crpdca/bwrap`. Verify the resolved executable and make a harmless namespace launch.

   ```sh
   verify_bin="$(mktemp -d)"
   ln -s /usr/local/lib/crpdca/bwrap "$verify_bin/bwrap"
   export PATH="$verify_bin:$PATH"
   test "$(readlink -f "$(command -v bwrap)")" = /usr/local/lib/crpdca/bwrap
   bwrap --unshare-user --ro-bind / / -- /usr/bin/true
   ```

2. In a disposable rendered instance running the patched harness, configure a command-mode Claude reviewer or advisory, remove any `[leaves.sandbox]` keys, and run `./scripts/pdca run 936` against the built bundle. Use the bundle's `MANUAL-VERIFICATION.md` to exercise the #935(h) canaries in that leaf. Check the actual leaf cwd's `.claude/settings.json` for the three sandbox switches and deny blocks, and its launch argv for exactly one `--setting-sources project`. Require a successful permitted Bash action and blocked credential canaries in the same session. `brief.md:10`, `docs/08-command-reference.md:98`, `docs/05-check.md:696`

<!-- pdca:leaf-complete -->

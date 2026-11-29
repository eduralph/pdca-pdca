Review of #936, which requires Claude Code Check reviewers and advisories to load the harness-seeded sandbox policy or refuse to start.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives falsifiable criteria for no-exemption launches, startup refusal, operator read denies, and Codex compatibility, with a separate live acceptance test on the build host (`brief.md:3`, `brief.md:10`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed and the current tests retained, 56 of 116 tests failed, including the missing no-exemption sandbox and the reviewer and advisory launches after a seed-write failure (`template/tests/test_driver_slice.py:1820`, `template/tests/test_driver_slice.py:1904`, `gate-logs/C4-verify.log:938`). |
| C3 Change | PASS | The changes address the Check launch boundary, family compatibility, and the documented auth, network, and host impacts within the brief's scope. The Plan seed has its own path (`template/src/pdca_harness/leaves.py:4220`, `docs/05-check.md:911`). |
| C4 Verification (red→green) | PASS | Restoring the patch took the same 116 offline tests from 56 failures to a clean pass and matched the frozen gate's result (`template/tests/test_driver_slice.py:2127`, `gate-logs/C4-verify.log:939`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Close the launcher working-directory gap and verify the final argv. A supported launcher can change where Claude looks for the seed, and both Check entry points passed two project-scope flags when one was already configured (`template/src/pdca_harness/leaves.py:3749`, `template/src/pdca_harness/leaves.py:3839`, `template/src/pdca_harness/leaves.py:635`). |
| T1 Structure | PASS | Reviewer and advisory share the seed and settled startup-refusal path, so a policy-write failure has the same Check outcome at both entry points (`template/src/pdca_harness/leaves.py:4280`, `template/src/pdca_harness/leaves.py:4330`, `template/src/pdca_harness/leaves.py:4756`). |
| T2 Shape | PASS | Local docs lint, the 70-page link-audited render, both host checker runs, and `git diff --check` passed, corroborating the frozen docs and host-parity logs (`.github/workflows/docs-check.yml:47`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The 2,990-test driver run matched the frozen result with two skips, and a local Copier update preserved an existing `[families.other]` table. The frozen gate also ran the release-history suite, which the tagless review copy skipped (`template/src/pdca_harness/families.py:140`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2070`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check, and publish reruns the substantive contribution audit (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed or rejected prior art for all seven changed paths before treating this approach as current. The brief lists #290, #288, and #230, while the by-path search exposed one synthetic base commit and the bundle supplied no closed-PR records (`brief.md:12`, `docs/05-check.md:949`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the production seed confines a real Claude Check launch with zero exemptions before sign-off. Both `bwrap` binaries were denied user-namespace creation here, so the available evidence covers offline behavior and leaves the required live boundary unexercised (`brief.md:9`, `brief.md:10`, `docs/05-check.md:927`). |

### Launch findings

- The parser consumes the supported `env` working-directory option and continues to classify the launch as confined. A neutral `pwd` check confirmed the option changes the child's cwd. Claude's project settings lookup depends on that cwd, while the seed remains in the harness scratch directory. Require the effective launch directory to resolve to the seeded policy or settle the attempt as a startup refusal (`template/src/pdca_harness/leaves.py:3749`, `template/src/pdca_harness/leaves.py:3839`, `template/src/pdca_harness/leaves.py:3989`, `template/src/pdca_harness/leaves.py:4176`).
- Capturing the final subprocess arguments through both Check entry points showed two identical `--setting-sources project` options when the configured argv already included one. The existing test exercises that configuration and checks only the additions to argv. Assert one project-scope option at the final subprocess boundary for both entry points (`template/src/pdca_harness/leaves.py:631`, `template/tests/test_driver_slice.py:579`, `template/tests/test_driver_slice.py:2164`). The production-path gate reported that it had no new test file to scan (`gate-logs/C5-prod-path.log:10`).

### Required live evidence

1. On the designated build host, use an isolated instance with the patched #936 bundle prepared for a fresh Check, a direct command-mode Claude reviewer or advisory, and no `[leaves.sandbox]` keys. Supply the instance's normal process authentication. Run these commands from the instance root.

   ```sh
   live_bin=$(mktemp -d "$PWD/.pdca-live.XXXXXX")
   ln -s /usr/local/lib/crpdca/bwrap "$live_bin/bwrap"
   export PATH="$live_bin:$PATH"
   command -v bwrap
   bwrap --unshare-user --ro-bind / / -- /usr/bin/true
   ./scripts/pdca run 936
   ```

2. During the Check, identify the Claude leaf PID with `ps -eo pid,args`. Inspect `/proc/<pid>/cmdline` and `/proc/<pid>/cwd/.claude/settings.json`. Confirm one `--setting-sources project` pair, `enabled: true`, `allowUnsandboxedCommands: false`, `failIfUnavailable: true`, and #935's deny blocks in the actual seed.
3. Repeat #935(h) through that leaf using synthetic credential canaries. Confirm a harmless Bash command succeeds and the expected credential reads and synthetic credential environment values are denied. Record the host, actual seed and argv observations, and outcomes in the bundle's `MANUAL-VERIFICATION.md` for C6 (`template/templates/MANUAL-VERIFICATION.md.tpl:7`).

<!-- pdca:leaf-complete -->

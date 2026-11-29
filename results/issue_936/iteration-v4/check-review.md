Issue #936 makes Claude Check reviewers and advisories start under the harness’s seeded project policy even without sandbox exemptions, with refusal when the policy cannot be established.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a testable launch invariant, explicit refusal behavior, and the live acceptance condition. The existing sign-off decision keeps this one slice (`brief.md:3`, `brief.md:10`, `brief.md:35`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed and the current tests loaded, the wave base omitted the policy without exemptions and spawned both Check leaves after a simulated seed-write failure (`template/tests/test_driver_slice.py:1781`, `template/tests/test_driver_slice.py:1851`). |
| C3 Change | PASS | Both Check spawn paths share the project-policy requirement and the startup refusal route, which covers the approved lifecycle change (`template/src/pdca_harness/leaves.py:4869`, `template/src/pdca_harness/leaves.py:5296`). |
| C4 Verification (red→green) | PASS | The same 117-test slice exposed the expected pre-fix behavior and passed after restoring the exact patch, matching both frozen legs (`template/tests/test_driver_slice.py:1831`, `gate-logs/C4-verify.log:121`, `gate-logs/C4-verify.log:2097`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Account for launcher-supplied startup settings before approving a Claude spawn. The supported Node launcher can load environment files outside the harness’s restriction check, so the CLI can start in a settings mode that skips the seed (`template/src/pdca_harness/leaves.py:3780`, `template/src/pdca_harness/leaves.py:4288`, `template/src/pdca_harness/leaves.py:4380`). |
| T1 Structure | PASS | Shared pre-spawn inspection and startup reporting give the reviewer and advisory the same refusal behavior and preserve the existing settled record used on resume (`template/src/pdca_harness/leaves.py:4433`, `template/src/pdca_harness/leaves.py:4829`). |
| T2 Shape | PASS | Independent docs lint, 70-page render and link audit, and six docs-checker tests passed. Both frozen docs gates also show clean lint and link audits (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:14`, `gate-logs/host-ci-docs.log:13`). |
| T3 Runtime | PASS | The full offline driver suite independently passed with 2 skips across 2,991 tests, and a real Copier update preserved and loaded the pre-existing `[families.other]` table. The frozen gate passed all 52 root tests including release-update coverage (`template/src/pdca_harness/families.py:140`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2068`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The substantive T4 audit reruns at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep valid Claude switches usable at the end of configured argv and cover them at both Check entry points. Both paths refused a trailing `--continue`, which Claude Code 2.1.332 defines as a no-value switch (`template/src/pdca_harness/leaves.py:3856`, `template/src/pdca_harness/leaves.py:4417`, `template/tests/test_driver_slice.py:2138`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Complete and record #935(h) with the actual seed and zero sandbox exemptions, then decide whether the startup, authentication, and network changes fit the instance. The reviewer host denied the required nested user namespaces, so local evidence reaches the subprocess boundary (`brief.md:9`, `brief.md:10`, `docs/05-check.md:971`). |

The C5 production-path gate reports that the patch adds no new test file. The changed tests invoke the production Check entry points and substitute the process start. A separate Node probe confirmed that an ordinary environment-file value reaches `process.env` during Node startup. `gate-logs/C5-prod-path.log:10`, `template/tests/test_driver_slice.py:619`, `template/tests/test_driver_slice.py:629`.

The local root suite ran 47 cases with the installed Copier interpreter. Its prior-release class skipped because the review target has one commit and no tags. The frozen gate shows that class passing, and the two-version Copier replay independently exercised the instance-owned family table. `tests/test_update_compat.py:244`, `gate-logs/T3-suite.log:75`.

Prior art was checked by all seven affected paths against GitHub's main-branch commit history and all 10 closed-unmerged PRs. Six closed-unmerged PRs shared paths, with hunks for other work. The merged results confirmed the family and sandbox history cited in the brief. [#230](https://github.com/eduralph/pdca-harness/pull/230), [#288](https://github.com/eduralph/pdca-harness/pull/288), [#290](https://github.com/eduralph/pdca-harness/pull/290), [closed-unmerged PRs](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged).

For the live item, use a disposable copy of the #936 instance on the build host with a fresh bundle ready for Check, a command-mode Claude Check leaf, and no `[leaves.sandbox]` keys. From that instance, use the approved bubblewrap first on PATH.

```sh
export PATH="/usr/local/lib/crpdca:$PATH"
command -v bwrap
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true
./scripts/pdca run 936
```

Require exit 0 from the namespace probe before the run. During Check, verify the actual leaf has one project scope flag and its cwd contains the seeded policy. Repeat #935(h) with dummy canaries and record outcomes in `MANUAL-VERIFICATION.md`. Confirm sandboxed Bash starts, the credential reads and variables specified in (h) stay denied, and Git and the normal test commands still work. [#935(h) live checklist](https://github.com/eduralph/pdca-harness/issues/935).

<!-- pdca:leaf-complete -->

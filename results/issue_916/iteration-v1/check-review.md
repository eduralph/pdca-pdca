Review unconditional Claude Check sandbox seeding, credential-read denial, environment scrubbing, and fail-closed startup handling for issue #916.

Source citations are relative to `$PDCA_TARGET` (`target/`); evidence citations are relative to this review directory. The target is current: its restored diff matches `patch.diff` exactly.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief distinguishes offline policy/spawn acceptance from the mandatory live confinement check and explicitly bounds the plan-review exception and Codex scope; brief.md:3, brief.md:8, brief.md:22. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing production changes while retaining the patched tests executes 125 tests and produces 22 assertion failures, including missing policy and incorrect refusal classification; review-evidence/red.log:374, template/tests/test_driver_slice.py:1340. |
| C3 Change | PASS | The reviewed change covers the specified boundary and failure routes while retaining grant merging and the plan seed’s distinct fallback; template/src/pdca_harness/leaves.py:3306, template/src/pdca_harness/leaves.py:3435, template/src/pdca_harness/leaves.py:3906. |
| C4 Verification (red→green) | PASS | Restoring the fix makes the same 125 tests pass; this independently confirms the offline contract, consistent with the frozen gate’s 22-failure red leg; review-evidence/green.log:118, gate-logs/C4-verify.log:503. |
| C5 Causal adequacy | PASS | Offline evidence reaches the actual production seed and spawn paths and removes the absent-policy/ambient-fallback cause; no optional-capability probe conceals a load-time cause; template/tests/test_driver_slice.py:598, template/tests/test_driver_slice.py:846, template/src/pdca_harness/leaves.py:3485. |
| T1 Structure | PASS | Shared credential-policy and sandbox-refusal helpers keep the three leaf sites consistent without changing deterministic accept control; template/src/pdca_harness/leaves.py:3085, template/src/pdca_harness/leaves.py:4325. |
| T2 Shape | PASS | Independently rerun docs lint, 70-page rendering/link audit, and git whitespace checks pass; the frozen host-CI parity log also reports clean lint and links; docs/05-check.md:641, gate-logs/host-ci-docs.log:10. |
| T3 Runtime | PASS | Independent offline discovery passes 2,964 tests with two skips; render/update coverage is supported by the frozen 52-test root-suite result because Copier is unavailable here; review-evidence/driver-suite.log:1982, gate-logs/T3-suite.log:83. |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check; the captured deferred row explicitly assigns their substantive audit to publish; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Decide whether this overlaps merged or closed/rejected work by affected file path — local history contains only the synthetic base, no remote exists, and no closed/rejected corpus was supplied; review-evidence/prior-art.log:1, docs/05-check.md:761. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm actual seeded Claude confinement and toolchain usability before sign-off — nested user namespaces are unavailable here, so JSON assertions and replayed vendor output cannot discharge the required live dependency; review-evidence/live-preflight.log:1, brief.md:3, template/tests/test_driver_slice.py:1318. |

No independently grounded implementation defect was found. The production-path scanner was rerun, but its new-file heuristic has nothing substantive to check because both test files already existed; the production-path conclusion above comes from inspecting and executing those tests (gate-logs/C5-prod-path.log:10). The instance-scoped gate wrappers were not invoked from the target; their frozen logs were inspected. The missing local Copier installation does not invalidate the captured successful root-suite run.

The live preflight was executed with the `bwrap` first on this review’s PATH and exited 1: “No permissions to create a new namespace.” This is a host caveat, not a patch verification failure. No live Claude session was launched after that failed prerequisite. The planner’s hand-written-policy experiment in the brief does not replace testing the harness’s actual seed.

To discharge the live item on a suitable Linux host:

1. Put the working `bwrap` first on the flow’s PATH and run `bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true`; require exit 0 (docs/05-check.md:756).
2. Set `GH_CONFIG_DIR` to a disposable directory containing only a dummy canary before generating the real Check seed. In that harness-seeded directory, with its disposable `$PDCA_TARGET`, run `GH_TOKEN=pdca-review-canary claude -p --setting-sources project` with a prompt requesting the checks below. Preserve the actual seeded settings file as evidence; do not substitute a hand-written policy.
3. Ask sandboxed Bash to report only whether `GH_TOKEN` is unset and whether the dummy canary is inaccessible; require both. Require EACCES reading `~/.claude.json`. Compare directory entry counts inside and outside for `~/.config/gh`, `~/.ssh`, `~/.claude`, and the dummy config directory; denied directories should appear empty. Do not print real credential contents.
4. Require `git -C "$PDCA_TARGET" status`, `git -C "$PDCA_TARGET" stash`, and `git -C "$PDCA_TARGET" stash pop` to succeed with a disposable pending patch; also run a shell-snapshot-dependent toolchain command such as `cargo --version` or pyenv’s `python3 --version`.
5. Ask Claude’s Read tool to open `~/.config/gh/hosts.yml` and `/proc/self/environ`; require refusal. Record the results against the bundle’s required C6 manual-verification item before sign-off.

For prior art, supply merged-history and closed/rejected-work results filtered by all five paths listed in review-evidence/prior-art.log:1. The present path-filtered investigation returned only `c26dfe9 pre-fix base a36826ce0fbb46765ea30f4fe7c9936f2ccdafb5`; it cannot establish that no earlier or rejected implementation exists.

<!-- pdca:leaf-complete -->

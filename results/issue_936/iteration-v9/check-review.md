Review of #936, which requires Claude Code Check reviewers and advisories to load the harness-seeded sandbox policy even without exemptions and refuses startup when the harness cannot establish confinement.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable launch boundary, including the approved behavior for leaves with no family and a separate live host check. `brief.md:12`, `brief.md:25`, `docs/05-check.md:869` |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed, both Check sites lacked project-only scope without an exemption and reached the mocked spawn when the seed directory was unwritable. `template/tests/test_driver_slice.py:2319`, `template/tests/test_driver_slice.py:2341`, `reviewer-c4-red.log:501` |
| C3 Change | PASS | The production paths put both Check entry points behind the same startup decision and preserve the explicitly scoped custom-family case and Codex behavior. `template/src/pdca_harness/leaves.py:4352`, `template/src/pdca_harness/leaves.py:4785`, `template/tests/test_driver_slice.py:2410` |
| C4 Verification (red→green) | PASS | I replayed the 142 tests from both changed suites against the frozen base and restored patch. The red leg reported 140 assertion failures and the green leg passed. `reviewer-c4-red.log:2697`, `reviewer-c4-green.log:111`, `gate-logs/C4-verify.log:2834` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve literal whitespace in the operator's filesystem rules so project-only scope retains the intended denies. A local policy check changed a configured basename ending in a space to a different basename in the carry-over. `template/src/pdca_harness/leaves.py:3702`, `template/src/pdca_harness/leaves.py:3712` |
| T1 Structure | PASS | Both Check sites use the existing startup-failure filing contract and retain the same status labels. The patch fits the 125 KB backstop at 124,191 bytes. `template/src/pdca_harness/leaves.py:4297`, `template/src/pdca_harness/leaves.py:4513` |
| T2 Shape | PASS | Docs lint, a 70-page site render and link audit, six checker tests, the base-commit relative-link check and the ADR index check passed locally. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15` |
| T3 Runtime | PASS | The 2,992-test driver run passed with two skips. The local root run rendered successfully and skipped prior-release coverage because the copy has no tags. The frozen root run passed all 52 tests, and a separate local Copier update retained and loaded an existing `[families.other]` table. `tests/test_update_compat.py:243`, `gate-logs/T3-suite.log:83`, `reviewer-other-update.log:1` |
| T4 Contribution | N/A | The draft contribution artifacts are absent by design at Check. Publish reruns the substantive audit. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | PASS | The affected-path search confirmed the merged sandbox and family work and found no rejected alternative that supersedes this slice. The closed path matches and stacked prerequisites are accounted for below. `docs/05-check.md:991`, `reviewer-prior-merged.log:1` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the actual seeded policy works without any exemption on the build host — this runner's nested-user-namespace preflight exited 1 even with the specified `bwrap`, so the local evidence stops at the harness's policy and launch decisions. `brief.md:24`, `docs/05-check.md:962`, `template/tests/test_driver_slice.py:2167` |

The C5 production-path scanner only covers new test files. The frozen scanner had no eligible file. The independent C4 replay exercises both real Check entry points and substitutes the vendor process at the launch boundary. In the separate C5 check, the production carry-over mapped the harmless basename `'example '` to `'example'`. Anthropic's runtime treats filesystem rule strings as paths. [Sandbox runtime path normalizer](https://github.com/anthropics/sandbox-runtime/blob/main/src/sandbox/sandbox-utils.ts)

The prior-art search queried `main` and matched all eight affected paths against the file lists of 342 closed PRs. Ten were unmerged, and six of those touched affected paths. #637, #639 and #648 concern stack flow. #598, #599 and #600 were carried into merged #615. Open #978 and #979 are the declared prerequisites. [Merged sandbox work](https://github.com/eduralph/pdca-harness/pull/290), [Merged family work](https://github.com/eduralph/pdca-harness/pull/230), [Integration record](https://github.com/eduralph/pdca-harness/pull/615)

For the live sign-off, use the patched harness on the build host with no `[leaves.sandbox]` keys set. The cycle-specific manual attachment was absent from the review inputs.

1. Prepend the approved bubblewrap and run the nested-namespace preflight.

   ```bash
   export PATH="/usr/local/lib/crpdca:$PATH"
   bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true
   ```

2. In an isolated patched instance with a prepared smoke bundle and a direct Claude Code Check leaf, run `pdca flow <smoke-id> --no-publish --no-act`. Inspect the running leaf's argv and its cwd's `.claude/settings.json`. Confirm one `--setting-sources project` pair and the three sandbox enablement and fail-closed keys.
3. Repeat #935(h) against that actual seed using synthetic canaries. Confirm ordinary sandboxed Bash works, the denied canaries remain inaccessible, and the leaf produces its review. Record the host, CLI version and results in `MANUAL-VERIFICATION.md`. [#935 live-check procedure](https://github.com/eduralph/pdca-harness/issues/935)

<!-- pdca:leaf-complete -->

Ensure Claude Check reviewers and advisories always load the harness-seeded deny policy and refuse to start when the harness cannot establish confinement.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm merged and closed or rejected work by affected file path before treating #936 as the remaining gap. The brief records prior art for two of nine paths. The disposable checkout has one synthetic base commit and no upstream refs, so the prior-art result could not be independently confirmed. `brief.md:28`, `docs/05-check.md:987`. |
| C2 Reproduction (red pre-fix) | PASS | Both Check entry points spawned without the required project scope on the base and still attempted the spawn when the seed directory was unwritable. `template/tests/test_driver_slice.py:2311`, `template/tests/test_driver_slice.py:2333`, `review-evidence/red.log:114`, `review-evidence/red.log:408`. |
| C3 Change | PASS | The patch stays within the Check launch scope and the 125,000-byte backstop. The exercised cases cover the familyless default, custom-family seed compatibility, and existing Codex behavior. `template/src/pdca_harness/leaves.py:3899`, `template/tests/test_driver_slice.py:2401`. |
| C4 Verification (red→green) | PASS | I stashed the production changes and kept the three changed test modules. The 145-test run reported 146 failing assertions on the base and passed after I restored the patch. The frozen gate records the same transition. `review-evidence/red.log:2795`, `review-evidence/green.log:114`, `gate-logs/C4-verify.log:2945`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Check carried read exceptions against the full harness deny policy. Both entry points emitted an operator exception under `/proc` despite the harness Read deny that Claude merges into its sandbox policy. `template/src/pdca_harness/leaves.py:3563`, `template/src/pdca_harness/leaves.py:3739`, `docs/05-check.md:683`. |
| T1 Structure | PASS | Both Check entry points use the same confinement decision before spawn, so they file a refused launch consistently through their existing startup-failure routes. `template/src/pdca_harness/leaves.py:4272`, `template/src/pdca_harness/leaves.py:4334`, `template/src/pdca_harness/leaves.py:4762`. |
| T2 Shape | PASS | Docs lint, the 70-page render and internal-link audit, and the workflow's relative-link and ADR checks passed on the patched tree. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`. |
| T3 Runtime | PASS | The independent offline driver suite ran 2,992 tests with two skips. The local root run lacked a release tag for the update fixture. The frozen gate ran all 52 root tests, including update compatibility, successfully. `review-evidence/driver.log:1982`, `review-evidence/root.log:5`, `gate-logs/T3-suite.log:83`. |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The deferred gate records that the substantive audit runs at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | Infer a familyless Claude complement only for a command-mode advisory. The patched dispatcher selected a default-mode stub ahead of a runnable Claude advisory for a Codex builder and omitted the decorrelation note. The base selected the command. `template/src/pdca_harness/leaves.py:4607`, `template/src/pdca_harness/leaves.py:4696`, `template/tests/test_driver_slice.py:2395`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that real Claude Code starts and enforces the actual project-only seed with no `[leaves.sandbox]` keys. The required first-on-PATH `bwrap` could not create even the first user namespace here, so the automated evidence reaches the seed and spawn arguments. `brief.md:24`, `docs/05-check.md:959`. |

The C5 production-path scanner had no new test file to inspect. The amended tests exercise the real Check entry points and replace the vendor process. The launch allow-list replaces the permissive default before spawn. I found no added capability probe inside a path that requires the capability. `gate-logs/C5-prod-path.log:10`, `template/tests/test_driver_slice.py:2150`, `template/src/pdca_harness/leaves.py:4281`.

For the live sign-off, use the Linux build host and the bundle's `MANUAL-VERIFICATION.md` steps 1–4. First put the profiled binary on PATH and verify that nested namespaces work.

```sh
probe_dir=$(mktemp -d)
ln -s /usr/local/lib/crpdca/bwrap "$probe_dir/bwrap"
export PATH="$probe_dir:$PATH"
bwrap_bin=$(command -v bwrap)
"$bwrap_bin" --unshare-user --ro-bind / / "$bwrap_bin" --unshare-user --ro-bind / / /usr/bin/true
```

From the patched instance, run `pdca run 936` on the disposable BUILT bundle before Check, with Claude command-mode leaves and no `[leaves.sandbox]` keys. Verify that the Check leaves start with the harness-generated seed and one `--setting-sources project` argument, complete the ordinary workspace probe, and confirm the #935 filesystem, Read-tool and environment denies using the manual check's inert fixtures. `docs/08-command-reference.md:98`, `docs/05-check.md:851`, `brief.md:25`.

<!-- pdca:leaf-complete -->

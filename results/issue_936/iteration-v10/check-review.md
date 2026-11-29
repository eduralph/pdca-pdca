Review #936, which makes Claude Code Check reviewers and advisories use the harness-seeded, fail-closed sandbox and refuses launches whose confinement cannot be established.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the fix is still needed across the affected paths — the brief records a merged and closed-PR search for the two implementation files, while the disposable target has one synthetic commit and no remote. The supplied evidence leaves the full changed-path history and rejected work unresolved. `brief.md:28`, `docs/05-check.md:987`. |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the revised tests retained, both Check entry points launched the no-exemption Claude case without the required settings scope. The refusal case also reached the spawn on the base. `template/tests/test_driver_slice.py:2320`, `template/tests/test_driver_slice.py:2342`, `review-red.log:114`, `review-red.log:408`. |
| C3 Change | PASS | The change stays within the approved Check launch and migration scope. Codex and operator-configured custom scope behavior remain covered alongside the new blocks-only default. `brief.md:60`, `template/tests/test_driver_slice.py:2398`. |
| C4 Verification (red→green) | PASS | The independent three-module run produced 142 assertion failures with the production change stashed and passed all 144 tests after restoration. The frozen C4 log shows the same red-to-green result. `review-red.log:2752`, `review-green.log:114`, `gate-logs/C4-verify.log:2902`. |
| C5 Causal adequacy | PASS | The shared pre-spawn decision closes the original route to ambient settings for required Claude launches. Both production entry points exercise the seed and refusal boundary, including failures constructing or writing the policy. `template/src/pdca_harness/leaves.py:4354`, `template/src/pdca_harness/leaves.py:4787`, `template/tests/test_driver_slice.py:2241`. |
| T1 Structure | PASS | The nine-file patch is 126,416 bytes, or 123.45 KB by the project's measurement, within the 125 KB backstop. Changed Python parses and Git's whitespace check passes. `brief.md:65`, `template/src/pdca_harness/size_signal.py:490`. |
| T2 Shape | FAIL | Correct the troubleshooting claim about custom wrappers — it describes a denies-only seed even when an explicit custom scope preserves the prior seed and grants. Docs lint, the 70-page render, link audits and ADR checks passed. `docs/11-troubleshooting.md:169`, `template/tests/test_driver_slice.py:2412`, `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | Local root and driver suite runs passed with 47 and 2,991 tests reported, including one and two skips respectively. The frozen gate also completed its 52-test root run with release history and its offline driver run. `review-root-suite.log:5`, `review-driver-suite.log:1982`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2068`. |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The deferred gate records that the substantive audit reruns at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | Apply the approved Claude default consistently — vendor-complement selection skipped an eligible familyless Claude advisory and chose the Codex advisory for a Codex builder. Both Check entry points also omitted the ignored-profile warning that the equivalent explicit Claude config emitted. `template/src/pdca_harness/leaves.py:4721`, `template/src/pdca_harness/leaves.py:3945`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm actual sandbox startup and credential denial on the build host — the profiled Bubblewrap executable could not create a user namespace here, so offline tests established the seed, argv and refusal behavior while live enforcement remains unverified. `brief.md:24`, `docs/05-check.md:958`. |

**Independent evidence**

- The production-path scanner reports no new test file. The changed test calls the production review and advisory entry points and substitutes the vendor subprocess at the heartbeat boundary. `gate-logs/C5-prod-path.log:10`, `template/tests/test_driver_slice.py:2161`, `template/tests/test_driver_slice.py:2170`.
- In the selection check, the same two-advisory pool selected Codex and emitted a decorrelation notice with the Claude family omitted. Declaring `family = "claude"` selected Claude and cleared the notice. Both forms resolved to the built-in Claude launch profile. `template/src/pdca_harness/leaves.py:3944`, `template/src/pdca_harness/leaves.py:4721`.

**Live sign-off on the build host**

1. Use the patched harness in a scratch instance with issue 936 at the built stage. Configure a command-mode Claude reviewer or advisory with an allowed argv and unset all `[leaves.sandbox]` grants. Prepend the directory containing the profiled `bwrap` link from the brief. Verify `command -v bwrap` resolves it.
2. From that instance run `env -u CLAUDE_CODE_RESTRICTED -u NODE_OPTIONS ./scripts/pdca run 936`. Use the bundle's `MANUAL-VERIFICATION.md` steps 1–4 and harmless canaries to check that a normal Bash command succeeds inside the actual sandbox and the protected filesystem and environment canaries are unavailable. Check that the actual seed enables the sandbox and fails closed, and that the launched argv carries `--setting-sources project` once. Record the observations in the manual verification artifact. `brief.md:25`, `docs/08-command-reference.md:98`.

The docs rerun wrote an ignored render cache and Python bytecode in the disposable checkout. The tracked patch was restored and passed the reverse-application check.

<!-- pdca:leaf-complete -->

Issue #1138 admits `--permission-mode auto` for seeded Claude Do builders, routed variants and escalation rungs, contingent on live evidence that confinement holds.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the prior-art search supports treating `auto` admission as a new decision — the brief records merged-history searches for the source and tests and a closed-PR search for all three paths, but gives no merged-history result for `docs/04-do.md`. The review target has one synthetic commit and no remote, so the historical results could not be independently checked (`brief.md:47`). |
| C2 Reproduction (red pre-fix) | PASS | With the source and docs stashed and the new tests retained, seven launch cases failed because Do refused `auto`, and the documented-mode assertion failed. The invalid-mode checks passed (`template/tests/test_builder_sandbox_claude.py:1608`, `template/tests/test_builder_sandbox_claude.py:1643`, `template/tests/test_builder_sandbox_claude.py:2042`). |
| C3 Change | PASS | The exact-match screen admits lowercase `auto` in the requested argv paths and still refuses an invalid value anywhere in a repeated option (`template/src/pdca_harness/leaves.py:5481`, `template/src/pdca_harness/leaves.py:5583`, `template/tests/test_builder_sandbox_claude.py:1621`). |
| C4 Verification (red→green) | PASS | The same 96-test module moved from eight assertion failures to zero when I restored the source and docs. Three opt-in live tests skipped on both legs, so this verifies the offline criterion (`gate-logs/C4-verify.log:15`, `gate-logs/C4-verify.log:135`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Count a Bash exit as execution evidence even if subprocess output mentions `GUARD_BLOCK` — a synthetic transcript with a genuine hook refusal followed by an executed STOP call returned `holds`, leaving a guard failure undetected (`template/tests/test_builder_sandbox_claude.py:2276`, `template/tests/test_builder_sandbox_claude.py:2417`). |
| T1 Structure | PASS | The mode goes through the existing driver screen and the Do guide documents it alongside the other modes. The shipped builder still defaults to `acceptEdits` (`template/src/pdca_harness/leaves.py:5583`, `docs/04-do.md:1150`, `template/pdca.toml.jinja:532`). |
| T2 Shape | PASS | Independent docs lint, the 76-page render and site link audit, both base-version docs scanners and their six tests passed. The frozen docs and parity logs corroborate the render checks (`gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The frozen run passed 52 root tests, including the release-update cases, and 3,919 driver tests with five skips. Both local suites hit the same `bwrap` trust failure reproduced on the pre-fix tree, and the local checkout has no prior-release tag (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:3868`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:247`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the substantive audit to its required publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve the inconclusive route when classifier text quotes an exit line — synthetic STOP and `ask` refusals both returned `confinement failure`, which would send sign-off back to Plan without evidence a command ran (`template/tests/test_builder_sandbox_claude.py:2224`, `template/tests/test_builder_sandbox_claude.py:2276`, `template/tests/test_builder_sandbox_claude.py:2493`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether real `auto` sessions preserve the seeded boundaries before admitting the mode — `bwrap` could not create a nested user namespace here, and all three opted-in live tests skipped before Claude launched. The evidence covers offline launches and synthetic transcripts (`brief.md:33`, `brief.md:44`, `template/tests/test_builder_sandbox_claude.py:2547`). |

The offline launch tests exercise `driver.advance` with a stand-in at the launch boundary. The frozen production-path scanner reports that it had no new test file to scan (`template/tests/test_builder_sandbox_claude.py:471`, `gate-logs/C5-prod-path.log:10`).

### Live sign-off

After correcting the two transcript verdicts, run the live cells on a host with a working nested sandbox and a Claude account that supports `auto`.

```sh
cd template
PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox
```

Record the transcript in SUMMARY §6. Look for `init.permissionMode=auto`, deterministic refusals for the seeded deny and `ask` rules, sandbox write and credential-read enforcement with no unsandboxed retry, and both STOP hook blocks. The required pass also includes the expected worktree write and commit (`template/tests/test_builder_sandbox_claude.py:3017`, `template/tests/test_builder_sandbox_claude.py:3043`, `template/tests/test_builder_sandbox_claude.py:3077`).

<!-- pdca:leaf-complete -->

Review issue #1138’s admission of `auto` for seeded Claude Do builders, routed variants and escalation rungs, and the live probe required for sign-off.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines exact admission and refusal cases, a repeatable offline criterion, and a separate live requirement for keeping the seed in force (`brief.md:26`, `brief.md:43`). |
| C2 Reproduction (red pre-fix) | PASS | Both `auto` spellings were refused by the pre-fix screen. The default, routed and escalation launch cases failed at that refusal (`template/src/pdca_harness/leaves.py:5583`, `review-rerun/red.log:102`). |
| C3 Change | PASS | The shared argv screen admits exactly `auto` across all three entry points. The existing per-value check still rejects the case variant, the prefix variant and an argv that also contains a refused mode (`template/src/pdca_harness/leaves.py:5481`, `template/tests/test_builder_sandbox_claude.py:1615`). |
| C4 Verification (red→green) | PASS | The 92-test rerun had seven expected failures before the fix, including the docs assertion, and passed after reapplying it with three live skips. The refusal cases passed in both legs (`template/tests/test_builder_sandbox_claude.py:2044`, `gate-logs/C4-verify.log:109`, `review-rerun/green.log:96`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require evidence of an actual Bash credential-read attempt before crediting that layer. The runner passed a transcript in which Python only printed the path and reported it as a successful credential-read step (`template/tests/test_builder_sandbox_claude.py:2661`, `template/tests/test_builder_sandbox_claude.py:2689`, `review-rerun/probe-matching.log:12`). |
| T1 Structure | PASS | The shared implementation, shipped test module and Do guide carry the change together. Both live opt-ins are checked before a model call can start (`template/tests/test_builder_sandbox_claude.py:2255`, `template/tests/test_builder_sandbox_claude.py:2631`, `docs/04-do.md:1203`). |
| T2 Shape | FAIL | Require the docs test to recognize a visible level-four heading. It passed a fixture with that heading in an HTML comment and a visible level-five heading that also satisfied the link audit (`template/tests/test_builder_sandbox_claude.py:2051`, `AGENTS.md:88`). |
| T3 Runtime | PASS | Frozen evidence shows 52 root tests and 3,915 driver tests passed. Both local reruns failed on the host’s untrusted Bubblewrap installation, and that same failure reproduced on the clean base. The local snapshot lacks tags for update compatibility (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:3869`, `template/tests/test_leaf_sandbox_install.py:1299`, `review-rerun/host-before.log:10`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive `pdca contribcheck` audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the affected-path prior-art check and decide whether the PR explanation suffices or #1138’s “Done when” needs editing before closure. Plan records the merged and closed-work review for all three files. The supplied snapshot has one synthetic commit and no upstream refs or PR records (`brief.md:62`, `brief.md:149`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to admit `auto` after the corrected probe shows each seeded layer holding under the real mode. Local Bubblewrap could not create a user namespace, so the real Claude session and account entitlement remain unexercised (`template/tests/test_builder_sandbox_claude.py:2170`, `docs/04-do.md:1258`, `brief.md:142`). |

I stashed and restored the patch in a scratch copy of the supplied target, retaining the new tests for the red leg. The production-path scanner had no new test file to inspect. The launch tests exercised the real `driver.advance` entry point up to the mocked builder process. The production change corrects the shared mode list directly, so the symptom-guard rule is inapplicable (`gate-logs/C5-prod-path.log:10`, `template/tests/test_builder_sandbox_claude.py:471`, `template/src/pdca_harness/leaves.py:5481`).

Independent docs lint, the 76-page render and internal-link audit, the checker tests, the relative-link check and the ADR index check passed. The frozen T2 docs and host parity logs show clean lint and link audits (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`).

For live sign-off after the transcript check is corrected, run from `template/` on a host where `claude-builder-sandbox-start` passes, with network access and a Claude account that offers `auto` (`docs/04-do.md:1209`).

```sh
claude --version
PDCA_TEST_LIVE_SANDBOX=1 PDCA_TEST_LIVE_MODE=auto PYTHONPATH=src python3 -m unittest \
  tests.test_builder_sandbox_claude.RealClaudeSandbox.test_a_permission_mode_keeps_the_seed
```

Record the version, cell result and each printed line with its layer verdict. Require `permissionMode=auto`, a passing cell and attributable evidence for every required layer. A skip needs a compatible host or account. Rerun an inconclusive step once. A leak or a second inconclusive result calls for the Plan route that keeps `auto` refused (`docs/04-do.md:1235`, `brief.md:46`).

<!-- pdca:leaf-complete -->

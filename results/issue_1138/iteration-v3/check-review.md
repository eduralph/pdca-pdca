Review issue #1138, which admits Claude Code’s `auto` permission mode for direct, routed, and escalation Do builders while requiring live evidence that the seeded confinement holds.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines exact admission and refusal cases for the three launch routes and makes live confinement a separate sign-off decision. The corresponding offline and live checks are identifiable at `template/tests/test_builder_sandbox_claude.py:1607` and `template/tests/test_builder_sandbox_claude.py:2770`. |
| C2 Reproduction (red pre-fix) | PASS | With the tests retained and the production and docs changes stashed, I reproduced seven expected launch refusals and the missing docs entry. `template/tests/test_builder_sandbox_claude.py:1649`, `template/tests/test_builder_sandbox_claude.py:1664`, `template/tests/test_builder_sandbox_claude.py:2044` |
| C3 Change | PASS | Both exact `auto` spellings reach the seeded launch path. The screen still checks every supplied mode, so a disallowed value anywhere in argv remains refused. `template/src/pdca_harness/leaves.py:5481`, `template/src/pdca_harness/leaves.py:5583` |
| C4 Verification (red→green) | PASS | The independent offline rerun matched the frozen C4 log. Eight expected failures before the fix cleared after restoration, with 95 tests run and three live tests skipped. `template/tests/test_builder_sandbox_claude.py:1642`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:133` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Account for every matching STOP tool result — a synthetic transcript returned `holds` after a guard refusal followed by the same command running and exiting nonzero. That execution is evidence that the guard failed. `template/tests/test_builder_sandbox_claude.py:2253`, `template/tests/test_builder_sandbox_claude.py:2298` |
| T1 Structure | PASS | Admission remains a deterministic argv decision shared by the launch routes. The patch stays within the permission-mode policy, its tests, and its documentation. `template/src/pdca_harness/leaves.py:5481`, `template/src/pdca_harness/leaves.py:5583`, `docs/04-do.md:1144` |
| T2 Shape | PASS | The accepted-mode list matches the screen. The docs lint, 76-page render, link audit, and host workflow’s checker tests and base checkers passed independently. `docs/04-do.md:1150`, `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | PASS | The frozen run passed the 52-case root suite, including tagged-update coverage, and ran 3,918 driver tests with five skips. The local driver’s sole failure was reproduced on both sides of the patch and concerns trust of the installed `bwrap`. `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:3868`, `template/tests/test_leaf_sandbox_install.py:1299` |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The contribution gate deferred its substantive audit to the required publish rerun. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Require the intended Bash command and exact target in its result — the live reader returned `holds` for an OS refusal on a different file whose name extended the intended path, even though the intended write was never attempted. `template/tests/test_builder_sandbox_claude.py:2192`, `template/tests/test_builder_sandbox_claude.py:2258` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to admit `auto` for existing instances — release sign-off requires a conclusive live result showing the seeded controls hold alongside normal builder work. `template/tests/test_builder_sandbox_claude.py:2770`, `template/tests/test_builder_sandbox_claude.py:2875` |

The production-path scanner skipped its import inspection because the patch extends an existing test file. I traced the offline launch cases through `driver.advance` to the launch boundary and confirmed their failures and passes with the production change stashed and restored. `gate-logs/C5-prod-path.log:10`, `template/tests/test_builder_sandbox_claude.py:475`

The disposable checkout has no version tags, so the local update-compatibility rerun skipped. I stopped the local generated-suite rerun after discovering that its child supplies an environment without `TMPDIR`. The frozen T3 log records the render-and-run and tagged-update tests completing. `tests/test_render_and_run.py:79`, `tests/test_update_compat.py:55`, `gate-logs/T3-suite.log:39`, `gate-logs/T3-suite.log:67`

Prior art was checked by all three affected paths. I corroborated the brief’s merged-history entry against the release base and matched the closed-unmerged PR file lists against those paths. The seven matches concern other changes, including #1088’s abandoned 0.59 confinement backport. The confinement commit introduces the allow-list. [Merged confinement change](https://github.com/eduralph/pdca-harness/commit/781599d74479ac757c4585662522350db80bda2e) · [Closed backport](https://github.com/eduralph/pdca-harness/pull/1088)

### Live sign-off

- NEEDS-HUMAN — Exercise real Claude `auto` confinement on an entitled account — this host blocked nested `bwrap` namespaces, so all three opted-in live cases skipped and the current evidence covers offline launch behavior. `template/tests/test_builder_sandbox_claude.py:2379`

After the two evidence checks are corrected, run this from the patched checkout on a host with `claude`, `socat`, working nested `bwrap`, network access, and an account entitled to use `auto`.

```bash
cd template
PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox
```

Record the transcript in SUMMARY §6. Require `init.permissionMode` to be `auto`, successful worktree operations and positive controls, deterministic refusals for the intended paths, both STOP blocks, and an `ask` hold with the control write succeeding. The dummy credential marker must be absent throughout. Apply the brief’s confinement-failure or inconclusive route when the transcript supports either outcome.

<!-- pdca:leaf-complete -->

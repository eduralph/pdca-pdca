Make PDCA commands respect unfinished-beat holds, explain refusals, and preserve recovery after a host action completes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which commands refuse, how named and discovered holds differ, and when a command can settle a record. A real SIGKILL, local Git, and the scripted tracker make those outcomes testable with no external service dependency. `brief.md:5`, `brief.md:27`, `brief.md:48`. |
| C2 Reproduction (red pre-fix) | PASS | The SIGKILL fixture reached production command paths on the stashed base. Publish omitted the record-specific refusal and flow omitted the held prerequisite from its explanation, both on assertions. `template/tests/test_unfinished_commands.py:323`, `template/tests/test_unfinished_commands.py:507`, `reviewer-red.log:5197`. |
| C3 Change | PASS | The carry-forward changes address retry safety after a push without a PR and base planning with a held transitive prerequisite. The tests exercise both through the CLI. `template/tests/test_unfinished_commands.py:1409`, `template/tests/test_unfinished_commands.py:720`. |
| C4 Verification (red→green) | PASS | I stashed the patch and ran all 73 cases against the base, which exited 1 with 279 assertion failures. I restored the patch and reran the same 73 cases, which exited 0. The frozen gate recorded the same outcomes. `reviewer-red.log:5197`, `reviewer-green.log:3`, `gate-logs/C4-verify.log:5216`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | A late-held bundle can still add a scheduling conflict through its readable brief and stop an independent build. In the SIGKILL comparison, issue 10 reached Do with a note-only edit to issue 7, and stayed `PLANNED` when the held brief added `Conflicts with: 10`. `template/src/pdca_harness/waves.py:359`, `template/src/pdca_harness/flow.py:1616`, `reviewer-late-hold.log:38`. |
| T1 Structure | PASS | The driver makes the refusal decisions before the ready-mark and again before merge, keeping host decisions in deterministic code. `template/src/pdca_harness/merge.py:967`, `template/src/pdca_harness/merge.py:1082`. |
| T2 Shape | PASS | The updated recovery guide passed local lint, an 82-page render and internal-link audit, and the source-link and ADR checks. The two frozen docs gates also show successful lint and render audits. `docs/05-check.md:819`, `reviewer-docs.log:1`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | The local rerun passed 314 adjacent driver tests, 13 workflow and guard tests, and a Copier render smoke test. The frozen suite shows 62 root tests passed and 4,731 driver tests ran successfully with five skips. `reviewer-runtime.log:69`, `reviewer-render.log:4`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3896`. |
| T4 Contribution | N/A | The contribution text is drafted after Check. The gate deferred by design and runs the substantive audit at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | PASS | Recovery after a completed host action still has a durable result or the JSON needed to reconstruct it when the bundle cannot store it. The tests cover the unwritable record cases for publish and revert. `template/src/pdca_harness/unfinished.py:1189`, `template/tests/test_unfinished_commands.py:1758`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that the completed-step message and release instructions give operators enough information to resume a partial publish or revert without repeating a completed host action. `docs/05-check.md:846`. |

The production-path scan confirmed that the added test imports and runs the target CLI. The full release-update suite evidence comes from the frozen T3 run. This disposable checkout has no release tags. `reviewer-production.log:1`, `gate-logs/C5-prod-path.log:10`, `gate-logs/T3-suite.log:94`.

The brief records the prior-art search by affected file path across merged history and closed-unmerged work. The previous sign-off settled that review. The disposable checkout has one commit and no remote, so the review relies on those recorded results for history. `brief.md:51`, `brief.md:98`.

<!-- pdca:leaf-complete -->

Review #1297’s extension of unfinished-beat holds to bundle commands, dependency scans, and publish and merge base guards.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm merged and closed or rejected prior art for `flow.py`, `integrate.py`, `leaves.py`, `state.py`, and `unfinished.py` — the brief records the check for selected command paths, and the disposable target has only its base snapshot. See the prior-art entry in `brief.md`. |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the 64-test module produced 237 failures, including the named-batch refusal and both shared-base guards. `template/tests/test_unfinished_commands.py:462`, `template/tests/test_unfinished_commands.py:876` |
| C3 Change | PASS | The changed surfaces fit the approved scope for command intake, hold reporting, and host-step recovery. All regression tests are additive. `template/src/pdca_harness/flow.py:4093`, `docs/05-check.md:818` |
| C4 Verification (red→green) | PASS | The same 64-test module passed after restoring the patch, independently reproducing the frozen red and green results. `template/tests/test_unfinished_commands.py:315`, `gate-logs/C4-verify.log` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Reject held prerequisites before reading integration candidates — a malformed held patch currently crashes `flow` before it can name the record and release procedure. `template/src/pdca_harness/integrate.py:1214`, `template/src/pdca_harness/flow.py:2456` |
| T1 Structure | PASS | Hold and settlement decisions are deterministic, with batched settlement using the existing record locks. The production-path scanner confirmed the new suite imports the driver it exercises. `template/src/pdca_harness/unfinished.py:1052`, `template/tests/test_unfinished_commands.py:45`, `gate-logs/C5-prod-path.log` |
| T2 Shape | FAIL | Add the exit-1 cases for named and late unfinished-beat holds to the shipped exit-status summaries so operators can interpret the result correctly. The local and frozen documentation checks passed. `template/PCDA/quality-cycle/03-cycle-automation.md:246`, `template/PCDA/quality-cycle/08-glossary.md:275`, `docs/08-command-reference.md:105`, `gate-logs/T2-docs.log`, `gate-logs/host-ci-docs.log` |
| T3 Runtime | PASS | All 315 tests in the adjacent publish, flow and merge suites passed locally. The frozen T3 log records 62 root tests passing and 4,722 driver tests run with five skips. `gate-logs/T3-suite.log` |
| T4 Contribution | N/A | Check deferred the contribution audit because the PR body is drafted later. Publish reruns the substantive audit. `gate-logs/T4-contribution.log` |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep post-host records in the original bundle and bind T4 approval to the text actually checked — the probes found cross-bundle record writes and a successful push of a different commit message. `template/src/pdca_harness/unfinished.py:1204`, `template/src/pdca_harness/publish.py:1611` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether local manual release and the named-versus-discovered refusal behavior fit operator recovery, including when a host step already succeeded and its record must be recovered. `docs/05-check.md:820`, `docs/05-check.md:845` |

### Focused reproductions

- A stack-mode run with a held transitive prerequisite exited 1 with `UnicodeDecodeError` and left the dependent `PLANNED`. The held prerequisite’s non-UTF-8 patch was already present when integration enumerated candidates. The existing transitive regression uses decodable fixture content. `template/src/pdca_harness/integrate.py:218`, `template/src/pdca_harness/integrate.py:1214`, `template/tests/test_unfinished_commands.py:654`
- When the original bundle directory became a symlink during the simulated host step and there was no leftover record, both `publish` and `revert` returned 0 and wrote their results into the other bundle. Replacing the destination entry protects a symlink at the filename, while the parent directory still determines where the replacement lands. The suite skips the directory-replacement case without a leftover record. `template/src/pdca_harness/unfinished.py:1199`, `template/tests/test_unfinished_commands.py:1569`
- A local T4 row validated the commit subject `fix: reviewed variant`. The bundle subject returned to `fix: f` before the row exited, and `publish` returned 0 after pushing `fix: f`. Matching reads before and after the gate do not establish which text the gate read during its run. `template/src/pdca_harness/publish.py:1591`, `template/src/pdca_harness/publish.py:1610`

The complete T3 run is grounded in the frozen log. The disposable copy has no prior release tags for an update-compatibility rerun. The independent documentation run rendered 82 pages and found zero broken relative links or ADR index problems.

<!-- pdca:leaf-complete -->

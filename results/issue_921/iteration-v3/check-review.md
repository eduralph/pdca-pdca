Review opt-in merge-mode remark rounds that reopen an accepted bundle on its PR head, rebuild a delta, and stop for sign-off without publishing or merging it (#921).

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The binding brief defines eligibility, archive rollback, pinned-head verification, reply semantics and the stage-one stopping boundary; enabling rounds is explicitly optional (`brief.md:4`, `brief.md:27`, `docs/07-crosscutting.md:1111`). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the production change while retaining the new test produces 31 failures and 5 errors across 39 cases, including the missing reopen; this enhancement has an executable pre-feature counterexample (`review-red.log:638`, `template/tests/test_merge_remark_round_open.py:407`). |
| C3 Change | PASS | The changes stay within the authorized round lifecycle and the six carried-forward repairs; configuration remains off by default and live-round publishing refuses before branch operations (`template/src/pdca_harness/config.py:776`, `template/src/pdca_harness/publish.py:164`, `brief.md:51`). |
| C4 Verification (red→green) | PASS | Independent stash/pop reproduction changes the same 39 tests from red to green; the frozen verifier records the same result, without relying on missing instance wrappers (`review-red.log:640`, `review-green.log:3`, `gate-logs/C4-verify.log:657`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep dependents unbuilt while a prerequisite's round is live — accepting P on a `--no-publish` rerun still builds Q to COMPLETE on a base missing P's work; the round hold is recorded but omitted from scheduling holds (`template/src/pdca_harness/flow.py:3488`, `template/src/pdca_harness/flow.py:3375`, `review-no-publish-probe.log:2`). |
| T1 Structure | PASS | Lifecycle policy is centralized in a dedicated module and reuses the existing archive channel, including rollback of partial moves and writes; the exercised failure cases preserve accepted evidence (`template/src/pdca_harness/remark_round.py:300`, `template/tests/test_merge_remark_round_open.py:788`). |
| T2 Shape | PASS | Independent docs lint, 70-page render/link audit, production-import scanner, six checker tests, 629 relative-link checks and ADR-index checks pass; frozen T2 and host-parity logs agree (`gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`). |
| T3 Runtime | PASS | Independently reran 3,020 driver tests successfully (2 skipped) and the copier-enabled root suite successfully (47 tests, 1 skip); the release-history-dependent update cases unavailable in this snapshot passed in the frozen 52-test root run (`review-driver-suite.log:1975`, `review-root-copier-suite.log:5`, `gate-logs/T3-suite.log:83`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check; this row explicitly defers their substantive audit to the mandatory publish-time rerun, rather than claiming a green (`gate-logs/T4-contribution.log:10`); round-reply checks are separately exercised (`template/tests/test_merge_remark_round_open.py:954`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by every affected path in merged history and closed/rejected work — this target has one synthetic base commit, no remote and no supplied search evidence, so supersession or a previously rejected approach cannot be ruled out (`review-prior-art.log:1`, `review-prior-art.log:41`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the opt-in rebuild-only workflow and addressed/held/declined reply semantics fit the maintainer's process — evidence exercises real local Git but stubs GitHub and model leaves; live host policy and review behavior were not exercised (`brief.md:25`, `template/tests/test_merge_remark_round_open.py:15`). |

Source citations above resolve against `$PDCA_TARGET` (`target/`); input and review-evidence citations resolve against this review directory. The patch reverses cleanly against the restored target, so there is no stale-target caveat. This review is advisory; it does not gate acceptance.

**Reproduced implementation concern (P2): live-round dependency hold is bypassed with `--no-publish`.** The existing test at `template/tests/test_merge_remark_round_open.py:1028` passes while its dependent Q is built. After P becomes COMPLETE, `hold_unmerged` is false (`template/src/pdca_harness/flow.py:3335`), and `held_round` is not passed to `_runnable` (`template/src/pdca_harness/flow.py:3375`). Recording a non-zero exit for P therefore does not prevent a later wave from building Q. This contradicts the live-round dependency contract at `docs/07-crosscutting.md:1134`.

Reproduce from this review directory:

```sh
cd target/template
TMPDIR="$PDCA_TARGET/../review-tmp" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src \
  python3 ../../review-no-publish-probe.py
```

The probe runs the existing regression test unchanged, then checks that Q was never built. Observed: `Existing regression test passed.`, `Q builds: 1`, `Q state: COMPLETE`, followed by the added assertion failing (`review-no-publish-probe.log:1`). Keep the live-round dependency check effective independently of publishing, and extend the regression to assert Q remains unbuilt both when accepting P and on subsequent reruns.

**Verification limits.** The default Python interpreter cannot import copier; its root-suite attempt truthfully exited 77. Rerunning with the installed copier environment completed successfully. The remaining root skip comes from this disposable target's absent release history, not a patch failure; the frozen log records the actual update-compatibility tests passing (`gate-logs/T3-suite.log:67`). No unmet declared external dependency was identified: the brief explicitly specifies a local Git fixture and stubbed `gh` (`brief.md:32`). The only integration file available is the template, whose project-specific human-only list is unfilled (`template/docs/INTEGRATION.md.jinja:80`); no additional concrete human-only checks were supplied.

<!-- pdca:leaf-complete -->

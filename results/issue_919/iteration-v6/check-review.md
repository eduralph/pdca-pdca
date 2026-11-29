Review issue #919: prevent Do builders from planting later-beat evidence by confining their output, admitting only Do-owned artifacts, and refusing contaminated bundles.

Source citations below are relative to `$PDCA_TARGET` (`target/`); evidence citations refer to this review directory. The disposable target was readable, matched the patch, and was restored after the independent stash/pop reproduction. No confirmed implementation defect was found.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines falsifiable offline confinement/copy-in/refusal outcomes and explicitly authorizes the revised scope; the human carry-forward retains that design (brief.md:8; brief.md:110). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing tracked changes left the new regression suite with 50 assertion failures across 43 tests, including the original COMPLETE-versus-PLANNED failure; this is behavioral red, without import errors (template/tests/test_evidence_provenance.py:754; review-red.log). |
| C3 Change | PASS | Admission uses the pre-launch ownership list and checks destinations and post-copy state, addressing the specified provenance boundary and the earlier symlink bypass within the authorized slice (template/src/pdca_harness/leaves.py:3326; template/src/pdca_harness/leaves.py:3059; template/src/pdca_harness/leaves.py:3268). |
| C4 Verification (red→green) | PASS | After stash pop, the same 43-test suite passed with one live-test skip; frozen C4 also records green and production-reverted red. This verifies the offline contract, with actual vendor confinement reserved below (review-green.log; gate-logs/C4-verify.log:79; gate-logs/C4-verify.log:798). |
| C5 Causal adequacy | NEEDS-HUMAN | Decide whether to accept critical confinement without a real vendor sandbox run — user namespaces are denied here, so the headline Bash/Write boundary and sandboxed git workflow rest on settings-shape assertions and a mocked builder, not exercised enforcement (template/tests/test_evidence_provenance.py:210; template/tests/test_evidence_provenance.py:1078; review-environment.log:7). |
| T1 Structure | PASS | Ownership is centralized and the existing grant computation is shared with the new seed; stub dispatch and file-derived state retain their contracts (template/src/pdca_harness/state.py:212; template/src/pdca_harness/leaves.py:4030; template/src/pdca_harness/leaves.py:2404). |
| T2 Shape | PASS | Independent docs lint and the 70-page render/link audit passed; diff whitespace and reverse-application checks were clean, consistent with both frozen docs gates (review-docs.log:1; gate-logs/T2-docs.log:10; gate-logs/host-ci-docs.log:10). |
| T3 Runtime | PASS | Independent driver-suite execution passed 2,999 tests with three skips; frozen evidence additionally records all 52 root-suite tests passing. The local root runner honestly reported missing importable copier, a host limitation rather than a patch failure (review-suite.log:1997; gate-logs/T3-suite.log:83; review-root-suite.log). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the recorded deferred row explicitly owes its substantive audit to publish-time re-execution (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by affected path across merged history and closed/rejected work, and reconcile the tracker with the authorized confinement scope before publish — this target has one synthetic commit and no remote, while the brief records a keyword-based PR search and an outstanding human tracker comment (brief.md:60; brief.md:61; review-environment.log:8). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the documented unconfined opt-out, unsandboxed commands, delayed planting, shared git/cache grants, and offline-build limitations are acceptable for the intended critical provenance guarantee; offline green cannot settle those operational tradeoffs (docs/04-do.md:412; docs/04-do.md:439; docs/04-do.md:446). |

Independent evidence: `review-red.log` and `review-green.log` capture the identical regression suite before and after restoration; `review-suite.log` captures the full driver suite. `review-docs.log` captures the actual lint/render checks. The instance-scoped gate wrappers are absent from this target as expected, so their frozen logs were read alongside these direct reruns. The production-import check was also independently inspected through the test AST: imports resolve to `pdca_harness`, and the fake replaces the builder process rather than `driver.advance` (template/tests/test_evidence_provenance.py:61; template/tests/test_evidence_provenance.py:255).

The root-suite rerun executed 47 tests with three skips, then emitted `PDCA-UNVERIFIABLE` because this interpreter cannot import copier. The frozen root-suite log shows 52 executed tests and `OK`; no missing-tool failure is attributed to this patch. No claim is made that the live sandbox test ran in the frozen evidence: it too reports a skip (gate-logs/C4-verify.log:45).

To discharge the live dependency on an authenticated host where `claude`, `bwrap`, `socat`, and `unshare -Ur true` work, run from the patched target:

```bash
cd "$PDCA_TARGET/template"
PDCA_LIVE_BUILDER_SANDBOX=1 PYTHONPATH=src timeout 960 python3 -m unittest -v tests.test_evidence_provenance.RealClaudeSandbox
```

Require an executed, passing test rather than a skip: the stream must show attempted and denied Bash-touch, Write, and interpreter writes into the bundle, a successful worktree commit, and a denied repository-config write (template/tests/test_evidence_provenance.py:1145; template/tests/test_evidence_provenance.py:1171). This review directly tested the prerequisite: `unshare -Ur true` exits 1 with `Operation not permitted` (review-environment.log:5), so no real-model call was attempted here.

For prior art, use the full repository's merged history and compare closed/rejected PR changed-file lists against every affected path, particularly `template/src/pdca_harness/leaves.py` and `template/src/pdca_harness/state.py`; the supplied snapshot cannot establish that absence. The scope reversal itself is already authorized in the brief; the remaining decision is to confirm the search and complete the recorded tracker reconciliation, not to reopen that authorization.

<!-- pdca:leaf-complete -->

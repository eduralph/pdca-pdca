Review issue #854: prevent builders and gate commands from supplying another beat’s evidence, restore protected inputs, and surface quarantined artifacts for sign-off.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The offline acceptance cases specify both forgery paths, input restoration, recovery, ownership coverage and explicit residuals; input brief.md:10 and brief.md:11. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the tracked fix reproduced COMPLETE instead of BUILT and retained gate-planted SUMMARY.md: 20 tests, 38 assertion failures; reviewer-red.log:334 and reviewer-red.log:375. |
| C3 Change | PASS | Both builder dispatch and standalone gate execution enforce the shared boundary, so direct CLI gate use receives the same protection; template/src/pdca_harness/driver.py:204 and template/src/pdca_harness/gates.py:209. |
| C4 Verification (red→green) | PASS | Restoring the fix made all 20 regression tests pass, including production driver/CLI paths and real shell writers; reviewer-green.log:3 and template/tests/test_evidence_provenance.py:575. |
| C5 Causal adequacy | PASS | The reproduced forged-state transitions are prevented before state is consumed, and restored inputs keep the verdict tied to the submitted patch; template/src/pdca_harness/driver.py:208 and template/src/pdca_harness/gates.py:215. |
| T1 Structure | PASS | Archive vocabulary derives from the owner registry, and the passing coverage test detects undocumented ownership entries; template/src/pdca_harness/state.py:191 and template/tests/test_evidence_provenance.py:652. |
| T2 Shape | PASS | Independent documentation lint, 70-page site render/link audit, six checker tests, 630 relative-link checks and the 14-ADR index check passed; reviewer-checkers.log, reviewer-doc-links.log:1 and reviewer-adr-index.log:1; frozen parity evidence: gate-logs/host-ci-docs.log:10. |
| T3 Runtime | PASS | Independent offline driver run passed 2,966 tests with two skips; local root run passed 47 with three skips, while frozen evidence records the complete 52-test render/update run passing; reviewer-suite.log:1976, reviewer-root-suite.log:3 and gate-logs/T3-suite.log:83. |
| T4 Contribution | N/A | Contribution artifacts are intentionally absent at Check; the substantive audit must run at publish, as recorded by the deferred gate; gate-logs/T4-contribution.log:10. |
| T5 Judgment | PASS | Path-scoped main history and the closed-PR corpus disclose no duplicate provenance fix; overlapping unmerged PRs #598–600 address iteration/retry/sizing, with their behavior preserved by the passing suite; prior-art scope follows docs/05-check.md:717. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether protection at synchronous beat boundaries is sufficient for this release — driver death before the sweep and surviving background writers can still plant evidence, so this slice does not establish durable isolation; docs/05-check.md:645. |

Source citations are relative to the supplied, readable `$PDCA_TARGET`; input and reviewer/gate evidence paths are relative to this review directory. No stale-target caveat was needed. The original target changes were restored after the red run; production source was not edited.

Independent reproduction used `git stash push` in the disposable target, leaving the new regression test available, ran `python3 -m unittest discover -s template/tests -p test_evidence_provenance.py` with `PYTHONPATH=template/src`, then restored the patch with `git stash pop` and repeated the test. Failures were assertions, not imports. The frozen C4 log independently records the same 20-test green and 38-failure red results. The production-path scanner’s frozen output reports one added test file importing `pdca_harness` (gate-logs/C5-prod-path.log:10); inspection and execution confirm that file drives the actual APIs.

Prior-art investigation queried main’s commit history separately for all nine affected paths (134 distinct commits, no path reaching the 100-result limit) and all 338 closed PRs, matching their changed files against the patch. Three matching PRs were unmerged: #598, #599 and #600; their bodies concern deferred findings, confirm-once retries and size accounting. Results are retained in reviewer-history.json, reviewer-prior-art.json and reviewer-closed-prs.json. No separate human prior-art decision remains outstanding.

No added production capability probe or optional-capability fallback triggered the C5 symptom-guard rule. The integration template enumerates no additional concrete human-only item (template/docs/INTEGRATION.md.jinja:80). No undischarged external dependency was identified: the brief names none, the requested forgery topology was exercised, and frozen evidence supplies the render/update coverage skipped locally.

<!-- pdca:leaf-complete -->

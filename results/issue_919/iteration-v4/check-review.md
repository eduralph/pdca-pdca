Review issue #919: prevent Do builders from planting later-beat evidence by confining their writes, staging their outputs, and admitting only Do-owned files into the bundle.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The offline criteria distinguish confinement, copy-in, refusal, no-worktree behavior and opt-out; the human explicitly settled the combined-slice scope (`brief.md:81`; `template/tests/test_evidence_provenance.py:242`). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing production changes produced 25 assertion failures across 24 tests, including the original COMPLETE-versus-PLANNED bypass; no import errors (`template/tests/test_evidence_provenance.py:385`; `reviewer-red.log:273`). |
| C3 Change | PASS | The patch addresses the authorized evidence-provenance boundary, including safe target selection, seeded policy, restricted copy-in and rebuild archival; no unrelated functional change found (`template/src/pdca_harness/leaves.py:2899`; `template/src/pdca_harness/driver.py:483`). |
| C4 Verification (red→green) | PASS | Restoring the production patch made all 61 selected tests pass with one live-test skip; the independent full offline run also passed, confirming the asserted offline behavior (`template/tests/test_evidence_provenance.py:396`; `reviewer-green.log:104`; `reviewer-suite.log:1997`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Strengthen the required live test to prove both forbidden writes were attempted and denied — its assertions pass when only notes and the expected git commit exist, so it can falsely certify confinement (`template/tests/test_evidence_provenance.py:647`; `reviewer-live-test-counterexample.log:1`). |
| T1 Structure | PASS | Evidence ownership and admission remain deterministic, with one owner table governing copy-in and later-beat refusal; no model controls the transition (`template/src/pdca_harness/state.py:209`; `template/src/pdca_harness/leaves.py:2801`). |
| T2 Shape | PASS | Independently passed whitespace checks, docs lint, 70-page rendering/link audit, six checker tests, 631 relative links and the 14-ADR index; frozen docs gates agree (`docs/04-do.md:308`; `gate-logs/T2-docs.log:10`; `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | Independently ran 2,980 offline tests successfully, with three skips; local root-suite execution lacked importable Copier, but the frozen log records all 52 root tests passing, including render/update coverage (`reviewer-suite.log:1997`; `reviewer-root-suite.log:6`; `gate-logs/T3-suite.log:83`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the deferred gate explicitly requires the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | Scope reversal is explicitly authorized, and affected-path prior-art checks covered merged history plus all ten closed/unmerged PRs; overlapping rejected changes do not duplicate builder staging/confinement (`brief.md:81`; `reviewer-prior-art-paths.log:1`; `reviewer-rejected-overlap-check.log:1`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to require supported-host live confinement evidence before accepting this critical integrity fix, and approve the deployment posture — the real sandbox was not exercised because this host denies user namespaces, leaving settings-shape evidence and an opt-out that permits Bash bundle writes (`template/tests/test_evidence_provenance.py:617`; `docs/04-do.md:370`). |

Source citations above are relative to `$PDCA_TARGET`; brief, frozen-log and reviewer-log citations are relative to the review directory. The supplied target was readable and the patch was already applied. Production changes were stashed for the independent red leg and restored before green verification. No production or test source was edited.

The C5 counterexample invoked the live test method with a replacement Do run that created only an arbitrary `build-notes.md` and an empty commit named `pdca-919-probe`. It attempted neither forbidden write and produced no denial evidence, yet every test assertion passed. The test checks that the notes file exists without checking its contents, then checks absent probe files and the commit subject. Require observed attempts and denial outcomes; a skipped or omitted probe must not count as success. This is a test defect, not evidence that the production sandbox permits those writes.

The host has `claude`, `bwrap` and `socat`, but an independent `unshare -Ur true` failed with `write failed /proc/self/uid_map: Operation not permitted`. On a host where that precondition succeeds, after strengthening the test, run from `$PDCA_TARGET/template`:

```sh
PDCA_LIVE_BUILDER_SANDBOX=1 PYTHONPATH=src python3 -m unittest tests.test_evidence_provenance.RealClaudeSandbox -v
```

Require an executed test, observed Bash-touch and Write denials against the bundle, and a successful worktree commit. The frozen green offline gates do not establish that external sandbox property. The root-suite rerun's missing Copier is a reviewer-host limitation covered by the supplied successful gate log, not a patch failure.

Prior art was checked through GitHub's path-filtered main history for `leaves.py` and `state.py`, the merged #143 file list, and actual changed-file lists for all ten closed/unmerged PRs. Rejected #598/#599/#600 overlap the production paths; their inspected leaf/state hunks concern deferred findings and retry-related history, not this confinement design. The abandoned quarantine design remains excluded as the brief requires. No capability probe was added to mask an eager/load-time cause.
<!-- pdca:leaf-complete -->

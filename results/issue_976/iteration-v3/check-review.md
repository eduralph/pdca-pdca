Review of command-mode Do output staging and the refusal of planted Check or sign-off evidence.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by changed path before sign-off — the brief records a search for three engine files, and the supplied target has one synthetic commit and no remote or closed-work history (`brief.md:37`). |
| C2 Reproduction (red pre-fix) | PASS | The pre-fix driver read planted Check and sign-off evidence as COMPLETE, including when the builder failed, confirming that a bundle could bypass Check (`template/tests/test_evidence_provenance.py:540`, `template/src/pdca_harness/state.py:473`). |
| C3 Change | PASS | The change stays within the agreed command-mode Do slice, including the authorized Claude output-directory grant and the documented handoff of confinement to #977 (`template/src/pdca_harness/leaves.py:3073`, `docs/04-do.md:398`, `brief.md:43`). |
| C4 Verification (red→green) | PASS | With the production changes stashed, 59 tests produced 64 assertion failures and zero errors. After restoration, 96 focused tests passed, including the three named regression suites (`template/tests/test_evidence_provenance.py:452`, `gate-logs/C4-verify.log:802`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Bind copy-in to the staging directory allocated before launch — resolving its root only after the builder exits allows a replaced staging root to make external files count as staged output (`template/src/pdca_harness/leaves.py:2538`, `template/src/pdca_harness/leaves.py:2843`). |
| T1 Structure | PASS | The ownership and copy-in checks are exercised through the driver, with coverage for held artifacts and for legitimate surviving evidence on iterate (`template/tests/test_evidence_provenance.py:474`, `template/tests/test_evidence_provenance.py:723`, `template/tests/test_evidence_provenance.py:805`). |
| T2 Shape | PASS | Local docs lint, site render and link audit, checker tests, relative-link check, and ADR index check passed. Both frozen docs gates also recorded clean lint and rendering (`gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The local driver suite ran 3,031 tests with two skips. Local Copier rendering passed, and the frozen run exercised the prior-release update cases unavailable in the tagless review target (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2078`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check, and publish reruns their substantive audit (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep staging cleanup failure from turning a completed Do into a reported failure — injected `RecursionError` made Do raise after the bundle had already reached BUILT (`template/src/pdca_harness/leaves.py:2554`, `template/src/pdca_harness/leaves.py:3182`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to ship the per-bundle audit before #977 and #920 — sibling-bundle writes, writes after the last check, and recovery from in-place edits still carry operational risk (`docs/04-do.md:398`). |

I searched the target's Git history by all nine affected paths. The only commit was the supplied synthetic base. The brief records a narrower search covering merged and closed work on `state.py`, `leaves.py`, and `driver.py` (`brief.md:37`).

The production-import scanner passed independently and in the frozen gate. The regression test calls the production driver, and its staged-source symlink test covers an individual file. The staging-root finding is from source inspection (`gate-logs/C5-prod-path.log:10`, `template/tests/test_evidence_provenance.py:198`, `template/tests/test_evidence_provenance.py:352`).

The cleanup check used fault injection on Python 3.14. A real deep helper tree was cleaned successfully on that interpreter. The template supports Python 3.11, and the patch already handles recursive deletion errors in its bundle scrub (`template/pyproject.toml.jinja:10`, `template/src/pdca_harness/leaves.py:2681`).

The root suite rerun used the installed Copier interpreter and ran 47 cases successfully. It skipped the release-update class because the review target has no release tags. The frozen gate ran all 52 root cases successfully, including the update tests (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:83`).

<!-- pdca:leaf-complete -->

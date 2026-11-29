Review issue #864: prevent a merge-mode wave boundary from readying or merging an earlier PR when this run pushed no branch, while holding dependents and continuing other work.

Source citations below are relative to `$PDCA_TARGET` (`target/`); evidence and brief citations are relative to this review directory.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm HOLD rather than STOP for every unpushed patched member, including red checks, failed texts, and missing records/targets — this intentionally changes failure policy so independent waves continue; brief.md:10, template/src/pdca_harness/flow.py:3513. |
| C2 Reproduction (red pre-fix) | PASS | Independent production-only stash reproduced 10 assertion failures; the green-old-PR case actually readied and merged P, then built E on that rejected head; review-red.log:64, template/tests/test_merge_resume_stranded_prereq.py:2248. |
| C3 Change | PASS | Eligibility is decided before any boundary merge attempt, and the existing hold collector propagates the omission to scheduling and exit status; template/src/pdca_harness/flow.py:3513, template/src/pdca_harness/flow.py:3351, template/src/pdca_harness/flow.py:3617. |
| C4 Verification (red→green) | PASS | Restoring the production hunks changed the same 137-test module from 10 assertion failures to all passing; assertions cover untouched draft P, merged Q, F built after Q, skipped E, and exit codes 3/1; review-green.log:15, template/tests/test_merge_resume_stranded_prereq.py:2218, template/tests/test_merge_resume_stranded_prereq.py:2297. |
| C5 Causal adequacy | PASS | The reproduced cause is attempting a stale publish record without a current push; excluding that attempt removes the cause, with no optional-capability probe or load-time workaround; template/src/pdca_harness/flow.py:3512, template/tests/test_merge_resume_stranded_prereq.py:2257. |
| T1 Structure | PASS | The change reuses deterministic scheduling and hold state, without altering the direct merge API or adding persisted state; template/src/pdca_harness/flow.py:3517, template/src/pdca_harness/merge.py:161. |
| T2 Shape | PASS | Independent docs lint, 70-page render/link audit, six checker tests, 629 relative-link checks, ADR audit, and git diff whitespace check passed; frozen shape/parity logs also report clean output; docs/07-crosscutting.md:969, gate-logs/T2-docs.log:10, gate-logs/host-ci-docs.log:10. |
| T3 Runtime | PASS | Independent driver suite passed 2,955 tests (two skips); frozen evidence additionally records 52 passing root tests, whose local repeat was unavailable because this interpreter lacks Copier; gate-logs/T3-suite.log:83, gate-logs/T3-suite.log:2068, review-root-suite.log:6. |
| T4 Contribution | N/A | Contribution artifacts are intentionally drafted later; the frozen deferred row assigns their substantive audit to the mandatory publish-time rerun; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by all five affected file paths across merged history and closed/rejected work — the brief records flow/merge searches, but this synthetic one-commit target has no remotes or PR history to independently settle coverage; brief.md:38, review-grounding.log:4. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether offline evidence suffices for the intended GitHub workflow — gh is installed but every host interaction was stubbed, so actual GitHub behavior and the external integration dependency were not exercised; brief.md:35, template/tests/test_merge_resume_stranded_prereq.py:163, template/tests/test_merge_resume_stranded_prereq.py:276. |

Independent evidence: production hunks alone were stashed, retaining the changed tests, before running `PYTHONPATH=src python3 -m unittest tests.test_merge_resume_stranded_prereq` from `target/template/`. The same command was rerun after `git stash pop`. Full results are in `review-red.log` and `review-green.log`. The restored target diff is byte-for-byte identical to `patch.diff`; no production or test source was edited by this review.

The full driver rerun is captured in `review-suite.log`. Four additional fixture exercises passed (`review-extra.log:5`): an in-batch `Depends on (merged)` edge waits on held P; an empty patch and a missing patch with the proper close marker hold nobody; an unreadable unpushed patch is held safely. The production-import scanner was also rerun; its heuristic only checks newly added test files, so the stronger production-path evidence here is the independent red→green run of the existing module, not that scanner's pass (`gate-logs/C5-prod-path.log:10`).

The local root-suite entry point returned 77: 47 tests counted, three skips, and no Copier-dependent coverage (`review-root-suite.log:3`). This is a review-host limitation, not a patch defect; the frozen root-suite log records all 52 tests passing. Instance-root gate wrappers were not sought in other checkouts. All supplied gate logs are present; contribution deferral is not missing evidence. Only the unfilled integration template is available (`template/docs/INTEGRATION.md.jinja:80`), so no additional project-specific human-only rules can be established from this bundle.

No builder-fixable implementation defect was found. The NEEDS-HUMAN decisions above remain advisory sign-off items.

<!-- pdca:leaf-complete -->

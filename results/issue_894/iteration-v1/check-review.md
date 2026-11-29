Review the continued integration-line refresh guard so base merges preserve bundle lines without refusing reverts of the base’s own work (#894).

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The preservation rule, removal fallback, refusal policy and refresh-only scope are explicit and falsifiable; no external dependency is declared (brief.md:4, brief.md:9, brief.md:11). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the production fix reproduced missing-warning/base-revert assertion failures and two UnicodeDecodeErrors: 48 tests, 11 failures, 2 errors (review-red.log:201, review-red.log:347; template/tests/test_flow_continued_line_refresh_guard.py:133). |
| C3 Change | PASS | The target has the prerequisite refresh implementation; the new judgement is called by refresh while the two in-run checks retain their path criterion (template/src/pdca_harness/integrate.py:1870, template/src/pdca_harness/integrate.py:1651, template/src/pdca_harness/integrate.py:1822). |
| C4 Verification (red→green) | PASS | After stash pop, the same 48 real-Git tests pass; this independently corroborates the frozen gate’s red→green evidence (review-green.log:3; gate-logs/C4-verify.log:373). |
| C5 Causal adequacy | PASS | Production-path cases cover adjacent edits, repeated text, base-only reverts, squash history, rewritten heads, unknown owners and removals; byte-preserving reads replace the failing reader without a capability probe (template/tests/test_flow_continued_line_refresh_guard.py:133; template/src/pdca_harness/integrate.py:2146). |
| T1 Structure | PASS | The refresh-specific reader and loss judgement stay together in the integration module; the shared ownership extraction preserves the existing singleton-tip calculation (template/src/pdca_harness/integrate.py:2115, template/src/pdca_harness/integrate.py:2127, template/src/pdca_harness/integrate.py:2201). |
| T2 Shape | PASS | Independently passed docs lint, 70-page render/link audit, six checker tests, relative-link and ADR audits, and git diff --check; frozen docs gates agree (gate-logs/T2-docs.log:11; gate-logs/host-ci-docs.log:11; review-doc-checkers.log:3). |
| T3 Runtime | PASS | Independent offline discovery passed 2,995 tests with two skips; frozen evidence additionally records all 52 root render/update tests passing (review-suite.log:1975; gate-logs/T3-suite.log:83). |
| T4 Contribution | N/A | Contribution artifacts are intentionally absent at Check; the deferred row’s substantive contribution audit must rerun at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by affected file path across merged history and closed/rejected work — the inherited search claim cannot be independently audited from this one-commit snapshot without remotes (brief.md:14; review-prior-art.log:1). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept permanent refusals for deliberate base edits/moves and the remaining reverted-removal gap, with byte-path support limited to refresh — these determine operational suitability despite passing tests (docs/07-crosscutting.md:1004, docs/07-crosscutting.md:1025, docs/07-crosscutting.md:1042). |

Source citations above resolve in `/tmp/pdca-review-r0skdij8/target`; brief and evidence-log citations resolve in the review cwd. The target is readable and contains the prerequisite; no stale-target caveat was needed. No patch defect was established.

For the independent red leg, `git stash push` saved only `template/src/pdca_harness/integrate.py` and `docs/07-crosscutting.md`, leaving both regression modules present. From `target/template`, `PYTHONPATH=src python3 -m unittest tests.test_flow_continued_line_refresh tests.test_flow_continued_line_refresh_guard` failed before `git stash pop` and passed afterward. The restored tree also passed `PYTHONPATH=src python3 -m unittest discover -s tests`. All temporary test artifacts were directed into the review cwd.

The instance-scoped gate wrappers are not part of this target snapshot. Their frozen logs were read directly: C4 contains actual failing and passing executions; C5 reports a production-package import, corroborated by the tests exercising production against real Git; T2 and host parity contain successful lint/render output; T3 contains successful root and driver runs. The root render/update suite was adjudicated from that frozen output rather than independently rerun. T4 is deferred, not verified or missing evidence.

The affected-path history investigation covered `docs/07-crosscutting.md`, `template/src/pdca_harness/integrate.py`, `template/tests/test_flow_continued_line_refresh.py` and `template/tests/test_flow_continued_line_refresh_guard.py`. `git log HEAD -- <paths>` returned only the synthetic pre-fix base; `git remote -v` returned nothing. The supplied evidence does not expose merged-history or closed/rejected-work search results, so the inherited prior-art claim remains for sign-off.

The non-UTF-8 second-refresh case deliberately exercises the carry’s fold directly because a subsequent bundle fold still uses the unchanged strict reader (template/tests/test_flow_continued_line_refresh_guard.py:239). This matches the documented scope limitation; the passing refresh test does not establish that every later full run accepts such paths.

<!-- pdca:leaf-complete -->

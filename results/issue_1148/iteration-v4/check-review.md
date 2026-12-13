Issue #1148 adds release-candidate routing and prompts for keeping the live branch map current through Act to the rendered integration template and its guidance.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines what each project must supply for candidate and non-candidate routing, transfers between lines, and release-step upkeep while leaving branch timing to the project's release model. `template/docs/INTEGRATION.md.jinja:22` `template/PCDA/quality-cycle/05-repository-integration.md:49` |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, a fresh Copier render failed both document assertions because both §2 lists ended at the maintenance rule. `tests/test_render_and_run.py:275` |
| C3 Change | NEEDS-HUMAN | Decide whether to retain the new regression and Markdown parser in this slice or return that expansion to Plan — the original scope excludes a new test, and the carry-forward treats retaining it as conditional. `tests/test_render_and_run.py:104` `tests/test_render_and_run.py:261` |
| C4 Verification (red→green) | PASS | Restoring the patch made both fresh-render assertions pass. The formal bundle verifier exited 77 because it found no behavioral production change to revert. `tests/test_render_and_run.py:275` `gate-logs/C4-verify.log:10` |
| C5 Causal adequacy | PASS | Both shipped documents now ask for the routing and release-step upkeep that were missing, grounded in the existing Act process. Removing routing details or weakening the upkeep obligation made the regression fail. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` `template/PCDA/quality-cycle/05-repository-integration.md:183` |
| T1 Structure | PASS | The two prompts follow the master-vs-maintenance rule in both §2 lists, §Maintenance is intact, and the two render tests share one fixture. `template/docs/INTEGRATION.md.jinja:26` `template/PCDA/quality-cycle/05-repository-integration.md:56` `template/PCDA/quality-cycle/05-repository-integration.md:181` `tests/test_render_and_run.py:202` |
| T2 Shape | PASS | Docs lint, the 76-page site and link audit, and the host workflow's checker tests and scans passed on rerun. `.github/workflows/docs-check.yml:40` `gate-logs/T2-docs.log:11` `gate-logs/host-ci-docs.log:11` |
| T3 Runtime | PASS | The frozen root and offline suites passed, including all five release-update cases. Locally the update suite skipped for absent tags, and the generated and offline suites each hit the same Bubblewrap ownership failure reproduced on the base. `gate-logs/T3-suite.log:79` `gate-logs/T3-suite.log:95` `gate-logs/T3-suite.log:3880` |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit reruns at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the regression require an actual §2 list item — prefixing either candidate bullet with `<!-- candidate note -->` still passed, while the repository's Markdown renderer put the candidate text in a top-level HTML block and split the list. `tests/test_render_and_run.py:137` `tests/test_render_and_run.py:275` `docs/publishing/tools/render_site.py:196` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Sign off on both rendered §2 lists as usable release guidance — confirm a team can identify the candidate and regular fix destinations during a soak and knows when to record each branch-map change through Act. The brief reserves the docs-only change and the quality-cycle guidance for human sign-off. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` |

I checked merged history on `main` and `release/0.60` by all five affected file paths and found no prior fix for this issue. None of the 14 closed-unmerged PRs touched those paths, and no open PRs existed when checked. All five current upstream blobs on both branches matched the local pre-fix blobs.

The reviewer sandbox reports UID 65534 for the installed Bubblewrap directory and binary. The unchanged ownership check requires UID 0, and the same failure reproduced with the pre-fix test and driver. `template/src/pdca_harness/leaves.py:673` `template/tests/test_leaf_sandbox_install.py:1299`

The candidate regression also rejected moving either candidate item under a separate “Historical examples” heading. The frozen production-path scan reports no new test file and makes no assertion about this new case in an existing file. `gate-logs/C5-prod-path.log:10`

<!-- pdca:leaf-complete -->

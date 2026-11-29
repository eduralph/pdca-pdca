Review issue #897: remove host credentials from the publisher leaf’s default environment and ground its contribution texts on a disposable no-remote clone while the driver retains publishing authority.

Source citations resolve relative to `$PDCA_TARGET` (`target/`); evidence and brief citations resolve relative to this review directory. No implementation defect was established within the brief’s stated threat grade.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The criterion explicitly limits protection to default credential reach, specifies observable process/clone behavior, and reserves deliberate credential recovery for a sandbox follow-up; `brief.md:6`, `docs/03-plan.md:519`. |
| C2 Reproduction (red pre-fix) | PASS | Stashing the three production files while retaining the regression tests produced 41 assertion failures across 42 tests, including inherited `GH_TOKEN` and real-checkout admission; `review-red.log:478`, `review-red.log:529`. |
| C3 Change | PASS | The seven affected paths match the authorized publisher, family-auth, shared-base, prompt, documentation and regression scope; unrelated guard/sandbox mechanisms remain outside this patch; `brief.md:14`, `template/src/pdca_harness/leaves.py:4777`, `template/src/pdca_harness/publish.py:752`. |
| C4 Verification (red→green) | PASS | Restoring the production stash made all 144 selected tests pass, including the 42 regression cases and real-gh authentication check, independently reproducing the frozen red→green evidence; `review-green.log:57`, `template/tests/test_leaf_workspace_admission.py:791`, `gate-logs/C4-verify.log:10`. |
| C5 Causal adequacy | PASS | Actual child-process observations establish removal of inherited credentials and remote access; the HTTP fixture first demonstrates working .netrc authentication, then observes no request under the scrub; no capability-probe symptom guard was introduced; `template/tests/test_leaf_workspace_admission.py:884`, `template/src/pdca_harness/leaves.py:4777`. |
| T1 Structure | PASS | Environment removal is opt-in at the shared spawn boundary, base selection has one helper used by both publish paths and the copy, and clone lifetime is bounded by the leaf call; `template/src/pdca_harness/leaves.py:653`, `template/src/pdca_harness/leaves.py:4790`, `template/src/pdca_harness/publish.py:752`. |
| T2 Shape | PASS | Independently reran docs lint, 70-page render/link audit, six checker tests, relative-link audit (631 links; zero broken) and ADR index audit (14 ADRs; zero problems); frozen shape and host-parity logs agree; `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:14`. |
| T3 Runtime | PASS | Independent offline suite passed 2,980 tests with two skips; local root coverage was unavailable because this Python cannot import Copier, while the frozen log explicitly shows render/update coverage and 52 passing root tests; `review-suite.log:1982`, `review-root.log:6`, `gate-logs/T3-suite.log:43`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:83`. |
| T4 Contribution | N/A | Contribution texts are absent by design at Check; their substantive audit must rerun at publish, as the deferred gate states; `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded path-based prior-art search remains sufficient for merged and closed/rejected equivalents — the independent search across all seven paths exposes only one synthetic base commit and no remotes, so current prior-art status cannot be settled from these inputs; `brief.md:33`, `review-prior-art.log:2`, `review-prior-art.log:7`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept the narrowed default-reach threat grade and assign the publisher-sandbox follow-up — HOME, parent-process and deliberate-repoint bypasses remain; the driver test exercises a real local push with a recorded PR API, leaving live host PR creation unexercised; `docs/03-plan.md:519`, `docs/03-plan.md:524`, `template/tests/test_leaf_workspace_admission.py:911`. |

Independent verification used the disposable target supplied by the harness. The production-only stash was popped successfully; the submitted patch is restored and no source fixes were made. Commands executed from `target/template/` with `PYTHONPATH=src`:

- Red: `python3 -m unittest tests.test_leaf_workspace_admission` with production changes stashed — exit 1, 41 assertion failures, no import errors.
- Green: `python3 -m unittest tests.test_leaf_workspace_admission tests.test_publish_slice tests.test_families` — exit 0, 144 tests, no skips. The declared `gh` dependency and the local HTTP/.netrc check both executed.
- Runtime: `python3 -m unittest discover -s tests` — exit 0, 2,980 tests, two skips.

Root-suite rerun (`python3 -m tests.run_root_suite`) returned 77 and explicitly reported missing importable Copier. This is a reviewer-host limitation, not a patch failure; frozen `gate-logs/T3-suite.log:43` and `gate-logs/T3-suite.log:67` show the relevant render and update cases actually passing. No instance-scoped wrapper was assumed to exist in the target checkout. The production-path scanner’s frozen output only says that no new test file was added (`gate-logs/C5-prod-path.log:10`); C5 above instead rests on reading and independently executing the expanded existing test module.

The prior-art investigation was performed by every affected file path and captured in `review-prior-art.log`. The brief records an earlier merged-history search and closed-unmerged PRs #600/#599/#598, but this artifact-only copy cannot independently refresh those results. The generic integration template enumerates no additional concrete human-only items (`template/docs/INTEGRATION.md.jinja:80`).

<!-- pdca:leaf-complete -->

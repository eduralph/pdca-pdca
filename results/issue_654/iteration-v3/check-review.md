Review issue #654: refresh a continued stack integration line onto the current base before wave 0, preserving history and falling back safely when refresh cannot be kept.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The success criterion defines ancestry, conflict fallback, re-gate and already-current cases; the intended operator outcome is testable (brief.md:10; template/tests/test_flow_continued_line_refresh.py:234). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing production reproduces D's forbidden missing-merge hold on the retained remote line, through assertions rather than an import failure (template/tests/test_flow_continued_line_refresh.py:238; review-red.log:523). |
| C3 Change | PASS | The supplied patch matches the applied target; the carry enables refresh and ordinary folds retain the default, with the shared-policy scope decision recorded under T5 (template/src/pdca_harness/flow.py:1938; template/src/pdca_harness/integrate.py:663). |
| C4 Verification (red→green) | PASS | Independent supplied-test comparison gives 54 assertion failures plus one runtime error without production changes, then all 193 tests pass with them; this does not cover the additional failing regression below (review-red.log:809; review-green.log:154; template/tests/test_flow_continued_line_refresh.py:234). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Fix full-revert detection when neighboring context changes — D currently builds without W's entire change while W is reported carried, violating the work-preservation criterion (template/src/pdca_harness/integrate.py:2032; review-repro.log:20). |
| T1 Structure | PASS | The existing fold checks the observed remote tip before refreshing, and its caller retains the integration lock through re-gating (template/src/pdca_harness/integrate.py:632; template/src/pdca_harness/flow.py:1378). |
| T2 Shape | PASS | Independently rerun docs lint, 70-page render/link audit, relative-link and ADR checks, checker tests and diff whitespace checks all pass (docs/07-crosscutting.md:819; gate-logs/host-ci-docs.log:15). |
| T3 Runtime | NEEDS-HUMAN | Complete the required live GitHub validation with working sandbox credentials — preflight returned HTTP 401, so evidence remains offline despite 3,013 driver tests passing and the frozen 52-test root suite passing (CONTRIBUTING.md:46; CONTRIBUTING.md:58; review-driver-suite.log:1975; gate-logs/T3-suite.log:83). |
| T4 Contribution | N/A | Contribution artifacts are intentionally drafted after Check; the substantive audit must rerun at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Approve the shared revert-policy widening beyond carry refresh — treating base-only and squash changes as the base's to undo also changes ordinary branch-fold protection (docs/07-crosscutting.md:761; template/src/pdca_harness/integrate.py:2140). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm merge-refresh rather than a reset/delete command, and refresh every continued line rather than only missing-merge holds — these are the planner's choices and change operator recovery behavior (brief.md:27; brief.md:52; docs/07-crosscutting.md:819). |

Source citations above are relative to `$PDCA_TARGET`; review inputs and evidence logs are relative to this report's directory. The target was readable, the patch reverse-check succeeded, and production changes were restored after both stash comparisons. No implementation files were edited by the reviewer.

**Implementation finding: a complete revert escapes detection after an adjacent edit.** At `template/src/pdca_harness/integrate.py:2032`, `_hunk_undone` generates a patch with one context line and requires that patch to apply to the merged tree. A separate base edit to that context line makes the applicability check false even when the bundle's entire change was reverted. This is distinct from the documented limitation for reverting only part of a commit.

The independent real-git regression starts with W changing line 3 and X changing line 25 in `shared.txt`, both on the continued line. Main merges W, reverts that merge completely, then edits line 2. Reissuing D with `Depends on: W` and `Stacks on: W` succeeds, reports W and X carried, and emits no dropped-refresh warning. D's base retains X but loses W. Both the old line and current main are ancestors, so ancestry checks alone do not expose the loss (`review-repro.log:18`). The same regression passes against actual pre-fix production (`review-repro-prefixed-base.log:9`), and with only refresh disabled (`review-repro-without-refresh.log:9`).

Run the saved reproducer from this review directory:

```bash
PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/review-tmp" python3 review-repro.py
PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/review-tmp" python3 review-repro.py --without-refresh
```

The first command currently fails; the second passes. The builder should add this regression and make revert recognition independent of unrelated context edits, preserving W and dropping the refresh with the required warning.

The supplied C4 logs and my rerun establish the requested primary red→green, including conflict fallback, push refusal fallback and red re-gating. The production-import scanner also passed independently. I reran the full offline driver suite: 3,013 tests passed, two skipped. Copier is unavailable in this sandbox, so I relied on the frozen root-suite log, which explicitly records 52 tests and `OK` (`gate-logs/T3-suite.log:83`), rather than claiming a local render/update-compat rerun. Instance-scoped gate wrappers are not expected in this target checkout.

The prior-art check was repeated by all six affected file paths using GitHub main history, up to 30 commits per path, and all 10 closed unmerged PRs. Eight closed PRs overlap these paths: #637–639, #648–649 and #598–600; their disposition comments identify them as carried through #657 or #615. No duplicate continued-line refresh was found. The path queries and dispositions are saved in `review-prior-art-history.json`, `review-prior-art-closed.json` and `review-prior-art-dispositions.json`. No other local checkout was inspected.

Live preflight was actually attempted with `python3 tools/live/stack_mode_live.py preflight` from the target. It exited 2: the sandbox repository API request returned `Bad credentials (HTTP 401)`. This is a host/dependency caveat, not a C4 patch defect. With valid dedicated sandbox credentials, a human should run the documented `preflight`, `setup --workdir <run-dir>`, `run --workdir <run-dir>` and `judge --workdir <run-dir>` sequence (CONTRIBUTING.md:51). Inspect the resulting report for complete passing GitHub observations; the offline fixtures use stubbed PR metadata and do not discharge that validation.

<!-- pdca:leaf-complete -->

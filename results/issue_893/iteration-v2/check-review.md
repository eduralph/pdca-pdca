Review the pre-wave refresh of a continued stack integration line onto the current base, preserving fold history and carried work when a refresh must be dropped.

Source citations are relative to `$PDCA_TARGET` (`target/`); evidence-log citations are relative to this review directory. The target matches `patch.diff` (`git apply --reverse --check` passed), with no target-state caveat.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The stale-line symptom, append-only invariant, fallback behavior, and exclusions are falsifiable; the documented carry boundary matches that scope (brief.md:3; docs/07-crosscutting.md:956). |
| C2 Reproduction (red pre-fix) | PASS | Stashing only the two production files while retaining the regression tests produced 30 assertion failures across 146 tests, including the dependent remaining unbuilt; no import errors (review-red.log:282; template/tests/test_flow_continued_line_refresh.py:259). |
| C3 Change | PASS | The change stays within carry/fold behavior, its recovery text, documentation, and affected tests; wave folds retain the default without refresh (template/src/pdca_harness/flow.py:1376; template/src/pdca_harness/integrate.py:805). |
| C4 Verification (red→green) | PASS | Restoring the production stash made all 146 focused tests pass; independent results reproduce the frozen gate's red→green evidence (review-green.log:154; gate-logs/C4-verify.log:678). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Correct recovery classification when the initial ancestry read fails — a carried branch can still bring in the base, but a red re-gate then gives ineffective PR-reopening advice; reproduced with real Git (template/src/pdca_harness/integrate.py:804; template/src/pdca_harness/integrate.py:916; template/src/pdca_harness/flow.py:1961; review-read-failure-probe.log:2). |
| T1 Structure | PASS | Attempt-local results and thread-local output buffering preserve deterministic selection inside the existing locked fold, with one push of the selected result (template/src/pdca_harness/integrate.py:361; template/src/pdca_harness/integrate.py:387; template/src/pdca_harness/integrate.py:838; template/src/pdca_harness/integrate.py:904). |
| T2 Shape | PASS | Independently reran whitespace checking, docs lint, and the 70-page site render with internal-link audit; all passed, consistent with both frozen docs gates (gate-logs/T2-docs.log:11; gate-logs/host-ci-docs.log:11). |
| T3 Runtime | PASS | Independently reran all 2,966 offline driver tests: OK, two skips; the unavailable local Copier coverage is supported by the frozen log's 52 executed root-suite tests, not claimed as independently rerun (review-suite.log:1975; gate-logs/T3-suite.log:83). |
| T4 Contribution | N/A | Contribution artifacts are intentionally drafted after Check; the deferred row explicitly owes the substantive audit to the mandatory publish-time rerun (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm current merged and closed/rejected prior art by affected path — the brief records the November 2 search and rejected rounds, but this one-commit snapshot has no remotes or historical PR evidence to establish that the result is still current (brief.md:14; review-prior-art.log:1). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Complete the prescribed human-started live GitHub validation and accept the documented revert-detection and push-before-re-gate limits — real GitHub was not exercised, so host behavior rests on real local Git with stubbed gh (CONTRIBUTING.md:41; AGENTS.md:14; docs/07-crosscutting.md:1007). |

The builder-fixable concern is a missed combination of two covered cases: a failed refresh ancestry read and a carried branch bringing the base in before a red re-gate. `behind` starts false and stays false when `_in_line` raises (integrate.py, full path above, lines 804–809). The final ancestry check subsequently succeeds and the warning correctly says the base reached the line through a carried bundle, but recording the target in `refreshed` still requires `behind` to be true. The flow consequently selects the old `open` hint. In the probe, the pushed line contains the current main tip, yet W's already-open PR is told to reopen; the hold omits the base-merge explanation and line recovery step (review-read-failure-probe.log:2–7). Preserve the distinction between an unknown initial read and a confirmed current line, establish whether the selected attempt actually added the base, and cover this combination with a regression test. Merely treating every successful final read as a new base merge would misclassify lines already current before the fold.

Reproduce from this review directory; all temporary files stay inside its provided root:

```bash
TMPDIR="$PWD/reviewer-tmp" PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=target/template/src:target/template/tests python3 - <<'PYPROBE'
from test_flow_continued_line_refresh import ContinuedLineRefresh
from pdca_harness import flow
x = ContinuedLineRefresh()
x.setUp()
try:
    old, batch, d = x._v_updated_then_g_gone()
    x.cfg.regate_between_waves = True
    patch, hit = x._fails_once(
        "_in_line", lambda _wt, rev, *a, **k: rev == "origin/main")
    x._run([d], batch, patches=[patch, (flow.gates, "run_integration",
                                      lambda *a, **k: {"overall": "fail"})])
    assert len(hit) == 1
    assert x.fx._ancestor(x.fx._tip("main"), x.fx._tip(x.line))
    print(x.err)
finally:
    x.doCleanups()
PYPROBE
```

This exercises the existing production fold and flow; only the one failed read and red gate are injected. The original regression imports production modules directly, also confirmed by AST inspection and the frozen production-path scanner (template/tests/test_flow_continued_line_refresh.py:40; gate-logs/C5-prod-path.log:10). The C5 symptom-guard smell-test finds no optional-capability probe hiding a load-time cause.

The instance-scoped gate wrappers are unavailable here. Their captured logs are readable: the production-path scanner reports its import check; both docs gates report clean lint and links; the root suite reports executed Copier render/update cases; and T4 explicitly defers to publish. Local Copier is absent, which limits this independent rerun without invalidating the captured root-suite evidence. No concrete `INTEGRATION.md` is supplied in the target; its `.jinja` template contains no additional instantiated human-only rules.

For the live check, a human must follow `CONTRIBUTING.md:49`: run the tool's preflight, then setup/run/judge in a harness-approved work directory using the sandbox credentials. Review the resulting report for complete PASS observations. This reviewer did not perform external mutations. The task's offline criterion is exercised, but that does not discharge the project's separate live-host instruction.

The production stash was popped successfully; no source or test changes were made by this review. This report is advisory and does not gate acceptance.
<!-- pdca:leaf-complete -->

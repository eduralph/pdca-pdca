Review issue #654: refresh a continued stack integration line from the current base before wave 0, preserving history and falling back safely when refresh cannot be kept.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The revised acceptance criteria distinguish current-base ancestry, preserved history, conflict/revert fallback, red re-gating and an already-current line; the later Plan response resolves the older Design paragraph's conflicting hold language (brief.md:10; brief.md:60). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing only production changes while retaining the shipped tests reproduced 17 assertion failures across 146 tests, including the stale-base dependent hold; no import errors substituted for reproduction (review-red.log:239; target/template/tests/test_flow_continued_line_refresh.py:205). |
| C3 Change | PASS | Scope remains the pre-wave carry: ordinary folds retain their default behavior, while same-batch recovery can preserve both the original line and current base ancestry; tests cover the excluded between-wave case (target/template/src/pdca_harness/flow.py:1922; target/template/tests/test_flow_continued_line_refresh.py:398). |
| C4 Verification (red→green) | PASS | After stash pop, all 146 changed tests passed; the same selection had 17 assertion failures without production changes, independently confirming the frozen C4 result (review-red.log:360; review-green.log:154; gate-logs/C4-verify.log:550). |
| C5 Causal adequacy | PASS | The stale line itself acquires the missing base ancestry; real-git assertions verify both parents, sign-off and unforced pushes, plus conflict/revert fallback and red re-gating; no optional-capability probe masks a load-time cause (target/template/tests/test_flow_continued_line_refresh.py:217; target/template/tests/test_flow_continued_line_refresh.py:285; target/template/tests/test_flow_continued_line_refresh.py:368). |
| T1 Structure | PASS | Concurrent movement is checked before refresh, and the existing lifecycle lock extends through the fold and re-gate; continued lines retain the unforced single-push path (target/template/src/pdca_harness/integrate.py:614; target/template/src/pdca_harness/integrate.py:645; target/template/src/pdca_harness/integrate.py:784; target/template/src/pdca_harness/flow.py:1371). |
| T2 Shape | PASS | Independent docs lint, 70-page render/link audit, six checker tests, 629 relative-link checks and the 14-ADR index audit passed; reverse-apply validation and git diff --check also passed, and fallback instructions match the acceptance criteria (target/docs/07-crosscutting.md:812; gate-logs/T2-docs.log:16; gate-logs/host-ci-docs.log:15). |
| T3 Runtime | PASS | Independent full driver discovery passed 2,965 tests with two skips; frozen root-suite evidence also records 51 passing render/update-compat tests, including actual compatibility cases; local copier is unavailable, so that portion rests on the captured run (review-suite.log:1975; gate-logs/T3-suite.log:70; gate-logs/T3-suite.log:81). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check; the gate explicitly deferred its substantive PR-body/tracker audit to the mandatory publish rerun (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm no equivalent or rejected work exists for flow.py, integrate.py and docs/07-crosscutting.md — the supplied target has one synthetic commit and no remotes, so the brief's affected-path merged-history and closed-PR conclusions cannot be independently settled here (brief.md:22; review-prior-art.log:1). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Approve merge-refresh over reset/document-only and refreshing every continued carry, and obtain the project's human-started GitHub sandbox validation — real Git passed locally, but actual GitHub PR lifecycle behavior was not exercised by the stubbed-host fixtures (brief.md:27; brief.md:52; target/CONTRIBUTING.md:41). |

All source citations were checked against the patched disposable `$PDCA_TARGET` in `target/`. The supplied patch passes `git apply --reverse --check`, and the production stash was restored. No concrete implementation defect was established.

The independent red/green command was `cd target/template && PYTHONPATH=src python3 -m unittest tests.test_flow_continued_line_refresh tests.test_flow_merged_prereq_on_line tests.test_stack_squash_merge`, run first with the production files stashed and then restored. The full runtime rerun used `PYTHONPATH=src python3 -m unittest discover -s tests`. The production-import scanner also passed; the new fixture drives production flow and integration functions against real local Git, rather than a copied implementation (target/template/tests/test_flow_continued_line_refresh.py:148).

For the human-started live check required by `target/CONTRIBUTING.md:46`, use the patched checkout and the sandbox token described at `target/CONTRIBUTING.md:58`:

```sh
cd "$PDCA_TARGET"
python3 tools/live/stack_mode_live.py preflight
python3 tools/live/stack_mode_live.py setup --workdir "$PWD/live-check-654"
python3 tools/live/stack_mode_live.py run --workdir "$PWD/live-check-654"
python3 tools/live/stack_mode_live.py judge --workdir "$PWD/live-check-654"
```

Require the generated report's checks to pass; an INCOMPLETE result supplies no live validation. This existing live scenario complements the independently exercised issue-specific fixture: `ContinuedLineRefresh.test_a_re_run_builds_the_dependent_on_the_line_brought_up_to_date` checks that the dependent builds with both today's base and the earlier line tip as ancestors, with no delete-line hold (target/template/tests/test_flow_continued_line_refresh.py:205). The live run remains a human task because the project's STOP exception requires human initiation (target/AGENTS.md:15).

<!-- pdca:leaf-complete -->

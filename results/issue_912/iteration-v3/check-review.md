Review #912: make squash/rebase recovery advice name every integration line that the prescribed re-run could continue, across targets and successive stops.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The union-of-advice invariant, all-or-none additions, and real-git legs make the intended recovery outcome falsifiable; brief.md:28, brief.md:94, brief.md:141. |
| C2 Reproduction (red pre-fix) | PASS | Following the printed steps on the pre-fix production tree lets D finish without its prerequisite merge; independently reproduced 12 assertion failures plus one new-API error, with the two-target ancestry failure at reviewer-red.log:397 and totals at reviewer-red.log:406. |
| C3 Change | PASS | The four changed files address the stated recovery invariant and document its operational limits; no unrelated behavior change was found, and whitespace validation passed; template/src/pdca_harness/flow.py:4024, docs/07-crosscutting.md:1046. |
| C4 Verification (red→green) | PASS | With the same tests retained, stashing production changes reproduced red and restoring them passed all 133 cases, including the required recovery legs; reviewer-red.log:408, reviewer-green.log:154, template/tests/test_stack_squash_merge.py:2102. |
| C5 Causal adequacy | PASS | Cross-target omissions and surviving stop advice must agree before edges are dropped; the kept/lost-stop regressions now discriminate both mistakes, and independent mutations were detected; template/src/pdca_harness/flow.py:2643, template/src/pdca_harness/flow.py:2651, reviewer-mutations.log:21, reviewer-mutations.log:39. |
| T1 Structure | PASS | Recovery advice has one run-owned record shared with carry, dependent holds, folds, and own-base failures, with tentative carry stops reconciled before publication; template/src/pdca_harness/flow.py:4024, template/src/pdca_harness/flow.py:4151, template/src/pdca_harness/integrate.py:1896. |
| T2 Shape | PASS | The revised guide explicitly requires deleting the union on each origin and explains uncovered re-runs; independent docs lint, 70-page render, link audit, and diff whitespace checks passed; docs/07-crosscutting.md:1042, reviewer-docs.log:1, reviewer-docs.log:4, gate-logs/host-ci-docs.log:15. |
| T3 Runtime | PASS | The independent offline suite passed 3,043 tests with two skips; frozen evidence also shows 52 root tests and the render/update coverage passing, while this interpreter's root re-run lacked Copier; reviewer-suite.log:1976, gate-logs/T3-suite.log:83, reviewer-root-suite.log:6. |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the substantive contribution audit is mandatory at publish, as the deferred gate records; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm this child's breadth and current path-based prior art — Plan leaves splitting to sign-off, and the supplied single-commit snapshot cannot independently settle merged or closed/rejected history; brief.md:192, brief.md:169. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether union/all-or-none recovery and unchecked continued lines after edge removal are acceptable, and discharge live GitHub validation — host behavior was stubbed, while the project calls for a human-started live run after stack changes; docs/07-crosscutting.md:1038, docs/07-crosscutting.md:1050, CONTRIBUTING.md:46, AGENTS.md:15. |

The disposable target was readable, contained the expected patch, and restored cleanly after the production-only stash/pop. Its synthetic base is `10b78cb` (labelled pre-fix base `665fae3b528d6ac9a03213cc0cd9658b4fcff5f2`). All source citations above refer to that target with the patch applied. No target-state staleness or independently confirmed patch defect was found.

Independent evidence:

- From `target/template`, ran `PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge` with production changes stashed, then restored: 133 cases, 12 failures and one error → 133 passing. The error is the added multi-repo test referencing the absent pre-fix `integrate.Rerun`; the other twelve are behavioral assertions, including missing merge ancestry. Leg (f), which must stay green on both trees, did not fail in the red run.
- Ran `PYTHONPATH=src python3 -m unittest discover -s tests`: 3,043 tests, two skips, exit 0. Logs are `reviewer-red.log`, `reviewer-green.log`, and `reviewer-suite.log`.
- In-memory mutations that omitted a kept stop from the shared state, or retained its unreconciled wording, each failed its corresponding new regression. The latter actually rebuilt D without P's merge (`reviewer-mutations.log:39`). Production files were not changed by these probes.
- Re-ran docs lint and `render_site.py --out ../review-site --check`, the available production-import scanner, and `git diff --check`. The import scanner is only a new-file heuristic; it has no added test module to inspect here. Production-path confidence comes from the real-git tests and mutations, not that heuristic's green status.

The instance-scoped gate wrappers are unavailable here; their absence is expected. Every configured gate has a readable frozen log. Those logs show both C4 legs, docs and host-CI link audits, root and driver suite success, the limited production-path heuristic, and the deferred publish audit. The local root-suite command exited 77 because `/usr/bin/python3` cannot import Copier; it did not reproduce render/update coverage. This is a local host caveat, not a patch failure or an unsatisfied dependency in the frozen run, whose root suite actually executed successfully.

For the human decisions: `brief.md:169` records a prior-art check by all four affected paths, including closed-unmerged PRs, but `git log --all -- <those paths>` in this supplied target returns only the synthetic base and it has no remotes. Refresh that check in the maintained repository before sign-off. The brief explicitly retains the scope decision from Plan; no new scope expansion beyond the supplied carry-forward requirements was identified.

Live host behavior remains unexercised by this review and by the supplied gates. The local fixture can exhibit the forbidden missing-merge failure, so it establishes the specified offline recovery result; it does not establish real GitHub behavior. `CONTRIBUTING.md:39` provides the live procedure, and `AGENTS.md:15` reserves starting it to a human. In the authorized sandbox, use a work directory beneath the supplied writable root and run:

```bash
mkdir -p review-live
python3 tools/live/stack_mode_live.py preflight
python3 tools/live/stack_mode_live.py setup --workdir "$PWD/review-live"
python3 tools/live/stack_mode_live.py run --workdir "$PWD/review-live"
python3 tools/live/stack_mode_live.py judge --workdir "$PWD/review-live"
```

Require complete passing observations rather than an incomplete judge result. For the specific recovery promise, compare the run's named lines with the re-run batch after all prescribed omissions/additions, delete every named line on its own origin, and confirm each completed dependent's recorded base contains its prerequisite merge. Also accept explicitly that partial additions, out-of-batch recovery, and continued lines whose prerequisite edges were removed are outside the promise (`docs/07-crosscutting.md:1046`). The supplied integration document is a generic template with its human-only enumeration still TODO (`template/docs/INTEGRATION.md.jinja:80`), so it supplies no additional concrete project-specific checks.

<!-- pdca:leaf-complete -->

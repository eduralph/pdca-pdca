Review the no-pr-hold fix: make flow report accepted work missing its target PR as exit 3, including reruns, split children, and rebuilt attempts.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The success cases distinguish lost publication from intentional no-patch/no-target/dry-run outcomes, with explicit legacy and merge-mode exceptions; brief.md:7, brief.md:18. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the tracked fix left the new regression suite runnable: 29 tests, 19 assertion failures, including the real push followed by failed PR creation; review-red.log:335, review-red.log:534. |
| C3 Change | PASS | The changed production paths address publication accounting and preserve the accepted patch for recovery; stacked publication records its identity and terminal reruns propagate holds to the exit-code collector; template/src/pdca_harness/publish.py:558, template/src/pdca_harness/flow.py:4766. |
| C4 Verification (red→green) | PASS | After restoring the fix, all 196 tests across the three affected modules passed; the frozen C4 log independently shows the same 19-failure red leg; review-green.log:328, gate-logs/C4-verify.log:890. |
| C5 Causal adequacy | PASS | Stale contribution records cannot silently stand for accepted rebuilds: target/digest checks and current-run push accounting cover the stated causes, and 11 additional malformed/off-target-record probes all held without host calls; template/src/pdca_harness/flow.py:2833, template/src/pdca_harness/flow.py:2856, review-probes.log:1. |
| T1 Structure | PASS | Hold decisions remain deterministic, share one per-run answer/note store, and reuse the target parser and existing digest comparison; template/src/pdca_harness/flow.py:2714, template/src/pdca_harness/publish.py:846, template/src/pdca_harness/merged.py:282. |
| T2 Shape | PASS | Independent docs lint, 70-page rendering/link audit, six checker tests, relative-link scan, ADR index scan, production-import scan, and diff whitespace check passed; the frozen docs/host-parity outputs agree; gate-logs/T2-docs.log:11, gate-logs/host-ci-docs.log:11. |
| T3 Runtime | PASS | Independently reran 3,058 driver tests successfully (two skips); frozen evidence also records 52 passing root tests with render/update coverage; the local root rerun lacked importable Copier and is not counted as a pass; review-driver-suite.log:2295, gate-logs/T3-suite.log:67, review-root-suite.log:6. |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check; the deferred row explicitly leaves their substantive audit to the mandatory publish rerun; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed/rejected prior art using the actual affected paths, including overlap with #864/PR #910 — the supplied one-commit target cannot establish this and the brief supplies basename-only history commands; brief.md:26, brief.md:31. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether operator recovery is fit to ship and discharge the required live stack-mode exercise — real GitHub was not exercised, so PR lifecycle behavior rests on stubbed gh despite passing real-git offline checks; CONTRIBUTING.md:41, CONTRIBUTING.md:46. |

Source citations above resolve inside `$PDCA_TARGET`; brief and log citations resolve in the review sandbox. The target was readable and current enough to execute the patch. Stash/pop restored the tracked patch, and `git apply --reverse --check ../patch.diff` succeeded afterward. No source changes were made for this review.

The independent red command was `cd target/template && PYTHONPATH=src python3 -m unittest tests.test_flow_no_pr_hold` with the tracked fix stashed and the added test retained. The green command added `tests.test_flow_dependency_scoped_bases tests.test_merge_resume_stranded_prereq` after restoration. The production-import scanner confirmed the added test imports production; inspection also confirmed that its publisher and git pushes run for real. The C5 capability-probe smell test found no added capability probe concealing an eager/load-time cause.

The root-suite rerun exited 77: this interpreter cannot import Copier, and three cases skipped. This is a reviewer-host limitation, not a patch defect. The frozen T3 log explicitly shows rendering/update tests executing and the root suite passing (gate-logs/T3-suite.log:67, gate-logs/T3-suite.log:83), followed by the passing driver suite (gate-logs/T3-suite.log:2381). No missing wrapper is treated as a finding.

For prior art, the exact-path local history investigation returned only synthetic base commit `7f89feb`; `git show-ref` exposed only `refs/heads/master`, and there are no remotes. The brief's merged/closed-work summary therefore remains unconfirmed. Recheck history and closed/rejected PR file lists for the actual paths under `template/src/pdca_harness/`, `template/tests/`, and the three changed `docs/` files before settling T5.

For the human-started live check required by CONTRIBUTING.md:46 and AGENTS.md:16, use the patched repository, the documented private sandbox/token, and a fresh work directory inside the harness-approved scratch root. Run:

```sh
python3 tools/live/stack_mode_live.py preflight
python3 tools/live/stack_mode_live.py setup --workdir /tmp/pdca-review-1j_swbmy/live-no-pr-check
python3 tools/live/stack_mode_live.py run --workdir /tmp/pdca-review-1j_swbmy/live-no-pr-check
python3 tools/live/stack_mode_live.py judge --workdir /tmp/pdca-review-1j_swbmy/live-no-pr-check
```

Inspect `report.md`/`report.json` for complete PASS observations. For this fix's recovery behavior, the independently exercised offline cases cover failed PR creation on first run/rerun, stale rebuilds, manual PR URL restoration, archived stack parents, merge-mode refusals, and Onto-branch prerequisites (template/tests/test_flow_no_pr_hold.py:289, template/tests/test_flow_no_pr_hold.py:317, template/tests/test_flow_no_pr_hold.py:589, template/tests/test_flow_no_pr_hold.py:719). Live observations and final usability acceptance remain human decisions. No reproducible implementation defect was found.

<!-- pdca:leaf-complete -->

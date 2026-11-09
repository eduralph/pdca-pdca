Review issue #861: make stack squash/rebase recovery name every integration line that following the run's combined advice could continue.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The required safety outcome and batch transformation are explicit and falsifiable with real Git histories; the advice-only boundary is explicit (brief.md:13, brief.md:22, brief.md:28). |
| C2 Reproduction (red pre-fix) | PASS | Stashing only the two production files while retaining patched tests independently produced seven assertion failures across 123 tests, including completion without the merge (reviewer-red.log:256; template/tests/test_stack_squash_merge.py:1925). |
| C3 Change | PASS | The four changed files match the planned recovery-advice scope, and the operator's responsibility and limits are documented (template/src/pdca_harness/integrate.py:1551; docs/07-crosscutting.md:835). |
| C4 Verification (red→green) | PASS | Restoring the production patch independently changed the asserted regression run from seven failures to 123 passing tests; this verifies those cases, with the additional counterexample recorded under C5 (reviewer-green.log:154; gate-logs/C4-verify.log:424). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Cover previously affected targets when later advice changes the shared rerun batch — release-side naming currently leaves main's final line unnamed, so literal compliance still completes D without P's merge (template/src/pdca_harness/flow.py:909; reviewer-probe.log:41). |
| T1 Structure | PASS | Shared batch normalization and per-run recovery state give the three reporting sites a common calculation; the remaining propagation defect is identified under C5 (template/src/pdca_harness/integrate.py:1519, template/src/pdca_harness/integrate.py:1551). |
| T2 Shape | PASS | Independent docs lint, 70-page render/link audit, six checker tests, relative-link scan and ADR-index scan passed; whitespace validation is clean (reviewer-docs.log:2; reviewer-docs-checkers.log:9; gate-logs/host-ci-docs.log:10). |
| T3 Runtime | PASS | Independent offline suite passed 2,952 tests with two skips; root rerun passed 47 tests with the tag-dependent class skipped, while frozen evidence records all 52 root tests passing (reviewer-suite.log:1975; reviewer-root-venv.log:5; gate-logs/T3-suite.log:83). |
| T4 Contribution | N/A | Contribution artifacts are intentionally absent at Check; the substantive audit must run at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | PASS | The advice-only scope is explicit, no capability-probe guard is introduced, and merged history plus closed/unmerged work was independently checked by affected path without finding a competing recovery fix (brief.md:28; reviewer-prior-art.json:2; reviewer-prior-art.json:124; reviewer-prior-art-patches.json:1). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether recovery restricted to exactly the prescribed batch and deletion of every named line is acceptable for operators — another batch or an omitted deletion can silently lose the merge after the edge is dropped (docs/07-crosscutting.md:842, docs/07-crosscutting.md:845). |

Source citations above are relative to `$PDCA_TARGET` (`target/`); evidence citations are relative to the review cwd. The disposable target is readable and its tracked diff still hashes identically to `patch.diff` after the stash/pop rerun. No production or test source was edited by this review.

**P2 — Later recovery advice changes every target's line name but updates only its own target's delete step.** At `template/src/pdca_harness/flow.py:894`, naming an additional prerequisite changes the run-wide batch. The delete step at `template/src/pdca_harness/flow.py:910` computes only the current dependent's `base`. Earlier carry advice at `template/src/pdca_harness/flow.py:2024` has already printed, and no final step names the corresponding new line on the other affected target. This violates the all-target invariant in brief.md:22 and leaves the original silent-loss failure reachable.

The independent real-Git reproduction uses the existing `ReissueCarry` fixture and production `flow._drive_and_act`. P and R target main; S and O target release. D depends on R and P; E depends on S and O. P is squash-merged with a never-counting record; O is finished with an open PR and is outside the initial batch. An older main line for `R,S,D,E,O` predates P's merge. Run `P,R,S,D,E`: P's carry message names main's line for `R,S,D,E`, and E's hold asks to name O but names only release's line for `R,S,D,E,O`. Drop P from D's brief, delete the union of every named line, and rerun `R,S,D,E,O`. The older main line remains, D reaches COMPLETE there, and its build tip does not contain P's merge. See reviewer-probe.log:23, reviewer-probe.log:26, and reviewer-probe.log:31. The decisive observed results are:

```text
OLDER MAIN LINE: pdca-integration/main-r7ee5fd40abfc
OLDER MAIN LINE REMAINS: True
D RESULT: COMPLETE
D TIP CONTAINS MERGE: False
```

Run the saved reproduction from this review cwd:

```bash
TMPDIR="$PWD/review-temp" python3 reviewer-probe.py
```

It exits 1 on the missing-merge assertion. The script supplies the same Git fixture, stubbed host and model leaves used by the brief's required tests; the missing merge is established by real Git ancestry. Ensure the union of printed deletion steps covers every affected target's line after subsequent changes to rerun membership, and add this cross-target-plus-named-ID combination as a regression. Passing the existing two-target carry case and the single-target named-ID case separately does not establish their combination (`template/tests/test_stack_squash_merge.py:1938`, `template/tests/test_stack_squash_merge.py:2003`).

All frozen gate logs were read. C4's captured output shows 123 green tests and seven red assertion failures; the independent rerun agrees. The C5 production-import heuristic has no newly added test file to examine (gate-logs/C5-prod-path.log:10); its exit status alone does not establish causal adequacy. Its underlying scanner was rerun, and direct fixture execution confirms the production path is exercised. Both T2 logs show successful docs rendering and link audits; independent checks agree. T3's log shows 52 root and 2,952 driver tests passing. The initial local root interpreter could not import Copier (reviewer-root.log:6); rerunning with the already-installed Copier interpreter exercised rendering successfully. The disposable snapshot has no release tags, so local update-compat coverage is supplied by the frozen successful root gate, rather than claimed from the skipped local class (`template/tests/test_update_compat.py:246`). This is a target/tooling caveat, not a patch defect or an undischarged dependency of the requested Git regression. T4 remains deferred to publish, not an unverified green.

The prior-art check queried merged history separately for all four affected paths, then verified the state, affected files and relevant diffs of closed/unmerged PRs #649, #648, #639, #638, #600, #599 and #598. These do not supply the missing all-target recovery update; records are in reviewer-prior-art.json and reviewer-prior-art-patches.json. The available INTEGRATION template enumerates no additional project-specific human-only decisions (`template/docs/INTEGRATION.md.jinja:80`).

<!-- pdca:leaf-complete -->

Review #912: make stack-mode squash/rebase recovery advice name every integration line that the prescribed rerun could continue across targets, omitted prerequisites, and additional named IDs.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The prescribed rerun, union of deletions, all-or-none additions, and regression cases are falsifiable and bounded; brief.md:27, brief.md:121, docs/07-crosscutting.md:1025. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing only the two production files leaves the patched tests runnable and produces five assertion failures in 125 tests; template/reviewer-red.log:154, template/reviewer-red.log:257; cases at template/tests/test_stack_squash_merge.py:2058. |
| C3 Change | PASS | The patch addresses the specified advice sites with a per-run record, staged carry, tests, and operator documentation; scope matches brief.md:121; template/src/pdca_harness/flow.py:4002, template/src/pdca_harness/integrate.py:1883. |
| C4 Verification (red→green) | PASS | Restoring production changes independently turns the five-red run into 125 passing tests, including the retained lost-message regression; template/reviewer-green.log:154, template/tests/test_stack_squash_merge.py:2199; frozen corroboration at gate-logs/C4-verify.log:164 and gate-logs/C4-verify.log:424. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Fix the asymmetric reachability forecast and add its regression — an intermediate reverse conflict suppresses the required deletion and lets D become COMPLETE without P's merge after every printed step is followed; template/src/pdca_harness/flow.py:1778, template/src/pdca_harness/flow.py:1388; reviewer-probe.log:39. |
| T1 Structure | PASS | One record reaches carry, holds, and fold stops, with copied carry-fold state committed only for surviving messages; this preserves the intended state boundary; template/src/pdca_harness/flow.py:4002, template/src/pdca_harness/flow.py:2629, template/src/pdca_harness/integrate.py:1913. |
| T2 Shape | PASS | Independent docs lint, 70-page render/link audit, six checker tests, 629 relative links, and 14 ADRs pass; diff whitespace is clean; docs/07-crosscutting.md:891; frozen gate evidence at gate-logs/T2-docs.log:11 and gate-logs/host-ci-docs.log:11. |
| T3 Runtime | PASS | Independent offline suite passes all 3035 tests with two skips; the frozen root suite separately records 52 passing render/update tests; template/reviewer-suite.log:1976, gate-logs/T3-suite.log:83. |
| T4 Contribution | N/A | Contribution artifacts are intentionally absent at Check; the substantive audit reruns at publish, as recorded by the deferred gate; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm the path-based prior-art disposition and accept the bounded advice-only recovery scope — the brief records merged and closed/rejected checks, but this target has one snapshot commit and no remotes, so overlap cannot be independently settled here; brief.md:169, docs/07-crosscutting.md:1035. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether deleting every named remote line and requiring all-or-none extra IDs is an acceptable operator recovery contract — automation establishes ancestry outcomes, not whether this workflow serves operators; docs/07-crosscutting.md:1030. |

Source paths in the table refer to the inspected patched tree at `$PDCA_TARGET`; logs and `brief.md` are review evidence. The target's tracked diff still exactly matches `patch.diff` after the production-only stash/pop. No production or test source was edited by this review.

**P2 finding: traverse intermediate conflicts symmetrically.** At `template/src/pdca_harness/flow.py:1778`, `_reaches` follows only conflicts declared by the currently visited bundle. Its reverse check at `template/src/pdca_harness/flow.py:1782` considers declarations on the added IDs alone. An intermediate reverse edge is therefore invisible. Actual base planning uses the symmetric map (`template/src/pdca_harness/waves.py:199`, `template/src/pdca_harness/waves.py:215`) in `_closure_members` (`template/src/pdca_harness/flow.py:1737`). The forecast can return false for a path that really puts the dependent on the rerun's line, contrary to brief.md:138.

The executable reviewer probe uses the shipped real-Git fixture and production `_drive_and_act`, with the same leaf/publisher and `gh` test doubles as the supplied cases:

1. Finish O and P. Seed an older integration line for `A,B,D,E,O` with O's work before P merges. Drive `A,B,D,E`; A declares `Conflicts with: B, O`, B has no dependencies, D declares `Depends on: B, P`, and E declares `Depends on: O`.
2. Squash-merge P immediately after B publishes, delete P's branch, and give P the never-counting `_onto_record`. Thus A and B were built before P's merge. E's earlier hold asks to name O; D's later hold asks to drop P.
3. `_reaches(D, [O])` returns false: it reaches B but cannot traverse the reverse B–A conflict to A–O. No message names the old rerun line for deletion. `_every_step` follows every printed step and returns `A,B,D,E,O`; the older line remains on origin (`reviewer-probe.log:34`).
4. Rerunning that exact batch produces `D RESULT: COMPLETE` on the continued line, whose recorded tip is not descended from P's squash merge (`reviewer-probe.log:17`, `reviewer-probe.log:39`). This is an ancestry failure, not a message-format assertion.

Reproduce from this review directory; the command exits 1 with the failing ancestry assertion:

```bash
TMPDIR="$PWD/target/template/reviewer-tmp" \
PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH="$PDCA_TARGET/template/src:$PDCA_TARGET/template" \
python3 reviewer-probe.py
```

Make the forecast follow symmetric conflicts at every intermediate node, or derive a conservative forecast from the same graph as base planning, and retain this case as a production-path regression. The existing direct-conflict test at `template/tests/test_stack_squash_merge.py:2173` does not cover the reverse intermediate edge.

All six frozen gate logs were readable. The C5 scanner's frozen pass merely says no new test file was added (`gate-logs/C5-prod-path.log:10`); it is not causal coverage. I reran the available production-import scanner and inspected the existing test imports and production driver calls. Docs checks and the offline driver suite were rerun directly because the instance-root wrapper paths are not part of this target. Copier is unavailable in this reviewer interpreter, so root render/update coverage is supported by the frozen log's executed tests (`gate-logs/T3-suite.log:39, gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:83`), not claimed as a local rerun. The brief names no external dependency; its explicit real-Git/stubbed-`gh` criterion was exercised. No configured project human-only list is present in this target; the available integration template contains only an unfilled placeholder.

The prior-art entry explicitly names all four affected paths, merged changes #626/#839, closed-unmerged work, and rejected parent attempts (`brief.md:169`). Local investigation returned only the synthetic pre-fix snapshot commit and no remotes; the human decision above concerns confirming that recorded disposition with full repository history, not an assertion that the check was omitted.

<!-- pdca:leaf-complete -->

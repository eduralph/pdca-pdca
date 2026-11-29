Review issue #894: prevent a continued integration line's base refresh from losing bundle-owned lines, while allowing the base to revert its own work.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable loss/refusal cases, counted ownership, recovery and explicit limits; the existing path guard explains both reported failures (`brief.md:3`, `template/src/pdca_harness/integrate.py:2058`). |
| C2 Reproduction (red pre-fix) | PASS | Stashing only the production fix leaves both test modules runnable: 54 tests produce 16 assertion failures and two expected non-UTF-8 decoding errors (`review-red.log:438`; `template/tests/test_flow_continued_line_refresh_guard.py:139`). |
| C3 Change | PASS | Changes address refresh judgment, its documentation and regressions; shared helper extraction preserves the ordinary folds' path policy, pinned by exact-message tests (`template/src/pdca_harness/integrate.py:1870`, `template/tests/test_flow_continued_line_refresh_guard.py:421`). |
| C4 Verification (red→green) | PASS | Restoring the fix makes all 54 supplied regressions pass; independently confirms the frozen C4 result, without establishing the missing counted-loss case in C5 (`review-green.log:3`, `gate-logs/C4-verify.log:467`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Repair the non-equivalent deleted-line proxy and add the reproduced case: W's blame count falls 1→0 while the refresh silently carries W, defeating the required safety invariant (`template/src/pdca_harness/integrate.py:2301`, `review-flow-probe.log:24`). |
| T1 Structure | PASS | Refresh-specific byte-preserving readers and judgment remain local to integration, with no dependency or model-controlled transition added (`template/src/pdca_harness/integrate.py:2147`, `template/src/pdca_harness/integrate.py:2231`). |
| T2 Shape | PASS | Independently reran production-import scanner, docs lint, rendered link audit, six checker tests, relative-link/ADR scanners and diff whitespace check; all clean (`review-shape.log:3`, `gate-logs/T2-docs.log:11`, `template/scripts/checks/test_exercises_production.py:67`). |
| T3 Runtime | PASS | Independent driver suite: 3,001 tests, two skips; root suite with the real Copier interpreter: 47 tests, one missing-release-history skip; frozen gate additionally records 52 root tests passing (`review-suite.log:1975`, `review-root-copier.log:5`, `gate-logs/T3-suite.log:83`). |
| T4 Contribution | N/A | Contribution artifacts are intentionally not drafted at Check; the substantive audit is deferred to publish, which must rerun it (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether the added same-text-loss waiver warrants Plan re-entry, and confirm prior work does not supersede this fix: the waiver exceeds the brief's accepted removal loss, and path-scoped history/closed-PR searches are bounded (`docs/07-crosscutting.md:1033`, `brief.md:9`; `review-prior-art.json:3`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept the permanent refusal/delete-line recovery policy and obtain the required live-host evidence: real Git was exercised, but real gh/GitHub was not, so host behavior remains supported by a stub (`docs/07-crosscutting.md:1007`, `CONTRIBUTING.md:41`). |

Source paths above resolve under `$PDCA_TARGET` (`target/`); log and probe paths are review evidence in this sandbox. The disposable target contained the prerequisite and patch, so no stale-target caveat applies. The production stash was restored; no source changes were made by this review.

**C5: reproduced silent loss despite a decreasing protected count.** The error is at `template/src/pdca_harness/integrate.py:2301`: the check blames only old lines selected as deletions by a separate diff. A repeated-text alignment can select a base-owned occurrence as deleted and match the protected occurrence against a different base occurrence. This does not establish that the protected commit's count survived on the merged tree. The existing repeated-text regression (`template/tests/test_flow_continued_line_refresh_guard.py:184`) covers one alignment, but misses this one.

The independent probe uses the existing real-Git flow fixture, with batch W, X, D. Its `dup.txt` contents are:

| Stage | Contents, with literal newline escapes |
|-------|---------------------------------------|
| Base before W | `b\nb\nb\nc\nb\na\na\n` |
| W's branch / earlier line | `b\nb\nb\nc\nb\nc\na\na\n` |
| Base after merging W, reverting W, then adding another b | `b\nb\nb\nb\nc\nb\na\na\n` |

X changes an unrelated file. D depends on W and X and stacks on W. Reissuing D keeps the refresh, builds D on the final contents above, emits no refresh warning, and prints `carried issue_W, issue_X`. Direct `git blame --line-porcelain` on both actual line tips, with the same pinned Myers settings and no text conversion/ignored revisions, counts W's lines **1 before, 0 after**. Even the total number of `c` lines decreases from two to one. This violates the brief's count rule, rather than merely showing that identical text makes semantic intent hard to infer (`review-flow-probe.log:24`).

Run the saved reproducer from this sandbox; it exits 1 on the patched production code:

```bash
TMPDIR="$PWD/review-tmp" PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH="$PDCA_TARGET/template/src:$PDCA_TARGET/template/tests" \
  python3 review-flow-probe.py
```

Compare protected counts on both trees, or use a demonstrably equivalent multiset judgment; retain this case as a regression. This is an implementation concern the builder can resolve under the current brief. No capability-probe/load-time symptom guard was added, so that separate C5 trigger does not fire.

**Evidence boundaries.** Every supplied gate log was opened. The production-import scanner was rerun from the target's reference implementation; the instance-scoped wrappers are not required in this checkout. The frozen T2 and host-CI logs show lint and rendered-link success; the additional target CI checkers were also run independently. The default Python cannot import Copier; its root run correctly reported unverifiable. Rerunning with the actual Copier venv interpreter exercised rendering successfully. The disposable copy has no release tags, so update compatibility could not be repeated locally; the frozen root-suite output explicitly shows those tests executing and passing (`gate-logs/T3-suite.log:70`). This is a review-host/history limitation, not a patch defect or a missing gate log.

**Prior art and scope decision.** Read-only GitHub searches covered default-branch commits by `template/src/pdca_harness/integrate.py`, `docs/07-crosscutting.md` and the existing refresh-test path, plus closed PR searches using those paths/test names. Closed searches include merged and unmerged/rejected work; results and query strings are saved in `review-prior-art.json`. [PR #666](https://github.com/eduralph/pdca-harness/pull/666) and [PR #707](https://github.com/eduralph/pdca-harness/pull/707) are confirmed merged predecessors implementing the path-level protections; no matching closed refresh-test PR was returned. Bounded history and PR-text searches cannot prove absence of unmentioned or rejected equivalents, so the remaining semantic prior-art decision is explicit in T5. Separately, the new exception at `docs/07-crosscutting.md:1033` admits repeated-text loss beyond the brief's explicitly accepted reverted-removal case. A widened safety exception needs human scope approval; it does not cure the independently reproduced C5 defect.

**Fitness decision.** Local flow execution verifies the tested refusal/recovery messages, including repeated refusal and preservation of bundle work. It does not validate live GitHub responses or whether deleting the line is an acceptable operational recovery for this project. `CONTRIBUTING.md:46` requests a live check after stack-mode changes; none is supplied in this round's frozen logs. For the live check, from the target use `python3 tools/live/stack_mode_live.py preflight`, then the documented `setup`, `run` and `judge` commands with a work directory inside the harness root (`CONTRIBUTING.md:49`). Inspect the resulting report and resolve incomplete/failed observations before treating live-host behavior as established. This review did not authorize or perform remote mutations.

<!-- pdca:leaf-complete -->

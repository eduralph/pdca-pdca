# Result — issue 1059 / leaves-safety-modules

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `template/src/pdca_harness/leaves.py` is 11,797 lines on `origin/main`
  (`3192c44`); the issue measured 8,057, and #505 measured ~3.3k on 2026-10-22. Most of the
  growth is safety and confinement code in the same module as the prompts and beat entry
  points, so a credential deny and a prompt edit land in one file. A security-relevant
  change can't be reviewed or tested as a unit, the open `area:leaves` fixes conflict with
  each other, and every `copier update` rewrites one 12k-line file. Measured clusters on
  `origin/main` (see `split-proposal.md` for the per-child cuts):
  - publisher copy and env scrubbing: `leaves.py:11125-11621`, ~500 lines;
  - review/advisory/plan-advisory leaf confinement: `leaves.py:8066-9435`, ~1,370 lines;
  - Do input hold/copy-in/bundle audit: `leaves.py:3379-4518`;
  - git-link safety: `leaves.py:4519-5527`. These two Do-side blocks total ~2,150 lines.
- Success criterion: each child's own criterion (`split-proposal.md`). The parent is
  done when its three children are: each named cluster lives in its own module, with
  `leaves` importing it and never the reverse, and both suites pass. Existing tests change
  only where a `mock.patch` target follows a moved symbol.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: move the publisher-copy, leaf-confinement and Do-input-safety clusters out of
  `leaves.py` into their own modules, with no behaviour change (per child) / out of scope:
  the invocation core, builder launch, sibling put-back, prompts (#711/#716), `flow.py`, any
  behaviour or message change, and any fix to the open `area:leaves` bugs.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — N/A — close disposition (no patch to verify)
- C3 Change: none — patch.diff
- C4 Verification (red→green): none — N/A — close disposition (no patch to verify)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — N/A — close disposition (no patch to verify)
- T2 Shape: none — N/A — close disposition (no patch to verify)
- T3 Runtime: none — N/A — close disposition (no patch to verify)
- T4 Contribution: none — N/A — close disposition (no patch to verify)
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — SKIPPED (close disposition)

The reviewer leaf was skipped: this bundle's Plan concluded a close / no-fix disposition (split), so there is no patch to review.

- NEEDS-HUMAN — Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)

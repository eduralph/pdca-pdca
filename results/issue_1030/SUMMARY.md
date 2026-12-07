# Result — issue 1030 / builder-sandbox-claude-seeded-policy

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The claude Do builder runs with cwd = `cfg.root`, `--permission-mode acceptEdits` and unrestricted `Bash` (`template/pdca.toml.jinja:505`; `template/src/pdca_harness/leaves.py:4106-4120` on `main` @ `0304352`). Nothing confines its writes, so it can rewrite any bundle under `results/`. Seven Do rounds (iteration-v1…v7) built the confinement. The confinement core has been stable since about v2, but each round's shared-git-store hardening opened a new hole the next round found. The patch reached ~398 KB (production ~146 KB), past the 150 KB size ruling.
- Success criterion: This parent ships no patch. It is done when `pdca split 1030 --accept` has filed and materialised children A, B and C, each with its own success criterion, test file and PR, and the parent is marked split.
- Repo + branch target: eduralph/pdca-harness @ main (main only; no backport. #1029 is merged on `main` as `0304352`, PR #1039, so no stacked integration base is needed. #920's PR #1051 is still OPEN.)
- Scope (one logical fix) / out of scope: split only. The children's scope is above and in `split-proposal.md`. / out of scope: codex/gemini builders (#1031/#1032); #950's installer and probe internals; the reviewer sandbox (#855); `gates.py` (#909); T3's pre-existing publisher PATH red; a new ADR.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix (split)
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
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)

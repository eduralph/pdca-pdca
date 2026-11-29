# Result — issue 654 / stack-refresh-continued-line-onto-current-base

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: When a re-issued stack-mode run's pre-wave carry (`flow._carry_finished`, `template/src/pdca_harness/flow.py:1797`) continues the integration line an earlier run left on origin (#646), the line keeps the base it was cut from (`docs/07-crosscutting.md:949-951`: "the line does not follow the base"). After a gap, dependents build on an old `main`. Since #655 a dependent whose prerequisite merged into the base after the line was cut is held (`flow.py:933-942`), and the only way out is to delete the line on origin by hand (`docs/07-crosscutting.md:955-958`), which throws away the line's fold history.
- Success criterion: Both children COMPLETE and merged, in order: child-1 (the carry merges the current base into a continued line before wave 0, append-only, with a fallback to today's behaviour and one warning when the merge cannot be kept; the #655 hold text and docs updated) and child-2 (the refresh's work-preservation guard judges per line, attributed by `git blame` to the bundles' own commits, refusing more often rather than ever losing a bundle's line silently). Each child's own criterion is binding for its bundle; this parent has no test of its own.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: See `split-proposal.md`. Decisions fixed here, for both children: (1) option A — refresh by an append-only merge of `<base_remote>/<base>` into the line; not a rebase, not a delete command. (2) The refresh runs whenever the carry continues a line found on origin, not only when a #655 hold would fire. (3) The guard refuses more often: a base merge that removes a line a bundle put on the line is dropped with a warning, even when the base edited that line on purpose; a false alarm costs one look, a silent loss costs a feature the operator believes shipped. (4) Option B (a `pdca` command that deletes a stale line) is NOT built here: file it as a follow-up issue at publish. / out of scope: refreshing a line between waves; merge mode (no line); the first fold of a run the carry did not use (it starts fresh, `integrate.py:602-603`); how lines are named or keyed (#591); the `line` carry hint for a foreign commit on the line (`flow.py:1454-1455`, `flow.py:1897-1905`), which no base merge can clear; a retry of a refused push; rename detection.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix (split at Plan — `split-proposal.md`; the driver marks this parent `split` at `--accept`)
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
- [x] T5 Judgment — Confirm no equivalent or rejected work exists for flow.py, integrate.py and docs/07-crosscutting.md — the supplied target has one synthetic commit and no remotes, so the brief's affected-path merged-history and closed-PR conclusions cannot be independently settled here (brief.md:22; review-prior-art.log:1).
- [x] **`_refresh_cost` adds a drop reason the brief doesn't allow, and it blocks the main case.** The criterion (`brief.md:10`) allows a drop only when the base doesn't merge cleanly onto the line, or would undo bundle work. `integrate.py:715-721` also drops it when the base merges cleanly but conflicts with any finished bundle's branch. Failing case: batch W, Q, D, where D needs W and merged P and has no edge to Q, and main changes `q.txt` so that only Q conflicts. D is held by #655 and the line stays stale.
- [x] **A second existing test encodes "carry does not take in the base", and the brief does not list it.** `template/tests/test_flow_merged_prereq_on_line.py:291-311` (`test_a_carried_prerequisite_whose_head_is_on_the_line_counts`) builds an earlier-run line, then merges P into `main`, then re-runs, so the continued line is behind the base. It asserts `self.assertEqual(tip, old)` (:308) and `self.assertFalse(self.fx._ancestor(self.merge_oid["P"], tip))` (:310). The brief's recommended "refresh whenever continued" adds a base merge, which breaks both assertions. The brief's Test-file line only names `:315-330`. Do will have to rewrite a second #655/#646 regression test that the brief never mentions, and Check has no stated basis for accepting that rewrite. List it, and state the new expected tip (base merge on top of `old`, `old` still an ancestor).
- [x] **The `_held` helper used by four other tests asserts the text the brief plans to remove.** `test_flow_merged_prereq_on_line.py:193-195` requires every hold line to contain `f"delete {self.line} on origin, then re-run"`. Four tests use it: (1) :232, (2) :240 and both (5) cases at :269 and :277. Scope says the #655 message (flow.py:850-853) must "no longer send the operator to delete the line". Holds (1), (2) and (5) are in-run holds, and mid-run refresh is out of scope, so they still fire. Whatever text they get, the shared helper has to change, and with it every test that uses the helper. The brief should say what the in-run hold now tells the operator (presumably "re-run; the carry will refresh the line"), so that the new text can be checked, and it should list the helper in the test churn.
- [x] **The `line` carry hint (flow.py:1320) is the wrong target. It is a second change dressed as part of this one.** That hint is used only for a foreign commit on origin's line: `bad = integrate.foreign_commit(...)` at flow.py:1518-1525, reason "origin's {line} holds {sha}, which neither {base_ref} nor a clean finished prerequisite's PR accounts for". A base refresh cannot clear an unaccounted non-merge commit. The carry puts nothing on that line (`if bad:` sets every id held before any fold), and `foreign_commit` ignores merges (integrate.py:280-285), so the refresh merge neither causes nor cures that case. Deleting the line is still the only way out there. The same applies to docs :806-808, which the brief's ":809" pointer sits next to. Brief Scope: "update … the carry `line` hint (flow.py:1320) so they no longer send the operator to delete the line when the refresh would have fixed it". Drop this from scope, or show a case where the refresh fixes a foreign-commit hold.
- [x] **A refresh conflict now holds work that builds today. The brief presents this as a safety check, not a behaviour regression.** Today a continued line that is behind the base still carries clean finished ids and seeds `integ`/`folded_tips` (flow.py:1559-1565), and dependents build on the stale base. Success criterion: "When the base does not merge cleanly onto the line … the line is left exactly as found … and the dependents are held". This applies to every continued line, including dependents with no #655 problem at all, such as E in :291-311. A conflict is plausible in the target scenario: the line holds P's PR head, P was squash-merged, and later `main` edits touch the same lines. The issue asked for a fix to a stale base, not a new reason to stop dependents. The brief should either restrict the hold to dependents the #655 check would hold anyway and let the others continue on the unrefreshed line as today, or state the regression and add a red→green case for "conflict ⇒ previously-buildable dependent now held". This ties to the brief's open question, but the open question does not mention the extra holds.
- [x] **Where the refresh sits relative to the carry's fold is unspecified, and the obvious placement trips the fold's own guard.** The carry passes `folded_this_run={tgt: tip}` (flow.py:1535), with the tip read by `carry_view` at :1503. The fold "continues origin's line from the tip checked here (no force; refused if it moved)" (flow.py:1439). A refresh pushed before `_fold_lines` moves that tip, and the carry's own fold then refuses. The `foreign_commit` judgement (:1518) is also made against the pre-refresh tip. The brief says only "inside the same lock / fold / re-gate scope". It also leaves open whether the refresh happens when `clean` is empty (no fold, so no lock is held and nothing is seeded) and what the stub/dry-run path (:1492-1496) prints. Do needs a decision here, not a cited peer: `_take_in_base` runs inside `fold` for a single gone branch, not as a pre-step. State whether the refresh is a step inside `integrate.fold` (as `_take_in_base` is) or a new pre-step, and how it updates the `folded_this_run` tip.
- [x] **Re-gate coverage is promised in Scope but not checked.** The issue specifies the refresh "with the existing fold, lock and re-gate". Scope repeats "re-gate", but neither the success criterion nor the falsifiability line checks that a refreshed line is re-gated, or that a red re-gate after the refresh holds the dependents (as flow.py:1556-1558 does for the carry). If the refresh lands outside `_fold_lines`, it escapes the re-gate with no failing test. Add one assertion, or state explicitly that this is out of scope.
- [x] **The owner's comment is read more narrowly than written.** notes.json, eduralph: "asks for the first option here: a built-in way to restart a stale line from the current base, or a `pdca` command that deletes it". "Restart … from the current base" could just as well mean a fresh line, which is what deleting it gives. The brief chooses a merge-refresh, which keeps an old-base history under a new merge. It also defers alternative B even though the owner named it as acceptable. That is a defensible choice, but the brief's Motivation ("The owner's comment … asks for the first option") presents it as already decided. Flag it for the sign-off adjudicator. It is the brief's own "Open questions" item plus the choice between A and B.
- [x] **I could not verify the conflict ids `626` and `464`.** With no Bash, no `dependency-state.json` and no `sources/`, I could not confirm they exist or are open. The code anchors the ordering note cites do resolve (flow.py:1283-1424 and :2888).
- [x] T5 Judgment — Confirm the affected-path prior-art search still covers merged and closed/rejected work — the brief records those searches, but this target contains one synthetic base commit and no remote/history evidence with which to independently settle duplication (brief.md:22; template/src/pdca_harness/integrate.py:1694).
- [x] `brief.md:52` says the refresh "adds no new holds", and `brief.md:10` says a dependent that builds today still builds. Both hold only for a refresh that fails. A refresh that succeeds can cause holds that do not happen today:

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
- By / date: Eduard Ralph / 2026-11-02

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)

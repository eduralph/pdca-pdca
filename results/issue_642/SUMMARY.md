# Result — issue 642 / deferred-items-rechecked-and-grouped

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: decomposed instead of built as one cycle: the slice was judged to be more
  than one shippable outcome. The seams are set out in `split-proposal.md`; the
  original defect and scope are in `iteration-v4/brief.md`.
- Success criterion: the slice is decomposed, not built here — the child bundles
  issue_1252, issue_1253 each carry their own brief, and together they cover
  the goal of `iteration-v4/brief.md`. No patch lands in this bundle; each child is verified
  by its own cycle.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: decomposition only: no patch, test or gate run belongs to this bundle. / out
  of scope: building any part of the original slice here — the child bundles
  carry that work.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: split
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
- [x] T5 Judgment — Confirm prior art by affected path before sign-off. Plan records merged and closed-unmerged work for the assembly and ledger code, while the one-commit review checkout leaves that search and coverage of the driver, docs, and tests unverified (`brief.md:44`).
- [x] **(d) asks for something impossible when the first wording is under eight words.** Brief (d): "`act._norm(grouped row)` must equal `act._norm` of its first wording, whatever the count", and "the count (`raised N×`) and the other wordings follow". `act._norm` keeps the first eight words (`template/src/pdca_harness/act.py:871-873`). A reviewer row is `f"{label} — {basis}"`, or **just `label`** when the Basis cell is empty (`assemble.py:1009-1010`). So `T5 Judgment` (2 words) or `T5 Judgment — a` (4 words) gets `(raised 2×) …` inside its first eight words, and the two `_norm` values differ. The brief's own repro uses exactly that shape (`"T5 Judgment — a"`). The brief has to choose what happens to a short first wording: no grouping for it, padding or a separator Act strips (which changes `act`, outside the stated scope), or dropping the "whatever the count" leg for this case. Without a choice, Do will invent one, or Check will reject a correct grouping.
- [x] **Where an entry came from is not in the ledger, and the label rule merges sources the scope keeps apart.** The ledger holds plain strings (`autoiterate.py:287-293`). A canonical-label row with the same text shape comes from the main reviewer's verdict table, from **an advisory leaf's verdict table** (advisory texts go through the same extractor, `assemble.py:585-588` → `:980-1010`), or from a "## Concerns" table whose cell happens to be the exact label (the extractor keeps that label as written, `assemble.py:991-994`; the #294 note at `:123-124` says such a table "can carry the exact same label"). The Scope says advisory free-form bullets "keep exact-text dedup", but it never mentions advisory **table** rows, and under (d) they would join the main reviewer's T5/C5 group under one checkbox. One tick then retires every entry in the group (e), including a question from a different reviewer. The Cases block lists only "Ledger entry's label" and "This round's row" (kind), not where the row came from. The brief should say whether an advisory leaf's canonical-label row groups with the main reviewer's or stays separate. If it stays separate, the brief must also say how to tell them apart once the row is in the ledger, given "introduce no row ids or new record format". Related: `retire_cleared` gets this round's rows as text only (`driver.py:375`, `fresh=[item.text …]`), so the IMPL/STANDING/no_verdict exclusion in Cases, which needs each row's kind, cannot be repeated there from what it receives today. The "one and the same reading" invariant needs that information, and the brief does not say where it comes from.
- [x] **(a) does not say what happens when two gate rows have the same `check`.** Brief (a): hidden "when this round's `check-gates.json` has a row with that exact `check` whose `result` is `pass`"; shown when "that row is missing, or is anything else". `check` is built as `f"{tier} {label or id}"` (`gates.py:753-754`, `:841`), and nothing in `config.py` requires it to be unique. A `[gates]` check and a `host_ci` check, or two checks that share a tier and label, give two rows with the same `check`. If one passes and the other fails or is flaky, "a row … is pass" hides the entry, while "that row … is anything else" shows it. The fail-closed rule only applies to cells no case covers, and (a) reads as covering this one both ways. Add: "every row with that `check` is a clean pass, else shown".
- [x] **Which rule wins when an entry matches both the gate-row form and the label rule.** A gate row's `check` can open with a canonical label: a stub row is `f"{label} (stub)"` (`gates.py:2076`), and an instance gate with tier `C4` and label `Verification (red→green)` gives exactly `C4 Verification (red→green)`. `autoiterate._split_label` treats a space as a separator (`autoiterate.py:121`, `_SEPARATORS = " —–:-"`), so `C4 Verification (red→green) FLAKY — …` "opens with" a canonical label. The Cases block applies "*Gate row this round*" and "*Ledger entry's label* → grouped" separately. It does not say whether such an entry is grouped, hidden on a clean pass, or both (hiding one member of a group changes the group's count and its first wording). This is a small cell, but neither rule is marked as taking priority. "Gate-row forms are never grouped" would close it.
- [x] **Criterion (d) cannot be met for short wordings, and the brief's own repro uses one.** (d) says "`act._norm(grouped row)` must equal `act._norm` of its first wording, whatever the count". `act._norm` (`act.py:871-873`) keeps the first **eight** whitespace-separated words. A first wording shorter than eight words, such as the Repro's `"T5 Judgment — c"` (4 words) or `"T5 Judgment — a"`, puts the appended `raised N×` and the other wordings inside those eight words. So the norms differ. Joining the suffix without whitespace changes the last word instead, so that does not help either. The row must be "one physical line" (d), so no layout satisfies this. Do will either fail the criterion or weaken it on its own. The planner should restate it, e.g. "equal when the first wording has ≥ 8 words; otherwise Act's key is <defined behaviour>". Another option is to move the count and the other wordings to a form `act._candidates` (`act.py:860-869`) does not read.
- [x] **There is a hidden third module: `driver.py`, the tick-to-ledger path.** The Ordering note says "in the same two modules", and it says no file is shared with other bundles. But `retire_cleared` gets the fresh rows only as bare text from `driver._retire_cleared_deferrals`: `fresh = [item.text for item in assemble.collect_needs_human(d, cfg)]` (`driver.py:375-376`). Cases (d) and (e) make grouping depend on each fresh row's kind: HUMAN and deferrable rows join; IMPL, STANDING and `no_verdict` rows never do. The kind is dropped at `driver.py:375`. Hiding (a) depends on `check-gates.json`, which `retire_cleared` (`autoiterate.py:351-420`) does not read today. Two fixes are possible. One changes the driver call. The other makes `retire_cleared` re-derive the items and gates itself, a second reading that the brief's Invariant ("one and the same reading of the ledger", the #335 lesson) forbids unless it is shared code. The brief should name the call site in the Scope and the Ordering note, and check the "no file shared" claim against the batch for `driver.py`.
- [x] **Grouping by 5/5/1 label merges questions that differ, and one tick then retires all of them.** The reviewer writes one verdict row per cell per round, so "same label" means "same cell across rounds", not "same question". A C1 Spec concern about X in round 1 and a different C1 concern about Y in round 3 become one row, and per (e) one tick retires both. The brief turned down grouping by `path:line` because it "merged unrelated findings" (Scope). Label grouping is a strictly coarser key, so it has the same fault to a greater degree. All wordings stay visible, which reduces the risk. It is still a policy change to "nothing a human has not cleared disappears": the human ticks one row and clears N questions. Supersedes (2) mentions it but frames it only as rewriting a code comment. It should be stated as an explicit sign-off ruling: "a tick on a grouped row is consent for every wording in it".
- [x] **The issue's own fault-3 example may stay unfixed.** The thread cites "issue_776: §6 items 8, 10 and 11 are all 'one-file scope vs. architecture-doc update'". The brief's grouping covers only rows that open with a canonical 5/5/1 label. Free-form advisory bullets are explicitly out of scope ("keep exact-text dedup"). If those 776 rows came from advisory bullets or a review's free-form bullets, this bundle does not fix the case the issue named. The brief should say which kind of row items 8, 10 and 11 were, or state plainly that this example is left open.
- [x] **The test-file list misses a direct consumer of the changed parser.** Case *Dependency declared* says `dependency_halt.declared_dependencies` reads `_declared_external_deps` (`dependency_halt.py:76-96`). But the Test file field requires only `test_autoiterate.py` and `test_external_dependency_section6.py` to stay green. `template/tests/test_builder_dependency_halt.py` exercises that parser directly (`:39`, `:261-269`), and `test_evidence_provenance.py:498` uses the marker too. Both should be listed, so a regression in the halt path is part of the criterion and not left to a general run.
- [x] **The evidence cite for fault 2 differs from the thread.** The brief cites `iteration-v3/build-notes.md:217-218`. The tracker says "`iteration-v2/build-notes.md:243` says 'No NEEDS-HUMAN external dependency.'". I cannot check either from the target, because it is a wyrd bundle. The Repro is self-contained, so this does not block. The planner should still reconcile it or cite both, so Check is not sent to a line that does not show the fault.
- [x] T5 Judgment — Confirm the merged and closed/rejected prior art by affected path and decide whether any earlier disposition constrains this fix. The brief records a path-based Plan search for the core implementation, while the review copy has one synthetic commit and no remote to verify the history.
- [x] T5 Judgment — Confirm merged and closed or rejected work by affected path before accepting #642 as new work. The brief records Plan's path search, and the independent path log exposed only the synthetic base commit with no closed-PR corpus in the bundle (`docs/05-check.md:1215`).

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
- By / date: Eduard Ralph / 2026-12-22

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
- #712 must also cover free-form advisory bullets that repeat a question (issue_776 §6 item 11), not only rows sharing a 5/5/1 label.

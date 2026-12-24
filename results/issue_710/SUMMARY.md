# Result — issue 710 / signoff-session-cannot-grant-an-outcome

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Two guarantees rest on prose. (The issue's third, the claude builder's confinement, was delivered by #977 and its children #1029–#1032; see docs 04 "Where the claude builder runs". Nothing is left to do for it.)
  1. **The sign-off session can write §9 and skip C6.** `state.state` reads COMPLETE straight from §9's text (`template/src/pdca_harness/state.py:546-554`). `signoff.record` is meant to be §9's only writer, but the session has `Edit`, `Write` and `Bash` on the bundle, and after it ends nothing checks §9. `flow._apply_decision` returns at once when there is no decision file (`flow.py:187-190`). Reproduced at Plan: a session that writes only `- Outcome: accepted`, with a §6 row still open, leaves the bundle COMPLETE, and the flow then publishes it (`flow.py:937-941`).
  2. **Nothing checks that the reviewer's vendor differs from the builder's.** "MUST differ from builder" is only help text (`copier.yml:191`); `pdca doctor` has no such row.
- Success criterion: In the test files named below:
  - (a) A command-mode sign-off session (faked at `leaves._invoke`) that writes a valid outcome into §9, with an open §6 row and no `signoff-decision`, leaves `state.state` at AWAITING_SIGNOFF; the flow does not publish; stderr names the bundle and says the outcome was not the driver's. This holds for the single-issue session (`flow._signoff_and_apply`), for every bundle of a batch session (`flow.py:4312`), and when the session ends by raising, `KeyboardInterrupt` included. When the driver's own write to put §9 back is made to fail, and so is moving SUMMARY.md aside, the bundle is still neither published nor folded in that run, the run does not report success, and stderr names the file to repair.
  - (b) If the same session also left a valid `signoff-decision`, that decision is applied exactly as it would have been without the forged §9: refused by C6 while a §6 row is open, recorded by `signoff.record` when none is.
  - (c) The §6 ticks and row notes, and the §10 lines, that the session wrote are kept.
  - (d) `pdca doctor` prints a "reviewer vendor" row. With a command-mode reviewer and builder of the same family it is a REQUIRED failure and doctor exits 1. With `[leaves.reviewer] same_family_reason = "<text>"` it is a WARN that quotes the reason and exit 0. With different families it is OK, whether or not a reason is set. When the vendor cannot be told (see **Cases**) it is a WARN, not required, and exit 0.
  - (e) After a Check whose reviewer ran on the same family as the builder that actually ran, §6 has one open row saying the review was not independent, quoting `same_family_reason` when there is one. With different families there is no such row. When the vendor cannot be told, the row says that instead. The row does not stop auto-iterate: a round with an IMPL finding and this row still rebuilds, and the row is not written to `deferred-findings.json`.
  - (f) `docs/design/adr/` holds the new ADR described under **Scope**, with `status: Proposed` and its index row, and `python3 -I .github/docs-check/adr_index.py` and `docs_links.py` pass. ADR-0004's file is unchanged.

  (a), (b)'s C6 half, (d) and (e) fail on the unpatched tree; (c) guards the fix. (f) is documentation: the C4 gate cannot turn it red, so Check runs the two scripts and reads the text.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: (1) What the driver believes from SUMMARY.md once a sign-off session has ended. (2) The doctor row, the config key that records an exemption (with its line in `pdca.toml.jinja` and docs 09), and the §6 row for a same-family review. A same-family reviewer is a configuration the template allows today (`pdca.toml.jinja:617-619`, "the documented FALLBACK", and the claude-reviewer branch below it), and doctor will now fail on it until a reason is recorded. That is intended (architecture Q3), so both comments must say it, and docs 10 ("The procedure") must tell an upgrading instance to set `same_family_reason` or change the reviewer. Plus docs 05 (sign-off) and the living architecture pages that call these gaps open: `docs/design/architecture/08-crosscutting-concepts.md` §8.5 and §8.10, `10-quality-risks-glossary.md` Q1, Q3 and R1.
  (3) **A new ADR**, `docs/design/adr/0025-<short-title>.md` (take the next free number if 0025 is gone), written from `docs/design/templates/adr.md`, with a row in `docs/design/adr/README.md`. What it records:
    - *Context:* ADR-0004 makes `signoff.record` the one writer of §9, but the sign-off session holds `Edit`, `Write` and `Bash` on the bundle, and must, to tick §6 and leave its decision. ADR-0004's "Known gap" and proposal 0001 (improvement 3) expected a hook on `Edit`/`Write` to close this.
    - *Decision:* we will not rely on blocking the session's writes. An outcome that a sign-off session leaves in §9 is never believed; only one recorded by `signoff.record`, after C6, changes a bundle's state. If the driver cannot show §9 is as it was before the session, the bundle is not COMPLETE.
    - *Rejected:* the hook or deny rules. They do not bind the session's Bash or a non-claude session, and blocking `SUMMARY.md` or `signoff-decision` would stop sign-off itself.
    - *Consequences:* a `pdca signoff` from another shell during a session must be repeated; a driver killed mid-session, a bundle directory the driver can neither write nor move a file in (a LATER run would read the outcome from disk), and who really approved a tick or a decision, stay open (#854).
    - *Relation:* it adds to ADR-0004 and does NOT supersede it, so no `supersedes:` field, and ADR-0004's file and index status stay as they are. `status: Proposed`: only the maintainer changes it to `Accepted` (`docs/design/adr/README.md`, step 6), never Do or the publisher.
    - Architecture §8.10 and §10 Q1 cite the new ADR where they stop calling the gap open.

  Out of scope: blocking the session's edits of `SUMMARY.md` or `signoff-decision` — its contract is to tick §6 and write that file (`leaves.py:7781-7796`), and an edit rule does not bind its Bash; whether the human really approved a tick or a decision the session wrote; a bundle the session was not opened for, a driver killed outright (SIGKILL) before it can look, and provenance of evidence files in general (all #854); confining interactive leaves (#551); plan-advisory vendors; the advisory pool's own selection and note (#200, #605).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 2 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #710’s fix to keep sign-off sessions from granting outcomes through SUMMARY.md §9 and surface same-vendor Check reviews.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the affected-path prior-art search still covers this revision. Plan recorded merged and closed-unmerged work for signoff.py, flow.py and doctor.py, but the supplied target has one synthetic commit and no tracker history to corroborate or extend that search (`brief.md:57`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, four focused tests ran and failed. Session-written outcomes survived, including after an exception, and both the doctor failure and Check’s §6 warning were absent (`template/tests/test_signoff_session_outcome.py:265`, `template/tests/test_reviewer_vendor_note.py:144`, `template/tests/test_doctor.py:1593`). |
| C3 Change | PASS | Both sign-off entry points put §9 back before applying the session decision, and the same-vendor exemption has a rendered template entry, matching the two remaining requirements for #710 (`template/src/pdca_harness/flow.py:850`, `template/src/pdca_harness/flow.py:4430`, `template/pdca.toml.jinja:706`). |
| C4 Verification (red→green) | PASS | The four focused scenarios failed on the stashed base, and all 165 tests in the three brief-named modules passed after the patch was restored. The frozen gate also shows the green runs and the red assertions for both reported defects (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:227`, `gate-logs/C4-verify.log:1548`, `gate-logs/C4-verify.log:4014`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve valid sign-off when both sections contain closed fences. In a local session, an ordinary fenced example in §6 and a fenced copy of §§7–10 in §10 each allowed acceptance alone. Together they caused quarantine, dropped the valid decision and returned the bundle to CHECKED with every §6 row ticked (`template/src/pdca_harness/signoff.py:177`, `template/src/pdca_harness/flow.py:222`). Both added test modules passed the production-import scanner (`gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The reviewer evidence is Check-owned and archived with its attempt. The exemption is in the shipped template, and ADR-0025 is indexed as Proposed. ADR-0004’s working-tree and base blobs match (`template/src/pdca_harness/state.py:172`, `template/src/pdca_harness/state.py:292`, `template/pdca.toml.jinja:710`, `docs/design/adr/README.md:81`). |
| T2 Shape | PASS | The ADR index and tracked-link checks passed locally, along with docs lint, the docs checker tests and the render and link audit for 81 pages. Both frozen docs logs also show clean lint and rendering (`.github/workflows/docs-check.yml:36`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The frozen run passed 62 root tests, including render and update compatibility, and 4,275 driver tests with five skips. My supplementary rerun passed the related checks, with 318 tests reported and one skip, plus four workflow tests (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3894`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit to its required publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep the independence warning when Check resumes before its first summary. I reproduced a same-vendor review whose metadata write failed. Resuming with the original configuration produced one §6 row, while resuming with the reviewer switched to stub produced zero without a new review (`template/src/pdca_harness/leaves.py:6273`, `template/src/pdca_harness/assemble.py:424`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that restoring §9 after the session meets #710’s intent and that the remaining interruption and approval-provenance risks are acceptable under #854. Record the approved change in approach on the tracker at sign-off (`docs/design/adr/0025-a-session-outcome-is-never-believed.md:25`, `docs/design/adr/0025-a-session-outcome-is-never-believed.md:70`, `brief.md:58`). |

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 710 (signoff-session-cannot-grant-an-outcome)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency. I grounded every citation on `$PDCA_TARGET` (patched tree). All gates passed: C4 red→green (`gate-logs/C4-verify.log`) and the root and driver suites OK (`gate-logs/T3-suite.log`).

I probed `signoff.put_back_signoff` and `signoff.reopen_hidden_rows` offline with forged SUMMARY.md files:
- Each of these was put back, quarantined (`None`) or left with §9 blank, and the §6 row stayed open: a plain forged outcome; a forged copy of the whole §7–§10 end, whether appended, inserted before the real end, or with the real end wrapped in an HTML comment; §9 demoted to `###`; an unclosed fence in §5 or §10; and a row wrapped in a comment.
- A legitimate tick with a stray fence was kept, as criterion (c) requires.

I found no correctness defect in the restore/hold path itself. In particular:
- `_put_back_all` runs in `finally` and catches everything.
- `UNRESTORED` → `hold.unrestored` → `cli._FAILED_REASONS` is wired through.
- `run_review` unlinks the stale record before it files a review.
- `_LeafHarvest.run` returns the bool that `run_review` now depends on.

Findings:

- NEEDS-HUMAN [human] — `template/src/pdca_harness/signoff.py:546-564` (`reopen_hidden_rows`, called from `template/src/pdca_harness/flow.py:202`): the new mechanism reopens an open §6 row that the session *hid*, by putting it in a fence or comment, or moving it out of §6. It does nothing for a row the session *deleted*. Reproduced offline: with `- [ ] row one` removed from §6 and nothing else changed, `put_back_signoff` returns `False`, `reopen_hidden_rows` returns `[]`, `open_needs_human` returns `[]`, and C6 would then pass a left `signoff-decision: accept`. The docstring's goal is "clearing what nobody ticked", and deletion clears a row more simply than hiding it does. Fixing it would mean reopening every row that was open in `before` and is absent (open or ticked) after. The fix is small, but it decides whether the session may *remove* rows, and the brief puts "whether the human really approved a tick" out of scope (#854). So this is a scope call: close it here for symmetry with the hide case, or file it under #854.
- `template/src/pdca_harness/families.py:219` (`same_vendor`): only the *same* `NO_VENDOR` name on both sides counts as unknown. A reviewer `other` with a builder `generic`, or `other` with `claude`, returns `False` ("different vendors"). doctor then reports OK and §6 gets no row, although `other`/`generic` name no vendor, so independence is not actually known. This follows the brief's literal rule ("different names → different"), so it is not a defect against the spec. It is noted for whoever revisits the rule: treating *either* side in `NO_VENDOR` as unknown would be the conservative reading (a WARN, never required).
- `template/src/pdca_harness/signoff.py:336`: `ensure_needs_human_item` still hard-codes `("- [ ]", "- [x]", "- [X]")`, although this diff adds `_BOXES` (`signoff.py:53`) for exactly that tuple and uses it elsewhere. A trivial reuse nit: replace the literal with `_BOXES`.

No other findings on either lens.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm the affected-path prior-art search still covers this revision. Plan recorded merged and closed-unmerged work for signoff.py, flow.py and doctor.py, but the supplied target has one synthetic commit and no tracker history to corroborate or extend that search (`brief.md:57`).
- [x] C5 Causal adequacy — Preserve valid sign-off when both sections contain closed fences. In a local session, an ordinary fenced example in §6 and a fenced copy of §§7–10 in §10 each allowed acceptance alone. Together they caused quarantine, dropped the valid decision and returned the bundle to CHECKED with every §6 row ticked (`template/src/pdca_harness/signoff.py:177`, `template/src/pdca_harness/flow.py:222`). Both added test modules passed the production-import scanner (`gate-logs/C5-prod-path.log:10`).
- [x] T5 Judgment — Keep the independence warning when Check resumes before its first summary. I reproduced a same-vendor review whose metadata write failed. Resuming with the original configuration produced one §6 row, while resuming with the reviewer switched to stub produced zero without a new review (`template/src/pdca_harness/leaves.py:6273`, `template/src/pdca_harness/assemble.py:424`).
- [x] Validation — fitness-to-purpose — Confirm that restoring §9 after the session meets #710’s intent and that the remaining interruption and approval-provenance risks are acceptable under #854. Record the approved change in approach on the tracker at sign-off (`docs/design/adr/0025-a-session-outcome-is-never-believed.md:25`, `docs/design/adr/0025-a-session-outcome-is-never-believed.md:70`, `brief.md:58`).
- [x] `template/src/pdca_harness/signoff.py:546-564` (`reopen_hidden_rows`, called from `template/src/pdca_harness/flow.py:202`): the new mechanism reopens an open §6 row that the session *hid*, by putting it in a fence or comment, or moving it out of §6. It does nothing for a row the session *deleted*. Reproduced offline: with `- [ ] row one` removed from §6 and nothing else changed, `put_back_signoff` returns `False`, `reopen_hidden_rows` returns `[]`, `open_needs_human` returns `[]`, and C6 would then pass a left `signoff-decision: accept`. The docstring's goal is "clearing what nobody ticked", and deletion clears a row more simply than hiding it does. Fixing it would mean reopening every row that was open in `before` and is absent (open or ticked) after. The fix is small, but it decides whether the session may *remove* rows, and the brief puts "whether the human really approved a tick" out of scope (#854). So this is a scope call: close it here for symmetry with the hide case, or file it under #854.
- [x] **The fail-closed rule names a result but no mechanism, and the one fallback the brief names can itself fail and leave the bundle COMPLETE.** The bundle's state is read only from disk. `state.py:546-554` returns COMPLETE whenever `signoff.is_set(SUMMARY.md)`, and the Invariant line forbids a side record. So "not COMPLETE" can only mean that §9 on disk gets changed back, or that `SUMMARY.md` is moved away. The brief does not say what happens when neither works:
- [x] **An empty or unknown family is read three different ways in the target. The brief settles only the reviewer side, so doctor (d) and the §6 row (e) can disagree on the same instance.**
- [x] **Minor cells in §9 and config.**
- [x] **Doctor family comparison ignores `other`, so it will raise false REQUIRED failures.** The success criterion says: "With a command-mode reviewer and builder of the same family it is a REQUIRED failure and doctor exits 1." The Cases compare families "trimmed and case-folded". But `copier.yml:180-196` offers `Other / not yet wired: other` for both the builder and the reviewer. `other` is a catch-all, not a vendor: two different `other` backends (say, a local model and a third-party API) would compare equal and fail doctor with exit 1. They would only pass by writing a `same_family_reason` that is false. The brief needs a case for `other`, either "never treated as the same family" or "WARN only". Otherwise Do will choose, and Check has nothing to test the choice against.
- [x] **A REQUIRED failure on a configuration the template documents as allowed.** `template/pdca.toml.jinja:617-619` says `--agent reviewer` (same family as the builder) "is the documented FALLBACK". (d) makes that configuration fail doctor with exit 1 unless the new key is set. So a deployed instance on that fallback starts failing `pdca doctor` after `copier update`, with no migration note. The brief edits `pdca.toml.jinja` only to add the key's line. It does not rewrite this FALLBACK paragraph, and it does not mention the upgrade break in docs 09 or the ADR's Consequences. Either add both to Scope or make the human accept the break explicitly.
- [x] **The human's approval of the new approach is not in the tracker record.** The Supersedes field says "The human confirmed this approach at Plan (2026-12-22) and asked for it to be recorded in an ADR". `notes.json` has only the issue body and one triage bot comment. The issue's own Fix 1 and Done-when still ask for "an `Edit` of `SUMMARY.md` §9 is refused". The brief replaces a stated acceptance criterion based on a confirmation that exists only in the brief. The human should confirm this at sign-off, or the confirmation should go on #710 now rather than "before publish".
- [x] **The tracker correction is required but nothing checks it and no one owns it.** Supersedes (1) says #710's body is "to be corrected by a comment before publish". No success criterion covers that comment, and Do and Check cannot write to the tracker. Since the publish trailer closes #710, the issue would close with its Fix 1, Fix 3 and Done-when unreconciled unless someone posts the comment. Say who posts it (the human at sign-off, or the publisher) and add it to a criterion, or drop it.
- [x] **This is two fixes plus a large docs change, and it conflicts with other bundles.** Scope covers flow §9 provenance (single-issue, batch, and an exception/`KeyboardInterrupt` path), a doctor row, a config key, a new §6 row from Check, `pdca.toml.jinja`, docs 05 and 09, architecture §8.5, §8.10, Q1, Q3 and R1, and a new ADR. It also declares conflicts with 933 (`leaves.py`), 981 (`doctor.py`, `leaves.py`, docs 05) and 1006 (docs 05). The Ordering note admits "The doctor row is small and independent". Rated `Difficulty: medium`, this is a lot of review surface. The doctor/§6 half also overlaps 981 on both files. The reason given for bundling ("the publish trailer closes the issue") is about trailers, not code. A split with `Refs #710` on the first part would also avoid closing the issue early. The human should decide on the split now, not leave it to the sizer.
- [x] **(e) does not say how the new §6 row gets in, and whether it blocks auto-iterate.** Cases say "auto-iterate never defers it, as the advisory note since #605". The existing path is a `check-advisory-decorrelation.md` artifact (`leaves.py:6666-6700`). The brief does not say whether the reviewer note reuses that path or adds a new one, or how `autoiterate.eligible` handles it. If this HUMAN row is never deferred, it will stop every auto-iterate loop on a same-family instance, which is a behaviour change. Name the mechanism and state the effect on auto-iterate.
- [x] size backstop — this slice is behaving oversized: patch is 161 KB (threshold 125 KB); patch touches 28 files (threshold 25); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm prior art by affected path before closing #710. Plan records merged and closed-unmerged checks for `signoff.py`, `flow.py`, and `doctor.py`. Coverage of the other changed paths remains unconfirmed because the disposable target has one synthetic commit and no remote (`brief.md:57`).
- [x] C1 Spec — Confirm prior art across the final affected paths before closing #710. Plan records merged-history and closed-PR searches for `signoff.py`, `flow.py`, and `doctor.py`, and the one-commit target has no remote or rejected-work history to verify coverage of the remaining paths (`brief.md:57`).
- [x] C1 Spec — Confirm prior art by affected path before closing #710 — the brief records merged and closed work for three files, and the path-by-path check of the supplied target found only the synthetic base commit, with no upstream refs or closed-work records (`brief.md:57`).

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
- By / date: Eduard Ralph / 2026-12-23

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (#710): quoted examples in both §6 and §10 can set a valid sign-off aside, so its ticks must be redone (`signoff.py` `_own_signoff`; build-notes known limit 1).
- Follow-up (#710): the reviewer-vendor §6 row can vanish after a failed record write, an interrupted Check and a switch to a stub reviewer (`assemble.py` `reviewer_vendor_item`; build-notes known limit 5).
- Follow-up (#710, maybe under #854): a sign-off session can delete an open §6 row and accept then passes; reopen rows open before the session and missing after (`signoff.py` `reopen_hidden_rows`).

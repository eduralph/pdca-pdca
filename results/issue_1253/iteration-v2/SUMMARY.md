# Result — issue 1253 / deferred-gate-row-settled-by-a-clean-pass

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A gate finding that an auto-iterate round deferred stays in `deferred-findings.json` and is copied into every later §6, although that gate passes cleanly in the current round. `assemble._deferred_needs_human` (`template/src/pdca_harness/assemble.py:671-700`) drops an entry only when its text equals a fresh row or a cleared Plan finding; it never looks at this round's gates. The human then clears, or is blocked by, a failure that is gone. Fault 1 of #642. Since #409 a gate that could not run is no longer deferred, so what is written today is the `FLAKY` row and the `FAILED (gating)` row of a gate with no known element; ledgers written before #409 also hold `unverifiable` rows.
- Success criterion: In `template/tests/test_deferred_gate_rows.py`, on a bundle with a ledger:
  - (a) Through `assemble.assemble_summary`, a ledger entry that reads `<check> FLAKY — …`, `<check> FAILED (gating) — …` or `<check> unverifiable — …` is NOT in §6 when this round's `check-gates.json` has at least one row with that exact `check` and EVERY such row has `result` `pass` and is not `flaky`. It IS in §6 when there is no such row, or when any of them is anything else.
  - (b) Hiding does not touch the ledger file. When a later round's gate is not clean, the entry is in §6 again.
  - (c) At an iterate (`driver.advance` on an `iterate-do` and on an `iterate-plan`), no tick retires a hidden entry: not a tick whose text equals the hidden entry word for word, not an edited tick that resembles it, and not a tick on another row. The tick on another, visible entry still retires that one. When `check-gates.json` exists but cannot be read, or has no `rows`, the iterate completes and the ledger file is unchanged, whatever was ticked.
  - (d) With no ledger, or with a ledger holding no gate row, §6 is byte-identical to today's.

  (a) and the word-for-word leg of (c) fail on the unpatched tree; (b), (d) and the unreadable-record leg of (c) guard the fix.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Which deferred gate rows §6 shows, and that a tick never retires one it did not show (`autoiterate.retire_cleared`, `autoiterate.py:351-431`, and its call site `driver.py:375-376`); plus the docs, for this behaviour only: the deferred-findings paragraphs in `docs/07-crosscutting.md:479-516`, which must keep "The ledger is only emptied by you" and add that a deferred gate row is not listed while that gate passes cleanly, and that it stays in the ledger; the two statements that become too strong, `docs/07-crosscutting.md:536-537` ("with every deferred finding in §6 — never dropped") and `docs/05-check.md:585-586` ("so you still see the red sample before accepting"); and one sentence in `docs/design/architecture/08-crosscutting-concepts.md` §8.4 saying that a deferred gate row is not listed while that gate passes cleanly. / out of scope: one row for a question worded several ways, and any row id or new record format (#712); which findings are deferred (`autoiterate.deferrable`, `defer`); the ledger's file format; removing an entry from the ledger because its gate passed; how gates are run or recorded; any re-check of gates at accept (`flow.accept_blockers`); any new line in SUMMARY about hidden entries.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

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

Review #1253, which hides deferred gate findings from §6 while their gate passes cleanly and preserves them in the ledger for later rounds.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines when a previous failure still needs sign-off, how an exact or edited tick counts, and what happens when the gate record is missing or unreadable (`brief.md:6`, `brief.md:20`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the new tests showed the stale finding in §6 after a clean rerun and reproduced retirement of the exact-ticked entry on both iterate paths (`template/tests/test_deferred_gate_rows.py:197`, `template/tests/test_deferred_gate_rows.py:285`). |
| C3 Change | PASS | The diff stays within deferred-row visibility, tick retirement, the required rendering of an absent result, and their tests and docs (`template/src/pdca_harness/assemble.py:698`, `template/src/pdca_harness/assemble.py:782`, `template/src/pdca_harness/autoiterate.py:430`). |
| C4 Verification (red→green) | PASS | The same 11 production-path tests went from 44 failures and 8 errors on the base to all passing after stash pop, matching the frozen C4 evidence (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1109`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep the missing gate's finding visible — a pass from `C4 verify` hides the ledger row for removed `C4 verify FLAKY — retry`, so §6 loses an outstanding sign-off item (`template/src/pdca_harness/assemble.py:745`, `docs/07-crosscutting.md:520`). |
| T1 Structure | PASS | Assembly and iterate share the visibility rule, and the write path retires only an unprotected tick match (`template/src/pdca_harness/assemble.py:698`, `template/src/pdca_harness/autoiterate.py:430`, `template/src/pdca_harness/autoiterate.py:441`). |
| T2 Shape | PASS | Docs lint, the 80-page render and link audit, and the workflow's permission-mode, relative-link and ADR checks passed locally, consistent with the two frozen docs logs (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | All 168 focused tests passed locally. The frozen run passed 62 root tests and completed 4,209 driver tests with five skipped (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3895`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit re-runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | The previous round's case-sensitive identity and missing-result concerns now have production-path regressions. The independent production-import scanner also passed (`template/tests/test_deferred_gate_rows.py:60`, `template/tests/test_deferred_gate_rows.py:147`, `gate-logs/C5-prod-path.log:10`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that a later clean pass should settle an earlier red for sign-off — this determines which failures the approver must acknowledge while the ledger preserves the history (`docs/07-crosscutting.md:520`). |

In the C5 reproduction, real gate commands generated a flaky result for `C4 verify FLAKY — retry`, and auto-iterate put it in the ledger. In the next round only the shorter check ran and passed. The ledger bytes were unchanged and the only open §6 row was standing Validation. The existing nested-name test supplies both names in every case, so it misses removal of the longer name (`template/tests/test_deferred_gate_rows.py:153`).

Prior art confirmed by affected path against the supplied base. The three merged changes named in the brief concern deferring unavailable gates, keeping the decorrelation notice specific to its round, and retaining cleared Plan findings. The six closed-unmerged PRs named there touch the affected paths and cover other behavior. No open PR was found for #1253. [Merged #409](https://github.com/eduralph/pdca-harness/commit/1bc12a5), [merged #605](https://github.com/eduralph/pdca-harness/commit/37ab2e8), [merged #603](https://github.com/eduralph/pdca-harness/commit/355b4ee), [PR #983](https://github.com/eduralph/pdca-harness/pull/983), [PR #975](https://github.com/eduralph/pdca-harness/pull/975), [PR #967](https://github.com/eduralph/pdca-harness/pull/967), [PR #600](https://github.com/eduralph/pdca-harness/pull/600), [PR #599](https://github.com/eduralph/pdca-harness/pull/599), [PR #598](https://github.com/eduralph/pdca-harness/pull/598).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: correctness + reuse (issue #1253, round 2)

Ground: the patched tree at `$PDCA_TARGET`. Gate evidence: `gate-logs/C4-verify.log` shows 11/11 tests failing before the fix (44 failures, 8 errors) and passing after it. `gate-logs/T3-suite.log` shows the driver suite OK (4209 tests, 5 skipped), including `test_autoiterate` and `test_signoff_verbatim`.

**Verdict: no correctness bug introduced on either lens. Nothing NEEDS-HUMAN.** Both iteration-1 findings are fixed:
- Exact check identity: `clean` is keyed on the raw `check` and never goes through `_norm`, so `C4 Verify` cannot hide `C4 verify` (`template/src/pdca_harness/assemble.py:739-743`). Subtests cover a case-only rename, a spacing-only rename and a "named alike" gate.
- Row without `result`: assembly no longer raises `KeyError` here (`template/src/pdca_harness/assemble.py:782-783`). `ROUNDS["a row without a result"]` now goes through `assemble_summary`, not only the helper.

Checked and found sound:
- **One shared rule.** `hidden_deferrals` (`template/src/pdca_harness/assemble.py:715`) is the only place the hiding decision is made. `_deferred_needs_human` uses it at `assemble.py:698`, and `retire_cleared` uses it at `template/src/pdca_harness/autoiterate.py:430-431`. No second reading of the rule exists.
- **Hidden entries at the iterate.** A hidden entry is protected by index but stays in `rendered`. So an edited tick that matches both it and a visible entry still gets two hits and fails closed. This mirrors how `fresh` rows are treated (`autoiterate.py:439-442`).
- **Unreadable or row-less gate record.** It raises from `assemble.py:739` before `_write_ledger` runs, and `driver._retire_cleared_deferrals` catches it (`template/src/pdca_harness/driver.py:380`). The error is not caught earlier and read as "nothing hidden", which matches the brief.
- **Case (d), §6 unchanged.** An empty ledger returns before the record is read (`assemble.py:736-737`), so §6 is byte-identical to today's.
- **Tests can fail.** The word-for-word tick leg and the "only the one left out" edit leg both fail on the unpatched tree. The "that one or a listed one" leg (`template/tests/test_deferred_gate_rows.py:218`) already passes on the unpatched tree, because two hits fail closed today. It is still a real guard: it would go red if a hidden entry were dropped from `rendered`.

Minor notes (P3, advisory, no action required in this PR):
- A gate that was renamed can still hide its old entry in one case: the old `check` contained a shorter, still-recorded `check` plus a form word. Example: the gate `C4 verify FLAKY — retry` is removed, and `C4 verify` passes cleanly. The entry then opens with `C4 verify FLAKY — ` and is hidden (`template/src/pdca_harness/assemble.py:745-749`), because only checks still on record are considered. The ledger is plain text, so this cannot be told apart from the text alone. It needs a gate label that contains ` FLAKY — ` or a similar form word, so it is contrived. The brief's "could name two gates" case also accepts this reading. Recorded only so the limit is known.
- Reuse: `hidden_deferrals` parses `check-gates.json` again, although `collect_needs_human` already parsed it just before, both at assembly (`assemble.py:395`) and at the iterate (`driver.py:376-377`). The cost is negligible. The path-based signature is what lets the iterate decide from the record "as it is now", so keeping it is reasonable.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Keep the missing gate's finding visible — a pass from `C4 verify` hides the ledger row for removed `C4 verify FLAKY — retry`, so §6 loses an outstanding sign-off item (`template/src/pdca_harness/assemble.py:745`, `docs/07-crosscutting.md:520`).
- [ ] Validation — fitness-to-purpose — Confirm that a later clean pass should settle an earlier red for sign-off — this determines which failures the approver must acknowledge while the ledger preserves the history (`docs/07-crosscutting.md:520`).
- [ ] **A gate re-run after assembly, before accept, is unsaid; the brief decides it only for the iterate.** The brief says: *"The gate was re-run between assembly and the iterate → hidden is decided from `check-gates.json` as it is at the iterate."* `pdca gates <id>` (`cli.py:1231-1275`) rewrites `check-gates.json` through `gates.run_gates` and does not re-assemble SUMMARY. Re-assembly happens only on the settled-round path (`driver.py:241-251`), and only when `pending` rows were owed. `flow.accept_blockers` (`flow.py:269-292`) adds the ledger-unreadable row and the settle blockers, nothing that reads a gate's current result. So the sequence is: an entry is hidden at assembly → a later `pdca gates` turns that gate red → nothing in §6 shows it → accept goes through. The "shown" default cannot apply, because the SUMMARY already exists and nothing re-decides it. The same gap exists today for a fresh FAILED row, so this may be "keep today's behaviour". The brief should say that by name, or add an accept-time leg. Otherwise Do invents one, or the Check reviewer raises it as a missed cell.
- [ ] **Whether SUMMARY leaves any trace of a hidden entry is unsaid.** Leg (d) holds §6 byte-identical only *"with no ledger, or with a ledger holding no gate row"*. The Invariant says *"nothing a human has not cleared leaves the ledger"*, so a hidden entry is still pending. Yet the brief does not say whether §6 (or §5 or §9) shows a count or a note such as "N deferred gate row(s) not listed while their gate passes cleanly". It also does not say what §6 looks like when every ledger entry is hidden and there are no fresh rows. `assemble.py:602` is the only place the ledger reaches SUMMARY, so whatever Do picks is new rendering. A note line would be a second visible surface, and `test_signoff_verbatim.py` must stay green. Silence means a human cannot see that a red run is still recorded. The brief should pick one: "no trace, by the #642 ruling", or a named note with its exact wording.
- [ ] **The tracker record is missing, so I could not check the problem statement or the Plan ruling against the thread.** The sandbox holds only `brief.md`. There is no `notes.json`, no `sources/` and no `dependency-state.json`. Three things in the brief therefore rest on the brief alone:
- [ ] **The brief tells Do to rewrite one stale statement, but there is a second one.** `Supersedes` names only the comment at `assemble.py:431-435`. The `_flaky_items` docstring at `assemble.py:783-784` makes the same promise: "lifting it here makes C6 hold accept until the human has read the red sample". After the fix, a FLAKY row deferred in round N and followed by a clean pass in round N+1 can be accepted without anyone reading that sample, so the docstring becomes false. Add `assemble.py:777-784` to `Supersedes`, or Check will flag a contradiction the brief did not authorise Do to fix.
- [ ] **The brief does not say what "hidden" is computed from at the iterate, so there could be two readings — the #335 failure the brief itself invokes.** The Invariant asks for "one shared decision about which entries are hidden". Scope only names `retire_cleared` and `driver.py:375-376`, and `retire_cleared(d, summary_path, *, fresh=…)` has no gate input today (`autoiterate.py:351`, `:396-401`). The brief should state that the hidden set comes from a single helper, called by both `_deferred_needs_human` and `retire_cleared` (or by the driver, which passes the result in). Otherwise Do may write the gate-matching rule twice. Criterion (c) would not catch that, because it tests outcomes, not the single source.
- [ ] **One case can pass the tests while the ledger is touched, which (b) forbids.** Case "`check-gates.json` missing or unreadable at the iterate → nothing is hidden". If "nothing hidden" is read as "everything visible", a tick on an entry that was hidden at assembly — so §6 never showed it — would match exactly and retire it. That breaks the rule "the tick is not consent for it". The fail-closed direction at the iterate is the opposite: when the gate file cannot be read, retire nothing that *could* have been hidden. Spell out which direction applies, and add the case as a leg of (c).
- [ ] **Some of the declared scope has no criterion.** Scope includes edits to `docs/07-crosscutting.md:479-516` and one sentence in `08-crosscutting-concepts.md` §8.4. Neither (a)–(d) nor any gate verifies those edits. They are small and on-topic, so this is not a scope violation. But the docs paragraph at `07-crosscutting.md:509-512` ("The ledger is only emptied by you…") now needs a qualifier: entries can be hidden without being emptied. The brief should say that the doc edit must keep "only emptied by you" true and add "hidden while the gate passes cleanly", so a reviewer has something concrete to check.
- [ ] C1 Spec — Confirm by affected file path that upstream and closed work leave this fix outstanding — Plan records a search for the ledger files, and the supplied target has one synthetic commit and no remote (`brief.md:37`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep the missing gate's finding visible — a pass from `C4 verify` hides the ledger row for removed `C4 verify FLAKY — retry`, so §6 loses an outstanding sign-off item (`template/src/pdca_harness/assemble.py:745`, `docs/07-crosscutting.md:520`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-23

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

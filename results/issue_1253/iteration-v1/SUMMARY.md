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

Fix stale deferred gate findings in SUMMARY §6 so a clean pass hides them and sign-off ticks preserve the hidden ledger entries.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm by affected file path that upstream and closed work leave this fix outstanding — Plan records a search for the ledger files, and the supplied target has one synthetic commit and no remote (`brief.md:37`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, a clean-pass gate's deferred row still appeared in §6, and an exact tick removed it from the ledger on both iterate actions (`template/tests/test_deferred_gate_rows.py:145`, `template/tests/test_deferred_gate_rows.py:282`). |
| C3 Change | PASS | The patch stays within deferred-row visibility, consent at iterate, and the accompanying docs and tests (`template/src/pdca_harness/assemble.py:604`, `template/src/pdca_harness/driver.py:384`, `docs/07-crosscutting.md:519`). |
| C4 Verification (red→green) | PASS | The submitted suite reproduced the stale-row failure before the fix and passed all 14 tests after restoration. A separate exact-tick replay retained the hidden entry on both iterate actions (`template/tests/test_deferred_gate_rows.py:282`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:315`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve exact gate identity — a clean `C4 Verify` alone hid the historical `C4 verify` row, so a different gate's pass can suppress an open sign-off item (`template/src/pdca_harness/assemble.py:752`, `template/src/pdca_harness/assemble.py:768`). |
| T1 Structure | PASS | Assembly and iterate share one deterministic visibility rule, and a valid tick remains the prerequisite for ledger retirement (`template/src/pdca_harness/assemble.py:704`, `template/src/pdca_harness/driver.py:384`, `template/src/pdca_harness/autoiterate.py:435`). |
| T2 Shape | PASS | Local CI-equivalent docs checks passed, including lint, the 80-page render and internal-link audit, relative links, and the ADR index (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The 239 related tests passed locally. The frozen full-suite output records 62 root tests and 4,212 driver tests with five skips (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3895`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check, and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep §6 available when a matching gate row lacks `result` — assembly raised `KeyError` before writing SUMMARY, and the regression exercises only the matching helper for that case (`template/src/pdca_harness/assemble.py:802`, `template/tests/test_deferred_gate_rows.py:171`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether a current clean pass is enough to omit an unacknowledged historical failure at sign-off — the ledger keeps the finding available if the gate regresses (`docs/07-crosscutting.md:505`, `docs/07-crosscutting.md:519`). |

The regression imports the production package and calls its gate runner, SUMMARY assembler, and iterate driver (`template/tests/test_deferred_gate_rows.py:30`, `template/tests/test_deferred_gate_rows.py:89`, `template/tests/test_deferred_gate_rows.py:256`, `gate-logs/C5-prod-path.log:10`). I exercised those entry points in the disposable target and used the frozen log for the full T3 run.

Two additional assembly probes used the regression's bundle fixture. A case-only rename with a clean pass hid the old row. An exact passing row beside a differently capitalized failing gate left the old row visible. Omitting `result` from the exact gate row stopped assembly before SUMMARY was written (`template/tests/test_deferred_gate_rows.py:79`, `template/src/pdca_harness/assemble.py:752`, `template/src/pdca_harness/assemble.py:802`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1253 (deferred gate row settled by a clean pass)

Two lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Every cited line was checked against the patched target at `$PDCA_TARGET`.

**I found no correctness defect in this diff.** Nothing needs human adjudication. The two P3 notes below are optional follow-ups and do not block.

What I checked and found sound:
- **One place for the rule.** `settled_deferred` (`template/src/pdca_harness/assemble.py:726`) is the only rule for which entries are hidden. §6 uses it (`assemble.py:704`) and so does the iterate (`template/src/pdca_harness/driver.py:384`), which reads `check-gates.json` as it is at the iterate. That is the invariant the brief asks for.
- **What a tick can retire.** `retire_cleared` treats a hidden entry the same way it treats a `fresh` row (`template/src/pdca_harness/autoiterate.py:413-414`, `:438-439`). Hidden entries stay in `rendered`, so an edited tick that could match both a hidden entry and a visible one finds two hits and retires nothing. An exact tick on a visible entry still retires it. Both match the brief's cases.
- **Fail-closed directions.**
  - At assembly, a gate record that is missing or has no `rows` hides nothing (`assemble.py:705-706`), so every entry is listed.
  - At the iterate, the same record raises, the broad handler at `driver.py:388` catches it, and nothing is retired.
  - An unreadable ledger is handled as before (`assemble.py:697-698`).
- **Prefix match.** The head match (`assemble.py:755-760`) requires `<check> <form> —` followed by a space or the end of the text. That matches the three generators: `assemble.py:822`, `:872` and `:893`. Each always writes non-empty text after ` — ` because each falls back to `'no reason given'` or `'no evidence line'`. A check whose name is a substring of another's therefore can't match by accident. The rule requires every row of every named `check` to be clean.
- **Tests.** The C4 log shows them red without the fix and green with it (`gate-logs/C4-verify.log`). They run through `assemble_summary` and `driver.advance`, not copies of the code.

Optional P3 notes:
- `assemble.py:723`: `_GATE_ROW_FORMS` repeats the form words that are hard-coded in the f-strings at `assemble.py:822`, `:872` and `:893`. If someone changes a generator's wording (say `FAILED (gating)`) without changing this tuple, its deferred rows stop being hidden without any error. This fails toward showing the row, which is the safe direction, so nothing breaks. A shared constant, or a test that checks each generator's output against `_GATE_ROW_FORMS`, would remove the drift risk. P3; if raised, a follow-up issue settles it.
- `template/tests/test_deferred_gate_rows.py:630-631`: the "no rows" case of `test_an_unreadable_gate_record_retires_nothing` never reaches the new `ValueError` in `settled_deferred` (`assemble.py:747-748`). `collect_needs_human` reads `gates_json["rows"]` first (through `_unverifiable_items` at `assemble.py:425`) and raises `KeyError` before line `driver.py:384` runs. So the test guards the iterate's result (nothing retired), as the brief asks, but it could not catch a regression where `settled_deferred` silently returns `[]` for a record with no `rows`. Only the direct `assemble.settled_deferred` assertions at `test_deferred_gate_rows.py:471-472` exercise the new function, and none of them passes a record without `rows`. A direct `assertRaises(ValueError, assemble.settled_deferred, [FLAKY], {"overall": "pass"})` would close the gap. P3.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm by affected file path that upstream and closed work leave this fix outstanding — Plan records a search for the ledger files, and the supplied target has one synthetic commit and no remote (`brief.md:37`).
- [ ] C5 Causal adequacy — Preserve exact gate identity — a clean `C4 Verify` alone hid the historical `C4 verify` row, so a different gate's pass can suppress an open sign-off item (`template/src/pdca_harness/assemble.py:752`, `template/src/pdca_harness/assemble.py:768`).
- [ ] T5 Judgment — Keep §6 available when a matching gate row lacks `result` — assembly raised `KeyError` before writing SUMMARY, and the regression exercises only the matching helper for that case (`template/src/pdca_harness/assemble.py:802`, `template/tests/test_deferred_gate_rows.py:171`).
- [ ] Validation — fitness-to-purpose — Decide whether a current clean pass is enough to omit an unacknowledged historical failure at sign-off — the ledger keeps the finding available if the gate regresses (`docs/07-crosscutting.md:505`, `docs/07-crosscutting.md:519`).
- [ ] **A gate re-run after assembly, before accept, is unsaid; the brief decides it only for the iterate.** The brief says: *"The gate was re-run between assembly and the iterate → hidden is decided from `check-gates.json` as it is at the iterate."* `pdca gates <id>` (`cli.py:1231-1275`) rewrites `check-gates.json` through `gates.run_gates` and does not re-assemble SUMMARY. Re-assembly happens only on the settled-round path (`driver.py:241-251`), and only when `pending` rows were owed. `flow.accept_blockers` (`flow.py:269-292`) adds the ledger-unreadable row and the settle blockers, nothing that reads a gate's current result. So the sequence is: an entry is hidden at assembly → a later `pdca gates` turns that gate red → nothing in §6 shows it → accept goes through. The "shown" default cannot apply, because the SUMMARY already exists and nothing re-decides it. The same gap exists today for a fresh FAILED row, so this may be "keep today's behaviour". The brief should say that by name, or add an accept-time leg. Otherwise Do invents one, or the Check reviewer raises it as a missed cell.
- [ ] **Whether SUMMARY leaves any trace of a hidden entry is unsaid.** Leg (d) holds §6 byte-identical only *"with no ledger, or with a ledger holding no gate row"*. The Invariant says *"nothing a human has not cleared leaves the ledger"*, so a hidden entry is still pending. Yet the brief does not say whether §6 (or §5 or §9) shows a count or a note such as "N deferred gate row(s) not listed while their gate passes cleanly". It also does not say what §6 looks like when every ledger entry is hidden and there are no fresh rows. `assemble.py:602` is the only place the ledger reaches SUMMARY, so whatever Do picks is new rendering. A note line would be a second visible surface, and `test_signoff_verbatim.py` must stay green. Silence means a human cannot see that a red run is still recorded. The brief should pick one: "no trace, by the #642 ruling", or a named note with its exact wording.
- [ ] **The tracker record is missing, so I could not check the problem statement or the Plan ruling against the thread.** The sandbox holds only `brief.md`. There is no `notes.json`, no `sources/` and no `dependency-state.json`. Three things in the brief therefore rest on the brief alone:
- [ ] **The brief tells Do to rewrite one stale statement, but there is a second one.** `Supersedes` names only the comment at `assemble.py:431-435`. The `_flaky_items` docstring at `assemble.py:783-784` makes the same promise: "lifting it here makes C6 hold accept until the human has read the red sample". After the fix, a FLAKY row deferred in round N and followed by a clean pass in round N+1 can be accepted without anyone reading that sample, so the docstring becomes false. Add `assemble.py:777-784` to `Supersedes`, or Check will flag a contradiction the brief did not authorise Do to fix.
- [ ] **The brief does not say what "hidden" is computed from at the iterate, so there could be two readings — the #335 failure the brief itself invokes.** The Invariant asks for "one shared decision about which entries are hidden". Scope only names `retire_cleared` and `driver.py:375-376`, and `retire_cleared(d, summary_path, *, fresh=…)` has no gate input today (`autoiterate.py:351`, `:396-401`). The brief should state that the hidden set comes from a single helper, called by both `_deferred_needs_human` and `retire_cleared` (or by the driver, which passes the result in). Otherwise Do may write the gate-matching rule twice. Criterion (c) would not catch that, because it tests outcomes, not the single source.
- [ ] **One case can pass the tests while the ledger is touched, which (b) forbids.** Case "`check-gates.json` missing or unreadable at the iterate → nothing is hidden". If "nothing hidden" is read as "everything visible", a tick on an entry that was hidden at assembly — so §6 never showed it — would match exactly and retire it. That breaks the rule "the tick is not consent for it". The fail-closed direction at the iterate is the opposite: when the gate file cannot be read, retire nothing that *could* have been hidden. Spell out which direction applies, and add the case as a leg of (c).
- [ ] **Some of the declared scope has no criterion.** Scope includes edits to `docs/07-crosscutting.md:479-516` and one sentence in `08-crosscutting-concepts.md` §8.4. Neither (a)–(d) nor any gate verifies those edits. They are small and on-topic, so this is not a scope violation. But the docs paragraph at `07-crosscutting.md:509-512` ("The ledger is only emptied by you…") now needs a qualifier: entries can be hidden without being emptied. The brief should say that the doc edit must keep "only emptied by you" true and add "hidden while the gate passes cleanly", so a reviewer has something concrete to check.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve exact gate identity — a clean `C4 Verify` alone hid the historical `C4 verify` row, so a different gate's pass can suppress an open sign-off item (`template/src/pdca_harness/assemble.py:752`, `template/src/pdca_harness/assemble.py:768`).; T5 Judgment — Keep §6 available when a matching gate row lacks `result` — assembly raised `KeyError` before writing SUMMARY, and the regression exercises only the matching helper for that case (`template/src/pdca_harness/assemble.py:802`, `template/tests/test_deferred_gate_rows.py:171`).. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-23

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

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
| C1 Spec | PASS | The brief defines a falsifiable visibility rule and distinguishes current gate evidence from consent to retire a ledger entry (`brief.md:5`, `brief.md:20`). |
| C2 Reproduction (red pre-fix) | PASS | On the stashed base, the regression showed stale findings after a clean rerun and exact ticks wrongly retiring those entries on both iterate paths (`template/tests/test_deferred_gate_rows.py:220`, `template/tests/test_deferred_gate_rows.py:329`, `gate-logs/C4-verify.log:1173`). |
| C3 Change | PASS | The patch stays within §6 visibility, tick retirement, and the published explanation, preserving the existing ledger format and sign-off boundary (`template/src/pdca_harness/assemble.py:698`, `template/src/pdca_harness/autoiterate.py:430`, `docs/07-crosscutting.md:520`). |
| C4 Verification (red→green) | PASS | The same nine tests produced 46 subtest failures and eight errors with the patch stashed, then all passed after restoration. The frozen gate independently records the same outcomes (`template/tests/test_deferred_gate_rows.py:178`, `gate-logs/C4-verify.log:13`, `gate-logs/C4-verify.log:1171`). |
| C5 Causal adequacy | PASS | Both production paths use the same exact-name decision, so duplicate rows, missing candidate gates, and ambiguous ticks preserve unresolved evidence. The test exercises assembly and the driver directly (`template/src/pdca_harness/assemble.py:743`, `template/src/pdca_harness/autoiterate.py:430`, `template/tests/test_deferred_gate_rows.py:216`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | One shared visibility rule keeps §6 and retirement aligned, and protection is resolved before the existing atomic ledger write (`template/src/pdca_harness/assemble.py:698`, `template/src/pdca_harness/autoiterate.py:296`, `template/src/pdca_harness/autoiterate.py:430`). |
| T2 Shape | PASS | The guide and architecture describe when a finding returns. Independent docs lint, the 80-page render and link audit, and the base link and ADR scanners passed, consistent with the frozen docs logs (`docs/07-crosscutting.md:520`, `docs/design/architecture/08-crosscutting-concepts.md:85`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The 148 auto-iterate and nine sign-off tests passed locally. The frozen full-suite log records 62 root tests including update compatibility and 4,207 driver tests with five skips (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3895`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and receive their substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the Plan's by-path prior-art result for the affected assembly and retirement files — the supplied target has one synthetic commit and the review bundle lacks the closed/rejected PR file lists, so Check cannot independently rule out a previous fix or rejection (`brief.md:37`, `docs/05-check.md:1221`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that a current clean pass is sufficient at sign-off without acknowledging the earlier red — the finding stays in the ledger and returns if the gate is red when a later round assembles §6 (`docs/07-crosscutting.md:520`, `template/tests/test_deferred_gate_rows.py:325`). |

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: correctness and reuse (issue #1253)

**Verdict:** I found no correctness defects that need a human or another build round. Both lenses come back clean apart from the two minor notes at the end, and neither is tagged NEEDS-HUMAN.

## What I checked (grounded on `$PDCA_TARGET`)

- **One rule for hiding.** `assemble.hidden_deferrals` (`template/src/pdca_harness/assemble.py:715-752`) is the only place that decides which entries are hidden. Assembly uses it at `assemble.py:698` and `:702`, and the iterate uses it at `template/src/pdca_harness/autoiterate.py:428-429`. Both compare entries exactly (`text in hidden`), and both callers build `hidden` from the same `ledger` list, so the two readings cannot drift apart. This is what the brief's invariant asks for.
- **Retire logic.** Hidden entries are added to `protected` before the open-row and tick loops run (`autoiterate.py:429`). They also stay in `rendered`. The result:
  - an exact tick on a hidden entry hits only that entry, which is protected, so nothing is retired;
  - an edited tick that matches a hidden entry and a visible one gets two hits, so nothing is retired;
  - an exact tick on a visible entry is still matched exact-first (`autoiterate.py:439-440`), so it retires that entry.

  This follows the existing handling of `fresh` rows, which is the peer the brief names.
- **Fail closed and no partial state.** `hidden_deferrals` returns an empty set only on `FileNotFoundError` (`assemble.py:740-741`). A record that is not JSON, not UTF-8, not an object, or has no `rows` raises at `:739` or `:743`. That happens before `_write_ledger` (`autoiterate.py:446`), and `driver._retire_cleared_deferrals` still catches it, so the iterate finishes and the ledger is not touched. No error is caught early, as the brief requires.
- **Gate identity.** Clean means every row with exactly that `check` is `pass` and not `flaky` (`assemble.py:742-745`). That uses the same `r.get("flaky")` truthiness as `_flaky_items` (`:844`). A check that is not on record gives `clean.get(...) is None`, so the entry is shown. When an entry could name more than one check, every candidate must be clean (`:749-750`). The fixes for both carry-forward findings (case-sensitive identity, and a removed longer-named gate) are in place.
- **`_gate_lines` KeyError** (`assemble.py:784`). A row with no `result` now renders in §5 instead of aborting assembly. `assemble.py` has no other unguarded `r["result"]` left (grep found none).
- **The tests can fail.** The C4 red leg (`gate-logs/C4-verify.log:16-201`) fails in the success-criterion cases: (a) the visibility cases, (c) the word-for-word tick case, and the RealRounds ledger case. The green leg runs 9 tests and passes (`:10-15`). T3 ran the full driver suite, so `test_autoiterate.py` and `test_signoff_verbatim.py` still pass.

## Minor notes (advisory, not NEEDS-HUMAN)

- **Possible simplification:** `template/src/pdca_harness/assemble.py:698`. `_deferred_needs_human` calls `hidden_deferrals` even when the ledger is empty. That re-reads and re-parses `check-gates.json`, which `assemble_summary` has already parsed at `assemble.py:578`. Two possible tidy-ups:
  - return early when the ledger is empty;
  - let `hidden_deferrals` accept an already-parsed record, while `retire_cleared` keeps reading from disk, since the brief requires the record as it is at the iterate.

  The cost is one small JSON read per assembly, and behaviour does not change: an unreadable record would already have raised at `:578`. This is a P3 at most.
- **Test strictness:** `template/tests/test_deferred_gate_rows.py:285`. `assertRaises((ValueError, KeyError, TypeError))` accepts any of three exception types. It still proves the fail-closed property: something raises, and the ledger bytes stay the same. Not a defect.

No NEEDS-HUMAN findings.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm the Plan's by-path prior-art result for the affected assembly and retirement files — the supplied target has one synthetic commit and the review bundle lacks the closed/rejected PR file lists, so Check cannot independently rule out a previous fix or rejection (`brief.md:37`, `docs/05-check.md:1221`).
- [x] Validation — fitness-to-purpose — Confirm that a current clean pass is sufficient at sign-off without acknowledging the earlier red — the finding stays in the ledger and returns if the gate is red when a later round assembles §6 (`docs/07-crosscutting.md:520`, `template/tests/test_deferred_gate_rows.py:325`).
- [x] **A gate re-run after assembly, before accept, is unsaid; the brief decides it only for the iterate.** The brief says: *"The gate was re-run between assembly and the iterate → hidden is decided from `check-gates.json` as it is at the iterate."* `pdca gates <id>` (`cli.py:1231-1275`) rewrites `check-gates.json` through `gates.run_gates` and does not re-assemble SUMMARY. Re-assembly happens only on the settled-round path (`driver.py:241-251`), and only when `pending` rows were owed. `flow.accept_blockers` (`flow.py:269-292`) adds the ledger-unreadable row and the settle blockers, nothing that reads a gate's current result. So the sequence is: an entry is hidden at assembly → a later `pdca gates` turns that gate red → nothing in §6 shows it → accept goes through. The "shown" default cannot apply, because the SUMMARY already exists and nothing re-decides it. The same gap exists today for a fresh FAILED row, so this may be "keep today's behaviour". The brief should say that by name, or add an accept-time leg. Otherwise Do invents one, or the Check reviewer raises it as a missed cell.
- [x] **Whether SUMMARY leaves any trace of a hidden entry is unsaid.** Leg (d) holds §6 byte-identical only *"with no ledger, or with a ledger holding no gate row"*. The Invariant says *"nothing a human has not cleared leaves the ledger"*, so a hidden entry is still pending. Yet the brief does not say whether §6 (or §5 or §9) shows a count or a note such as "N deferred gate row(s) not listed while their gate passes cleanly". It also does not say what §6 looks like when every ledger entry is hidden and there are no fresh rows. `assemble.py:602` is the only place the ledger reaches SUMMARY, so whatever Do picks is new rendering. A note line would be a second visible surface, and `test_signoff_verbatim.py` must stay green. Silence means a human cannot see that a red run is still recorded. The brief should pick one: "no trace, by the #642 ruling", or a named note with its exact wording.
- [x] **The tracker record is missing, so I could not check the problem statement or the Plan ruling against the thread.** The sandbox holds only `brief.md`. There is no `notes.json`, no `sources/` and no `dependency-state.json`. Three things in the brief therefore rest on the brief alone:
- [x] **The brief tells Do to rewrite one stale statement, but there is a second one.** `Supersedes` names only the comment at `assemble.py:431-435`. The `_flaky_items` docstring at `assemble.py:783-784` makes the same promise: "lifting it here makes C6 hold accept until the human has read the red sample". After the fix, a FLAKY row deferred in round N and followed by a clean pass in round N+1 can be accepted without anyone reading that sample, so the docstring becomes false. Add `assemble.py:777-784` to `Supersedes`, or Check will flag a contradiction the brief did not authorise Do to fix.
- [x] **The brief does not say what "hidden" is computed from at the iterate, so there could be two readings — the #335 failure the brief itself invokes.** The Invariant asks for "one shared decision about which entries are hidden". Scope only names `retire_cleared` and `driver.py:375-376`, and `retire_cleared(d, summary_path, *, fresh=…)` has no gate input today (`autoiterate.py:351`, `:396-401`). The brief should state that the hidden set comes from a single helper, called by both `_deferred_needs_human` and `retire_cleared` (or by the driver, which passes the result in). Otherwise Do may write the gate-matching rule twice. Criterion (c) would not catch that, because it tests outcomes, not the single source.
- [x] **One case can pass the tests while the ledger is touched, which (b) forbids.** Case "`check-gates.json` missing or unreadable at the iterate → nothing is hidden". If "nothing hidden" is read as "everything visible", a tick on an entry that was hidden at assembly — so §6 never showed it — would match exactly and retire it. That breaks the rule "the tick is not consent for it". The fail-closed direction at the iterate is the opposite: when the gate file cannot be read, retire nothing that *could* have been hidden. Spell out which direction applies, and add the case as a leg of (c).
- [x] **Some of the declared scope has no criterion.** Scope includes edits to `docs/07-crosscutting.md:479-516` and one sentence in `08-crosscutting-concepts.md` §8.4. Neither (a)–(d) nor any gate verifies those edits. They are small and on-topic, so this is not a scope violation. But the docs paragraph at `07-crosscutting.md:509-512` ("The ledger is only emptied by you…") now needs a qualifier: entries can be hidden without being emptied. The brief should say that the doc edit must keep "only emptied by you" true and add "hidden while the gate passes cleanly", so a reviewer has something concrete to check.
- [x] C1 Spec — Confirm by affected file path that upstream and closed work leave this fix outstanding — Plan records a search for the ledger files, and the supplied target has one synthetic commit and no remote (`brief.md:37`).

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
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (docs/comments): four statements are slightly too strong after #1253, since a deferred gate row is not listed while its gate passes cleanly — `README.md:183-186`, `template/pdca.toml.jinja:70-71` and `:1178-1179`, `template/src/pdca_harness/flow.py:751-753`; suggested wording in build-notes.md.
- Follow-up (bug): `autoiterate.defer` keeps one ledger entry for two gates whose names differ only in case or spacing and that fail with identical evidence; if the gate it names passes and the other is removed, §6 lists neither red (build-notes.md, known limit 2).

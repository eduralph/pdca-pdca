# Result — issue 1296 / unfinished-signoff-holds-the-bundle

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the new test file, with the driver a child process that is really killed (SIGKILL) and every question asked in a new process:
  - (a) **Forged accept:** a session writes `- Outcome: accepted` into §9. The bundle reads `HELD`; `pdca run` exits non-zero with a line naming `SUMMARY.md`, and changes nothing. The same for a batch session: each bundle in it whose §9 changed is held, and the others are not. The session script says when it has written and then waits, and is ended only after the reads, so each leg also runs with a session that outlives the driver.
  - (b) **Unreadable is not absent:** the session forges the accept and sets the bundle to mode 000, the driver is killed, `pdca flow 7 --no-publish` runs, access is restored. The record is still there and the bundle reads `HELD`. This is the sequence that lost the hold in the second attempt.
  - (c) **§9 untouched:** a killed session that ticked §6, wrote notes or left a `signoff-decision` is not held, and those stay, as today. One that left no `SUMMARY.md` is not held.
  - (d) **Not put back:** after a sign-off that ended `UNRESTORED`, a later process reads `HELD` and names `SUMMARY.md`.
  - (e) **Reassembled:** after a sign-off that ended `REASSEMBLE` no record is left, also when `signoff-decision` could not be removed, and the same run goes on.
  - (f) A session that ends normally leaves no record, and a bundle whose session is open in a live run is not held: with nothing written to §9 yet, `pdca status <id>` prints `AWAITING_SIGNOFF` from another shell, and `state.state` gives the same in that run.
  - (g) No existing assertion changes.
  - (h) **The Cases marked (h)** below each have a test.
  - (i) **Release:** with §9 put back by hand as it was, or `SUMMARY.md` moved away, the bundle is no longer held. While it is held, `pdca signoff` typed after the driver died changes nothing and says why, whatever the outcome asked for (the intake is #1294's).

  (a), (b) and (d) fail without this change.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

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

Review the fix that prevents a session-written §9 outcome from being trusted after the driver dies or fails to restore `SUMMARY.md`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines testable recovery behavior for a killed driver, unreadable files, failed restoration, and release, with separate expectations for single and batch sign-off (`brief.md:5`, `template/tests/test_unfinished_signoff.py:9`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed, the SIGKILL test reproduced `COMPLETE` where `HELD` was expected in both single and batch sign-off (`template/tests/test_unfinished_signoff.py:215`, `review-tmp/red.log:87`, `review-tmp/red.log:103`). |
| C3 Change | NEEDS-HUMAN | Decide whether criterion (g) permits updating the existing empty-record assertion — keeping that expectation would conflict with the required replacement of a clean gate-run record by the sign-off record (`brief.md:12`, `brief.md:38`, `template/tests/test_unfinished_gate_run.py:1218`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all 185 tests in the sign-off, unfinished gate-run, and sign-off session outcome suites passed as a non-root user, including the permission-loss and failed-restoration cases (`template/tests/test_unfinished_signoff.py:293`, `template/tests/test_unfinished_signoff.py:405`, `gate-logs/C4-verify.log:10`). |
| C5 Causal adequacy | NEEDS-HUMAN | Decide whether the invariant also covers live status reads — a controlled §9 edit was ignored by the hold check while the lock was held and detected after release, so live status can still derive state from unjudged §9 (`brief.md:18`, `template/src/pdca_harness/unfinished.py:558`, `template/src/pdca_harness/state.py:566`, `docs/05-check.md:791`). |
| T1 Structure | PASS | Both sign-off routes record the comparison before launching the session and finish it before applying the session decision, keeping authorization in the deterministic driver (`template/src/pdca_harness/flow.py:936`, `template/src/pdca_harness/flow.py:4536`, `template/src/pdca_harness/flow.py:4555`). |
| T2 Shape | PASS | The recovery guidance rendered in the 82-page site, and independent lint, internal-link, relative-link, ADR-index, and checker-test runs passed, consistent with both docs gates (`docs/05-check.md:766`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The frozen run exercised Copier render/update and passed 62 root and 4,635 driver tests, with five driver skips. The local root rerun lacked a Copier library and the targeted driver rerun passed (`gate-logs/T3-suite.log:84`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3891`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check, and publish reruns the substantive audit (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed/rejected prior art by path for the shared recorder, Check guide, and existing gate-run tests — the supplied check names four other paths, and the one-commit snapshot cannot establish whether earlier work overlaps these changes (`brief.md:48`, `template/src/pdca_harness/unfinished.py:281`, `docs/05-check.md:766`, `template/tests/test_unfinished_gate_run.py:1218`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the recovery procedure fits operator practice after a crash — the operator must end the surviving session before release, and deleting the record trusts the current §9 (`docs/05-check.md:775`, `docs/05-check.md:782`). |

The local pre-fix run also produced failures about missing record files and errors in other cases. The reproduced defect is the direct `COMPLETE` versus `HELD` assertion. The frozen C4 log contains the same assertion and the full green legs (`gate-logs/C4-verify.log:13`, `gate-logs/C4-verify.log:226`, `gate-logs/C4-verify.log:242`). The production-path check was independently confirmed against the test import and the shared fixture's subprocess entry point (`template/tests/test_unfinished_signoff.py:41`, `template/tests/test_unfinished_gate_run.py:536`, `gate-logs/C5-prod-path.log:10`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1296

Verdict: I could not refute the core fix. The tests for legs (a) to (f), (h) and (i) pass when I re-run them, and I reproduced (b) separately by hand. Two points need a human decision, and there is one small implementation defect.

## Findings

- NEEDS-HUMAN [human] — **A killed session can still get an accept past C6, by hiding a §6 row.** After a session, the live driver does two things: it restores §9, and it re-opens any §6 row the session moved out of C6's sight (`template/src/pdca_harness/flow.py:259`, `template/src/pdca_harness/signoff.py:580`). The new record covers only §9, so a killed driver loses the second step.
  - Case run with the real CLI: the session puts a code fence around the one open `- [ ] Validation — fitness-to-purpose` row and writes `accept` to `signoff-decision`. The driver gets SIGKILL, then `pdca flow 7 --no-publish` runs. Result: exit 0, `applied the 'accept' sign-off decision already recorded`, state `COMPLETE`, with a row nobody ticked. The same session with a live driver re-opens the row and C6 refuses the accept.
  - The unfixed tree does the same, so this is not a regression, and the brief limits the comparison to §9 on purpose.
  - But ADR-0025 still promises that such a row "is opened again" (`docs/design/adr/0025-a-session-outcome-is-never-believed.md:51-52`). The edited text says the killed-driver gap is closed (`:71`), and its "These stay open" list (`:76`) does not name this case. `docs/05-check.md:766-771` presents applying the decision as safe.
  - Decide: accept it as a known gap (add it to the ADR list, with an issue), or have the record cover the open §6 rows too.

- NEEDS-HUMAN [human] — **Success criterion (g), "No existing assertion changes", is not met.** `template/tests/test_unfinished_gate_run.py:1217-1220` replaces #1294's assertion that a killed sign-off session leaves no record (`(AWAITING_SIGNOFF, [])`) with one that expects a `sign-off` record. The old assertion contradicts this slice's design, so I see no way to keep it. The brief needs a waiver here rather than a rebuild. The two C4 red-leg failures in that file come only from this edited assertion, so they are not separate evidence for the fix.

- NEEDS-HUMAN [impl] — **The operator line is wrong when `SUMMARY.md` was moved aside and the record cannot be removed (low severity, P3).** `_record_stays` (`template/src/pdca_harness/flow.py:229-231`) prints one text for both `PUT_BACK` and `REASSEMBLE`.
  - Case run: the session overwrites `SUMMARY.md` with `# nothing`, writes `discontinue`, and sets `.unfinished-beats` to mode 500. The run first prints "the session's decision dropped; the bundle reassembles and is offered for sign-off again". It then prints "nothing there is wrong" (`template/src/pdca_harness/unfinished.py:727`) and "Then re-run: a decision it left is applied then". The decision file is already gone, and this run does not reassemble the bundle.
  - No test covers this combination. It is also the case that reaches the new `d.name not in unsettled` guard at `flow.py:4449`. Without that guard, a second `build/check failed (Unsettled: …)` line appears. `test_unfinished_signoff` still passes with that guard removed, and with the one at `flow.py:4460` removed; `test_unfinished_gate_run` passes with both removed. I did not run the rest of the driver suite against those mutants.
  - Fix: give the reassemble case its own wording, and add a test for it that also pins the `:4449` guard.

## The evidence

- **Green leg:** re-run on a copy of the target, 30 of 30 new tests pass.
- **Red leg:** I did not re-run the whole suite without the fix; I read the frozen C4 log. Leg (a) fails there on the symptom itself, `'COMPLETE' != 'HELD'`.
- **Leg (b) is weaker in that log than it looks.** It stops at "want one record" (`template/tests/test_unfinished_signoff.py:302`) and never reaches the state check. I ran the sequence by hand: the unfixed tree reads `COMPLETE`, the fixed tree reads `HELD` and keeps its record.
- **Production path:** the tests drive the real CLI in child processes and really kill it. They do not test a copy.

## Attempted and could not refute

- **`signoff_digest` against the live comparison** (`template/src/pdca_harness/signoff.py:543`): about 327,000 mutated text pairs, with fences, comments, doubled headings and odd line breaks. The digests were equal exactly when `put_back_signoff` found nothing to restore. No equal pair gave different outcomes.
- **A bundle and a link to it, with records that cannot be removed:** in either order, no decision is applied and the run exits 1.
- **A record that cannot be written:** no session starts, there is one line, and the run exits 1.
- **`SUMMARY.md` as a directory, a FIFO, non-UTF-8 or mode 000:** held, by the suite's own tests, which I re-ran.

Not raised against this diff: a session that moves its own bundle to `completed/` before the kill escapes the record. That is #1294's judging rule, which the brief puts out of scope, and `docs/05-check.md` documents it for moves by hand.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1296 (unfinished sign-off holds the bundle)

Lenses: correctness bugs introduced by the patch; reuse / simplification / efficiency.
Grounded on `$PDCA_TARGET` (patched tree, base `538ed83`). Gate evidence read: C4 (red on 25+
legs without the fix, green with it), T3 (4635 tests OK, 5 skipped).

## Findings

- NEEDS-HUMAN [human] — The patch changes an assertion that already existed, which goes against success criterion (g) ("No existing assertion changes"). The change is at `template/tests/test_unfinished_gate_run.py:1217-1220` (`NothingPlanted.test_nor_does_what_the_sign_off_session_that_follows_writes`, killed leg). The old check was `(AWAITING_SIGNOFF, [])`: no record left after the killed session. The new check says a `"sign-off"` record is left. C4-verify.log:24/36 shows this leg fails without the fix, so the edit is real and needed. It follows from the brief's own Case "a leftover record of a gate run … [is] replaced by the session's in one step". A session that is killed now always leaves its own record, so the old `[]` can no longer hold. Two parts of the brief conflict here, and the builder cannot settle that by iterating. A human should accept the narrowed assertion or re-scope (g).

- (low, no action required) The run's hold line is inaccurate on one path. `flow._record_stays` (`template/src/pdca_harness/flow.py:221-229`) calls `_unrestored(..., what=…)` when the window's own comparison finds §9 differs although `_put_back_signoff` had put it back. That happens with a session that outlives its driver and writes again. The flow line uses the specific `what` text. But `hold.unrestored` still records the bundle under `hold.UNRESTORED`, and the hold line built from that at `template/src/pdca_harness/hold.py:439-441` says "nor was SUMMARY.md moved aside". On that path the put-back succeeded, so this is only partly true. The hold and the exit code are right, so this is not a correctness bug. If it is raised at all, it is a P3 wording follow-up.

## Checked and clean

- **Fails closed:** `_section_9` (`unfinished.py`) treats only `FileNotFoundError` as absent. EACCES, a directory, a FIFO (opened `O_NONBLOCK`, then rejected by the `S_ISREG` check) and non-UTF-8 text all raise. `_against` catches the raise, so the bundle is held. A before-text that could not be read goes into `paths`, not `entries`, so `entries.get(_SUMMARY)` is `None` and the bundle is held "could not be read before". This matches the brief's Cases.
- **Digest equivalence:** `signoff.signoff_digest` (`signoff.py:543-550`) hashes `_around(lines)` plus the raw §9 span. That is what `put_back_signoff` (`:569-573`) goes by. Where `_around` is `None` on both sides it is slightly stricter, which fails closed. Both sides read with `encoding="utf-8"` and universal newlines, the same as `flow._signoff_before`.
- **Partial state / interrupt:** `_open_signoff` (`flow.py:173-197`) undoes every window it opened on any `BaseException`. `open_window` undoes its own partial records first, and `Window.undo` touches only records that are in `_OPEN`, so a leftover record is put back exactly. A per-bundle `Unrecorded` leaves the bundle out with one line. The test `test_those_of_a_batch_that_is_interrupted_before_its_session_are_undone` can fail on this.
- **Link and bundle in one batch:** `beside` skips records already owned by an earlier window. `Window.close` on a window with no records falls back to `found(self.d)`, so the second name answers by what the first one left. Both queue orders are tested (`link=5`/`9`).
- **`_put_back_all` never raises:** `close` is cached (`_said`). The `except` path calls `_unrestored`, where `found` never raises and the print is wrapped in `suppress`.
- **Batch bookkeeping:** names left out of a session, and `UNSETTLED` from a post-session apply, go into `unsettled`. `_build_all` and auto-iterate now skip them, so the line is printed once per run (that test asserts it). The run still ends through the existing "no progress" branch.
- **Reuse:** the `_at_once` opener replaces the inline lambda in `_live` (a good dedupe). `_ways_out_of_signoff` and `signoff_entries` reuse the existing `_Words` and `put_back_signoff` machinery rather than copying it. The new test module imports the `_Case` fixture from `test_unfinished_gate_run.py`, as the brief requires. No hot-path cost: one extra small file read per bundle per session.
- **Template/rendered parity:** the docs touched (`docs/05-check.md`, ADR-0025) exist only at the repo root, so they have no `template/` twin to update, and the patch adds no new config key.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Decide whether criterion (g) permits updating the existing empty-record assertion — keeping that expectation would conflict with the required replacement of a clean gate-run record by the sign-off record (`brief.md:12`, `brief.md:38`, `template/tests/test_unfinished_gate_run.py:1218`).
- [ ] C5 Causal adequacy — Decide whether the invariant also covers live status reads — a controlled §9 edit was ignored by the hold check while the lock was held and detected after release, so live status can still derive state from unjudged §9 (`brief.md:18`, `template/src/pdca_harness/unfinished.py:558`, `template/src/pdca_harness/state.py:566`, `docs/05-check.md:791`).
- [ ] T5 Judgment — Confirm merged and closed/rejected prior art by path for the shared recorder, Check guide, and existing gate-run tests — the supplied check names four other paths, and the one-commit snapshot cannot establish whether earlier work overlaps these changes (`brief.md:48`, `template/src/pdca_harness/unfinished.py:281`, `docs/05-check.md:766`, `template/tests/test_unfinished_gate_run.py:1218`).
- [ ] Validation — fitness-to-purpose — Decide whether the recovery procedure fits operator practice after a crash — the operator must end the surviving session before release, and deleting the record trusts the current §9 (`docs/05-check.md:775`, `docs/05-check.md:782`).
- [ ] **A killed session can still get an accept past C6, by hiding a §6 row.** After a session, the live driver does two things: it restores §9, and it re-opens any §6 row the session moved out of C6's sight (`template/src/pdca_harness/flow.py:259`, `template/src/pdca_harness/signoff.py:580`). The new record covers only §9, so a killed driver loses the second step.
- [ ] **Success criterion (g), "No existing assertion changes", is not met.** `template/tests/test_unfinished_gate_run.py:1217-1220` replaces #1294's assertion that a killed sign-off session leaves no record (`(AWAITING_SIGNOFF, [])`) with one that expects a `sign-off` record. The old assertion contradicts this slice's design, so I see no way to keep it. The brief needs a waiver here rather than a rebuild. The two C4 red-leg failures in that file come only from this edited assertion, so they are not separate evidence for the fix.
- [ ] **The operator line is wrong when `SUMMARY.md` was moved aside and the record cannot be removed (low severity, P3).** `_record_stays` (`template/src/pdca_harness/flow.py:229-231`) prints one text for both `PUT_BACK` and `REASSEMBLE`.
- [ ] The patch changes an assertion that already existed, which goes against success criterion (g) ("No existing assertion changes"). The change is at `template/tests/test_unfinished_gate_run.py:1217-1220` (`NothingPlanted.test_nor_does_what_the_sign_off_session_that_follows_writes`, killed leg). The old check was `(AWAITING_SIGNOFF, [])`: no record left after the killed session. The new check says a `"sign-off"` record is left. C4-verify.log:24/36 shows this leg fails without the fix, so the edit is real and needed. It follows from the brief's own Case "a leftover record of a gate run … [is] replaced by the session's in one step". A session that is killed now always leaves its own record, so the old `[]` can no longer hold. Two parts of the brief conflict here, and the builder cannot settle that by iterating. A human should accept the narrowed assertion or re-scope (g).
- [ ] **How a hold left by a dead driver is cleared, including a `pdca signoff` typed after the driver died, is unsaid.** Legs (a), (b) and (d) only say the bundle reads `HELD` and a line names `SUMMARY.md`. The default rule says only that the line "names the record". The brief never says what the human does next, or what each way out leads to:
- [ ] **A sign-off session that outlives the SIGKILLed driver is unsaid.** The interactive sign-off leaf is spawned *without* a new session (`template/src/pdca_harness/progress.py:334-350`: "The interactive leaves … are NOT sessionized"; `leaves.run_signoff` → `_invoke`, `template/src/pdca_harness/leaves.py:7873`). So a SIGKILL sent to the driver's pid only leaves the session process running and still able to write §9. Leg (f) covers "a session open in a live run". Leg (c) says a killed session whose §9 is untouched "is not held". Nothing covers a later process that judges the record *while the orphaned session still runs*. That process finds §9 clean, reads "not held" (or removes the record), and the orphan then writes `accepted`. The invariant says §9 is not evidence "in this run or any later one, until that comparison is made and clean". This contradicts it unless the brief says one of three things:
- [ ] **The record's own states can only be checked against a module that does not exist on the target yet, so their coverage rests on the default rule alone.** `dependency-state.json` gives 1294 as `PLANNED`. The target has no `unfinished.py` in `template/src/pdca_harness/`, no `template/tests/test_unfinished_gate_run.py` (the fixture the brief says to import), and no ADR-0026. The brief also reads its lines at `4ce2f8c` (with #1129), while the target is `02a45db`. Only one leftover-record cell is listed: a record "that holds nothing" (gate run or Do). These cells fall to the default rule: a leftover record that still holds, an earlier sign-off record from another killed run, a record that cannot be read, a lock held by a dead pid. That is fine as long as Do does not need a policy per cell. The human should confirm that "held, line names the record" is really what is wanted when a *gate-run* record that holds meets a sign-off. The alternative is "no session is opened". The brief's single-flow path reaches the session only through `driver.run_issue(...) == AWAITING_SIGNOFF` (`template/src/pdca_harness/flow.py:1033`), and the batch path only through `queue.awaiting_signoff` (`:4390`). Whether either can see such a bundle depends on how 1294 wires `state.state` (`template/src/pdca_harness/state.py:513-521`, which today consults only the in-process `hold.held`).
- [ ] **The tracker record is missing, so the problem statement can't be checked against the thread.** The bundle has no `notes.json` and no `sources/` directory, only `brief.md` and `dependency-state.json`. The brief leans on thread history: "the second attempt's C4 red leg failed `test_an_accept_a_session_wrote_itself` …", "(b) was reproduced at sign-off with the real CLI", "agreed with the human, 2026-12-26". It also tells Do to reuse `results/issue_1287/iteration-v2/patch.diff`, which lives in the harness instance and not in this bundle. I couldn't check any of these claims, or whether a maintainer constraint from the #1287 / #854 thread was left out. Before sign-off, confirm the bundle was fetched completely.
- [ ] **The brief rests on code that doesn't exist yet on its target branch.** `Repo + branch target: eduralph/pdca-harness @ main`, and `Depends on: 1294`, which `dependency-state.json` lists as `"state": "PLANNED"`, so not landed. On `main` (`02a45db`) none of these exist: `template/src/pdca_harness/unfinished.py`, `template/tests/test_unfinished_gate_run.py` (the fixture the brief says to "Import … do not copy it"), and any ADR-0026 (no `0026` anywhere under `docs/` or `template/`). The brief needs all three: "Goal: open the record of unfinished beats, which the gate-run slice of #1287 brought". The brief also never says that #1294 *is* the gate-run slice. It names the slice only as "the gate-run slice of #1287", so the dependency id and the prerequisite in the text aren't explicitly the same thing. If 1294 is a different slice, this bundle strands. Even if they match, it can't be built until 1294 is COMPLETE and merged. The ordering note says nothing about rebasing the line citations onto 1294's merge commit.
- [ ] **The line base hides an undeclared prerequisite.** "Lines are read at `4ce2f8c` (`main` @ `02a45db` plus #1129)". #1129 is open PR 1291 (per the brief's own prior-art line), and `git diff --stat 02a45db 4ce2f8c` shows 1462 insertions across 5 files. That diff doesn't touch `flow.py`, so the cited lines also hold on plain `main`. But #1129 / 1291 isn't in `Depends on` or `Stacks on`. Either declare it, or say the base is `main` and drop the mention of `4ce2f8c`.
- [ ] **The scope has an open-ended escape hatch, and criterion (b) may set it off.** Out of scope lists "the record's format, location, lock and judging, unless a defect in them is found (then fix it here and say so)". The reuse note says the prior attempt's "`_compare` has the fault (b) names", and (b) is "Unreadable is not absent". If the unreadable-vs-absent judging lives in 1294's record module rather than in sign-off-specific code, then meeting (b) means changing 1294's judging. That is a second logical fix to another slice's module, and the ordering note itself says this module is shared with the Do slice (a declared conflict). The brief should say whether (b) is fixed in sign-off code only or in the shared judge, and if it's the shared judge, whether that belongs in 1294 instead.
- [ ] **Several listed Cases have no item in the success criterion, so Check can't verify them.** None of (a)–(g) checks:
- [ ] **(g) "No existing assertion changes" may contradict a listed Case.** The Case for `UNRESTORED` says "The run's own hold line and the record's say it once, not twice", which changes how the hold for `UNRESTORED` is emitted and keyed. Existing tests pin that path: `template/tests/test_signoff_session_outcome.py:717` (`self.assertEqual(hold.held(d), hold.UNRESTORED)`) and `:360` (the `Repair {SUMMARY.md}` line). If the record's hold takes over or merges the run's `UNRESTORED` hold, (g) will be broken, or Do will bend the design to keep it. The brief should say which of the two wins.
- [ ] **Two parts of (f) are vague.** "reads as today, from that run and from another shell": "as today" isn't pinned to a state value or exit code, and a bundle mid-session from another shell can read differently depending on timing. Name the expected `pdca status` output, for example the pre-session state, so the check can be falsified.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — **The operator line is wrong when `SUMMARY.md` was moved aside and the record cannot be removed (low severity, P3).** `_record_stays` (`template/src/pdca_harness/flow.py:229-231`) prints one text for both `PUT_BACK` and `REASSEMBLE`.. Deferred, not addressed here: 16 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 10 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

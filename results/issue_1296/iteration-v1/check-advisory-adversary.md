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

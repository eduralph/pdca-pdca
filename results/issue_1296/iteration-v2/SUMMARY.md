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
- T3 runtime: render/update-compat + offline driver suites: fail — root suite FAILED (rc 1), driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review the persistent sign-off record that keeps a bundle held when the driver dies before checking §9 or cannot restore it.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the exception to criterion (g). The requirement to preserve existing assertions conflicts with replacing a clean gate-run record with a sign-off record that survives the killed session (`brief.md:12`, `brief.md:38`, `template/tests/test_unfinished_gate_run.py:1218`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the real CLI reported `COMPLETE` instead of `HELD` for killed single and batch sessions, the mode-000 bundle, and unrestored §9 (`template/tests/test_unfinished_signoff.py:241`, `template/tests/test_unfinished_signoff.py:338`, `template/tests/test_unfinished_signoff.py:448`). |
| C3 Change | PASS | Both sign-off entry points establish the durable comparison before offering a session, covering the driver-exit window identified in the brief (`template/src/pdca_harness/flow.py:947`, `template/src/pdca_harness/flow.py:4547`). |
| C4 Verification (red→green) | PASS | All four focused regressions passed after restoring the patch as a non-root user. The broader local rerun passed all 188 tests, and the frozen gate passed both affected modules (`gate-logs/C4-verify.log:10`, `template/tests/test_unfinished_signoff.py:338`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | P2 — Stop decision application under both names when either record for the same bundle cannot be removed. In both alias orderings, an unlink failure left the alias record in place while the real name consumed the shared decision and reached `DISCONTINUED` (`template/src/pdca_harness/flow.py:4563`, `brief.md:37`, `brief.md:39`). |
| T1 Structure | PASS | The regression suite reuses the gate-run fixture, kills a real CLI child, and queries the resulting state in fresh processes (`template/tests/test_unfinished_signoff.py:41`, `template/tests/test_unfinished_signoff.py:241`, `template/tests/test_unfinished_gate_run.py:584`, `gate-logs/C5-prod-path.log:10`). |
| T2 Shape | PASS | The changed docs passed local lint, site rendering, link checks, and ADR index checks. Both frozen docs runs also passed (`.github/workflows/docs-check.yml:34`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to require a clean full rendered-suite run at sign-off. The frozen rendered case failed after lane-0 worktree creation failed, the frozen offline driver suite passed, and the isolated case passed in both source and rendered trees (`gate-logs/T3-suite.log:2148`, `gate-logs/T3-suite.log:5987`, `template/tests/test_flow_forged_sibling_publish.py:1384`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit to its required publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and rejected work for the remaining touched paths. The brief records path-based triage for three source files and ADR-0025, but the one-commit snapshot has no history to corroborate it and the audit does not name every changed path (`brief.md:48`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether §9-only persistence is sufficient when the driver also fails to reopen a hidden §6 row. A readable, unchanged §9 leaves the later run free to proceed with that row still outside C6's view (`template/tests/test_unfinished_signoff.py:467`, `docs/design/adr/0025-a-session-outcome-is-never-believed.md:76`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue #1296, sign-off window

**Result:** the main claim holds. I could not get a forged §9 accept believed after a killed driver. One case fails criterion (d) as written, and needs a human decision. The other findings are low severity.

## Findings

- NEEDS-HUMAN [human] — **Criterion (d) fails for one kind of `UNRESTORED`, and the next `pdca flow` then accepts the bundle.** (d) says that after a sign-off that ended `UNRESTORED`, "a later process reads `HELD`".
  - **Failing case (run with the real CLI):** the session puts the open §6 row inside a code fence, writes `accept` into `signoff-decision`, then does `chmod 400 SUMMARY.md` and `chmod 500` on the bundle. The live run refuses it: `reopen_hidden_rows` raises (`template/src/pdca_harness/flow.py:269`), the run says "Repair … by hand" and exits 1. A new process then reads `AWAITING_SIGNOFF`. Once the modes are restored, `pdca flow 7 --no-publish` applies the accept with no session and reads `COMPLETE`, with the row still `- [ ]` in its fence.
  - **Cause:** `window.close(keep=True)` (`flow.py:311`) keeps the record, but the record covers §9 alone, and §9 is unchanged. So it holds nothing.
  - **The tests pin this:** `template/tests/test_unfinished_signoff.py:467-481` asserts `AWAITING_SIGNOFF` here, so the green C4 does not show (d) for this case.
  - **Why a human:** the brief conflicts with itself. (d) wants `HELD`; "What is compared" (§9 "and nothing else") and (i) (released once §9 is as it was) want the opposite. Either a refused session's record holds until it is released, or (d) is narrowed to §9 damage. The outcome was the same before the patch, so this is an unmet criterion, not a regression. ADR-0025:76-77 lists it as open ("or could not").

- NEEDS-HUMAN [human] — **Criterion (g), "No existing assertion changes", is not met.** The patch rewrites an assertion of #1294's suite (`template/tests/test_unfinished_gate_run.py:1217-1220`). It required no record after a killed sign-off session, and now requires a `sign-off` record. I think the change is unavoidable, since this slice exists to leave that record, and the new assertion is not weaker. (g) should be waived explicitly, not reported as met.

- NEEDS-HUMAN [impl] — **Two statements in the docs are wrong for the shipped behaviour (P3).**
  - `docs/05-check.md:1814-1816` says without exception that after a failed put-back "later commands hold the bundle too", and ADR-0025:42-43 says the same. The first finding is a counterexample. The ADR's own "stay open" list (line 77) contradicts its line 43.
  - `docs/05-check.md:769-771` says the next `pdca flow` applies the session's decision, then tells the operator to "read §6 yourself before you accept". With a hidden row and `accept` in `signoff-decision`, there is no such moment. I killed the driver in that state, and the next `pdca flow` went straight to `COMPLETE` with no session. The advice has to be to read §6, or remove `signoff-decision`, before re-running `pdca flow`.

- NEEDS-HUMAN [impl] — **One way out in the hold line cannot work when §9 was unreadable before the session (P3, rare).** `_section_9` reports a difference for any readable `SUMMARY.md` when the record has no §9 digest (`template/src/pdca_harness/unfinished.py:301-303`). `_ways_out_of_signoff` still offers "put §9 of SUMMARY.md back as the driver assembled it" (`unfinished.py:1089`).
  - **Failing case:** with the suite's own `READ_NO_SUMMARY` driver, `SUMMARY.md` was byte for byte what the driver assembled, and the bundle still read `HELD` with that advice. Only moving the file away or deleting the record releases it. The test for this case (`test_unfinished_signoff.py:327-331`) checks the reason, not the ways out.

- NEEDS-HUMAN [impl] — **Half of the "What is compared" case has no test that can fail (P3).** I removed `_around(lines)` from `signoff_digest` (`template/src/pdca_harness/signoff.py:549`), so that only §9's own lines count. All 33 new tests still pass, and so do the other sign-off suites and `test_unfinished_gate_run` (253 tests in all).
  - **Uncovered input:** §9's lines unchanged but the heading after it renamed. The live run moves such a file aside, so a killed run must hold it. The shipped code is correct here (see the fuzzing below). A small test comparing `signoff_digest` equality with `put_back_signoff(...) is False` would pin it.

## Notes, no action asked

- **A sign-off command that cannot start still uses up a gate run's leftover record.** With a killed gate run's row still alive and `[leaves.signoff].argv` naming a missing program, `pdca flow` opened the window, failed to launch, and closed it (`flow.py:4547-4562`). No record was left, and the `patch.diff` the old row planted afterwards was not held. An interrupt before the session does put that record back. The pre-fix tree ends the same way, so this is not a regression, and it is close to #1289.
- **The red T3 row is not explained in `check-gates.json`.** The failure is `test_m1_a_beat_queued_behind_a_on_its_slot_never_starts`, in the rendered root suite only. The same test passed in the driver suite of that gate run. The log shows `worktree: could not create … checkout.pdca-wt-l0` first, in code this patch does not touch. I ran the test 84 times on each tree from `template/tests`, 72 of them under load, with no failure. That points to an environment fault, but I did not reproduce it or run the rendered suite.

## Attempted, could not refute

- **Red to green:** I re-ran it on copies of the target. With the fix, 33 of 33 pass. Without it there are 50 failures and 2 errors. (a), (b) and (d) go red on `'COMPLETE' != 'HELD'`, through the real CLI and a real SIGKILL. Many of the other red results are only "want one record", so they show that a record is missing, not that a forged accept is believed.
- **Digest against live comparison:** 373,764 random before/after pairs, with fences, comments, doubled headings, CR and Unicode line breaks. There was no disagreement with `put_back_signoff`, and no pair where §9 compared equal but a new outcome counted.
- **Other mutations:** four more were all caught: any `OSError` read as absent, no undo on interrupt, `beside` ignored, and the answer of `window.close()` ignored.
- **A bundle and a link to it, with a record that cannot be removed:** in both orders nothing is applied under either name, and the run exits 1.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue #1296 (unfinished sign-off holds the bundle)

Two lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Line numbers are those of the patched tree at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — **A bundle the batch leaves out keeps the wave running until the pass budget is spent, and the run then gives the wrong reason (P3).** `template/src/pdca_harness/flow.py:4548` and `:4570` add the bundle to `unsettled`. `:4459`, `:4470` and the `pending` filter then skip it. But the wave's exit test, `all(state.state(d) in _TERMINAL or _settled(d) …)`, only looks at `_settled` (`flow.py:841`), and `_settled` knows nothing of `unsettled`. The bundle stays `AWAITING_SIGNOFF`, so the loop runs idle passes up to `max_passes`. Then `_warn_abandoned` (`flow.py:4580`) names the bundle under "pass budget exhausted … raise [driver].max_passes", which is the wrong reason and the wrong fix. The record line already said why the bundle was left out. Gate-run bundles that #1294 left unsettled already behaved this way; this patch extends it to every sign-off whose record cannot be written or removed. `test_a_batch_goes_on_without_one_that_cannot_be_recorded` passes `--max-passes 3` and never checks stderr for that line, so the test hides the problem. Fix: treat `d.name in unsettled` as settled in the exit test and in the `_warn_abandoned` filter, and assert in that test that the budget line is absent.
- NEEDS-HUMAN [impl] — **A bundle and a link to it, when the shared record is judged clean but cannot be removed (unverified edge).** The link's window takes no record of its own (`unfinished.py:828`). Its `close()` falls back to `found(self.d)` (`unfinished.py:704-706`), and its `stuck` stays empty. Two outcomes are possible:
  - `found` returns `None` for a judged record where nothing differs. Then `_close_signoff` (`flow.py:222-233`) returns `PUT_BACK` for the link name, and `_drive_wave` hands it to `_apply_decision`. That breaks the brief's Case "judged clean but the record cannot be removed → nothing of the session is applied", unless the later `settle` refuses the write.
  - `found` returns a note. Then the link name goes to `_unrestored` with the wrong cause, "§9 cannot be shown to read as it did", while the real name reads `UNSETTLED`.

  `test_both_names_stay_held_where_section_9_could_not_be_put_back` covers `UNRESTORED` for the pair, but no test covers the pair with a stuck record. Fix: let a window that holds no records of its own copy the `stuck` and `_said` of the window it defers to (`beside`), and add a test for the pair with a record that cannot be removed.

## Checked and clean

- **Batch with no bundles left:** `leaves.run_signoff_batch` returns at once for an empty list (`leaves.py:8095`), so no session opens.
- **`_isolate` result:** in the batch it returns `None` for a held bundle, and `applied == UNSETTLED` handles that correctly.
- **`_unrestored` never raises:** `unfinished.found` catches everything (`unfinished.py:613-631`), so `_put_back_all` still never raises.
- **Unreadable `SUMMARY.md`:** a `UnicodeDecodeError` from `_section_9` is caught by `found` and counts as held. That is fail-closed, as the rubric asks.
- **`signoff_digest`:** `json.dumps` escapes non-ASCII by default, so `.encode("ascii")` is safe. `_around` returns only lists and ints, which `json.dumps` can serialise.
- **Undo on interrupt:** `_open_signoff` undoes the windows it already opened on a `BaseException` before re-raising. That meets the partial-state rule.
- **Reuse:** moving the `O_NONBLOCK` opener into one helper, `_at_once`, used by `_live` and `_section_9`, is a good dedup. I found no other duplicated logic.

## Gate evidence (no finding against this diff)

T3 reads `fail`, but neither failure points at this patch:

- `test_render_and_run.test_render_then_slice` failed after `overloaded_error 529` and spent retries, which is a transient API error.
- `test_flow_forged_sibling_publish…test_m1_a_beat_queued_behind_a_on_its_slot_never_starts` failed in the root suite's run of the rendered copy: the worktree could not be created. The same test passed in the offline driver suite on the same tree (`Ran 4638 tests … OK`).

Rerun T3 before sign-off to confirm.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the exception to criterion (g). The requirement to preserve existing assertions conflicts with replacing a clean gate-run record with a sign-off record that survives the killed session (`brief.md:12`, `brief.md:38`, `template/tests/test_unfinished_gate_run.py:1218`).
- [ ] C5 Causal adequacy — P2 — Stop decision application under both names when either record for the same bundle cannot be removed. In both alias orderings, an unlink failure left the alias record in place while the real name consumed the shared decision and reached `DISCONTINUED` (`template/src/pdca_harness/flow.py:4563`, `brief.md:37`, `brief.md:39`).
- [ ] T3 Runtime — Decide whether to require a clean full rendered-suite run at sign-off. The frozen rendered case failed after lane-0 worktree creation failed, the frozen offline driver suite passed, and the isolated case passed in both source and rendered trees (`gate-logs/T3-suite.log:2148`, `gate-logs/T3-suite.log:5987`, `template/tests/test_flow_forged_sibling_publish.py:1384`).
- [ ] T5 Judgment — Confirm merged and rejected work for the remaining touched paths. The brief records path-based triage for three source files and ADR-0025, but the one-commit snapshot has no history to corroborate it and the audit does not name every changed path (`brief.md:48`).
- [ ] Validation — fitness-to-purpose — Decide whether §9-only persistence is sufficient when the driver also fails to reopen a hidden §6 row. A readable, unchanged §9 leaves the later run free to proceed with that row still outside C6's view (`template/tests/test_unfinished_signoff.py:467`, `docs/design/adr/0025-a-session-outcome-is-never-believed.md:76`).
- [ ] **Criterion (d) fails for one kind of `UNRESTORED`, and the next `pdca flow` then accepts the bundle.** (d) says that after a sign-off that ended `UNRESTORED`, "a later process reads `HELD`".
- [ ] **Criterion (g), "No existing assertion changes", is not met.** The patch rewrites an assertion of #1294's suite (`template/tests/test_unfinished_gate_run.py:1217-1220`). It required no record after a killed sign-off session, and now requires a `sign-off` record. I think the change is unavoidable, since this slice exists to leave that record, and the new assertion is not weaker. (g) should be waived explicitly, not reported as met.
- [ ] **Two statements in the docs are wrong for the shipped behaviour (P3).**
- [ ] **One way out in the hold line cannot work when §9 was unreadable before the session (P3, rare).** `_section_9` reports a difference for any readable `SUMMARY.md` when the record has no §9 digest (`template/src/pdca_harness/unfinished.py:301-303`). `_ways_out_of_signoff` still offers "put §9 of SUMMARY.md back as the driver assembled it" (`unfinished.py:1089`).
- [ ] **Half of the "What is compared" case has no test that can fail (P3).** I removed `_around(lines)` from `signoff_digest` (`template/src/pdca_harness/signoff.py:549`), so that only §9's own lines count. All 33 new tests still pass, and so do the other sign-off suites and `test_unfinished_gate_run` (253 tests in all).
- [ ] **A bundle the batch leaves out keeps the wave running until the pass budget is spent, and the run then gives the wrong reason (P3).** `template/src/pdca_harness/flow.py:4548` and `:4570` add the bundle to `unsettled`. `:4459`, `:4470` and the `pending` filter then skip it. But the wave's exit test, `all(state.state(d) in _TERMINAL or _settled(d) …)`, only looks at `_settled` (`flow.py:841`), and `_settled` knows nothing of `unsettled`. The bundle stays `AWAITING_SIGNOFF`, so the loop runs idle passes up to `max_passes`. Then `_warn_abandoned` (`flow.py:4580`) names the bundle under "pass budget exhausted … raise [driver].max_passes", which is the wrong reason and the wrong fix. The record line already said why the bundle was left out. Gate-run bundles that #1294 left unsettled already behaved this way; this patch extends it to every sign-off whose record cannot be written or removed. `test_a_batch_goes_on_without_one_that_cannot_be_recorded` passes `--max-passes 3` and never checks stderr for that line, so the test hides the problem. Fix: treat `d.name in unsettled` as settled in the exit test and in the `_warn_abandoned` filter, and assert in that test that the budget line is absent.
- [ ] **A bundle and a link to it, when the shared record is judged clean but cannot be removed (unverified edge).** The link's window takes no record of its own (`unfinished.py:828`). Its `close()` falls back to `found(self.d)` (`unfinished.py:704-706`), and its `stuck` stays empty. Two outcomes are possible:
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
- [ ] C3 Change — Decide whether criterion (g) permits updating the existing empty-record assertion — keeping that expectation would conflict with the required replacement of a clean gate-run record by the sign-off record (`brief.md:12`, `brief.md:38`, `template/tests/test_unfinished_gate_run.py:1218`).
- [ ] C5 Causal adequacy — Decide whether the invariant also covers live status reads — a controlled §9 edit was ignored by the hold check while the lock was held and detected after release, so live status can still derive state from unjudged §9 (`brief.md:18`, `template/src/pdca_harness/unfinished.py:558`, `template/src/pdca_harness/state.py:566`, `docs/05-check.md:791`).
- [ ] T5 Judgment — Confirm merged and closed/rejected prior art by path for the shared recorder, Check guide, and existing gate-run tests — the supplied check names four other paths, and the one-commit snapshot cannot establish whether earlier work overlaps these changes (`brief.md:48`, `template/src/pdca_harness/unfinished.py:281`, `docs/05-check.md:766`, `template/tests/test_unfinished_gate_run.py:1218`).
- [ ] **A killed session can still get an accept past C6, by hiding a §6 row.** After a session, the live driver does two things: it restores §9, and it re-opens any §6 row the session moved out of C6's sight (`template/src/pdca_harness/flow.py:259`, `template/src/pdca_harness/signoff.py:580`). The new record covers only §9, so a killed driver loses the second step.
- [ ] **Success criterion (g), "No existing assertion changes", is not met.** `template/tests/test_unfinished_gate_run.py:1217-1220` replaces #1294's assertion that a killed sign-off session leaves no record (`(AWAITING_SIGNOFF, [])`) with one that expects a `sign-off` record. The old assertion contradicts this slice's design, so I see no way to keep it. The brief needs a waiver here rather than a rebuild. The two C4 red-leg failures in that file come only from this edited assertion, so they are not separate evidence for the fix.
- [ ] The patch changes an assertion that already existed, which goes against success criterion (g) ("No existing assertion changes"). The change is at `template/tests/test_unfinished_gate_run.py:1217-1220` (`NothingPlanted.test_nor_does_what_the_sign_off_session_that_follows_writes`, killed leg). The old check was `(AWAITING_SIGNOFF, [])`: no record left after the killed session. The new check says a `"sign-off"` record is left. C4-verify.log:24/36 shows this leg fails without the fix, so the edit is real and needed. It follows from the brief's own Case "a leftover record of a gate run … [is] replaced by the session's in one step". A session that is killed now always leaves its own record, so the old `[]` can no longer hold. Two parts of the brief conflict here, and the builder cannot settle that by iterating. A human should accept the narrowed assertion or re-scope (g).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — P2 — Stop decision application under both names when either record for the same bundle cannot be removed. In both alias orderings, an unlink failure left the alias record in place while the real name consumed the shared decision and reached `DISCONTINUED` (`template/src/pdca_harness/flow.py:4563`, `brief.md:37`, `brief.md:39`).; T3 Runtime — Decide whether to require a clean full rendered-suite run at sign-off. The frozen rendered case failed after lane-0 worktree creation failed, the frozen offline driver suite passed, and the isolated case passed in both source and rendered trees (`gate-logs/T3-suite.log:2148`, `gate-logs/T3-suite.log:5987`, `template/tests/test_flow_forged_sibling_publish.py:1384`).; **Two statements in the docs are wrong for the shipped behaviour (P3).**; **One way out in the hold line cannot work when §9 was unreadable before the session (P3, rare).** `_section_9` reports a difference for any readable `SUMMARY.md` when the record has no §9 digest (`template/src/pdca_harness/unfinished.py:301-303`). `_ways_out_of_signoff` still offers "put §9 of SUMMARY.md back as the driver assembled it" (`unfinished.py:1089`).; **Half of the "What is compared" case has no test that can fail (P3).** I removed `_around(lines)` from `signoff_digest` (`template/src/pdca_harness/signoff.py:549`), so that only §9's own lines count. All 33 new tests still pass, and so do the other sign-off suites and `test_unfinished_gate_run` (253 tests in all).; **A bundle the batch leaves out keeps the wave running until the pass budget is spent, and the run then gives the wrong reason (P3).** `template/src/pdca_harness/flow.py:4548` and `:4570` add the bundle to `unsettled`. `:4459`, `:4470` and the `pending` filter then skip it. But the wave's exit test, `all(state.state(d) in _TERMINAL or _settled(d) …)`, only looks at `_settled` (`flow.py:841`), and `_settled` knows nothing of `unsettled`. The bundle stays `AWAITING_SIGNOFF`, so the loop runs idle passes up to `max_passes`. Then `_warn_abandoned` (`flow.py:4580`) names the bundle under "pass budget exhausted … raise [driver].max_passes", which is the wrong reason and the wrong fix. The record line already said why the bundle was left out. Gate-run bundles that #1294 left unsettled already behaved this way; this patch extends it to every sign-off whose record cannot be written or removed. `test_a_batch_goes_on_without_one_that_cannot_be_recorded` passes `--max-passes 3` and never checks stderr for that line, so the test hides the problem. Fix: treat `d.name in unsettled` as settled in the exit test and in the `_warn_abandoned` filter, and assert in that test that the budget line is absent.; **A bundle and a link to it, when the shared record is judged clean but cannot be removed (unverified edge).** The link's window takes no record of its own (`unfinished.py:828`). Its `close()` falls back to `found(self.d)` (`unfinished.py:704-706`), and its `stuck` stays empty. Two outcomes are possible:. Deferred, not addressed here: 14 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 10 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

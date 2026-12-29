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

Review of #1296, which makes the sign-off hold survive driver death or failed restoration so a session-written §9 outcome cannot decide the bundle.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the prior-art disposition for the docs page, CLI, record module, and test paths. The brief records a later GitHub pass without mapping its results to those paths, and the one-commit target cannot corroborate the disposition (`brief.md:48`, `brief.md:82`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the killed driver left the forged outcome reading `COMPLETE` in single and batch flow and after restoring access to the mode-000 bundle. The failed-restoration cases also exposed the missing durable hold (`template/tests/test_unfinished_signoff.py:446`, `template/tests/test_unfinished_signoff.py:586`, `template/tests/test_unfinished_signoff.py:715`). |
| C3 Change | NEEDS-HUMAN | Decide whether to waive criterion (g) for the one changed assertion. The old expectation of no record conflicts with the required replacement of a clean gate record by the session record (`template/tests/test_unfinished_gate_run.py:1217`, `brief.md:12`, `brief.md:38`, `brief.md:80`). |
| C4 Verification (red→green) | PASS | Five selected cases produced ten pre-fix assertion failures and all 170 sign-off and gate-run tests passed locally after restoring the patch, matching the frozen green leg (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:112`, `gate-logs/C4-verify.log:2281`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | P2. Keep the bundle stopped under both names for the entire run. In a six-entry batch with the names in different chunks, an injected unlink refusal left the alias record in place while the real name consumed the first session’s decision and reached `DISCONTINUED` (`template/src/pdca_harness/flow.py:4606`, `template/src/pdca_harness/flow.py:4629`). |
| T1 Structure | PASS | The driver still owns the outcome transition, and the new sign-off tests exercise the production package through the shared CLI fixture (`template/src/pdca_harness/flow.py:1009`, `template/tests/test_unfinished_signoff.py:45`, `gate-logs/C5-prod-path.log:10`). |
| T2 Shape | PASS | Independent docs lint, the 82-page render and internal-link audit, the tracked relative-link and ADR checks, and `git diff --check` passed (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The frozen render and update-compat suite ran 62 tests successfully, and the offline driver suite reported 4,658 tests with five skips. The local workflow and guard tests also passed (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3891`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution gate defers its substantive audit to publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | P2. Extend rollback through the handoff to the session. A SIGINT after the windows opened but before session invocation started no session, left two sign-off records, and lost the prior gate record. The current interrupt test exercises the opener (`template/src/pdca_harness/flow.py:4609`, `template/tests/test_unfinished_signoff.py:1045`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether §9-only recovery is acceptable after SIGKILL. A session can leave an open §6 row where C6 cannot see it, allowing a queued accept on the next flow (`docs/05-check.md:766`, `docs/design/adr/0025-a-session-outcome-is-never-believed.md:80`). |

Both additional reproductions ran against the patched disposable target. For the chunk boundary, I used `issue_1` as a link to `issue_7`, inserted four awaiting-sign-off bundles between them, and ran `pdca flow 1 2 3 4 5 7 --no-publish --max-passes 1` with the suite’s record-removal fault injection for `issue_1`. Only the first session wrote a decision. For the handoff, I used bundles 7 and 8 with a clean leftover gate record for 7 and delivered SIGINT at the batch caller’s next line after `_open_signoff` returned. The session marker stayed absent and the two records on disk were sign-off records instead of the original gate record.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue #1296, round 4

**Verdict: I tried to refute the fix and could not.** The red→green proof is genuine, and I found no build work.
Three items need a human. The first two were reserved for this sign-off by the iteration 3 carry-forward.

## For the human

- NEEDS-HUMAN [human] — **After a driver kill, following the hold line's first way out can lose an open §6 row and end in `COMPLETE`.** This is the "row hidden by a session whose driver was KILLED" question that was left for you, with one new fact: the printed line leads there.
  - Case 1, reproduced with the real CLI: the session moves the open §6 row into §9 and writes `signoff-decision: accept`, then the driver gets SIGKILL. The bundle reads `HELD`, and the line's first way out is "put §9 of SUMMARY.md back as the driver assembled it" (`template/src/pdca_harness/unfinished.py:1181`). Doing that deletes the only copy of the row in `SUMMARY.md`. The next `pdca flow 7` opens no session, applies the accept, and the bundle reads `COMPLETE` with nobody having cleared the row.
  - Case 2, also reproduced: the session puts a fence around the row and leaves §9 alone. The bundle is never held (`unfinished.py:331-333`), and the next flow reads `COMPLETE`.
  - The brief limits the record to §9, and `docs/05-check.md:767-772` and ADR-0025 (`docs/design/adr/0025-a-session-outcome-is-never-believed.md:80-81`) document the gap. The hold line itself does not mention §6 rows. Decide whether to accept this as documented, add a §6 warning to that line, or open a follow-up issue.
- NEEDS-HUMAN [human] — **Success criterion (g), "No existing assertion changes", is not met as written.** `template/tests/test_unfinished_gate_run.py:1217-1220` used to assert that no record is left after a killed session. It now asserts one with window `sign-off`. The change follows from the brief's own Case (a leftover record is replaced by the session's), and it is the only existing assertion changed. The waiver is yours to give.
- NEEDS-HUMAN [human] — **ADR-0026 now disagrees with the code on one rule (P3, docs only).** `docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:52` says "If nothing differs, the bundle is not held". A record marked `unrestored` holds as long as a `SUMMARY.md` is there, whatever it reads (`template/src/pdca_harness/unfinished.py:332-334`), as iteration 3 asked for. The patch updates ADR-0025 and `docs/05-check.md` only, which is all the brief's Docs field lists. Decide whether to add a sentence to ADR-0026 here or in a follow-up issue.

## Noted, no action needed for this round

- One mutation shows a small test gap. At `template/src/pdca_harness/flow.py:265`, replacing `after = after if now == PUT_BACK else now` with `after = now` leaves all 53 new tests green. In the bundle-plus-link case I ran, the only effect was extra "sign-off recorded no decision" lines; the final states were the same. The shipped code is right.

## What I tried

- **Red→green, re-run in a scratch copy.** With the fix, 53 of 53 new tests pass. With the five production files reverted, I get the gate's result: 108 failures and 1 error, with 50 of the 53 tests red.
  - The forged-accept tests, (a) and the shut-bundle leg of (b), fail on `'COMPLETE' != 'HELD'`. The tests for (d) fail on assertions too.
  - The three tests that pass without the fix are `test_both_go_on_where_the_summary_was_moved_aside`, `test_it_leaves_no_record_and_the_run_goes_on` and `test_one_that_does_hold_opens_no_session`. They are regression guards, and the brief requires only (a), (b) and (d) to fail.
  - The driver is the real CLI in its own process and is really killed, so this is the production path.
- **Weak tests.** I ran 26 mutations of `flow.py`, `unfinished.py`, `hold.py` and `signoff.py` against the new test file, and 23 were caught. Of the other three, one is the gap above, and one (the stub sign-off's leftover record) is caught by `test_unfinished_gate_run`. The third drops the default for a record without the `unrestored` key; the shipped code handles that case.
- **The digest against the live comparison** (`template/src/pdca_harness/signoff.py:543`). About 825,000 generated `SUMMARY.md` pairs, with stray fences, comments, doubled headings and moved rows, gave no case where the two disagree. In none did the digest still differ once §9 was put back and the hidden rows were reopened.
- **The three iteration 3 fixes.** Each has a test that passes: a hidden row after `UNRESTORED`, an interrupt before registration, and an unexpected exception for one bundle of a batch. Mutations of the hidden-row marking and of the interrupt rollback turned tests red. I did not mutate the exception handler.
- **Other cases, all of which failed closed:**
  - a bundle and its link in different sign-off chunks, with an immutable record and with an unwritable bundle;
  - a session that deletes the whole records directory, forges an accept and makes the bundle unwritable, with the driver alive;
  - a session that deletes the bundle.
- **An accept forged while the session is still open in a live run** reads `COMPLETE` from another shell. That is ADR-0026's stated rule (`:43-45`), and criterion (f) promises otherwise only "with nothing written to §9 yet", so I do not count it as a defect.

I did not re-run the full driver and root suites. For those I rely on `gate-logs/T3-suite.log` (4658 driver tests OK, root suite OK).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1296 (unfinished sign-off holds the bundle)

Two lenses: correctness bugs the patch introduces, and reuse, simplification and efficiency. All `path:line` references point at the patched tree under `$PDCA_TARGET`.

I checked these and found them sound:

- **Digest matches the live comparison.** `signoff_digest` (`template/src/pdca_harness/signoff.py:543-550`) covers `_around` plus §9's own lines. Those are the same inputs `put_back_signoff` uses (`signoff.py:553-577`). Both sides read the file with universal newlines (`_signoff_before` uses `read_text`; `_section_9` uses `open(..., encoding=...)`), so a CRLF file cannot make them disagree. `test_what_differs_is_exactly_what_the_run_itself_would_put_back` covers both sides, including the heading edits that the iteration-v2 finding said nothing could catch.
- **Unreadable is not absent.** `_section_9` (`template/src/pdca_harness/unfinished.py:293-306`) treats only `FileNotFoundError` as "no §9". A directory, a FIFO (opened with `O_NONBLOCK` and rejected by `fstat`) or an `EACCES` all raise and so hold the bundle. `_against` (`unfinished.py:556-571`) now loads the record even when the bundle is gone, but keeps `[_GONE]` if the load fails.
- **Interrupt before registration** (carry-forward item 2). `open_window` adds the window to `opened` before its first `_take` (`unfinished.py:~883`). `_take` registers `_OPEN` before `_save`. `_open_signoff` undoes every opened window on any `BaseException` (`template/src/pdca_harness/flow.py:207-228`). `undo()` is safe to call twice: a window already undone has an empty `_open`, and a write that failed only rewrites `was` or unlinks with `missing_ok`.
- **Batch isolation** (carry-forward item 3). `_open_each` (`flow.py:231-263`) catches `Exception` per bundle group, prints a line under each name and adds every name to `unsettled`. `BaseException` still escapes to the rollback. An empty chunk reaches `run_signoff_batch`, which returns at once on an empty list (`leaves.py:8095`).
- **Idle passes and wrong budget line** (iteration-v2 P3). Fixed by the `left()` predicate in `_drive_wave` (`flow.py:~4497`). It is used in both `_warn_abandoned` filters and in the wave's exit test.
- **No new raise in `_put_back_all`.** `_only_section_9` runs only inside `_mark_unrestored`'s `try`. `held_too` goes through `found`, which never raises. The `stuck` branch's prints are suppressed. `one.window` is only read after `stays` is non-empty, which cannot happen for a stub (`window is None`).

## Findings

- **P3, comment does not match the code.** `template/src/pdca_harness/flow.py:257` says "§9 is put back under each [name], as the session can have made a link lead elsewhere". But the loop stops at the first `UNRESTORED` (`flow.py:266-267`), so later names are never tried. The result is still fail-closed: every name goes through `_unrestored` at `flow.py:285`, so each name is held. The only issue is that the docstring promises a put-back that does not happen once one name fails. Either remove the `break` (the per-name call is cheap and never raises) or reword the docstring. This is not a NEEDS-HUMAN item.
- **P3, gone-bundle lines change for every window, not just sign-off.** `template/src/pdca_harness/unfinished.py:562-571`: `_against` now runs `_load(raw)` even when the bundle path is absent. A gone bundle's `Held` therefore carries the record's `window` and `judged`. `_line` (`unfinished.py:1188`) then uses the window's own words instead of `_ANY`. For a gate-run, Do or sizer record that is judged and gone, the line also switches to "found nothing wrong in … Since then,". The hold itself is unchanged and the new wording is arguably more accurate. Still, this changes what operators see for #1294/#1295 windows, and no new test pins the wording for those windows. It stays inside the brief's limit on edits to the record's judging ("only if a leg needs it"), because `_note`'s `unrestored` text for a gone bundle depends on it. It is noted here so the build notes can confirm that reason. This is advisory only.
- **Reuse and simplification: nothing to raise.** The patch uses the existing helpers throughout: `_real`, `may_write_all`, `found` (via `held_too`), `_note` and `_at_once` (factored out of `_live`, `unfinished.py:279-282`). It also replaces the old per-chunk `may_write` and `_signoff_before` pairing with one `_open_signoff` that both the single-session path and the batch path call. `hidden_rows` was split out of `reopen_hidden_rows` (`signoff.py:~580`) so that `only_signoff_differs` does not copy it. I found no duplicated logic and no hot-path cost: `Window.close` calls `_held()` again only in the rare unrestored or held branch.

I found no correctness bug that needs a human decision. The changed assertion at `test_unfinished_gate_run.py:1217-1220` ((g)) is already for the human to waive at sign-off, so I have not raised it again.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm the prior-art disposition for the docs page, CLI, record module, and test paths. The brief records a later GitHub pass without mapping its results to those paths, and the one-commit target cannot corroborate the disposition (`brief.md:48`, `brief.md:82`).
- [x] C3 Change — Decide whether to waive criterion (g) for the one changed assertion. The old expectation of no record conflicts with the required replacement of a clean gate record by the session record (`template/tests/test_unfinished_gate_run.py:1217`, `brief.md:12`, `brief.md:38`, `brief.md:80`).
- [x] C5 Causal adequacy — P2. Keep the bundle stopped under both names for the entire run. In a six-entry batch with the names in different chunks, an injected unlink refusal left the alias record in place while the real name consumed the first session’s decision and reached `DISCONTINUED` (`template/src/pdca_harness/flow.py:4606`, `template/src/pdca_harness/flow.py:4629`).
- [x] T5 Judgment — P2. Extend rollback through the handoff to the session. A SIGINT after the windows opened but before session invocation started no session, left two sign-off records, and lost the prior gate record. The current interrupt test exercises the opener (`template/src/pdca_harness/flow.py:4609`, `template/tests/test_unfinished_signoff.py:1045`).
- [x] Validation — fitness-to-purpose — Decide whether §9-only recovery is acceptable after SIGKILL. A session can leave an open §6 row where C6 cannot see it, allowing a queued accept on the next flow (`docs/05-check.md:766`, `docs/design/adr/0025-a-session-outcome-is-never-believed.md:80`).
- [x] **After a driver kill, following the hold line's first way out can lose an open §6 row and end in `COMPLETE`.** This is the "row hidden by a session whose driver was KILLED" question that was left for you, with one new fact: the printed line leads there.
- [x] **Success criterion (g), "No existing assertion changes", is not met as written.** `template/tests/test_unfinished_gate_run.py:1217-1220` used to assert that no record is left after a killed session. It now asserts one with window `sign-off`. The change follows from the brief's own Case (a leftover record is replaced by the session's), and it is the only existing assertion changed. The waiver is yours to give.
- [x] **ADR-0026 now disagrees with the code on one rule (P3, docs only).** `docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:52` says "If nothing differs, the bundle is not held". A record marked `unrestored` holds as long as a `SUMMARY.md` is there, whatever it reads (`template/src/pdca_harness/unfinished.py:332-334`), as iteration 3 asked for. The patch updates ADR-0025 and `docs/05-check.md` only, which is all the brief's Docs field lists. Decide whether to add a sentence to ADR-0026 here or in a follow-up issue.
- [x] **How a hold left by a dead driver is cleared, including a `pdca signoff` typed after the driver died, is unsaid.** Legs (a), (b) and (d) only say the bundle reads `HELD` and a line names `SUMMARY.md`. The default rule says only that the line "names the record". The brief never says what the human does next, or what each way out leads to:
- [x] **A sign-off session that outlives the SIGKILLed driver is unsaid.** The interactive sign-off leaf is spawned *without* a new session (`template/src/pdca_harness/progress.py:334-350`: "The interactive leaves … are NOT sessionized"; `leaves.run_signoff` → `_invoke`, `template/src/pdca_harness/leaves.py:7873`). So a SIGKILL sent to the driver's pid only leaves the session process running and still able to write §9. Leg (f) covers "a session open in a live run". Leg (c) says a killed session whose §9 is untouched "is not held". Nothing covers a later process that judges the record *while the orphaned session still runs*. That process finds §9 clean, reads "not held" (or removes the record), and the orphan then writes `accepted`. The invariant says §9 is not evidence "in this run or any later one, until that comparison is made and clean". This contradicts it unless the brief says one of three things:
- [x] **The record's own states can only be checked against a module that does not exist on the target yet, so their coverage rests on the default rule alone.** `dependency-state.json` gives 1294 as `PLANNED`. The target has no `unfinished.py` in `template/src/pdca_harness/`, no `template/tests/test_unfinished_gate_run.py` (the fixture the brief says to import), and no ADR-0026. The brief also reads its lines at `4ce2f8c` (with #1129), while the target is `02a45db`. Only one leftover-record cell is listed: a record "that holds nothing" (gate run or Do). These cells fall to the default rule: a leftover record that still holds, an earlier sign-off record from another killed run, a record that cannot be read, a lock held by a dead pid. That is fine as long as Do does not need a policy per cell. The human should confirm that "held, line names the record" is really what is wanted when a *gate-run* record that holds meets a sign-off. The alternative is "no session is opened". The brief's single-flow path reaches the session only through `driver.run_issue(...) == AWAITING_SIGNOFF` (`template/src/pdca_harness/flow.py:1033`), and the batch path only through `queue.awaiting_signoff` (`:4390`). Whether either can see such a bundle depends on how 1294 wires `state.state` (`template/src/pdca_harness/state.py:513-521`, which today consults only the in-process `hold.held`).
- [x] **The tracker record is missing, so the problem statement can't be checked against the thread.** The bundle has no `notes.json` and no `sources/` directory, only `brief.md` and `dependency-state.json`. The brief leans on thread history: "the second attempt's C4 red leg failed `test_an_accept_a_session_wrote_itself` …", "(b) was reproduced at sign-off with the real CLI", "agreed with the human, 2026-12-26". It also tells Do to reuse `results/issue_1287/iteration-v2/patch.diff`, which lives in the harness instance and not in this bundle. I couldn't check any of these claims, or whether a maintainer constraint from the #1287 / #854 thread was left out. Before sign-off, confirm the bundle was fetched completely.
- [x] **The brief rests on code that doesn't exist yet on its target branch.** `Repo + branch target: eduralph/pdca-harness @ main`, and `Depends on: 1294`, which `dependency-state.json` lists as `"state": "PLANNED"`, so not landed. On `main` (`02a45db`) none of these exist: `template/src/pdca_harness/unfinished.py`, `template/tests/test_unfinished_gate_run.py` (the fixture the brief says to "Import … do not copy it"), and any ADR-0026 (no `0026` anywhere under `docs/` or `template/`). The brief needs all three: "Goal: open the record of unfinished beats, which the gate-run slice of #1287 brought". The brief also never says that #1294 *is* the gate-run slice. It names the slice only as "the gate-run slice of #1287", so the dependency id and the prerequisite in the text aren't explicitly the same thing. If 1294 is a different slice, this bundle strands. Even if they match, it can't be built until 1294 is COMPLETE and merged. The ordering note says nothing about rebasing the line citations onto 1294's merge commit.
- [x] **The line base hides an undeclared prerequisite.** "Lines are read at `4ce2f8c` (`main` @ `02a45db` plus #1129)". #1129 is open PR 1291 (per the brief's own prior-art line), and `git diff --stat 02a45db 4ce2f8c` shows 1462 insertions across 5 files. That diff doesn't touch `flow.py`, so the cited lines also hold on plain `main`. But #1129 / 1291 isn't in `Depends on` or `Stacks on`. Either declare it, or say the base is `main` and drop the mention of `4ce2f8c`.
- [x] **The scope has an open-ended escape hatch, and criterion (b) may set it off.** Out of scope lists "the record's format, location, lock and judging, unless a defect in them is found (then fix it here and say so)". The reuse note says the prior attempt's "`_compare` has the fault (b) names", and (b) is "Unreadable is not absent". If the unreadable-vs-absent judging lives in 1294's record module rather than in sign-off-specific code, then meeting (b) means changing 1294's judging. That is a second logical fix to another slice's module, and the ordering note itself says this module is shared with the Do slice (a declared conflict). The brief should say whether (b) is fixed in sign-off code only or in the shared judge, and if it's the shared judge, whether that belongs in 1294 instead.
- [x] **Several listed Cases have no item in the success criterion, so Check can't verify them.** None of (a)–(g) checks:
- [x] **(g) "No existing assertion changes" may contradict a listed Case.** The Case for `UNRESTORED` says "The run's own hold line and the record's say it once, not twice", which changes how the hold for `UNRESTORED` is emitted and keyed. Existing tests pin that path: `template/tests/test_signoff_session_outcome.py:717` (`self.assertEqual(hold.held(d), hold.UNRESTORED)`) and `:360` (the `Repair {SUMMARY.md}` line). If the record's hold takes over or merges the run's `UNRESTORED` hold, (g) will be broken, or Do will bend the design to keep it. The brief should say which of the two wins.
- [x] **Two parts of (f) are vague.** "reads as today, from that run and from another shell": "as today" isn't pinned to a state value or exit code, and a bundle mid-session from another shell can read differently depending on timing. Name the expected `pdca status` output, for example the pre-session state, so the check can be falsified.
- [x] size backstop — this slice is behaving oversized: patch is 164 KB (threshold 125 KB); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C3 Change — Decide whether criterion (g) permits updating the existing empty-record assertion — keeping that expectation would conflict with the required replacement of a clean gate-run record by the sign-off record (`brief.md:12`, `brief.md:38`, `template/tests/test_unfinished_gate_run.py:1218`).
- [x] C5 Causal adequacy — Decide whether the invariant also covers live status reads — a controlled §9 edit was ignored by the hold check while the lock was held and detected after release, so live status can still derive state from unjudged §9 (`brief.md:18`, `template/src/pdca_harness/unfinished.py:558`, `template/src/pdca_harness/state.py:566`, `docs/05-check.md:791`).
- [x] T5 Judgment — Confirm merged and closed/rejected prior art by path for the shared recorder, Check guide, and existing gate-run tests — the supplied check names four other paths, and the one-commit snapshot cannot establish whether earlier work overlaps these changes (`brief.md:48`, `template/src/pdca_harness/unfinished.py:281`, `docs/05-check.md:766`, `template/tests/test_unfinished_gate_run.py:1218`).
- [x] **A killed session can still get an accept past C6, by hiding a §6 row.** After a session, the live driver does two things: it restores §9, and it re-opens any §6 row the session moved out of C6's sight (`template/src/pdca_harness/flow.py:259`, `template/src/pdca_harness/signoff.py:580`). The new record covers only §9, so a killed driver loses the second step.
- [x] **Success criterion (g), "No existing assertion changes", is not met.** `template/tests/test_unfinished_gate_run.py:1217-1220` replaces #1294's assertion that a killed sign-off session leaves no record (`(AWAITING_SIGNOFF, [])`) with one that expects a `sign-off` record. The old assertion contradicts this slice's design, so I see no way to keep it. The brief needs a waiver here rather than a rebuild. The two C4 red-leg failures in that file come only from this edited assertion, so they are not separate evidence for the fix.
- [x] The patch changes an assertion that already existed, which goes against success criterion (g) ("No existing assertion changes"). The change is at `template/tests/test_unfinished_gate_run.py:1217-1220` (`NothingPlanted.test_nor_does_what_the_sign_off_session_that_follows_writes`, killed leg). The old check was `(AWAITING_SIGNOFF, [])`: no record left after the killed session. The new check says a `"sign-off"` record is left. C4-verify.log:24/36 shows this leg fails without the fix, so the edit is real and needed. It follows from the brief's own Case "a leftover record of a gate run … [is] replaced by the session's in one step". A session that is killed now always leaves its own record, so the old `[]` can no longer hold. Two parts of the brief conflict here, and the builder cannot settle that by iterating. A human should accept the narrowed assertion or re-scope (g).
- [x] C1 Spec — Confirm the exception to criterion (g). The requirement to preserve existing assertions conflicts with replacing a clean gate-run record with a sign-off record that survives the killed session (`brief.md:12`, `brief.md:38`, `template/tests/test_unfinished_gate_run.py:1218`).
- [x] T5 Judgment — Confirm merged and rejected work for the remaining touched paths. The brief records path-based triage for three source files and ADR-0025, but the one-commit snapshot has no history to corroborate it and the audit does not name every changed path (`brief.md:48`).
- [x] **Criterion (d) fails for one kind of `UNRESTORED`, and the next `pdca flow` then accepts the bundle.** (d) says that after a sign-off that ended `UNRESTORED`, "a later process reads `HELD`".
- [x] **Criterion (g), "No existing assertion changes", is not met.** The patch rewrites an assertion of #1294's suite (`template/tests/test_unfinished_gate_run.py:1217-1220`). It required no record after a killed sign-off session, and now requires a `sign-off` record. I think the change is unavoidable, since this slice exists to leave that record, and the new assertion is not weaker. (g) should be waived explicitly, not reported as met.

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
- By / date: Eduard Ralph / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 10 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (#1296): after a driver kill, an open §6 row the session hid is not seen, and the hold line's first way out (put §9 back) deletes a row that was moved into §9, so a queued accept can complete the bundle; the line should warn about §6 (`unfinished.py:1181`).
- Follow-up (#1296, two P2s): a bundle and a link to it in different sign-off chunks are not stopped under both names when a record cannot be removed (`flow.py:4606`, `:4629`); and a ^C between `_open_signoff` returning and the session starting leaves the sign-off records and loses the older one (`flow.py:4609`).
- Follow-up (#1296, docs): ADR-0026 `:52` ("If nothing differs, the bundle is not held") and `:65-74` do not cover the `unrestored` mark or a tick beside a sign-off record; docs 08 `:123`, 10 `:126` and 11 `:55` do not name the sign-off session.

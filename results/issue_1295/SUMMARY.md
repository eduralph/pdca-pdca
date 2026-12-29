# Result — issue 1295 / unfinished-do-or-sizer-holds-the-bundle

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the new test file, with the driver a child process that is really killed (SIGKILL) and every question asked in a new process:
  - (a) **Planted:** a builder plants `patch.diff` and later evidence in the bundle, and separately a sizer does. The bundle reads `HELD`; `pdca run` exits non-zero with a line that names the files, and changes nothing.
  - (b) **Nothing planted:** a driver killed in either window leaves a bundle that `pdca status <id>` shows as `PLANNED`, that the next `pdca run` builds, and that has no record once that run has driven it on. (What a killed builder leaves in the lane is as today, `docs/04-do.md`, "A driver killed while its builder ran".) That includes a Do killed after its sizer ended.
  - (c) **Seen but not put back:** after a Do refused with a planted file it could not take out, or an entry over the hold caps left changed, a later process reads `HELD` and names it.
  - (d) **Left on purpose:** a refused Do that leaves a planted Check or sign-off file in place reads `HELD`, where today it can read `COMPLETE`. Moving the file out releases it.
  - (e) **Another bundle's record:** an unconfined builder's Do is refused when another bundle's record appears or changes meanwhile (#1038's check). Its line says that a beat's record changed, not that the other bundle did. Its own record is not reported. The refusal itself is tested.
  - (f) A Do that ends normally leaves no record, and one whose builder is still running under a live driver is no hold. A builder that outlives its killed driver is no proof of life: the test keeps it waiting until after the read.
  - (g) An assertion that exists today changes only as listed under *Existing tests this changes*.
  - (h) **Release:** for each of (a), (c) and (d), once every named entry reads as recorded again (what appeared taken out, what changed or went restored), or the record is deleted, the bundle reads as its files say.

  (a), (c) and (d) fail without this change.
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

Review #1295, which keeps unfinished builder and sizer work from counting as bundle evidence after a killed driver or an incomplete cleanup.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief specifies observable outcomes for dirty and clean crashes, failed cleanup, and release, including a fresh-process check of whether Do runs again (`docs/04-do.md:1164`, `template/tests/test_unfinished_do.py:193`, `template/tests/test_unfinished_do.py:299`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, real SIGKILL cases read `COMPLETE` for both leaves and four refusal cases read `BUILT` or `PLANNED` where `HELD` was expected (`template/tests/test_unfinished_do.py:200`, `template/tests/test_unfinished_do.py:379`, `template/tests/test_unfinished_do.py:431`, `review-red.log`). |
| C3 Change | NEEDS-HUMAN | Confirm merged and closed/rejected work was checked by path for the newly touched shared hold and record code before sign-off. The brief records both kinds of search for the original paths but gives no coverage for `hold.py`, `unfinished.py`, or `driver.py`, and the target has a single snapshot commit (`brief.md:53`, `template/docs/INTEGRATION.md.jinja:106`, `template/src/pdca_harness/hold.py:292`, `template/src/pdca_harness/unfinished.py:753`). |
| C4 Verification (red→green) | PASS | All six SIGKILL and refused-cleanup subcases reported `HELD` with the patch restored in the independent rerun. All 294 tests in the six affected modules passed locally and in the frozen green leg (`template/tests/test_unfinished_do.py:193`, `template/tests/test_unfinished_do.py:363`, `template/tests/test_unfinished_do.py:419`, `review-green-focus.log:8`, `review-green.log:346`, `gate-logs/C4-verify.log:10`). |
| C5 Causal adequacy | PASS | The owed comparison survives outside the child’s bundle before launch and releases only after the driver can judge what remains. A child that outlives the driver cannot keep its comparison window live (`template/src/pdca_harness/unfinished.py:637`, `template/src/pdca_harness/unfinished.py:753`, `template/tests/test_unfinished_do.py:243`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The builder and sizer use the existing deterministic record lifecycle, and old gate records still load in the shared reader (`template/src/pdca_harness/do_safety.py:723`, `template/src/pdca_harness/leaves.py:2767`, `template/src/pdca_harness/unfinished.py:408`, `template/tests/test_unfinished_do.py:1169`). |
| T2 Shape | PASS | Independent lint and rendering passed for 82 pages, and the workflow’s link, ADR, and permission-document checks passed (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The frozen run executed the render and update-compat cases and passed the 62-test root suite and 4,605-test driver suite with five driver skips. The local root render leg relies on that log because Copier is absent here (`gate-logs/T3-suite.log:39`, `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:3890`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check, so the deferred audit runs substantively at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve the finding for each Do so operators inspect the right files. In serial `pdca flow 7 8 --no-publish`, Do 7 changed bundle 9 and Do 8 touched only its record. Do 8’s refusal named the record, but its flow stop line incorrectly named bundle 9 as changed (`template/src/pdca_harness/hold.py:317`, `template/src/pdca_harness/hold.py:425`, `review-flow-cli.log:15`, `review-flow-cli.log:20`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that restoring the named files or deliberately deleting the record gives operators the intended recovery choice, especially when an orphaned leaf can still write or a human edit is indistinguishable from a leaf’s edit (`docs/04-do.md:1160`, `docs/04-do.md:1175`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_1295, iteration 3

**Verdict: could not refute the fix.** I found one low-severity edge case and one point I could not verify. Neither needs another build round, so no bullet is tagged NEEDS-HUMAN.

## Findings

- **P3, no tag: a bundle can be held although the builder changed nothing.** `template/src/pdca_harness/unfinished.py:284`
  - **Case:** Do's own test file is already in the bundle and unreadable at launch (`chmod 000 results/issue_7/tests/test_x.py`). The builder then exits 3, or the driver is killed with nothing planted.
  - **Result:** the bundle reads `HELD` and a plain re-run exits 1. On the pre-fix source both variants read `PLANNED`, and the re-run builds through to `AWAITING_SIGNOFF`.
  - **Cause:** the live comparison leaves such a file to Do (`_unreadable`, `do_safety.py:654`), and unreadable before and after counts as equal. The record's comparison calls any unreadable entry a difference.
  - **Message:** in the exit-3 variant one line says the driver "found nothing in the bundle to take out or put back" (`do_safety.py:1129`), then that the bundle is held because `["tests/test_x.py"] cannot be read`.
  - **Why no tag:** read literally, this goes against criterion (b). But the brief's fail-closed rule covers unlisted cases, the line names the record and the way out, and a test file with no read permission is rare. No test covers it. A follow-up issue is enough.
- **Not verifiable from my inputs, no tag: one changed assertion is not on the brief's list.** `template/tests/test_unfinished_gate_run.py:1187`
  - It went from `(PLANNED, [])` to `(PLANNED, [self._record()])`.
  - The change follows from the design, as a killed Do now leaves a record. Criterion (g) allows it only if `build-notes.md` lists it with its Case, and that file is withheld from me.

## What I tried and could not refute

- **Red to green evidence.** I re-ran `tests.test_unfinished_do` on both sides.
  - Patched target: 51 of 51 pass.
  - Scratch copy with only `template/src` reverted: 103 failures, the same count as `gate-logs/C4-verify.log`, all assertion failures and no import errors.
  - Four tests pass on both sides: `test_a_stub_has_no_window`, `test_only_its_permission_bits_changed`, `test_a_gate_run_s_of_the_version_before_is_read_too` and `test_what_else_keeps_the_driver_from_looking_into_it_is_no_change_to_it`. They guard existing behaviour, so they are not evidence for the fix. None of them is the proof for (a), (c) or (d).
  - The tests run the real CLI in child processes and really send SIGKILL.
- **Killing the driver at random moments.** I ran 400 Dos with a sizer and a builder that planted `patch.diff`, `check-gates.json` and an accepted `SUMMARY.md` in various mixes, and killed each after 0.1 to 0.9 s.
  - A new process never read a forged file as evidence: all 122 bundles that still held one read `HELD`.
  - No half-copied `patch.diff` was seen.
- **The case rounds 1 and 2 were rejected for** (`template/src/pdca_harness/leaves.py:5403`, `_records_changed`). The tests now cover it with the records' directory already there at launch, after a sizer pass, and in `pdca flow 7 8` (`template/tests/test_unfinished_do.py:487`, `:893`, `:920`). I also had the *sizer* shut that directory during `flow 7 8`: bundle 8 was not held, and its own line gave the true reason it could not start.
- **The sizer's window when its clean-up fails** (`template/src/pdca_harness/leaves.py:3007`, `_after_sizer`). It closes in a `finally`, and the test makes `_sizer_audit` raise (`template/tests/test_unfinished_do.py:441`).
- **Other ways a Do can end.** These gave a correct state and a true message:
  - a builder command that does not exist
  - a driver killed during the second attempt
  - files planted before a retry
  - a FIFO, a link to `/dev/zero` and a name with invalid UTF-8 and a newline as planted evidence
  - an over-cap entry and an archive directory set to mode 000
- **Parallel lanes** (`lanes = 3`, unconfined builders). There was no deadlock and no leftover record. All three Dos were refused before the patch too; there are now extra lines for the records.

## Gate rows worth reading narrowly

- **C5** shows only that the new test file imports `pdca_harness`, not that it exercises production code. My own runs above support that part.
- **T4** is deferred, not passed.

## Disclosure

- I ran the new test module inside `$PDCA_TARGET`. Git-ignored `__pycache__` directories are there now, probably from that run.
- I also ran `git add -N template/tests/test_unfinished_do.py` there by mistake and undid it with `git reset` on that path. `git status` matches what I saw at the start, nothing is staged, and no source file was changed.
- All other experiments ran in copies under my working directory.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1295 (iteration 3)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every path:line below is on the patched target at `$PDCA_TARGET`. I found no P1 or P2 defects. The three iteration-2 carry-forward items look fixed:

- **The records directory alone changing is no longer called another bundle's record.** `leaves._records_changed` handles it, and `hold.Run.name` adds the bare directory to the stop line only, holding no other bundle.
- **The blind walk does not trip over that directory.** In `_sibling_walk`, `names` starts empty, so a closed `blind` directory cannot leave it unbound.
- **The sizer window closes in a `finally`.** In `_after_sizer` it closes inside `_opened_to_owner`, around the audit, scrub and settle.

I also checked the close order: `_Hold.judged` / `Window.close` give the same answer on every later call. So the `_planted_line`, `_after_builder_line` and retry-halt paths each settle the record once, and `hold.judged(copied)` (`template/src/pdca_harness/do_safety.py:1084`) is reached only on the path where nothing judged it earlier. I found nothing to fix there.

Findings (all low severity / P3, advisory):

- P3 — `template/src/pdca_harness/hold.py:311-316`: some files look like a beat's but name no bundle. Examples: a leftover `.writing-*` from a `_save` killed part-way, or a builder-made `x-<12 hex>.json`. `unfinished.whose` returns `None` for these, so they arrive as a root naming (`_everyone` / `_ROOT`). A `pdca flow` run then holds every bundle with the `NOT_CHECKED` text, and the stop line says the Do "could not check the bundle root". That is the same misstatement iteration 2 was rejected for in the directory-only case, now on a rarer path. The behaviour fails closed, so this is a wording issue only: `_stop_line` / `_hold_line` could say "a record there names no bundle". `leaves._records_changed` (`template/src/pdca_harness/leaves.py:5430-5432`) classes these files as beats on purpose: a `.writing-` name maps to `.unfinished-beats/.json` and gets in only through `how == "made"`. Worth a follow-up issue rather than another round.
- P3 (reuse) — `template/src/pdca_harness/driver.py:48`, `template/src/pdca_harness/do_safety.py:792`, `template/src/pdca_harness/leaves.py:3582`: the patch calls the private `state._state(d)` from three other modules to get the state the files alone give, without the hold. A small public accessor in `state.py` would make that dependency explicit. `driver.advance` also judges the record twice on the `HELD` path: once in `state.state` (through `hold.held`), then again in `unfinished.stop_line`. That only costs anything for a held bundle, so it is not worth changing for speed alone.
- P3 (robustness note) — `template/src/pdca_harness/unfinished.py:616`: `with r.own or open(...)` closes the handle `_take` stored in `_Record.own`. A second `_put` on the same record would raise `ValueError` (I/O on a closed file), not `OSError`. That would get past the `except OSError` in `_drop` / `_keep` and break `close()`'s "Raises no Exception" promise. It cannot happen today, because `close()` runs once and `_release` empties `_open`. Using `contextlib.nullcontext(r.own)` for the stored handle, and leaving the closing to `_release`, would rule it out for good.

Apart from these three P3 notes, the diff is clean on both lenses. I did not find an IMPLEMENTATION defect that needs another Do round, and nothing here needs a human decision.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C3 Change — Confirm merged and closed/rejected work was checked by path for the newly touched shared hold and record code before sign-off. The brief records both kinds of search for the original paths but gives no coverage for `hold.py`, `unfinished.py`, or `driver.py`, and the target has a single snapshot commit (`brief.md:53`, `template/docs/INTEGRATION.md.jinja:106`, `template/src/pdca_harness/hold.py:292`, `template/src/pdca_harness/unfinished.py:753`).
- [x] T5 Judgment — Preserve the finding for each Do so operators inspect the right files. In serial `pdca flow 7 8 --no-publish`, Do 7 changed bundle 9 and Do 8 touched only its record. Do 8’s refusal named the record, but its flow stop line incorrectly named bundle 9 as changed (`template/src/pdca_harness/hold.py:317`, `template/src/pdca_harness/hold.py:425`, `review-flow-cli.log:15`, `review-flow-cli.log:20`).
- [x] Validation — fitness-to-purpose — Confirm that restoring the named files or deliberately deleting the record gives operators the intended recovery choice, especially when an orphaned leaf can still write or a human edit is indistinguishable from a leaf’s edit (`docs/04-do.md:1160`, `docs/04-do.md:1175`).
- [x] **The driver is dead but its builder is still running. The brief does not say what a reader sees in that state.** Builders are spawned with plain `subprocess.run` / `subprocess.Popen` (`template/src/pdca_harness/leaves.py:984`, `:989`). The target has no `start_new_session`, `PR_SET_PDEATHSIG` or `--die-with-parent` anywhere, so a builder outlives a driver killed with SIGKILL. The brief covers two neighbouring cells: "one whose builder is still running in a live run is no hold" (f), and the dead run's builder planting "while the new Do waits for a lane" (Cases). It does not cover these three:
- [x] **The brief only says how a hold is released for (d) and the brief.md case. For (a) and (c) it does not.** For (a), when a builder or sizer planted `patch.diff` or later evidence, the brief does not say whether the human removes the files, deletes the record, or both, or what then reads `PLANNED` versus `BUILT`. For (c), the entry over the hold caps that was "left changed", or a planted file that "could not be taken out", has only the test-change note at `test_do_input_hold.py` 1165: "a re-run is refused until the entry is put right". That note leaves two things unsaid:
- [x] **The bundle can read `HELD` for two reasons at once, and the advice line already assumes there is only one.** `leaves.py:3537` reads `if now == state.HELD:   # read off no file: the pdca flow run driving it stopped it` and advises "the `pdca flow` run driving it reads it no further (#1127)". `state.state` returns `HELD` from `hold.held(d)` before it looks at any file (`state.py:518-519`). With this change, `HELD` can also come from a record on disk. The brief does not say:
- [x] **The brief calls the sizer window part of Do, but the sizer runs in the policy step before Do, and that step can stop the beat.** `driver.py:52-68` runs `plan_policy.evaluate(..., before_do=(s == state.PLANNED))`, which calls `leaves.run_sizer` (`plan_policy.py:164`) **before** `leaves.do_build` (`driver.py:75`). It can raise `PolicyHold` between them (`driver.py:68`), and a close disposition skips both the sizer and the builder (`driver.py:51`, `:70-72`). The brief's line "the sizer runs inside Do and shares its put-back code" does not cover four cells:
- [x] **The prerequisite this brief builds on does not exist on the target yet, and the brief does not say what Do does in that case.** `dependency-state.json` lists 1294 as `"state": "PLANNED"`. The target (`main` @ `02a45db`) has no `pdca_harness/unfinished.py` and no `template/tests/test_unfinished_gate_run.py`. The record's format, location, lock and judging, the fixture the test must import, and the `gates._Watch` window as a peer (`gates.py:1167` is today's #909 watch, not a record) all come from 1294. Every cell above that depends on judging ("live run", which record wins, release) inherits 1294's answer. The brief does not say whether Do stops (fail-closed) or goes ahead if 1294 has not landed, or has landed with a different record API from the one #1287's second attempt used. The Ordering note covers which builds go beside each other, not this.
- [x] **No tracker record to check the problem statement against.** There is no `notes.json` and no `sources/` in the bundle (only `brief.md` and `dependency-state.json`). So I could not check the defect framing, the "settled by the human" Case (another bundle's record refuses an unconfined builder), or the "agreed with the human, 2026-12-26" ordering note against any thread. On the code side the defect is real. At the target, `docs/04-do.md:1110-1113` reads "If the driver itself is killed (`kill -9`) … with a planted `patch.diff` the bundle reads `BUILT`, or `COMPLETE`…", and `do_safety._audit_bundle` / `leaves._sizer_audit` keep `before` in memory only (`do_safety.py:288`, `leaves.py:2794`). The human decisions the brief cites still need someone to confirm them.
- [x] **The base the lines were read at is not the branch target.** The brief targets `eduralph/pdca-harness @ main`, and the checkout's `main` is `02a45db`. The brief says it read lines at `4ce2f8c` ("`main` @ `02a45db` plus #1129, PR 1291"). But `git merge-base --is-ancestor fix/1129-… HEAD` fails: PR 1291 is not in `main`. `4ce2f8c` exists only on `pdca-integration/main-rfe4bb0e33873-b1287`. As a result the cited lines are off at the target: the Supersedes/Docs line `docs/04-do.md:1143-1146` is `:1110-1113` on `main`, `:1134-1139` is about `:1101-1106`, and `_sizer_audit` is at `leaves.py:2794`, not 2795. PR 1291 also rewrote about 545 lines of `do_safety.py`, the file this change hooks into. Either declare #1129/PR 1291 as `Depends on` / `Stacks on`, or re-read every line against `main`. Otherwise Do starts on a base the brief was never read against.
- [x] **The prerequisite is not built, and the success criterion leans on its artifacts.** `dependency-state.json` gives 1294 as `PLANNED`. None of what the brief tells Do to reuse exists at the target: `template/src/pdca_harness/unfinished.py` is missing, `template/tests/test_unfinished_gate_run.py` is missing ("Import the test fixture from … do not copy it"), and there is no ADR-0026 under `docs/`. `gates._Watch` exists (`gates.py:1167`) but writes no record yet. The rest of the brief depends on #1294's record: the Falsifiability line ("The record of the gate-run slice does not change that"), the out-of-scope "record's format, location, lock and judging", and the `HELD` reading in (a)/(c)/(d). This is declared, so it is not a phantom prerequisite. Still, Do must not start until 1294 is merged into the base. And if 1294 changes the record's API, this brief's fixture-import rule and its "Existing tests this changes" line numbers go stale together.
- [x] **(c) and (d) look like a second change behind the "killed driver" title.** The title and the Defect line are about a driver that is *killed* between launch and comparison. Criteria (c) "after a Do refused with a planted file it could not take out, or an entry over the hold caps left changed" and (d) "a refused Do that leaves a planted Check or sign-off file in place reads `HELD`" involve no kill. Those Dos ran their comparison to the end and refused. They make refusals last across runs, which changes today's documented behavior: `docs/04-do.md` says the over-limit entry "only the Do that saw the change is refused … the next round rebuilds on the changed entry". The test changes show how big this is. Most of the roughly 30 listed assertion flips are "left on purpose" or "not put back" cases, not kill cases, and `test_do_input_hold.py:1165` changes from "builds on it" to "refused until the entry is put right". It fits the stated invariant, but it is its own behavior change with its own review surface. Split it out, or retitle and re-scope so the human signs off on making refusals durable, not only on closing the kill window.
- [x] **The Do instructions point at files outside the target.** The brief says to reuse `results/issue_1287/iteration-v2/patch.diff` and `…/test_unfinished_beat_hold.py` "in the harness instance". These paths are not in the target or the bundle, so no reviewer or gate can check that the reused hunks are the "matching parts". Since #1287's second attempt failed its C4 red leg (Falsifiability line), copying its hunks could carry its defects in. At minimum, the brief should say which hunks of that attempt are trusted and why.
- [x] **Some criteria cannot be falsified as written.** (b) "reads and resumes as today" has no stated baseline: today a killed driver with nothing planted may already leave lane leftovers (`docs/04-do.md:707`, "A driver killed while its builder ran leaves the lane as the builder left it"). (g) ties assertion changes to line numbers at `4ce2f8c`, which drift once 1294 lands (see above). The catch-all "Fail-closed rule for anything not listed: the bundle is held" has no test, so a reviewer cannot check it. Name the exact `pdca status` output and exit code for (b), and refer to the tests in (g) by name rather than by line.
- [x] **A documented sibling gap is neither covered nor excluded.** `docs/04-do.md:1107-1108` (on `main`) says "A bundle forged … by a Do whose driver was killed before any check ran, is still not reported". This is the other-bundle side of the same killed-driver window. Criterion (e) only covers a record that "appears or changes meanwhile" during a live Do, and the out-of-scope list does not mention this sentence. Say whether this patch closes it (and if so, edit that doc line too) or leaves it out on purpose.
- [x] size backstop — this slice is behaving oversized: patch is 204 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Plan advisory: 12 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up issue: in one `pdca flow` run, when Do 7 changes bundle 9 and Do 8 touches only 9's record, the flow stop line for 8 says 9 changed, not its record (`hold.py`, `Run.name` / `_stop_line`; `_recorded` is kept per run, not per Do).
- Follow-up issue: a Do test file already unreadable before launch makes a failed or killed Do hold the bundle though nothing changed (`unfinished.py:284`; against criterion (b), fails closed, untested).
- Follow-up issue: a record file whose name tells no bundle makes `pdca flow` hold every bundle and say the bundle root could not be checked, which is not true there (`hold.py:311-316`; wording pinned by `test_flow_forged_sibling_publish.py:900`).

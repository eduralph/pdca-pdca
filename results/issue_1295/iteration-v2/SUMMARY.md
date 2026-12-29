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

Review of #1295, which should hold a bundle when a killed or refused Do leaves unchecked changes from its builder or sizer.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm merged and closed or rejected work on the shared record and additional documentation paths before sign-off. The brief records path-based triage for the main Do paths and cites the rejected #1287 attempt, and the one-commit target cannot corroborate or extend that search (`brief.md:52`, `brief.md:53`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, four regression cases failed at eight state assertions. Fresh CLI processes reported `COMPLETE`, `BUILT`, or `PLANNED` after a kill or refusal that should have held the bundle (`template/tests/test_unfinished_do.py:130`, `template/tests/test_unfinished_do.py:300`, `template/tests/test_unfinished_do.py:356`). |
| C3 Change | NEEDS-HUMAN | Confirm that this slice should revise gate-run recovery and update the command reference and upgrade guide. The brief lists the Do guide and a conditional troubleshooting edit (`brief.md:48`, `docs/05-check.md:753`, `docs/08-command-reference.md:123`, `docs/10-upgrading-an-instance.md:125`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all 288 tests across the six C4 modules passed locally, including the SIGKILL and non-root permission cases that were red on the base (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:2161`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Reproduced a missed hold after a clean Do left its record behind. Appending a newline to the copied `patch.diff` still gave `BUILT`, and `pdca gates` exited 0 once the record directory was writable. The leftover record excludes accepted output from every later comparison, so it cannot detect changes after judgment (`template/src/pdca_harness/do_safety.py:1084`, `template/src/pdca_harness/unfinished.py:272`, `docs/05-check.md:757`). |
| T1 Structure | PASS | The driver records the comparison before either command starts and refuses launch when it cannot persist the record, keeping the decision in deterministic code (`template/src/pdca_harness/leaves.py:2764`, `template/src/pdca_harness/leaves.py:5812`). |
| T2 Shape | PASS | Local docs lint, the 82-page render and link audit, the host docs checkers, and `git diff --check` passed. The frozen host gate also recorded a clean render and link audit (`gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The frozen run completed 62 root-suite tests and 4,599 offline driver tests with five skips. The six affected modules also passed independently against the patched target (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3890`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate was deferred and performs the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Add a fresh-process regression that changes a copied patch while the judged record remains, then restores the accepted bytes. The existing post-judgment test adds Check and sign-off files, leaving the copied-output hold and release untested (`template/tests/test_unfinished_do.py:486`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide at sign-off whether the hold and release behavior gives operators enough information to recover safely when unattended flow stops with potentially untrusted evidence (`docs/04-do.md:1159`, `docs/04-do.md:1173`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_1295 (advisory)

**Result:** I could not refute the core fix. A killed or refused Do or sizer pass does hold its bundle. I refute one part of the round-2 repair: it is right only while `results/.unfinished-beats/` does not exist yet, and the extended test covers only that case.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5369-5370`, `:5382`, `:5434`; `template/tests/test_unfinished_do.py:419`, `:434`. **The rejected scenario (`chmod 500 results/.unfinished-beats`) still gets untrue lines once that directory exists.**
  - **When it happens:** in any instance that has recorded a beat before, or in the same Do when a sizer pass ran first. The directory's mode then differs from launch, so line 5370 no longer exempts it.
  - **What the operator is told:** `Do refused: [".../.unfinished-beats"] — the record of a beat on another bundle — changed … the state of the bundle it is of must not be trusted`. I got this with bundle 7 as the only bundle and its own record as the only record. Brief case (e) says a Do's own record is not reported.
  - **What `pdca flow 7 8` does:** the path names no bundle, so `hold.py:305` counts the whole root as named. Bundle 8 is held for the run with "could not check the bundle root", which is untrue, as the root was checked. The `next:` line then gives the #1127 flow advice.
  - **Why the tests miss it:** `_afresh()` (`template/tests/test_unfinished_gate_run.py:523`) empties the bundle root before each subtest, so the directory is never there at launch. I ran the same test method unchanged, with only an empty `.unfinished-beats/` made first. Both "builds normally" subtests fail (`AssertionError: False != True` at `:444`), as nothing is copied in.
  - **To fix:** refusing the Do may be right, as it fails closed. But say that the records' directory itself changed, not another bundle's record, and do not say that the root could not be checked. Add subtests with the directory already there, and one with a sizer pass before the builder.

## Smaller points, no action needed for this round

- `docs/04-do.md:1161` says without exception that a bundle whose driver was killed "reads `HELD`, not `BUILT` or `COMPLETE`". If the builder also removes its own record before the kill, the bundle reads `COMPLETE` (reproduced). `docs/05-check.md:691` states this limit for gate rows only. One sentence in 04 would cover it.
- `template/src/pdca_harness/flow.py:3627` is not in this diff, but a refused Do now reaches it with `HELD`. It ends the run with `issue_7 [HELD] — resume with pdca flow 7 once this run has ended (it still holds this bundle)`. The record outlives the run, so that command only exits 1. This is follow-up issue material.
- `template/tests/test_unfinished_gate_run.py:1184` changes an existing assertion (`[]` to `[self._record()]`) that the brief does not list. The change follows from success criterion (b). The brief wants it named in build-notes, which I cannot see.

## Attempted and not refuted

- **Red to green:** reproduced. The new test file on the pre-fix tree gives 72 failures, all `AssertionError`, with no load errors. On the patched tree all 45 tests pass, and so do the 243 tests of the five touched suites. The tests run the real CLI in a child process and really SIGKILL it.
- **SIGKILL with something planted or changed:** the bundle reads `HELD` for a full forged set, the close marker alone, a forged `notes.json` or `sizing.json`, a removed brief, a lower-case `summary.md`, a FIFO, an empty `gate-logs/`, and a removed lock file.
- **SIGKILL with nothing that counts:** an unowned file or a mode-only change reads `PLANNED`, as the brief asks.
- **Refused Do:** the hold also stands after the builder wipes the records' directory, replaces it with a link, shuts it beside an entry over the caps, or makes the bundle unlistable.
- **Judged clean, record stuck, no directory there before:** the lines are right for a normal build and a failed builder. Making the directory writable again lets the next run go on, and a later brief edit is named without saying that the driver died.
- **Resuming:** a `pdca flow` killed in an iterated bundle's Do completes on the next run and leaves no record. `status` and `size` in another shell do not get a live unconfined Do refused.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1295 (unfinished Do/sizer window)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is on `$PDCA_TARGET` (the patched tree). I checked the gate evidence: C4 is red on the unfixed tree (72 assertion failures in `test_unfinished_do.py`) and green with the fix. T3 passes 4599 tests.

## Findings

- NEEDS-HUMAN [impl] — The sizer window is not closed on every exit path. The builder's version is. `template/src/pdca_harness/do_safety.py:1121-1126` (`_after_builder_line`) wraps the audit, scrub and `hold.settle` in `try/finally: hold.judged()`, so its window closes however the clean-up ends. `leaves._after_sizer` does not: `launch.window.close()` runs only at `template/src/pdca_harness/leaves.py:3012`. That is after `_sizer_audit`, `_scrub_planted` and `hold.settle` (`leaves.py:3003-3005`). If any of those raises, the `Window` stays open in memory with its exclusive lock held. The call at `leaves.py:2690` has no handler. The `stopped=True` path at `leaves.py:2686-2688` swallows the error. The record stays on disk, so the bundle fails closed once the process exits. Inside a long `pdca flow` process, though, `found()` treats the bundle as a live window and therefore not held, until the `Window` is garbage-collected. In that time, what the sizer left can read as evidence to later beats of the same run. This breaks the rubric's "a gate, a guard or a state check fails closed". It is also out of step with the builder's own symmetry. Suggested fix: close the window in a `finally` around that block, as `_after_builder_line` does, and add a test that makes `_sizer_audit` raise.

- `template/src/pdca_harness/do_safety.py:605-611` / `template/src/pdca_harness/unfinished.py:625-646`: a latent trap, not a bug today. `Window.close` caches its answer ("a second call answers as the first did"), so `_Hold.judged(copied)` silently ignores `copied` if anything called `judged()` before it. Today the only call that passes `copied` (`do_safety.py:1084`) is reached only when no earlier `judged()` ran on that path, so the behaviour is correct. A later edit that adds a `judged()` earlier in `_bring_in` (or calls `_planted_line` before copy-in) would make the record keep `patch.diff` and `build-notes.md` in the comparison. That would bring back the carry-forward defect, where Do's copied-in files were named as findings. An assertion or a docstring note on `judged` would make this explicit. Advisory only, not a request for this round.

- `template/src/pdca_harness/unfinished.py:592-610` (`_put`): the fallback writes the record in place through the handle the run kept open, instead of replacing the file in one step. A kill partway through leaves an unreadable record, which holds the bundle. The docstring says so, and it fails closed, so this is not a defect. `with r.own or open(...)` closes `r.own`, and `_release` (`unfinished.py:733-740`) closes it again. That is harmless because `close()` is idempotent, and `_put` runs at most once per record because `close()` clears `self._open`. Noted so it is not raised again.

## Checked and clean

- **Every exit of the builder window is closed:** each refusal in `_bring_in` (`do_safety.py:1037-1093`), `_RetryHalt` (`leaves.py:5928-5934`), the builder `OSError` and `BaseException` paths, and a `_bring_in` that raises something other than a refusal. That last case goes through `_clean_after_builder` and then the `finally` in `_after_builder_line`.
- **Retries:** a retry stays in the first attempt's window, because the check before a retry (`hold.before_retry`) does not close it.
- **Copy-in backups:** files moved aside by copy-in are named `.pdca-copy-in-*`, which `_audited`/`_covers` never compare, so judging before they are deleted (`do_safety.py:1084-1088`) does not hold the bundle by mistake.
- **#1038 handling in `hold.Run.name` / `_siblings_changed` / `_siblings_said`:** a record whose name does not say which bundle it belongs to falls back to naming the whole root (fail-closed). Exempting the Do's own record matches the brief's case (e).
- **No duplicated helper:** `ways_out` is the former `_ways_out` made public and reused, and `_words` covers each window's wording in one place rather than copies per window.

No other correctness, reuse or efficiency findings in this diff.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm merged and closed or rejected work on the shared record and additional documentation paths before sign-off. The brief records path-based triage for the main Do paths and cites the rejected #1287 attempt, and the one-commit target cannot corroborate or extend that search (`brief.md:52`, `brief.md:53`).
- [ ] C3 Change — Confirm that this slice should revise gate-run recovery and update the command reference and upgrade guide. The brief lists the Do guide and a conditional troubleshooting edit (`brief.md:48`, `docs/05-check.md:753`, `docs/08-command-reference.md:123`, `docs/10-upgrading-an-instance.md:125`).
- [ ] C5 Causal adequacy — Reproduced a missed hold after a clean Do left its record behind. Appending a newline to the copied `patch.diff` still gave `BUILT`, and `pdca gates` exited 0 once the record directory was writable. The leftover record excludes accepted output from every later comparison, so it cannot detect changes after judgment (`template/src/pdca_harness/do_safety.py:1084`, `template/src/pdca_harness/unfinished.py:272`, `docs/05-check.md:757`).
- [ ] T5 Judgment — Add a fresh-process regression that changes a copied patch while the judged record remains, then restores the accepted bytes. The existing post-judgment test adds Check and sign-off files, leaving the copied-output hold and release untested (`template/tests/test_unfinished_do.py:486`).
- [ ] Validation — fitness-to-purpose — Decide at sign-off whether the hold and release behavior gives operators enough information to recover safely when unattended flow stops with potentially untrusted evidence (`docs/04-do.md:1159`, `docs/04-do.md:1173`).
- [ ] `template/src/pdca_harness/leaves.py:5369-5370`, `:5382`, `:5434`; `template/tests/test_unfinished_do.py:419`, `:434`. **The rejected scenario (`chmod 500 results/.unfinished-beats`) still gets untrue lines once that directory exists.**
- [ ] The sizer window is not closed on every exit path. The builder's version is. `template/src/pdca_harness/do_safety.py:1121-1126` (`_after_builder_line`) wraps the audit, scrub and `hold.settle` in `try/finally: hold.judged()`, so its window closes however the clean-up ends. `leaves._after_sizer` does not: `launch.window.close()` runs only at `template/src/pdca_harness/leaves.py:3012`. That is after `_sizer_audit`, `_scrub_planted` and `hold.settle` (`leaves.py:3003-3005`). If any of those raises, the `Window` stays open in memory with its exclusive lock held. The call at `leaves.py:2690` has no handler. The `stopped=True` path at `leaves.py:2686-2688` swallows the error. The record stays on disk, so the bundle fails closed once the process exits. Inside a long `pdca flow` process, though, `found()` treats the bundle as a live window and therefore not held, until the `Window` is garbage-collected. In that time, what the sizer left can read as evidence to later beats of the same run. This breaks the rubric's "a gate, a guard or a state check fails closed". It is also out of step with the builder's own symmetry. Suggested fix: close the window in a `finally` around that block, as `_after_builder_line` does, and add a test that makes `_sizer_audit` raise.
- [ ] **The driver is dead but its builder is still running. The brief does not say what a reader sees in that state.** Builders are spawned with plain `subprocess.run` / `subprocess.Popen` (`template/src/pdca_harness/leaves.py:984`, `:989`). The target has no `start_new_session`, `PR_SET_PDEATHSIG` or `--die-with-parent` anywhere, so a builder outlives a driver killed with SIGKILL. The brief covers two neighbouring cells: "one whose builder is still running in a live run is no hold" (f), and the dead run's builder planting "while the new Do waits for a lane" (Cases). It does not cover these three:
- [ ] **The brief only says how a hold is released for (d) and the brief.md case. For (a) and (c) it does not.** For (a), when a builder or sizer planted `patch.diff` or later evidence, the brief does not say whether the human removes the files, deletes the record, or both, or what then reads `PLANNED` versus `BUILT`. For (c), the entry over the hold caps that was "left changed", or a planted file that "could not be taken out", has only the test-change note at `test_do_input_hold.py` 1165: "a re-run is refused until the entry is put right". That note leaves two things unsaid:
- [ ] **The bundle can read `HELD` for two reasons at once, and the advice line already assumes there is only one.** `leaves.py:3537` reads `if now == state.HELD:   # read off no file: the pdca flow run driving it stopped it` and advises "the `pdca flow` run driving it reads it no further (#1127)". `state.state` returns `HELD` from `hold.held(d)` before it looks at any file (`state.py:518-519`). With this change, `HELD` can also come from a record on disk. The brief does not say:
- [ ] **The brief calls the sizer window part of Do, but the sizer runs in the policy step before Do, and that step can stop the beat.** `driver.py:52-68` runs `plan_policy.evaluate(..., before_do=(s == state.PLANNED))`, which calls `leaves.run_sizer` (`plan_policy.py:164`) **before** `leaves.do_build` (`driver.py:75`). It can raise `PolicyHold` between them (`driver.py:68`), and a close disposition skips both the sizer and the builder (`driver.py:51`, `:70-72`). The brief's line "the sizer runs inside Do and shares its put-back code" does not cover four cells:
- [ ] **The prerequisite this brief builds on does not exist on the target yet, and the brief does not say what Do does in that case.** `dependency-state.json` lists 1294 as `"state": "PLANNED"`. The target (`main` @ `02a45db`) has no `pdca_harness/unfinished.py` and no `template/tests/test_unfinished_gate_run.py`. The record's format, location, lock and judging, the fixture the test must import, and the `gates._Watch` window as a peer (`gates.py:1167` is today's #909 watch, not a record) all come from 1294. Every cell above that depends on judging ("live run", which record wins, release) inherits 1294's answer. The brief does not say whether Do stops (fail-closed) or goes ahead if 1294 has not landed, or has landed with a different record API from the one #1287's second attempt used. The Ordering note covers which builds go beside each other, not this.
- [ ] **No tracker record to check the problem statement against.** There is no `notes.json` and no `sources/` in the bundle (only `brief.md` and `dependency-state.json`). So I could not check the defect framing, the "settled by the human" Case (another bundle's record refuses an unconfined builder), or the "agreed with the human, 2026-12-26" ordering note against any thread. On the code side the defect is real. At the target, `docs/04-do.md:1110-1113` reads "If the driver itself is killed (`kill -9`) … with a planted `patch.diff` the bundle reads `BUILT`, or `COMPLETE`…", and `do_safety._audit_bundle` / `leaves._sizer_audit` keep `before` in memory only (`do_safety.py:288`, `leaves.py:2794`). The human decisions the brief cites still need someone to confirm them.
- [ ] **The base the lines were read at is not the branch target.** The brief targets `eduralph/pdca-harness @ main`, and the checkout's `main` is `02a45db`. The brief says it read lines at `4ce2f8c` ("`main` @ `02a45db` plus #1129, PR 1291"). But `git merge-base --is-ancestor fix/1129-… HEAD` fails: PR 1291 is not in `main`. `4ce2f8c` exists only on `pdca-integration/main-rfe4bb0e33873-b1287`. As a result the cited lines are off at the target: the Supersedes/Docs line `docs/04-do.md:1143-1146` is `:1110-1113` on `main`, `:1134-1139` is about `:1101-1106`, and `_sizer_audit` is at `leaves.py:2794`, not 2795. PR 1291 also rewrote about 545 lines of `do_safety.py`, the file this change hooks into. Either declare #1129/PR 1291 as `Depends on` / `Stacks on`, or re-read every line against `main`. Otherwise Do starts on a base the brief was never read against.
- [ ] **The prerequisite is not built, and the success criterion leans on its artifacts.** `dependency-state.json` gives 1294 as `PLANNED`. None of what the brief tells Do to reuse exists at the target: `template/src/pdca_harness/unfinished.py` is missing, `template/tests/test_unfinished_gate_run.py` is missing ("Import the test fixture from … do not copy it"), and there is no ADR-0026 under `docs/`. `gates._Watch` exists (`gates.py:1167`) but writes no record yet. The rest of the brief depends on #1294's record: the Falsifiability line ("The record of the gate-run slice does not change that"), the out-of-scope "record's format, location, lock and judging", and the `HELD` reading in (a)/(c)/(d). This is declared, so it is not a phantom prerequisite. Still, Do must not start until 1294 is merged into the base. And if 1294 changes the record's API, this brief's fixture-import rule and its "Existing tests this changes" line numbers go stale together.
- [ ] **(c) and (d) look like a second change behind the "killed driver" title.** The title and the Defect line are about a driver that is *killed* between launch and comparison. Criteria (c) "after a Do refused with a planted file it could not take out, or an entry over the hold caps left changed" and (d) "a refused Do that leaves a planted Check or sign-off file in place reads `HELD`" involve no kill. Those Dos ran their comparison to the end and refused. They make refusals last across runs, which changes today's documented behavior: `docs/04-do.md` says the over-limit entry "only the Do that saw the change is refused … the next round rebuilds on the changed entry". The test changes show how big this is. Most of the roughly 30 listed assertion flips are "left on purpose" or "not put back" cases, not kill cases, and `test_do_input_hold.py:1165` changes from "builds on it" to "refused until the entry is put right". It fits the stated invariant, but it is its own behavior change with its own review surface. Split it out, or retitle and re-scope so the human signs off on making refusals durable, not only on closing the kill window.
- [ ] **The Do instructions point at files outside the target.** The brief says to reuse `results/issue_1287/iteration-v2/patch.diff` and `…/test_unfinished_beat_hold.py` "in the harness instance". These paths are not in the target or the bundle, so no reviewer or gate can check that the reused hunks are the "matching parts". Since #1287's second attempt failed its C4 red leg (Falsifiability line), copying its hunks could carry its defects in. At minimum, the brief should say which hunks of that attempt are trusted and why.
- [ ] **Some criteria cannot be falsified as written.** (b) "reads and resumes as today" has no stated baseline: today a killed driver with nothing planted may already leave lane leftovers (`docs/04-do.md:707`, "A driver killed while its builder ran leaves the lane as the builder left it"). (g) ties assertion changes to line numbers at `4ce2f8c`, which drift once 1294 lands (see above). The catch-all "Fail-closed rule for anything not listed: the bundle is held" has no test, so a reviewer cannot check it. Name the exact `pdca status` output and exit code for (b), and refer to the tests in (g) by name rather than by line.
- [ ] **A documented sibling gap is neither covered nor excluded.** `docs/04-do.md:1107-1108` (on `main`) says "A bundle forged … by a Do whose driver was killed before any check ran, is still not reported". This is the other-bundle side of the same killed-driver window. Criterion (e) only covers a record that "appears or changes meanwhile" during a live Do, and the out-of-scope list does not mention this sentence. Say whether this patch closes it (and if so, edit that doc line too) or leaves it out on purpose.
- [ ] size backstop — this slice is behaving oversized: patch is 175 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Why rejected: the case round 1 was rejected for (an unconfined builder runs `chmod 500 results/.unfinished-beats`, and the Do is otherwise clean) is fixed only while that directory does not exist yet. It stays once it has been made, so the usual case still goes wrong. Reproduced at sign-off with an empty `results/.unfinished-beats/` made before the Do: - The Do is refused with `[".../.unfinished-beats"] — the record of a beat on another bundle — changed …`, though no other bundle has a record. The good output is not copied in. - `pdca flow 7 8` also holds bundle 8 for that run, and says that the bundle root could not be checked. It was checked. - Cause: in `leaves._siblings_changed`, the directory's mode differs from launch, so it is not exempted and is reported as another bundle's record. The path names no bundle, so `hold.Run.name` takes the whole root as named. - The extended test misses it: `_afresh()` empties the bundle root before each subtest. What to change next: 1. When only the records' directory itself changed, and no other bundle's record appeared, changed or went, do not call it another bundle's record. Refusing the Do may stay, as it fails closed, but then say that the directory itself changed and what to do about it. 2. In that case do not hold unrelated bundles in a `pdca flow` run, and do not say that the root could not be checked. Another bundle's record that does appear, change or go must still refuse the Do and hold that bundle (criterion e). 3. Test with the directory already there at launch: the builder cases of `test_one_judged_clean_is_not_called_unfinished_when_only_its_record_stays`, one Do with a sizer pass before the builder, and `pdca flow 7 8`. 4. In `leaves._after_sizer`, close the sizer's window in a `finally` around the audit, scrub and settle, as `do_safety._after_builder_line` does, with a test in which `_sizer_audit` raises. Keep the rest of the design and the patch as they are; this is a narrow fix, not a rebuild from scratch. Do not split the slice.
- By / date: Eduard Ralph / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 12 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

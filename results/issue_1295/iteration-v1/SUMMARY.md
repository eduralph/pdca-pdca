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

Review issue #1295’s persistent hold for bundles with unverified changes after a killed or refused Do or sizer pass.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm merged and closed or rejected work for the shared record and the other affected paths before adopting the change. The brief records a by-path search for part of the diff, and the disposable checkout has only one synthetic base commit. `brief.md:53`, `template/src/pdca_harness/unfinished.py:700` |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, fresh CLI processes read `COMPLETE` after either leaf planted later evidence and `BUILT` after either planted a patch alone. The failed-cleanup and deliberate-retention cases also reproduced. `template/tests/test_unfinished_do.py:130`, `review-red.log:18` |
| C3 Change | NEEDS-HUMAN | Confirm whether the extra Check, command-reference and upgrade-guide edits and the changed #1294 assertion belong in this cycle. They extend the documentation and existing test changes listed in Plan. `brief.md:43`, `brief.md:48`, `docs/05-check.md:757`, `docs/08-command-reference.md:123`, `docs/10-upgrading-an-instance.md:125`, `template/tests/test_unfinished_gate_run.py:1183` |
| C4 Verification (red→green) | PASS | Five selected tests produced ten assertion failures on the stashed base. After restoration all 280 tests across the six touched suites passed as a non-root user, including the permission cases. The frozen gate also shows passing green legs and the expected red assertions. `review-red.log:166`, `review-green.log:324`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1692` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Persist the clean outcome when record removal fails. In a patched run with a read-only record directory, a fresh `pdca run` called the already verified `patch.diff` and `build-notes.md` newly appeared and advised taking them out. `brief.md:37`, `template/src/pdca_harness/do_safety.py:1083`, `template/src/pdca_harness/unfinished.py:610`, `template/src/pdca_harness/unfinished.py:625` |
| T1 Structure | PASS | The driver still determines hold and launch eligibility through bundle state and the shared record lock, so a leaf verdict cannot clear a hold. `template/src/pdca_harness/driver.py:47`, `template/src/pdca_harness/unfinished.py:667` |
| T2 Shape | PASS | Local reruns passed docs lint, the 82-page render and internal-link audit, the relative-link and ADR checks, and the permission-mode tests. Both frozen docs logs show the lint and render audit passing. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | PASS | The frozen run passed all 62 root tests, including render and update compatibility, and completed 4,591 driver tests with five skips. The supplemental local run completed 447 tests with one skip, and 14 root checks passed. `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3891`, `review-runtime.log:659`, `review-root-checks.log:20` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check, so the substantive audit runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Extend the clean-removal-failure test to read the bundle from a fresh CLI process while the record remains. The current test checks the first refusal and deletes the record before the next status read, so it misses the misleading recovery instructions. `template/tests/test_unfinished_do.py:397`, `template/tests/test_unfinished_do.py:412` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the manual release procedure fits unattended runs, since an operator must make sure a surviving builder or sizer has ended before restoring entries or deleting its record. `docs/04-do.md:1154`, `docs/11-troubleshooting.md:64` |

The new suite imports the production package and drives the real CLI through the shared SIGKILL fixture. The frozen production-path scan reports the same package import. `template/tests/test_unfinished_do.py:40`, `template/tests/test_unfinished_gate_run.py:536`, `template/tests/test_unfinished_gate_run.py:575`, `gate-logs/C5-prod-path.log:10`

The full prior-release update result comes from the frozen suite log because the disposable checkout has no release tags. The supplemental local run skipped one STOP guard test because its Python lacked `bashwalker`. The brief declares no external dependency for this fix, and the local rerun exercised the filesystem and process behavior directly. `brief.md:50`, `review-runtime.log:146`, `tests/test_update_compat.py:245`, `gate-logs/T3-suite.log:95`

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_1295

The core claim holds with one exception: after a killed driver, a re-run that includes a sizer pass can still end with a planted file believed (second finding). That comes from two Cases of the brief that contradict each other. I also found one implementation defect, in what the operator is told. All runs were in scratch copies of the target.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3573` (with `do_safety.py:1083`, `unfinished.py:621`): when a Do is judged clean but its record cannot be removed, everything after the refusal line contradicts it. The brief's Case says to name the file to delete, not to say the driver died, and not to name the files Do itself copied in. Reproduced with a builder that runs `chmod 500 results/.unfinished-beats` and then does the following:
  - **Builds normally.** The refusal line is right ("nothing there is wrong … Delete that file by hand"). The `next:` line of the same Do then says "Put each entry named in the lines above right by hand (take out what appeared…)", though no line named one. The next `pdca run 7` prints "the driver died before it could check … `["build-notes.md", "patch.diff"]` appeared. None of it is evidence … take out what appeared". An operator who follows that throws away the accepted output. The cause is that `_drop` leaves the record as it was opened, without the `left_out=copied` names.
  - **Fails (`exit 3`).** `next:` says "a plain re-run starts Do again" (`leaves.py:3595`). That re-run exits 1 on the record.
  - **Stages no patch.** `next:` says a re-run "builds again in a fresh output directory" (`leaves.py:3591`). That re-run exits 1 too.
  - **Why the test stays green.** `template/tests/test_unfinished_do.py:412-420` checks only the one line containing "was judged, and nothing there is wrong", and deletes the record before it asks another process. It never looks at `next:` or at a later command.
  - **Possible fixes.** Have `_report_failed_do` know that the record stayed although nothing differed. For the built case, also undo the copy-in, or get the copied names into the record that stays.

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:3012` and `leaves.py:5797`: two Cases of the brief conflict when the new Do runs a sizer pass, and the code follows the one that leaves a gap. One Case says that what a dead run's process plants while the new Do waits for a lane or builds its tree "is seen, and that Do is refused". The other says a sizer window that closed clean leaves no record. The sizer's window replaces the leftover record and then removes it, so nothing on disk covers the bundle until the builder's window opens.
  - **Reproduced with `brief.md`.** Kill the driver during its sizer pass and leave that old sizer running. Re-run, and let the old sizer append to `brief.md` when the new Do runs its first `git` command. Result: exit 0, `AWAITING_SIGNOFF`, a changed `brief.md`, no record and no warning. An orphaned builder gives the same result when no reusable sizer verdict is stored.
  - **Reproduced with `patch.diff`.** An orphaned builder plants a forged `patch.diff` at that same moment, and the new builder then fails or stages no patch. The bundle reads `BUILT` with the forged patch and no record, and `next:` says a plain re-run "runs CHECK on that unfinished patch.diff".
  - **Control.** The same orphaned-builder runs without a sizer pass, for both files, are refused and read `HELD`, as intended. `test_what_is_planted_while_it_builds_its_tree_is_seen` covers only runs without a sizer.
  - **Decision needed.** Either accept this as #1289 (`docs/04-do.md:1155-1157` does say "seen until a re-run has made a check of its own", and tells the operator to end the old process first), or keep the sizer's clean record until the builder's record takes its place.

## Minor, no decision needed

- `template/src/pdca_harness/hold.py:166` and `hold.py:531`: `_recorded` is kept per bundle, not per Do that named it. If one Do in a flow changes `issue_9`'s files and another changes only its record, the `flow:` stop line of the second says it "named issue_9 as changed", which (e) rules out. I showed this by calling `hold.Run` directly, not in a full flow. Each Do's own refusal line is still right.
- `template/src/pdca_harness/leaves.py:5753`: the comment "nothing the driver writes from here to the spawn lies there" is no longer true. `_open_window` now writes under the bundle root between that point and the spawn.
- **Untested exits.** I removed the closing call for a copy-in that is undone (`do_safety.py:1074`) and for one that is refused (`do_safety.py:1059`), and `only=` at `leaves.py:2669`, one at a time. The new test file and the four edited Do and sizer test files stayed green each time. The code itself was right on each of these exits when I ran it.
- `template/tests/test_unfinished_gate_run.py:1183`: this existing assertion changed (no record, now one record) and is not in the brief's list. The brief then wants it in build-notes with its Case, and I cannot see build-notes. The change itself follows from (b).

## Attempted and not refuted

- **Red→green.** All 37 new tests pass with the fix. With only `template/src` reverted, the two classes I re-ran (`WhatAKilledDoLeft`, `SeenButNotUndone`) fail on assertions such as `'COMPLETE' != 'HELD'` and `'BUILT' != 'HELD'`. The C4 log shows the same for the whole file, and the tests drive the real CLI under SIGKILL.
- **Kill timing.** I sent 120 SIGKILLs spread across a whole Do, half of them with a builder that plants a full forged set. No forged file was ever read as `BUILT` or `COMPLETE`. These kills had no process left running into a re-run, which is what the second finding needs.
- **Ways a Do can end.** I tried a missing builder command, a builder that deletes its bundle, a link in place of `tests/`, a copy-in undone with and without something left behind, a sizer refused before launch with a leftover record, and a second-attempt bundle. Each left the record or removed it as the brief says.
- **False refusals under (e).** A serial flow of two unconfined bundles, with sizer and gate rows, completed both and left no record.
- **Not covered.** I did not re-run the full suite and relied on the T3 log (4591 tests, OK). I tested on Linux only, as a non-root user.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1295 (unfinished Do / sizer windows)

Lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Every line cited is from the patched tree at `$PDCA_TARGET`.

**Verdict: the patch is clean on both lenses. I found no correctness defect that needs fixing.** All the gates passed (C4 red then green, T3 4591 tests OK, host-CI docs). The bullets below are small notes. None of them is NEEDS-HUMAN.

## What I checked and found sound

- **The builder window is closed on every exit after it opens.** It opens last, inside the launch `try` (`template/src/pdca_harness/leaves.py:5796-5799`). Every later exit reaches `_Hold.judged` (`template/src/pdca_harness/do_safety.py:605-612`):
  - `_bring_in`'s refusals (`do_safety.py:1036`, `do_safety.py:1039`, `do_safety.py:1049`, `do_safety.py:1059`, `do_safety.py:1074`) and its success path (`do_safety.py:1083`).
  - `_after_builder_line`'s `finally` (`do_safety.py:1119-1125`), which covers `_clean_after_builder` on raise, interrupt or failure.
  - The `_RetryHalt` fallback (`leaves.py:5918`).

  `Window.close` caches its answer (`template/src/pdca_harness/unfinished.py:597-619`), so the repeated `judged()` calls (for example in `_planted_line`, `do_safety.py:769`, after the `finally`) stay consistent.
- **The sizer window is closed before its verdict can be read.** `_after_sizer` closes it on both the clean path and the finding path (`leaves.py:3012`). On the clean path, a record that stays refuses the builder (`leaves.py:3016-3019`), and `stays` is bound on every path that reaches `leaves.py:3106`.
- **Copy-in is left out correctly.** `judged(copied)` → `Window.close(left_out=…)` → `_without` (`unfinished.py:547-552`, `unfinished.py:610`) adds only names the driver itself renamed in and read back. A record that stays is rewritten with them left out (`_keep`, `unfinished.py:634-650`), as the docstring says.
- **Record ownership is read correctly.** `unfinished.whose` (`unfinished.py:360-368`) agrees with `_stem` and `own_entries` (`unfinished.py:352-357`). A name that does not say which bundle it belongs to (a basename cut short at 100 characters) gives `None`. `hold.Run.name` then names the root, which fails closed (`template/src/pdca_harness/hold.py:302-312`).
- **`_words` cannot raise.** `_small_file` never raises, and every `_load` failure is a `ValueError` (`unfinished.py:920-928`).

## Notes (advisory, not NEEDS-HUMAN)

- `template/src/pdca_harness/hold.py:166`, `hold.py:309-311`, `hold.py:415`, `hold.py:438`: `_recorded` is one set per bundle key for the whole run, not per Do that named it.
  - **Example:** unconfined Do A names only bundle K's record, then Do B names K itself. `discard` takes K out of `_recorded`, so A's stop line (`_stop_line`, `hold.py:531`) says "named K as changed", and K's hold line drops the record wording.
  - **Effect:** the wording is wrong in that case, but the hold or stop is still correct. It only happens with two unconfined Dos in parallel lanes, which `_SIBLINGS_SERIAL` already advises against.
  - **Severity:** P3, a wording nit.
- `template/src/pdca_harness/leaves.py:5410`: in `unfinished.RECORD_DIR in (p.name, p.parent.name)`, the `p.name` arm can never match. `_siblings_changed` drops the directory entry itself and only returns record files (`leaves.py:5401-5404`). Testing `p.parent.name == unfinished.RECORD_DIR` alone is enough. This is a simplification only.
- `template/src/pdca_harness/driver.py:48`: one `advance` judges the record twice: once in `state.state` → `hold.held` → `found`, then again in `stop_line` → `found`. Each judgement digests the covered entries. That is negligible once per beat, so this is an observation, not a request.
- `template/tests/test_unfinished_gate_run.py:1183-1184`: an existing assertion changes from `[]` to `[self._record()]`, because a killed sizer now leaves its own clean record. The change is correct for the new behaviour. But this file is not in the brief's *Existing tests this changes* list, so criterion (g) needs it listed in `build-notes.md` with its Case. I can't see `build-notes.md`, so the reviewer leaf should confirm it is there.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm merged and closed or rejected work for the shared record and the other affected paths before adopting the change. The brief records a by-path search for part of the diff, and the disposable checkout has only one synthetic base commit. `brief.md:53`, `template/src/pdca_harness/unfinished.py:700`
- [ ] C3 Change — Confirm whether the extra Check, command-reference and upgrade-guide edits and the changed #1294 assertion belong in this cycle. They extend the documentation and existing test changes listed in Plan. `brief.md:43`, `brief.md:48`, `docs/05-check.md:757`, `docs/08-command-reference.md:123`, `docs/10-upgrading-an-instance.md:125`, `template/tests/test_unfinished_gate_run.py:1183`
- [ ] C5 Causal adequacy — Persist the clean outcome when record removal fails. In a patched run with a read-only record directory, a fresh `pdca run` called the already verified `patch.diff` and `build-notes.md` newly appeared and advised taking them out. `brief.md:37`, `template/src/pdca_harness/do_safety.py:1083`, `template/src/pdca_harness/unfinished.py:610`, `template/src/pdca_harness/unfinished.py:625`
- [ ] T5 Judgment — Extend the clean-removal-failure test to read the bundle from a fresh CLI process while the record remains. The current test checks the first refusal and deletes the record before the next status read, so it misses the misleading recovery instructions. `template/tests/test_unfinished_do.py:397`, `template/tests/test_unfinished_do.py:412`
- [ ] Validation — fitness-to-purpose — Decide whether the manual release procedure fits unattended runs, since an operator must make sure a surviving builder or sizer has ended before restoring entries or deleting its record. `docs/04-do.md:1154`, `docs/11-troubleshooting.md:64`
- [ ] `template/src/pdca_harness/leaves.py:3573` (with `do_safety.py:1083`, `unfinished.py:621`): when a Do is judged clean but its record cannot be removed, everything after the refusal line contradicts it. The brief's Case says to name the file to delete, not to say the driver died, and not to name the files Do itself copied in. Reproduced with a builder that runs `chmod 500 results/.unfinished-beats` and then does the following:
- [ ] `template/src/pdca_harness/leaves.py:3012` and `leaves.py:5797`: two Cases of the brief conflict when the new Do runs a sizer pass, and the code follows the one that leaves a gap. One Case says that what a dead run's process plants while the new Do waits for a lane or builds its tree "is seen, and that Do is refused". The other says a sizer window that closed clean leaves no record. The sizer's window replaces the leftover record and then removes it, so nothing on disk covers the bundle until the builder's window opens.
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
- [ ] size backstop — this slice is behaving oversized: patch is 151 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Why rejected: when a Do is judged clean but its record cannot be removed (e.g. the builder ran `chmod 500 results/.unfinished-beats`), the operator is told the wrong thing after the first refusal line. This breaks the brief's Case "Judged clean but the record cannot be removed": say that, and to delete the file; do not say the driver died, and do not name the files Do itself copied in. Two reviewers reproduced it. - Builds normally: the same Do's `next:` line says to put right "each entry named in the lines above", though none was named. The next `pdca run` says the driver died, that `patch.diff` and `build-notes.md` appeared, and to take them out. That is the accepted output. Cause: `unfinished.Window._drop` leaves the record on disk as it was opened, without the `left_out` names of the copy-in. - Builder fails (`exit 3`) or stages no patch: `next:` (`leaves._report_failed_do`) says a plain re-run starts Do again or builds again. That re-run exits 1 on the record. What to change next: 1. Make every line after a clean judgement whose record stays agree with the Case, in this Do and in later processes: name the record, say to delete it, and never tell the operator to take out what Do copied in. Cover all three outcomes above, and the sizer's window. 2. Extend `test_one_judged_clean_is_not_called_unfinished_when_only_its_record_stays`: check the `next:` line too, and ask a fresh CLI process while the record is still there and its directory still not writable. Today the test looks at one line only and deletes the record before it asks again. Keep the rest of the design and the patch as they are; this is a narrow fix, not a rebuild from scratch. Do not split the slice. Not asked for in this round: the gap between a clean sizer window and the builder's window, when a process outlives a killed driver. The code follows the brief's Case ("a sizer window that closed clean leaves no record"); writes that late are #1289.
- By / date: Eduard Ralph / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 12 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

# Result — issue 909 / gate-run-writes-only-driver-captured-evidence

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: On the offline fixture: a gating gate command that writes `$PDCA_BUNDLE/check-gates.json`, its own and an unconfigured rule's `gate-logs/*.log`, `SUMMARY.md` and a rewritten `patch.diff`, then exits 1, yields that row `fail` and `overall` `fail`; `gate-logs/` holds exactly this run's rows' driver captures (no stale or unconfigured-rule logs); every file present before the run that the gate run does not own (at least `patch.diff`, `build-notes.md`, `brief.md`, `rubric-snapshot.md`, `MANUAL-VERIFICATION.md` when present, #919's quarantine record) is byte-identical to before the run; a later C4 row and a confirm-once second attempt see the original `patch.diff` / `brief.md`, not an earlier row's rewrite; no top-level `SUMMARY.md` exists after `run_gates` returns (planted later-beat files are moved to the quarantine directory with #919's routine, with ONE stderr line and ONE §6 item per gate run, each naming every restored and quarantined path; plants at gate-owned paths — `check-gates.json`, `check-gates.md`, `gate-logs/*` — are simply replaced or removed by the driver's own write and produce no §6 item). The same holds through `pdca gates <id>`, and when the command also `chmod 555`s the bundle. A clean gate run is unchanged: `test_gate_logs.py`, `test_check_resume.py` and `test_cycle_evidence.py` pass unmodified, and a cell with `gates._attempt` stubbed to fixed captures (fixed `started` / `duration`, so the `# start:` / `# duration_secs:` log headers `gates.py:730-731,755-756` and the row's `duration_secs` `:623` are deterministic) asserts `check-gates.json`, `check-gates.md` and every `gate-logs/*.log` equal the bytes the same stubbed run produces on the wave base (generated there by Do and checked in as the test's expected strings).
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
- C5 added test exercises production, not a copy: pass — patch adds no new test file — nothing to assert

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

Review of #909 to ensure Check records driver-captured gate evidence and preserves the inputs measured by each row and retry.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable outcomes for the original failure, per-row input integrity, and the maximum state after failed cleanup (`brief.md:3`, `brief.md:23`, `brief.md:34`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed and the updated tests retained, 27 of 231 tests failed, including the production-path case for a planted summary and log (`template/tests/test_evidence_provenance.py:1364`, `gate-logs/C4-verify.log:1252`). |
| C3 Change | NEEDS-HUMAN | Decide whether to re-enter Plan for the evidence retention contract — the supplied base has no `EVIDENCE_HOLD` reader, and this patch deletes recoverable plants and reports them through the current gate record, so it leaves neither the specified quarantine copy nor the persistent hold after irrecoverable damage (`brief.md:6`, `template/src/pdca_harness/do_safety.py:336`, `template/src/pdca_harness/assemble.py:435`, `template/src/pdca_harness/state.py:517`). |
| C4 Verification (red→green) | PASS | Restoring the patch turned the four red-leg modules green, and all 295 tests passed with the unchanged gate-log, resume, cycle-evidence, and settled-round suites included (`template/tests/test_evidence_provenance.py:1441`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1302`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep the bundle at or before BUILT even when cleanup cannot move the planted record and the patch — the rerun of the pinned-file test passes by expecting `CHECKED`, so a subsequent invocation can still read gate-written evidence as state (`template/tests/test_evidence_provenance.py:1756`, `template/src/pdca_harness/gates.py:1273`, `template/src/pdca_harness/state.py:544`). |
| T1 Structure | FAIL | A simulated ENOSPC at the final JSON replacement left the old JSON pointing to the new run's log and the bundle at `CHECKED`. The two artifacts can therefore disagree after an ordinary publication error (`template/src/pdca_harness/gates.py:788`, `template/src/pdca_harness/gates.py:1562`, `template/src/pdca_harness/gates.py:1897`). |
| T2 Shape | PASS | Local lint, the 79-page render and link audit, both host checker suites, and the base-version link and ADR scanners passed. Gate-author guidance appears in the source docs and rendered template (`docs/05-check.md:645`, `template/pdca.toml.jinja:1068`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | Focused runtime tests passed locally. The frozen full-suite output records 61 root tests and 4,133 driver tests with five skips and no failures (`gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3891`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The contribution gate deferred its substantive audit to the required publish rerun (`check-gates.json:98`, `gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed or rejected work for the remaining affected paths — the brief records a history command keyed to `gates.py` and disposition of #599, while the supplied single-commit history cannot corroborate those results or cover `assemble.py`, `cli.py`, the tests, and the shipped docs (`brief.md:35`, `template/src/pdca_harness/assemble.py:435`, `template/src/pdca_harness/cli.py:1251`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the synchronous, single-bundle protection meets the operational evidence requirement — a driver killed mid-run, a surviving writer, or a command writing into a sibling bundle can still leave evidence the driver did not produce (`docs/05-check.md:648`). |

The frozen C5 import scanner reported that no new test file was added. The appended tests import and call the production module, and the local red→green rerun exercised those calls (`gate-logs/C5-prod-path.log:10`, `template/tests/test_evidence_provenance.py:35`, `template/tests/test_evidence_provenance.py:1364`). The added gate-time filesystem checks detect changes between commands. The diff adds no capability probe for a path that assumes the capability is present.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue #909 (gate run writes only driver-captured evidence)

**The evidence holds up.** I re-ran the proof on a copy of `$PDCA_TARGET`. On the patched tree, `tests.test_evidence_provenance` gives 74 OK. With the `gates.py`, `assemble.py` and `cli.py` hunks reverted to HEAD, it gives `FAILED (failures=27)`, the same 27 cells as `gate-logs/C4-verify.log:986-1302`. The cells call the production entry points (`gates.run_gates`, `cli._gates`, `cli.main`, `gates.run_gates_dry`), not a copy. The `C5-prod-path` "pass" is empty: it says "patch adds no new test file — nothing to assert", because the file already existed. So C5 is no evidence either way; I checked by hand instead.

**The fix does not hold.** These inputs break it:

- NEEDS-HUMAN [impl] — **On a case-insensitive filesystem, a case-only rename makes the hold delete a held entry, and the run records CHECKED.**
  - **Where:** `template/src/pdca_harness/gates.py:1027` finds changed entries by looking up each pre-run name. On APFS or NTFS that lookup still finds a renamed entry. `gates.py:1039` then treats every listed name not exactly equal to a pre-run name as a plant. `gates.py:1160` removes it with `_scrub_planted`, which renames and deletes it. Nothing checks the held entries again after that removal.
  - **How I tested it:** I emulated a case-insensitive filesystem by mocking `gates.os.listdir` and `do_safety.os.rename` (probes in `work/probes/`).
    - (a) A gate runs `mv "$PDCA_BUNDLE/sources" "$PDCA_BUNDLE/Sources"`. `run_gates` returns a record and the bundle reads **CHECKED**. `sources/`, the only copy of the tracker thread, is **deleted**, and nothing is kept aside. The `gates:` line says "Each row started on the bundle as it was before the run" (`gates.py:1229`). This breaks brief Case "Gate edits a file under `iteration-v1/` or `sources/` → … bundle reads at most BUILT". `iteration-v1/` fails the same way.
    - (b) Row 1 runs `mv patch.diff Patch.diff`. The C4 row after it reads **no `patch.diff`**: my probe recorded `MISSING`. The record is still CHECKED.
    - (c) The same rename in the last row: after `run_gates` returns, `patch.diff` is **gone**, although its bytes were held. The bundle reads PLANNED.
  - **Why it matters here:** the repo treats case-insensitive filesystems as real. `state.evidence_owners` casefolds for exactly this reason (`state.py:315-321`).
  - **Fix:** match listed names to pre-run names by `casefold()`, or by `(st_dev, st_ino)`. Alternatively, repeat the changed/put-back pass after `_take_out` until nothing changes.
  - **Test:** add a cell that emulates the alias with the same mocks. Linux CI is case-sensitive, so it will never go red there otherwise.
  - P2.

- NEEDS-HUMAN [human] — **A change the hold cannot put back is laundered by the next Check; nothing lasting records it.**
  - **Concrete case:** `patch.diff` is 1 MiB + 1 byte, so it is held by hash only. A gate rewrites it to `forged\n` once, using a marker file outside the bundle.
    - Run 1 raises `BundleChanged`. The bundle reads BUILT. The forged bytes stay at `patch.diff`, and the original cannot be recovered.
    - Run 2 records **CHECKED**. C4 read `forged\n`. `bundle_writes` is `None`, so §6 is silent.
    - `flow._isolate` (`flow.py:72-80`) only skips the bundle on run 1, so the next `pdca flow` does run 2 unattended. Publish would then ship the rewritten patch.
  - **Against the brief:** brief Scope (`brief.md:6`) requires that such a change "writes `EVIDENCE_HOLD`, names it, and the verdict is not recorded as CHECKED".
  - **On the base:** `template/src` has no `EVIDENCE_HOLD` at all. The brief said to stop and report in that case. Instead the patch:
    - documents the laundering as a residual (`docs/05-check.md:652-653`);
    - adds "a bundle in which nothing can be moved … reads what the gate command made it" (`docs/05-check.md:653-656`);
    - asserts **CHECKED** for that case (`template/tests/test_evidence_provenance.py:1764`). The brief's fail-closed rule says "must not read past BUILT" (`brief.md:6`, `:27`, `:34`).
  - **Decision needed:** a human chooses between waiting for #919's marker to land and accepting these residuals beyond the three in `brief.md:7`.

- NEEDS-HUMAN [human] — **The settled round can still forge the C4 log that the driver's record cites.**
  - **Where:** `run_settled` runs its rows through `_rows_on` with no `before` hook (`gates.py:340`). It writes logs with `clear=False` (`gates.py:369`).
  - **Concrete case:** a `rounds = "settled"` T3 row writes `gate-logs/C4-verify.log` = `PDCA-EVIDENCE: forged green`. After `driver.settle`, the record's C4 **`fail`** row cites that forged log, and §6 says nothing.
  - A bare `gates.run_settled` also leaves a planted accepted `SUMMARY.md` in place, and the bundle reads **COMPLETE**. On the driver path, `driver.settle` re-assembles SUMMARY over the plant, so only the forged log survives there.
  - **Scope:** this was already true on the base. The patch edits `run_settled` but calls it a residual (`docs/05-check.md:656-657`). That residual is not one of the three the brief accepts (`brief.md:7`).
  - **Decision needed:** a follow-up issue reference, or extend the hold to `run_settled`.

**What I tried and could not break:**
- **Confirm-once:** each attempt starts from the held bytes (`gates.py:1525-1526`).
- **Verify base:** the brief and base-marker read comes after `before()` (`gates.py:1451` vs `:1499`).
- **`host_ci` rows:** they also go through `before()` (`gates.py:739`).
- **Plants at owned paths:** a planted record or log is replaced, and no §6 item is raised for it.
- **Settled-round pin:** `_attests` after a put-back fails toward attesting nothing, because the put-back gives the file a new inode (`gates.py:838-850`).
- **Driver writes during rows:** no driver code writes into the bundle while rows run (`progress`/`lane` write nothing; the #1127 hold is in memory).
- **Moved-aside bundle copies:** `.pdca-gate-kept-issue_*` does not match the `issue_*` bundle globs.
- **Batch flow:** `flow._isolate` contains `BundleChanged` to the one bundle.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #909 (gate run writes only driver-captured evidence)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All `path:line` references are on the patched target at `$PDCA_TARGET` (`template/src/pdca_harness/…`).

## Result

**I found no correctness defect the patch introduces, and nothing needs a human.** What I checked:

- **Callers.** `run_gates` is the only caller that passes `hold_inputs` / `log_dir` (`gates.py:256-260`). `run_gates_dry`, the working-tree re-gate and the integration re-gate (`gates.py:506`, `:537`, `:552`) hold nothing and write no logs, as on the base. So the `hold is None` + `log_dir` branch of `_held_rows` (`gates.py:781-789`) is never reached.
- **Order of exit steps.** `with rows_on, _held_rows(…)` (`gates.py:694`) runs the sweep first, then writes the logs, and only then releases the lane lock. A row that raises, or a `BundleChanged`, skips the log write. That matches the docs.
- **When the hold is taken.** `before_row` runs before the base-ladder read of `brief.md` and before the confirm re-run (`gates.py:1451-1452`, `:1525-1526`). The hold is taken after `_snapshot_patch` and `for_gate`, so the settled snapshot and anything the tree build wrote are held as pre-run input.
- **Driver order.** Check runs `run_gates` before the leaves, one step after another (`driver.py:108-120`). No reviewer or advisory leaf writes into the bundle while the gates run, so a legitimate artifact cannot be taken out by mistake. The shipped gate scripts (`engine/scripts/run-verify.sh`, `scripts/checks/test_exercises_production.py`) only read `$PDCA_BUNDLE`.
- **Clean run.** `_finalize` adds `bundle_writes` only when it is non-empty (`gates.py` `_finalize`), so the record and logs of a clean run keep the base's shape. The `CLEAN_EXPECTED` byte-compare cell covers this.
- **`run_settled`.** It writes the settled-round logs at `gates.py:367-369`, before the `_identity` discard check at `:370`. The base wrote those logs inside the loop anyway, so this is not a regression.
- **Edited suites.** The rewrites in `tests/test_flow_slice.py`, `tests/test_host_ci.py` and `tests/test_verify_base.py` only move each probe file beside the bundle, into the test's own `mkdtemp` root. Their assertions are unchanged, so they still fail if the export or lane contract breaks. The C4 log shows the new cells red without the fix and green with it, and T3 (root and driver suites) passed.

## Findings

- (P3, efficiency, no action needed) `template/src/pdca_harness/gates.py:1027` — `_InputHold.restore()` calls `do_safety._fingerprint` on **every** top-level entry. That hashes the full content of `iteration-v*/`, `sources/` and an earlier run's `gate-logs/`, and it runs before each row, before each confirm attempt and once more at the sweep. A bundle with many archived iterations therefore re-hashes its whole history about (rows + 2) times per Check. That is small next to the gate commands (T3 alone took 440 s here), so I'm noting it, not asking for a change. If it ever matters, one cheap pre-filter is to compare `lstat` (inode, size, mtime_ns, ctime_ns) and hash only on a mismatch. It has to stay conservative, because ctime cannot be set back.
- (P3, reuse, optional) `template/src/pdca_harness/gates.py:904` (`_lstat_or_none`) and `:912` (`_make_movable`) overlap with helpers that already live in `do_safety` (`_lmode`, `_lstat_id`, and the read-only handling around `_scrub_planted`). They are small and correct. Folding them into `do_safety` would leave one copy of the "make a row's read-only tree movable" rule for #976, #920 and #909, but that is cleanup, not a defect.

Clean on both lenses apart from the two optional P3 notes above.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Decide whether to re-enter Plan for the evidence retention contract — the supplied base has no `EVIDENCE_HOLD` reader, and this patch deletes recoverable plants and reports them through the current gate record, so it leaves neither the specified quarantine copy nor the persistent hold after irrecoverable damage (`brief.md:6`, `template/src/pdca_harness/do_safety.py:336`, `template/src/pdca_harness/assemble.py:435`, `template/src/pdca_harness/state.py:517`).
- [ ] C5 Causal adequacy — Keep the bundle at or before BUILT even when cleanup cannot move the planted record and the patch — the rerun of the pinned-file test passes by expecting `CHECKED`, so a subsequent invocation can still read gate-written evidence as state (`template/tests/test_evidence_provenance.py:1756`, `template/src/pdca_harness/gates.py:1273`, `template/src/pdca_harness/state.py:544`).
- [ ] T5 Judgment — Confirm merged and closed or rejected work for the remaining affected paths — the brief records a history command keyed to `gates.py` and disposition of #599, while the supplied single-commit history cannot corroborate those results or cover `assemble.py`, `cli.py`, the tests, and the shipped docs (`brief.md:35`, `template/src/pdca_harness/assemble.py:435`, `template/src/pdca_harness/cli.py:1251`).
- [ ] Validation — fitness-to-purpose — Decide whether the synchronous, single-bundle protection meets the operational evidence requirement — a driver killed mid-run, a surviving writer, or a command writing into a sibling bundle can still leave evidence the driver did not produce (`docs/05-check.md:648`).
- [ ] **On a case-insensitive filesystem, a case-only rename makes the hold delete a held entry, and the run records CHECKED.**
- [ ] **A change the hold cannot put back is laundered by the next Check; nothing lasting records it.**
- [ ] **The settled round can still forge the C4 log that the driver's record cites.**
- [ ] **The hold design contradicts the prerequisite it says it reuses.** The Scope line says to hold "the bytes of EVERY file already in the bundle that the gate run does not own" and to "restore any held file that changed or vanished" before each row and each attempt. The Ordering note says the hold "should reuse #920's hold rather than write a second one", and describes #920 as "copy small top-level files, **hash the rest**". You cannot restore a file you only hashed. Cases 21, 25 and 26 require restoring `patch.diff`, `brief.md`, `rubric-snapshot.md`, `MANUAL-VERIFICATION.md` and the quarantine record. Any of these that #920 classes as "the rest", or that sits outside the top level, can only be detected, not restored. Do will either write a second hold (which the brief forbids) or miss the criterion. The brief should say which files must be held as bytes, whatever #920 does.
- [ ] **The prerequisites are not built, and the brief disagrees with itself about what they are.** `dependency-state.json` lists 919 → `PLANNED` and 920 → `PLANNED`. Both exist, but neither is accepted. `Depends on: 919, 920` (brief line 38) does not match the Plan-review response (line 34): "this brief keeps `Depends on: 908`, so it builds only on a wave base that already holds child-1's accepted result". The body also still says "child-1" throughout (Falsifiability: "On `main` + child-1"; "child-1's quarantine routine, owner list and §6 quarantine-record feed"). That name now covers two bundles. Main has no quarantine code at all: `quarantine` appears only in `flow.py` and `signoff.py`, never in `gates.py`, `assemble.py` or `state.py`. So every citation of the form "child-1's … `path:line` on the wave base" cannot be checked until #919 and #920 land. The red→green also depends on a base that holds both of them. Fix line 34, and replace "child-1" with #919 or #920 in each place.
- [ ] **"`run_gates_dry` unchanged" conflicts with where the brief puts the hold.** Scope puts the hold and restore "Inside `run_gates` / `_run_checks` (`gates.py:342`)". The restore has to run before each row and before attempt 2 (`gates.py:598`). That code is inside `_run_checks`/`_run_one`, which `run_gates_dry` also calls (`gates.py:276-277`, with `confirm=True`, `bundle=d`). Case 30 says `run_gates_dry` / `pdca revalidate` stay "unchanged", and `gates.py:270-273` documents that the dry path "never mutates" a frozen bundle. If the restore lives in `_run_checks`, revalidate starts restoring and quarantining files in a COMPLETE bundle. If it is gated on `log_dir`/`write_to`, revalidate keeps measuring over forged inputs. The brief should say which, and how the hold is turned on only from `run_gates`, for example with a parameter.
- [ ] **Two fixes under one slug.** The slug and Invariant are about *output* provenance: evidence is written only from the driver's capture, after the loops. The per-row and per-attempt *input* restore (Cases 23–24; "so every row measures the pre-run input") is a separate defect: cross-row input tampering inside the gate run. It needs its own mechanism (restore between rows, inside `_run_one` before `:598`) and its own red tests. With chmod fail-closed, standalone CLI parity, host_ci ordering, docs 05 and the driver comment on top, this is 16 cases at "high" difficulty. Consider splitting off the input-integrity part, or say explicitly why it cannot ship separately.
- [ ] **The fail-closed "must not read past BUILT" may hide a `state.py` change.** On main, CHECKED is derived from files present (`state.py:348` ff.; `check-gates.json` is in `DOWNSTREAM_OF_BRIEF` at `state.py:121-127`). Case 27 covers a planted `check-gates.json` that "still cannot be moved". There, `state.state(d)` would read CHECKED unless some marker overrides it. The brief points to #919's "hold marker" (Ordering note) but does not say this child relies on `state.py` from #919 and makes no `state.py` change of its own. If #919's marker does not cover the gate-time case, Do will need to edit `state.py`, and Scope does not list that file. Say so either way.
- [ ] **The quarantine success criterion is ambiguous.** The criterion says planted files are moved "with one stderr line and one §6 item", but the cell plants several files at once (`check-gates.json`, two logs, `SUMMARY.md`, and rewrites `patch.diff`). Is it one line and one item per file, or one per run? A reviewer cannot tell pass from fail without knowing which. Also, `gate-logs/*` and `check-gates.json` are gate-owned, so those plants are overwritten rather than quarantined. The criterion should say which plants produce a §6 item.
- [ ] **Minor scope addition.** "Supersedes `driver.py:116-117`" means editing a comment in `driver.py`. Scope does not list that file, which is otherwise untouched. It is small, but it is extra review surface. Either list it or drop it.
- [ ] C1 Spec — Decide whether to reopen Plan to reconcile the promised quarantine and persistent hold with the reviewed base. The base has #976’s Do-side hold, and a fixture with `EVIDENCE_HOLD` still read CHECKED (`brief.md:6`, `docs/04-do.md:854`, `template/src/pdca_harness/state.py:506`).
- [ ] T5 Judgment — Settle overlap with merged and closed or rejected work by affected path before sign-off. The brief records a `gates.py` search and closed #599. The history query across all seven paths returned just the synthetic base (`brief.md:35`, `template/src/pdca_harness/assemble.py:431`).
- [ ] **The brief's #919 machinery is missing on this base, and the builder swapped in a weaker design instead of stopping and reporting, as the brief required.** The brief relies on #919's `EVIDENCE_HOLD` marker (which `state.state` honours), a quarantine directory and a quarantine record that feeds §6 ("no new `assemble.py` code is expected"). None of these exist here: there is no `EVIDENCE_HOLD` or quarantine anywhere in `template/src`. What the patch does instead:
- [ ] **The settled round, which is part of Check, holds nothing. This adds a residual the brief does not list.** `run_settled` runs its rows through `_rows_on` with no `settle`, and the only check afterwards is patch identity (`gates.py:339-342`, `gates.py:366-371`). `docs/05-check.md:649-652` calls this a residual, but the brief's accepted residuals are only the killed driver, a background writer and sibling bundles.
- [ ] **The brief relies on #919 code that this base does not have, so the patch takes a different approach.** This base has no `EVIDENCE_HOLD` marker, no quarantine routine and no quarantine record. `grep` finds none of them under `template/src`. The patch makes these changes instead:
- [ ] C1 Spec — Resolve the failed-run contract on the reviewed base — the brief requires an existing `EVIDENCE_HOLD` and excludes state changes. The reviewed state reader advances on the presence of the gate record and lacks that marker (`brief.md:6`, `template/src/pdca_harness/state.py:506`, `template/src/pdca_harness/state.py:544`).
- [ ] C3 Change — Decide whether to revise the brief’s retention requirement — successful cleanup discards displaced versions and records their names, so the human loses the quarantined copies the brief promises for inspection (`brief.md:3`, `template/src/pdca_harness/gates.py:1085`, `template/src/pdca_harness/gates.py:1104`, `template/src/pdca_harness/assemble.py:435`).
- [ ] T5 Judgment — Confirm merged and closed/rejected prior art across the remaining affected paths — the brief documents a path-based history search for `gates.py` and one closed issue comparison, and the disposable target has only a synthetic base commit (`brief.md:35`).
- [ ] **A failed run leaves no marker, so the next run accepts the forged state.** The brief requires that a gate editing a file under `iteration-v1/` or `sources/` gets `EVIDENCE_HOLD` written. Its fail-closed rule says that once `run_gates` returns, every evidence file is either the driver's own write or untouched. Neither `EVIDENCE_HOLD` nor #919's quarantine routine exists on this base (grep of `template/src/pdca_harness`). `restore()` notes a changed entry it holds by hash only as lost, and leaves it in place (`template/src/pdca_harness/gates.py:1008-1011`). Nothing persists after the run.
- [ ] **The hold reverts any concurrent writer, not just gate commands, and blames a gate.** The rubric's "Locks and shared worktrees" rule says never sweep what another run or a human still owns.
- [ ] **The settled round (#1040) still runs with no hold, and in wave auto-iterate mode its rows are the slow suite that runs the patch's own tests.**
- [ ] **Planted files are deleted rather than quarantined, and §6 is fed by a new record key rather than #919's quarantine record.** The brief's Success criterion and Scope say planted later-beat files are "moved to the quarantine directory with #919's routine" and the §6 item "comes from #919's quarantine record via `collect_needs_human` — no new `assemble.py` code is expected". The patch does something else:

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep the bundle at or before BUILT even when cleanup cannot move the planted record and the patch — the rerun of the pinned-file test passes by expecting `CHECKED`, so a subsequent invocation can still read gate-written evidence as state (`template/tests/test_evidence_provenance.py:1756`, `template/src/pdca_harness/gates.py:1273`, `template/src/pdca_harness/state.py:544`).; **On a case-insensitive filesystem, a case-only rename makes the hold delete a held entry, and the run records CHECKED.**. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-17

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

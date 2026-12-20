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

Review #909’s protection of Check evidence and pre-run bundle inputs from writes by gate commands, including standalone `pdca gates`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which evidence the driver owns, what later rows must read, and when a failed run must leave the bundle at BUILT or earlier (`brief.md:3`, `brief.md:6`, `brief.md:34`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the tests retained, 238 tests ran and 35 failed on assertions, including a surviving unconfigured log and modified bytes reaching the later verifier (`template/tests/test_evidence_provenance.py:1346`, `template/tests/test_evidence_provenance.py:1465`, `gate-logs/C4-verify.log:1405`). |
| C3 Change | NEEDS-HUMAN | Decide whether to re-enter Plan for the missing hold and quarantine interfaces — the supplied base lacks the planned state marker, the patch deletes recoverable plants, and the existing pinned-cleanup test returned CHECKED after the run raised (`brief.md:6`, `template/src/pdca_harness/gates.py:1265`, `template/src/pdca_harness/state.py:544`, `template/tests/test_evidence_provenance.py:1843`). |
| C4 Verification (red→green) | PASS | After restoring the production patch, all 238 cases from the red run and 37 additional regression cases passed, including the byte-for-byte clean-run comparison. The frozen C4 log also shows assertion failures on the red leg and green on the patched leg (`template/tests/test_evidence_provenance.py:1441`, `gate-logs/C4-verify.log:15`, `gate-logs/C4-verify.log:1407`, `gate-logs/C4-verify.log:2375`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep a damaged hash-only input from becoming the baseline for the next Check — the large-input test raises and leaves the bundle BUILT, with the changed patch still at its live path and no durable hold (`template/tests/test_evidence_provenance.py:1571`, `template/src/pdca_harness/gates.py:1015`, `template/src/pdca_harness/gates.py:1403`, `docs/05-check.md:665`). |
| T1 Structure | PASS | The deterministic matrix still takes its result from configured and host rows, and their logs are captured before the record is published. The existing row format survives the clean-run comparison (`template/src/pdca_harness/gates.py:694`, `template/src/pdca_harness/gates.py:781`, `template/tests/test_evidence_provenance.py:1441`). |
| T2 Shape | PASS | Independent docs lint, the 79-page render and internal link audit, and six docs-check unit tests passed. Both frozen docs logs show lint and link results, and the shipped template explains the gate author contract (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`, `template/PCDA/quality-cycle/10-adapting.md:79`). |
| T3 Runtime | PASS | The frozen run completed 61 root and 4,140 driver tests, with five driver skips. The local suite reruns hit the same installed-sandbox ownership check, and local upgrade cases skipped because the disposable copy has no release tags (`gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3891`, `template/tests/test_leaf_sandbox_install.py:1295`, `template/src/pdca_harness/leaves.py:731`). |
| T4 Contribution | N/A | The configured audit ran before the contribution artifacts were drafted. The mandatory publish gate reruns the substantive audit (`check-gates.json:96`, `gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Complete the prior-art search by affected path and verify native case-only rename behavior — the brief records merged history for `gates.py` and one closed issue, while the case-alias tests use a shim on the case-sensitive reviewer filesystem (`brief.md:35`, `template/tests/test_evidence_provenance.py:2012`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the resulting protection is sufficient for how Check and standalone `pdca gates` are used, given the documented limits around interrupted runs, surviving writers, and writes outside the bundle (`brief.md:7`, `docs/05-check.md:659`). |

## Evidence behind the judgments

- The supplied disposable checkout matched the patch before and after the red-to-green run. A path-scoped Git history query across all 11 changed files returned only the synthetic base commit. The brief establishes that a prior-art search ran for `gates.py`, but provides no merged or closed/rejected search results by path for the other changed files (`brief.md:35`).
- The existing fault-injection case passed after `run_gates` raised `BundleChanged`. An independent state read immediately after the raise returned `CHECKED`. The large-input case raised the same exception and read `BUILT`. The brief explicitly requires a durable hold for hash-only loss and says to stop for a scope decision if the available state machinery cannot cover a stuck plant (`template/tests/test_evidence_provenance.py:1843`, `template/tests/test_evidence_provenance.py:1571`, `brief.md:6`, `brief.md:32`).
- The production-path scanner selected zero new test files, matching the frozen log. The independently rerun edited tests import the production package and exercise the real gate entry point. The patch adds no production capability probe of the kind covered by the C5 smell test (`gate-logs/C5-prod-path.log:10`, `template/tests/test_evidence_provenance.py:35`, `template/tests/test_evidence_provenance.py:1312`).
- The single failure in each local full-suite invocation came from the existing real-sandbox test. The installed `bwrap` was visible with UID 65534 inside the reviewer sandbox, and the trust rule requires UID 0. The frozen environment exercised the update-compat cases that skipped locally (`template/src/pdca_harness/leaves.py:721`, `template/tests/test_leaf_sandbox_install.py:1293`, `gate-logs/T3-suite.log:77`).

To check native casing, run the existing case-only rename fixture from `template/` with `TMPDIR` set to a writable directory on a case-insensitive volume. This invocation disables the fixture’s path shim. The assertions check that the verifier sees the original patch, the original directory spelling and input bytes return, and assembly emits one §6 item (`template/tests/test_evidence_provenance.py:2102`).

```sh
TMPDIR=/path/to/case-insensitive-test-dir PYTHONPATH=src python3 - <<'PY'
from contextlib import nullcontext
import unittest
from tests import test_evidence_provenance as evidence

evidence._case_insensitive = nullcontext
name = "test_a_case_only_rename_is_moved_back_on_a_case_insensitive_filesystem"
case = evidence.ARenamedEntryIsMovedBackNotTakenOut(name)
result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([case]))
raise SystemExit(not result.wasSuccessful())
PY
```

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_909 (the gate run writes only evidence the driver captured)

## Re-running the red→green proof

- **Green leg, re-run here.** `PYTHONPATH=src python3 -m unittest tests.test_evidence_provenance`, run from `$PDCA_TARGET/template`: 81 tests, OK.
- **Red leg, from the frozen log.** `gate-logs/C4-verify.log:983-1407` shows 35 failures with the production change reverted. All of them are assertion failures; there is no Import, Attribute or Name error, so the red comes from behaviour and not from missing API.
- **Golden cell.** The clean-run cell (`test_a_clean_run_writes_what_the_base_wrote`) passes on both legs, as the brief intends.
- **The C5 `pass` is empty.** The gate says "patch adds no new test file — nothing to assert" (`gate-logs/C5-prod-path.log`), because the cells were appended to #919's existing file. I checked the production path by hand instead:
  - the cells call `gates.run_gates` (`template/tests/test_evidence_provenance.py:1318`), `cli.main` (`:1676`) and `assemble.collect_needs_human` directly, so they exercise the real code, not a copy;
  - do not cite C5 as evidence for this patch.

## Attacks that failed (the fix held)

Each of these was run against the patched tree and the result was correct:

- **Symlinked `gate-logs`.** A `gate-logs` symlink planted to an outside directory was taken out. The outside directory was untouched and the record was the driver's.
- **Inode reuse.** Two cases:
  - `rm patch.diff; printf forged > SUMMARY.md`;
  - `rm brief.md` plus a forged `check-gates.json`.

  In both, everything was put back, with one `gates:` line and one §6 item.
- **FIFO or device entries.** A FIFO or a link to a device in place of a held file is guarded by `O_NONBLOCK` and `S_ISREG` in `do_safety._content`.
- **Other suites whose gates write into `$PDCA_BUNDLE`.** `template/tests/test_flow_wave_mode_none.py:112,119` and `test_sources.py` reach the bundle only through `run_gates_dry`, publish's T4 slot or `notes_cmd`. None of those hold anything, so they are unaffected.
- **Kept bundles in root scans.** A bundle moved aside as `.pdca-gate-kept-issue_*` matches no `issue_*` root glob, so no scan picks it up.

## Findings

- NEEDS-HUMAN [human] — **A run that cannot put the bundle back leaves no lasting mark, so the next Check records CHECKED over what the gate wrote.**
  - **Where:** `template/src/pdca_harness/gates.py:1150-1151` and `:1332-1333` raise `BundleChanged` and leave the bundle at BUILT, with nothing persisted. `docs/05-check.md:666` admits that "the next Check runs on whatever is left".
  - **Case, run on the patched tree:**
    - the bundle's `patch.diff` is just over 1 MiB, so it is held by its hash only;
    - one gating row: `grep -q FORGED "$PDCA_BUNDLE/patch.diff" || { <rewrite patch.diff, append FORGED>; }; grep -q FORGED "$PDCA_BUNDLE/patch.diff"`.
  - **Result:**
    - Run 1 raises `BundleChanged`. The bundle reads BUILT and the forged patch stays in place.
    - Run 2 is the next `pdca run` or `pdca flow`, which can run unattended. It records `overall: pass` and CHECKED over the patch the gate wrote, with no #909 §6 item.
    - A one-time write under `sources/` behaves the same way.
  - **What the brief asked for:** this is the brief's own case, "Gate edits a file under `iteration-v1/` or `sources/` → `EVIDENCE_HOLD` written … bundle reads at most BUILT", and it breaks the brief's fail-closed rule.
  - **Why the brief could not be followed as written:** its premise does not hold on this base. `template/src/` has no `EVIDENCE_HOLD` marker and no #919 quarantine routine or record. For that case the brief said Do should stop and report. Instead the patch:
    - builds its own move-aside scheme (`gates.py:1380-1450`: `_fail_closed`, `_bundle_aside`, `_UNBUILT` at `:881`);
    - deletes plants on the success path (`gates.py:1265`, `_scrub_planted`) instead of quarantining them, so they cannot be inspected afterwards;
    - adds new §6 code (`assemble.py:435`).
  - **Decision needed:** whether a lasting marker (a `state.py` change, out of scope here) is required before this invariant can be claimed, and whether to accept those substitutions.

- NEEDS-HUMAN [human] — **The settled round (#1040) runs gating rows with no hold.**
  - **Where:** this diff changes `run_settled` (`template/src/pdca_harness/gates.py:297-387`) only to move the log write (`:369`, `clear=False`).
  - **Case, run on the patched tree:**
    - a `rounds = "settled"` C4 row whose command writes `$PDCA_BUNDLE/gate-logs/T2-docs.log` ("forged"), `check-review.md` and `build-notes.md`;
    - `gates.run_gates(d, cfg, defer_settled=True)`, then `gates.run_settled(d, cfg)`.
  - **Result:**
    - the bundle reads CHECKED;
    - the record's T2 row `log` key points at the forged log;
    - the planted `check-review.md` and the rewritten `build-notes.md` survive;
    - no §6 item names any of it.
  - **Why it matters:** this breaks the brief's case "Gate writes another configured rule's `gate-logs/<rule>.log` → that log is the driver's capture" on the very path whose verdict the wave hands to the human for accept. It is not among the brief's three accepted residuals; `docs/05-check.md:672` adds it on its own authority.
  - **Decision needed:** extend the hold to `run_settled`, or track it as a follow-up issue.

- NEEDS-HUMAN [impl] — **(P3) The driver discards which row wrote into the bundle.**
  - **What the driver knows:** a change is found by `before_row` (`gates.py:1145`) right after one particular row, or by the sweep after the last row.
  - **What it records:**
    - `_InputHold` keeps no rule id, so the `gates:` line and the §6 item name paths only. Yet the §6 text asks the human to "find which gate's command … wrote there" (`gates.py:970`).
    - When a run raises `BundleChanged`, `_held_rows` (`gates.py:781-789`) skips `_write_gate_logs`. The in-memory captures of the rows that did run, the culprit's included, are dropped.
  - **Case, run on the patched tree:** rows T2, then T3 (appends to `sources/thread.md` and prints "suite output the human needs"), then C4. Afterwards no bundle file holds T3's output, and the line names only `["sources"]`.
  - **Fix:** pass the row's rule id into `before_row` and the sweep, and name it in `_said` and `record()`. On a failed run, write the captures under a `.pdca-gate-kept-…` name.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: #909 (gate run writes only driver-captured evidence)

What I looked at: `gates.py` (`_InputHold`, `_held_rows`, `_write_gate_logs`, the `_run_one` `before` hook, `run_settled`), `cli.py`, `assemble.py`, and the cells appended to `test_evidence_provenance.py`. All lines are cited on `$PDCA_TARGET` with the patch applied. I re-ran `tests.test_evidence_provenance`, `tests.test_gate_logs` and `tests.test_check_resume` on the target: 106 tests, all OK. The gate evidence agrees: C4 is red before the fix and green after it, and T3 passes.

## Correctness

I found no new correctness bug in the hold logic. These paths behave as the brief asks:

- The restore before each row and each confirm attempt (`template/src/pdca_harness/gates.py:1031-1070`) runs through the `before` hook. That hook fires after the `cmd_error` early return and before the base ladder reads `brief.md`.
- The sweep, then the log write, then `_finalize` run in the brief's order (`gates.py:781-789`). The logs are written only when no row raised and nothing was lost.
- `BundleChanged` is caught in both CLI entries: `cli.py:470` and `cli.py:1251`.

I also checked these edge cases and they are harmless:

- **Inode reuse in `_held_as`.** A matched entry is always followed by a byte put-back or a "lost" verdict, so a false match changes nothing.
- **Restore and the #1040 `_identity` attestation.** A restored `patch.diff` gets a new inode, so the settled round drops its pin. That fails toward not attesting.
- **Batch flow.** It catches `Exception` per bundle (`flow.py:72`), so a `BundleChanged` cannot abort a wave.

## Findings

- NEEDS-HUMAN [human] — **The fix uses a different mechanism from the one the brief prescribes.** The brief says planted files are "moved to the quarantine directory with #919's routine", the §6 item comes "from #919's quarantine record … no new `assemble.py` code is expected", and fail-closed "relies on #919's `EVIDENCE_HOLD` marker". The target base has none of these: no quarantine routine and no `EVIDENCE_HOLD` in `state.py`. So the patch does three things the brief did not plan:
  - In the normal path it **deletes** plants through #976's `_scrub_planted` (`template/src/pdca_harness/gates.py:1265`). A forged `SUMMARY.md` or `check-gates.json` is destroyed, and only its name survives on the stderr line and in §6. The §6 item then asks the human to "find which gate's command wrote there", with no artifact left to look at.
  - It adds new §6 code (`template/src/pdca_harness/assemble.py:435`).
  - It replaces the marker with a three-step fallback (`gates.py:1380-1430`): move `patch.diff` and the close marker aside so the bundle reads PLANNED; failing that, move the whole bundle directory to a sibling `.pdca-gate-kept-…` name so it reads UNPLANNED.

  Each choice is coherent and documented in docs 05. Together they are an architectural deviation from the brief's dependency on #919/#920 that the human should ratify, or else re-scope once #919 lands. Moving a bundle directory out of its `issue_<id>` path is the most invasive of the three.

- Efficiency (minor, no action needed) — `restore()` recomputes `do_safety._fingerprint` over **every** top-level entry before each row and each confirm attempt, and again in the sweep (`template/src/pdca_harness/gates.py:1050`). That includes full recursive SHA-256 walks of `sources/`, every archived `iteration-v*/` (each holding its own `gate-logs/`) and the pre-run `gate-logs/`. The cost grows with iteration count × rows × attempts. It is negligible next to a T3 run of about 430 s today, but it is the hot spot if bundles grow. Comparing a cheap `lstat` tuple first (size, mtime_ns, ctime_ns, ino) before hashing would remove most of it without weakening detection, because a write always moves ctime.

- Simplification (minor, no action needed) — In `_held_rows` (`template/src/pdca_harness/gates.py:781-789`), the `hold is None` plus `log_dir is not None` combination is unreachable. `run_gates` (`gates.py:257`) is the only caller that passes `log_dir`, and it always passes a hold. The helper could drop the `nullcontext` branch, or assert the pairing, so a future caller cannot get logs written with no hold.

Nothing in the diff falls in the rubric's noise classes (DCO, metadata). The template and docs move together: `pdca.toml.jinja`, `10-adapting.md`, and docs 05 and 08 are all updated.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Decide whether to re-enter Plan for the missing hold and quarantine interfaces — the supplied base lacks the planned state marker, the patch deletes recoverable plants, and the existing pinned-cleanup test returned CHECKED after the run raised (`brief.md:6`, `template/src/pdca_harness/gates.py:1265`, `template/src/pdca_harness/state.py:544`, `template/tests/test_evidence_provenance.py:1843`).
- [ ] C5 Causal adequacy — Keep a damaged hash-only input from becoming the baseline for the next Check — the large-input test raises and leaves the bundle BUILT, with the changed patch still at its live path and no durable hold (`template/tests/test_evidence_provenance.py:1571`, `template/src/pdca_harness/gates.py:1015`, `template/src/pdca_harness/gates.py:1403`, `docs/05-check.md:665`).
- [ ] T5 Judgment — Complete the prior-art search by affected path and verify native case-only rename behavior — the brief records merged history for `gates.py` and one closed issue, while the case-alias tests use a shim on the case-sensitive reviewer filesystem (`brief.md:35`, `template/tests/test_evidence_provenance.py:2012`).
- [ ] Validation — fitness-to-purpose — Decide whether the resulting protection is sufficient for how Check and standalone `pdca gates` are used, given the documented limits around interrupted runs, surviving writers, and writes outside the bundle (`brief.md:7`, `docs/05-check.md:659`).
- [ ] **A run that cannot put the bundle back leaves no lasting mark, so the next Check records CHECKED over what the gate wrote.**
- [ ] **The settled round (#1040) runs gating rows with no hold.**
- [ ] **(P3) The driver discards which row wrote into the bundle.**
- [ ] **The fix uses a different mechanism from the one the brief prescribes.** The brief says planted files are "moved to the quarantine directory with #919's routine", the §6 item comes "from #919's quarantine record … no new `assemble.py` code is expected", and fail-closed "relies on #919's `EVIDENCE_HOLD` marker". The target base has none of these: no quarantine routine and no `EVIDENCE_HOLD` in `state.py`. So the patch does three things the brief did not plan:
- [ ] external dependency: case-insensitive filesystem (APFS/NTFS) — the case-only-rename and alias cells (`ARenamedEntryIsMovedBackNotTakenOut`, `template/tests/test_evidence_provenance.py:2069-2167`) run on Linux through an `os`-level emulation (`_case_insensitive`, `:2011-2060`), not on a real case-insensitive filesystem; on a Mac (APFS default) run `cd template && PYTHONPATH=src python3 -m unittest -v tests.test_evidence_provenance.ARenamedEntryIsMovedBackNotTakenOut tests.test_evidence_provenance.TheGateRunFailsClosedWhenItsOwnCleanUpFails` — there the rows' `mv patch.diff Patch.diff` / `mv sources Sources` are real case-only renames, and `_inputs` (`:1014`, keyed by the stored spelling via `rglob`) catches a spelling not restored or a held entry deleted.
- [ ] **The hold design contradicts the prerequisite it says it reuses.** The Scope line says to hold "the bytes of EVERY file already in the bundle that the gate run does not own" and to "restore any held file that changed or vanished" before each row and each attempt. The Ordering note says the hold "should reuse #920's hold rather than write a second one", and describes #920 as "copy small top-level files, **hash the rest**". You cannot restore a file you only hashed. Cases 21, 25 and 26 require restoring `patch.diff`, `brief.md`, `rubric-snapshot.md`, `MANUAL-VERIFICATION.md` and the quarantine record. Any of these that #920 classes as "the rest", or that sits outside the top level, can only be detected, not restored. Do will either write a second hold (which the brief forbids) or miss the criterion. The brief should say which files must be held as bytes, whatever #920 does.
- [ ] **The prerequisites are not built, and the brief disagrees with itself about what they are.** `dependency-state.json` lists 919 → `PLANNED` and 920 → `PLANNED`. Both exist, but neither is accepted. `Depends on: 919, 920` (brief line 38) does not match the Plan-review response (line 34): "this brief keeps `Depends on: 908`, so it builds only on a wave base that already holds child-1's accepted result". The body also still says "child-1" throughout (Falsifiability: "On `main` + child-1"; "child-1's quarantine routine, owner list and §6 quarantine-record feed"). That name now covers two bundles. Main has no quarantine code at all: `quarantine` appears only in `flow.py` and `signoff.py`, never in `gates.py`, `assemble.py` or `state.py`. So every citation of the form "child-1's … `path:line` on the wave base" cannot be checked until #919 and #920 land. The red→green also depends on a base that holds both of them. Fix line 34, and replace "child-1" with #919 or #920 in each place.
- [ ] **"`run_gates_dry` unchanged" conflicts with where the brief puts the hold.** Scope puts the hold and restore "Inside `run_gates` / `_run_checks` (`gates.py:342`)". The restore has to run before each row and before attempt 2 (`gates.py:598`). That code is inside `_run_checks`/`_run_one`, which `run_gates_dry` also calls (`gates.py:276-277`, with `confirm=True`, `bundle=d`). Case 30 says `run_gates_dry` / `pdca revalidate` stay "unchanged", and `gates.py:270-273` documents that the dry path "never mutates" a frozen bundle. If the restore lives in `_run_checks`, revalidate starts restoring and quarantining files in a COMPLETE bundle. If it is gated on `log_dir`/`write_to`, revalidate keeps measuring over forged inputs. The brief should say which, and how the hold is turned on only from `run_gates`, for example with a parameter.
- [ ] **Two fixes under one slug.** The slug and Invariant are about *output* provenance: evidence is written only from the driver's capture, after the loops. The per-row and per-attempt *input* restore (Cases 23–24; "so every row measures the pre-run input") is a separate defect: cross-row input tampering inside the gate run. It needs its own mechanism (restore between rows, inside `_run_one` before `:598`) and its own red tests. With chmod fail-closed, standalone CLI parity, host_ci ordering, docs 05 and the driver comment on top, this is 16 cases at "high" difficulty. Consider splitting off the input-integrity part, or say explicitly why it cannot ship separately.
- [ ] **The fail-closed "must not read past BUILT" may hide a `state.py` change.** On main, CHECKED is derived from files present (`state.py:348` ff.; `check-gates.json` is in `DOWNSTREAM_OF_BRIEF` at `state.py:121-127`). Case 27 covers a planted `check-gates.json` that "still cannot be moved". There, `state.state(d)` would read CHECKED unless some marker overrides it. The brief points to #919's "hold marker" (Ordering note) but does not say this child relies on `state.py` from #919 and makes no `state.py` change of its own. If #919's marker does not cover the gate-time case, Do will need to edit `state.py`, and Scope does not list that file. Say so either way.
- [ ] **The quarantine success criterion is ambiguous.** The criterion says planted files are moved "with one stderr line and one §6 item", but the cell plants several files at once (`check-gates.json`, two logs, `SUMMARY.md`, and rewrites `patch.diff`). Is it one line and one item per file, or one per run? A reviewer cannot tell pass from fail without knowing which. Also, `gate-logs/*` and `check-gates.json` are gate-owned, so those plants are overwritten rather than quarantined. The criterion should say which plants produce a §6 item.
- [ ] **Minor scope addition.** "Supersedes `driver.py:116-117`" means editing a comment in `driver.py`. Scope does not list that file, which is otherwise untouched. It is small, but it is extra review surface. Either list it or drop it.
- [ ] size backstop — this slice is behaving oversized: patch is 143 KB (threshold 125 KB); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- [ ] C3 Change — Decide whether to re-enter Plan for the evidence retention contract — the supplied base has no `EVIDENCE_HOLD` reader, and this patch deletes recoverable plants and reports them through the current gate record, so it leaves neither the specified quarantine copy nor the persistent hold after irrecoverable damage (`brief.md:6`, `template/src/pdca_harness/do_safety.py:336`, `template/src/pdca_harness/assemble.py:435`, `template/src/pdca_harness/state.py:517`).
- [ ] T5 Judgment — Confirm merged and closed or rejected work for the remaining affected paths — the brief records a history command keyed to `gates.py` and disposition of #599, while the supplied single-commit history cannot corroborate those results or cover `assemble.py`, `cli.py`, the tests, and the shipped docs (`brief.md:35`, `template/src/pdca_harness/assemble.py:435`, `template/src/pdca_harness/cli.py:1251`).
- [ ] **A change the hold cannot put back is laundered by the next Check; nothing lasting records it.**
- [ ] **The settled round can still forge the C4 log that the driver's record cites.**

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): Brief premise is stale: #919's EVIDENCE_HOLD / quarantine routine / quarantine record don't exist on the base, and #919's split (child-1) drops the quarantine design. Do substituted delete-plants + bundle-move-aside + new assemble.py §6 code instead of stopping. Slice is oversized (143 KB, 3 rounds). Re-plan: re-anchor dependencies to #919's children and #920 (PR #1051); decide explicitly whether a durable hold needs a state.py change (currently out of scope); cover run_settled (#1040); split output-provenance (write evidence only after the loops) from input-integrity (per-row/per-attempt restore).
- By / date: Eduard Ralph / 2026-12-17

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

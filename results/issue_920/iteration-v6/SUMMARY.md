# Result — issue 920 / do-exit-restores-pre-existing-bundle-inputs

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A Do builder can rewrite or delete a file that was in its own bundle before Do and that Do does not own. #976 refuses that one Do but leaves the rewrite in place, and the next Do builds on it unflagged. In an unattended `pdca flow`, the next round is that next Do. Effects on main @ 0304352:
  - Appending a `plan-advisory-*.md` finding's text to `plan-advisory-cleared.json` hides that finding from §6 and from the C6 accept-guard at every later Check. The file is named at `assemble.py:483` and read at `:505`.
  - Rewriting `brief.md` changes what every later beat works from: the success criterion, the scope, and the `Disposition hint` that `driver._close_class` reads (`driver.py:222`; first-attempt guard `:247`).
  - Deleting or adding a file in an `iteration-v*/` archive breaks the record of earlier attempts. Removing a whole archive changes the iteration number (`driver.py:363`) and the first-attempt guard (`:247`).
  - Resetting `auto-iterate.json` (`autoiterate.py:73`) restores the round budget. Emptying `deferred-findings.json` (`:82`) drops held human findings.
  - Forging `loop-telemetry.json`'s last `family` changes `leaves._resolved_builder_family` (`leaves.py:6329`).
  - Rewriting `notes.json` or `sources/` makes a later re-plan brief from forged context. `ensure_notes` (`leaves.py:1485`) and `sources.seed` (`sources.py:46`) fill them only when they are absent.
  - **Retry:** inside one Do, a retry is told to read `brief.md` from disk (`_build_prompt`, `leaves.py:4250`, via `prompt_for`, `:4171`). So attempt 2 builds from attempt 1's rewrite before the final refusal.
- Success criterion: Checked on the offline fixture of #976's `test_evidence_provenance.py`: a temp instance, `driver.advance` from PLANNED, every Do in command mode. The base is `origin/main` @ `0304352`, which contains #1029, or the run's fold of main if the flow makes one. Single-attempt cells may fake `leaves._invoke_leaf_resilient` (`_Fake`). **Every retry cell, in (b) and in the retry Cases, MUST run the REAL retry wrapper and fake only the spawn, `leaves._invoke`.** Mirror `test_a_snapshot_deleted_by_attempt_one_is_not_recreated_by_attempt_two` (`test_evidence_provenance.py:749-764`, `_run(spawn, patch="_invoke", …)`). There, attempt 1 tampers and then raises a transient `leaves.LeafError(1, ["builder"], output="", produced=False)`, so the wrapper retries. A retry cell that fakes the wrapper never runs `prompt_for` the way the wrapper does, so it passes vacuously.
  - (a) **Put back after the builder stops.** The pre-launch listing audits a set of entries: the same ones #976 fingerprints at `leaves.py:4164`, after `_record_loop_attempt` and the rubric snapshot. Every one of them that changed or went while the builder ran is put back to its bytes at launch. This holds whether the builder exited 0, failed, raised, or was stopped by `KeyboardInterrupt`.
    - **Top-level files.** These include `brief.md`, `notes.json`, `plan-advisory-*`, `plan-advisory-cleared.json`, `split-lineage.json`, `loop-telemetry.json`, `auto-iterate.json`, `deferred-findings.json`, `sizing.json` and `stack-base*`. They also include the survivors an iterate keeps, for example `tracker-comment.md` and `publish.json`.
    - **Whole audited directories** (`sources/`, `iteration-v*/`). A directory is put back with its full tree: every file is restored, and a file added under it is removed. It is a real directory again even if the builder replaced it with a link or a file. Its children are restored, not just an empty directory.
    - **A directory is held whole or not at all.** If anything under it cannot be held at launch, the whole directory is held by fingerprint only and is never put back, not even in part. That covers a file over 1 MiB, a file past the 64 MiB total, and a link, FIFO or other non-regular entry. See (c).
    - **Modes are kept.** A put-back file or directory keeps its launch mode, for example `notes.json` at `0o600`.
    - **`rubric-snapshot.md` is excluded.** It keeps #976's take-out-and-regenerate.
    - **Do still refuses, as #976 does.** Nothing is copied in, the bundle stays PLANNED, one `json.dumps`-escaped stderr line is printed, and the builder's own error is re-raised if it raised. That line names each entry as put back, and no longer says "not put back" for an entry that was.
    - **A plain re-run then builds to BUILT,** with every put-back file reading its pre-Do bytes.
    - **A clean builder:** nothing put back, no line, BUILT as on the base. "Clean" means NO attempt of this Do changed an audited entry. It does not mean only that the last attempt was clean.
  - (b) **Before each retry.** Before attempt N ≥ 2's prompt is built (`prompt_for`, `leaves.py:4171`), the same compare-and-put-back runs, so attempt N reads the launch-time `brief.md` and every other audited entry. An audited entry an earlier attempt *planted* (absent at launch, e.g. a `plan-advisory-cleared.json` or a new `plan-advisory-*.md`) is also taken out before attempt N, except the rubric snapshot, which keeps #976's rule. The retry therefore reads the bundle as it was at launch.
    - **What an earlier attempt changed or planted is carried to the end of Do.** Do refuses even if attempt N exits 0 and leaves everything as it found it: nothing is copied in, the bundle stays PLANNED, `DoRefused` is raised, and one line names each entry as put back, taken out, or not put back.
    - This matches the base's precedent, `test_evidence_provenance.py:749-764`: it refuses when attempt 1 deleted the snapshot and attempt 2 was clean. The end-of-Do audit compares against the same launch listing, so after a put-back it finds nothing; it cannot produce this refusal on its own.
    - **If anything cannot be put back at that point, attempt N is NOT spawned.** The spawn call count stays N−1, and Do refuses as above, naming that entry as not put back.
    - **This refusal is the driver's, not the builder's.** In the real wrapper (`_invoke_leaf_resilient`, `leaves.py:837`), `prompt(attempt)` runs inside the `try` at `:900-901`. The wrapper's `except Exception` at `:919` would record any `Exception` from it, `DoRefused` included, as a settled leaf failure. `_do_build_command` would then print a second line from `_clean_after_builder` (`:4239`, or `:4212` on the raise path) and re-raise the wrapper's error. Required observable outcome:
      - the caller gets `DoRefused`, not a `LeafError`;
      - `state.leaf_ran_and_failed(d / "build.error.log")` is False: attempt 1's flushed record stays unsettled, or there is none;
      - exactly ONE line names the entry, with no second line from `_clean_after_builder`;
      - the output directory is handled as on the other refusal paths (`_drop_output_dir(cfg, out, only_if_empty=True)`).
    - How the refusal gets past `:919` is Do's choice, and build-notes must state it. For example, `prompt_for` may record the failure and stop the wrapper without raising an `Exception` through it, and `_do_build_command` then turns that into the single refusal. Do may NOT change the wrapper's retry or settlement rule for its other callers.
  - (c) **Limits, fail-closed.** Some entries are held by fingerprint only and are never put back: a file over 1 MiB, anything past a 64 MiB total for the bundle, and an entry that is not a regular file or real directory at launch (a link, a FIFO).
    - **The 64 MiB total is counted in a fixed order, so the same bundle gives the same result on every host.** It never depends on `os.listdir` order. The order is:
      1. `brief.md`;
      2. the other top-level regular files, sorted by name;
      3. each audited directory, sorted by name, with its files in sorted relative-path order.
    - The first entry that would take the running total past 64 MiB is fingerprint-only, and so is every entry after it in that order. Over-1-MiB files never count toward the total.
    - So `brief.md` is always held unless it is over 1 MiB itself, and the other top-level inputs are held before any archive tree. A "past the 64 MiB total" cell can name exactly which entry is not put back.
    - **Directories.** After the order above has decided which files are fingerprint-only, any audited directory with even one fingerprint-only descendant becomes fingerprint-only as a whole. So does a directory holding a link, a FIFO or another non-regular entry at launch. It is never partly rebuilt: a partial tree would leave missing children the builder's version had, which the failed put-back rule below forbids.
    - If a fingerprint-only entry changed, it is named as changed and not put back, and Do refuses, as on the base. For a directory, the builder's version stays in place exactly as the builder left it, a symlink swap included.
    - **Unreadable at launch.** A pre-existing audited regular file that the driver cannot read before launch makes Do refuse before the builder starts: fake call count 0, bundle PLANNED, the path named.
    - **Failed put-back.** A put-back that fails (an `OSError`, a read-only bundle) names that entry as not put back, never as put back, and Do refuses. A put-back never leaves an entry *missing* that the builder left present: an interrupt between moving the current entry aside and moving the held copy in leaves the builder's version in place, named.
    - **Unlistable bundle.** If the bundle cannot be listed after the builder stops (or before a retry), the driver still puts back, by name, every entry it held. It refuses, and names any entry it could not recover. It never reports a bundle it could not list as clean.
    - **Memory only.** The launch-time bytes live only in driver memory. Nothing the builder can write is used to judge it.
    - **Windows.** Put-back works on supported Windows Python 3.11–3.12, where `os.fchmod` is absent: modes are kept by another route. Held bytes are read and hashed in binary mode, so a CRLF or Ctrl-Z byte reads back exactly.
  - (d) **What must not regress.** These pass unmodified: `test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py`, `test_builder_sandbox.py`, `test_builder_retry.py` and `test_build_error_log.py`, all as they are on `origin/main` @ 0304352.
    - #976's `test_evidence_provenance.py` passes with exactly one cell changed: `test_a_survivor_changed_during_do_is_named_and_do_raises` (`:703`) now asserts that `tracker-comment.md` is put back and named once. The rubric-snapshot cells stay as they are.
    - Stub-mode Do and close-disposition (`_do_close`) are unchanged. So are #1029's git-metadata put-back (`_git_redirects`) and its line.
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
- T3 runtime: render/update-compat + offline driver suites: fail — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review of #920, which restores the bundle being built to its launch-time inputs after Do and before a retry reads them.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether to record #920 as #1030’s prerequisite so the overlapping #1030–#1032 chain runs in the intended order, and clear the closed/rejected prior-art check by affected path before relying on the novelty decision. The brief records that part of the search by keyword (`brief.md:116`, `brief.md:207`, `brief.md:213`). |
| C2 Reproduction (red pre-fix) | PASS | With the production fix stashed, the tests reproduced a forged clearance left on disk, a retry reading the rewritten brief, and a directory left as a symlink (`template/tests/test_do_input_hold.py:387`, `template/tests/test_do_input_hold.py:486`, `template/tests/test_do_input_hold.py:620`). |
| C3 Change | PASS | The patch stays within command-mode Do’s own bundle and its documented scope. Sibling bundles and builder confinement remain separate work (`template/src/pdca_harness/leaves.py:4562`, `docs/04-do.md:592`). |
| C4 Verification (red→green) | PASS | The same two suites reported 47 failures including subtests and one provenance failure before the fix, then passed all 82 tests after it was restored. Both independent legs and both frozen legs had zero skips (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:691`, `gate-logs/C4-verify.log:710`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the final refusal survive a retry that removes an earlier attempt’s driver-owned `close-disposition` marker. The real retry wrapper removed the marker before the second spawn, then copied in the clean retry’s outputs and advanced to BUILT (`template/src/pdca_harness/state.py:247`, `template/src/pdca_harness/leaves.py:3110`, `template/src/pdca_harness/leaves.py:3463`). |
| T1 Structure | PASS | The deterministic driver owns the launch snapshot and the decision to stop a retry, so refusal does not depend on the builder reporting its own writes (`template/src/pdca_harness/leaves.py:4562`, `template/src/pdca_harness/leaves.py:4572`). |
| T2 Shape | PASS | Docs lint, the 72-page render and internal-link audit, and six docs-check tests passed locally. Both frozen docs checks also passed (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Confirm native Windows 3.11–3.12 restoration before treating the platform criterion as verified. Linux exercised exact bytes and the missing-`fchmod` fallback. Full-suite reds were in publisher PATH comparison on the frozen host and the installed bubblewrap trust check locally (`template/tests/test_do_input_hold.py:529`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The gate deferred by design and audits them at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve the path to the builder’s directory on a failed restore. When both installation and rollback raised an I/O error, `sources/` disappeared and the refusal omitted the temporary name holding the intact tree, leaving the operator without a path to recover it (`template/src/pdca_harness/leaves.py:2924`, `template/src/pdca_harness/leaves.py:2930`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether restoring holdable inputs and warning once about unrestored inputs is sufficient for unattended `pdca flow`, where the next Do can build from a modified entry the driver could only fingerprint (`docs/04-do.md:568`, `docs/04-do.md:635`). |

**Prior art and target.** The supplied target contained the complete applied diff and one synthetic base commit naming `0304352`. A path-scoped Git history query returned only that commit, and the upstream base and prior-art commit objects were absent. The brief records a merged-history search scoped to the existing affected paths and closed-PR searches by issue number and keywords. The closed/rejected search by file path remains unconfirmed. The production-test scan independently verified imports from `pdca_harness` and that the retry cases patch the spawn while running the production retry wrapper. (`brief.md:207`, `template/tests/test_do_input_hold.py:40`, `template/tests/test_do_input_hold.py:245`, `template/tests/test_do_input_hold.py:623`, `gate-logs/C5-prod-path.log:10`)

**Runtime evidence.** The frozen rendered slice and offline suite both failed on the same publisher PATH comparison. The publisher admission suite passed all 62 tests locally on both the base and patched tree. The local Copier-rendered slice and 3,401-test offline suite each had one failure because the installed bubblewrap copy and its directory failed the existing ownership and permission trust check. The same test failed with the production fix stashed. The local checkout had no release tags, so the update-compat class skipped locally and all five update cases passed in the frozen log. (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/src/pdca_harness/leaves.py:649`, `template/tests/test_leaf_sandbox_install.py:1293`)

**Windows reproduction.** On a Windows checkout of the patch with Git installed, run the following from `template/` in PowerShell. Repeat with `py -3.12`. Expect the Do fixture to refuse and restore the file and tree with their launch modes. The second command should exit zero with the CRLF and Ctrl-Z bytes preserved by the production hold and restore functions. (`template/tests/test_do_input_hold.py:529`, `template/src/pdca_harness/leaves.py:3025`)

```powershell
$env:PYTHONPATH = "src"
py -3.11 -m unittest discover -s tests -p test_do_input_hold.py -k no_os_fchmod -v
@'
from pathlib import Path
from tempfile import TemporaryDirectory
from pdca_harness import leaves

with TemporaryDirectory() as tmp:
    path = Path(tmp) / "notes.json"
    original = b"a\r\nb\x1ac\r\n"
    path.write_bytes(original)
    held = leaves._read_held(path)
    path.write_bytes(b"changed")
    assert leaves._put_back_file(path, held)
    assert path.read_bytes() == original
'@ | py -3.11 -
```

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #920 (do-exit-restores-pre-existing-bundle-inputs)

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This review is advisory and does not gate.

**Verdict: no blocking correctness defect found.** I checked the paths below against the target source at `$PDCA_TARGET` and found them sound:

- **Getting past the retry wrapper.** `_RetryHalt` is a `BaseException`. It is raised from `prompt_for` (`template/src/pdca_harness/leaves.py:4571-4572`). The wrapper `_invoke_leaf_resilient` (`leaves.py:837`) has only `except Exception`, and no `finally` or `BaseException` handler, so attempt 1's record stays unsettled. `except _RetryHalt` comes before `except OSError` and `except BaseException` in `_do_build_command`, so the one line is printed once.
- **An entry is never left missing.** `_swap_in` (`leaves.py:2916`) moves the old entry aside only when a directory is involved, and moves it back on any `BaseException`. If an interrupt lands right after the rename that put the entry back, the entry is named as not put back. That errs on the safe side, and docs 04 says so.
- **The "gone" check.** It now uses `_mine` instead of `owned` (`_audit_bundle`, `leaves.py:2840`). This gives the same result for names that really are Do-owned, and closes the case where a brief lists `./brief.md` as its test file. `before` holds only audited entries and `_mine` entries, so nothing else changes.
- **Reading a bundle that cannot be listed.** `_audit_known` / `_audit_or_known` still find `patch.diff` (through `owned`) and the close marker, as the fallback they replace did. They never raise an `Exception`.
- **The 64 MiB order.** It is deterministic (`leaves.py:3157-3185`): `brief.md`, then files by name, then directories, each with its files in sorted relative-path order. A directory is held whole or not at all.
- **Tests.** The retry cells use the real wrapper (`patch="_invoke"`). Failure and unreadable conditions come from path-scoped `os.replace` / `os.open` wrappers that root cannot bypass, and they patch no symbol the base lacks. The C4 log shows a real red: 47 failures pre-fix across the new module, plus the one changed #976 cell.

## Findings

- (P3, efficiency, no action needed) `template/src/pdca_harness/leaves.py:4553`: before launch the bundle is now read in full three times. First there is an extra `_bundle_listing` just for `_refuse_unreadable`. Then the real listing at `:4562` hashes everything again, and `_take_hold` (`:4565`) reads the held files a third time and calls `_refuse_unreadable` again on `before` (`:3157`). The early call is there so Do refuses before the driver writes `loop-telemetry.json` and the rubric snapshot, which is a fair reason. For bundles with large `iteration-v*/` archives this costs one extra hashing pass per Do. Not worth changing unless Do launch latency matters.
- (P3, behaviour note, no action needed) `template/src/pdca_harness/leaves.py:3171`: files of a directory that ends up not held still count toward the 64 MiB total (because it has an over-1 MiB file or a link/FIFO). That can push later entries out of the hold sooner than strictly needed. It errs toward fail-closed and matches the brief, which exempts only over-1 MiB files. The cell `test_the_files_of_a_directory_not_held_whole_still_count_toward_the_total` pins it on purpose. Recorded so a reader does not mistake it for an off-by-one.
- (Gate note, not a finding against this diff) `gate-logs/T3-suite.log` failures: `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails on a `PATH` difference, and `test_render_and_run.test_render_then_slice` carries that same failure up from the rendered tree. Neither touches the Do put-back path or any file this patch changes. All the Do-related suites pass in the same run: `test_evidence_provenance`, `test_builder_retry`, `test_build_error_log` and others.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether to record #920 as #1030’s prerequisite so the overlapping #1030–#1032 chain runs in the intended order, and clear the closed/rejected prior-art check by affected path before relying on the novelty decision. The brief records that part of the search by keyword (`brief.md:116`, `brief.md:207`, `brief.md:213`).
- [ ] C5 Causal adequacy — Make the final refusal survive a retry that removes an earlier attempt’s driver-owned `close-disposition` marker. The real retry wrapper removed the marker before the second spawn, then copied in the clean retry’s outputs and advanced to BUILT (`template/src/pdca_harness/state.py:247`, `template/src/pdca_harness/leaves.py:3110`, `template/src/pdca_harness/leaves.py:3463`).
- [ ] T3 Runtime — Confirm native Windows 3.11–3.12 restoration before treating the platform criterion as verified. Linux exercised exact bytes and the missing-`fchmod` fallback. Full-suite reds were in publisher PATH comparison on the frozen host and the installed bubblewrap trust check locally (`template/tests/test_do_input_hold.py:529`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [ ] T5 Judgment — Preserve the path to the builder’s directory on a failed restore. When both installation and rollback raised an I/O error, `sources/` disappeared and the refusal omitted the temporary name holding the intact tree, leaving the operator without a path to recover it (`template/src/pdca_harness/leaves.py:2924`, `template/src/pdca_harness/leaves.py:2930`).
- [ ] Validation — fitness-to-purpose — Decide whether restoring holdable inputs and warning once about unrestored inputs is sufficient for unattended `pdca flow`, where the next Do can build from a modified entry the driver could only fingerprint (`docs/04-do.md:568`, `docs/04-do.md:635`).
- [ ] **The brief does not enforce the order it states.** Ruling 4 (brief l.28-29) says "#920 is scheduled **before** #1030–#1032". The Ordering note (l.109) admits "`Conflicts with` alone only keeps them in different waves" and enforces the order only for #1030, through "`Depends on: 920`, set in its own bundle, not here". Nothing makes #1031 (codex) or #1032 (gemini) wait for #920. Both rewrite the same `_do_build_command` launch block (`leaves.py:4067-4247`) and the same docs block (`docs/04-do.md:565-598`). Either could land first, and this brief's anchors would then be stale. The #1030 guard is also only asserted: there is no `dependency-state.json` in this run to show it exists. Either the brief should say that the #1031/#1032 order is not enforced, or the same `Depends on: 920` should be recorded on #1031 and #1032 and confirmed before sign-off.
- [ ] **Two required legs cannot go red or green when the tests run as root.** Falsifiability l.97 ("An unreadable pre-existing audited file does not stop the launch") and Case l.165 ("mode 000 → Do refuses before launch, call count 0") rely on file permissions. Root can read a mode-000 file, so neither leg holds under root. The same goes for a failed put-back induced through a read-only bundle (l.85, l.166). The existing #976 cells skip in exactly this situation (`test_evidence_provenance.py:436`, `:636`: `if os.geteuid() == 0: self.skipTest(...)`). The brief should require the same skip, and say how the gate should treat a skipped leg. Otherwise a root CI or gate host gets a green leg that fails on the fix, or a skipped required leg counted as evidence. For the failed-put-back cells, the brief's own advice to wrap `os.replace`/`os.rename` (l.100) avoids the problem.
- [ ] **The case where a directory can only partly be put back is not specified.** (a) promises that a directory comes back "with its full tree … a real directory again even if the builder replaced it with a link … Its children are restored" (l.60). But (c) counts limits per file inside audited directories ("each audited directory … with its files in sorted relative-path order", l.80). It also makes "an entry that is not a regular file or real directory at launch (a link, a FIFO)" fingerprint-only (l.76). So if `sources/` holds an over-1 MiB file, a file past the 64 MiB total, or a link at launch, and the builder swaps the whole `sources/` for a symlink (Case l.145), the "full tree" cannot be rebuilt. The brief does not say whether Do then:
- [ ] **The suggested starting patch contradicts "Do reads ONLY this file" and cannot be verified.** Line 3 says "Do reads ONLY this file". Citations l.179-180 point Do at `results/issue_920/.scratch/patch-on-1029-fold.diff`. That file is built on `71eeff3 + #1029`, the fold whose `stack-base` ruling 6 removed as stale. The brief says it "applies cleanly to `origin/main` @ 0304352", and nothing in Plan's inputs supports that. `.scratch` also has no entry in `state.EVIDENCE_OWNERS`, so `_audited` (`leaves.py:2756-2760`) never lists it, and it is not one of the entries this slice protects. The brief should say that the diff is optional, that its absence or a failed apply is not a blocker, and that only the re-proved legs count as evidence. It already partly says this ("re-proving every leg on main"), but it does not say what happens if the file is missing or does not apply at Do time.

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the final refusal survive a retry that removes an earlier attempt’s driver-owned `close-disposition` marker. The real retry wrapper removed the marker before the second spawn, then copied in the clean retry’s outputs and advanced to BUILT (`template/src/pdca_harness/state.py:247`, `template/src/pdca_harness/leaves.py:3110`, `template/src/pdca_harness/leaves.py:3463`).; T3 Runtime — Confirm native Windows 3.11–3.12 restoration before treating the platform criterion as verified. Linux exercised exact bytes and the missing-`fchmod` fallback. Full-suite reds were in publisher PATH comparison on the frozen host and the installed bubblewrap trust check locally (`template/tests/test_do_input_hold.py:529`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`).; T5 Judgment — Preserve the path to the builder’s directory on a failed restore. When both installation and rollback raised an I/O error, `sources/` disappeared and the refusal omitted the temporary name holding the intact tree, leaving the operator without a path to recover it (`template/src/pdca_harness/leaves.py:2924`, `template/src/pdca_harness/leaves.py:2930`).. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

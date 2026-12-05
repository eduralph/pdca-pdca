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

Issue #920 asks Do to restore pre-existing inputs in its own bundle after a builder stops and before any retry reads them.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the ownership boundary, refusal behavior, and red cases. I checked merged history at `0304352` by all four affected paths and checked the file lists of all 11 closed unmerged PRs. #976 detects bundle edits, #1029 restores Git metadata, and the closed changes touching these paths address other code paths (`brief.md:57`, `brief.md:110`, `brief.md:207`). |
| C2 Reproduction (red pre-fix) | PASS | With the shipped tests and the base production module, 39 assertions failed across 83 tests with zero skips. They reproduced both the persisted advisory clearing and the real retry reading the rewritten brief (`template/tests/test_do_input_hold.py:428`, `template/tests/test_do_input_hold.py:740`, `gate-logs/C4-verify.log:115`, `gate-logs/C4-verify.log:436`). |
| C3 Change | PASS | The patch matches the supplied target and stays within the command-mode Do path, its walkthrough, the new test module, and the one approved update to #976’s tests (`template/src/pdca_harness/leaves.py:4475`, `docs/04-do.md:546`, `template/tests/test_evidence_provenance.py:703`). |
| C4 Verification (red→green) | PASS | The same tests passed against patched production. The independent run passed both changed modules and the six named regressions, 200 tests with zero skips. The frozen gate also ran all 83 changed-module tests on each leg with zero skips (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:521`, `gate-logs/C4-verify.log:540`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the audit honor Plan ownership even when a test path names the same file, and cover permission-only changes. Command-mode Do reached BUILT after deletion of `brief.md` when `Test file` named `./brief.md`, and separately after `notes.json` changed from `0600` to `0644` with identical bytes. Add regression cases for both so later beats receive the launch inputs with their original permissions (`template/src/pdca_harness/state.py:231`, `template/src/pdca_harness/leaves.py:2763`, `template/src/pdca_harness/leaves.py:2817`, `template/src/pdca_harness/leaves.py:3174`, `template/tests/test_do_input_hold.py:484`). |
| T1 Structure | PASS | The new tests are discoverable in the shipped driver suite, import the production package, and ran through the normal rendered and offline suite entry points (`template/tests/test_do_input_hold.py:39`, `tests/test_render_and_run.py:78`, `gate-logs/C5-prod-path.log:10`). |
| T2 Shape | PASS | Docs lint, the 72-page render and internal-link audit, the docs checker tests, and both base checkers passed independently. The frozen docs and host-parity logs agree on lint and rendering (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to accept the broader runtime evidence with host failures outstanding. Frozen rendered and offline runs failed only the publisher `PATH` comparison and reported 10 and 2 skips respectively. The patched rendered and offline runs reproduced the bubblewrap trust failure with 10 and 2 skips. The same bubblewrap case also failed on the base. Release-update passed in the frozen log and skipped locally for missing tags. The Linux test of the Windows fallback passed under the brief’s accepted simulation, with native Windows unverified by design (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3496`, `template/tests/test_leaf_sandbox_install.py:1299`, `template/tests/test_do_input_hold.py:586`, `brief.md:254`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit to its required publish-time rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve the recovery path through retry cleanup. With the real retry wrapper and injected I/O errors during both installation and rollback, attempt 2 stayed unspawned and `sources/` was missing at its original path. The edited tree was intact under `.pdca-removing-*`, but the refusal omitted that path, leaving the operator without the reported means to recover it. Exercise this combination alongside the existing single-attempt case (`template/src/pdca_harness/leaves.py:3098`, `template/src/pdca_harness/leaves.py:3557`, `template/src/pdca_harness/leaves.py:4629`, `template/tests/test_do_input_hold.py:685`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the documented size limits and own-bundle boundary are acceptable for unattended `pdca flow`. An input beyond the hold limit can survive the refusal with changed contents and be consumed by the next round (`docs/04-do.md:570`, `docs/04-do.md:598`, `docs/04-do.md:637`). |

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_920 (correctness + reuse/simplification)

Scope: `patch.diff` only (`leaves.py`, `docs/04-do.md`, new `test_do_input_hold.py`, one
`test_evidence_provenance.py` cell). Line numbers are from the patched tree at `$PDCA_TARGET`.

**Verdict: I found no correctness defect that needs a NEEDS-HUMAN item.** The paths I checked hold up:

- **`_RetryHalt` as a `BaseException`.** It gets past the wrapper's `except Exception`
  (`leaves.py:919`), so attempt 1's flushed record stays unsettled. Only the
  `except _RetryHalt` arm prints a line, and it drops the output directory with
  `only_if_empty=True`. The wrapper's retry and settlement rules are unchanged for its other
  callers.
- **`_swap_in` (`leaves.py:2914`).** It never leaves the path missing: an interrupt between
  the aside rename and the `os.replace` moves the builder's version back, or names the aside.
- **Put-back verification.** `settle` (`leaves.py:3076`) counts an entry as put back only
  after `_fingerprint` matches the launch listing again, so a race between taking `before` and
  taking the hold fails closed.
- **Unlistable bundle.** `_audit_known` (`leaves.py:2823`) still finds a planted
  `close-disposition` and Do-owned files written straight into the bundle by name. That
  matches what the base fallback scrubbed (`patch.diff` and the close marker).
- **Gate logs.**
  - The C4 green legs ran 35 and 48 tests with no skips.
  - Both T3 reds are the same `test_leaf_workspace_admission.PublisherLeafEnvironment`
    PATH comparison. This diff does not touch that code; the red also appeared in the
    iteration-6 carry-forward.
  - `test_render_then_slice` is red because of that same driver-suite failure in the rendered
    instance.

Minor advisory items (P3; none blocks):

- **Efficiency: every audited byte is read three times at launch.**
  `leaves.py:4571` builds a full `_bundle_listing`, which SHA-256s every audited entry,
  including every `iteration-v*` archive, with no size cap. It does this only to run
  `_unreadable`. Then `leaves.py:4577` builds the same listing again. Then `_take_hold`
  (`leaves.py:3155`/`:3182`) walks and reads the held bytes a third time.
  - **Why it happens:** the only write between the first two listings is
    `_record_loop_attempt` (`loop-telemetry.json`).
  - **Simpler option:** keep the first listing as `before` and re-fingerprint only
    `loop-telemetry.json` after the record. That drops one full hash of the bundle per Do.
  - **Cost:** only on bundles with large archives. Behaviour is the same either way.
- **The 64 MiB count includes files that are never held** (`leaves.py:3182-3193`).
  - **What happens:** a directory with a link or FIFO in it (`_entry_nodes` returns
    `whole=False`) still adds its regular files to `total`. So does a directory that has one
    over-1 MiB descendant: its other files are added. The directory itself is then not held.
  - **Effect:** this uses up budget for later entries, such as a later `sources/`. That is
    conservative and deterministic (it fails closed, and the order is fixed). The brief rules
    out counting only over-1 MiB *files*; it says nothing about the siblings of an unheld
    directory.
  - **If the stricter reading is wanted:** count a directory's sizes only once it is known
    to be held whole.
- **A held read-only directory can leave a stray `.pdca-put-back-*` tree behind**
  (`leaves.py:2997` and `leaves.py:3002`).
  - **Why:** `_put_back_tree` gives each held directory its launch mode before `_swap_in`.
    If a held tree has a `0o555` sub-directory and the swap then fails, `_delete_aside(tmp)`
    cannot `rmtree` it as a non-root user. The tree stays in the bundle, and a stderr line
    names it. Deleting the builder's aside after a successful swap hits the same limit.
  - **Impact:** the name is unowned, so it is not audited and is not state, and it is named.
    This is clutter, not a correctness issue. Giving the modes back only after a successful
    swap would avoid it, but then a mode is changed through a path the builder could have
    swapped. The current order is the safer of the two.

No reuse finding: `_delete_aside` now serves both `_scrub_planted` and the put-back
(`leaves.py:2867`). The writer is named `_put_back_file`, as the brief asks, so it does not
shadow #1029's `_put_back`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make the audit honor Plan ownership even when a test path names the same file, and cover permission-only changes. Command-mode Do reached BUILT after deletion of `brief.md` when `Test file` named `./brief.md`, and separately after `notes.json` changed from `0600` to `0644` with identical bytes. Add regression cases for both so later beats receive the launch inputs with their original permissions (`template/src/pdca_harness/state.py:231`, `template/src/pdca_harness/leaves.py:2763`, `template/src/pdca_harness/leaves.py:2817`, `template/src/pdca_harness/leaves.py:3174`, `template/tests/test_do_input_hold.py:484`).
- [x] T3 Runtime — Decide whether to accept the broader runtime evidence with host failures outstanding. Frozen rendered and offline runs failed only the publisher `PATH` comparison and reported 10 and 2 skips respectively. The patched rendered and offline runs reproduced the bubblewrap trust failure with 10 and 2 skips. The same bubblewrap case also failed on the base. Release-update passed in the frozen log and skipped locally for missing tags. The Linux test of the Windows fallback passed under the brief’s accepted simulation, with native Windows unverified by design (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3496`, `template/tests/test_leaf_sandbox_install.py:1299`, `template/tests/test_do_input_hold.py:586`, `brief.md:254`).
- [ ] T5 Judgment — Preserve the recovery path through retry cleanup. With the real retry wrapper and injected I/O errors during both installation and rollback, attempt 2 stayed unspawned and `sources/` was missing at its original path. The edited tree was intact under `.pdca-removing-*`, but the refusal omitted that path, leaving the operator without the reported means to recover it. Exercise this combination alongside the existing single-attempt case (`template/src/pdca_harness/leaves.py:3098`, `template/src/pdca_harness/leaves.py:3557`, `template/src/pdca_harness/leaves.py:4629`, `template/tests/test_do_input_hold.py:685`).
- [x] Validation — fitness-to-purpose — Decide whether the documented size limits and own-bundle boundary are acceptable for unattended `pdca flow`. An input beyond the hold limit can survive the refusal with changed contents and be consumed by the next round (`docs/04-do.md:570`, `docs/04-do.md:598`, `docs/04-do.md:637`).
- [x] **The brief does not enforce the order it states.** Ruling 4 (brief l.28-29) says "#920 is scheduled **before** #1030–#1032". The Ordering note (l.109) admits "`Conflicts with` alone only keeps them in different waves" and enforces the order only for #1030, through "`Depends on: 920`, set in its own bundle, not here". Nothing makes #1031 (codex) or #1032 (gemini) wait for #920. Both rewrite the same `_do_build_command` launch block (`leaves.py:4067-4247`) and the same docs block (`docs/04-do.md:565-598`). Either could land first, and this brief's anchors would then be stale. The #1030 guard is also only asserted: there is no `dependency-state.json` in this run to show it exists. Either the brief should say that the #1031/#1032 order is not enforced, or the same `Depends on: 920` should be recorded on #1031 and #1032 and confirmed before sign-off.
- [x] **Two required legs cannot go red or green when the tests run as root.** Falsifiability l.97 ("An unreadable pre-existing audited file does not stop the launch") and Case l.165 ("mode 000 → Do refuses before launch, call count 0") rely on file permissions. Root can read a mode-000 file, so neither leg holds under root. The same goes for a failed put-back induced through a read-only bundle (l.85, l.166). The existing #976 cells skip in exactly this situation (`test_evidence_provenance.py:436`, `:636`: `if os.geteuid() == 0: self.skipTest(...)`). The brief should require the same skip, and say how the gate should treat a skipped leg. Otherwise a root CI or gate host gets a green leg that fails on the fix, or a skipped required leg counted as evidence. For the failed-put-back cells, the brief's own advice to wrap `os.replace`/`os.rename` (l.100) avoids the problem.
- [x] **The case where a directory can only partly be put back is not specified.** (a) promises that a directory comes back "with its full tree … a real directory again even if the builder replaced it with a link … Its children are restored" (l.60). But (c) counts limits per file inside audited directories ("each audited directory … with its files in sorted relative-path order", l.80). It also makes "an entry that is not a regular file or real directory at launch (a link, a FIFO)" fingerprint-only (l.76). So if `sources/` holds an over-1 MiB file, a file past the 64 MiB total, or a link at launch, and the builder swaps the whole `sources/` for a symlink (Case l.145), the "full tree" cannot be rebuilt. The brief does not say whether Do then:
- [x] **The suggested starting patch contradicts "Do reads ONLY this file" and cannot be verified.** Line 3 says "Do reads ONLY this file". Citations l.179-180 point Do at `results/issue_920/.scratch/patch-on-1029-fold.diff`. That file is built on `71eeff3 + #1029`, the fold whose `stack-base` ruling 6 removed as stale. The brief says it "applies cleanly to `origin/main` @ 0304352", and nothing in Plan's inputs supports that. `.scratch` also has no entry in `state.EVIDENCE_OWNERS`, so `_audited` (`leaves.py:2756-2760`) never lists it, and it is not one of the entries this slice protects. The brief should say that the diff is optional, that its absence or a failed apply is not a blocker, and that only the re-proved legs count as evidence. It already partly says this ("re-proving every leg on main"), but it does not say what happens if the file is missing or does not apply at Do time.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Decide whether to record #920 as #1030’s prerequisite so the overlapping #1030–#1032 chain runs in the intended order, and clear the closed/rejected prior-art check by affected path before relying on the novelty decision. The brief records that part of the search by keyword (`brief.md:116`, `brief.md:207`, `brief.md:213`).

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
- Iteration delta (if iterating): Human ruling (sign-off, 2026-12-05): rebuild for the two open implementation findings. Not rejected on the patch's merits — keep v9's design. Size backstop does not apply (production code ~48 KB, under the 150K bar): do NOT split. - C5: keep only Test-file paths that Do owns, after normalising them (`./brief.md`, `.//notes.json` must never exempt a Plan/driver/Check-owned file from the hold). Detect and restore a change to file permissions alone (e.g. `notes.json` 0600 → 0644 with identical bytes). Add a regression cell for each. - T5: on the retry path (real retry wrapper, I/O errors in both the restore and its rollback), the refusal must name the `.pdca-removing-*` path that still holds the intact `sources/` tree. Add that cell alongside the existing single-attempt one. - Settled, do not reopen: #1030–#1032 ordering, root skips, whole-or-nothing directories, the .scratch diff (unused), T3 (the publisher PATH test is a pre-existing failure, filed separately in §10), the size-limit fingerprint-only fitness boundary.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (issue_920 sign-off): `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`template/tests/test_leaf_workspace_admission.py:1462`) fails pre-existing on the claude/interactive subtest — `PATH` differs between the publisher's `git --version` probe and the leaf env; red in T3 of #917, #977, #1029, #920 — file as its own bug.

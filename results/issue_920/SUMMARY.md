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

Review #920, which restores pre-existing inputs in the builder’s own bundle at Do exit and before a retry.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm closed or rejected work by affected path — the brief records a merged-history path search and a keyword-only closed-PR search, and the disposable target contains only the synthetic base commit. An earlier rejected implementation could change the decision to proceed (`docs/05-check.md:1057`). |
| C2 Reproduction (red pre-fix) | PASS | With the production change stashed and both shipped test modules retained, 86 tests produced 49 assertion failures with zero skips. The failures include the persisted clearing, the real-wrapper retry reading changed inputs, and the directory swap (`template/tests/test_do_input_hold.py:434`, `template/tests/test_do_input_hold.py:867`, `template/tests/test_do_input_hold.py:599`). |
| C3 Change | PASS | The four changed paths match the own-bundle command-mode scope, including the documented rubric-snapshot exception and the one authorized change to an existing test (`docs/04-do.md:546`, `docs/04-do.md:556`, `template/tests/test_evidence_provenance.py:703`). |
| C4 Verification (red→green) | PASS | After popping the stash, all 203 focused and named regression tests passed with zero skips. The frozen C4 run also passed both changed modules, 38 and 48 tests, with zero skips (`gate-logs/C4-verify.log`, `template/tests/test_do_input_hold.py:898`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the full launch mode for a restorable file — after a mode-only change from `04600`, the fixture’s `notes.json` kept `0600` even though its bytes matched. Flushing the buffered write before setting the mode restored `04600`. The tree writer has the same ordering (`template/src/pdca_harness/leaves.py:2975`, `template/src/pdca_harness/leaves.py:3007`). |
| T1 Structure | PASS | The production change lives on the shipped Do path and the regression module is collected by ordinary driver-suite and rendered-instance discovery. Its real retry cases reach the production wrapper (`template/src/pdca_harness/leaves.py:4613`, `template/tests/test_do_input_hold.py:802`, `tests/test_render_and_run.py:78`). |
| T2 Shape | PASS | Independent docs lint and the internal-link audit passed for the 72-page site, matching both frozen docs runs (`gate-logs/T2-docs.log`, `gate-logs/host-ci-docs.log`, `.github/workflows/docs-check.yml:41`). |
| T3 Runtime | PASS | The 203 focused and named regression tests passed. The full-suite failures were in the frozen publisher PATH comparison and the local bubblewrap trust check, which also failed on the pre-fix base (`gate-logs/T3-suite.log`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The gate ran before the contribution artifacts were drafted. Publish reruns the substantive audit once those artifacts exist (`gate-logs/T4-contribution.log`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve the recovery path if rollback is interrupted — with an install I/O error followed by Ctrl-C during rollback, Do re-raised the interrupt with `sources/` missing and its intact temporary directory omitted from the refusal (`template/src/pdca_harness/leaves.py:2941`, `template/src/pdca_harness/leaves.py:3110`, `template/src/pdca_harness/leaves.py:3247`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide at sign-off whether the recovery behavior and operator guidance are sufficient for unattended `pdca flow`, where the next Do can start before someone inspects a refusal (`docs/04-do.md:628`, `docs/04-do.md:636`). |

The production-import check confirmed that the added module uses the driver package, matching `gate-logs/C5-prod-path.log` (`template/tests/test_do_input_hold.py:41`). The real-wrapper regressions passed for both carry-forward cases. Do refused after taking out the close marker planted by the transient attempt, and it named the intact temporary directory when installation and rollback both raised I/O errors (`template/tests/test_do_input_hold.py:795`, `template/tests/test_do_input_hold.py:971`).

The frozen T3 log reports `skipped=10` in the rendered driver suite and `skipped=2` in the standalone driver suite. Locally, both paths reached the same bubblewrap trust failure, with 10 and 2 skips respectively. The local outer root suite had one additional skip because the disposable checkout has no release tags. The publisher PATH assertion passed locally with and without the patch. The Windows evidence is the accepted Linux simulation, which exercised the missing-`fchmod` fallback and exact CRLF and Ctrl-Z bytes. Native Windows 3.11–3.12 was unexercised (`template/tests/test_do_input_hold.py:658`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #920 (correctness + reuse/simplification lens)

Scope: `patch.diff` checked against the patched tree at `$PDCA_TARGET`. Gate evidence: C4 PASS (red on the base, green with the fix; the gate host runs as uid 1000, so the permission cells ran). The T3 reds are the publisher-PATH test (`test_leaf_workspace_admission.py`), and the root suite's `test_render_then_slice` fails on that same test inside the rendered instance. That failure existed before this patch and was settled at sign-off, so it is not raised here.

I traced the retry hook, `_RetryHalt` getting past the wrapper's `except Exception` (`leaves.py:919`), `_swap_in`'s rollback, `settle`'s interrupt handling, and the whole-or-nothing hold. I found no P1 or P2 correctness defect. The retry cells run the real wrapper (`patch="_invoke"`), and the halt cell asserts `leaf_ran_and_failed` is False and that there is one line. The `except _RetryHalt` clause comes before `except BaseException`, and the inner `finally` still runs #1029's `_after_builder` on the halt path. Minor findings:

- NEEDS-HUMAN [impl] — A pre-launch check added by this patch now refuses Do because of a socket. `_unreadable` (`template/src/pdca_harness/leaves.py:3168`) flags every fingerprint node that reads `"?"`. `_content` (`leaves.py:2749`) returns `("?",)` for any entry that `os.open` rejects, and a UNIX socket always fails with `ENXIO`, even under `O_NONBLOCK`. I confirmed this on the review host. So a socket at an audited top-level name or under `sources/` or `iteration-v*/` refuses Do before launch (`leaves.py:4596`), and the advice "Make it readable, then re-run" cannot fix it. Brief §(c) says a non-regular entry at launch is held by fingerprint only, not refused. The refusal is meant only for an unreadable *regular file* or unlistable directory. Fix: flag `"?"` only where `lstat` shows a regular file or a directory. Add a socket cell next to the FIFO one (`tests/test_do_input_hold.py:1134`). This is rare, but every later Do on that bundle is refused until someone removes the socket.
- `leaves.py:3222`: the bytes `_take_hold` holds are never checked against the `before` fingerprint they will be judged against. If a file changed between the listing and the read, the driver would later overwrite it with those bytes and then report it as "could NOT be put back". That fails closed, so it is safe. Hashing `want` once at hold time and comparing it with `before[name]` would catch this before launch instead (P3).
- `leaves.py:4596`, plus `before` and `_take_hold`: before launch, every audited byte is now read three times. There are two full `_bundle_listing` passes, which hash every `iteration-v*/` archive, and then `_read_held`. This bundle already has 9 archives. The first pass is only there so the unreadable refusal comes before `_record_loop_attempt`. That ordering is intended, so this is efficiency only. One option is to keep the first listing and re-fingerprint only the entries the driver writes (`loop-telemetry.json`) (P3, follow-up).
- `leaves.py:3010-3016`: `_put_back_tree` sets the held directory modes, innermost first, before `_swap_in`. If `_swap_in` then fails, `_delete_aside(tmp)` calls `rmtree` on a tree whose subdirectories may now be read-only (for example a held `0o555` directory). As a non-root user that delete fails and leaves a `.pdca-put-back-*` tree in the bundle. That name is unaudited and the leftover is named on stderr, so it does no harm (P3).
- Simplification: `_audit_bundle` still writes the snapshot comparison out inline at `leaves.py:2828` (`n.casefold() == rubric_mod.SNAPSHOT.casefold()`). The patch adds `_is_snapshot` (`leaves.py:2912`) for exactly this check and uses it everywhere else. Using it here too would leave one definition (nit).

Nothing else to report on either lens. The refactor of `_scrub_planted` onto `_delete_aside` behaves the same as before. The `_put_back_file` name does not shadow #1029's `_put_back`. The change to the `_planted_line`, `_bring_in` and `_clean_after_builder` signatures has no callers outside `leaves.py`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm closed or rejected work by affected path — the brief records a merged-history path search and a keyword-only closed-PR search, and the disposable target contains only the synthetic base commit. An earlier rejected implementation could change the decision to proceed (`docs/05-check.md:1057`).
- [x] C5 Causal adequacy — Preserve the full launch mode for a restorable file — after a mode-only change from `04600`, the fixture’s `notes.json` kept `0600` even though its bytes matched. Flushing the buffered write before setting the mode restored `04600`. The tree writer has the same ordering (`template/src/pdca_harness/leaves.py:2975`, `template/src/pdca_harness/leaves.py:3007`).
- [x] T5 Judgment — Preserve the recovery path if rollback is interrupted — with an install I/O error followed by Ctrl-C during rollback, Do re-raised the interrupt with `sources/` missing and its intact temporary directory omitted from the refusal (`template/src/pdca_harness/leaves.py:2941`, `template/src/pdca_harness/leaves.py:3110`, `template/src/pdca_harness/leaves.py:3247`).
- [x] Validation — fitness-to-purpose — Decide at sign-off whether the recovery behavior and operator guidance are sufficient for unattended `pdca flow`, where the next Do can start before someone inspects a refusal (`docs/04-do.md:628`, `docs/04-do.md:636`).
- [x] A pre-launch check added by this patch now refuses Do because of a socket. `_unreadable` (`template/src/pdca_harness/leaves.py:3168`) flags every fingerprint node that reads `"?"`. `_content` (`leaves.py:2749`) returns `("?",)` for any entry that `os.open` rejects, and a UNIX socket always fails with `ENXIO`, even under `O_NONBLOCK`. I confirmed this on the review host. So a socket at an audited top-level name or under `sources/` or `iteration-v*/` refuses Do before launch (`leaves.py:4596`), and the advice "Make it readable, then re-run" cannot fix it. Brief §(c) says a non-regular entry at launch is held by fingerprint only, not refused. The refusal is meant only for an unreadable *regular file* or unlistable directory. Fix: flag `"?"` only where `lstat` shows a regular file or a directory. Add a socket cell next to the FIFO one (`tests/test_do_input_hold.py:1134`). This is rare, but every later Do on that bundle is refused until someone removes the socket.
- [x] **The brief does not enforce the order it states.** Ruling 4 (brief l.28-29) says "#920 is scheduled **before** #1030–#1032". The Ordering note (l.109) admits "`Conflicts with` alone only keeps them in different waves" and enforces the order only for #1030, through "`Depends on: 920`, set in its own bundle, not here". Nothing makes #1031 (codex) or #1032 (gemini) wait for #920. Both rewrite the same `_do_build_command` launch block (`leaves.py:4067-4247`) and the same docs block (`docs/04-do.md:565-598`). Either could land first, and this brief's anchors would then be stale. The #1030 guard is also only asserted: there is no `dependency-state.json` in this run to show it exists. Either the brief should say that the #1031/#1032 order is not enforced, or the same `Depends on: 920` should be recorded on #1031 and #1032 and confirmed before sign-off.
- [x] **Two required legs cannot go red or green when the tests run as root.** Falsifiability l.97 ("An unreadable pre-existing audited file does not stop the launch") and Case l.165 ("mode 000 → Do refuses before launch, call count 0") rely on file permissions. Root can read a mode-000 file, so neither leg holds under root. The same goes for a failed put-back induced through a read-only bundle (l.85, l.166). The existing #976 cells skip in exactly this situation (`test_evidence_provenance.py:436`, `:636`: `if os.geteuid() == 0: self.skipTest(...)`). The brief should require the same skip, and say how the gate should treat a skipped leg. Otherwise a root CI or gate host gets a green leg that fails on the fix, or a skipped required leg counted as evidence. For the failed-put-back cells, the brief's own advice to wrap `os.replace`/`os.rename` (l.100) avoids the problem.
- [x] **The case where a directory can only partly be put back is not specified.** (a) promises that a directory comes back "with its full tree … a real directory again even if the builder replaced it with a link … Its children are restored" (l.60). But (c) counts limits per file inside audited directories ("each audited directory … with its files in sorted relative-path order", l.80). It also makes "an entry that is not a regular file or real directory at launch (a link, a FIFO)" fingerprint-only (l.76). So if `sources/` holds an over-1 MiB file, a file past the 64 MiB total, or a link at launch, and the builder swaps the whole `sources/` for a symlink (Case l.145), the "full tree" cannot be rebuilt. The brief does not say whether Do then:
- [x] **The suggested starting patch contradicts "Do reads ONLY this file" and cannot be verified.** Line 3 says "Do reads ONLY this file". Citations l.179-180 point Do at `results/issue_920/.scratch/patch-on-1029-fold.diff`. That file is built on `71eeff3 + #1029`, the fold whose `stack-base` ruling 6 removed as stale. The brief says it "applies cleanly to `origin/main` @ 0304352", and nothing in Plan's inputs supports that. `.scratch` also has no entry in `state.EVIDENCE_OWNERS`, so `_audited` (`leaves.py:2756-2760`) never lists it, and it is not one of the entries this slice protects. The brief should say that the diff is optional, that its absence or a failed apply is not a blocker, and that only the re-proved legs count as evidence. It already partly says this ("re-proving every leg on main"), but it does not say what happens if the file is missing or does not apply at Do time.
- [x] size backstop — this slice is behaving oversized: patch is 130 KB (threshold 125 KB); 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (#920 accept): put-back drops a setuid/setgid bit (e.g. 04600 → 0600) — `_give_mode` sets the mode before the buffered write is flushed (`leaves.py:2975`, `:3007`); flush first.
- Follow-up (#920 accept): an interrupt (Ctrl-C) during `_swap_in`'s rollback after a failed install can leave `sources/` missing with its intact temp dir unnamed in the refusal (`leaves.py:2941`, `:3110`, `:3247`).
- Follow-up (#920 accept): `_unreadable` refuses Do before launch for a UNIX socket in an audited entry (`_content` returns "?" on ENXIO); brief §(c) says non-regular entries are fingerprint-only — flag "?" only for lstat regular files/dirs, add a socket cell next to the FIFO one.

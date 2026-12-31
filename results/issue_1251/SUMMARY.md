# Result — issue 1251 / integration-regate-keeps-its-evidence

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: When the between-waves re-gate (`[driver].regate_between_waves`) is not green, its output is lost and the run does not say what failed. `gates.run_integration` calls `_run_checks` with no `log_dir` (`src/pdca_harness/gates.py:575-576`), so no row keeps its output. `flow._fold_lines` then keeps only `.get("overall")` (`src/pdca_harness/flow.py:2651`). The wave loop prints a fixed sentence with no gate, no path and no commit (`flow.py:5513-5519`), and the end-of-run sweep (`flow.py:5523`) removes the tree. The pre-wave carry reports the same re-gate just as blindly (`flow.py:3351-3352`). The FAILED sentence also says "a combination is red though each fix was green alone" when the line holds one fix only (seen 2026-12-23, issue comment). Check-time gates keep full logs (`gate-logs/`, #370); this path never did.
- Success criterion: All of the following hold, each in its own test cell. The re-gate is the REAL `gates.run_integration` with real shell gate rows, not a mock.
  (a) **Output is on disk.** After a re-gate whose `overall` is not `pass`, every repo-scoped row that ran a command (passing, failing, unverifiable, advisory) has a log file holding its full stdout+stderr as the driver captured it, with the header Check's logs have. A row that prints 5,000 numbered lines has all 5,000 in the file. (Output that is not valid UTF-8: see Cases.)
  (b) **It survives the run.** Driven through `flow._drive_and_act` (two waves, wave 0's re-gate red), the files are still there after the function returns, so after its sweep. They are under `cfg.process_dir`, in `regate-logs/`, outside every bundle and every worktree. Each re-gate that is not green gets a directory of its own, named from the line, the commit and the start time, never one that exists already. A second cell runs the same line at the same commit twice, red then red, and red then green: the first run's files are still there, byte for byte.
  (c) **The stop message names the cause.** The wave loop's STOPPING line, for `fail` and for `unverifiable`, names: the id of each gating row that failed or reached no verdict, and which of the two it was; that row's evidence line; the log directory as an absolute path that exists (when no file could be or had to be written, that fact and the reason instead); the target (`repo @ base`) and the integration line, since two repos on one base share a line name; and the commit tested, which equals the line's tip on origin.
  (d) **The carry says the same.** The pre-wave carry's "is not carried onto …" line for a re-gate that is not green carries the same facts.
  (e) **One fix is not a combination.** The message says "combination" or "each fix was green alone" only when the fold reports two or more fixes on that target's line. Otherwise neither phrase appears. This holds for the FAILED and the UNVERIFIABLE sentence alike.
  (f) **Verdicts do not move.** `overall`, the stop, the ranking across targets (fail > unverifiable), one run per row (no confirm re-run, #371) and the flow's exit code are as before. A green re-gate prints nothing new, creates no log directory and removes none that an earlier re-gate left.
  Demonstrable by C4-verify on the patch alone.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Keep the evidence of every integration re-gate that is not green, and report it: gate, evidence line, log directory, line, commit, in both the wave loop and the carry. Correct the one-fix wording. Update docs 07 (the `regate_between_waves` paragraph, `docs/07-crosscutting.md:1534`) and add an entry to docs 11 on where to look. Architecture §6.2, "A stopped run" (`docs/design/architecture/06-runtime-view.md`), does not list the re-gate as a stop: add it, with where its evidence is, since those chapters must not lag the code (`docs/design/README.md:40`). / out of scope: the vendored spec under `template/PCDA/`; ADR and proposal text; why a gate went red; confirm-once for re-gates; the runner lookup (#1293); decoding of output that is not UTF-8 (see Cases); the carry's advice text for an `unverifiable` re-gate (#1128); re-gating per-bundle bases (#764); retention or pruning of old log directories; evidence for `run_working_tree` / CI; any write into a bundle.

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

Review of #1251, which makes non-green integration re-gates preserve their logs and identify the cause in wave-stop and carry-hold diagnostics.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable file and diagnostic outcomes for both flow paths, covers failed and inconclusive gates, and specifies the verdict and stop behavior to preserve (brief.md:10, template/tests/test_regate_evidence.py:395, template/tests/test_regate_evidence.py:582). |
| C2 Reproduction (red pre-fix) | PASS | With the two production files stashed, the real two-wave fold reached the original stop and left zero evidence directories, reproducing the operator’s loss of output after the sweep (template/tests/test_regate_evidence.py:387, reviewer-red.log:26). |
| C3 Change | PASS | The patch stays within evidence retention, stop and hold diagnostics, coverage, and the three requested docs. Wave-control and publish authority remain with the existing driver (template/src/pdca_harness/flow.py:2649, template/src/pdca_harness/flow.py:5597, docs/design/architecture/06-runtime-view.md:125). |
| C4 Verification (red→green) | PASS | With the same tests retained, stashing the production fix gave 45 assertion failures and restoring it gave 67 passes. The frozen C4 gate reports the same red→green outcome (reviewer-red.log:476, reviewer-green.log:8, gate-logs/C4-verify.log:510, template/tests/test_regate_evidence.py:106). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve both logs when distinct configured IDs normalize to the same filename. A real folded re-gate with failing `suite/io` followed by passing `suite_io` announced the failure but kept only the passing log, losing the failure detail. The brief’s last-wins exception covers duplicate or empty IDs (template/src/pdca_harness/gates.py:658, template/src/pdca_harness/gates.py:1967, brief.md:35, reviewer-log-name.log:1, reviewer-log-name.log:15). |
| T1 Structure | PASS | The patch reverse-applies cleanly without whitespace errors. Evidence lands in the instance’s process directory after the gate verdict, outside the worktree that the driver sweeps (template/src/pdca_harness/gates.py:598, template/src/pdca_harness/gates.py:639, template/src/pdca_harness/flow.py:5603). |
| T2 Shape | PASS | Local lint, the 82-page render and internal link audit, both docs test sets, the relative link checker, and the ADR index checker passed. The frozen docs and host-parity logs also show clean renders (reviewer-docs.log:1, reviewer-docs.log:15, gate-logs/T2-docs.log:16, gate-logs/host-ci-docs.log:15, docs/11-troubleshooting.md:300). |
| T3 Runtime | PASS | All 458 local driver tests selected for the touched entry points and 14 local root checks passed. The frozen log supplies full-suite evidence from the gate host, including 62 root tests and 4,818 driver tests with five skips. The disposable copy has no prior-release tag (reviewer-driver.log:655, reviewer-root.log:3, gate-logs/T3-suite.log:95, gate-logs/T3-suite.log:3903, template/tests/test_regate_evidence.py:490). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution gate deferred and repeats its substantive audit at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior-art coverage for the affected paths before sign-off. Plan records a path-based merged-history and closed/rejected PR search for the core implementation and related paths. The review copy has one synthetic commit and no remote, so the recorded disposition and coverage of the changed docs and test paths could not be independently confirmed (brief.md:48, template/src/pdca_harness/flow.py:2667, docs/11-troubleshooting.md:300). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the wave-stop and carry-hold diagnostics give instance operators enough information to investigate. In the real Git fold, the reviewer could read the failed gate’s evidence after the sweep, even with staging cleanup denied, and the later wave stayed unbuilt (reviewer-audit.log:1, reviewer-audit.log:2, template/tests/test_regate_evidence.py:582). |

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1251

**No actionable findings.** I found no correctness bug introduced by the diff and no cleanup
worth another round. No NEEDS-HUMAN items.

## What was checked

I ran `tests.test_regate_evidence` and `tests.test_gates_overall_unverifiable` on the target:
67 tests, all passing. The other points come from reading the source, except where a run is named.

- Round-3 finding (cleanup that raises): resolved. `template/src/pdca_harness/gates.py:609-673`
  catches `Exception` around directory creation, each row's write and move, and the staging
  removal. `test_no_exception_of_any_kind_leaves_the_evidence_step` refuses each of those calls
  in turn. A flow case also checks that the STOPPING line and the sweep still happen.
- Row identity: `no_command` is decided by `id(row)` (`template/src/pdca_harness/gates.py:591-606`).
  This is sound because `_assemble_matrix` (`template/src/pdca_harness/gates.py:2242`) passes the
  same row dicts through without copying them.
- Check's own logs: `_run_checks` still clears and writes only when `log_dir` is given
  (`template/src/pdca_harness/gates.py:891`). The new `shown` parameter defaults to `gate-logs`,
  so Check's paths and messages are unchanged.
- Fix count: `_fixes_on_line` (`template/src/pdca_harness/flow.py:2703`) reads only heads the fold
  recorded after its push, so a held-out bundle is not counted. It filters by target and removes
  duplicates by name.
- Several targets: the scan ends at the first failure, so any other recorded target can only be
  unverifiable. The fixed `UNVERIFIABLE on another target` wording
  (`template/src/pdca_harness/flow.py:2718`) is therefore accurate.
- Reuse: the patch uses the existing `_write_logs` / `_write_gate_log` writer. `integrate._rev`
  is similar to `_line_and_commit` (`template/src/pdca_harness/gates.py:609`), but does not return
  the branch or reject a directory that merely lies inside another checkout, so the separate
  helper is justified.

## Observation, no action needed

- `template/src/pdca_harness/gates.py:656`: when two rows share an id, only the last row's log is
  kept, while the message names both rows and says `output kept in …`. I confirmed this with a
  small run. The brief explicitly keeps Check's file naming, last one wins, so this is not a
  defect in the patch.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Preserve both logs when distinct configured IDs normalize to the same filename. A real folded re-gate with failing `suite/io` followed by passing `suite_io` announced the failure but kept only the passing log, losing the failure detail. The brief’s last-wins exception covers duplicate or empty IDs (template/src/pdca_harness/gates.py:658, template/src/pdca_harness/gates.py:1967, brief.md:35, reviewer-log-name.log:1, reviewer-log-name.log:15).
- [x] T5 Judgment — Confirm prior-art coverage for the affected paths before sign-off. Plan records a path-based merged-history and closed/rejected PR search for the core implementation and related paths. The review copy has one synthetic commit and no remote, so the recorded disposition and coverage of the changed docs and test paths could not be independently confirmed (brief.md:48, template/src/pdca_harness/flow.py:2667, docs/11-troubleshooting.md:300).
- [x] Validation — fitness-to-purpose — Decide whether the wave-stop and carry-hold diagnostics give instance operators enough information to investigate. In the real Git fold, the reviewer could read the failed gate’s evidence after the sweep, even with staging cleanup denied, and the later wave stayed unbuilt (reviewer-audit.log:1, reviewer-audit.log:2, template/tests/test_regate_evidence.py:582).
- [x] **Output that is not valid UTF-8: the log would be empty.** Criterion (a) demands the "full stdout+stderr" and Cases has no line for this. `progress.run_with_heartbeat` opens the child with `text=True` and no `errors=` (`progress.py:347`), and its drain thread reads line by line (`progress.py:393`). Probe on the target: a gate running `printf 'a\n\377bad\nlast\n'; exit 1` gives `output: ''` and `evidence: ['']`; the drain thread dies on `UnicodeDecodeError`. The verdict stays `fail`, so a log is written that looks complete and holds nothing, and the default rule ("states what could not be shown") is not triggered. Decide: fix the decoding here (it also changes Check's capture, and `progress.py` is not in Scope), or declare it out of scope and file it.
- [x] **Red, then green, at the same line and commit: keep or delete the red logs?** Cases says the same line and commit re-gated again has "its directory replaced whole"; (f) says a green re-gate "leaves no log directory". Together these can be read as "a green re-run deletes the earlier red evidence". The opposite reading (a green run touches nothing) leaves a directory for a commit that is now green. This is the suspected-flake case in the thread ("cannot be explained or even classed as flaky or real"), and it is reachable: the carry continues origin's line from its existing tip (`flow.py:3315-3316`), so a re-issue with nothing new to merge re-gates the same commit. State which one holds. Keeping the red logs serves the invariant; (f) would then read "a green re-gate creates no log directory".
- [x] **Two targets, both not green: the second set of logs is kept but nobody is told.** Cases keeps logs for each such target, but "the message is about the one the scan returns today". When target A is `unverifiable` and target B then fails, `_fold_lines` returns only B (`flow.py:2646-2658`), so A's directory is never named. That contradicts the brief's Invariant ("the message that reports it names those files … for every integration re-gate"). Also unsaid: the scan is sequential, so if A's logs are written when A's re-gate returns, B's rows run afterwards and can alter them. The Invariant's "written only after the last row's command, so no row can alter them first" holds per re-gate, not across the scan. Say whether the message adds a line for A, and whether the write waits for the end of the scan.
- [x] **What the message prints when a row has no usable id, no evidence, or did not cause the verdict alone.** Criterion (c) asks for "the id of each gating row that caused the verdict" and "that row's evidence line". (1) Empty `id`: Cases covers only the file name; `_run_one` already tolerates a missing id by falling back to the label (`gates.py`, `label = …`). (2) Empty evidence: a gate that fails silently gets `""` (`_classify`, last fallback). (3) One gating row fails and another is unverifiable: `overall` is `fail` (`_finalize`), and the brief does not say whether the unverifiable row is named too.
- [x] **No log directory exists, though (c) requires "an absolute path that exists".** If every row that ran is a misconfigured delegation (`_run_one` returns before it adds a log), nothing is written, because `_write_gate_log` is what creates the directory. Cases gives "no log file" for the row but not the message's directory part. The default rule suggests "no output to keep"; make it explicit, and exempt this case (and the unwritable one) from (c), or a literal test of (c) conflicts with Cases.
- [x] **Logs only partly written, or the old directory cannot be cleared.** Cases covers "cannot be written" as all-or-nothing. In the code, failure is per row (`_write_logs` sets `log` or `log_error` on each), and the clearing step is `shutil.rmtree(log_dir, ignore_errors=True)`. So some rows may have a file while others do not, and a failed clear can leave old files beside new ones, against "replaced whole, never mixed". `_write_gate_log` also catches only `OSError`, while the brief promises "never an exception". Say what the message reports when only some logs were kept, and when stale files remain.
- [x] **Which commit is "tested" when a gate row moves HEAD.** (c) requires the commit to equal the line's tip on origin, but the brief does not say when it is read. Rows run arbitrary shell in the integration tree. A read inside `run_integration` after the rows could name a commit origin never had, while `_fold_lines` already reads each pushed tip before the re-gate (`tips`, `flow.py:2639-2640`). State "read before the first row". The unknown-commit case also needs a directory rule: every unknown commit on one line would share a directory, and "replaced whole" would then discard an unrelated run's evidence.
- [x] **"Exactly one fix" when the line also holds other work.** Cases counts finished ids the carry put there and excludes held bundles. Not covered: a fold can take the base in (`integrate.fold`, `_take_in_base`), and a line the carry continues can keep commits of an id this run skipped (`_carry_finished`: "ones an earlier run already put on a line it continues stay there"). One listed fix plus either of these is a combination, though a count of folded bundles says one. Two smaller points: the count must be per red target, since `accepted` spans all targets, and must leave out accepted bundles with no patch, which are never folded. Suggest the neutral wording whenever anything beyond the one fix is on the line.
- [x] **The "replaced whole" case destroys the evidence this issue wants kept, on the normal resume path.** Brief, Cases: "The same line re-gated at the same commit again → its directory is replaced whole". This is what happens whenever the operator re-issues the stopped batch: the carry continues origin's line from its tip (`flow.py:3160-3161`), finds the finished bundle already merged, and re-gates the same commit. I ran the existing `FlowRegateStops` fixture (re-gate mocked): the stopped run and two re-issues all re-gated the identical HEAD. So a second red with a different cause erases the first run's logs, and the path the first STOPPING line printed now holds another run's output. The thread's complaint is that the failure cannot be "classed as flaky or real"; that needs both samples. Suggest one directory per re-gate (e.g. line + commit + start time or attempt number), and a two-run test that the first run's files are unchanged.
- [x] **Red, then green at the same commit is unspecified, and the brief's own rules pull apart.** (f) says a green re-gate "leaves no log directory"; Cases says the directory for that line and commit "is replaced whole". After a red run, does a green re-issue delete the red logs, or keep them? The probe above shows this sequence is reachable (third run answered `pass`, same commit, run carried on). A builder can satisfy (f) literally by deleting the only evidence of a flaky gate. State that a green re-gate writes nothing and removes nothing earlier, and test it.
- [x] **The reuse advice omits a trap that breaks (f).** The brief says to reuse `run_gates`' `log_dir=` route and warns only about the hard-coded `gate-logs/` path. But `_run_checks` does `shutil.rmtree(log_dir)` and writes the logs (`gates.py:799-800`) before `_finalize` computes `overall` (called later, at the end of `run_integration`). Simply passing `log_dir` therefore clears earlier evidence and writes on a green re-gate too. Name this constraint: the logs must be collected, and written only once the verdict is known not to be `pass`.
- [x] **The message may not identify which line failed when a run has several targets.** (c) asks for "the integration line" but not the repo. `integrate.integration_branch(cfg, base, batch)` (`integrate.py:165-181`) builds the name from base and batch only, so `org/repo @ main` and `org/other @ main` in one run have the same line name. The brief covers "Several targets" but does not require the message to say which one it is about. Add the target (`repo @ base`, as the carry's success line already prints) to (c), and a cell with two repos on one base. The directory name has the same ambiguity for a human reader, although the commit normally keeps the paths distinct.
- [x] **`Supersedes` covers one pinned sentence, but (e) changes two.** (e) bans the word "combination" when the line holds one fix, without limiting that to FAILED. The UNVERIFIABLE sentence also says "the re-gate of a combination reached no verdict" (`flow.py:5513-5515`), and its pin `_WAVE_UNVERIFIABLE` (`tests/test_gates_overall_unverifiable.py:62-63`) is asserted on a line holding only U. `Supersedes` authorises only "The FAILED sentence" (`:64-66`), and the owner's comment quotes only that one. Say explicitly that both sentences and both pins change, or limit (e) to FAILED.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Confirm the prior-art search covers the changed test and documentation paths before sign-off — the brief records merged and closed-unmerged work by production path, and the supplied one-commit checkout has no history or PR records to verify the remaining paths. `brief.md:48`
- [x] C1 Spec — Confirm merged and rejected prior art for the changed docs and tests before sign-off. The brief records a path-based audit for `gates.py` and `flow.py` and related surfaces, while the supplied one-commit snapshot cannot establish coverage of the full affected file list (`brief.md`, Prior-art check).
- [x] T5 Judgment — Confirm prior-art coverage for the changed docs and test paths before sign-off. The brief records merged and closed/rejected work by path for the production files, while the supplied target has only a snapshot commit and the brief names neither these docs nor the changed test paths in its search (`brief.md:48`, `docs/11-troubleshooting.md:300`, `template/tests/test_gates_overall_unverifiable.py:61`).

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
- By / date: Eduard Ralph / 2026-12-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 13 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up issue to file: gate ids that differ but normalize to the same file name (`suite/io`, `suite_io`) overwrite each other's log; shared `_write_gate_log`, so it affects Check's `gate-logs/` and `regate-logs/`.
- Follow-up issue to file: gate output that is not valid UTF-8 can be captured as empty (`progress.run_with_heartbeat`, `progress.py:347`, `:393`); shared by every gate and leaf.

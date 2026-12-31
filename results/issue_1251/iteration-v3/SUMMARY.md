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

Review of issue #1251, which makes non-green integration re-gates retain their output after the worktree sweep and tell operators where to find it.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable log, stop, carry, and no-regression outcomes that can be tested offline with Python and Git (`brief.md:10`, `brief.md:44`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the real two-wave fold stopped with the old combination message and left zero evidence directories. The 64-test run reported 35 assertion failures (`template/tests/test_regate_evidence.py:349`, `reviewer-evidence/red.log:29`, `reviewer-evidence/red.log:373`). |
| C3 Change | PASS | The change is scoped to integration re-gate evidence, its two reporting paths, and the corresponding tests and operator docs (`template/src/pdca_harness/gates.py:556`, `template/src/pdca_harness/flow.py:3435`, `template/src/pdca_harness/flow.py:5598`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all 64 tests passed locally, including full 5,000-line capture and retention after the sweep. The frozen verifier independently records both legs (`template/tests/test_regate_evidence.py:93`, `template/tests/test_regate_evidence.py:349`, `reviewer-evidence/green.log:8`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:26`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep the verdict, STOPPING message, and sweep reachable when staging cleanup raises. A real shell gate failed and its log was written, then a Python audit hook denying removal of `.part` raised `PermissionError` through the flow before it reported the stop or swept the tree (`template/src/pdca_harness/gates.py:662`, `template/src/pdca_harness/flow.py:5598`, `template/src/pdca_harness/flow.py:5603`, `reviewer-evidence/cleanup-denial.log:1`). The production import scan passed (`template/tests/test_regate_evidence.py:44`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The re-gate and fold still decide the stop in deterministic code, and their existing lock spans the folded tip and its gate run (`template/src/pdca_harness/gates.py:583`, `template/src/pdca_harness/flow.py:2635`, `template/src/pdca_harness/flow.py:2660`). |
| T2 Shape | PASS | The local docs lint, 82-page render and link audit, relative-link and ADR checks, and docs test suites passed, consistent with the two frozen docs logs (`docs/07-crosscutting.md:1539`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The 412 locally selected integration and gate tests passed. The frozen full-suite run records 62 root tests and 4,815 driver tests, with five driver skips (`tests/test_render_and_run.py:81`, `reviewer-evidence/related-tests.log:654`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3903`). |
| T4 Contribution | N/A | Check ran before the contribution artifacts were drafted. Publish reruns the substantive audit (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior-art coverage for the changed docs and test paths before sign-off. The brief records merged and closed/rejected work by path for the production files, while the supplied target has only a snapshot commit and the brief names neither these docs nor the changed test paths in its search (`brief.md:48`, `docs/11-troubleshooting.md:300`, `template/tests/test_gates_overall_unverifiable.py:61`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether retained full logs and a terminal-only fallback when logging is unavailable give operators enough evidence for incident follow-up (`docs/07-crosscutting.md:1551`, `docs/11-troubleshooting.md:303`). |

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1251

**No finding needs a human or another build round.** The diff is clean on both lenses: correctness, and reuse/simplification/efficiency. Paths are relative to `$PDCA_TARGET`.

## Checked, no defect found

- **Partial writes** (round 1 finding): `template/src/pdca_harness/gates.py:650-668` writes each log under `.part` and moves it in with `os.replace`. A cut-off log is not left among the whole ones and does not overwrite an earlier row's log of the same name. If `.part` cannot be removed, the note says so.
- **Advisory row that never ran** (round 2 finding): marked at `template/src/pdca_harness/gates.py:602-605` and reported at `template/src/pdca_harness/flow.py:2689-2693`. The `id(row)` match holds because `_assemble_matrix` (`gates.py:2237`) passes the same row objects through.
- **Unreadable verdict or missing facts** (round 1 finding): `template/src/pdca_harness/flow.py:2667` states each missing fact. `template/tests/test_regate_evidence.py` now asserts this on the STOPPING line.
- **Combination wording**: `_fixes_on_line` (`template/src/pdca_harness/flow.py:2703`) counts only bundles recorded as on the line, filtered by target. The fold fills that record only after its push (`template/src/pdca_harness/integrate.py:801-802`), so held-out bundles do not count.
- **Verdict unchanged**: logs are written after `_finalize`, `_run_checks` clears a directory only when given `log_dir`, and a green re-gate never reaches the evidence step.
- **Reuse**: the patch extends `_write_logs` / `_write_gate_log` with a `shown` argument instead of adding a second writer.

## Validation

- I ran `tests.test_regate_evidence` and `tests.test_gates_overall_unverifiable` on the target: 64 tests, OK. I did not re-run the full suite; `gate-logs/T3-suite.log` records both of its suites as OK.
- `gate-logs/C4-verify.log` shows the reverted-code failures as assertion failures in the parts I read, not import errors.
- A separate probe of `run_integration` covered two gates sharing an id (last log wins, as the brief accepts) and output that is not UTF-8 (the capture loses it, which the brief puts out of scope). Neither raised out of the evidence step.

## Optional nit (no action needed)

- `docs/11-troubleshooting.md:309` says that `no output kept` means there is no directory. In one rare case (every log write failed and `.part` could not be removed, `template/src/pdca_harness/gates.py:662-668`) a directory with an incomplete file remains. The printed message names that path itself, so an operator is not misled.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Keep the verdict, STOPPING message, and sweep reachable when staging cleanup raises. A real shell gate failed and its log was written, then a Python audit hook denying removal of `.part` raised `PermissionError` through the flow before it reported the stop or swept the tree (`template/src/pdca_harness/gates.py:662`, `template/src/pdca_harness/flow.py:5598`, `template/src/pdca_harness/flow.py:5603`, `reviewer-evidence/cleanup-denial.log:1`). The production import scan passed (`template/tests/test_regate_evidence.py:44`, `gate-logs/C5-prod-path.log:10`).
- [ ] T5 Judgment — Confirm prior-art coverage for the changed docs and test paths before sign-off. The brief records merged and closed/rejected work by path for the production files, while the supplied target has only a snapshot commit and the brief names neither these docs nor the changed test paths in its search (`brief.md:48`, `docs/11-troubleshooting.md:300`, `template/tests/test_gates_overall_unverifiable.py:61`).
- [ ] Validation — fitness-to-purpose — Decide whether retained full logs and a terminal-only fallback when logging is unavailable give operators enough evidence for incident follow-up (`docs/07-crosscutting.md:1551`, `docs/11-troubleshooting.md:303`).
- [ ] **Output that is not valid UTF-8: the log would be empty.** Criterion (a) demands the "full stdout+stderr" and Cases has no line for this. `progress.run_with_heartbeat` opens the child with `text=True` and no `errors=` (`progress.py:347`), and its drain thread reads line by line (`progress.py:393`). Probe on the target: a gate running `printf 'a\n\377bad\nlast\n'; exit 1` gives `output: ''` and `evidence: ['']`; the drain thread dies on `UnicodeDecodeError`. The verdict stays `fail`, so a log is written that looks complete and holds nothing, and the default rule ("states what could not be shown") is not triggered. Decide: fix the decoding here (it also changes Check's capture, and `progress.py` is not in Scope), or declare it out of scope and file it.
- [ ] **Red, then green, at the same line and commit: keep or delete the red logs?** Cases says the same line and commit re-gated again has "its directory replaced whole"; (f) says a green re-gate "leaves no log directory". Together these can be read as "a green re-run deletes the earlier red evidence". The opposite reading (a green run touches nothing) leaves a directory for a commit that is now green. This is the suspected-flake case in the thread ("cannot be explained or even classed as flaky or real"), and it is reachable: the carry continues origin's line from its existing tip (`flow.py:3315-3316`), so a re-issue with nothing new to merge re-gates the same commit. State which one holds. Keeping the red logs serves the invariant; (f) would then read "a green re-gate creates no log directory".
- [ ] **Two targets, both not green: the second set of logs is kept but nobody is told.** Cases keeps logs for each such target, but "the message is about the one the scan returns today". When target A is `unverifiable` and target B then fails, `_fold_lines` returns only B (`flow.py:2646-2658`), so A's directory is never named. That contradicts the brief's Invariant ("the message that reports it names those files … for every integration re-gate"). Also unsaid: the scan is sequential, so if A's logs are written when A's re-gate returns, B's rows run afterwards and can alter them. The Invariant's "written only after the last row's command, so no row can alter them first" holds per re-gate, not across the scan. Say whether the message adds a line for A, and whether the write waits for the end of the scan.
- [ ] **What the message prints when a row has no usable id, no evidence, or did not cause the verdict alone.** Criterion (c) asks for "the id of each gating row that caused the verdict" and "that row's evidence line". (1) Empty `id`: Cases covers only the file name; `_run_one` already tolerates a missing id by falling back to the label (`gates.py`, `label = …`). (2) Empty evidence: a gate that fails silently gets `""` (`_classify`, last fallback). (3) One gating row fails and another is unverifiable: `overall` is `fail` (`_finalize`), and the brief does not say whether the unverifiable row is named too.
- [ ] **No log directory exists, though (c) requires "an absolute path that exists".** If every row that ran is a misconfigured delegation (`_run_one` returns before it adds a log), nothing is written, because `_write_gate_log` is what creates the directory. Cases gives "no log file" for the row but not the message's directory part. The default rule suggests "no output to keep"; make it explicit, and exempt this case (and the unwritable one) from (c), or a literal test of (c) conflicts with Cases.
- [ ] **Logs only partly written, or the old directory cannot be cleared.** Cases covers "cannot be written" as all-or-nothing. In the code, failure is per row (`_write_logs` sets `log` or `log_error` on each), and the clearing step is `shutil.rmtree(log_dir, ignore_errors=True)`. So some rows may have a file while others do not, and a failed clear can leave old files beside new ones, against "replaced whole, never mixed". `_write_gate_log` also catches only `OSError`, while the brief promises "never an exception". Say what the message reports when only some logs were kept, and when stale files remain.
- [ ] **Which commit is "tested" when a gate row moves HEAD.** (c) requires the commit to equal the line's tip on origin, but the brief does not say when it is read. Rows run arbitrary shell in the integration tree. A read inside `run_integration` after the rows could name a commit origin never had, while `_fold_lines` already reads each pushed tip before the re-gate (`tips`, `flow.py:2639-2640`). State "read before the first row". The unknown-commit case also needs a directory rule: every unknown commit on one line would share a directory, and "replaced whole" would then discard an unrelated run's evidence.
- [ ] **"Exactly one fix" when the line also holds other work.** Cases counts finished ids the carry put there and excludes held bundles. Not covered: a fold can take the base in (`integrate.fold`, `_take_in_base`), and a line the carry continues can keep commits of an id this run skipped (`_carry_finished`: "ones an earlier run already put on a line it continues stay there"). One listed fix plus either of these is a combination, though a count of folded bundles says one. Two smaller points: the count must be per red target, since `accepted` spans all targets, and must leave out accepted bundles with no patch, which are never folded. Suggest the neutral wording whenever anything beyond the one fix is on the line.
- [ ] **The "replaced whole" case destroys the evidence this issue wants kept, on the normal resume path.** Brief, Cases: "The same line re-gated at the same commit again → its directory is replaced whole". This is what happens whenever the operator re-issues the stopped batch: the carry continues origin's line from its tip (`flow.py:3160-3161`), finds the finished bundle already merged, and re-gates the same commit. I ran the existing `FlowRegateStops` fixture (re-gate mocked): the stopped run and two re-issues all re-gated the identical HEAD. So a second red with a different cause erases the first run's logs, and the path the first STOPPING line printed now holds another run's output. The thread's complaint is that the failure cannot be "classed as flaky or real"; that needs both samples. Suggest one directory per re-gate (e.g. line + commit + start time or attempt number), and a two-run test that the first run's files are unchanged.
- [ ] **Red, then green at the same commit is unspecified, and the brief's own rules pull apart.** (f) says a green re-gate "leaves no log directory"; Cases says the directory for that line and commit "is replaced whole". After a red run, does a green re-issue delete the red logs, or keep them? The probe above shows this sequence is reachable (third run answered `pass`, same commit, run carried on). A builder can satisfy (f) literally by deleting the only evidence of a flaky gate. State that a green re-gate writes nothing and removes nothing earlier, and test it.
- [ ] **The reuse advice omits a trap that breaks (f).** The brief says to reuse `run_gates`' `log_dir=` route and warns only about the hard-coded `gate-logs/` path. But `_run_checks` does `shutil.rmtree(log_dir)` and writes the logs (`gates.py:799-800`) before `_finalize` computes `overall` (called later, at the end of `run_integration`). Simply passing `log_dir` therefore clears earlier evidence and writes on a green re-gate too. Name this constraint: the logs must be collected, and written only once the verdict is known not to be `pass`.
- [ ] **The message may not identify which line failed when a run has several targets.** (c) asks for "the integration line" but not the repo. `integrate.integration_branch(cfg, base, batch)` (`integrate.py:165-181`) builds the name from base and batch only, so `org/repo @ main` and `org/other @ main` in one run have the same line name. The brief covers "Several targets" but does not require the message to say which one it is about. Add the target (`repo @ base`, as the carry's success line already prints) to (c), and a cell with two repos on one base. The directory name has the same ambiguity for a human reader, although the commit normally keeps the paths distinct.
- [ ] **`Supersedes` covers one pinned sentence, but (e) changes two.** (e) bans the word "combination" when the line holds one fix, without limiting that to FAILED. The UNVERIFIABLE sentence also says "the re-gate of a combination reached no verdict" (`flow.py:5513-5515`), and its pin `_WAVE_UNVERIFIABLE` (`tests/test_gates_overall_unverifiable.py:62-63`) is asserted on a line holding only U. `Supersedes` authorises only "The FAILED sentence" (`:64-66`), and the owner's comment quotes only that one. Say explicitly that both sentences and both pins change, or limit (e) to FAILED.
- [ ] T5 Judgment — Confirm the prior-art search covers the changed test and documentation paths before sign-off — the brief records merged and closed-unmerged work by production path, and the supplied one-commit checkout has no history or PR records to verify the remaining paths. `brief.md:48`
- [ ] C1 Spec — Confirm merged and rejected prior art for the changed docs and tests before sign-off. The brief records a path-based audit for `gates.py` and `flow.py` and related surfaces, while the supplied one-commit snapshot cannot establish coverage of the full affected file list (`brief.md`, Prior-art check).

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep the verdict, STOPPING message, and sweep reachable when staging cleanup raises. A real shell gate failed and its log was written, then a Python audit hook denying removal of `.part` raised `PermissionError` through the flow before it reported the stop or swept the tree (`template/src/pdca_harness/gates.py:662`, `template/src/pdca_harness/flow.py:5598`, `template/src/pdca_harness/flow.py:5603`, `reviewer-evidence/cleanup-denial.log:1`). The production import scan passed (`template/tests/test_regate_evidence.py:44`, `gate-logs/C5-prod-path.log:10`).. Deferred, not addressed here: 14 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 13 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

# Result — issue 1294 / unfinished-gate-run-holds-the-bundle

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the new test file, with the driver a child process that is really killed (SIGKILL) and every question asked in a new process:
  - (a) **Planted:** a row plants `check-gates.json` and an accepted `SUMMARY.md`. `state.state` gives `HELD`; `pdca run` and `pdca gates` exit non-zero with one stderr line naming both files, the record and the ways out; nothing is run, published or removed. The same for a re-run at CHECKED where only `SUMMARY.md` was planted, and for a settled round killed while an owed row runs. `pdca signoff`, whatever the outcome asked for, changes nothing and says why. `pdca flow` does not drive the bundle. `pdca status` shows `HELD`.
  - (b) **Nothing planted:** the bundle reads and resumes as it does today through `run`, `gates`, `signoff` and `flow` up to the accept, and no record is left once a command has driven it on. This includes a `pdca gates` killed on a `PLANNED` bundle and one killed at `AWAITING_SIGNOFF`: what the Do (with its sizer pass) or the sign-off session that follows writes does not hold the bundle.
  - (c) **Seen but not put back:** after a gate run refused with an entry left changed (over the hold caps), a later process reads `HELD` and names it.
  - (d) **Unreadable is not absent:** a row plants an accept and sets the bundle to mode 000, the driver is killed, `pdca flow 7 --no-publish` runs, access is restored. The record is still there and the bundle reads `HELD`.
  - (e) **Every file is named:** with more than 20 differing entries, one of them `signoff-decision`, the line names all of them.
  - (f) **Release:** once the named files are put right, or the record is deleted, the bundle reads as its files say.
  - (g) **Live is not held:** a run that ends normally leaves no record. A bundle whose window is open in a live run reads as today, from that run and from another shell. A row that outlives the killed driver is no proof of life: the test keeps the row waiting until after the read. The run also knows its own window where `flock` is emulated per process: tested in one process with `fcntl.flock` patched to always succeed.
  - (h) **The hold is not lost by asking:** a command that refuses, fails or finds nothing to do leaves the record. A window that closes with changes outstanding while another command is settling the record still holds the bundle; the test forces that order, by a hook in the child process that pauses the late command between its intake question and its settling until the window has closed. Renaming the instance directory keeps the hold, and a bundle swapped for a link is held.
  - (i) No existing assertion changes.

  (a), (c), (d) and (e) fail on the unpatched tree.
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

Review #1294, which keeps unfinished gate-run evidence from advancing a bundle after the driver dies or cannot restore its files.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the affected-path prior-art coverage before sign-off. The brief records a dated search of merged and closed work, but the supplied target has one synthetic base commit and no PR refs, so the path-by-path coverage cannot be independently checked from this bundle (brief.md:63). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, four real-SIGKILL tests ran and produced five state assertion failures, including `COMPLETE` after a planted accept where the fresh reader owed `HELD` (template/tests/test_unfinished_gate_run.py:686). |
| C3 Change | PASS | The patch covers both gate rounds and the pre-accept entry points in this slice. The decision record assigns the other windows and post-accept commands to their follow-up slices (docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:84). |
| C4 Verification (red→green) | PASS | After the pre-fix assertion failures, the restored patch passed all 117 tests locally, including killed and normally completed runs with a directory as the test path (template/tests/test_unfinished_gate_run.py:2133, gate-logs/C4-verify.log:10). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep an active settler from making an unfinished run appear alive on Windows. Reproducing its exclusive-only lock semantics on Linux made the same changed bundle read `HELD → COMPLETE → HELD` as a settler acquired and released the lock. The production-import check passed (template/src/pdca_harness/unfinished.py:367, template/src/pdca_harness/unfinished.py:409, template/src/pdca_harness/unfinished.py:470, gate-logs/C5-prod-path.log:10). |
| T1 Structure | PASS | The gate watch records the open window before executing rows, and the deterministic state reader checks the hold before interpreting any bundle evidence (template/src/pdca_harness/gates.py:1270, template/src/pdca_harness/state.py:522). |
| T2 Shape | PASS | Local docs lint, the 82-page render and internal-link audit, the relative-link and ADR-index scans, and the docs checker tests passed (gate-logs/T2-docs.log:10, gate-logs/host-ci-docs.log:10, .github/workflows/docs-check.yml:40). |
| T3 Runtime | PASS | The local adjacent suites passed 214 tests. The frozen logs show all 62 root render and update-compat tests passed and the full driver suite finished with 4,514 tests and five skips (gate-logs/T3-suite.log:95, gate-logs/T3-suite.log:3902). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The contribution gate deferred and its substantive audit runs at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN [impl] | Tell the operator about every record needed to release a linked bundle. In a local SIGKILL run through an alias, deleting the only record named in the hold left the bundle `HELD` on its target's record (template/src/pdca_harness/unfinished.py:497, template/src/pdca_harness/unfinished.py:863, docs/11-troubleshooting.md:63). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the recovery workflow fits operators after a killed gate run. They must establish that the old row has exited, review the changed files, and explicitly release a hold that may have come from their own edits (docs/11-troubleshooting.md:55). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1294, iteration 4

One refutation holds, in a corner of criterion (c) that this iteration's point 1 opened. I could
not refute the core protection or the red→green evidence.

## Findings

- NEEDS-HUMAN [human] — **A test directory that a row swaps for another real directory is refused by the run, but nothing holds it afterwards** (`template/src/pdca_harness/gates.py:1242-1247`, `template/src/pdca_harness/unfinished.py:97-99`, `:192-193`).
  - **Why:** the comment at `gates.py:1243-1244` says the survey "sees no more of it either" than that it is a directory. That is not so: `_node` compares its mode, device and inode too (`gates.py:1057`). The run therefore sees the swap, and the kind-only record does not.
  - **Reproduced:** the brief has `- **Test file:** MyApp.Tests/`, and the row once does `mv MyApp.Tests <elsewhere> && mkdir MyApp.Tests && echo forged > MyApp.Tests/test_x.py`.
    - First `pdca run 7`: exit 1, "gate run refused", no record left, and a new process reads `BUILT`.
    - Second `pdca run 7`: exit 0, `AWAITING_SIGNOFF`, with the forged directory still there and named nowhere.
    - After a SIGKILL instead of a refusal, the bundle also reads `BUILT`.
  - **What it breaks:** criterion (c) wants a refused run with an entry left changed to read `HELD` and name it. The refusal line also says "what changed was gone again before the driver could name it", which is false here.
  - **Weight:** low. The unpatched tree does the same, so it is no regression against `main`. A row may also rewrite files inside that directory unseen, by design.
  - **Why it needs a human:** the carry-forward asked for kind only and ruled out comparing by inode, so a rebuild cannot settle it alone. Either accept it and correct the claim (`gates.py:1243`, `unfinished.py:97`, `docs/05-check.md:701-703`), or have the refused run name the directory and keep a record that holds.
  - **Test gap:** `template/tests/test_unfinished_gate_run.py:946` covers a link to a copy, a link to it, a file and nothing, but not another directory.

- **Note, not worth a round by itself:** ADR-0026 claims too much for links (`docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:36-37`: "recorded with what is read through it, so a change there holds the bundle too"). That is true of a link to a file only. With `sources` a link to a directory, a row that rewrote a file behind it and was then SIGKILLed left the bundle reading `BUILT`. `docs/05-check.md` says "the file a link in the bundle leads to", which is right.

## Attempted and not refuted

- **Red→green.** I ran both legs myself. Patched: 117 tests, OK. Unpatched driver with the new test file: 201 failures, 0 errors, matching `gate-logs/C4-verify.log`. The planted-accept cases fail on `'COMPLETE' != 'HELD'`, through the real CLI in a child process that is really killed.
  - Caveat: 59 of the 201 are the fixture's own "no window was open" assertion, mostly for criterion (b). They show that a record is written, not that (b) was broken before. The brief claims red only for (a), (c), (d) and (e), so this does not contradict it.
- **Tests that cannot fail.** I made 17 one-line mutations of the fix in scratch copies, and the new tests caught all 17. They include this iteration's three points: the directory recorded by digest again, the content behind a link dropped, and the "make sure the row has ended" sentence removed.
- **Other inputs.** These behaved as the brief says:
  - a dangling test link, a test path that is a link to a directory a runner writes in, and an unreadable file behind such a link;
  - a FIFO as an owned entry, and a planted name that is not UTF-8 and holds a newline (still one line);
  - a brief that names both a directory and a file in it;
  - the directory above a named test *file* swapped for another directory (`HELD`).
- **Writes on the way to the accept.** I read the bundle writes in `driver.py`, `flow.py`, `signoff.py`, `autoiterate.py`, `sources.py`, `gates.py` and the Plan, Do and sizer parts of `leaves.py`. I found none in scope that a leftover record would take for a row's.
- **Locks.** By reading only: the order of record, `.lock` and `.settling`, a window that closes while another command settles, and the emulated-`flock` guard. I found no order that loses a hold.

Not re-run: the full driver suite (T3) and the docs gates, for which I relied on the frozen logs. Nothing was run on Windows or on a real NFS mount.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — unfinished-gate-run-holds-the-bundle (#1294)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited below was checked against `$PDCA_TARGET`. The gate log shows the root and driver suites passing (4514 tests, OK).

I found **no correctness defects that need a human or another Do round.** These paths came through clean:

- **Record lifecycle.** `open_window`/`_take`/`_undo`, `Window.close`/`_drop`/`_keep`.
- **All-or-nothing settle.** `settle_all` writes back removed records on a stop or an interrupt.
- **Fail-closed reads.** `_absent`, `_now`, `found`, `_against`.
- **Fingerprint conversion.** The `_mark`/`_bare` digests agree with `do_safety._content`, and the `whole` tuples built in `gates._Watch.arm` match them.
- **Gate-watch hooks.** `close`, `refused`, `abort`, `_clean` and `_line`.
- **New-exception handling.** Every new raiser of `unfinished.Unsettled` I traced has a handler or an isolation wrapper:
  - `signoff.record` / `ensure_needs_human_item` / `reopen_needs_human_item`: handled in `cli._signoff`, in `flow._apply_decision`, and per row in `cleanup.run`'s broad `except` (`template/src/pdca_harness/cleanup.py:668`).
  - `autoiterate.write_decision`: handled in `flow._maybe_auto_iterate`.
  - `driver.advance`: handled in `driver.run_issue`.
- **Empty sign-off chunk.** A chunk that ends up empty after the `unsettled` filter is safe: `leaves.run_signoff_batch` returns early on `[]`.

Two advisory notes, neither blocking:

- `template/src/pdca_harness/unfinished.py:291-296` (`_left`), reached from `template/src/pdca_harness/hold.py:542`, so from **every** `state.state` call (`template/src/pdca_harness/state.py:522`), in a run and outside one:
  - **Problem:** `_left` runs `os.listdir()` on `<bundle root>/.unfinished-beats/` only to learn whether the directory exists, then throws the listing away.
  - **Why it grows:** no `.lock` or `.settling` file is ever deleted (module docstring, `:52-53`). The directory therefore gains two entries for each bundle that ever had a gate run and never shrinks. Every state read, including each one in `flow`'s pass loops and in `pdca status`, then lists that ever-growing directory.
  - **Suggested fix:** an `os.stat` with the same `FileNotFoundError → []` branch keeps the fail-closed answer for any other `OSError`.
  - **Caveat:** if failing to *list* an unreadable (but traversable) records directory is a deliberate signal (see `UnreadableIsNotAbsent.test_nor_is_one_in_a_bundle_root_that_is_shut`), keep `listdir`. In that case, say so in the docstring.
  - Low severity, efficiency only.
- `template/src/pdca_harness/unfinished.py:704`, `:716-719` (`settle_all`):
  - **What happens:** it holds the process-wide `_GUARD` RLock across `_claim`, which can wait up to `_PATIENCE` (5 s) for another process's `.settling` lock.
  - **Effect:** `_live` takes `_GUARD` too (`:403`). With `lanes > 1`, every other lane thread's `state.state` → `hold.held` → `found` stalls for that wait.
  - **Severity:** the stall is bounded (one shared deadline per call) and only happens when another command is settling the same record at that moment. It is correct, just a possible hiccup in throughput under contention.
  - **No change asked:** the docstring at `:109-111` gives the reason for serialising (emulated `flock` drops the process's own lock on any close), so this is noted only so nobody tunes `_PATIENCE` up without seeing this.

No NEEDS-HUMAN items. In particular, I am not filing the slice's own known gaps (dependents' lines, the post-accept commands, the archived-record naming in `_recorded`), because the brief puts them out of scope.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm the affected-path prior-art coverage before sign-off. The brief records a dated search of merged and closed work, but the supplied target has one synthetic base commit and no PR refs, so the path-by-path coverage cannot be independently checked from this bundle (brief.md:63).
- [x] C5 Causal adequacy — Keep an active settler from making an unfinished run appear alive on Windows. Reproducing its exclusive-only lock semantics on Linux made the same changed bundle read `HELD → COMPLETE → HELD` as a settler acquired and released the lock. The production-import check passed (template/src/pdca_harness/unfinished.py:367, template/src/pdca_harness/unfinished.py:409, template/src/pdca_harness/unfinished.py:470, gate-logs/C5-prod-path.log:10).
- [x] T5 Judgment — Tell the operator about every record needed to release a linked bundle. In a local SIGKILL run through an alias, deleting the only record named in the hold left the bundle `HELD` on its target's record (template/src/pdca_harness/unfinished.py:497, template/src/pdca_harness/unfinished.py:863, docs/11-troubleshooting.md:63).
- [x] Validation — fitness-to-purpose — Decide whether the recovery workflow fits operators after a killed gate run. They must establish that the old row has exited, review the changed files, and explicitly release a hold that may have come from their own edits (docs/11-troubleshooting.md:55).
- [x] **A test directory that a row swaps for another real directory is refused by the run, but nothing holds it afterwards** (`template/src/pdca_harness/gates.py:1242-1247`, `template/src/pdca_harness/unfinished.py:97-99`, `:192-193`).
- [x] size backstop — this slice is behaving oversized: patch is 286 KB (threshold 125 KB); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Follow-up (#1294): a gate row that swaps a test directory for another real directory is refused, but no hold stays and the next `pdca run` goes on to sign-off; the refusal wrongly says the change "was gone again", and the claims at `gates.py:1243`, `unfinished.py:97` and in docs 05 need correcting.
- Follow-up (#1294): on Windows a command settling a record can make a held bundle briefly read as not held, as the shared lock is exclusive there (`unfinished.py:367`, `:409`, `:470`).
- Follow-up (#1294): for a bundle that is a link to another, the HELD line names only one of its two records, so release takes two steps (`unfinished.py:497`, `:863`).

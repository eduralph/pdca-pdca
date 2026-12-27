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

Review #1294, which keeps an interrupted or incompletely restored gate run’s bundle on hold when its files differ from the recorded state.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm merged-history coverage for `cli.py`, `drive_claim.py`, `leaves.py` and `sources.py` so earlier decisions on those paths are accounted for. The brief records a path-based closed/rejected search and names merged results for seven other driver files. The review checkout contains only the synthetic base snapshot (`brief.md:63`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the supplied SIGKILL case reproduced the defect in a fresh process. The state was `COMPLETE` where `HELD` was expected (`template/tests/test_unfinished_gate_run.py:676`). |
| C3 Change | PASS | The two gate paths and the commands through sign-off are within the first slice’s agreed scope. ADR-0026 assigns the other windows and post-accept commands to their follow-ups (`template/src/pdca_harness/gates.py:257`, `template/src/pdca_harness/gates.py:347`, `docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:84`). |
| C4 Verification (red→green) | PASS | The 112-case regression file reported 184 assertion failures with the patch stashed and passed all 112 after restoration, corroborating the frozen gate (`template/tests/test_unfinished_gate_run.py:685`, `gate-logs/C4-verify.log:2632`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep earlier recovery records intact when batch settlement refuses under criterion (h). The independently rerun permission-loss case confirms the first record is gone when the second removal fails and rollback cannot write the first back (`template/src/pdca_harness/unfinished.py:718`, `template/src/pdca_harness/unfinished.py:735`, `template/tests/test_unfinished_gate_run.py:2542`). |
| T1 Structure | PASS | Hold decisions stay deterministic at the state boundary, before bundle evidence is interpreted. The rendered ignore rule covers the local records (`template/src/pdca_harness/state.py:517`, `template/.gitignore.jinja:55`). |
| T2 Shape | PASS | Local lint, the 82-page render and link audit, tracked Markdown link checks and the ADR index check passed. Both frozen docs gates agree on lint and rendering (`docs/design/adr/README.md:82`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | PASS | The production-path scanner confirmed imports of the driver, and a local 333-case runtime sample passed with one skip. Full release and offline coverage comes from the frozen suites, which ran 62 root and 4,509 driver cases with five skips across both (`template/tests/test_unfinished_gate_run.py:51`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3890`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The gate deferred by design and runs the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Validate every seed source before settling any record or creating a bundle. In a local `flow --from-briefs` run with a valid `7.md` and a directory at `8.md`, the command exited 1 after removing both records, seeding issue 7 and creating an empty issue 8 directory (`template/src/pdca_harness/cli.py:683`, `template/src/pdca_harness/cli.py:690`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the recovery instructions give operators enough information to release a held bundle safely. An old row can still write after SIGKILL, and deleting the record accepts the files as they stand, including edits the record cannot attribute (`docs/05-check.md:719`, `docs/05-check.md:731`, `docs/05-check.md:734`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: unfinished-gate-run-holds-the-bundle (#1294, iteration 3)

The core protection and the red→green proof held up. I found one regression on a narrow input,
and one case where the brief gives two answers.

## Findings

- NEEDS-HUMAN [impl] — **A clean gate run is refused, and its bundle held, when the brief's test path is a directory** (`template/src/pdca_harness/gates.py:1244`, `:1296`).
  - **Cause:** the record digests everything under that directory (`rest`, by `do_safety._fingerprint`). The run's own comparison looks only at the directory entry (`_survey`, `gates.py:1066`), so the two disagree about the same run.
  - **Failing case:** `- **Test file:** MyApp.Tests/`, that directory in the bundle, and a row that writes `MyApp.Tests/obj/cache`, as a test runner does.
  - **Without the patch:** `pdca gates 7` exits 0 and the bundle reads `CHECKED`.
  - **With the patch:** it exits 1 with "the rows are done, but the record that they ran stays, so nothing was recorded … ["MyApp.Tests"] changed", and the bundle reads `HELD`. After a SIGKILL it also reads `HELD`, where the base reads `BUILT`.
  - **Why it matters:** this breaks criterion (g), "a run that ends normally leaves no record". The brief also puts what the comparison looks at out of scope. No test covers it: the only test with a directory there makes it unreadable.
  - **Reach is narrow (I would rate it P3):** the path needs a dot in its last part to be read as a test path (`brief.py:192`), and Do's copy-in refuses a directory there (`do_safety.py:898`). So it takes a bundle made by hand, or a brief edited after Do. The refusal is loud and names the way out.
  - **Possible fix:** record such a directory by kind only, as the survey sees it, and add a test with a row that writes into it.

- NEEDS-HUMAN [human] — **A refused run can say an entry "could NOT be put back" and still leave no hold, when the row swapped it for a hard link to an identical copy** (`template/src/pdca_harness/gates.py:1360`, `template/src/pdca_harness/unfinished.py:150`).
  - **Failing case:** `notes.json` over the 1 MiB hold cap, and a row that runs `cp` to a file outside the bundle, `rm`, then `ln` back.
  - **Result:** `pdca gates 7` is refused with "could NOT be put back … Do NOT trust that state or this bundle". But no record stays, the bundle still reads `CHECKED`, and `pdca run 7` drives on. A later write to the outside file changes the bundle's `notes.json` and nothing notices.
  - **Why it needs a decision:** this is the same outcome as point 1 of the last sign-off (`tests/` swapped for a link to a copy). The brief points both ways: "Not all put back … → it stays" (Cases) and `docs/05-check.md:664` say hold, while "Compared by content and kind, not inode" says don't. The gate run itself does not accept such a file (`gates.py:1405`).
  - **Risk is bounded:** it only affects entries over the cap. Smaller files and Do's own files are put back as real files. Whoever can write the outside file can normally write the bundle too (#1289).
  - **Options:** accept it as the content rule working as written, or keep the record when the clean-up lists an entry as lost for more than its mode.

## What I tried and could not refute

- **Red→green:** I re-ran both legs. With the patch, all 112 tests pass. On the base tree 111 of the 112 fail, all on assertions, with no load errors. This matches `gate-logs/C4-verify.log`. The tests run the real CLI in child processes and really SIGKILL it, so they exercise production code.
- **Tests that cannot fail:** I removed or altered 46 separate parts of the fix, one at a time: most of the settle and hold calls in `driver`, `flow`, `gates`, `leaves`, `signoff`, `sources`, `autoiterate` and `cli`, plus the locking and comparison rules in `unfinished.py`. The new test file caught all 46.
- **The four points of the last sign-off:** each is fixed and has a test that fails when its fix is removed, or, for the all-or-none removal, a test I read but did not break. These are the swapped `tests/` directory, all-or-none removal, the `.settling` lock, and the named missing tests (`sources.py:196`, `_unpark`, the shared lock).
- **Criterion (i):** the patch adds one test file and changes no existing one. `gate-logs/T3-suite.log` shows 4509 driver tests OK, 5 skipped. I did not re-run the full suite.
- **Other routes to a lost or false hold:**
  - SIGTERM with a planted accept reads `HELD`, and `publish` and `revalidate` refuse it.
  - A row that deletes the live run's `.lock` file causes no false hold.
  - A hard-linked `SUMMARY.md` after a SIGKILL is held as soon as its content changes.
  - A 4-lane `flow` over six bundles, three with leftover records, completes and leaves no record.
- **Cost:** `pdca status` over 600 bundles with 1200 leftover lock files went from 0.10 s to 0.19 s.

I found no claim in `check-gates.json` that its log does not support. T4 is deferred to publish, not passed.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1294 (unfinished gate-run record)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I checked these lines against the patched tree at `$PDCA_TARGET`: `unfinished.py` in full, and the hunks in `gates.py`, `hold.py`, `state.py`, `driver.py`, `cli.py`, `flow.py`, `leaves.py`, `signoff.py`, `autoiterate.py` and `sources.py`. I also checked the frozen gate logs. C4's green leg ran 112 tests: OK, none skipped. Its red leg failed on the new tests. T3 ran 4509 tests: OK.

**Correctness: I found no defect the patch introduces.** These points looked suspect, and each holds up:
- Every look where only a confirmed absence may count as absent fails closed. `_absent` and `_now` count only `FileNotFoundError`/`NotADirectoryError` as absent (`template/src/pdca_harness/unfinished.py:129-135`, `:173-184`). `_against` reads any other exception as held (`unfinished.py:406-412`). `found` catches `TypeError` only around `Path(d)` (`unfinished.py:481-484`), which settles carry-forward v1 item 3.
- Leftover records are removed all-or-none. `settle_all` first claims every record under the `.settling` lock and judges it again under the shared `.lock`. If any one fails, it writes back the records it had already removed (`unfinished.py:693-743`). That covers carry-forward v2 items 2 and 3. `--from-briefs` now checks every seed before the first `mkdir` (`template/src/pdca_harness/cli.py:686-694`).
- A dangling symlink in a fingerprint does not read as "unreadable". `_bare` puts the `?` content inside the link node, and `_mark` only checks the top-level kind (`unfinished.py:150-170`). An entry that really cannot be read is already refused before the window opens (`template/src/pdca_harness/gates.py:1242-1250`), so a normal run does not keep a record on that account.
- `Window.close` gives the same answer when called again, so `_clean`, `refused` and `_line` can each call `_judged()` without removing the record twice (`unfinished.py:516-536`, `gates.py:1299-1303`, `:1360`).
- The session paths handle an empty bundle list. If `_drive_wave` filters every bundle out of a chunk, `run_signoff_batch` gets `[]` and returns early (`template/src/pdca_harness/flow.py:4478-4482`, `template/src/pdca_harness/leaves.py:7927`).

**Efficiency and simplification (advisory, P3; not NEEDS-HUMAN):**
- `state.state()` now calls `unfinished.found()` on every call, through `hold.held` (`template/src/pdca_harness/state.py:522`, `template/src/pdca_harness/hold.py:542`). Two costs follow:
  - **Every bundle, every call:** a `listdir` of `.unfinished-beats/` and two `realpath(strict=True)` walks (`unfinished.py:280-285`, `:266-268`). Once a gate run has happened, that directory stays for good, and it gains a `.lock` and a `.settling` file for every bundle ever gated, since lock files are never deleted (`unfinished.py:52-53`). `_left` uses the `listdir` only to tell that the directory is there and readable. One `os.scandir` that reads a single entry, or `os.access(..., R_OK|X_OK)` after an `lstat`, would avoid reading a directory that keeps growing.
  - **A bundle with a leftover record that holds nothing:** every `state()` call redoes the whole `_compare` until the next write removes the record. That compare is a recursive `do_safety._fingerprint` with a sha256 of every owned file (`unfinished.py:207-230`). `cli._status` (`cli.py:1123`) and the flow's pass loops call `state()` many times.

  Both costs are correct and fail closed, so this belongs in a follow-up issue, not a change to this PR.
- `before_session` finds bundles by record file name alone (`unfinished.py:288-296`). Two kinds of record map to the wrong bundle path, so they are never cleared before a CSV Plan session: a record of `completed/<name>`, which maps to the active `<name>`, and a record of a bundle whose name is longer than 100 characters, which `_stem` cuts short (`unfinished.py:254-259`). This is on the safe side, since the bundle can only end up held, never released. The docstring says so for long names. A small key file beside each record would remove the guess, which is enough for a follow-up issue.

The diff has no correctness finding that needs fixing in this PR.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm merged-history coverage for `cli.py`, `drive_claim.py`, `leaves.py` and `sources.py` so earlier decisions on those paths are accounted for. The brief records a path-based closed/rejected search and names merged results for seven other driver files. The review checkout contains only the synthetic base snapshot (`brief.md:63`).
- [ ] C5 Causal adequacy — Keep earlier recovery records intact when batch settlement refuses under criterion (h). The independently rerun permission-loss case confirms the first record is gone when the second removal fails and rollback cannot write the first back (`template/src/pdca_harness/unfinished.py:718`, `template/src/pdca_harness/unfinished.py:735`, `template/tests/test_unfinished_gate_run.py:2542`).
- [ ] T5 Judgment — Validate every seed source before settling any record or creating a bundle. In a local `flow --from-briefs` run with a valid `7.md` and a directory at `8.md`, the command exited 1 after removing both records, seeding issue 7 and creating an empty issue 8 directory (`template/src/pdca_harness/cli.py:683`, `template/src/pdca_harness/cli.py:690`).
- [ ] Validation — fitness-to-purpose — Decide whether the recovery instructions give operators enough information to release a held bundle safely. An old row can still write after SIGKILL, and deleting the record accepts the files as they stand, including edits the record cannot attribute (`docs/05-check.md:719`, `docs/05-check.md:731`, `docs/05-check.md:734`).
- [ ] **A clean gate run is refused, and its bundle held, when the brief's test path is a directory** (`template/src/pdca_harness/gates.py:1244`, `:1296`).
- [ ] **A refused run can say an entry "could NOT be put back" and still leave no hold, when the row swapped it for a hard link to an identical copy** (`template/src/pdca_harness/gates.py:1360`, `template/src/pdca_harness/unfinished.py:150`).
- [ ] size backstop — this slice is behaving oversized: patch is 277 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Keep the design and the slice whole; start from this attempt's patch. Change only the points below, each with a test; the tests for 1 and 3 must fail on this attempt's patch. 1. A clean gate run is refused and its bundle held when the brief's test path is a directory (`- **Test file:** MyApp.Tests/`) and a row writes inside it, as a test runner does (`gates.py:1242-1244`, `rest` in `_Watch.arm`). Reproduced: `pdca gates 7` exits 1, `["MyApp.Tests"] changed`, HELD, record left; without the patch it exits 0 and reads CHECKED. This breaks criterion (g). Cause: the record digests everything under the directory (`do_safety._fingerprint`), but the run's own comparison (`_survey`) looks only at the directory itself. Record such a directory by its kind only, so the two agree. Test a run that ends normally (no record, CHECKED) and a SIGKILLed one (reads BUILT, not HELD). A directory swapped for a link or a file must still hold. 2. AI-decided: a link that stood in the bundle before the run (a test file, or an owned entry such as `notes.json`) keeps its content digest in the record, so a row that changes the link's target still gets the bundle held, although `_survey` sees no change there. This is what the patch does now; add a test that pins it. 3. The HELD line (`unfinished.py:855`, `_line`) names the ways out, but not that the row the killed driver had started can still be running and write to the bundle. Have it say to make sure that row has ended before releasing the bundle or re-running, as docs 05 and 11 and `edit_line` already do. Keep it one line. Do not change: comparison by content and kind, not inode (so an entry over the hold caps that was swapped for a hard link to an identical copy leaves no hold), or the batch rollback in `settle_all`. A `--from-briefs` seed that is a directory crashes the same way without the patch: not in this slice.
- By / date: Eduard Ralph / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 12 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

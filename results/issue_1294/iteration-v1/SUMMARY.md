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

Review #1294: preserve unfinished gate evidence across driver death so changed bundles read HELD and clean bundles can resume.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior-art coverage for the affected paths omitted from the merged-history list, including `cli.py`, `leaves.py` and `sources.py`, and the path coverage of the closed-PR search. The brief records a by-path search, and the one-commit target has no remote or PR history to verify those gaps (`brief.md:63`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, a fresh process read COMPLETE where the test expected HELD after the driver was killed. Both the original run and the CHECKED rerun reproduced the defect (`template/tests/test_unfinished_gate_run.py:454`, `template/tests/test_unfinished_gate_run.py:457`). |
| C3 Change | NEEDS-HUMAN | Decide whether cleanup should settle unfinished gate records in this slice. Its discontinue action removed a clean leftover record in a local run, and the brief assigns cleanup to a later slice (`brief.md:24`, `template/src/pdca_harness/cleanup.py:166`, `template/src/pdca_harness/signoff.py:525`). |
| C4 Verification (red→green) | PASS | The independent stash/pop run went from 95 assertion failures across 61 tests to all 61 passing as a non-root user, including the permission cases. The frozen gate shows the same counts (`template/tests/test_unfinished_gate_run.py:573`, `gate-logs/C4-verify.log:13`, `gate-logs/C4-verify.log:1260`). |
| C5 Causal adequacy | PASS | The interrupted comparison survives the driver's death in both Check modes, and the independent tests confirm that a surviving row cannot keep the window marked live. This addresses the lost comparison at its source (`template/src/pdca_harness/gates.py:1268`, `template/tests/test_unfinished_gate_run.py:480`, `template/tests/test_unfinished_gate_run.py:1279`). |
| T1 Structure | PASS | Gate execution and the decision to hold remain deterministic, the ignore rule ships with the template, and regression coverage is additive (`template/src/pdca_harness/gates.py:1268`, `template/.gitignore.jinja:55`, `template/tests/test_unfinished_gate_run.py:442`). |
| T2 Shape | PASS | Reran lint, the 82-page render and site link audit, and the base workflow's link and ADR checkers. All passed, with 763 relative links and 19 ADRs checked. The frozen runs show clean lint and render audits (`docs/design/adr/README.md:82`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | PASS | Independently reran 161 adjacent driver tests and confirmed the new suite imports the target's production package. Full-suite evidence comes from the frozen run, which reports 62 root tests and 4,458 offline driver tests with five skips (`template/tests/test_unfinished_gate_run.py:48`, `gate-logs/C5-prod-path.log:10`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3891`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The contribution gate defers the substantive audit to its required publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the named `flow --from-briefs` intake consistent on refusal. With issue 7 held by its interrupted record after its symlink target moved, `flow 6 7 --from-briefs` exited 1 but left issue 6's new brief on disk because each seed is written before the next hold is checked (`template/src/pdca_harness/cli.py:684`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the host-local hold and operator recovery steps meet the first slice's needs given that the operator must confirm any surviving gate process has ended before retrying and #1289 remains open (`docs/05-check.md:674`, `docs/11-troubleshooting.md:60`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1294 (advisory)

The core claim stands: I could not make a planted file read as evidence after a killed driver.
I did find two ordinary paths, unaffected before the patch, where a killed gate run that planted
**nothing** now ends in `HELD`. Both were run on the patched and the unpatched tree.

## Findings

- NEEDS-HUMAN [human] — `template/src/pdca_harness/cli.py:1620`, `docs/11-troubleshooting.md:80`: **following the documented accept steps after a killed `pdca gates` holds the bundle.**
  - Steps: a bundle at AWAITING_SIGNOFF, `pdca gates 7` SIGKILLed with nothing planted. `pdca status` still shows AWAITING_SIGNOFF.
    1. `pdca signoff 7 --accept` is refused by C6, which lists the open §6 row. The record stays, as criterion (h) wants.
    2. The human ticks that box in `SUMMARY.md`, as the docs say, and accepts again. The result is exit 1 and `HELD`: "gate rows ran on it … `["SUMMARY.md"] changed`".
    3. Taking the line's first way out ("restore what changed") undoes the tick, so C6 refuses again. Only deleting the record gets out.
  - On the unpatched tree step 2 exits 0 and reads COMPLETE. Criterion (b) says such a bundle resumes through `signoff` as it does today.
  - `test_an_accept_that_c6_lets_through_does_so_too` (`template/tests/test_unfinished_gate_run.py:810`) ticks the boxes *before* the kill, so it misses this order.
  - The same happens when a human edits `brief.md` of a PLANNED bundle after a killed `pdca gates`. ADR-0026 (`docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:90`) admits that only for a killed Do, "once #1295 is built".
  - Why a human: the record cannot tell the operator's tick from one a surviving row made, so this is a safety trade-off. Either accept it, and have the held line, docs 05/11 and the ADR say that your own edit can be the cause and that deleting the record is then the way out; or change the design, for example by having `status` or the C6 refusal mention the leftover record.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:5416`: **the CSV batch's Plan session starts without settling a leftover record, so what the planner writes is taken for a row's.**
  - Failing case: a PLANNED bundle 7, `pdca gates 7` SIGKILLed with nothing planted, then `pdca flow --from-csv x.csv --no-publish` with a planner that revises `issue_7/brief.md`. The bundle reads `HELD` (`["brief.md"] changed`) and is not driven. On the unpatched tree the same command takes it to COMPLETE.
  - Second case, run on the patched tree only: remove a held bundle, then let the CSV planner author `issue_7` again. The new bundle is held against the old one's record.
  - The two sibling Plan paths are guarded: `flow.py:5592` for listed ids, and `leaves.py:1864` for the single-issue flow. Only `do_plan_batch` with no ids is not.
  - Suggested fix: before that session, remove the leftover records that hold nothing, as is done before a sign-off session, and add a test for this path.

## Notes (no action needed on their own)

- **Test gaps, low severity.** Three mutants pass all 61 new tests:
  - the settling command takes an exclusive lock instead of a shared one (`unfinished.py:391`), although the `_leftover` docstring says why it must be shared;
  - the guard in `sources.clear_resolved_marker` is removed (`sources.py:196`; no new test covers a RESOLVED bundle);
  - the HELD check in `_unpark` is removed (`flow.py:710`).
- **Docs nit.** `docs/09-configuration-reference.md:37` does not list `.unfinished-beats/` under `bundle_root`, while the `process_dir` row below it lists its runtime directories.

## Attempted and not refuted

- **Red→green (C4).** Re-run on scratch copies: 61 of 61 pass with the fix, and 60 of 61 fail without it. The tests for (a), (c), (d) and (e) fail on behaviour (`'COMPLETE' != 'HELD'`, `'BUILT' != 'HELD'`), not on load. They run the real CLI in child processes that are really killed, so this is the production path. Many other red results only say that no record exists on the old tree, so they show the mechanism is absent, not a defect.
- **The lost hold (`os.path.lexists`).** Putting it back in `_absent` (`unfinished.py:114`) alone passes the tests, because the strict path lookup at `unfinished.py:127` catches the same case. With both weakened, the shut-archive test fails, so this is overlap and not a gap.
- **Races.** Seven other mutants were all caught: judging under the lock, re-reading the record, the re-check before replacing it, the settle marker, the dependency verdict, the moved-bundle case and the single-issue Plan guard. 12 gate runs beside a constantly polling reader gave no false refusal.
- **Driver writes that skip the settle step.** I planted clean leftover records at each command entry across the 4458-test suite and traced writes to bundle files. The only unsettled ones came from `split.accept` (`split.py:885`), which the brief leaves to a later slice. Limits: 388 tests fail under this injection, so code after those points was exercised less. From the samples and the write trace I put that down to tests writing bundle files themselves, but I did not check each one. Writes by leaf subprocesses are not traced; the second finding is one of those.
- **T3 suite.** Not re-run as a plain suite; I relied on `gate-logs/T3-suite.log` (62 and 4458 tests, OK).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1294 (unfinished gate run holds the bundle)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Lines are cited on the patched tree at `$PDCA_TARGET`. Every gate passed (C4 red→green, T3 suite, host CI docs). I read the new module `unfinished.py` in full, its two `_Watch` call sites (`run_gates`, `run_settled`), the new `before_write`/`may_write` call sites in `driver`, `signoff`, `autoiterate`, `flow` and `cli`, and the list of tests.

**Overall:** I found no P1 or P2 correctness defect. The things the brief calls out are handled:
- Only `FileNotFoundError` counts as absent (`unfinished.py:114-120`, `:163-168`). `lexists` is gone.
- Every name is listed; nothing caps the list (`unfinished.py:653-662`).
- The new record replaces the leftover in one step, after the leftover is judged under the lock (`unfinished.py:509-519`).
- If only some of a window's records are written, they are all undone (`unfinished.py:522-532`).
- A record that a row deleted or rewrote is written again (`unfinished.py:480-496`).
- The lock handle is not inherited by rows: Python's default is non-inheritable fds.

I checked the new `Unsettled` raise in `signoff.record`, which is shared with the out-of-scope `cleanup._discontinue` (`cleanup.py:166`). It is caught by the row isolation at `cleanup.py:668`, so it is not an uncaught traceback.

## Findings

- NEEDS-HUMAN [impl] — **A `TypeError` from anywhere in the judgment makes the bundle read as not held** (`template/src/pdca_harness/unfinished.py:418-419`). `found()` catches `TypeError` → `None` ("no path, so no bundle") around the whole loop: `_left`, `_records`, `_judge`, `_live`/`_try_lock`. The only `TypeError` that branch exists for is `_split(d)` on a non-path `d` (`:413`). A `TypeError` raised by any helper is silently read as "not held" for every reader (`hold.held` at `hold.py:542`, so `state.state` at `state.py:522`). That breaks the rubric's "a state check fails closed" and the module's own rule that what cannot be told is held (`unfinished.py:44-46`). Fix: catch `TypeError` only around the `_split(d)` call, and let everything else fall through to the `Held(where, [], …)` branch at `:420-421`. P3.

- NEEDS-HUMAN [impl] — **One refusal stops `--from-briefs` halfway through seeding** (`template/src/pdca_harness/cli.py:684-685`). `may_write` → `return 1` runs inside the seeding loop. Ids before it are already seeded (`d.mkdir` + brief copy, `:686-687`) and ids after it are not. The rest of the loop skips a bad id with `continue` (`:682-683`). This is the rubric's "partial state on failure" class: check every id first (`unfinished.stop_line` changes nothing) and only then make bundles, or skip the one id as the loop does for a missing brief. Re-running is safe because existing bundles are skipped at `:678-679`, so this is P3.

- **Efficiency: every state read now lists a directory that only grows** (`template/src/pdca_harness/unfinished.py:238-243`). `found()` now runs on every `state.state` call, through `hold.held` (`hold.py:542`). In `pdca status` and the flow pass loops that is many calls per bundle. Once any gate has run under a root, `_left` calls `os.listdir(<root>/.unfinished-beats)` on each call, but only to check that the directory exists. That directory gains a `.lock` per bundle ever gated and is never cleaned (`unfinished.py:42`, "the lock file is never deleted"), so each state read gets slower as the instance ages. On top of that, `_records` does three `realpath(strict=True)` calls and opens the record. If the "unreadable directory is held" rule needs to be kept, a cheaper `os.stat` plus an `os.access(R_OK)` check does the same job without listing. Advisory, not blocking.

- **Efficiency: the record is rewritten with an fsync even when nothing changes** (`template/src/pdca_harness/unfinished.py:399-405`). `_leave_out` always rewrites and fsyncs the record, even when `names` are already in `left_out`. `flow._drive_and_act` calls it for every runnable bundle with a leftover record on every wave (`flow.py:5038-5039`), so the same bytes get written again each wave. Return early when `set(names) <= set(rec["left_out"])`. Advisory.

- **Simplification: the gate-run intake judges the record twice** (`template/src/pdca_harness/gates.py:243` and `:247`). `stop_line(d)` runs at `:243`, and then `settle(d, only=…)` runs `stop_line(d)` again first thing (`unfinished.py:601`). The first call is there on purpose, so the refusal comes before `_refuse_leftovers`; the cost is one extra judgment per gate run. Leave it, or add a comment that the repeat is deliberate. No action needed.

Nothing else on either lens. I found no reuse miss: `unfinished.py` builds on `worktree._small_file`, `worktree._lock_file`, `drive_claim._contended` and `do_safety._fingerprint` rather than copying them.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior-art coverage for the affected paths omitted from the merged-history list, including `cli.py`, `leaves.py` and `sources.py`, and the path coverage of the closed-PR search. The brief records a by-path search, and the one-commit target has no remote or PR history to verify those gaps (`brief.md:63`).
- [ ] C3 Change — Decide whether cleanup should settle unfinished gate records in this slice. Its discontinue action removed a clean leftover record in a local run, and the brief assigns cleanup to a later slice (`brief.md:24`, `template/src/pdca_harness/cleanup.py:166`, `template/src/pdca_harness/signoff.py:525`).
- [ ] T5 Judgment — Make the named `flow --from-briefs` intake consistent on refusal. With issue 7 held by its interrupted record after its symlink target moved, `flow 6 7 --from-briefs` exited 1 but left issue 6's new brief on disk because each seed is written before the next hold is checked (`template/src/pdca_harness/cli.py:684`).
- [ ] Validation — fitness-to-purpose — Decide whether the host-local hold and operator recovery steps meet the first slice's needs given that the operator must confirm any surviving gate process has ended before retrying and #1289 remains open (`docs/05-check.md:674`, `docs/11-troubleshooting.md:60`).
- [ ] `template/src/pdca_harness/cli.py:1620`, `docs/11-troubleshooting.md:80`: **following the documented accept steps after a killed `pdca gates` holds the bundle.**
- [ ] `template/src/pdca_harness/flow.py:5416`: **the CSV batch's Plan session starts without settling a leftover record, so what the planner writes is taken for a row's.**
- [ ] **A `TypeError` from anywhere in the judgment makes the bundle read as not held** (`template/src/pdca_harness/unfinished.py:418-419`). `found()` catches `TypeError` → `None` ("no path, so no bundle") around the whole loop: `_left`, `_records`, `_judge`, `_live`/`_try_lock`. The only `TypeError` that branch exists for is `_split(d)` on a non-path `d` (`:413`). A `TypeError` raised by any helper is silently read as "not held" for every reader (`hold.held` at `hold.py:542`, so `state.state` at `state.py:522`). That breaks the rubric's "a state check fails closed" and the module's own rule that what cannot be told is held (`unfinished.py:44-46`). Fix: catch `TypeError` only around the `_split(d)` call, and let everything else fall through to the `Held(where, [], …)` branch at `:420-421`. P3.
- [ ] **One refusal stops `--from-briefs` halfway through seeding** (`template/src/pdca_harness/cli.py:684-685`). `may_write` → `return 1` runs inside the seeding loop. Ids before it are already seeded (`d.mkdir` + brief copy, `:686-687`) and ids after it are not. The rest of the loop skips a bad id with `continue` (`:682-683`). This is the rubric's "partial state on failure" class: check every id first (`unfinished.stop_line` changes nothing) and only then make bundles, or skip the one id as the loop does for a missing brief. Re-running is safe because existing bundles are skipped at `:678-679`, so this is P3.
- [ ] **What the out-of-scope readers of `hold.held` do with a bundle the record holds is unsaid.** Today `hold.held` answers "not held" outside a run (`hold.py:520-524`). Once it answers from the record, these callers change in this slice with no line saying they should:
- [ ] **This slice's edges for a record-held bundle are unsaid: are they read from the brief as it stands on disk?** `hold.scheduled_conflicts` and `hold.scheduled_deps` (`hold.py:~556` on) give the scheduled edges only when `run.cause(d)` holds the bundle. Otherwise they answer None, meaning "read its brief". Per the `hold.py` docstring (`:39-42`), this exists so that a held bundle's "Conflicts with" and prerequisite edges are "never the held brief as re-read". A bundle held only by the record is not in `run`. So `waves` will read its `brief.md` as it stands, which may be a file a row planted (if the comparison covers `brief.md`). The brief puts "how `flow` treats named and unnamed held bundles; dependents' lines" out of scope. Unlike the post-accept commands, though, it does not state the interim behaviour as a known gap. Say which: re-read as today (known, closed by slice N), or treated as `ANY` (a conflict with everything).
- [ ] **The worktree of a bundle the record holds: kept or swept?** `sweep._left_for_sweep` returns at once when `not hold.holding()` (`sweep.py:239`). The brief's own Facts say `hold.holding()` "do[es] not see the record". So the end-of-run sweep, and `pdca sweep` itself, treat the lane of a bundle the record holds as sweepable. Today that lane is left "for `pdca sweep`, once … checked by hand" (`sweep.py:250-251`). The killed driver's gate rows may have run in that lane. Whether it is evidence the operator needs to release the hold is not said. Nor is it listed as out of scope.
- [ ] **A held bundle moved inside the bundle root loses its hold.** The record is "keyed by the bundle's path relative to that root". The brief also has the case "*No bundle at the record's path* → nothing to hold". Put together: moving `issue_7` to `completed/issue_7` (the manual archive convention, `cleanup.py:588-604`) leaves the record at a key with no bundle. The moved bundle has no record, so a planted `COMPLETE` reads `COMPLETE` again. The target already treats both paths as the same bundle (`hold._keys`, `hold.py:~122`: "the active bundle and the archived one"). (h) covers renaming the instance and swapping in a link, but not this move. Say whether the record answers for both keys of an id, or that moving a held bundle is unsupported, with a test or a doc line.
- [ ] **The tracker record is missing from the inputs.** My cwd has no `notes.json` or `sources/`, and no `dependency-state.json`. I could not check the problem statement, the "first of four slices of #1287" split, the human agreement with #982 dated 2026-12-26, or the Supersedes note on #1287's "Done when" 2 against the thread. The brief gives these as settled. I only checked the root cause against the code: an in-memory `_Watch` at `gates.py:1167`, used at `:251` and `:339`, and `hold.py:46-51` ("nothing of it is kept … on disk"). Those lines support the framing.
- [ ] **A hidden second set of call sites: sessions starting is in Cases but out of Scope and has no criterion.** The Cases say that before a builder, sizer or sign-off session starts, a leftover record that holds nothing is "removed first, like before any write". That means editing the Do, sizer and sign-off session launch paths. The Scope line puts "the Do and sizer windows; the sign-off session's window" out of scope, and its in-scope list (`run`, `gates`, `signoff`, `status`, the driver's beats, `flow`'s writes) does not name these launch points. No criterion (a)–(i) tests a session start over a clean leftover record. (b) only covers `run`/`gates`/`signoff`/`flow` "up to the accept". The planner should either name the launch points in scope and add a criterion, or drop the case.
- [ ] **A design element no criterion can test (NFS `flock` emulation).** The Design says "Where `flock` is emulated per process (NFS) a run cannot see its own lock, so it also knows its own windows." (`drive_claim.py:33` documents the same hazard.) Falsifiability is "Offline, on Linux with Python alone", and no criterion exercises an emulated lock. That code path would ship with no red→green test. The planner should name a test seam (for example an injected lock function) and add it to (g), or move NFS out of scope.
- [ ] **The race in (h) has no deterministic method.** "A window that closes with changes outstanding while another command is settling the record still holds the bundle" depends on two processes interleaving. The Design names "a capped loop that ends in 'held'", but the criterion does not say how the test forces the interleaving (a hook, a barrier, a paused child). Without that, the leg either passes by timing luck or gets dropped. The brief should name the synchronisation point, as (g) does ("the test keeps the row waiting until after the read").
- [ ] **A contract comment the brief changes is not in scope.** `state.py:31-33` says `HELD` is "Never read off files: what a `pdca flow` run reads for a bundle it holds because a Do of that run named it … Nothing of it is opened." After this slice `state.state` returns `HELD` from an on-disk record outside any run. The brief lists `hold.py`'s docstring (`:46-51`) as a contract to rewrite but not this comment. `hold.py:49-50` ("Outside a run every function here answers 'not held'") also becomes false, and it sits inside the cited range, so it is covered.
- [ ] **The ADR decides for slices this one does not build.** "It records the decision for all four windows and says which slice brings each." Writing the Do/sizer/sign-off-session decision into ADR-0026 now commits the next three slices, and puts it in front of this review, with no code behind it. The brief also edits ADR-0025 ("Supersedes (1)"). The human should confirm that one ADR for all four slices is wanted rather than an ADR scoped to the gate window. Together with nine criteria, four docs and a new module, this slice is already at the edge of "one logical fix".
- [ ] **The reuse base and the branch target differ, and `leaves.py` is unclear.** The target is `main`, but the reuse patch "applies on `4ce2f8c`", which includes PR 1291. PR 1291 is still open and changes `leaves.py`. The Ordering note says #982 shares `leaves.py` "with these slices", yet this slice's scope never names `leaves.py`, while `flow.py:130` (in scope) uses `leaves.SIGNOFF_DECISION`. If the v2 hunks for this scope touch `leaves.py`, they may not apply on bare `main` while 1291 is open. The brief should say whether this slice touches `leaves.py` and whether Do must rebase the v2 hunks onto `main`.
- [ ] **A small inconsistency in the scope wording.** The Scope says "the intake and the writes of … (`pdca run`, `gates`, `signoff`, `status`, …)", but the Design says "Asking changes nothing", and `status` only asks. If `status` is listed so it can show `HELD`, the brief should say that, so Do does not give `status` the remove-before-write step.
- [ ] size backstop — this slice is behaving oversized: patch is 189 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Keep the design and the slice whole; the core protection works. Start from this attempt's patch and change only the four points below, each with a test that fails on this attempt's patch. 1. Ticking §6 after a killed `pdca gates` holds the bundle (`cli.py:1620`, `docs/11-troubleshooting.md:80`). Reproduced: bundle at AWAITING_SIGNOFF, `pdca gates 7` SIGKILLed with nothing planted, `signoff --accept` refused by C6, human ticks the boxes in SUMMARY.md, accepts again: exit 1, HELD, `["SUMMARY.md"] changed`. Restoring the file undoes the tick, so only deleting the record gets out. Keep the hold, as the driver cannot tell a human's edit from a row's, and keep the record on a refusal (criterion (h)). But the C6 refusal must name the leftover record and say what to do about it before SUMMARY.md is edited, and the held line, docs 05 and 11 and ADR-0026 must say that the operator's own edit (SUMMARY.md, or brief.md of a PLANNED bundle) can be the cause, and that deleting the record is then the way out. `test_an_accept_that_c6_lets_through_does_so_too` ticks before the kill, so it misses this order. 2. The CSV batch's Plan session starts without settling a leftover record (`flow.py:5416`, `leaves.do_plan_batch` with no ids). Reproduced: PLANNED bundle, `pdca gates 7` SIGKILLed with nothing planted, `pdca flow --from-csv x.csv --no-publish` with a planner that revises brief.md: the bundle reads HELD and is not driven, against criterion (b). This session start is in scope although the brief's list of launch points omits it. Remove the leftover records that hold nothing before that session, as is done before a sign-off session. Cover also a bundle that was removed and is authored again by the CSV planner. 3. `unfinished.found()` catches `TypeError` around the whole judgment and answers "not held" (`unfinished.py:418-419`). Catch it only around `_split(d)` on a non-path; any other must end in the held answer, as every other exception does. 4. `flow --from-briefs` returns in the middle of its seeding loop when one id is refused (`cli.py:684-685`), so ids before it are seeded and ids after it are not. Check every id first, without changing anything, and only then make bundles.
- By / date: Eduard Ralph / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 12 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

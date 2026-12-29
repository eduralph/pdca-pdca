# Design proposal — issue 1287 / unfinished-beat-holds-the-bundle

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file.
> Keep the `- **Label:** value` shape: the driver parses it. Paths are in
> eduralph/pdca-harness, read at `origin/main` @ `02a45db`; bare `*.py` names are under
> `template/src/pdca_harness/`.

- **Slug:** unfinished-beat-holds-the-bundle
- **Kind:** enhancement (design proposal)
- **Goal:** When the driver dies, or cannot undo a change, while a builder, a sizer, a gate row or a sign-off session can write the bundle, a later command does not take what they left for evidence. The bundle reads `HELD`, and the operator is told which files differ and how to release it.
- **Defect:** The driver compares the bundle before and after each of those processes, in memory only (`leaves.py:5691-5695` Do, `:2754` sizer, `gates._Watch` `gates.py:1167`, `flow._signoff_before` `flow.py:155`). Kill the driver in between and nothing on disk says a comparison was owed: the next command reads the planted files as state. The same holds after a refusal that names a change it could not put back.
- **Success criterion:** In the new test file, with the driver a child process that is really killed (SIGKILL):
  - (a) **Gate run:** a row plants `check-gates.json` and an accepted `SUMMARY.md`, then the driver is killed. In a new process `state.state` gives `HELD`, a command that would drive the bundle names both files on stderr, and nothing is run, published or removed. The same for a re-run at CHECKED, where a record already stood and only `SUMMARY.md` was planted, and for the settled round (`gates.run_settled`), killed while an owed row runs.
  - (b) **Do, sizer and sign-off:** the same for a builder that plants `patch.diff` and later evidence, for a sizer that does, and for a session that writes `- Outcome: accepted` in §9.
  - (c) **Nothing planted:** a driver killed in each of the four windows leaves a bundle that reads and resumes as it does today, and no record once a command has driven it on.
  - (d) **Seen but not put back:** after a gate run refused with an entry left changed (over the hold caps), a later process reads `HELD` and names it. The same after a Do refused with a planted file it could not take out, and after a sign-off that ended `UNRESTORED`, which today holds for that run only. The sizer shares Do's put-back code and needs no leg of its own.
  - (e) **Every way in:** on such a bundle `pdca run`, `flow`, `gates`, `signoff` (each outcome) and `publish` change nothing in it and say why; `pdca status` shows `HELD`. A bundle the operator named makes the command exit non-zero, and `flow` then drives nothing; one reached without being named (a CSV batch, an adopted child, a prerequisite) is skipped with the line. That is the drive claim's rule (`drive_claim.py` docstring, `cli.py:645-664`). A dependent is not built, and its "not ready" line (`flow.py:1669`) says the prerequisite is held and names the record. The root scans leave the bundle out, and the merge-mode and none-mode base guards refuse while one stands under the root.
  - (f) **Release:** once the named files are put right, or the record is deleted, the bundle reads as its files say.
  - (g) A run that ends normally leaves no record, and a bundle whose window is open in a LIVE run reads as today, from that run and from another shell.
  - (h) **Old tests:** an assertion that exists today changes only where a Case below requires it. The known ones are under *Existing tests this changes*, with their new reading.

  (a), (b), (d) and (e) fail on the unpatched tree.
- **Falsifiability:** Offline, on Linux with Python alone. Reproduced at Plan on `02a45db`: both cases of (a) read `COMPLETE` in the next process. The Do and sign-off cases of (b) were not run; `docs/04-do.md:1110-1113` and ADR-0025's last paragraph document them. The test imports only modules that exist today, so C4's red leg fails on assertions, not on load. `tests/test_gate_provenance.py` has the fixture for planting from a row.
- **Invariant to restore:** Between the moment a process that is not the driver can write a bundle and the driver's own comparison afterwards, the bundle's files are not evidence, in this run or any later one, until that comparison is made and clean. Source (internal): `state.EVIDENCE_OWNERS` ("counts as evidence only if the beat that owns it wrote it", #854, #909); ADR-0025; #933, which keeps such a record for a checkout.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** 982, 1129
- **Ordering note:** 982 shares `leaves.py`, docs 05 and architecture 08 and 10; 1129 shares `docs/04-do.md` and perhaps `do_safety.py`. Neither builds on this. The sizer rates this `oversized` (score 9); the human agreed at Plan to keep it whole. It is already the issue cut down. It keeps the part where a window was left open and leaves out the write made AFTER the last comparison (see Not in this slice). It is not cut further by beat, because the four windows share one record and one reader, and a reader that knew only some of them would call the others clean.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** An on-disk record that such a window is open, for the four windows the driver already compares (a gate run is both `_Watch` sites, `run_gates` `gates.py:251` and `run_settled` `:339`; a sign-off is the single session and the batch chunk, `flow.py:854` and `:4432`); the one answer to "is this bundle held" reading it; the refusals and lines that follow; `hold.py`'s module docstring, whose contract this changes (`:44-49`: a hold lives as long as the run, nothing is kept on disk, a later command reads the files as they stand); the docs under Impact. / out of scope: what each comparison looks at, and its put-backs; a write after the last comparison; writes into another bundle; who approved a tick or decision; confining gate rows; `publish.json` and the publisher session (#933); a signal handler; #1132's marker; #1281's wording fixes.
- **Cases:**
  - *No record* (never one, an older harness, a clone) → as today.
  - *Record, its window still open in a live run* → as today. What counts is the window, not the run: once the comparison is over and not everything is back, the bundle is held for every reader, that same run included. Two readers asking at the same moment must not take each other for that run. The proof of life must not pass to a row's or builder's own process, which can outlive the driver.
  - *Record, its window no longer open in a live run, nothing differs* → not held. Asking changes nothing: `hold.py` promises that a query has no side effect and prints nothing, and `pdca status` only reads. The first command that goes on to write to the bundle removes the record before that write, so the driver's own later files are never compared with it. If it cannot be removed, that command stops.
  - *The same, something differs* → `HELD`, naming each file.
  - *Compared by content and kind*, not inode or time: a file the human restored is equal.
  - *Files the driver itself writes in the window* (its logs and ledgers) → left out, exactly as the live comparison leaves them out.
  - *Sign-off* → §9 only, as `flow._put_back_signoff` judges it. `PUT_BACK` and `REASSEMBLE` close the window and no record is left: with `SUMMARY.md` moved aside, no §9 is there to believe, and the same run goes on to reassemble. That holds even when `signoff-decision` could not be removed, which is no reason to hold today either (`flow.py:222-223`). `UNRESTORED` keeps the record. A killed session that left no `SUMMARY.md` is not held. §6 ticks, notes and a `signoff-decision` from a killed session stay, as today.
  - *`brief.md` edited by the human after a killed Do* → held, naming it: it cannot be told from the builder's edit. Deleting the record accepts it.
  - *Killed while Do copies its own accepted output in* → may be held, naming those files; never believed half-copied.
  - *Refused or interrupted, everything put back* → no record left. *Not all put back, bundle moved or unlistable* → the record stays.
  - *A refused Do that leaves a planted Check or sign-off file in place on purpose* (architecture 10, Q8) → the record stays, so the bundle reads `HELD` where today it can read `COMPLETE`. Moving the file out releases it. See *Existing tests this changes*.
  - *Batch sign-off* → one record for each bundle in the session. One whose record cannot be written is left out of the session with a line; the others go on.
  - *Held by the run and by the record* → the run's own cause is reported, as today, and its line is not printed twice.
  - *Dependents and `Conflicts with` partners* → a record's hold does not spread as a run's does (`held with`). A dependent waits because its prerequisite is not `COMPLETE`; a partner is unaffected.
  - *The bundle is moved by the driver* (archive, cleanup) *with a leftover record that shows no difference* → the move is a write, so the record is removed first.
  - *No bundle at the record's path* (deleted or moved by hand) → nothing to hold. A driver command that makes a bundle there removes the record first. If a hand or a Plan session made it, it is held, naming the files, until the record is deleted: it cannot be told from the old one. Moving a held bundle away by hand leaves its record behind, which releases it as deleting the record does; say so in the docs.
  - *The record cannot be written* → the process is not started; one line says why.
  - *The record cannot be read, or is of another version* → held.
  - *`completed/` archive, cleanup* → a held bundle is never archived or cleaned up.
  - *Unconfined builder's check of the bundle root (#1038)* → its own Do's record is not reported as a change.
  - **Fail-closed rule for anything not listed:** the bundle is held, and the line names the record.
- **Existing tests this changes** (found by reading, not by a run). Any other existing assertion that must change is listed in build-notes with the Case that requires it; without one it is a regression:
  - `template/tests/test_evidence_provenance.py:679-682` (`test_an_unwritable_bundle_is_named_as_not_to_be_trusted`): the state is `HELD`, not `COMPLETE`, and the line says the bundle reads `HELD`. It still names the files and still says not to trust them.
  - `template/tests/test_sizer_provenance.py:495` (the forged half of `test_a_bundle_sealed_where_the_driver_cannot_open_it…`): the line says the bundle reads `HELD`. The other half (`:497`, `PLANNED`) stays as it is: no file differs.
- **Facts for Do (found at Plan):**
  - Who must see the record, by reader. `hold.held`: yes. `hold.unheld` (the root scans, `leaves.py:1781`, `:7770`, `:7788`): yes, in a run and outside one; today it returns every path outside a run. The base guards (`publish.held_base_refusal`, `publish.py:1177`, asked from `:1199` and `:1329`): yes. They ask `hold.holding()`, which is empty outside a run, and the scan after it skips a held bundle's publish record, so a branch it produced would pass as a shared base. `hold.holding()` as the end-of-run sweep and the Act check use it (`sweep.py:239`, `flow.py:963`): no, they speak of what this run holds, and `act.frozen_bundles` already leaves out a bundle that reads `HELD`. `scheduled`, `scheduled_conflicts`, `scheduled_deps`: no, they give the edges a run scheduled.
  - `hold.held` returns a cause string from a fixed set (`hold.py:63-79`), and `hold.is_cause` (`:130`) keeps the flow report from reading such a bundle. The record needs a cause of its own there, and `is_cause` must know it. The list of files that differ comes from one reader of the record, which every line in (a), (d) and (e) uses. `pdca status` needs only the state.
  - `state.state(d)` takes no config and has about 100 callers. It asks `hold.held(d)` first, as do publish's and merged's record readers, the root scans and `flow._isolate`. Not every command asks before it acts: `pdca gates` and `pdca signoff` need checking for (e).
  - `hold.held` is asked inside the open window too, by the run that opened it. Where `flock` is emulated per process (NFS, see `drive_claim.py`'s docstring), a run cannot see its own lock, so it must also know its own windows.
  - The claude builder's seed denies writes to the bundle root and the instance root (`leaves.py:4503`, `:4515`).
- **External dependencies:** none
- **Test file:** template/tests/test_unfinished_beat_hold.py (new)
- **Citations expected:** Do must cite path:line on the target branch for every change. Peers to mirror, which Do may open: `checkout_baseline.py` (a record written before a session, kept when it ends badly, released by deleting it: `before_session` `:687`, `after_session` `:729`) and `drive_claim.py` (a lock the OS drops when the process dies).
- **Prior-art check (triage cycles):** By path, at Plan. Merged: `gates.py` `b1d28ef` (#909), `3480e0a`; `hold.py` `45d0335`, `4f7c2ab`; `state.py` `b24e05b`, `4f7c2ab`; `flow.py` `21e3391`, `3480e0a`. Each compares or holds within one run; none writes a record. Open PRs: none in the repository. Closed-unmerged on these paths: 1088, 983, 975, 967, 649, 648, 639, 638, none about this. #854's optional step 3 (a digest store) was never built.
- **Supersedes:** (1) ADR-0025's "not a side record that `state.state` consults", for this one record; ADR-0025 is still Proposed, so that sentence may be edited. ADR-0003 is Accepted and frozen (`docs-immutability`): it is NOT edited, and the new ADR adds to it, as ADR-0025 adds to ADR-0004. (2) The issue's "Done when" 2 (a write after the last comparison), which moves to #1289. To note on #1287 before publish.
- **Disposition hint:** new-feature

## Motivation

A bundle's state is its files, so whoever writes the files decides the state. Since #976, #909, #918 and #710 the driver undoes or refuses what a builder, a sizer, a gate row or a session wrote, but only if it lives to look. An out-of-memory kill or a closed terminal is ordinary, and afterwards a planted accept is published as if a human had given it.

## Design

**One record per open window.** Before the driver starts one of these processes, it writes a small file for the bundle: a format version, which window it is, and for each entry that window's comparison covers, its kind and a digest of its content (for sign-off, §9 as `_signoff_before` read it). It holds digests, not contents. The write is atomic, and it comes after the driver's own last write before the launch.

**Where.** `<bundle root>/.unfinished-beats/`, keyed by the bundle's resolved path. It lies outside every bundle, so a row that clears `$PDCA_BUNDLE` does not take it along, and it can be found from `d` alone. Gitignored in `template/.gitignore.jinja`, with a test that the pattern and the constant agree, as for `.publish-baselines/`.

**When it goes.** Once the comparison is done and either nothing differs or all of it is back, and before the driver writes that beat's own evidence. Otherwise it stays.

**Who reads it.** `hold.held(d)`, so every place that asks it today gets the answer, in a run and outside one; also `hold.unheld` and the base guards, which do not go through it (Facts for Do). With no record, it costs one failed lookup.

**What the operator sees.** One line per command that would drive the bundle: the bundle, the window that was left open, each file that differs, the record's path, and the two ways out: put the files right, or delete the record to accept the bundle as it stands. `pdca status` prints `HELD`.

## Alternatives considered

- **A digest of all evidence the driver writes (#854 step 3).** Covers late writes too, but every place the driver writes evidence (some 40) must update it, and it needs rules for a human's own edits and for bundles that have none. It can be built on this record later.
- **A marker inside the bundle.** The process being watched can delete it, by accident even.
- **A signal handler.** SIGKILL and the OOM killer run none.
- **Refuse on any leftover record, without comparing.** Simple, but every crash would then need a human, and ADR-0003 promises that a crash resumes.

## Impact & compatibility

- A bundle that read `COMPLETE` or `BUILT` after a killed driver can now read `HELD`. No setting, no migration: existing bundles have no record.
- **Accepted in the docs, not closed** (docs 05's list, `:654-674`): a row or session that writes into another bundle; who approved a tick or a decision; a gate row that finds and edits the record, since rows run unconfined as the driver's user.
- **Docs to update:** 04 (`:707-717`, `:1108-1113`), 05 (`:654-674`, items 1, 4, 5, 6 and 7), 08 (`status`, and the commands in (e)), 11 (an entry for `HELD`), and a line in 10.
- **Architecture:** 04 (`:18-21`), 08 (`:21-24`, `:236-238`), 09 (`:67`, `:130`) and 10 (Q1, R11) still say ownership is enforced around Do and the sizer only, and cite the closed #854. State what holds after this change, and what stays open. Three more become wrong with it: 06 §6.2 ("An interrupted run" resumes "every bundle from its files", steps 3 and 5 of "One Do", and "A held bundle", which knows only holds that end with the run), 10 Q4 and Q8, and the glossary's "Hold".
- **ADR:** a new 0026 from `docs/design/templates/adr.md`, status Proposed (only a maintainer accepts one), with its row in `docs/design/adr/README.md`; `.github/docs-check/adr_index.py` checks both. It says: a bundle's state is still a pure function of its files (ADR-0003); the record says only whether those files may be read as evidence yet, never which state they mean; and a crash stays resumable by re-running, except when a file changed in an open window, which a human must release. The record is local to one host, like a drive claim, and is no part of ADR-0022's flight claim. ADR-0025's "stay open" paragraph points to it.

## Not in this slice

**A write made after the driver's last comparison.** The driver already kills what is left of a row's process group (`progress.py:690`), and at Plan that stopped a plain background job and a `setsid` one. A process that forked twice into its own session got away and turned a CHECKED bundle `COMPLETE`. No window is open by then, so this record cannot see it. It needs the digest above, and is #1289. State it in docs 05 as open, naming #1289.

## Open questions

None. Settled with the human at Plan:

- ADR 0026 adds to ADR-0003 and does not supersede it; a record beside the bundle is wanted.
- The slice stays whole.
- A held bundle the operator names stops the whole `flow` run, and one held bundle makes the merge-mode and none-mode base guards refuse for the others (2026-12-26).
- The late write is #1289, so `Fixes #1287` does not lose it.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Plan review

Plan-review response: revised for `REASSEMBLE`, the settled round, (d)'s other windows, the batch chunk, dependents, named and unnamed ids, orphaned records, `hold.py`'s contract and its readers, the cause value, and the old tests. The review also showed that "its run alive" contradicted the restated tests, which read the state in the refusing process; it now says "its window still open".

Plan-review response: the ADR and the architecture pages stay in this patch. The issue's "Done when" 4 asks for the pages, and ADR-0025 says there is no such record, so without the new ADR the tree would contradict itself on merge. The human settled the size at Plan.

Plan-review response: the ids are confirmed. #1289 is open and carries "Done when" 2; 982 and 1129 are open and in this same run.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: The design stands (one record per window, compared on the next read, a lock as proof of life). Keep it. Rejected because the hold can still be lost, and the tests do not catch it. Change next: 1. Race in `unfinished.settle` (`unfinished.py:437-450`). It judges the record while the window is live, then takes the lock and unlinks the same bytes without judging again. If the window closes in between with changes outstanding, the hold is deleted: reproduced at sign-off, HELD became COMPLETE. Judge the record again under the lock, just before the unlink. Add a regression test for a live window that becomes a retained hold during `settle`. Also replace `settle`'s unbounded recursion with a loop capped like `_judge` (`_READ_AGAIN`), failing closed. 2. A command that refuses, or changes nothing, must not remove the record. `publish.py:187` settles before its not-COMPLETE guard (`:194`), and `pdca run` at AWAITING_SIGNOFF removes the record and writes nothing. Refuse on `stop_line` at intake, and call `settle` only just before the first write. Check every caller for this order: `cli.py` run, signoff (before the C6 refusal), revalidate and split, `publish.py`, `revert.py`. Test: kill `pdca gates` before its row plants, run a refused `publish`, let the row plant an accept; the bundle must read HELD. 3. Renaming or remounting the instance directory releases every hold (reproduced at sign-off, HELD became COMPLETE). Key the record by the bundle's path relative to the bundle root. This replaces "keyed by the bundle's resolved path" in the brief's Design. Give `leads_to` the same treatment, so a rename alone holds nothing that is otherwise unchanged. A bundle swapped for a link must still be held. Test both. 4. Tests that prove what they claim: - `test_the_row_that_outlives_the_driver_is_no_proof_that_it_lives` lets the row go before it reads the state. Keep the row waiting until after the read. It must fail when the lock handle is inherited by the row. - Add tests for: a record that a row deleted is written again (`_keep`); a bundle swapped for a link is held; `settle` before the first write in `merge.py`; the same in `cleanup.py`. 5. When only the unlink of a judged record failed, `do_safety.py` (after copy-in) and `gates.py` (`close`, `refused`) ignore what `Window.close()` returned and ask `settle`, which says the driver died and names the driver's own copied-in files as planted. Use `close()`'s result and say the true thing: judged clean, the record could not be removed, delete it. Settled by the human at sign-off; do not reopen: - A row that survives a killed driver and writes after a re-run has finished its own comparison belongs to #1289, not to this slice. But correct `docs/05-check.md:674-677`, which says the driver kills what is left of a row and only one that forked twice gets away: after a SIGKILL any plain row survives. State that as open, naming #1289, and tell the operator to make sure the old process has ended before re-running. - Permission bits stay out of the record. A change of mode alone that could not be put back does not hold the bundle: the brief's "Compared by content and kind" wins over (d). - Host-local holds, release by hand, a named held bundle stopping the whole `flow` run, and one held bundle making the base guards refuse for the others are all accepted. - The slice stays whole for one more round. If the next Check still finds defects in the shared core, the answer is `iterate-plan` with a split.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  The design stands (one record per window, compared on the next read, a lock as proof of life). Keep it. Rejected because the hold can still be lost, and the tests do not catch it. Change next:

  1. Race in `unfinished.settle` (`unfinished.py:437-450`). It judges the record while the window is live, then takes the lock and unlinks the same bytes without judging again. If the window closes in between with changes outstanding, the hold is deleted: reproduced at sign-off, HELD became COMPLETE. Judge the record again under the lock, just before the unlink. Add a regression test for a live window that becomes a retained hold during `settle`. Also replace `settle`'s unbounded recursion with a loop capped like `_judge` (`_READ_AGAIN`), failing closed.

  2. A command that refuses, or changes nothing, must not remove the record. `publish.py:187` settles before its not-COMPLETE guard (`:194`), and `pdca run` at AWAITING_SIGNOFF removes the record and writes nothing. Refuse on `stop_line` at intake, and call `settle` only just before the first write. Check every caller for this order: `cli.py` run, signoff (before the C6 refusal), revalidate and split, `publish.py`, `revert.py`. Test: kill `pdca gates` before its row plants, run a refused `publish`, let the row plant an accept; the bundle must read HELD.

  3. Renaming or remounting the instance directory releases every hold (reproduced at sign-off, HELD became COMPLETE). Key the record by the bundle's path relative to the bundle root. This replaces "keyed by the bundle's resolved path" in the brief's Design. Give `leads_to` the same treatment, so a rename alone holds nothing that is otherwise unchanged. A bundle swapped for a link must still be held. Test both.

  4. Tests that prove what they claim:
     - `test_the_row_that_outlives_the_driver_is_no_proof_that_it_lives` lets the row go before it reads the state. Keep the row waiting until after the read. It must fail when the lock handle is inherited by the row.
     - Add tests for: a record that a row deleted is written again (`_keep`); a bundle swapped for a link is held; `settle` before the first write in `merge.py`; the same in `cleanup.py`.

  5. When only the unlink of a judged record failed, `do_safety.py` (after copy-in) and `gates.py` (`close`, `refused`) ignore what `Window.close()` returned and ask `settle`, which says the driver died and names the driver's own copied-in files as planted. Use `close()`'s result and say the true thing: judged clean, the record could not be removed, delete it.

  Settled by the human at sign-off; do not reopen:
  - A row that survives a killed driver and writes after a re-run has finished its own comparison belongs to #1289, not to this slice. But correct `docs/05-check.md:674-677`, which says the driver kills what is left of a row and only one that forked twice gets away: after a SIGKILL any plain row survives. State that as open, naming #1289, and tell the operator to make sure the old process has ended before re-running.
  - Permission bits stay out of the record. A change of mode alone that could not be put back does not hold the bundle: the brief's "Compared by content and kind" wins over (d).
  - Host-local holds, release by hand, a named held bundle stopping the whole `flow` run, and one held bundle making the base guards refuse for the others are all accepted.
  - The slice stays whole for one more round. If the next Check still finds defects in the shared core, the answer is `iterate-plan` with a split.
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Split this slice. The design stands (one record per window, compared on the next read, a lock as proof of life); keep it and reuse the code of this attempt's patch.diff. Rejected because the last sign-off ruled that a further defect in the shared core means a split, this Check found one (1 below), and the patch has grown to 355 KB over 45 files. Split into four, the first being the base of the others: - the record itself plus the gate-run windows (`run_gates`, `run_settled`), with ADR-0026 and the `hold.py` contract; - the Do and sizer windows; - the sign-off window (single session and batch chunk); - command refusals: intake `stop_line` before `settle`, named and unnamed ids, dependents' line, root scans, base guards. Carry these over, each to the child that owns the code: 1. Shared core: an unreadable bundle loses its hold. `_compare` (`unfinished.py:163-169`) uses `os.path.lexists(at / "SUMMARY.md")`, which is False on a denied traversal too, so a sign-off record reads as "nothing differs". Reproduced at sign-off with the real CLI: a session forges `- Outcome: accepted` and sets the bundle to mode 000, the driver is SIGKILLed, `pdca flow 7 --no-publish` runs (`do_plan` calls `may_write`, which deletes the record), access is restored: the bundle reads COMPLETE. Only a confirmed absence (FileNotFoundError) is clean; anything else that stops the read is held. Add a regression test for this sequence, asserting that the record survives and the bundle reads HELD. Check the other `lexists` uses in the module for the same fault. 2. The held line lists only 20 differing files (`_LISTED`, `unfinished.py:76`, `:686`) and can leave out `signoff-decision` while offering to accept the bundle as it stands. Name them all, or never cut a file that decides the state. Add a test over the cap. 3. `revert._record` (`revert.py:95`) ignores a refusal from `may_write`, which has by then printed that the command "goes no further with the bundle", and writes `revert.json` anyway. Keep the write; print a true follow-up line, as `publish._write_record` does, preferably through one shared helper. Settled by the human at sign-off; do not reopen: - An unconfined builder's Do is refused when another bundle's record appears or changes meanwhile (`leaves.py:5363-5371`). Keep that: exempting other records could hide a deleted hold. Say so in `docs/04-do.md` and in the refusal line, which now says the other bundle "changed" when only its record did, and test the refusal itself. - The rulings under "Settled by the human at sign-off" in the iteration 1 carry-forward still hold, except that the slice is now split.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Split this slice. The design stands (one record per window, compared on the next read, a lock as proof of life); keep it and reuse the code of this attempt's patch.diff. Rejected because the last sign-off ruled that a further defect in the shared core means a split, this Check found one (1 below), and the patch has grown to 355 KB over 45 files.

  Split into four, the first being the base of the others:
  - the record itself plus the gate-run windows (`run_gates`, `run_settled`), with ADR-0026 and the `hold.py` contract;
  - the Do and sizer windows;
  - the sign-off window (single session and batch chunk);
  - command refusals: intake `stop_line` before `settle`, named and unnamed ids, dependents' line, root scans, base guards.

  Carry these over, each to the child that owns the code:
  1. Shared core: an unreadable bundle loses its hold. `_compare` (`unfinished.py:163-169`) uses `os.path.lexists(at / "SUMMARY.md")`, which is False on a denied traversal too, so a sign-off record reads as "nothing differs". Reproduced at sign-off with the real CLI: a session forges `- Outcome: accepted` and sets the bundle to mode 000, the driver is SIGKILLed, `pdca flow 7 --no-publish` runs (`do_plan` calls `may_write`, which deletes the record), access is restored: the bundle reads COMPLETE. Only a confirmed absence (FileNotFoundError) is clean; anything else that stops the read is held. Add a regression test for this sequence, asserting that the record survives and the bundle reads HELD. Check the other `lexists` uses in the module for the same fault.
  2. The held line lists only 20 differing files (`_LISTED`, `unfinished.py:76`, `:686`) and can leave out `signoff-decision` while offering to accept the bundle as it stands. Name them all, or never cut a file that decides the state. Add a test over the cap.
  3. `revert._record` (`revert.py:95`) ignores a refusal from `may_write`, which has by then printed that the command "goes no further with the bundle", and writes `revert.json` anyway. Keep the write; print a true follow-up line, as `publish._write_record` does, preferably through one shared helper.

  Settled by the human at sign-off; do not reopen:
  - An unconfined builder's Do is refused when another bundle's record appears or changes meanwhile (`leaves.py:5363-5371`). Keep that: exempting other records could hide a deleted hold. Say so in `docs/04-do.md` and in the refusal line, which now says the other bundle "changed" when only its record did, and test the refusal itself.
  - The rulings under "Settled by the human at sign-off" in the iteration 1 carry-forward still hold, except that the slice is now split.
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

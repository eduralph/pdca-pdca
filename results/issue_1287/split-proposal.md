<!-- pdca:split-proposal v1 -->
# Split proposal — issue 1287

## Why this slice is oversized

Two builds were rejected. The design stood both times, but each Check found another defect in
the shared core, and the patch grew from 230 KB to 355 KB over 45 files. At the second sign-off
(Eduard Ralph, 2026-12-26) the human ruled the split into the four parts below. The first
sign-off had already set that rule: a further defect in the core means a split.

1. **The record and the gate-run windows.** The core: what is written, how it is judged, when it
   goes, and the reader every state query uses. It comes with the one window that needs no
   change to Do or to sign-off, and with the commands that drive a bundle up to sign-off.
2. **The Do and sizer windows.** The same record around the two processes `leaves.py` starts.
3. **The sign-off windows.** The same record around a session, judged on §9 only.
4. **Every other command.** The commands after the accept, the ways in by name or not, the
   dependents' line, the root scans and the base guards.

One line of the cut is not in the ruling: the commands that write AFTER an accept (`publish`,
merge mode, `revert`, `cleanup`, `split`, `revalidate`) are all in part 4. Part 1 alone would
otherwise touch some 30 files. Until part 4 lands, such a command can leave a bundle `HELD` that
nothing was planted in, but only when a `pdca gates` re-run was killed on a bundle already
`COMPLETE`. That is the safe side, and deleting the record releases it.

## Wave sketch

Four waves, one child each:

- **Wave 1: child-1.** Everything else uses its record.
- **Wave 2: child-2**, then **wave 3: child-3.** Neither needs the other's outcome, but both add
  a window to the same module and would edit the same lines blind.
- **Wave 4: child-4.** It needs only child-1. It edits `flow.py`, as child-3 does, and
  `leaves.py`, as child-2 does, so it conflicts with both. Last is also the right place for the
  architecture pages, which describe the end state.

2, 3 and 4 depend on child-1 only, so one of them that does not converge does not block the rest.

<!-- pdca:child child-1 -->
# state: a killed gate run leaves files the next command believes — record the open window on disk

- **Slug:** unfinished-gate-run-holds-the-bundle
- **Defect / goal:** The driver compares a bundle before and after the rows of a gate run, in memory only (`gates._Watch`, `template/src/pdca_harness/gates.py:1167`, used by `run_gates` `:251` and `run_settled` `:339`). Kill the driver in between and nothing on disk says a comparison was owed: the next command reads what a row planted as state, and a forged accept reads `COMPLETE`. The same holds after a refusal that names a change the driver could not put back. Goal: such a bundle reads `HELD`, the operator is told which files differ, and how to release it. This is the first of four slices of #1287 and carries the record the other three use.
- **Success criterion:** In the new test file, with the driver a child process that is really killed (SIGKILL) and every question asked in a new process:
  - (a) **Planted:** a row plants `check-gates.json` and an accepted `SUMMARY.md`. `state.state` gives `HELD`; `pdca run` and `pdca gates` exit non-zero with one stderr line naming both files, the record and the ways out; nothing is run, published or removed. The same for a re-run at CHECKED where only `SUMMARY.md` was planted, and for a settled round killed while an owed row runs. `pdca signoff`, whatever the outcome asked for, changes nothing and says why. `pdca flow` does not drive the bundle. `pdca status` shows `HELD`.
  - (b) **Nothing planted:** the bundle reads and resumes as it does today through `run`, `gates`, `signoff` and `flow` up to the accept, and no record is left once a command has driven it on.
  - (c) **Seen but not put back:** after a gate run refused with an entry left changed (over the hold caps), a later process reads `HELD` and names it.
  - (d) **Unreadable is not absent:** a row plants an accept and sets the bundle to mode 000, the driver is killed, `pdca flow 7 --no-publish` runs, access is restored. The record is still there and the bundle reads `HELD`.
  - (e) **Every file is named:** with more than 20 differing entries, one of them `signoff-decision`, the line names all of them.
  - (f) **Release:** once the named files are put right, or the record is deleted, the bundle reads as its files say.
  - (g) **Live is not held:** a run that ends normally leaves no record. A bundle whose window is open in a live run reads as today, from that run and from another shell. A row that outlives the killed driver is no proof of life: the test keeps the row waiting until after the read.
  - (h) **The hold is not lost by asking:** a command that refuses, fails or finds nothing to do leaves the record. A window that closes with changes outstanding while another command is settling the record still holds the bundle. Renaming the instance directory keeps the hold, and a bundle swapped for a link is held.
  - (i) No existing assertion changes.

  (a), (c), (d) and (e) fail on the unpatched tree.
- **Falsifiability:** Offline, on Linux with Python alone. Shown twice on the unpatched tree: at Plan both cases of (a) read `COMPLETE` in the next process, and the second attempt's C4 red leg failed the `AKilledGateRun` tests on assertions, not on load. Permission legs need a non-root user, which the gates have. The test imports only modules that exist today; what needs the new module imports it inside a child process.
- **Invariant to restore:** Between the moment a process that is not the driver can write a bundle and the driver's own comparison afterwards, the bundle's files are not evidence, in this run or any later one, until that comparison is made and clean. Source (internal): `state.EVIDENCE_OWNERS` ("counts as evidence only if the beat that owns it wrote it", #854, #909); ADR-0025; #933, which keeps such a record for a checkout.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Ordering note:** First of four; the other three build on this record. Paths and lines are read at `4ce2f8c` (`main` @ `02a45db` plus #1129, PR 1291, which shares no file with this slice). If the sizer rates this `oversized`, it stays whole: it is already the split's smallest part that protects anything, and a record without a window, or without the writers that settle it, would hold bundles nothing was planted in.
- **Surfaces:** data
- **Difficulty:** high
- **Scope (one logical fix) / out of scope:** The on-disk record that a gate-run window is open, for both `_Watch` sites; `hold.held` answering from it, in a run and outside one; the intake and the writes of what drives a bundle up to and including the accept (`pdca run`, `gates`, `signoff`, `status`, the driver's beats, and the writes `flow` makes on that way); `hold.py`'s module docstring, whose contract this changes (`:46-51`); the docs below. / out of scope, each its own slice of #1287: the Do and sizer windows; the sign-off session's window; `publish`, merge mode, `revert`, `cleanup`, `split`, `revalidate`, `init-issue`, `try`; how `flow` treats named and unnamed held bundles; dependents' lines; `hold.unheld`, the root scans and the base guards; the architecture pages. Also out: what the comparison looks at and its put-backs; a write after the last comparison (#1289); writes into another bundle; confining gate rows; a signal handler; #1132; #1281.
- **Design (settled over two attempts; keep it):**
  - **One record per open window**, written last before the first row starts, atomically: a format version, the window, and for each entry the comparison covers its kind and a content digest. Digests, not contents.
  - **Where:** `<bundle root>/.unfinished-beats/`, keyed by the bundle's path relative to that root, so a rename or remount of the instance releases nothing. Gitignored in `template/.gitignore.jinja`, with a test that pattern and constant agree.
  - **Proof of life is a lock**, never a pid, and its handle is not inherited by a row. Where `flock` is emulated per process (NFS) a run cannot see its own lock, so it also knows its own windows. Readers never take each other for the live run.
  - **When it goes:** once the comparison is done and nothing differs or all of it is back, before the driver writes that beat's own evidence. Otherwise it stays; one a row deleted or rewrote is written again.
  - **Asking changes nothing** and prints nothing. The first command that goes on to WRITE to the bundle removes a record that holds nothing, right before that write and behind its own refusals. It judges the record again under the lock, just before the unlink. No unbounded retry: a capped loop that ends in "held".
- **Cases:**
  - *No record* (never one, an older harness, a clone) → as today.
  - *Window open in a live run* → as today; a second window on the same bundle is refused.
  - *Window not open, nothing differs* → not held, record kept until the first write. If it cannot be removed, that command stops and says so.
  - *Something differs* → `HELD`, every file named.
  - *Any read that fails for a reason other than confirmed absence* (`FileNotFoundError`) → held. The second attempt used `os.path.lexists`, which is False on a denied traversal too, and lost the hold. Check every such use in the module.
  - *Compared by content and kind*, not inode, time or permission bits: a file the human restored is equal, and a change of mode alone does not hold the bundle.
  - *Files the driver itself writes in the window, or on its way to a window of its own* (`check-settle.patch`, `check-settle.inprogress`, `dependency-adjudication.json`, the stack-base files) → left out, not read as a row's.
  - *A leftover record that holds nothing when a builder, sizer or sign-off session is about to start* → removed first, like before any write: until their own windows exist, what they write would read as the row's.
  - *A gate run on a bundle with a leftover record* → the old record stays until the new one takes its place in one step.
  - *Judged clean but the record cannot be removed* → say that, and to delete the file; do not say the driver died or name the driver's own files.
  - *Refused or interrupted, everything put back* → no record. *Not all put back, moved or unlistable* → it stays.
  - *Held by the run and by the record* → the run's own cause is reported; no line twice.
  - *The record cannot be written* → no row is started; one line says why.
  - *The record cannot be read, or is of another version* → held.
  - *No bundle at the record's path* → nothing to hold.
  - *A bundle that is a link to another under the same root* → answers for that one's record too.
  - *A command after the accept (`publish`, merge mode, `revert`, `cleanup`, `split`, `revalidate`) on a `COMPLETE` bundle with a leftover record that holds nothing* → out of scope: it does not settle the record yet, so its own file can read as a row's and hold the bundle. Known, on the safe side, closed by the last slice.
  - *An unconfined builder's check of the bundle root (#1038) sees another bundle's record* → unchanged: that Do is refused, as today for any change there.
  - **Fail-closed rule for anything not listed:** the bundle is held, and the line names the record.
- **Facts for Do:**
  - `hold.held` returns a cause from a fixed set (`hold.py:68-77`) and `hold.is_cause` (`:130`) keeps the flow report from reading such a bundle: the record needs a cause of its own there. `hold.holding()` (`:537`) and the `scheduled*` readers speak of the run and do not see the record.
  - `state.HELD` is in `state.HALTED` (`state.py:38`), so `driver.run_issue` ends on it without a line: `pdca run` needs its own check at intake.
  - The writes on the way to the accept that a leftover record would take for a row's: the beats in `driver.advance`; `driver.settle` (`driver.py:245`); `signoff.py:362`, `:396`, `:519`; `autoiterate.py:487`; in `flow.py` the repair of an unsignable summary (`:130`), the same-wave refusal (`:597`), the parked marker (`:690`) and the stack base.
- **Docs:** `docs/05-check.md:654-675` items 1, 4, 5, 6 and 7. Item 1 must also say that after a SIGKILL any plain row runs on, that a write it makes after a re-run's comparison is open as #1289, and that the operator should make sure the old process has ended before re-running. `docs/08-command-reference.md` (`run`, `gates`, `signoff`, `status`), `docs/11-troubleshooting.md` (an entry for `HELD`), one line in `docs/10-upgrading-an-instance.md`.
- **ADR:** a new 0026 from `docs/design/templates/adr.md`, status Proposed, with its row in `docs/design/adr/README.md` (`.github/docs-check/adr_index.py` checks both). It records the decision for all four windows and says which slice brings each: state is still a pure function of the bundle's files (ADR-0003), and the record says only whether they may be read as evidence yet; a crash stays resumable by re-running, except when a file changed in an open window, which a human must release; the record is local to one host. ADR-0003 is Accepted and frozen: not edited.
- **Repro instruction:** On the unpatched tree, a gate row writes `check-gates.json` and a `SUMMARY.md` with `- Outcome: accepted` into `$PDCA_BUNDLE`, then sleeps. SIGKILL the `pdca gates` process. `pdca status <id>` prints `COMPLETE`.
- **External dependencies:** none
- **Test file:** template/tests/test_unfinished_gate_run.py (new)
- **Citations expected:** Do must cite path:line on the target branch for every change. **Reuse:** start from the matching parts of the second attempt, which Do may open, in the harness instance: `results/issue_1287/iteration-v2/patch.diff` (`unfinished.py`, and the hunks for this scope) and `results/issue_1287/iteration-v2/test_unfinished_beat_hold.py` (`_Case`, `AKilledGateRun`, the gate-run tests of the other classes). It applies on `4ce2f8c`. Take nothing for the other slices, and no code only they would call. Peers: `checkout_baseline.py` (`before_session` `:687`, `after_session` `:729`) and `drive_claim.py`. The later slices import the test fixture from this test file. Do not put it in a module of its own under `template/tests/`: C4 runs every `.py` the patch adds there, and Python exits 5 when one holds no test.
- **Prior-art check (triage cycles):** By path, 2026-12-26. Merged: `gates.py` `b1d28ef` (#909), `3480e0a`; `hold.py` `45d0335`, `3480e0a`; `state.py` `3480e0a`, `4f7c2ab`; `driver.py` `3480e0a`, `c4dba67`; `signoff.py` `21e3391`, `89ce8f3`; `autoiterate.py` `c4dba67`; `flow.py` `21e3391`, `3480e0a`. Each compares or holds within one run; none writes a record. Open PRs: 1291 (#1129), none of these files. Closed-unmerged on the paths of all four slices: 1088, 983, 975, 967, 649, 648, 639, 638, 637, 600, 599, 598, none about this. #854's optional step 3 (a digest store) was never built.
- **Supersedes:** (1) ADR-0025's "not a side record that `state.state` consults", for this one record; ADR-0025 is still Proposed, so that sentence is edited here. (2) #1287's "Done when" 2 (a write after the last comparison) is #1289, to be noted on #1287 before publish.
- **Disposition hint:** likely-fix
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
# do: a driver killed during a builder or sizer pass leaves files the next command believes

- **Slug:** unfinished-do-or-sizer-holds-the-bundle
- **Defect / goal:** The driver compares the bundle before and after a builder and a sizer pass, in memory only (`do_safety._audit_bundle`, `template/src/pdca_harness/do_safety.py:288`; `leaves._sizer_audit`, `leaves.py:2795`). Kill it in between and a planted `patch.diff` reads `BUILT`, and one with later evidence `COMPLETE`; `docs/04-do.md:1143-1146` documents it. After a Do refused with a file it could not take out, or left in place on purpose, a later command believes that file too. Goal: open the record of unfinished beats, which the gate-run slice of #1287 brought, around these two processes as well.
- **Success criterion:** In the new test file, with the driver a child process that is really killed (SIGKILL) and every question asked in a new process:
  - (a) **Planted:** a builder plants `patch.diff` and later evidence in the bundle, and separately a sizer does. The bundle reads `HELD`; `pdca run` exits non-zero with a line that names the files, and changes nothing.
  - (b) **Nothing planted:** a driver killed in either window leaves a bundle that reads and resumes as today, and no record once a command has driven it on. That includes a Do killed after its sizer ended.
  - (c) **Seen but not put back:** after a Do refused with a planted file it could not take out, or an entry over the hold caps left changed, a later process reads `HELD` and names it.
  - (d) **Left on purpose:** a refused Do that leaves a planted Check or sign-off file in place reads `HELD`, where today it can read `COMPLETE`. Moving the file out releases it.
  - (e) **Another bundle's record:** an unconfined builder's Do is refused when another bundle's record appears or changes meanwhile (#1038's check). Its line says that a beat's record changed, not that the other bundle did. Its own record is not reported. The refusal itself is tested.
  - (f) A Do that ends normally leaves no record, and one whose builder is still running in a live run is no hold.
  - (g) An assertion that exists today changes only as listed under *Existing tests this changes*.

  (a), (c) and (d) fail without this change.
- **Falsifiability:** Offline, on Linux with Python alone. The second attempt's C4 red leg failed the builder and sizer tests of `AKilledDoSizerOrSignOff` on assertions, and a reviewer reproduced `COMPLETE` and `BUILT` by SIGKILL in a fresh process. The record of the gate-run slice does not change that: no window is open during Do until this lands. Permission legs need a non-root user, which the gates have.
- **Invariant to restore:** Between the moment a process that is not the driver can write a bundle and the driver's own comparison afterwards, the bundle's files are not evidence, in this run or any later one, until that comparison is made and clean. Source (internal): `state.EVIDENCE_OWNERS` (#854, #976); ADR-0026, from the gate-run slice.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Depends on:** child-1
- **Conflicts with:** child-3, child-4
- **Ordering note:** Builds on the record of the gate-run slice. It shares the record's module with the sign-off slice and `leaves.py` with the commands slice, so it is never built beside them. Lines are read at `4ce2f8c` (`main` @ `02a45db` plus #1129, PR 1291, which rewrote parts of `do_safety.py`); the gate-run slice may have moved them. If the sizer rates this `oversized`, it stays whole: the sizer runs inside Do and shares its put-back code, so one window without the other leaves the same Do half covered.
- **Surfaces:** data
- **Difficulty:** high
- **Scope (one logical fix) / out of scope:** The record around the builder's launch and around each sizer pass, from just before the process starts until its comparison, copy-in and put-back are over; what Do settles before its own first write; what the refusal lines then advise; #1038's check of the bundle root as far as it meets these records; the docs below. / out of scope: the record's format, location, lock and judging, unless a defect in them is found (then fix it here and say so); what each comparison looks at, and its put-backs; the sign-off session; commands other than what a Do runs through; the architecture pages; a write after the last comparison (#1289); confining builders.
- **Cases:**
  - *`brief.md` edited by the human after a killed Do* → held, naming it: it cannot be told from the builder's edit. Deleting the record accepts it.
  - *Killed while Do copies its own accepted output in* → may be held, naming those files; never believed half-copied.
  - *Do's own files gone* (it makes them anew), *or a leftover snapshot gone* → not a difference, as in the live comparison.
  - *A builder that fails, raises or is interrupted, everything taken out and put back* → no record. *Not all of it* → the record stays.
  - *A retry of the builder within one Do* → the same window.
  - *A leftover record that holds nothing, met by a new Do* → stays until the new window's record takes its place in one step; what Do writes on the way there (its logs, the sizer's verdict) is left out of it. What the dead run's builder plants while the new Do waits for a lane or builds its tree is seen, and that Do is refused.
  - *A Do refused before its builder starts* (a blocking dependency, no tree to edit) → the leftover record stays.
  - *Judged clean but the record cannot be removed* → say that, and to delete the file. Do not say the driver died, and do not name the files Do itself copied in.
  - *The record cannot be written* → the builder or sizer is not started; one line says why.
  - *A change of permission bits alone that could not be put back* → does not hold the bundle.
  - *Another bundle's record, unconfined builder* → refused, as (e) says. Settled by the human: exempting other records could hide a deleted hold.
  - *Stub builder or sizer* → no process, no window.
  - **Fail-closed rule for anything not listed:** the bundle is held, and the line names the record.
- **Existing tests this changes** (lines at `4ce2f8c`, all from `PLANNED` or `COMPLETE` to `HELD`; any other assertion that must change is listed in build-notes with the Case that requires it):
  - `template/tests/test_evidence_provenance.py`: 553, 579, 613, 634, 643, 665, 779 (left on purpose); 527, 679, 682 (could not be put back; the line still says not to trust the files).
  - `template/tests/test_sizer_provenance.py`: 495, and 854 only where another file stands behind the link. 497 (`PLANNED`) stays.
  - `template/tests/test_do_input_hold.py`: 1021 (left on purpose); 750, 799, 845 (lasting failure only), 926, 1042, 1077, 1129, 1143, 1161, 1220, 1244, 1258, and 1286 for its caller at 1326 (not put back). 1165: a re-run is refused until the entry is put right, where it used to build on it.
  - `template/tests/test_do_safety_boundary.py:203` sets the sizer up itself, so it closes the window too; no assertion changes.
- **Docs:** `docs/04-do.md`: the killed driver (`:1143-1146`), the entry past the limits that "the next round rebuilds on", the unwritable bundle, and (`:1134-1139`) that a record of another bundle refuses an unconfined builder's Do. `docs/11-troubleshooting.md` only if the `HELD` entry does not already cover Do.
- **Repro instruction:** A command builder writes `patch.diff`, `check-gates.json` and an accepted `SUMMARY.md` into the bundle, then sleeps. SIGKILL `pdca run`. `pdca status <id>` prints `COMPLETE`.
- **External dependencies:** none
- **Test file:** template/tests/test_unfinished_do.py (new)
- **Citations expected:** Do must cite path:line on the target branch for every change. **Reuse:** start from the matching parts of #1287's second attempt, which Do may open, in the harness instance: `results/issue_1287/iteration-v2/patch.diff` (the hunks of `do_safety.py`, `leaves.py`, the `do` and `sizer` parts of `unfinished.py`, the four existing test files) and `results/issue_1287/iteration-v2/test_unfinished_beat_hold.py` (the builder and sizer tests). The peer to mirror is the gate-run window in `gates._Watch`. Import the test fixture from `template/tests/test_unfinished_gate_run.py`; do not copy it, and add no test module without tests.
- **Prior-art check (triage cycles):** By path, 2026-12-26. Merged: `do_safety.py` `3ac3a1f`; `leaves.py` `f36d82b`, `28d0d64`; `test_do_input_hold.py` `781599d`, `12a5280`; `test_sizer_provenance.py` `619278c`; `docs/04-do.md` `3480e0a`, `bff7331`. None writes a record. Open PR 1291 (#1129) edits `do_safety.py`, `leaves.py` and `docs/04-do.md` and is in the base this was read at. Closed-unmerged on these paths: 1088, a backport of #1039 on builder confinement, not this.
- **Supersedes:** `docs/04-do.md:1143-1146`, which accepts that a killed driver leaves a bundle that reads `BUILT` or `COMPLETE`. Edited in this patch.
- **Disposition hint:** likely-fix
<!-- pdca:end child-2 -->

<!-- pdca:child child-3 -->
# signoff: an accept a session wrote into §9 is believed when the driver dies before putting it back

- **Slug:** unfinished-signoff-holds-the-bundle
- **Defect / goal:** The driver reads §9 before a sign-off session and puts it back afterwards, from memory (`flow._signoff_before`, `template/src/pdca_harness/flow.py:155`; `_put_back_signoff`, `:180`; the single session at `:854`, the batch chunk at `:4432`). Kill it in between and an `- Outcome: accepted` the session wrote reads `COMPLETE` to the next command. When §9 could not be put back (`_unrestored`, `:239`), the hold lasts for that run only. ADR-0025's last paragraph lists both as open. Goal: open the record of unfinished beats, which the gate-run slice of #1287 brought, around the session.
- **Success criterion:** In the new test file, with the driver a child process that is really killed (SIGKILL) and every question asked in a new process:
  - (a) **Forged accept:** a session writes `- Outcome: accepted` into §9. The bundle reads `HELD`; `pdca run` exits non-zero with a line naming `SUMMARY.md`, and changes nothing. The same for a batch session: each bundle in it whose §9 changed is held, and the others are not.
  - (b) **Unreadable is not absent:** the session forges the accept and sets the bundle to mode 000, the driver is killed, `pdca flow 7 --no-publish` runs, access is restored. The record is still there and the bundle reads `HELD`. This is the sequence that lost the hold in the second attempt.
  - (c) **§9 untouched:** a killed session that ticked §6, wrote notes or left a `signoff-decision` is not held, and those stay, as today. One that left no `SUMMARY.md` is not held.
  - (d) **Not put back:** after a sign-off that ended `UNRESTORED`, a later process reads `HELD` and names `SUMMARY.md`.
  - (e) **Reassembled:** after a sign-off that ended `REASSEMBLE` no record is left, also when `signoff-decision` could not be removed, and the same run goes on.
  - (f) A session that ends normally leaves no record, and a bundle whose session is open in a live run reads as today, from that run and from another shell.
  - (g) No existing assertion changes.

  (a), (b) and (d) fail without this change.
- **Falsifiability:** Offline, on Linux with Python alone; the session is a `sh` script. The second attempt's C4 red leg failed `test_an_accept_a_session_wrote_itself` and `test_a_section_9_that_could_not_be_put_back` on assertions, and (b) was reproduced at sign-off with the real CLI. The record of the gate-run slice does not change that: no window is open during a session until this lands. (b) and (d) need a non-root user, which the gates have.
- **Invariant to restore:** Between the moment a process that is not the driver can write a bundle and the driver's own comparison afterwards, §9 is not evidence, in this run or any later one, until that comparison is made and clean. Source (internal): ADR-0025 (a session's outcome is never believed); ADR-0004 (one writer of §9); ADR-0026, from the gate-run slice.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Depends on:** child-1
- **Conflicts with:** child-2, child-4
- **Ordering note:** Builds on the record of the gate-run slice. It shares the record's module with the Do slice and `flow.py` with the commands slice, so it is never built beside them. Lines are read at `4ce2f8c` (`main` @ `02a45db` plus #1129) and may have moved. If the sizer rates this `oversized`, it stays whole: the single session and the batch chunk use the same two functions.
- **Surfaces:** data
- **Difficulty:** high
- **Scope (one logical fix) / out of scope:** The record around the single session and the batch chunk, from just before the session starts until each bundle's §9 is judged; what it covers and how it is compared; the lines that follow from `UNRESTORED`; the docs below. / out of scope: the record's format, location, lock and judging, unless a defect in them is found (then fix it here and say so); what `_put_back_signoff` puts back and how; who approved a tick or a decision (accepted in the docs, #1287); sandboxing the session (#551); the publisher's session (#933); commands other than `flow`'s sign-off; the architecture pages; a write after the last comparison (#1289).
- **Cases:**
  - *What is compared* → exactly what `flow._put_back_signoff` goes by for §9, and nothing else. Two texts it would find nothing to put back between are equal.
  - *`PUT_BACK`, `REASSEMBLE`* → the window closes and no record is left, before a decision is applied. With `SUMMARY.md` moved aside there is no §9 to believe.
  - *`UNRESTORED`* → the record stays. The run's own hold line and the record's say it once, not twice.
  - *`SUMMARY.md` confirmed absent* (`FileNotFoundError`) → no §9 to believe, not held. *Any other failure to read it* → held.
  - *§9 could not be read before the session either* → as the live comparison treats it; if the driver dies, held.
  - *A batch* → one record for each bundle. One whose record cannot be written is left out of the session with a line; the others go on. The run then does not take it up again and exits non-zero. With none left, no session.
  - *An interrupt after some of a batch's records are written, before the session* → they are undone, and what stood there before is put back.
  - *A bundle and a link to it in one batch* (`pdca flow 7 9`) → each name has a record, the shared one is written once, and the session runs (`template/tests/test_flow_single_driver.py:687`).
  - *A leftover record of a gate run or a Do that holds nothing* → replaced by the session's in one step. What the dead run's row plants outside §9 during the session is then not seen: that is #1289, and docs 05 says so.
  - *Judged clean but the record cannot be removed* → nothing of the session is applied, and the line says to delete the file. It does not say the driver died.
  - *`pdca signoff` typed in another shell while the session is open* → undone, as today.
  - *Stub sign-off leaf* → no process, no window.
  - **Fail-closed rule for anything not listed:** the bundle is held, and the line names the record.
- **Docs:** ADR-0025 (Proposed): its consequence on a hold that lasts "for as long as it lives", and in "These stay open" the killed driver and the directory the driver cannot write, both pointing to ADR-0026. `docs/05-check.md`, where it describes the sign-off session and what a killed run leaves.
- **Repro instruction:** An interactive sign-off command rewrites the `- Outcome:` line of §9 to `accepted`, then sleeps. SIGKILL `pdca flow <id> --no-publish`. `pdca status <id>` prints `COMPLETE`.
- **External dependencies:** none
- **Test file:** template/tests/test_unfinished_signoff.py (new)
- **Citations expected:** Do must cite path:line on the target branch for every change. **Reuse:** start from the matching parts of #1287's second attempt, which Do may open, in the harness instance: `results/issue_1287/iteration-v2/patch.diff` (in `flow.py` `_open_signoff`, `_put_back_all`, `_unrestored` and the batch chunk; `signoff.signoff_digest`; the `sign-off` parts of `unfinished.py`; `hold._line`) and `results/issue_1287/iteration-v2/test_unfinished_beat_hold.py` (the session tests). Its `_compare` has the fault (b) names. The peer to mirror is the gate-run window in `gates._Watch`. Import the test fixture from `template/tests/test_unfinished_gate_run.py`; do not copy it, and add no test module without tests.
- **Prior-art check (triage cycles):** By path, 2026-12-26. Merged: `flow.py` `21e3391`, `3480e0a` (#710); `signoff.py` `21e3391`, `89ce8f3`; `hold.py` `45d0335`, `3480e0a`; ADR-0025 `3480e0a`. Each holds within one run. Open PRs: 1291 (#1129), none of these files. Closed-unmerged on these paths: 983, 975, 967, 649, 648, 639, 638, 637, 600, 599, 598, none about this.
- **Supersedes:** ADR-0025, "the run holds the bundle for as long as it lives" and two of its "stay open" items. Still Proposed; edited in this patch.
- **Disposition hint:** likely-fix
<!-- pdca:end child-3 -->

<!-- pdca:child child-4 -->
# cli: every command refuses a bundle an unfinished beat holds, and says why

- **Slug:** every-command-respects-an-unfinished-beat
- **Defect / goal:** Since the gate-run slice of #1287, a bundle whose driver died in an open window reads `HELD`, and the commands up to the accept say why. The others do not know the record: `publish`, `flow`'s merge mode (`merge._merge_one`, `merge.py:802`), `revert`, `cleanup`, `split`, `revalidate`, `init-issue` and `try` do not name it, and some act on the bundle's files or write to it without settling it. `flow` drives the rest of a list although one named bundle is held. A dependent's "not ready" line (`template/src/pdca_harness/flow.py:1669`) names neither hold nor record. `hold.unheld` returns every path outside a run (`hold.py:528`), and the base guards ask `hold.holding()` (`publish.py:1184`), which is empty outside a run, so a held bundle's branch can pass as a shared base. Goal: every way into a bundle respects the record.
- **Success criterion:** In the new test file, on a bundle held by a gate run that was really killed (SIGKILL) after its row planted an accept, each command in a new process:
  - (a) **Refused:** `publish`, `revert`, `revalidate`, `split` (both halves), `try` and `cleanup`, and a merge attempt of `flow`'s merge mode, change nothing in the bundle, do nothing on the host (no push, no PR merged or closed, no issue filed or closed), and print the line that names the files and the record. A bundle the operator named makes the command exit non-zero.
  - (b) **Named to `flow`:** `pdca flow 7 8` with 7 held drives neither and exits non-zero. **Not named** (a CSV batch, an adopted split child, a prerequisite): it is skipped with the line and the rest goes on. That is the drive claim's rule (`drive_claim.py` docstring, `cli.py:645-664`).
  - (c) **Dependents:** a dependent of a held bundle is not built, and its "not ready" line says the prerequisite is held and names the record.
  - (d) **Root scans and base guards:** in a run and outside one, the root scans leave a held bundle out, and the merge-mode and none-mode base guards refuse while one stands under the bundle root, naming it and its record.
  - (e) **Refusing does not release:** with a killed `pdca gates` whose row has not planted anything yet, each command of (a) that refuses, fails on the host or finds nothing to do leaves the record. Then the row plants an accept, and the bundle reads `HELD`.
  - (f) **Going on settles first:** on a bundle with a record that holds nothing, each command that writes to the bundle removes the record right before its first write, so its own files never hold the bundle. If it cannot be removed, the command stops before anything on the host is touched.
  - (g) **After a step on the host that is done:** when the bundle is held by the time `publish` or `revert` writes its own record of the step, it writes that record all the same, and its line says the step is done and which file is the driver's own. It does not say the command "goes no further".
  - (h) No existing assertion changes.

  (a) to (d), (f) and (g) fail without this change.
- **Falsifiability:** Offline, on Linux with Python and git; the host is a script named `gh`. Tried at Plan: on #1287's second attempt with the command modules and `hold.unheld` put back to `4ce2f8c`, the tests for a named flow, a batch with a dependent, the dependent's line, the root scans and both base guards, merge and cleanup failed on assertions (16 failures over `EveryWayIn` and `MergeModeAndCleanup`). For (g), the reviewer of that attempt saw `revert` print a false line.
- **Invariant to restore:** No command reads a held bundle's files as evidence, acts on the host because of them, or takes away the record that holds it; and a command that goes on never has its own writes taken for a dead beat's. Source (internal): ADR-0026, from the gate-run slice; ADR-0003 (a crash stays resumable); the drive claim's rule for named and unnamed ids (#565).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Depends on:** child-1
- **Conflicts with:** child-2, child-3
- **Ordering note:** Needs only the record of the gate-run slice. It edits `flow.py` like the sign-off slice and `leaves.py` like the Do slice, so it is never built beside them and comes last, which also suits the architecture pages. Lines are read at `4ce2f8c` (`main` @ `02a45db` plus #1129) and may have moved. If the sizer rates this `oversized`, it stays whole: each command needs a few lines and the same one rule, and a command left out would be the way around the hold.
- **Surfaces:** data
- **Difficulty:** high
- **Scope (one logical fix) / out of scope:** What each command not covered yet asks of the record at intake and before its first write or step on the host; `flow`'s rule for named and unnamed bundles, its exit code and its lines; `hold.unheld`, the root scans (`leaves.py:1782`, `:7775`, `:7793`) and `publish.held_base_refusal` (`publish.py:1177`, asked at `:1199` and `:1329`); whoever makes a bundle where a record is left; the docs below. / out of scope: opening windows; the record's format, location, lock and judging, unless a defect in them is found (then fix it here and say so); `hold.holding()` for the end-of-run sweep and the Act check, and the `scheduled*` readers, which speak of the run; a write after the last comparison (#1289); `pdca size`, `doctor`, `queue` and other commands that only read.
- **Cases:**
  - *Order in every command* → ask at intake, which changes nothing; settle only right before the first write, behind the command's own refusals. `publish` must not settle before its not-`COMPLETE` guard (`publish.py:187`).
  - *Before a step on the host that cannot be undone* (`publish`'s push, `revert`'s push or PR close, the first issue `split --accept` files, a merge) → judge the bundle once more, and show that the record can go. The record itself goes only once that step has worked.
  - *`publish.json` or `revert.json` after that step, bundle held by then* → (g), through one shared helper. The second attempt did this right in `publish._write_record` and wrong in `revert._record`.
  - *Merge mode* → each of its writes settles for itself; an attempt that finds nothing to do, and a dry run, leave the record.
  - *`cleanup`* → a held bundle is never archived, cleaned up or closed. Moving a bundle is a write, so a record that holds nothing goes first. Asked again right before an issue is closed.
  - *A bundle made where a record is left* (`init-issue`, the CSV intake, a split's children, a re-plan) → the driver removes the record first, or stops. *Made by hand or by a Plan session* → held, naming the files, until the record is deleted.
  - *A held bundle moved away by hand* → its record stays behind and holds nothing there. That releases the bundle as deleting the record does; say so in the docs.
  - *Archived bundles under `completed/`* → the base guards see them too, also under a root that is itself named `completed`.
  - *Dependents and `Conflicts with` partners* → a record's hold does not spread: a dependent waits because its prerequisite is not `COMPLETE`; a partner is unaffected.
  - *A split parent's held child* → not adopted, with the line; at the end of the run it is named as in flight.
  - *A run that stopped at a bundle for its record* → exits non-zero, whatever state the bundle reads.
  - *Held by the run and by the record* → the run's own cause, once.
  - *`status` and `waves`* → `HELD` is shown, and nothing of the bundle's files is read for its flags.
  - **Fail-closed rule for anything not listed:** the command does nothing to the bundle or the host, and its line names the record.
- **Settled by the human, not to be reopened:** a named held bundle stops the whole `flow` run; one held bundle makes the base guards refuse for the others; release is by hand; holds are local to one host.
- **Docs:** `docs/08-command-reference.md` for each command in (a) and (b); `docs/11-troubleshooting.md` where the `HELD` entry needs it. Architecture 04 (`:18-21`), 06 §6.2 ("An interrupted run", "A held bundle"), 08 (`:21-24`, `:236-238`), 09 (`:67`, `:130`), 10 (Q1, Q8, R11, the glossary's "Hold"): they still say ownership is enforced around Do and the sizer only, and cite the closed #854. State what holds in the tree this is built on, and what stays open: a write after the last comparison (#1289), a write into another bundle, a row that edits the record, who approved a tick or a decision. That is #1287's "Done when" 3 and 4. The glossary and cycle pages under `template/PCDA/quality-cycle/` (03, 08) only where "held" is explained.
- **Repro instruction:** Hold a bundle by killing `pdca gates` after its row planted an accept. `pdca flow 7 8` drives 8. In another process `hold.unheld([d])` returns `d`, and `publish.held_base_refusal` answers "".
- **External dependencies:** none
- **Test file:** template/tests/test_unfinished_commands.py (new)
- **Citations expected:** Do must cite path:line on the target branch for every change. **Reuse:** start from the matching parts of #1287's second attempt, which Do may open, in the harness instance: `results/issue_1287/iteration-v2/patch.diff` (`cli.py`, `publish.py`, `merge.py`, `revert.py`, `cleanup.py`, `split.py`, `sources.py`, `revalidate.py`, `record.py`, `waves.py`, `manual_test.py`, `hold.unheld`, and in `flow.py` `unfinished_named`, `_not_unfinished`, `_adoptable`, `_runnable`, `_warn_stranded_split_children`) and `results/issue_1287/iteration-v2/test_unfinished_beat_hold.py` (`EveryWayIn`, `MergeModeAndCleanup`, `WhatOutlivesTheDriver`, `TheWaysOut`). Leave out what the earlier slices already brought. The peer to mirror is how `pdca run` asks and settles after the gate-run slice. Import the test fixture from `template/tests/test_unfinished_gate_run.py`; do not copy it, and add no test module without tests.
- **Prior-art check (triage cycles):** By path, 2026-12-26. Merged: `publish.py` `25cbaec`, `45d0335`; `merge.py` `4f7c2ab`, `73a25bb`; `revert.py` `17d13cb`; `cleanup.py` `1afaca3`, `c845e77`; `split.py` `c845e77`, `5ced9bd`; `revalidate.py` `2bd8427`; `sources.py` `27e9a73`; `waves.py` `4f7c2ab`, `b2ee671`; `record.py` `481eab9`; `manual_test.py` `d04cb85`; `cli.py` `3480e0a`, `b1d28ef`; `hold.py` `45d0335`. None asks a record on disk. Open PRs: 1291 (#1129), which edits `leaves.py` elsewhere. Closed-unmerged on these paths: 1088, 983, 975, 967, 649, 648, 639, 638, 637, 600, 599, 598, none about this.
- **Supersedes:** none
- **Disposition hint:** likely-fix
<!-- pdca:end child-4 -->

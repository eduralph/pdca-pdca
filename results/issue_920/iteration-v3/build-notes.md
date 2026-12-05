# Build notes — issue 920 / do-exit-restores-pre-existing-bundle-inputs (iteration 3)

**Result: built.** `patch.diff`: 5 files, +2172 / −66 (the new test is 1161 lines, 47 cells).
The brief's test is at `template/tests/test_do_input_hold.py` (a copy sits at the same path in
this bundle). The C4 gate (`engine/scripts/run-verify.sh`) passes: 47/47 green with the fix;
with the production hunks reverted, 36 of the 47 cells fail (41 failures counting subtests).
All of those are assertion failures, and the module imports. Each rejected iteration-2 behaviour,
put back on its own, turns the cell written for it red (§5, M1–M9). T2 (docs) is clean. T3 has
the same single host-sensitive failure as the pure base, and nothing else (§5).

Everything is cited on the patched tree of the target branch (`eduralph/pdca-harness` @ `main`,
the worktree detached at `71eeff3` "pdca-integrate: issue_917", which carries #976 as merge
`39caa33` / PR #997). "base :N" means the line on `71eeff3` before this patch.

## 0. For the human at sign-off — read first

1. **#977 has not landed, so this is not verified on the #976 + #977 fold.** `71eeff3` has no
   #977 merge and no `template/tests/test_builder_sandbox.py`. The brief builds on "#977's folded
   result" (Success criterion) and lists `test_builder_sandbox.py` under (f). Neither can be run
   here. I built because the input hold runs on every Do, sandboxed or not, and none of the four
   #976 interfaces the brief's stop rule names is missing (§1). #977 edits the same Do launch block
   (`_do_build_command`, `template/src/pdca_harness/leaves.py:3897`): whichever lands second
   rebases over the other there. The hold is taken right before `_invoke_leaf_resilient`
   (`leaves.py:4006`) and closed in the `finally` right around it (`:4026`), so the conflict
   should be mechanical.

   **Still open for you:** (f)'s "#977's `test_builder_sandbox.py` passes unmodified", and the
   carry-forward T3 item "confirm compatibility on the folded #976 + #977 tree", cannot be
   answered until #977 is accepted and folded. Re-run C4 and T3 on that fold before you accept;
   deferred finding 8 is the same point. I did **not** write the builder's
   external-dependency marker for this. This instance has `[driver].dependency_halt = true`
   (`pdca.toml:264`), and a confirmed marker sends the bundle straight to sign-off with no
   gates, reviewer or adversary. That is the path for a patch that cannot be verified. This one
   was built and verified here (§5), and the brief does list #977, under `Depends on`. So the
   marker would have mislabelled it and taken away its review. The gap is stated here instead,
   first.

2. **Where this iteration departs from the brief's letter, and why.** Each one closes a
   carry-forward finding; none widens the scope beyond the brief's own Invariant.
   - (c) lists the sibling names as "`brief.md` plus the Do / Check / sign-off / publish names".
     I added **`notes.json`**: a forged `resolved` record makes a briefless sibling `RESOLVED`,
     which is terminal (`state.py:500`, `:510`, `:398`). (c) opens with "the files that decide
     state", so this is the brief's own rule, applied in full.
   - (c) says the claim helper is called "once at launch and once at exit, each a non-blocking
     try-lock". The exit call is still one non-blocking try-lock, but on "not held" the driver now
     **keeps** that lock while it puts the bundle back (`drive_claim.claim_lock`,
     `drive_claim.py:301`; used at `leaves.py:3874`). This closes the review's T1 race.
   - (d) says a put-back writes through "a short fixed temp name". It is now **short and
     per-writer**: `.pdca-put-back-` plus six random hex digits, made with `O_EXCL` (or as the
     link itself), and one that exists already is passed over, never removed
     (`leaves.py:3551`). A fixed name let two concurrent restorers unlink each other's temp file.
   - (b) did not say what happens when the put-back before a retry fails. That retry is now
     **not started**, and Do refuses (C5).
   - Two rules the brief does not spell out, both fail-closed: a staged copy that would replace
     a file the hold kept is refused (C3, §2.8); and another bundle whose state moved, though
     what is held of it is back, is named and Do refuses (§3.1).
3. **New residual lines in docs 04** (deferred finding 5 asks whether docs 04 may name residuals
   beyond the brief's list). These are true of this design, and I would rather name them than
   leave them out: Dos in two processes do not share copies; a builder can take a sibling's claim
   lock itself (that is deferred finding 4); another bundle's non-state files are not held; a
   builder's moved-aside copy under a new unowned name is left in place. `docs/04-do.md:524-554`.
4. **When lanes overlap, every Do that copied a bundle refuses if that bundle changed.** Which
   lane's builder did it cannot be told, so lane 2 refuses even if its own builder was clean
   (`leaves.py:3863-3894`, docs 04 `:498-504`). A plain re-run of each then builds.
5. **Unchanged from iteration 2, still yours (deferred C1):** a changed rubric snapshot is put
   back before a retry and taken out at the end, not put back, because (f) requires
   `test_evidence_provenance.py` unmodified (`:713-725`, `:749-764`).

## 1. The #976 interfaces the brief assumes, re-checked on `71eeff3` (all hold)

1. `state.EVIDENCE_OWNERS` maps each name to one beat: `state.py:228`; `evidence_owners` `:293`.
2. One `json.dumps`-escaped stderr line and a `DoRefused` raise: `DoRefused` base :2604, `_refuse`
   base :2614, on the `BaseException` paths of `_do_build_command` (base :3193).
3. A scrub of builder-written outputs, and copy-in from `PDCA_DO_OUTPUT`: `_scrub_planted` base
   :2792, `DO_OUTPUT_ENV` base :2592, `_copy_in` base :2972, `_bring_in` base :3051.
4. A pre-launch listing (name + size + hash): `_bundle_listing` base :2755 over `_fingerprint`
   base :2722, compared in `_audit_bundle` base :2771.

Peers mirrored: the refusal line and the `BaseException` clean-up (`_clean_after_builder`, base
:3124); `drive_claim.held` (`drive_claim.py:260`) as the lock pattern of the three-state helper
(same `_claim_file` :88, `act._lock_exclusive(wait=False)`, `_contended` :98); temp name +
`os.replace` for each put-back.

## 2. What changed, per carry-forward finding

1. **C5 — a retry whose inputs cannot be put back is not started.** `_InputHold.before_retry`
   (`leaves.py:3785`) returns False when anything could not be put back or read back, and records
   the attempt (`report.stopped`). `prompt_for` (`leaves.py:3982`) then raises `_RetryStopped`
   (`leaves.py:3700`, a `DoRefused`) before it builds the prompt (`:3991`). The retry wrapper books
   an exception from the prompt callback as that attempt's non-transient failure and stops
   (`_invoke_leaf_resilient`, base :901 inside the `try`, :927-929), so attempt 2 is never
   spawned. `_do_build_command` turns it into Do's one refusal line (`leaves.py:4061-4068`, via
   `_clean_after_builder(..., refuse=True)`, `leaves.py:3154-3178`); the line says "the driver
   did not start attempt 2" (`_HoldReport.own_phrases`, `leaves.py:3360-3363`). Cell:
   `test_a_retry_whose_brief_cannot_be_put_back_is_not_started` (test `:699`).
   *Found by T3 and fixed:* #976's `test_evidence_provenance.py:239`, `:253` call the captured
   `prompt_for(2)` after the Do, to read the retry prompt. A closed hold first read that as "could
   not put back". Now a closed hold returns True (`leaves.py:3794-3795`): once it is closed, no
   attempt of that Do can start.
2. **T3 — the #976 + #977 fold.** Not possible here (§0.1). The host-sensitive failures: §5.
3. **A kept directory swapped for a link.** Nothing is read or written through a link any more.
   `_changes` (`leaves.py:3492-3541`) marks a kept directory that is no longer a real one (a
   link, a file, gone) as changed together with everything kept under it, closed downward
   (`:3508-3514`). `_undo` then moves the link aside, makes the directory again and puts back
   every entry under it, shallowest first (`leaves.py:3605-3632`, `_put_back_one` `:3570`). A
   bundle root that is no longer a directory is not read or written; it is named "could not be
   read back" (`:3505-3507`). Cell: `test_a_kept_directory_swapped_for_a_link_is_put_back_whole`
   (test `:511`), the review's own repro for `sources/` and `iteration-v1/`.
4. **Two lanes of one `pdca flow` run.** The lanes are threads of one process
   (`flow._run_beat_round_pooled`, `flow.py:1003`: `lane.set_current` `:1021`, then per bundle
   `_advance_one` `:1029` → `driver.advance` `:939`). A process-wide registry `_WATCHES`
   (`leaves.py:3696`, guarded by
   `_WATCH_LOCK` `:3697`) holds one `_Watch` per other bundle (`:3680`): the copy the FIRST live
   hold took, the state then, and every hold watching it. A later hold joins that copy instead of
   copying the bundle again (`_InputHold._watch_others`, `leaves.py:3752-3772`). At exit, what one
   hold's check finds is noted on every hold that watches the bundle (`_close_other`,
   `leaves.py:3887-3894`), and a hold leaves the registry when it closes (`_leave_watches`
   `:3774`; `close` `:3810`, which leaves it even when stopped part-way). Cell:
   `test_lane_two_never_takes_lane_ones_forgery_for_the_state_to_put_back` (test `:967`): two
   real Dos on two lane threads, both own bundles claimed by one `drive_claim.Run`, lane 1's
   builder forging a sibling before lane 2 launches and lane 2 closing after lane 1.
5. **A sibling's `notes.json`.** Added to `_SIBLING_NAMES` (`leaves.py:3260`). Cell:
   `test_a_resolved_record_forged_into_a_siblings_notes_is_undone` (test `:860`).
6. **The fixed put-back temp name.** `_put_back_tmp` (`leaves.py:3551-3567`), used by
   `_put_back_one` (`:3587`). `_PUT_BACK_PREFIX` `:3249` joins the scratch prefixes `:3251`, so
   no hold ever keeps or watches such a name. Concurrent restorers of one bundle are also kept
   apart by `_WATCH_LOCK` (lanes) and by the claim lock kept during the put-back (processes).
   Cell: `test_a_put_back_writes_under_a_fresh_name_and_spares_another_writers` (test `:926`).
7. **The exact-path normalisation hole.** Both fixes the review offered, as two independent
   guards: `brief.exact_test_files` keeps a token only if its normalised path still has a `/`
   (`brief.py:214-215`); `_exact_test_paths` keeps only a path `_mine` accepts, the way copy-in
   is bounded (`leaves.py:3663-3669`). So `` `./brief.md` `` exempts nothing, and no path another
   beat owns (`sources/…`, `iteration-v1/…`) can ever be exempt. Cells: test `:545`, `:1062`,
   `:1068`.
8. **C3 (review FAIL) — copy-in replaced a pre-existing prose-only `helper.py`.** `_bring_in`
   computes `found.clash` (`leaves.py:3113-3114`): a Do-owned name the hold kept from before this
   Do (so not an exact test path) for which a copy is staged. The Do refuses, the line names it
   (`own_phrases` `:3347-3350`) and says to move it out before a re-run (`_planted_line`
   `:2875`, `:2882-2888`). Cell: test `:532`.
9. **T1 (review FAIL) — a run took the claim after the exit peek, and the Do undid its edit.**
   `drive_claim.claim_lock` (`drive_claim.py:300-339`) answers held / not held / unknown like
   `claim_state` did, and on "not held" keeps the lock until the `with` block ends;
   `claim_state` (`:342-346`) is now its answer alone. `_close_other` asks it, then reads the
   bundle again and puts it back inside the block (`leaves.py:3874-3882`). A `Run.take` landing
   in that window retries (`_PEEK_RETRIES`, `drive_claim.py:112`) and is refused as held if the
   put-back outlasts the retries: it never gets a bundle whose writes the Do then undoes. Cells:
   `test_no_run_takes_a_sibling_while_the_do_puts_it_back` (test `:895`, which starts the run
   from inside `leaves._undo`), `test_a_free_answer_keeps_the_claim_lock_until_the_block_ends`
   (test `:1101`).

## 3. Other changes this iteration

1. **The state of another bundle is read at launch and at exit** (`_state_of`, `leaves.py:3672`;
   `then` in `_Watch`; `now` at `:3882`, compared at `:3892`). A bundle whose state moved though
   what is held of it is back is named with both states and goes on the "put right by hand" list
   (`_BY_HAND` `:3293`; phrase `:3388-3393`). Example (cell test `:876`): a briefless bundle with
   a `resolved` record reads `UNPLANNED` while it has an `iteration-v*` archive (cycle evidence,
   `state.py:423`); deleting the archive makes it `RESOLVED`. The archive is not held (§4.1).
2. The relayed sibling phrase now says "since the driver copied it, right before a builder
   started" (`leaves.py:3368-3374`): with lanes sharing a copy, the copy can predate THIS
   builder's launch.
3. The held-directory cell (test `:657`) now asserts the hold's own finding ("could not be read
   back, so it was not checked"), not only "by hand", which #976's wording also contains. It was
   green without the fix.
4. Docs 04, "What was there before Do is put back (issue #920)", `docs/04-do.md:431-554`: the
   exact-path rule as normalised and `_mine`-bounded, the C3 refusal, links, the stopped retry,
   `notes.json`, the claim lock kept during the put-back, the state check, the lanes, the temp
   names, and the residuals of §7.

## 4. Alternatives I ruled out, with their cost

1. **Hold all of every other bundle (archives too) instead of naming a state that moved.**
   Measured on this instance's bundle root (187 bundles): the state names held now are 2,281
   files / 21.17 MiB; the `iteration-v*` archives alone add 5,469 files / 93.75 MiB. That is
   past the 64 MiB sibling budget (d), so most of it would be held by hash only, and named,
   not put back — which the state check already does where it matters. It would also decide
   deferred finding 3 (sibling scope), which is the human's.
2. **Lanes: an on-disk baseline shared by lanes and processes.** It would also close the
   two-process case, but the brief rules out "a record file" and "a hash list held outside
   driver memory" (Scope, out of scope). **A process-wide lock around the whole Do** would make
   lane 2 copy only after lane 1 closed, but it serialises the builders, the most expensive step
   of a pooled round, so N lanes build one at a time. **A copy per `pdca flow` round**, taken
   before any lane starts, means passing it from `flow.py` through `driver.advance` into
   `do_build` (three signatures outside the brief's change sites), and it widens the window in
   which a human's write to another bundle is undone, from one Do to the whole round. The
   registry is about 60 lines in the brief's own change site.
3. **C5: a "may I retry" callback on `_invoke_leaf_resilient`.** Sketch: a new
   `may_retry: Callable[[int], bool] | None = None` parameter, `if may_retry and not
   may_retry(attempt + 1): break` before the backoff sleep, and a flag in the caller to tell
   "stopped by the hold" from the last `LeafError` it returns — about 8 lines in a wrapper the
   reviewer and the advisories share, plus its tests. Raising from `prompt_for` needs no change
   there: the wrapper already stops on a non-transient exception from the prompt callback (base
   :901, :927-929). Its cost: one backoff sleep (4 s by default) is spent before the stop.
4. **T1: peek again after the put-back.** That only reports the race afterwards; a run's write
   that was undone cannot be brought back. Keeping the lock is the smallest change that removes
   the window. Its cost: while a Do puts back a sibling that changed (only then), a `pdca flow`
   that starts on that sibling is refused it for that round, as for any live holder.
5. **Symlinked directory: an `lstat` of every path component in `_differs`.** The review's
   second option. It still needs the put-back of every child once the directory is made again,
   which the first option does on its own; marking the whole subtree changed costs one pass over
   the kept directories (`leaves.py:3508-3514`).
6. **Temp name per process (`.pdca-put-back-<pid>`).** The lanes share one pid, so two lanes would
   share it. Random + `O_EXCL` + never removing another's name has no such case.
7. **C3: skip just the clashing file and copy the rest in.** The bundle would then carry a
   test file that is not this Do's next to this Do's patch. #976 refuses the same shape when the
   file is not staged (its `stale` rule, `_bring_in` `leaves.py:3109-3110`); refusing here too
   keeps one rule.

## 5. Verification

- **C4** (`engine/scripts/run-verify.sh`, the project's runner, bounded with `timeout`): green
  47/47; red leg 36 cells / 41 failures, all assertion failures, the module imports. The 11
  cells green without the fix are deliberate "what does not change" guards: the clean builder,
  #976's snapshot rule, the exact-path Do-owned test, the three live-run/skip cells, the
  unchanged helpers, close, stub, iterate and #341.
- **Mutation checks** — each puts one rejected iteration-2 behaviour back, through the same
  runner (a caught mutation fails the green leg, so the runner stops before touching the tree;
  every file restored and compared byte for byte afterwards):
  - M1 fixed temp name, unlinking an existing one → `…fresh_name_and_spares_another_writers`.
  - M2′ each lane copies the sibling at its own launch → `test_lane_two_never_takes…` only,
    with the sibling left holding the forged set.
  - M3 `notes.json` not held → `…resolved_record_forged_into_a_siblings_notes_is_undone`.
  - M4 no normalisation and no `_mine` bound → the `./brief.md` cell and both helper cells.
  - M5 peek, then undo without the lock → `test_no_run_takes_a_sibling_while_the_do_puts_it_back`.
  - M6 retry not stopped → `test_a_retry_whose_brief_cannot_be_put_back_is_not_started`.
  - M7 no clash check → `…never_replaced_by_the_builders_copy`.
  - M8 a link-swapped directory not treated as gone → `…swapped_for_a_link_is_put_back_whole`.
  - M9 no state check → `…state_moved_by_a_file_not_held_is_named_and_refuses`.
- **T2** (`engine/scripts/run-docs-check.sh`): docs lint clean, site render + link audit clean.
- **T3** (`engine/scripts/run-suite.sh`), with the fix: driver suite 3358 tests, 1 failure;
  root suite 52 tests, 1 failure. On the pure base `71eeff3` (fix and test set aside, same host,
  same runner): driver suite 3311 tests, root suite 52, **the same failures**. 3358 − 3311 is
  the 47 new cells. The one failing test is
  `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`['PATH'] != []`, a host PATH difference, in a file this patch does not touch). The root
  suite's `test_render_then_slice` fails only because it runs that same driver suite inside the
  render. The frozen iteration-2 gate log has the same single failure
  (`iteration-v2/gate-logs/T3-suite.log:1460`, `:3483`). The review copy's
  `test_leaf_sandbox_install.py:1299` (bwrap trust) does not fail on this host. Both are
  host-sensitive, not this patch. The first T3 run of this iteration found two real errors,
  in #976's `test_evidence_provenance.py:239` and `:253`; fixed (§2.1), then re-run as above.
- **(f)**: `test_check_resume`, `test_gate_logs`, `test_cycle_evidence` and
  `test_evidence_provenance` pass unmodified in that run. `test_builder_sandbox.py` does not
  exist (§0.1).
- **Commit hooks** (`.pre-commit-config.yaml`: the machine-local-file guard and gitleaks ×2),
  `pre-commit run --files` over the five files with the change staged on top of `71eeff3`, so
  both the staged-diff scan and the staged-blob scan read it: Skipped (no machine-local file) /
  Passed / Passed. No formatter or linter is configured. Every added line is ≤ 100 columns,
  like the surrounding code (docs: ≤ 91).

## 6. Refuting my own test

- **(a) Genuine red? Yes.** The C4 runner reverts the production hunks (`git apply -R`, tests
  excluded) and runs the module: 36 cells / 41 failures, every one an `AssertionError`, and the
  module imports, because every new symbol is reached through `getattr` (or `create=True` for the
  `leaves._undo` hook) and the limits are spelled in the test. Restored, 47/47. Beyond the
  revert, M1–M9 show each new cell is red for the specific rejected behaviour it was written for.
- **(b) Production path? Yes.** Every Do cell runs `driver.advance` (or `leaves.do_build`) on a
  command-mode builder: the real `_do_build_command`, a real lane worktree on a local git target,
  the real rubric snapshot, the real #976 audit and copy-in, the real `drive_claim` flocks. Only
  the builder process is faked (`leaves._invoke_leaf_resilient`); the two retry cells fake only
  the spawn (`leaves._invoke`), so the real retry wrapper calls the real `prompt_for`. The lane
  cell runs two real Dos on two threads pinned to two lane slots, as a pooled round does. The T1
  cell wraps the real `leaves._undo` and calls it. Faults are injected only at the OS edge:
  `os.replace` raising `EACCES` for one path, `act._lock_exclusive` raising `ENOLCK` for one
  claim file, `os.urandom` returning a taken name once, mode-000 files.
- **(c) Fixture includes the fault? Yes.** The fake really renames directories and links their
  names, forges a sibling while another lane's Do is about to start, writes `resolved` into a
  sibling's `notes.json`, deletes a sibling's archive, starts a real `drive_claim.Run` on the
  sibling while the Do puts it back, leaves another writer's temp files in place, and fails the
  brief's put-back before attempt 2. The forged sibling reads COMPLETE / RESOLVED on the base.
  The mode-000 cells skip as root; the runner here is uid 1000, so they ran.

## 7. Residuals (docs 04 `:524-554`)

- A driver killed mid-Do after a rewrite: nothing is put back.
- A process the builder leaves running writes after the exit check.
- A file over 1 MiB, or past its budget, is named once, at the Do that changed it.
- A bundle a live run holds is not checked, and a builder can make a bundle read as held by
  taking its claim lock itself (deferred finding 4; #977 confines the builder).
- Of another bundle only what decides its state is held; a change to the rest is not put back,
  only a state it moves is named.
- Two Dos in two processes do not share copies: a Do that starts after the other's builder
  forged an unclaimed bundle copies the forgery, and puts it back if the other Do undid it
  first. Within one `pdca flow` run the lanes share one copy.
- A bundle directory the builder created is not checked.
- A new top-level entry no beat owns is neither held nor taken out (#976 audits only owned
  names): the moved-aside copy of a directory the builder replaced with a link stays there,
  unnamed; the directory itself is put back.
- A legitimate write to another bundle that no live `pdca flow` holds is undone and lost, from
  the copy (at the launch of the first lane that took it) to the exit check.
- `build.memory.jsonl` / `build.error.log` forgery is not held.
- A second Ctrl-C while the hold puts files back stops it part-way; the line then does not
  name what it had not reached.

## 8. Housekeeping — files outside my three artifacts

- `/tmp/claude-1000/c4-920-v3.log`, `c4-920-v3b.log`, `t2-920-v3.log`, `t3-920-v3.log`,
  `all.txt`, `red.txt`: runner output and cell lists I sent outside the worktree and the
  bundle, by mistake. They hold only test output; please delete them (with iteration 2's
  `/tmp/claude-1000/c4-920.log`, still there). I did not remove anything myself.
- `results/issue_920/.scratch/`: the empty directory iteration 2 left; still there.
- The worktree: to run T3 on the pure base I set the change aside in one temporary local
  commit (`a6923f1`, `--no-verify`, placeholder identity `pdca-wip`, never pushed), checked out
  `71eeff3`, then went back and reset it away (`git reset --soft 71eeff3`, hooks, `git reset`).
  The worktree is on `71eeff3` with the change uncommitted and the new test intent-to-add
  (`git add -N`); `git diff` there is byte-identical to `patch.diff`. The unreferenced commit
  goes with git's gc. No stash was used. Nothing was pushed and no PR was opened.

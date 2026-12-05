# Build notes — issue 920 / do-exit-restores-pre-existing-bundle-inputs (iteration 2, built)

**Result: built.** `patch.diff` (5 files, +1618 / −53, of which the new test is 858 lines), the
brief's test
`template/tests/test_do_input_hold.py` (35 cells), docs 04 updated. The C4 gate
(`engine/scripts/run-verify.sh`) passes: green 35/35 with the fix, red with the production hunks
reverted (28 failures over 35 tests, all assertion failures, the module imports). The whole driver
suite is unchanged apart from the new tests (3311 → 3346 tests, the same single failure as on the
base, see §5).

The previous file at this path recorded fifty iteration-2 launches that stopped before building,
because the base then (f4df6fb) had none of #976's four interfaces. The base now (`71eeff3`,
"pdca-integrate: issue_917") carries #976 (merge `39caa33`, PR #997), and all four hold (§1), so
the brief's stop condition is not met and this launch builds.

## 0. For the human at sign-off — read first

1. **#977 has not landed on this base.** `template/tests/test_builder_sandbox.py` does not exist,
   and `git log 71eeff3` shows no #977 merge. The sandbox commits that are there (`748203d`,
   `831451b`, `433bbf3`, `5f11cf1`, `8c67fa1`) belong to other issues, among them #934's and
   #935's (merges `1b92a9e`, `2421f37`). None adds #977's builder sandbox or its test. The brief's ordering note says "Wait for
   #977 (human, 2026-11-25)", but its explicit stop rule names only #976's four interfaces, which
   hold. I built because the input hold runs on every Do, sandboxed or not (Success criterion,
   first sentence), so nothing in this slice depends on #977. Two consequences:
   - (f)'s "#977's `test_builder_sandbox.py` passes unmodified" **cannot be run here**: the file
     does not exist. Re-run it on the fold once #977 lands.
   - #977 changes the same Do launch block. This patch changes `_do_build_command`
     (`template/src/pdca_harness/leaves.py`, base :3193-3335). Whichever lands second rebases over
     the other there. The hold is taken right before `_invoke_leaf_resilient` and closed in a
     `finally` around it, so the conflict should be mechanical. You decide whether to land this
     before #977 or hold it.
2. **The rubric snapshot is taken out at the end, not put back.** This conflicts with one case
   line. The case list says "Builder rewrites … `rubric-snapshot.md` → put back". But (f) requires
   #976's `test_evidence_provenance.py` to pass unmodified, and two of its cells assert that the
   changed snapshot is GONE after the refusal (`test_evidence_provenance.py:713-725`, `:749-764`).
   I kept #976's rule for the end of Do (taken out, named, and the next Do takes it again from the
   target). I put it back only before a retry's prompt, which is what (b) asks for ("Attempt 2 then
   reads the driver's … `rubric-snapshot.md`"). Either way the forged text never reaches the
   reviewer, which is the invariant. Pinned by
   `test_a_rewritten_rubric_snapshot_never_reaches_the_reviewer` and the retry cell.
3. **Residual not named in the brief: new bundle directories.** A builder can create a NEW
   `results/issue_X/` holding a forged set, and it reads COMPLETE (checked:
   `state.state` returns `COMPLETE` for patch + passing gates + accepted SUMMARY, with or without a
   `brief.md`). The brief scopes (c) to bundles that exist before launch ("every OTHER bundle
   directory … that no live run holds", invariant: "files that existed before Do"), so I named it
   as a residual in docs 04 and did not build it. Cost to close it, sketched: about 15 lines in
   `_InputHold.close`. Re-list `_sibling_bundles`, take the ones whose real path was not there at
   launch, ask `claim_state` for each, and name (not remove) any that holds a later-beat file or
   `patch.diff`, then refuse. It needs a policy call, because a `pdca plan` in another shell
   legitimately creates bundles. Suggest a follow-up issue.
4. **A legitimate write to another bundle during a Do is undone (the brief's residual, stated in
   docs 04).** Only `pdca flow` takes drive claims (`cli.py:585`). A `pdca signoff`, `pdca run` or
   `pdca publish` in another shell holds none, so its writes to another bundle's state files during
   a Do are undone. The refusal line says so and names each path (the brief's redo hint; I added
   the commands that take no claim to the line's example).

## 1. The #976 interfaces the brief assumes, re-checked on the base (all hold)

1. `state.EVIDENCE_OWNERS` exists and maps each name to one beat: `state.py:228-281`
   (`evidence_owners` :293).
2. One-line `json.dumps`-escaped refusal and a `DoRefused` raise on a `BaseException` path:
   `DoRefused` `leaves.py:2604`, `_refuse` :2614, `_planted_line` :2837. The `BaseException`
   handling is in `_do_build_command` (:3299-3335).
3. Scrub and copy-in from an output directory: `_scrub_planted` :2792, `DO_OUTPUT_ENV` :2592,
   `_bring_in` :3051.
4. Pre-launch listing (name + size + hash): `_bundle_listing` :2755 (`_fingerprint` :2722).

Base anchors for the brief's df948a5 citations: `_do_build_command` :3193, `prompt_for` :3279,
launch :3290, `_build_prompt` :3344, `_record_loop_attempt` :2487, `_resolved_builder_family`
:5415, `ensure_notes` :1485. `_do_residue` (brief `leaves.py:2442`) is `_do_owned_names` :2645 on
the base, renamed by #976. `_stub_build` is at :3446. `brief.test_files` is `brief.py:181-193`.
`drive_claim.held` is `drive_claim.py:260-290`. Readers this protects: `assemble.py:461` (the
cleared filter) and `:553` (the record's atomic write), `autoiterate.py:228`, `:259`,
`driver.py:222`, `:247`, `:363`, `:484`, `sources.py:46`.

## 2. Where the base differs from the brief (followed the base)

- **#976 already NAMES a changed Plan input, but does not put it back.** The brief says #976 "does
  not check Plan-owned inputs at all". On the base, `_audited` (`leaves.py:2748`) lists every
  top-level name an owner other than Do owns, including `brief.md`, `notes.json`, `sources`,
  `plan-advisory-*` and `iteration-v*`. A change to one is named "not put back (#920)", and that
  one Do refuses (`_audit_bundle` :2771). The next Do "builds on them as they are and does not
  flag them again". So on this base the red legs show up as "the file stays rewritten" and "the
  next Do builds on it". The brief's "the bundle reaches BUILT" happens only at that next Do.
  Example: in `test_a_finding_appended_to_the_cleared_record_is_back_in_section_6`, the first Do
  refuses on the base too, then the re-run reaches BUILT and §6 lacks the finding. The cell fails
  on the base at its byte check first.
- **`_do_residue` → `_do_owned_names`** (above). Unchanged by this patch; its output is pinned by
  `test_brief_test_files_and_the_do_owned_names_are_unchanged`.

## 3. What changed (patched tree lines; base = 71eeff3)

`template/src/pdca_harness/leaves.py`
- `:61` imports `drive_claim`.
- `:3227-3725`, new section "What was in a bundle before Do is put back (#920)":
  - Limits: `HOLD_FILE_CAP` (1 MiB) :3227 and `HOLD_BUDGET` (64 MiB, one per side) :3231.
  - The put-back temp name `_PUT_BACK_TMP = ".pdca-put-back"` :3234, and the driver scratch names
    the hold never keeps :3236.
  - Do's own files :3239. The names kept in a sibling :3243-3245: brief, close marker,
    `publish.json`, and every name `EVIDENCE_OWNERS` gives to do / check / signoff.
  - `_HeldEntry` / `_TreeCopy` / `_Put` :3248-3270.
  - `_HoldReport` :3273, the found paths and their line phrases (`own_phrases` :3309,
    `sibling_phrases` :3336).
  - `_not_named_twice` :3361 keeps #976's audit from naming a path the hold already named.
  - `_held_top` :3372, `_read_kept` :3384 (one `O_NOFOLLOW` fd: bytes up to `room`, then
    hash only), `_keep_tree` :3409 (level by level, so top-level files get the budget first; never
    through a link), `_differs` :3439, `_changes` :3456.
  - `_put_back_one` :3502: every parent must be a real directory; written via
    `.pdca-put-back` + `os.replace`, mode restored.
  - `_undo` :3545 (added entries out first, then shallowest-first put-back; directory modes set
    last), `_sibling_bundles` :3575 (`issue_*` under the bundle root and `completed/`, deduped by
    real path, this bundle excluded), `_exact_test_paths` :3603.
  - `_InputHold` :3610: `take` :3628 (own copy, then each sibling by `claim_state`; any
    `OSError` refuses before launch); `before_retry` :3655; `close` :3669 (`_close_own` :3696,
    `_close_sibling` :3708, which asks the claim again at exit).
- `_do_build_command` :3728:
  - `exact` is read from the brief before the worktree is set up (:3752).
  - `hold = _InputHold.take(...)` comes right after `_bundle_listing`, inside the existing
    pre-launch `try` that drops the output directory on any `BaseException` (:3820).
  - `prompt_for` calls `hold.before_retry()` for attempt ≥ 2 (:3833).
  - The `_invoke_leaf_resilient` call is wrapped in `try/finally: found = hold.close()` (:3854),
    so a return, a raise and a Ctrl-C all close the hold before #976's paths run.
  - `found` is passed to every `_clean_after_builder` / `_bring_in` call (:3861, :3871, :3876,
    :3883, :3891).
- `_planted_line` :2841, `_bring_in` :3066 and `_clean_after_builder` :3145 take `found`, refuse
  or print when it is non-empty, render its phrases on #976's ONE line, and give the right next
  step (:2882-2887). #976's phrase for a changed file now says the driver holds no copy of it,
  and keeps "a `pdca flow` run can start by itself", which #976's test reads.

`template/src/pdca_harness/drive_claim.py:293-329`
- `CLAIM_HELD` / `CLAIM_FREE` / `CLAIM_UNKNOWN` and `claim_state`. Same `_claim_file`, same
  `act._lock_exclusive(fh, wait=False)` and `_contended` as `held`. Any other `OSError` opening or
  locking the file is `unknown`. `held` (:260-290) is untouched.

`template/src/pdca_harness/brief.py:196-212`
- `_EXACT_TEST_RE` and `exact_test_files`: backticked tokens of the Test-file field that contain a
  `/` and end in `.<ext>`, deduplicated. `test_files` (:181-193) is untouched.

`docs/04-do.md`
- :384-394: the #976 bullets now say "put back" and describe the retry put-back of the snapshot.
- :407-430: the sibling-forgery residual is "Closed by #920", and so is the changed-in-place
  residual.
- :431-517: new section "What was there before Do is put back (issue #920)": what is held, when,
  other bundles and the three claim states, limits, and residuals.
- T2 checks (`engine/scripts/run-docs-check.sh`): lint clean; render and link audit clean,
  including the two in-page anchors.

## 4. Design choices, and what I ruled out

- **One owner, `_do_build_command`.** The copy is taken there, after the driver's own writes
  (`_record_loop_attempt` :3747 on the patched tree, then the first `_build_prompt`, which writes
  `rubric-snapshot.md`) and right before the launch. It is closed in the `finally`, and nothing in
  `driver.py` touches it. A failure before `take` launches nothing, and the existing handler drops
  the output directory.
- **Own bundle: every entry but Do's.** Excluded are `patch.diff`, `build-notes.md`, the brief's
  exact test path(s), the two wrapper logs and the driver's scratch names. Directories are kept
  whole (everything under `sources/`, `iteration-v*/`). A NEW top-level entry is left to #976's
  audit (planted → taken out). The brief: "A NEW `iteration-v*` is #976's plant".
- **Siblings: only what decides state,** per (c). A sibling with no `brief.md` is still checked.
- **Claim asked twice, held at either check → skipped.** Mutation M4 (no launch check) and M3 (no
  exit check) each turn one cell red (§5).
- **Fail-closed reads.** `_differs` counts an unreadable entry as changed. A directory that cannot
  be listed at close is named "could not be read back". Any `Exception` inside `close` names the
  bundle unchecked, so the Do still refuses. `close` never raises an `Exception`, so it cannot
  replace the builder's own error.
- **Rejected: `drive_claim.held` for the decision.** It reads an unopenable or unlockable claim as
  NOT held (`drive_claim.py:276-280`), which here would undo a live run's writes. The brief rules
  this out too.
- **Rejected: one shared 64 MiB budget.** That gives 54 MiB to the siblings when this bundle holds
  10 MiB. Mutation M2 turns `test_this_bundles_copy_does_not_share_its_budget_with_other_bundles`
  red.
- **Rejected: a hash list or record on disk.** Out of scope (brief), and the builder can write
  anything on disk.
- **Rejected: copying whole sibling bundles.** Over (c)'s scope. On this instance that would read
  every file in 187 bundles instead of 2,136 state files.
- **Cost, measured on this instance** (`pdca-pdca/results`, read-only stat walk): 187 bundles,
  2,136 held files, 20.7 MiB in all, 0.03 s to walk. The hold reads and hashes those 20.7 MiB at
  launch and again at exit, plus 2 × 187 non-blocking `flock` peeks.
- **Rubric snapshot**: see §0.2.

## 5. Verification

- **C4 gate**: `PDCA_BUNDLE=… PDCA_WORKTREE=… engine/scripts/run-verify.sh` →
  "PDCA-EVIDENCE: C4 PASS — red without the fix, green with it". Green: "Ran 35 tests … OK". Red:
  "Ran 35 tests … FAILED (failures=28)".
- **Red leg by hand** (base production files over the new test): 23 tests fail, 28 failures with
  subtests, every one an `AssertionError`. Examples:
  - `'COMPLETE' != 'PLANNED'` for the forged sibling.
  - "attempt 2 read attempt 1's brief".
  - "the forged hint stayed".
  - "the builder was started" (unreadable file).
  - `'not restored' not found in …` (#976's line says "not put back (#920)").
  - "drive_claim.claim_state is missing", "brief.exact_test_files is missing".
  The 12 tests green on the base are deliberate "unchanged / must not over-reach" cells: clean
  builder, rubric snapshot, exact-path exemption, live-run sibling, mid-build claim, held at launch,
  unreadable directory, unchanged helpers, close, stub, iterate, #341.
- **Mutation checks**, each run against the full module, each a one-line change, each turning
  exactly the cell meant to catch it red:
  - M1, no exact-path exemption → the exact-path cell (in-place subtest).
  - M2, a shared budget → the separate-budget cell.
  - M3, no exit claim check → the mid-build-claim cell.
  - M4, no launch claim check → the held-at-launch cell.
  - M5, no put-back before retry → the retry cell.
  - M6, no per-file cap → the cap cell and the limits cell.
- **(f)**: `test_check_resume`, `test_gate_logs`, `test_cycle_evidence` and
  `test_evidence_provenance` pass unmodified (120 tests together with the new module).
  `test_builder_sandbox.py` does not exist on the base (§0.1).
- **Whole suite** (`engine/scripts/run-suite.sh`): driver suite 3346 tests, 1 failure. Root suite:
  52 tests, 1 failure. On the pure base (fix and test out) the same: driver 3311 tests, root 52
  tests, the same single failure. That failure is
  `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`['PATH'] != []`, a host PATH difference); the root suite's `test_render_then_slice` fails only
  because it runs that same suite inside the render.
- **Commit hooks** (`.pre-commit-config.yaml`: the machine-local-file guard + gitleaks ×2), run over
  the five files: Skipped / Passed / Passed. There is no formatter or linter configured; every
  added line is ≤ 100 columns, like the surrounding code.

## 6. Refuting my own test

- **(a) Genuine red? Yes.** I reverted the three production files to `71eeff3` and kept the test
  (once by hand, once by the C4 gate's `git apply -R`). It fails: 23 tests / 28 failures, all
  assertion failures, and the module imports, because every new symbol is reached through
  `getattr` and the limits are spelled in the test. Restored, it passes 35/35.
- **(b) Production path? Yes.** Every Do cell runs `driver.advance` (or `leaves.do_build`) on a
  command-mode builder: real `_do_build_command`, real `worktree.ensure` lane on a local git target,
  real rubric snapshot from the target's `RUBRIC.md`, real #976 audit and copy-in. Only the builder
  process is faked (`leaves._invoke_leaf_resilient`). The retry cell fakes only the spawn
  (`leaves._invoke`), so the real retry wrapper calls the real `prompt_for`. The §6 cell runs the
  real Check and assembly (`signoff.open_needs_human`). The claim cells use real
  `drive_claim.Run` flocks. The faults are injected with `act._lock_exclusive` raising `ENOLCK`
  for one claim file, `os.replace` raising `EACCES` for one destination, and mode-000 files and
  directories. Nothing of mine is mocked.
- **(c) Fixture includes the fault? Yes.** Each failing element is real and present:
  - The fake actually rewrites, deletes or adds the file during the build, in this bundle and in
    other `issue_*` directories, including `completed/`.
  - The forged sibling reads COMPLETE on the base.
  - The live-run cells hold a real claim.
  - The unknown-claim cell really fails the lock.
  - The size cells really write 1 MiB + 1 byte, 66 × 1 MiB and 70 × 1 MiB files (sparse).
  - The unreadable cells really chmod 000. They skip as root, as the suite's other mode-000
    cells do. The runner here is uid 1000, so they ran.

## 7. Residuals (also in docs 04)

- A driver killed mid-Do after a rewrite: nothing is put back.
- A process the builder leaves running writes after the exit check.
- A file over 1 MiB or past the budget is named once, at the Do that changed it.
- A sibling held by a live run is not checked.
- A legitimate write to an unheld sibling during the Do is undone and lost (§0.4).
- A bundle directory created during the Do is not checked (§0.3).
- `build.memory.jsonl` / `build.error.log` forgery is not held.
- A deleted sibling directory gets back only its state files, not its `notes.json` / `sources/`.
- A second Ctrl-C while the hold is putting files back stops the put-back part-way; the line then
  does not name it.

## 8. Housekeeping — files outside my three artifacts

- `results/issue_920/.scratch/`: an empty directory I created by mistake earlier in this session.
  I did not remove it (no `rm` here). It has no owner and nothing reads it; please delete it.
- `/tmp/claude-1000/c4-920.log`: I sent the C4 gate's output there, outside the worktree and the
  bundle, by mistake. It holds only that run's test output; please delete it.
- In the worktree I used temporary WIP commits (no stash) to revert and restore for the red legs
  and mutation checks. Each was undone with `git reset --soft HEAD~1`. The worktree is on `71eeff3`
  with the change uncommitted, identical to `patch.diff`.

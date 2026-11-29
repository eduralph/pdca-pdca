# Build notes — issue 976 / do-copy-in-and-refuse-planted-later-beat-evidence (iteration 2)

Target: `eduralph/pdca-harness @ main`, worktree base `f4df6fb` (`pdca-integrate: issue_935`,
the stack base `pdca-integration/main-r940f92e39f76`). Line numbers are in the patched tree
unless marked "base". Patch: 9 files, 121 627 bytes (iteration 1 was 130 804 bytes), under
the 125 KB size backstop.

## What changed since iteration 1 (the carry-forward)

I kept the approach and the slice, rebuilt `leaves.py` from base so the diff stays small, and
made these changes:

1. **Claude `--add-dir <output dir>` (permitted).** Kept (`leaves.py:3059`), the
   `test_do_confine.py` claude assertion change is kept, and docs 04 now tells #977 the
   grant is already there (`docs/04-do.md:348`).
2. **Sibling-bundle forgery (do not widen the audit).** Not widened. The claim "trustworthy
   even when the builder is not confined" is gone; docs 04 now says the checks guard the
   bundle being built and do not look at any other bundle (`docs/04-do.md:396-398`), and
   names the residual: an unconfined builder can write a forged set into ANOTHER bundle,
   which then reads COMPLETE and is never re-built, so its own checks never run; #977
   closes it for a confined builder, the unconfined cases go to #920
   (`docs/04-do.md:401-404`). The code comment over the section says the same
   (`leaves.py:2452-2458`: "in this bundle, not its siblings").
3a. **Staged provenance for `build-notes.md` and the brief-named test(s) (C5).**
   - The pre-launch listing now also fingerprints every Do-owned path (`patch.diff`,
     `build-notes.md`, the brief's test paths, including nested ones like
     `tests/test_x.py`): `_bundle_listing` `leaves.py:2602-2607`.
   - The audit has a fourth class, `direct`: a Do-owned path that copy-in did not bring and
     that appeared or changed while the builder ran (`_audit_bundle` `leaves.py:2631-2632`).
     `patch.diff` moved from the "planted" special case into this class.
   - After exit 0 (`_bring_in` `leaves.py:2911-2923`): every `direct` entry is taken out.
     If the output directory holds a copy of that name (a `patch.diff` for the close
     marker), copy-in brings the copy in and ONE line names the direct writes
     (`leaves.py:2946-2949`). If it holds none, Do refuses (`unstaged`, `:2916`).
   - A Do-owned file that was in the bundle BEFORE launch, is unchanged, and has no staged
     copy (`stale`, `:2918`) also refuses, and is left where it is (it is not this Do's to
     delete). So copy-in can no longer skip a missing staged source while a bundle copy
     survives (the old `continue` at copy-in, now `leaves.py:2824`, is only reached for
     names with no bundle copy).
   - A failed / raised / interrupted builder gets the same scrub of `direct` entries
     (`_clean_after_builder` `leaves.py:2967`).
   - Test cells: `test_notes_written_only_into_the_bundle_are_taken_out_and_refused`
     (`test_evidence_provenance.py:395`, the notes carry a `NEEDS-HUMAN external
     dependency:` line, the marker `dependency_halt.adjudicate` reads, base `driver.py:85`),
     `test_do_files_written_both_ways_end_as_the_staged_copies_and_are_named` (`:408`),
     `test_a_do_file_from_before_with_no_staged_copy_refuses` (`:432`).
3b. **Rubric snapshot across real retries (T5).** The cause was the retry path re-reading
   the rubric: `prompt_for(attempt ≥ 2)` called `_build_prompt`, which called
   `rubric_mod.for_builder` → `rubric.load`, and `load` re-creates a missing snapshot
   (base `rubric.py:188-199`). Now the rubric text is read once, before attempt 1
   (`leaves.py:3098`), and every retry's prompt is built from that text
   (`leaves.py:3113-3114`; `_build_prompt(rubric=…)` reads it only when none is passed,
   `leaves.py:3192`). A snapshot deleted by attempt 1 stays deleted, and the final audit
   sees it gone. Test cell: `test_a_snapshot_deleted_by_attempt_one_is_not_recreated_by_
   attempt_two` (`test_evidence_provenance.py:623`). This cell fakes `leaves._invoke`, one
   level below the wrapper, so the REAL `_invoke_leaf_resilient` retry loop runs (attempt
   1 dies with a transient `LeafError`, the wrapper retries, attempt 2 exits 0).
3c. **Early-refusal log wording.** Fixed at the cause instead of rewording: the hold now
   runs in `do_build` before the log clear and outside the capture
   (`leaves.py:2401-2404`), so a refusal before launch never writes `build.error.log`
   and never prints a line about it. The iteration-1 `run["cleared"]` bookkeeping, the
   `_clear_build_logs` helper and the "still holds the record of the Do before" line are
   gone; the capture block is base code again (`leaves.py:2430-2449`). Test cell:
   `test_a_refusal_before_launch_writes_no_log_and_claims_none`
   (`test_evidence_provenance.py:499`): two refused advances in a row, no
   `build.error.log` is ever written, no "record of the Do before" text.
4. **Cheap wins.** Refusal cells assert `DoRefused` (reached as
   `getattr(leaves, "DoRefused", None)`, with a never-raised stand-in class when it is
   missing, `test_evidence_provenance.py:41`), and `_run` turns a wrong exception into a
   failed check (`:200-210`), so the red leg is assertion failures only. The pre-launch
   owned list goes to `_report_failed_do` through `run["owned"]` (`leaves.py:3038`,
   `:2447`), so the report no longer re-reads the brief after the builder ran.
5. **New, found while re-reading: the scrub never works through a linked directory.** The
   new nested-path audit made it possible for the scrub to follow a link: a builder that
   made `t -> /elsewhere` in the bundle and wrote `/elsewhere/x.py`, with the brief's test
   at `t/x.py`, would have had the driver rename and delete `/elsewhere/x.py`. `_scrub_planted`
   now refuses any entry with a non-directory (a link) above it and reports it as stuck,
   which fails closed (`leaves.py:2646-2647`, helper `_lmode` `:2667`). Test cell:
   `test_the_clean_up_never_removes_through_a_linked_directory` (`:418`). I checked it binds:
   with the guard disabled it fails with "the driver removed a file outside".

Size: the patch went from 130 804 bytes to 121 627 bytes while adding the cells above. Most
of the saving is shorter docstrings in `leaves.py` and `state.py`, dropping the module
docstring hunk, keeping more base text in `_report_failed_do` / `_retry_notice`, folding
`_prepare_launch` / `_Launch` / `_found` / `_inside` / `_clear_build_logs` away, and
removing two cells from the new test that duplicated `test_do_confine.py` (codex grant,
claude cwd).

## What the change does (whole slice)

- **Owner table** `state.py:188-296`: `EVIDENCE_OWNERS` (`:206`), one owner per name from
  plan / do / driver / check / signoff. The shared `*.error.log` / `*.memory.jsonl` globs
  (base `state.py:164`) are split: `build.*` → driver, `plan-advisory-*.*` → plan,
  `check-*.*` → check (the only `*.error.log` writers are `build`, `check-review`,
  `check-advisory-<id>`, `plan-advisory-<id>`: `leaves.py:87`, `state.py:77`,
  `leaves.py:4826`, `:5528` base numbering). `CYCLE_EVIDENCE_ONLY` and `publish.json` are
  the driver's. `SURVIVES_ITERATE` (`:266`), `later_beat_evidence` (`:284`). The old lists
  and their readers (`_archive_iteration`, `is_resolved`) are untouched.
- **Hold** `_hold_before_do` `leaves.py:2490`, called first in `do_build` (`:2404`) for a
  command builder only, before the log clear and before `_record_loop_attempt`.
- **Output directory** `_new_output_dir` `leaves.py:2531` (`<instance>.pdca-do/<bundle>-…`,
  fresh per Do, shared by its retries, checked to lie outside the bundle and the
  worktree), passed as `env["PDCA_DO_OUTPUT"]` (`:3076`), named by `_build_prompt`
  (`:3208`), `_retry_notice` (`:3259`) and watched by the heartbeat (`:3123`). Granted to
  every family with a grounding flag on top of its old grants (`:3049`, `:3059`, `:3073`,
  `:3075`); the codex bundle grant stays.
- **Copy-in** `_bring_in` `:2891`, `_copy_in` `:2811`, `_dest_refusal` `:2719`, `_new_copy`
  `:2786`, `_undo_copy_in` `:2764`, read-back `_copy_in_left_unsafe` `:2862`. Only the
  names read from the brief before launch, `patch.diff` last, normal file mode, symlinked
  or foreign-owned destinations refused, two-phase with rollback (files, then dirs).
- **Refusal / scrub** `_audit_bundle` `:2618`, `_scrub_planted` `:2636`, `_planted_line`
  `:2681` (one line, every name through `json.dumps`), `DoRefused` `:2473` (message names
  no path). `BaseException` path `:3137-3144` and `:3148-3155`.
- **Prompts / docs**: `template/agents/builder.md.jinja:45-52`, `template/AGENTS.md.jinja:20-26`
  (builder part only), `docs/04-do.md:333-412`, `docs/08-command-reference.md:477`. The
  `.claude/agents/builder.md.jinja:16-18` cwd comment is left for #977, as the brief says.

## Deviations from the brief

- **Claude `--add-dir <output dir>`** and the `test_do_confine.py:84` cell's expected argv:
  a deviation from brief (a), PERMITTED at the iteration-1 sign-off (carry-forward item 1).
  Without it a claude builder under `--permission-mode acceptEdits` cannot write outside
  its cwd + `--add-dir` dirs, so it could never stage its outputs.
- **`test_do_confine.py:108` extended, not byte-identical**: its exact
  `assertEqual(extra_argv, ["--add-dir", str(d)])` cannot hold once the output directory
  is a second root. It now asserts the bundle pair is first and the output-directory pair
  follows, and that the output directory is outside the bundle and the worktree.

## Judgment calls

- **3a: refuse, not just name, when a Do-owned file has no staged copy.** The carry-forward
  allows "refused/named". I refuse because `build-notes.md` is read downstream
  (`assemble.py:433` §6 items, `dependency_halt.py:152`): silently dropping a
  bundle-written one would change what Check and the human see, and keeping it would let
  a non-staged file reach Check. When a staged copy exists the direct write is replaced
  and named, exactly like the `patch.diff` rule the brief gives in (c).
- **3a: a stale Do-owned file (there before launch, unchanged, not staged) is left in
  place.** A legitimate PLANNED holds none (an iterate archives `build-notes.md` and the
  test, base `driver.py:465-487`; a failed Do copies nothing in), so it can only be
  residue from an older harness or the operator. Deleting it is not this Do's call; the
  line says to move it out.
- **Brief-named paths under a first part some beat owns** (`gate-logs/x.md`, or a token
  like `notes.json` picked out of the test field) are kept in the copy-in list so a staged
  one is refused (`_dest_refusal` `:2724`), but are never audited or treated as stale
  (`_mine` `:2506`), so a Plan file is never refused or removed as "Do's".
- **Advice after a refusal with nothing held** says "read the 'Do refused' line above
  before a plain re-run, which builds again in a fresh output directory", not "starts Do
  again" (brief (c)) and not "refused until moved" (false there).
- **Listing failure before launch** now raises the plain `OSError` (after the output
  directory is removed), not a `DoRefused`; it is a setup failure, captured in
  `build.error.log` like the others. A failure to list after the builder ran is still a
  `DoRefused` with the scrub (`:2901-2910`).
- `signoff-decision` before a rebuild: removed on every path into ITERATE_DO, base
  `flow.py:125` (repair), `:165` (no SUMMARY), `:205` (after `signoff.record`); the
  auto-iterate cell asserts it is gone before the archive (`test_evidence_provenance.py:777`).

## Existing tests changed, and why

- `template/tests/test_do_confine.py` (unchanged from iteration 1, as the sign-off asked):
  claude cell's expected argv gains the output-directory pair; codex cell extended per
  brief (6); stderr redirected in both (copy-in prints "exited 0 but left no patch.diff"
  for a fake that writes nothing).
- `template/tests/test_builder_retry.py` (unchanged from iteration 1): `_RECORD` also
  records each spawn's `$PDCA_DO_OUTPUT`; `_output_dir` helper; tearDown removes
  `<tmp>.pdca-do`; the scripts that "do work" write into `$PDCA_DO_OUTPUT`;
  `_PLANTS_A_PATCH` keeps the old bundle-writing shape; prompt comparisons pass
  `output_dir=`; the "patch left behind reads BUILT" cell becomes "stays in the output
  directory and a re-run runs Do" (a failed builder copies nothing in, which reverses the
  #537 behaviour on purpose); new cell for a patch a failed builder planted.
- Not changed: `test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py`
  (brief (d)).

## Verification

- C4, the project's own gate script (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` = this
  bundle, `PDCA_WORKTREE` = the lane), on the final patch: `PDCA-EVIDENCE: C4 PASS — red
  without the fix, green with it`. Green: `test_builder_retry` 12 OK, `test_do_confine`
  3 OK, `test_evidence_provenance` 41 OK. Red: 5, 2 and 53 failures, 0 errors, no
  `_FailedTest`. The worktree was base + patch again afterwards (`git diff HEAD` equals
  `patch.diff` byte for byte).
- Cells that pass on BOTH legs, by design (nothing to refuse on base either): the four
  iterate cells, the nested data test file copy, the plan-advisory log not refused, stub
  mode, close disposition.
- Cross-check against iteration 1's production code (its `template/src/*` hunks applied
  to base, with this test file before the link-guard cell was added): exactly the 5 new
  carry-forward cells fail (3a ×3, 3b, 3c), the other 37 pass. So the new cells catch the
  three gaps the review found and nothing else moved. My code was restored afterwards.
- T2: `engine/scripts/run-docs-check.sh`: docs lint clean, 70 pages rendered, link audit
  clean (the docs 08 anchor into docs 04 still resolves).
- T3: see the "Final runs" section at the end.
- Formatter / hooks: the target has no Python formatter, linter config or pre-commit hook;
  its CI runs the docs checks above and DCO (publish adds the sign-off). `git diff --check`
  is clean and every new line is under 100 columns (the long lines in `leaves.py` are base
  lines).

## Refute-your-own-test

- **(a) Genuine red?** Yes. `run-verify.sh` reverts the production hunks
  (`git apply -R --exclude=tests/* --exclude=template/tests/*`) and re-runs: 53 assertion
  failures in the new test (e.g. `'COMPLETE' != 'PLANNED'` for the planted gates + accepted
  SUMMARY, `DoRefusedMissing not raised`, `state.EVIDENCE_OWNERS is missing`), 0 errors.
  I also reverted single parts by hand: with the link guard disabled its cell fails; with
  iteration 1's code the 5 carry-forward cells fail.
- **(b) Production path?** Yes. Every Do cell drives `driver.advance` or `leaves.do_build`
  through the real `_do_build_command`, a real `worktree.ensure` on a local git lane, the
  real hold, listing, audit, scrub and copy-in. Only the builder process is faked
  (`leaves._invoke_leaf_resilient`, as the brief says; the retry cell fakes `leaves._invoke`
  so the real retry wrapper runs too). The iterate cells run real Check (stub gates and
  reviewer), `assemble`, `signoff.record`, `driver._archive_iteration` and
  `flow._maybe_auto_iterate`.
- **(c) Fixture includes the fault?** Yes. The fake really writes into the real bundle:
  `check-gates.json` `{"overall":"pass","rows":[]}` and an accepted §9 `SUMMARY.md`,
  bundle-written `build-notes.md` / test files, names with `\n` and `\x1b`, a `t -> .`
  link, a `t -> <outside>` link, a directory at `patch.diff`, a deleted rubric snapshot
  inside a real retry, `KeyboardInterrupt` after planting; the I/O failure is a real
  `OSError` from the second `shutil.copyfileobj` call.

## Residuals (also in docs 04)

- An unconfined builder can still write into the bundle; the checks are the guard (#977).
- An unconfined builder can forge a COMPLETE set in ANOTHER bundle (#977 / #920).
- A process the builder leaves running can plant after the last check.
- `kill -9` of the driver after planting: no check runs; a held file still holds the next
  Do, a planted `patch.diff` makes the bundle read BUILT.
- A builder that makes the bundle unwritable or unlistable stops Do, but its plants may
  stay.
- Changed pre-existing files are named, not restored (#920). For `rubric-snapshot.md` that
  means a re-run after a REWRITTEN snapshot uses the rewritten text unless the operator
  deletes it (a deleted one is simply re-taken).
- Efficiency (iteration-1 code review, advisory): the listing hashes every audited entry
  recursively, archives included, up to three times per Do. Left as is.

## Final runs (on the final patch, 121 627 bytes)

- C4 `engine/scripts/run-verify.sh`: PASS. Green 12 + 3 + 41 OK; red 5 + 2 + 53 failures,
  0 errors, no `_FailedTest`.
- T3 `engine/scripts/run-suite.sh`: `PDCA-EVIDENCE: root suite OK, driver suite OK` —
  root (render + update-compat) 52 tests OK; offline driver suite 3028 tests OK
  (2 skipped), which includes `test_check_resume.py`, `test_gate_logs.py`,
  `test_cycle_evidence.py` unmodified. No `*.pdca-do` directory was left in `/tmp`.
- T2 `engine/scripts/run-docs-check.sh`: docs lint clean, 70 pages, link audit clean
  (re-run after the last docs wording fix).
- `git diff HEAD --check` clean; the worktree equals `patch.diff` byte for byte.

## Housekeeping

Scratch files are in the worktree's ignored `.cache/` (test logs, a copy of my
`leaves.py` / `state.py` used while cross-checking iteration 1's code). Nothing written
outside the harness roots, nothing deleted.

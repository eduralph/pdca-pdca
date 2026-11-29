## Summary
**User impact:** A builder run could mark its own work as checked and approved. If the
builder wrote, next to its patch, a file saying "all gates passed" and a summary saying
"accepted", the cycle treated the fix as finished: no gate ever ran and no person ever
signed off. The same gap let a builder pre-write the sign-off decision, the tracker
comment, the commit message or the PR body, which later steps then used as if a human or
the driver had written them.

This PR makes the builder write into its own separate folder. The driver copies in only
the files the builder is allowed to produce, and Do stops with a clear message if any
Check or sign-off file shows up in the bundle.

Reported in [#976](https://github.com/eduralph/pdca-harness/issues/976).

## What to look at
- **The crux:** each bundle file now has one owner (plan, do, driver, check or sign-off).
  The builder gets a fresh output folder outside the bundle and the worktree. After it
  exits, the driver checks the bundle, removes anything only Check or sign-off may write,
  and copies in `patch.diff`, `build-notes.md` and the test file(s) the brief names.
- **Try it:** from `template/`, run
  `python -m unittest tests.test_evidence_provenance`. The headline case fakes a builder
  that writes its patch plus a passing `check-gates.json` and an accepted `SUMMARY.md`
  into the bundle. Before this change the bundle reads COMPLETE; after it, it reads
  PLANNED and stderr shows one "Do refused" line naming the planted files.
- **Normal rebuilds still work:** files that rightly stay in a bundle across an iterate
  (commit message, PR body, tracker comment, publish record, auto-iterate records) are
  compared against a listing taken before the builder starts. Only a new or changed one
  counts as planted.
- **Scope:** this does not sandbox the builder. An unconfined builder can still write into
  the bundle; these checks are what catch it. Confinement is #977. Putting back a file the
  builder changed in place is #920. Both limits are written up in `docs/04-do.md`.

## Root cause
`state.state` derives a bundle's state from which files exist (`patch.diff` means past
Do, `check-gates.json` means checked, `SUMMARY.md` with an outcome means complete;
`template/src/pdca_harness/state.py:348-386` on `main`). The builder wrote straight into
the bundle directory, and nothing after Do (`template/src/pdca_harness/driver.py:69-75`)
checked who wrote those files, so a builder could forge any later step's evidence.

## Fix
- **Owner table** (`state.py`): `EVIDENCE_OWNERS` gives every known bundle name, and the
  split `*.error.log` / `*.memory.jsonl` patterns (`build.*` → driver, `plan-advisory-*` →
  plan, `check-*` → check), exactly one owner. Helpers: `LATER_BEAT_OWNERS`,
  `SURVIVES_ITERATE`, `evidence_owners`, `later_beat_evidence`. The existing lists and
  their readers (`_archive_iteration`, `is_resolved`) are unchanged.
- **Hold before Do** (`leaves._hold_before_do`): a command builder does not start while a
  Check/sign-off file is in the bundle. This runs before the error log is cleared and
  before loop telemetry is recorded, so a refusal costs no attempt.
- **Output directory** (`leaves._new_output_dir`): fresh per Do under
  `<instance>.pdca-do/`, shared by that Do's retries, resolved to its real path before
  launch. Passed as `PDCA_DO_OUTPUT` and named in the prompt, the retry notice and the
  heartbeat. Added as an extra writable root for codex (the bundle grant stays) and as
  `--add-dir` for claude.
- **Copy-in** (`leaves._bring_in` / `_copy_in`): copies only the Do-owned names read from
  the brief before launch, `patch.diff` last, with a normal file mode. It refuses a source
  that is not a plain file at its own place in the output directory, and a destination
  with a symlinked part or a first part owned by another step. On an I/O failure it rolls
  back files, then directories. It copies nothing when no `patch.diff` was staged.
- **Audit and scrub** (`leaves._audit_bundle` / `_scrub_planted` / `_planted_line`): runs
  on every builder exit, including errors and `KeyboardInterrupt`, and again after
  copy-in. Planted files are removed and named on one stderr line, with every name passed
  through `json.dumps`. A changed `rubric-snapshot.md` is removed so the next Do takes it
  again from the target. `DoRefused` is raised and the bundle stays PLANNED.
- **Prompts and docs:** `template/agents/builder.md.jinja` and the builder part of
  `template/AGENTS.md.jinja` now say to write to `$PDCA_DO_OUTPUT`. `docs/04-do.md`
  describes the output directory, copy-in, the refusal and the remaining limits.
- **Existing tests changed:** `test_do_confine.py` (both cells expect the extra
  output-directory grant), `test_builder_retry.py` (the fake builders write to
  `$PDCA_DO_OUTPUT`; a failed builder's patch now stays in the output directory instead of
  making the bundle read BUILT).

## Verification
- **Claim:** a builder that plants Check/sign-off evidence cannot move a bundle past
  PLANNED on any exit path (clean, failed, raising, interrupted).
  **Checked:** `template/src/pdca_harness/state.py:348-386` (state comes from file
  presence) and `template/src/pdca_harness/driver.py:69-75` (Do dispatch) on `main`; the
  audit runs on every builder exit path in `_do_build_command`.
  **Test:** `template/tests/test_evidence_provenance.py` (new, 48 tests). With the
  production changes reverted: 62 assertion failures, 0 errors. With them: 48/48 pass.
- **Claim:** a clean build still ends at BUILT, with only Do-owned files added to the
  bundle and no stderr line, even if the builder leaves `__pycache__/` or helper files.
  **Test:** clean-builder and helper-file cells in the same file.
- **Claim:** normal rebuilds are not refused: after an iterate, after publish then
  iterate, after a sign-off that wrote `tracker-comment.md`, and in an auto-iterate round.
  **Test:** the iterate cells in the same file, driven through `_archive_iteration` and
  the auto-iterate path.
- **Claim:** copy-in cannot be pointed outside the output directory or through a link.
  **Test:** cells for `t -> .`, an output directory swapped for a link, rollback on a
  failed second copy, and a deep directory tree.
- **Claim:** nothing else regresses. `test_check_resume.py`, `test_gate_logs.py` and
  `test_cycle_evidence.py` pass unmodified; stub-mode Do and the close path are
  unchanged. Full offline driver suite: 3035 tests OK (2 skipped); render/update-compat
  suite: 52 OK; docs lint, site render and link audit clean.

## Known follow-ups (not in this PR)
- Check the hold again after the lane lock is taken, so a file that arrives while waiting
  for the lock does not use up a Do attempt.
- When copy-in rollback itself fails, name the backup that holds the original file and
  drop the "plain re-run" advice.
- `template/pdca.toml.jinja:507-511` still says the codex builder writes into the bundle;
  it now writes to `$PDCA_DO_OUTPUT`.

Fixes #976

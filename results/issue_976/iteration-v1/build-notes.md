# Build notes — issue 976 / do-copy-in-and-refuse-planted-later-beat-evidence

Target: `eduralph/pdca-harness @ main`, worktree base `f4df6fb` (`pdca-integrate: issue_935`).
Line numbers below are in the patched tree unless marked "base".

## What the change does

1. **Owner table** — `template/src/pdca_harness/state.py:209-319`.
   `EVIDENCE_OWNERS` (`:215`) gives every state-bearing bundle name exactly one owner from
   `plan / do / driver / check / signoff`. The shared `*.error.log` / `*.memory.jsonl` globs
   (base `state.py:164`) are split by writer: `build.*` → driver, `plan-advisory-*.*` → plan,
   `check-*.*` → check. `CYCLE_EVIDENCE_ONLY` and `publish.json` are the driver's.
   `SURVIVES_ITERATE` (`:283`) lists the later-beat/driver names an iterate keeps.
   `later_beat_evidence` (`:305`) is the class (i) hold: check/signoff names that are not
   survivors. The old lists (`DOWNSTREAM_OF_BRIEF`, `DOWNSTREAM_GLOBS`, `CYCLE_EVIDENCE_ONLY`)
   and their readers (`driver._archive_iteration`, `state.is_resolved`) are untouched.

2. **Output directory** — `leaves.py:2617-2659`, used in `_do_build_command` at `:3167`.
   `<instance>.pdca-do/<bundle>-XXXXXXXX` via `mkdtemp`, fresh per Do, shared by that Do's
   retries (the env and `prompt_for` close over one path). Passed as `env["PDCA_DO_OUTPUT"]`.
   Named in `_build_prompt` (`:3324`), `_retry_notice` (`:3393`), and the heartbeat watches it
   (`:3240`). Dropped after a clean copy-in; kept after a failure only if non-empty.

3. **Grants** — `leaves.py:3180` (claude, worktree case), `:3196` (codex/gemini), `:3198`
   (no worktree). Every family with a grounding flag gets `--add-dir <output dir>` appended
   to the grants it already had. The codex bundle grant stays (base `leaves.py:2524`). The
   claude cwd stays `cfg.root`. See "Deviation 1" below about claude.

4. **Copy-in** — `_bring_in` `leaves.py:3034`, `_copy_in` `:2940`, `_dest_refusal` `:2843`,
   `_new_copy` `:2911`, `_undo_copy_in` `:2889`, read-back `_copy_in_left_unsafe` `:2997`.
   Only `_do_owned_names` (`:2526`; `build-notes.md`, the brief's test paths, `patch.diff`
   last), snapshotted from the brief before the builder launches (`:3154`). Two-phase:
   temp copies first, then renames; any failure removes temps, then undoes renamed files
   (patch.diff first), then removes made directories innermost-first. New files get
   `0o666`/`0o777` less umask, not mkstemp's `0600`.

5. **Refusal and scrub** — hold at `_hold_before_do` `:2597`, called first in
   `_do_build_command` (`:3146`), before `_clear_build_logs` and `_record_loop_attempt`.
   Pre-launch listing `_bundle_listing` (`:2700`, name + size + sha256, recursive for
   directories) is taken in `_prepare_launch` (`:3300`) after `_build_prompt` writes the
   rubric snapshot. After the builder stops, `_audit_bundle` (`:2715`) sorts what it finds
   into held (left in place), planted (taken out by `_scrub_planted` `:2749`) and changed
   (named, not restored — #920). Exit-0 path: `_bring_in`; failed / raised / interrupted
   path: `_clean_after_builder` (`:3106`) from an `except BaseException` that re-raises.
   One line, `_planted_line` (`:2816`), with every name through `json.dumps`.
   `DoRefused` (`:2492`) carries no path in its message, so `flow._isolate` (base
   `flow.py:69`) prints no second line naming the files.

6. **Failure report** — `_report_failed_do` (`:2548`) now names the output directory, and on
   a held bundle says the re-run is refused until the files are moved, instead of "starts
   Do again" (base `leaves.py:2476-2481`).

7. **Prompts and docs** — `template/agents/builder.md.jinja` (Filesystem section),
   `template/AGENTS.md.jinja` Boundaries bullet (builder part only; other roles still write
   the bundle), `docs/04-do.md` new section "Where the builder writes, and what holds Do back
   (issue #976)" with the residuals, `docs/08-command-reference.md` env table row.
   The `.claude/agents/builder.md.jinja:16-18` cwd comment is left for #977, as the brief says.

## Deviations from the brief — please look at these

**Deviation 1: the claude builder is granted the output directory (`--add-dir`), and
`test_do_confine.py:84` changed to match.** The brief says the claude builder's "cwd and
permissions are NOT changed" and lists `test_do_confine.py:84` as out of scope. I kept the
cwd, seeded nothing, and added no sandbox. But the output directory sits beside the instance
root, outside the claude builder's cwd. The live builder runs with
`--permission-mode acceptEdits` (`pdca.toml` `[leaves.builder]`), which auto-accepts edits
only inside the working directories (cwd + `--add-dir`); a Write outside them is a permission
prompt, which `-p` mode refuses. Without the grant, every real claude Do would fail to stage
its outputs and loop at PLANNED. The harness already has a rule for this: "Every directory the
harness INSTRUCTS a leaf to read must be admitted to that leaf's workspace BY THE HARNESS,
through the family's grounding flag" (workspace admission, #494, base `leaves.py:1216-1218`).
Cost: one extra `["--add-dir", <out>]` pair; the :84 test's expected argv gains that pair
and nothing else. If you would rather not grant it, the alternative is to put the output
directory inside the instance root (e.g. `<instance>/.pdca-do/`), which needs no claude
change but contradicts the brief's `<instance>.pdca-do/` example, adds a `.gitignore` entry to
`template/.gitignore.jinja`, and is the placement #977 would have to move again.

**Deviation 2: `test_do_confine.py:108` is extended, not left byte-identical.** Its exact
`assertEqual(extra_argv, ["--add-dir", str(d)])` cannot hold once the output directory is
added as a second root (the brief requires both). It now asserts the bundle pair is still
first and the output-directory pair follows.

## Judgment calls inside the brief

- **Which plants make Do raise.** Class (i) held files: raise, left in place, every later
  advance refused before launch. New driver/plan/survivor names (`stack-base*`, new
  `iteration-v*`, `publish.json`, new `commit-msg.txt` / `tracker-comment.md`, ...): removed,
  raise. Changed or vanished audited names (survivors, `rubric-snapshot.md`, `brief.md`,
  `sources/`): named, raise, not restored. A `patch.diff` or close marker written as a
  regular file: removed; if a `patch.diff` was staged, copy-in proceeds (one info line);
  if not, raise. A directory or link at either name: removed and raise (fail-closed).
- **Do-owned names written straight into the bundle** (`build-notes.md`, the test file):
  not scrubbed. They do not change state; copy-in replaces them when the builder staged a
  copy (the old file is moved aside and deleted only after the read-back passes). If the
  builder wrote one only into the bundle, it stays. I judged scrubbing these out of scope
  of (c), which names only `patch.diff` and the close marker. A residual for #977.
- **Advice after a non-hold refusal.** A changed survivor is not restored and a re-run will
  not flag it again (its new content is the next pre-launch baseline; markers are a dropped
  design). The line and the report say that instead of "refused until moved", which would be
  false there.
- **Output directory kept on failure only if non-empty**, so failed Dos whose builder wrote
  nothing (the common transient case, and several existing tests) leave no clutter.
- **Setup failures** (worktree.ensure, output dir creation) are plain errors, not
  `DoRefused`: they happen after the hold, the logs are cleared and the attempt is counted,
  exactly as a setup failure was before.
- `signoff-decision` before a rebuild: confirmed removed on every path into ITERATE_DO —
  `flow.py:125` (repair), `:165` (no SUMMARY), `:205` (after `signoff.record`), and the
  auto-iterate cell asserts it is gone before the archive.

## Reused from `results/issue_919/iteration-v10/patch.diff` and what was dropped

Reused (rewritten for this tree): the owner table shape, `_dest_refusal`, `_new_copy`,
`_copy_in`/`_undo_copy_in`, `_scrub_planted` rename-aside, `DoRefused` with a path-free
message, the `run` dict between `do_build` and `_do_build_command`.
Dropped as #977's: `_builder_edit_root` / target-checkout requirement, `_seed_builder_*`
settings and agent seeding, `_git_metadata` / `_git_links` / `_git_redirects`, tool caches,
`temp_roots_off_argv`, `families.own_sandbox_on`, `_BashSandboxProbe` changes,
`_check_leaf_grants` refactor, the `doctor` import, the `-c sandbox_workspace_write...` argv,
the "ran unconfined" line, and the codex bundle-grant removal.
Changed vs v10: survivors are judged against a content listing rather than "absent at
start"; `CYCLE_EVIDENCE_ONLY` and `publish.json` are the driver's; the rubric change goes into
the same one line as the plants (v10 finding).

## Existing tests changed, and why

- `template/tests/test_do_confine.py`
  - `test_claude_family_keeps_root_cwd_for_agent_discovery`: expected argv gains the
    output-directory pair (Deviation 1); stderr redirected (copy-in prints "exited 0 but left
    no patch.diff" for the fake that writes nothing).
  - `test_codex_family_gets_the_bundle_dir_as_a_writable_root`: extended per brief (6) —
    bundle pair still first, output-directory pair added, output dir outside bundle and wt.
- `template/tests/test_builder_retry.py`
  - `_RECORD` also records each spawn's `$PDCA_DO_OUTPUT`; new `_output_dir` helper;
    `tearDown` removes `<tmp>.pdca-do` (a failed Do keeps a non-empty output directory).
  - `_TRANSIENT_THEN_SUBSTANTIVE` / `_LEAVES_A_PATCH` write into `$PDCA_DO_OUTPUT` (the new
    contract) instead of the bundle; new `_PLANTS_A_PATCH` keeps the old shape.
  - `test_attempt_one_is_unchanged_and_each_retry_carries_the_notice`: compares against
    `_build_prompt(..., output_dir=out)`; asserts retries share the output dir and the notice
    names it.
  - `test_a_patch_left_behind_reads_built_and_a_rerun_runs_check` → renamed
    `..._stays_in_the_output_dir_and_a_rerun_runs_do`: a failed builder copies nothing in,
    so the bundle stays PLANNED and the report names the kept output directory. This
    reverses the #537 behaviour on purpose (a failed builder's patch used to make BUILT).
  - new `test_a_patch_a_failed_builder_wrote_into_the_bundle_is_taken_out`.
  - `test_a_substantive_failure_after_a_transient_one_gets_no_transient_sentence`: asserts the
    kept output directory and PLANNED instead of bundle residue and BUILT.
  - `test_one_spawn_with_todays_arguments`: compares against the prompt with the output dir;
    asserts the env carries it first so the red leg fails on an assertion, not a TypeError.
- Not changed: `test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py`
  (brief (d)), `test_leaf_scratch_discipline.py` (still green: the new builder paragraph
  still names `$PDCA_WORKTREE` and the bundle).

## Verification

- New test `template/tests/test_evidence_provenance.py`: 37 tests, all green with the fix.
- C4 gate, the project's own script (`engine/scripts/run-verify.sh`, run with
  `PDCA_BUNDLE` = this bundle and `PDCA_WORKTREE` = the lane): `PDCA-EVIDENCE: C4 PASS`.
  Red leg: new test 49 failures, `test_builder_retry` 5 failures, `test_do_confine`
  2 failures; 0 errors, no `_FailedTest`. Worktree restored to base + patch afterwards.
- Full offline driver suite (`cd template && PYTHONPATH=src python -m unittest discover -s
  tests`, instance venv, `timeout 1500`): 3024 tests OK (2 skipped). No `*.pdca-do`
  directory left in `/tmp` afterwards.
- Root template-repo suite (render + update-compat, copier from the instance venv): 52 OK.
- Docs: `docs/publishing/tools/lint_docs.py` OK; `render_site.py --check` link audit OK;
  the anchor `where-the-builder-writes-and-what-holds-do-back-issue-976` used from docs 08
  exists in the rendered page.
- Formatter/hooks: the target has no Python formatter or pre-commit config; its CI runs
  the docs checks above and DCO (publish adds the sign-off). Lines kept within the files'
  existing ~100-column style.

## Refute-your-own-test

- **(a) Genuine red?** Yes. I reverted the production hunks with
  `git apply -R --exclude=tests/* --exclude=template/tests/*` (what run-verify does) and
  re-ran: 49 assertion failures across 37 tests, e.g. `'COMPLETE' != 'PLANNED'` for the
  planted gates + accepted SUMMARY (the defect itself), `Exception not raised` ×32,
  `state.EVIDENCE_OWNERS is missing`, the heartbeat seeing `patch.diff —`. Cells that are
  meant to be non-regression (iterate cells, plan-advisory log, stub, close, nested data
  test file) pass on both legs, as intended.
- **(b) Production path?** Yes. Every Do cell drives `driver.advance` or `leaves.do_build`
  through the real `_do_build_command`, `worktree.ensure` on a real local git lane, the real
  hold, listing, audit, scrub and copy-in. Only the builder process is faked, by replacing
  `leaves._invoke_leaf_resilient` as the brief specifies. The iterate cells run real Check
  (stub gates/reviewer), `assemble`, `signoff.record`, `driver._archive_iteration`, and
  `flow._maybe_auto_iterate` for the auto-iterate round. The owner-table test reads
  `state.EVIDENCE_OWNERS` itself.
- **(c) Fixture includes the fault?** Yes. The fake builder actually plants the files into
  the real bundle — `check-gates.json` with `{"overall":"pass","rows":[]}`, an accepted §9
  `SUMMARY.md`, names with `\n` and `\x1b`, a `t -> .` symlink, directory-shaped
  `patch.diff`, a raised `KeyboardInterrupt` after planting — and the I/O failure is a real
  `OSError` from the second `shutil.copyfileobj` call during copy-in.

## Residuals (also in docs 04)

- An unconfined builder can still write into the bundle; the checks are the guard (#977).
- A process the builder leaves running can plant after the last check.
- `kill -9` of the driver after planting: no check runs; a held file still holds the next
  Do, but a planted `patch.diff` makes the bundle read BUILT.
- A builder that makes the bundle unwritable/unlistable stops Do, but its plants may stay.
- Changed pre-existing files are named, not restored (#920).
- Do-owned files written straight into the bundle and not staged are not scrubbed (above).

## Housekeeping note

I wrote one scratch log outside the harness roots by mistake: `/tmp/pdca976-suite.log`
(full-suite output). Later logs went to the worktree's ignored `.cache/`. I did not delete
it (cleanup is the harness's).

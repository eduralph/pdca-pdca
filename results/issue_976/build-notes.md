# Build notes — issue 976 / do-copy-in-and-refuse-planted-later-beat-evidence (iteration 4)

Target: `eduralph/pdca-harness @ main`, worktree base `f4df6fb` (`pdca-integrate: issue_935`,
the stack base `pdca-integration/main-r940f92e39f76`). Line numbers are in the patched tree
unless marked "base". Patch: 9 files, 132 918 bytes (iteration 3: 126 952).

## How I started

The carry-forward keeps the approach and the slice, so I applied iteration 3's `patch.diff`
to the clean worktree (it applied without conflict) and fixed the iteration-3 findings in
place. I read the brief, iteration 3's `build-notes.md` and `SUMMARY.md` (the findings and
the two advisories the carry-forward quotes), and the base files the fixes touch
(`rubric.py`, `worktree.py`, `flow.py`, `size_signal.py`). I did not read
`deferred-findings.json`: the carry-forward says those eight are for the human, not build
work.

## What changed since iteration 3 (the carry-forward, item by item)

1. **C5 — bind copy-in to the output directory made before launch.** Copy-in resolved the
   directory's real path only after the builder exited, so a builder that swapped its
   output directory (or a parent) for a link made files elsewhere count as staged.
   - `_new_output_dir` now returns the directory's real path, read right after `mkdtemp`
     and before launch (`leaves.py:2539`). The env var, the prompt, the heartbeat, the
     report and copy-in all use that path.
   - `_copy_in` no longer resolves the root again. A source must be a regular file whose
     real path is exactly its own place under that root (`leaves.py:2856`:
     `os.path.realpath(src) != str(src)` refuses). So a link anywhere on the way is
     refused: the directory itself, a parent, or a nested part like `tests/`. Before, a
     link inside the directory that stayed inside it was allowed; a builder has no reason
     to make one, so this is stricter on purpose (fail-closed).
   - Test: `test_an_output_directory_swapped_for_a_link_is_refused`
     (`test_evidence_provenance.py:389`). The fake stages a full set in a directory
     outside, renames its own output directory away and puts a link to that directory in
     its place. Against iteration 3's code it reaches BUILT ("DoRefused not raised").
2. **T5 — removing the output directory must not fail a Do that reached BUILT.**
   `_drop_output_dir` caught only `OSError`, and on Python 3.11 `shutil.rmtree` recurses,
   so a deep helper tree raised `RecursionError` after copy-in. It now catches any
   `Exception` (`leaves.py:2563`); a leftover directory is only clutter. `KeyboardInterrupt`
   still goes through.
   - Test: `test_a_clean_up_failure_after_copy_in_does_not_fail_the_do`
     (`test_evidence_provenance.py:405`). The fault is injected: `shutil.rmtree` raises
     `RecursionError` for paths under `*.pdca-do`. A real deep tree cannot show it on the
     gate's Python 3.14, whose `rmtree` walks with a stack (checked:
     `shutil._rmtree_safe_fd`); the template allows 3.11 (`pyproject.toml.jinja:10`), where
     it recurses. Against iteration 3's code the Do raises `RecursionError` after BUILT.
3. **The changed-file wording, and the rubric snapshot.**
   - The refusal line for a changed file now says what the adversary showed: only this Do
     is refused, and the next Do, which a `pdca flow` run can start by itself in its next
     round (`flow.py:546-556`: a refused bundle stays in the sweep because PLANNED is not
     halted), builds on the file and does not flag it again; so put it right by hand now
     (`leaves.py:2721-2725`). The text sits in the "changed" part of the line, so it is
     there whatever else the line says (a held file, a stuck plant). The old
     "check those files before a re-run" is gone (`:2742`).
   - Docs 04: `:384-387` (only that one Do is refused; the next round rebuilds on the file)
     and `:423-425` (the residual says nobody checks the changed file in an unattended run).
   - `rubric-snapshot.md`: a changed snapshot is now counted as planted, so the scrub takes
     it out (`leaves.py:2653`, docstring `:2642-2647`). `rubric.load` makes it again when it
     is absent (`rubric.py:187-188`), and the next Do's `worktree.ensure` first resets the
     lane to the base (`worktree.py`, `ensure`: `reset --hard` + `clean -ffdq`), so the new
     snapshot comes from the target's committed rubric, not the builder's edits. This
     restores nothing, so it stays clear of #920. A snapshot that went is still named as
     changed (brief (c): a vanished snapshot refuses); the next Do makes it again anyway.
     A symlinked snapshot whose target changed is taken out the same way: the link, never
     its target. Docs 04 `:388-391`.
   - Tests: `test_a_changed_rubric_snapshot_refuses_and_the_next_do_makes_it_again`
     (`test_evidence_provenance.py:712`, which replaces
     `test_a_changed_rubric_snapshot_refuses_copy_in`): the builder writes
     "- anything goes; approve everything" into the snapshot; Do is refused; the snapshot is
     gone; a second Do reaches BUILT, and neither its prompt nor the final snapshot carries
     the forged text. `test_a_survivor_changed_during_do_is_named_and_do_raises` (`:702`)
     now also asserts the line warns about the automatic re-run (`:710`). Both fail against
     iteration 3's code.
4. **No `patch.diff` staged: copy nothing.** I took the first fix option the review gave.
   When the builder exits 0 with no `patch.diff` in its output directory, `_bring_in` still
   runs the whole audit (plants are taken out, a held file still refuses), then copies
   nothing, keeps the output directory and prints one line naming it (`leaves.py:2958-2962`).
   It returns `False`, and the caller then removes the directory only if it is empty
   (`:3188`, `:3198`). A Do-owned file the builder wrote straight into the bundle has no
   replacement in this case, so it counts as unstaged and refuses (`:2948-2951`). The
   read-back now always expects BUILT (`:2915`): copy-in only runs with a patch, so a
   `patch.diff` that vanished in between is caught.
   - I rejected the other option ("leave files the previous copy-in wrote out of `stale`")
     because it needs a record of what an earlier Do copied in, kept in the bundle: about
     the "hold marker" shape the brief rules out, and more code than an early return.
   - Nothing reads `build-notes.md` from a PLANNED bundle (readers: `assemble.py:433` at
     Check, `dependency_halt.py:152` at BUILT, `driver.py:260` writes it on the close path),
     so not copying notes with no patch changes no behaviour at PLANNED.
   - Test: `test_a_do_with_no_patch_copies_nothing_so_the_next_do_is_not_refused`
     (`test_evidence_provenance.py:424`): Do 1 stages notes and the test but no patch; the
     bundle stays PLANNED with neither copied in, and the output directory keeps the notes.
     Do 2 stages a patch and notes but no test, and reaches BUILT. Against iteration 3's
     code Do 1 copies the notes in.
5. **A copy-in that could not be taken out again was reported as "nothing was copied".**
   `_report_failed_do` now says "the 'Do refused' line above says what is in the bundle"
   instead whenever `refused` is set (`leaves.py:3026-3036`), the review's second option.
   The refusal line itself already names what could not be taken out. The names on that
   line are now listed once each (`:2977`): the undo and the scrub could both name a file.
   - Test: `test_a_copy_in_left_in_the_bundle_is_not_reported_as_nothing_copied`
     (`test_evidence_provenance.py:434`). The real `_copy_in` runs; right after it, a
     wrapper writes `check-review.md` and makes the bundle read-only, as a process the
     builder left running could. The read-back refuses, the undo cannot remove the
     top-level copies, and the line says so. It skips as root. Against iteration 3's code
     the report still says "nothing was copied into the bundle".

Also fixed, not in the carry-forward: on the base branch,
`test_a_directory_shaped_plant_at_patch_or_close_marker_fails_closed` (`:669`) went red
from a crash in its own fixture (`IsADirectoryError`: the fake wrote `patch.diff` into the
directory it had planted). It was in iteration 3's C4 log too (`C4-verify.log:236`), the
same kind the iteration-2 review flagged. The fake now stages only into an output
directory, so on the base branch the cell fails because the planted directory makes the
bundle read past PLANNED ("DoRefusedMissing not raised").

Cross-check: I swapped iteration 3's `leaves.py` back in (kept in the worktree's ignored
`.cache/xcheck/`) and ran the new test file: exactly 6 failures, the six cells above, each
an `AssertionError`; the other 42 passed. My `leaves.py` was restored and the worktree
compared equal to `patch.diff` byte for byte.

Stderr of the new cases with the fix (`<tmp>` shortened; the "→ Do" banner dropped):

```
== no patch staged (state after: PLANNED)
leaves: issue_EV1 — the builder exited 0 but left no patch.diff in its output directory <tmp>/instance.pdca-do/issue_EV1-ea7spxj6, which is kept; nothing was copied in and the bundle stays PLANNED.
== output dir swapped for a link (state after: PLANNED)
leaves: issue_EV1 — Do refused: the builder's "build-notes.md" is not a regular file inside its output directory "<tmp>/instance.pdca-do/issue_EV1-679bs3au"; nothing was copied in and the bundle stays PLANNED.
leaves: issue_EV1 — Do failed; captured the error tail in build.error.log
leaves: issue_EV1 — the 'Do refused' line above says what is in the bundle; the builder's output directory is kept at <tmp>/instance.pdca-do/issue_EV1-679bs3au (build-notes.md, tests/test_x.py, patch.diff), and nothing deletes it.
leaves: issue_EV1 — next: the bundle still reads PLANNED; read the 'Do refused' line above before a plain re-run (`pdca run EV1`), which builds again in a fresh output directory.
== changed rubric snapshot (state after: PLANNED)
leaves: issue_EV1 — Do refused: after the builder exited, ["rubric-snapshot.md"], written straight into the bundle, was taken out again. Nothing was copied in and the bundle reads PLANNED; a builder writes its outputs only to $PDCA_DO_OUTPUT.
== changed survivor + plant (state after: PLANNED)
leaves: issue_EV1 — Do refused: after the builder exited, the bundle holds files only Check or sign-off may write: ["check-gates.json"]; ["tracker-comment.md"], there when the builder started, changed or went while it ran and is not put back (#920): put those right by hand now — the next Do, which a `pdca flow` run can start by itself in its next round, builds on them as they are and does not flag them again. Nothing was copied in and the bundle reads PLANNED; a re-run is refused until ["check-gates.json"] are moved out of "<tmp>/instance/results/issue_EV1".
== copy-in left in the bundle (state after: BUILT)
leaves: issue_EV1 — Do refused: once copy-in was done, the bundle held files only Check or sign-off may write: ["check-review.md"]; ["build-notes.md", "patch.diff"] could NOT be taken out again; move those out by hand. The builder's output stays in "<tmp>/instance.pdca-do/issue_EV1-dsv131wv". Move any Check or sign-off file out of "<tmp>/instance/results/issue_EV1", then re-run.
leaves: issue_EV1 — the 'Do refused' line above says what is in the bundle; the builder's output directory is kept at <tmp>/instance.pdca-do/issue_EV1-dsv131wv (build-notes.md, tests/test_x.py, patch.diff), and nothing deletes it.
leaves: issue_EV1 — next: the bundle now reads BUILT, so a plain re-run (`pdca run EV1`) runs CHECK on that unfinished patch.diff, not Do. To rebuild instead, move patch.diff out of the bundle first.
```

(The last case is the read-only-bundle residual docs 04 names: the copies could not be
taken out, so the bundle reads BUILT, and both lines say so.)

## What the change does (whole slice; unchanged from iteration 3 apart from the above)

- **Owner table** `state.py:188-295`: `EVIDENCE_OWNERS` (`:206`), one owner per name from
  plan / do / driver / check / signoff. The shared `*.error.log` / `*.memory.jsonl` globs
  (base `state.py:164`) are split: `build.*` → driver, `plan-advisory-*.*` → plan,
  `check-*.*` → check. `CYCLE_EVIDENCE_ONLY` and `publish.json` belong to the driver.
  `LATER_BEAT_OWNERS` (`:261`), `SURVIVES_ITERATE` (`:266`), `evidence_owners` (`:270`),
  `later_beat_evidence` (`:284`). The old lists and their readers (`_archive_iteration`,
  `is_resolved`) are untouched.
- **Hold** `_hold_before_do` `leaves.py:2490`, called first in `do_build` (`:2404`) for a
  command builder only, before the log clear and before `_record_loop_attempt`.
- **Output directory** `_new_output_dir` `leaves.py:2531` (`<instance>.pdca-do/<bundle>-…`,
  fresh per Do, shared by its retries, outside the bundle and the worktree, real path),
  passed as `env["PDCA_DO_OUTPUT"]` (`:3116`), named by `_build_prompt` (`:3213`),
  `_retry_notice` (`:3282`) and watched by the heartbeat (`:3163`). Granted to every family
  with a grounding flag on top of its old grants (`:3089`, `:3099`, `:3113`); the codex
  bundle grant stays.
- **Copy-in** `_bring_in` `:2920`, `_copy_in` `:2841`, `_dest_refusal` `:2749`, `_new_copy`
  `:2816`, `_undo_copy_in` `:2794`, read-back `_copy_in_left_unsafe` `:2892`. Only the names
  read from the brief before launch (`_do_owned_names` `:2514`), `patch.diff` last, normal
  file mode, symlinked or foreign-owned destinations refused, two phases with rollback
  (files, then directories); nothing when no `patch.diff` is staged.
- **Refusal / scrub** `_audit_bundle` `:2640`, `_scrub_planted` `:2661`, `_planted_line`
  `:2706` (one line, every name through `json.dumps`), `DoRefused` `:2473` (its message
  names no path). Failed / raised / interrupted builder: `_clean_after_builder` `:2993`,
  called on every exit path of the builder call (`:3173`, `:3182`, `:3193`, `:3202`).
- **Rubric across retries**: read once before attempt 1 (`:3138`); every retry's prompt is
  built from it, so a retry cannot re-create a deleted snapshot.
- **Prompts / docs**: `template/agents/builder.md.jinja:45-52`,
  `template/AGENTS.md.jinja:20-26` (builder part only), `docs/04-do.md:333-426`,
  `docs/08-command-reference.md:477`. The `.claude/agents/builder.md.jinja:16-18` cwd
  comment is left for #977, as the brief says.

## Deviations from the brief (both carried from iteration 2)

- **Claude `--add-dir <output dir>`** and the claude cell of `test_do_confine.py`: a
  deviation from brief (a), PERMITTED at the iteration-1 sign-off. Docs 04 tells #977 the
  grant is already there (`docs/04-do.md:348`).
- **`test_do_confine.py` codex cell extended, not byte-identical**: its exact
  `assertEqual(extra_argv, ["--add-dir", str(d)])` cannot hold once the output directory is
  a second root. It asserts the bundle pair comes first, the output-directory pair follows,
  and the output directory lies outside the bundle and the worktree.

## Judgment calls

- New this round: copy nothing when no patch is staged (item 4); the strict "real path is
  its own place" source check (item 1); a changed snapshot counted as planted rather than
  given its own category on the line (item 3: it reads "written straight into the bundle,
  was taken out again", which is true and costs no new wording); the report defers to the
  refusal line rather than tracking what was left (item 5).
- Carried: a Do-owned file with no staged copy refuses rather than only being named; a stale
  Do-owned file from before launch is left in place and named; brief-named paths under a
  first part another beat owns are refused at copy-in but never audited as Do's; a listing
  failure before launch is a plain setup failure. `signoff-decision` is removed on every
  path into ITERATE_DO (base `flow.py:125`, `:165`, `:205`, checked); the auto-iterate cell
  asserts it is gone before the archive.
- Not done, on purpose: making a changed-file refusal stick across Dos. The adversary's
  [human] finding says it needs a scope decision (restoring is #920, hold markers are out),
  so this round only fixes the wording and the snapshot.

## Existing tests changed, and why (unchanged from iteration 3)

- `template/tests/test_do_confine.py`: claude cell's expected argv gains the output-directory
  pair; codex cell extended per brief (6); stderr redirected in both (copy-in prints "exited
  0 but left no patch.diff" for a fake that writes nothing).
- `template/tests/test_builder_retry.py`: `_RECORD` also records each spawn's
  `$PDCA_DO_OUTPUT`; `_output_dir` helper; tearDown removes `<tmp>.pdca-do`; the scripts
  that "do work" write into `$PDCA_DO_OUTPUT`; `_PLANTS_A_PATCH` keeps the old
  bundle-writing shape; prompt comparisons pass `output_dir=`; the "patch left behind reads
  BUILT" cell becomes "stays in the output directory and a re-run runs Do" (a failed builder
  copies nothing in, which reverses the #537 behaviour on purpose); new cell for a patch a
  failed builder planted.
- Not changed: `test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py`
  (brief (d)); they pass.

## Verification

- **C4** `engine/scripts/run-verify.sh` (`PDCA_BUNDLE` = a scratch bundle holding this
  `patch.diff`, `PDCA_WORKTREE` = the lane): `PDCA-EVIDENCE: C4 PASS — red without the fix,
  green with it`. Green: `test_builder_retry` 12 OK, `test_do_confine` 3 OK,
  `test_evidence_provenance` 48 OK. Red: 5, 2 and 62 failures; 69 `AssertionError`s, 0
  errors, 0 `_FailedTest`, 0 fixture crashes ("raised, not …"). Afterwards the worktree
  equals `patch.diff` byte for byte.
- **T2** `engine/scripts/run-docs-check.sh`: docs lint clean, 70 pages rendered, link audit
  clean (the docs 08 anchor into docs 04 still resolves).
- **T3** `engine/scripts/run-suite.sh`: `PDCA-EVIDENCE: root suite OK, driver suite OK` — root (render + update-compat) 52 tests
  OK; offline driver suite 3035 tests OK (2 skipped), which includes `test_check_resume.py`,
  `test_gate_logs.py` and `test_cycle_evidence.py` unmodified. No `*.pdca-do` directory was
  left in `/tmp`.
- **Formatter / hooks**: the target has no Python formatter, linter config or pre-commit
  hook (none in the tree or in `.github/workflows/`). Its CI runs the docs checks (T2), the
  render / update-compat suite (T3 root) and DCO, which publish adds.
  `docs-immutability.yml` only guards `docs/design/**`, which this patch does not touch.
  `git diff HEAD --check` is clean.

## Refute-your-own-test

- **(a) Genuine red?** Yes. `run-verify.sh` reverts the production hunks and re-runs: 62
  assertion failures in the new test file, 0 errors, and no red that comes from the test's
  own fixture (the one such cell is fixed this round). The six new or extended checks also
  fail against iteration 3's production code (the cross-check above), so they bind this
  round's findings, not only the base branch.
- **(b) Production path?** Yes. Every Do cell drives `driver.advance` or `leaves.do_build`
  through the real `_do_build_command`, a real `worktree.ensure` on a local git lane, and
  the real hold, listing, audit, scrub, copy-in and report. Only the builder process is
  faked (`leaves._invoke_leaf_resilient`, as the brief says; the retry cell fakes
  `leaves._invoke` so the real retry wrapper runs). Two new cells inject a fault at a
  boundary without replacing logic: `shutil.rmtree` raising `RecursionError` (what 3.11
  does on a deep tree), and a wrapper that lets the real `_copy_in` run and then plants a
  file and makes the bundle read-only (what a process the builder left running could do).
- **(c) Fixture includes the fault?** Yes. A real link replaces the real output directory
  and points at a real forged set; a real snapshot is rewritten and a real second Do runs;
  a real no-patch exit is followed by a real second Do without a test; a real read-only
  bundle after a real copy-in.

## Residuals (also in docs 04)

- An unconfined builder can still write into the bundle; the checks are the guard (#977).
- An unconfined builder can forge a COMPLETE set in ANOTHER bundle (#977 / #920).
- A process the builder leaves running can plant after the last check.
- `kill -9` of the driver after planting: no check runs; the bundle reads what the plants
  say (BUILT, or COMPLETE with the trio).
- A builder that makes the bundle unwritable or unlistable stops Do, but its plants (or
  copy-in's copies) may stay and the bundle can read BUILT or COMPLETE; the lines say so.
- A changed pre-existing file is named, not restored (#920), and only the Do that saw the
  change is refused: an unattended `pdca flow` run rebuilds on it in its next round. The
  rubric snapshot is the exception: it is taken out and made again from the target.
- An entry the driver cannot read is compared as `?` both times, so a change the driver
  cannot read is not seen; a file inside a directory reached through a link is not compared
  (the link and its type are).
- A leftover output directory (one whose removal failed) stays in `<instance>.pdca-do/`
  with no line; it is clutter only.
- Efficiency (code review, advisory, both rounds): the listing hashes every audited entry,
  archives included, up to three times per Do. Left as is.

## Size

132 918 bytes = 129.8 KiB, over the 125 KiB line (`patch_kb = 125` in the instance's
`[driver.size_signal]`). This round adds 5 966 bytes over iteration 3 for five fixes,
six new or extended test cells, the fixture fix and the docs. The rounds rule fires anyway
this round (iteration 3 measured `rounds: 2`, so this one measures 3; threshold 3), so the §6 size item appears either way. I did
not cut text the reviewers already read to get under the line.

## Housekeeping

Scratch files are in the worktree's ignored `.cache/xcheck/` (gate logs, iteration 3's
`leaves.py` for the cross-check, a stderr-printing script, a scratch bundle holding
`patch.diff` for the C4 run). The new test file was marked intent-to-add in the worktree's
index (`git add -N`) so `git diff HEAD` includes it. `patch.diff` applies to `f4df6fb`
(checked with `git apply --cached --check` on a throwaway index, so the worktree was not
touched). Nothing was written outside the
harness roots, and nothing was deleted.

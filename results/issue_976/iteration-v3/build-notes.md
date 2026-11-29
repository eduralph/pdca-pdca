# Build notes — issue 976 / do-copy-in-and-refuse-planted-later-beat-evidence (iteration 3)

Target: `eduralph/pdca-harness @ main`, worktree base `f4df6fb` (`pdca-integrate: issue_935`,
the stack base `pdca-integration/main-r940f92e39f76`). Line numbers are in the patched tree
unless marked "base". Patch: 9 files, 126 952 bytes (iteration 2: 121 627). The size rule
fires at 125 KiB = 128 000 bytes (`size_signal.py:490-491`, `kb = bytes / 1024`), so this is
123.98 KiB, about 1 KB under it.

## How I started

The sign-off kept the approach and the slice, so I applied iteration 2's `patch.diff` to the
clean worktree (it applied without conflict) and fixed the iteration-2 findings in place.
I read only the brief, iteration 2's `patch.diff` and `build-notes.md` (the carry-forward
points at them), and the base files the fixes touch. I did not read `deferred-findings.json`:
the carry-forward says those six are for the human, not build work.

## What changed since iteration 2 (the carry-forward, item by item)

1. **A bare `OSError` from the builder call skipped the clean-up** (C5 finding, and the
   review's second bullet). In `_do_build_command` the `except OSError as unwritable:`
   clause re-raised an `OSError` with no `__cause__` before any audit. It now runs
   `_clean_after_builder` first (`leaves.py:3157-3158`). Test: `PermissionError("x")` added
   to `test_a_builder_that_raises_after_planting_is_cleaned_up_and_reraised`
   (`test_evidence_provenance.py:530`): the fake plants `check-gates.json`, an accepted
   `SUMMARY.md` and `patch.diff`, then raises; the bundle stays PLANNED and one line names
   the plants. Against iteration 2's code this subtest reads COMPLETE.
2. **A deep directory made the audit raise `RecursionError`, which skipped the whole scrub**
   (the review's first bullet). Fixed at the cause and in the fallbacks:
   - `_fingerprint` now walks with a stack, not recursion (`leaves.py:2590-2613`), so no
     depth of directories makes it raise. It never enters a linked directory, and a path
     past `PATH_MAX` simply reads `?`.
   - Both fallbacks now catch any `Exception`, not only `OSError`, and still take out
     `patch.diff` and the close marker: `_bring_in` (`leaves.py:2927`, the line says "cannot
     read the bundle" and shows `repr(exc)`) and `_clean_after_builder` (`leaves.py:2988`).
   - `_copy_in_left_unsafe` treats any read-back error as "unsafe" (`leaves.py:2897`), so
     copy-in is undone.
   - `_scrub_planted` catches any error when deleting an entry it already renamed aside
     (`leaves.py:2681`). On Python 3.11 `shutil.rmtree` recurses, and the target allows
     3.11 (`template/pyproject.toml.jinja:10`). The renamed entry no longer counts as state,
     so this keeps the "never raises" promise without leaving anything that matters.
   Test: `test_a_deep_directory_beside_the_plants_does_not_stop_the_clean_up`
   (`test_evidence_provenance.py:548`), two subtests at 600 levels (the review measured
   500 and 600): an exit-0 builder with a deep `build-notes.md/a/a/…`, and a `LeafError`
   builder with a deep `tests/test_x.py/…`. Both stay PLANNED and name the plants on one
   line. Against iteration 2's code the first fails with "RecursionError raised, not
   DoRefused" and the second reads COMPLETE.
3. **A pre-existing symlinked `rubric-snapshot.md`** (T5 finding). `_fingerprint` stored a
   link's target path only, so a builder could change the file behind the link and Check
   would read the new rubric (`rubric.py:188-190` follows the link). I chose "account for"
   over "reject": a link's fingerprint now also holds the size and hash of what a reader
   gets through it (`_content(q, True)`, `leaves.py:2606`). That covers every audited link
   (a linked `tracker-comment.md` too), not only the snapshot, in about the same bytes as a
   snapshot-only rejection. `_content` (`leaves.py:2568-2587`) reads from one open file
   descriptor, checked with `fstat`, and opens with `O_NONBLOCK` so a FIFO cannot block the
   driver. A link to a directory is recorded by type, not walked (no cycles). Test:
   `test_a_linked_rubric_snapshot_whose_target_changed_refuses`
   (`test_evidence_provenance.py:651`). Against iteration 2's code it reaches BUILT.
4. **For a read-only bundle the refusal line was wrong** (the review's third bullet).
   `_planted_line` picked its advice from `held` and ignored the state it had read. Now,
   when the bundle does not read PLANNED, the line says "the bundle reads <state>; do NOT
   trust that state, which only what the builder did gives it: put right by hand every file
   this line names before anything else runs on it" (`leaves.py:2727-2729`). The `_report_
   failed_do` "next:" line no longer says "`pdca status` shows what a re-run does next"
   for such a state; it says not to trust it (`leaves.py:3041-3043`). Do only runs at
   PLANNED (`driver.py:69-75`, the only `do_build` caller) and a failed Do copies nothing
   in, so a state other than PLANNED after it can only come from what the builder did.
   I first wrote "move <held + stuck> out", but a builder that deletes `brief.md` leaves
   UNPLANNED with both lists empty ("move [] out"), so the advice points at the files the
   line already names. I checked that case by hand (stderr shown below), not in a test.
   Test: `test_an_unwritable_bundle_is_named_as_not_to_be_trusted`
   (`test_evidence_provenance.py:570`): the fake plants the trio and runs `chmod 555` on
   the bundle; Do raises `DoRefused`, the bundle reads COMPLETE (the residual), the one
   line says "reads COMPLETE; do NOT trust", and no line says "refused until". It skips
   when run as root (root can write a 555 directory). Against iteration 2's code it fails
   on the wording.
   Docs 04, as asked: `:378` (only a file from the hold list stays where it is; a new
   `commit-msg.txt` is taken out, as the next bullet says), `:398-401` (the checks guard
   only the bundle being built, only up to when the builder stops, and only while the
   driver can list and change it), `:409-412` (`kill -9`: `BUILT`, or `COMPLETE` beside
   `check-gates.json` and an accepted `SUMMARY.md`), `:413-416` (unwritable: can read
   `BUILT` or `COMPLETE`, and the line says not to trust it), `:374-376` (hashes are read
   through a link).
5. **One red-leg failure was a crash in the test's own setup.** In
   `test_the_clean_up_never_removes_through_a_linked_directory` (`:418`) the fake staged
   `t/x.py` into the bundle on the base branch, so the cell's own `os.symlink(…, "t")` hit
   `FileExistsError`. The cell now uses `stage=False` and stages after making the link
   (`:425`). On the C4 red leg it now fails with "DoRefusedMissing not raised", an assertion.

Cross-check: I swapped iteration 2's `leaves.py` back in (rebuilt from its `patch.diff` in
the worktree's ignored `.cache/`) and ran the new test file: exactly 5 failures, the five
cells above (the `PermissionError` subtest, both deep-directory subtests, the linked rubric,
the unwritable bundle); the other 39 cells passed. The linked-directory cell passes there,
as it should (iteration 2 already had the link guard; only its base-branch red was wrong).
My `leaves.py` was restored and compared byte for byte afterwards.

## What the change does (whole slice, unchanged from iteration 2 apart from the above)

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
  fresh per Do, shared by its retries, checked to lie outside the bundle and the worktree),
  passed as `env["PDCA_DO_OUTPUT"]` (`:3101`), named by `_build_prompt` (`:3197`),
  `_retry_notice` (`:3266`) and watched by the heartbeat. Granted to every family with a
  grounding flag on top of its old grants (`:3074`, `:3084`, `:3098`); the codex bundle
  grant stays.
- **Copy-in** `_bring_in` `:2915`, `_copy_in` `:2835`, `_dest_refusal` `:2743`, `_new_copy`
  `:2810`, `_undo_copy_in` `:2788`, read-back `_copy_in_left_unsafe` `:2886`. Only the names
  read from the brief before launch, `patch.diff` last, normal file mode, symlinked or
  foreign-owned destinations refused, two phases with rollback (files, then directories).
- **Refusal / scrub** `_audit_bundle` `:2639`, `_scrub_planted` `:2657`, `_planted_line`
  `:2702` (one line, every name through `json.dumps`), `DoRefused` `:2473` (its message
  names no path). Failed / raised / interrupted builder: `_clean_after_builder` `:2980`,
  called on every exit path of the builder call (`:3158`, `:3167`, `:3178`, `:3186`).
- **Rubric across retries**: the rubric text is read once before attempt 1 (`:3123`) and
  every retry's prompt is built from it, so a retry cannot re-create a deleted snapshot.
- **Prompts / docs**: `template/agents/builder.md.jinja:45-52`, `template/AGENTS.md.jinja:20-26`
  (builder part only), `docs/04-do.md:333-416`, `docs/08-command-reference.md:477`. The
  `.claude/agents/builder.md.jinja:16-18` cwd comment is left for #977, as the brief says.

## Deviations from the brief (both carried from iteration 2)

- **Claude `--add-dir <output dir>`** and the claude cell of `test_do_confine.py`: a
  deviation from brief (a), PERMITTED at the iteration-1 sign-off. Docs 04 tells #977 the
  grant is already there (`docs/04-do.md:348`).
- **`test_do_confine.py` codex cell extended, not byte-identical**: its exact
  `assertEqual(extra_argv, ["--add-dir", str(d)])` cannot hold once the output directory is
  a second root. It now asserts the bundle pair comes first, the output-directory pair
  follows, and the output directory lies outside the bundle and the worktree.

## Judgment calls

- New this round: "account for" a symlinked snapshot rather than "reject" it (item 3), and
  advice that points at the named files rather than a computed list (item 4).
- Carried: a Do-owned file with no staged copy refuses rather than only being named; a stale
  Do-owned file from before launch is left in place and named; brief-named paths under a
  first part another beat owns are refused at copy-in but never audited as Do's; a listing
  failure before launch is a plain setup failure. `signoff-decision` is removed on every
  path into ITERATE_DO (base `flow.py:125`, `:165`, `:205`, checked); the auto-iterate cell
  asserts it is gone before the archive (`test_evidence_provenance.py:827`).

## Existing tests changed, and why (unchanged from iteration 2)

- `template/tests/test_do_confine.py`: claude cell's expected argv gains the output-directory
  pair; codex cell extended per brief (6); stderr redirected in both (copy-in prints "exited
  0 but left no patch.diff" for a fake that writes nothing).
- `template/tests/test_builder_retry.py`: `_RECORD` also records each spawn's
  `$PDCA_DO_OUTPUT`; `_output_dir` helper; tearDown removes `<tmp>.pdca-do`; the scripts
  that "do work" write into `$PDCA_DO_OUTPUT`; `_PLANTS_A_PATCH` keeps the old
  bundle-writing shape (`:82`); prompt comparisons pass `output_dir=`; the "patch left
  behind reads BUILT" cell becomes "stays in the output directory and a re-run runs Do"
  (`:255`; a failed builder copies nothing in, which reverses the #537 behaviour on
  purpose); new cell for a patch a failed builder planted (`:269`).
- Not changed: `test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py`
  (brief (d)); they pass.

## Verification

- **C4** `engine/scripts/run-verify.sh` (`PDCA_BUNDLE` = this bundle, `PDCA_WORKTREE` = the
  lane), on the final `patch.diff`: `PDCA-EVIDENCE: C4 PASS — red without the fix, green
  with it`. Green: `test_builder_retry` 12 OK, `test_do_confine` 3 OK,
  `test_evidence_provenance` 44 OK. Red: 5, 2 and 58 failures, 0 errors, no `_FailedTest`,
  no `FileExistsError`; every failure ends in an `AssertionError` (40 of them "DoRefused
  not raised", 5 `'COMPLETE' != 'PLANNED'`, 3 "EVIDENCE_OWNERS is missing", …). Afterwards
  the worktree equals `patch.diff` byte for byte.
- **T2** `engine/scripts/run-docs-check.sh`: docs lint clean, 70 pages rendered, link audit
  clean (the docs 08 anchor into docs 04 still resolves).
- **T3** `engine/scripts/run-suite.sh`: see "Final runs" below.
- **Formatter / hooks**: the target has no Python formatter, linter config or pre-commit
  hook (no config file in the tree, no hook installed in its `.git/hooks`). Its CI runs the
  docs checks (T2), the render / update-compat suite (T3 root) and DCO, which publish adds.
  `docs-immutability.yml` only guards `docs/design/**` records with frontmatter, which this
  patch does not touch. `git diff HEAD --check` is clean.

Stderr of three of the new cases, printed from the test fixture (`<tmp>` shortened):

```
== unwritable bundle (chmod 555 after planting the trio):
leaves: issue_EV1 — Do refused: after the builder exited, the bundle holds files only Check or sign-off may write: ["SUMMARY.md", "check-gates.json"]; ["patch.diff"], written straight into the bundle, could NOT be taken out. Nothing was copied in and the bundle reads COMPLETE; do NOT trust that state, which only what the builder did gives it: put right by hand every file this line names before anything else runs on it.
leaves: issue_EV1 — nothing was copied into the bundle; the builder's output directory is kept at <tmp>/instance.pdca-do/issue_EV1-… (build-notes.md, tests/test_x.py, patch.diff), and nothing deletes it.
leaves: issue_EV1 — next: the bundle reads COMPLETE only because of what the builder did; do NOT trust that state — put right by hand the files named above.
== bare PermissionError after planting the trio (state after: PLANNED):
leaves: issue_EV2 — after the builder failed, the bundle holds files only Check or sign-off may write: ["SUMMARY.md", "check-gates.json"]; ["patch.diff"], written straight into the bundle, was taken out again. Nothing was copied in and the bundle reads PLANNED; a re-run is refused until ["SUMMARY.md", "check-gates.json"] are moved out of "<tmp>/instance/results/issue_EV2".
== builder deleted brief.md (state after: UNPLANNED):
leaves: issue_EV3 — Do refused: after the builder exited, ["brief.md"], there when the builder started, changed or went while it ran and is not put back (#920). Nothing was copied in and the bundle reads UNPLANNED; do NOT trust that state, which only what the builder did gives it: put right by hand every file this line names before anything else runs on it.
```

## Refute-your-own-test

- **(a) Genuine red?** Yes. `run-verify.sh` reverts the production hunks
  (`git apply -R --exclude=tests/* --exclude=template/tests/*`) and re-runs: 58 assertion
  failures in the new test file, 0 errors. The five new checks also fail against iteration
  2's production code (the cross-check above), so they bind the review's findings, not
  only the base branch.
- **(b) Production path?** Yes. Every Do cell drives `driver.advance` or `leaves.do_build`
  through the real `_do_build_command`, a real `worktree.ensure` on a local git lane, and
  the real hold, listing, audit, scrub and copy-in. Only the builder process is faked
  (`leaves._invoke_leaf_resilient`, as the brief says; the retry cell fakes `leaves._invoke`
  so the real retry wrapper runs). The iterate cells run real Check (stub gates and
  reviewer), `assemble`, `signoff.record`, `driver._archive_iteration` and
  `flow._maybe_auto_iterate`.
- **(c) Fixture includes the fault?** Yes. The fake really writes into the real bundle:
  the planted trio, a real 600-level directory tree, a real `chmod 555` on the bundle, a
  real `PermissionError` raised from the builder call, a real symlinked
  `rubric-snapshot.md` whose target file it rewrites, bundle-written `build-notes.md` /
  test files, names with `\n` and `\x1b`, `t -> .` and `t -> <outside>` links, a directory
  at `patch.diff`, a deleted snapshot inside a real retry, `KeyboardInterrupt` after
  planting, and a real `OSError` from the second `shutil.copyfileobj`.

## Residuals (also in docs 04)

- An unconfined builder can still write into the bundle; the checks are the guard (#977).
- An unconfined builder can forge a COMPLETE set in ANOTHER bundle (#977 / #920).
- A process the builder leaves running can plant after the last check.
- `kill -9` of the driver after planting: no check runs; the bundle reads what the plants
  say (BUILT, or COMPLETE with the trio).
- A builder that makes the bundle unwritable or unlistable stops Do, but its plants may
  stay and the bundle can read BUILT or COMPLETE; the line now says not to trust that.
- Changed pre-existing files are named, not restored (#920). For `rubric-snapshot.md` a
  re-run after a rewritten snapshot (or a rewritten link target) uses the rewritten text
  unless the operator deletes it.
- New, small: an entry the driver cannot read is compared as `?` both times, so a change
  the driver cannot read is not seen; a file inside a directory reached through a link is
  not compared (the link and its type are).
- Efficiency (iteration-1 code review, advisory): the listing hashes every audited entry,
  archives included, up to three times per Do, and now also the file behind each audited
  link. Left as is.

## Final runs (on the final patch, 126 952 bytes)

- C4 `engine/scripts/run-verify.sh`: PASS. Green 12 + 3 + 44 OK; red 5 + 2 + 58 failures,
  0 errors.
- T2 `engine/scripts/run-docs-check.sh`: docs lint clean, 70 pages, link audit clean.
- T3 `engine/scripts/run-suite.sh`: `PDCA-EVIDENCE: root suite OK, driver suite OK` —
  root (render + update-compat) 52 tests OK; offline driver suite 3031 tests OK
  (2 skipped), which includes `test_check_resume.py`, `test_gate_logs.py` and
  `test_cycle_evidence.py` unmodified. No `*.pdca-do` directory was left in `/tmp`.

## Housekeeping

Scratch files are in the worktree's ignored `.cache/xcheck/` (gate logs, iteration 2's
rebuilt `leaves.py` for the cross-check, a throwaway git index used to check that
`patch.diff` applies to `f4df6fb`). The new test file was marked intent-to-add in the
worktree's index (`git add -N`) so `git diff HEAD` includes it. Nothing was written outside
the harness roots, and nothing was deleted.

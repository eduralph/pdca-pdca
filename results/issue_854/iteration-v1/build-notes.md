# Build notes — issue 854 / evidence-written-only-by-its-own-beat

Target: `eduralph/pdca-harness` @ `main`, base commit `43b112c` (the lane worktree
`pdca-harness-0.59.pdca-wt-l0`). Citations marked **base** are line numbers on `43b112c`;
citations marked **new** are line numbers after `patch.diff` is applied.

## What the patch does

One routine, two call sites, one owner list, one §6 item, as the brief scoped it.

1. **The owner split** (`state.py`). `DOWNSTREAM_OF_BRIEF` (base `state.py:121-157`) and
   `DOWNSTREAM_GLOBS` (base `:164`) are now derived from owner tables, so an entry cannot
   be added without an owner: `ARTIFACT_OWNERS` (new `state.py:145-191`), `GLOB_OWNERS`
   (new `:206-211`), owner names (new `:128-135`), and `state.owner(name)` (new `:216`),
   which also resolves a leaf's own `*.error.log` / `*.memory.jsonl` by its prefix
   (`build.` → Do, `check-` → Check reviewer leaves, `plan-advisory-` → Plan; any other
   prefix → no owner, set aside by every step). The quarantine directory is a new entry
   (`QUARANTINE_DIR = "evidence-quarantine"`, new `:119`, owner Driver), so an iterate
   archives it with the attempt (`driver._archive_iteration`, base `driver.py:457-494`,
   unchanged). `driver.DOWNSTREAM_OF_BRIEF is state.DOWNSTREAM_OF_BRIEF` still holds
   (`test_cycle_evidence.py:115-116` stays green). Owners follow the brief exactly:
   `rubric-snapshot.md` and `build.*` records are Do's (written by `rubric.load` via
   `rubric.for_builder`, base `leaves.py:2595`, `rubric.py:181-200`); the close marker and
   `MANUAL-VERIFICATION.md` are "Do (close path)", i.e. only `_do_close` (base
   `driver.py:252`) may write them.
2. **The sweep** (`provenance.py`, new file). `Step(d, label, keep=…, fresh=…)` images
   every state-bearing artifact before the step (bytes for anything it may need to put
   back, a digest otherwise); `sweep()` (new `provenance.py:165`) then, for every artifact
   whose owner is not in `keep`: moves anything that appeared or changed into
   `evidence-quarantine/NN-<step>/`, puts back the held bytes of anything that existed
   before the step, writes a `<name>.deleted` note for a deletion, and prints one stderr
   line. Nothing changed → no directory, no line. A move that fails → `_fail_closed` (new
   `:219`): remove the artifact (and leave a `<name>.removed` note if the entry exists),
   restore held inputs, print a `✗` line, raise `QuarantineError`.
3. **Do-exit leg** (`driver.py`). The builder dispatch (base `driver.py:72-75`) now calls
   `_builder_do` (new `driver.py:191-208`): `Step(d, "do", keep={OWNER_DO})` around
   `leaves.do_build` in a `try/finally`, so a builder that raises (base `leaves.py:2435`
   re-raises) is swept too. The `brief.md` bytes are held in memory for the spawn and put
   back if changed (base `_close_class` reads the hint every beat, `driver.py:246-249`).
   `_do_close` is not wrapped (no builder runs). The CHECKED comment (base
   `driver.py:116-120`) gains the ownership qualification and the crash residual.
4. **Gate-run leg** (`gates.py`). `run_gates` (new `gates.py:189-217`) takes the image
   before any gate process, runs both loops, sweeps in a `finally` (after the last gate
   process exited: the configured loop, base `:395-407`, and the `host_ci` loop, base
   `:419-435`), and only then writes logs (`_write_gate_logs`, new `:650-675`) and the
   record (`_finalize`, base `:926-935`, unchanged). `_run_one` no longer writes a log
   inline (base `:614-634`); it hands `(row, label, log-args)` to `pending_logs` (new
   `:643-648`), and the post-loop writer sets `duration_secs` then `log` / `log_error` —
   same keys, same order, same log body (`_write_gate_log`, base `:707`, unchanged). The
   pre-clear (base `:387-393`) stays; the post-loop writer clears `gate-logs/` again
   first. The gate step uses `keep=()` (a gate command owns nothing) and
   `fresh={OWNER_GATES}` (`check-gates.*` / `gate-logs/` written by a command are set
   aside but not put back, because the driver writes its own right after). Because it is
   inside `run_gates`, `pdca gates <id>` (base `cli.py:1177`) is covered; `run_gates_dry`
   (base `:266`) and the working-tree / integration re-gates are untouched.
5. **§6 item** (`assemble.py`). `collect_needs_human` (base `assemble.py:389`) adds
   `provenance.needs_human_items(d)` right after the #263 item (new `assemble.py:447-453`):
   one HUMAN item listing every entry in `evidence-quarantine/`, read from the directory
   itself (so a standalone `pdca gates <id>` sweep reaches the next assembly). Not
   `no_verdict`, so auto-iterate defers it to the handover §6 instead of dropping it when
   the iterate archives the quarantine.
6. **Docs.** `docs/05-check.md:581` new section "Who writes which artifact (issue #854)":
   the owner table, both sweeps, the §6 item, fail-closed, and the residuals
   (`:645`). `docs/04-do.md` ("What Do produces") states what Do owns and links to it
   (anchor `#who-writes-which-artifact-issue-854`, checked by the site link audit).
   `docs/design/architecture/08-crosscutting-concepts.md:19` adds "each written by the beat
   that owns it". `state.state`'s docstring (new `state.py:432`) gains the qualification.

## Where I went beyond the brief's letter (please check these)

- **Owned files an iterate keeps** (`UNARCHIVED_OWNERS`, new `state.py:262`): the three
  `CYCLE_EVIDENCE_ONLY` accumulators and `plan-advisory-*`. They are outside
  `DOWNSTREAM_OF_BRIEF` on purpose (archiving them breaks auto-iterate termination / the
  #603 plan-advisory carry), so the brief's list didn't name them, but the brief's
  fail-closed rule covers them and the hole is real: a builder that deletes
  `plan-advisory-plan-reviewer.md` silently removes open §6 rows (assemble reads them,
  base `assemble.py:494-499`), and `loop-telemetry.json` decides which advisory reviewer
  runs (base `leaves.py:3619-3624`). Cost: +15 lines in `state.py`, +1 in `provenance.py`,
  4 doc rows, 1 test cell (`test_deleted_plan_findings_are_put_back`). `loop-telemetry.json`
  is Do-owned (written during Do, base `leaves.py:2488`), so it is kept at Do.
- **Put back every unowned input, not just the three the brief names.** The rule is
  uniform: anything at a watched path that existed before the step and changed is put
  back. That also covers e.g. a gate command rewriting `rubric-snapshot.md` (the reviewer
  would apply a different rubric) or `dependency-adjudication.json`. No per-name list.
- **The quarantine record protects itself.** A gate command `rm -rf
  "$PDCA_BUNDLE/evidence-quarantine"` would erase the Do-exit sweep's record and with it
  the §6 item. The sweep puts the held record back and files what the step left there
  under its own entry (~12 lines in `sweep`, cell
  `test_a_gate_command_cannot_erase_the_quarantine_record`).
- **A command-written `check-gates.json` is set aside, not just overwritten**, so even an
  exit-0 forger shows up in §6. The brief's case only required "the file the driver's";
  this adds a §6 item in that case.

## Deviations from the brief

- **ADR-0003 is NOT amended.** The brief's Supersedes field asks for it, but
  `.github/workflows/docs-immutability.yml` fails any PR that edits an ADR whose base
  status is `Accepted` (only a pure supersession stamp is allowed), and ADR-0003 is
  `status: Accepted`. Editing it would turn a required PR check red, so the patch would
  not be mergeable. I made and then reverted that edit. The ownership qualification lives
  in the living docs instead (architecture 08 §8.1, docs 04/05) and in `state.state`'s
  docstring. **Human decision:** if the ADR record should carry it, it needs a new ADR
  (e.g. "0022 — bundle evidence is written only by its owning beat", amending 0003 by
  reference, plus its row in `docs/design/adr/README.md`, which `adr_index.py` checks).
- The brief cites "docs 05 Check's artifacts `:584-591`". On base those lines are the
  reviewer's inputs paragraph; I put the owner table in a new subsection just before it
  (`docs/05-check.md:581`), next to the gate-evidence properties it extends.

## Alternatives ruled out (with the cost)

- **A content probe in `state.state`.** Excluded by the brief's Plan-exit gate, and it
  cannot work: the forged `check-gates.json` is byte-for-byte a valid record.
- **Give gate commands a throwaway copy of the bundle as `$PDCA_BUNDLE`** (removes the
  cause for leg 2). It breaks a configured gate of this very instance: `host-ci-docs`
  runs `"$PDCA_BUNDLE/../../engine/scripts/run-host-ci.sh"` (pdca-pdca `pdca.toml:1510`),
  which only resolves when `$PDCA_BUNDLE` is the real `results/issue_<id>/`. It also does
  nothing for leg 1 (the builder's cwd is the instance root, base `leaves.py:2496-2504`),
  so the sweep would still be needed. Rejected.
- **Keep inline log writes and only add a post-loop `rmtree`** (~3 lines in `gates.py`
  instead of +57/−17). Fails the brief's "another configured rule's log" case: a later
  command overwrites an earlier rule's already-written log, and a post-loop clear would
  then delete the driver's own logs too. Deferring the writes is required.
- **Two inline sweeps (driver + gates).** ~120 lines of logic twice; the brief asks for one
  routine.
- **Delete instead of quarantine.** Loses the evidence that something steered the cycle,
  so §6 couldn't name it. Deletion is only the fail-closed fallback.
- **A flat quarantine directory.** A builder's `SUMMARY.md` set aside at Do and a gate's
  `SUMMARY.md` set aside at Check would collide; `rename` over an existing file replaces
  it on Linux, so the first would be lost. The numbered per-step entry costs 2 lines.

## Residuals (stated, not closed)

- The brief's two: a writer that kills the driver before the sweep (the #369 resume
  can't tell forged from paid), and a process a gate command leaves running. Both are in
  docs 05 (`:645-656`).
- The reviewer, advisory, plan, sign-off and publish leaves are not swept (they run in
  temp sandboxes; #855's scope).
- Beat-level ownership means a builder can still rewrite what Do owns: an empty
  `rubric-snapshot.md` (the reviewer then applies no rubric) or a `loop-telemetry.json`
  naming another vendor (steers which advisory reviewer runs). The brief decided
  `rubric-snapshot.md` is Do's; I followed that and extended it to the telemetry. A
  per-leaf split (driver-bookkeeping-at-Do vs. builder) would close both; not done.
- Files outside the owner tables (`notes.json`, `sizing.json`, publish artifacts,
  `signoff-decision`) are not swept. `signoff-decision` is unlinked by flow before the
  sign-off session (base `flow.py:125`), so a planted one is harmless.
- Cosmetic: `leaves._report_failed_do` (base `leaves.py:2446-2477`) runs inside
  `do_build`, before the sweep, so for a failed Do with planted files its "the bundle now
  reads …" advice can name the forged state; the sweep line follows it. The
  `! gate X: evidence log not written` line now prints after all gates, not after each.

## Pre-existing quirk worth knowing for THIS bundle (not fixed)

`brief.test_files` on this brief returns `template/tests/test_evidence_provenance.py`
**and** `check-gates.json`, `SUMMARY.md`, `check-review.md`, `brief.md`, `patch.diff`, …,
because the Test file field mentions them in backticks. `driver._archive_iteration` (base
`driver.py:483-487`) archives every such path that is a file in the bundle, so an
**iterate-do of this bundle would also archive `brief.md`** and the bundle would read
UNPLANNED instead of PLANNED. If you iterate to Do, trim the Test file field to the path
first.

## Verification (red → green), and the forced self-refutation

Runner: the project's documented offline runner, `cd template && PYTHONPATH=src python3 -m
unittest …` (CONTRIBUTING.md:26; the same invocation `engine/scripts/run-verify.sh` uses),
bounded with `timeout`.

- Green: `tests.test_evidence_provenance` — 20 tests, OK.
- Red: production hunks reverted exactly as the C4 gate does (`git apply -R
  --exclude=tests/* --exclude=template/tests/*` on `patch.diff`): the module imports, 15 of
  20 test methods fail, 38 assertion failures (sub-tests counted), 0 errors, no
  `_FailedTest`. The two headline reds are the brief's: leg 1 `'COMPLETE' != 'BUILT'`
  right after the Do beat; leg 2 "a gate command's SUMMARY.md was left where the next beat
  reads it". The 5 cells green both ways are the brief's "unchanged" cases by design: clean
  build (no directory, no line, row keys exactly as today), real `do_build` keeps its
  rubric snapshot, close-disposition bundle, `host_ci` row keys, #369 resume.
- Whole offline driver suite: 2966 tests, OK (2 skips, none in the new file).
- Root suite (`python3 -m tests.run_root_suite`, instance venv): 52 executed, 0 skipped,
  OK. This includes rendering the template and running the rendered instance's own suite,
  where the docs-reading cell skips (the guide isn't shipped) and the rest pass.
- Docs: `lint_docs.py` OK; `render_site.py --check` link audit OK; `docs_links.py` 0
  broken. No formatter or pre-commit hook is configured in the target (no
  `.pre-commit-config.yaml`, no ruff/black config); no new line over 100 columns; no
  unused imports in the new files. `patch.diff` applies cleanly to a clean copy of `43b112c`.

**(a) Genuine red?** Yes. Reverted the fix the way C4 does and re-ran: 15/20 methods red
on assertions, as listed above. Re-applied: 20/20 green.

**(b) Production path?** Yes. The cells drive `driver.advance` (the real Do dispatch →
`_builder_do` → the sweep; the real Check beat → `gates.run_gates` → real `sh` gate
subprocesses; real assembly; the real iterate-do archive), `gates.run_gates` over a real
local git target and lane worktree (needed for `host_ci`), `cli.main(["gates", "ST"])`
loading a real `pdca.toml`, and `leaves.do_build` with a real command-mode builder
subprocess (the rubric cell). The only stand-in is `leaves.do_build` in the Do-exit cells
(`mock.patch.object`): that is the fault injector, the "steered builder", not the code
under test. The driver code that wraps it is production.

**(c) Fixture includes the fault?** Yes. The forged artifacts are really written into the
bundle: by the injected builder at Do, and by real shell gate commands writing through
`$PDCA_BUNDLE` at Check. The fail-closed cell causes a real move failure (a read-only
directory cannot be renamed into another directory; verified `EACCES` on this host as uid
1000) instead of mocking `os.rename`; it skips as root, where permissions don't apply.

## Housekeeping

- The bundle holds the test at the brief-relative path
  `results/issue_854/template/tests/test_evidence_provenance.py` (the path the driver
  archives) and an identical earlier copy at `results/issue_854/test_evidence_provenance.py`.
  The second is redundant and safe to delete by hand.
- The lane worktree has an untracked `.scratch-854/` (site render output, suite logs, a
  base copy used for the clean-apply check). It is not in `patch.diff`. I renamed that
  base copy's nested `.git` to `nested-git-disabled` after it broke
  `tests/test_update_compat.py` (that test copies the worktree's top level and `git add
  -A` refused an embedded repo with no commit); after the rename the root suite is green.
- Nothing pushed, no PR opened.

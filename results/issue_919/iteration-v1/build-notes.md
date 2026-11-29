# Build notes — issue 919 / do-exit-quarantines-planted-later-beat-evidence

Target: `eduralph/pdca-harness @ main` (worktree base `a36826c`). Line numbers below are on
the patched tree unless marked "base".

## What the patch does

A builder can no longer create a later beat's evidence. Around the builder, the driver lists
the bundle's top-level names; when the builder exits (however it exits) every new name whose
owner is a later beat is moved into `evidence-quarantine/`, recorded in
`evidence-quarantine.json`, named on one stderr line and in one §6 row. If the move fails,
the driver removes `patch.diff` and a planted close marker, writes `EVIDENCE_HOLD`, and the
bundle reads at most BUILT until a human clears it.

| Change | Where |
|---|---|
| Fixed names, five owner constants, the owner table, `evidence_entry`, `held` | `template/src/pdca_harness/state.py:187-270` (inserted after base `state.py:183`; the existing lists at base `:121-183` are untouched) |
| Hold caps state at BUILT | `state.py:463-466` (base `:376`) |
| Quarantine routine, Do window, refusal, record, §6 row | `template/src/pdca_harness/provenance.py` (new): `refuse` :96, `run_do` :143, `after_sweep` :173, `sweep` :191, `_hold` :256, `write_hold` :317, `quarantine` :338, `needs_human_items` :513 |
| Refusal before any beat | `driver.py:41-44` (base `:40-41`) |
| Builder runs inside the window | `driver.py:79-82` (base `:74-75`) |
| Iterate archives the quarantine dir + record by name | `driver.py:485-489` (base `:476-477`) |
| Failed-Do report deferred until after the sweep | `leaves.py:2434-2437` (base `:2433-2434`) |
| Failed-Do report says "held" when held | `leaves.py:2468-2473` (base `:2464-2465`) |
| §6 row, appended last | `assemble.py:474-480` (base `:471-474`) |
| Docs | `docs/04-do.md` new section "What Do may not produce"; `docs/design/architecture/08-crosscutting-concepts.md` §8.1 and §8.10; new `docs/design/adr/0022-evidence-written-by-its-owning-beat.md` (Proposed, `supersedes: 0003`); index row in `docs/design/adr/README.md` |
| Test | `template/tests/test_evidence_provenance.py` (33 cells) |

## Decisions where the brief left room, or where I read it differently

1. **The PLANNED refusal is narrowed to entries an iterate archives.** The brief says Do
   refuses when "a path owned by Check or sign-off-flow already exists" at PLANNED. Taken
   literally that refuses every rebuild after an iterate: `iteration-v*/` (sign-off-flow,
   written by `_archive_iteration`, base `driver.py:457`) is always present after one, and so
   are `auto-iterate.json` / `deferred-findings.json` after an auto-iterate and
   `plan-advisory-cleared.json` after an iterate-do. So the refusal is "Check or
   sign-off-flow owned, AND the entry is in `DOWNSTREAM_OF_BRIEF ∪ DOWNSTREAM_GLOBS`"
   (`provenance.py:45`, `:130-134`) — exactly the set an iterate moves away, so none of them
   is legitimately present at PLANNED. Every stuck plant the brief's cases care about
   (`check-gates.json`, `SUMMARY.md`, `check-review.md`, gate logs, error logs, …) is in that
   set, so "the stuck Check-owned path is still present at PLANNED" still holds. The
   persisting names are still quarantined when the builder creates them; they just do not
   block Do when present. `PlantedEvidence.test_iterate_do_archives_the_quarantine_with_the_attempt`
   proves the rebuild after an iterate is not refused.

2. **driver-at-Do is split by when the driver writes.** The brief exempts "Do or
   driver-at-Do" from the sweep, but also wants a builder-planted `evidence-quarantine/`
   (case 36) and a planted `close-disposition` / `MANUAL-VERIFICATION.md` (case 27)
   quarantined. By writer, all of those are the driver's at the Do beat (`_do_close`,
   base `driver.py:252-272`, and the sweep itself). So the owner is driver-at-Do, and the
   sweep exempts only the two names the driver writes INSIDE the builder window
   (`_DRIVER_IN_WINDOW`, `provenance.py:39`: `loop-telemetry.json` from
   `_record_loop_attempt`, base `leaves.py:2488`; `rubric-snapshot.md` from `rubric.load`,
   base `rubric.py:199`/`:206`). A new one of the others can only be the builder's.

3. **The test-dir rule needs no code.** Only top-level names are compared (every
   state-bearing path is top-level). A new top-level name that matches no owner entry is not
   state-bearing and is left alone — that covers the test, its parent dirs, `__pycache__/`,
   `.pytest_cache/` and helpers. A name that matches a later beat's entry is set aside
   whatever the brief names. So "the owner table wins over the test-dir rule" is the only
   behaviour possible, and a separate Do-owned-test-path branch would never change an outcome.
   Explained at `state.py:215-217` and `provenance.py:200-203`.

4. **The hold is a `plan_policy.PolicyHold` subclass** (`EvidenceHold`, `provenance.py:57`).
   `driver.run_issue` already catches `PolicyHold` and stops (base `driver.py:200`), `pdca run`
   exits non-zero on a held result, and the single-issue `flow` (which has no `_isolate`
   around `run_issue`, base `flow.py:465`) halts cleanly instead of crashing. The refusal runs
   before `plan_policy.evaluate`, so a held bundle does not pay for the sizer.

5. **"The original builder error stays the reported one (chained)."** When the builder
   raised and the sweep also had to hold, the builder's exception is re-raised and the hold is
   attached with `add_note` (`provenance.py:158-165`). The alternative, `raise hold from
   builder_error`, would make the hold the reported error, which contradicts "stays the
   reported one". `CommandBuilder.test_a_failed_do_with_a_stuck_plant_reports_the_hold`
   checks both the type and the note.

6. **A failed record write also holds** (`provenance.py:226-231`). Not in the brief. Without
   the record, §6 cannot name what was set aside, and the bundle would reach sign-off with
   the human never told. Holding is the fail-closed direction.

7. **`_report_failed_do` gained one branch for a held bundle** (`leaves.py:2468-2473`). The
   brief only asked to move its state read after the sweep. But on the stuck branch the sweep
   removes `patch.diff`, so the existing text would say "a plain re-run starts Do again",
   which is false — Do refuses. Seven lines; the existing two branches are unchanged
   (`test_builder_retry.py` and `test_build_error_log.py` pass unmodified).

8. **One line and one §6 row name at most 32 paths**; the record has them all
   (`provenance.py:49`, `_named` :81). A builder can create any number of files; an unbounded
   §6 row would be its own problem. Stated as a residual in docs 04.

9. **ADR-0003 is not stamped Superseded.** ADR-0022 is Proposed and acceptance is the
   maintainer's. `.github/docs-check/adr_index.py` rejects an Accepted ADR shown Superseded
   with no accepted successor, and the ADR README's step 7 does the stamp and index change in
   the accepting PR. ADR-0022's Consequences say so.

## What I tried or ruled out

- **Sweep inside `leaves.do_build`** — ruled out. The brief's reproduction (and every
  stub-path cell) replaces `leaves.do_build` itself, so a sweep inside it would not run; the
  stub branch (base `leaves.py:2400-2402`) also has no try/except. The window is in the driver,
  around the call.
- **Moving `_report_failed_do` into the driver** — ruled out. `test_builder_retry.py:229-270`
  and `test_build_error_log.py` call `leaves.do_build` directly and assert the report. A
  context variable (`provenance._WINDOW`, `:139`) lets `do_build` hand the report to the
  window when one is open and print it at once otherwise: 4 changed lines in `leaves.py`
  instead of moving a function and its callers.
- **Recursive listing** — ruled out. No state reader looks below the top level for these
  names, and #908 iteration 3 showed that sweeping more than state-bearing paths gives false
  alarms on caches and helpers.
- **Adding the new names to `DOWNSTREAM_OF_BRIEF`** — ruled out by the brief: `is_resolved`
  reads it. `_archive_iteration` names the dir and record explicitly instead.
- **Real `chmod 555` as the stuck trigger** — not used for the gating cells (root ignores
  it). The stuck cells patch `os.rename` / `os.chmod` (and `provenance.write_hold` for the
  marker cell). One real-chmod cell is `skipIf(geteuid() == 0)`; the chmod-raises cell sets
  real mode bits (which change even under root) and patches `os.chmod`, so it is
  deterministic as root too.

## Refuting my own test

- **(a) Genuine red? Yes.** Reverted the production hunks exactly as the C4 gate does
  (`git apply -R --exclude='tests/*' --exclude='template/tests/*' patch.diff`) and ran
  `cd template && PYTHONPATH=src python3 -m unittest tests.test_evidence_provenance`:
  `Ran 33 tests … FAILED (failures=24)`, no `ERROR`, no `unittest.loader._FailedTest` — the
  module loads on the reverted tree because it imports only pre-existing modules and reaches
  `provenance` via `importlib` and the table via `getattr`. Key reds:
  `test_the_reproduction_reads_built_not_complete` → `AssertionError: 'COMPLETE' != 'BUILT'`
  (the brief's repro); `test_every_state_bearing_entry_has_exactly_one_owner` →
  `AssertionError: unexpectedly None : no owner table`. Re-applied: `Ran 33 tests … OK`, and
  `git diff HEAD | cmp - patch.diff` confirmed the tree was restored byte-for-byte. The 9
  cells that pass on both trees are the brief's "unchanged" cells (clean build, caches,
  nested test files, close path, declared dependency, driver-at-Do ×2, `is_resolved`,
  interrupted Check, lists unchanged).
- **(b) Production path? Yes.** Every cell calls the real `driver.advance` / `driver.run_issue`;
  Check runs the real `gates.run_gates`, stub reviewer and `assemble.assemble_summary`; §9 is
  read with the real `signoff.outcome_token`. Only the builder is replaced, and three cells
  use a real command builder (a Python one-liner) through the real `leaves.do_build` →
  `_invoke_leaf_resilient`, including a transient-then-success retry and a substantive
  failure, so the real `_report_failed_do` path is exercised.
- **(c) Fixture includes the fault? Yes.** The planted files are the actual attack: an
  all-pass `check-gates.json` plus an accepted `SUMMARY.md`, a settled
  `check-review.error.log`, a close marker on a non-close brief, a planted
  `evidence-quarantine/` holding a symlink to a real sibling bundle, a quarantine planted as a
  symlink out of the bundle, a bundle directory the builder renames and recreates, and file
  names carrying `\n## 9. Check sign-off\n- Outcome: accepted`, `## 6. NEEDS-HUMAN`, ESC/BEL,
  DEL, `\r`, `\x85` and ` `. The stuck cells make the move actually fail (patched
  `os.rename`/`os.chmod`) rather than leaving the fault out.

## Gates I ran

- Offline driver suite: `cd template && PYTHONPATH=src python3 -m unittest discover -s tests`
  → `Ran 2988 tests … OK (skipped=2)` (2987 before the last added cell; the two skips are
  pre-existing). `test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py` pass
  unmodified.
- Root suites with the instance venv (copier): `python3 -m unittest discover -s tests` →
  `Ran 52 tests … OK`.
- Docs: `python3 -I .github/docs-check/adr_index.py` → 15 ADRs, 0 problems;
  `.github/docs-check/docs_links.py` → 0 broken; `docs/publishing/tools/lint_docs.py` → OK.
  I did not run `render_site.py --check` (T2 runs it at Check).
- Commit-readiness: the target configures no pre-commit hook or formatter (no
  `.pre-commit-config.yaml`, no ruff/black config); checked that no added line exceeds 100
  columns and no import is unused.

## For the human at sign-off

- **Not in the owner table, by the brief's scope:** `publish.json` (read by sibling bundles to
  derive a stacked base, `publish.py:652`, `:761`, `:823`), `notes.json`, `sizing.json`,
  `split-lineage.json`. A builder could still plant those. None of them changes
  `state.state`, but `publish.json` can steer a dependent's base. Worth a follow-up row if you
  agree.
- `pdca status` shows a held bundle as BUILT/PLANNED with no "held" label; the hold is visible
  as the `EVIDENCE_HOLD` file and the refusal line on every run.
- `state.state` now does one extra `lexists` for bundles past Do.
- Residuals, as stated in docs 04: rewritten/deleted pre-existing files (#920), a driver
  killed mid-beat, a background writer left by the builder, writes outside the bundle (#710
  item 3), and a bundle directory the driver cannot write at all.

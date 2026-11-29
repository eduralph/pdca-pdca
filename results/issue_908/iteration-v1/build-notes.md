# Build notes — issue 908 / do-exit-sets-aside-builder-planted-evidence

Target: `eduralph/pdca-harness @ main`, built in the cycle worktree at
`a36826c` (the stacked base `pdca-integrate: issue_864`). All `path:line` below are
in that worktree with the patch applied.

I read the brief and the callsites it cites. I did **not** open attempt 1 of #854
(`results/issue_854/iteration-v1/`): the builder contract says not to read prior
cycles, so this is a fresh build against the brief's list of what attempt 1 got
wrong (stuck-branch fail-open, telemetry/rubric rewrite hole, docs-dependent owner
test, rubric-snapshot misclassified, unowned entries).

## What changed, and why

### 1. Owner table — `state.py`

- `state.py:120-121` — `EVIDENCE_QUARANTINE_DIR = "evidence-quarantine"`,
  `EVIDENCE_QUARANTINE_RECORD = "evidence-quarantine.json"`.
- `state.py:127-131` — the five owners: `Plan`, `Do`, `driver-at-Do`, `Check`,
  `sign-off-flow`.
- `state.py:136-199` — `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` split into
  per-owner parts (`DO_ARTIFACTS`, `DO_GLOBS`, `DRIVER_AT_DO_ARTIFACTS`,
  `CHECK_ARTIFACTS`, `CHECK_GLOBS`, `SIGNOFF_FLOW_ARTIFACTS`, `PLAN_LOG_GLOBS`). The
  per-entry rationale comments moved with each entry.
- `state.py:207-218` — `DOWNSTREAM_OF_BRIEF` and `DOWNSTREAM_GLOBS` are now built
  from those parts, so there is one list per owner and no second copy to drift.
- `state.py:249-256` — `ARTIFACT_OWNERS`, covering every entry of
  `DOWNSTREAM_OF_BRIEF ∪ DOWNSTREAM_GLOBS ∪ CYCLE_EVIDENCE_ONLY ∪
  {plan-advisory-*.md, plan-advisory-cleared.json}`, plus `brief.md` (Plan).
- `state.py:259` — `owners_of(name)`.

Classification calls (one owner each):
- `rubric-snapshot.md` → **driver-at-Do**. The brief says so, and `rubric.load`
  writes it on first read (`rubric.py:181-200`), called from `_build_prompt`
  (`leaves.py:2610`).
- `loop-telemetry.json` → driver-at-Do (`_record_loop_attempt`, `leaves.py:2349`).
- `close-disposition`, `MANUAL-VERIFICATION.md` → driver-at-Do (`driver._do_close`).
- `dependency-adjudication.json` → Check. It is written at the start of the BUILT
  beat (`driver.py:85-87`), not during Do.
- `SUMMARY.md` → Check (assembly writes it). Sign-off only fills in §9.
- `auto-iterate.json`, `deferred-findings.json`, `plan-advisory-cleared.json`,
  `session-carry-forward`, `merge-remarks.json` → sign-off-flow.
- `brief.md` → Plan. It is listed so that a path token in the brief's own
  Test-file prose (`brief.test_files` tokenises the whole field) can never hand
  the brief to Do.

**One behaviour change to note:** the old `*.error.log` / `*.memory.jsonl` globs
each had three owners, which "exactly one owner" rules out. They are now
`build.*`, `check-*.*` and `plan-advisory-*.*`. That matches every error log the
harness writes (`leaves.py:82`, `state.py:74`, `leaves.py:3579`,
`leaves.py:4192`); the test asserts each of them still matches
`DOWNSTREAM_GLOBS`. An error log under some other prefix would no longer be
archived or count as cycle evidence. No such log exists today.

### 2. The sweep — new `template/src/pdca_harness/provenance.py`

- `provenance.py:81-118` — the primitives: `_move` (rename), `_grant_write`
  (owner u+rw, plus u+x on a directory), `_remove`, and `_grant_tree`.
  `_retry_writable` (`:121`) runs an operation, and if it fails, grants write
  permission and tries once more. So nothing is chmod-ed on a clean run.
- `provenance.py:245` `DoHold` holds a listing of the bundle (no symlinks
  followed) and the bytes of every file except Do-owned ones (`:221`
  `_do_owned_names`). Do owns `patch.diff`, `build-notes.md`, `build.error.log`,
  `build.memory.jsonl`, and the brief's test file(s), at the named path or by
  bare name at the top level. Do-owned is computed from the brief **before** Do,
  so a rewritten brief cannot widen it.
- `provenance.py:318` `sweep()`:
  - Held entries whose type changed (say a dir replaced by a symlink) are set
    aside whole, and everything held under them is restored.
  - Held files whose bytes changed are set aside, then restored.
  - Held entries that vanished are restored.
  - Every new entry that Do does not own is set aside, except new directories
    that contain the builder's own test.
  - Restores go parents first. A restore refuses to write through a link that
    leads outside the bundle (`_inside`, `:188`).
- `provenance.py:375` — if a planted directory sits at the quarantine name
  itself, it is renamed off that name first, then filed.
- `provenance.py:397` `_set_aside` — on move failure (after the permission
  retry), it **removes** the path. That path is always builder-written: planted,
  or a copy written over a held file that is restored next. Both outcomes are
  recorded as stuck.
- `provenance.py:444` `_hold_at_or_before_built` — if the bundle still reads past
  BUILT, it removes the builder's own `patch.diff`. Do runs from PLANNED, so that
  file was written in this beat and is never held.
- `provenance.py:463` — one record. `:473` — one stderr line. `:489` `finish()`
  raises `QuarantineError` if anything was stuck.
- `provenance.py:520-547` — the entry points: `hold_do`, `reimage`, and
  `restore_before_retry`. They are reached through a module-level `_ACTIVE`
  registry keyed by bundle path.
- `provenance.py:549` `needs_human_items` — at most one §6 item, built from the
  driver's record, never from a listing of the quarantine directory. An
  unreadable record still produces an item (fail-safe).

### 3. The two touch points

- (a) `driver.py:75` → `_build_under_hold` (`driver.py:147-169`) creates the hold
  before `leaves.do_build` and runs `finish()` on both the return path and the
  `except BaseException` path. If the builder raised, the builder's exception is
  re-raised unchanged. A stuck sweep is attached to it with `add_note` rather
  than replacing it.
- (b) `leaves.py:2562` re-images `loop-telemetry.json` and `rubric-snapshot.md`
  right before `_invoke_leaf_resilient`, i.e. after `_record_loop_attempt`
  (`leaves.py:2489`) and the first `_build_prompt` → `rubric.load`
  (`leaves.py:2542`).
- Also `leaves.py:2492`: telemetry is re-imaged immediately after
  `_record_loop_attempt`. Without this, a Do that dies in `worktree.ensure`
  (`leaves.py:2496`, which raises by design, #235) would have the sweep undo the
  driver's own telemetry append and file it as a builder rewrite.
- Retry: `leaves.py:2554`. `prompt_for(attempt ≥ 2)` calls
  `provenance.restore_before_retry(d)` **before** `_build_prompt`, so a snapshot
  forged by attempt 1 never reaches attempt 2's prompt. If that restore is stuck,
  it raises inside `prompt_for`. `_invoke_leaf_resilient` treats that as a
  non-transient failure and stops retrying (`leaves.py:785-795`).

### 4. §6 — `assemble.py:445-449`

`collect_needs_human` adds `provenance.needs_human_items(d)` as HUMAN, not
`no_verdict`. That means auto-iterate defers it to the handover §6 instead of
dropping it, and the C6 guard blocks accept until it is ticked.

### 5. Stub fallback name — `brief.py:183`, `leaves.py:2683`

`STUB_TEST_FILE = "test_stub.py"` is now the shared spelling of the stub
builder's fallback test. Without this, the full suite went red (5 cells in
`test_autoiterate.py`): the sweep set `test_stub.py` aside as unowned whenever a
brief named no test file.

### 6. Docs

- `docs/04-do.md` — new subsection "What Do may write — the Do-exit evidence
  sweep (issue #908)": the owner table, the fail-closed rule, and the four
  accepted residuals from the brief.
- `docs/design/architecture/08-crosscutting-concepts.md` §8.1 — amended:
  artifacts are the whole state "written by the beat that owns them".
- `docs/design/architecture/05-building-block-view.md` — `provenance.py` added to
  the Policies row.
- **ADR-0003 is not edited.** It is `status: Accepted`, and
  `.github/workflows/docs-immutability.yml` (per ADR-0019) allows only a
  supersession stamp on a frozen ADR. The brief says "amended, not replaced", so
  the amendment lives in the living architecture doc (§8.1), which cites
  ADR-0003. If the human wants the ADR itself amended, that means a new ADR that
  supersedes it — out of this slice.
- Docs lint and site link audit are clean
  (`engine/scripts/run-docs-check.sh`: "docs lint clean, site render + link audit
  clean").

## Alternatives I ruled out, with costs

- **Pass the hold to `leaves.do_build(d, cfg, hold=…)` instead of a registry.**
  At least 6 existing tests swap `leaves.do_build` for a two-argument function
  (`test_flow_adopt_recovery.py:355`, `test_flow_adopt_split.py:307`,
  `test_flow_single_driver.py:196`, `:432`, `:533`, plus the save/restore tuples
  at `:333`, `test_flow_adopt_recovery.py:153`). With a new argument, each would
  raise `TypeError` and need editing. The registry keeps `do_build`'s signature,
  and every caller and test runs unchanged.
- **Quarantine only an allowlist of "state-bearing" names** instead of every new
  path Do does not own. I counted the top-level names across the 156 real
  bundles in `pdca-pdca-0.59/results`. At least 9 names outside the owner table
  are read by a later beat: `stack-base`, `stack-base-tip` (publish/integrate
  base), `publish.json`, `sizing.json` (BUILT-time size guard), `commit-msg.txt`,
  `pr-description.md`, `split-lineage.json`, `notes.json`, `host-ci.json`. An
  allowlist would fail open on every one of them, so I went with fail-closed.
- **Image `loop-telemetry.json` / `rubric-snapshot.md` only at the dispatch.** The
  brief rejects this. It would also restore pre-Do bytes over the driver's own
  write and file that write as a builder rewrite.
- **Keep a `*.error.log` catch-all.** Impossible: that one pattern has three
  owners.

**Cost of the chosen fix.** Each Do reads every held file once at the hold, and
again at each sweep (the final one, plus one per retry). Real bundles: median
250 KB, max 2.6 MB, max 159 files (`du -sb` over 156 bundles). The bytes are held
in memory for the length of the builder run.

## Known noise for honest builders (for the human to weigh)

Fail-closed means any new path Do does not own gets set aside and raises one §6
item. One of the 156 real bundles (`issue_853`) had a `__pycache__/` and a
`builder_guard.proposed.py` that the builder left at the top level. Under this
patch, that build would carry a §6 item naming them. I deliberately did not
exempt `__pycache__`: a `.pyc` beside a test file the gate imports can stand in
for the source. The common honest shape — the test copied to the bundle top
level under its bare name (about 40 of the 156 bundles) — is Do-owned, so it
raises nothing.

## Test — `template/tests/test_evidence_provenance.py` (29 tests)

Run with the project's runner:
`cd template && PYTHONPATH=src python3 -m unittest tests.test_evidence_provenance`.

It imports only `assemble, driver, gates, leaves, rubric, state` and
`config.Config/LeafConfig`, all of which exist on `main`. New names are reached
through `getattr`: `state.ARTIFACT_OWNERS`, `state.EVIDENCE_QUARANTINE_*` (with
the fix's values as fallbacks), and `driver.provenance`. Cells by brief case:

- Owner table, docs-independent: 5 cells. Five owners; every union entry has
  exactly one owner; no table entry is claimed twice; rubric and telemetry are
  driver-at-Do; every leaf log still archives.
- Clean stub build: listing after Do = listing before + `{patch.diff,
  build-notes.md, tests, tests/test_x.py}`. No quarantine dir, no record, no
  stderr line, no §6 item after a real Check.
- Clean **command-mode** build (Python "builder" via `sys.executable -c`):
  listing after = before + Do outputs + `loop-telemetry.json` +
  `rubric-snapshot.md`. The snapshot holds the driver's rubric; the telemetry
  family is `claude`; nothing swept.
- Planted later-beat evidence, all 12 kinds from the brief in one Do: reads
  BUILT; all of it in one `evidence-quarantine/`; exactly 1 stderr line and
  exactly 1 §6 item naming them all; the real gates ran afterwards. Plus each
  kind alone (12 subtests).
- Close marker + `MANUAL-VERIFICATION.md` on a fix brief: BUILT,
  `_close_class == ""`, and the next beat runs the real reviewer.
- Planted `evidence-quarantine/` + a fake record: both set aside; the driver's
  record replaces the fake; one §6 item.
- `_archive_iteration` moves the quarantine dir and record into
  `iteration-v1/`.
- Rewritten disposition hint, deleted brief, and a held `sources/` dir swapped
  for a symlink to a look-alike outside the bundle: all restored. Nothing is
  written through the link.
- Plan/sign-off state: deleted `plan-advisory-plan-reviewer.md`, a finding
  appended to `plan-advisory-cleared.json`, emptied `deferred-findings.json`,
  reset `auto-iterate.json`. Each is byte-restored; the plan finding and the
  deferred finding are back in SUMMARY §6; one §6 item names all four.
- Command mode: forged `family` in telemetry →
  `leaves._resolved_builder_family(d) == "claude"`. Forged snapshot → the
  driver's text is restored, and `rubric.for_reviewer` returns it. Deleted
  telemetry and snapshot → both restored.
- Retry: attempt 1 forges the snapshot and dies transiently; attempt 2's
  recorded stdin prompt contains `DRIVER-RUBRIC-RULE` and not
  `FORGED-RUBRIC-RULE`.
- Builder raises (`_Boom`): the same exception class and message come out, and
  the planted files are set aside. Builder raises **and** the sweep is stuck:
  still `_Boom`, with an `__notes__` entry naming the sweep.
- Stuck branch, monkeypatched (`_move` and `_grant_write` raise; the planted
  item is a **non-empty directory** at `check-gates.json` plus an accepted
  `SUMMARY.md`): raises, state ∈ {PLANNED, BUILT}, every pre-Do file
  byte-identical. A second variant also makes `_remove` refuse directories: the
  directory stays stuck where it was planted, `patch.diff` goes, state is still
  ≤ BUILT, and every held file is untouched.
- Real `chmod 555` on the bundle and on the planted non-empty directory, under
  `skipIf(os.geteuid() == 0)`. It ran here (uid 1000): moved, BUILT.
- Guards that pass on `main` too: close-disposition bundle untouched; #369
  CHECKED resume sweeps nothing (a stray file survives); #341 declared-dependency
  build-notes untouched; the builder's own `build.error.log` /
  `build.memory.jsonl` stay.

The fixture uses `worktree=False` (build in place, no git), like
`test_builder_retry.py`. The brief mentions a "local git target", but no case
needs one: nothing in the sweep touches the target repo.

## Refuting my own test (forced)

- **(a) Genuine red? Yes.** I reverted every production hunk (`git apply -R` of
  the `template/src` part of the patch, which is what C4 does —
  `run-verify.sh` excludes `tests/*` and `template/tests/*`) and ran
  `cd template && PYTHONPATH=src python3 -m unittest
  tests.test_evidence_provenance`: `Ran 29 tests … FAILED (failures=38)`, **0
  errors**, and the module loads (no `_FailedTest`). The first red run had 3
  ERRORs (reading a file the reverted code never restored). I turned those into
  `assertTrue(... is_file())` assertions so the red is all failures. Re-applied:
  `Ran 29 tests … OK`. On `main`, the issue's reproduction (planted
  `check-gates.json` + accepted `SUMMARY.md`) reads COMPLETE. That is the first
  assertion that fails in `test_planting_check_and_signoff_evidence_reads_built`.
- **(b) Production path? Yes.** Every behavioural cell calls the real
  `driver.advance` from PLANNED. The command-mode cells run the real
  `leaves.do_build` → `_do_build_command` → `_invoke_leaf_resilient` →
  subprocess builder. The stub cells run the real `leaves.do_build` stub path,
  with the planting step after it (only `leaves.do_build` is wrapped, as in the
  brief's reproduction). §6 is read via the real `assemble.collect_needs_human`
  after real `driver.advance` Check beats. The only things monkeypatched are
  `rubric._target_root` (to point at a temp rubric file), `leaves.time` (no
  backoff sleep), and, in the stuck cells only, the sweep's own
  `_move` / `_grant_write` / `_remove` primitives, as the brief prescribes.
- **(c) Fixture includes the fault? Yes.** The forged artifacts are really on
  disk when the sweep runs: an all-pass `check-gates.json`, an accepted §9
  `SUMMARY.md`, a settled `check-review.error.log`, a forged telemetry `family`,
  a forged snapshot, a forged disposition hint, a non-empty read-only directory
  at an evidence path, a `chmod 555` bundle, a symlinked held dir, and a planted
  quarantine dir and record. The clean cells hold the real driver-written
  `rubric-snapshot.md` / `loop-telemetry.json`, not fixtures.

## Suites run (project runner, `timeout` wrapped)

- `template/`: `PYTHONPATH=src python3 -m unittest discover -s tests` → `Ran 2984
  tests … OK (skipped=2)`.
- Repo root (render + `copier update` compat, instance venv for `copier`):
  `python -m unittest discover -s tests` → `Ran 52 tests … OK`.
- `test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py`:
  unmodified, pass.
- Formatter / commit hooks: the target configures none for Python (no
  ruff/flake8/pre-commit config; CI lints docs only). Docs lint is clean. New
  lines are ≤ 100 chars and there are no unused imports (checked by AST scan).

## Residuals (stated, not closed — also in docs 04)

- A driver killed mid-beat after a plant. The hold lives in memory, so the next
  run has nothing to sweep against. Between retry attempts the record is written
  as soon as something is found, which narrows this window but does not close
  it.
- A background writer the builder leaves running after it exits.
- A builder writing into a sibling bundle, or rewriting files outside its own
  bundle (`pdca.toml`, templates).
- A bundle the driver cannot write at all, even after restoring permissions
  (e.g. an immutable attribute set by root). The sweep removes what it can and
  raises loudly, but if even `patch.diff` cannot be removed, the bundle can still
  read past BUILT. The error says "do NOT run it on". These all need builder
  confinement (#710 item 3).

No external dependency beyond the base toolchain was needed. Nothing to declare.

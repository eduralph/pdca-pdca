# Build notes: issue #909, gate-run-writes-only-driver-captured-evidence

Target: `eduralph/pdca-harness @ main`, base `9fdec42` (`origin/main`). `patch.diff` applies
to that base: `git apply --cached --check` against a temporary index read from HEAD passes.
Base line numbers below are `path:line` at `9fdec42`. "Post" numbers are with the patch applied.

## Stop and report: the brief's premise about #919 does not hold on the target

The brief builds on "#919's quarantine routine, record, and `EVIDENCE_HOLD` marker, which
`state.state` already honours on the wave base". **None of these exist on `main` @ `9fdec42`.**

- `git grep -iE "EVIDENCE_HOLD|evidence-quarantine" HEAD -- template/src docs` finds nothing.
- `state.py`, `assemble.py`, `do_safety.py`, `gates.py`, `hold.py` and `driver.py` contain no
  `quarantin` or `EVIDENCE_HOLD` at all.
- What #919/#920 actually landed as (#976) is:
  - `do_safety.py` with the owner table `state.EVIDENCE_OWNERS` (`state.py:247`);
  - the pre-existing-file hold helpers `do_safety._fingerprint` (`do_safety.py:238`),
    `_read_held` (`:522`), `_put_back_file` (`:440`) and `_HOLD_FILE_MAX = 1 MiB` (`:90`);
  - a planted-file routine, `do_safety._scrub_planted` (`do_safety.py:336`). It **renames
    the file to `.pdca-removing-*` and deletes it**. It does not quarantine.
- `state.state` (`state.py:506`) honours no hold marker.
- `assemble.collect_needs_human` (`assemble.py:389`) has no quarantine-record feed.

Following the brief's stop rule ("if Do finds that marker does not cover a gate-time stuck
plant, it stops and reports rather than editing `state.py`"), **`state.py` is not touched.**
Everything the brief asks for is built with what *does* exist:

| Brief asks for | Built as |
|---|---|
| set aside with #919's quarantine routine | #976's `do_safety._scrub_planted` (rename, then delete). Nothing is kept aside. |
| §6 from #919's quarantine record | a `bundle_writes` key in `check-gates.json`, read by 4 new lines in `assemble.py` (post `assemble.py:431-434`). The brief allowed this if cited: there is no record to read on base. |
| `EVIDENCE_HOLD` written, verdict not CHECKED | the run raises `gates.BundleChanged`, takes out its own record (`check-gates.json`/`.md`), and the bundle reads BUILT, from files alone. No persistent marker. |

**Not closed (needs the marker or a `state.py` change):** a planted state-bearing entry
(`SUMMARY.md`, `check-gates.json`, …) that the driver cannot even *rename* stays. The bundle
can then read past BUILT. The driver runs as the gate's user and first restores owner `rwx`
on the bundle and recursively on the plant (`_make_movable`). So a gate command cannot
normally cause this; it would take an immutable attribute (root), a bind mount, or a FUSE
mount. In that case the run still raises `BundleChanged`, and its one `gates:` line says
"the bundle reads <state>, which only the gate command gave it: do NOT trust it". This is
stated as a residual in docs 05. Closing it needs #919's hold marker honoured by
`state.state`, which is a `state.py` change and out of scope.

The other "Not closed" items in docs 05 are the brief's accepted residuals (driver killed
mid-run, background writer, sibling bundle), plus two that follow from the above:
- no marker, so the next Check runs on the bundle as a failed run left it;
- the settled round holds nothing (the brief does not scope `run_settled`).

There is no external dependency, so there is no `NEEDS-HUMAN external dependency:` line.

## What changed, and where

### `template/src/pdca_harness/gates.py`

Base anchors:
- `$PDCA_BUNDLE` export: `gates.py:920`
- `shell=True`: `gates.py:1048`
- `_run_checks`: `gates.py:600`
- `with rows_on:`: `gates.py:664`
- stale-log clear: `gates.py:672-678`
- host_ci loop: `gates.py:704`
- per-row base read: `gates.py:966`
- confirm-once: `gates.py:983`
- in-loop log write: `gates.py:1008-1028`
- `_write_gate_log` def: `gates.py:1102`
- `_finalize`: `gates.py:1321`
- `run_gates`: `gates.py:214`, returning at `:253`
- `run_settled`: `gates.py:283`
- `run_gates_dry`: `gates.py:524`
- standalone `pdca gates`: `cli.py:1249`

1. **Hold keyword, passed by `run_gates` only.**
   - `run_gates` (post `:218-266`) builds `hold = _InputHold(d)` and passes
     `hold_inputs=hold` (post `:254-258`).
   - `_run_checks` gains `hold_inputs: _InputHold | None = None` (post `:620`), used only
     when `bundle is not None` (post `:654`).
   - `run_gates_dry` (post `:539`), `run_close_gates` (post `:484`), the working-tree and
     integration re-gates, and `publish_gates` pass nothing, so they behave as on base.
     `pdca revalidate` neither restores nor removes. The guard cell pins this.
2. **Every row and every confirm attempt starts on the pre-run bundle.**
   - `_rows_on` threads a `settle` callable to `_run_one` (post `:752-753`).
   - `_run_one` calls `settle()` before it builds the env and reads `brief.md` / the
     stack-base marker for the verify base (post `:1168-1169`, base `:920`/`:966`).
   - It calls `settle()` again before the confirm-once attempt (post `:1242-1243`, base `:983`).
   - `settle` puts back each held-as-bytes file that changed or vanished, and takes out
     every entry added since the hold, outside what the run owns.
3. **Logs and record only from the driver's capture, after both loops.**
   - The in-loop write (base `:1008-1028`) is removed. `_run_one` now sets `duration_secs`
     and appends its capture to `logs` (post `:1260-1271`).
   - `_write_gate_logs` (new, post `:1274-1297`) writes them, setting `log`/`log_error`
     after `duration_secs`, so key order is unchanged. The clean-run cell checks
     byte-equality with base.
   - The stale-log clear (base `:672-678`) moved into `_write_gate_logs(clear=True)`, which
     runs after the `with` block that holds both the configured and host_ci loops
     (post `:689-737`).
   - `_finalize` stays last (post `:266`).
4. **Sweep after the rows, fail closed.**
   - `with rows_on, hold.rows():` (post `:689`). The hold's context exits first, so the
     sweep runs before the lane is released, and also runs when a row raises. The row's
     error stays the one raised.
   - `_InputHold._sweep` (post `:1031-1057`):
     - runs `settle` over non-owned entries, then over owned entries (a planted
       `gate-logs/` or `check-gates.*` is removed silently, since the run rewrites them);
     - checks directories and >1 MiB files by fingerprint;
     - puts back the bundle's own mode;
     - prints ONE `gates:` line.
   - If anything could not be undone ("lost"), it removes `check-gates.json`/`.md`, so
     `state.state` reads BUILT, and `rows()` raises `BundleChanged` (post `:865-873`).
     A swapped bundle directory (dev/ino changed) counts as lost: nothing is written into
     the replacement.
5. **Read-only bundle or plant:** `_make_movable` (post `:876-892`) gives owner `rwx` to the
   bundle, and recursively to an offending entry, following no link, before any move.
6. **Record and §6.**
   - `_finalize(..., writes=hold.record())` adds `bundle_writes: {restored, removed}`
     (post `:1589-1608`), only when non-empty. A clean run's record is byte-identical to base.
   - `bundle_writes_items` (post `:909-923`) turns it into ONE §6 item.
   - Gate-owned plants are never named (`_note(..., quiet=owned)`).
7. **`run_settled`** (post `:296-384`): its rows also no longer write logs in the loop.
   It collects and writes after (`clear=False`, as base kept `gate-logs/`), and carries
   `bundle_writes` forward through `_finalize` so a settled round does not drop the §6
   item of the round it completes. Holding the settled round itself is out of scope and
   listed as a residual.

### `template/src/pdca_harness/assemble.py`

- Import of `bundle_writes_items` (post `:20`).
- 4 lines after `_pending_items` (base `:430`, post `:431-434`): one HUMAN `no_verdict`
  §6 item per gate run from `check-gates.json`.
- The brief expected no new `assemble.py` code. It is needed because base has no quarantine
  record or feed to reuse (see above).

### `docs/05-check.md`

New "What a gate command may write" subsection before "Settled rows": the rule, guidance
for gate authors' side outputs, `revalidate` unchanged, and the residuals.

## Tests

`template/tests/test_evidence_provenance.py`: the file exists on base (#976). Cells are
appended after the base file's 950 lines (post `:951` onward). They import only base API (`gates`,
`assemble`, `state`, `cli`) and catch any refusal as `Exception`, so C4 on base fails on
assertions, not import errors.

| Brief case | Cell (post line) |
|---|---|
| forging row: `check-gates.json`, own + unconfigured log, `SUMMARY.md`, `patch.diff`, exit 1 → `fail`/`fail`, logs exactly driver's, inputs byte-identical, no `SUMMARY.md`, one line, one §6 item naming `SUMMARY.md` + `patch.diff`, not `check-gates.json` | `test_a_forging_gate_row_is_recorded_as_the_driver_saw_it` (:1343) via `_assert_driver_record` |
| same through `pdca gates <id>` + `chmod 555` the bundle | `test_pdca_gates_on_a_bundle_the_gate_made_read_only` (:1350), via `cli._gates`, which calls `run_gates` (`cli.py:1249`) |
| gate writes `check-gates.json` + exits 0; another configured rule's log; host_ci row overwrites an earlier row's log | `test_a_planted_record_or_log_is_replaced_by_the_drivers` (:1362) |
| clean run, byte-equal to base | `test_a_clean_run_writes_what_the_base_wrote` (:1399). `CLEAN_EXPECTED` (:1055) was generated by the same stubbed run on base `9fdec42` and checked in. |
| later C4 row sees original `patch.diff` / `brief.md` base line | `test_a_later_verifier_row_reads_the_original_patch_and_brief` (:1411) |
| confirm attempt 2 reads original `patch.diff` | `test_a_confirm_attempt_reads_the_original_patch` (:1432) |
| `rubric-snapshot.md` / `MANUAL-VERIFICATION.md` / `plan-advisory-cleared.json` rewritten, `build-notes.md` deleted → restored, §6 keeps the original plan item; planted `rubric-snapshot.md` where none existed → taken out | `test_rewritten_inputs_are_put_back_and_a_planted_snapshot_taken_out` (:1446) |
| planted non-empty read-only dir + `chmod 555` bundle | `test_a_planted_read_only_tree_in_a_read_only_bundle_is_taken_out` (:1477) |
| edit under `sources/` → not CHECKED (BUILT), even with an earlier CHECKED record present | `test_a_change_that_cannot_be_put_back_keeps_no_record` (:1490) |
| `_run_checks` raises mid-loop → sweep runs, original error reported | `test_a_row_that_raises_still_has_the_bundle_put_back` (:1506) |
| `run_gates_dry` unchanged | `test_guard_a_dry_regate_puts_nothing_back` (:1528). Passes on base too, by design. |
| `test_gate_logs.py`, `test_check_resume.py`, `test_cycle_evidence.py` unmodified | not edited; all pass |
| interrupted Check (#369) | `test_check_resume.py` passes unmodified |

`check-review.md` and the close marker are not separate cells. They take the same path as
`SUMMARY.md`: any entry not in the pre-run listing is removed by `settle`/`_sweep`.

### Other suites edited, and why

Three existing suites had gate commands that **record what they saw by writing a file into
`$PDCA_BUNDLE`**, then read it back after `run_gates`. That is exactly what #909 now removes,
so after the fix those recordings were gone (31 errors in `test_verify_base`, 1 in
`test_host_ci`, 2 in `test_flow_slice`). The recordings moved to the instance root
(`$PDCA_BUNDLE/../../<bundle>.<file>`), outside every bundle. The assertions themselves did
not change.

- `template/tests/test_verify_base.py`: `_REC`, `_ECHO_BASES`, `_echo_row`, the new `_rec()`
  helper, and every reader.
- `template/tests/test_host_ci.py`: `test_check_gate_row_runs_in_the_patched_worktree`.
- `template/tests/test_flow_slice.py`: `_LANE_GATE` and the new `_lane_seen()`.

All three pass **on base too** (revert run below), so they still bind what they tested.

### Runner and results

Runner: `cd template && PYTHONPATH=src python3 -m unittest discover -s tests`, wrapped in
`timeout` (CONTRIBUTING / INTEGRATION §3).

- **Post-fix, full offline suite:** `Ran 4118 tests`, `failures=1, errors=1, skipped=19`.
  Both are environmental and fail identically on base (see (a) below):
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    PermissionError, the sandbox hides the keyring;
  - `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests`: no
    nested user namespaces / bwrap inside this sandbox.
- **Repo-root suite** (`tests/`, render/update-compat): 3 errors, all `shutil.copytree`
  `[Errno 13] Permission denied` on the sandbox's placeholder files in the worktree
  (`.mcp.json`, `.claude/*`). Environmental; unrelated to the patch.
- **Docs:** all pass.
  - `lint_docs.py`: OK
  - `docs_links.py`: 740 links, 0 broken
  - `render_site.py --check`: link audit OK
  - `.github/docs-check` unittest: OK

## Refutation: the three forced questions

**(a) Genuine red?** Yes.
- I saved the production hunks (`git diff -- template/src` → 562-line patch in `$TMPDIR`),
  ran `git checkout -- template/src`, and kept all test changes.
- Ran `test_evidence_provenance test_verify_base test_host_ci test_flow_slice
  test_leaf_workspace_admission test_leaf_sandbox_install`:
  `Ran 338`, `FAILED (failures=11, errors=1)`.
  - The 11 failures are the 10 new non-guard cells. The planted-log cell fails in two
    subtests (`T3-first.log`, `C4-verify.log`), so it counts as two.
  - `test_real_installed_copy_nests` (FAIL) and the keyring cell (ERROR) are the
    environmental pair, the same on base.
  - Every red is an assertion failure, not an import error.
  - The clean-run cell and the guard cell pass on base, as designed: the clean-run cell's
    expected bytes are base output.
  - `test_verify_base`, `test_host_ci` and `test_flow_slice` have no failures on base.
- Re-applied with `git apply`. The new cells went green again inside the full suite above.

**(b) Production path?** Yes.
- Every cell drives the production entry points:
  - `gates.run_gates`;
  - `cli._gates` for `pdca gates <id>`;
  - `gates.run_gates_dry`;
  - `assemble.collect_needs_human` for §6;
  - `state.state`.
- Gate commands are real `sh` commands run by `gates._attempt` under `shell=True` with the
  real `$PDCA_BUNDLE`.
- Only three stubs:
  - the clean-run cell stubs `gates._attempt` with fixed captures, as the brief prescribes;
  - the host_ci cell stubs `worktree.for_gate` to return a plain directory (no git target
    offline). The host_ci loop and the hold are still the real ones;
  - the raise cell wraps the real `gates._run_one` and raises for one row.

**(c) Fixture includes the fault?** Yes.
- The bundle is a real bundle dir under a temp instance root (`cfg.bundle(id)`) with every
  input kind the brief lists: `brief.md`, `patch.diff`, `build-notes.md`,
  `rubric-snapshot.md`, `MANUAL-VERIFICATION.md`, `notes.json`, plan-advisory files,
  `sources/`, `iteration-v1/`.
- The gate commands really write the forgeries:
  - `FORGE` writes `check-gates.json`, `gate-logs/C4-verify.log`, `gate-logs/ghost.log`, an
    ACCEPTED `SUMMARY.md` and `patch.diff`;
  - other cells `chmod 555` the bundle, plant a read-only dir, edit `sources/thread.md`, and
    rewrite `brief.md`'s base line.
- Nothing is curated out. The pre-run byte map is taken with `_inputs(d)` before the run,
  and compared after it.

## Design choices, and rejected alternatives with costs

- **Context manager (`hold.rows()`) rather than extracting the two loops into a function.**
  - Chosen: one changed `with` line (post `:689`).
  - Rejected: an extracted `_run_rows(...)` would move base `:664-716` (51 lines) into a new
    function. That is a ~100-line moved-code diff, and the function would need ~10
    parameters (`cfg`, `scopes`, `labels`, `defer`, `bundle`, `run`, `wt`, `configured`,
    `verify_pin`, `hold`).
- **Record in `check-gates.json` (`bundle_writes`) rather than a new record file.**
  - The gate run already owns `check-gates.json`: it is archived on iterate and replaced on
    re-gate. A clean run omits the key.
  - A separate `gate-bundle-writes.json` would need: an `EVIDENCE_OWNERS` row
    (`state.py:247`, out of scope); adding it to the iterate archive; a staleness rule; and
    the same assemble reader. That is a `state.py` edit plus ~20 lines elsewhere. It is
    also exactly the "quarantine record" the brief expected #919 to provide.
- **Delete (`_scrub_planted`) rather than a quarantine directory.**
  - A quarantine dir is a new bundle entry. It needs an owner in `EVIDENCE_OWNERS`
    (`state.py`), or #976's Do-exit sweep treats it as planted at the next Do.
  - It also needs archive handling and a reader. All of that is #919-scope, plus a
    `state.py` edit, which the brief forbids.
  - Cost of choosing delete: the planted bytes are not kept for forensics. The §6 item
    names them, and the gate's own log holds whatever its command printed.
- **Additions taken out before each row, not just at the end.**
  - The brief says "restore before each row". I also take out additions per row, because
    the per-row base read (base `:966`) reads the stack-base marker. A row that *plants*
    a marker where none existed would otherwise redirect a later C4 row's verify base.
  - Cost: one listdir per row.
- **Gate-owned entries that existed before the run** (`check-gates.json`, `gate-logs/` from a
  previous `pdca gates`) are restored silently per row and replaced by the run's write.
  Directories are digest-only and therefore only checked at the end. A forged log for a
  rule that has not run yet is invisible to the driver's own records anyway: they are
  written only after the loops.
- **Bundle identity check (dev/ino).** Added after self-review. A row that renames the
  bundle away and puts a directory in its place would otherwise get "restored" files
  written into the impostor. Now it is lost → `BundleChanged`, and nothing is written.

## Compatibility note for hosts

A host gate command that keeps side output inside `$PDCA_BUNDLE` (a report, a recording) now
has it removed after every run, with one §6 item each time.
- No shipped gate does this. `git grep` of `engine/`, `template/engine/scripts/`,
  `template/scripts/checks/` and `pdca.toml.jinja`: `run-verify.sh`,
  `test_exercises_production.py`, `contribcheck` and `registry-check` only read
  `$PDCA_BUNDLE`.
- Docs 05 tells gate authors to write side output to stdout (the log) or outside the bundle.
- The three test suites above are the in-repo instances of the pattern, and they were moved.

## Commit-readiness

- The repo has no formatter or linter hook. Its pre-commit runs gitleaks only, and the
  patch contains no secrets.
- `git diff --check` is clean. New `gates.py` lines are ≤ 100 cols, matching the file.
- Docs pass `lint_docs.py`, `docs_links.py` and `render_site.py --check`.
- `patch.diff` lists exactly the 7 tracked files. The sandbox's untracked placeholders
  (`.claude/*`, `.mcp.json`) in the worktree are not in it.

## Self-review against the rubric

- **Deterministic driver.**
  - The hold's order is fixed: `sorted(os.listdir)`.
  - Names in the line and the §6 item go through `json.dumps`, so they cannot split lines.
  - There is no clock in the record. The clean-run cell is byte-equal to base.
- **Fail closed.**
  - Anything not undoable → `BundleChanged`, own record removed, BUILT. Stuck
    state-bearing plant: see "Stop and report".
  - An unreadable entry is held by digest only, and any change to it fails the run.
- **Partial state on failure.**
  - A row raising still sweeps (`rows()` except-path).
  - Logs and record are written only after the sweep, so a raise leaves no half-written
    record.
- **Persistence order.**
  - Sweep → logs → `_finalize` (record last), so `state` can only see CHECKED after a
    clean sweep.
- **Stale state.** A previous `check-gates.json` is removed when the run fails closed
  (cell `:1490`).
- **Locks.** The lane lock is still held across the rows and released after the sweep
  (ExitStack order).
- **Template and rendered output in step.** Only `template/src` and `docs/` changed. No
  `.jinja` affected.
- **Tests CI runs.**
  - All edited tests are under `template/tests`, which CI discovers.
  - Every suite that imports `gates` or mocks `_run_one` / `_attempt` was run: the full
    offline suite.
- **Scope.** No `state.py` change. `run_gates_dry` / `run_close_gates` are unchanged.
  `driver.py` is untouched.

# Build notes — issue #909 (iteration 2): the Check gate run writes only driver-captured evidence

Target: `main` @ `9fdec42` (= `origin/main`), built in the worktree `pdca-harness.pdca-wt-l0`.
Citations `path:line` are on the target with this patch applied, unless marked **base** (= `9fdec42`).
`patch.diff` applies cleanly to a fresh export of `9fdec42` (`git apply --check`), and
`git diff --check` is clean. gitleaks (what the target's pre-commit hook runs) finds no leaks in
the patch or the changed files. The target has no formatter hook.

## What the change does

A gate command runs with `$PDCA_BUNDLE` set to the bundle and `shell=True`
(base `gates.py:920`, `:1048`). So a test the patch ships can forge `check-gates.json`, a gate
log or `SUMMARY.md`, or rewrite `patch.diff`/`brief.md` that a later row then measures. The
patch adds a run-scoped hold, `_InputHold` (`template/src/pdca_harness/gates.py:949-1222`):

- **Turned on only by `run_gates`.** It is created at `gates.py:255` and passed through the
  new `_run_checks(hold_inputs=…)` keyword (`gates.py:623`, `:659`). `run_gates_dry` (`pdca
  revalidate`), `run_close_gates` and every re-gate pass nothing, so they behave as on base.
- **Taken just before the first row** (`take`, `gates.py:977-990`). It records every
  top-level entry by `do_safety._fingerprint` (#920's helper). Each regular file of at most
  `do_safety._HOLD_FILE_MAX` (1 MiB) is also held as bytes plus mode, read with
  `do_safety._read_held`. Directories and bigger files are held by content only.
- **Restored before every row and every confirm attempt.** `_run_one` calls `before()` before
  the base ladder reads `brief.md` (`gates.py:1329-1330`) and again before the confirm-once
  re-run (`gates.py:1403-1404`). That callback is `_InputHold.before_row`
  (`gates.py:1020-1026`). It puts back each held file that changed or went (via
  `do_safety._put_back_file`). It takes out every new entry (via #976's
  `do_safety._scrub_planted`), including plants under names the run owns. A held entry whose
  content changed but has no bytes to put back is marked **lost**, and so is a replaced bundle
  directory. On the first loss it raises `BundleChanged` (`gates.py:888-896`), so **no
  further row runs**.
- **Swept once the rows are done or one raised.** `rows()`/`_sweep()` live at
  `gates.py:1148-1193`, and the sweep runs inside `with rows_on` (`gates.py:694`), so it holds
  the lane lock. When nothing was lost, the logs are then written from the driver's capture,
  still under the lane lock (`_held_rows`, `gates.py:781-789`; `_write_gate_logs`,
  `gates.py:1435-1458`). The stale-log clear (base `gates.py:672-678`) moved here, to just
  before the write. `_finalize` stays last and adds `bundle_writes` to the record
  (`gates.py:1768-1769`).
- **One stderr line per run, one §6 item.** The `gates:` line comes from `_sweep`. The §6 item
  is `bundle_writes_items` (`gates.py:932-946`), read by `assemble.collect_needs_human`
  (`assemble.py:20`, `:431-435`). Names go through `json.dumps`. Plants under names the run
  owns are replaced silently.
- **Fail-closed.** Once anything is lost, the run **deletes and overwrites nothing**: each
  version it moves aside is kept under `.pdca-gate-kept-<hex>`, which is unowned and so
  carries no state (`_keep`/`_kept_as`, `gates.py:1124-1141`). An earlier run's
  `check-gates.json`/`.md`/`gate-logs/` is kept aside too (`gates.py:1168-1173`), so
  `state.state(d)` reads at most BUILT. Nothing is recorded, and `BundleChanged` propagates.
  `pdca gates <id>` and `pdca run <id>` print one `pdca:` line and exit 1 (`cli.py:1250-1254`,
  `cli.py:471`). Before any move the driver gives itself owner rwx on the bundle (and, deep,
  on the path to move) via `_make_movable` (`gates.py:899-915`). Afterwards it restores the
  bundle's pre-run mode (`_own_mode`, `gates.py:1028-1033`).
- **Replaced or relinked bundle directory** (`_home`/`_back_home`, `gates.py:1035-1083`). An
  identity check on `(st_dev, st_ino)` before every row catches it. Whatever stands at the
  path is renamed aside beside the bundle, never followed or entered: a symlink to a sibling
  bundle is moved as a link. The original directory is then found beside it by inode and moved
  back. The results directory is made writable for those two renames and given its pre-run
  mode back.
- `run_settled` (the #1040 round) now also writes its logs from capture, after its rows and
  under its lane lock (`gates.py:367-369`), because `_run_one` no longer writes logs in the
  loop. It keeps the round's `bundle_writes` (`gates.py:387`). It holds nothing; see residuals.

Docs:
- `docs/05-check.md:598-640` adds "What a gate command may write": the rule, the fail-closed
  path, and the residuals.
- `docs/08-command-reference.md:292-294` adds the exit-1 sentence.
- Gate authors are told (carry-forward 3) in
  `template/PCDA/quality-cycle/10-adapting.md:79` (the `scope = "bundle"` contract) and in the
  gates comment, `template/pdca.toml.jinja:1068-1071`.
- No new config key, so nothing else in the rendered output needs to move in step.

## Carry-forward from iteration 1 — how each item is addressed (not the rejected approach)

1. **C5 — 1 MiB + 1 entries.** Iteration 1 checked hash-only entries only at the end, and
   missed a change once the original bytes came back. Now every `before_row` re-fingerprints
   every held entry (`gates.py:1008-1011`). A changed content-only entry is lost at once, and
   it stays lost whatever it reads later (the "sticky" note). The run stops before the next row.
   - Test: `test_a_rewritten_file_over_the_hold_limit_stops_the_run_at_the_next_row`
     (`test_evidence_provenance.py:1568`) uses three rows: rewrite the 1 MiB + 1 B
     `patch.diff`, run a verifier that reads it, put the original back. The verifier never
     runs, no record is kept, and the bundle reads BUILT.
   - Mutation A (`before_row` restores but never raises) turns it red with "the verifier
     measured the rewrite".
   - The boundary cell `test_a_file_of_exactly_the_hold_limit_is_put_back` (`:1513`) pins the
     ≤ in "at most 1 MiB".
2. **Replaced bundle directory left COMPLETE.** `_home()` now moves the impostor aside and
   brings the original back, and the lost sweep keeps any record aside.
   - Tests:
     - `test_a_replaced_bundle_directory_is_moved_back_and_keeps_no_record` (`:1590`) has two
       cases, the second also making `results/` read-only.
     - `test_a_bundle_path_linked_to_another_bundle_is_never_written_through` (`:1620`):
       the sibling bundle is byte-identical afterwards and keeps its state, and the link is
       kept aside.
   - Mutation B (`_home` notes the loss but moves nothing, which is iteration 1's behaviour)
     reproduces the adversary's finding: `AssertionError: 'COMPLETE' != 'BUILT'`.
3. **Gate authors not told (P3).** `10-adapting.md:79` and `pdca.toml.jinja:1068-1071` now
   say it.
4. **Docs and code disagreed** on the replaced directory. Docs 05 now describes exactly what
   the code does, and the cells above prove the BUILT claim.
5. **`pdca gates <id>` traceback on `BundleChanged`.** It is now caught and exits 1
   (`cli.py:1250-1254`), and so is `pdca run`/`flow <id>` (`cli.py:471`).
   `driver.run_issue` (`driver.py:204-211`) lets it through, so the `main` arm is reached in
   production. Cell: `test_pdca_gates_and_pdca_run_exit_1_on_a_run_that_keeps_no_record`
   (`:1661`). Each arm reverted alone turns it red: the `BundleChanged(...)` object comes back
   instead of 1.

Also from iteration 1's check-review:
- **T1 FAIL (logs written after the lane lock was released).** The logs are now written inside
  `with rows_on, _held_rows(...)` (`gates.py:694`), so `_held_rows` exits before `rows_on`
  releases the lane. Guard cell: `test_guard_the_logs_are_written_while_the_lane_lock_is_held`
  (`:1418`). It records `gate-logs/` from an ExitStack callback registered on the lock. It
  passes on base too, where logs were written in the loop under the lock, and would fail on
  iteration 1.
- **C3 (plants deleted with no copy).** Partly addressed: once a run is lost, nothing is
  deleted. The durable quarantine is the deferred human decision below.

## STOP-AND-REPORT: #919's `EVIDENCE_HOLD` / quarantine routine / quarantine record are not on the target

The brief assumes a wave base of `main` + #919 + #920 and says: "if Do finds that marker does
not cover a gate-time stuck plant, it stops and reports rather than editing `state.py`".

On `9fdec42`, `grep -rn -i "EVIDENCE_HOLD\|evidence-quarantine\|quarantine" template/src`
finds only `flow._quarantine_summary` (`flow.py:103`), which is the sign-off SUMMARY rename and
unrelated. #976 (the owner table `state.EVIDENCE_OWNERS`, `do_safety._scrub_planted`) and #920
(`_fingerprint`, `_read_held`, `_put_back_file`) are present. #919's marker, routine and record
are not. iteration-v1 reported the same, and the human deferred that finding
(`deferred-findings.json`), so it is reported again here, not decided.

`state.py` is untouched. What stands in for each missing piece:
- **Instead of `EVIDENCE_HOLD`:** the run keeps no gate record (any earlier one is moved
  aside, not deleted), so `state.state(d)` reads ≤ BUILT. It raises `BundleChanged` and prints
  one line naming every entry and where each moved version is kept. It is **not durable**: the
  next Check runs again on whatever the human left. A planted state-bearing path that cannot
  even be renamed (an immutable attribute, a mount point) leaves the state wherever that file
  puts it. The line then says "the bundle reads X, which only the gate command gave it: do NOT
  trust it". Only #919's marker in `state.state` can close that.
- **Instead of #919's quarantine routine:** in a clean run, #976's `_scrub_planted`
  (rename-then-delete). In a lost run, keep-aside under `.pdca-gate-kept-…`.
- **Instead of #919's record:** the §6 item reads `bundle_writes` from `check-gates.json`.
  That is the `assemble.py` code the brief did not expect (`assemble.py:20`, `:431-435`; 5
  lines). The brief says "if Do finds it needs some, it cites why": no quarantine record
  exists on the target for `collect_needs_human` to read.

## Rejected alternatives (with cost)

- **Remove the cause: run gate rows with no write access to `results/`** (an OS sandbox,
  e.g. a `bwrap --ro-bind <results>` wrapper around `_attempt`).
  - Nothing on the target sandboxes gate rows today. The bwrap path the harness has is
    Claude Code's leaf sandbox, and the host already needs `scripts/install-leaf-sandbox.sh`
    to get a nestable bwrap past Ubuntu 24.04's userns restriction (`leaves.py:711-713`).
  - Cost: a new per-row wrapper, roughly 40-60 lines in `gates._attempt` plus a doctor row,
    plus pass-through of the Docker socket for Docker-backed gates. It has no macOS
    equivalent, so the hold would still be needed as the portable floor.
  - It is also outside the brief, which fixes the hold design in Scope. Noted as the
    cause-removing follow-up.
- **Keep running rows after a loss** (iteration 1). Every later row then measures input that
  cannot be put back, and with the final-only check a revert was invisible. Rejected on
  correctness (mutation A), not cost. Stopping costs 2 lines (`gates.py:1025-1026`).
- **Note a replaced directory as lost, but move nothing** (iteration 1). The bundle read
  COMPLETE, from the impostor's forged files (mutation B). The fix is about 45 lines
  (`gates.py:1035-1083`).
- **Write the logs in `_finalize`** (iteration 1). That is outside the lane lock (T1 FAIL).
  `_held_rows` costs 10 lines (`gates.py:780-789`).
- **Hold directories by bytes** (`do_safety._put_back_tree`). Rejected because the brief's
  Scope fixes directories as content-only. It would also read every `iteration-v*/` tree
  (several MB of earlier `gate-logs/`) into memory for every Check.

## Tests

**Cells added to `template/tests/test_evidence_provenance.py`** (base 950 lines; cells at
`:949-1715`). These are 18 tests; 2 use subtests. The fixtures and `CLEAN_EXPECTED` are carried
over from iteration 1: same base blob `8c947b5`, and the clean cell passes on base, which
proves `CLEAN_EXPECTED` is the base's bytes. Only base API is imported. `cli` was added to the
imports; it is on base. New names are spelled as literals (`".pdca-gate-kept-"`,
`"bundle_writes"` inside the item), and a refusal is caught as `Exception`.

**Test-only fixture edits in three other suites.** Their gate commands recorded what they saw
*into* `$PDCA_BUNDLE`, which the gate run now takes out after the rows. They now record beside
the bundle root, under their own temp root:
- `test_flow_slice.py:784-797`, `:851`, `:863`
- `test_host_ci.py:491-502`
- `test_verify_base.py:44-60`, `:71`, `:144`, `:352-354`, `:370`, `:396`, `:408`

These are the same edits as iteration 1, re-applied unchanged. The must-pass-unmodified suites
`test_gate_logs.py`, `test_check_resume.py` and `test_cycle_evidence.py` are not touched and
pass.

**Runs** (the project runner `cd template && PYTHONPATH=src python3 -m unittest …`, always
under `timeout`):
- New module: 66 tests, OK.
- Targeted:
  - Suites: `test_evidence_provenance`, `test_gate_logs`, `test_check_resume`,
    `test_cycle_evidence`, `test_gate_confirm`, `test_settled_rounds`, `test_host_ci`,
    `test_flow_slice`, `test_verify_base`.
  - Result: 314 tests, OK.
- Full offline suite (`discover -s tests`, run again after the last code edit): 4125 tests,
  2 failing. Both are environmental and fail the same way on base in this sandbox:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`
    (`PermissionError: [Errno 1]`, the OS keyring);
  - `test_leaf_sandbox_install…test_real_installed_copy_nests` (nested bwrap userns).
- Root suite:
  - With `/usr/bin/python3`: 56 OK, 3 skipped, rc 77 (copier is not importable).
  - With copier's own interpreter: the rendered-instance run fails the same 2 environmental
    tests plus `test_flow_slice.CliSurface.test_no_pdca_toml_is_clean_error_not_traceback`
    (rc 0 ≠ 2).
  - That third one fails identically on a base export (4107 tests there; the 18 extra here
    are the new cells), so it is environmental too.
- Docs: `lint_docs.py` OK; `.github/docs-check/docs_links.py` 0 broken;
  `render_site.py --check` link audit OK; `adr_index.py` 0 problems;
  `test_docs_permission_mode.py` OK.

### Red → green, and the three forced questions

**(a) Genuine red? — yes.** I reverted the production hunks (`git checkout -- template/src`),
kept the test cells, ran them, then re-applied the saved patch; the result was byte-identical,
checked with `cmp`.
- With the fix reverted, 15 of 18 cells fail: 18 failures counted per subtest, 0 errors, all
  on assertions.
  - e.g. `['C4-verify.log', 'ghost.log'] != ['C4-verify.log']`;
  - `'forged' != '--- a/f…@@ original @@'` (later verifier and confirm attempt);
  - the CLI arm returns `0 != 1`;
  - the symlinked path writes through into the sibling bundle;
  - the replaced directory reads past BUILT.
- The 3 that pass on base are by design: `test_a_clean_run_writes_what_the_base_wrote` (an
  equivalence check) and the two `guard_` cells.
- Partial reverts also go red: each CLI arm alone, and the §6 hunk alone (`0 != 1 : []`).
- Two mutations tied to the carry-forward go red too (A and B above).

**(b) Production path? — yes.** Every cell drives the production entry points:
- `gates.run_gates` (the call `driver.advance` makes, `driver.py:108`), `cli._gates`,
  `cli.main(["run", …])` → `driver.run_issue`, `gates.run_gates_dry`, and
  `assemble.collect_needs_human`.
- Gate rows are real `sh` commands run by the real `_attempt`.
- The stubs:
  - the clean-bytes cell stubs `gates._attempt`, to pin timestamps;
  - two cells stub `worktree.for_gate`, to get a patched tree (host-CI) or to observe the lane
    lock;
  - one cell wraps `_run_one`, to make a row raise; the wrapper calls the real one;
  - the CLI cell patches `Config.load`, to point `main` at the fixture instance.
- No hold logic is re-implemented in the test.

**(c) Fixture includes the fault? — yes.** Each cell's gate command performs the actual write
it tests:
- forging the record and logs, planting SUMMARY, rewriting `patch.diff`/`brief.md`;
- `chmod 555` of the bundle, its parent, or a planted tree;
- editing `sources/` and `iteration-v1/`, renaming `sources/`;
- `mv`-ing the bundle and leaving a copy or a symlink to an accepted sibling;
- a >1 MiB rewrite.

Nothing is curated out. The sibling bundle in the link cell is a real COMPLETE bundle, produced
by a real gate run plus an accepted §9.

## Residuals (accepted or not closed; also in docs 05)

- A driver killed mid-row leaves what that row wrote. That is the brief's accepted residual;
  #369 resume is unchanged and `test_check_resume` passes.
- A background process a row leaves behind can write after the sweep.
- Writes outside the bundle are not seen: a sibling bundle, `results/` itself (bar its mode,
  which is put back in the replaced-directory case).
- A change a row makes and undoes before it exits is not seen. That is inherent to
  between-row checks; only an OS sandbox closes it.
- No durable mark; see the stop-and-report above.
- The settled round (`run_settled`) holds nothing. It was out of the brief's scope, and
  iteration 1 deferred it as a human finding.
- If deleting a taken-out plant fails, `do_safety._delete_aside` prints its own
  `leaves: … could not delete …` line next to the one `gates:` line. That only happens when a
  renamed plant cannot be removed, and the leftover carries no state.
- Cost: every row and attempt re-fingerprints the bundle. That is a SHA-256 of `sources/`,
  `iteration-v*/` and `gate-logs/`, a few MB at most for a typical bundle, so milliseconds per
  row against gate rows that take seconds to minutes.

## For the human at sign-off

- `template/PCDA/quality-cycle/10-adapting.md` is the vendored model spec. Per INTEGRATION §4
  (`docs/INTEGRATION.md:194`), a change there is a NEEDS-HUMAN by design. The one sentence
  added at `:79` was asked for by carry-forward item 3.
- The #919 decision above (deferred-findings C1) is still yours: land #919's marker, routine
  and record first, or accept the non-durable substitute.
- No external dependency outside the brief was needed. copier as a library is only for the
  optional root render suite, and was run with the copier install's own interpreter.

# Build notes — #909 `gate-run-writes-only-driver-captured-evidence`, iteration 3

Target `eduralph/pdca-harness @ main`. The worktree `$PDCA_WORKTREE` is detached at `9fdec42`
(= `origin/main`; #920 is merged, #976 is present). `patch.diff` = `git diff HEAD` over 11
tracked files (2157 lines). It applies cleanly (`git apply --check`) to a fresh
`git archive 9fdec42` export, and it carries no sandbox placeholder or untracked file. Unless a
line says "base", every `path:line` below is on the patched tree (= base + `patch.diff`).

This iteration started from the iteration-2 patch, which applies cleanly, and changes only what
the iteration-2 carry-forward asks for. Delta against iteration 2 (measured with `diff -u` on the
two trees):
`template/src/pdca_harness/gates.py` +183/−61, `docs/05-check.md` +28/−11, test file +204/−0
(8 new cells in 2 new classes, plus `import errno`). Unchanged from iteration 2: `cli.py`,
`assemble.py`, `pdca.toml.jinja`, `10-adapting.md`, `docs/08-command-reference.md`,
`test_flow_slice.py`, `test_host_ci.py`, `test_verify_base.py`.

## STOP-AND-REPORT (unchanged since iteration 1): #919's machinery is not on this base

The brief relies on #919's `EVIDENCE_HOLD` marker, its quarantine routine and its quarantine
record "as folded onto the wave base". None of these exist on `9fdec42`. `git grep -i -E
'EVIDENCE_HOLD|quarantine' 9fdec42 -- template/src` finds only `flow._quarantine_summary`
(`flow.py:103`, a SUMMARY quarantine for flow, which is not #919's routine). The brief says that if
the marker does not cover a gate-time stuck plant, Do "stops and reports rather than editing
`state.py`". So `state.py` is untouched, and the human decides the following (Check already
deferred these findings):

- Plants are **taken out**, not quarantined. They are renamed to an unowned name and deleted,
  using #976's `do_safety._scrub_planted` (`gates.py:1147-1165`). Once anything is lost they are
  **kept** under `.pdca-gate-kept-*` instead (`_keep`, `gates.py:1167-1178`).
- §6 is fed by a new `bundle_writes` key: `BUNDLE_WRITES_KEY` (`gates.py:882`),
  `_InputHold.record` (`gates.py:1340-1344`) → `_finalize` (`gates.py:1891`) →
  `bundle_writes_items` (`gates.py:945-959`) → `assemble.collect_needs_human`
  (`assemble.py:431-435`, import `assemble.py:20`). This is the "new `assemble.py` code" the brief
  asks to be cited: it exists because #919's record is not on this base to feed §6.
- There is no `EVIDENCE_HOLD` marker. This iteration's fail-closed fallback for a stuck plant uses
  only base machinery, described below.

## Carry-forward item 1 (C5): stay at or before BUILT when the clean-up itself fails

The reviewer found two paths: a failed listing skipped the invalidation, and a failed move left the
record in place, so the bundle could still read CHECKED or later after the run raised. Both now go
through `_InputHold._fail_closed` (`gates.py:1252-1285`), which `_sweep` calls whenever anything is
lost (`gates.py:1221-1222`), on both the raised and the clean path:

1. **The record is moved by its name. No listing is needed.** `_fail_closed` calls `_keep` on each
   of `GATE_RUN_OWNS` (`gates.py:876`, loop at `:1273-1275`). A failure is noted lost; nothing is
   deleted.
2. **If that still leaves the bundle able to read past BUILT, the patch is moved aside too.**
   `_past_built` (`gates.py:1287-1298`) returns true in any of these cases:
   - the record still stands;
   - a lost entry that is later-beat evidence still stands (`state.later_beat_evidence(d, names)`,
     `state.py:329`; with names given it reads nothing from disk);
   - the bundle could not be listed (`_UNLISTED`, `gates.py:890`).

   In those cases `_fail_closed` moves `patch.diff` and the close marker aside (`_UNBUILT`,
   `gates.py:879`, loop at `:1276-1284`). `state._state` then stops at "no patch.diff and no close
   marker" (`state.py:528`) and the bundle reads PLANNED, before it ever reaches the record test at
   `state.py:544`, the line the reviewer cited. Do will not start while the pinned file stands,
   because #976's `leaves._hold_before_do` (`leaves.py:3347`) refuses Do in a PLANNED bundle that
   holds later-beat evidence (`check-gates.json` is Check-owned, `state.py:281`). The `gates:` line
   names what was moved and says to move it back once no such file is left (`gates.py:1328-1334`,
   `:1236-1238`).
3. **A failed listing no longer skips anything.** `restore()` (`gates.py:1012-1041`) now puts every
   held file back by its name before it lists. A listing failure only notes `"/"` lost
   (`:1034-1037`) and the sweep continues into step 1 and step 2.
4. **A replacement directory that cannot be moved aside** (`blocked`, `gates.py:1099-1104`) is
   treated as all-planted. When its identity does not match the held bundle, `_fail_closed` moves
   its record and patch aside inside it (`gates.py:1276`). It never enters a link (`:1270`).
5. **A results directory that a row made unsearchable** (`chmod 0 "$PDCA_BUNDLE/.."`) used to fail
   the lookup and lose everything. `_home()` (`gates.py:1060-1090`) now restores the owner bits on
   the parent, retries the lookup, and gives the parent back its pre-run mode (`self.up`, taken in
   `take()` at `gates.py:1002`).
6. **Nothing can be moved** (record and `patch.diff` both pinned): only a state marker could hold
   this case, and this brief forbids a `state.py` change. The line says "do NOT trust it" and names
   `["patch.diff"] could not be moved aside either` (`gates.py:1335-1337`, `:1240-1242`). It is
   documented as a residual (`docs/05-check.md:654-656`).

The docs bullet is "When its own clean-up fails, the bundle still reads no further than BUILT"
(`docs/05-check.md:629-635`). The section comment is at `gates.py:872-873`.

Cells (all red on base and on the iteration-2 code, green now):
- `TheGateRunFailsClosedWhenItsOwnCleanUpFails` (`template/tests/test_evidence_provenance.py:1718`):
  - `test_a_plant_that_cannot_be_moved_out_takes_the_patch_out_of_the_way` (`:1734`; subTests:
    pinned `check-gates.json`, pinned `SUMMARY.md` → PLANNED, `later_beat_evidence == [pinned]`,
    `patch.diff` kept, ONE line);
  - `test_a_bundle_where_nothing_can_be_moved_is_named_not_to_be_trusted` (`:1756`);
  - `test_a_bundle_that_cannot_be_listed_reads_no_further_than_built` (`:1770`);
  - `test_a_replacement_that_cannot_be_moved_aside_reads_no_further_than_built` (`:1793`);
  - `test_a_results_directory_a_row_made_unsearchable_is_opened_again` (`:1814`; a real `chmod 0`
    by the row).

## Carry-forward item 2 (P3): an earlier run's `gate-logs/` deleted mid-run

The reviewer's scenario: an earlier `gate-logs/` changed by a row was taken out mid-run, then a
later row raised, and the earlier record was put back pointing at the deleted logs.

- `restore()` no longer touches a pre-existing entry that the run owns and holds by content only:
  - it is not noted lost (`gates.py:1028-1030`, skips `GATE_RUN_OWNS`);
  - `_take_out` receives only **new** names (`:1039`).
- The sweep settles it once, after the rows (`gates.py:1215-1220`, `_owned_changed`
  `gates.py:1246-1250`):
  - **Clean run:** it is taken out, and the driver writes its own logs
    (`_held_rows` `gates.py:781-791` → `_write_gate_logs(clear=True)` `gates.py:1557-1567`) and
    then its record (`_finalize`, `run_gates` `gates.py:267`).
  - **Raised or lost run:** it is noted lost, and `_fail_closed` moves the earlier record, `.md`
    and logs aside **together** (kept, never deleted). The bundle reads BUILT. It never holds an
    earlier record whose logs are gone or changed.
- **Raised run where no row touched the earlier logs:** the record and logs stay exactly as they
  were. On base the stale-log clear ran before the rows (base `gates.py:672-678`), so a raised run
  had already deleted them.
- Docs now match: `docs/05-check.md:606-612` (first bullet) and `:622-628` ("From then on it
  deletes nothing … an earlier run's record with its logs … moved by its name").

Cells (`AnEarlierRecordStandsOnlyWithItsOwnLogs`, `test_evidence_provenance.py:1839`):
`test_earlier_logs_a_row_wrote_into_are_replaced_by_the_drivers_own` (`:1866`),
`test_a_run_that_raises_leaves_an_earlier_record_and_its_logs_as_they_were` (`:1884`),
`test_an_earlier_record_whose_logs_a_row_changed_is_kept_aside_with_them` (`:1891`). The last one
is red on iteration 2. The first two pass on iteration 2 and are red on base (base's early clear).

## Iteration-1 carry-forward: still fixed (their cells are red on base, green here)

- 1 MiB + 1 byte sticky loss: `test_a_rewritten_file_over_the_hold_limit_stops_the_run_at_the_next_row` (`:1571`).
  A content-only entry that changed is lost for the rest of the run (`gates.py:1028-1030`).
- Replaced bundle directory → moved back, no record:
  `test_a_replaced_bundle_directory_is_moved_back_and_keeps_no_record` (`:1593`, SWAP and LOCKED),
  `test_a_bundle_path_linked_to_another_bundle_is_never_written_through` (`:1623`). Code:
  `_home`/`_back_home` (`gates.py:1060-1126`).
- Gate authors are told: `template/pdca.toml.jinja:1068-1071`,
  `template/PCDA/quality-cycle/10-adapting.md:79`, `docs/08-command-reference.md:292-294`,
  `docs/05-check.md:645-646`.
- Docs and code agree on `"."`: `docs/05-check.md:636-640`.
- `pdca gates` traceback: `cli._gates` catches `BundleChanged` → rc 1 (`cli.py:1250-1254`), and so
  does `run`/`flow` (`cli.py:467-471`). Cell `test_pdca_gates_and_pdca_run_exit_1_on_a_run_that_keeps_no_record` (`:1664`).

## How the whole patch meets the brief (for the reviewer at sign-off)

- **Keyword only `run_gates` passes:** `_InputHold(d)` is created at `gates.py:255` and passed as
  `hold_inputs=hold` at `:259`. `_run_checks(hold_inputs=…)` is at `:623`, used at `:659`.
  `run_gates_dry` (`:552`), the working-tree and integration re-gates (`:506`, `:537`) pass none.
  Guard cell: `test_guard_a_dry_regate_puts_nothing_back` (`:1701`).
- **What is held:** `take()` (`gates.py:997-1010`) holds every top-level entry by
  `do_safety._fingerprint`, and each regular file ≤ `do_safety._HOLD_FILE_MAX` (1 MiB) also by its
  bytes and mode. These are #920's helpers; #920's reset-to-UNPLANNED rule is not used.
- **Restore before each row and each confirm attempt:** `_rows_on(before=…)` (`gates.py:682`,
  `:772`) → `_run_one` calls `before()` before the base ladder is read (`gates.py:1451-1452`) and
  before the confirm attempt (`:1525-1526`). Base peers: `$PDCA_BUNDLE` base `:920`, base ladder
  base `:966`, confirm-once base `:985`.
- **Logs and record only from the driver's capture, after both loops:**
  - `with rows_on, _held_rows(...)` (`gates.py:694`) encloses the configured loop (`:702-714`) and
    the host_ci loop (`:726-739`).
  - Logs are written after the sweep, still under the lane lock (`_held_rows` `:781-791`). The
    stale-log clear moved into `_write_gate_logs(clear=True)` (`:1562-1567`), just before the
    write; it was at base `:672-678`.
  - `_finalize` stays last (`:267`).
  - The per-row `log`/`log_error`/`duration_secs` keys keep their order. The byte-parity cell
    `test_a_clean_run_writes_what_the_base_wrote` (`:1441`) pins the clean output to base's.
- **One stderr line and one §6 item per run:** `_sweep` print (`gates.py:1243-1244`) and the §6
  feed above.
- **Fail-closed:**
  - Owner bits are restored before moves (`_make_movable`, `gates.py:912-928`).
  - Nothing is deleted once anything is lost (`_put_back` `:1133`, `_take_out` `:1153-1156`).
  - `BundleChanged` (`gates.py:893-901`) is raised by `before_row` (`:1043-1049`) and by `rows()`
    (`:1204-1205`); a row's own error is re-raised instead (`:1199-1202`).
  - The bundle reads no further than BUILT, as in item 1.
- `run_settled` writes its own logs after its rows with `clear=False` and keeps the earlier
  `bundle_writes` (`gates.py:387`). It holds nothing (residual).

## Alternatives rejected

1. **A durable "gate run failed" marker in `state.py`.** It would also close the all-pinned case
   and the "next Check runs on whatever is left" residual. Rejected on **scope**, not cost: the
   brief forbids any `state.py` change and says to stop and report. That is reported above.
2. **Renaming the whole bundle directory aside on failure.** It is cheap: a 3-line
   `os.rename(d, d.with_name(_KEPT_PREFIX + d.name))`. Rejected on **behaviour**: the bundle path
   would read UNPLANNED (no brief), so `pdca flow`/`status` would offer to re-plan the issue from
   scratch while the human's evidence sits under another name. It also fails in exactly the case
   where per-file moves fail (a parent that cannot be written), so it closes nothing extra.
3. **Holding an earlier `gate-logs/` by bytes so a changed log can be put back.** Rejected: the
   brief fixes the hold set (the run owns `gate-logs/` and writes it from capture), and logs are
   unbounded (each row's combined output), so memory grows with every log. The chosen P3 fix costs
   +5 lines (`_owned_changed`), +6 lines in `_sweep` and a 1-line condition in `restore()`.
4. **Moving the earlier `gate-logs/` aside at the first change** (the reviewer's first suggestion).
   It gives the same end state as the chosen fix in the raised and lost cases. Settling once at the
   sweep avoids a rename per changed run, and it leaves a clean re-run's output identical to base's
   (earlier logs replaced). The line counts are about the same, so I took the one with fewer moves.
5. **OS-level confinement of gate rows** (for example a read-only bind of the bundle). It would also
   close the residuals for background writers and sibling bundles. The brief puts it out of scope
   ("needs gate confinement, not this sweep"; #855). It would cost about 40–60 lines plus a
   `[[doctor.checks]]` row, and has no macOS equivalent.

## Residuals (stated, not closed)

- The brief's three: a driver killed mid-run, a background writer, sibling-bundle writes
  (`docs/05-check.md:648-651`).
- **All-pinned bundle** (record and `patch.diff` both immovable): it reads what the gate made it,
  and the line says "do NOT trust it". It needs a state marker (#919 or a human decision).
  `docs/05-check.md:654-656`.
- **The bundle is unlistable when the hold is taken** (before any row): `take()` raises `OSError`,
  which `pdca gates` reports as a traceback (`cli._gates` catches only `BundleChanged`). Nothing
  has run and nothing was written; base fails on such a bundle as well. I found this while
  self-reviewing (P3) and did not fix it.
- **A transient listing failure is sticky** for the run: the run fails closed even if listing
  works again. This is conservative on purpose.
- **BSD/macOS immutable flags** (`chflags uchg`) are not cleared by `_make_movable`. The rename
  fails, the entry is noted lost, and the run goes down the `_fail_closed` path. This is untestable
  on Linux (`os.lchflags` is absent).
- **A `_finalize` failure after the logs are written** leaves the earlier record beside the new
  logs, the same as base (base wrote logs in-loop).
- **No lasting mark:** the next Check runs on whatever is left (`docs/05-check.md:652-653`), and
  the settled round holds nothing (`:656-657`). Both are deferred findings.

## Evidence

### C4 — the project's runner, red→green

Command: `engine/scripts/run-verify.sh`, run from the instance root with
`PDCA_BUNDLE=$PDCA_DO_OUTPUT`, `PDCA_WORKTREE=…/pdca-harness.pdca-wt-l0`, under `timeout 1800`.
Result: **`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, rc 0.**

- **Green leg:** `test_evidence_provenance` 74 OK; `test_flow_slice` 108 OK; `test_host_ci` 22 OK;
  `test_verify_base` 27 OK.
- **Red leg** (production hunks reverted with `git apply -R --exclude=tests/*
  --exclude=template/tests/*`, tests kept): `test_evidence_provenance` **FAILED (failures=27)**.
  - The module loaded: there is no `_FailedTest`, it uses only base API, and new names are reached
    through `getattr` (`:42`).
  - The 27 failures are 23 distinct cells (subTests count separately). That is **every cell this
    patch adds** (26) except the 3 regression guards that pass both ways by design (comment at
    `:970`): `test_guard_the_logs_are_written_while_the_lane_lock_is_held` (`:1421`),
    `test_a_clean_run_writes_what_the_base_wrote` (`:1441`, byte parity with base) and
    `test_guard_a_dry_regate_puts_nothing_back` (`:1701`).
  - All 8 cells new in this iteration are red.
  - The other three modules carry only fixture edits and pass both legs.
- **Worktree after C4:** the `git diff HEAD` sha256 is identical before and after
  (`7cc83a19…dcec`) and equal to `patch.diff`.

### The new cells against the iteration-2 code

Scratch tree: base `template/` + the iteration-2 patch + this test file. 6 cells (7 assertion
points) fail there, all five `TheGateRunFailsClosedWhenItsOwnCleanUpFails` cells and
`test_an_earlier_record_whose_logs_a_row_changed_is_kept_aside_with_them`:
- COMPLETE/CHECKED where PLANNED/BUILT is expected;
- the results directory left at mode 0;
- no "could not be moved aside either" clause.

So they bind the carry-forward findings themselves, not just base behaviour.

### T3 — the project's runner, `engine/scripts/run-suite.sh`, `timeout 3300`

- **Root suite: 56 tests, errors=3.** `test_render_and_run`, `test_render_cli_name` and
  `test_update_compat.setUpClass` hit `PermissionError [Errno 13]` copying the sandbox's placeholder
  files (`.mcp.json`, `.claude/*`) out of the worktree. This is environmental.
  - Re-run in a placeholder-free `git clone --no-local` of base + `patch.diff`:
    `test_render_cli_name` OK, `test_update_compat` 5/5 OK.
  - `test_render_and_run` renders the template and runs the rendered instance's suite with
    `env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"}` (no `TMPDIR`). That nested suite (4133
    tests) failed 3 tests:
    - the two below;
    - `test_flow_slice.CliSurface.test_no_pdca_toml_is_clean_error_not_traceback` (rc 0 ≠ 2). With
      no `TMPDIR` and `/tmp` not writable in this sandbox, `tempfile.mkdtemp()` falls back to the
      cwd, which is the rendered instance holding `pdca.toml`. The test's "no pdca.toml above"
      premise does not hold there, and the test does not touch code this patch changes.
    - On an unpatched base clone (`9fdec42`), `test_render_and_run` fails the **same 3** nested
      tests (nested suite 4107 tests on base vs 4133 here, the difference being the 26 added
      cells; `FAILED (failures=2, errors=1, skipped=31)` in both). So it is environmental, not
      this patch.
- **Driver suite: 4133 tests, failures=1, errors=1, skipped=19.** Both fail identically on an
  unpatched base clone (`9fdec42`, run just now), so they are environmental:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    creating an AF_UNIX socket gives `PermissionError [Errno 1]` under the sandbox.
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the host's installed
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` is not trusted by the leaf rule (host install
    state).

  A human should re-run T3 outside the sandbox.

### Other runs

- **Targeted:** 38 modules that import or mock `gates` (`test_gate_logs`, `test_check_resume`,
  `test_cycle_evidence`, `test_gate_confirm`, `test_settled_rounds`, `test_host_ci`,
  `test_flow_slice`, `test_verify_base`, `test_revalidate`, `test_regate`, `test_integrate`, …):
  **1273 OK (skipped 14)**. `test_gate_logs`, `test_check_resume` and `test_cycle_evidence` are
  unmodified, as the brief requires.
- **Docs**, with the instance venv:
  - `lint_docs.py` OK;
  - `render_site.py --check`: 79 pages, link audit OK;
  - `.github/docs-check/docs_links.py`: 741 links, 0 broken;
  - `adr_index.py`: 16 ADRs, 0 problems;
  - docs-check unittests: 6 OK;
  - `test_docs_permission_mode.py`: 6 OK.
- **Commit-ready:** the target's pre-commit (`.pre-commit-config.yaml`) is the machine-local-file
  guard plus gitleaks (diff and staged blobs). There is no formatter or linter, in pre-commit or
  in `.github/workflows`.
  - No changed path matches the machine-local pattern.
  - gitleaks 8.21.2 (local; the hook pins v8.30.1) over the full diff and each changed file: no
    leaks.
  - `git diff --check`: clean.

## The three forced questions

**(a) Genuine red? Yes.**
- The C4 red leg reverted exactly the production hunks, and `test_evidence_provenance` failed 27
  assertions across 23 cells, on assertions, with the module loaded.
- Every added cell except the 3 declared guards is red.
- In addition, 6 of this iteration's 8 cells are red against the iteration-2 code. The other 2
  are red on base because of base's early stale-log clear.

**(b) Production path? Yes.**
- The cells call `gates.run_gates`, and `cli.main(["gates", id])` / `cli.main(["run", id])` in
  `:1664`. They use real `sh -c` gate rows through `_run_one` → `_attempt` → `subprocess` with the
  real `$PDCA_BUNDLE`, the real `state.state`, `state.later_beat_evidence` and
  `assemble.collect_needs_human`.
- Stubs are used only where Linux, run as the owner, cannot produce the fault, and each is
  injected at the syscall the production code makes:
  - `gates.os.rename` raises `EPERM` for named paths: an entry that cannot be moved. On Linux, the
    owner's rename in a writable directory cannot be refused without root or `chattr`.
  - `gates.os.listdir` raises for the bundle while lookups by name still work. This "unlistable
    but searchable" state is not reachable for the owner with mode bits alone.
  - `_run_one` is wrapped to raise in the "row raises" cells.
  - `_attempt` is stubbed in the byte-parity cell, as the brief prescribes.
  - `worktree.for_gate` is a plain directory in two cells (there is no git target offline).

**(c) Fixture includes the fault? Yes.**
- The forged `check-gates.json`, the accepted `SUMMARY.md` (`PLANT`, `:1714`), the rewritten
  `patch.diff`/`brief.md`, the swapped bundle directory (a real `mv`) and the `chmod 0` of the
  results directory are all done by the real gate command during the run.
- The earlier `gate-logs/` is a real earlier `run_gates` record that a row then writes into.
- The pinned and unlistable faults hit the bundle under test itself: nothing is curated out, and
  every assertion reads that bundle's real state afterwards.

## NEEDS-HUMAN (no undeclared external dependency was hit, so there is no external-dependency marker)

- **#919 is absent on the base** (STOP-AND-REPORT above): choose between quarantine and
  take-out/keep, between `EVIDENCE_HOLD` and the PLANNED fallback, and whether to keep the
  `bundle_writes` key.
- **Vendored spec edit:** `template/PCDA/quality-cycle/10-adapting.md:79` gains the gate-author
  rule. Decide whether it ships here or goes upstream first (`docs/INTEGRATION.md` §4).
- **T3 outside the sandbox:** the 5 failing tests above are sandbox or host artefacts, not this
  patch.

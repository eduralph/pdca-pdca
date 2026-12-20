# Build notes — issue #909: a gate run records only what the driver captured

Target: `eduralph/pdca-harness` @ `main`, base `9fdec42` (the worktree HEAD).
`patch.diff` is `git diff --binary` of the worktree. It applies cleanly to a `git archive`
export of `9fdec42` (`git apply --check` exit 0). Citations `gates.py:N` / `cli.py:N` are
line numbers in the patched files (`template/src/pdca_harness/…`). "base `X:N`" is a line in
`9fdec42` itself. `do_safety.py`, `leaves.py`, `state.py`, `driver.py` and `flow.py` are not
changed, so their numbers are the same on both.

## 1. What changed

### `template/src/pdca_harness/gates.py`

- **Imports.** `gates.py:82` `hashlib`, `:88` `stat`, `:91` `Callable, Iterable`,
  `:94` `NamedTuple`, `:96` adds `do_safety, rubric` to the package import.
- **`run_gates`** (`gates.py:218-274`).
  - Docstring paragraph for #909: `:238-244`.
  - `_refuse_leftovers(d)` at `:246` runs first. It comes before the stale-snapshot unlink
    (`:247-249`) and the settle-marker write (`:252-254`), so a refused launch writes and
    removes nothing.
  - `_Watch(d)` is created (`:256`) and passed to `_run_checks`.
  - `except _Touched` → `watch.refused(...)` → raise `GateRunRefused` (`:262-263`).
  - `except BaseException` → `watch.abort(exc)`, then re-raise the original (`:264-266`).
- **`run_settled`** (`gates.py:304-414`).
  - Docstring rewritten for #909 (`:313-328`).
  - `_Watch(d, settled=True)` and a `logs` list (`:344-345`).
  - Rows run through `_rows_on(..., logs=logs, observe=watch.observe)` (`:355-358`).
  - The watch is armed only once the tree is built and `broken is None` (`:371-372`), and
    closed after the loop (`:385`).
  - Touched + whole → print the line, splice nothing, `return rec`, so the rows stay
    `pending`. Touched + not whole → raise, so `driver.settle` (`driver.py:248`) neither
    assembles SUMMARY nor unlinks `check-settle.inprogress` (`:386-392`).
  - `BaseException` → abort and re-raise (`:393-395`).
  - The old post-check message is reworded (`:396-400`).
  - Logs are written only after that, before the splice (`:401`).
- **`_run_checks`** (`gates.py:645-791`).
  - New `watch` parameter (`:649`, comment `:654-658`).
  - Logs are collected, not written, during the rows (`:701`).
  - `watch.arm()` replaces base `gates.py:672-678`, the pre-row `rmtree(log_dir)`, at
    `:724-725`. That point is after `_snapshot_patch`, the tree build and `verify_pin`, and
    right before the first row's command.
  - `watch.close()` runs after the `host_ci` loop (`:764-765`).
  - Deferring branch: base `gates.py:720-723` printed "attests no one patch" and recorded
    `patch_sha256: null`. Now a write that no row's command made raises `_refusal(...)`
    (`:766-778`); a row's write never reaches here, because the watch raised first.
  - `rmtree(log_dir)` + `_write_logs` now run after both loops (`:781-789`). The #370
    comment moved with them.
- **`_rows_on`** (`gates.py:795-819`) passes `logs=` and `observe=` to `_run_one`.
- **`_run_one`** (`gates.py:1563-1692`).
  - `log_dir` is replaced by `logs` + `observe` (`:1566-1568`, comment `:1572-1575`).
  - `observe(row id)` runs after the first attempt (`:1650-1651`) and after a confirm-once
    attempt (`:1663-1664`).
  - The in-loop `_write_gate_log` (base `gates.py:1008-1028`) becomes `logs.append(...)`
    (`:1679-1691`), keeping the #370 rationale comment.
  - `publish.py:1571` calls `_run_one` without `log_dir`/`logs` and is unaffected.
- **New #909 section** (`gates.py:890-1482`).
  - `GateRunRefused` (`:920-931`) is shaped like `DoRefused` (`do_safety.py:98-112`). Its
    message is path-free and the line is kept as `.output`.
  - `_refusal` (`:934-939`) prints `gates: <issue> — gate run refused: …`.
  - `_LEFTOVERS_KEPT` + `_refuse_leftovers` (`:950-984`): the launch refusal.
  - `_gate_inputs` (`:987-998`).
  - Survey primitives `_node` / `_root_node` / `_survey` / `_under` (`:1013-1078`).
  - `_read_whole` (`:1081-1096`): an uncapped read, `O_NOFOLLOW|O_NONBLOCK`.
  - `_open_tree` / `_parents_ready` (`:1099-1135`).
  - `_Touched` / `_Cleaned` (`:1138-1169`).
  - `_Watch` (`:1172-1466`): `arm` `:1191`, `observe` `:1253`, `close` `:1258`,
    `refused` `:1265`, `abort` `:1275`, `_clean` `:1292`, `_undo` `:1318`, `_line` `:1377`.
  - `_write_logs` (`:1469-1482`) sets `duration_secs`, then `log` / `log_error`, in base order.

### `template/src/pdca_harness/cli.py`

- `main`: `except gates.GateRunRefused: return 1` beside `WorktreeError` (`cli.py:473-477`).
  This covers `pdca run` and the `_settle_backstop` → `driver.settle` → `run_settled` path
  (`cli.py:596-604`).
- `_gates`:
  - The bundle path takes the drive claim without waiting, copying `_settle_backstop`
    (`cli.py:596-603`, base `cli.py:591-598`): `with drive_claim.run(cfg) as claims: why = claims.take(d)` and
    `why.held` / `why.remedy`. It catches `GateRunRefused` → 1 (`cli.py:1260-1272`).
  - Docstring `cli.py:1241-1246`.
- `_signoff`: `driver.run_issue` is wrapped. `GateRunRefused` → 1 (`cli.py:1643-1649`),
  for `pdca signoff --iterate-do`.
- `flow` is unchanged. `flow._isolate` (`flow.py:55`, skip line `:77-78`) prints the exception message,
  which is path-free.

### `docs/05-check.md`

- New "Only the driver's capture is evidence" subsection before "Settled rows". It covers
  the rule, the watch, the one line, the exits, the launch refusal and its exemptions, the
  claim, and the 7 residuals.
- The #1040 paragraph is rewritten: a Pass A write now refuses; it no longer records
  "attests no one patch". It also says what Pass B does when touched or not put back.
- Checked with `lint_docs.py` (OK), `.github/docs-check/docs_links.py` (0 broken),
  `adr_index.py` (0 problems) and `render_site.py --check` (link audit OK).

## 2. Design, and why

- **Stop at the first difference, not "finish then judge".** The brief requires
  `observe` after every command and every confirm attempt. Stopping at once is the only way
  "no further row runs" can hold, and later rows never read a forged input.
- **Identity before hashes.** `_node` (`gates.py:1026-1045`) compares
  `(type, mode, dev, ino, size, mtime_ns, ctime_ns)` per path, using lstat only, so a row
  that only reads changes nothing. A same-bytes put-back moves ctime, which no unprivileged
  writer can set back. This mirrors `_identity` (`gates.py:868`, base `:801`). Directory
  times are left out (an unowned scratch file in an owned directory would move them); a
  change inside shows as a path of its own. A hard link or a chmod shows through
  `mode` / `ino`.
- **Two holds.** The brief's "Where" (§Citations) allows exactly this.
  - Inputs are held whole and uncapped by their own path (`arm`, `gates.py:1217-1224`):
    `patch.diff`, `brief.md`, `build-notes.md`, every brief test path (nested too, under an
    owned or unowned top-level entry), `rubric-snapshot.md` and `check-settle.patch`.
  - Every other owned entry uses `do_safety._take_hold(d, before, [], who="gate run")`
    (`gates.py:1233`): capped, whole-or-nothing, fingerprint-only past the cap, as Do and
    the sizer use it.
  - An input whose identity moved is always rewritten (`gates.py:1356-1372`), even if its
    bytes already match: a hard link to the same bytes is not the file Do left.
- **Survey scope.** Only owned top-level names (`state.evidence_owners`) plus the inputs
  are surveyed. A new unowned name such as `bases.txt`, `lane.txt`, `hostci-cwd` or
  `template/other.txt` is invisible to the survey, so it counts as a clean run (criterion
  (a)). A brief test path is an input wherever it lies, so writing it is a touched run.
- **Clean-up order mirrors `leaves._after_sizer`** (`leaves.py:2880+`).
  - If the bundle root moved or was swapped (`_root_node` compares lstat and stat dev/ino),
    nothing is cleaned through it (`gates.py:1299-1300`).
  - If the bundle was shut, it is opened to its owner via `leaves._opened_to_owner`
    (`leaves.py:2830`) and its mode is set back (`gates.py:1307-1316`).
  - Plants are taken out by `do_safety._scrub_planted` (`do_safety.py:336`), which refuses
    link parents. `_open_tree` first gives u+rwx on real directories inside a plant, so a
    read-only planted tree can be removed.
  - Changed held entries go back through `_Hold.settle`; inputs go back through
    `_put_back_file` and are verified with `_content`.
  - ONE line (`_line`, `gates.py:1377-1466`). Every name goes through `json.dumps`. The
    state is read, not assumed. The re-run advice is the true next step.
- **The launch refusal** (`gates.py:960-984`) runs only when there is no
  `check-gates.json` (`os.path.exists`, as `state.state` reads it).
  - The refused set is `state.later_beat_evidence(d)` (`state.py:329`; this already drops
    `SURVIVES_ITERATE`) minus `_LEFTOVERS_KEPT`.
  - `_LEFTOVERS_KEPT` = `check-settle.patch`, `check-settle.inprogress`,
    `dependency-adjudication.json` (written at `driver.py:85-87` before the gates),
    `gate-logs/` and `check-gates.md`, exactly as the brief's (e) exemptions list.
- **The drive claim in `pdca gates`.** The watch treats every owned-entry change during the
  rows as a row's. Without the claim, a concurrent `flow` on the same bundle would have its
  writes taken out or put back. A held claim prints one line and runs nothing
  (`cli.py:1262-1268`).

## 3. Criterion → code → test cell (`template/tests/test_gate_provenance.py`)

| Criterion | Code | Cells (line) |
|---|---|---|
| (a) clean run unchanged; logs after both loops; key order | `gates.py:701,781-789,1469-1482,1679-1691` | `CleanRun` `:205`, `:238` (unowned writes), `:253` (nested test path put back) |
| (b) forged set refused; plants gone; inputs byte- and mode-identical; BUILT; one line naming each entry, says "gate run", never "Do refused"; message names none | `gates.py:262-263,1265-1273,1318-1466` | `TouchedRun` `:273`, `:295` (15 plant names), `:312` (nested test path created), `:326` (7 edits incl. chmod and a >1 MiB patch) |
| (c) same bytes put back counts: patch.diff, brief.md, stack-base via `publish.applied_stack_base` | `_node` identity `gates.py:1026-1045` | `SameBytesPutBack` `:357`, `:374`, `:383`, `:392` |
| (d) every entry point; settled round; chmod 555; moved bundle; interrupt | `cli.py:473-477,1260-1272,1643-1649`; `gates.py:386-395,1292-1316` | `EveryEntryPoint` `:415`…`:626` (15 cells) |
| (e) launch refusal: nothing written or removed; exempt set does not refuse | `gates.py:950-984` | `LaunchRefusal` `:645` (5 leftovers), `:660` (exempt) |

The test imports only modules on main and reaches new symbols via `getattr`
(`GateRunRefused`). On base, the failures are assertion failures, not import errors (see §7).

## 4. Alternatives ruled out (with cost)

- **Finish all rows, then compare once.** It would save 11 lines: the `observe` plumbing
  through `_rows_on` and `_run_one` (`gates.py:797,814,1568,1650-1651,1663-1664`, 7 lines)
  plus `_Watch.observe` (`:1253-1256`, 4 lines). It violates the brief: rows after a forging
  row would run on forged inputs (cell `:357` asserts the reading row never ran), and a
  short-lived plant (made, then removed before the end) would be missed. The confirm-once
  cell `:545` is exactly that case.
- **A gate-only re-implementation of the capped hold** instead of `_take_hold`. It would
  copy the 50-line body of `do_safety._take_hold` (`do_safety.py:658-707`: fixed order,
  per-file and total caps, whole-or-nothing directories). Gain: no `leaves: … Do refused`
  line is possible even in the race below. Cost: 50 duplicated lines whose cap policy would
  drift from Do's and the sizer's. The brief says the gate run "may call
  `_take_hold(d, before, [], who="gate run")`", so I kept the call and closed every
  non-race path to its refusal with my own pre-read (`gates.py:1215-1230`).
- **Changing `do_safety._refuse` / `_refuse_unreadable` to take a wording or a "quiet"
  flag.** About 6 lines in `do_safety.py:108-112,645-655`. Ruled out: the brief puts
  do_safety behaviour out of scope ("`do_safety._take_hold`, `_do_owned_names` and the
  builder's and sizer's behaviour are NOT changed").
- **`contextlib.redirect_stderr` around `_take_hold`** to swallow a race-time "Do refused"
  line. Rejected: it swaps process-global `sys.stderr`, and Check leaves and wave lanes run
  in threads (#1043), so another bundle's line could be silently lost. That is worse than a
  second line.
- **Keeping "attests no one patch" for a Pass A write** (the old cell in
  `test_settled_rounds.py`). Rejected: the brief's Supersedes removes it. A row's write is
  now a touched run: refused, put back, BUILT.

## 5. Known limits, beyond the seven residuals in docs 05

1. **Race-only double line.** `_take_hold` (`gates.py:1233`) can raise `DoRefused` only if
   an entry becomes unreadable between my pre-read (`:1215-1230`) and its own read. No row
   has run yet at that point, and the drive claim is held. If it happens, `do_safety._refuse`
   (`do_safety.py:108-112`) has already printed `leaves: … — Do refused: cannot read … neither
   the gate run nor the builder was started` when it built the error. I catch it and raise
   the gate run's own refusal ("the bundle changed while the driver read it…",
   `gates.py:1235-1240`), so the exception is reworded, not passed through. But stderr then
   carries two lines. Criterion (b)'s forged-set scenario never reaches this path, and its
   cell asserts exactly one line and no "Do refused".
2. **`_delete_aside` failure.** If an `rmtree` of a scrubbed plant fails part-way,
   `do_safety._delete_aside` prints its own `leaves:` line about the leftover
   `.pdca-removing-…` name (unowned, so it does not affect state).
3. **Coarse timestamps.** On a filesystem with coarse timestamps (FAT, some network
   mounts), a same-size rewrite within one tick in place (same inode) may be invisible to
   identity. ext4 / xfs / btrfs / tmpfs have ns ctime.
4. **Link-swap race.** `_open_tree`'s chmod walk follows no link, but a link swapped in
   between its lstat and chmod is a TOCTOU window. It falls under residual 2 (a background
   process a row leaves running).
5. **The settle marker survives a refusal.** A `pdca gates` re-run over AWAITING_SIGNOFF
   with a pin writes `check-settle.inprogress` before the rows (`gates.py:252-254`, as
   before). A refused re-run leaves it. That is fail-closed: `driver.settle` re-assembles
   SUMMARY from the unchanged record. Cell `:425` asserts record, SUMMARY and marker are all
   kept.

## 6. Existing tests changed, and why

All but one are **fixture-order corrections**. They wrote `check-review.md` /
`check-advisory-*.md` / `signoff-decision` into a BUILT bundle **before**
`gates.run_gates`, a shortcut the new launch refusal (criterion (e)) now refuses. In
production the Check beat runs the gates first and the review leaves after
(`driver.py:108-119`). `gates.py` reads none of those files, and the Do hold refuses them
at PLANNED for command builders (`leaves.py:3258-3261,3347-3360`;
`state.later_beat_evidence` docstring `state.py:330-336`: "never present at a legitimate
PLANNED"). Each fix moves the write to just after `run_gates`. Every test's assertion is
unchanged, and each still passes on base source (§7).

- `test_autoiterate.py`
  - `_Base._bundle` (`:133-150`): review and advisory written after `run_gates`.
  - `_rebuild` (`:2341-2349`): the same, plus an optional `advisory=`.
  - `test_a_tick_quoted_into_section5_clears_no_plan_finding` (`:2442`, changed line `:2451`): passes its advisory
    through `_rebuild(advisory=…)` instead of writing it before.
  - These fixed about 100 errors.
- `test_leaf_status.py` `_bundle` (`:114-120`); `test_size_signal.py` `_checked_bundle`
  (`:328-334`); `test_external_dependency_section6.py` both `_bundle`s (`:54-60`,
  `:132-137`); `test_needs_human_multiline.py` `_bundle` (`:64-71`);
  `test_whole_field.py` `_summary` (`:126-130`); `test_signoff_verbatim.py` `setUp`
  (`:189-197`); `test_dependency_guard.py` (`:269-274`);
  `test_evidence_provenance.py::AnIteratedBundleRebuilds.test_an_auto_iterate_round_rebuilds`
  (`:922-934`): the review write is moved after `run_gates`.
- `test_split_hint_live_run.py::_discontinued` (`:348-367`) planted `signoff-decision` at
  PLANNED (only the stub builder skips the Do hold). It now drives to AWAITING_SIGNOFF with
  `driver.run_issue`, writes the decision there (where sign-off writes it), then runs the
  same `_drive_wave` → DISCONTINUED.
- `test_check_leaf_concurrency.py::Cancellation.test_a_round_cancelled_before_its_advisory_ran_files_no_selection_record`
  (`:866-904`) planted an "earlier round's" `check-advisory-decorrelation.md` in a BUILT
  bundle. It now plants it right after the real gate run, via a wrapper around
  `gates.run_gates`, so it is in the bundle as the leaves start: the moment the test is
  about. A `planted` flag asserts the plant happened (`:904`). Before this change the test
  failed for a subtle reason: `GateRunRefused` is a `RuntimeError`, so the test's
  `assertRaises(RuntimeError)` swallowed it and no leaf ever ran.
- `test_settled_rounds.py::test_d_prime_bytes_that_change_while_the_rows_run_are_attested_by_none`
  (`:513-551`) is the one **semantic** change, because the brief supersedes the outcome it
  pinned.
  - Pass A rows 0 (SRDA, SRDAB) now expect: BUILT, no record, patch.diff equal to the
    snapshot bytes, one `gate run refused` line naming `"patch.diff"`. A plain `pdca run`
    afterwards runs every row and leaves no blockers.
  - Row 1 (SRDB, Pass B) keeps its old assertions.
  - `signoff_saw` is filtered per bundle, because subtests share it.
  - On base this cell fails (2 subtests), as it must.

The brief names `test_gate_logs.py`, `test_check_resume.py`, `test_cycle_evidence.py`,
`test_verify_base.py`, `test_host_ci.py` and `test_flow_slice.py` as passing unmodified.
They are unmodified and pass.

## 7. Verification

- **Runner.** The project's own runner, wrapped in `timeout`:
  `cd template && PYTHONPATH=src python3 -m unittest discover -s tests`.
- **Green.**
  - `tests.test_gate_provenance`: 28 tests OK.
  - The related suites (`test_gate_provenance`, `test_settled_rounds`, `test_gate_logs`,
    `test_check_resume`, `test_cycle_evidence`, `test_verify_base`, `test_host_ci`,
    `test_flow_slice`, `test_gate_confirm`, `test_overflow`, `test_sizer_provenance`):
    316 OK.
  - The affected existing modules plus `test_split_hint_live_run` and
    `test_check_leaf_concurrency`: all OK.
- **Full suite.** 4135 tests: failures=1, errors=1, skipped=19. Both are in the
  base-source baseline run and environmental: `test_leaf_workspace_admission` (publisher
  `gh` OS keyring) and `test_leaf_sandbox_install.DoctorNestedUserns` (nested user
  namespaces unavailable in this sandbox). Before the fixture fixes the suite had 140
  errors, all the launch refusal on the fixture shortcuts in §6.
- **Red leg**, as the instance C4 verifier does it: the source + docs diff reverse-applied,
  tests kept.
  - `tests.test_gate_provenance`: 49 FAIL, 0 ERROR, across 25 of 28 tests. Every
    failure is an assertion: base `run_gates` returns `{'overall': 'pass', …}` instead of
    raising, exits 0, or leaves the plant / logs.
  - The 3 tests green on base are the deliberate "unchanged" guards:
    `test_a_a_write_under_an_unowned_name_is_a_clean_run`,
    `test_e_what_the_driver_writes_before_the_rows_does_not_refuse` and
    `test_d_run_gates_dry_is_unchanged`.
  - The changed existing tests on base: 458 run, only the 2 subtests of the rewritten
    `test_settled_rounds` cell fail. So the fixture reorders are behaviour-neutral.
  - The fix was re-applied with `git apply`; the source + docs diff is byte-identical
    (`cmp`).
- **Commit-ready.**
  - The repo has no Python formatter hook. `.pre-commit-config.yaml` has only
    `forbid-machine-local-files` + gitleaks.
  - `gitleaks stdin --ignore-gitleaks-allow` over all 16 changed files is clean, and no
    machine-local path is in the patch.
  - Sandbox placeholders (`.claude/*`, `.mcp.json`) are untracked and not in the patch.
  - Added lines are kept ≤ 100 columns.
- **Not run locally: the render-check job's `tests.test_render_and_run`.** `python3`
  cannot import copier here (it is a pipx app), and the job copies the whole working tree,
  sandbox placeholders included. Its inner step is the same template suite run above, and
  the patch touches no `.jinja` / `copier.yml`.

## 8. Refuting my own test

- **(a) Genuine red? Yes.** With the fix reverted (source + docs diff reverse-applied,
  tests kept), `tests.test_gate_provenance` gives 49 assertion failures and 0 errors in 25
  of 28 tests. The 3 that stay green are "unchanged behaviour" guards, which by design
  pass on base. Every criterion cell (a)–(e) is red.
- **(b) Production path? Yes.**
  - The cells call the real `gates.run_gates` / `gates.run_settled`.
  - They also call `cli.main([...])` for `pdca gates` / `run` / `signoff --iterate-do`
    (with `Config.load` patched to the fixture config only), `driver.run_issue`,
    `driver.settle` via `pdca run`, and the real `flow._isolate`.
  - Rows are real `[[gates.checks]]` shell commands run by the real `_attempt` subprocess
    path, with `$PDCA_BUNDLE` and `$PDCA_VERIFY_BASE` exported by production code.
  - The one patch is in the interrupt cell (`:605`). It wraps `gates._attempt` so the real
    attempt runs first (the forging row really writes the bundle), then a `BaseException`
    (`_Stop`) is raised, as a Ctrl-C landing right after the command would. The clean-up
    under test is the production path.
- **(c) Fixture includes the fault? Yes.**
  - The forging rows really write the bundle (cell `:273`): plant `SUMMARY.md` with §9
    accepted, `check-gates.json`, `gate-logs/never-configured.log` and `check-review.md`,
    rewrite patch.diff and brief.md, then `exit 0`.
  - A real `chmod 555 "$PDCA_BUNDLE"`.
  - A real symlink swap of the bundle and of `template/tests`.
  - A real same-bytes `cp` back.
  - The stack-base marker is read for the verifier export by production
    (`gates._base_ladder` → `publish.applied_stack_base`), and the C4 row reads
    `$PDCA_VERIFY_BASE` = `origin/pdca/integration-w1` (cell `:392`).
  - Nothing is curated out: the bundle under test is the one the rows ran in.

## 9. External dependencies

None hit beyond what the brief lists ("none"). No NEEDS-HUMAN marker.

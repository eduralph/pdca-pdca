# Build notes — issue #909 / gate-run-writes-only-driver-captured-evidence (iteration 6)

Target: `eduralph/pdca-harness @ main`, worktree HEAD `9fdec42` (detached). Every `path:line`
below is on the target branch with this patch applied, unless it says "main" (before the
patch) or "v5" (the previous attempt's patched file, `iteration-v5/patch.diff`). Paths under
`iteration-v5/` and `brief.md` are in the bundle.

Patch files: `docs/05-check.md`, `template/src/pdca_harness/{gates,cli,driver}.py`,
`template/tests/test_settled_rounds.py`, and the new `template/tests/test_gate_provenance.py`.
`patch.diff` applies cleanly to a pristine `git archive 9fdec42` export outside any git repo,
and reproduces all six files byte for byte (checked with `cmp`).

## Starting point

The carry-forward rejected v5 for four implementation-level findings, not for its design. So
this attempt starts from v5's patch (it applies cleanly to `9fdec42`) and fixes each finding
at its cause. The design is unchanged:
- logs kept in memory and written after both row loops;
- listing and hold taken right before the first row;
- the end-state audit;
- clean-up, one line, and `GateRefused`.

The carry-forward also defers six findings that need human judgment to
`deferred-findings.json`, which holds every round's deferrals. They are not build work, so this
attempt leaves them alone.

## The carry-forward, point by point

### 1. C5 — the directory walk left the bundle through a link (v5 `gates.py:1119`)

**Cause.** v5's `_open_dirs` called `_owner_dir` on every ancestor of a nested path and
ignored a `False` result. Take a row that swaps `template/` for a link to a tree outside the
bundle:
- `_owner_dir(d/template)` rejected the link (it uses `lstat`, `gates.py:1131-1142`);
- the loop went on to `_owner_dir(d/template/tests)`;
- the OS resolved that path through the link, so the walk `chmod`ed a real directory outside
  the bundle to `u+rwx`.

**Fix** (`gates.py:1145-1161`). The walk goes top-down and returns at the first ancestor that
is not a real directory (`gates.py:1153-1155`). So every path it then opens has only real
in-bundle directories above it. The walk below the entry already went node by node through
`_owner_dir`, so it only entered real directories. `_parents_made` (`gates.py:1164-1176`)
already stopped at the first non-directory, so no put-back writes through the link.

**Cell.** `test_b_a_link_above_the_test_file_opens_and_writes_nothing_outside_the_bundle`
(`test_gate_provenance.py:325`). A row runs `rm -r template && ln -s <outside> template`,
where `<outside>/tests` has mode 0o555. The cell asserts four things:
- the run is refused, naming the test path as not put back;
- `<outside>/tests` is still 0o555;
- nothing was added there;
- the forged file there is untouched.

Against v5's production code the cell fails with `493 != 365` (0o755 vs 0o555). On main it
fails because the run is not refused.

### 2. T5 — a pinned, read-only bundle raised `PermissionError` in `pdca gates` (v5 `gates.py:254`)

**Cause.** `run_gates` writes `check-settle.inprogress` before any row (main `gates.py:239-241`).
The preflight that refuses an unwritable bundle came later, in `_launch`. So `pdca gates` over
a read-only bundle at AWAITING_SIGNOFF raised from the marker write, and `cli._gates` printed a
traceback.

**Fix.** Two parts:
- The preflight moved into `_open_to_rows` (`gates.py:983-999`). It lists the bundle and checks
  that the driver can write it, with the same two refusal lines `_launch` used. `run_gates`
  calls it before its first write into the bundle (`gates.py:251-253`), and `_launch` calls it
  too (`gates.py:1012`).
- The marker write itself is guarded (`gates.py:259-268`). A failure the preflight cannot
  foresee (a directory squatting at the marker's name, `ENOSPC`) becomes the same kind of
  one-line `GateRefused`, with "no gate row was run". It fails closed: without the marker,
  accept would read a SUMMARY these rows outdate.

`cli._gates` already catches `GateRefused` and exits 1 (`cli.py:1252-1255`, from v5).

**Cell.** `test_d_pdca_gates_over_a_round_it_cannot_mark_runs_no_row_and_says_so`
(`test_gate_provenance.py:557`). It has two subtests on a pinned round at AWAITING_SIGNOFF:
the bundle `chmod 555`, and a directory at the marker's name. Each asserts:
- rc 1, and no traceback;
- one line with "no gate row was run";
- no row ran;
- the bundle unchanged, and still AWAITING_SIGNOFF.

On main and on v5 both subtests fail with the reviewer's traceback (`PermissionError` /
`IsADirectoryError`, `rc None`).

### 3. A Ctrl-C during the post-row clean-up left the plant (adversary, v5 `gates.py:1199-1202`)

**Cause.** v5 ran `_after_rows` with nothing between it and a `KeyboardInterrupt`:
- On the normal path the call was unguarded.
- On the interrupt path it sat in `suppress(Exception)`, which a second Ctrl-C passes through.

A Ctrl-C landing in the audit, the scrub or the put-back therefore left the plant in place,
and the bundle read COMPLETE. That breaks the brief's residual rule (`brief.md:22`): "a
Python-level interrupt does NOT count: the clean-up runs and the interrupt is re-raised".

**Fix.** `_Interrupts` (`gates.py:1217-1258`) is entered by `_rows_held` right after `_launch`
(`gates.py:1262-1281`). It is the SIGINT handler in force while the rows and their clean-up
run. It has two modes:
- **While the rows run:** it hands a Ctrl-C to the handler it replaced. By default that is
  `default_int_handler`, so a row is stopped exactly as before.
- **From the interrupt that stops the rows on, or from the rows' end:** it holds every Ctrl-C.
  The first case is set in the handler itself when the old handler raises
  (`gates.py:1249-1251`). The second is `interrupts.holding = True`, set inside the `try`,
  right after `yield` and first thing in the `except` (`gates.py:1275`, `:1277`).

On leaving, it puts the old handler back and re-delivers a held signal with
`signal.raise_signal` (`gates.py:1253-1258`). That raises the `KeyboardInterrupt`
synchronously, after the one line, in place of the `GateRefused` or the original exception.
So the interrupt goes on once the plant is out and the inputs are back.

Where it sets nothing:
- outside the main thread. Python runs a signal handler only there, so no `KeyboardInterrupt`
  lands elsewhere; `signal.signal` raises `ValueError`, which is caught (`gates.py:1239-1240`).
- when the handler in force is not a Python one (`SIG_IGN` / `SIG_DFL`). Then no Python-level
  interrupt exists.

`was` is recorded before the handler is installed (`gates.py:1236`), so a Ctrl-C at that
instant cannot call `None`. Nothing else in the package calls `signal.signal`: a grep of
`template/src/pdca_harness/` finds only `gates.py:1238` and `:1255`. So the swap can clobber
no other handler.

**Cells.** `test_d_a_ctrl_c_once_the_rows_stop_waits_until_the_clean_up_is_done`
(`test_gate_provenance.py:681`). Each Ctrl-C is a **real SIGINT** the test process sends itself
(`signal.raise_signal`), so it goes through the handler in force, as one from a terminal does.
The cell sets `default_int_handler` first and restores the old one, so a runner's own handler
cannot change it. It has three subtests:
- the Ctrl-C lands inside the audit, on the first `_ids` read after the rows. This is the
  adversary's case 1 (`iteration-v5/check-advisory-adversary.md:9`).
- it lands between the scrub and the put-back (`_put_back`).
- a second one lands in the audit after a first one stopped the row. This is the adversary's
  case 2, "double ^C" (`iteration-v5/check-advisory-adversary.md:10`).

Each subtest asserts:
- `KeyboardInterrupt` propagates;
- the Ctrl-C really landed (`armed == []`);
- one line names `SUMMARY.md`;
- the bundle is byte-identical to before (`patch.diff` back, plants out), reads BUILT, and has
  no record;
- the SIGINT handler is restored.

The helpers it lands in are reached by `getattr` and `mock.patch.object(..., create=True)`.
On main they don't exist and are never called, so the red leg fails on an assertion, not on
load. On v5 all three subtests fail: the interrupt escapes before the one line is printed
("expected ONE refusal line, got 0").

**Why a real signal, not a stub that raises.** The adversary suggested a cell that patches
`gates._audit` or `do_safety._scrub_planted` to raise `KeyboardInterrupt`
(`iteration-v5/check-advisory-adversary.md:12`). That models an exception raised by the
driver's own helper, which no Ctrl-C can produce once the handler holds it. A stub that always
raises could never let any clean-up finish anyway. A real SIGINT is what a Ctrl-C is, and it
exercises the production mechanism end to end. `_thread.interrupt_main()` goes through the same
handler (checked on Python 3.14.4), so it is held too. The cell's comment now says this
(`test_gate_provenance.py:688-689`), because the reviewer does not see these notes.

**Flagged for the human:** a reviewer who re-runs the direct-raise probe will still see the
plant left. That probe does not model an interrupt; see "Alternatives ruled out" (ii).

### 4. The clean path of the settled round was untested (code review, v5 `gates.py:382`)

**Cell.** `test_a_a_clean_settled_round_writes_its_rows_logs_after_them`
(`test_gate_provenance.py:446`). A pinned round has two deferred rows. The second lists
`gate-logs/` while it runs. Then `gates.run_settled` runs, and the cell asserts:
- the second row saw only the round's own `T3-ok.log`, and not the first settled row's log;
- each spliced row is `pass`, `settled`, with keys ending `duration_secs, log, settled`;
- each row's `log` is `gate-logs/<id>.log`, and that file holds the row's output;
- `gate-logs/` holds exactly the three logs, so `clear=False` kept the round's;
- `check-gates.json` matches the returned record.

On main the probe assertion fails (`['T2-slow.log', 'T3-ok.log'] != ['T3-ok.log']`): main
writes each settled row's log inside the loop. I checked two mutations of `gates.py:397`
against the cell, and it fails on both with
`['element', 'duration_secs', 'settled'] != ['duration_secs', 'log', 'settled']`:
- deleting the `_write_logs(..., clear=False)` call;
- moving it after the splice copies the rows.

### P3s from the same reviews

- **Done:** the `run_settled` stderr message (v5 `gates.py:377-379`,
  `iteration-v5/check-advisory-code-review.md:21`) no longer says the rows wrote the file. A
  write while the rows run is refused now, whoever wrote it. What still reaches this check is a
  write after the round was read and before the bundle was held (`gates.py:390-395`). The docs'
  settled-rows paragraph says the same (`docs/05-check.md:701-703`).
- **Left, with reasons:** see "Known limitations": the Do-worded line in a `_take_hold` race,
  the shut parent of the nested test path, and the duplicated line assembly.

## The patch as a whole (design carried from iteration 5)

- **Logs after the rows.** `_run_one` sets `duration_secs` and appends
  `(row, label, partial(_write_gate_log, …))` to `logs` (`gates.py:1588-1591`). `_write_logs`
  (`gates.py:1596-1620`) writes them in row order and then sets `log` / `log_error`, so key
  order is unchanged. It is called with `clear=True` after both loops in `_run_checks`
  (`gates.py:762`), and with `clear=False` in `run_settled` (`gates.py:397`). The #370 clear
  moved into it, with its comment (`gates.py:1601-1607`).
- **Hold and audit.** `_launch` (`gates.py:1002`) takes the listing and hold after the
  driver's own pre-row writes:
  - the stale-snapshot unlink and the marker in `run_gates` (`gates.py:256`, `:261-263`);
  - `_snapshot_patch` and the verifier pin in `_run_checks` (`gates.py:672`, `:716`), before
    the hook at `:722`.

  `_look` / `_watched` (`gates.py:1057`, `:1070`) note an owned name planted after any row.
  `_audit` (`gates.py:1090`) compares content, mode and identity (`_ids`, `gates.py:959`).
  `_after_rows` (`gates.py:1284`) takes plants out and puts inputs back, and prints one line
  with every name through `json.dumps`.
- **The hold's four departures from the sizer's**, all in `gates.py`, with `do_safety`
  untouched:
  1. Do's paths are held: `_take_hold(d, rest, [], who="gate run")` (`gates.py:1041`).
  2. Inputs are held uncapped: `_is_input` / `_read_whole` (`gates.py:930`, `:941`).
  3. The nested test path is put back by its path: `_put_back` with `_parents_made`
     (`gates.py:1187`, `:1164`).
  4. The rubric snapshot is put back: `_is_input` counts it as an input
     (`gates.py:930-938`).
- **Hook points.** `_run_checks` enters the hold on its `rows_on` ExitStack
  (`gates.py:722`), so the comparison runs while the lane lock is still held. `run_settled`
  does the same inside `with tree:` (`gates.py:375`). It returns `None` on `GateRefused`
  (`gates.py:388-389`), and `driver.settle`'s existing `is None` branch keeps the marker
  (`driver.py:253-254`).
- **`pdca gates`.** It catches `GateRefused` and exits 1 (`cli.py:1252-1255`). `driver.py`
  changes are comments only (`driver.py:108-110`, `:243-245`).
- **Docs** (`docs/05-check.md:598-665`, `:696-710`). They cover:
  - the rule and the hold;
  - the refusal and `pdca gates` / Pass B;
  - opening a shut bundle, never through a link (`:638-642`);
  - the preflight before the marker (`:642-646`);
  - Ctrl-C (`:653-656`);
  - the residuals (`:651-665`);
  - the #1040 paragraph rewritten per the brief's Supersedes ruling (`:696-710`).
- **`_look` is beyond the brief's text.** It catches a `stack-base` that one row plants, a
  later C4 row reads as its base, and a third row removes. The end states compare equal, but a
  row measured red→green against a forged base. It costs one `listdir` per row; v5 found it
  and it stays.

## Changed existing tests (and why)

Only `template/tests/test_settled_rounds.py::SettledRounds::test_d_prime_bytes_that_change_while_the_rows_run_are_attested_by_none`
(`test_settled_rounds.py:513`) changed, as in v5. The brief's Supersedes ruling replaces the
"attests no one patch" outcome it pinned:
- **Pass A** (SRDA, SRDAB): a row that writes `patch.diff` gets the round refused and the file
  put back. The wave's next pass Checks cleanly and offers the bundle.
- **Pass B** (SRDB): the rows stay pending and the marker stays, and `pdca run` settles it.

With the fix reverted, all three subtests fail. No other existing test was touched. The suites
the brief says must pass unmodified do: `test_gate_logs`, `test_check_resume`,
`test_cycle_evidence`, `test_verify_base`, `test_host_ci` and `test_flow_slice`.

## The test file: `template/tests/test_gate_provenance.py` (24 tests)

It imports only `cli`, `gates`, `state` and `config` from the package. `REFUSED` is reached by
`getattr` (`:49`), and so is every helper the Ctrl-C cell lands in. The cells map to the brief
like this:

| Brief | Cells |
|---|---|
| (a) | `test_a_a_clean_run_writes_its_logs_only_after_the_rows` `:411`, `test_a_a_clean_settled_round_writes_its_rows_logs_after_them` `:446` (new), `test_a_a_host_ci_row_sees_no_log_and_its_own_is_written_with_the_rest` `:502` |
| (b) | repro `:214`, forged set `:226`, each plant `:249`, earlier record `:266`, inputs `:282`, over-cap `:311`, link above the test file `:325` (new) |
| (c) | `patch.diff` `:376`, `brief.md` `:379`, `stack-base` `:382`, `stack-base` planted then removed `:385` |
| (d) | `pdca gates` `:529`, over AWAITING_SIGNOFF `:539`, a round it cannot mark `:557` (new), `run_settled` `:591`, shut bundle `:613`, read-only dir `:634`, snapshot `:646`, interrupt or raising row `:659`, Ctrl-C held through the clean-up `:681` (new), can't-hold `:736` |

## Refutation (forced)

- **(a) Genuine red? Yes.** I saved the production diff and reverted only `template/src/*`
  with `git apply -R`. That is what the C4 verifier's red leg does: it reverts the production
  hunks and keeps the tests. Then I ran the module through the project's runner, under
  `timeout`.
  - Result: **Ran 24, FAILED (failures=55), errors=0** (`$TMPDIR/b909/red_main.log`). Every one
    of the 24 tests fails on its own assertion, and none on load.
  - The new cells fail with: "the gate run was not refused" (link);
    `['T2-slow.log', 'T3-ok.log'] != ['T3-ok.log']` (settled logs); the
    `PermissionError` / `IsADirectoryError` traceback with `rc None` (T5); and "KeyboardInterrupt
    not raised" / `[True] != []` (Ctrl-C).
  - I then put **v5's** production code under the same tests. Exactly the cells for the four
    findings fail (6 failures: link 1, Ctrl-C 3, T5 2). The settled clean cell passes there,
    since v5's clean path worked but was untested; the mutations above bind it.
  - Finally I restored my fix (`cmp` against the backup diff is identical) and got 24 OK.
- **(b) Production path? Yes.**
  - The cells call `gates.run_gates`, `gates.run_settled` and `cli._gates` with real `sh -c`
    rows spawned through `progress.run_with_heartbeat` (`gates.py:1638`).
  - The `host_ci` cell builds a real git checkout and origin. Its `host_ci` row runs in the lane
    tree `worktree.for_gate` rebuilds with the patch applied (`gates.py:789`); the row greps
    the patched file, so it fails on any other tree.
  - The `stack-base` cells get the C4 row's base from the real `publish.applied_stack_base`
    (`gates.py:1468-1470`).
  - The Ctrl-C cell's interrupts are real SIGINTs through the real handler chain. Its
    wrappers call the real `_attempt` / `_ids` / `_put_back` after sending the signal.
- **(c) Fixture includes the fault? Yes.** Each refusal cell's own configured row commits the
  fault:
  - plants, rewrites, `chmod`, `rm -r`, a link swapped in, `chmod 555`/`000` of the bundle;
  - a Ctrl-C landing mid-clean-up;
  - a bundle made read-only, or a directory at the marker's name.

  The bundle is a real BUILT bundle, or a real pinned round from
  `run_gates(defer_settled=True)`. The BUILT bundle has a nested test path, a 0o640
  `patch.diff` and a 0o600 `notes.json` (`test_gate_provenance.py:135-139`), plus the rubric
  snapshot. The clean cells include the near-misses: unowned writes, a stale `gate-logs/`, a
  confirm-once re-run, a `host_ci` row and a clean settled round.

## Suites run (the runner from the instance's `docs/INTEGRATION.md:136`, always under `timeout`)

- **`tests.test_gate_provenance`:** 24 OK, none skipped (uid 1000, so the mode cells bind).
  Re-run after the last comment edit: 24 OK in the worktree; 51 OK together with
  `test_settled_rounds` on a fresh `9fdec42` export with the final `patch.diff` applied.
- **Related suites, 817 tests: OK.** These are the ones that import or mock `gates`:
  `test_settled_rounds`, `test_gate_logs`, `test_check_resume`, `test_cycle_evidence`,
  `test_verify_base`, `test_host_ci`, `test_flow_slice`, `test_gate_confirm`, `test_overflow`,
  `test_sizer_provenance`, `test_revalidate`, `test_driver_slice`, `test_gates_*`,
  `test_gate_deferred`, `test_autoiterate`, `test_evidence_provenance`,
  `test_check_leaf_concurrency`, `test_publish_slice` and `test_progress`.
- **Whole offline driver suite:** Ran 4131, failures=1, errors=1, skipped=19. Both failures
  are environmental and fail on unmodified main in this sandbox too; I re-ran both there:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`
    (an AF_UNIX socket the sandbox denies);
  - `test_leaf_sandbox_install…test_real_installed_copy_nests` (nested bwrap).
- **Root suite**, run from a clean `9fdec42` export with `patch.diff` applied. The worktree
  itself holds the sandbox's unreadable `.mcp.json` / `.claude/*` placeholders, which the
  render tests' `copytree` cannot read. Run with the instance venv's Python (copier 9.17.0
  importable): Ran 56, failures=1 (`test_render_then_slice`), skipped=1.
  - That test runs the whole driver suite inside a freshly rendered project. In there, 4131
    tests ran, with failures=2 and errors=1: the two above, plus
    `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback`.
  - An **unpatched** `9fdec42` export fails identically: 4107 nested tests, the same three.
    So the patch adds no failure there, and its 24 new tests pass inside the rendered project.
  - v5's notes record the `copier` module as not importable in its sandbox
    (`iteration-v5/build-notes.md:208`).
- **Docs:** `lint_docs.py` OK, and `render_site.py --check` wrote 79 pages with the link audit
  OK. This is the T2 gate's own pair (the instance's `pdca.toml:655`). I ran it twice, the
  second time after the last docs edit.

## Commit-readiness

- The repo's commit hooks (`.pre-commit-config.yaml`) are the machine-local-file guard and
  gitleaks. No Python formatter or linter runs in CI or in the hooks: a grep of
  `.github/workflows/` and `.pre-commit-config.yaml` for ruff, black, flake8, pylint, mypy and
  isort finds none.
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow`, as the staged-blobs hook runs
  it, is clean on all six files. The test file was re-checked after its last edit.
- No added line exceeds 100 columns.
- `py_compile` passes, and an AST scan finds no unused imports in `gates.py` or the test.
- Files were named explicitly in the diff. The sandbox placeholders (`.claude/*`,
  `.mcp.json`) are untracked and not in `patch.diff`.
- No commit, push or PR was made.

## Alternatives ruled out (with costs)

- **(i) Hold Ctrl-C only during the clean-up**, swapping the handler at the start of
  `_after_rows`. I rejected this on correctness, not cost; it would be about as big as the
  chosen class (42 lines, `gates.py:1217-1258`).
  - Swapping at the start of `_after_rows` leaves a gap. CPython checks for pending signals on
    entry to a Python function, so a Ctrl-C can be raised as `_after_rows` is entered, before
    the swap.
  - On the normal path that call is unguarded. On the interrupt path it sits in
    `suppress(Exception)`, which a `KeyboardInterrupt` passes through. Either way the plant
    stays.
  - The chosen handler is in force while the rows run, and the interrupt that stops them turns
    holding on inside the handler. On the normal path, holding is set first thing after the
    rows, inside the `try`. A Ctrl-C raised before that point is raised inside the `try`, so it
    is caught and cleaned up after, like the first.
- **(ii) Re-run the clean-up when a `BaseException` escapes it.** With the handler holding,
  no real Ctrl-C can escape it. A retry would only serve a direct `raise` from the driver's own
  helpers, and it is not small:
  - The line would have to accumulate across runs, since run 2 cannot see what run 1 already
    took out.
  - Sketch: planted/changed sets kept on `_GateLaunch`, and `_after_rows` classifying
    removed/stuck and restored/lost from the end state rather than from the helpers' return
    values. That is roughly 30-40 changed lines in `_after_rows`, plus a loop in `_rows_held`.
  - It would be dead code in production, and a stub that always raises defeats it anyway.
- **(iii) `signal.pthread_sigmask` to block SIGINT during the clean-up.** The block is
  per-thread, and only threads started after it inherit it. A thread already running keeps
  SIGINT unblocked. One example is a pipe thread a row left blocked on a pipe that a background
  process still holds: `_release` hands it to a daemon `_close_after` thread
  (`progress.py:639-659`). The kernel hands a process-directed SIGINT to such a thread, and
  CPython still raises `KeyboardInterrupt` in the main thread.
  - Checked on Python 3.14.4 with a thread started **before** the block:
    `os.kill(os.getpid(), SIGINT)` raised `KeyboardInterrupt` in the blocked main thread.
  - With the thread started **after** the block, the same check held the signal. So a test
    that starts its threads late would pass wrongly.
- **T5: only guard the marker write**, without moving the preflight. That gives a different
  one-line refusal than every other unwritable bundle gets, and the finding asked for the same
  line. The chosen version costs a 17-line `_open_to_rows` (`gates.py:983-999`), which
  `_launch` now shares (it lost its 9 lines of its own checks), plus one call in `run_gates`.
  The guard is kept as well, for what the preflight cannot see.
- **C5: check each opened directory's `realpath` against the bundle.** It costs a resolve per
  node. Stopping at the first non-directory ancestor, checked top-down with `lstat`, already
  proves by induction that every path opened lies inside the bundle. The fix is 2 lines
  (`gates.py:1154-1155`), replacing v5's call that ignored the result.

## Known limitations (for the human at sign-off)

- **What the Ctrl-C hold does not cover.**
  - A Ctrl-C while `_launch` runs comes before `_Interrupts` is entered
    (`gates.py:1271-1272`). It propagates before any row ran, so there is nothing to clean
    up. The driver's pre-row marker and snapshot stay, as on main.
  - An exception the driver's own clean-up code raises (not a signal) is not held. See (ii).
  - `SIGKILL` stays a residual.
  - The sizer (`leaves.py:2599-2611`) has the same un-held clean-up. The brief puts the sizer
    out of scope; a follow-up could reuse `_Interrupts`.
- **`pdca run` over a refused Check.** `GateRefused` propagates out of `driver.advance`, so the
  one line is followed by a traceback. `DoRefused` does the same today. The brief requires the
  clean exit for `pdca gates` only. `pdca flow` prints one `flow:` line naming the
  `GateRefused`, skips the bundle and shows no traceback (`flow._isolate`, `flow.py:70-79`).
  Suggested follow-up (P3).
- **`driver.settle`'s own marker write** (`driver.py:250-251`) still raises on a read-only
  bundle under `pdca run`. That predates this patch and is outside `pdca gates`.
- **A race inside `_take_hold`** (adversary P3) prints the Do-worded line. Fixing the wording
  needs either a change to `do_safety` (out of scope) or redirecting `sys.stderr` around it,
  which is process-global and unsafe beside `pdca flow`'s lane threads (`flow.py:1073`). It
  happens only on a race; `_launch`'s own pre-check refuses with the gate wording first.
- **A row that `chmod 000`s `template/tests`** (adversary P3) makes the test path unseen. The
  run is refused with "Do NOT trust", and the next Check refuses at launch until a human
  restores the mode.
  - Opening it would make that run read clean once opened: an unowned directory's mode is not
    evidence. So I left it as a fail-closed refusal.
  - A follow-up could open real in-bundle ancestors of an unseen nested Do path.
- **Locks (deferred, [human]; `iteration-v5/check-advisory-adversary.md:14-18`).** The gap is
  three facts together:
  - `pdca gates <id>` takes no drive claim.
  - With `[driver].worktree` off, or a target that is not a git checkout, no lane lock is
    taken either.
  - So a `pdca gates X` run beside a `pdca flow` Check on X can delete the other run's record
    as planted, where before it overwrote it.

  Whether `pdca gates` should take the drive claim is the human's scope decision; I left it.
- **Reuse (P3).** `_after_rows`' line assembly mirrors `leaves._after_sizer` clause for
  clause. Keeping both is the brief's scope choice; a follow-up could share it.
- **Cost per gate run.** Two content hashes of every owned entry, and one `listdir` per row.
  In memory: the capped hold (1 MiB per file, 64 MiB in all, `do_safety.py:90-91`) plus the
  uncapped inputs. That is about one sizer pass.
- **Accepted residuals.** These are in `docs/05-check.md:651-665`: `SIGKILL`, a background
  writer, writes into another bundle, an over-cap entry left changed, and a put-back the host
  refuses. Also a plant+use+remove inside a single command, which no bundle rule can see.

## Backport note (`release/0.60`, per `brief.md:18` and `:53`)

This is the same fix to `run_gates` / `pdca gates`, including this iteration's preflight,
link-stopping walk and Ctrl-C hold. It leaves out `run_settled`, the `check-settle.*` inputs
and the settled-round cells:
- `test_a_a_clean_settled_round…`
- `test_d_a_settled_row…`
- `test_d_pdca_gates_over_a_round_awaiting_signoff…`
- `test_d_pdca_gates_over_a_round_it_cannot_mark…`
- `test_d_a_row_that_writes_the_rounds_snapshot…`

On `v0.60.0` the peers live in `leaves.py`, not `do_safety.py` (`brief.md:18`), so the helper
references need re-pointing. `_rows_on` (`gates.py:777`) is shared with #1040's settled
round, so it may not exist there; if not, the hook goes where `_run_checks` builds `run`. The
brief leaves the carve-out for the human to reconfirm at sign-off (`brief.md:54`).

# Build notes — issue #909, iteration 7 (gate run writes only driver-captured evidence)

Target: `eduralph/pdca-harness @ main` (`9fdec42`). The worktree HEAD is that commit.
`patch.diff` applies cleanly to `git archive main`, and the result is byte-identical to the
worktree (checked with `git apply --check` and `cmp` on all five files).

Line numbers below are on the **patched** tree unless marked `main:`.

## What the patch does

A bundle gate run is now held to the provenance rule the sizer (#918) is held to. The
bundle gate runs are `run_gates`, the settled round `run_settled`, and `pdca gates`.

- The run takes a per-bundle lock.
- It checks the bundle can be listed, written and read, **before the driver writes
  anything**.
- Right before the first row command, it lists every owned top-level entry and every
  brief test path. For each it records the identity (lstat tuple, no bytes read) and the
  fingerprint, and holds a copy in memory.
- After **every command** (each confirm-once attempt and each `host_ci` row included), it
  compares the listing and the identities with that start.
- When the rows end, it compares contents too.

A run during which anything but the driver planted, changed or removed an owned entry
records nothing. What was planted is taken out, what was changed is put back, ONE stderr
line names all of it (names escaped with `json.dumps`), and `GateRefused` is raised. Only
a clean run's evidence is written, by the driver, after the audit: `gate-logs/` first,
then `check-gates.md` and `check-gates.json`.

## Change map

### `template/src/pdca_harness/gates.py` (+989 / −90)

**`run_gates`, :220-287** (`main:214-253`)
- :249 takes `_run_lock`.
- :250-251 `_Watch.preflight()` runs before the stale-snapshot unlink (:252-254) and
  before the marker write.
- :257-266: the marker write fails closed with the one line (iteration-5 T5 finding).
- :267-277: rows collect logs into a list; `watch.finish()` runs inside the `try`, and
  `watch.finish(exc)` on any `BaseException`.
- :278-279: the logs are written only after the audit (`_write_logs(..., clear=True)`).
- The docstring paragraph is at :240-247.

**`run_settled`, :317-354** (`main:283-369`)
- Takes the lock (:343), then `preflight` (:352-353). The early returns are unchanged.

**`_settle_rows`, :357-436** (new; the body moved out of `main:run_settled`)
- The watch is passed into `_rows_on` (:379-382).
- `watch.start()` runs right before the first pending row (:395-396).
- A refusal returns the record as found, nothing spliced (:409-417).
- The spliced rows' logs are written after the audit (:423, `clear=False`).

**`_run_checks`, :667-794**
- Takes `logs` / `watch` (:669-671).
- The pre-row `shutil.rmtree(log_dir)` (`main:672-678`) is replaced by `watch.start()`
  (:743-748). That point comes after the driver's own pre-row writes and after the tree
  is built.
- The #1040 "attests no one patch" / `patch_sha256: null` branch (`main:717-725`) is
  removed: the round records the snapshot digest (:787-792). A write to either file is
  now caught by the watch, so no record is written at all (brief §Supersedes).

**`_rows_on`, :797-822**
- `run()` passes `after_attempt=watch.check` (:817).

**`_run_one`, :1777-1902** (`main:901-1028`)
- `after_attempt` is called after the first attempt (:1860-1863) and after the
  confirm-once attempt (:1875-1876).
- The in-loop `_write_gate_log` (`main:1008-1028`) is replaced by appending to `logs`
  (:1891-1901).

**`_write_logs`, :1975-1998** (new)
- Does what the in-loop write did. Key order is unchanged: `attempts` / `flaky`, then
  `duration_secs`, then `log` / `log_error`, and the same `! gate … not written` line.

**New section, :893-1696.** The composition note is :893-920. Then:

| Lines | Name | What it does |
|---|---|---|
| :921-937 | `GateRefused`, `_refused` | The run's own line, `gates: <id> — gate run refused: …`. |
| :940-953 | `_Touched`, `_Signalled` | `BaseException`s, so no row-failure handler takes them. |
| :956-1008 | `_STOPPING`, `_Signals` | Signal handling while the rows run and during the clean-up. |
| :1011-1048 | `_run_lock` | The per-bundle gate-run lock. |
| :1051-1239 | listing / identity / read helpers | `_owned`, `_spelled_owned`, `_test_paths`, `_reachable`, `_walk_ids`, `_same_ids`, `_print_of`, `_absent`, `_there`, `_unread`, `_unreadable`, `_is_input`, `_read_input`. |
| :1242-1272 | `_gate_hold` | The gate run's own hold (the four departures, below). |
| :1275-1280 | `_root_of` | The bundle directory's own identity. |
| :1283-1387 | `_parents_open`, `_open_tree`, `_remove`, `_take_out` | Take planted entries out. |
| :1390-1402 | `_Found` | What the audit found. |
| :1405-1680 | `_Watch` | `preflight` :1421, `start` :1445, `check` :1474, `finish` :1481, `_moved` :1510, `_audit` :1518, `_put_back` :1551, `_clean_up` :1577. |
| :1683-1696 | `_signame`, `_state_of` | Small helpers for the line. |

`_Signals`:
- While the rows run, SIGTERM and SIGHUP raise `_Signalled`, as Ctrl-C raises
  `KeyboardInterrupt`.
- During the clean-up, all three signals are only noted.
- Afterwards the saved handlers are restored, then each noted signal is re-delivered,
  SIGINT last.
- Handlers are installed from the main thread only. A signal the process ignores stays
  ignored.

`_run_lock`:
- The lock file is `<process_dir>/.drive-claims/<claim>.gate-run.lock`, under a
  directory already gitignored (`template/.gitignore.jinja:42-44`).
- It is taken without waiting (`act._lock_exclusive(fh, wait=False)`; `act.py:36` and
  `:58`). A contended lock is refused at once and writes nothing.

### `template/src/pdca_harness/cli.py` (+19 / −2)

- :473-476 — the `run` / `flow` dispatch catches `gates.GateRefused` beside
  `WorktreeError` (`main:470-472`) and returns 1. The one line is already out, so there
  is no traceback. This covers `_run` (:559) and `_settle_backstop` → `driver.settle`
  (:603).
- :1253-1258 — `pdca gates` (`main:1249`) returns 1 on `GateRefused`.
- :1629-1637 — `pdca signoff` (`main:1620`): a `GateRefused` from the rebuilt attempt's
  Check prints `signoff: <id> — the decision was recorded, but …` and returns 1.

### `docs/05-check.md` (+84 / −15)

- :570-575 — the "full output is kept" bullet now says the logs are written by the driver
  once every row is done.
- :599-664 — new `#### Only the driver writes gate evidence`. It covers:
  - the lock, the preflight, the baseline and the per-command / end comparisons;
  - "only a clean run writes"; unowned names;
  - the refusal outcome and its one line; exit codes and flow;
  - the bundle opened to its owner, and a moved root;
  - the four hold departures and the caps;
  - signals, and the residual list.
- :696-710 — the #1040 paragraph (`main:626-641`) is rewritten per brief §Supersedes.
  - A write to `patch.diff` or the snapshot is caught by the rule above.
  - In Pass A that means no verdict at all: BUILT, and the next Check runs again.
  - In Pass B the results are discarded, nothing is spliced, and the rows stay `pending`.
  - A refused re-run leaves the marker in place.

### Tests

- `template/tests/test_gate_provenance.py` (new, 694 lines, 29 tests, 34 cells counting
  subtests). It is the brief's test file.
- `template/tests/test_settled_rounds.py` — one existing cell rewritten (see "Existing
  tests changed").

## Success criterion → evidence (all on the offline fixture, real shell rows, no model leaf)

**(a) A clean run is unchanged.** `test_a_a`:
- Rows: pass, fail confirmed once, fail→pass flaky, a probe row, and a `host_ci` row.
  `worktree.for_gate` is mocked only to hand the host_ci row a tree.
- Each later row asserts that no log of this run exists yet.
- Afterwards `gate-logs/` holds exactly the 5 logs; the stale log is gone.
- The key order is pinned: `duration_secs`, `log` last; `attempts` / `flaky` before them.
- `bases.txt`, `lane.txt` and `hostci-cwd` are left; the state is CHECKED.
- `test_gate_logs`, `test_check_resume`, `test_cycle_evidence`, `test_verify_base`,
  `test_host_ci` and `test_flow_slice` pass **unmodified**.

**(b) A run that touched owned evidence records nothing.**
- `test_b_a`: the Falsifiability row, as written in the brief.
- `test_b_b`: the full (b) plant set. `patch.diff` gets content and mode changes, plus
  `brief.md`. Asserts: raises; no `check-gates.*` or `gate-logs`; plants gone; bytes and
  modes back; BUILT; exactly one line naming each name via `json.dumps`.
- `test_b_c`: `ghost.log` written by a later row.
- `test_b_d`: every Check, sign-off, Plan and driver name in the brief's Cases.
- `test_b_e`: an earlier record and its logs are left as they were.
- `test_b_f`: a 2 MiB `patch.diff`, the nested test path, `chmod 000 build-notes.md`,
  `notes.json`, a removed `rubric-snapshot.md` and `stack-base`. All are put back with
  their modes, and no "could NOT be put back".
- `test_b_g`: `iteration-v1/`, `sources/`.

**(c) The same bytes put back still count.** Each is its own cell: `test_c_a` patch.diff,
`test_c_b` brief.md, `test_c_c` the `stack-base` marker under `wave_mode = "stack"`. In
each, the reader row is checked to have seen no forged bytes: the run stops after the
rewriting command.

**(d) Every entry point.**
- `test_d_a`: `pdca gates` gives rc 1, one line, no traceback.
- `test_d_b`: AWAITING_SIGNOFF over a pinned record. The record, SUMMARY and snapshot are
  kept, and `check-settle.inprogress` is **present** after the refusal.
- `test_d_c`: `run_settled` after a plant. Nothing is spliced, the record is
  byte-identical with its rows `pending`, the plant is gone, `patch.diff` is put back,
  the marker is kept, and there is one line.
- `test_d_e`: the bundle is left `555` and `000`, with a read-only non-empty planted
  directory. The driver opens it to its owner, cleans up, sets the mode back as the row
  left it, and the line says so.

## Carry-forward — what each earlier finding became

### Iteration 5

| Finding | Fix | Cell |
|---|---|---|
| C5: the ancestor walk continued after a failed real-directory check | `_reachable` (:1078-1093) and `_parents_open` (:1283-1326) **stop** at the first part that is a link, a non-directory or an error, and touch nothing below it. `_take_out` / `_put_back` only act when `ok` is true. | `test_e_g`: a link above the test path. The victim's `tests/` stays empty and keeps mode 555, and the entry is named "could NOT be put back". |
| T5: a read-only pinned AWAITING_SIGNOFF bundle raised an uncaught PermissionError | The preflight's write check (:1433-1437) refuses before the marker write, and the marker write itself refuses with the line (:257-266). | `test_e_i`: rc 1, one line, no traceback, no row run, every file unchanged. |
| Ctrl-C during the clean-up left the plant | `finish()` runs `_Signals.hold()` before the audit and clean-up, and `release()` re-delivers afterwards. | `test_e_a`: SIGINT sent as `_take_out` starts. The plant is gone, one line, then `KeyboardInterrupt`, BUILT. |
| The settled round's clean path was untested | — | `test_d_d`: a clean `run_settled` writes `gate-logs/T2-slow.log`; the spliced row has `log` and `settled`; Pass A's log is kept. |

### Iteration 6

| Finding | Fix | Cell |
|---|---|---|
| Observe at each attempt boundary | `_run_one` calls `after_attempt` after **each** attempt (:1860-1863, :1875-1876), and `_Watch.check` raises `_Touched`, so no later command runs. | `test_e_b`: attempt 1 plants and fails; the confirm re-run would remove it. The run stops after attempt 1 (the attempts file has one line) and refuses. |
| Serialize runs on one bundle | `_run_lock` (:1017-1048), taken before **any** driver write in both entry points. It is a file separate from the drive claim (see Alternatives). | `test_e_c`: a nested second `run_gates` from inside the first run's attempt gets "another gate run holds this bundle", writes no `check-gates.json`, and the first run completes green with its log. |
| SIGTERM / SIGHUP left a plant | `_Signals` (:956-1008). While the rows run they raise `_Signalled`, which kills the child group (`progress.run_with_heartbeat`'s BaseException path). The clean-up and the line run, then the signal is re-delivered with the original disposition. If a custom handler survives that, the run still raises its refusal (:1505-1508). Docs 05 names them. | `test_e_d`: a real child Python process. The row runs `kill -TERM $PPID` / `kill -HUP $PPID`. Result: rc == −signum, SUMMARY gone, one line containing "stopped by SIGTERM" / "SIGHUP", BUILT. |
| Bundle root swapped for a symlink | `_root_of` (:1275-1280) is taken at `start`. `_audit` returns only `moved` (:1525-1527); `_clean_up` re-checks right before touching anything (:1593). When moved, nothing is taken out, put back, chmodded or read through it, and the line says so. | `test_e_e`: the victim directory with `SUMMARY.md`, `check-review.md` and `unrelated.txt` is byte- and listing-identical afterwards. |
| Identity before hashing | `_audit` compares `_same_ids` (lstat only, short-circuiting) first. The fingerprint is taken only when the identity held and `content=True` (end of run) (:1537-1540). The per-command `check` never hashes. | `test_e_f`: the row runs `truncate -s 64G patch.diff`. Refused, the original bytes put back, the run takes < 60 s; the cell skips itself where a sparse 64 GiB file cannot be made. |
| `pdca run` / `signoff --iterate-do` traceback | `cli.py` :473-476, :1629-1637. | `test_e_l` (through `cli.main`) and `test_e_m` (AWAITING_SIGNOFF via `driver.run_issue`, then `signoff --iterate-do` through `cli.main`). rc 1, one line, no traceback, BUILT. |
| Preflight said "leaves: … Do refused … builder" | The gate run never calls `do_safety._take_hold` / `_refuse_unreadable` (`do_safety.py:645-655`, `_refuse` `:108-112`). Its own `_unreadable` (:1181-1207) and `_refused` (:933-937) print `gates: <id> — gate run refused: …`. | `test_e_h`: `notes.json` mode 000. No row runs; the line names `notes.json`; stderr has no "Do refused" and the line has no "builder". |

Also covered: `test_e_j` raises a `KeyboardInterrupt` or `RuntimeError` from `_attempt` after
the plant. The clean-up runs, there is one line and no record, and the original exception is
re-raised. `test_e_k` rewrites `check-settle.patch` during a deferring round: the round is
refused and the snapshot put back to the driver's bytes.

## The hold's four departures — where they live

All of them live in `_gate_hold` (:1242-1272) and `_is_input` (:1210-1220). Nothing in
`do_safety` or `leaves` is changed.

1. **Do's paths are held and put back.** `_gate_hold` has no `_left_to_do` filter (cf.
   `do_safety.py:679`).
2. **No cap for Do- or Plan-owned files.** `_is_input` is true for a regular top-level
   file with a Do or Plan owner (`state.evidence_owners`). `_read_input` (:1223-1239)
   reads it whole, from one `O_NOFOLLOW | O_NONBLOCK` descriptor, with the mode from
   `fstat`. Inputs do not count toward the caps.
3. **The test path is put back by its nested path.** `_test_paths` (:1064-1075) uses
   `brief.test_files`. It drops absolute paths, `..`, and paths under an owned top-level
   entry, which that entry's audit already covers. `_put_back` re-creates missing parents
   through real directories only (`_parents_open(make=True)`).
4. **The rubric snapshot is put back.** `rubric-snapshot.md` is in `_is_input`'s name
   list, with `check-settle.patch`, `stack-base` and `stack-base-tip`. Those are driver
   files a row reads its base from.

Every other owned entry is held in `_take_hold`'s order (files sorted, then directories),
under the same caps (`do_safety._HOLD_FILE_MAX` / `_HOLD_TOTAL_MAX`, `:90-91`), whole or
not at all, using the same `_entry_nodes` / `_read_held` primitives. One that is not held
and that a command changes is named "could NOT be put back" (an accepted residual).

## Alternatives ruled out (with cost)

- **Calling `do_safety._take_hold(d, before, [], who="gate run")` for the capped part,
  which the brief permits.**
  - It raises `DoRefused` through `_refuse_unreadable`, and `_refuse` **prints** before
    returning (`do_safety.py:108-112`). So the line `leaves: <id> — Do refused: … neither
    the gate run nor the builder was started` is out before a caller can re-word it. That
    was the iteration-6 finding.
  - Changing that wording is out of scope ("Do / the sizer").
  - Cost of the chosen path: `_gate_hold`, 31 lines, which mirrors `_take_hold`'s loop
    (`do_safety.py:679-708`).
  - The only way to keep the call would be to capture stderr around it. That is fragile
    and hides real output.
- **`do_safety._scrub_planted` for taking plants out** (`:336-357`, a 1-line call).
  - Its `_delete_aside` (`:389-400`) prints a second line, `leaves: <id> — could not
    delete …`, whenever the aside cannot be deleted. A read-only non-empty planted
    directory (`test_d_e`) is exactly that case. That breaks "ONE line" and names the
    wrong component.
  - It opens no read-only parent of a nested planted path, so the rename fails ("stuck").
  - Chosen instead: `_take_out` + `_remove` + `_open_tree`, 55 lines. `_parents_open`
    (44 lines) is shared with `_put_back`, which needs it anyway for the nested test path.
- **The sizer's `_after_sizer` / `_sizer_hold` as-is** (`leaves.py:2659`, `:2880`).
  - They are bound to the sizer's listing (Do's paths compared, never held), its `leaves:`
    lines and its verdict file.
  - Using them would mean changing the sizer (out of scope).
  - Mirrored instead: `_opened_to_owner` and `_mode_of` are **called**, not copied
    (`leaves.py:2830`, `:2821`).
- **Reusing the bundle's drive-claim lock file itself** (`drive_claim._claim_file`,
  `drive_claim.py:90`).
  - A flow's or `pdca run`'s Check already runs **under** that claim (`driver.settle`
    docstring, `driver.py:235-237`).
  - `flock` locks belong to the open file description, so the same process opening the
    same file again contends with itself: every flow Check would be refused.
  - A sibling file `…gate-run.lock` in the same gitignored directory costs 1 constant and
    2 lines (:1014, :1024-1025).
- **Closing the `lanes > 1` worker-thread signal gap** (see below).
  - It needs a main-thread handler in the wave's lane executor (`flow.py`), a stop event
    that `progress.run_with_heartbeat` polls to kill the child group, and a way to turn
    that into `_Signalled` in the worker: three modules, about 40-80 lines plus tests.
  - The brief says no flow change is expected. Left as a residual and stated in docs 05.

## Existing tests changed

Only **`test_settled_rounds.py::test_d_prime_bytes_that_change_while_the_rows_run_are_attested_by_none`**
changed (+26 / −14). It pinned the outcome the brief supersedes: Pass A recorded "attests
no one patch" with `patch_sha256: null`, and accept was refused until iterate-do. It now
asserts the new outcome for its three subtests (A, B, A with put-back):

- one `gates: <id> — gate run refused:` line naming `["patch.diff"]`;
- no "attests no one patch";
- `patch.diff` is back to the snapshot bytes.

Pass-specific assertions:
- **Pass A:** the line says "reads BUILT". The wave's next Check re-runs the round on Do's
  bytes and it settles: runs `["0"]`, nothing pending, handed to sign-off once, and the
  pin's digest is a string.
- **Pass B:** results are discarded, the rows stay pending and nothing is handed over;
  then `pdca run` settles them (rc 0).

`self.signoff_saw.clear()` was added per subtest, since subtests share the instance.

On `main`, all 3 subtests fail on assertions. No other existing test was modified.

## Judgment calls for the human

1. **`check-settle.inprogress` after a refused Pass B, through `driver.settle`.**
   - `run_settled` leaves the marker and the record as they were (`test_d_c`). That is the
     brief's Case.
   - `driver.settle` (`driver.py:248-252`, unchanged) then re-assembles SUMMARY from that
     unchanged record and unlinks the marker. On `main` it already does exactly this for
     the existing "results discarded" path. SUMMARY then **is** assembled from the rows on
     record, which is the marker's whole meaning.
   - Accept stays refused through the still-`pending` rows (`gates.settle_blockers`,
     :516).
   - If you want the marker kept too: make `run_settled` return `None` on a refusal.
     `driver.settle` then returns before assembling. The cost is about 2 lines plus the
     `test_d_c` assertion `out["rows"] == record`.
2. **An interrupted clean run no longer leaves a half-replaced `gate-logs/`.** On `main`,
   a Ctrl-C after row k left the old logs deleted and k new ones beside the old
   `check-gates.json`. Now nothing is written until the end, so the previous record and
   logs stay consistent. This follows from "written by the driver after both loops".
3. **`flow._isolate` (`flow.py:55`) still prints its own generic line**, `flow: <id> —
   Check failed (GateRefused: gate run refused — the reason is the 'gate run refused'
   line printed above); skipping this bundle (left BUILT)`. The `GateRefused` message
   deliberately names no path, so the entries are named only once.
4. **`_mismatch`'s text** "attest no one patch.diff … it was written while they ran …"
   (:491) is left as is. Records written by older drivers can still carry
   `patch_sha256: null`, and the same branch covers a `pdca gates` re-run on other bytes
   and a lost pin.
5. **A rare second line.** `do_safety._swap_in` → `_delete_aside` (`do_safety.py:424`, `:427`)
   can print `leaves: … could not delete …` when the host refuses to delete the version a
   put-back moved aside, even after `_open_tree` gave the owner every bit. That is the
   "host refuses" residual; it is not reachable from a plain shell row.
6. **Residual beyond the brief's list.**
   - With `[driver].lanes > 1`, a lane's Check runs in a worker thread, and Python can
     install signal handlers only in the main thread.
   - SIGTERM / SIGHUP then end the driver without the clean-up, as SIGKILL does.
   - Ctrl-C does not hit the worker, which finishes its run and audit.
   - Stated in docs 05 (:653-655). Please accept it or ask for the flow-level handler
     costed above.

## Residuals (docs 05 :649-664)

The brief's list, plus the lanes>1 thread case:
- `SIGKILL` or host death between a write and the clean-up;
- a background process writing after the comparison;
- writes outside the bundle directory, another bundle included;
- an over-cap entry that a command changed (named and refused, but left changed);
- a put-back the host refuses even with the bundle opened (named, with the state the
  bundle reads).

Also: a plant created and removed within one command, leaving no identity trace, is no
state. Nothing that reads state can ever have seen it outside that command.

## Checks run

All runs used the project runner form from `docs/INTEGRATION.md`: `cd template &&
PYTHONPATH=src python3 -m unittest discover -s tests -p <module>`, each bounded by
`timeout 900`.

**New test file**
- Green: 29 tests OK.
- Also green from a clean `git archive main` with `patch.diff` applied: 29 OK, and
  `test_settled_rounds` 27 OK.

**Affected suites after the final edit (all OK)**

| Suite | Tests | Suite | Tests |
|---|---|---|---|
| `test_gate_logs` | 15 | `test_flow_slice` | 108 |
| `test_settled_rounds` | 27 | `test_sizer_provenance` | 32 |
| `test_gate_confirm` | 27 | `test_flow_single_driver` | 23 |
| `test_host_ci` | 22 | `test_gate_deferred` | 19 |
| `test_verify_base` | 27 | `test_overflow` | 9 |
| `test_check_resume` | 10 | `test_evidence_provenance` | 48 |
| `test_cycle_evidence` | 12 | `test_revalidate` | 8 |
| | | `test_regate` | 5 |

**Full template suite** (earlier in this iteration, same source): 4136 tests, 2 failures.
- `test_leaf_workspace_admission…os_keyring_either`: AF_UNIX `socket` gives EPERM in this
  sandbox.
- `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests`: bwrap
  trust.
- Both fail **identically on `main`** (source reverted, then restored and checked with
  `cmp`). They are environmental.

**Root suite** (`tests/`, from a clean `git ls-files` export, git-inited)
- `test_render_then_slice` renders the instance and runs its suite. The same 2
  environmental failures appear there, plus
  `test_flow_slice.CliSurface.test_no_pdca_toml_is_clean_error_not_traceback`.
- Cause of the third, shown: that subprocess runs with an env that drops `TMPDIR`. This
  sandbox's `/tmp` is read-only, so `tempfile.gettempdir()` falls back to the cwd (the
  rendered project, which has a `pdca.toml`), and the test's "no pdca.toml" premise
  fails. Verified with `env -u TMPDIR python3 -c 'import tempfile; print(tempfile.gettempdir())'`.
- The test passes when run directly (108 OK above).
- The new test passed inside the rendered instance.

**Docs (the `docs-check.yml` set)**
- `lint_docs.py` OK.
- `render_site.py --check` link audit OK (79 pages).
- `docs_links.py`: 740 links, 0 broken.
- `adr_index.py`: 16 ADRs, 0 problems.
- `test_docs_permission_mode`: 6 OK.

**Python 3.11 floor.** `ast.parse(feature_version=(3, 11))` passed on all four Python
files, and a manual f-string scan found no same-quote nesting and no backslashes in
f-string expressions. Only 3.14 is installed here, so this is a grammar check, not a
3.11 run.

**CI coverage.** `.github/workflows/render-check.yml` runs `tests.run_root_suite
tests.test_render_and_run` on Python 3.12. That renders the template and runs its whole
`template/tests` suite, the new file included. `docs-check.yml` covers the docs.

## Refutation (forced)

**(a) Genuine red? — Yes.** Re-done after the final edit:
- `git diff -- template/src > src-final.diff && git apply -R src-final.diff`, which
  keeps the tests, as the instance verifier's red leg does.
- `test_gate_provenance`: **31 failures, 0 errors** (every cell and subtest, on its own
  assertion, never on an import).
  - Examples: "None is not an instance of GateRefusedMissing", "COMPLETE != BUILT",
    rc 0 != 1, SUMMARY left in place, D-probe / H-host failing because main writes logs
    inside the loop.
- `test_settled_rounds`: 3 failures (the 3 rewritten subtests).
- The one exception is `test_d_d` (a clean settled round writes the spliced row's log).
  It passes on `main` by design: it is the iteration-5 regression guard that the new
  log-writing path keeps that behaviour.
- Re-applied with `git apply`; `gates.py` and `cli.py` are `cmp`-identical to the saved
  fixed copies.

**(b) Production path? — Yes.**
- The cells call the real `gates.run_gates`, `gates.run_settled` and `driver.run_issue`,
  and `cli.main` for `pdca gates`, `run` and `signoff`. Rows are real shell commands run
  by the real `progress.run_with_heartbeat`.
- `test_e_d` runs the driver in a real child Python process and signals it from a row.
- Mocks only (i) inject timing: a SIGINT at `_take_out`, an exception or nested run at
  `_attempt`; or (ii) hand `host_ci` a tree (`worktree.for_gate` in `test_a_a`). None
  replaces the audit, the hold, the clean-up or the record write.
- No copy or re-implementation of production code is tested.

**(c) Fixture includes the fault? — Yes.** Every cell's fault is produced by the real
mechanism:
- the gate command itself plants or rewrites through `$PDCA_BUNDLE`;
- real `chmod 000` / `555`;
- a real `mv` + `ln -s` root swap;
- a real `truncate -s 64G` sparse file;
- real `kill -TERM` / `-HUP $PPID`;
- a real second `run_gates` contending for the real lock.

The bundles are full BUILT bundles: brief naming a nested test path, patch, notes,
notes.json and rubric snapshot. They are not curated subsets.

## Commit-readiness

- The target's hooks (`.pre-commit-config.yaml`) are `forbid-machine-local-files` and
  `gitleaks`.
  - No touched path matches the machine-local pattern.
  - `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` returns rc 0 on each
    changed file and on `patch.diff`.
- There is no Python formatter hook.
- An unused `argparse` import was removed from the new test.
- Nothing was committed, pushed or opened as a PR. The sandbox placeholders (`.mcp.json`,
  `.claude/*`) in the worktree are untouched and not in the patch.
- No external dependency was missing, so there is no NEEDS-HUMAN marker.

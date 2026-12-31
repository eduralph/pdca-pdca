# Build notes: issue 1251, integration re-gate keeps its evidence (iteration 4)

Line numbers in the table are on the base, `origin/main` @ `0c5b5d8`; ones marked "patched" are
in the tree with the patch applied.

## What this round changed

I started from the iteration 3 patch and fixed its one carried-forward finding. From the earlier
attempt I read only its `patch.diff` and `build-notes.md`. The 14 deferred findings are left for
the human; I did not open them.

**The finding: an error while removing the staging directory `.part` escaped through the flow,
before the STOPPING line and the sweep.**

- Cause: `shutil.rmtree(part, ignore_errors=True)` was outside any `try`. `ignore_errors` does not
  cover everything `rmtree` raises: its audit event fires before that argument is looked at.
- Two more spots in the same step had the same weakness: the `rmdir` of an empty log directory
  suppressed only `OSError`, and the read of the commit caught only `OSError` and `ValueError`.
- Fix (patched `gates.py:660-673`): one removal instead of two, inside one `try` that catches any
  `Exception`. What is kept is decided before it. The commit read (patched `:619`) now treats any
  `Exception` as "unknown".
- If the removal fails, the message says so, with the path and the reason: `output kept in <dir>
  (what is left in <dir>/.part may be incomplete and could not be removed: …)`.
- Docs 07, docs 11 and architecture §6.2 tied "no output kept" to "there is no directory". That is
  wrong when the removal fails, so they now say that no log was kept. Docs 07 also says that a
  failure to keep logs never changes the stop.

New tests: `test_c_staging_that_cannot_be_removed_leaves_the_stop_and_the_sweep` (the reviewer's
case, through the flow), `test_no_exception_of_any_kind_leaves_the_evidence_step` (each call the
step makes on the log directory, refused in turn with an error that is no `OSError`) and
`test_a_commit_that_cannot_be_read_for_any_reason_is_unknown`.

## The whole change

| Where (base) | Change |
|---|---|
| `template/src/pdca_harness/gates.py:548-577` (`run_integration`) | Reads the line and commit before the first row, collects the rows' logs, and writes them only once `_finalize` says the verdict is not `pass`. The result gains `commit`, `log_dir`, `log_note`, and `no_command` on rows that never ran (only when not green). New helpers: `_line_and_commit`, `_keep_regate_logs`. |
| `gates.py:656`, `:712`, `:792` (`_run_checks`) | New `collect=` list: rows' logs go to the caller. The clear-and-write block now keys on `log_dir`, so Check is unchanged. |
| `gates.py:1554`, `:1850`, `:1906-1910` (`_write_logs`, `_write_gate_log`) | `shown=` replaces the hard-coded `gate-logs/` in the returned and printed path. The default keeps Check's text. |
| `template/src/pdca_harness/flow.py:2571`, `:2651` (`_fold_lines`) | Optional `regates` mapping gets each result that is not green. The 3-tuple and the call `run_integration(cfg, wt, hold_lock=False)` are unchanged. |
| `flow.py:5510-5519` (wave loop) | `_announce_regate_stop`: the STOPPING line with target, line, commit, gates, evidence and directory, then one line per other target that was not green. |
| `flow.py:3351-3352` (carry) | The same facts, from the shared `_regate_facts`. |
| `template/tests/test_gates_overall_unverifiable.py:61-66`, `:407`, `:416` | The two sentence pins, changed deliberately (the brief's *Supersedes*). |
| `docs/07-crosscutting.md:1534`, `docs/11-troubleshooting.md:299`, `docs/design/architecture/06-runtime-view.md:123` | As scoped. |

Logs: `<process_dir>/regate-logs/<line>-<commit, 12>-<UTC start>[-N]/<id>.log`. Each is written
in `.part/` first and moved into place whole.

## Choices worth a look

- **Fix count (e).** Taken from what the folds report: `carried_heads` plus `finished_heads`,
  filtered to the red target by `integrate._fold_candidates`. When it cannot be told, the wording
  makes no claim. For one fix it reads "the integration line is red" / "it reached no verdict".
- **An unreadable verdict** still opens with "FAILED — the integration line is red", because it
  ranks as a failure today; the message then says the verdict could not be read.
- **An advisory row that never ran a command** is named in the message, because no log can hold
  its reason. One that ran and failed is not named: its output is on disk.
- **When no log was kept**, the whole new directory is removed with `rmtree`, not `rmdir`. This
  call has just created it and it holds only staged files.

## Ruled out

- **One `try` around all of `_keep_regate_logs`:** two lines, but a failed clean-up would then
  report "could not be kept" although complete logs are on disk.
- **Dropping `.part` and unlinking a cut-off log instead:** no staging directory to remove, but
  the unlink can fail the same way, and with two rows of one id it would delete the earlier row's
  whole log (a brief case).
- **Making `_write_gate_log` itself write whole files:** about 5 lines, but it changes how Check
  writes into a bundle. Check's `gate-logs/` still has that fault: a write that fails part-way
  leaves a cut-off log.
- **Passing `log_dir=` to `_run_checks`:** it writes before the verdict is known, so a green
  re-gate would write too.
- **Marking `no_command` in `_run_one`:** one line instead of four, but the key would also land in
  every Check's `check-gates.json`.

## Limits

- Only `Exception` is caught. Ctrl-C still ends the run; the brief promises no evidence then.
- Output that is not valid UTF-8 can still be captured as nothing (`progress.py:347`). Out of
  scope in the brief; it needs its own issue.
- A row whose `tier` is missing or unknown is dropped by `_assemble_matrix` (base `gates.py:2142`),
  so it does not count in `overall` and is not in the message; its log is still written. Existing
  behaviour (noted in iteration 3); it may deserve its own issue.
- Old directories are never pruned (out of scope); docs 07 says to delete them by hand.

## Refuting the test

- **(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` on the final patch: C4 PASS.
  - Fixed: 36/36 new and 31/31 existing tests pass.
  - Production hunks reverted: 43 failures in the new file (subtests counted) and the 2 changed
    pins. All are assertion failures; no errors.
  - Pass both ways by design: the `test_f_*` cells, `test_e_two_fixes…` and
    `test_e_a_finished_id…`.
  - With only `gates.py` put back to iteration 3, the same runner goes red on this round's tests:
    6 errors, each the escaped exception.
- **(b) Production path? Yes.** `gates.run_integration` is real, with real shell gates, in every
  case but one: `test_c_a_result_that_lacks_facts…` mocks it, because the real one never returns
  such results; the code under test there is the flow's message. The flow cells run
  `flow._drive_and_act` with real folds and the real sweep over real git. Stubbed: build,
  publish, text pre-pass, `gh`.
- **(c) Fixture includes the fault? Yes, with some faults simulated.** Gates really fail, exit 77
  or time out, the log directory is really blocked, and two PR branches really conflict.
  Simulated: the full disk, the refused calls and the clock in the same-second cell. Because the
  refused `rmtree` is a patch, I also ran the reviewer's case once outside the tests, on
  `run_integration` with a real `sys.addaudithook` that denies the removal: iteration 3 lets the
  `PermissionError` escape; this version returns `fail` with the directory and the note.

## Suites run (final code)

- **Driver suite** (`run-suite.sh`): 4818 tests, 1 error, 1 failure, 23 skipped. Both are in files
  this patch does not touch; I did not run them on the base.
  - `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: my sandbox refuses AF_UNIX
    sockets ("Operation not permitted").
  - `test_real_installed_copy_nests`: "the leaf rule does not trust" the installed `bwrap`, most
    likely because root-owned files show as owned by `nobody` in my sandbox.
- **Root suite:** 57 tests, 3 errors. The render and update-compat tests copy the worktree and hit
  unreadable placeholders (`.mcp.json`, `.claude/*`) that my sandbox puts there, so they gave
  **no evidence here**. Check's T3 row has to run them. The patch changes no `.jinja` file.
- **Docs:** lint, site render and link audit are clean.
- **Commit hooks:** the target has no formatter. gitleaks (the hook's flags) finds nothing in the 7
  changed files, and none matches the forbidden-file pattern. The `pre-commit` wrapper itself was
  not run.

## A mistake of mine outside the worktree

Early on I put scratch files in `$TMPDIR` (`/tmp/claude-1000`), which other sessions share, and not
in the worktree. I overwrote three files that were already there: `repro.py` (created 24 Dec),
`c4.log` and `m.log` (both created 25 Dec). Their old content is lost. I also added `.git/` and
`template/` inside the existing `v3/` directory there, and `gates.final.py` and `gates.v3.py`
beside it; nothing in `v3/` was overwritten. I removed nothing. Those added files and directories
can be deleted.

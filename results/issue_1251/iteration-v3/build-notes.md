# Build notes: issue 1251, integration re-gate keeps its evidence (iteration 3)

Line numbers in the table are on the base, `origin/main` @ `0c5b5d8`; ones marked "patched" are
in the tree with the patch applied.

## What this round changed

I started from the iteration 2 patch and fixed its two carried-forward findings. The 14 deferred
findings are left for the human, as the brief says; I did not open them.

1. **C5: an advisory row that never ran was missing from the stop message.**
   - A row whose `subcmd` cannot be delegated returns early from `_run_one` (`gates.py:1664`,
     patched `:1759`). It has no log, and an advisory one was not in the message either, so its
     reason was only in the earlier stderr.
   - `run_integration` now marks such rows `no_command` (patched `gates.py:602-605`), and
     `_regate_facts` prints each one with its evidence line (patched `flow.py:2667`): `advisory
     gate T2-lost failed without running a command: check declares 'subcmd' but …`.
   - It is printed with a log directory, without one, and in the carry line too (shared code).
   - Gating rows get the same "without running a command", which explains their missing file.
   - An advisory row that ran and failed is still not named: its output is on disk.
2. **T5: the docs promised a directory for every re-gate that is not green.** Docs 07, docs 11 and
   architecture §6.2 now say when there is none, and that the printed line is then the only
   evidence.

I also fixed three small things in the same code. The first two are from the last code review:

- A cut-off log that cannot be removed is now reported when other rows' logs were kept, too.
- "UNVERIFIABLE on another target too" lost its "too": the stop's own target may have FAILED.
- When every row's log fails to write, each row is named with its own reason, not just the first.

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
- **The commit** named is the one `run_integration` read. The tip `_fold_lines` read is used only
  if the result has no `commit` key.

## Ruled out

- **Marking `no_command` in `_run_one`:** one line instead of four, but the key would also land in
  every Check's `check-gates.json`, which the brief does not ask for.
- **Putting the never-run reason in `log_error`:** that key means a failed write, and gating rows
  would have shown their evidence twice.
- **Making `_write_gate_log` itself write whole files:** about 5 lines, but it changes how Check
  writes into a bundle. Check's `gate-logs/` still has that fault: a write that fails part-way
  leaves a cut-off log.
- **Passing `log_dir=` to `_run_checks`:** it writes before the verdict is known, so a green
  re-gate would write too.

## Limits

- Output that is not valid UTF-8 can still be captured as nothing (`progress.py:347`). Out of
  scope in the brief; it needs its own issue.
- A row whose `tier` is missing or unknown is dropped by `_assemble_matrix` (`gates.py:2142`), so
  it does not count in `overall` and is not in the message; its log is still written. I saw this
  with a gating row that has no `tier`. It is existing behaviour and may deserve its own issue.
- Old directories are never pruned (out of scope); docs 07 says to delete them by hand.

## Refuting the test

- **(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` on the final patch: C4 PASS.
  - Fixed: 33/33 new and 31/31 existing tests pass.
  - Production hunks reverted: 33 failures in the new file (subtests counted) and the 2 changed
    pins. All are assertion failures; no errors.
  - Pass both ways by design: the `test_f_*` cells, `test_e_two_fixes…` and
    `test_e_a_finished_id…`.
  - I also broke this round's code six ways, one at a time (row not marked, not printed, every
    advisory failure printed, leftover not reported, note dropped, per-row reasons dropped). Each
    was caught.
- **(b) Production path? Yes.** `gates.run_integration` is real, with real shell gates, in every
  case but one: `test_c_a_result_that_lacks_facts…` mocks it, because the real one never returns
  such results; the code under test there is the flow's message. The flow cells run
  `flow._drive_and_act` with real folds and the real sweep over real git. Stubbed: build,
  publish, text pre-pass, `gh`.
- **(c) Fixture includes the fault? Yes.** The new cells use a real gating failure beside a real
  advisory `subcmd` with no runner, the case the reviewer hit. Elsewhere gates really fail, exit
  77 or time out, the log directory is really blocked, and two PR branches really conflict.
  Simulated: the full disk, the failed cleanup, and the clock in the same-second cell.

## Suites run (final code)

- **Driver suite** (`run-suite.sh`): 4815 tests, 1 error, 1 failure, 23 skipped. Neither problem
  is in code this patch touches; I did not run them on the base.
  - `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: my sandbox refuses AF_UNIX
    sockets.
  - `test_real_installed_copy_nests`: the installed `bwrap` shows as owned by `nobody` in my
    sandbox, so the leaf rule does not trust it.
- **Root suite:** 57 tests, 3 errors. The render and update-compat tests copy the worktree and hit
  unreadable placeholders (`.mcp.json`, `.claude/*`) that my sandbox puts there, so they gave
  **no evidence here**. Check's T3 row has to run them. The patch changes no `.jinja` file.
- **Docs:** lint, site render and link audit are clean.
- **Commit hooks:** the target has no formatter. gitleaks (same flags) finds nothing in the 7
  changed files, and none matches the forbidden-file pattern. The `pre-commit` wrapper itself was
  not run.

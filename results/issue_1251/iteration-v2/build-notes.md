# Build notes: issue 1251, integration re-gate keeps its evidence (iteration 2)

Lines in the table are on the base, `origin/main` @ `0c5b5d8`; lines marked "patched" are in the
tree with the patch applied.

## What this round changed

I started from the iteration 1 patch and fixed its two carried-forward findings. The 14 deferred
findings are left for the human, as the brief says; I did not open them.

1. **A log write that fails part-way** (`gates.py:618-662` patched, `_keep_regate_logs`).
   - Each log is now written into `<log dir>/.part/` and moved into place with `os.replace` once
     it is whole. `.part/` is removed at the end. A cut-off file can no longer sit among the kept
     ones, or keep an otherwise empty directory alive.
   - The finding suggested deleting the failed row's file. That is not enough when two rows share
     an id: the failed write has already truncated the earlier row's log. Moving whole files
     leaves the earlier log intact.
   - If the leftover cannot be removed either (say the disk turned read-only), the message names
     the directory and says what is in it is not complete.
2. **"its verdict could not be read (…)" had no test.** One new flow case, with three results,
   asserts on the printed STOPPING line: a garbled `overall`, an empty result, and a `fail` with
   no commit. It also covers the missing `rows`, `commit` and `log_dir` wording. The real re-gate
   never returns such results, so this is the one case that mocks it.

Four new disk-full cells cover the first fix.

## The whole change

| Where (base) | Change |
|---|---|
| `template/src/pdca_harness/gates.py:548-577` (`run_integration`) | Reads the line and commit before the first row, collects the rows' logs, and writes them only once `_finalize` says the verdict is not `pass`. The result gains `commit`, `log_dir`, `log_note` (only when not green). New helpers: `_line_and_commit`, `_keep_regate_logs`. |
| `gates.py:656`, `:712`, `:792` (`_run_checks`) | New `collect=` list: rows' logs go to the caller. The clear-and-write block now keys on `log_dir`, so Check is unchanged. |
| `gates.py:1554`, `:1850`, `:1906-1910` (`_write_logs`, `_write_gate_log`) | `shown=` replaces the hard-coded `gate-logs/` in the returned and printed path. The default keeps Check's text. |
| `template/src/pdca_harness/flow.py:2571`, `:2651` (`_fold_lines`) | Optional `regates` mapping gets each result that is not green. The 3-tuple and the call `run_integration(cfg, wt, hold_lock=False)` are unchanged. |
| `flow.py:5510-5519` (wave loop) | `_announce_regate_stop`: the STOPPING line with target, line, commit, gates, evidence and directory, then one line per other target that was not green. |
| `flow.py:3351-3352` (carry) | The same facts, from the shared `_regate_facts`. |
| `template/tests/test_gates_overall_unverifiable.py:61-66`, `:407`, `:416` | The two sentence pins, changed deliberately (the brief's *Supersedes*). |
| `docs/07-crosscutting.md:1534`, `docs/11-troubleshooting.md:299`, `docs/design/architecture/06-runtime-view.md:123` | As scoped. |

Logs: `<process_dir>/regate-logs/<line>-<commit, 12>-<UTC start>[-N]/<id>.log`.

## Choices worth a look

- **Fix count (e).** Taken from what the folds report: `carried_heads` plus `finished_heads`,
  filtered to the red target by `integrate._fold_candidates`. When it cannot be told, the wording
  makes no claim. For one fix it reads "the integration line is red" / "it reached no verdict".
- **An unreadable verdict** still opens with "FAILED — the integration line is red", because it
  ranks as a failure today; the message then says the verdict could not be read.
- **The commit** named is the one `run_integration` read. The tip `_fold_lines` read is used only
  if the result has no `commit` key.
- **A tree inside another checkout** reads as an unknown commit, not the outer one's.

## Ruled out

- **Making `_write_gate_log` itself write whole files.** About 5 lines there would also cover
  Check's `gate-logs/`, but it changes how Check writes into a bundle, which the brief does not
  ask for. Check still has this fault: a write that fails part-way leaves a cut-off log there.
- **Passing `log_dir=` to `_run_checks`:** it writes before the verdict is known, so a green
  re-gate would write too.
- **Widening `_fold_lines`' return value:** its arity is pinned by existing tests.

## Limits

- Output that is not valid UTF-8 can still be captured as nothing (`progress.py:347`). Out of
  scope in the brief; it needs its own issue.
- Old directories are never pruned (out of scope); docs 07 says to delete them by hand.

## Refuting the test

- **(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` on the final patch: C4 PASS.
  - Fixed: 30/30 new and 31/31 existing tests pass.
  - Production hunks reverted: 29 failures in the new file (subtests counted) and the 2 changed
    pins. All are assertion failures; no import errors.
  - Pass both ways by design: the `test_f_*` cells, `test_e_two_fixes…` and
    `test_e_a_finished_id…`.
  - I also broke this round's fixes one at a time. Writing logs in place, as iteration 1 did,
    fails 3 of the 4 disk-full cells (the fourth covers the leftover message). Dropping the
    "could not be read" text fails the garbled and empty results.
- **(b) Production path? Yes.** `gates.run_integration` is real, with real shell gates, in every
  case except the one named above; there the code under test is the flow's message. The flow
  cells run `flow._drive_and_act` with real folds and the real sweep over real git. Stubbed:
  build, publish, text pre-pass, `gh`.
- **(c) Fixture includes the fault? Yes.** Gates really fail, exit 77 or time out; the log
  directory is really blocked; one gate really moves HEAD; two PR branches really conflict.
  Simulated: the full disk (`Path.write_text` writes 20 characters, then raises ENOSPC), the
  failed cleanup, and the clock in the same-second cell.

## Suites run (final code)

- **Driver suite** (`run-suite.sh`): 4812 tests, 1 error, 1 failure, 23 skipped. Neither problem
  is in code this patch touches; both come from my sandbox. I did not run them on the base.
  - `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: AF_UNIX sockets are refused.
  - `test_real_installed_copy_nests`: root-owned files show as owned by `nobody` here, so the
    installed `bwrap` is not trusted.
- **Root suite:** 57 tests, 3 errors. The render and update-compat tests copy the worktree and hit
  unreadable placeholders (`.mcp.json`, `.claude/*`) that my sandbox puts there. So they gave
  **no evidence here**; Check's T3 row has to run them. The patch changes no `.jinja` file.
- **Docs:** lint, site render and link audit are clean.
- **Commit hooks:** the target has no formatter. gitleaks (same flags) finds nothing in the 7
  changed files, and none matches the forbidden-file pattern. The `pre-commit` wrapper itself was
  not run.

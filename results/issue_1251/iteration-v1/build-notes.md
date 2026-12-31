# Build notes: issue 1251, integration re-gate keeps its evidence

Lines are on the base, `origin/main` @ `0c5b5d8`.

## What changed

| Where | Change |
|---|---|
| `template/src/pdca_harness/gates.py:548-577` (`run_integration`) | Reads the line and commit before the first row, collects the rows' logs, and writes them only once `_finalize` says the verdict is not `pass`. The result gains `commit`, `log_dir`, `log_note` (only when not green). New helpers after it: `_line_and_commit`, `_keep_regate_logs`. |
| `gates.py:656`, `:712`, `:792` (`_run_checks`) | New `collect=` list: rows' logs go to the caller. The clear-and-write block now keys on `log_dir`, so Check is unchanged. |
| `gates.py:1554`, `:1850`, `:1906-1910` (`_write_logs`, `_write_gate_log`) | `shown=` replaces the hard-coded `gate-logs/` in the returned and printed path. The default keeps Check's text byte for byte. |
| `template/src/pdca_harness/flow.py:2571`, `:2651` (`_fold_lines`) | Optional `regates` mapping gets each result that is not green. The 3-tuple, `red` and the call `run_integration(cfg, wt, hold_lock=False)` are unchanged. |
| `flow.py:5510-5519` (wave loop) | `_announce_regate_stop`: the STOPPING line with target, line, commit, gates, evidence and directory, then one line per other target that was not green. |
| `flow.py:3351-3352` (carry) | The same facts, from the shared `_regate_facts`. |
| `template/tests/test_gates_overall_unverifiable.py:61-66`, `:407`, `:416` | The two sentence pins, changed deliberately (the brief's *Supersedes*). |
| `docs/07-crosscutting.md:1534`, `docs/11-troubleshooting.md:299`, `docs/design/architecture/06-runtime-view.md:123` | As scoped. |

Logs: `<process_dir>/regate-logs/<line>-<commit, 12>-<UTC start>[-N]/<id>.log`.

## Choices worth a look

- **Fix count (e).** Taken from what the folds report: `carried_heads` (accepted bundles that
  reached the line) plus `finished_heads` (ids the carry put there), filtered to the red
  target by `integrate._fold_candidates`. A bundle whose branch was gone and came in through
  the base has no head in `carried_heads`, so it is not counted: the wording then makes no claim.
- **Wording for one fix:** "the integration line is red" / "it reached no verdict".
- **The commit** in the message is the one `run_integration` read. The tip `_fold_lines` read is
  used only if the result has no `commit` key (tests that mock the re-gate).
- **A tree inside another checkout** (a temp dir under a repo) reads as an unknown commit
  rather than borrowing the outer one.
- **Row logs are written one at a time**, so an exception that is not an `OSError` (an id that
  is a number, say) costs only that row's log, and the message names it.

## Ruled out

- Passing `log_dir=` to `_run_checks`: it clears the directory and writes before the verdict is
  known, so a green re-gate would write too (the brief says so as well).
- A second log writer: the existing one needed one parameter (`shown`).
- Widening `_fold_lines`' return value: its arity is pinned, and other tests stand in for it.

## Limits

- Output that is not valid UTF-8 can still be captured as nothing (`progress.py:347`). Out of
  scope in the brief; it needs its own issue.
- If a write fails half-way for every row (disk full), the message says nothing was kept, but a
  truncated file can remain in the directory.
- Old directories are never pruned (out of scope); docs 07 says to delete them by hand.

## Refuting the test

- **(a) Genuine red? Yes.** `engine/scripts/run-verify.sh`, which reverts the production hunks:
  C4 PASS. Fixed: 25/25 new and 31/31 existing pass. Reverted: 22 failures in the new file
  (subtests counted) and the 2 changed pins, all on assertions, none on import. These cells of
  the new file pass both ways by design: the four `test_f_*` cells, `test_e_two_fixes…` and
  `test_e_a_finished_id…` (the old sentence always said "combination"). The two `test_e` cells
  stop a fix that simply drops the word.
- **(b) Production path? Yes.** `gates.run_integration` is never mocked in the new file; its
  gates are real shell commands. The flow cells run `flow._drive_and_act` with real folds and
  the real sweep over real git. Stubbed: build, publish, text pre-pass, `gh`. One cell fixes
  the clock to get two re-gates in one second.
- **(c) Fixture includes the fault? Yes.** Gates really fail, exit 77 or time out; the log
  directory is really blocked; one gate really moves HEAD; two PR branches really conflict.

## Suites run

- **Driver suite** (`run-suite.sh`): 4807 tests, 1 error and 1 failure, neither in code this
  patch touches:
  - `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: my sandbox refuses AF_UNIX sockets.
  - `test_real_installed_copy_nests`: the installed `bwrap` is not trusted; I read this as
    another effect of my sandbox but did not confirm it on the base.
- After that run I dropped an unused parameter in `flow.py` and reworded one docs sentence. The
  C4 run above is on the final code; the full suite was not repeated.
- **Root suite:** 57 tests, 3 errors. The render and update-compat tests copy the whole worktree
  and hit unreadable placeholders (`.mcp.json`, `.claude/*`) that my sandbox puts there. So
  they gave **no evidence here**; Check's T3 row should run them for real. The patch changes no
  `.jinja` file.
- **Docs:** lint and site render with link audit were clean; lint was repeated after the last
  docs edit.
- **Commit hooks:** the target has no formatter. I ran its gitleaks check (same flags, repo's
  default rules) on each of the 7 changed files: no leaks. No changed path matches its
  forbidden-file pattern. The `pre-commit` wrapper itself was not run.

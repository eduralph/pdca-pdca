# Build notes — issue 1293

Base: `672bdd4` (main `0c5b5d8` plus #1251's accepted result). Lines below are in the patched
tree, paths under `template/` unless they start with `docs/`.

## What changed

- **One rule, one place.** `_runner_cmd` (`src/pdca_harness/gates.py:1677`) resolves the
  runner's first word. With a path separator it is a file, looked up from `cfg.root`, and must
  exist, be a file and be executable. Without one it is a PATH lookup with today's message.
  `_delegated_cmd` (`gates.py:1719`) uses it, so both callers get it: `_run_one` (`gates.py:1816`),
  which is behind all five Check, re-gate and `host_ci` paths, and `publish._t4_passes`
  (`publish.py:1573`). No row's working directory or environment changed.
- **What is run and what is recorded differ (e).** `_delegated_cmd` returns
  `(cmd, shown, error)`. `shown`, as configured, is the row's `oracle` (`gates.py:1826`, `:1914`);
  `cmd`, resolved, goes to the shell and to the log's `# cmd:`.
- **The error row** (`gates.py:1818-1831`) keeps its evidence uncut (it was cut at 120
  characters) and has a new additive key, `runner_error`: the runner as configured, or `unset`.
  The key is how the flow and publish tell it from a finding (`runner_misconfigured`,
  `gates.py:1737`). They do not match on message text.
- **Flow (d).** `_regate_runner_error` (`flow.py:2703`) is non-empty only when `overall` is
  `fail` and every failing gating row is such a row. It is used by the wave stop (`flow.py:2737`)
  and by the carry (`flow.py:3456`), with a new hint `runner` (`flow.py:2835`).
- **Publish (g).** `_host_ci_passes` (`publish.py:1732`) words the line and the recorded
  `reason`. For T4 rows, `_t4_passes` returns `None` (falsy) for a configuration error, so
  `_through_t4` (`publish.py:1623`) no longer adds "gate FAILED on commit-msg … fix them and
  retry" after it.
- **Docs.** `docs/05`, `01`, `09`, `11`, `pdca.toml.jinja` and Q10, as the brief lists. Also two
  places that would now be wrong or silent: `docs/07` (wave stop and carry) and
  `docs/design/architecture/06-runtime-view.md`.

## #1251's shape

It hands the re-gate's whole result, rows included, to the flow through `regates`. That was
enough, so there is no second route. Its `no_command` key was not reused as the marker: it is set
only by `run_integration`, so publish would not have it.

## Ruled out

- **Resolving in `Config.load`** (about 3 lines). The record would then hold an absolute path,
  against (e), and each message would have lost the runner as written.
- **Changing the rows' working directory.** Out of scope, and it breaks (b).
- **Rebuilding the command with `shlex.join`** (1 line instead of 4). It would quote `$VAR`,
  `#` and `;` in the further words, which the shell reads today. Only the first word is replaced.

## Decisions to look at

- A runner starting with `.` but with no slash (`. ./env.sh`, the shell's source command) used to
  pass unchecked. It is a bare name now, so it is "not found on PATH". This is the brief's
  fail-closed rule.
- An unbalanced-quote runner is text as configured, so its error row records `<runner> <subcmd>`.
  A blank or non-string one records the bare `subcmd`.
- The STOPPING line still says `re-gate FAILED`, since the row and `overall` stay `fail`.
- The flow's message collapses runs of whitespace (`_regate_facts`, #1251), so an instance root
  with two spaces in a row prints with one there. The row itself keeps it.

## Test evidence

`tests/test_gates_relative_runner.py`, 35 tests, run with `engine/scripts/run-verify.sh`:
`C4 PASS — red without the fix, green with it`. With the production change reverted: 37 failures
and 3 errors, counting subtests.

| Criterion | Red on the base |
|---|---|
| (a) | `test_a_working_tree` (`engine/x.sh`), `test_a_run_gates`, `test_a_b_the_regate_…`, `test_a_host_ci_at_check`, `test_a_host_ci_at_publish`, T4 `test_the_same_script_runs` |
| (c) | `test_c_absent_not_a_file_or_not_executable`, `…long_instance_root`, `…trees_copy_does_not_stand_in` |
| (d) | `test_d_the_wave_stop_names_the_configuration` (all six runners), `test_d_the_carry_…` (both) |
| (e) | both `test_e_…` |
| (g) | `test_g_a_configuration_error_is_not_the_trees_fault` (all three runners) |

Some `../side/x.sh` subtests are green on the base by accident: in the fixtures the instance root
and the tree are siblings, so `../side` is the same place from both. The other two spellings
carry the red. (f) is green both ways by design.

### Refuting the test

- **(a) Genuine red? Yes.** See above; `run-verify.sh` reverts the production hunks itself. Ten
  single-line mutants of the fix (no quoting, no executable check, no file check, `any` for
  `all`, wrong carry hint, evidence cut again, and so on) each turn the file red.
- **(b) Production path? Yes.** Real `run_working_tree`, `run_gates`, `run_integration` and
  `publish.publish`, with real shell scripts and git repositories. (d) goes through
  `flow._drive_and_act` with the real re-gate; only the build, publish, the text pre-pass and
  `gh` are stubbed there, by the fixture of `test_regate_evidence.py`.
- **(c) Fixture includes the fault? Yes.** The script exists only under the instance root, the
  process runs in a third directory, and one cell puts a decoy at the same path in the tree. The
  carry cell's second case really merges the moved base into the line, which is what used to
  trigger "itself may be red". Both then put the script there and check that a re-issue goes on.

(d) uses `test_regate_evidence.py`'s fixture, not `FlowRegateStops` as the brief says: the latter
stubs `run_integration`, and the brief asks for the real one.

## Suites

**Neither full suite is green in this builder's sandbox.** `run-suite.sh`, with each cause checked:

- Driver suite (`template/tests`): 4853 tests, 2 not passing, 23 skipped. They are
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either` and `test_real_installed_copy_nests`.
  Both end the same way on the unpatched base commit here (keyring and user-namespace limits).
- Root suite in the worktree: 3 errors, each a copy of the repo that cannot read the sandbox's
  placeholder `.mcp.json`. So it was run again on a clean clone with the patch applied: 62 tests,
  1 failure, `test_render_then_slice`. The template renders, `pdca.toml` parses and the
  update-compat tests pass. The failure is the rendered project's own suite, 4853 tests with 3 not
  passing: the two above and `test_no_pdca_toml_is_clean_error_not_traceback`. That one fails
  because the render test drops `TMPDIR` and `/tmp` itself is not writable here, so its "outside a
  project" directory lands inside the project. On the base commit it fails the same way with
  `TMPDIR` unset beside a `pdca.toml`, and passes with it set.

Check's T3 row, outside this sandbox, is the run to go by.

The docs lint and site render (`engine/scripts/run-docs-check.sh`) are clean. The target's commit
hooks are a secret scan and a file-name check: `gitleaks` finds nothing in the patch, and it adds
no machine-local file. There is no formatter or linter configured.

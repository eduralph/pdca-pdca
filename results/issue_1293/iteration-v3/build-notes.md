# Build notes: issue 1293, iteration 3

Base: `672bdd4` (main `0c5b5d8` plus #1251's accepted result). Lines are in the patched tree,
paths under `template/` unless they start with `docs/`.

## What this round changed

Iteration 2's patch, with its findings fixed. The design is the same.

- **C5: an absolute runner lost its spelling.** `/…/side/./x.sh` was started as `/…/side/x.sh`,
  which the script sees in `$0`. The path is now joined as text (`src/pdca_harness/gates.py:1727`),
  so an absolute runner is started as written. A `Path` was the cause of this one and of
  iteration 1's `x.sh/` finding, so that finding's special case is gone too. Only the `./` a
  relative runner starts with is dropped, to keep `/inst/./engine/x.sh` out of the messages.
- **T5: the fixture let a lookup in the row's directory pass.** The instance root and the trees
  now have different parents, in the plain fixture and in the Check and publish one. On the base,
  `../side/x.sh` is now red in the re-gate and in `host_ci` rows at Check and publish. The tests
  also assert that the tree has no such file, or that the parents differ.
- **The upgrade note missed a third set-up**, `. ./engine/env.sh && cargo xtask`. It is listed with
  its way out (`docs/10-upgrading-an-instance.md:184`). Docs 05 and 11 mention it too, because the
  row's advice to "install" `.` does not fit. The note also names wildcards now.
- **T2 (in the review, not in the carry-forward):** docs 05, 09, 11 and `pdca.toml.jinja` said that
  every first word with a `/` is based at the instance root. They now say relative paths only.

The 17 deferred findings were left alone.

## The whole change

- **One rule, one place.** `_runner_cmd` (`gates.py:1699`) resolves the first word. With a `/` it is
  a file, a relative one looked up from `cfg.root`; it must exist, be a file and be executable.
  Without one it is a PATH lookup with today's message. `_first_word` (`gates.py:1685`) reads the
  word as `/bin/sh` does. `_delegated_cmd` (`gates.py:1741`) uses the rule, so both callers get it:
  `_run_one` (`gates.py:1838`) and `publish._t4_passes` (`src/pdca_harness/publish.py:1573`). No
  row's directory or environment changed.
- **Run and recorded command differ (e).** The row's `oracle` is the command as configured
  (`gates.py:1848`, `:1936`); the shell and the log's `# cmd:` get the resolved one.
- **The error row** keeps its evidence uncut and has a new key, `runner_error` (`gates.py:1852`).
  The flow and publish read that key (`runner_misconfigured`, `gates.py:1759`), not message text.
- **Flow (d).** `_regate_runner_error` (`src/pdca_harness/flow.py:2703`), used by the wave stop
  (`flow.py:2737`) and the carry (`flow.py:3456`), with a new hint (`flow.py:2835`).
- **Publish (g).** `_host_ci_passes` (`publish.py:1732`), and `_through_t4` for T4 rows.
- **Docs.** 05, 01, 09, 11, `pdca.toml.jinja` and Q10, as the brief lists. Also 07, 10 and
  `docs/design/architecture/06-runtime-view.md`, which would have been wrong or silent.

#1251 hands the re-gate's whole result, rows included, to the flow, so no second route was needed.

## Ruled out

- **Keeping `Path` for relative runners and the text for absolute ones** (one more condition, and
  the suffix fix stays). Two rules where one does.
- **A better message for `.`** (one more branch in `_runner_cmd`). The brief keeps the message for a
  bare name as it is today, and the finding asked for the note only.
- **`shlex` with `punctuation_chars=True`** (one argument, against about 18 lines for `_first_word`
  and its pattern). It misreads `x.sh\<newline>` and `"a\$b/x.sh"`, which work today as absolute
  runners.
- **Resolving in `Config.load`** (about 3 lines). The record would hold an absolute path, against
  (e), and messages would lose the runner as written.

## Decisions to look at

- **An absolute path the shell has to expand (`/opt/$ARCH/x.sh`, `/opt/x*.sh`) worked and is now a
  configuration error.** This follows the brief's fail-closed rule, but its criterion (f) could be
  read the other way. The review left wildcards to you. The way out is the row's own `cmd`.
- **A bare name also ends at an operator:** `echo>log` was "not found on PATH" and now runs.
- The STOPPING line still says `re-gate FAILED`, since the row and `overall` stay `fail`.
- The flow's message collapses runs of blanks (#1251), so an instance root with two spaces in a row
  prints with one there. The row itself keeps both.

## Test evidence

`tests/test_gates_relative_runner.py`, 39 tests, run with `engine/scripts/run-verify.sh`:
`C4 PASS — red without the fix, green with it`. With the production change reverted: 76 failures
and 3 errors, counting subtests. (a), (c), (d), (e) and (g) are red there, as the brief asks to
record. (b) and most of (f) are green both ways by design.

New this round: `test_f_an_absolute_path_is_started_as_it_is_spelled` (24 spellings, each compared
with what `/bin/sh` itself does, `$0` included) and `test_the_shells_dot_command_is_no_runner`.

I also compared 1500 random absolute runner texts with `/bin/sh`: the 1273 the shell could start
gave the same exit code, output and `$0`, and the others were refused. That was a one-off script,
not part of the patch.

### Refuting the test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks itself; see above. I also
  broke the production code in 13 ways, one at a time, and each turned the file red. Among them are
  iteration 2's `Path` join and lookups in the process's and in the row's directory.
- **(b) Production path? Yes.** Real `run_working_tree`, `run_gates`, `run_integration` and
  `publish.publish`, with real shell scripts and git repositories. (d) goes through
  `flow._drive_and_act` with the real re-gate; the build, publish, the text pre-pass and `gh` are
  stubbed there by the fixture of `test_regate_evidence.py`. The brief names `FlowRegateStops`
  instead, but that one stubs `run_integration`. The reworded flow line after a T4 refusal
  (`flow.py:5523`) is only covered by its unchanged beginning, in existing tests.
- **(c) Fixture includes the fault? Yes.** The script exists only under the instance root, the
  process runs in a third directory, the trees have another parent, and one cell puts a decoy at
  the same path in the tree. The carry's second case really merges the moved base into the line.

## Suites

**Neither full suite is green in this builder's sandbox.** None of the failures comes from the
patch: each was reproduced on the unpatched base. Check's T3 row, outside this sandbox, is the run
to go by. `run-suite.sh`, on a clean clone of the base with the patch applied:

- Driver suite: 4857 tests, 2 not passing, 23 skipped.
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either` may not open a Unix socket here, and
  `test_real_installed_copy_nests` does not find the installed `bwrap` trusted.
- Root suite: 62 tests, 1 failure, `test_render_then_slice`. It runs the rendered project's own
  driver suite, where the same two fail, and `test_no_pdca_toml_is_clean_error_not_traceback`. That
  one runs without `TMPDIR`; `/tmp` is read-only here, so Python puts its temporary directory inside
  the rendered project, where there is a `pdca.toml`. It fails the same way in a render of the base.

I used a clone because the root suite copies the repo, and the sandbox's placeholder files in the
worktree cannot be read.

The docs lint and site render (`run-docs-check.sh`) are clean. The target's commit hooks are a
secret scan and a file-name check: `gitleaks` finds nothing in the patch, and it adds no
machine-local file. No formatter or linter is configured.

Scratch files (two scripts, two clones, a render, logs) are in the sandbox's `$TMPDIR`, under
`t1293/`. I did not remove them.

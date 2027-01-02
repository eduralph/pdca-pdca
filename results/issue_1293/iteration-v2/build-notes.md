# Build notes — issue 1293, iteration 2

Base: `672bdd4` (main `0c5b5d8` plus #1251's accepted result). Lines below are in the patched
tree, paths under `template/` unless they start with `docs/`.

## What this round changed

Built on iteration 1's patch. The runner's first word is now read differently; the design around
it is the same.

- **C5: `./engine/x.sh/` and `./engine/x.sh/.` ran `x.sh`.** `Path` drops that suffix. It is put
  back before the three checks (`src/pdca_harness/gates.py:1724-1726`), so the lookup fails as it
  does for the shell, and the row is a configuration error whose path shows the slash. Same for an
  absolute runner.
- **T5: `/absolute/x.sh>runner.out` stopped working.** `shlex.split` does not end a word at an
  operator. `_first_word` (`gates.py:1685`) reads the word as `/bin/sh` does: it ends at a blank or
  at `| & ; ( ) < >`, and quotes, escapes and line continuations are the shell's. What follows is
  passed on as written. The same now holds for a relative runner.
- **The two P3 notes of the advisory code review.** `runner_error` is in the module docstring's
  list of row keys (`gates.py:49-52`). The flow's follow-up line no longer says "T4 failed … fix"
  after a runner error; it points at the line above it, which names the cause (`flow.py:5523`).
- **An upgrade note** in `docs/10-upgrading-an-instance.md`, for the break the brief accepts
  (`runner = "./gradlew"`). The brief does not list this file; it is where the project tells
  operators about such breaks.

The 16 deferred findings are about the brief's wording, not the build, and were left alone.

## The whole change

- **One rule, one place.** `_runner_cmd` (`gates.py:1699`) resolves the first word. With a `/` it is
  a file looked up from `cfg.root`, which must exist, be a file and be executable. Without one it
  is a PATH lookup with today's message. `_delegated_cmd` (`gates.py:1740`) uses it, so both callers
  get it: `_run_one` (`gates.py:1837`), behind all Check, re-gate and `host_ci` paths, and
  `publish._t4_passes` (`src/pdca_harness/publish.py:1573`). No row's directory or environment
  changed.
- **Run and recorded command differ (e).** The row's `oracle` is the command as configured
  (`gates.py:1847`, `:1935`); the shell and the log's `# cmd:` get the resolved one.
- **The error row** keeps its evidence uncut and has a new key, `runner_error` (`gates.py:1851`).
  The flow and publish read the key (`runner_misconfigured`, `gates.py:1758`), not message text.
- **Flow (d).** `_regate_runner_error` (`src/pdca_harness/flow.py:2703`), used by the wave stop
  (`flow.py:2737`) and the carry (`flow.py:3456`), with a new hint (`flow.py:2835`).
- **Publish (g).** `_host_ci_passes` (`publish.py:1732`) and, for T4 rows, `_through_t4`
  (`publish.py:1623`).
- **Docs.** 05, 01, 09, 11, `pdca.toml.jinja` and Q10, as the brief lists; also 07, 10 and
  `docs/design/architecture/06-runtime-view.md`, which would have been wrong or silent.

#1251 hands the re-gate's whole result, rows included, to the flow. That was enough, so there is no
second route.

## Ruled out

- **`shlex` with `punctuation_chars=True`** (one argument on iteration 1's code, against about 18
  lines for `_first_word` and its pattern). It ends the word at operators, but still misreads
  `x.sh\<newline>` and `"a\$b/x.sh"`, which work today as absolute runners. That is the same
  defect as T5 in another spelling.
- **Resolving in `Config.load`** (about 3 lines). The record would hold an absolute path, against
  (e), and messages would lose the runner as written.
- **Changing the rows' working directory.** Out of scope, and it breaks (b).

## Decisions to look at

- **An absolute path the shell has to expand, `/opt/$ARCH/x.sh`, worked and is now a configuration
  error.** This follows the brief ("variables not expanded", and its fail-closed rule), but its
  criterion (f) could be read the other way. The row's text, docs 05 and the upgrade note say so,
  and a test pins it. The way out is a row's own `cmd`.
- **A bare name also ends at an operator:** `echo>log` was "not found on PATH" and now runs. One
  word rule for all runners, instead of two.
- `. ./env.sh` (the shell's source command) used to pass unchecked. `.` is a bare name now, so it is
  "not found on PATH", by the fail-closed rule.
- The STOPPING line still says `re-gate FAILED`, since the row and `overall` stay `fail`.
- The flow's message collapses runs of blanks (#1251), so an instance root with two spaces in a row
  prints with one there. The row itself keeps it.

## Test evidence

`tests/test_gates_relative_runner.py`, 37 tests, run with `engine/scripts/run-verify.sh`:
`C4 PASS — red without the fix, green with it`. Without the production change: 72 failures and 3
errors, counting subtests. (a), (c), (d), (e) and (g) are all red there, as the brief asks to
record; (b) and the absolute and PATH runners of (f) are green both ways by design.

New this round:

- `test_c_a_path_that_asks_for_a_directory_is_not_the_file`: four suffixes, in relative, absolute
  and quoted form.
- `test_f_the_first_word_ends_where_the_shell_ends_it`: 17 spellings. Each absolute one is first run
  by `/bin/sh` itself, and the row must do the same; so must its relative form.

`_first_word` was also compared with `/bin/sh` on 4000 random texts. The 8 differences are all a
`#` straight after a leading line continuation, a comment to the shell; such a runner is refused.

Some `../side/x.sh` subtests are green on the base by accident: the instance root and the tree are
siblings in the fixtures. The other two spellings carry the red.

### Refuting the test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks itself; see above. Also 13
  one-line breakages of the resolver, among them both of iteration 1's defects, each turn the
  file red.
- **(b) Production path? Yes.** Real `run_working_tree`, `run_gates`, `run_integration` and
  `publish.publish`, with real shell scripts and git repositories. (d) goes through
  `flow._drive_and_act` with the real re-gate; the build, publish, the text pre-pass and `gh` are
  stubbed there by the fixture of `test_regate_evidence.py`. (d) uses that fixture, not
  `FlowRegateStops` as the brief says, because the latter stubs `run_integration`. The reworded
  flow line after a T4 refusal is only covered by its unchanged beginning, in existing tests.
- **(c) Fixture includes the fault? Yes.** The script exists only under the instance root, the
  process runs in a third directory, and one cell puts a decoy at the same path in the tree. The
  carry's second case really merges the moved base into the line.

## Suites

**Neither full suite is green in this builder's sandbox.** Every failure was checked, and each one
also happens on the unpatched base commit here or comes from the sandbox's own files.
Check's T3 row, outside this sandbox, is the run to go by. With `run-suite.sh`:

- Driver suite (`template/tests`): 4855 tests, 2 not passing, 23 skipped.
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either` may not open a Unix socket here, and
  `test_real_installed_copy_nests` does not find the installed `bwrap` trusted. Both end the same
  way on the base.
- Root suite in the worktree: 3 errors, all from copying the repo, where the sandbox's placeholder
  files (`.mcp.json`, `.claude/*`) cannot be read. So it was run again on a clean clone with the
  patch applied: 62 tests, 1 failure, `test_render_then_slice`. Its cause is the rendered project's
  own driver suite: the two tests above, and `test_no_pdca_toml_is_clean_error_not_traceback`,
  which fails on the base too when `TMPDIR` is unset, as the render test does, because `/tmp` is
  read-only here. With `TMPDIR` set it passes.

After these runs only docs and comments in `pdca.toml.jinja` were rewrapped; `run-verify.sh` and the
docs check were run again on the final patch.

The docs lint and site render (`engine/scripts/run-docs-check.sh`) are clean. The target's commit
hooks are a secret scan and a file-name check: `gitleaks` finds nothing in the patch, and it adds
no machine-local file. No formatter or linter is configured.

Scratch files: some went to the sandbox's `$TMPDIR` (`/tmp/claude-1000`: two scripts, a copy of
`template/`, logs) before I moved to `work/` in the output directory. Nothing was removed.

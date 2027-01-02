# Build notes: issue 1293, iteration 4

Base: `672bdd4` (main `0c5b5d8` plus #1251's accepted result). Lines are in the patched tree,
paths under `template/` unless they start with `docs/`.

## What this round changed

Iteration 3's patch, with its two findings fixed. The design is the same.

- **C5: a shell comment ran as a runner.** `#/runner.sh` is refused now, also when a file has
  that very path (`src/pdca_harness/gates.py:1720`). A variable assignment (`A=/runner.sh`) had
  the same fault, since the shell does not start that either, so the same check covers it. Quoted
  (`'#/x.sh'`) or after `./`, the same characters are still a path, as they are to the shell.
  A runner like `CI=1 cargo xtask` failed before with "'CI=1' not found on PATH — install it". It
  still fails, but the row now names the assignment.
- **T5: the `host_ci` cells passed on a tree without the patch.** The script itself now fails unless
  the patch's marker is in both its working directory and `$PDCA_WORKTREE`
  (`tests/test_gates_relative_runner.py:461`, used at `:511` and `:520`). Check's own row requires
  it in `$PDCA_WORKTREE`. I redirected the `host_ci` rows to a directory without the marker, at
  Check and at publish, and both cells went red.
- **Found while comparing with the shell:** a line continuation before the first word
  (`\<newline> /x.sh`) is skipped, as the shell skips it (`gates.py:1689`).
- **From the last review's optional remarks:** the note on a missing file also names wildcards
  (`gates.py:1742`), and docs 07, 06-runtime-view and Q10 now say that the configuration wording
  applies when nothing failed for another reason. Docs 05 and 11 name comments and assignments.

The 17 deferred findings were left alone.

## The whole change

- **One rule, one place.** `_runner_cmd` (`gates.py:1699`) resolves the first word. With a `/` it is
  a file, a relative one looked up from `cfg.root`; it must exist, be a file and be executable.
  Without one it is a PATH lookup with today's message. `_first_word` (`gates.py:1685`) reads the
  word as `/bin/sh` does. `_delegated_cmd` (`gates.py:1750`) uses the rule, so both callers get it:
  `_run_one` (`gates.py:1847`) and `publish._t4_passes` (`src/pdca_harness/publish.py:1573`). No
  row's directory or environment changed.
- **Run and recorded command differ (e).** The row's `oracle` is the command as configured
  (`gates.py:1857`, `:1945`); the shell and the log's `# cmd:` get the resolved one.
- **The error row** keeps its evidence uncut and has a new key, `runner_error` (`gates.py:1861`).
  The flow and publish read that key (`runner_misconfigured`, `gates.py:1768`), not message text.
- **Flow (d).** `_regate_runner_error` (`src/pdca_harness/flow.py:2703`), used by the wave stop
  (`flow.py:2737`) and the carry (`flow.py:3456`), with a new hint (`flow.py:2835`).
- **Publish (g).** `_host_ci_passes` (`publish.py:1732`), and `_through_t4` (`publish.py:1623`) for
  T4 rows.
- **Docs.** 05, 01, 09, 11, `pdca.toml.jinja` and Q10, as the brief lists. Also 07, 10 and
  `docs/design/architecture/06-runtime-view.md`, which would have been wrong or silent.

#1251 hands the re-gate's whole result, rows included, to the flow, so no second route was needed.

## Ruled out

- **Checking for a comment in `_first_word`, on the word it returns** (no extra pattern). By then
  the quotes are gone, so `'#/x.sh'`, which the shell does start, would be refused. I tried it as a
  mutation, and the new test turns red.
- **`shlex` with `punctuation_chars=True`** (one argument, against about 18 lines for `_first_word`
  and its pattern). It misreads `x.sh\<newline>` and `"a\$b/x.sh"`, which work today as absolute
  runners.
- **Resolving in `Config.load`** (about 3 lines). The record would hold an absolute path, against
  (e), and messages would lose the runner as written.
- **A better message for `.`** (one more branch). The brief keeps the message for a bare name as it
  is today; the upgrade note and docs 11 explain this one.

## Decisions to look at

- **An absolute path the shell has to expand (`/opt/$ARCH/x.sh`, `/opt/x*.sh`) worked and is now a
  configuration error.** This follows the brief's fail-closed rule, but its criterion (f) could be
  read the other way. The way out is the row's own `cmd`.
- **A bare name also ends at an operator:** `echo>log` was "not found on PATH" and now runs.
- The STOPPING line still says `re-gate FAILED`, since the row and `overall` stay `fail`.
- The flow's message collapses runs of blanks (#1251), so an instance root with two spaces in a row
  prints with one there. The row itself keeps both.

## Test evidence

`tests/test_gates_relative_runner.py`, 40 tests, run with `engine/scripts/run-verify.sh`:
`C4 PASS — red without the fix, green with it`. With the production change reverted: 144 failures
and 3 errors, counting subtests. (a), (c), (d), (e) and (g) are red there, as the brief asks to
record. (b) and most of (f) are green both ways by design. Of the 144, 68 are the new comment and
assignment cell; many of those only check the new message or the quoted relative form, because the
base refused these runners too. The fault in iteration 3's code is covered by the first mutation
below.

### Refuting the test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks itself; see above. This
  round I also broke the production code in 12 ways, one at a time, and each turned the file red:
  iteration 3's missing check, each half of it alone, the check on the unquoted word, both
  line-continuation rules, `host_ci` rows on a base-only tree (Check, publish, and publish with
  only `$PDCA_WORKTREE` wrong), lookups in the row's and in the process's directory, and the
  wildcard note.
- **(b) Production path? Yes.** Real `run_working_tree`, `run_gates`, `run_integration` and
  `publish.publish`, with real shell scripts and git repositories. (d) goes through
  `flow._drive_and_act` with the real re-gate; the build, publish, the text pre-pass and `gh` are
  stubbed there by the fixture of `test_regate_evidence.py`. The brief names `FlowRegateStops`
  instead, but that one stubs `run_integration`. The reworded flow line after a T4 refusal
  (`flow.py:5523`) is only covered by its unchanged beginning, in existing tests.
- **(c) Fixture includes the fault? Yes.** The script exists only under the instance root, the
  process runs in a third directory, the trees have another parent, and one cell puts a decoy at
  the same path in the tree. In the comment cell a real executable sits at the refused path. The
  carry's second case really merges the moved base into the line.

I also compared 6000 random runner texts with `/bin/sh`, built from comments, assignments, quotes,
line continuations and operators. 159 differed, in two harmless ways. In 29 the runner spans several
lines and its first command is not the script, so it is refused. In 130 the directory is named `-`:
the script's own `#!/bin/sh` takes the relative path for an option, and the absolute path we start
avoids that. That was a one-off script, not part of the patch.

## Suites

**Neither full suite is green in this builder's sandbox.** None of the failures comes from the
patch: each of the three tests below also fails on the unpatched base here, where I re-ran them this
round. Check's T3 row, outside this sandbox, is the run to go by. `run-suite.sh`, on a clean clone
of the base with the final patch applied:

- Driver suite: 4858 tests, 2 not passing, 23 skipped.
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either` may not open a Unix socket here, and
  `test_real_installed_copy_nests` does not find the installed `bwrap` trusted.
- Root suite: 62 tests, 1 failure, `test_render_then_slice`. It runs the rendered project's own
  driver suite, where the same two fail, and `test_no_pdca_toml_is_clean_error_not_traceback`. That
  one runs without `TMPDIR`; `/tmp` is read-only here, so Python puts its temporary directory inside
  the rendered project, where there is a `pdca.toml`. In a render of the base it fails without
  `TMPDIR` and passes with it.

I used a clone because the root suite copies the repo, and the sandbox's placeholder files in the
worktree cannot be read.

The docs lint and site render (`run-docs-check.sh`) are clean. The target's commit hooks are a
secret scan and a file-name check: `gitleaks` finds nothing in the patch, and it adds no
machine-local file. No formatter or linter is configured.

Scratch files (scripts, clones, logs) are in the sandbox's `$TMPDIR`, under `t1293.*/`. I did not
remove them.

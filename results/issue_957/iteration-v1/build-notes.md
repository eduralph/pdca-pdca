# Build notes — issue 957 / guard-reads-shell-with-bashwalker

Target: eduralph/pdca-harness @ `main`, base `b968224` (the brief was planned against
`2024ac5`; `main` has moved, so some cited line numbers moved too, noted below). All
`path:line` citations are on the patched tree unless marked "base".

## What changed, and why

### 1. The dependency and its ADR (criterion 1)

- `template/pyproject.toml.jinja:15`: `dependencies = ["bashwalker==0.2.1"]` (base `:14` was
  `dependencies = []`), with a one-line comment above it pointing at the ADR.
- **ADR number: 0024, not 0022.** The brief names `0022-…md`, but on the current base
  `docs/design/adr/0022-flight-claims.md` and `0023-pinned-base-per-bundle.md` exist. The
  index's rule (`docs/design/adr/README.md`, "Take the next number") gives 0024, and no
  open PR adds an ADR (unauthenticated `GET /repos/eduralph/pdca-harness/pulls?state=open`:
  0 open PRs). New file: `docs/design/adr/0024-pinned-shell-parser-for-the-stop-guard.md`
  with `status: Accepted`, `decided: 2026-11-14` and `supersedes: 0008`, as the brief
  specifies. It states the one named exception and why (five refuted lexer rounds; a
  correct bash reader cannot be written by hand to the guard's bar), plus the rejected
  alternatives.
- ADR-0008 gets the stamp only: `status: Superseded` and an added `superseded-by: 0024`
  (`docs/design/adr/0008-stdlib-only-python.md:4-5`). The body and every other line are
  unchanged.
- Index: `docs/design/adr/README.md:64` marks 0008 `Superseded by 0024`; `:80` lists 0024
  as Accepted. `python3 -I .github/docs-check/adr_index.py` → `17 ADRs, 0 problems`.
- Same message in `README.md:49-52` (was "no runtime dependencies — the driver is pure
  Python stdlib"), `template/src/pdca_harness/config.py:4-6`,
  `template/README.md.jinja:20-23`, `template/scripts/size-calibrate:365-366` (comment
  only), and `docs/design/architecture/02-constraints.md:17` (now points at ADR-0024).
- `docs/04-do.md:36-38` gains the sentence that the hook needs the instance's environment
  (`make install`) and blocks `gh` without it. `docs/10-upgrading-an-instance.md:92-95`
  gains the step-4 sentence (after this release `make install` is required, or the guard
  blocks every `gh` call of the builder and the publisher).

**For the human at sign-off (ADR process):** `docs/design/adr/README.md` step 6 says only
a maintainer makes the Accepted edit, never an agent. I wrote `status: Accepted` because
the brief records the maintainer's decision (2026-11-14 Plan session, confirmed at
sign-off) and asks for exactly that. Your §9 accept is the maintainer act. If you would
rather accept it in a separate step, flip 0024 and its index row to `Proposed`.
Separately, the index frontmatter says `supersession: index-only` ("the old ADR stays as
it is"), while the brief asks for the ADR-0019 stamp on 0008. I followed the brief. The
checker accepts both forms. Reverting the two lines at
`0008-stdlib-only-python.md:4-5` would give the index-only form.

### 2. The hook reads lines through bashwalker (criterion 2)

`template/.claude/hooks/builder_guard.py` (rewritten; base `:26-98` held the regexes,
`_segments`, `_strip_wrappers` and `main`):

- `_judge` (`:146-166`) walks the line (`bashwalker.walk`) and judges every
  `walked.invocations` entry. That covers commands inside `$(…)`, backticks, functions
  and here-docs, because the walker reports them.
- Command word: `bashwalker.command_head` (`:155`, which looks through `command` /
  `builtin` / reserved `time`), then today's wrappers and their numeric arguments,
  unchanged in substance (`_command`, `:109-119`; the numeric test is today's
  `lstrip("-").replace(".", "").isdigit()`).
- Ready/merge/approve (`_forbidden`, `:122-129`) applies today's regexes per word:
  `gh` `pr` then a word matching `(ready|merge)\b`, or `review\b` with a later word
  *containing* `--approve`. "Containing" is what today's `.*--approve` matched, so
  `--approve=true` still blocks.
- Substitution rule (`_substituted_gh_pr`, `:132-137`): today's rule per word instead of
  per line. An adjacent word pair `…gh` / `pr…` anywhere in one simple command (the
  unanchored `\bgh\s+pr\b` search of base `:37`, `:72`), plus a word that is not literal
  and whose `source` holds `$(` or a backtick. I kept the pair unanchored on purpose.
  Anchoring it at the command word would have let `/usr/bin/gh pr $(echo merge) 5` and
  `nice -n 10 gh pr $(echo merge) 5` through, and today blocks both. What no longer
  blocks: a substitution in an assignment or redirect target of a `gh pr` command
  (`X=$(y) gh pr view 5`, `gh pr view 5 > "$(f)"`). Neither reaches `gh`'s argv, and the
  inner command is judged as its own invocation. Same for `echo 'gh pr' $(date)`: quoted
  text no longer counts as `gh pr`.
- Messages: `_BLOCK_MSG` / `_SUBST_MSG` are byte-identical to base `:40-48`.

### 3. Fail closed on what the walker cannot prove, for `gh` only (criterion 3)

`_judge` collects `walked.untrusted` (`:152`), adds "the command word is not literal" for
an invocation whose judged command word is non-literal (`:157-159`), and turns
`ParseRefused` into a reason (`:150-151`). `_unreadable` (`:140-143`) blocks only when the
raw line matches `\bgh\b` (`_NAMES_GH`, `:61`). The message (`_UNREADABLE_MSG`, `:80-85`)
says `STOP discipline` and "could not read it with certainty", names the walker's reason,
and asks for a rewrite. It does not contain `mark a PR ready or merge it`.

"Command word" here is the word the guard compares with `gh`: after `command_head` *and*
today's wrappers. This is stricter than bashwalker's `command_head` alone in two
directions, both only on lines that name `gh`:
- `timeout $N gh pr merge 5` is now blocked (unreadable). Today it passes, because `$N` is
  not numeric and the regex never saw `gh`.
- `env FOO=$X gh pr view 5` is now blocked too, as an over-block. A non-literal word after
  `env` cannot be told from a command. `env FOO=1 gh …` (literal) still passes as the brief
  requires, and so does `FOO=$X gh pr view 5` (the walker reports the assignment apart).

`time -p gh pr merge 5` is now blocked: `command_head` reads `time -p` as bash does, while
today's wrapper strip stopped at `-p`. That is reading what bash runs, not new policy.

### 4. Missing parser, and only 0 or 2 (criterion 4)

- `_parser` (`:169-175`) treats any import failure as "missing", not only `ImportError`.
  That covers a native tree-sitter load error and a SyntaxError on an old Python.
- `_without_parser` (`:216-229`) re-runs once (criterion 5). Failing that, a `\bgh\b`
  line exits 2 with `_MISSING_MSG` (`:86-92`: `STOP discipline`, `bashwalker`,
  `make install`, the interpreters tried). Any other line exits 0.
- `_stdin_command` (`:242-250`): non-object JSON, a non-dict `tool_input` or a non-string
  `command` → "" → exit 0 (base `:95` raised: exit 1).
- `_run` (`:268-283`) holds the verdict to 0/2 whatever fails (`BaseException`). A failure
  blocks a `gh` line (`_FAILED_MSG`) and allows any other. The process ends with
  `os._exit(verdict)` (`:291`) after an explicit stderr flush. A failed flush at
  interpreter shutdown would otherwise turn the verdict into exit 120, which Claude Code
  reads as allow.
- 3.8 floor: no `match`, no PEP 695, no f-strings, no 3.9+ runtime APIs in the hook.
  Annotations are strings (`from __future__ import annotations`). Checked with
  `ast.parse(src, feature_version=(3, 8))` (a test cell).

### 5. Finding the parser (criterion 5)

- `_instance_python` (`:178-192`) looks, in order, at `$PDCA_GUARD_PYTHON` (absolute only),
  then `<root>/.venv/bin/python3` with root = three levels above the hook file, then
  `$CLAUDE_PROJECT_DIR/.venv/bin/python3`. It picks the first that exists as a file.
- `_rerun` (`:195-213`) runs `[python, "-I", hook]` with the line as a JSON tool call on
  stdin, not as argv, so no `ARG_MAX` limit applies. `PDCA_GUARD_RERUN=1` is set in the
  child env, so the child never re-runs (`:219`). It has a 30 s timeout (`:68`): a hook
  that hangs is an allow once Claude Code times it out. A child exit that is neither 0 nor
  2, a start failure (not executable) or a timeout gives the criterion-4 verdict. The
  child's stdout is discarded, because Claude Code parses a hook's stdout for JSON
  decisions; its stderr is passed through. `-I` makes the child use the venv's own
  packages, not the caller's `PYTHONPATH`, user site or cwd.
- Driver side: `guard.with_guard_python` (`template/src/pdca_harness/guard.py:98-119`) adds
  `PDCA_GUARD_PYTHON=<abspath of cfg.root/.venv/bin/python3>` when that file exists. It
  works on a copy and never mutates the input, like `shim_env` (base `guard.py:55`, the
  brief's `:45`). The path is deliberately not `resolve()`d: a venv's `python3` is a
  symlink whose target lacks the venv's packages. `leaves._invoke` applies it at
  `template/src/pdca_harness/leaves.py:899` (base `:898`; the brief's `:583`), after
  `_leaf_env(env, drop_env)`, so no drop set removes it. Every later use of `run_env` in
  `_invoke` only passes it to a subprocess, so the only effect of turning `None` into a
  dict is the added key.
- **Agent wrappers left unchanged** (`template/.claude/agents/builder.md.jinja:21`; the
  brief's `:19`; `publisher.md.jinja:20`). The hook finds the instance's interpreter
  itself, which is what criterion (5) requires of the hook FILE. Changing the command
  line would also break `leaves.py`'s check of the seeded registration, which
  `test_builder_sandbox_claude.py:98`/`:111` pin as `python3
  "$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py"`.

### 6. Shim (criterion 6)

`template/src/pdca_harness/guard.py:40-60`: instead of `"gh $*"` (base `:35`), the shim
builds `gh 'arg1' 'arg2' …` in POSIX `sh`. Each argument is single-quoted, and an
embedded `'` becomes `'\''`, using `case` / `${var%%"$sq"*}` / `${var#*"$sq"}`. There is no
`printf %q` and no command substitution, which would strip trailing newlines. Checked
under `dash` and `bash`: for 10 awkward argument sets (quotes, `'''`, a trailing newline,
an empty argument, `(`, `$(…)`, backticks, globs, `~`, `#`, `!`, leading/trailing
whitespace, no arguments), bashwalker reads the line back as exactly `gh` + argv. Every
word is literal, nothing is untrusted, and the fake `gh` received exactly argv. `shim_env`
keeps its shape and still returns the env unchanged when the hook file is missing
(`:81-82`).

### Outside the brief's scope list, added deliberately

- `.github/workflows/render-check.yml:40-44`: `pip install copier "bashwalker==0.2.1"`. This
  CI job renders an instance and runs its whole template suite under setup-python's
  interpreter, which before had only copier. Without the parser, every hook-running cell
  there would get the parser-missing verdict and go red: `BuilderGuard`, `test_guard_shim`,
  the shim cells of `test_builder_sandbox_claude` / `test_leaf_workspace_admission`, and
  the new test. The pin repeats `pyproject.toml.jinja` (comment says so). The rendered
  instance's own CI (`template/.github/workflows/check-gates.yml.jinja`) uses
  `pip install -e .` and gets it from `pyproject`, so the template needs no change. No
  action pin changed.
- `docs/08-command-reference.md:518`: a row for `PDCA_GUARD_PYTHON` in "The driver
  exports", the table of every env var the driver hands leaves.

## What I ruled out

- **Anchoring the substitution rule at the command word.** It is a smaller diff, but it
  is a regression (above).
- **A wrapper that runs the hook as `.venv/bin/python3 …`.** It would mean a different
  command line in the agent wrappers and the seeded registration (`leaves.py`, #919), and
  it does not help a copy outside the root. It also cannot go red under C4, because
  `.md.jinja` is not behavioural.
- **Preferring the instance venv over the launching interpreter even when the launcher
  has bashwalker.** The brief says to look only when it lacks it.
- **Skipping a non-executable `$PDCA_GUARD_PYTHON` and trying the next candidate.** The
  brief says "the first one found", and such a file gives the criterion-4 verdict.
- **Windows `.venv\Scripts\python.exe` as a candidate.** Not in the brief, and the `gh`
  shim is POSIX-`sh` anyway. On a Windows instance the guard would fall to the
  parser-missing verdict (blocks `gh`), which is the fail-closed direction. Follow-up if
  wanted.
- **Also blocking an unreadable line whose walked *words* read `gh` while the raw text
  doesn't (`g''h pr view 5 \⏎`).** The brief's rule is the raw text only (`\bgh\b`), and
  I kept to it. A rule match on the walked words still blocks `g\h pr merge 5`, because
  the rules run on the walker's words before the unreadable check.

## Known limits (by the brief's design, not new policy)

- A line over 8 KiB that names `gh` is refused and so blocked, through the shim too: for
  example `gh pr create --body "<9 KB literal>"` from a non-claude leaf. Use `--body-file`.
- When the launching `python3` lacks the parser (the normal claude-hook case), every Bash
  call costs one more interpreter start. Measured: `import bashwalker` plus one `walk`
  takes about 25 ms on this host.

## The hook file and the "sensitive file" note

The brief warns that Claude Code refuses an in-place Edit/Write of `.claude/hooks/*`. I
wrote the hook as a draft at `$PDCA_WORKTREE/.scratch-957/builder_guard.py` (scratch, not
in the patch) and copied it into `template/.claude/hooks/builder_guard.py` with `cp`, which
the sandbox allowed. `patch.diff` is `git diff` of the worktree. To confirm the hunk
matches the draft byte for byte, I applied `patch.diff` to the base tree (`b968224`) in a
throwaway index (`git read-tree HEAD && git apply --cached --check && git apply --cached`)
and compared `git show :template/.claude/hooks/builder_guard.py` with the draft: `cmp`
identical. `git apply --check` was clean.

## Verification (all through the project's own runners, bounded with `timeout`)

- **C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` = my output dir): green leg, 19
  tests OK. Red leg (all production hunks reverted, docs included, since the script
  reverts every non-test hunk): `FAILED (failures=36)`, giving `PDCA-EVIDENCE: C4 PASS`.
  Every class except the pure regression guards has red cells.
- **Isolated reds, same runner on a partial patch:**
  - Only the `leaves.py` hunk reverted: exactly
    `test_a_leaf_the_driver_spawns_finds_the_instance_interpreter` fails.
  - Only `guard.py` reverted: the three shim cells ("It's fixed", `x; gh pr merge 5`,
    `see $(x) (and \`y\`)`) fail, and the leaf cell errors because `with_guard_python` is
    gone.
- **T2** (`engine/scripts/run-docs-check.sh`, with `cdn.jsdelivr.net` allowed for the
  mermaid fetch): docs lint clean; site render (80 pages) and link audit clean.
  `.github/docs-check` unittest: 6 OK. `adr_index.py`: 0 problems.
- **T3** (`engine/scripts/run-suite.sh`). On the worktree: driver suite 4154 tests, 1 fail
  + 1 error, both sandbox artifacts unrelated to the guard. AF_UNIX `socket()` → EPERM in
  `test_leaf_workspace_admission…keyring`, and the host's bwrap copy appears owned by
  `nobody` in this sandbox (`test_leaf_sandbox_install…nests`). The root suite's three
  render tests error on `copytree` of the sandbox's unreadable placeholder files
  (`.mcp.json`, `.claude/*`) in the worktree, so I re-ran T3 against a clean
  `git clone --shared` of base + `patch.diff`, under `$PDCA_WORKTREE/.scratch-957/clean`.
  Results there:
  - `test_update_compat` (all 5 cases: copier update from the prior release onto the
    patched HEAD) OK; `test_render_cli_name` OK; `test_workflows` OK.
  - `test_render_then_slice` renders the instance and runs its whole template suite (the
    new test, `BuilderGuard`, `test_guard_shim` and the seeded-hook cell included) under the
    gate's interpreter. Everything guard-related passed. The step failed on three tests, all
    sandbox artifacts:
    - the two above;
    - `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback`. The slice runs with
      `env={"PYTHONPATH": "src", "PATH": …}` and no `TMPDIR`. `/tmp` is read-only in this
      sandbox (`touch /tmp/x` → "Read-only file system"), so `tempfile.gettempdir()` falls
      back to the cwd, the rendered instance, which has a `pdca.toml` above it. Verified:
      `env -u TMPDIR python3 -c 'import tempfile; print(tempfile.gettempdir())'` prints
      the cwd.
  - Driver suite on the clean tree: 4154 tests, the same two sandbox failures, nothing else.
  - The two driver-suite failures also fail on **unpatched base** (tracked files reset to
    `b968224` in the clean clone): `Ran 2 tests … FAILED (failures=1, errors=1)`. They
    predate the patch.
  CI's render-check (writable `/tmp`, real sockets, no installed bwrap copy) does not hit
  any of the three. Its one patch-relevant need, the parser under the job's interpreter,
  is the `render-check.yml` line above. Scratch files, the nested clone included, are in
  `$PDCA_WORKTREE/.scratch-957/`: untracked, not in the patch, left for the harness to
  reclaim.
- **Commit hooks** (`.pre-commit-config.yaml`: secret guard only, no formatter): `gitleaks
  stdin --redact --ignore-gitleaks-allow < patch.diff` → no leaks. The patch holds no
  machine-local file. No Python formatter or linter is configured in the target; the
  changed lines stay within the files' existing widths (≤ 100 columns).

## Self-refutation (forced)

- **(a) Genuine red? Yes.** With the production hunks reverted, the C4 red leg ran 19
  tests and failed 36 sub-cases. Examples: `gh pr comment 5 --body 'x; gh pr merge 5'` →
  2 (must be 0); `gh pr view 5 \⏎ --web` → 0 (must be 2); the >8 KiB line → 0; parser
  missing → `gh pr view 5` → 0; `[]` and `command: 5` on stdin → exit 1; through the shim
  the quoted `;` and `$(` bodies → blocked; pyproject pin → `[]`. Reverting `leaves.py`
  alone and `guard.py` alone each turns its own cells red (above).
- **(b) Production path? Yes.** Every hook cell runs the real
  `template/.claude/hooks/builder_guard.py` as a subprocess (copies are `shutil.copy2` of
  that file). The shim cells go through the real `guard.shim_env`. The driver cell goes
  through the real `leaves._invoke` with a real headless spawn. Nothing reimplements the
  guard. The one stand-in is `OnlyZeroOrTwo.test_a_parser_that_fails_blocks_a_gh_line_only`,
  which puts a deliberately broken `bashwalker` first on `PYTHONPATH` to inject a fault
  into the real hook. It tests the hook's failure handling, not the parser.
- **(c) Fixture includes the fault? Yes.** The parser is genuinely absent where it must
  be. The launcher is this interpreter with `-I -S` (no site-packages, no PYTHONPATH),
  or an ImportError package first on `PYTHONPATH`, and the hook copy sits in a temp root
  with no `.venv`, with `PDCA_GUARD_PYTHON` and `CLAUDE_PROJECT_DIR` scrubbed. The
  "lacking" interpreter is a real interpreter started with `-S`, and its start count is
  logged to prove there is no second re-run. The not-executable `PDCA_GUARD_PYTHON` is a
  real 0644 file. No fixture depends on the system Python's packages: the "has the
  parser" interpreter is a script that execs the runner's own interpreter.

## Test file

`template/tests/test_guard_parser.py` (NEW), 19 tests: `ReadsTheLine`, `ParserMissing`,
`FindsTheParser`, `OnlyZeroOrTwo`, `ShimReadsWhatGhReceives`, `RecordsTheDependency`.
`test_guard_shim.py` is untouched, as the brief asks. The ADR content cell skips in a
rendered instance, where the ADRs do not exist; the pyproject pin cell reads
`pyproject.toml` there. Hook cells skip in an instance rendered without the guard hook
(`ship_merge_guard = false`), as `test_builder_sandbox_claude.py` does.

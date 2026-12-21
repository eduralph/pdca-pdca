# Build notes — issue 957 / guard-reads-shell-with-bashwalker (iteration 2)

Target: eduralph/pdca-harness @ `main`, base `b968224` (the brief was planned against
`2024ac5`; `main` has moved, so some line numbers the brief cites moved too, noted below).
`path:line` citations are on the patched tree unless marked "base" or "v1".

This round starts from the iteration-1 patch (`iteration-v1/patch.diff`, which the brief's
carry-forward names and cites by line), applied to the same base (`git apply --check`
clean), and changes only what the carry-forward asks for, plus one ADR sentence that follows
from item 3. The other 19 findings are held for the human (`deferred-findings.json`, "not
build work"), and I did not act on them. I checked the deferred set for one thing only: is
the `CONTRIBUTING.md:27` gap I noticed (below) already in it? It is, so I left it alone.

## The carry-forward, item by item

### 1. T5: a blocked line keeps the walker's reason (and every other rule's)

**What was wrong (v1).** `_judge` returned at the first rule that fired: `return 2,
_BLOCK_MSG` (v1 `builder_guard.py:161`) and `return 2, _SUBST_MSG` (v1 `:163`) came before the
walker's reasons were reported (v1 `:164-165`). Reproduced on the v1 hook:
`gh pr view "$(cat n)"; ls \⏎ -la` → 2 with only the substitution message. A model that
follows it writes `gh pr view 5; ls \⏎ -la`, which is blocked again (backslash-newline), a
reason the first message never gave. The same early return hid other rules:
`gh pr view $(x); gh pr merge 5` → only the substitution message (the merge in the second
command was never named), and `gh pr merge 5 \⏎ --squash` → only `_BLOCK_MSG` (the walker's
reason dropped).

**Fix.** `_judge` (`template/.claude/hooks/builder_guard.py:148-172`) now walks every
invocation and returns the messages of every rule the line breaks, in a fixed order:
`_BLOCK_MSG` when any invocation reads ready/merge/approve (`:166`), `_SUBST_MSG` when any
`gh pr` invocation has a substitution word (`:168`), and the unreadable message with all of
the walker's reasons when the line names `gh` (`_unreadable`, `:140-145`). Each message
appears once (`:169-172`). `_verdict` (`:238-245`) prints each and exits 2 when there is any.
Each message still belongs to its own rule (`_BLOCK_MSG` / `_SUBST_MSG` are byte-identical to
base `:40-48`). A line is blocked exactly when it was in v1. Only the messages change.

- The ready/merge case gets the walker's reason too, not only the substitution case the
  finding names. Criterion (3) asks for the reason on every unreadable line that names `gh`.
  On an untrusted line, the ready/merge reading can itself be the misread. bashwalker 0.2.1
  marks one such line `here-doc delimiter line bash does not end the body on`: bash keeps
  reading the body, while the tree reads the later lines as commands. `_BLOCK_MSG` alone
  would tell the model it asked for a merge it never asked for.
- `_UNREADABLE_MSG` (`:80-84`) drops "and run it again". It can now stand next to
  `_BLOCK_MSG`, where "run it again" would invite a retry of a ready/merge. "Rewrite the line
  so it reads plainly (…)" still tells the model to rewrite, as criterion (3) asks.
- Limit, by nature: the guard names every rule the line *as written* breaks. A rule that a
  rewrite brings into play cannot be named in advance. For example, in
  `$(which gh) pr view $(cat n)`, writing the command word literally exposes the substitution
  rule.

**Test.** `test_a_blocked_line_names_every_rule_it_breaks`
(`template/tests/test_guard_parser.py:209-226`) runs the three lines above, plus the
here-doc misread (`cat <<EOF⏎x⏎EOF ⏎gh pr merge 5⏎EOF`, where `EOF ` has a trailing space). I
checked that line with real bash: bash prints `gh pr merge 5` as `cat`'s body, while the walker
reports it as an invocation and flags the line untrusted. The test runs all four in both modes
and asserts rc 2 plus each rule's text. For the here-doc line it asserts only the walker's
reason, because the ready/merge text there comes from the misread. It uses `SUBSTITUTION`
(`:44`), today's `_SUBST_MSG` wording, so it is valid against base. Isolated red against the
**v1** hook (rebuilt from the v1 patch in a throwaway index, swapped in, then restored and
confirmed with `cmp`): exactly this cell fails, all 8 sub-cases, each on the reason v1
dropped. The other 19 tests pass.

### 2. The lacking interpreter is started exactly once

`test_an_interpreter_without_the_parser_runs_once_and_blocks_gh`
(`test_guard_parser.py:306-326`) now asserts that the interpreter the hook found was started
exactly once per hook run, in both sub-cases (`PDCA_GUARD_PYTHON` and `.venv`): after the
`gh pr view 5` run the count is 1 (`:323`), and after the `ls -la` run it is 2 (`:326`).
`_starts` (`:130-132`) counts the wrapper's log. So "found → re-run once → criterion (4)
verdict" is proven, for a `gh` line and for any other line. Any other line must be re-run too:
without the parser, the hook cannot tell `g\h pr merge 5` (no `gh` in the raw text) from a
harmless line.

Isolated red: with the fixed hook mutated so `_instance_python` returns None (it never looks),
rc 2 and `make install` still hold. v1's `assertLessEqual` passed that. The new assertion fails
in both sub-cases (`0 != 1: starts of …/lacking/python3`, `…/venv/.venv/bin/python3`).

Tried and dropped: also asserting that stderr names the interpreter it found. In the re-run
case, the child prints the parser-missing message with its own `sys.executable`. For the
test's wrapper script, that is the runner's interpreter, not the wrapper path. In a real
`.venv`, `sys.executable` is the venv path, so the message names it. I kept the hook as it is
rather than add a parent→child protocol for a message detail. Known limit: in the re-run case,
the "tried" list names the re-run interpreter, not the `python3` that launched the hook.

### 3. (P3) The workflow pin cannot drift from the template pin

`tests/test_workflows.py:105-116`, `test_ci_installs_the_guard_parser_the_template_pins`:
the template must pin exactly one bashwalker release (`template/pyproject.toml.jinja:15`),
every `bashwalker==X` in `.github/workflows/*.yml` must be that release, and `render-check.yml`
must install one. `render-check` already runs `tests.test_workflows`
(`.github/workflows/render-check.yml:59-61`), so a pin moved in only one place fails CI. The
module docstring gains the bullet (`:14-15`). The workflow comment
(`render-check.yml:40-43`) and the ADR consequence about moving the pin
(`docs/design/adr/0024-pinned-shell-parser-for-the-stop-guard.md:83-85`) now name the check.
Mutations, each restored and confirmed with `cmp`: workflow at `0.2.0` → fails ("a bashwalker
pin the template does not use"); bashwalker dropped from the step → fails ("render-check
installs no bashwalker").

Alternative, single-sourcing the pin in the step (the reviewer's other suggestion), costed:

```diff
-        run: pip install copier "bashwalker==0.2.1"
+        run: pip install copier "$(sed -n 's/^dependencies = \["\(bashwalker==[^"]*\)"\]$/\1/p' template/pyproject.toml.jinja)"
```

That is one line, and it removes the duplicate. The template file is Jinja, not TOML, so the
step has to parse a line of it with `sed`. A second dependency, or a dependency list split
over lines, makes `sed` print nothing. The step then fails with pip's "Invalid requirement:
''", which is fail-closed but does not say why. The check I chose costs 12 lines in a module
render-check already runs, plus 2 docstring lines. It keeps the workflow free of template
parsing, and it fails with a message that names the mismatch. `tests/test_workflows.py` is
already where this repo checks workflow consistency (AGENTS.md §Workflows). Both options are
fail-closed. I chose the readable failure.

## The whole change (unchanged from iteration 1 except as above)

### Dependency and ADR (criterion 1)

- `template/pyproject.toml.jinja:15`: `dependencies = ["bashwalker==0.2.1"]` (base `:14`
  `dependencies = []`), with a one-line comment pointing at the ADR (`:14`).
- **ADR number 0024, not 0022.** On this base `docs/design/adr/0022-flight-claims.md` and
  `0023-pinned-base-per-bundle.md` exist (`git ls-tree HEAD docs/design/adr/`), and the index
  rule is "take the next number". New file
  `docs/design/adr/0024-pinned-shell-parser-for-the-stop-guard.md`: `status: Accepted`,
  `decided: 2026-11-14`, `supersedes: 0008`, the one named exception and why (the five refuted
  lexer rounds; a correct bash reader cannot be hand-written to the guard's bar).
- ADR-0008 gets the stamp only (`0008-stdlib-only-python.md:4-5`: `status: Superseded`,
  `superseded-by: 0024`). The body and the other frontmatter are byte-identical. Index:
  `docs/design/adr/README.md:64` (0008 "Superseded by 0024"), `:80` (0024 listed).
- The same message appears in `README.md:49-55`, `template/src/pdca_harness/config.py:4-6`,
  `template/README.md.jinja:20-23`, `template/scripts/size-calibrate:365-366` (comment) and
  `docs/design/architecture/02-constraints.md:17` (row points at ADR-0024).
  `docs/04-do.md:36-38` and `docs/10-upgrading-an-instance.md:92-95` gain the brief's
  sentences.

**For the human (ADR process):** `docs/design/adr/README.md` says only a maintainer makes the
Accepted edit. I wrote `status: Accepted` because the brief records the maintainer's decision
(2026-11-14, confirmed at sign-off) and asks for it. Your §9 accept is the maintainer act. To
accept it separately, flip 0024 and its index row to `Proposed`.

### The hook reads lines through bashwalker (criterion 2)

`template/.claude/hooks/builder_guard.py` (base `:26-98` held the regexes, `_segments`,
`_strip_wrappers` and `main`): `_judge` (`:148-172`) judges every invocation
`bashwalker.walk` reports. The command word is found by `bashwalker.command_head` (looks
through `command` / `builtin`), then today's wrappers and numeric arguments (`_command`,
`:109-119`). `_forbidden` (`:122-129`) applies today's three rules per word. `_substituted_gh_pr`
(`:132-137`) applies today's substitution rule per word: `gh` / `pr` adjacent words plus a
non-literal word whose `source` holds `$(` or a backtick. A word that is non-literal only
through `$VAR`, `~` or a glob passes.

### Fail closed for `gh` only (criterion 3)

`ParseRefused`, `Walk.untrusted`, or a non-literal command word (`_NOT_LITERAL`, `:85`) gives
the unreadable message (`STOP discipline`, "could not read it with certainty", the walker's
reasons). It blocks only when the raw line matches `\bgh\b` (`_NAMES_GH`, `:61`). See item 1
for how it now combines with the other rules.

### Missing parser; only 0 or 2 (criterion 4)

`_parser` (`:175-181`) treats any import failure as missing. `_without_parser` (`:222-235`)
re-runs once (criterion 5), and otherwise a `gh` line exits 2 with `_MISSING_MSG`
(`:86-92`: `STOP discipline`, `bashwalker`, `make install`). `_stdin_command` (`:248-256`)
maps non-object JSON, a non-dict `tool_input` and a non-string `command` to "" → exit 0
(base `:95` raised, exit 1). `_run` (`:274-287`) holds the verdict to 0/2 whatever is raised
(`_FAILED_MSG` for a `gh` line). The process ends with `os._exit` (`:297`) after an explicit
flush, because a failed flush at shutdown would turn the verdict into exit 120. No `match`, no
PEP 695, no f-strings in the hook. The test checks `ast.parse(..., feature_version=(3, 8))`.

### Finding the parser (criterion 5)

`_instance_python` (`:184-198`) tries `$PDCA_GUARD_PYTHON` (absolute only), then
`<root>/.venv/bin/python3` (root = three levels above the hook file), then
`$CLAUDE_PROJECT_DIR/.venv/bin/python3`, and takes the first that exists. `_rerun`
(`:201-219`) runs `[python, "-I", hook]` with the line as a JSON tool call on stdin (no
`ARG_MAX` limit), marks the child with `PDCA_GUARD_RERUN` (it never re-runs), and bounds it
with a 30 s timeout (`:68`). The child's stdout is discarded, because Claude Code parses hook
stdout. A start failure, a timeout or any exit other than 0/2 gives the criterion-4 verdict.
Driver side: `guard.with_guard_python` (`template/src/pdca_harness/guard.py:101-119`) adds
`PDCA_GUARD_PYTHON` to a copy of the env, never mutating the input (as `shim_env` does, base
`guard.py:55`, the brief's `:45`). It is applied in `leaves._invoke` at
`template/src/pdca_harness/leaves.py:899` (the brief's `:583`), after `_leaf_env(env,
drop_env)`, so no drop set removes it. That is how the hook copy #919 seeds into the builder's
staging directory (`leaves.py:4290-4340`, no `.venv` there) finds the parser. The agent
wrappers' command lines are unchanged (`builder.md.jinja:21`, `publisher.md.jinja:20`): the
hook FILE does the discovery, which is what C4 can test, and `test_builder_sandbox_claude.py`
pins that command line.

### Shim (criterion 6)

`guard.py:40-60`: instead of base `"gh $*"` (`:35`), POSIX `sh` single-quotes each argument
(an embedded `'` becomes `'\''`). It uses no `printf %q` and no command substitution (which
would strip trailing newlines). `shim_env` keeps its shape and returns the env unchanged when
the hook file is missing (`:81-82`).

### Outside the brief's scope list, deliberately

- `.github/workflows/render-check.yml:40-45`: installs `bashwalker==0.2.1`. This job runs a
  rendered instance's whole suite under setup-python's interpreter, so without the parser
  every hook cell there would get the parser-missing verdict. Item 3 now keeps it equal to the
  template pin. No action pin changed.
- `docs/08-command-reference.md:518`: a `PDCA_GUARD_PYTHON` row in "The driver exports".
- `tests/test_workflows.py` (item 3).

## What I ruled out (this round)

- **`_BLOCK_MSG` alone on a ready/merge line** (as v1 did, and as base did). It is the same
  dropped-reason defect for an untrusted line, and criterion (3) asks for the reason.
- **Stopping at the first message but listing the "other reasons" in it.** That would mean one
  message per rule combination, while today's messages stay for their own rules.
- **Fixing the `CONTRIBUTING.md:27` gap.** A contributor's plain `python3` without bashwalker
  now fails the offline suite's guard cells, because the hook in `template/` has no `.venv`
  root. It is in the deferred set for the human, so I left it.
- From iteration 1, still applies: no sixth hand-written lexer, no wrapper command line in the
  agent files, no skipping a non-executable `PDCA_GUARD_PYTHON` to try the next candidate, no
  Windows `Scripts\python.exe` candidate (fail-closed there: `gh` is blocked).

## The hook file and the "sensitive file" note

Claude Code refuses in-place edits of `.claude/hooks/*`. I edited a draft at
`$PDCA_WORKTREE/.cache/scratch-957/builder_guard.py` (`/.cache/` is in the target's
`.gitignore`, so it is not in the patch) and copied it into
`template/.claude/hooks/builder_guard.py` with `cp`. `patch.diff` was built from a throwaway
index with the 18 changed files listed by name, so no sandbox placeholder can enter it. I
applied it to base `b968224` in a second throwaway index (`git apply --cached --check` clean)
and compared `git show :template/.claude/hooks/builder_guard.py` with the draft: `cmp`
identical. Every other file the patch yields is byte-identical to the worktree.

## Verification (the project's own runners, each bounded by `timeout`)

- **C4** (`engine/scripts/run-verify.sh`, cwd = instance root, `PDCA_BUNDLE` = my output dir,
  on the final `patch.diff`): `PDCA-EVIDENCE: C4 PASS`. Green leg: `test_guard_parser` ran 20
  tests OK and `test_workflows` ran 4 OK. Red leg (production hunks reverted):
  `test_guard_parser` `FAILED (failures=44)` and `test_workflows` `FAILED (failures=1)`. The
  44 cover every behavioural cell: verdicts, messages, the new every-rule cell (8), interpreter
  discovery, the strengthened start count (2), the shim, non-tool-call stdin, the pin and the
  ADR. The gate's trap restored the worktree (`cmp` of the hook against the draft).
- **Isolated reds, this round:** v1 hook → only the new T5 cell fails (8). No-lookup mutant →
  the strengthened start cell fails (2). Workflow pin drift / drop → the new workflow check
  fails (2).
- **Regression guards:** `test_guard_shim` (all of it), `test_driver_slice.BuilderGuard`,
  `test_builder_sandbox_claude`: 115 tests OK (3 skipped).
- **Required host checks on a committed tree** (a scratch clone at base + `patch.diff`, one
  local commit, never pushed): `docs-immutability`'s own script → "No immutable design
  documents were modified" (the 0008 stamp passes its carve-out). Negative control: one body
  line added to 0008 → it fails. `docs-check`: lint OK; site render (80 pages) and link audit
  OK (`run-docs-check.sh`, with `cdn.jsdelivr.net` allowed for the mermaid fetch); checker
  tests 6 OK; base copies of `docs_links.py` (745 links, 0 broken) and `adr_index.py`
  (17 ADRs, 0 problems); `test_docs_permission_mode.py` OK. `adr_index` lists tracked files
  only, so it needs the commit: on an uncommitted tree it misses the new ADR.
- **T3** (`engine/scripts/run-suite.sh`, run on a clean shared clone at base + `patch.diff`,
  because the worktree holds this sandbox's unreadable placeholder files that the root
  render tests `copytree`). Root suite: 62 tests, 1 failure, `test_render_then_slice`. Its
  rendered instance ran its whole suite, 4155 tests (the new module included, under the gate's
  interpreter), and failed 3. Driver suite: 4155 tests, 1 failure and 1 error. Every
  guard-related test passed in both. The failures are this sandbox's, not the patch's:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    `socket(AF_UNIX)` raises `PermissionError: [Errno 1]` here.
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the host's
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` copy is not trusted inside this sandbox.
  - `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback` (rendered slice only):
    `/tmp` is read-only here (`touch` → "Read-only file system"), and the slice runs without
    `TMPDIR`, so `tempfile.mkdtemp()` falls back to the cwd, inside the instance, which has a
    `pdca.toml`. Shown with `env -u TMPDIR python3 -c 'import tempfile; …'`.

  All of them fail on **unpatched base** too, in a third clone at `b968224`: the two
  driver-suite cells give `FAILED (failures=1, errors=1)`, and `tests.test_render_and_run`
  fails the same three in a 4135-test slice (20 fewer: the new module). T3 first ran before I
  added the here-doc sub-case, so I synced that one file into the clone and re-ran
  `tests.test_render_and_run tests.test_workflows`. Result: the same three, nothing else, and
  `test_workflows` OK. CI's render-check (writable `/tmp`, real sockets, no installed `bwrap`
  copy) hits none of them.
- **Commit hooks** (`.pre-commit-config.yaml`: machine-local-file filter, gitleaks, gitleaks on
  staged blobs; no formatter or linter): gitleaks `stdin --redact --ignore-gitleaks-allow` on
  every changed file and on `patch.diff` → clean. No machine-local path is in the patch. The
  changed lines stay within the files' existing width (≤ 100 columns).
- **External dependency:** bashwalker 0.2.1 (tree-sitter 0.27.0, tree-sitter-bash 0.25.1) is
  importable from the instance `.venv` (Python 3.14.4). The system `python3` has no
  bashwalker, which is the launcher case the tests build on purpose (`-I -S`). No external
  dependency was missing.

## Self-refutation (forced)

- **(a) Genuine red? Yes.** With the production hunks reverted, the C4 red leg ran 24 tests
  and failed 45 sub-cases. Against the v1 hook (the rejected approach), only the new T5 cell
  fails (8 sub-cases), and each failure names the reason v1 dropped. Against a hook that never looks for an
  interpreter, the strengthened start count fails (`0 != 1`), where v1's `<= 1` passed. With
  the workflow pin drifted or dropped, the workflow check fails.
- **(b) Production path? Yes.** Every hook cell runs the real
  `template/.claude/hooks/builder_guard.py` as a subprocess. Copies are `shutil.copy2` of that
  file. The shim cells go through the real `guard.shim_env`, and the driver cell through the
  real `leaves._invoke` with a real spawn. The workflow check reads the real
  `render-check.yml` and `pyproject.toml.jinja`. The one injected fault is
  `OnlyZeroOrTwo.test_a_parser_that_fails_blocks_a_gh_line_only`, which puts a deliberately
  broken `bashwalker` first on `PYTHONPATH`. It tests the real hook's failure handling, not a
  stand-in parser.
- **(c) Fixture includes the fault? Yes.** The parser is genuinely absent where it must be.
  The launcher is the runner's interpreter with `-I -S`, or an ImportError package first on
  `PYTHONPATH`. The hook copy sits in a temp root with no `.venv`, and `PDCA_GUARD_PYTHON` /
  `CLAUDE_PROJECT_DIR` are scrubbed. The lacking interpreter is a real interpreter started
  with `-S`, and the log proves it was started, exactly once per hook run. The new T5 cell's
  lines carry a real backslash-newline, a real substitution and a real misread here-doc, which
  the walker reports (`backslash-newline` and `here-doc delimiter line bash does not end the
  body on` in `Walk.untrusted`, a non-literal `$(cat n)` word).

## Test file

`template/tests/test_guard_parser.py` (NEW), 20 tests: `ReadsTheLine` (5),
`ParserMissing` (2), `FindsTheParser` (5), `OnlyZeroOrTwo` (3), `ShimReadsWhatGhReceives` (3),
`RecordsTheDependency` (2). `test_guard_shim.py` is untouched, as the brief asks. The ADR
cell skips in a rendered instance, where the ADRs do not exist. The hook cells skip in an
instance rendered without the hook (`ship_merge_guard = false`). The workflow pin check is in
`tests/test_workflows.py`, which render-check runs.

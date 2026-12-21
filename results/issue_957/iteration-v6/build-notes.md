# Build notes — #957 `guard-loads-pinned-bashwalker` (Do, after the iteration-5 carry-forward)

Target: `eduralph/pdca-harness @ main`, base `b968224` (the worktree's HEAD). A `path:line`
below is on the patched tree; "main `:N`" is on `b968224`. I did not read `iteration-v5/`:
the carry-forward block in the brief is all I used from the previous attempt.

## What the patch does, by criterion

**(1) Dependency + ADR.**
- `template/pyproject.toml.jinja:14` → `dependencies = ["bashwalker==0.2.1"]`.
- New `docs/design/adr/0024-one-pinned-shell-reader.md`. Its frontmatter follows the shape of
  `0021-bug-track-runner.md:1-9`: `created`, `type: adr`, `status: Accepted`,
  `decided: 2026-11-14`, `supersedes: 0008`, tags.
  - Context: ADR-0008, the regex reader's misreads both ways, the five refuted #898 rounds,
    the bashwalker 0.2.1 facts, and exit ≠ 2 = allow.
  - Decision: one named exception; the hook is the only reader (the driver uses find_spec,
    never imports); no verdict without the parser; rules unchanged here, #898 switches to
    `walk()`.
  - Consequences: `make install` is required, and the guard costs one more interpreter
    start per Bash call when the launching Python lacks the parser. It also covers the skip
    rule, the render-check pin, and what ADR-0008 still holds.
- ADR-0008 gets the stamp only (`docs/design/adr/0008-stdlib-only-python.md:4-5`:
  `status: Superseded` + a new `superseded-by: 0024` line). Body and every other frontmatter
  line are byte-identical. `docs-immutability.yml:180-186` canonicalises by removing exactly
  the `status:`/`superseded-by:` lines.
- Index `docs/design/adr/README.md:64` → `Superseded by 0024`; new row `:80`.
  `adr_index.check()` returns `[]` with the new file counted as tracked. Run plain, the
  script reports 2 problems, only because it reads `git ls-files` and the ADR is untracked
  in the worktree until commit. `docs_links.py` is the same: 0 broken with it counted,
  2 without.
- The stdlib-only statements the brief lists are updated:
  - `README.md:48-53`
  - `template/src/pdca_harness/config.py:4-6`
  - `template/README.md.jinja:20-22`
  - `template/scripts/size-calibrate:365-366`
  - `docs/design/architecture/02-constraints.md:17` (cites ADR-0024)
  - `docs/design/proposals/draft/0009-installable-package.md:329-335` (cites ADR-0024 and
    the one pin; the proposal is `status: draft`, so it is editable)

**(2)–(4), (6): the hook** `template/.claude/hooks/builder_guard.py`.
- **Rules are untouched.** `BLOCKED` … `_SUBST_MSG` are at `:46-68`, and `_segments`,
  `_strip_wrappers`, `block_reason` at `:91-114` (main `:26-74`). A non-child block is still
  `print(reason, file=sys.stderr)`, at `:125-127` (main `:77-82`).
- **Docstring** `:19-34`: how the hook finds its parser (scope item 5).
- **`main`** `:229-250`:
  1. Read the command first, with `_command` `:206-226`.
  2. Then `_parser_problem` `:142-151`: `import bashwalker` inside
     `warnings.catch_warnings`, `except BaseException`, and both `walk` and `ParseRefused`
     required.
  3. Loaded → verdict by today's rules. A child without the parser → no-parser verdict
     (a child never re-runs). Otherwise → `_rerun`.
- **`_rerun`** `:169-203`:
  - A non-empty relative `PDCA_GUARD_PYTHON` gives the criterion (3) block, says "absolute",
    and starts nothing (`:174-176`).
  - Otherwise it takes `PDCA_GUARD_PYTHON` or `_venv_python` `:154-166`. That searches the
    root from the hook's own path, then `$CLAUDE_PROJECT_DIR`; in each, `.venv/bin/python3`
    then `.venv/Scripts/python.exe`, using `os.path.exists`.
  - It starts that candidate once: `[python, "-I", hook, "--child"]`, the command as ASCII
    JSON on stdin, `communicate(timeout=30)`.
  - The child's exit and stderr count only if rc ∈ {0, 2} AND the child printed the marker
    line (`:198-201`). Anything else gives `_no_parser` with the reason (`:202-203`).
- **`_no_parser`** `:131-139`: a `\bgh\b` line → 2 with `_NO_PARSER_MSG` (`:73-80`); any
  other line → 0.
  - The message has `STOP discipline`, `bashwalker`, `make install`, `scripts/install.ps1`
    and `PDCA_GUARD_PYTHON`.
  - It says the re-run is isolated (`-I`), so it reads no user site-packages and no
    PYTHONPATH. It therefore does not suggest a fix that the isolation defeats (no
    `pip install --user`, no PYTHONPATH).
- **(6)** No exit other than 0 or 2:
  - `_command` returns "" for a non-object, a non-object `tool_input`, or a non-string
    `command`, so these exit 0. Main `:95` exits 1 on `[]`.
  - `main` catches `BaseException` and judges as with no parser. Before a command is read,
    there is nothing to judge, so it exits 0, as for unparseable input.
  - `_exit` `:253-261` flushes inside try/except and calls `os._exit`. Main exits **120**
    when the stderr flush fails at shutdown. I measured it: main's hook with stderr opened
    read-only on `gh pr merge 5` → 120, which Claude Code reads as allow. Cell
    `ExitCodes.test_a_block_that_cannot_be_written_still_exits_2`.
- The file is 3.8 syntax (`ast.parse(..., feature_version=(3, 8))` cell). Runtime APIs
  used: `subprocess.Popen/communicate(timeout)`, `warnings`, `os._exit`; all are in 3.3+.

**(5): the driver** `template/src/pdca_harness/leaves.py`.
- `GUARD_PYTHON_ENV` `:815`.
- `_guard_parser_found` `:818-826`: `lru_cache`, `find_spec`; any `Exception` is a miss.
- `_with_guard_python` `:829-842`. It mirrors `_with_sandbox_bin` `:794-808`: returns a
  copy, never mutates its input, and keeps None as None when it adds nothing. A `drop`
  that names the key wins, a non-empty value is kept, and an empty one is replaced.
- `_spawn_env` `:845-853` = `_leaf_env` (`:702`) → guard → sandbox-bin.
- `_invoke` `:944` (the peer callsite, main `:898`) and the publisher pre-flight `:8006`
  (main `:7959`) both call `_spawn_env`. So
  `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` keeps its invariant:
  git's version is asked with exactly the env the leaf gets.
- `_GUARD_COMMAND` (`:3639`, main `:3593`) is untouched.

**(7): the shim.** `guard.py` is untouched. The shim runs the hook with `sys.executable`
(`guard.py:63`), so a shim call blocks exactly when the hook does. `Shim` cells cover it,
with and without the parser, and with the hook file missing.

**(8): contributors and CI.**
- Skip guards in four files (audit below; the fourth, `test_builder_sandbox_claude.py`, is
  one the brief did not list): one shared helper, `require_bashwalker`, at
  `test_guard_parser.py:150`. It
  checks the in-process import (with `walk`/`ParseRefused`) AND `sys.executable -I` (as the
  re-run does). Other files load it with `importlib.util.spec_from_file_location`, the
  pattern of `test_flow_bundle_base_holds.py:66-69`. No assertion changed; block cells stay
  unconditional.
- `AGENTS.md:39-41` and `CONTRIBUTING.md:28-29`: one sentence each.
- `.github/workflows/render-check.yml:40-44`: `pip install copier bashwalker==0.2.1`.
- `tests/test_workflows.py:103-115`: the workflow's pin equals the template's.

## The iteration-5 carry-forward, item by item

1. **C5, the command must survive the isolated retry.** The parent now re-serialises the
   string it already decoded as ASCII JSON (`json.dumps`, `ensure_ascii=True`) on the child's
   stdin. The child decodes stdin as ASCII (`:214`). Choice and alternatives are below.
   `SameCommandThroughTheReRun` runs six inputs, each once judged directly and once through
   a re-run, and asserts the same `(rc, stderr bytes)`: UTF-16-LE (merge → 2), UTF-16-LE read
   as UTF-8, a NUL, a lone surrogate, UTF-8 read as Latin-1, and a block text Latin-1
   cannot write. Mutant H2 (stdin bytes forwarded verbatim) is killed.
2. **T3, live confined Claude launch.** Not possible here; see NEEDS-HUMAN below.
3. **No test for an exit-0 child without the marker.** Covered by
   `InterpreterUnusable.test_a_run_that_does_not_say_it_loaded_the_parser_gives_no_verdict`
   (`test_guard_parser.py:456`). Its candidate bodies `exit 0`, `exit 2` (with its own
   stderr, asserted not relayed), `exit 1` and a Python without the parser (`-S`) are each
   run on `gh pr merge 5` (no-parser block) and on `ls -la` (0, ""). Your exact mutant
   (`rc == 0 or (rc == 2 and marker)`) is H1b and is killed, as is H1 (marker dropped).
4. **No test for the probe miss.**
   `DriverEnv.test_a_probe_that_misses_or_raises_adds_nothing` (`:730`) runs a fresh
   interpreter whose `importlib.util.find_spec("bashwalker")` returns None, or raises. It
   drives the real `leaves._invoke` twice and records the env handed to
   `progress.run_with_heartbeat`. It asserts the stub leaf saw `<unset>`, that the env
   handed over was None both times (None stays None), and that the probe was asked once.
   Iteration 5's mutant ("no probe, always `sys.executable`") is D7 and is killed, as are
   D1 (a miss still copies the env), D2 (not cached) and D6 (a raising probe propagates).
   - The cell drives the real spawn boundary instead of calling `leaves._spawn_env`
     directly, so it imports no symbol #957 adds. With the fix reverted it fails on its
     assertions, not with an `AttributeError`.
5. **Codex `PROBE_GH` cells were vacuous without bashwalker.** Each codex subtest now calls
   `require_bashwalker(self)`, at `test_leaf_workspace_admission.py:1205` and `:1234`. The
   claude subtests and the rest of each cell are unchanged.
6. **The `LaunchPath` pre-set hides None-stays-None.** The pre-set stays, and the contract
   is now tested directly (item 4). Reasons in "Rejected alternatives".

## Decisions

**Parent → child channel.** The brief lets Do choose between the parent's stdin bytes
forwarded verbatim and `--command <command>`. I chose a third form: the decoded `str`,
re-serialised as ASCII JSON. Why:
- *Verbatim bytes*: the child is `-I`, which ignores `PYTHONIOENCODING` and `PYTHONUTF8`.
  It can therefore decode the same bytes differently from the parent; that was iteration 5's
  UTF-16-LE finding. Measured: mutant H2 fails `SameCommandThroughTheReRun` in 2 subtests,
  "UTF-16-LE, read as UTF-16-LE" and "UTF-8 read as Latin-1".
- *`--command <command>`*: argv cannot carry a NUL. `Popen` raises
  `ValueError: embedded null byte`, which would give the no-parser verdict where the
  parent's rules give 2 with BLOCK, so stderr would differ. Argv also goes through each
  interpreter's filesystem encoding with surrogateescape. A lone surrogate, or a parent in
  UTF-8 mode with a child that is not, does not round-trip.
- *ASCII JSON* escapes every non-ASCII code point, NUL and lone surrogates (`\ud800`), so
  the child judges the identical `str`.
- *stderr relay*: the child writes its reason as UTF-8 bytes with no newline translation
  (`:120-124`). The parent decodes them and writes through its own text `sys.stderr`
  (`:199-200`), so the encoding, error handler and newline translation are the parent's,
  as if it had judged. The Latin-1 cell shows `—` coming out as `\u2014` both ways.

**The marker** (`_LOADED`, `:87`). Only a child that imported bashwalker prints it, and it
prints it before judging (`:240-242`). A `PDCA_GUARD_PYTHON` that is not this file in a
Python with bashwalker (`/bin/true`, a Python 2 that prints usage and exits 2, a wrapper)
cannot produce it, so its exit code is no verdict.

**The 30 s bound** (`:86`). It is under Claude Code's 60 s default, with headroom for the
parent's own (unbounded) import and the start. On timeout the child is killed and not
waited for: a Windows venv launcher's grandchild can hold the pipes, and a wait would hang.
`os._exit` follows straight away. The hang cell asserts the hook finishes in under 60 s.
Measured: the hook against an `exec sleep 600` candidate returned 2 after 30.03 s, and the
killed child left no process behind. Mutant H5 (75 s) is killed.

**Search for every non-empty command, not only `\bgh\b` lines.** Criterion (3) says the
hook gives a verdict only after the import has succeeded in the process that judges. I keep
that literally, so `ls -la` is also re-run when the launching Python lacks the parser.

**`_spawn_env`.** It is shared by `_invoke` and the publisher's git pre-flight. Without it,
the pre-flight's env (main `:7959`, `_with_sandbox_bin(_leaf_env(…))`) would differ from the
spawned leaf's by the new key, and its parity test would fail. One composition keeps the
"asked with the environment the leaf gets" invariant by construction.

**The hook file was written in place.** The brief warns that Claude Code refuses
`.claude/hooks/*` edits in headless sessions, and offers the scratch-file route. Here the
Write tool wrote `template/.claude/hooks/builder_guard.py` directly in the worktree. The hook
hunk in `patch.diff` is a plain `git diff` like the rest.

## Rejected alternatives (with cost)

- **Allow lines without `\bgh\b` without searching.**
  - Saving: one interpreter start per non-`gh` Bash call, only when the launching Python
    lacks the parser. Measured here, median of 20 runs (`--command "ls -la"`, this host,
    Python 3.14.4):
    - the venv Python judging directly: 24.1 ms;
    - the system `python3` re-running into the root `.venv`: 35.8 ms;
    - the system `python3` with nothing in reach (an immediate allow): 11.9 ms.

    So the alternative would save about 24 ms per non-`gh` call (35.8 → 11.9). A `gh` line
    costs the same either way, because it must be judged with the parser.
    (`.pdca-scratch/latency.py` in the worktree; scratch, not in the patch.)
  - Diff sketch: +2 lines in `main` (`if not _GH_WORD.search(command): return 0` before the
    import).
  - Why rejected: it hands out a verdict (allow) without the parser, against criterion (3)'s
    letter. It is only correct while every rule needs `gh` in the text, and that stops
    holding when #898 reads through `walk()` or #962 adds `git` rules.
- **Fix `LaunchPath` by patching `leaves._guard_parser_found`.**
  - Diff sketch: +3 lines in `test_leaf_sandbox_install.py` setUp
    (`mock.patch.object(leaves, "_guard_parser_found", …)`).
  - Why rejected: it reaches a symbol #957 adds from a test file the C4 red leg keeps. With
    production reverted, every `LaunchPath` test (10 methods) would then error in `setUp`
    with `AttributeError`, a red for the wrong reason. Without any fixture change, 17 of
    their subtests failed under the venv on `run_env must stay None`. What I did instead:
    set `PDCA_GUARD_PYTHON` in `os.environ`
    (+6 lines, `test_leaf_sandbox_install.py:918-923`). The guard rule then keeps the env as
    given on any host and on both legs, and the PATH rule alone decides, as the cells
    intend. Their assertions are unchanged.
- **Probe inside `_invoke` without a cache.** The brief requires at most once per process,
  so this was never an option. D2 shows the cell catches it.

## Skip-guard audit (criterion 8)

Guarded cells; the assertions are the same, at most reordered so the block assertions stay
unconditional:
- `test_guard_shim.py`:
  - `CommandMode.test_allows_draft_and_reads`: guard at `:63`.
  - `ShimEnv.test_shim_blocks_ready_and_passes_draft_through`: guard at `:106`, after its
    block assertions (main `:91-94`) and before the draft (main `:96-98`).
  - `DoBuildWiring.test_generic_builder_gets_the_shim`: guard at `:177`. The `ready-rc=2`
    and `assertNotIn("pr ready")` assertions are above it; `draft-rc=0` and
    `pr create --draft` (main `:164`, `:167`) are below it.
- `test_driver_slice.py:2669`: `BuilderGuard.test_allows_push_and_draft_pr`. `git push`
  → 0 stays unconditional; `gh pr create --draft --fill` (main `:2660`) is behind the
  guard.
- `test_leaf_workspace_admission.py`: the codex subtests of
  `test_publisher_gh_finds_no_login_in_the_operators_hosts_yml` (main `:1175`; guard `:1205`)
  and `…_os_keyring_either` (main `:1201`; guard `:1234`).
- `test_builder_sandbox_claude.py`, which the brief did not list:
  `ItRunsInItsOutputDirectory.test_a_cwd_discovery_family_with_a_stop_hook_of_its_own_gets_the_gh_shim`
  (main `:596`). A real builder process runs `gh pr create --draft` through the shim and
  asserts `draft-rc=0` (main `:637-638`). The full suite under the system `python3` found it:
  3 subtests failed with `draft-rc=2` and the no-parser reason. The guard is at `:651`, after
  the block assertions and the one-line `ran unconfined` checks, which I moved above it
  unchanged so they stay unconditional; only the two draft assertions follow it. The same
  file's `test_the_guard_is_seeded_and_its_registration_resolves_there` (main `:1010`) needs
  no guard: it is a block cell. `GUARD_BLOCK` is the prefix
  "Blocked by the builder STOP discipline", which the no-parser message also starts with, and
  its `ls` → 0 holds either way.
- Also audited: `test_publish_slice.py` (`:1078`) and `test_gate_input_integrity.py`
  (`:923`) mock `shim_env`; `test_leaf_sandbox_install.py:1041-1072` builds a shim with an
  empty hook and runs no `gh`; `test_families.py` and `test_do_confine.py` only read profile
  flags and text.

Audited and left alone in `test_leaf_workspace_admission.py`. The leaf calls `gh` only
under `PROBE_GH` (`_LEAF_SCRIPT`, main `:607-613`).
- The other `_with_gh_shim()` users (main `:1142`, `:1157`, `:1232`, `:1352`, `:1383`,
  `:1403`, `:1436`, `:1469`, `:1525`) never set `PROBE_GH`.
- `PublisherLeafCopy._with_gh_shim` (main `:1828`): its copy script makes no `gh` call.
- `test_the_driver_still_pushes_and_opens_the_pr_after_a_scrubbed_leaf` (main `:1583`)
  sets `PROBE_GH` but runs the claude family, which gets no shim. Its `gh` is a stand-in on
  PATH, not the hook.

## Forced refutation

**(a) Genuine red? Yes.** I reverted the fix exactly as C4's red leg does, in a scratch copy
(`.pdca-scratch/c4`): a `git archive HEAD`, the whole `patch.diff` applied, then
`git apply -R --exclude=tests/* --exclude=template/tests/*` (prefixed for `--directory`).
That leaves main's hook, `leaves.py`, pyproject, docs, ADR and workflow, with every test
kept. Then I ran each touched module as `run-verify.sh:183-192` does, under the gate's
interpreter (the instance `.venv`, bashwalker 0.2.1):
- `tests.test_guard_parser` → `Ran 34 … FAILED (failures=100)`, no `_FailedTest`. Every cell
  that fails does so on an assertion; the module loads, because it imports nothing #957 adds.
- `tests.test_workflows` → the pin cell fails (render-check and the template pin are both
  reverted).
- `test_builder_sandbox_claude`, `test_driver_slice` and `test_guard_shim` → OK.
  `test_leaf_sandbox_install` and `test_leaf_workspace_admission` → only the two sandbox
  failures below, the same as on the green leg.
- So by `run-verify.sh`'s table: rc ≠ 0, ran > 0, no load failure → the genuine red.
- The cells that pass on main are the invariants meant to pass there: unchanged verdicts
  with the parser, `Shim.test_with_the_parser`, the 3.8 syntax cell, and two DriverEnv
  precedence cells (main never adds the key, so a kept or dropped key holds trivially).
- Under the system `python3`, which has no bashwalker, the same file on a main extract →
  `Ran 34 … FAILED (failures=53, errors=1, skipped=10)`. It is red even without the
  parser. The error is the pin cell: that earlier extract had no `pyproject.toml.jinja`.
- Main's own failures, verified by reason:
  - `[]`, `"x"`, `{"tool_input":{"command":5}}` and `{"tool_input":"gh pr merge 5"}` → 1.
  - Unwritable stderr → 120.
  - `gh pr view 5` with no parser → 0.
  - A lacking `PDCA_GUARD_PYTHON` is started 0 times (must be 1).
  - The leaf sees `<unset>` where the hit makes it the driver's Python.
- 16 single-point mutants of the fix, each run against the cells meant to catch it, are all
  killed (`.pdca-scratch/mutants.py`):

  | Mutant | Cells failing |
  |---|---|
  | H1 marker dropped | 4 |
  | H1b iteration-5 mutant | 2 |
  | H2 verbatim stdin | 2 |
  | H3 a failing `PDCA_GUARD_PYTHON` falls back to `.venv` | 2 |
  | H4 re-run not `-I` | 32 |
  | H5 bound 75 s | 1 |
  | H6 a candidate started for a non-tool-call | 4 |
  | H7 `sys.exit` (120) | 4 |
  | H8 no-parser rule allows | 8 |
  | D1 a miss copies the env | 2 |
  | D2 no cache | 3 |
  | D3 drop undone | 1 |
  | D4 empty value kept | 1 |
  | D5 the driver imports bashwalker | 1 |
  | D6 a raising probe propagates | 1 |
  | D7 no probe | 2 |

**(b) Production path? Yes.**
- Every hook cell runs the real `template/.claude/hooks/builder_guard.py` as a subprocess
  of `sys.executable`, in both protocols. The interpreter-search cells run a byte copy
  (`shutil.copy2`) placed in a temp instance root, because the root is derived from the
  hook's own path.
- `DriverEnv` runs the real `leaves._invoke` → `_spawn_env` → `progress.run_with_heartbeat`
  → a real stub-leaf process that writes the env it sees. Only `find_spec("bashwalker")` is
  answered, for hit, miss and raise; the "real" cell answers nothing.
- `Shim` uses the real `guard.shim_env`, a real `sh` and a fake `gh` binary that records
  each call.

**(c) Fixture includes the fault? Yes.**
- "Lacks the parser" is a real, unusable `bashwalker` package first on the launching
  Python's path, in three forms: raises `ImportError`, raises `OSError`, has no `walk`.
- Candidates that lack it are this interpreter run with `-S`, a real Python whose import
  fails.
- The failure candidates are real too: `exit 0`, `exit 2` with its own stderr, `exit 1`,
  `exec sleep 600`, a 0644 file, a path that is not there, a dangling `.venv` symlink, and a
  relative value.
- The probe's miss and raise are injected at `find_spec` itself, in a fresh interpreter.
- The "has it" side is the real bashwalker 0.2.1. Those cells skip, naming it, only where
  the interpreter cannot import it.

## Test runs

All runs use the C4/T3 form (`cd template && PYTHONPATH=src <py> -m unittest …`) under
`timeout`. Venv = `pdca-pdca/.venv/bin/python3` (3.14.4, bashwalker 0.2.1). System =
`/usr/bin/python3` (3.14.4, no bashwalker).

- `tests.test_guard_parser`:
  - venv: `Ran 34 … OK` (34.6 s; ≈30 s of it is the hang cell).
  - system: `Ran 34 … OK (skipped=11)`. The skips are the parser cells, each naming
    bashwalker and how to get it; every other cell runs, so the file is never all skips.
- `tests.test_guard_shim` and `tests.test_driver_slice.BuilderGuard`: venv `Ran 10 … OK`;
  system `OK (skipped=4)`.
- `tests.test_leaf_workspace_admission` and `tests.test_leaf_sandbox_install`: venv
  `Ran 122`, system `Ran 122` with `skipped=1` (the codex hosts.yml subtest). Both show the
  same 1 failure and 1 error, the pre-existing sandbox failures below.
- Full `template/tests` with the patch, venv: `Ran 4169 … FAILED (failures=1, errors=1,
  skipped=19)`. Only the two pre-existing sandbox failures.
- Full `template/tests` on main, venv (baseline): `Ran 4135 … FAILED (failures=1,
  errors=1, skipped=19)`. The same two sandbox failures. The patch adds exactly the 34 new
  cells (4169 − 4135) and no skip under the venv.
- Full `template/tests` with the patch, system: `Ran 4169 … FAILED (failures=1, errors=1,
  skipped=38)`. Only the two sandbox failures. Main's 19 skips plus 19 parser-dependent
  cells or subtests skipping, naming bashwalker: 11 in `test_guard_parser`, 3 in
  `test_guard_shim`, 1 in `test_driver_slice`, the codex hosts.yml subtest, and the 3
  `ItRunsInItsOutputDirectory` subtests. The keyring cell errors before its codex subtest.
  - An earlier run of this, before the `test_builder_sandbox_claude` guard, failed exactly
    those 3 subtests. That is how the fourth file was found.
- `tests.test_workflows`: `Ran 4 … OK`.
- Docs: `lint_docs.py` OK; `render_site.py --check` "link audit OK"; `adr_index.check()` →
  `[]`; `docs_links` 0 broken (new file counted as tracked); `.github/docs-check` unittest
  `Ran 6 … OK`.
- `git apply --check` of `patch.diff` on a pristine `git archive HEAD` → OK.
  `git apply --check -R` on the worktree → OK. `git diff --check` → clean.

**Pre-existing failures in this Do sandbox.** Both are identical on main's extract and come
from the sandbox, not the patch:
- `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests`: "…/sandbox-bin/bwrap
  exists but the leaf rule does not trust it". Inside this sandbox, root-owned files show as
  uid 65534.
- `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
  `PermissionError` creating an AF_UNIX socket.
- **For C4:** `run-verify.sh` runs every test module the patch touches, whole. That is
  seven: `test_guard_parser`, `test_guard_shim`, `test_driver_slice`,
  `test_builder_sandbox_claude`, `test_leaf_sandbox_install`, `test_leaf_workspace_admission`
  and the root `test_workflows`. It includes these two modules, because #957 must edit them
  (the `LaunchPath` fixture, the codex guards). If the gate host shows either cell red on
  main too, C4's green leg goes red for a reason that is not this patch. Compare T3 on main
  before reading it as a patch defect.

**Commit-readiness.** The target's commit hooks are only the secret guards
(`.pre-commit-config.yaml`: forbid-machine-local-files, gitleaks); there is no formatter or
linter. The patch adds no machine-local file and no secret, and `git diff --check` is clean.
New lines keep the files' ~100-column style; only table rows run longer, as their neighbours
do.

## NEEDS-HUMAN

NEEDS-HUMAN external dependency: a host where Claude Code's sandbox starts (nested user namespaces for the leaf's `bwrap`, plus a logged-in `claude` CLI) — blocks the live confined-launch evidence the iteration-5 T3 finding asks for: that the seeded hook copy in a real confined claude builder gets `PDCA_GUARD_PYTHON`, allows `gh pr view`, and blocks `gh pr merge`. Here the nested-userns probe fails (this Do sandbox), so `RealClaudeSandbox` skips, and a skip is no evidence.

```toml
[[doctor.checks]]
id    = "live-claude-sandbox"
cmd   = "PATH=/usr/local/lib/pdca-harness/sandbox-bin:$PATH; command -v claude >/dev/null && bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user unshare --user --map-root-user true"
hint  = "run the live cell on a host where the leaf sandbox starts: `sudo make sandbox-install` on Ubuntu >= 24.04, `claude` on PATH and logged in"
level = "WARN"
```

Manual steps, after `make install` in the instance, so `.venv` has bashwalker 0.2.1:
1. From `template/`, run
   `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src ../.venv/bin/python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox`
   (or the instance's own `tests/` equivalent). It must run, not skip, and pass.
2. Run one real confined claude builder (any toy bundle) whose prompt asks it to run, in
   Bash:
   - `printenv PDCA_GUARD_PYTHON` → the driver's `.venv` Python.
   - `gh pr view 1 --repo <any>` → runs. A gh error is fine; there must be no
     STOP-discipline block.
   - `gh pr merge 1 --repo <any>` → blocked with "Blocked by the builder STOP discipline: …
     must not mark a PR ready or merge it".
3. Negative: run the driver with a Python that has no bashwalker, e.g. the system
   `python3 -m pdca_harness …` with `PYTHONPATH=src`, and move the instance `.venv` aside.
   `gh pr view 1` must then be blocked with the message naming `bashwalker`, `make install`
   and `PDCA_GUARD_PYTHON`.

Other items for the human at sign-off. These are not build work:
- **Release gate (for Publish).** The draft PR description must say "Do not release 0.61.0
  without #898". #898 gets the release-blocker tracker comment before publish (brief
  Ordering note), and #957 and #898 get the supersession annotations (brief, Supersedes
  (3)–(6)).
- **Proposal 0009 `:433-434`** (main `:431-432`; draft, outside the brief's scope of
  `:329-330`) still says
  "`dependencies = []` keeps every install to one distribution". With ADR-0024 an install is
  four distributions: pdca-harness, bashwalker, tree-sitter, tree-sitter-bash. That
  hardened-install argument is the proposal author's to re-check (hash records for the
  dependencies too). I left it alone rather than rewrite a draft's threat model.
- **For #898.** The launching interpreter imports bashwalker with the hook's own directory
  first on `sys.path` (a script's `sys.path[0]`). A `bashwalker.py` in that directory would
  be imported instead of the pinned one.
  - Whether a leaf can put one there depends on its confinement. This Do session's own
    sandbox denies writes to `<Do output>/.claude/hooks`; I did not check the shim's
    instance-root hook directory against a non-claude builder.
  - Today it changes nothing, because the regex rules decide. Once #898 reads through
    `walk()`, it is worth closing, even though the guard is a backstop, not an adversary
    boundary.
  - One fix is to drop the hook's own directory from `sys.path` before the import. The
    re-run (`-I`) is not exposed.
- **Brief accuracy, harmless.** The brief says the gate does not revert `*.md`, `docs/*`
  and `.github/*` (`run-verify.sh:137`). `:137` only classifies paths; the red leg's
  `git apply -R --exclude=tests/* --exclude=template/tests/*` reverts docs and workflow
  hunks too. So the ADR, index and pin content cells are red on the red leg, not green on
  both. The aggregate verdict is unaffected.
- **Not changed**, on purpose: the stock hook command line (`builder.md.jinja:21`,
  `publisher.md.jinja:20`, `leaves.py:3639`), every accepted ADR body, and Proposed ADRs
  0017 and 0022, whose "stdlib-only" sentences stay true under ADR-0024's one exception.

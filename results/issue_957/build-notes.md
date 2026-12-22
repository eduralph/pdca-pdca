# Build notes — #957 `guard-loads-pinned-bashwalker` (Do, iteration 7, after the iteration-6 carry-forward)

Target: `eduralph/pdca-harness @ main`, base `b968224` (= `origin/main`, the worktree's HEAD).
A `path:line` below is on the patched tree; "main `:N`" is on `b968224`.

**Where this build starts.** The iteration-6 carry-forward points at `iteration-v6/`, and its
findings cite that attempt's lines, so I started from `iteration-v6/patch.diff`. It applied
clean on `b968224` (`git apply --check`). I read that attempt's `patch.diff`, `build-notes.md`
and `test_guard_parser.py`. I did not read its reviews, `SUMMARY.md` or
`deferred-findings.json`: the carry-forward says the 13 deferred findings are for the human,
not build work. Before building, I re-checked the brief's defect on `b968224` myself:
- `[]`, `"x"`, `{"tool_input":{"command":5}}` and `{"tool_input":"gh pr merge 5"}` → exit 1.
- `gh pr view 5` with no parser → 0.
- The hook imports only `json`, `re`, `sys` (main `:22-24`).
- `pyproject.toml.jinja:14` is `dependencies = []`.

**The hook file.** In this iteration the hook reached the worktree through `git apply` of the
v6 patch, and I made no further edit to it. So Claude Code's `.claude/hooks/*` "sensitive
file" refusal never came up. Its hunk in `patch.diff` is a plain `git diff` like the rest.

## The iteration-6 carry-forward, item by item

1. **C5 — the first parser probe must run once across concurrent launches (fixed).**
   - The cause: v6 cached the probe with `functools.lru_cache`. That memoizes a result, but
     does not stop two threads that call before the first result exists from both running
     the body. Lanes start leaves on threads (`flow.py:1052-1078`, one `pdca-lane<n>` thread
     per slot), and so do Check workers (`leaves.py:6949-6982`, `pdca-check-…` threads). So
     the brief's "computed at most once per driver process" (criterion 5) did not hold.
   - The fix (`template/src/pdca_harness/leaves.py:816-835`): the answer is kept in a
     module-level list, `_guard_parser_answer`, and a module-level `threading.Lock`,
     `_guard_parser_lock`, is held around the check, the `find_spec` call and the store. A
     second first-caller blocks on the lock and returns the first caller's answer, hit or
     miss. This follows the existing house pattern for process-wide state touched by lanes
     (`worktree.py:1332-1336`, module-level locks with a comment saying what they
     serialize).
   - Nothing else changed in the env rule. `_with_guard_python` (`:838-851`) and
     `_spawn_env` (`:854-862`) are as in v6.
   - The test: `DriverEnv.test_two_launches_at_once_ask_the_probe_once`
     (`template/tests/test_guard_parser.py:768-777`), driving `_DRIVER` (`:638-719`) in its
     new "race" mode.
     - Two threads are released together by a `threading.Barrier` (`:696`). Each calls the
       real `leaves._invoke` once, with its own work directory and a stub leaf.
     - The injected `find_spec` holds the first caller inside the probe until a second
       caller enters it, or `RACE_WINDOW` = 3 s passes (`:631`, `:654-660`).
     - An unserialized probe is therefore entered twice (`asked == 2`). A serialized one
       keeps the second launch on the lock, so `asked == 1`.
     - It runs for a hit and for a miss, and asserts that both leaves see the same answer.
   - Red→green, measured:
     - Against v6's `lru_cache`: both subtests fail, `2 != 1`, in 0.17 s. The second launch
       arrives in milliseconds, far inside the 3 s window.
     - Against main (the C4 red leg): `0 != 1` (main never asks).
     - With the lock: green, in about 6 s (two 3 s waits).
   - Mutants, each run against all `DriverEnv` cells on a scratch copy of the patched
     template (`mutants.py`, scratch, not in the patch):

     | Mutant | Killed by |
     |---|---|
     | v6 `lru_cache` | the race cell (`2 != 1`) |
     | L1: cache kept, lock removed | the race cell only |
     | L3: lock around check and store, probe outside it | the race cell only |
     | L4: lock kept, cache removed | the race cell, and both serial "asked once" cells |

     L1 and L3 pass every serial cell, which is exactly the gap the reviewer found
     (`test_guard_parser.py:762-766`, the serial cell, could not see it).
2. **T3 — interpreter delivery in a real confined Claude Do launch (NEEDS-HUMAN, below).**
   - This sandbox cannot create the nested user namespace the leaf sandbox needs (the
     instance's own probe:
     `bwrap: No permissions to create a new namespace`, rc 1). The `claude` sign-in tokens
     are hidden from my commands too.
   - Note for whoever runs it: `RealClaudeSandbox` alone does not prove delivery. It asserts
     that `gh pr ready 1` is blocked with `GUARD_BLOCK`
     (`template/tests/test_builder_sandbox_claude.py`, live cell). The no-parser message
     starts with the same "Blocked by the builder STOP discipline" prefix, so that cell
     passes whether or not the hook got its parser. Delivery is proven only by an ALLOWED
     `gh` line in a real confined builder; the manual steps below include one.
3. **P2 — the upgrade sentence named the wrong checkout (fixed).**
   - Step 1 of the procedure creates an upgrade worktree (`../my-instance.upgrade`), and
     step 4's `make install` runs there. Step 5 merges and pulls into the live checkout,
     whose `.venv` nothing re-provisions. v6's sentence told the reader step 4 was enough.
   - Now `docs/10-upgrading-an-instance.md:92-96` says that step 4 provisions only the
     upgrade worktree's `.venv`, so after step 5's pull `make install` must run in the live
     checkout too. The guard requires `bashwalker` from the environment of the checkout that
     runs the cycle, and until it is installed there every `gh` call of the builder and the
     publisher is blocked.
   - It still is one sentence, as the brief's scope item 5 asks.
   - Why `make install` in the live checkout does install the pin:
     - The install sentinel depends on `pyproject.toml` (`template/Makefile:60`), which this
       release changes.
     - Every re-provision runs `pip install -q -e "$ROOT"` (`bootstrap-tools.sh:88`), and on
       Windows `install.ps1:14` does the same.
     - The guard looks there because the driver's `PDCA_GUARD_PYTHON` is that checkout's
       `.venv` Python, and the hook's own fallback is `<root>/.venv`.
4. **P3 — `docs/04-do.md` claimed the hook reads with bashwalker (fixed).**
   `docs/04-do.md:36-39` now says: "The hook requires `bashwalker`, the one package the
   harness pins (ADR-0024), to be loaded from the instance's environment … before it judges
   a command, and blocks every `gh` command where no Python it can reach has it". That is
   the reviewer's suggested wording, and it is what the hook does: the import is a
   precondition (`builder_guard.py:238-243`) and the regex rules still decide. I also
   removed the noun "shell reader" from the upgrade sentence, so the two operator docs say
   the same thing the same way.

The iteration-5 items stay addressed, as in v6:
- The command is re-serialised as ASCII JSON (`builder_guard.py:181-183`), with the
  `SameCommandThroughTheReRun` cell.
- The `_LOADED` marker is required (`:198`), with
  `InterpreterUnusable.test_a_run_that_does_not_say_it_loaded_the_parser_gives_no_verdict`
  (`test_guard_parser.py:457`), whose `exit 0`, `exit 2`, `exit 1` and no-parser candidates
  each must give the no-parser block.
- The probe's miss and raise have a cell (`:779`).
- The codex `PROBE_GH` subtests carry skip guards (`test_leaf_workspace_admission.py:1205`,
  `:1234`).

## What the patch does, by criterion

**(1) Dependency + ADR.**
- `template/pyproject.toml.jinja:14` → `dependencies = ["bashwalker==0.2.1"]`.
- New `docs/design/adr/0024-one-pinned-shell-reader.md`.
  - Frontmatter shaped as `0021-bug-track-runner.md:1-9`: `status: Accepted`,
    `decided: 2026-11-14`, `supersedes: 0008`.
  - Context: the five refuted #898 rounds, and why a hand-written reader cannot reach the
    bar.
  - Decision: one named exception; the hook is the only reader; no verdict without the
    parser; rules unchanged here, #898 switches the reading to `walk()`.
- ADR-0008 gets the stamp only (`0008-stdlib-only-python.md:4-5`: `status: Superseded`,
  `superseded-by: 0024`), with the body byte-identical, per `0019-supersession.md:23-27`.
- Index: row `docs/design/adr/README.md:64` → "Superseded by 0024"; new row `:80`.
- The stdlib-only statements the brief lists are updated:
  - `README.md:49-54`
  - `template/src/pdca_harness/config.py:5-6`
  - `template/README.md.jinja:20-22`
  - `template/scripts/size-calibrate:365-366`
  - `docs/design/architecture/02-constraints.md:17`
  - draft proposal 0009 `:329-335`

**(2)–(4), (6): the hook** `template/.claude/hooks/builder_guard.py`.
- Today's rules, untouched: `BLOCKED` … `_SUBST_MSG` at `:46-68`, and `_segments` /
  `_strip_wrappers` / `block_reason` at `:91-114` (main `:26-74`).
- `main` (`:229-250`):
  1. It reads the command first (`_command`, `:206-226`). Unparseable input, a non-tool-call
     shape and an empty command → 0, with no candidate started.
  2. It imports bashwalker (`_parser_problem`, `:142-151`: any `BaseException`, or a missing
     `walk` / `ParseRefused`, means "lacks").
  3. Loaded → today's verdict. A child that lacks the parser → criterion (3)
     (`_no_parser`, `:131-139`). Otherwise → `_rerun`.
- `_rerun` (`:169-203`):
  - A relative `PDCA_GUARD_PYTHON` fails, names "absolute", and starts nothing.
  - Otherwise the first candidate that exists (`_venv_python`, `:154-166`, using
    `os.path.exists`) is started once: `[python, "-I", hook, "--child"]`, with the command
    as ASCII JSON on stdin and a 30 s bound.
  - Its rc and stderr count only when rc ∈ {0, 2} AND it printed `_LOADED`.
- `_exit` (`:253-261`) flushes inside try/except, then calls `os._exit`. The file is 3.8
  syntax.
- Parent→child channel: the decoded `str`, re-serialised as ASCII JSON (`:181-183`). I chose
  this over the brief's two options; why is in v6's notes and holds unchanged:
  - Verbatim bytes decode differently under `-I`. That was iteration 5's UTF-16-LE finding.
  - `--command` cannot carry a NUL.

**(5): the driver** `template/src/pdca_harness/leaves.py`.
- `GUARD_PYTHON_ENV` `:815`.
- The locked once-probe `:816-835` (this iteration).
- `_with_guard_python` `:838-851`: a copy, never mutates its input, None stays None; a drop
  wins; a non-empty value is kept.
- `_spawn_env` `:854-862`, used by `_invoke` (`:953`, main `:898`) and the publisher
  pre-flight (`:8015`, main `:7959`), so that pre-flight still asks git with exactly the env
  the leaf gets.
- `_GUARD_COMMAND` (`:3648`, main `:3593`) is unchanged.

**(7): the shim.** `guard.py` is untouched. It runs the hook with `sys.executable`
(`guard.py:63`), so a shim call is blocked exactly when the hook blocks it. The `Shim` cells
cover the parser present, the parser missing, and a missing hook file.

**(8): contributors and CI.**
- One shared skip helper, `require_bashwalker` (`test_guard_parser.py:151`), loaded by the
  other test files with `spec_from_file_location`. Their guards:
  - `test_guard_shim.py:63`, `:106`, `:177`
  - `test_driver_slice.py:2669`
  - `test_leaf_workspace_admission.py:1205`, `:1234`
  - `test_builder_sandbox_claude.py:651`
  - No assertion changed, and block assertions stay above the guards.
- `AGENTS.md:39-41` and `CONTRIBUTING.md:28-29`: one sentence each.
- `.github/workflows/render-check.yml:40-44` installs `bashwalker==0.2.1` beside copier.
- `tests/test_workflows.py:103-115` holds the workflow's pin equal to the template's.

## Decisions and rejected alternatives (with cost)

- **The lock, versus an import-time probe.**
  - The alternative: one module-level `_GUARD_PARSER_FOUND = _probe()` instead of the lock
    and the list. That is about −8 lines net, and it is thread-safe under the import lock.
  - Its run-time cost is small too: `find_spec("bashwalker")` measured 16–19 µs (hit or
    miss) per call here.
  - Rejected because it moves the probe from the first leaf spawn to
    `import pdca_harness.leaves`. That runs it in every process that imports `leaves`,
    including every CLI command that never spawns a leaf and every test process.
  - The brief frames the probe as part of the spawn path ("Every leaf the driver spawns
    through `leaves._invoke` gets …"), and the reviewed v6 design kept it lazy. The lock
    keeps that design and costs about 49 ns per call uncontended (measured). A leaf spawn
    costs tens of milliseconds even for a stub shell script (two stub spawns took 0.17 s
    in the race cell's red run), and far more for a real CLI leaf.
- **Double-checked locking (read the list before taking the lock).** It saves about 49 ns per
  spawn and adds a second, unlocked read path to reason about. Rejected: the saving is not
  measurable next to a process start.
- **Testing the race with `leaves._guard_parser_lock` itself** (for example, asserting that
  the second thread is blocked on it).
  - This would read a symbol #957 adds. On the C4 red leg that becomes an
    `AttributeError` inside the driver subprocess: a red for the wrong reason.
  - The chosen cell reaches only `leaves._invoke` and `importlib.util.find_spec`, both on
    main, and fails on main for the right reason (`0 != 1`).
  - Its price is a fixed 3 s wait per subtest on the green leg (6 s total), because the held
    first caller can only time out when no second caller can enter.
- **Searching for every non-empty command, not only `\bgh\b` lines** (kept from v6). The
  alternative saves about 24 ms per non-`gh` Bash call when the launching Python lacks the
  parser (v6 measured 35.8 ms → 11.9 ms, median of 20). It was rejected because it hands out
  an allow without the parser, against criterion (3)'s letter, and stops being right once
  #898/#962 add rules that do not need `gh` in the text.
- **`LaunchPath` pre-set of `PDCA_GUARD_PYTHON`** (`test_leaf_sandbox_install.py:918-923`,
  kept from v6). None-stays-None is tested directly by the `DriverEnv` miss/raise cells.
  Patching `leaves._guard_parser_found` there instead would make 10 `LaunchPath` methods
  error in `setUp` on the red leg.

## Skip-guard audit (criterion 8)

Unchanged from v6, and re-run here (counts below).
- Guarded allow-a-`gh`-line cells:
  - `test_guard_shim.py`: `CommandMode.test_allows_draft_and_reads` `:63`,
    `ShimEnv.test_shim_blocks_ready_and_passes_draft_through` `:106` (after its block
    assertions), `DoBuildWiring.test_generic_builder_gets_the_shim` `:177`.
  - `test_driver_slice.py:2669`: `BuilderGuard.test_allows_push_and_draft_pr`; `git push`
    stays unconditional.
  - `test_leaf_workspace_admission.py`: the codex subtests of the hosts.yml cell (`:1205`)
    and the keyring cell (`:1234`).
  - `test_builder_sandbox_claude.py:651`: the draft assertions of
    `ItRunsInItsOutputDirectory.test_a_cwd_discovery_family_with_a_stop_hook_of_its_own_gets_the_gh_shim`.
    This is a fourth file the brief did not list. A real builder process runs
    `gh pr create --draft` through the shim there.
- Audited and left alone:
  - `test_publish_slice.py` and `test_gate_input_integrity.py` mock `shim_env`.
  - `test_leaf_sandbox_install.py:1041-1072` runs no `gh`.
  - The other `_with_gh_shim()` users never set `PROBE_GH`.
  - `PublisherLeafCopy._with_gh_shim` makes no `gh` call.
  - The claude-family `PROBE_GH` cell gets no shim.

## Forced refutation

**(a) Genuine red? Yes.**
- By the project's own C4 runner, `engine/scripts/run-verify.sh`, run from the instance
  root with `PDCA_WORKTREE` set to this worktree:
  - With `PDCA_BUNDLE` = my output directory (the full `patch.diff`), the green leg stopped
    on two failures in modules the patch must touch. They are this sandbox's, not the
    patch's (see "Pre-existing failures" below).
  - So I ran it again on a bundle whose `patch.diff` is the same patch minus the hunks of
    those two test modules. The production hunks are identical, so the red leg reverts
    exactly the same code. Result:
    **`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`**.
  - Green leg: all five modules OK.
  - Red leg: `tests.test_guard_parser` → `Ran 35 … FAILED (failures=102)`, no
    `_FailedTest`: the module loads and fails on its assertions. `tests.test_workflows` →
    the pin cell fails. The other three are OK.
  - After the run the worktree's `git diff` was byte-identical to `patch.diff` (the trap
    restored it).
  - I re-ran the same reduced C4 on the exact final artifacts. Since the first PASS, only
    the race cell's assertion message and the two doc sentences had changed; production
    had not. Result: the same `C4 PASS`, the red leg's `test_guard_parser` again at
    `failures=102` with no `_FailedTest`, and the worktree again equal to `patch.diff`.
- Red-leg reasons, checked:
  - Both race subtests: `0 != 1`.
  - Every exit-0/exit-2/exit-1 no-marker candidate: the no-parser block is missing.
  - `[]`, `"x"`, `{"tool_input":{"command":5}}`, `{"tool_input":"gh pr merge 5"}` → 1.
  - `gh pr view 5` with no parser → 0.
  - A lacking `PDCA_GUARD_PYTHON` is started 0 times.
  - The probe-miss/raise and hit cells: the key is never set by main.
  - Pin, ADR and index cells: those files are reverted too.
- The two excluded modules on a red leg built the same way (a `git archive` extract with the
  patch applied, then `git apply -R --exclude=tests/* --exclude=template/tests/*`):
  `Ran 122 … FAILED (failures=1, errors=1)`. These are the same two sandbox failures, exactly
  as on the green leg and on pristine main.
- The race cell's own red against v6's `lru_cache`: `2 != 1` for both hit and miss (above).

**(b) Production path? Yes.**
- Every hook cell runs the real `template/.claude/hooks/builder_guard.py` (or a byte copy in
  a temp instance root, because the root comes from the hook's own path) as a subprocess, in
  both protocols.
- `DriverEnv`, the race cell included, runs the real `leaves._invoke` → `_spawn_env` →
  `progress.run_with_heartbeat` → a real stub-leaf process that writes the env it saw. Only
  `importlib.util.find_spec("bashwalker")` is answered, and the "real" cell answers nothing.
- `Shim` uses the real `guard.shim_env`, a real `sh` and a fake `gh` that records each call.

**(c) Fixture includes the fault? Yes.**
- The race cell puts two real threads into `_invoke` at once, with the probe held open. That
  is the exact interleaving the lock must survive, not a serial stand-in.
- "Lacks the parser" is a real, unusable `bashwalker` package first on the launching Python's
  path, in three forms: `ImportError`, `OSError`, no `walk`.
- The candidates are real executables: this Python with and without its site-packages,
  `exit 0`, `exit 2` with its own stderr, `exit 1`, `exec sleep 600`, a 0644 file, a missing
  path, a dangling `.venv` link, and a relative value.

## Test runs (this iteration)

All runs use the project's runners (`run-verify.sh`, `run-suite.sh`, `run-docs-check.sh`), or
the C4/T3 invocation `cd template && PYTHONPATH=src <py> -m unittest …` under `timeout`.
- **venv** = `pdca-pdca/.venv/bin/python3`: 3.14.4, bashwalker 0.2.1, the gate's
  interpreter.
- **system** = `/usr/bin/python3`: 3.14.4, no bashwalker.

| Run | Result |
|---|---|
| `tests.test_guard_parser`, venv | `Ran 35 … OK` (40.6 s) |
| `tests.test_guard_parser`, system | `Ran 35 … OK (skipped=11)`. Every skip names bashwalker and the fix; the race cell runs. |
| T3 `run-suite.sh`, driver suite, venv | `Ran 4170 … FAILED (failures=1, errors=1, skipped=19)`: only the two sandbox failures |
| main baseline, driver suite, venv | `Ran 4135 … FAILED (failures=1, errors=1, skipped=19)`: the same two |
| Root render tests, clean extract (base + patch) | `test_render_then_slice` renders the instance and runs its suite: `Ran 4170 … (failures=2, errors=1, skipped=33)`. These are the two sandbox failures plus `test_flow_slice.CliSurface.test_no_pdca_toml_is_clean_error_not_traceback` (see "Pre-existing failures"). |
| T2 `run-docs-check.sh` | `docs lint clean, site render + link audit clean` |
| The target's `docs_links.py` / `adr_index.py` (base copies, as `docs-check.yml` runs them) | `741 relative links in 86 Markdown files, 0 broken`; `17 ADRs, 0 problems` |
| `.github/docs-check` unittests / `test_docs_permission_mode.py` | `Ran 6 … OK` each |
| main's root render test, same clean-extract setup | rendered suite `Ran 4135 … (failures=2, errors=1, skipped=31)`: the same three failures |
| `tests.test_guard_parser` inside a rendered instance (venv, `PYTHONPATH=src`, `PATH=/usr/bin:/bin`) | `Ran 35 … OK (skipped=2)`. The two skips are the `Adr0024` cells ("not the template checkout: a rendered instance has no docs/design/adr"), by design. The rendered `pyproject.toml:11` is `dependencies = ["bashwalker==0.2.1"]`, which the Pin cell reads. |
| Contributor run: patched driver suite, system | `Ran 4170 … FAILED (failures=1, errors=1, skipped=38)`: only the two sandbox failures |

So against main, the patch adds exactly the 35 new cells (4170 − 4135) under the venv, with no
new skip and no new failure. In the rendered run, the 2 extra skips (33 against main's 31) are
the two `Adr0024` cells, confirmed by the verbose in-instance run above.

The contributor run's 38 skips are main's 19 plus 19 that name bashwalker and the fix. Nothing
goes red without the parser. The 19:
- 11 in `test_guard_parser`.
- 3 in `test_guard_shim`.
- 1 in `test_driver_slice`.
- The codex hosts.yml subtest of `test_leaf_workspace_admission`. The keyring cell errors on
  the sandbox's `AF_UNIX` refusal before its codex subtest.
- 3 `ItRunsInItsOutputDirectory` subtests.

Patch hygiene:
- `git apply --check` of `patch.diff` on a pristine `git archive` of `b968224` → OK.
- `git apply --check -R` on the worktree → OK.
- `git diff --check` → clean.

**Pre-existing failures in this Do sandbox.** All of them reproduce on pristine main here, and
none touches a line the patch changes.
- `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests` (`:1305`):
  the installed `bwrap` copy shows as owned by `nobody` inside this sandbox, so the leaf rule
  does not trust it.
- `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_gh_finds_no_login_in_the_os_keyring_either`
  (`:785`): `PermissionError` creating an `AF_UNIX` socket.
- The root render/update tests cannot copy THIS worktree. The sandbox's unreadable
  placeholders (`.mcp.json`, `.claude/{agents,hooks,…}`) sit in it, so the `copytree` at
  `tests/test_render_and_run.py:43` raises `Permission denied`. A gate host has no such
  files. That is why the render tests above ran from a clean extract.
- Inside that rendered run, `test_no_pdca_toml_is_clean_error_not_traceback` (`:646`, `0 != 2`)
  fails here because `test_render_then_slice` runs the rendered suite with only `PYTHONPATH`
  and `PATH` set. With `TMPDIR` dropped and `/tmp` read-only in this sandbox,
  `tempfile.gettempdir()` falls back to the current directory (shown directly:
  `gettempdir with TMPDIR unset -> <cwd>`). That directory is the rendered instance, so the
  "outside any instance" directory is inside one, and `status` finds its `pdca.toml`. main's
  rendered suite fails it identically in the same setup (table above), so it is not this
  patch's.
- **For C4 on the gate host:** `run-verify.sh` runs every test module the patch touches,
  whole: seven of them. If the gate host shows the first two failures on main too, C4's
  green leg goes red for a reason that is not this patch.

**Commit-readiness.**
- The target's commit hooks are the secret guards only (`.pre-commit-config.yaml`:
  `forbid-machine-local-files` plus two gitleaks scans with the built-in rules). There is no
  formatter or linter.
- I ran `gitleaks stdin --redact --ignore-gitleaks-allow` with
  `[extend] useDefault = true` over every one of the 24 files → 0 flagged. A positive
  control (a fake AWS key) is flagged (rc 1), so the scan is live.
- The machine-local-file regex matches none of the 24 paths.
- New lines keep the files' ~100-column style. The one line I wrote over 100 was shortened.

**Scratch.** My scratch lives under the worktree's gitignored `__pycache__/pdca-scratch/`, so
it is out of `git status` and out of the root tests' working-tree copies, which skip
`__pycache__`: main and red/green extracts, the reduced C4 bundle, mutants, logs. It is not in
the patch. The harness reclaims the worktree.

## NEEDS-HUMAN

NEEDS-HUMAN external dependency: a host where Claude Code's sandbox starts (nested user namespaces for the leaf's `bwrap`, plus a logged-in `claude` CLI) — blocks the live evidence the iteration-6 T3 finding asks for: that a real confined claude Do builder's seeded hook copy gets `PDCA_GUARD_PYTHON`, ALLOWS `gh pr view`, and blocks `gh pr merge` with the rule's message. In this Do sandbox the instance's own probe fails (`bwrap: No permissions to create a new namespace`), and `claude` sign-in tokens are hidden from my commands, so `RealClaudeSandbox` skips, and a skip is no evidence.

```toml
[[doctor.checks]]
id    = "live-claude-sandbox"
cmd   = "PATH=/usr/local/lib/pdca-harness/sandbox-bin:$PATH; command -v claude >/dev/null && command -v socat >/dev/null && timeout 15 bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user unshare --user --map-root-user true"
hint  = "run the live cell on a host where the leaf sandbox starts: `sudo make sandbox-install` on Ubuntu >= 24.04, `claude` on PATH and logged in"
level = "WARN"
```

Manual steps, after `make install` in the instance, so `.venv` has bashwalker 0.2.1:
1. From `template/`, run
   `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src ../.venv/bin/python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox`.
   It must run, not skip, and pass. As noted above, this alone does not prove delivery: its
   `gh pr ready` block would pass without the parser too.
2. The delivery proof. Run one real confined claude builder (any toy bundle) whose prompt has
   it run these in Bash:
   - `printenv PDCA_GUARD_PYTHON` → the driver's `.venv` Python.
   - `gh pr view 1 --repo <any>` → runs. A gh error is fine; there must be no
     STOP-discipline block.
   - `gh pr merge 1 --repo <any>` → "Blocked by the builder STOP discipline: the Do beat must
     not mark a PR ready or merge it …".
3. The negative. Run the driver with a Python that has no bashwalker (for example the system
   `python3 -m pdca_harness …` with `PYTHONPATH=src`), with the instance `.venv` moved aside.
   `gh pr view 1` must be blocked, with the message naming `bashwalker`, `make install` and
   `PDCA_GUARD_PYTHON`.

## Other items for the human at sign-off (not build work)

- **Release gate (Publish).** The draft PR description must say "Do not release 0.61.0
  without #898". #898 gets the release-blocker tracker comment before publish. #957 and #898
  get the supersession annotations (brief, Supersedes (3)–(6)).
- **Upgrade procedure, beyond the one sentence.** The step 4 code comment
  (`docs/10-upgrading-an-instance.md:79`, "re-provisions if pdca.toml or the bootstrap
  changed") does not list `pyproject.toml`, although the sentinel depends on it
  (`template/Makefile:60`). I left the comment alone: the brief scopes this file to one
  sentence. That sentence now tells the reader where to run `make install`. A follow-up
  could add `pyproject.toml` to the comment.
- **Proposal 0009 `:433-434`** (draft, outside the brief's `:329-330`) still argues
  "`dependencies = []` keeps every install to one distribution". With ADR-0024 an install is
  four distributions. That is the proposal author's to re-check.
- **Other drafts that cite ADR-0008** (outside the brief's list, not edited):
  - `draft/0010-installable-package-instance.md:167-168` and `:326-327`
  - `draft/0003-bug-track.md:43`
  - `draft/0004-act-architecture-review.md:58-59`

  Each claims that its own component is stdlib-only, which stays true under ADR-0024's one
  exception. Only the citation now points at a superseded ADR. Re-pointing them to ADR-0024
  is a docs follow-up.
- **For #898.** The launching interpreter imports bashwalker with the hook's own directory
  first on `sys.path`. That changes no verdict today, because the regex rules decide; it is
  worth closing once #898 reads through `walk()`. The `-I` re-run is not exposed.
- **Brief accuracy, harmless.** `run-verify.sh:137` only classifies paths. The red leg's
  `git apply -R --exclude=tests/* --exclude=template/tests/*` (`:217-220`) reverts docs and
  workflow hunks too, so the ADR, index and pin content cells are red on the red leg, not
  green on both.
- **Not changed, on purpose:**
  - the stock hook command line (`builder.md.jinja:21`, `publisher.md.jinja:20`,
    `leaves.py:3648`)
  - every accepted ADR body
  - Proposed ADRs 0017 and 0022

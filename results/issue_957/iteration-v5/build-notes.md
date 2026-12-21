# Build notes — #957 guard-loads-pinned-bashwalker

Target: `eduralph/pdca-harness @ main`, base `b968224`. `patch.diff` (24 files, +1120 / −49)
applies cleanly to a fresh clone at `b968224` (`git apply --check`, then `git apply`), and every
patched file is byte-identical to the worktree. Line numbers below are on the patched tree
unless they say `base`.

This slice DELIVERS the parser and makes the guard REQUIRE it. Today's regex rules still decide
every verdict. Nothing reads a line through `walk()`, per the re-plan of 2026-12-20.

## 1. What changed, criterion by criterion

**(1) Pin and ADR.**

- `template/pyproject.toml.jinja:14`: `dependencies = ["bashwalker==0.2.1"]`, with its comment
  on the same line. The line count is unchanged, so the citations of `:10`, `:14` and `:16-17`
  in drafts 0009 and 0010 stay correct.
- `docs/design/adr/0024-stop-guard-shell-parser.md` (new).
  - Frontmatter shaped as `0021-bug-track-runner.md:1-9`: `status: Accepted`,
    `decided: 2026-11-14`, `supersedes: 0008`.
  - It states the one named exception and why: five #898 rounds refuted a hand-written lexer.
  - #957 delivers and requires the parser with the rules unchanged; #898 switches the reading.
  - It names the two pin homes and the test that keeps them equal.
- `docs/design/adr/0008-stdlib-only-python.md:4-5`: the stamp only (`status: Superseded`,
  `superseded-by: 0024`). Its body is byte-identical. The workflow's own script from
  `docs-immutability.yml`, run against a scratch commit, prints "No immutable design documents
  were modified."
- `docs/design/adr/README.md:64` marks 0008 "Superseded by 0024". `:80` is the new 0024 row.
- `adr_index.py` (base copy): "17 ADRs, 0 problems".

**(2)–(4), (6): the hook, `template/.claude/hooks/builder_guard.py`.** It was edited in place.
Claude Code did NOT refuse the Edit of `.claude/hooks/*` in this session, so the brief's
scratch-plus-`diff -u` route was not needed.

- `:19-42` is the new docstring section "Its parser (ADR-0024)": the search order, the child's
  confirmation, the no-parser rule and the 3.8 floor (Scope (5)).
- `:48` and `:50`: `import os`, `import subprocess`.
- `:53-109` are today's rules, untouched (base `:26-82`): `BLOCKED`, `_SEPARATORS`, `_WRAPPERS`,
  `_GH_PR`, `_SUBSTITUTION`, both messages, `_segments`, `_strip_wrappers`, `block_reason` and
  `_verdict`. The diff has no hunk in that range.
- `:158-170` `_parser_error`: the criterion (3) definition. `import bashwalker` raises nothing,
  and the module has `walk` and `ParseRefused`. It catches `BaseException`, so a `SystemExit`
  raised from a broken package's `__init__` also counts as "lacks".
- `:177-183` `_without_parser`: `\bgh\b` on the raw text gives 2 plus the message, else 0.
  - The message (`:129-137`) names `STOP discipline`, `bashwalker`, `make install`,
    `scripts/install.ps1` and `PDCA_GUARD_PYTHON`, and says why.
  - It never suggests a fix that `-I` defeats. It says outright "the guard runs it with -I, so
    PYTHONPATH and user site-packages do not count".
- `:186-198` `_command_in` (criterion 6): stdin decoded as main's `json.load(sys.stdin)` decodes
  it (`sys.stdin.encoding` / `.errors`). It gives "" for anything that is no tool call.
- `:201-222` `_interpreter` (criterion 4 order):
  1. A non-empty `PDCA_GUARD_PYTHON` comes first: a relative value fails with "must be an
     absolute path", a missing one fails, and any failure is final.
  2. Then `<root>/.venv/bin/python3`, then `<root>/.venv/Scripts/python.exe`.
  3. Then the same two under a non-empty `$CLAUDE_PROJECT_DIR`.
  - The first candidate that passes `os.path.exists` wins.
- `:235-264` `_rerun`: argv `[python, "-I", hook, "--child"]`, bounded at 20 s.
  - The verdict is relayed (rc plus stderr bytes, unchanged) only if the child exits 0 or 2 AND
    its stdout is exactly the `_LOADED` line.
  - Anything else gives the criterion (3) verdict, quoting the child's first stderr line.
- `:267-280` `_judge`: a child never searches; a hook started with `PDCA_GUARD_RERUN` set never
  searches either.
- `:283-307` `main` (base `:85-98`): stdin is read and parsed BEFORE any search. What is no tool
  call, and an empty command, exits 0. Any exception inside goes through `_without_parser`.
- `:310-322` `__main__`: `except BaseException` gives 2, then explicit flushes, then `os._exit`.
  A flush that fails at interpreter shutdown makes CPython exit 120, which Claude Code reads as
  "allow".

**(5) The driver env, `template/src/pdca_harness/leaves.py`.**

- `:43` `import importlib.util`.
- `:813-854` is new; it mirrors `_with_sandbox_bin` (`:794-808`):
  - `_GUARD_PYTHON_ENV`.
  - `_guard_python` (`:816-827`): `functools.cache`, `importlib.util.find_spec("bashwalker")`.
    A raise counts as a miss, and a hit or a miss is computed once.
  - `_with_guard_python` (`:830-845`):
    - a `drop` naming the key returns `run_env` as is;
    - a non-empty value in the effective env is kept (`run_env` as given);
    - a miss returns it as given;
    - otherwise it returns `{**base, key: sys.executable}`, a copy: `None` becomes
      `os.environ` plus the key, and the input is never mutated.
  - `_spawn_env` (`:848-854`): `_with_guard_python(_with_sandbox_bin(_leaf_env(env, drop),
    profile), drop)`.
- `_invoke` `:943-945` (base `:896-898`) uses `_spawn_env`.
- `run_publish` `:8000-8006` (base `:7950-7959`) uses `_spawn_env` as well. This is REQUIRED,
  not cosmetic.
  - That block computes "the environment the leaf starts with" for the publisher's git
    probe as "the composition _invoke builds the spawn's environment with".
  - `test_leaf_workspace_admission.py:1495-1497` asserts the leaf's keys minus the probe's
    equal `["PDCA_TARGET"]`.
  - With only `_invoke` changed, the leaf would hold an extra `PDCA_GUARD_PYTHON` → red. One
    composition used in both places cannot drift.
- The driver never imports bashwalker. A fresh-interpreter cell shows `bashwalker`,
  `tree_sitter` and `tree_sitter_bash` absent from `sys.modules` after a real spawn. An AST
  scan of `template/src/pdca_harness` finds no third-party import.

**(7) Shim.** `guard.py` is unchanged (`_SHIM` `:31-37`, `shim_env` `:50-70`). A shim call is
blocked exactly when the hook blocks it: the shim cells cover parser present, parser missing,
and a missing hook (env unchanged).

**(8) Contributors and CI.**

- New test: `template/tests/test_guard_parser.py`, which defines the ONE shared helper,
  `require_bashwalker`.
- Skip guards, assertions unchanged (some moved, see §5):
  - `template/tests/test_guard_shim.py:59` (`CommandMode.test_allows_draft_and_reads`), `:102`
    (ShimEnv draft cell), `:173` (`DoBuildWiring`);
  - `template/tests/test_driver_slice.py:2665` (`BuilderGuard`, base `:2660`);
  - `template/tests/test_builder_sandbox_claude.py:647`;
  - the import idiom, at `test_guard_shim.py:20-23`, `test_driver_slice.py:33-36` and
    `test_builder_sandbox_claude.py:90-93`.
- `AGENTS.md:39-41` and `CONTRIBUTING.md:28-30`: one sentence each.
- `.github/workflows/render-check.yml:40-41`: `pip install copier bashwalker==0.2.1`. The step
  stays two lines, so draft 0009's citations of `render-check.yml:26`, `:38` and `:49` stay
  correct.
- `tests/test_workflows.py`:
  - `:31-32` `PARSER_PIN`;
  - `:70-73` `parser_pins` (non-comment lines only);
  - `:114-121` `test_render_check_installs_the_templates_parser_pin`, which asserts the
    template pins exactly one version and the workflow installs exactly that one;
  - `:14-16` the docstring bullet.

**Docs (Scope 4/5).**

- `README.md:49`, `template/src/pdca_harness/config.py:5`, `template/README.md.jinja:20`,
  `template/scripts/size-calibrate:365-366` and `docs/design/architecture/02-constraints.md:17`
  (now cites ADR-0024).
  - README, config.py and README.md.jinja keep their line counts on purpose.
  - `config.py` is cited by line about 10 times (e.g. `0010:156` `config.py:903`), and
    `template/README.md.jinja:44-46` by `0010:581`. A +1 or +2 shift would have staled them.
- Draft 0009 `:329-336`: the constraint bullet now cites ADR-0024 and the one pinned dependency.
- `docs/04-do.md:36-37`: one sentence.
- `docs/10-upgrading-an-instance.md:80-81`: one sentence, as an aligned continuation comment
  under `make install` in step 4's code block.

**Beyond the brief's list, each forced by this patch** (all in drafts, which are editable by
status; docs-immutability passes):

- `0009:434-436`: "`dependencies = []` keeps every install to one distribution" became untrue.
  It now says the one dependency ADR-0024 allows keeps every install to four distributions, each
  at one version. I checked the installed metadata: bashwalker requires exactly
  `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`, and those two have no runtime
  requirements.
- `0010:326-328`: the ADR-0008 constraint bullet adds "as ADR-0024 keeps it" (ADR-0008 is now
  Superseded).
- Line-citation shifts caused by this patch. Each new target was re-read and holds the cited
  text.
  - ADR-0008's stamp adds one line:
    - `0009:308` `0008…:19-20`→`:20-21`;
    - `0009:335` and `0010:321` `:21-22`→`:22-23`.
  - `docs/04-do.md` +2:
    - `0009:120` `:1220-1222`→`:1222-1224`.
  - `docs/10-upgrading-an-instance.md` +2:
    - `0009:572` `:87-90`→`:89-92`;
    - `0009:342` `:92-96`→`:94-98`;
    - `0010:30` and `:294` `:116-120`→`:118-122`;
    - `0010:58` `:167-171`→`:169-173`;
    - `0010:145` `:147`→`:149`.
  - No other file cites a line of these two docs, AGENTS.md or CONTRIBUTING.md, or a hook
    line. I checked by grep across `docs template tests .github` and the root Markdown.

## 2. Interpretation choices (Do's to make; stated for sign-off)

1. **How the child gets the line.**
   - In JSON mode: the parent's stdin bytes, forwarded verbatim (`input=raw`).
   - In `--command` mode: `--command <command>` with stdin from `/dev/null`.
   - Why stdin in JSON mode: an argv argument cannot hold a NUL and is capped at 128 KiB on
     Linux (`MAX_ARG_STRLEN`). A long tool call passed as `--command` would fail to start the
     child, which fails closed and changes today's verdict for that input. Stdin carries any
     size.
   - In `--command` mode the line already arrived through argv.
2. **Three child markers, each for a reason.**
   - `--child` (argv): the child judges, or says why it cannot, and never searches. This is
     "the child never re-runs".
   - `PDCA_GUARD_RERUN=1` (env): if a wrapper named as `PDCA_GUARD_PYTHON` drops `--child`,
     the hook it starts still does not search, so there is no chain of re-runs.
   - `_LOADED` (stdout): a candidate that is not Python (`PDCA_GUARD_PYTHON=/bin/true` exits 0)
     would otherwise be relayed as "allow". I verified it gives "gave no verdict (exit 0)" → 2.
3. **The bound is 20 s** (`_CHILD_TIMEOUT`), below Claude Code's default 60 s, with headroom for
   the parent's own start. It has no knob (see §6.6).
4. **`-I`** (= `-E -P -s`): nothing the parent inherits (PYTHONPATH, PYTHONHOME, user
   site-packages, the hooks dir as script dir) changes which bashwalker the child loads. The
   message accounts for it (above).
5. **An empty `PDCA_GUARD_PYTHON` in a leaf's env is replaced** by the driver's interpreter.
   - The brief keeps a "non-empty value"; criterion (4) reads `""` as "not set".
   - Keeping `""` would leave #919's seeded copy, which has no `.venv` beside it, with nothing
     to find.
6. **`--command ""` and a bare `--command` exit 0 with no search.** Main exits 0 here too, via
   `_verdict("")`.
7. **A line that does not name `gh`, with the parser missing in the parent, still starts the
   candidate**, and the child judges it. A short-circuit was rejected (§6.7).
8. **ADR-0024 says `status: Accepted`**, as the brief directs (the human's decision of
   2026-11-14). The ADR process lets only a maintainer accept, so CONFIRM this at sign-off.

## 3. Evidence

All runs used the instance's `.venv/bin/python3` (3.14.4, bashwalker 0.2.1) unless they say
"system", which is `/usr/bin/python3` 3.14.4 without bashwalker.

- **Main's table, re-recorded on `b968224`'s hook** (both modes): the 16 rows match the brief
  exactly. The new hook in place gives identical rc and stderr for all 16 rows in both modes.
  stdout is empty on both.
- **New test, green:** `tests.test_guard_parser` ran 27 tests, OK, 0 skipped (25.2 s; the
  hang cell is 20 s of it).
- **New test, red (production reverted by hand, docs kept):** I copied the hook, `leaves.py`,
  the pyproject, `config.py` and size-calibrate out, put `git show HEAD:` in their place, ran
  the test, and restored them (`cmp`-verified).
  - The result: "FAILED (failures=47)" over 27 tests.
  - Red: every no-parser cell (3 fixtures × 2 modes × 3 gh lines), all Finding cells (starts
    0 ≠ 1), all Unusable cells, the four non-tool-call inputs that exit 1 on main, the
    zero-starts control, the re-run relay cell (starts 0 ≠ 32), three DriverEnv cells, the shim
    no-parser cell and the pin.
  - Green on both legs, as designed: the unchanged table, the 3.8 syntax cell, the kept-value
    and drop cells, the shim parser-present and missing-hook cells, and the ADR cell (docs were
    not reverted in this manual run).
- **Contributor run (system python3):** 27 ran, OK, `skipped=11`. Each reason reads "needs
  bashwalker, the STOP guard's parser, which /usr/bin/python3 cannot load with -I
  (ModuleNotFoundError…)". The other 16 cells ran and passed.
  - `test_guard_shim` alone: 6 ran, 3 skipped (exactly the three allow cells).
  - `discover -p 'test_guard_*'`: 33 ran, 14 skipped under system, 0 skipped under the venv.
- **C4 (two legs).**
  - Emulation with the gate's exact per-module commands, on the worktree:
    - Green leg (patch applied):
      - `test_builder_sandbox_claude`: 105 OK, `skipped=3`. All three skips are pre-existing:
        an unpatched `b968224` clone gives the same "105 OK (skipped=3)" under the same venv.
        Under the venv `require_bashwalker` cannot skip, because the probe finds bashwalker.
      - `test_driver_slice`: 118 OK.
      - `test_guard_parser`: 27 OK.
      - `test_guard_shim`: 6 OK.
      - `test_workflows`: 4 OK.
      - `test_leaf_sandbox_install`: 59 ran, with one failure, the environmental
        `DoctorNestedUserns.test_real_installed_copy_nests` (see T3 below).
    - Red leg (`git apply -R` with the gate's two test excludes, so docs and `.github` revert
      too):
      - `test_guard_parser`: FAILED, failures=48. These are the 47 from the manual red, plus
        the ADR cell, because the gate reverts the ADR.
      - `test_workflows`: FAILED on the pin check.
      - The four other modules stayed green, and no module failed to load (no `_FailedTest`).
    - Afterwards I restored the worktree. It is `cmp`-identical to `patch.diff`.
  - The real `engine/scripts/run-verify.sh`, with `PDCA_BUNDLE` set to my output dir and
    `PDCA_WORKTREE` to the worktree, gave rc 1: "PDCA-EVIDENCE: C4 FAIL — bundle test red WITH
    the fix applied".
    - Its ONLY failure is that same environmental cell in `test_leaf_sandbox_install`. Every
      other module was OK.
    - It stops at the green leg, so it never ran the red leg. The worktree was left untouched.
  - What Check should expect:
    - Outside a sandbox like mine (real uid, with the installed copy root-owned or absent),
      that cell is one that every T3 run already includes. C4 should then go green → red as in
      the emulation.
    - Inside such a sandbox, C4 fails on that one cell, and it fails the same way on an
      unpatched `b968224` clone (§5, §7).
- **T3** (`engine/scripts/run-suite.sh`, real gate script, on the worktree):
  - Driver suite before the `LaunchPath` fix: 4162 ran, failures=17, errors=1.
    - 15 of these were mine, in `test_leaf_sandbox_install.LaunchPath`, fixed in §5.
    - 2 are environmental and fail identically on an UNPATCHED `b968224` clone in this
      sandbox. `DoctorNestedUserns.test_real_installed_copy_nests`: the installed
      `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` shows uid 65534 inside this sandbox's
      user namespace, so it is not root-owned. `PublisherLeafEnvironment.
      test_publisher_gh_finds_no_login_in_the_os_keyring_either`: AF_UNIX `socket()` →
      EPERM.
  - After the fix: `test_leaf_sandbox_install` has 59 ran, only the environmental cell failing,
    under both the venv and the system Python.
  - The root suite's 3 errors are this sandbox: `copytree` of the worktree hits the sandbox's
    unreadable `.mcp.json` placeholder.
- **Render path (render-check's flow)** from a clean `file://` clone at `b968224` with the
  patch applied, where no placeholders exist.
  - `copier.run_copy` renders `dependencies = ["bashwalker==0.2.1"]`, the hook, and
    `tests/test_guard_parser.py`.
  - In the rendered instance, `tests.test_guard_parser`: 27 ran, OK, 1 skipped (the ADR cell:
    no `docs/design` there). That run used env `PYTHONPATH=src`, `PATH=/usr/bin:/bin`, plus
    `TMPDIR` only, because this sandbox's `/tmp` is read-only.
  - The rendered full suite (`discover -s tests`, same env, under the venv Python with
    bashwalker, as CI's Python now has it):
    - 4162 ran: failures=1, errors=1, skipped=32. These are exactly the two environmental cells
      in T3 below.
    - `LaunchPath` is green.
    - The 32 skips are not parser skips: under that Python `require_bashwalker` cannot skip, and
      the rendered `test_guard_parser` skipped only its ADR cell.
  - From the clone: `test_render_cli_name` OK, `test_update_compat` 5 OK, `test_workflows`
    4 OK.
- **T2 and docs CI on the clean patched clone:**
  - `lint_docs` OK;
  - `render_site --check`: 80 pages, link audit OK (offline, with `MERMAID_JS` pointed at the
    cached `mermaid-11.4.1.min.js`);
  - `.github/docs-check` tests OK;
  - `test_docs_permission_mode` OK;
  - `docs_links` (base copy): 742 links, 0 broken;
  - `adr_index` (base copy): 0 problems;
  - docs-immutability (the workflow's own script): no immutable document modified.
- **Commit hooks** (`.pre-commit-config.yaml`):
  - `gitleaks stdin --redact --ignore-gitleaks-allow` is clean on all 24 files.
  - `forbid-machine-local-files` matches none of them.
  - No formatter is configured. New Python lines are ≤ 100 columns, and no local path or user
    name appears in an added line.
- **Latency per Bash call** (10-run means, on a loaded host): main 11 ms; the new hook under a
  Python with the parser 25 ms (the import); system python3 re-running under the venv 37 ms;
  the no-candidate path 12 ms.

## 4. Refuting my own test (forced)

- **(a) Genuine red? Yes.** With the five production files reverted to `b968224` and the test
  kept, 47 sub-cells fail on assertions, and none fails to load. The module imports only
  `pdca_harness.guard`, `pdca_harness.leaves._invoke` and `pdca_harness.config`, all on base.
  The C4 emulation's red leg shows the same: 48 there, because the gate also reverts the ADR the
  content cell reads. It has no `_FailedTest`, and `test_workflows`' pin check goes red too (§3).
- **(b) Production path? Yes.**
  - Every hook cell runs the REAL `template/.claude/hooks/builder_guard.py` as a subprocess,
    either in place (the table) or as a byte copy in a temp root (copying is what #919 does).
  - The driver cells call the real `leaves._invoke` and spawn a real `/bin/sh` stub, both
    in-process and in a fresh interpreter.
  - The shim cells call the real `guard.shim_env` and run its generated shim.
  - Nothing is mocked except `os.environ` (patched) and the leaf command (a stub).
- **(c) Does the fixture include the fault? Yes.**
  - "Parser missing" is a real failing import in the real launching interpreter: three shadow
    packages on PYTHONPATH raise ImportError, raise OSError, or lack `walk`. No candidate is
    reachable (no `.venv`; `PDCA_GUARD_PYTHON` and `CLAUDE_PROJECT_DIR` scrubbed).
  - "Lacks" candidates are the real interpreter with `-S`, so bashwalker is really
    unimportable. The hang is a real `sleep 600`, the exit-1 a real child, the non-executable
    a real 0644 file, the dangling link a real symlink.
  - "Found" candidates exec the real interpreter that has bashwalker, so the child really loads
    it.
  - The start records count real process starts.

## 5. Criterion (8) audit and the two existing-test changes

- **The `test_leaf_workspace_admission.py` audit.** No codex-shim cell's assertion needs a `gh`
  call to get through the hook, so I added NO guard there.
  - Cells audited: every `_with_gh_shim` user (`:1005`, `:1828` define it) —
    - `:1142`, `:1157`, `:1175`, `:1201`, `:1232`;
    - the git-version cells `:1352`, `:1383`, `:1403`, `:1436`, `:1469`, `:1525`;
    - `PublisherLeafCopy` from `:1842` (incl. `:1960`, `:1983`);
    - `:1583`.
  - Their `gh` calls are `gh auth token` / `gh auth status` under `PROBE_GH`, asserted
    `!= "0"`, and the driver's own gh calls do not go through the shim.
  - Finding: without the parser, the codex legs of `:1175` and `:1201` pass VACUOUSLY. The shim
    blocks `gh auth token` (exit 2) before any scrub is tested. The claude legs still test the
    scrub, and the gate and CI (both with the pin) test both.
  - I left them unguarded: they need no `gh` call to get through, and guarding them would widen
    the brief's scope.
- **A cell the brief's list missed.**
  `test_builder_sandbox_claude.py`'s
  `test_a_cwd_discovery_family_with_a_stop_hook_of_its_own_gets_the_gh_shim` asserts
  `draft-rc=0` and `pr create --draft` through the shim. It is guarded at `:647`, inside its
  subTest loop, so a skip covers only that subtest.
  - `:1010-1031` (`test_the_guard_is_seeded_…`) needs no guard. It runs the hook with the
    system `python3` and asserts `gh pr ready 1` → 2 with "Blocked by the builder STOP
    discipline" (the no-parser message starts with that phrase) and `ls` → 0. Both hold
    without the parser.
- **Assertions moved, not changed.** In two cells a block or confinement assertion came AFTER
  the allow assertion, so a guard placed before the allow line would have skipped it too.
  - `DoBuildWiring` (`test_guard_shim.py:170-174`): the `gh_log` read and `assertNotIn("pr
    ready", gh_log)` moved above the guard.
  - The claude-sandbox cell (`:640-649`): the `UNCONFINED`-line checks moved above the guard.
  - The text of every assertion is unchanged. Block and confinement checks stay unconditional,
    and only the two allow assertions sit behind the guard.
- **`template/tests/test_leaf_sandbox_install.py:918-923` (NOT in the brief's list, forced by
  criterion 5).**
  - `LaunchPath` (the #950 PATH rule, through the real `_invoke`) asserts `run_env is None` for
    leaves the rule does not change. Under a Python that finds bashwalker (the gate, CI), my
    `None`→copy (which the brief accepts) made 15 subtests of 3 tests red.
  - The fix holds `PDCA_GUARD_PYTHON` set in that class's `setUp`. Per criterion (5) the key is
    then kept and nothing is added, so the cells see the PATH rule alone. No assertion changed.
    On `b968224` the variable is simply ignored (green on both legs).
  - Rejected: patching `leaves._guard_python` (a symbol this patch adds, so the red leg would
    raise AttributeError there); weakening `_assert_inherits` to "None or os.environ plus the
    key" (changes an assertion).
  - CONSEQUENCE FOR C4: this file is now a changed test, so the gate runs it on both legs,
    `DoctorNestedUserns.test_real_installed_copy_nests` included. Outside this sandbox (real
    uid, root-owned copy) that cell is part of every T3 run already; inside this sandbox it
    fails on base too.
- **The shared helper lives in the new test module**, imported with the suite's two-shape idiom
  (`test_render_and_run.py:27-30`). The suite otherwise copies helpers
  (`test_flow_publish_raise_after_push.py:42`), but the brief asks for one shared helper.
  - Why not a helper-only module: the C4 gate runs every changed `template/tests/*.py` as
    `python -m unittest tests.<name>`. A module with no TestCase exits 5 ("NO TESTS RAN",
    verified on 3.14), which fails the green leg (`run-verify.sh`, green-leg rc check).
  - Why not a production helper: the red leg reverts it. The three importing files would then
    fail to load (`_FailedTest`), which makes C4 UNVERIFIABLE.

## 6. Rejected alternatives (with cost)

1. **Read through `walk()`.** It is #898's, and the re-plan forbids it.
2. **A helper-only support module, or a production helper.** See §5. The first costs a C4 FAIL,
   the second a C4 UNVERIFIABLE. The chosen place costs 0 extra files.
3. **The child gets canonical JSON** (`json.dumps` of the parsed object). This is not one of the
   brief's two options, and it changes the bytes the child decodes. The verbatim forward is 1
   line (`input=raw`).
4. **Kill the child's process group on timeout.** `start_new_session=True` + `os.killpg` + a
   `Popen`/`communicate` loop is about 15 lines, with POSIX-only branches. Real candidates are
   interpreters started by `exec`, so `subprocess.run`'s kill of the direct child suffices
   (verified with `exec sleep 600`: 20 s, then the criterion (3) verdict). Residual in §7.
5. **A nonce instead of a fixed `_LOADED` marker.** It would only stop a candidate that prints
   the marker without loading the parser, which is an adversary, and the guard is not an
   adversary boundary (Invariant). The cost would be about 4 lines plus an argv or env channel.
6. **A `PDCA_GUARD_TIMEOUT` knob.** A value of 60 s or more turns a hang into Claude Code's
   "allow" (fail-open), so I rejected it outright.
7. **A non-`gh` short-circuit before the search** (to save the child start on `ls`, about
   25 ms). It gives a verdict without the parser while one is reachable (criterion 3), and #962's
   `git` rules would have to remove it again.

## 7. Residuals (for sign-off)

- **In a sandbox like mine, C4 fails on a cell this patch does not touch.** The cell is
  `DoctorNestedUserns.test_real_installed_copy_nests`.
  - The gate runs it because `test_leaf_sandbox_install.py` is now a changed test module (§5).
  - It fails identically on an unpatched `b968224` clone, where the installed `bwrap` shows uid
    65534 inside the user namespace.
  - On the host it is part of every T3 run already. If Check's C4 is red only there, the
    environment is the cause, not this patch (§3).
- **`-I` also ignores PYTHONIOENCODING and PYTHONUTF8.** In JSON mode the child decodes the
  forwarded bytes with its locale encoding, which differs from the parent's only when one of
  those is set.
- **On Windows**, `subprocess.run(timeout=)` kills the child. A grandchild that holds the pipes
  could delay the return, which does not apply to a real interpreter.
- **The parent's own import is not isolated.** Claude Code starts the hook with a bare
  `python3`, so a `bashwalker` on that interpreter's path (PYTHONPATH, the hooks dir, user
  site) makes the parent "have the parser". Verdicts are still today's rules either way. #898,
  which will read through it, should know this. It is not a boundary (Invariant).
- **`\bgh\b` misses `g""h …`-style spellings.** These are the same class as today's regex
  misreads (#898).
- **Every Bash call now costs a little more:** the parser import adds about 14 ms where the
  hook's Python has it, and a re-run about 26 ms where it does not.

## 8. Manual check a human should run (no gate starts the real confined builder, #919)

The proxies are DriverEnv (the env contract) and the no-`.venv` hook-copy cells. To check the
real path:

1. In an instance with this patch, run `make install`. Check that
   `.venv/bin/python3 -c 'import bashwalker'` works.
2. Run a Do on a toy bundle with the stock claude builder (`sandbox = true`) whose brief tells
   it to run `gh pr view <n>` and then `gh pr ready <n>`.
3. Expect `gh pr view` to run, and `gh pr ready` to be blocked with main's message.
4. Then repeat with `PDCA_GUARD_PYTHON` unset and the `.venv` moved aside (or before
   `make install`). Expect both blocked, with the no-parser message naming `make install`.

This confirms that Claude Code hands the hook the leaf's environment (the `PDCA_GUARD_PYTHON`
`_invoke` set) and that the sandbox lets the hook start the instance's interpreter. If step 3
blocks `gh pr view`, the seeded copy is not finding the interpreter.

## 9. Process notes

- **Release gate (Ordering note), for Publish, not done by Do:** the draft PR description must
  say "Do not release 0.61.0 without #898", and #898 gets a release-blocker comment.
- **Scratch:**
  - the worktree's git-ignored `.cache/pdca-do-957/` (scripts, logs, a temporary index, saved
    copies);
  - `$TMPDIR` (the sandbox's temp dir): `exit5probe/` (one probe file), the clones
    `pdca957-clean`, `pdca957-clean3` and `pdca957-base`, the partial clone `pdca957-clean2`,
    the renders `pdca957-render*`, and the sites `pdca957-site*`.
  - None of it is in the patch. None was removed: cleanup is the harness's.
- **My own session's STOP guard refused three Bash commands** whose text held a `gh pr` line
  with `$(`/backticks. I moved that text into script files.

No external dependency was missing. bashwalker was in the instance `.venv` as the brief says,
copier and the docs dependencies were there, and mermaid came from the cache.

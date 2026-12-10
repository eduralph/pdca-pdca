# Build notes — #1032 (iteration 3): gemini builder argv confinement, env pin, `.env` guard

Built on the folded base `a795b9a` (`pdca-integrate: issue_1031`: `main` + #920 + #1052 + #1053 +
#1054 + #1031; the bundle's `stack-base-tip`), in the worktree at `$PDCA_WORKTREE`. Every
`path:line` here is on that base with this patch applied, unless it says `@0304352` (the
brief's citation pin), or names gemini-cli. gemini-cli is `google-gemini/gemini-cli` at
`47337ee168e88a99efc7a3f88fefcb539156d9e6` (`main` on 2026-12-09), read through
`gh api …/contents?ref=<rev>` and re-checked this iteration.

## 0. What changed from iteration 2

| Item | v2 | v3 |
|---|---|---|
| C5: how an `--include-directories` value is resolved (carry-forward) | Python's `strip`, `os.path.expanduser` (under `$HOME`, `~user` too), then `edit_root / value` | gemini-cli's own steps, ported exactly (§1.1). Against gemini-cli's code run in node: 0 mismatches in 500,000 cases. Of 16,888 cases that reach a fenced root, v2 missed 8,201; v3 misses 0 |
| When a part is exempt as the driver's own grant | when any spelling of it lay in the bundle or this Do's output directory | only when every spelling does, so a link there that leads out counts (§1.1) |
| The "ran unconfined" reason | argv words shown raw, so a `\n` or a NEL in one split the line | shown JSON-quoted when they do not print (§2.1) |
| The pin's reading of an inherited `GEMINI_SANDBOX` | Python's `strip().lower()` | lower-cased, then trimmed as JavaScript trims, as gemini-cli does (§2.2). 0 mismatches against node in 200,000 values; v2 had 9,505 |
| T3 (carry-forward) | red, host-bound | still red, the same single test; shown on a clean export of the base again (§1.2) |
| Test | 16 tests | 25 tests: the C5 conformance cells, a link cell, the one-line cell, the pin-reading cell, a NUL cell |

The argv reading, the `.env` search set and scanner, and the retry re-scan are v2's,
unchanged. The env pin is v2's, except for how it reads an inherited value (§2.2). Everything
below describes the patch as it stands.

## 1. Carry-forward responses

### 1.1 C5 — an `--include-directories` value is resolved as gemini-cli resolves it

The finding was confirmed. v2 read `%USERPROFILE%/…` as a path relative to the cwd, while
gemini-cli reads it under its home. Checking the rest of gemini-cli's resolution turned up four
more divergences of the same kind, so the fix ports the whole pipeline rather than one prefix.

**What gemini-cli does** (`47337ee`):
1. yargs collects every value of the option. `coerceCommaSeparated`
   (`packages/cli/src/config/config.ts:124-133`, wired at `:469-476`) splits each at `,`, trims
   each part with JavaScript's `trim`, and drops the empty ones. A single empty value stays
   `['']`, which resolves to the cwd.
2. `resolvePath` (`packages/cli/src/utils/resolvePath.ts:10-26`, applied at
   `config.ts:717-720`):
   - a value whose lower-cased form starts with `%userprofile%` becomes `homedir()` + the rest;
   - else `~`, or a value starting `~/`, becomes `homedir()` + the rest. `~user` is not
     expanded;
   - then `path.posix.normalize`.
3. `homedir()` (`packages/core/src/utils/paths.ts:22-28`) is `GEMINI_CLI_HOME` when that is
   truthy, else node's `os.homedir()`: `HOME` as it stands, or the password database when
   `HOME` is unset.
4. core `Config` sets `targetDir = path.resolve(params.targetDir)` (core `config.ts:1033`).
   `params.targetDir` is `cwd`, and `cwd` is `process.cwd()` (cli `config.ts:670`, `:1047`),
   which is the physical path.
5. `_initialize` adds each pending directory (core `config.ts:1472-1475`) through
   `WorkspaceContext.addDirectory` → `resolveAndValidateDir`
   (`packages/core/src/utils/workspaceContext.ts:137-150`):
   - `path.resolve(targetDir, dir)`;
   - `existsSync` and `isDirectory`, else it throws. `addDirectory` rethrows (`:76-81`), so
     gemini-cli does not start;
   - then `resolveToRealPath`.
6. `resolveToRealPath` (core `paths.ts:502-518`):
   - `decodeURIComponent`, its errors ignored (the `file://` branch never applies, the path is
     absolute by then);
   - `path.resolve`;
   - `robustRealpath` (`:520-581`), i.e. `fs.realpathSync`.

**v2 differed in five ways.** Each is a fail-open example:
- `%USERPROFILE%`, in any case, was not expanded and stayed relative. This is the reviewer's case.
- Python expands `~user`, and gemini-cli does not. `~root/../../instance` read as `/instance`
  in v2, but as `<lane's parent>/instance` in gemini-cli.
- `GEMINI_CLI_HOME` was ignored. v2 resolved `~/x` under `HOME`; gemini-cli resolves it under
  `GEMINI_CLI_HOME`.
- The trim set differs. Python's `strip` keeps U+FEFF and strips `\x85` and `\x1c`–`\x1f`.
  - `\ufeff<root>` stayed relative in v2, but is the root in gemini-cli.
  - `\x85/../../instance` became `/instance` in v2, but is lane-relative in gemini-cli.
- v2 decoded no `%XX` escape. `%2e%2e/instance` stayed under the lane in v2, but is
  `<lane's parent>/instance` in gemini-cli (once that escaped directory exists, step 5).

**And one way after resolving.** v2 skipped a part as the driver's own grant when any
spelling of it lay inside the bundle or this Do's output directory
(`if _inside(p, d) or _inside(p, staging)`, and `_inside` matches either spelling). gemini-cli
adds the real path (core `paths.ts:516`). So a link in the bundle that leads to the instance
root widened gemini-cli's workspace, and v2 printed nothing.

**The fix.**
- `families.gemini_dirs` trims with `_JS_TRIM`, JavaScript's exact trim set
  (`template/src/pdca_harness/families.py:434-435`, used at `:529`).
- `families.gemini_include_dir` (`:557-577`) does steps 2, 5 and 6 up to the realpath. Its
  helpers are `_js_resolve` (`:533-543`, node's `path.posix.resolve`) and
  `_js_decode_uri_component` (`:546-554`).
- `leaves._gemini_home` (`template/src/pdca_harness/leaves.py:5971-5981`) is step 3. It is read
  off the effective env `_leaf_env(env, drop)` (`:5964`), which is exactly what `_invoke` starts
  the builder with (`:830`).
- `leaves._gemini_unconfined` (`:5984-6015`):
  - It resolves each part against both spellings of the cwd (`_plain(edit_root)`, `:5999`).
    gemini-cli's spelling is the real one; the other is a superset.
  - `_inside` then compares it with and without its links (`:4017-4027`). The realpath is
    gemini-cli's last step.
  - A part is skipped as the driver's own grant only when every spelling lies inside the
    bundle or this Do's output directory (`:6005`). So a link in the bundle that points at the
    instance root still counts.

**Evidence.**
- **Differential against gemini-cli's own code**, in the worktree's ignored scratch
  (`.cache/pdca-do-1032/`):
  - `gemini_resolve_diff.js` is gemini-cli's `homedir`, `resolvePath`, `coerceCommaSeparated`,
    the `path.resolve` of `workspaceContext` and `resolveToRealPath` up to the realpath. They
    are copied from the files above with only the TypeScript types stripped, and run in node
    v24.23.0.
  - `gemini_resolve_diff.py` runs the production `gemini_dirs`, `gemini_include_dir` and
    `_gemini_home` on the same corpus. It also runs v2's reading, for the record.
  - The corpus mixes `~`, `~root`, `%USERPROFILE%` in three cases, `%2e`, `%2F`, `%25`, bad and
    non-UTF-8 escapes, `%00`, `.`, `..`, `//`, `,`, JS and Python blanks and line ends, `İ`, `K`
    and `file://`, over five cwds and several `HOME` / `GEMINI_CLI_HOME` values (empty, relative,
    escaped).

  | Seed | Cases | Directories | Shipped mismatches | Reach a fenced `/w` root | v2 missed | Shipped missed |
  |---|---|---|---|---|---|---|
  | 1032 | 200,000 | 234,424 | 0 | 6,757 | 3,285 | 0 |
  | 977 | 300,000 | 351,827 | 0 | 10,131 | 4,916 | 0 |

  - An earlier corpus without the `instance` tokens also gave 0 mismatches (200,000 + 300,000
    cases).
  - With `HOME` unset, node and Python both give the password database's `/home/eddie`. With
    `HOME=''`, both give `''`.
- **Conformance regression** (`template/tests/test_builder_sandbox_gemini.py`):
  - `GeminiWidening.test_a_grant_is_read_as_gemini_cli_resolves_it` (`:453-469`) has 8
    spellings: `%USERPROFILE%`, `%userprofile%`, `~root/../../instance`, `~/instance` under
    `GEMINI_CLI_HOME`, a leading BOM, a leading NEL, `%2e%2e`, and `%2F`.
    - Each reaches the fixture's instance root only as gemini-cli reads it.
    - Each runs a full `driver.advance`, and the cell asserts that the one line names the
      instance root.
  - `test_a_grant_gemini_cli_resolves_elsewhere_prints_no_line` (`:476-482`) is the guard:
    home-relative and escaped spellings that land outside the fence print nothing.
  - `test_a_grant_through_a_link_in_the_bundle_prints_the_line` (`:484-494`) plants
    `<bundle>/escape`, a link to the instance root, and grants it. v2 launched and printed no
    line (`0 != 1`).
  - `GeminiIncludeDirReading` (`:497-539`) checks the production resolver's exact output, one
    row per rule (13 rows plus an empty home), plus the JS trim and `_gemini_home`. Every row
    is checked against the node oracle.
  - Against v2's production code, with the final test: 17 failures, which is every new cell and
    sub-cell.
    That includes both pin sub-cells of §2.2: v2 pinned `\ufeffDOCKER` and kept `\x1cdocker`.
    It also includes the link cell. The guards pass. The run used a scratch export of the base
    with v2's production hunks and this test, run as the test documents, bounded by
    `timeout 900`.

**Rejected.**
- **Expanding `%USERPROFILE%` alone**, the smallest fix for the cited case (about 2 lines). It
  leaves the other four divergences, and the differential measures each as a fail-open (v2
  missed 8,201 reaching cases). The full port costs about 35 more lines:
  - `_js_resolve`, 11;
  - `_js_decode_uri_component`, 9;
  - the body of `gemini_include_dir`, 7;
  - `_gemini_home`, 6;
  - `_JS_TRIM`, 2.
- **Resolving `~` under every candidate home** (`HOME` and `GEMINI_CLI_HOME`, as a superset).
  gemini-cli takes exactly one, and the driver knows the env it starts the builder with, so the
  exact one is available. A superset would only add spurious lines.
- **Requiring the directory to exist** (gemini-cli will not start otherwise). I kept v2's
  fail-closed choice: the driver flags a part that reaches a fenced root, whether or not it
  exists yet.
- **Asking node or gemini-cli to resolve at launch.** That adds a runtime dependency the brief
  does not have, and the driver must also judge gemini-cli versions it never ran.

### 1.2 T3 — red again, for the same pre-existing, host-bound test

Final run (`engine/scripts/run-suite.sh`, timeout 2400, on the final tree with the link cell;
it started after the last change to any file in the patch):
`PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)`. Each suite has exactly
one failing test, the same one, and 0 errors.
- **Driver suite:** `Ran 3768 tests … FAILED (failures=1, skipped=4)`. The failure is
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  `(family='claude', interactive=True)`: `['PATH'] != []`
  (`template/tests/test_leaf_workspace_admission.py:1462`).
- **Root suite:** `Ran 52 tests … FAILED (failures=1)`. The one failure is
  `test_render_and_run.RenderAndRun.test_render_then_slice`. Its stderr is the rendered
  project's suite, `Ran 3768 tests … FAILED (failures=1, skipped=28)`, with that same publisher
  failure.
- Two earlier full runs were the same, one publisher failure per suite: one before the pin
  change of §2.2 (3766 tests) and one before the link cell (3767 tests).
- T2 and the docs CI checks ran on the final docs. No docs file changed after them.

Why it is not this patch:
- **It predates this patch.** I ran it on a clean export of the base `a795b9a` (`git archive`
  into the ignored scratch dir, so nothing in the worktree changed):
  `PYTHONPATH=src python3 -m unittest tests.test_leaf_workspace_admission.PublisherLeafEnvironment`
  gave `Ran 17 tests … FAILED (failures=1)`, with `AssertionError: Lists differ: ['PATH'] != []`.
- **It is host-bound.** This host has the installer's
  `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` (root-owned, 0755). For a claude leaf,
  `_with_sandbox_bin` (`leaves.py:725-739`) puts that directory on the leaf's `PATH`
  (`sandbox_path`, `:706-722`). That is the `PATH` the test sees differ.
- **The patch does not touch it.** gemini is not a `settings_scope_argv` family, and the patch
  touches neither the publisher nor `_with_sandbox_bin`.
- No gemini test fails in either suite.

NEEDS-HUMAN: T3 stays red on this host because of the pre-existing claude publisher `PATH`
test (evidence above). Whether to require a clean rerun before accepting is your call: on a
host without the installer's `sandbox-bin/bwrap` copy, or in a checkout with a release tag,
so the update-compat legs run against one (the render test logs "No git tags found in
template; using HEAD as ref"). I did not change that test; it is outside this slice.

### 1.3 The deferred findings (not build work; facts for the human)

- **T5, named backend.** At `47337ee`, under `-s`, `config.ts:680-682` sets
  `process.env['GEMINI_SANDBOX'] = 'true'` inside `loadCliConfig` (`gemini.tsx:618`). That is
  after argv parsing (`:524`) and before `loadSandboxConfig` (`:710`).
  - So an inherited `docker`, which the driver keeps (the brief's guard cell), becomes `true`,
    and gemini-cli then picks its own backend: sandbox-exec on macOS, else docker, else podman
    (`sandboxConfig.ts:101-110`).
  - The driver keeps the value as the brief says (`leaves.py:5961`).
- **T5, provider settings and alternate home.** Docs 04's "What it does not cover"
  (`docs/04-do.md:1180-1198`) lists them. It now also lists a `.env` that sets
  `GEMINI_CLI_HOME` (§4).
- **Items 2–7** are about the brief's wording at plan time. This build follows the brief as it
  stands. Provenance (item 7) is yours to confirm.

## 2. Also new in this iteration

### 2.1 The reason stays on its one line

My NEL cell (§1.1) printed its line but failed its assertion: the reason quoted the argv value
raw, and `str.splitlines` (or a terminal, for a `\n`) broke it in two. The part naming the
instance root landed on a second line that has neither contract substring.
- `families.gemini_shown` (`families.py:504-507`) JSON-quotes a word that does not print
  (`str.isprintable`), and leaves any other word as written.
- It is used for the off words (`:499`) and for the widening value (`leaves.py:6012`).
- The `.env` and path parts were already `json.dumps`-quoted.
- Cell: `GeminiArgv.test_the_reason_stays_on_its_one_line` (`test:303-309`), with
  `--sandbox=a\nb` and `--sandbox=\x85`. Both fail on v2.

### 2.2 The pin reads an inherited `GEMINI_SANDBOX` as gemini-cli reads it

Found while re-checking `getSandboxCommand`: gemini-cli lower-cases the value, then trims it
with JavaScript's `trim` (`sandboxConfig.ts:52-58`). v2 used Python's `strip().lower()`.
- `families.gemini_sandbox_env_on` (`families.py:449-453`) is gemini-cli's reading, used at
  `leaves.py:5961`.
- **Differential** (`.cache/pdca-do-1032/gemini_sandbox_env_diff.py`, against gemini-cli's
  expression in node): 200,000 values, 30,896 of them on, 0 mismatches. v2's reading
  disagreed on 9,505.
- **None of v2's disagreements fails open.** Where v2 kept a value that gemini-cli does not
  read as on, gemini-cli refuses to start (`FatalSandboxError`, `sandboxConfig.ts:65-72`).
  Where v2 pinned a value that gemini-cli reads as on, pinning is harmless. But that builder
  died instead of running sandboxed.
- Cell: `GeminiEnvPin.test_an_inherited_value_is_read_as_gemini_cli_reads_it` (`test:336-345`).
  - `\ufeffDOCKER` is docker to gemini-cli, so it is kept. It is green on the base, so a guard,
    and red on v2, which pinned it.
  - `\x1cdocker` names no backend, so it is pinned to `true`. Red on the base and on v2.

### 2.3 A NUL

`%00` decodes to a NUL, and `os.path.realpath` raises `ValueError` on one. The part counts
("…, which the driver cannot read") and the Do still launches (`leaves.py:6009-6010`).
gemini-cli itself would not start: `realpathSync` throws, and `addDirectory` rethrows. Cell:
`test_a_grant_the_driver_cannot_read_prints_the_line` (`test:471-474`).

## 3. Source check (gemini-cli) — evidence, not a branch point

Re-checked this iteration at `47337ee`: cli `settings.ts`, `sandboxConfig.ts`, `config.ts`,
`gemini.tsx`, `utils/resolvePath.ts` and `utils/sandbox.ts`; core `utils/paths.ts`,
`utils/workspaceContext.ts` and `config/config.ts`.

**Startup order** (`packages/cli/src/gemini.tsx`):
1. `:496` `loadSettings()` calls `loadEnvironment`, so the `.env` loads **first**.
2. `:524` `parseArguments(…)`.
3. `:618` `loadCliConfig(…)`:
   - `config.ts:680-682`: `if (argv.sandbox) process.env['GEMINI_SANDBOX'] = 'true'`;
   - `:717-720`: include directories through `resolvePath`.
4. `:706` `if (!process.env['SANDBOX'] && !argv.isCommand)` → `:710` `loadSandboxConfig` →
   `getSandboxCommand`.

**Precedence of argv, process env and `.env`.**
- **`SANDBOX`.** Set to any non-empty value, from the environment or a `.env`, it means no
  sandbox: `gemini.tsx:706` skips the relaunch, and `sandboxConfig.ts:46-49` returns `''`.
- **`GEMINI_SANDBOX`.** When non-empty after lower-casing and trimming, it **replaces** the argv
  and settings value (`sandboxConfig.ts:51-57`, "environment variable takes precedence over
  argument").
- **Argv** beats settings (`sandboxConfig.ts:130`).
- **`.env` keys** are set only when absent from the environment (`settings.ts:788-791`).
  - An untrusted workspace loads only `AUTH_ENV_VAR_WHITELIST` (`:93-99`, `:774-781`).
  - A project `.env` skips `DEFAULT_EXCLUDED_ENV_VARS` (`:86-91`, `:783-786`). Neither
    sandbox key is excluded.
- **Net effect at this revision.** Under `-s`, `GEMINI_SANDBOX` ends `true` whatever the
  environment or a `.env` said. Only `SANDBOX` can still switch the sandbox off.
  - The driver does not rely on that: the brief's behaviour fails closed under either
    precedence.
  - The `.env` line is the guarantee for `SANDBOX`, which `drop_env` cannot reach in a file.

**Values of `GEMINI_SANDBOX`** (`sandboxConfig.ts`):
- `1` and `true` turn the sandbox on (`:58`). gemini-cli then picks sandbox-exec on macOS, else
  docker, else podman, else it throws (`:101-118`).
- `0`, `false` and empty turn it off (`:59-63`).
- Any other value must be in `VALID_SANDBOX_COMMANDS` (`:26-33`): docker, podman, sandbox-exec,
  runsc, lxc, windows-native. Anything else throws (`:65-72`), and so does a missing command
  (`:86-91`).

**`.env` search order** (`settings.ts:618-655`, `findEnvFile(cwd, isTrusted, ignoreLocalEnv)`):
- From `path.resolve(cwd)` up to `/`, in each directory:
  1. `<dir>/.gemini/.env`, if the workspace is trusted;
  2. `<dir>/.env`, unless `ignoreLocalEnv` is set, except in `homedir()`.
- After `/`: `homedir()/.gemini/.env` (trusted only), then `homedir()/.env`.
- The first that exists loads (`:764-765`, `readFileSync` + `dotenv.parse`). A read error is
  ignored (`:794-796`).
- The driver reads every file in the brief's fixed set, because trust and `--ignore-env`
  decide which one loads.

**Include directories under each backend** (`packages/cli/src/utils/sandbox.ts`):
- **docker / podman.** gemini-cli re-runs inside the container with `HOME=/home/node`
  (`:642-643`), and only the workdir mounted (`:574-588`), so an unmounted include directory
  is not there.
- **Seatbelt.** It gets `INCLUDE_DIR_n` from the outer process's workspace context
  (`:302-370`).
- **Tool sandboxing.** It gets the pending include directories (core `config.ts:1047-1059`).
- The host-side resolution the driver mirrors is what the last two receive. The driver flags a
  reaching part whatever the backend, as the brief rules.

## 4. Channels outside the brief's coverage — record only, no guard code (per the brief)

All but the settings `includeDirectories` one are listed in docs 04's "What it does not cover"
(`docs/04-do.md:1180-1198`).

- NEEDS-HUMAN (new): a `.env` that gemini-cli loads in a trusted workspace can set
  `GEMINI_CLI_HOME`. It is not on the untrusted whitelist, `settings.ts:93-99`. That moves the
  two `homedir()` `.env` locations (`settings.ts:642`, `:647`) and where a `~` or
  `%USERPROFILE%` directory resolves (`resolvePath.ts:16`, `:22`). The driver resolves under
  the env it starts the builder with.
- NEEDS-HUMAN (new): settings `context.includeDirectories` go through the same `resolvePath`
  (`config.ts:718-719`). They sit in the settings files, which the driver does not read (the
  item below).
- NEEDS-HUMAN: `GEMINI_CLI_HOME` in the environment moves the `.env` home. The driver reads
  `$HOME`'s, as the brief fixes the set.
- NEEDS-HUMAN: `GEMINI_CLI_IDE_WORKSPACE_PATH` (`config.ts:725-741`) adds workspace directories,
  from the environment or a `.env`.
- NEEDS-HUMAN: `-w` / `--worktree` (`gemini.tsx:499-508`, `config.ts:144`, `:323`) moves
  gemini-cli into a worktree of its own before it loads its config.
- NEEDS-HUMAN: each of these can come from the environment or a `.env`, and each widens a
  running sandbox rather than switching it off:
  - `SANDBOX_MOUNTS` (`sandbox.ts:670-672`);
  - `SANDBOX_FLAGS` (`:558-560`);
  - `SEATBELT_PROFILE` (`:204`);
  - `GEMINI_SANDBOX_IMAGE` (`sandboxConfig.ts:154-158`).
- NEEDS-HUMAN: the settings files (user; workspace `.gemini/settings.json`, which survives the
  lane clean like an ignored `.env`; system; `GEMINI_CLI_SYSTEM_SETTINGS_PATH`,
  `settings.ts:110-111`) carry `tools.sandboxAllowedPaths` (`config.ts:940-944`) and
  `context.includeDirectories`.

## 5. What the patch does, by file

**`template/src/pdca_harness/families.py`** (+164). Data and pure functions, beside #1031's
codex reader. There is no new `FamilyProfile` field, so no `[families.*]` key, no `resolve`
validation, and no `pdca.toml.jinja` or docs-09 change. #1031's `_STRING_LISTS` (`:105`) is
untouched.
- `import urllib.parse` (`:27`).
- `GEMINI_DIR_OPTIONS` (`:429`), `_JS_TRIM` (`:434`), `_URI_BAD_ESCAPE` (`:437`), `_USERPROFILE`
  (`:439`), `_GEMINI_SANDBOX_ON` / `_OFF` (`:441-442`) and `GEMINI_SANDBOX_ON_VALUES` (`:445`).
- `gemini_sandbox_env_on` (`:449`), `gemini_sandbox_signals` (`:456`), `gemini_argv_unconfined`
  (`:489`), `gemini_shown` (`:504`), `gemini_dirs` (`:510`), `_js_resolve` (`:533`),
  `_js_decode_uri_component` (`:546`) and `gemini_include_dir` (`:557`).

**`template/src/pdca_harness/leaves.py`** (+201/−9).
- `_Launch` gains `drop_env` and `dotenv_from` (`:4912-4914`).
- `_builder_launch` routes gemini to `_gemini_launch` (`:5796-5797`).
- `_gemini_launch` (`:5937`):
  - the grants are unchanged (the bundle and the output dir);
  - the argv is read over `_spawn_argv(…)`, the composition `_invoke` spawns;
  - the pin is `GEMINI_SANDBOX=true` under an on argv, unless gemini-cli already reads the
    inherited value as on (`:5961-5962`);
  - `SANDBOX` is always dropped (`:5963`);
  - the home comes from the effective env (`:5964`).
- `_gemini_home` (`:5971`) and `_gemini_unconfined` (`:5984`), as described in §1.1.
- The `.env` guard is v2's: `_gemini_dotenv_files` (`:6018`), `_dotenv_sandbox_keys`
  (`:6027`), `_dotenv_sandbox_key` (`:6037`) and `_gemini_dotenv_found` (`:6072`).
- `_do_build_launch`:
  - the retry re-scan is in `prompt_for` (`:6417`, `:6445-6450`);
  - `drop_env=launch.drop_env` (`:6477`) is forwarded to `_invoke` → `_leaf_env(env, drop_env)`
    (`:830`).
- Unchanged:
  - `_unconfined_why` (`:4124`; gemini is in `_SANDBOX_FAMILIES`, `:3979`);
  - `_after_builder` (`:6084`);
  - the Check path's "Taken at their WORD" note (`:7790`, `@0304352:5437-5438`).

**`docs/04-do.md`** (+80/−4).
- The section "How the gemini builder is confined (issue #1032)" (`:1127-1198`). New this
  iteration:
  - the resolution list (`:1141-1150`);
  - the NUL sentence (`:1152`);
  - the pin's reading (`:1158-1160`);
  - the `.env`-set `GEMINI_CLI_HOME` residual (`:1196-1198`).
- Links to it from the output-directory paragraph (`:792`) and from the #977 status paragraph
  (`:909-912`).

## 6. Decisions

- **The pin applies only when the argv has an on word.** Under an unconditional pin, a
  deliberately sandbox-less gemini builder on a host with no docker or podman would die with
  `FatalSandboxError` rather than run. That is a behaviour change outside this slice. Every
  brief cell uses `-s`.
- **`SANDBOX` is always dropped for gemini.** gemini-cli takes it to mean "already inside a
  sandbox", which a Do builder never is.
- **Every `.env` in the set is read, not only the first.** Which one loads depends on trust
  and `--ignore-env`, which the driver cannot see.
- **The `.env` scanner is a linear-time superset of dotenv.** This is v2's, measured there.
- **Directory resolution is an exact port, not a superset** (§1.1). A superset only where it
  is free: both cwd spellings, and links read and not.
- **The exemption for the driver's own grants takes the strict side.** Every spelling of a
  part must lie inside the bundle or this Do's output directory (§1.1).
- **Readings follow gemini-cli exactly**: JS trim, `toLowerCase` then `trim`,
  `decodeURIComponent`, `path.resolve`. Each is differentially checked against gemini-cli's own
  code.
- **No new `FamilyProfile` fields**, as in v2. #1031 chose a fixed reader for one CLI, and this
  mirrors it.
- **No `-x` on the lane clean.** It is out of scope by the brief.

## 7. Test — `template/tests/test_builder_sandbox_gemini.py` (25 tests, with subTests)

**The brief's fixture.**
- `leaves._invoke_leaf_resilient` is monkeypatched to record `workdir`, `extra_argv`, `env`,
  `drop_env` and the call count.
- The effective env is `leaves._leaf_env(env, drop_env)`, computed inside the fake, under the
  cell's `os.environ`.
- `driver.advance` runs from PLANNED in a lane, with `HOME` at `<tmp>/home`.
- `_do` now also clears an inherited `GEMINI_CLI_HOME` (`test:233`), so a host's value cannot
  move a cell's `~`.
- Only `driver`, `families`, `leaves`, `state` and `config` are imported, all on `main`. New
  symbols are reached through `getattr`.

**C4**, run with the project's gate (`engine/scripts/run-verify.sh`, timeout 1200, on the
final `patch.diff`):
- **Green leg:** `Ran 25 tests … OK`.
- **Red leg** (production hunks reverted, test kept): `Ran 25 tests … FAILED (failures=51)`.
  Every failure is an AssertionError; there are 0 errors and no `_FailedTest`.
- **The 51 by group:**
  - 13 dotenv spellings;
  - 9 off argvs;
  - 8 resolution spellings;
  - 4 operator grants;
  - 2 one-line;
  - 1 each: NUL, spawned env, `\x1cdocker` pin, `GEMINI_SANDBOX=false`, `SANDBOX=1`, lane
    `.env`, lane `.gemini/.env`, ancestor `.env`, `$HOME/.env`, retry, `[families.gemini]`
    override, the link cell, and the three `GeminiIncludeDirReading` tests.
- **Green on both legs (the guards):**
  - the clean `-s` argvs;
  - inherited `docker`;
  - the `\ufeffDOCKER` sub-cell;
  - a `.env` naming neither key;
  - the driver-only grants;
  - grants that resolve elsewhere.
- **Verdict:** `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.

### Refuting my own test

- **(a) Genuine red? Yes.**
  - With the production hunks reverted and the test kept, there are 51 assertion failures and
    no import or load error.
  - Against v2's production code, the 17 new cells and sub-cells fail and the rest pass.
  - The `\x85` cell showed it can fail for the right reason: it caught the line-splitting
    defect (§2.1) before I fixed it.
- **(b) Production path? Yes.**
  - `driver.advance` → `_do_build_command` → `_do_build_launch` → `_builder_launch` →
    `_gemini_launch` → `_gemini_unconfined` / `_gemini_home` → `families.gemini_dirs` /
    `gemini_include_dir`. Along the way run the real lane (`worktree.ensure`), the real
    `_after_builder` line and the real `prompt_for` retry hook.
  - Only the process spawn is faked, and in `GeminiSpawnedEnv` not even that.
  - `GeminiIncludeDirReading` calls the production functions themselves, not a copy. The copy
    of gemini-cli's code lives only in the out-of-tree oracle.
- **(c) Fixture includes the fault? Yes.** Each widening cell feeds the operator spelling that
  reaches the fixture's real instance root (`<tmp>/instance`) under gemini-cli's resolution.
  - `HOME` is the temp home.
  - `GEMINI_CLI_HOME` is set in `os.environ` for its cell, so the effective env carries it as
    gemini-cli would get it.
  - The env cells inherit the real bad values, and the `.env` cells plant real files.
  - The link cell plants a real link in the real bundle, pointing at the real instance root.
- **Honest limits.**
  - No real gemini-cli ran: gemini-cli is not installed on this host, and its sandbox needs
    docker or podman. The brief fakes the builder in every gated cell by design, so this is no
    undeclared dependency.
  - "gemini-cli would add that directory" rests on the source reading plus the node
    differential, which runs gemini-cli's own resolution code but not the CLI.
  - For the `%2e%2e` / `%2F` cells, gemini-cli would only widen if the escaped directory
    existed in the lane, and otherwise it would refuse to start. The driver flags it either way.
  - Resolving against both spellings of the cwd has no cell of its own. On this host the lane's
    path holds no link, so the two spellings coincide. The second spelling can only add lines.

  **Live check, if you want one** (v2's §7 steps, plus the resolution):
  1. Install gemini-cli and docker or podman, or use macOS for seatbelt, where include
     directories reach the profile.
  2. Configure a gemini command-mode Do builder with `-s` and run a Do. Expect no line.
  3. Add `--include-directories %USERPROFILE%/<path of the instance root under $HOME>` and run
     again. Expect the line, naming the instance root.
  4. Write `SANDBOX=1` into `<checkout>.pdca-wt/.env` and run again. Expect the line naming that
     file, and no container started.

## 8. Other gates and commit-readiness

- **T3:** §1.2.
- **C5-prod-path** (`engine/scripts/run-prod-path.py`): `1 added driver-suite test(s) import the
  production package 'pdca_harness'`.
- **T2** (`engine/scripts/run-docs-check.sh`, re-run on the final docs into `t2-final.log`):
  `lint_docs: OK`; `render_site: wrote 76 page(s)`; `link audit OK`. The earlier `t2.log` is
  older than the last reflow of `docs/04-do.md` (`:1158-1162`), so I ran T2 again.
- **Docs CI** (`.github/workflows/docs-check.yml`, each checker from the base commit, re-run on
  the final docs):
  - `docs_links: 669 relative links in 82 Markdown files, 0 broken`;
  - `adr_index: 16 ADRs, 0 problems`;
  - the checkers' own 6 tests OK.
- **Pre-commit** (`.pre-commit-config.yaml`): rc 0 and no leaks, on each of the four files
  and on `patch.diff`.
  - The gitleaks is the one the hook pins (`83d9cd68`, v8.30.1), in pre-commit's own build.
    My earlier run used a local 8.21.2 instead.
  - It ran with the hook's policy: `GITLEAKS_CONFIG` is the git dir's
    `secret-guard-gitleaks.toml`, gitleaks' built-in rules.
  - It ran with the hook's flags: `stdin --no-banner --redact --ignore-gitleaks-allow`, as
    `gitleaks-staged-blobs` runs it.
  - There is no `.gitleaksignore`.
  - No `.env` or other machine-local file is in the patch; the test makes its `.env` files in
    temp dirs at run time.
  - No Python formatter is configured.
  - Every added line is at most 100 columns.
  - No invisible character is written raw: each is a `\u` / `\x` escape (the Edit tool's
    escape bug from v2 recurred, and was fixed the same way).
- **Template:** copier's `builder_family` choices are claude, codex and other, and
  `template/pdca.toml.jinja` has no gemini branch, so the template needs no change.
- **`patch.diff`** has 4 files:

  | File | Lines |
  |---|---|
  | `docs/04-do.md` | +80/−4 |
  | `families.py` | +164 |
  | `leaves.py` | +201/−9 |
  | test | +543 |

  - It applies forward to `a795b9a` (`git apply --cached --check` against a scratch index of
    that tree).
  - It reverse-applies to the worktree, and equals the worktree's diff byte for byte after
    each C4 run.
  - The bundle's `template/tests/test_builder_sandbox_gemini.py` is byte-identical to the
    worktree's.

## 9. Housekeeping

- **A file outside the roots, my slip.** I first saved gemini-cli's `config.ts` to
  `/dev/shm/gemini-config-ts.txt`. I moved it (`mv`) into the worktree's ignored scratch
  straight away, so nothing of mine is left there.
- **Scratch inside the worktree**, under the git-ignored `/.cache/pdca-do-1032/`:
  - gemini-cli sources (`gemini-*.txt`);
  - the differential scripts (`gemini_resolve_diff.{js,py}`, `gemini_sandbox_env_diff.py`);
  - the gate logs (`c4.log`, `c4-link.log`, `t2.log`, `t2-final.log`, `t3.log`,
    `t3-final.log`, `t3-link.log`), `v2-run.log` and `gitleaks.err`;
  - `base.idx` (the forward-apply index), `base-tree/` (the clean base export for the T3 check)
    and `v3-wip.diff` / `v3-final.diff` (my diff, saved while v2's production ran);
  - `docs-v2/` (v2's docs, rebuilt to diff against v3's) and `v2-tree/` (the base with v2's
    production hunks and this test, for the v2 run);
  - `now.diff` / `now-full.diff` (the worktree's diff, compared with `patch.diff`).

  They are left for the harness.
- **Outside the roots, not mine:**
  - `/tmp/gemini_{config,sandbox,settings}_ts.txt` are v1's; I did not touch them.
  - The project's runners made their usual `mktemp` dirs, and removed them. So did the test
    itself in the v2 run (`tempfile.mkdtemp`, removed by its own cleanup).
- **A no-op, confirmed.** My first rebuild of v2's docs ran `git apply` inside the repo. git
  skips paths outside the current directory there, so it changed nothing. I confirmed that
  the worktree still equals `patch.diff`, then ran it again with discovery capped at the
  scratch dir.
- Nothing was deleted (no `rm`).
- **Not done:** no push, no PR, nothing marked ready.

# Build notes: #1098, attempt 4 (builder-sandbox-gemini-argv-and-launch-env)

**Base.** eduralph/pdca-harness `main` @ `f2a472e` ("Merge pull request #1096"). That is plain
`main` with #1031 merged, which is the base the sign-off asks for. The brief cites `f475324`, so
per its citation pin each symbol was located by name. Below, **base** means `f2a472e` and
**patch** means the patched tree.

**Artifacts.**

- `patch.diff`: 4 files, +850 / -13, sha256 `5f0a3afd…c25afd7`:
  - `docs/04-do.md` +106 / -3;
  - `template/src/pdca_harness/families.py` +210;
  - `template/src/pdca_harness/leaves.py` +93 / -10;
  - `template/tests/test_builder_sandbox_gemini.py` +441 (new).
- A copy of the test, byte-identical to the worktree's.
- These notes.

**Bottom line.**

- **Approach:** attempt 3's, kept as the sign-off asked. It applies unchanged to `f2a472e`.
  This attempt makes four small edits on top (§1.2).
- **No external dependency is declared.** The T3 publisher `PATH` failure is #1066 and depends on
  the host, per the sign-off (§5.7).
- **Gates:**
  - C4 passes: 19 tests green with the fix, and red without it (52 failing subtests, no import
    failure).
  - T2, host-CI docs and C5 are clean.
  - T3 (advisory) fails one test, the same on base `f2a472e` and on the patch: the publisher
    `PATH` test, #1066. The +19 tests are the new file's (§5.7).
- **Mutation check:** 15 mutants, every rule of the reader and of the env hold. Every mutant
  turns at least one cell red, so none survives (§5.2).
- **Differential against gemini-cli v0.73.0's own parser:** 0 argvs where the driver reads the
  sandbox as on and gemini-cli runs without it (§5.3):
  - attempt 3's 105,583 argvs, re-run;
  - a new exhaustive set of 22,620 argvs over this review's focus words;
  - 34 targeted argvs;
  - all 50 test-table argvs.
- **Live:** 16 cells, real gemini-cli 0.73.0 with a fake `docker`. Every held cell begins the
  docker sandbox launch. The two unheld controls show the lane's `.env` really switching the
  sandbox off (§5.5).

---

## 1. What this attempt does, and why

### 1.1 The carry-forward

- **"Rebuild on the current base (#1096 is merged, so plain main)":** done.
  - The worktree is `main` @ `f2a472e` (`git rev-parse main origin/main` both give `f2a472e6…`).
  - Attempt 3's `patch.diff` passes `git apply --check` there.
- **"Do not re-declare it as a dependency":** done.
  - These notes declare no external dependency, and hold no line in the driver's declaration
    format.
  - T3 is reported as it ran (§5.7). Its one failing test is the same on base and patch.
- **"Keep attempt 3's approach":** done.
  - The argv reader (`families.gemini_argv_unconfined`) is unchanged in logic.
  - So are the `SANDBOX=''` / `GEMINI_SANDBOX` holds (`leaves._gemini_sandbox_env`).
- **"Scope stays two keys":** done.
  - Only `SANDBOX` and `GEMINI_SANDBOX` are held.
  - `GEMINI_SANDBOX_IMAGE`, `SANDBOX_FLAGS`, `SANDBOX_MOUNTS` and `SEATBELT_PROFILE` stay
    documented residuals (patch `docs/04-do.md:1213-1215`).
- **"The reviewer must examine iteration 3's new argv-reading rules":** that is review work, not
  build work.
  - To make it checkable, §3 sets out each rule with the gemini-cli / yargs line it follows.
  - §5.2 to §5.4 show that each rule is bound by a test cell and agrees with gemini-cli's own
    parser.

### 1.2 The four edits on top of attempt 3, and why

1. **`gemini_argv_unconfined` docstring reflowed** (patch `families.py:578-581`). Attempt 3 left a
   stray break ("A word either / parse does not read…"). No code change.
2. **`_gemini_launch` docstring reflowed** (patch `leaves.py:5919-5924`). It had a stray
   "switches it on" line. No code change.
3. **The docs-presence test now matches its heading as a line start, not as a substring**
   (patch `test_builder_sandbox_gemini.py:422-437`).
   - Why: the rubric's "Hand-written Markdown parsing" rule says section names match "exactly or
     as a documented prefix, never as any substring".
   - Attempt 3, like its peer (`test_builder_sandbox_claude.py:1986-1998` on base), split the
     text on `"### Where the gemini builder runs"`, which a deeper `#### Where the gemini
     builder runs` line would also match.
   - The test now:
     - takes the one line that starts with that heading (a documented prefix: the heading is
       `### Where the gemini builder runs (issue #1098)`, patch `docs/04-do.md:1127`);
     - asserts there is exactly one;
     - reads up to the next `#` / `##` / `###` heading.
   - It is still modelled on the peer and asserts the same five strings the brief names.
4. **One `ON` cell: `["gemini", "-s", "-p", "-"]`** (patch `test_builder_sandbox_gemini.py:236`).
   - Why: the extended mutation check (§5.2) found one rule that no cell bound. A one-value
     option (`nargs: 1`) takes any word but `-<non-digit>`, so it takes a lone `-` too. This is
     yargs-parser's `eatNargs`, bundle `gemini-RCN4S65C.js:1070`
     `!args2[ii].match(/^-[^0-9]/)`, which production mirrors at `families.py:504`.
   - Without that rule the reader would leave `-p -` unread and print the line. That is fail
     closed, but wrong.
   - gemini-cli runs `-s -p -` sandboxed: the oracle shows it, and live it began the docker
     launch.
   - The cell is a guard, green both ways under C4. It turns that mutant red.

Nothing else changed. `diff iteration-v3/patch.diff patch.diff` shows only these hunks.

## 2. The change, file by file (citations: base `f2a472e` → patch)

### `template/src/pdca_harness/families.py`

- `import collections.abc` (patch `:24`, after base `:22-23`), for `_gemini_parse`'s
  `known: collections.abc.Container[str]`.
- New block after `codex_dirs` (base `:411-414`), patch `:417-623`:
  - **Header comment on gemini-cli's two parses,** `:417-430`.
  - **`_GEMINI_OPTIONS`** (`:439-453`): every option the default command declares, with its
    kind and alias. Copied from `config.ts:177-187`, `:294-512` and `:514-517`.
  - **`_GEMINI_NAMES`** (`:456-459`): name, alias, camelCase and dashed spellings.
  - **`_GEMINI_GLOBAL`** (`:461`): what the first parse knows.
  - **`_GEMINI_OWN`** (`:465`): options that make gemini-cli start no sandbox.
  - **`_GEMINI_COMMANDS`** (`:468-469`): the subcommands and their aliases.
  - **`_GEMINI_NEGATIVE`** (`:471`): yargs-parser's `negative`.
  - **`_JS_TRIM`**, **`GEMINI_SANDBOX_ON_VALUES`** and **`gemini_sandbox_env_on`**
    (`:474-487`): how gemini-cli reads `GEMINI_SANDBOX`.
  - **`gemini_shown`** (`:490-493`): keeps a reason on one line.
  - **`_gemini_takes`** (`:496-505`): which word an option takes as its value.
  - **`_gemini_parse`** (`:508-564`): one yargs-parser pass.
  - **`gemini_argv_unconfined`** (`:567-623`): the verdict.
- No new profile field. The gemini profile (base `:145-149`) is untouched, so #1031's validator is
  not involved. The brief's "only if unavoidable" holds.

### `template/src/pdca_harness/leaves.py`

- **Comments naming the gemini screen:**
  - `_spawn_argv` docstring (base `:212-213` → patch `:212-213`);
  - `_invoke` comment (base `:815-816` → patch `:815-816`).
- **`_Launch.drop_env`** (patch `:4912`, after base `:4911`): what the leaf must not inherit. It
  defaults to `()`, so the claude, codex and generic launches are unchanged.
- **`_builder_launch`:**
  - docstring gemini bullet (patch `:5736-5738`);
  - gemini dispatch to `_gemini_launch` (patch `:5793-5794`). It sits before the generic return
    (base `:5789-5797`) and after the `cwd_discovery` and codex branches, so a gemini profile set
    to `cwd_discovery = true` keeps its existing unconfined line;
  - comment (patch `:5795-5802`).
- **New `_gemini_launch`** (patch `:5908-5931`):
  - It composes the argv `_invoke` spawns with `_spawn_argv` (base `:205`), using the same
    `extra`, `_BUILDER_STREAM` and `profile`. The `profile` goes back through `_Launch.profile`,
    so the screen and the spawn cannot read different argvs. This is the pattern of
    `_codex_launch` (base `:5809-5830`).
  - An unconfined verdict goes to `_Launch.unconfined`, and the env is left as it is. The
    existing `_after_builder` (base `:5901-5915`) prints the one "ran unconfined" line.
  - Otherwise `drop_env=_gemini_sandbox_env(env)`.
- **New `_gemini_sandbox_env`** (patch `:5934-5980`):
  - It holds `SANDBOX` present and empty.
  - It holds `GEMINI_SANDBOX` present and enabling. An inherited enabling value such as `docker`
    is kept.
  - On a Windows-like host it also handles other-case names. The seam (`:5960`,
    `os.name == "nt" or bool(effective.get("PATHEXT"))`) is the one `_publisher_gits` uses at
    base `:9979-9980`.
- **`_do_build_launch`:** passes `drop_env=launch.drop_env` to the builder's
  `_invoke_leaf_resilient` call (base `:6276-6286` → patch `:6358-6369`), which hands it to
  `_invoke` (`drop_env`, base `:756`, applied at `:830`).
- **Unchanged:** `_unconfined_why` (base `:4124-4130`) and `_after_builder`. The line comes from
  `_Launch.unconfined`, as codex's does since #1031.

### `docs/04-do.md`

- The #977 status paragraph (base `:904-912` → patch `:904-915`) names #1098 and #1099.
- New section `### Where the gemini builder runs (issue #1098)`, patch `:1127-1226`, before base
  `:1124` (`### What Do produces`, now patch `:1227`). It covers:
  - **its argv** (`:1133-1174`): the two parses, on / off / a command of its own / not read, and
    both `help` rules;
  - **its environment** (`:1176-1204`): `SANDBOX`, `GEMINI_SANDBOX`, the `.env` presence rule,
    the child's own `SANDBOX`, and case-insensitive names;
  - **what it does not cover** (`:1206-1226`):
    - the v0.73.0 pin on `settings.ts:789` and `config.ts:680-682`;
    - the other sandbox variables;
    - lane cleaning without `-x`;
    - the native-Windows residual.

### `template/tests/test_builder_sandbox_gemini.py` (new)

- **Fixture:** the brief's own.
  - `_Fake` (`:107`) patches `leaves._invoke_leaf_resilient`. It records `workdir`,
    `extra_argv`, `env`, `drop_env` (from `**kw`, default `()`) and `profile`. It also records
    the effective env `_leaf_env(env, drop_env)`, under the cell's `os.environ`. The call count
    is `len(calls)`.
  - `_Lane` (`:130`) runs `driver.advance` from PLANNED in a lane, with `HOME` at a temp dir.
- **What gemini-cli reads:** `gemini_reads` (`:64-69`). The presence rule is stated once there,
  citing `settings.ts:789`.
- **Tables:** `ON` `:232`, `VALUES` `:240`, `OFF` `:246`, `UNREAD` `:256`, `COMMANDS` `:264`,
  `LAUNCHERS` `:272`.
- **Classes:** `GeminiArgv` `:277`, `GeminiEnv` `:342`, `GeminiDocs` `:422`.
- **Imports:** only `driver`, `leaves`, `state`, `config` and `_leaf_env`, all on base. So the C4
  red leg loads and fails on assertions, never on an import.

## 3. The argv reader's rules, for review

These are the parts the sign-off asks the reviewer to examine. Each rule is listed with what it
follows in gemini-cli v0.73.0:

- the source (`config.ts`, copied in `sources/`);
- the yargs / yargs-parser in the bundle gemini-cli actually loads. `bundle/gemini.js` imports
  only `gemini-RCN4S65C.js`; the two other `gemini-*.js` in that directory are not loaded.

### 3.1 Two parses (option values vs subcommands)

yargs parses gemini-cli's argv twice. The reader does the same: `_gemini_parse` runs twice, at
patch `families.py:587-588`.

- **First (top-level) parse.**
  - It knows only `isCommand`, `debug` (`config.ts:177-187`), `help` and `version`
    (`:514-517`): `_GEMINI_GLOBAL`.
  - Every other option is unknown to it. An unknown option takes the next word as its value
    unless that word looks like an option:
    - after a long option: any word but `-…` (bundle `:919`);
    - after a one-letter option: any word but `-x` / `--x`, so it takes `--` too
      (`/^(-|--)[^-]/`, bundle `:990`).
  - The first positional word routes a subcommand: `mcp`, `extensions` / `extension`, `skills`
    / `skill`, `hooks` / `hook`, `gemma`, `models` (`config.ts:284-289`; yargs bundle
    `:5043-5047`). `-s` and `--sandbox` are unknown here, so `gemini -s models` runs no `models`.
  - Patch `:612-613`: "runs gemini-cli's `X` command".
- **Second parse (the default command `$0 [query..]`, `config.ts:292-513`).**
  - It knows every option. A boolean takes only a following `true` / `false`.
  - The last value given to `sandbox` decides (patch `:606-611`).
  - Value-taking follows `_gemini_takes` (patch `:496-505`), as the table below shows.

| Kind | Options (examples) | Takes as its value | yargs-parser (bundle) |
| --- | --- | --- | --- |
| `bool` | `-s`, `-y`, `--isCommand` | `true` / `false` only | long `:922`, short `:993` |
| `one` | `-p`, `-m`, `-o`, `--approval-mode`, `nargs: 1` | any word but `-<non-digit>` (so `-`, `-5`, `-1x` too) | `eatNargs` `:1051-1086`, rule `:1070` |
| `list` | `--include-directories`, `-e`, `--policy`, `array` + `nargs: 1` | any word but `-…` | `eatArray` `:1088-1118` |
| `str` | `-r`, `-w`, `--delete-session`, `--query`, unknown | any word but `-…`; after a one-letter option, any word but `-x` / `--x` | long `:919`, short `:990` |

- The long-option branch is bundle `:909-929`, and the short-option run is `:947-1003`.
- A negative number is always a value (`negative`, `:799`).
- `one` and `list` options with no value make gemini-cli refuse the argv ("Not enough arguments",
  `eatNargs` `:1065` / `:1076`, `eatArray` `:1114`). The reader marks the option unread, which
  fails closed.
- `--query` (the `[query..]` positional) is read as `str`, taking one word. I checked this
  against the oracle in this attempt:
  - `-s mcp help --query a b` is sandboxed, with no `isCommand`;
  - `-s --query a b` is sandboxed.
- **Verified by:** the differential (§5.3), and the mutants "one parse" and "an option a parse
  does not know takes no value" (§5.2).

### 3.2 The `help` rules

yargs pops a parse's last positional `help` and sets `helpOptSet` (bundle `:5029-5034`).

- **Pop in the first parse.**
  - `skipRecommendation` is then true (`:5039`), so the default command does not run (`:5064`).
  - gemini-cli continues with the first parse's own argv. There `-s` is an unknown key, not
    `sandbox`.
  - The reader marks that `help` unread, which fails closed (patch `:589-594`).
  - Example: `-s true help` → no sandbox (oracle and live).
- **Pop in the second parse, after a subcommand's name.**
  - The help is shown, so yargs skips positional population, and `argv._` keeps its words.
  - The global middleware (`config.ts:226-229`) then sets `isCommand` from `argv._[0]`.
  - gemini-cli runs the agent unsandboxed (`gemini.tsx:706`, bundle `:19719`).
  - The reader prints the line (patch `:614-619`). Example: `-s mcp -y help` (oracle `isCommand:
    true`; live: 0 docker calls, and the agent ran).
- **A `help` the first parse took as a value**, with nothing or a non-command word before it in
  the second parse, stays sandboxed. Examples: `-s help`, `-s fix -y help`. Both are `ON` cells,
  confirmed by the oracle and live.
- **Verified by:** the mutants "drop the second-parse rule", "drop the first-parse rule" and
  "widen it" each turn a specific cell red (§5.2).

### 3.3 `argv[0]` and launchers

- `argv[0]`'s basename must be `gemini` (patch `:583-586`). Anything in front of gemini-cli
  hands it what the driver cannot read, so it prints the line. Examples:
  - `timeout -s KILL`, whose `-s` is timeout's signal flag;
  - `env SANDBOX=1`;
  - `npx`, `node`.
- The memory-cap wrapper is added by `_invoke` after composition (base `:825-826`), never by
  `_spawn_argv`, so it never moves `argv[0]`.
- `gemini.cmd` / `gemini.exe` and a backslash path are not read as `gemini`. That fails closed
  and is documented (patch `docs/04-do.md:1221-1223`).
- **Verified by:** the mutant "read whatever starts the argv" turns all 4 `LAUNCHERS` cells red.

### 3.4 What is left unread (fail closed, documented at patch `docs/04-do.md:1166-1170`)

- `---…` (positional in yargs-parser, `:889`).
- `-m5`, `-s5`, `-s-`, `-1x` after a short option, `--sandbox.x`, newline keys.
- A valueless `one` / `list` option.
- A first-parse `help`.

Each of these prints the line. None is a realistic builder argv.

## 4. gemini-cli v0.73.0, as relied on

Installed at `~/.local/lib/node_modules/@google/gemini-cli`, `package.json` `"version":
"0.73.0"`. Every source line below was re-read for this attempt.

- **Loader side: the presence test.**
  - Verbatim from `sources/gemini-cli-v0.73.0/packages-cli-src-config-settings.ts.txt:789`:
    `          if (!Object.hasOwn(process.env, key)) {`
  - That is a **presence** test (`Object.hasOwn`), not a truthiness test. A key that is present,
    even empty, is never filled from a `.env`. A dropped key would be.
  - That is why `SANDBOX` is held present and empty rather than dropped. The mutant
    "drop-only SANDBOX" (the #1032 ruling's wording) turns 11 cells red, the `.env` ones among
    them, as the brief predicts.
  - The `.env` search is `findEnvFile`, `settings.ts:618-656`: `<dir>/.gemini/.env` when trusted,
    then `<dir>/.env`, up to `/`, then `$HOME`.
- **Reader side: no read of `SANDBOX` treats `""` as set.** I listed every distinct
  `env["SANDBOX"]` read in all bundle files, loaded or not. Each is one of:
  - a truthiness test (`if (process.env["SANDBOX"])`, `!…`, `!!…`);
  - a comparison with a non-empty literal (`=== "sandbox-exec"`);
  - an assignment to a variable later tested for truth.

  In the loaded file: `gemini-RCN4S65C.js:8404` (`getSandboxCommand`), `:19719` (main's sandbox
  gate, `if (!process.env["SANDBOX"] && !argv.isCommand)`), and `:16921-16923`. In its chunks:
  `chunk-57BXDRHO.js:141`, `chunk-ZNXJHYID.js:263290`, `:263296`, `:312154`, `:328955`, `:363129`
  and `:374629`. This matches the brief's partial list (`index.ts:60`, `gemini.tsx:706`,
  `sandboxConfig.ts:47`, `storage.ts:86`).
- **`GEMINI_SANDBOX`** (`getSandboxCommand`, bundle `:8403-8457`):
  - a truthy `SANDBOX` returns `""`, which means no sandbox;
  - otherwise `process.env["GEMINI_SANDBOX"]?.toLowerCase().trim()` wins over the argv value
    when it is non-empty;
  - `"1"` / `"true"` mean on, and `"0"` / `"false"` / empty mean off;
  - any other string must be one of `VALID_SANDBOX_COMMANDS` (`:8390-8397`), or gemini-cli stops
    with `FatalSandboxError`.
  - Under `-s`, `loadCliConfig` sets `GEMINI_SANDBOX='true'` itself (`config.ts:680-682`). It
    runs before the sandbox gate (bundle `:19651` → `:19719`).
- **The sandboxed child gets its own `SANDBOX`** (`sources/…/packages-cli-src-utils-sandbox.ts.txt`):
  - seatbelt: `SANDBOX=sandbox-exec` (`:381`);
  - docker / podman: `--env SANDBOX=${containerName}` (`:983`);
  - LXC: the same at `:1404`. The brief groups `:1404` under docker/podman, but `:1403` reads
    "Mark that we're running inside an LXC sandbox".

  So the child sees a truthy `SANDBOX` and does not re-launch (`gemini.tsx:706`). A forced
  `GEMINI_SANDBOX=true` reaching it is harmless, because the truthy `SANDBOX` is checked first
  (bundle `:8404`).

## 5. Evidence

### 5.1 C4 (`engine/scripts/run-verify.sh`, the configured gate command)

`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.

- **Green leg:** `Ran 19 tests … OK`.
- **Red leg** (production hunks reverted, test kept): `Ran 19 tests … FAILED (failures=52)`, with
  no `_FailedTest`. Red subtests per test:

  | Test | Red subtests |
  | --- | --- |
  | OFF | 12 |
  | COMMANDS | 10 |
  | VALUES env hold | 7 |
  | UNREAD | 7 |
  | LAUNCHERS | 4 |
  | `.env` | 3 |
  | inherited `SANDBOX` | 1 |
  | inherited `GEMINI_SANDBOX=false` | 1 |
  | both | 1 |
  | off keeps inherited | 1 |
  | two `[families.gemini]` overrides | 1 each |
  | `PATHEXT` other-case | 1 |
  | `PATHEXT` backend kept | 1 |
  | docs | 1 |

- **Green on both legs, as the brief expects (guards):**
  - the argv-on cells (`ON` + `VALUES`, no line);
  - the grants;
  - the `docker` cell;
  - the no-`PATHEXT` lower-case control.
- The worktree was byte-identical to `patch.diff` after C4 (`cmp` of a regenerated diff).

### 5.2 Mutation check (non-gated; `.cache/pdca-1098/v4/mut4.py`, log `mut4b.log`)

Each mutant is one production function's source with one edit, swapped in at run time. No file
is changed.

| Mutant | Function | Red cells |
| --- | --- | ---: |
| drop the second-parse `help` rule | `gemini_argv_unconfined` | 1 |
| drop the first-parse `help` rule | `gemini_argv_unconfined` | 1 |
| widen: any positional `help` is unread | `gemini_argv_unconfined` | 3 |
| subcommand from the second parse (iteration 2's C5) | `gemini_argv_unconfined` | 7 |
| one parse that knows every option | `gemini_argv_unconfined` | 9 |
| `argv[0]`: read whatever starts the argv | `gemini_argv_unconfined` | 4 |
| a one-letter option takes no `--` | `_gemini_takes` | 3 |
| a `nargs: 1` option takes no `-` / `-<digit>` | `_gemini_takes` | 1 (the new `-p -` cell) |
| an unknown option takes no value | `_gemini_parse` | 15 |
| a valueless `one` option is read | `_gemini_parse` | 1 |
| drop-only `SANDBOX` | `_gemini_sandbox_env` | 11 |
| no `GEMINI_SANDBOX` hold | `_gemini_sandbox_env` | 14 |
| no case-insensitive seam | `_gemini_sandbox_env` | 2 |
| seam on `os.name` only (no `PATHEXT`) | `_gemini_sandbox_env` | 2 |
| a mixed-case switch always forced to `true` | `_gemini_sandbox_env` | 1 |

None survives. Before edit 4 (§1.2), the `nargs: 1` mutant survived. That is why the edit was
made.

### 5.3 Differential against gemini-cli's own parser (non-gated)

**Oracle.** gemini-cli 0.73.0's unmodified `parseArguments` is exported through a node
`--import` loader that appends `export { parseArguments as __pdcaParseArguments }` to
`gemini-RCN4S65C.js` (`.cache/pdca-1098/oracle/`). `process.exit` is intercepted.

**Verdicts.**

- **Sandboxed:** `sandbox === true` and neither `isCommand` nor `listModels`. That is the gate at
  bundle `:19719`.
- **UNSAFE:** the driver reads the sandbox as on, but gemini-cli runs unsandboxed.
- **OVER:** the driver prints the line, but gemini-cli is sandboxed.

| Set | Argvs | UNSAFE | OVER |
| --- | ---: | ---: | ---: |
| 1, generated (attempt 3, re-run on this tree) | 19,387 | 0 | 109 |
| 2, seeded random (re-run) | 33,806 | 0 | 826 |
| 3, `experimental.worktrees` on (re-run) | 52,338 | 0 | 5,412 |
| **4, new:** every 1–4-word argv over `-s --sandbox -p --query -r -y mcp models help -- $0 true` | 22,620 | 0 | 411 |
| targeted: `--query` greediness, `--` before a command, `$0`, the driver's own shape, `-p -` / `-m -1x` | 15 + 6 + 7 | 0 | 2 |
| the test's tables (`ON`, `VALUES`, `OFF`, `UNREAD`, `COMMANDS`) | 50 | 0 disagreements | |

- **Every OVER is fail-closed.** It is a word the reader leaves unread:
  - a first-parse `help` after `$0` or `--sandbox`;
  - a valueless `-p` that a popped `help` lets through;
  - `-1x` after `-m`.
- **Set 4 covers the three areas the sign-off names:**
  - option values that name subcommands;
  - `help` in each position;
  - `--` and `$0` routing.

### 5.4 The test tables against the oracle

All 50 argvs agree with gemini-cli's parser:

- every `ON` / `VALUES` argv is sandboxed;
- every `OFF` / `UNREAD` / `COMMANDS` argv is either unsandboxed or makes gemini-cli exit.

Log: `.cache/pdca-1098/v4/tables_check.py` over `tables.out`.

### 5.5 Live, non-gated: real gemini-cli 0.73.0 and a fake `docker` that logs each call

**Setup.**

- The harness is `.cache/pdca-1098/live/live.py`. It drives production `leaves._gemini_launch`,
  `_spawn_argv` and `_leaf_env`.
- The lane holds a `.env` with `SANDBOX=1` and `GEMINI_SANDBOX=false`. The workspace is trusted
  (`GEMINI_CLI_TRUST_WORKSPACE=true`), so that `.env` is loaded in full.
- `HOME` and `TMPDIR` are scratch. The API is unreachable (proxy `127.0.0.1:9`).

**Reading the result.**

- A docker call means gemini-cli began its docker sandbox launch: `docker images -q
  us-docker.pkg.dev/gemini-code-dev/gemini-cli/sandbox:0.73.0`, then the pull, which the fake
  refuses.
- "fetch failed" means the agent ran outside any sandbox.

| Cell | Driver's line | `SANDBOX` / `GEMINI_SANDBOX` | docker calls |
| --- | --- | --- | ---: |
| `-s` | – | `''` / `'true'` | 2 |
| **`-s`, env as is (control)** | – | from the `.env` | **0, fetch failed** |
| `-s --prompt models` (iteration 2's C5) | – | `''` / `'true'` | 2 |
| **the same, env as is (control)** | – | from the `.env` | **0, fetch failed** |
| `-s models` | – | `''` / `'true'` | 2 |
| `-s -p mcp` | – | `''` / `'true'` | 2 |
| `-s help` | – | `''` / `'true'` | 2 |
| `-s -p -` (new `ON` cell) | – | `''` / `'true'` | 2 |
| `-s mcp -y help` | ends with `help` after `mcp` … | as is | 0, fetch failed |
| `-d models` | no `-s`; runs `models` | as is | 0 (`models` help) |
| `-s -- mcp` | runs `mcp` | as is | 0 (`mcp` help) |
| `-s --isCommand` | carries `--isCommand` | as is | 0, fetch failed |
| `--no-sandbox` | off with `--no-sandbox` | as is | 0, fetch failed |
| `-s --no-sandbox` | off with `--no-sandbox` | as is | 0, fetch failed |
| `-s ---sandbox=false` | carries `---sandbox=false` (unread) | as is | 0, fetch failed |
| `-s true help` | carries `help` (unread) | as is | 0, fetch failed |

- The brief's optional live check (`gemini -s` from a lane holding `.env SANDBOX=1`, under the
  driver's effective env) **entered the sandbox launch**. Without the holds, it did not.
- Wherever the driver printed no line, gemini-cli began its sandbox.

### 5.6 T2, host-CI docs and C5 (the configured commands)

- **T2** `run-docs-check.sh`: `docs lint clean, site render + link audit clean` (76 pages).
- **host-ci-docs** `run-host-ci.sh`, run from the patched worktree: `host CI parity on the patched
  tree — docs lint clean, site render + link audit clean`.
- **C5** `run-prod-path.py`: `1 added driver-suite test(s) import the production package
  'pdca_harness'`.

### 5.7 T3: `engine/scripts/run-suite.sh` (advisory)

- **How it ran.** I ran the configured command with `PDCA_WORKTREE` set to a clean
  `git clone --shared` checkout (`.cache/pdca-1098/v4/t3patch/`). The script tests the tree that
  variable names (`run-suite.sh:12`, `:17`).
  - The checkout is `f2a472e` plus this `patch.diff`, left uncommitted as Check's reconstruction
    leaves it.
  - `cmp` shows its 4 files byte-identical to the worktree's.
  - Log: `.cache/pdca-1098/v4/t3patch.log`.
  - I did not run T3 on this worktree: attempt 3's `.cache/pdca-1098/gtmp/` breaks the root render
    tests here (§9).
- **Base.** Attempt 3's run (`.cache/pdca-1098/t3base.log`), on a clean clone whose HEAD is
  `f2a472e6…` (`.cache/pdca-1098/t3base/`, clean status). That is this attempt's base, so it is
  the comparison.

| Suite | Base `f2a472e` | Patch |
| --- | --- | --- |
| Rendered instance's own suite (run inside the root suite) | 3743 run, 1 failure, 28 skipped | 3762 run, 1 failure, 29 skipped |
| Root suite (render + update-compat) | 52 run, 1 failure | 52 run, 1 failure |
| Driver suite (`template/tests`, `PYTHONPATH=src`, `run-suite.sh:34`) | 3743 run, 1 failure, 4 skipped | 3762 run, 1 failure, 4 skipped |
| Verdict line | `PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)` | the same |

- **The failure set is identical.** On both trees the one failing test is
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`family='claude', interactive=True`), at `:1462`: `['PATH'] != []`.
  - It fails in the driver suite: patch log line 3779, base log line 5904.
  - It fails in the rendered instance's suite: log line 2097 in both. The root's
    `test_render_then_slice` reports that as its one failure (log line 74 in both).
  - Per the sign-off this is #1066 and depends on the host, not on this patch. It is not
    declared as a dependency.
  - The patch changes no publisher code. Its `leaves.py` hunks are the `_spawn_argv` and `_invoke`
    comments, `_Launch`, `_builder_launch`, the new `_gemini_launch` / `_gemini_sandbox_env`, and
    the builder call in `_do_build_launch`. Every `publisher` match in `patch.diff` is in a
    comment, a docstring or the docs.
- **The +19 tests** are the new file's 19, in both the driver suite and the rendered instance.
- **The extra skip in the rendered instance** is `GeminiDocs`.
  - In a rendered instance, `DOCS` resolves to the instance's parent directory's `docs/` (test
    `:52-53`). T3's temporary render has none there, so the test skips as "no docs here".
  - `test_builder_sandbox_claude.py:85-86` and `:1985` already use this convention for the same
    file.
  - In the driver suite `DOCS` is the repo's `docs/`, so the test runs: skips stay at 4, as on
    base.
  - The live instance's parent directory has no `docs/` either, so it skips there too.

## 6. Refute your own test

- **(a) Genuine red? Yes.**
  - C4's red leg reverted every production hunk and kept the test. 19 tests ran, with 52 subtest
    failures and no import failure (§5.1).
  - Beyond the revert, 15 single-rule mutants each turn specific cells red (§5.2). That includes
    the brief's "drop-only" mechanism and iteration 2's C5 defect.
- **(b) Production path? Yes.**
  - The test runs `driver.advance` from PLANNED in a real git lane. It patches only
    `leaves._invoke_leaf_resilient`, at the spawn boundary.
  - The argv screened is the one production composes (`_spawn_argv` inside `_gemini_launch`),
    with the `[families.gemini]` overrides (two cells).
  - The env asserted is `leaves._leaf_env(recorded env, recorded drop_env)`, production's own
    merge, evaluated under the cell's `os.environ`.
  - C5's gate confirms the import of `pdca_harness`.
- **(c) Fixture includes the fault? Yes.**
  - The faulting inputs are in the cells:
    - inherited `SANDBOX=1` and `GEMINI_SANDBOX=false`;
    - a `.env`'s values, fed through the presence rule;
    - other-case names under a Windows `PATHEXT`;
    - off spellings, unread spellings, launchers and subcommands;
    - values that name subcommands;
    - the `help` shapes.
  - Every argv cell agrees with gemini-cli's own parser (§5.4).
  - The live run's lane `.env` really does switch the sandbox off when not held (the two
    control rows in §5.5).
  - What the gated suite does not do is run gemini-cli. The live check covers that, non-gated,
    as the brief asks.

## 7. Alternatives considered and rejected

- **Hold the env on for every gemini launch, whatever the argv says.** Rejected on the invariant,
  not on cost.
  - A non-empty `GEMINI_SANDBOX` wins over the argv (bundle `:8407-8408`). A forced `true` would
    therefore override an operator's `--no-sandbox`.
  - The brief forbids that: "nothing the driver sets in the env ever overrides an argv that turns
    the sandbox off".
  - It also would not cover the `isCommand` shapes (§3.2): `isCommand` skips the sandbox gate
    before `GEMINI_SANDBOX` is read.
- **Drop `SANDBOX` (`drop_env`) rather than hold it empty.** This is the #1032 ruling's wording,
  and the brief rules it out (`settings.ts:789`): a dropped key is filled from a `.env`. The
  mutation check confirms the gate rejects it, with 11 red cells including the `.env` ones.
- **Port yargs-parser fully,** to also read the shapes now left unread (§3.4).
  - Size: the token loop is bundle `:878-1013` (136 lines), plus `eatNargs` / `eatArray`
    `:1051-1118` and `setArg` / `processValue` `:1119-1200`, plus yargs' parse-and-route method
    `:4995-5124`. That is about 400 lines of JS semantics. The reader's logic is about 110 lines
    (`families.py:496-623` without docstrings).
  - What it would buy: removing fail-closed over-reports only. UNSAFE is already 0 over 128,000+
    argvs.
- **Ask gemini-cli's own parser at launch** (spawn node with the loader hook, as the oracle does).
  Rejected for three reasons:
  - It hooks a content-hashed file (`gemini-RCN4S65C.js`) that changes with every build.
  - It adds a node process per Do.
  - The brief's External dependencies are "none", so the gated suite must not need gemini-cli.
- **A shared `_windows_like()` for `_publisher_gits` and `_gemini_sandbox_env`.**
  - Sketch: a 5-line `_windows_like(env) -> bool` near `_CMD_PATHEXT` (base `:9605`), with
    `_publisher_gits` (base `:9979-9980`) calling it.
  - Not done: it edits the publisher's lookup, which is outside this slice. The seam is used as
    the brief names it (a `PATHEXT`, or `os.name == "nt"`). It is a candidate follow-up issue.

## 8. Residuals (all documented in patch `docs/04-do.md:1206-1226`)

- **Version pin.** Everything read is gemini-cli v0.73.0's:
  - the two parses and the options table;
  - the `.env` presence rule (`settings.ts:789`);
  - `config.ts:680-682`.

  Another version may read any of them otherwise.
- **Other sandbox-shaping variables are not held,** per the sign-off's two-key scope:
  `GEMINI_SANDBOX_IMAGE` (an empty one starts no container sandbox), `SANDBOX_FLAGS`,
  `SANDBOX_MOUNTS` and `SEATBELT_PROFILE`.
- **A sandbox switched on with no word in the argv** (by `GEMINI_SANDBOX` or `tools.sandbox`) is
  not read. The line prints.
- **`-w` with `experimental.worktrees`:** gemini-cli creates its worktree before the sandbox
  starts (bundle `:19567-19573`). Not read.
- **Lane cleaning without `-x`:** an ignored `.env` persists from one Do to the next. The holds
  are what keep it from switching the sandbox off.
- **Native Windows is not verified:**
  - whether an empty `SANDBOX` survives a native Windows launch;
  - `gemini.cmd`, which is not read as `gemini`, so it fails closed.

  As for `_publisher_gits`, there is no Windows run.
- **The deferred findings** (`deferred-findings.json`) belong to the human, not to build work,
  and none was acted on.

## 9. Housekeeping

- **Scratch:** everything is under the worktree's gitignored `.cache/pdca-1098/`. This attempt's
  files are in `.cache/pdca-1098/v4/`:
  - the oracle runs `set4.*`, `targeted.*`, `greedy.*`, `dash.*`, `tables.*`;
  - `mut4.py` and its logs;
  - the C4 / T2 / host-CI / C5 / live logs;
  - `t3patch/`, the clean shared clone T3 ran on.

  Check's reconstruction runs `git clean -ffdxq`, so none of it reaches Check's gates.
  - Attempt 3's deep partial copy under `.cache/pdca-1098/gtmp/` is still there. It is that
    attempt's `TMPDIR` mistake, and it breaks the root render tests in this worktree only.
  - Cleanup is the harness's, so I deleted nothing. T3 therefore ran on the clean clone.
- **The real index is untouched.** `patch.diff` was produced with a temporary `GIT_INDEX_FILE`.
  The worktree's own status shows the three modified files and the one new test.
- **Commit-readiness.**
  - No formatter or linter is configured in the target. The pre-commit hooks are
    `forbid-machine-local-files` and gitleaks.
  - `forbid-machine-local-files` matches none of the four files.
  - Gitleaks (`gitleaks stdin --no-banner --redact --ignore-gitleaks-allow`, local 8.21.2) is
    clean on all four.
  - `git diff --check` is clean. The longest added line is 99 columns. `py_compile` passes.
- **No push, no PR, no `gh pr ready` / `merge`.**

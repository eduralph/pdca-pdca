# Build notes — #1098, iteration 3 (builder-sandbox-gemini-argv-and-launch-env)

**Base.** eduralph/pdca-harness `main` @ `f2a472e` ("Merge pull request #1096", so #1031 is
folded in). The brief cites `f475324`; per its citation pin each symbol was located by name.
Lines below are **base** = `f2a472e`, **patch** = the patched tree.

**Artifacts.**

- `patch.diff` has 4 files, +844 / -13, sha256 `747ce6ae…3a42492`:
  - `docs/04-do.md` +106 / -3;
  - `template/src/pdca_harness/families.py` +210;
  - `template/src/pdca_harness/leaves.py` +94 / -10;
  - `template/tests/test_builder_sandbox_gemini.py` +434, new.
- A copy of the test is in this bundle.
- These notes.
- The patch applies to `f2a472e` (`git apply --cached --check` on a scratch index).

**Bottom line.**

- **C4:** passes (red → green).
- **Mutation check:** each reader rule this iteration adds has a test cell that fails without it.
- **Differential against gemini-cli v0.73.0's own `parseArguments`:** 105,583 argvs, **0** where
  the driver reads the sandbox on and gemini-cli runs without it.
- **Live:** 14 cells, real gemini-cli 0.73.0 with a fake `docker`. The iteration-2 C5 argv now gets
  both holds, and gemini-cli begins its docker launch.
- **T2, host-CI docs and C5:** all clean.
- **T3:** base and patch fail the same single host-dependent test (§4.6). A clean CI run cannot be
  produced without a push, so it is flagged NEEDS-HUMAN (§8).

---

## 1. What this iteration changes, and why

### 1.1 Iteration 2's C5 finding: an option's value was read as a subcommand

**The finding.** `-s --prompt models` was warned as unconfined, and neither key was held. Yet
gemini-cli v0.73.0 started Docker with that prompt.

**The cause.** Iteration 2's reader looked for gemini-cli's subcommand in one pass over the words,
driven by a table of option names. It took an option's value (`models` after `--prompt`) for a
subcommand. gemini-cli picks its subcommand differently. yargs parses the argv **twice**
(`config.ts:166-642`, bundle `gemini-RCN4S65C.js`, the file gemini-cli 0.73.0 loads):

- **First (top-level) parse.**
  - It knows only the global options: `isCommand` and `debug` (`config.ts:177-187`), and `help` /
    `version` (`:514-517`).
  - Every other option is unknown to it. An unknown option takes the word after it as its value
    unless that word looks like an option (yargs-parser `:878-1013`). So `gemini -s models` and
    `gemini -s --prompt models` give it **no** positional word.
  - A first positional word that names a subcommand runs that subcommand (`:284-289`; yargs
    `:5043-5047`).
- **Second parse (the default command, `$0 [query..]`, `config.ts:292-513`).**
  - It knows every option. What it gives `sandbox` (`-s`, boolean, `:337-341`) is what gemini-cli
    reads.
  - A boolean takes only a following `true` / `false`.

**The fix.** `families.gemini_argv_unconfined` (patch `families.py:567-623`) runs
`_gemini_parse` (patch `:508-564`) twice:

- once knowing `_GEMINI_GLOBAL` (`:461`), to find the subcommand;
- once knowing `_GEMINI_OPTIONS` (`:439-453`, every option with its kind and alias), to find the
  last value of `sandbox` and the options in `_GEMINI_OWN` (`:465`).

Values are taken by yargs-parser's own rules (`_gemini_takes`, `:496-505`):

| Option kind | What it takes as its value |
| --- | --- |
| `bool` | `true` / `false` only |
| `one` (`nargs: 1`, `eatNargs` `:1051`) | any word but `-<non-digit>` |
| `list` (`eatArray` `:1088`) | any word but `-…` |
| `str` / unknown option | any word but `-…`; after a one-letter option, any word but `-x` / `--x` |

A negative number is always a value (`:799`). Spellings come from `_GEMINI_NAMES` (`:456-459`):
name, alias, camelCase and decamelized forms, plus `--no-X`.

The `_GEMINI_OPTIONS` table is copied from `config.ts:177-187` and `:298-512`. Each option's type,
`nargs` and alias are as declared there.

**Why this is the cause and not a guard.** The C5 class is "a word read as something gemini-cli
does not read it as". The reader now reads both parses as yargs does, so a value is never a
subcommand: `-s --prompt models`, `-s -p mcp`, `-s --model=hooks -o json`, `-sm gemma`,
`-s --include-directories skills`, `-s models` and `--sandbox extensions list` all hold
(test `VALUES`, `test_builder_sandbox_gemini.py:239-242`). The differential run (§4.3) shows no
sandbox-on reading that gemini-cli contradicts.

### 1.2 A trailing positional `help`, found by this iteration's differential run

My first two-parse reader treated any positional `help` as unread. When I narrowed it to the first
parse only, 24 argvs came back UNSAFE in differential set 3. One example is `-rs mcp --sandbox
help`: gemini-cli sets `isCommand` and runs **the agent** unsandboxed. The yargs source in the
loaded bundle explains both halves:

- **The help pop.** yargs pops a parse's last positional `help` and sets `helpOptSet`
  (`gemini-RCN4S65C.js:5029-5034`).
- **Pop in the first parse.**
  - `skipRecommendation = helpOptSet || …` (`:5039`).
  - The default command runs only when `!skipRecommendation` (`:5064`), so it does not run. yargs
    shows help (`:5088`) and returns **the first parse's own argv**.
  - In that argv, `-s` is the unknown key `s` and does not alias `sandbox`. The oracle gives
    `--no-sandbox help -s` → `sandbox: false`.
  - A subcommand still routes (`:5043-5047`). So does `$0`: yargs registers the default command
    as handler `$0`, so a literal first positional `$0` routes into it.
  - The reader marks such a `help` **unread**. That fails closed (patch `families.py:589-594`).
- **Pop in the second parse.**
  - Help is shown, so yargs skips positional population (`if (!…getHasOutput())`, `:2312-2313`).
    `[query..]` is left unfilled, and its variadic splice `:2340` never runs.
  - The global middleware (`config.ts:226-229`, bundle `:8634-8637`, applied at `:2316`) then sees
    `argv._[0]`. If that names a subcommand, it sets `isCommand`. No subcommand runs, but gemini-cli
    skips its sandbox (`if (!process.env["SANDBOX"] && !argv.isCommand)`, `:19719`) and runs the
    agent.
  - The reader models this exactly (patch `families.py:614-619`): "ends with `help` after `mcp`, so
    gemini-cli shows its help, takes `mcp` for one of its commands and starts no sandbox".
  - With nothing, or a non-command word, before the `help`, it stays sandboxed (`-s help`,
    `-s fix -y help`; oracle and live).

Live (§4.4): `-s mcp -y help` gives 0 docker calls and the agent ran ("fetch failed"). An
environment hold cannot cover this case, because `isCommand` skips the sandbox gate before
`GEMINI_SANDBOX` is read.

### 1.3 Iteration 2's T3 finding: a clean render/update and offline CI run

- I ran the project's `run-suite.sh` on a base clone and a patch clone (§4.6). Both have no
  scratch and carry the 58 release tags, so update-compat runs.
- Base and patch fail the **same** single test, the claude publisher `PATH` check
  (`test_leaf_workspace_admission.py:1462`). It also appears inside the rendered instance's
  suite, which makes `test_render_then_slice` fail on both.
- This patch does not touch the publisher path: no hunk in `_publisher_*` or `_with_sandbox_bin`.
- A CI run needs a push, which this beat may not do. So broad parity is **not** claimed as
  verified, and §8 carries it to the human.

### 1.4 Iteration 1's findings, kept

- **`---sandbox=false` and other odd spellings** are unread, so the line prints (test `UNREAD`,
  `:255-257`). Live: gemini-cli ran with no sandbox.
- **A launcher or wrapper in front of gemini-cli** is not read. `argv[0]`'s basename must be
  `gemini` (patch `families.py:582-586`; test `LAUNCHERS`, `:271-273`).

## 2. The change, file by file

- **`template/src/pdca_harness/families.py`:**
  - `+import collections.abc` (patch `:24`).
  - New block after `codex_dirs` (base `:411-414`), patch `:417-625`:
    - the header comment on the two parses, `:417-430`;
    - `_GEMINI_OPTIONS` `:439`, `_GEMINI_NAMES` `:456`, `_GEMINI_GLOBAL` `:461`, `_GEMINI_OWN`
      `:465`, `_GEMINI_COMMANDS` `:468` and `_GEMINI_NEGATIVE` `:471`;
    - `_JS_TRIM` `:474`, `GEMINI_SANDBOX_ON_VALUES` `:480` and `gemini_sandbox_env_on` `:484`
      (`GEMINI_SANDBOX`'s lower-case-and-trim reading, `getSandboxCommand` bundle `:8407-8409`);
    - `gemini_shown` `:490`, `_gemini_takes` `:496`, `_gemini_parse` `:508` and
      `gemini_argv_unconfined` `:567`.
  - No profile field and no validator change: the brief's "only if unavoidable" holds.
- **`template/src/pdca_harness/leaves.py`:**
  - `_spawn_argv` docstring (base `:212-213`) and `_invoke` comment (base `:816`) name the gemini
    screen.
  - `_Launch.drop_env` (patch `:4912`, after base `:4911`): what the leaf must not inherit.
  - `_builder_launch` (base `:5708`):
    - docstring bullet, patch `:5736-5738`;
    - gemini routes to `_gemini_launch`, patch `:5793-5794`;
    - comment, patch `:5801-5802`.
  - **New** `_gemini_launch` (patch `:5908`) and `_gemini_sandbox_env` (patch `:5935`), after
    `_codex_unconfined` (base `:5868-5900`):
    - The launch screens the argv `_invoke` will spawn (`_spawn_argv`, grants included).
    - An unconfined verdict goes to `_Launch.unconfined` and the env is left as it is, so an
      explicit off stands.
    - Otherwise `_gemini_sandbox_env` holds `SANDBOX` present and empty, and `GEMINI_SANDBOX`
      present and enabling. An inherited enabling value such as `docker` is kept.
    - On a Windows-like host, other-case names are held too. The seam is `os.name == "nt" or a
      PATHEXT` (patch `:5961`), as `_publisher_gits` decides at base `:9979-9980`.
  - `_do_build_launch` (base `:6104`) passes `drop_env=launch.drop_env` to the builder call (base
    `:6281-6285` → patch `:6364-6369`).
  - `_unconfined_why` (base `:4124`) and `_after_builder` (base `:5901`) are unchanged. The line
    still prints from `_Launch.unconfined`, as for codex in #1031.
- **`docs/04-do.md`:**
  - The #977 status paragraph (base `:907-909` → patch `:907-912`) names #1098 and #1099.
  - New section `### Where the gemini builder runs (issue #1098)` (patch `:1127-1226`) covers:
    - its argv: the two parses, on / off / a command of its own / not read, and both `help`
      rules;
    - its environment: `SANDBOX`, `GEMINI_SANDBOX`, the `.env` presence rule, the child's own
      `SANDBOX`, and case-insensitive names;
    - what it does not cover.
- **`template/tests/test_builder_sandbox_gemini.py`** (new, 434 lines):
  - **Fixture:** the brief's own. `_Fake` patches `leaves._invoke_leaf_resilient`; `_Lane` runs
    `driver.advance` from PLANNED with `HOME` at a temp dir.
  - **What gemini-cli reads:** `gemini_reads` (`:64`) states the presence rule once, citing
    `settings.ts:789`.
  - **Tables:** `ON` `:231`, `VALUES` `:239`, `OFF` `:245`, `UNREAD` `:255`, `COMMANDS` `:263`,
    `LAUNCHERS` `:271`.
  - **Classes:** `GeminiArgv` `:276`, `GeminiEnv` `:341` and `GeminiDocs` `:421`.
  - **Imports:** only `_leaf_env`, `driver`, `leaves`, `state` and `config`, all on base.
- **Iteration 3 test edits:**
  - Rebuilt the iteration-2 tables around the two parses; added `VALUES` and
    `test_an_option_value_naming_a_subcommand_still_holds_it_on`.
  - The `help` cases:
    - `ON` gains `-s help` and `-s fix -y help`;
    - `UNREAD`'s `help` cell is `-s true help`;
    - `COMMANDS` gains `-s mcp -y help`.

## 3. gemini-cli v0.73.0, as relied on

Installed: `~/.local/lib/node_modules/@google/gemini-cli`, `package.json` `"version": "0.73.0"`.
The runtime loads `bundle/gemini-RCN4S65C.js`: the live traceback names it, and the oracle hooks it.

- **Loader side (re-quoted from `sources/gemini-cli-v0.73.0/…settings.ts.txt:789`):**
  `if (!Object.hasOwn(process.env, key)) {`. This is a **presence** test, not a truthiness test.
  A present but empty key is never filled from a `.env`; a dropped key would be. That is why the
  driver **holds** `SANDBOX` present and empty rather than dropping it.
- **Reader side.**
  - Every `process.env["SANDBOX"]` read in the loaded bundle and the chunks it imports is a
    truthiness test or a comparison with a non-empty literal:
    - `gemini-RCN4S65C.js:8404` `if (process.env["SANDBOX"])` (`getSandboxCommand`);
    - `:19719` `if (!process.env["SANDBOX"] && !argv.isCommand)` (main's sandbox gate);
    - `chunk-57BXDRHO.js:141` `if (process.env["SANDBOX"])`;
    - `chunk-ZNXJHYID.js:263290` / `:328955` `return !!process.env["SANDBOX"]`;
    - `chunk-ZNXJHYID.js:312154` `!process.env["SANDBOX"]`;
    - `chunk-ZNXJHYID.js:263296` `=== "sandbox-exec"`;
    - `chunk-ZNXJHYID.js:363129` / `:374629` `!!sandboxType && …`.
  - No read takes `""` for set. This matches the brief's list (`index.ts:60`, `gemini.tsx:706`,
    `sandboxConfig.ts:47`, `storage.ts:86`).
- **`GEMINI_SANDBOX`.**
  - `getSandboxCommand`, `gemini-RCN4S65C.js:8403-8415`:
    - a truthy `SANDBOX` returns `""` (no sandbox);
    - `environmentConfiguredSandbox = process.env["GEMINI_SANDBOX"]?.toLowerCase().trim()` wins
      over the argv value when it is non-empty;
    - `"1"` / `"true"` → on, `"0"` / `"false"` / empty → off, and any other string must be a
      sandbox command.
  - Under `-s`, gemini-cli sets `GEMINI_SANDBOX='true'` itself (`config.ts:680-682`, re-checked
    in `sources/`).
- **The sandboxed child.** It never sees the driver's empty `SANDBOX`, because gemini-cli gives the
  re-launched child its own non-empty value:
  - seatbelt: `SANDBOX=sandbox-exec` (`sandbox.ts:381`);
  - docker / podman: `--env SANDBOX=${containerName}` (`:983`);
  - **LXC**: the same at `:1404`. The brief lists `:1404` under docker/podman, but the source
    comment at `:1403` reads "Mark that we're running inside an LXC sandbox".

  The child therefore reads a truthy `SANDBOX` and does not re-launch (`:19719`). A forced
  `GEMINI_SANDBOX=true` reaching it is harmless, because the truthy `SANDBOX` is checked first.
- **yargs, in the loaded bundle (`gemini-RCN4S65C.js`).**

  | What | Lines |
  | --- | --- |
  | yargs-parser `negative` | `:799` |
  | main token loop (`---` is positional, `:889`) | `:878-1013` |
  | `eatNargs` / `eatArray` | `:1051` / `:1088` |
  | help pop | `:5029-5034` |
  | `skipRecommendation` | `:5039` |
  | subcommand routing | `:5043-5047` |
  | default command only `!skipRecommendation` | `:5064` |
  | `showHelp` | `:5088` |
  | positional population only without output | `:2312-2313` |
  | middleware | `:2316` |
  | variadic splice | `:2340` |
  | `parseArguments` | `:8587` |
  | middleware `isCommand` | `:8636` / `:8639` |
  | `.help()` … `.strict()` … `.exitProcess(false)` | `:8849` |

  Subcommands are `mcp`, `extensions` / `extension`, `skills` / `skill`, `hooks` / `hook`,
  `gemma` and `models`: the help text the oracle printed lists exactly these.

## 4. Evidence

### 4.1 C4, gated (`engine/scripts/run-verify.sh`, the configured gate command)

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
  | override read | 1 |
  | override holds on | 1 |
  | `PATHEXT` other-case | 1 |
  | `PATHEXT` backend kept | 1 |
  | docs | 1 |

- **Green on both legs, as the brief expects:** the argv-on guard (ON + VALUES, no line), the
  grants guard, the `docker` guard and the no-`PATHEXT` control.
- The worktree was byte-identical to `patch.diff` afterwards.

### 4.2 Mutation check (non-gated; `.cache/pdca-1098/mut.py`)

Each mutant is an edited copy of the production `gemini_argv_unconfined` swapped in at run time.
No file changes. Each turns specific cells red:

| Mutant | Red cells |
| --- | --- |
| drop the second-parse `help` rule | COMMANDS `-s mcp -y help` |
| drop the first-parse `help` rule | UNREAD `-s true help` |
| widen it to "any positional `help`" | ON `-s help`, `-s fix -y help` (+ the COMMANDS cell) |
| subcommand from the second parse (iteration 2's C5 class) | 7 cells, including VALUES `-s models` and `--sandbox extensions list` in both the no-line and the hold test |
| one parse that knows every option | 9 cells |

### 4.3 Differential against gemini-cli's own parser (non-gated)

**Oracle.** gemini-cli 0.73.0's unmodified `parseArguments` is exported through a node
`--import` loader that appends `export { parseArguments as __pdcaParseArguments }` to
`gemini-RCN4S65C.js`. `process.exit` is intercepted.

**Verdicts.**

- **Sandboxed:** `sandbox === true`, with no `isCommand` and no `listModels`.
- **Exit** (help, version, a parse error): runs nothing, so either verdict is accepted.
- **UNSAFE:** the driver reads on, and gemini-cli is unsandboxed.
- **OVER:** the driver prints the line, and gemini-cli is sandboxed.

| Set | Argvs | UNSAFE | OVER (all "unread" lines) |
| --- | ---: | ---: | ---: |
| 1, generated | 19,387 | 0 | 109 |
| 2, seeded random | 33,806 | 0 | 826 |
| 3, `experimental.worktrees` on | 52,338 | 0 | 5,412 |
| the test tables | 46 + 6 | 0 | 0 |

Every OVER is a word the reader leaves unread, which is fail-closed:

- `---` and `---=x`, which yargs-parser takes as positional (`:889`);
- `-m5`, `-m-` and `-p.x`;
- a word holding a newline;
- a valueless `-m` that a popped `help` lets through;
- a first-parse `help` after `$0` or `--sandbox` (§7).

### 4.4 Live, non-gated: real gemini-cli 0.73.0 and a fake `docker` that logs each call

**Setup.**

- The harness is `.cache/pdca-1098/live/live.py`.
- It drives production `leaves._gemini_launch`, `_spawn_argv` and `_leaf_env`.
- The lane holds `.env` `SANDBOX=1` / `GEMINI_SANDBOX=false`.
- `HOME` and `TMPDIR` are scratch, and the API is unreachable (proxy `127.0.0.1:9`).

A docker call means gemini-cli began its docker sandbox launch: `docker images -q
us-docker.pkg.dev/gemini-code-dev/gemini-cli/sandbox:0.73.0`, then the pull the fake refuses.
"fetch failed" means the agent ran outside any sandbox.

| Cell | Driver's line | SANDBOX / GEMINI_SANDBOX | docker calls | gemini-cli's last line |
| --- | --- | --- | ---: | --- |
| `-s` | – | `''` / `'true'` | 2 | (sandbox launch error, fake docker) |
| **C5 `-s --prompt models`** | – | `''` / `'true'` | 2 | (sandbox launch error, fake docker) |
| C5, env as is (iteration 2's outcome) | – | inherited / `.env` | 0 | fetch failed: the agent ran unsandboxed |
| `-s models` | – | `''` / `'true'` | 2 | (sandbox launch) |
| `-s -p mcp` | – | `''` / `'true'` | 2 | (sandbox launch) |
| `-s help` | – | `''` / `'true'` | 2 | (sandbox launch) |
| `-s mcp -y help` | ends with `help` after `mcp` … starts no sandbox | as is | 0 | fetch failed: the agent ran unsandboxed |
| `-d models` | no `-s`; runs `models` | as is | 0 | `models` help |
| `-s -- mcp` | runs `mcp` | as is | 0 | `mcp` help |
| `-s --isCommand` | carries `--isCommand` | as is | 0 | fetch failed |
| `--no-sandbox` | off with `--no-sandbox` | as is | 0 | fetch failed |
| `-s --no-sandbox` | off with `--no-sandbox` | as is | 0 | fetch failed |
| `-s ---sandbox=false` | carries `---sandbox=false` (unread) | as is | 0 | fetch failed |
| `-s true help` | carries `help` (unread) | as is | 0 | fetch failed |

### 4.5 T2, host-CI docs and C5 (the configured commands)

- **T2** `run-docs-check.sh`: docs lint clean, site render and link audit clean.
- **host-ci-docs** `run-host-ci.sh`: clean.
- **C5** `run-prod-path.py`: "1 added driver-suite test(s) import the production package
  'pdca_harness'".

### 4.6 T3: `engine/scripts/run-suite.sh`, base vs patch

**Setup.**

- The suites ran on two clean `git clone --shared` checkouts in scratch: `f2a472e`, and
  `f2a472e` + this `patch.diff`, left uncommitted as Check's reconstruction leaves it.
- Each carries the 58 `v*` tags, so update-compat has its prior release.
- The command was `run-suite.sh` itself, with `PDCA_WORKTREE` set to the clone, default `TMPDIR`,
  and an outer `timeout`.

| Suite | Base `f2a472e` | Patch |
| --- | --- | --- |
| root (render + update-compat) | Ran 52, **1 failure**: `test_render_then_slice` | Ran 52, **1 failure**: `test_render_then_slice` |
| …its rendered instance's own suite | Ran 3743, 1 failure, 28 skipped | Ran 3762, 1 failure, 29 skipped |
| driver (`template/tests`) | Ran 3743, **1 failure**, 4 skipped | Ran 3762, **1 failure**, 4 skipped |

**The single failure everywhere** is
`test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
(`family='claude'`, `:1462`, `['PATH'] != []`). `test_render_then_slice` fails only because the
rendered instance's suite contains that same test.

- **Same set on base and patch.** The patch adds 19 passing tests (3762 − 3743). The one extra
  skip in the rendered instance is `GeminiDocs`, which skips where there is no `docs/` ("no docs
  here").
- **Update-compat ran** (52 = 47 + its class) and passed.
- **The host `bwrap` trust failure** (`test_leaf_sandbox_install.py:1299`, iteration 1/2) did not
  recur.
- **The failing test is on the claude publisher's git check.** No hunk of this patch touches that
  path. The carry-forward reports it passing on the reviewer's host on both base and patch, so it
  is host-dependent: this host differs in what is on `PATH` for a claude leaf.

**Runs from the worktree itself are void.** Its two T3 runs hit `RecursionError` in the render
tests; the cause is my scratch, see §9.

- The first run (`TMPDIR` inside the tree) also failed five path- and git-sensitive driver tests:
  `test_doctor` SecretGuard ×3, `test_no_spawn_admits_a_lane_worktree` and
  `test_sweep … remove_mode`.
- The second (default `TMPDIR`) left only the publisher `PATH` test.

## 5. Refute your own test

- **(a) Genuine red? Yes.**
  - C4's red leg reverted every production hunk and kept the test: 19 tests ran with 52 subtest
    failures and no import failure (§4.1).
  - The mutants in §4.2 show this iteration's new rules are each bound by a specific cell. So is
    iteration 2's C5 defect: the subcommand read from the second parse's words turns VALUES red.
- **(b) Production path? Yes.**
  - The test runs `driver.advance` from PLANNED in a lane. It patches only
    `leaves._invoke_leaf_resilient`, at the spawn boundary.
  - The argv screened is the one production composes: `_spawn_argv` inside `_gemini_launch`, with
    `[families.gemini]` overrides (two cells).
  - The env asserted is `leaves._leaf_env(recorded env, recorded drop_env)`, production's own
    merge, under the cell's `os.environ`.
  - C5's gate confirms the import of `pdca_harness`.
- **(c) Fixture includes the fault? Yes.**
  - The faulting inputs are in the cells: inherited `SANDBOX=1` and `GEMINI_SANDBOX=false`; a
    `.env`'s values fed through the presence rule; other-case names under a Windows `PATHEXT`;
    off spellings; unread spellings; launchers; subcommands; values naming subcommands; the
    `help` shapes.
  - Every one was verified against gemini-cli's own parser (§4.3, test tables 0 disagreements).
  - The live run used a lane `.env` that does switch the sandbox off when not held (the "env as
    is" row).
  - What the gated suite does not do is run gemini-cli. The live check covers that, non-gated,
    as the brief asks.

## 6. Alternatives considered and rejected

- **Hold the env on for every gemini launch, decoupled from the argv verdict.**
  - Rejected on the invariant, not on cost. `getSandboxCommand` lets a non-empty
    `GEMINI_SANDBOX` win over the argv (`gemini-RCN4S65C.js:8407-8408`).
  - A forced `true` would override an operator's `--no-sandbox`. The brief's scope forbids that:
    "nothing the driver sets in the env ever overrides an argv that turns the sandbox off".
  - It would not cover the `isCommand` shapes either (§1.2).
- **Port yargs-parser fully,** to also read the shapes now left unread: `---`, `-m5`, newline
  keys, `$0` routing, and the first parse's own `sandbox` after a pop.
  - The port's size: the token loop alone is `:878-1013` (136 lines), plus `eatNargs` /
    `eatArray` `:1051-1118`, `setArg` / `processValue` `:1119-1200`, `setKey` `:1334-…` and the
    yargs routing `:5013-5100`. That is about 300 lines of JS semantics. The reader's logic is
    about 110 lines (`families.py:496-623` without docstrings).
  - What it would buy: removing fail-closed over-reports only. UNSAFE is 0 over 105,583 argvs.
    None of these shapes appears in a builder argv.
- **Ask gemini-cli's own parser at launch.** Spawn node with the loader hook, as the oracle does.
  - Rejected. It hooks a content-hashed file (`gemini-RCN4S65C.js`) that changes with every
    build, and adds a node process per Do.
  - The brief's External dependencies are "none": the gated suite must not need gemini-cli.
- **Model the first-parse `help` exactly.** gemini-cli then reads the first parse's own
  `sandbox`: a bare `--sandbox` → true, `--sandbox foo` → `FatalSandboxError`.
  - About 25 lines plus `getSandboxCommand`'s string rules, for a trailing bare `help` no builder
    uses. Left fail-closed (§7).
- **A shared `_windows_like()` for `_publisher_gits` and `_gemini_sandbox_env`.**
  - Sketch: a `_windows_like(env) -> bool` near `_CMD_PATHEXT` (base `:9605`), ≈5 lines. Then
    `_publisher_gits` (base `:9979-9980`) would become `pathext = env.get("PATHEXT") or
    (_CMD_PATHEXT if _windows_like(env) else "")`.
  - Not done: it edits the publisher's lookup, which is outside this slice's scope. The seam is
    used as the brief names it (`PATHEXT` or `os.name == "nt"`). Left as a follow-up.

## 7. Residuals

- **Version pin.** Everything read is gemini-cli v0.73.0's: the two parses, the options table, the
  `.env` presence rule and `config.ts:680-682`. The docs say so.
- **Fail-closed over-reports.** The line prints and nothing is held for:
  - `---` and `---=x`;
  - `-m5` / `-m-`;
  - a word holding a newline;
  - a valueless one-value option;
  - a `help` ending the first parse's positional words, even where gemini-cli then reads its own
    `--sandbox` as on, or `$0` routes to the default command.

  None is a realistic builder argv.
- **`-w` with `experimental.worktrees`.** gemini-cli creates its worktree before the sandbox
  starts. Not read; outside #1098.
- **Other sandbox-shaping variables are not held.** These are `GEMINI_SANDBOX_IMAGE`,
  `SANDBOX_FLAGS`, `SANDBOX_MOUNTS` and `SEATBELT_PROFILE`. The docs list them. T5's
  `GEMINI_SANDBOX_IMAGE` point is among the deferred findings, for the human.
- **Not verified on native Windows:** an empty `SANDBOX` on a native Windows launch, and
  `gemini.cmd`, which is not read as `gemini`. As for `_publisher_gits`, there is no Windows run.
- **The 9 deferred findings** (`deferred-findings.json`) are the human's, not build work. None
  was acted on. The `_windows_like` sketch in §6 is a suggested follow-up issue, not a change
  made here.

## 8. NEEDS-HUMAN

NEEDS-HUMAN external dependency: clean-ci-runner — iteration 2's T3 finding asks for a clean render/update-compat and offline-driver run on CI before broad parity is called verified. This host fails the claude publisher `PATH` test (`test_leaf_workspace_admission.py:1462`) on base `f2a472e` and on the patch alike, so local T3 shows only parity (identical failure set, §4.6), not a clean run. A CI run needs a push, which the Do beat may not make. Check the draft PR's CI (or a push of this patch to a scratch branch) before treating broad parity as verified.

```toml
[[doctor.checks]]
id    = "clean-ci-runner"
cmd   = "cd ../pdca-harness/template && PYTHONPATH=src timeout 300 python3 -m unittest tests.test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets"
hint  = "this host fails the claude publisher PATH check on the target's own main, so T3 here can show parity but never a clean run; take T3 parity from CI (the draft PR's checks) or from a host where this test passes on base"
level = "WARN"
```

The gated evidence does not depend on it: C4, the docs gates and C5 all pass on this host.

## 9. Housekeeping

- **Scratch.** Everything is under the worktree's gitignored `.cache/pdca-1098/` (`.gitignore:11`):
  oracle, differential sets, live lanes, mutation check, gate logs, and the T3 base / patch clones
  (`git clone --shared`).
  - The driver's Check reconstruction runs `git clean -ffdxq` (`worktree.py:260`, `:330`), so
    none of it reaches Check's gates.
  - Nothing was written outside the worktree and this bundle, except the temp dirs the project's
    own gate scripts and suites make under the default `TMPDIR`.
  - Nothing was deleted.
- **A mistake of mine.** My first T3 run set `TMPDIR` inside the worktree. The render tests'
  `shutil.copytree(REPO, …)` (`tests/test_render_and_run.py:43`) then copied the tree into
  itself and left a deep partial copy under `.cache/pdca-1098/gtmp/`. Every later root-suite run
  from the worktree hits `RecursionError`. That is why T3 was run on clean clones. Check's
  `clean -x` removes it.
- **Commit-readiness.** No formatter is configured. `git diff --check` is clean; no added line
  exceeds 100 columns; `py_compile` passes. Gitleaks (the pre-commit hook's `gitleaks stdin
  --redact --ignore-gitleaks-allow`) is clean on all four files. `forbid-machine-local-files`
  matches none of them.
- **No push, no PR, no `gh pr ready` / `merge`.**

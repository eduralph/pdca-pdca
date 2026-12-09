# Build notes — #1032 (iteration 2): gemini builder argv confinement, env pin, `.env` guard

Built on the folded base `a795b9a` (`pdca-integrate: issue_1031`: `main` + #920 + #1052 + #1053 +
#1054 + #1031; the bundle's `stack-base-tip`), in the worktree at `$PDCA_WORKTREE`. Every
`path:line` here is on that base with this patch applied, unless it says `@0304352` (the
brief's citation pin), gemini-cli or dotenv.

## 0. What changed from iteration 1

| Item | v1 | v2 |
|---|---|---|
| C5: `.env` key blanks (carry-forward) | `[ \t]` only; misses 11 of 13 dotenv spellings | dotenv's JS `\s` and line starts, as a superset; misses 0 in a 153,840-case differential; new 13-spelling cell |
| yargs alias long forms (found by my own differential) | `-s --no-s` read as confined (fail open, 816 of 37,757 argvs) | `--s` on, `--no-s` / `--s=false` / `--s false` off; 0 misreads |
| T3 (carry-forward) | red, host-bound | still red, same single test; shown pre-existing on the clean base (§1.2) |
| v1 code-review P3s | open | greedy option settled (no code), docs nit fixed, test host-skip fixed, shared tokenizer declined (§1.3) |
| What the spawned child gets | only `_leaf_env` asserted | plus a cell where the real `_invoke` spawns a stand-in that reports its own env |

The argv reading, the env pin, the `.env` search set, the widening check and the retry re-scan
are v1's design, kept. Everything below describes the patch as it stands.

## 1. Carry-forward responses

### 1.1 C5 — the `.env` key reading now follows dotenv's blanks and line starts

The finding was confirmed. How gemini-cli reads a `.env`:
- It reads the file with `fs.readFileSync(envFilePath, 'utf-8')` and then `dotenv.parse`
  (`packages/cli/src/config/settings.ts:764-765` @ gemini-cli `47337ee`). Node's UTF-8 decode
  keeps a byte order mark, so the BOM reaches dotenv.
- The dotenv version is 17.1.0: `packages/cli/package.json:47` pins `"dotenv": "17.1.0"`, and
  `package-lock.json:7461-7463` resolves `node_modules/dotenv` to it.
- dotenv 17.1.0 `lib/main.js:36`: `LINE = /(?:^|^)\s*(?:export\s+)?([\w.-]+)(?:\s*=\s*?|:\s+?)(…)?\s*(?:#.*)?(?:$|$)/mg`.
  `parse` (`:39-74`) first turns `\r\n?` into `\n` (`:46`), then runs `LINE.exec` (`:49`).
- JS `\s` is `\t \n \v \f \r`, space, U+00A0, U+1680, U+2000–U+200A, U+2028, U+2029, U+202F,
  U+205F, U+3000 and U+FEFF. A multiline `^` matches after `\n`, `\r`, U+2028 and U+2029.
  `\s*` runs over line ends, so `SANDBOX\n=1` is the key `SANDBOX`.

The fix normalizes the text first, then matches (`template/src/pdca_harness/leaves.py:5919-5934`,
applied by `_dotenv_sandbox_keys` at `:6004`):
1. `_DOTENV_EOL` (`:5921`) turns into `\n` every character after which JS's `^` starts a line,
   plus every other line end Python knows (`\v`, `\f`, `\x1c`–`\x1e`, `\x85`). The extras can
   only add line starts.
2. `_DOTENV_BLANK` (`:5926`) turns into a space Python's `\s` minus `\n` (a superset of JS's `\s`
   except U+FEFF), plus U+FEFF, U+180E and U+200B.
3. `_DOTENV_SANDBOX_KEY` (`:5933`) is `^ *(?:export +)?(GEMINI_SANDBOX|SANDBOX)[ \n]*[=:]`, with
   IGNORECASE and MULTILINE.

It reads every line dotenv reads as setting either key. It also flags lines dotenv does not
read that way, so it fails closed:
- `SANDBOX:1` with no blank after the `:`;
- a key-like line inside a quoted multi-line value;
- non-ASCII case folds.

The rest of the reader is v1's (`_dotenv_sandbox_key`, `:6014`):
- It opens with `O_NONBLOCK` and reads at most 1 MiB.
- An absent path, a directory, or one with a non-directory parent reads as `""`. gemini loads
  nothing from those: `readFileSync` throws and the error is swallowed (`settings.ts:794-796`).
- Anything unreadable, non-regular or too large counts as a finding.

**Evidence.**
- **Differential fuzz** against dotenv 17.1.0's own `LINE` and `parse`. I copied them verbatim
  from `lib/main.js:36-74` into a `node -e` script and fed it a corpus generated in Python
  through a pipe; nothing was written to disk.
  - 153,840 cases. dotenv sets a sandbox key in 3,548 of them.
  - The shipped scanner **missed 0** and flags 2,394 extra cases where dotenv sets none (the
    superset).
  - v1's regex missed 2,238.
- **Regression cell** `test_a_dotenv_line_dotenv_reads_prints_the_line_whatever_its_blanks`
  (`template/tests/test_builder_sandbox_gemini.py:383`), over `DOTENV_SPELLINGS` (`:65-79`).
  - 13 spellings. Each one is confirmed in node to parse as a sandbox key under dotenv 17.1.0.
  - It includes the reviewer's case: a BOM before a benign enabling value,
    `﻿GEMINI_SANDBOX=true`.
  - Each spelling is written as UTF-8 bytes to the lane `.env`, and a full `driver.advance`
    runs over it.
  - v1's regex catches 2 of 13; the shipped scanner catches 13 of 13.
  - `DOTENV_NEITHER` (`:82-83`) is the no-key guard: other keys, keys that contain the name, a
    comment and a value. It flags nothing.
- **Linear time.** The worst of my 1 MiB adversarial inputs took 68.5 ms; 1 MiB of newlines takes
  34.5 ms.

**Rejected: the reviewer's suggested fix** (`[\s﻿]` in place of `[ \t]` in the three
places). I measured it:
- It catches 11 of 13. It misses `# c SANDBOX=1` and `# c SANDBOX=1`: JS's `^` starts
  a line after U+2028 and U+2029, and Python's `^` does not.
- It is quadratic. Python's `\s` includes `\n`, so `^[\s﻿]*` re-scans the rest of a blank
  run from every line start.
  - 10k / 20k / 40k blank lines take 1.0 s / 4.0 s / 16.1 s, ×4 per doubling.
  - Extrapolated to a 1 MiB `.env` (the read cap), that is about 3 hours. The shipped scanner
    takes 0.34 / 0.67 / 1.34 ms on the same input.
  - A builder can plant that file in its own lane, and the scan runs before every retry.

**Rejected: an exact port of dotenv's parse**, to report exactly the keys dotenv sets. It
would need JS-equivalent `\s`, `\w`, `^`, `$` and `.`, plus dotenv's value consumption (quoted
values span lines): a port of `parse` and `LINE` of about 40 lines, plus a corpus that tests
value semantics. Every divergence from dotenv would be a missed key, which fails open. The
superset can only err toward a spurious line.

### 1.2 T3 — red again, for the same pre-existing, host-bound test

This run: `engine/scripts/run-suite.sh` (timeout 2400) printed
`PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)`. Each suite has exactly
one failing test:
- **Driver suite:** `Ran 3759 tests … FAILED (failures=1, skipped=4)`. The failure is
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  `(family='claude', interactive=True)`: `['PATH'] != []`
  (`template/tests/test_leaf_workspace_admission.py:1462`).
- **Root suite:** `Ran 52 tests … FAILED (failures=1)`. The one failure is
  `test_render_and_run.RenderAndRun.test_render_then_slice` (`tests/test_render_and_run.py:87`).
  - Its stderr is the rendered project's suite: `Ran 3759 tests … FAILED (failures=1,
    skipped=28)`, with that same publisher failure.
  - The `overloaded_error 529 … retry` lines in that stderr are output from passing tests that
    simulate a transient leaf error. They are not failures.

Why it is not this patch:
- **It predates this patch.** I reproduced it on the clean base `a795b9a`, before applying
  anything: `cd template && PYTHONPATH=src timeout 600 python3 -m unittest
  tests.test_leaf_workspace_admission.PublisherLeafEnvironment` gave 17 run, 1 failure, with the
  same assertion.
- **It is host-bound.** This host has the installer's copy
  `/usr/local/lib/pdca-harness/sandbox-bin/bwrap`. For a claude leaf, `_with_sandbox_bin`
  (`leaves.py:725-739`) applies `sandbox_path` (`:706-722`), which puts that directory on the
  leaf's `PATH`. That is the `PATH` the test sees differ.
- **The patch does not touch that path.** gemini is not a `settings_scope_argv` family, and the
  patch touches neither the publisher nor `_with_sandbox_bin`.
- **Everything the patch touches passes**, inside T3 (no other FAIL or ERROR in either suite)
  and on its own:
  - `test_builder_sandbox_gemini`: 16 OK, no skip.
  - `test_builder_sandbox_codex`, `_claude`, `test_families`, `test_do_confine` and
    `test_build_error_log`: 160 OK. The 2 skips are the opt-in claude live-sandbox cells
    (`PDCA_TEST_LIVE_SANDBOX=1`).

NEEDS-HUMAN: T3 stays red on this host because of the pre-existing claude publisher `PATH` test
(evidence above). Whether to require a clean rerun on a host without the installer's
`sandbox-bin/bwrap` copy before accepting is your call (carry-forward). I did not change that
test: it is outside this slice.

### 1.3 The rest of v1's advisory code review

- **Greedy `--include-directories`?** No. `config.ts:469-476` declares it `type: 'array'` with
  `nargs: 1` (`:472`). The yargs-parser differential (§2.1) misses 0 directories. I kept the
  one-word read, and the comment now says so (`template/src/pdca_harness/families.py:422-423`).
- **Docs nit.** v1 said "launched with its environment as it was", but `SANDBOX` is always
  dropped. The sentence is rewritten (`docs/04-do.md:1150-1151`): "An argv without `-s` keeps
  the `GEMINI_SANDBOX` it inherits, and says it ran unconfined."
  - The paragraph (`:1144-1151`) now also says that the gemini-cli checked sets
    `GEMINI_SANDBOX=true` itself under `-s`, and that the driver does not count on it.
  - `:1135-1137` now lists the alias spellings (`--s`, `--no-s`).
- **Test host-skip.** v1 did `except OSError: pass`. Now `_host_dotenv` (`test:113-131`) skips a
  cell when a host `.env` above the temp dir would make production print the line: it cannot
  be stat'd or read, it is not a regular file, it is over 1 MiB, or it contains `sandbox` in any
  case. On this host none exists, so no cell skips.
- **Shared tokenizer: declined.** The duplicated walk is 8 lines (`families.py:446-453` and
  `:490-497`). The two readers need different arity:
  - the sandbox reader takes the next word as a value only when it is `true` or `false` (a
    boolean option);
  - the directories reader always takes it (`nargs: 1`).

  A single tokenizer would need a per-option arity table, which is yargs' rule for when the
  next word is a value. If it ever took a word as a value where gemini does not, it would
  swallow a following `--no-sandbox` (`--include-directories --no-sandbox`), which fails open.
  The two separate walks each fail closed: the sandbox walk sees every off switch before `--`.
  Generalizing `codex_options` (`families.py:238`) would edit #1031's codex reader, and codex
  is out of scope.

### 1.4 The deferred findings (not build work; facts for the human)

- **T5 (named backend).** At `47337ee`, under `-s`, `config.ts:680-682` sets
  `process.env['GEMINI_SANDBOX'] = 'true'` inside `loadCliConfig` (`gemini.tsx:618`). That runs
  after argv parsing (`:524`) and before `loadSandboxConfig` (`:710`).
  - So an inherited `docker`, which the driver keeps (the brief's guard cell), becomes `true`,
    and gemini picks its own backend: sandbox-exec on macOS, else docker, else podman
    (`sandboxConfig.ts:101-110`).
  - At this revision the kept value therefore keeps the sandbox on but does not choose the
    backend.
  - The patch keeps `docker` as the brief's guard cell says (`leaves.py:5960-5962`).
- **Items 2–7** are about the brief's wording at plan time. This build follows the brief as it
  stands:
  - the fixture records `drop_env` and asserts on `_leaf_env(env, drop_env)`;
  - the search set is fixed, and new locations are record-only;
  - the verify base is the folded chain;
  - citations are re-pinned by symbol.

  Provenance (item 7) is yours to confirm.

## 2. New in this iteration

### 2.1 The yargs alias long forms (v1 failed open on them)

I ran a differential against yargs-parser 21.1.1, the version gemini-cli resolves:
`packages/cli/package.json:71` pins `"yargs": "17.7.2"`, and `package-lock.json:17933-17935` and
`:17951-17953` resolve yargs 17.7.2 and yargs-parser 21.1.1.
- I loaded it in memory from unpkg (`yargs-parser@21.1.1/build/index.cjs`) with node `fetch`;
  nothing was written to disk.
- I configured it as gemini does: `sandbox` is a boolean with alias `s` (`config.ts:337-341`),
  and `include-directories` is an array with `nargs: 1` (`:469-476`).

Results over 37,757 generated argvs that parse without error:
- **v1 failed open on 816 of them:** it read them as confined, but yargs-parser gives no
  `sandbox: true`. All 816 go away with the alias handling alone, so they are the long forms
  `--no-s`, `--s=false` and `--s false`.
- **Now 0.** Directories missed: 0, before and after.
- **Over-reports, where the argv is read as unconfined though yargs gives `sandbox: true`:
  4,780** (v1: 5,043). These are repeated or conflicting switches, which the reader takes as
  off whatever yargs' last-wins rule says. That direction fails closed.

The fix:
- `_GEMINI_SANDBOX_ON = ("--sandbox", "--s")` and `_GEMINI_SANDBOX_OFF = ("--no-sandbox",
  "--no-s")` (`families.py:429-430`), used in `gemini_sandbox_signals` (`:454-466`).
- Test cells: `--s` joins the confined guard list; `-s --no-s`, `--s=false` and `--s false` join
  the off list (`GeminiArgv`, `test:280-305`).

### 2.2 What the spawned builder actually gets

`GeminiSpawnedEnv` (`test:325-357`) fakes no part of the launch: the real
`_invoke_leaf_resilient` and `_invoke` spawn a `/bin/sh` stand-in builder.
- The stand-in writes the `GEMINI_SANDBOX` and `SANDBOX` it was started with, then stages the
  outputs.
- The cell inherits `GEMINI_SANDBOX=false` and `SANDBOX=1`. It asserts that the child got
  `GEMINI_SANDBOX=true` and no `SANDBOX`, that the state is BUILT, and that no line is printed.
- On revert it fails with `{'GEMINI_SANDBOX': 'false', 'SANDBOX': '1'}`.

This covers the step after the brief's "effective env": `_with_sandbox_bin` runs on it before the
spawn (`leaves.py:830`).

## 3. Source check (gemini-cli) — evidence, not a branch point

The source is `google-gemini/gemini-cli` at `47337ee168e88a99efc7a3f88fefcb539156d9e6` (`main` on
2026-12-09), read through `gh api …/contents?ref=<rev>` and re-checked for this iteration.

**Startup order** (`packages/cli/src/gemini.tsx`):
1. `:496` `loadSettings()` calls `loadEnvironment(…, workspaceDir)` (`settings.ts:1811`), so the
   `.env` is loaded **first**.
2. `:524` `parseArguments(…)` reads the argv.
3. `:618` `loadCliConfig(…)` runs `config.ts:680-682`:
   `if (argv.sandbox) process.env['GEMINI_SANDBOX'] = 'true'`.
4. `:706` `if (!process.env['SANDBOX'] && !argv.isCommand)` → `:710` `loadSandboxConfig` →
   `getSandboxCommand` → `:770` `start_sandbox`.

**Precedence: argv, process env, `.env`.**
- **`SANDBOX`:** set to any non-empty value, from the environment or from a `.env`, it means
  **no sandbox**. `gemini.tsx:706` skips the relaunch, and `sandboxConfig.ts:46-49` returns
  `''`.
- **`GEMINI_SANDBOX`:** when non-empty (trimmed, lower-cased), it **replaces** the argv and
  settings value (`sandboxConfig.ts:51-57`, "environment variable takes precedence over
  argument").
- **Argv beats settings** (`sandboxConfig.ts:130`, `argv.sandbox ?? settings.tools?.sandbox`).
- **`.env` keys** are set only when absent from the environment (`settings.ts:788-791`).
  - In an untrusted workspace only `AUTH_ENV_VAR_WHITELIST` loads (`:93-99`, `:774-781`).
  - A project `.env` skips `DEFAULT_EXCLUDED_ENV_VARS` (`:86-91`, `:783-786`); neither sandbox
    key is excluded.
- **Net effect at this revision:** under `-s`, `GEMINI_SANDBOX` ends up `true` whatever the
  environment or a `.env` said, because `config.ts:680-682` runs after both. Only `SANDBOX`,
  inherited or from a `.env`, can still switch the sandbox off.
  - The driver does not rely on `config.ts:680-682`: the brief's behaviour fails closed under
    either precedence.
  - The `.env` line is the guarantee for the `SANDBOX` case, because `drop_env` cannot reach a
    `.env`.

**Values of `GEMINI_SANDBOX`** (`packages/cli/src/config/sandboxConfig.ts`):
- `1` and `true` turn it on (`:58`). gemini then picks sandbox-exec on macOS, else docker, else
  podman; if there is none it throws `FatalSandboxError` (`:101-118`).
- `0`, `false` and empty turn it off (`:59-63`).
- Any other string must be in `VALID_SANDBOX_COMMANDS` (`:26-33`): `docker`, `podman`,
  `sandbox-exec`, `runsc`, `lxc` or `windows-native`. Anything else throws `FatalSandboxError`
  (`:65-72`), and so does a missing command (`:86-91`).
- So the on-set is `families.GEMINI_SANDBOX_ON_VALUES` (`families.py:433-434`). Any other value
  either switches the sandbox off or stops gemini from starting.

**`.env` search order** (`settings.ts:618-655`, `findEnvFile(cwd, isTrusted, ignoreLocalEnv)`):
- From `path.resolve(cwd)` up to `/`, in each directory:
  1. `<dir>/.gemini/.env`, only when the workspace is trusted;
  2. `<dir>/.env`, unless `--ignore-env` or `advanced.ignoreLocalEnv` is set (and with either
     set, it is still taken when `<dir>` is the home dir).
- After `/`: `homedir()/.gemini/.env` (trusted only), then `homedir()/.env`.
- The first path that exists is loaded, and only that one. `fs.existsSync` is also true for a
  directory, which then loads nothing.
- `homedir()` is `GEMINI_CLI_HOME` if set, else `os.homedir()`
  (`packages/core/src/utils/paths.ts:22-28`).
- The driver reads every file in the brief's fixed set, not only the first, because trust and
  `--ignore-env` decide which one gemini loads, and trust lives in gemini's own config.
- A second read of the file, the Cloud Shell project lookup (`settings.ts:699-711`), reads only
  `GOOGLE_CLOUD_PROJECT` / `_ID`. It is not a sandbox channel.

**argv** (`packages/cli/src/config/config.ts`):
- `sandbox`: alias `s`, boolean (`:337-341`).
- `include-directories`: array, `nargs: 1`, comma-split (`:469-476`).
- `.strict()` (`:518`).
- Settings `context.includeDirectories` are added to the argv ones (`:716-720`).

## 4. Channels outside the brief's fixed set — record only, no guard code (per the brief)

They are also listed in docs 04's "What it does not cover" (`docs/04-do.md:1169-1184`).
- NEEDS-HUMAN: `GEMINI_CLI_HOME` in the environment moves `homedir()` (`paths.ts:22-28`), and
  with it the last two `.env` locations gemini searches. The driver reads `$HOME`'s.
- NEEDS-HUMAN: `GEMINI_CLI_IDE_WORKSPACE_PATH`, from the environment or a `.env`, adds workspace
  directories (`config.ts:723-741`). It is a widening channel next to `--include-directories`.
- NEEDS-HUMAN: `-w` / `--worktree`, with settings `experimental.worktrees` (`gemini.tsx:499-507`,
  `settings.ts:814-816`), moves gemini into a worktree of its own making before it loads its
  config.
- NEEDS-HUMAN: `SANDBOX_MOUNTS` (`packages/cli/src/utils/sandbox.ts:670-700`), `SANDBOX_FLAGS`
  (`:558-560`, arbitrary container flags), `SEATBELT_PROFILE` (`:204`, a permissive macOS
  profile) and `GEMINI_SANDBOX_IMAGE` (`sandboxConfig.ts:154-158`). Each can come from the
  environment or a loaded `.env`, and each widens a running sandbox rather than switching it
  off.
- NEEDS-HUMAN: the settings files (user; workspace `.gemini/settings.json` in the lane, which
  survives the lane clean like an ignored `.env`; system; `GEMINI_CLI_SYSTEM_SETTINGS_PATH`,
  `settings.ts:110-111`) carry `tools.sandboxAllowedPaths` (`config.ts:938-944`) and
  `context.includeDirectories` (`:716-720`).

## 5. What the patch does, by file

**`template/src/pdca_harness/families.py`.** The gemini argv reader is data plus pure
functions beside #1031's codex reader.
- It adds no `FamilyProfile` field, so there is no new `[families.*]` key, no `resolve`
  validation, and no `pdca.toml.jinja` or docs-09 change. #1031's `_STRING_LISTS` rule
  (`:104`) is untouched.
- `GEMINI_DIR_OPTIONS` (`:427`), `_GEMINI_SANDBOX_ON` / `_OFF` (`:429-430`) and
  `GEMINI_SANDBOX_ON_VALUES` (`:433-434`).
- `gemini_sandbox_signals` (`:437`) returns the on and off words before a `--`. Anything not
  plainly on counts as off.
- `gemini_argv_unconfined` (`:470`): the argv reads as confined only with at least one on word
  and no off word.
- `gemini_dirs` (`:485`).

**`template/src/pdca_harness/leaves.py`.**
- `_Launch` gains `drop_env` and `dotenv_from` (`:4912-4914`).
- `_builder_launch` routes gemini to `_gemini_launch` (`:5796-5797`), after the `cwd_discovery`
  branch.
- `_gemini_launch` (`:5937`):
  - It keeps the same grants: the bundle and the output dir (#230; removing them is out of
    scope).
  - It reads the argv over `_spawn_argv(…, extra_argv=extra, stream_json=_BUILDER_STREAM)`
    (`:5958`), the composition `_invoke` spawns, `[families.gemini]` overrides included.
  - The pin is `GEMINI_SANDBOX=true`, applied only when the argv has an on word, unless the
    inherited value is already in the on-set (`:5959-5962`).
  - It always drops `SANDBOX` (`:5966`).
  - It joins the argv reason and the `.env` findings into the one `unconfined` reason
    (`:5963-5965`).
- `_gemini_unconfined` (`:5969`) is the widening check.
  - A path inside this bundle or this Do's output dir is the driver's own grant and is
    skipped.
  - Anything else that covers, or lies inside, `cfg.root`, `cfg.bundle_root` or the output base
    counts. That is a superset of the brief's three, mirroring `_codex_unconfined`.
- The `.env` guard: `_gemini_dotenv_files` (`:5995`), `_dotenv_sandbox_keys` (`:6004`),
  `_dotenv_sandbox_key` (`:6014`) and `_gemini_dotenv_found` (`:6049`). It covers both
  spellings of the cwd (abspath and realpath) and every ancestor, plus `~`.
- `_do_build_launch`:
  - `prompt_for` re-scans the `.env` set before each retry and folds new findings into the same
    `unconfined` string (`:6419-6426`), so there is still exactly one line per Do
    (`_after_builder`, `:6061`). gemini-cli re-reads the `.env` at each spawn, and attempt 1
    could plant one.
  - `drop_env=launch.drop_env` reaches `_invoke_leaf_resilient` (`:6454`), which forwards it to
    `_invoke` (`:1123`) → `_leaf_env(env, drop_env)` (`:830`).
- Unchanged:
  - `_unconfined_why` (`:4124`; gemini is in `_SANDBOX_FAMILIES`, `:3979`);
  - the Check path's "Taken at their WORD" note (`:7767`, `@0304352:5437-5438`), as the brief
    says.

**`docs/04-do.md`.**
- The section "How the gemini builder is confined (issue #1032)" (`:1127-1184`): the argv, the
  pin, the `.env` reading, and "What it does not cover":
  - the bundle grant;
  - no `TMPDIR`;
  - the lane clean without `-x`;
  - the §4 channels.
- Links to it from the output-directory paragraph (`:792`) and from the #977 status paragraph
  (`:909-913`).

## 6. Decisions

- **The pin applies only when the argv has an on word.**
  - An unconditional pin would turn a deliberately sandbox-less gemini builder into a
    sandboxed one. On a host without docker or podman, that builder would die with
    `FatalSandboxError` (`sandboxConfig.ts:113-118`) instead of running, and print no line.
    That is a behaviour change outside this slice.
  - Every brief cell uses `-s`, so both readings pass them. The claim stays fail-closed either
    way: gemini reads as confined only when the argv is on, the pin and `drop_env` hold, and no
    `.env` names a key.
- **`SANDBOX` is always dropped for gemini.** gemini-cli takes it to mean "already inside a
  sandbox", which a Do builder never is.
- **Every `.env` in the set is read, not only the first gemini would load.** Which one loads
  depends on trust and `--ignore-env`, which the driver cannot see.
- **An unreadable, non-regular or over-1-MiB `.env` counts as a finding.** That fails closed.
- **The scanner is a linear-time superset, not a port** (§1.1).
- **No new `FamilyProfile` fields.** v5's `sandbox_on_argv` / `sandbox_off_argv` /
  `sandbox_widen_flags` (`issue_977/iteration-v5/patch.diff:717-726`) would cost:
  - a new validated key set;
  - a `pdca.toml.jinja` and docs-09 change;
  - about 70 lines of v5 helpers;
  - and an override could weaken the reading.

  #1031 chose a fixed reader for one CLI, and this mirrors it.
- **No `-x` on the lane clean.** It is out of scope by the brief: the lane is a warm cache
  (#296), and `-x` cannot reach an ancestor or `$HOME` `.env`.

## 7. Test — `template/tests/test_builder_sandbox_gemini.py` (16 tests, with subTests)

**The brief's fixture:**
- `leaves._invoke_leaf_resilient` is monkeypatched to record `workdir`, `extra_argv`, `env`,
  `drop_env` and the call count.
- The effective env is `leaves._leaf_env(env, drop_env)`, computed inside the fake, so it is
  taken under the cell's `os.environ`.
- `driver.advance` runs from PLANNED in a lane, with `HOME` at `<tmp>/home`.
- The target's `.gitignore` ignores `.env` and `.gemini/`. A lane `.env` is planted in a lane an
  earlier clean Do left, and the next Do's real reset keeps it.
- Only `driver`, `leaves`, `state` and `config` are imported, all on `main`.

**The cells:**
- `GeminiArgv` (`:280`).
  - Confined guard: `-s`, `--sandbox`, `--sandbox=true`, `-ys`, `--s`.
  - Line printed: `[]`, `--yolo`, `--sandbox=false`, `-s --no-sandbox`, `-s false`, `-- -s`,
    `-s --no-s`, `--s=false`, `--s false`.
  - A `[families.gemini] effort_argv=["--no-sandbox"]` override.
- `GeminiEnvPin` (`:307`): `GEMINI_SANDBOX=false` → `true`; `SANDBOX=1` dropped; `docker` kept
  (guard).
- `GeminiSpawnedEnv` (`:325`): the real spawn (§2.2).
- `GeminiDotenv` (`:359`):
  - lane `.env`, lane `.gemini/.env`, an ancestor `.env` and `$HOME/.env`, each holding
    `GEMINI_SANDBOX=false`;
  - the 13 spellings;
  - the no-key guard;
  - a `SANDBOX=1` planted between two attempts.
- `GeminiWidening` (`:409`):
  - the driver's grants only, asserted as the exact `extra`, which prints no line (guard);
  - operator grants of the root, `root=`, another bundle and the output base.

**C4, run with the project's gate** (`engine/scripts/run-verify.sh`, timeout 1200, on the final
`patch.diff`):
- Green leg: `Ran 16 tests … OK`.
- Red leg (production hunks reverted, test kept): `Ran 16 tests … FAILED (failures=35)`. Every
  one is an AssertionError; there are no errors and no `_FailedTest`. By group:
  - 10 argv;
  - 13 spellings;
  - 4 `.env` locations + 1 retry;
  - 2 env pin;
  - 1 spawned env;
  - 4 widening.
- Verdict: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.

**Against v1's production code** (this test kept): 13 failures. That is 11 spellings,
`['gemini','--s']` (v1 read it as unconfined, which over-reports), and `['gemini','-s','--no-s']`
(v1 read it as confined, which fails open).

### Refuting my own test

- **(a) Genuine red?** Yes. With the production hunks reverted and the test kept, there are 35
  assertion failures and no import or load error (the gate output above). The patch restored
  turns it green.
- **(b) Production path?** Yes. The real code runs: `driver.advance` → `_do_build_command` →
  `_do_build_launch` → `_builder_launch` → `_gemini_launch`, along with the real
  `worktree.ensure` lane, the real `_after_builder` line and the real `prompt_for` retry hook.
  - Only the process spawn is faked, and in `GeminiSpawnedEnv` not even that: the real
    `_invoke` spawns a process.
  - The env assertions use production `_leaf_env`, which is exactly what `_invoke` hands to
    `_with_sandbox_bin` (`leaves.py:830`).
- **(c) Fixture includes the fault?** Yes. Each cell plants the actual fault:
  - an inherited `GEMINI_SANDBOX=false` or `SANDBOX=1` in `os.environ`;
  - a real `.env` file at each location, where the lane one survives a real lane reset;
  - 13 dotenv spellings written as bytes;
  - a `.env` written between two real prompt attempts;
  - the operator `--include-directories <cfg.root>`;
  - a `[families.gemini]` override that switches the sandbox off.
- **Honest limit:** no real gemini-cli ran. That "gemini would really have run unsandboxed" is
  taken from the source reading in §3, plus the differentials against gemini-cli's own pinned
  parsers (dotenv 17.1.0, yargs-parser 21.1.1). gemini-cli is not installed on this host, and
  its sandbox needs docker or podman. The brief fakes the builder in every gated cell by
  design, so this is not an undeclared external dependency.

  If you want a live check (v1's §6 "Validation" item):
  1. Install gemini-cli and docker or podman.
  2. Configure a gemini command-mode Do builder whose argv carries `-s`, and run a Do. There
     should be no `ran unconfined` line, and `docker ps` should show the sandbox container
     during the run.
  3. Write `SANDBOX=1` into the lane's `.env` (`<checkout>.pdca-wt/.env`) and run the next Do.
     The line should name that file, and no container should start. That is the hole the
     line reports.
  4. Remove the file, export `GEMINI_SANDBOX=false` in the driver's shell, and run again. There
     should be no line, and the container should still start: that is the pin.

## 8. Other suites and commit-readiness

- **T3:** §1.2.
- **T2** (`engine/scripts/run-docs-check.sh`, on the final docs): `lint_docs: OK`; `render_site:
  wrote 76 page(s)`; `link audit OK`.
- **Docs CI** (`.github/workflows/docs-check.yml`): `docs_links: 669 relative links in 82
  Markdown files, 0 broken`; `adr_index: 16 ADRs, 0 problems`; the checker tests OK.
- **Pre-commit** (`.pre-commit-config.yaml`): the secret guard and gitleaks.
  - gitleaks 8.21.2 (default rules) returns rc 0 on all four files.
  - No `.env` file is committed; the test makes them in temp dirs at run time.
  - No Python formatter is configured.
  - Every added line is at most 100 columns.
- **Template:** copier's `builder_family` choices are claude, codex and other, and
  `template/pdca.toml.jinja` has no gemini branch, so the template needs no change.
- **`patch.diff`** (4 files: docs +66/−4, families +92, leaves +178/−9, test +432):
  - it applies forward to `a795b9a` (`git apply --cached --check` against a scratch index of
    that tree);
  - it reverse-applies to the worktree;
  - the bundle's `template/tests/test_builder_sandbox_gemini.py` is byte-identical to the
    worktree's.

## 9. Housekeeping

- **Edit-tool escape bug, fixed.** The Edit tool wrote ` `, ` `, `﻿`, `᠎` and
  `​` into `_DOTENV_EOL` / `_DOTENV_BLANK` as literal invisible characters. I replaced each
  with its `\uXXXX` escape in a script, then checked that no invisible character is left in the
  patch, the fuzz still misses 0, and the tests pass.
- **Scratch inside the worktree**, under the git-ignored `/.cache/pdca-do-1032/`: `t3.log`,
  `c4.log` and `base.idx` (the scratch index for the forward-apply check). They are left for the
  harness.
- **Outside the roots:**
  - `/tmp/gemini_{config,sandbox,settings}_ts.txt` are v1's copies of gemini-cli sources; I only
    read them this iteration.
  - dotenv and yargs-parser were fetched in memory only.
  - The project's own runners made their usual temp dirs (for example the docs render's
    `/tmp/tmp.*/site`).
  - Nothing was deleted (no `rm`, by policy).
- **Not done:** no push, no PR, nothing marked ready.

# Build notes: #1098 builder-sandbox-gemini-argv-and-launch-env (iteration 2)

## Base, target, files

- **Built on `f2a472e`** on `main` ("Merge pull request #1096 from
  eduralph/fix/1031-builder-sandbox-codex-argv-confinement"). #1031 (PR #1096) is merged, so the fold the
  brief describes (`main` + #1096) is now `main` itself. Under the brief's drift rule (l.42), #1096 merged
  unchanged, so publish needs only a rebase.
- **Line references.** Every `path:line` below is **base `f2a472e` → patched tree** unless one side is named.
- **Target:** eduralph/pdca-harness @ `main`.
- **Files:**
  - `template/src/pdca_harness/families.py`
  - `template/src/pdca_harness/leaves.py`
  - `docs/04-do.md`
  - new `template/tests/test_builder_sandbox_gemini.py`
- **Not touched:**
  - no `pdca.toml` key;
  - no new `FamilyProfile` field (the gemini profile is unchanged, `families.py:144-148`);
  - no validation code;
  - no `.env` read anywhere in production;
  - `docs/` has no `template/` twin.

## Carry-forward from iteration 1, item by item

1. **C5 causal adequacy, `-s ---sandbox=false`.**
   - **Cause.** Real v0.73.0's yargs-parser reads an option name past any run of leading dashes and folds a
     `-` out of it. So `---sandbox=false`, `----sandbox=false`, `--sandbox-=false` and `---SANDBOX=false` all
     switch the sandbox off. Iteration 1 read only exact words, so it read "on" there and forced the env on top.
   - **The name test.** A long word is reduced to its option name by `_gemini_name`
     (`families.py:471-476`): leading dashes stripped, value cut at `=`, `-` and `_` removed, case folded,
     cut at `.`.
   - **The unread rule.** A long word whose name reaches `sandbox`, `s`, `nosandbox` or `nos`
     (`_GEMINI_SANDBOX_NAMES`, `:438`) is **unread** unless it is one of the exact spellings read
     (`_GEMINI_SET` `:430-431`, `_GEMINI_TAKES` `:433`); see `:518-519`.
   - **Short words.** So is a one-dash word with an `s` in it that is not ASCII letters only (`:522-526`):
     `-s=false`, `-s5`, `-s-`, `-sés`.
   - **Effect.** An unread word counts against confinement wherever it stands: the line prints and the env
     is left as it is.
   - **Test:** the `UNREAD` cells, in `test_a_word_the_driver_cannot_read_prints_the_line`.
2. **Launcher or wrapper argv** (`["timeout", "-s", "KILL", "3600", "gemini"]`, `["sudo", "-s", …, "gemini"]`).
   - **Cause.** Iteration 1 read options starting at `argv[0]`.
   - **Fix.** Now `argv[0]`'s basename must be `gemini` (`families.py:496-499`). Anything else prints "starts
     `timeout`, not `gemini`, so the driver cannot read what gemini-cli is handed", with the env as it is.
   - **Not taken: the reviewer's "read after the first gemini-named word".** It is wrong, not just costly:
     `["env", "SANDBOX=1", "gemini", "-s"]` would read as on. `env` then sets `SANDBOX=1` after the driver's
     held `SANDBOX=""`, so the hole reopens behind a "confined" verdict.
   - **Test:** the `LAUNCHERS` cells, including that `env` argv and `npx @google/gemini-cli -s`.
3. **P3: `docker` replaced by `true`.** On a case-insensitive host with `GEMINI_SANDBOX=docker` and
   `gemini_sandbox=false`, iteration 1 wrote `true`.
   - **Fix.** The first enabling value is kept (`leaves.py` patched `:5975-5978`).
   - **Test:** `test_an_enabling_backend_in_either_case_is_kept_on_a_case_insensitive_host` expects
     `{"GEMINI_SANDBOX": "docker"}`.
4. **T3 parity:** see [T3](#t2-t3-c5-hooks). The only failing test fails the same way on the base.
5. **New this iteration: a `--` right after a one-dash word.** Found while re-checking the reader against the
   real CLI.
   - **Evidence.** 14 argvs read "on" where gemini-cli did not start its sandbox, such as `gemini -s -- mcp`
     and `gemini -s -r -- --no-sandbox`.
   - **Fix.** See [the `--` rule](#the----rule-new-in-this-iteration).

## The change, file by file

### `template/src/pdca_harness/families.py`

New block after `codex_dirs` (base `:410-413`), before `strip_frontmatter` (base `:416` → `:550`), at
patched `:416-547`.

- **`:416-428`, header.** How gemini-cli v0.73.0 reads its boolean `--sandbox` / `-s`
  (`packages/cli/src/config/config.ts:337-341`):
  - the last value wins;
  - a following `true` / `false` is taken as the value;
  - `--sandbox=v` is on only for `true`;
  - dash-stripping, `-` folding, `.` splitting;
  - `-s` anywhere in a short group;
  - `--` ends the options, except where it is taken as a value.
- **`:430-446`, word tables:**
  - `_GEMINI_SET` (6 words that set a value);
  - `_GEMINI_TAKES` (2 words that take a following `true` / `false`);
  - `_YARGS_BOOLS`;
  - `_GEMINI_SANDBOX_NAMES` (4 names);
  - `_GEMINI_COMMAND_NAMES` (`iscommand`, `listmodels`);
  - `_GEMINI_COMMANDS` (the 9 subcommand names and aliases).
- **`:449-456`.** `_JS_TRIM` holds what JS `String.prototype.trim` strips. It is written with ASCII escapes
  only, so the source carries no invisible characters; its value is 25 characters, checked.
  `GEMINI_SANDBOX_ON_VALUES` is `1`, `true`, and the six `VALID_SANDBOX_COMMANDS`.
- **`:459-468`.** `gemini_sandbox_env_on` (lower-case, then JS-trim, then membership) and `gemini_shown` (a
  word with a line end is JSON-quoted, so the one stderr line stays one line).
- **`:471-476`.** `_gemini_name`, the superset name described above.
- **`:479-547`, `gemini_argv_unconfined(argv) -> str`.** Returns "" or the reasons, joined with `; `:
  - **`:496-499`:** `argv[0]` must be `gemini`.
  - **`:508-512`:** the `--` rule.
  - **`:513-530`:** the word loop.
  - **`:532-546`:** the reasons, which are:
    - no on-word;
    - switched off by the last word that sets it;
    - an unread word;
    - a command word;
    - an unread `--`.

### `template/src/pdca_harness/leaves.py`

- **`:212-213` → `:212-213`, `_spawn_argv` docstring.** Now names the gemini screen beside codex's. It is
  still the one composition for both the spawn and the screen.
- **`:816` → `:816`, `_invoke` comment.** Same.
- **after `:4911` → `:4912`, `_Launch.drop_env: tuple[str, ...] = ()`.** Defaults to empty, so claude, codex
  and the generic launch are byte-identical in behaviour.
- **`:5734` / `:5736` → `:5736-5738` / `:5740`, `_builder_launch` docstring.** A gemini bullet.
- **after `:5788` → `:5793-5794`, `_builder_launch` routing.**
  `if profile.name == "gemini": return _gemini_launch(...)`.
  - It sits after the claude / `cwd_discovery` branch and the codex routing (`:5791-5792`).
  - Its comment (`:5795-5802`) drops "gemini" from "Other command builders".
- **after `_codex_unconfined` (base `:5868-5898`) → `:5908-5930`, `_gemini_launch`.**
  - **Grants:** the same as before (#230): `--include-directories <bundle> --include-directories <staging>`.
  - **What it reads:** `families.gemini_argv_unconfined(_spawn_argv(cfg, builder, profile, extra_argv=extra,
    stream_json=_BUILDER_STREAM))`. That is the argv `_invoke` spawns, `[families.gemini]` `model` / `effort`
    mapping included (`_invoke` composes with `_spawn_argv` at `:817`).
  - **Not confined:** `_Launch(edit_root, extra, "the gemini builder's argv …", profile)`. The env is left
    as it is, so an explicit `--no-sandbox` stands.
  - **Confined:** `_Launch(..., "", profile, drop_env=_gemini_sandbox_env(env))`.
- **new, `:5933-5979`, `_gemini_sandbox_env(env) -> tuple`.** It works on `effective = {**os.environ, **env}`.
  - **`SANDBOX`:** held present and empty, `only("SANDBOX", "")`.
  - **`GEMINI_SANDBOX`:** kept when every spelling enables. Otherwise it is held present with the first
    enabling value, or `true`.
  - **Case-insensitive host.** This is `os.name == "nt"` or a `PATHEXT` in the effective env, the seam
    `_publisher_gits` uses (base `:9959` → `:10041`). There, a held key's other-case names are popped from
    the overlay and, when inherited, returned for `drop_env`.
- **`:6276-6285` → `:6360-6367`, the builder call.** `_invoke_leaf_resilient(..., drop_env=launch.drop_env)`,
  which reaches `_invoke` (`drop_env` param `:756`, `run_env = _with_sandbox_bin(_leaf_env(env, drop_env),
  profile)` at `:830`) through `**kw` on every retry. The comment names both screens.
- **Unchanged.**
  - `_unconfined_why` (`:4124`) still returns "" for the sandbox families. The gemini reason travels as
    codex's does: `_Launch.unconfined` → `_after_builder` (base `:5901` → `:5982`), whose one line is at
    `:5994`.
  - The brief's "argv reading in `_unconfined_why` / `_after_builder`" is met on that path.

### `docs/04-do.md`

- **`:907-909` → `:907-912`.** The #977 status paragraph now says #1032 is split: #1098 (this) and #1099
  (`--include-directories`).
- **after `:1123` → `:1127-1210`.** New section `### Where the gemini builder runs (issue #1098)`, ahead of
  `### What Do produces` (`:1124` → `:1211`). It covers:
  - the argv rules (on, off, not read including the new `--` rule, command words);
  - the env rules;
  - the `.env` presence test, quoted with `settings.ts:789`;
  - what the driver holds;
  - the child's own `SANDBOX`;
  - the `PATHEXT` seam;
  - "What it does not cover". That list carries the brief's residuals (the version pin, lane cleaning without
    `-x`, native Windows) and also `GEMINI_SANDBOX_IMAGE` / `SANDBOX_FLAGS` / `SANDBOX_MOUNTS` /
    `SEATBELT_PROFILE`, `tools.sandbox`, `gemini.cmd`, the bundle grant, `TMPDIR` and #1099.

### `template/tests/test_builder_sandbox_gemini.py` (new, 19 tests)

- **Fixture:** exactly as the brief specifies.
  - **Run:** a temp instance beside a local git target; `driver.advance` from PLANNED in a lane
    (`<tmp>/checkout.pdca-wt`, asserted as `workdir`); `HOME` at a temp dir.
  - **Fake:** `leaves._invoke_leaf_resilient` is replaced by a recorder of `workdir`, `extra_argv`, `env`,
    `drop_env` (`kw.get("drop_env", ())`), `profile`, and the call count (exactly one call asserted).
  - **Effective env:** production `leaves._leaf_env(env, drop_env)` under the cell's `os.environ`.
  - **What gemini-cli reads:** `gemini_reads` is the `settings.ts:789` presence rule, stated once with its
    citation. No `.env` is written or read.
- **Imports:** only symbols on base `main` (`driver`, `leaves`, `state`, `Config`, `LeafConfig`, `_leaf_env`).
  So with production reverted, every red cell loads and fails on an assertion.
- **Tables:**
  - `ON`, including the new guard `gemini -s --yolo -- mcp`;
  - `OFF`;
  - `UNREAD`;
  - `COMMANDS`;
  - `DASHES` (new: `-s -- mcp`, `-s -y -- mcp`, `-s -r -- --no-sandbox`);
  - `LAUNCHERS`.
- **Env cells:**
  - inherited `SANDBOX=1`;
  - inherited `GEMINI_SANDBOX=false`;
  - three `.env` cells;
  - both at once;
  - `docker` kept (guard);
  - `PATHEXT` + lower-case;
  - `PATHEXT` + `docker` / `false` variants;
  - the no-`PATHEXT` control (guard).
- **Plus:** the two `[families.gemini]` override cells, the grants guard, and the docs-presence test.

## The `--` rule (new in this iteration)

gemini-cli parses its argv twice:

- **The top-level parse** knows only the global options (`isCommand`, `debug` / `-d`, help, version), and
  picks a subcommand from the first positional (`config.ts:171-233`, commands registered `:284-289`).
- **The default command's parse** (`$0 [query..]`, `config.ts:292`) knows the full option table.

In yargs-parser, a one-dash option that is not a boolean takes the next word as its value whenever that word
is not shaped like a flag. `--` alone is not, because the test is `/^(-|--)[^-]/`. So:

- **In the top-level parse**, every one-dash option except the global booleans (`-s`, `-y`, `-m`, …) is
  unknown, and it takes a following `--` as its value. The words after it become positionals, and
  `gemini -s -- mcp` runs `mcp`. Real v0.73.0 printed `mcp`'s usage; `gemini -s -y -- mcp list` failed in
  `mcp list` with "Unknown arguments: s, y".
- **In the `$0` parse**, `-r` / `--resume` (`config.ts:415-417`) and `-w` / `--worktree` (`:323-325`) are
  strings declared with no `nargs`, so they take the `--` too. gemini-cli then reads the following words as
  options: `-s -r -- --no-sandbox` switches the sandbox off. In the oracle that run stopped first on "Error
  resuming session" (exit 42).
- **What does not take it.** A long option never takes a word starting with `-`. `nargs` and array options
  stop at a `--` (`-m --` gives "Not enough arguments following: m"). So a `--` after anything but a one-dash
  word ends the options in both parses. The oracle confirms it: `-s --yolo -- mcp`, `-s x -- mcp` and
  `--sandbox -- mcp list` all started the sandbox, and `gemini -- mcp list` ran the agent instead of `mcp`.

**Rule chosen** (`families.py:508-512`, reason `:544-546`): a `--` directly after a word of shape `^-[^-]` is
not read. It prints the line, and nothing after it is read. That is a 4-line check and a 3-line reason.

- **What it costs.** It over-reports `-s -- …` and `-y -- …`; both were sandboxed in the oracle:
  `-s -- -s` and `-s -y -- --no-sandbox`.
- **Why that is acceptable.** gemini's Do builder gets its prompt on stdin. `_spawn_argv` (`leaves.py:205-227`)
  adds no positional, the profile sets no `seed_separator` (`families.py:85-91`, `:144-148`), and only an
  interactive leaf gets a bare seed (`leaves.py:850`). So a builder argv has no reason to carry a `--`.

**Rejected alternatives, with cost:**

- **Flag subcommand names after `--` too** (+1 line). This closes only the dispatch half (`-s -- mcp`), not
  `-r -- --no-sandbox`.
- **Model which one-dash options take a value.** That needs the option table, the 30 `$0` options with type,
  `nargs` and alias, plus the two-parse model; see the next section.

## Rejected: a full gemini-cli option table (the `codex_options` approach)

- **Cost.** `codex_options` (`families.py:238-334`) is the peer.
  - **The `$0` options.** A faithful gemini reader needs the 30 options the `$0` command declares
    (`config.ts:292` ff.), each with type, `nargs` and alias.
  - **The rest.** It also needs the 2 globals and a model of the top-level parse. And it needs the 6
    subcommands' own strict option tables. Three of those declare a `-s` of their own: `mcp add`,
    `mcp remove` and `skills disable`, as `-s/--scope` (bundle `gemini-RCN4S65C.js:5294`, `:5409`,
    `:6812`).
  - **Size and upkeep.** Call it 80-120 lines of tables plus a yargs-parser port, re-checked on every
    gemini-cli release.
- **The superset instead.** It needs 6 + 2 + 4 + 2 + 9 table entries and a ~50-line loop. Its only failure
  mode is over-reporting: the line prints for some sandboxed argvs, as listed in the oracle section. That is
  the fail-closed direction the brief asks for ("any argv spelling Do cannot classify prints the line").

Other rejections:

- **Drop-only `SANDBOX`** (`drop_env` alone).
  - **Why it fails.** Under the `.env` presence rule a dropped key is filled from a `.env`.
  - **Gate.** The `.env SANDBOX=1` cell is red for it, as the brief says (l.39).
  - **Live.** A real run showed it too: base env + `.env SANDBOX=1` → no sandbox; see the live check.
- **Reading or scanning `.env`.** Out of scope by the Plan ruling ("we don't want to parse the .env file").
  The fix does not need it: holding both keys present makes every `.env` inert for them.
- **Pinning `GEMINI_SANDBOX_IMAGE` too.** Needs a version-specific choice of image, or of "unset". This is
  the deferred T5 judgment, left for the human (see Residuals).

## gemini-cli v0.73.0 facts relied on

Quoted from tag `v0.73.0` (raw.githubusercontent.com) and from the installed bundle
`~/.local/lib/node_modules/@google/gemini-cli`, whose `package.json` says `"version": "0.73.0"`.

**Loader side: a presence test.** `packages/cli/src/config/settings.ts:789`, verbatim:

    if (!Object.hasOwn(process.env, key)) {

- **What it means.** That is `Object.hasOwn`, a presence test, not a truth test. A key present with `""`
  blocks the `.env` value, and a dropped key lets the `.env` fill it.
- **Loader conditions.**
  - The loader is `loadEnvironment`, `settings.ts:720-798`; `findEnvFile` is `:618-656`, which looks in the
    cwd, its ancestors, then `$HOME`.
  - An untrusted workspace loads only the auth-whitelisted keys (`:775-778`), so a `SANDBOX` from a `.env`
    matters in a trusted workspace.
  - Excluded vars (`:86-91`) do not include `SANDBOX` / `GEMINI_SANDBOX`.
  - `main` loads settings, and with them the `.env` (`loadSettings` → `loadEnvironment`, bundle
    `chunk-OK5CYNMV.js:38994`), before its sandbox test.

**Reader side: no read treats an empty `SANDBOX` as set.**

- **Tag lines:**
  - `packages/cli/index.ts:60` `if (!process.env['GEMINI_CLI_NO_RELAUNCH'] && !process.env['SANDBOX'])`;
  - `packages/cli/src/gemini.tsx:706` `if (!process.env['SANDBOX'] && !argv.isCommand) {`;
  - `packages/cli/src/config/sandboxConfig.ts:47` `if (process.env['SANDBOX']) {`;
  - `packages/core/src/config/storage.ts:86` `return !!process.env['SANDBOX'];` (and `:97` compares it with
    `=== 'sandbox-exec'`).
- **Full scan of the installed bundle.** I went beyond the brief's partial scan. The scan covered every
  `SANDBOX` read in the files the v0.73.0 entry loads: `gemini.js`, `gemini-RCN4S65C.js`, `chunk-57BXDRHO`,
  `chunk-O37JZ627`, `chunk-ZNXJHYID`. Each one is one of:
  - a truth test: `if (env.SANDBOX)`, `!env.SANDBOX`, `!!env.SANDBOX`, or `env.SANDBOX && env.SANDBOX !== …`;
  - a comparison `=== "sandbox-exec"`;
  - a value taken under a truth test. The four `const sandbox… = process.env["SANDBOX"]` at `O37JZ627:39724`,
    `:39899` and `ZNXJHYID:363129`, `:374629` are then used as `if (sandbox)` / `!!sandboxType && …`.
- **No presence test.** There is no `in` / `hasOwn` test of `SANDBOX` anywhere in those files. (Older
  chunks left in the bundle directory are not loaded.)

**The switch.**

- `sandboxConfig.ts:52-53`: `process.env['GEMINI_SANDBOX']?.toLowerCase().trim() ?? ''`, which takes
  precedence over the argv.
- `:58-59`: `'1'` / `'true'` mean on; `'0'` / `'false'` / empty mean off.
- `:26-33`: `VALID_SANDBOX_COMMANDS` is docker, podman, sandbox-exec, runsc, lxc, windows-native; any other
  string throws (`:66-71`).
- `config.ts:680-682`: `if (argv.sandbox) { process.env['GEMINI_SANDBOX'] = 'true'; }`.
- Image: `sandboxConfig.ts:155-156` `GEMINI_SANDBOX_IMAGE ?? GEMINI_SANDBOX_IMAGE_DEFAULT ?? …`, and `:165`
  `return command && (image || isNative)`.

**The sandboxed child.**

- **Seatbelt** prefixes `SANDBOX=sandbox-exec` (`packages/cli/src/utils/sandbox.ts:381`).
- **docker / podman** pass `args.push('--env', `SANDBOX=${containerName}`)` (`:983`, in `start_sandbox`,
  `:120`; runsc is docker with `--runtime=runsc`, `:477-478`, `:553-555`).
- **Correction to the brief:** `:1404` (`envArgs.push('--env', `SANDBOX=${containerName}`)`) is the **LXC**
  path (`start_lxc_sandbox`, `:1196`, comment `:1403` "Mark that we're running inside an LXC sandbox"), not
  docker/podman.
- **So** in every relaunching backend the child sees a truthy `SANDBOX` of gemini-cli's own, and the
  driver's `""` never reaches it. The child does not relaunch: `gemini.tsx:706` / `index.ts:60` are skipped
  on that truthy value first. A forced `GEMINI_SANDBOX=true` reaching it is therefore harmless.
- `windows-native` has no relaunch in `sandbox.ts`, so there is no child value to cite. On a non-win32 host it
  is refused (`sandboxConfig.ts:80`).

**isCommand.**

- `config.ts:177-181`: the hidden `--isCommand`.
- `:226-232`: the middleware sets it when the first positional is a subcommand name or alias, or on
  `--list-models`.
- `gemini.tsx:706`: no sandbox then.
- Subcommand names in the bundle: `command: "mcp"`, `"extensions <command>"` alias `extension`,
  `"skills <command>"` alias `skill`, `"hooks <command>"` alias `hook`, `"gemma"`, `"models [command]"`.

## Evidence

### C4 (the project's runner `engine/scripts/run-verify.sh`, final patch)

- **Green leg:** `Ran 19 tests … OK`.
- **Red leg** (production hunks reverted, test kept): `Ran 19 tests … FAILED (failures=38)`, across 15
  distinct tests.
- **Runner verdict:** `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **Green both ways:** the 4 guards the brief names. Those are the argv-on cells, the grants, `docker` kept,
  and the no-`PATHEXT` control.
- **Red only without the fix:** all three new `DASHES` cells.

### Oracle: the reader against the real gemini-cli 0.73.0 (non-gated)

- **Setup.** The real bundle with an empty `PATH` (so no docker), a scratch `HOME`,
  `GEMINI_CLI_NO_RELAUNCH=true`, a scratch `TMPDIR`, and the prompt on stdin. Exit 44 ("failed to determine
  command for sandbox") means the sandbox was required; 41 (auth) means no sandbox; 1 means a parse error.
- **Result.** **81 argvs, 0 that the reader reads "on" and gemini-cli did not sandbox.** All 22 the reader
  reads as on gave 44.
- **The 59 not-on verdicts:**
  - 24 no-sandbox;
  - 12 parse errors;
  - 8 other (resume error 42, a subcommand's usage);
  - 15 gave 44 in this no-docker setup:
    - **`--isCommand` and `--is-command`** stop in `loadCliConfig` → `loadSandboxConfig` (`config.ts:937`)
      before main's `isCommand` test. With a fake docker they made **no** docker call, so they really run with
      no sandbox. `--list-models` / `--listModels` set `isCommand` the same way (`config.ts:230-232`), but
      were not run live.
    - **The rest are fail-closed over-reports:** `--no-sandbox.x`, `---s=false`, `--s-=false`,
      `--sandbox.enabled=false`, `-s mcp list` (sandboxed: `-s` takes `mcp` at the top level), `-s -p mcp`,
      `-s --prompt mcp`, `-s -- -s`, `-s -- --isCommand`, `-s -- --list-models`, `-s -y -- --no-sandbox`.
- **Before the `--` rule**, the same oracle found 14 disagreements among 30 new argvs. All 14 were then
  fixed:
  - `-s -- mcp|models|hooks`;
  - `-s -- mcp list`;
  - `-s -y -- mcp`;
  - `-s -m|-p|-ym -- --no-sandbox`;
  - `-s -m -- -s`;
  - `-s -r|-w|-yr -- --no-sandbox`;
  - `-s -r -- -s`;
  - `-s -r -- --sandbox=false hi`.
- **Earlier pass.** The first pass of this iteration (51 argvs, before the `--` rule) found 0 disagreements.
  It included iteration 1's failing `-s ---sandbox=false`.

### Live env check: real gemini-cli 0.73.0, fake `docker` (the brief's optional check, non-gated)

**Setup.**

- **Command and env:** `gemini -s -p hi` from a lane holding the cell's `.env`, run with `env -i` and only:
  - `HOME` = scratch;
  - `PATH` = a dir with a fake `docker` (logs each call, exits 1), then `/usr/bin:/bin`;
  - `TMPDIR` = scratch;
  - `GEMINI_CLI_TRUST_WORKSPACE=true`, which makes the lane trusted (`checkPathTrust`), so the `.env` is
    loaded;
  - `GEMINI_API_KEY=dummy-not-a-key`;
  - `HTTPS_PROXY` / `HTTP_PROXY=http://127.0.0.1:9`, a dead proxy, so nothing leaves the host.
- **Envs compared.** The "driver" cells add exactly what the driver hands the builder, `SANDBOX=` (empty)
  and `GEMINI_SANDBOX=true`.
- **Reading the result.** "2 docker calls" means gemini-cli began its docker sandbox launch, then failed with
  `FatalSandboxError: Sandbox image '…/sandbox:0.73.0' is missing or could not be pulled`. "0" means it ran
  the agent in-process, then failed with `fetch failed`.

| env | `.env` in the lane | docker calls | reading |
|---|---|---|---|
| base | `SANDBOX=1` | 0 | **the hole**: no sandbox |
| driver | `SANDBOX=1` | 2 | sandbox started: **fixed** |
| base | `GEMINI_SANDBOX=false` | 2 | v0.73.0 overrides it under `-s` (`config.ts:680-682`) |
| driver | `GEMINI_SANDBOX=false` | 2 | sandbox started |
| base + inherited `SANDBOX=1` | none | 0 | **the hole** |
| driver (what replaces an inherited `SANDBOX=1`) | none | 2 | sandbox started: **fixed** |
| driver | `GEMINI_SANDBOX_IMAGE=` (empty) | 0 | **T5 residual**: no container sandbox (`sandboxConfig.ts:165`), left to the human |

- **Recipe** (to repeat it): the script was `.cache/pdca-1098/livecheck.sh` in the worktree, gitignored scratch
  and not in the patch. The essential command, from inside the lane, is:

      env -i HOME=… PATH=<fakebin>:/usr/bin:/bin TMPDIR=… FAKE_DOCKER_LOG=… \
        GEMINI_CLI_TRUST_WORKSPACE=true GEMINI_API_KEY=dummy-not-a-key \
        HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 [SANDBOX= GEMINI_SANDBOX=true] \
        node <gemini-cli>/bundle/gemini.js -s -p hi </dev/null

- **A mistake of mine, caught.** My first re-run this session forgot to `cd` into the lane. gemini-cli then
  found no `.env`, and every `.env` row read "sandboxed". I caught it by checking the base row against the
  hole, and the table above is the corrected run. It matches the run made earlier in this session.

### T2, T3, C5, hooks

- **T2** (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, `render_site: … link audit OK`,
  `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`.
- **T3** (`engine/scripts/run-suite.sh`): rc 1. It has **one** failing test, which also fails on the base:
  - **The test.** `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
    (`family='claude', interactive=True`): `AssertionError: Lists differ: ['PATH'] != []`.
  - **Driver suite:** `Ran 3762 tests … FAILED (failures=1, skipped=4)`, and that test is the failure.
  - **Root suite:** `Ran 52 tests … FAILED (failures=1)`. The failure is `test_render_then_slice`, because the
    rendered project's suite inside it (`Ran 3762 tests … FAILED (failures=1, skipped=29)`) fails on the same
    test.
  - **The `overloaded_error 529` lines** in that output come from the suite's own transient-error fixtures;
    passing tests print them too. Iteration 1's reading of them as the cause was wrong.
  - **Parity.** The same test, run alone on a `git archive f2a472e` extract of the base with the same venv,
    fails the same way (`['PATH'] != []`, claude, interactive). It is a host `PATH` difference. The patch does
    not touch `_publisher_gits` or `_with_sandbox_bin`, and `drop_env` is non-empty only for a confined gemini
    builder.
  - **Iteration 1's other host failure** (`test_leaf_sandbox_install.py:1299`, `bwrap` trust) did not recur.
- **Every suite that imports the changed code, on the final tree.** 17 modules, 647 tests; the only failure is
  that same test:
  - `test_builder_sandbox_claude` / `_codex` / `_gemini`;
  - `test_doctor`;
  - `test_do_input_hold`;
  - `test_driver_slice`;
  - `test_families`;
  - `test_flow_wave_mode_none`;
  - `test_leaf_memory_cap`;
  - `test_leaf_sandbox_install`;
  - `test_leaf_workspace_admission`;
  - `test_loop_escalation`;
  - `test_reviewer_target_git`;
  - `test_role_prompts`;
  - `test_seed_spill`;
  - `test_verify_base`;
  - `test_verify_red_leg`.
  
  That includes the codex peer's `test_gemini_keeps_its_bundle_grant` (`test_builder_sandbox_codex.py:227`)
  and the claude `cwd_discovery` gemini cell. Also run on the final tree: `test_build_error_log`, 12 tests OK,
  including `test_a_gemini_builders_stderr_survives_in_the_log` (`:273`). With the driver's unconfined line on
  stderr, its log assertions still hold.
- **C5** (`engine/scripts/run-prod-path.py`): `PDCA-EVIDENCE: 1 added driver-suite test(s) import the
  production package 'pdca_harness'`.
- **Commit hooks** (`.pre-commit-config.yaml`).
  - **No formatter is configured.**
  - **`forbid-machine-local-files`:** no such file is touched.
  - **gitleaks:** run per file over stdin, as the staged-blob hook does (`--no-banner --redact
    --ignore-gitleaks-allow`): rc 0 on all four files.
  - **Other checks:** `git diff --check` is clean, and no added line is over 100 columns.
- **`patch.diff`** is `git diff` of the worktree. The new test is `git add -N`, so it is included.
  `git apply --check -R` against the tree is OK.

## Refuting my own test

**(a) Genuine red? Yes.**

- **Run.** The project's C4 runner reverted the production hunks (`families.py`, `leaves.py`,
  `docs/04-do.md`) and kept the test.
- **Result.** 38 failures across 15 of the 19 tests.
- **The 4 tests green both ways** are the guards the brief calls green-both-ways: argv-on with a clean env,
  the grants, `docker` kept, and the no-`PATHEXT` control.
- **Each red test** shows the defect, not a load error. The test imports only base symbols:
  - **argv cells:** off / absent / unread / command / dashes / launcher, and the composed-override cell. They
    get no line, because base `_unconfined_why` returns "" for gemini.
  - **env cells:** the effective env still holds `SANDBOX=1` / `GEMINI_SANDBOX=false`, or lacks the key so
    the `.env` value wins.
  - **docs cell:** the section is missing.

**(b) Production path? Yes.**

- **The path.** Each cell runs `driver.advance` from PLANNED → `leaves._do_build_launch` → `_builder_launch`
  → `_gemini_launch`. That composes through the production `_spawn_argv` (the composition `_invoke` spawns),
  reads through the production `families.gemini_argv_unconfined`, and holds through
  `_gemini_sandbox_env`.
- **The call and the line.** The call is `_invoke_leaf_resilient(..., drop_env=launch.drop_env)`. The line
  is the production `_after_builder` print, captured from stderr.
- **What is faked.** Only `_invoke_leaf_resilient` (the vendor process) and `time.sleep`.
- **The effective env** is the production `_leaf_env(env, drop_env)` under the cell's real `os.environ`.
- **Not mocked.** The reader is not mocked anywhere. Beyond the gate, its verdicts were checked against the
  real gemini-cli (81 argvs), and the held env against a real gemini-cli launch (the live table).

**(c) Fixture includes the fault? Yes.**

- **Hostile values** sit in the cell's real `os.environ`: `SANDBOX=1`, `GEMINI_SANDBOX=false`, and
  lower-case `sandbox=1` / `gemini_sandbox=false` with a Windows `PATHEXT`.
- **The `.env` values** are fed through the presence rule against the effective env. That is exactly what
  makes a drop-only fix fail the `.env SANDBOX=1` cell.
- **The argvs** include:
  - iteration 1's two escapes (`-s ---sandbox=false`, `timeout -s KILL 60 gemini`);
  - the `env SANDBOX=1 gemini -s` launcher;
  - a `[families.gemini]` `effort_argv=["--no-sandbox"]` override, read in the composed argv;
  - this iteration's `-s -- mcp`, `-s -y -- mcp` and `-s -r -- --no-sandbox`.
- **Nothing curated out.** Every cell launches through the real lane worktree.

## Residuals and items for the human

- **T5 (deferred finding 0): `GEMINI_SANDBOX_IMAGE`.** Live, above: with the driver's env and `-s`, an empty
  `GEMINI_SANDBOX_IMAGE` (inherited, or from a trusted `.env`) makes v0.73.0 start **no** container sandbox.
  The driver still reads that builder as confined.
  - **Status.** Documented in `docs/04-do.md` ("What it does not cover"), along with `SANDBOX_FLAGS`,
    `SANDBOX_MOUNTS` and `SEATBELT_PROFILE`, which change what a sandbox reaches.
  - **Your choice.** Hold the image key too (drop it, or set it present and non-empty, which needs an image
    choice), or narrow the confinement claim.
  - **Why it is not decided here.** The brief scopes this child to the two keys, and the finding is deferred
    to you.
- **Version pin.** Every rule above is v0.73.0's. Under an older gemini-cli, `-s` does not set
  `GEMINI_SANDBOX` itself, and the held value is then what decides. Under v0.73.0 a kept `docker` is
  overwritten with `true` once `-s` is read (`config.ts:680-682`).
- **Native Windows is unverified.** There is no native Windows run (the same as the `_publisher_gits`
  residual). The open questions are whether an empty `SANDBOX` survives a Windows env block, and `gemini.cmd`
  as `argv[0]`, which is not read and so prints the line.
- **A sandbox switched on with no argv word** (by `GEMINI_SANDBOX` or `tools.sandbox` in gemini settings) is
  read as unconfined: the line prints, a fail-closed over-report.
- **Lane cleaning without `-x`** (`worktree.py:1161-1163`) keeps an ignored `.env`. The held keys make it
  inert for `SANDBOX` / `GEMINI_SANDBOX` (see the live table), not for the T5 keys.

## Housekeeping disclosures

- **Files outside my roots.** During the live check, before I pointed `TMPDIR` into scratch, gemini-cli wrote
  10 error reports into the host's `/tmp`. I cannot remove them (no `rm`); please remove them:
  - `/tmp/gemini-client-error-Turn.run-sendMessageStream-2026-12-09T13-11-48-898Z.json`, `…T13-12-11-116Z.json`,
    `…T13-12-31-678Z.json`, `…T13-13-04-115Z.json`, `…T13-13-27-122Z.json`;
  - `/tmp/gemini-client-error-generateJson-api-2026-12-09T13-11-31-482Z.json`, `…T13-11-55-928Z.json`,
    `…T13-12-16-669Z.json`, `…T13-12-48-933Z.json`, `…T13-13-10-137Z.json`.
  
  They hold only "fetch failed" traces from a dummy key and a dead proxy. Eight older `…T12-33…` / `…T12-34…`
  reports in `/tmp` predate this session and are not mine. Every later run wrote only to scratch.
- **Scratch.** It lives in the worktree at `.cache/pdca-1098/`, which `.gitignore:11` (`/.cache/`) ignores, so
  it is outside the patch. It holds the oracle scripts and outputs, gate logs, the live-check script, and the
  `git archive` base extract.
- **Worktree index.** The new test is staged intent-to-add (`git add -N`) in the worktree index. Nothing is
  committed or pushed, and no PR is opened.
- **No undeclared external dependency.** gemini-cli 0.73.0 was installed for the non-gated checks, and the
  gated tests need nothing beyond the suite. So there is no NEEDS-HUMAN external-dependency marker.

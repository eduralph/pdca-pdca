# Build notes — #1098 builder-sandbox-gemini-argv-and-launch-env

**Base built on:** `$PDCA_WORKTREE` at `f2a472e` (`main`, which is "Merge pull request #1096", so
#1031 is merged unchanged on top of `f475324`). Under the brief's drift rule, an unchanged #1096
merge means publish only rebases onto `main`, and `main` already is this base. Every
`path:line` below is on `f2a472e` plus this patch.

## What changed and why

### 1. The argv reader: `template/src/pdca_harness/families.py:416-507` (new, after `codex_dirs`)

- `gemini_argv_unconfined(argv)` (`families.py:454`) reads the composed argv as yargs reads
  gemini-cli v0.73.0's boolean `--sandbox` / `-s` (`config.ts:337-341`). The last word that
  sets the sandbox decides, so off-then-on is on and on-then-off is off.
  - **On:** `-s`, `--sandbox`, `--s`, `--sandbox=true`, `-s true`, `-ys` (a letters-only
    cluster).
  - **Off:** `--no-sandbox`, `--no-s`, `--sandbox=<anything but true>`, `-s false`.
  - Reading stops at `--`.
  - **Fail-closed:** a short cluster holding `s` plus a non-letter (`-s=false`, `-s5`) and
    `--no-sandbox=…` are "unread" and force the line wherever they stand.
  - It returns `""` only when the last setter is on and nothing is unread.
- `gemini_sandbox_env_on(value)` (`families.py:442`) and `GEMINI_SANDBOX_ON_VALUES`
  (`families.py:438`): `1`, `true` and `VALID_SANDBOX_COMMANDS`, lower-cased and trimmed the
  way JavaScript trims (`_JS_TRIM`, `families.py:432`). Checked against the installed 0.73.0
  bundle (see "gemini-cli source" below).
- `gemini_shown` (`families.py:448`) keeps a reason on one line.
- **No `FamilyProfile` field was added**, so #1031's validator is untouched.

### 2. The launch: `template/src/pdca_harness/leaves.py`

- `_Launch.drop_env` (`leaves.py:4912`) is a new defaulted field.
- `_builder_launch` routes gemini to `_gemini_launch` (`leaves.py:5793-5794`). It still runs
  after the `cwd_discovery` branch, so a gemini instance set `cwd_discovery = true` keeps its
  existing unconfined path. The docstring and comment were updated (`:5736-5741`, `:5801-5802`).
- `_gemini_launch` (`leaves.py:5908`) keeps today's cwd (`edit_root`) and grants (bundle and
  output dir, #230). It composes the spawned argv with `_spawn_argv` (the one composition
  `_invoke` uses, so `[families.gemini]` overrides are read; the docstring at `:212-213` was
  updated).
  - If `gemini_argv_unconfined` gives a reason, it returns `"the gemini builder's argv …"` as
    `unconfined` and does **not** touch the env. That respects an explicit off; the brief
    says "nothing the driver sets in the env ever overrides an argv that turns the sandbox
    off".
  - Otherwise it calls `_gemini_sandbox_env(env)` and returns its drop set.
- `_gemini_sandbox_env` (`leaves.py:5941`):
  - `SANDBOX` is held **present and empty** in the overlay.
  - `GEMINI_SANDBOX` is kept when every inherited or overlaid value enables the sandbox
    (`docker` and so on). Otherwise it is set to `true`.
  - On a case-insensitive host (`_env_names_any_case`, `leaves.py:5931`: `os.name == "nt"`
    or a `PATHEXT`, the same seam as `_publisher_gits` at `leaves.py:10042`), every other-case
    spelling (`sandbox`, `gemini_sandbox`) is popped from the overlay and dropped from
    inheritance (`drop_env`). The key then exists once, in capitals.
  - Without the seam, other-case names are left alone. On POSIX they are other variables.
- `_do_build_launch` passes `drop_env=launch.drop_env` to `_invoke_leaf_resilient`
  (`leaves.py:6368`). The overlay itself is the same `env` dict that already reaches
  `_invoke` → `_leaf_env` (`leaves.py:633`).
- `_unconfined_why` (`leaves.py:4124`) and `_after_builder` (`leaves.py:5983`) are
  unchanged. The reason flows through `launch.unconfined` into `_after_builder`'s existing
  single line, the same way codex's does (#1031).

### 3. Docs: `docs/04-do.md:1126-1184` (new `### Where the gemini builder runs (issue #1098)`), and the #977 status paragraph (`:907-911`)

- The section covers the argv reading, both env variables, the `.env` presence rule, the
  child's own `SANDBOX`, and the case-insensitive seam.
- Residuals:
  - the v0.73.0 version pin on `settings.ts:789` and `config.ts:680-682`;
  - lane cleaning without `-x`;
  - the unverified native-Windows empty-value question;
  - the bundle grant, `TMPDIR` and `--include-directories` being out of scope (#1099).
- `docs/` is not templated (there is no `template/docs/04-do.md`), and no `pdca.toml` key was
  added, so nothing in `template/` has to change alongside it.

## Mechanism choice (cause-removal vs guard)

The brief rules out drop-only. Under gemini-cli's presence rule a dropped `SANDBOX` is filled
from any `.env`. The cause is "the effective env lacks the key, or holds a falsy or
off value". Holding both keys present and set removes it for every `.env` at once, and the
driver reads no `.env` at all, so there is no parser to get wrong. That was the
source of #1032's churn: the v4 `_dotenv_sandbox_key` / `_DOTENV_*` regexes, about 200 lines
in `iteration-v4/patch.diff:363-561`, which this patch does not carry.

I reused v4's argv-reading idea, but not its "any off anywhere is off" rule. The brief
requires off-then-on to read as on (yargs' last-wins), and v4 would have printed the line
there. I also reused v4's `_JS_TRIM` and on-values, and its test fixture shape (`_cfg`,
the lane setUp, the `_Fake` recorder).

Rejected: also setting `SANDBOX=""` when the argv is off. It cannot enable anything, but
the brief says the env is "not forced" in off cells. Touching it would make the off case
depend on the driver's env edits for no benefit. The test asserts that the off case
leaves `SANDBOX` / `GEMINI_SANDBOX` absent.

## gemini-cli source (re-checked against the installed 0.73.0)

The installed package is `~/.local/lib/node_modules/@google/gemini-cli`, `package.json`
`"version": "0.73.0"`. Its entry is `bundle/gemini.js`, which imports `gemini-RCN4S65C.js`.

- **Loader, a presence test.** The bundled `loadEnvironment` (`chunk-FOPB55J4.js:38218`)
  is, verbatim, `if (!Object.hasOwn(process19.env, key)) {`. The source copy
  `sources/gemini-cli-v0.73.0/packages-cli-src-config-settings.ts.txt:789` is, verbatim,
  `          if (!Object.hasOwn(process.env, key)) {`. This is a presence test
  (`Object.hasOwn`), not a truth test: a key that is present but empty blocks the `.env`
  value.
  - Also seen: an untrusted workspace loads only `AUTH_ENV_VAR_WHITELIST` (`:38209-38213`).
- **Reader side.** Every read of `SANDBOX` in the bundle (all `*.js`, de-duplicated) is a
  truth test or an equality test:
  - `if (process.env["SANDBOX"]) return ""` (getSandboxCommand, `gemini-RCN4S65C.js:8404`);
  - `if (!process.env["SANDBOX"] && !argv.isCommand)` (`:19719`);
  - `if (!process.env["GEMINI_CLI_NO_RELAUNCH"] && !process.env["SANDBOX"])` (`gemini.js`,
    `run()`);
  - `return !!process.env["SANDBOX"]`, `const notUsingSandbox = !process.env["SANDBOX"]`;
  - `=== "sandbox-exec"` and `x && x !== "sandbox-exec"` forms;
  - `sandboxType`, read as `!!sandboxType && …`.

  None treats a present-but-empty value as set.
- **GEMINI_SANDBOX.** `process.env["GEMINI_SANDBOX"]?.toLowerCase().trim()`:
  - `"1"` / `"true"` → on;
  - `"0"` / `"false"` / empty → off;
  - any other string must be in `VALID_SANDBOX_COMMANDS` = docker, podman, sandbox-exec,
    runsc, lxc, windows-native, or gemini throws `FatalSandboxError`
    (`gemini-RCN4S65C.js:8380-8420` region).

  Under `-s`, `loadCliConfig` sets `process3.env["GEMINI_SANDBOX"] = "true"`
  (`gemini-26TLSIQJ.js:8926`, `config.ts:680-682`).
- **The sandboxed child.** The source copy `packages-cli-src-utils-sandbox.ts.txt` sets
  `` `SANDBOX=sandbox-exec`, `` (seatbelt, `:381`) and
  `` args.push('--env', `SANDBOX=${containerName}`); `` (docker/podman, `:983`), plus
  `` envArgs.push('--env', `SANDBOX=${containerName}`); `` (`:1404`). The bundle has the
  same lines (`SANDBOX=sandbox-exec`, `--env SANDBOX=${containerName}` twice). So the child
  sees a truthy `SANDBOX` and does not re-launch, and the driver's empty one never reaches
  it. A forced `GEMINI_SANDBOX=true` reaching the child is harmless, because the child skips
  on its truthy `SANDBOX` first (`:19719`, `gemini.tsx:706`).

## Live check (optional, non-gated): gemini-cli 0.73.0 is installed, and the check was run

Setup:
- Scratch lane: `<worktree git dir>/live-check/lane`, holding `.env` = `SANDBOX=1`.
- `.gemini/settings.json` sets `{"security":{"auth":{"useExternal":true,…}}}`, so auth is
  skipped and no credentials are needed.
- Env: `GEMINI_API_KEY=dummy-not-a-key`, `GEMINI_CLI_TRUST_WORKSPACE=true` (so the `.env`
  loads in full), `--skip-trust`.
- A Node preload (`NODE_OPTIONS=--import=<scratch>/probe.mjs`) prints each process's
  `SANDBOX` / `GEMINI_SANDBOX` at exit.

| Leg | Env | Result |
|---|---|---|
| pre-fix | no `SANDBOX`, no `GEMINI_SANDBOX` (today's inherited env) | gemini's process ended with `SANDBOX="1"` (from the lane `.env`), skipped the sandbox, and went straight to the API (`API key not valid … 400`). **The hole, reproduced live.** |
| post-fix | `SANDBOX=""`, `GEMINI_SANDBOX=true` (what `_gemini_sandbox_env` produces) | `SANDBOX=""` survived (the `.env` was ignored), and gemini **entered its docker sandbox**: the container's own Node (v20.20.2; the host runs v24.23.0) failed to load the host-path probe (`ERR_MODULE_NOT_FOUND`). The image `us-docker.pkg.dev/gemini-code-dev/gemini-cli/sandbox:0.73.0` was already present locally. |

**Correction to my own trail.** Earlier attempts without `useExternal` ended with the same
`400` on every leg. That was the auth step, which runs *before* the sandbox decision, not
evidence about the sandbox. I discarded those runs and used only the probed runs above.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** The project's C4 runner
  (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` / `PDCA_WORKTREE` set) reverts the
  production hunks:
  - Green leg: `Ran 14 tests … OK`.
  - Red leg: `Ran 14 tests … FAILED (failures=21)` → `PDCA-EVIDENCE: C4 PASS`.
  - Red as the brief predicts:
    - every OFF/absent argv cell (`gemini`, `--yolo`, `--no-sandbox`, `--no-s`,
      `--sandbox=false`, `-s --no-sandbox`, `--sandbox --sandbox=false`, `-s false`,
      `-- -s`);
    - the unread-word cells;
    - the `[families.gemini]` override cell;
    - the explicit-off-keeps-inherited cell;
    - inherited `SANDBOX=1`;
    - inherited `GEMINI_SANDBOX=false`;
    - all three `.env` cells, and inherited plus `.env` together;
    - the `PATHEXT` case-insensitive cell (`['sandbox'] != []`);
    - the doc-presence test (the runner reverts the docs hunk too).
  - Green both ways (guards, as the brief expects):
    - the ON cells (`-s`, `--sandbox`, `--sandbox=true`, `--no-sandbox -s`,
      `--sandbox=false --sandbox`, `-ys`, `--s`, `-s true`);
    - `GEMINI_SANDBOX=docker` kept;
    - the no-`PATHEXT` lower-case control;
    - the grants-still-reach-the-builder check.
  - A drop-only fix would leave the `.env SANDBOX=1` cell red: `gemini_reads` returns the
    `.env` value when the key is absent.
- **(b) Production path? Yes.** The test drives `driver.advance` from PLANNED through the
  real `_do_build_launch` → `_builder_launch` → `_gemini_launch` / `_gemini_sandbox_env`.
  Only `leaves._invoke_leaf_resilient` (the spawn) is faked. It records `workdir`,
  `extra_argv`, `env`, `drop_env` (`kw.get("drop_env", ())`), `profile` and a call count.
  The effective env is the production `_leaf_env(env, drop_env)` under the cell's
  `os.environ`. The test imports only base symbols (`_leaf_env`, `driver`, `leaves`,
  `state`, `Config`, `LeafConfig`) and references no new symbol, so it loads on the red leg.
- **(c) Fixture includes the fault? Yes.**
  - Each env cell puts the hostile value into `os.environ` (`SANDBOX=1`,
    `GEMINI_SANDBOX=false`, lower-case keys plus `PATHEXT`).
  - The `.env` cells feed the `.env` value into the cited presence rule
    (`gemini_reads`, `settings.ts:789`) rather than writing a file. The brief says "No `.env`
    file is written or read", and the live check covered a real `.env`.
  - The argv cells use the real composed argv, including a `[families.gemini]` override that
    injects `--no-sandbox`.

## Other suites (`template/tests` discover; root suite)

- `template/tests`: 3757 tests, 1 failure:
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`['PATH'] != []`). It fails identically with this patch's production hunks reverted, so
  it was already failing on this host (probably the sandbox-bin PATH entry) and is unrelated.
- Root suite: 52 tests, 1 failure, `test_render_then_slice`. It fails because it runs the
  rendered template suite, which hits the same `PublisherLeafEnvironment` failure.
- T2 docs gate (`engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link
  audit clean`. The new anchor `#where-the-gemini-builder-runs-issue-1098` resolves.
- Commit hooks (`.pre-commit-config.yaml`): no machine-local file is touched, and
  `gitleaks stdin` exits 0 on all four files. The repo configures no formatter.
  `git diff --check` is clean. No added line exceeds 100 columns.
  - The `_JS_TRIM` constant is written with `\uXXXX` escapes. A first draft had raw invisible
    characters there, which I replaced and checked as byte-identical in value.

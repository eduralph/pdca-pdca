# Build notes — #1032 gemini builder: argv confinement, env pin, `.env` guard

Built on the folded base `a795b9a` (`pdca-integrate: issue_1031`: `main` + #920 + #1052 +
#1053 + #1054 + #1031), in the worktree at `$PDCA_WORKTREE`. Every `path:line` below is
on that base, with this patch applied, unless it says `@0304352`.

## Source check (gemini-cli) — evidence, not a branch point

Repo `google-gemini/gemini-cli`, revision `47337ee168e88a99efc7a3f88fefcb539156d9e6`
(`main` on 2026-12-09, read through `gh api …/contents?ref=<rev>`).

**Precedence: argv, process env, `.env`.**
- `packages/cli/src/config/sandboxConfig.ts:46-49`: if `process.env.SANDBOX` is set **at all**
  (any non-empty value), `getSandboxCommand` returns `''`, so no sandbox starts. gemini takes it
  to mean "already inside the sandbox".
- `sandboxConfig.ts:51-57`: `GEMINI_SANDBOX` (lower-cased, trimmed), when non-empty, **replaces**
  the argv/settings value: "environment variable takes precedence over argument".
- `sandboxConfig.ts:58-63`: `'1'`/`'true'` → true; `'0'`/`'false'`/empty → false → no sandbox.
- `sandboxConfig.ts:26-33, 65-98`: any other string must be one of `docker`, `podman`,
  `sandbox-exec`, `runsc`, `lxc`, `windows-native`, or gemini throws `FatalSandboxError`.
  It does not run unconfined.
- `sandboxConfig.ts:101-118`: with `true`, gemini uses sandbox-exec on macOS, otherwise docker
  or podman. If neither exists it throws, so it never silently runs unconfined.
- `sandboxConfig.ts:130`: `argv.sandbox ?? settings.tools?.sandbox`. Argv beats settings, and the
  env beats both.
- **Values that switch the sandbox on** (`GEMINI_SANDBOX`): `1`, `true`, `docker`, `podman`,
  `sandbox-exec`, `runsc`, `lxc`, `windows-native`. This is `families.GEMINI_SANDBOX_ON_VALUES`
  (`families.py:429`).

**`.env` search order** (`packages/cli/src/config/settings.ts:618-655`, `findEnvFile`). It
starts at the workspace dir (the cwd, `path.resolve`). For each directory up to `/`:
1. `<dir>/.gemini/.env`, only when the workspace is trusted;
2. `<dir>/.env`, unless `--ignore-env` / `advanced.ignoreLocalEnv` is set. With that set, the
   file is still taken when `<dir>` is `$HOME`.

At `/` it falls back to `$HOME/.gemini/.env` (trusted only), then `$HOME/.env`. It loads the
**first** file found, and only that one.

**How a `.env` is loaded** (`settings.ts:720-798`, `loadEnvironment`):
- `:788-791`: a key is set **only if it is not already in `process.env`**.
- `:775-781`: in an untrusted workspace only whitelisted auth keys load.
- `:783-786`: a project `.env` skips `DEBUG`/`DEBUG_MODE`/… (`DEFAULT_EXCLUDED_ENV_VARS`,
  `:86-91`). Neither sandbox key is excluded.

What follows: under the env pin, a `.env` `GEMINI_SANDBOX=false` cannot win, because the key is
already set. **But `SANDBOX` is dropped from the env, so a `.env` `SANDBOX=1` would load and
switch the sandbox off.** The `.env` guard is therefore the real guarantee, as the brief says
("the pin is defence in depth, and the line is the guarantee").

**argv** (`packages/cli/src/config/config.ts`):
- `:337-341`: `sandbox`, alias `s`, `type: 'boolean'` (yargs). Its spellings are `-s`,
  `--sandbox`, `--sandbox=true|false`, `--sandbox true|false` and `--no-sandbox`, and `-s` can
  sit in a short-flag run (`-ys`).
- `:469-476`: `include-directories`, array, `nargs: 1`, comma-separated (`coerceCommaSeparated`).
  yargs camel-case expansion also accepts `--includeDirectories`.
- `:717-720`: settings `context.includeDirectories` are added to the argv ones.

### Channels outside the brief's set — record only, no code (per the brief)

NEEDS-HUMAN: the gemini-cli source shows channels the brief's fixed set does not cover. They are
recorded here and in docs 04's "What it does not cover" list, and are not guarded:
- `SANDBOX_MOUNTS` (`packages/cli/src/utils/sandbox.ts:671-700`): extra docker/podman volume
  mounts. `SANDBOX_FLAGS` (`sandbox.ts:559`): arbitrary container flags such as
  `--privileged` or `-v /:/host`. `SEATBELT_PROFILE` (`sandbox.ts:204`): on macOS it picks a
  permissive profile. `GEMINI_SANDBOX_IMAGE` (`sandboxConfig.ts:154-158`). Each can come from
  the inherited env or from a loaded `.env`, and each widens or loosens a running sandbox
  rather than switching it off.
- The settings files (`settings.json`, user, workspace `.gemini/settings.json` in the lane,
  system, and `GEMINI_CLI_SYSTEM_SETTINGS_PATH`, `settings.ts:110-111`) carry
  `tools.sandboxAllowedPaths` (`config.ts:940-943`) and `context.includeDirectories`
  (`config.ts:718`). A planted lane `.gemini/settings.json` survives the lane clean, as an
  ignored `.env` does.

## What changed, and why

**families.py.** The gemini argv reader sits beside #1031's codex one and is data plus pure
functions. It adds no `FamilyProfile` field, so no new `[families.*]` key is introduced: no
`resolve` validation, no `template/pdca.toml.jinja` or docs-09 change. #1031's
list-of-strings rule (`families.py:104`, `_STRING_LISTS`) is unaffected.
- `GEMINI_DIR_OPTIONS`, `GEMINI_SANDBOX_ON_VALUES` (`families.py:426-431`).
- `gemini_sandbox_signals` (`families.py:433`). It returns the on and off words up to a `--`.
  Anything not plainly on is off: `--sandbox=<other>`, `-s=…`, `-s5`.
- `gemini_argv_unconfined` (`families.py:464`). The argv is confined only with at least one on
  signal and no off signal. This is fail-closed whatever yargs' last-wins rule is for a
  repeated boolean.
- `gemini_dirs` (`families.py:479`): `--include-directories v`, `=v`, the camelCase spelling,
  and comma-split values.

**leaves.py.**
- `_Launch` gains `drop_env` and `dotenv_from` (`leaves.py:4912-4914`).
- `_builder_launch` routes gemini to `_gemini_launch` (`leaves.py:5796-5797`), after the
  cwd_discovery branch. A gemini builder set to `cwd_discovery` stays on that branch: it runs
  from its output dir and is unconfined, as before.
- The docstring bullet is at `leaves.py:5738-5741`. The comment on the generic tail no longer
  names gemini (`leaves.py:5798`, `:5804-5805`).
- `_gemini_launch` (`leaves.py:5926`):
  - Same grants as before (bundle + output dir, #230 kept, out of scope). The codex test's
    gemini guard (`test_builder_sandbox_codex.py:227`) asserts the exact `extra`, and it stays
    green.
  - The argv is read over `_spawn_argv(…, extra_argv=extra, stream_json=_BUILDER_STREAM)`
    (`leaves.py:205`), which is exactly #1031's composition, and `profile` is passed to
    `_invoke`.
  - The env pin: `env["GEMINI_SANDBOX"]="true"` unless the inherited value is in the on-set.
  - `drop_env=("SANDBOX",)`.
  - The `.env` findings are joined into the one `unconfined` reason.
- `_gemini_unconfined` (`leaves.py:5956`): widening. A path inside this bundle or this Do's
  output dir is the driver's own grant and is skipped. Anything else that covers or lies
  inside the instance root, the bundle root or the output base is a hit. That is a superset
  of the brief's three ("covers `cfg.root` / another bundle / output base beyond own"): a
  grant of `<root>/process` also counts. This is deliberate and mirrors codex
  (`_codex_unconfined`, which also counts "lies inside").
- `_gemini_dotenv_files` / `_dotenv_sandbox_key` / `_gemini_dotenv_found`
  (`leaves.py:5982-6036`). The search set is the brief's, in both spellings of the cwd
  (`_plain`, abspath + realpath). Every file is read, not only the first gemini would load.
  - The reader follows a link, as gemini does. It opens with `O_NONBLOCK` (a FIFO never
    blocks) and reads at most 1 MiB.
  - A directory, or a path that is absent or has a non-directory parent, reads as `""`:
    gemini loads nothing from it (`readFileSync` throws and gemini swallows it, `:794-796`).
  - Anything unreadable, non-regular or too large counts as a hit (fail closed).
  - The key regex follows dotenv's line form (optional `export`, the key, `=` or `:`),
    after `\r\n?` is normalized to `\n` (dotenv does the same). It ignores case, because a
    Windows environment does. `GEMINI_SANDBOX_IMAGE=` and a `# SANDBOX` comment do not match.
- `_do_build_launch`:
  - `drop_env=launch.drop_env` is passed to `_invoke_leaf_resilient` (`leaves.py:6432`), which
    forwards `**kw` to `_invoke` (`:1123`) → `_leaf_env(env, drop_env)` (`:830`).
  - Before each retry, `prompt_for` (`leaves.py:6372`, `:6397-6405`) re-scans the `.env` set
    and folds new findings into the same `unconfined` string, so there is still exactly one
    line per Do (`_after_builder`, `leaves.py:6039`). Why: `_invoke_leaf_resilient` retries
    spawn a fresh gemini that re-reads `.env`, and attempt 1 could plant one in its lane. A
    launch-time scan alone would miss that. This is beyond the brief's literal cells, but it
    is the same `.env` guard on the same search set, and it has its own red cell.
- The Check path's "taken at their WORD" note (`leaves.py:7745`, `@0304352:5437-5438`) is
  unchanged, as the brief says. `_unconfined_why` (`leaves.py:4124`) is unchanged: gemini is
  in `_SANDBOX_FAMILIES` (`:3979`) because the harness now reads it.

**docs/04-do.md.**
- New section "How the gemini builder is confined (issue #1032)", after the codex one. It
  lists the residuals: the bundle grant, no `TMPDIR` / temp roots, lane clean without `-x`, and
  the source-check channels above.
- The #977 status paragraph and the output-directory paragraph link to it.

## Decision: the pin applies when the argv carries `-s`

The brief's env bullet reads "The effective env has `GEMINI_SANDBOX=true` …", under a heading
whose cells "all use an argv that carries `-s`". I pin only when the composed argv carries an on
signal. An unconditional pin would turn a deliberately sandbox-less gemini builder (no `-s`)
into a sandboxed one. On a Linux host without docker or podman, that builder would then die
with `FatalSandboxError` (`sandboxConfig.ts:113-118`) instead of running, with no
`ran unconfined` line. That is a behaviour change outside this slice.

Either way the claim stays fail-closed: gemini reads as confined only when the argv is on
**and** the pin plus `drop_env` hold **and** no `.env` names a key. Every brief cell uses `-s`,
so both readings pass them. `SANDBOX` is dropped whenever the gemini branch runs, whatever the
argv.

## Alternatives ruled out

- **New `FamilyProfile` fields** (v5's `sandbox_on_argv` / `sandbox_off_argv` /
  `sandbox_widen_flags`, `issue_977/iteration-v5/patch.diff:717-726`). These are generic
  spelling lists that operators could override. That costs a new validated key set, a
  `template/pdca.toml.jinja` and docs-09 change, and v5's own `_spelling_list` (~20 lines) plus
  `_overrides_normalized` / `argv_dirs` (~50 lines). It would also let an override weaken the
  reading. #1031 went the other way, with a fixed reader in families.py for one CLI, and I
  mirror that. Only the gemini knowledge from v5 is reused: `-s` is boolean, `--yolo` is not
  a sandbox switch, `--include-directories` is the widening flag.
- **Adding `-x` to the lane clean** (`worktree.py:489`, `_reset`). Out of scope by the brief:
  the lane is a warm cache (#296), and `-x` cannot reach an ancestor or `$HOME`.
- **Reading only the first `.env` gemini would load.** That depends on trust and on
  `--ignore-env`, which the driver cannot see (trust lives in `~/.gemini/trustedFolders.json`).
  Reading all of them is the brief's rule and fails closed.

## Test — `template/tests/test_builder_sandbox_gemini.py` (14 tests, subTests within)

The brief's fixture:
- `leaves._invoke_leaf_resilient` is monkeypatched and records `workdir`, `extra_argv`, `env`,
  `drop_env` and a call count.
- The effective env is `leaves._leaf_env(env, drop_env)`, computed inside the fake, so it is
  taken under the cell's `os.environ`.
- `driver.advance` runs from PLANNED in a lane, with `HOME` at `<tmp>/home`.
- The target's `.gitignore` ignores `.env` and `.gemini/`. A lane `.env` is planted in a lane
  that an earlier clean Do left, and the next Do's real lane reset keeps it. The test asserts
  that the file survived.
- Only `driver`, `leaves`, `state` and `config` are imported (all on `main`). No new symbol is
  touched.

Run through the documented offline runner (`docs/INTEGRATION.md:72`,
`cd template && PYTHONPATH=src python3 -m unittest …`, wrapped in `timeout 600`):
- Post-fix: `Ran 14 tests … OK`.
- Production reverted (`git checkout -- template/src`, test kept): `FAILED (failures=18)`,
  every one an `AssertionError`:
  - six argv cells: `0 != 1` lines;
  - the `[families.gemini]` override cell;
  - `'false' != 'true'` for `GEMINI_SANDBOX=false`;
  - `SANDBOX` present in the effective env;
  - four `.env` cells (lane, lane `.gemini/`, ancestor, `$HOME`) and the retry cell;
  - four widening cells (root, `root=`, another bundle, output base).
- Green both ways (guards): the clean `-s` spellings, `GEMINI_SANDBOX=docker` kept, the
  no-key `.env`, and the driver-only grants.

### Refuting my own test

- **(a) Genuine red?** Yes. With `template/src` reverted to the base and the test kept, 18
  assertion failures and no error or import failure. Restored with `git apply`, it is green.
- **(b) Production path?** Yes. `driver.advance` → `_do_build_command` → `_do_build_launch` →
  `_builder_launch` → `_gemini_launch` all run for real, as do the real `worktree.ensure`
  lane, the real `_after_builder` line and the real `prompt_for` retry hook. Only the process
  spawn (`_invoke_leaf_resilient`) is faked. The env assertion uses the production
  `_leaf_env`, which is exactly what `_invoke` hands the child (`leaves.py:830`).
- **(c) Fixture includes the fault?** Yes. Each cell plants the actual fault:
  - the inherited `GEMINI_SANDBOX=false` / `SANDBOX=1` in `os.environ`;
  - a real `.env` file holding `GEMINI_SANDBOX=false` at each location, the lane one surviving
    a real lane reset;
  - a `SANDBOX=1` `.env` written between two real prompt attempts;
  - the operator `--include-directories <cfg.root>`.

  One honest limit: no real gemini-cli process runs, so "gemini would actually have run
  unsandboxed" is taken from the source reading above, not executed. The harness cannot run
  gemini headlessly here (no gemini-cli is installed on this host, and its sandbox needs
  docker or podman), and the brief lists no such external dependency. Every gated cell fakes
  the builder by design.

## Other suites

`cd template && PYTHONPATH=src python3 -m unittest discover -s tests` (timeout 1500): `Ran 3757
tests … FAILED (failures=1, skipped=4)`. The one failure is
`test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
(family=claude, interactive): `['PATH'] != []`. It fails identically with this patch's
production hunks reverted, so it predates this patch and belongs to this host (PATH /
sandbox-bin). It is the publisher leaf, not the Do builder. Everything else passes, including
`test_builder_sandbox_codex`, `test_builder_sandbox_claude`, `test_families`, `test_do_confine`
and `test_build_error_log` (which has a gemini builder cell). The codex suite's gemini guard (`test_gemini_keeps_its_bundle_grant`) is
unaffected because the grants are byte-identical.

## Commit-readiness

- The target's pre-commit config (`.pre-commit-config.yaml`) has the secret guard and
  gitleaks. No file named `.env` is committed, because the test creates them in temp dirs at
  run time. No Python formatter or linter is configured.
- Every added line is ≤ 100 columns.
- Docs checks: `lint_docs: OK`, `render_site … link audit OK`, `docs_links: … 0 broken`,
  `adr_index: … 0 problems`.

## Housekeeping (files left outside the artifacts)

- Scratch inside the worktree, git-ignored, left for the harness to reclaim:
  `template/src/pdca_harness/__pycache__/{.prod-only.diff,.prod2.diff,site/}`. These are the
  production-hunk copies used for the revert check and the docs render output.
- Outside the roots: `/tmp/gemini_{settings,config,sandbox}_ts.txt` hold the fetched gemini-cli
  sources cited above. `/tmp/tmp8s3wosl2/` is left by one manual fixture probe whose cleanup
  did not run. Neither was deleted (no rm by policy).

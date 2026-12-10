# Build notes — #1032 (iteration 4): gemini builder argv confinement, env pin, `.env` guard

Built on the folded base `a795b9a` (`pdca-integrate: issue_1031`: `main` + #920 + #1052 + #1053 +
#1054 + #1031; the bundle's `stack-base-tip`), in the worktree at `$PDCA_WORKTREE`. Every
`path:line` here is on that base with this patch applied, unless it says `@0304352` (the
brief's citation pin), `@a795b9a` (the base alone), or names gemini-cli, dotenv or yargs-parser.
- gemini-cli is `google-gemini/gemini-cli` at `47337ee168e88a99efc7a3f88fefcb539156d9e6`. That is
  still its `main` today (2026-12-09, `gh api …/commits/main`), so v3's reading stands. I
  fetched it again through `gh api …/contents?ref=<rev>`.
- Its lockfile pins dotenv `17.1.0` (`package-lock.json:7461-7463`), yargs `17.7.2` (`:17933-17934`)
  and yargs-parser `21.1.1` (`:17951-17954`).

This iteration starts from v3's patch, re-applied unchanged to the clean base, and changes only
what the round-3 findings name.

## 0. What changed from iteration 3

| Item | v3 | v4 |
|---|---|---|
| C5: a `.env` key in another case (carry-forward) | read in any case on every host (`re.IGNORECASE`), so `sandbox=demo` printed the line on Linux | read in its own case where the environment keeps a name's case (POSIX); in any ASCII case where it does not (Windows, known by `PATHEXT` or `os.name`, as `_publisher_gits` knows it) |
| Advisory `[impl]`: the env pin and an off word (carry-forward) | pinned `GEMINI_SANDBOX=true` whenever the argv had an on word, even with `--no-sandbox` after it | pinned only when the argv reads as confined (on, and no off word): the reading the line reports |
| Advisory P3: `_leaf_env(env, drop) or {}` | — | kept (§1.3) |
| T3 (carry-forward) | red, host-bound | still red on the same pre-existing claude publisher test; re-shown on a clean base export (§1.4) |
| Test | 25 tests | 28 tests: a pin-off cell, a POSIX other-case guard, a Windows other-case cell, plus env assertions on the off-argv cells |

The argv reading, the `--include-directories` resolution, the `.env` search set and its blank
handling, and the retry re-scan are all v3's, unchanged. `families.py` is byte-identical to
v3's.

## 1. Carry-forward responses

### 1.1 C5: a `.env` key counts only in the case the environment reads it in

**The finding was confirmed.** v3's `_DOTENV_SANDBOX_KEY` was compiled with `re.IGNORECASE` on
every host. So `sandbox=demo` in `$HOME/.env` printed "ran unconfined" in a Linux Do. But
gemini-cli @ `47337ee`:
- parses the file with `dotenv.parse` (`packages/cli/src/config/settings.ts:764-765`). Its
  keys keep their case: `LINE`'s `([\w.-]+)` has no `i` flag (dotenv 17.1.0
  `lib/main.js:36`);
- sets each key as written, `process.env[key] = value`, only when it is absent
  (`settings.ts:789-790`);
- reads only `SANDBOX` and `GEMINI_SANDBOX` in its sandbox checks
  (`packages/cli/src/config/sandboxConfig.ts:47`, `:53`; `packages/cli/src/gemini.tsx:706`).

On Linux and macOS, node's `process.env` keeps a name's case, so `sandbox` is another variable
and the sandbox still starts. On Windows, `process.env` reads a name in any case, so `sandbox`
**is** `SANDBOX` there. The harness supports Windows: `scripts/install.ps1`, and the
`os.name == "nt"` branches (`leaves.py:244`, `act.py:33`).

**The fix** (`template/src/pdca_harness/leaves.py`):
- `_DOTENV_SANDBOX_KEY` (`:5935`) is case-exact. It is v3's pattern without `re.IGNORECASE`.
- `_DOTENV_SANDBOX_KEY_ANY_CASE` (`:5940`) reads the key in any **ASCII** case: `(?ai:…)` scoped
  to the key alone. Two details:
  - `export` keeps its case, as dotenv reads it, so `EXPORT SANDBOX=1` counts in neither mode.
  - Non-ASCII folds (`ſANDBOX`, `GEMİNI_…`, `gemıni_…`) never count. dotenv's keys are ASCII
    (JS `\w` without the `u` flag), so no key is spelled that way.
- `_env_names_any_case()` (`:6039`) decides which one applies: `os.name == "nt"`, or a
  `PATHEXT` in the environment.
  - That is how `_publisher_gits` (`leaves.py:10179`, its rule at `:10199-10200`) already tells
    a Windows host. Its docstring explains why `os.name` alone is not enough: "a Cygwin or
    MSYS2 Python calls itself POSIX and still runs Windows' `git.exe`". By the same token it
    runs a Windows-native node, whose `process.env` reads a name in any case.
  - It reads `os.environ`, which the builder inherits. The overlay never sets `PATHEXT`, so the
    effective env holds the same value. The retry re-scan calls the same `_gemini_dotenv_found`,
    so it reads it the same way.
- `_dotenv_sandbox_keys(text, any_case=False)` (`:6050`), `_dotenv_sandbox_key(p, any_case=False)`
  (`:6062`, decode at `:6089`) and `_gemini_dotenv_found` (`:6098`, decides once at `:6104`)
  carry the choice through.

**Evidence: a differential against dotenv 17.1.0's own parser**, in the worktree's ignored
scratch (`.cache/pdca-do-1032/`).
- **The oracle.** `dotenv_case_diff.js` takes `LINE` and `parse` verbatim out of the fetched
  `lib/main.js` at run time (sliced from `const LINE = ` up to `function _parseVault`, then
  evaluated). It reads a byte case with `Buffer#toString('utf-8')`, as gemini-cli's
  `readFileSync(p, 'utf-8')` does. It reports the keys `process.env` gets:
  - POSIX: `SANDBOX` / `GEMINI_SANDBOX` as written;
  - Windows: any key whose upper case is one of those.
- **The driver side.** `dotenv_case_diff.py` runs the production `_dotenv_sandbox_keys` in both
  modes. Every 50th case also goes through the whole reader, `_dotenv_sandbox_key`, over a real
  file of the case's bytes (12,000 file checks per seed), and must agree.
- **The corpus.** Keys in and out of case, `export` in three cases, every JS and Python-only
  blank, the JS line ends, quotes, escapes and comments. One case in five is raw bytes with
  invalid UTF-8 spliced in.

| Seed | Cases | dotenv sets a key (POSIX / Windows) | Missed (POSIX / Windows) | Extra (POSIX / Windows) | POSIX extra by case only |
|---|---|---|---|---|---|
| 1032 | 300,000 | 36,606 / 83,999 | **0 / 0** | 16,800 / 35,715 | **0** |
| 977 | 300,000 | 36,730 / 84,240 | **0 / 0** | 16,641 / 35,893 | **0** |

- The "extra" column is v3's documented superset: the scanner flags lines dotenv does not read
  as a key. A sample of 100,000 cases (seed 5) splits the POSIX extras into four kinds:
  - 5,001 inside a quoted value;
  - 746 behind a Python-only blank (`\x1c`–`\x1f`, `\x85`, U+180E, U+200B);
  - 197 `SANDBOX:x` with no blank after the colon;
  - 8 a line that starts after a U+2028 inside another key's unquoted value. dotenv's value
    class `[^#\r\n]` runs over U+2028.

  Docs 04 now says "inside another key's value" rather than "inside a quoted value", so it
  covers the fourth kind (`docs/04-do.md:1177-1178`).
- **v3's reading on the seed-1032 corpus, POSIX oracle** (`v3_case_measure.py`): 86,086
  extras. 36,344 of them have no upper-case key anywhere in the text. The shipped reading has
  16,800, none of them caused by case.

**Regression cells** (`template/tests/test_builder_sandbox_gemini.py`):
- `DOTENV_OTHER_CASE` (`:95-96`) has six spellings: `sandbox=demo`, `gemini_sandbox=false`,
  `Sandbox=1`, `GEMINI_sandbox=1`, `export sandbox=1` and `\ufeffsandbox=1`. Each one was checked
  in node with dotenv 17.1.0: no key on POSIX, the key on Windows.
- `test_a_dotenv_key_in_another_case_prints_no_line_where_case_counts` (`:458`) is a guard,
  skipped on `os.name == "nt"`. It runs the reviewer's exact case first (`sandbox=demo` in
  `$HOME/.env`), then each spelling in the lane `.env`, each a full `driver.advance`. It is green
  on the base, green with this patch, and **red on v3's production code** (§5).
- `test_a_dotenv_key_in_another_case_prints_the_line_where_case_does_not` (`:474`) runs the same
  files with a Windows `PATHEXT` (`WINDOWS_PATHEXT`, `:98`) in `os.environ`. The line must name
  the file. This is how `_publisher_gits`' tests drive its Windows lookups on a POSIX host. It
  is red on the base and green with this patch.
- `_do` (`:244`) now also takes a host's `PATHEXT` out, so a Cygwin host cannot flip the POSIX
  cells.

**Rejected: an exact port of dotenv's `parse`**, which would also drop the structural extras
above. v2 rejected it (its notes §1.1), and the round-3 reviewer accepted the documented
overmatch ("deliberately overmatches quoted content as documented … for the POSIX case it
should at least distinguish actual key names"). The cost: a port needs JS-equivalent `\s`, `\w`,
`^`, `$` and `.`, plus dotenv's value consumption, about 40 lines. Every divergence in it would
be a missed key, which fails open. The superset can only err toward a spurious line.

**Rejected: `os.name == "nt"` alone.** It is one condition shorter. But on a Cygwin or MSYS2
Python running Windows' node, it would read `sandbox=1` as another variable while the
Windows-native gemini-cli sets `SANDBOX` from it: a fail-open. `_publisher_gits` made the same
call for the same reason.

### 1.2 Advisory `[impl]`: the pin follows the argv's reading

**Confirmed.** v3 pinned on `on` alone (`if on and not …`, ignoring `_off`). So
`["gemini", "-s", "--no-sandbox"]` launched with `GEMINI_SANDBOX=true`, and at 47337ee the
env wins over the argv (`sandboxConfig.ts:51-57`, "environment variable takes precedence over
argument"). Two harms, as the advisory said:
- The line ("carries `--no-sandbox`, which switches the sandbox off") misreported a sandboxed
  run.
- An operator's `--no-sandbox`, possibly there because the host has no container runtime, was
  overridden behind their back.

**The fix** (`leaves.py:5971-5974`): `on, off = …`, and the pin requires `on and not off`. That
is exactly the case in which `families.gemini_argv_unconfined` returns `""` (`families.py:489`).
So the env is held on exactly when the Do prints no argv line. An argv that does not read as
confined keeps the `GEMINI_SANDBOX` it inherits. `SANDBOX` is still always dropped: the brief
says "The effective env never has `SANDBOX`", and a Do builder is never inside a sandbox.

**What yargs-parser 21.1.1 does** (gemini-cli's lockfile version):
- I fetched it with `npm pack` into its own directory. Its sha512 matches the lockfile's
  `integrity` (`sha512-tVpsJW7D…LBw==`).
- `yargs_sandbox.js` runs it with gemini-cli's option table: every `.option()` in
  `packages/cli/src/config/config.ts` (types, aliases, `nargs`; `sandbox` is a boolean,
  `:337-341`), plus yargs' `help` and `version`.

| argv after `gemini` | the driver reads | yargs-parser `sandbox` |
|---|---|---|
| `-s --no-sandbox`, `-s --no-s`, `-s -s5`, `-s false`, `-s --sandbox=false`, `-s --sandbox=a\nb` | off: line, no pin | `false` |
| `-s`, `--sandbox`, `--sandbox=true`, `-ys`, `--s`, `-s --yolo` | confined: pin, no line | `true` |
| `--no-sandbox -s` | off: line, no pin | `true` (a boolean's last word wins) |
| `-sy=false`, `-s.x` | off: line, no pin | `true`, and `{x: true}` (truthy) |
| `-s -r -- --no-sandbox` | confined: pin, no line | `false`: `-r` (a string option) takes `--` as its value, so `--no-sandbox` is still an option |

- The first two rows agree.
- The next two are spurious lines, fail-closed. Docs 04 now says the parser takes the last
  word, and that the driver reads any off word as off, wherever it stands
  (`docs/04-do.md:1138-1140`).
- The last row is the one place where the driver reads confined while yargs reads off. The pin
  covers it at this revision: under `GEMINI_SANDBOX=true`, `getSandboxCommand` takes the env
  value over the argv's `false` (`sandboxConfig.ts:51-58`, called at `:151`), so the sandbox
  starts. It needs an operator argv that hands `-r` or `-w` a bare `--`. Record only.

**Rejected: reading the last word, as yargs does**, so `--no-sandbox -s` would read as confined
and pin. It is more precise. But it changes the reading three rounds of review accepted, and
every yargs detail it modelled wrong would be a missed line, which fails open. The reading
kept only errs toward a spurious line, and the advisory's suggested fix ("pin only when
`on and not off`") is what shipped.

**Cells:**
- `test_an_argv_without_the_sandbox_or_switching_it_off_prints_the_line` (`test:305-316`) now
  also asserts that the effective env holds no `GEMINI_SANDBOX` for each of its nine argvs. That
  is the advisory's "asserts only the line, not the env".
- New: `test_an_argv_switching_the_sandbox_off_keeps_what_it_inherits` (`test:351-367`). It covers
  `-s --no-sandbox`, `-s --no-s`, `-s -s5`, `-s --sandbox=false`, and `[families.gemini]
  effort_argv = ["--no-sandbox"]` over `-s`, each with an inherited `GEMINI_SANDBOX=false` and
  `SANDBOX=1`:
  - the effective env keeps `false`;
  - it has no `SANDBOX`;
  - the line is printed.
- On v3's production code, these fail with `'true' != 'false'` and `GEMINI_SANDBOX` present (§5).

### 1.3 Advisory P3: `_leaf_env(env, drop) or {}` — kept

`_leaf_env` is declared `-> dict[str, str] | None` (`leaves.py:633-640`). With `drop` non-empty
the `or {}` is dead, but dropping it would hand `_gemini_home` (`:5983`, typed `dict[str, str]`)
an Optional by declaration. It changes no behaviour either way. The advisory marked it "no action
required".

### 1.4 T3: red again, for the same pre-existing, host-bound test

The final run is `engine/scripts/run-suite.sh` under `timeout 3000`, on the final tree. It
started after the last change to any file in the patch, and `patch.diff` still equals the
worktree's diff after it. It printed
`PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)`. Each suite has exactly one
failing test, the same one, and 0 errors:
- **Driver suite:** `Ran 3771 tests … FAILED (failures=1, skipped=4)`. That is v3's 3768 plus this
  iteration's 3. The failure is
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  `(family='claude', interactive=True)`: `['PATH'] != []`
  (`template/tests/test_leaf_workspace_admission.py:1462`).
- **Root suite:** `Ran 52 tests … FAILED (failures=1)`. The failure is
  `test_render_and_run.RenderAndRun.test_render_then_slice`. Its stderr is the rendered
  project's suite, `Ran 3771 tests … FAILED (failures=1, skipped=28)`, with that same publisher
  failure.
- Two earlier full runs were identical. The first was before two comment-only edits to
  `leaves.py`; the second was before a docstring-only edit to the test module.
- No gemini test fails. Neither log names one.

Why it is not this patch:
- **It predates this patch.** I ran it on a clean export of the base `a795b9a`: `git archive`
  into the scratch dir, then `PYTHONPATH=src timeout 600 python3 -m unittest
  tests.test_leaf_workspace_admission.PublisherLeafEnvironment`. Result: `Ran 17 tests …
  FAILED (failures=1)`, with `AssertionError: Lists differ: ['PATH'] != []`, family `claude`.
- **It is host-bound.** This host has the installer's
  `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` (root-owned, 0755). For a claude leaf,
  `_with_sandbox_bin` (`leaves.py:725-739`) puts that directory on the leaf's `PATH`
  (`sandbox_path`, `:706-722`). That is the `PATH` the test sees differ.
- **The patch does not touch it.** gemini is not a `settings_scope_argv` family: its profile,
  `families.py:145-149` (the brief's `:123-127` @ `0304352`), sets no such field, and this patch
  adds none. The patch touches neither the publisher nor `_with_sandbox_bin`.

NEEDS-HUMAN: T3 stays red on this host because of the pre-existing claude publisher `PATH` test
(evidence above). Whether to require a clean rerun before accepting is your call. Such a rerun
would be on a host without the installer's `sandbox-bin/bwrap` copy, or in a checkout with a
release tag, so that the update-compat legs run against one. (The render test logs "No git tags
found in template; using HEAD as ref".) I did not change that test: it is outside this slice.

### 1.5 The deferred findings (not build work; facts for the human)

- **T5, named backend.** At 47337ee, under `-s`, `config.ts:680-682` sets
  `process.env['GEMINI_SANDBOX'] = 'true'` inside `loadCliConfig` (`gemini.tsx:618`). That is
  after argv parsing (`:524`) and before `loadSandboxConfig` (`:710`). So an inherited `docker`,
  which the driver keeps (the brief's guard cell), becomes `true`, and gemini-cli then picks its
  own backend: sandbox-exec on macOS, else docker, else podman (`sandboxConfig.ts:101-110`).
  The driver keeps the value as the brief says (`leaves.py:5973`).
- **T5, provider settings and alternate home.** Docs 04's "What it does not cover"
  (`docs/04-do.md:1189-1207`) lists them.
- **T5, upstream prior art.** Yours to confirm by path. This build did not search upstream PRs.
- **Plan-time items 2–7** are about the brief's wording. This build follows the brief as it
  stands. Provenance (item 7) is yours to confirm.

## 2. Source check (gemini-cli @ 47337ee) — evidence, not a branch point

Re-checked this iteration: cli `settings.ts`, `sandboxConfig.ts`, `config.ts`, `gemini.tsx`,
`package.json`, and the root `package-lock.json`.

**Startup order** (`packages/cli/src/gemini.tsx`):
1. `:496` `loadSettings()` calls `loadEnvironment`, so the `.env` loads **first**.
2. `:524` `parseArguments(…)`. yargs is `.strict()` (`config.ts:518`).
3. `:618` `loadCliConfig(…)`. In it, `config.ts:680-682`:
   `if (argv.sandbox) process.env['GEMINI_SANDBOX'] = 'true'`.
4. `:706` `if (!process.env['SANDBOX'] && !argv.isCommand)` → `:710` `loadSandboxConfig` →
   `getSandboxCommand` (`sandboxConfig.ts:151`).

**Precedence of argv, process env and `.env`:**
- **`SANDBOX`.** Any non-empty value, from the environment or a `.env`, means no sandbox:
  `gemini.tsx:706` skips the relaunch, and `sandboxConfig.ts:46-49` returns `''`.
- **`GEMINI_SANDBOX`.** When non-empty after lower-casing and trimming, it **replaces** the argv
  and settings value (`sandboxConfig.ts:51-57`).
- **Argv** beats settings (`sandboxConfig.ts:130`, `argv.sandbox ?? settings.tools?.sandbox`).
  Among argv words, a boolean's last one wins (§1.2).
- **`.env` keys** are set only when absent from the environment, as written
  (`settings.ts:788-791`). Their case therefore matters on POSIX and not on Windows (§1.1).
  - An untrusted workspace loads only `AUTH_ENV_VAR_WHITELIST` (`:93-99`, `:774-781`).
  - A project `.env` skips `DEFAULT_EXCLUDED_ENV_VARS` (`:86-91`, `:783-786`). Neither sandbox
    key is excluded.
- **Net effect at this revision.** Under `-s`, `GEMINI_SANDBOX` ends up `true` whatever the
  environment or a `.env` said. Only `SANDBOX` can still switch the sandbox off.
  - The driver does not rely on that: the brief's behaviour fails closed under either precedence.
  - The `.env` line is the guarantee for `SANDBOX`, which `drop_env` cannot reach in a file.

**Values of `GEMINI_SANDBOX`** (`sandboxConfig.ts`):
- `1` and `true` turn the sandbox on (`:58`).
- `0`, `false` and empty turn it off (`:59-63`).
- Any other value must be in `VALID_SANDBOX_COMMANDS` (`:26-33`): docker, podman,
  sandbox-exec, runsc, lxc, windows-native. Anything else throws (`:65-72`).

**`.env` search order** (`settings.ts:618-655`, `findEnvFile(cwd, isTrusted, ignoreLocalEnv)`):
1. From `path.resolve(cwd)` up to `/`, in each directory:
   - `<dir>/.gemini/.env`, if the workspace is trusted;
   - then `<dir>/.env`, unless `ignoreLocalEnv` is set (except in `homedir()`).
2. After `/`: `homedir()/.gemini/.env` (trusted only), then `homedir()/.env`.
3. The first that exists loads (`:764-765`). A read or parse error is ignored (`:794-796`).

The driver reads every file in the brief's fixed set, because trust and `--ignore-env` decide
which one loads, and the driver cannot see either.

## 3. Channels outside the brief's coverage — record only, no guard code (per the brief)

All are carried from v3 and listed in docs 04's "What it does not cover"
(`docs/04-do.md:1189-1207`).
- NEEDS-HUMAN: a `.env` that gemini-cli loads in a trusted workspace can set `GEMINI_CLI_HOME`
  (it is not on the untrusted whitelist, `settings.ts:93-99`). That moves the two `homedir()`
  `.env` locations (`settings.ts:642`, `:647`) and where a `~` or `%USERPROFILE%` directory
  resolves.
- NEEDS-HUMAN: settings `context.includeDirectories` go through the same `resolvePath`
  (`config.ts:718-719`), but live in settings files the driver does not read.
- NEEDS-HUMAN: `GEMINI_CLI_HOME` in the environment moves the `.env` home. The driver reads
  `$HOME`'s, as the brief fixes the set.
- NEEDS-HUMAN: `GEMINI_CLI_IDE_WORKSPACE_PATH` (`config.ts:725-741`) adds workspace directories,
  from the environment or a `.env`.
- NEEDS-HUMAN: `-w` / `--worktree` (`gemini.tsx:499-508`) moves gemini-cli into a worktree of its
  own before it loads its config.
- NEEDS-HUMAN: `SANDBOX_MOUNTS`, `SANDBOX_FLAGS`, `SEATBELT_PROFILE` and `GEMINI_SANDBOX_IMAGE`,
  from the environment or a `.env`, widen a running sandbox rather than switch it off.
- NEEDS-HUMAN: the settings files (user; workspace `.gemini/settings.json`, which survives the lane
  clean like an ignored `.env`; system; `GEMINI_CLI_SYSTEM_SETTINGS_PATH`) carry
  `tools.sandboxAllowedPaths` (`config.ts:940-944`) and `context.includeDirectories`.

Nothing new was found this iteration. The case rule of §1.1 is no new channel: it narrows how an
existing one (a `.env` sandbox key) is read on POSIX.

## 4. What the patch does, by file

**`template/src/pdca_harness/families.py`** (+164, unchanged from v3). This is the gemini argv
reading beside #1031's codex reader:
- `gemini_sandbox_env_on` (`:449`);
- `gemini_sandbox_signals` (`:456`);
- `gemini_argv_unconfined` (`:489`);
- `gemini_shown` (`:504`);
- `gemini_dirs` (`:510`);
- `_js_resolve` (`:533`) and `_js_decode_uri_component` (`:546`);
- `gemini_include_dir` (`:557`);
- the data they use (`:429-446`).

There is no new `FamilyProfile` field, so no `[families.*]` key, no `resolve` validation, and no
`pdca.toml.jinja` or docs-09 change. #1031's `_STRING_LISTS` is untouched.

**`template/src/pdca_harness/leaves.py`** (+229/−9):
- `_Launch` gains `drop_env` and `dotenv_from` (`:4912-4914`).
- `_builder_launch` routes gemini to `_gemini_launch` (`:5796-5797`).
- `_gemini_launch` (`:5944`):
  - the bundle and output-dir grants are unchanged;
  - the argv is read over `_spawn_argv(…)`, the composition `_invoke` spawns;
  - the pin requires `on and not off` (`:5971-5974`; new in v4);
  - `SANDBOX` is always in `drop_env`;
  - the home comes from the effective env.
- `_gemini_home` (`:5983`) and `_gemini_unconfined` (`:5996`) are v3's.
- The `.env` guard:
  - `_gemini_dotenv_files` (`:6030`);
  - `_env_names_any_case` (`:6039`, new);
  - `_dotenv_sandbox_keys` (`:6050`, case mode new);
  - `_dotenv_sandbox_key` (`:6062`);
  - `_gemini_dotenv_found` (`:6098`);
  - the patterns (`:5915-5941`; the case split is new).
- `_do_build_launch`: the retry re-scan is in `prompt_for` (`:6445`, `:6473-6478`), and
  `drop_env=launch.drop_env` (`:6505`) reaches `_invoke` → `_leaf_env(env, drop_env)` (`:830`).
- Unchanged: `_unconfined_why` (`:4124`; gemini is in `_SANDBOX_FAMILIES`, `:3979`),
  `_after_builder` (`:6112`), and the Check path's "Taken at their WORD" note (`:7818`,
  `@0304352:5437-5438`).

**`docs/04-do.md`** (+89/−4). The section "How the gemini builder is confined (issue #1032)"
(`:1127-1207`). New in v4:
- the parser's last-word rule and the driver's any-off reading (`:1138-1140`);
- the pin following the reading, and the operator's `--no-sandbox` standing (`:1159-1166`);
- the key-case rule and "inside another key's value" (`:1177-1184`).

It is linked from the output-directory paragraph (`:792`) and from the #977 status paragraph
(`:908-912`).

## 5. Test — `template/tests/test_builder_sandbox_gemini.py` (28 tests, with subTests)

**The brief's fixture**, as in v3:
- `leaves._invoke_leaf_resilient` is monkeypatched to record `workdir`, `extra_argv`, `env`,
  `drop_env` and the call count;
- the effective env is `leaves._leaf_env(env, drop_env)` under the cell's `os.environ`;
- `driver.advance` runs from PLANNED in a lane, with `HOME` at `<tmp>/home`;
- only `driver`, `families`, `leaves`, `state` and `config` are imported, all on `main`, and new
  symbols are reached through `getattr`. The three new cells use no new symbol.

**C4** ran through the project's gate (`engine/scripts/run-verify.sh`, `timeout 1500`), four
times. The last run was on the final `patch.diff`, and afterwards the worktree still equals the
patch. All four gave the same result:
- **Green leg:** `Ran 28 tests … OK`.
- **Red leg** (production hunks reverted, test kept): `Ran 28 tests … FAILED (failures=57)`.
  All 57 are AssertionErrors. There are 0 errors, no `_FailedTest`, and nothing skipped.
- **Verdict:** `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **New reds this iteration:** the five sub-cells of the pin-off cell (no `SANDBOX` drop on the
  base), and the Windows other-case cell (no `.env` reading on the base).
- **Green on both legs (guards):**
  - the clean `-s` argvs;
  - inherited `docker` and the `\ufeffDOCKER` sub-cell;
  - a `.env` naming neither key;
  - **the new POSIX other-case cell**;
  - the driver-only grants;
  - grants that resolve elsewhere.

**Against v3's production code**, which is the rejected approach. I used a scratch export of the
base `template/` with v3's patch applied and this test, run as the runner runs it
(`PYTHONPATH=src python3 -m unittest tests.test_builder_sandbox_gemini`, `timeout 900`):
`Ran 28 tests … FAILED (failures=8)`. Exactly the cells for the two findings fail:
- the `-s --no-sandbox` and `-s --no-s` sub-cells of the off-argv cell (`GEMINI_SANDBOX`
  present: the pin);
- the POSIX other-case cell (one line, for the reviewer's `$HOME/.env` `sandbox=demo`);
- the five pin-off sub-cells (`'true' != 'false'`).

Everything else passes on v3.

**One test fix found on the way.** My first version asserted `assertNotIn("SANDBOX",
rec["effective"])`. When that fails, unittest prints the whole effective env, which is the host's
environment, tokens included. v3's own cell avoided this with `assertFalse(… in …, msg)`
(`test:342`). The final cells assert only the one value:
- `assertIsNone(….get("GEMINI_SANDBOX"))` (`test:316`);
- `assertFalse("SANDBOX" in …, msg)` (`test:366`).

The final C4 log and v3 log have 0 dumps. §8 covers the two scratch logs the first run wrote.

### Refuting my own test

- **(a) Genuine red? Yes.**
  - With the production hunks reverted and the test kept: 57 assertion failures, no import or
    load error.
  - Each new red cell fails on its own assertion: the pin-off sub-cells on
    `"the effective env holds SANDBOX"`, and the Windows cell on the missing line.
  - Against v3's production code, the 8 cells aimed at the two findings fail and the rest pass.
    So the new cells bind the round-3 defects, not just the base's absence of everything.
- **(b) Production path? Yes.**
  - `driver.advance` → `_do_build_command` → `_do_build_launch` → `_builder_launch` →
    `_gemini_launch`, which runs `families.gemini_sandbox_signals` for the pin and
    `_gemini_dotenv_found` → `_env_names_any_case` / `_dotenv_sandbox_key` /
    `_dotenv_sandbox_keys` for the `.env`.
  - On the way it goes through the real lane (`worktree.ensure`), the real `_after_builder` line
    and the real `prompt_for` retry hook.
  - Only the process spawn is faked, and `GeminiSpawnedEnv` does not fake even that.
  - The Windows reading is the production branch, chosen by the production predicate
    (`PATHEXT`), not a copy.
- **(c) Fixture includes the fault? Yes.**
  - The POSIX cell plants the reviewer's exact `$HOME/.env` (`sandbox=demo`) and five more real
    files in the real lane.
  - The pin-off cells inherit the real `GEMINI_SANDBOX=false` / `SANDBOX=1` and run the real
    off argvs, one through a real `[families.gemini]` override.
  - The Windows cell sets a real Windows `PATHEXT` in the environment the driver reads.
- **Honest limits.**
  - No real gemini-cli ran: it is not installed here, and its sandbox needs docker or podman.
    The brief fakes the builder in every gated cell by design, so this is no undeclared
    dependency.
  - `os.name == "nt"` has no native Windows run behind it (as for `_publisher_gits`). The
    Windows reading is driven on Linux through `PATHEXT`.
  - One host the `PATHEXT` signal misses: a Linux Python under WSL that somehow runs a
    Windows-side node gemini-cli. WSL does not share `PATHEXT` by default, so a lower-case
    `sandbox=1` there would read as another variable. A bare `gemini` in WSL does not run npm's
    `gemini.cmd` shim, so I judge this far-fetched. It is recorded here, not guarded.
  - A host that sets `PATHEXT` on Linux gets the Windows reading, which can only add lines.
  - The node oracles run dotenv's and yargs-parser's own code, not the gemini-cli binary.

  **Live check, if you want one** (v3's steps, plus the two new behaviours):
  1. Install gemini-cli and docker or podman (or use macOS for seatbelt).
  2. Configure a gemini command-mode Do builder with `-s` and run a Do. Expect no line.
  3. Put `sandbox=demo` in `$HOME/.env` on Linux and run again. Expect no line, and the sandbox
     to start.
  4. Change the builder argv to `["gemini", "-s", "--no-sandbox"]` and run with
     `GEMINI_SANDBOX` unset. Expect the line, and no container started: the driver no longer
     switches it back on.

## 6. Other gates and commit-readiness

- **T3:** §1.4.
- **C5-prod-path** (`engine/scripts/run-prod-path.py`): `1 added driver-suite test(s) import the
  production package 'pdca_harness'`.
- **T2** (`engine/scripts/run-docs-check.sh`, on the final docs): `lint_docs: OK`;
  `render_site: wrote 76 page(s)`; `link audit OK`.
- **Docs CI** (`.github/workflows/docs-check.yml`, each checker from the base commit, as the
  workflow runs it):
  - `docs_links: 669 relative links in 82 Markdown files, 0 broken`;
  - `adr_index: 16 ADRs, 0 problems`;
  - the checkers' own 6 tests OK.
- **Pre-commit** (`.pre-commit-config.yaml`):
  - The gitleaks is the build pre-commit made for the hook's pinned rev `83d9cd68` (v8.30.1).
    It ran with the hook's policy (`GITLEAKS_CONFIG` = the git dir's
    `secret-guard-gitleaks.toml`) and flags (`stdin --no-banner --redact
    --ignore-gitleaks-allow`) on each of the four files and on `patch.diff`: rc 0 and
    `no leaks found` for each.
  - There is no `.gitleaksignore`.
  - `forbid-machine-local-files` matches no path in the patch. The test makes its `.env` files
    in temp dirs at run time.
  - No Python formatter or linter is configured, in the hooks or in CI.
  - Every added line is at most 100 columns, and there are no tabs.
  - No invisible character is written raw: each is a `\u` / `\x` escape, checked by scanning
    the four files for raw control and space characters (0 found).
- **Template:** no `pdca.toml` key, workflow pin or rendered doc changes (`docs/04-do.md` is not
  under `template/`), so `template/` needs no companion change.
- **`patch.diff`** has 4 files:

  | File | Lines |
  |---|---|
  | `docs/04-do.md` | +89/−4 |
  | `families.py` | +164 |
  | `leaves.py` | +229/−9 |
  | test | +609 |

  The delta over v3 is: `leaves.py` +52/−26 (mostly docstrings), test +70/−7, docs +9 lines
  net, and `families.py` 0. The patch equals the worktree's `git diff` (the test is
  intent-to-add), and the bundle's test is byte-identical to the worktree's.

## 7. Decisions

- **The pin follows the line.** `GEMINI_SANDBOX=true` exactly when the argv reads as confined.
  An off word anywhere means no pin and the line. This is §1.2.
- **`SANDBOX` is always dropped for gemini**, as in v3, and as the brief says.
- **Key case follows the builder's environment.** Exact on POSIX; ASCII-any-case on Windows,
  known by `PATHEXT` or `os.name`, the signals `_publisher_gits` uses. This is §1.1.
- **The `.env` scanner stays a linear-time superset of dotenv** in structure. Now it is exact in
  key case on POSIX.
- **Every `.env` in the set is read, not only the first**, because trust and `--ignore-env`
  decide which one loads.
- **No new `FamilyProfile` fields** and no `-x` on the lane clean, as in v3 and the brief.

## 8. Housekeeping

- **Scratch inside the worktree**, under the git-ignored `/.cache/pdca-do-1032/`:
  - `dl/` holds the fetched sources, kept apart from my scripts: gemini-cli files, its
    `package-lock.json`, dotenv `lib/main.js`, and yargs-parser 21.1.1 (`dl/yp/`, the tarball
    and its extraction).
  - My scripts: `dotenv_case_diff.{js,py}`, `v3_case_measure.py`, `extras_sample.py`,
    `yargs_sandbox.js`, and `argv_cases.jsonl` / `argv_yargs.jsonl`. `files-*/` holds the
    differential's real-file cases.
  - `v3-tree/` is the base with v3's production and this test. `base-tree/` is the clean base
    export for the T3 check.
  - The logs: `c4.log`, `c4-2.log`, `c4-final.log`, `v3-run.log`, `v3-run-2.log`, `t2.log`,
    `t3.log`, `t3-final.log`, `base-publisher.log` and `gitleaks.err`.
  - `base.idx` is the scratch index for the forward-apply check: `git apply --cached --check`
    of `patch.diff` against a `read-tree` of `a795b9a`, which applies. `patch.diff` also
    reverse-applies to the worktree.
- **Redacted, not deleted.** My first C4 run and my first v3 run each failed the
  `assertNotIn` cells, which printed the host environment into `c4.log` and `v3-run.log`. One
  variable name in it looked like a token. I overwrote each dump in place with
  `<environment redacted>` (7 dumps; 0 token names remain) and fixed the test (§5). Nothing
  outside the worktree's scratch got the dump: the bundle's gate logs come from Check's own run
  of the fixed test.
- **Outside the roots, not mine:**
  - The project's gates made their usual `mktemp` dirs and removed them. So did the test's own
    `tempfile.mkdtemp` cleanup.
  - `npm pack` used npm's own cache (`~/.npm`).
  - One redirect went to `/tmp/../dev/null`, which is `/dev/null`: no file was made.
- Nothing was deleted (no `rm`).
- **Not done:** no push, no PR, nothing marked ready.

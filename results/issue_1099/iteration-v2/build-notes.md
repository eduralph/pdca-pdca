# Build notes — #1099 `builder-sandbox-gemini-include-directories-widening` (Do, iteration 2)

## Base, line numbers, STOP

- **Base:** the wave fold `pdca-integration/main-r6ac7959480bf` @ `fac9aa3`
  (`stack-base-tip` = `fac9aa34c95c9b164a40aa5fe4bab28ce774568c`). That is `main` @ `f475324`
  plus #1031 (`f2a472e`) plus #1098 (`faafa50`), as the brief requires (brief :42, "Do must
  not substitute `main`"). `$PDCA_WORKTREE` is detached at that commit, and `patch.diff` is
  against it.
- **Line numbers:** `+N` is a line with the patch applied; "base :N" is the line on `fac9aa3`.
  Test lines are in `template/tests/test_builder_sandbox_gemini_include_dirs.py` (494 lines).
  The bundle copy of the test is byte-identical.
- **STOP:** nothing was pushed, and no PR was opened, marked ready or merged.

## What the change does

After #1098, a gemini builder with `-s` in its argv and a clean environment read as
confined, whatever its argv granted with `--include-directories`: `_gemini_launch` returned
an empty reason (base `leaves.py:5931`).

The patch reads every `--include-directories` element of the one composed argv that #1098
reads (`spawned`, `leaves.py:+5931`):

- It reads each element as gemini-cli v0.73.0 reads it.
- It leaves out the driver's own two grants (`extra`, `+5930`).
- It resolves each element to the real path gemini-cli's workspace takes.
- When an element is neither `d` nor `staging` and does not lie inside either, the reason
  goes into #1098's existing `ran unconfined` line (`+5935-5937`).

The sandbox environment hold is unchanged (`drop_env=_gemini_sandbox_env(env)`, `+5937`). The
line says the sandbox is widened, not that it is off.

## Changes (path:line)

**`template/src/pdca_harness/families.py`** (+84)

- `+26-27`: `import ntpath`, `import posixpath`, for normalising paths by each platform's rules.
- `+628-639`: a section comment that cites the gemini-cli and yargs sources.
- `+641`: `_GEMINI_USERPROFILE = "%userprofile%"`.
- `+644-661` `_gemini_include_values(argv)`:
  - Returns every value the argv gives the option, by every spelling.
  - Reuses #1098's `_gemini_parse`, `_GEMINI_OPTIONS` and `_GEMINI_NAMES` (`families.py:+441-566`).
  - Takes one pair of quotes off a value given after `=`, and only there.
- `+664-682` `gemini_include_dirs(argv, own)`:
  - Applies `coerceCommaSeparated` over all values.
  - Removes the values `own` gives, each once (`+675-677`).
  - Makes the lone-`[""]` decision over every value first (`+674`).
- `+685-691` `gemini_cwd_moved(argv)`: returns the `--worktree` / `-w` word, as given.
- `+694-707` `gemini_resolve_path(value, home, *, windows)`: a port of `resolvePath`.

**`template/src/pdca_harness/leaves.py`** (+92/-4)

- `+5738-5739` (base :5738): the gemini bullet of the `_builder_launch` docstring names #1099.
- `+5925-5928` (base :5924): the `_gemini_launch` docstring.
- `+5935-5937` (base :5931): once #1098's `gemini_argv_unconfined` returns `""`, the reason
  is `_gemini_widened`'s. The sandbox hold is unchanged.
- `+5940-5945` `_windows_like(effective)`: #1098's Windows-like test, moved into its own
  function so both readers share it.
- `+5948-6019` `_gemini_widened(d, spawned, own, staging, edit_root, env)`.
- `+6048` (base :5960): `_gemini_sandbox_env` calls `_windows_like`. The expression is the
  same, `os.name == "nt" or bool(effective.get("PATHEXT"))`, so behaviour does not change.

**`docs/04-do.md`** (+50/-3; only inside `### Where the gemini builder runs (issue #1098)`, `+1127`)

- `+1206-1235`: a new paragraph, **What its argv grants (issue #1099)**. It covers:
  - the spellings;
  - the split, trim and drop of elements;
  - the home directory and relative resolution;
  - the containment rule;
  - what prints;
  - what the driver cannot place.
- `+1252-1272` (base :1223-1225): the **What it does not cover** bullets now cover:
  - the Windows reading has no run behind it (`+1254-1256`);
  - the bundle grant stays, and the temp roots are not taken out of the sandbox (`+1257-1258`);
  - directories granted other than by the argv: settings `context.includeDirectories` in
    `.gemini/settings.json`, and `GEMINI_CLI_IDE_WORKSPACE_PATH` (`+1259-1265`);
  - a `.env` that sets `GEMINI_CLI_HOME` (`+1266-1268`);
  - gemini-cli splitting the driver's own grants at `,` and URI-decoding their `%` (`+1269-1272`).

  The base's "what an operator's `--include-directories` widens is not read (#1099)" (base
  :1224-1225) is gone.

**`template/tests/test_builder_sandbox_gemini.py:242`** (#1098's test; one cell)

- `["gemini", "-s", "--include-directories", "skills"]` became `["gemini", "-s", "--allowed-tools", "skills"]`.
- The cell checks that an option's value is not read as a subcommand.
- With #1099, `skills` is now correctly a relative include directory. It resolves to
  `<lane>/skills`, outside `d`/`staging`, and prints the line, so the old cell no longer
  isolates the subcommand reading.
- `--allowed-tools` is the same option kind (`"list"` in `_GEMINI_OPTIONS`, `families.py:+448`).
  The cell keeps its intent and stays green on the base and with the patch.

**`template/tests/test_builder_sandbox_gemini_include_dirs.py`** (new, 494 lines)

## Iteration-1 carry-forward: how each item is addressed

### C5: a driver-only launch under a comma-bearing `TMPDIR` printed the line

- **Cause.** v1 read every value in `spawned`, the driver's own
  `[flag, str(d), flag, str(staging)]` included. It split them as gemini-cli does and then
  subtracted by path. A `,` in `d` or `staging` became pieces outside both.
- **Fix.** The driver's own words are never read:
  - `gemini_include_dirs(spawned, own=extra)` parses `own` on its own. It removes each of its
    `(said, value)` pairs from the full parse, once, before splitting (`families.py:+673-677`).
  - The lone-`[""]` rule is still decided over all values, the driver's included (`+674`),
    because `coerceCommaSeparated` sees them all.
  - Removing a pair once matters. An operator's own literal `--include-directories <d>` is
    a second, identical pair, and it is still read.
- **Test.** `DriverGrantsWithCommaAndPercent` (test :405-425, `INSTANCE = "in,stance%41"`)
  always runs, whatever `TMPDIR` is:
  - Its `d` and `staging` hold `,` and `%` (asserted at :418-419).
  - A driver-only launch prints no line (:414-419).
  - The same path given by an operator is split as gemini-cli splits it, and prints (:421-425).
- Refutation A below shows that :414 goes red under v1's reading.

### T3: the runtime gate was red, for host reasons, on the base as well

The failures are not caused by this patch. They are host-environmental and red on the base too.

- **This host.** `test_leaf_workspace_admission.py:1431`,
  `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, fails in its subtest
  `family='claude', interactive=True`, at `:1462-1464`:
  - The message is `['PATH'] != []` ("keys git --version was asked with under another value").
  - The publisher's `git --version` probe and the claude publisher leaf see a different `PATH`.
  - That is the publisher's environment assembly (`_publisher_gits`, `leaves.py:+10130`),
    which this patch does not touch.
  - I reverted the production hunks (`git apply -R --exclude=tests/* --exclude=template/tests/*`)
    and the same test failed in the same way. I then restored them and re-checked that the
    worktree equals `patch.diff`.
- **Root suite.** `test_render_then_slice` fails only because the rendered instance's own
  suite hits that same test. The new tests pass inside the rendered instance.
- **The v1 reviewer's `bwrap` ownership failure** (`test_leaf_sandbox_install.py:1299`,
  `leaves.py:663`, UID 65534) does not occur on this host, and that code is untouched here.
- **The "529"** in v1's T3 log was a message from a fake leaf, not an API call.
- **Final numbers on this patch:** see *Verification* below.

### T5: the families-override test failed under an accented `TMPDIR`

- Production names a reached path with `json.dumps(str(real))` (`leaves.py:+6017`). That is
  ASCII-escaped, as #1031's codex reason is (`leaves.py:+5900`, `json.dumps(str(base))`).
- The test now compares the same form: `_named(p) = json.dumps(str(_real(p)))` (test :104).
- Cells that write the temp path literally into an argv value skip under a `TMPDIR` that holds
  `,` or `%` (test :152-155). gemini-cli itself reads such a value differently (it splits it
  or URI-decodes it). `DriverGrantsWithCommaAndPercent` covers that case on purpose.
- Runs, with scratch dirs inside the worktree:

  | `TMPDIR` | Result |
  |---|---|
  | `…/tmp-é` | 14 OK |
  | `…/tmp-a,b` | OK; the 8 `GeminiIncludeDirs` tests skipped. The comma class, reader and docs cells ran. |
  | `…/tmp-%41` | OK; 8 skipped |

  A probe under `tmp-a,b` confirmed that the comma class drives the real driver: the
  operator line names the piece `…/tmp-a`, and the driver-only launch has `,`/`%41` in
  `extra` and prints no line.
- **Rejected:** `json.dumps(..., ensure_ascii=False)` in production. It is a one-line change
  either way. It would make gemini's reason format differ from codex's (`leaves.py:+5900`)
  for no reader benefit, so consistency decides.

### Advisory P3: Windows was detected by `os.name == "nt"` only

`_windows_like` (`leaves.py:+5940-5945`) is #1098's test verbatim (base :5960). It is now
shared by `_gemini_sandbox_env` (`+6048`) and `_gemini_widened` (`+5974`).

- **Native Windows Python** (`os.name == "nt"`): `resolvePath`'s win32 rules apply.
  - The home is `%USERPROFILE%` (`+5975`).
  - A `~\` prefix is expanded and paths go through `ntpath.normpath`
    (`families.py:+705-707`), as at `resolvePath.ts:20` and `:24`.
  - There is no native run (docs `+1252-1256`). The rules are unit-tested with
    `windows=True` (test :467-472).
- **POSIX Python on a Windows-like host** (Cygwin or MSYS2: a `PATHEXT`, `os.name == "posix"`):
  - gemini-cli is a Windows program that resolves Windows paths against a Windows cwd.
  - The POSIX side cannot reproduce that without the Cygwin mount table, which it would
    need to map `d`, `staging`, the cwd and the home directory.
  - Every value fails closed (`+5991-5994`). Test :395-402, with a no-operator guard at :401-402.
  - **Rejected:** modelling it. That means translating four paths through `cygpath` (an
    external tool) or the mount table, plus `ntpath` resolution: 25 lines or more, with a
    test that cannot run here. Failing closed costs 4 lines.

## The gemini-cli and yargs sources each cell rests on (quoted)

- **Pinned versions:**
  - `packages/cli/package.json:71`: `"yargs": "17.7.2",`
  - `package-lock.json:17982-17983`: `"node_modules/yargs": { "version": "17.7.2"`
  - `package-lock.json:18000-18001`: `"node_modules/yargs-parser": { "version": "21.1.1"`
- **Where the sources come from:**
  - The bundle's `sources/gemini-cli-v0.73.0/` copies of `config.ts` and `settings.ts` match
    upstream at tag `v0.73.0`.
  - The other gemini-cli files were read at `raw.githubusercontent.com/google-gemini/gemini-cli/v0.73.0/…`.
  - yargs-parser was read at tag `yargs-parser-v21.1.1`, `lib/yargs-parser.ts`.
  - All of it was printed to stdout only; no files were written.

1. **The option.** `packages/cli/src/config/config.ts:469-476`:
   ```ts
           .option('include-directories', {
             type: 'array',
             string: true,
             nargs: 1,
             description: …,
             coerce: coerceCommaSeparated,
           })
   ```
2. **Split, trim, drop.** `config.ts:124-134`:
   ```ts
   const coerceCommaSeparated = (values: string[]): string[] => {
     if (values.length === 1 && values[0] === '') {
       return [''];
     }
     return values.flatMap((v) =>
       v
         .split(',')
         .map((s) => s.trim())
         .filter(Boolean),
     );
   };
   ```
   - It feeds `resolvePath` at `config.ts:717-720`:
     `const includeDirectories = (settings.context?.includeDirectories || []).map(resolvePath).concat((argv.includeDirectories || []).map(resolvePath));`
   - JS `trim` strips the set that #1098's `_JS_TRIM` holds (`families.py:+476`). The patch
     uses `.strip(_JS_TRIM)` (`+681`).
   - Cells: the comma form (:267-268); empty and blank elements (:289-290, and OWN :305-306);
     a lone empty value, kept only when alone (reader :442-443, OWN :309).
3. **Camel case and `=`.**
   - `config.ts` sets no `parserConfiguration`: `grep -n parserConfiguration` over the bundled
     `packages-cli-src-config-config.ts.txt` finds nothing.
   - So yargs-parser's defaults hold: `lib/yargs-parser.ts:70`, `'camel-case-expansion': true,`.
   - An array option given with `=`: `:239`
     `m = arg.match(/^--?([^=]+)=([\s\S]*)$/)`, then `:243-244`
     `if (checkAllAliases(m[1], flags.arrays)) { i = eatArray(i, m[1], args, m[2])`.
   - #1098's `_GEMINI_NAMES` (`families.py:+458`) already maps the camel spelling.
   - Cells: `=` (:281), quoted `=` (:282), camel case (:283), camel case with `=` (:284),
     repeated (:285-286); reader :451-453.
4. **One pair of quotes comes off after `=`, and only for this array option.**
   - `eatArray`, `:520-522`:
     ```ts
             // value in --option=value is eaten as is
             if (!isUndefined(argAfterEqualSign)) {
               argsToSet.push(processValue(key, argAfterEqualSign, true))
     ```
   - A value after a space: `:530`, `argsToSet.push(processValue(key, next, inputIsString))`.
     `inputIsString` is false for gemini-cli's array argv.
   - `processValue`, `:613-614`: `if (shouldStripQuotes) { val = stripQuotes(val) }`.
   - `stripQuotes`, `:1120-1128`: when the first character is `'` or `"` and the last is the
     same, it returns `val.substring(1, val.length - 1)`. A lone `"` gives
     `substring(1, 0)` = `"`, so it stays.
   - Implemented at `families.py:+656-659`; reader cell :448-450.
   - **Not taken:** stripping every `=` value inside #1098's shared `_gemini_parse`. The `=`
     branch sends a nargs option that is not an array to `eatNargs` (`:245-247`), whose
     `setArg(key, argAfterEqualSign)` (`:490`) does not strip under an array argv. A global
     strip would misread every nargs option gemini-cli declares.
5. **A `-`-leading value under `nargs: 1`.** `eatArray`:
   ```ts
         let next = argAfterEqualSign || args[i + 1]                       // :505
         …
         } else if (isUndefined(next) ||
             (isUndefined(argAfterEqualSign) && /^-/.test(next) && !negative.test(next) && !isUnknownOptionAsArg(next))) {
           // for keys without value ==> argsToSet remains an empty []    // :511-513
   ```
   Then `:537-539` raises `error = Error(__('Not enough arguments following: %s', key))` when
   `argsToSet.length < nargsCount`. `negative` is `:110`,
   `/^-([0-9]+(\.[0-9]+)?|\.[0-9]+)$/`. So:
   - **After a space:** a `-`-leading word that is not a negative number is not taken. yargs
     fails, and gemini-cli does not start. #1098's reader already reports that option as given
     no value (docs `+1168`), so the line prints on the base as well (cell :364).
   - **After `=`:** `argAfterEqualSign` is defined, so `-x` is taken (`:521-522`). gemini-cli
     would resolve it as `<lane>/-x`.
   - **A negative number after a space** (`-5`) is taken too. A probe: the reader yields the
     element `-5`.
   - The patch fails closed on any element that starts with `-` (`leaves.py:+5987-5990`), so
     the line prints in every case, as the brief asks (brief :67). Cells :362 (`=-x`) and
     :363 (`<d>,-x`).
6. **A trailing bare flag.** `eatArray :511` finds `isUndefined(next)`, so there is no value,
   and `:537-539` reports "Not enough arguments following". #1098's reader reports it
   (`families.py:+597-601`). Cell :365.
7. **`--no-include-directories`.** `:252-256`:
   `} else if (arg.match(negatedBoolean) && configuration['boolean-negation']) { … setArg(key, checkAllAliases(key, flags.arrays) ? [false] : false)`.
   - `coerceCommaSeparated` then calls `split` on `false`, which is a TypeError, so I expect
     gemini-cli refuses to start. I did not run gemini-cli; this is read from the source.
   - The patch fails closed on a value that is not a string (`families.py:+682` yields `None`;
     `leaves.py:+5984-5986`). Cell :371-372.
8. **`~`, `~/` and `%userprofile%`.** `packages/cli/src/utils/resolvePath.ts:10-26`:
   ```ts
   export function resolvePath(p: string): string {
     if (!p) {
       return '';
     }
     let expandedPath = p;
     if (p.toLowerCase().startsWith('%userprofile%')) {
       expandedPath = homedir() + p.substring('%userprofile%'.length);
     } else if (
       p === '~' ||
       p.startsWith('~/') ||
       (process.platform === 'win32' && p.startsWith('~\\'))
     ) {
       expandedPath = homedir() + p.substring(1);
     }
     const pathModule = process.platform === 'win32' ? path.win32 : path.posix;
     return pathModule.normalize(expandedPath);
   }
   ```
   - **`%userprofile%` is not platform-gated.** `:15` has no `process.platform` test; only
     the `~\` branch at `:20` does. So on Linux the `%userprofile%` cell is a widening cell
     (:287-288, `%UserProfile%`) and an own-grant cell (OWN :299-300, `%USERPROFILE%`), not a
     fail-closed one (brief :65). The port is at `families.py:+694-707`, unit cells :457-472.
   - `homedir` is gemini-cli-core's, not Node's. `packages/core/src/utils/paths.ts:22-28`:
     ```ts
     export function homedir(): string {
       const envHome = process.env['GEMINI_CLI_HOME'];
       if (envHome) {
         return envHome;
       }
       return os.homedir();
     }
     ```
     So the home is a set, non-empty `GEMINI_CLI_HOME`, else Node's `os.homedir()` (`$HOME`
     on POSIX). This is at `leaves.py:+5975-5977`; test :377-393.
   - The brief's "against the cell's `HOME`" holds whenever `GEMINI_CLI_HOME` is unset. The
     fixture clears it (test :66-67).
9. **Relative values: the site that makes them absolute** (brief :66). `resolvePath` does not;
   it only normalises. The chain:
   - The CLI's cwd becomes the workspace's `targetDir`: `packages/cli/src/config/config.ts:670`
     `cwd = process.cwd(),` and `:1047` `targetDir: cwd,`.
   - Core sets up the workspace and the pending directories:
     - `packages/core/src/config/config.ts:1033`: `this.targetDir = path.resolve(params.targetDir);`
     - `:1035-1036`: `this.workspaceContext = new WorkspaceContext(this.targetDir, []); this.pendingIncludeDirectories = params.includeDirectories ?? [];`
     - `:1472-1475`: `for (const dir of this.pendingIncludeDirectories) { this.workspaceContext.addDirectory(dir); }`
   - `packages/core/src/utils/workspaceContext.ts:137-150` resolves against `targetDir`:
     ```ts
       private resolveAndValidateDir(directory: string): string {
         const absolutePath = path.resolve(this.targetDir, directory);

         if (!fs.existsSync(absolutePath)) {
           throw new Error(`Directory does not exist: ${absolutePath}`);
         }
         const stats = fs.statSync(absolutePath);
         if (!stats.isDirectory()) {
           throw new Error(`Path is not a directory: ${absolutePath}`);
         }

         // Resolve workspace directory canonically (supporting Windows SFNs)
         return resolveToRealPath(absolutePath);
       }
     ```
   - So a relative value resolves against gemini-cli's cwd, the lane the driver launches it in
     (`_Launch(edit_root, …)`, `leaves.py:+5934`/`+5936`). The patch does the same at
     `+5996-6002`. Cells :264-266 and OWN :301-302.
   - **Unless the cwd moves.** All of this happens before `loadCliConfig` (`gemini.tsx:618`):
     - `packages/cli/src/gemini.tsx:496`: `const settings = loadSettings();`
     - `:499-508`: `// because setupWorktree calls process.chdir().` … `worktreeInfo = await setupWorktree(requestedWorktree || undefined);`
     - `packages/cli/src/utils/worktreeSetup.ts:69`: `process.chdir(worktreeInfo.path);`
   - `--worktree` / `-w` is declared at `config.ts:144` and `:323`. Without
     `experimental.worktrees`, gemini-cli refuses it (`:278-279`).
   - Settings alone cannot move the cwd. `getRequestedWorktreeName` (`config.ts:157-164`)
     returns `getWorktreeArg(process.argv)` only when worktrees are enabled.
     `getWorktreeArg` (`:140-153`) reads `-w` / `--worktree` from the argv alone, with a
     parser that knows no other option. I traced these cases: an option missing its value
     before `-w`, `-w` after `--`, `-w` in a cluster (`-sw`), and `--prompt=-w`. In each, the
     two parsers agree, or the full parse fails ("Not enough arguments following") and #1098's
     reader prints the line. I did not prove this for every argv.
   - The worktree's path is chosen by `createWorktreeService(projectRoot).setup(name)`
     (`worktreeSetup.ts:64-67`), which the argv does not tell the driver. So a relative value
     under `-w` fails closed (`leaves.py:+5997-6001`). Cell :366-368.
   - **A directory that does not exist** makes `addDirectory` throw
     (`workspaceContext.ts:76-81`, `throw result.failed[0].error;`) inside `_initialize`, so
     gemini-cli does not start. The driver does not check existence. A nonexistent value
     outside `d`/`staging` still prints, which errs on the safe side.
10. **Real path and URI decoding.** `packages/core/src/utils/paths.ts:502-518`:
    ```ts
    export function resolveToRealPath(pathStr: string): string {
      assertValidPathString(pathStr);
      let resolvedPath = pathStr;

      try {
        if (resolvedPath.startsWith('file://')) {
          resolvedPath = fileURLToPath(resolvedPath);
        }

        resolvedPath = decodeURIComponent(resolvedPath);
      } catch {
        // Ignore error (e.g. malformed URI), keep path from previous step
      }

      const result = robustRealpath(path.resolve(resolvedPath));
      return stripExtendedLengthPrefix(result);
    }
    ```
    - The existence and directory checks (`workspaceContext.ts:140-146`) run on the path
      before decoding; the real path is taken after it.
    - So `<d>/x%2F..%2F..%2F..` passes the check as a path under `d`, but becomes
      `<d>/x/../../..`, outside `d`.
    - The driver takes the real path (`leaves.py:+6012`) and fails closed on any `%` in the
      resolved path (`+6006-6010`). Cell :369-370.
11. **Containment** (brief :11, :20): an element counts as this Do's when its real path
    equals or lies inside the real path of `d` or `staging` (`leaves.py:+5979`, `+6016`).

## Brief cells mapped to tests (test file lines)

| Brief cell | Test |
|---|---|
| `<cfg.root>` → line | WIDENING :260 |
| another bundle via `~/…` / relative → line | :261-263 / :264-266 |
| `a,<cfg.root>` → line | :267-268, as `<d>,<root>`: the first element is contained, so only the root can print |
| the output base / a sibling output dir → line | :269 / :270-271; also `staging/..` at :323-327 |
| `~` alone / `/` → line | :272 / :273 |
| `/etc` → line | :274 |
| another lane's worktree / the operator checkout → line | :275-276 / :277 |
| own grants only (`d`, `staging`, a subdirectory) → **no** line | OWN :295-310 and :341-345, run by :336 |
| no `--include-directories` → **no** line | :347-350 (also asserts `extra`) |
| a trailing bare flag → line | :365 |
| a `-`-leading value → line | :362 (`=`), :363 (a comma element), :364 (after a space) |
| `=` / camel case / comma / empty element / repeated / `~` / `%userprofile%` / relative | :281-282 / :283-284 / :267 / :289-290 / :285-286 / :261, :272 / :287-288 / :264-266, with OWN equivalents at :298-306 |
| `[families.gemini]` overrides | :329-334 (`effort_argv`) |
| docs cell | :479-490 |

- **Every widening cell asserts:**
  - exactly one `ran unconfined` + `gemini` line (`_assert_line`, :246-250);
  - that the line names the reached real path (`_named`, :318);
  - that the sandbox is still held (`SANDBOX == ""`, :321).
- **Beyond the brief:**
  - `GEMINI_CLI_HOME` (:377-393);
  - a relative value under `-w` (:366-368);
  - a `%` path (:369-370);
  - `--no-include-directories` (:371-372);
  - a Windows-like host (:395-402);
  - the driver's grants holding `,`/`%` (:405-425);
  - the reader's unit cells (:428-472).

## Design decisions and rejected alternatives (with cost)

1. **Leaving out the driver's own grants (C5).** Chosen: remove each of `own`'s
   `(said, value)` pairs once from the full parse (`families.py:+673-677`, 5 lines).
   - **Rejected A: re-compose the argv without `extra`** and read that, i.e.
     `_spawn_argv(cfg, builder, profile, extra_argv=[], stream_json=_BUILDER_STREAM)`, about
     2 lines. It is the same size but reads an argv that is not the one spawned.
     - gemini-cli coerces all values together. Read alone, an operator's lone
       `--include-directories=` is `[""]` and is kept.
     - `resolvePath('')` is `''`, which resolves to the cwd, so the line would print falsely.
     - Beside the driver's two values, gemini-cli drops it (OWN :309 pins no line).
     - Two compositions can also drift apart. #1098's docs promise one composition
       (docs `+1133-1134`).
   - **Rejected B: drop every element equal to `d` or `staging` after splitting** (v1-like,
     by path). Under a `,`-bearing `d` the pieces are not equal to `d` and print, which is C5
     itself. It would also drop an operator's literal `d` along with the driver's.
2. **Fail closed rather than model, where the driver cannot see what gemini-cli sees:**

   | Case | Modelling would cost | Failing closed costs | False positive |
   |---|---|---|---|
   | `%` | A strict `decodeURIComponent` port (`urllib.parse.unquote` replaces bad UTF-8 where JS throws, so the `catch` fallback at `paths.ts:512-514` would differ), plus checking both the decoded and the raw path: about 15 lines and a set of malformed-escape cells | 5 lines | Only an operator value whose path holds `%`. The driver's own grants are never read, so a `%` in `d`/`staging` never prints (:414-419). |
   | Cygwin/MSYS2 | 25 lines or more plus `cygpath` (see P3) | 4 lines | |
   | `-w` | Not knowable from the argv | 5 lines | |
3. **A `-`-leading value after `=`.** gemini-cli would resolve `=-x` as `<lane>/-x`, which is
   outside `d`/`staging` and would print anyway. The brief asks for failing closed (brief
   :39, :67). It is kept as its own reason so the line says why.
4. **Quote stripping** stays in `_gemini_include_values` (`families.py:+656-659`), not in the
   shared `_gemini_parse` (see source item 4).
5. **Reason text:**
   - Paths are JSON-quoted (`leaves.py:+6007`, `+6017`), as codex's are (`leaves.py:+5900`).
   - argv words go through #1098's `gemini_shown`.
   - `dict.fromkeys(why)` (`+6019`) keeps each distinct reason once.
   - #1098's `_Launch` path still prints exactly one line per Do.
   - When #1098's own reason applies, it wins (`+5932-5934`), and the widening read is skipped.

## For the human: decisions that are not mine to make

1. **The lane is not counted as this Do's** (the brief's containment rule, brief :11).
   - `--include-directories .`, or any path in the lane, prints the line, although the lane
     is already gemini-cli's workspace (`targetDir`, cli `config.ts:1047`). v1 raised the same
     point.
   - It is kept per the brief. Counting the lane as contained would be a one-line change to
     `grants` (`leaves.py:+5979`).
2. **The brief's Falsifiability claim is off for two fail-closed cells.**
   - Brief :41 says that with C reverted "both fail-closed cells are red (no line)".
   - The trailing bare flag (:365) and `-x` after a space (:364) are green on the base too,
     because #1098's reader already prints for an option given no value
     (`families.py:+597-601`, docs `+1168`).
   - The red fail-closed cells are `=-x` (:362), `<d>,-x` (:363), a relative value under
     `-w`, a `%` path, and `--no-include-directories`.
   - Both paths print the line, which is what the success criterion asks.
3. **A stale sentence outside the edited section.**
   - `docs/04-do.md:908-912` still reads: "and #1099 reads what an operator's
     `--include-directories` widens. Until that has landed, count a builder as confined only
     when its sandbox is on:".
   - The brief allows edits only inside the gemini section (brief :53), so it is unchanged.
     It goes stale when this merges.
   - Suggested follow-up wording: "… and #1099 reads what an operator's
     `--include-directories` widens (see there). Count a builder as confined only when its
     sandbox is on:".
4. **Residuals, documented and not read** (docs `+1257-1272`):
   - **Settings `context.includeDirectories`** (cli `config.ts:717-720`), from the user's or a
     trusted workspace's `.gemini/settings.json`. Workspace settings apply only when trusted:
     `settings.ts:273`, `const safeWorkspace = isTrusted ? workspace : ({} as Settings);`.
   - **`GEMINI_CLI_IDE_WORKSPACE_PATH`** (`config.ts:725-741`).
   - **A trusted workspace's `.env` setting `GEMINI_CLI_HOME`.**
     - `loadEnvironment` runs inside `loadSettings` (`settings.ts:1811`), before `resolvePath`.
     - An untrusted workspace's `.env` loads only `AUTH_ENV_VAR_WHITELIST` (`settings.ts:93-99`, `:776`).
     - A `.env` sets a key only when the environment lacks it (`settings.ts:789`).
   - **gemini-cli splits the driver's own grants at `,` and URI-decodes their `%`.** The
     builder may lose its bundle or output directory, or get pieces of it. Closing this, for
     example by refusing such instance paths, is outside this brief.
   - **The tool sandbox gets `Storage.getGlobalTempDir()`** (core `config.ts:1017-1021`,
     `:1029`, `:1052-1055`). This is the "temp roots" bullet (`+1257-1258`).
5. **`deferred-findings.json`** holds 9 findings the driver deferred to the human. They are
   not build work, per the carry-forward.

## Refute your own test

**(a) Genuine red? Yes.**

- **C4 run** (`engine/scripts/run-verify.sh`, with `PDCA_BUNDLE` and `PDCA_WORKTREE` set) on
  the final bundle:

  | Leg | `test_builder_sandbox_gemini` | `test_builder_sandbox_gemini_include_dirs` |
  |---|---|---|
  | green (patch applied) | Ran 19, OK | Ran 14, OK |
  | red (production hunks reverted, docs included; tests kept) | Ran 19, OK | Ran 14, `FAILED (failures=32)` |

  The verdict line was `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **The 32 failures are assertion failures, not load errors.** The new symbols are reached
  through `getattr`, test :433-436. The messages are `0 != 1` lines, the docs text
  "`` `context.includeDirectories` `` not found", and `families.gemini_include_dirs is missing`. They break down as:
  - 18 WIDENING subtests;
  - `staging/..`;
  - the families override;
  - 5 fail-closed cells: `=-x`, `<d>,-x`, `-w`, `%`, `--no-include-directories`;
  - `GEMINI_CLI_HOME`;
  - Windows-like;
  - the comma-class operator cell;
  - 3 reader tests;
  - the docs cell.
- **Green both ways, by design:**
  - the own-grant guards (:336);
  - the no-flag guard (:347);
  - the comma-class driver-only guard (:414);
  - the two fail-closed cells #1098 already covers (:364, :365).
- **Refutation A (C5 binds).** I passed `own` as `()` temporarily (v1's reading of the
  driver's own grants). `DriverGrantsWithCommaAndPercent.test_the_drivers_own_grants_print_no_line`
  went red. I reverted it and re-checked that the worktree equals `patch.diff`.
- **Refutation B (`GEMINI_CLI_HOME` binds).** I made the code ignore `GEMINI_CLI_HOME`
  temporarily. `test_gemini_cli_home_moves_what_tilde_means` went red. Reverted and re-checked.

**(b) Production path? Yes.**

- Every launch cell runs the real `driver.advance` from PLANNED in a lane (`_Lane._launch`,
  :187-240). Only the model call is faked (`leaves._invoke_leaf_resilient`, :225), and
  `time.sleep` is patched.
- So these all run as production code:
  - `_builder_launch` → `_gemini_launch` → `_spawn_argv`;
  - #1098's `gemini_argv_unconfined`;
  - `_gemini_widened`, `families.gemini_include_dirs` and `gemini_resolve_path`;
  - #1098's printing of the unconfined line.
- `leaves._new_output_dir` is wrapped, not replaced (:210-217), only to learn `staging`.
- The fake records the workdir, `extra`, argv and effective environment (`_leaf_env`, :129).
  Assertions read real stderr.
- The reader unit cells call the production functions directly.

**(c) Fixture includes the fault? Yes.**

- The fixture builds the real targets on disk (:149-181):
  - the instance root;
  - another bundle, `results/issue_OTHER`;
  - the output base `<instance>.pdca-do`, with a sibling output dir;
  - a git origin and a non-worktree clone (the operator checkout);
  - another lane, `checkout.pdca-wt-lane2`;
  - `HOME` at a temp dir.
- Each widening cell puts the operator value into the real argv: the leaf argv, after-staging
  words, or a `[families.gemini]` `effort_argv` (:333). The real driver adds its real grants
  beside it.
- The C5 fault is included by construction: `INSTANCE = "in,stance%41"` makes the real `d`
  and `staging` hold `,` and `%` (asserted at :418-419), whatever `TMPDIR` is.

## Verification (this host)

- **C4 run-verify** on the final bundle: PASS (above). It was run again after the last docs edit.
- **Python 3.12** (CI's version, `render-check.yml:32`):
  - all four touched Python files compile;
  - both gemini modules: Ran 33, OK.
- **Neighbour suites:** `test_builder_sandbox_claude`, `test_builder_sandbox_gemini` and
  `test_builder_sandbox_gemini_include_dirs` (the three modules that read `docs/04-do.md`),
  plus `test_builder_sandbox_codex` and `test_families`. Ran 178, OK (skipped=2), after the
  last docs edit. None of the skips are in the new module; its 14 ran without skips in C4.
- **Docs lint**, `python3 docs/publishing/tools/lint_docs.py` (CI `docs-check.yml:41`): `lint_docs: OK`.
- **T3** (`engine/scripts/run-suite.sh`, both suites, on the final patch): red, and only
  for the host-environmental publisher test, as on the base.

  | Suite | Result | The one failure |
  |---|---|---|
  | Root | Ran 52, `FAILED (failures=1)` | `test_render_then_slice`. The rendered instance's own suite ran 3776 with `FAILED (failures=1, skipped=30)`, and its one failure is the publisher test. |
  | Offline driver | Ran 3776, `FAILED (failures=1, skipped=4)` | `test_publisher_git_check_asks_with_the_environment_the_leaf_gets (family='claude', interactive=True)`, with `+ [] : keys git --version was asked with under another value` |

  The verdict line was `PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)`,
  the same verdict as iteration 1's failing gate.
- **Base check, re-run after T3.** I reverted the production hunks (docs, `families.py`,
  `leaves.py`), leaving only test files. That one test then fails the same way
  (`Ran 1 test … FAILED (failures=1)`, same subtest and message). I restored the patch and
  re-checked that the worktree equals `patch.diff`.
- **Effect of this patch:** none on that test. The patch changes nothing in the publisher
  path (`_publisher_gits`, `leaves.py:+10130`). Every other test passes in both suites,
  including the new module inside the rendered instance.

## Commit-readiness

- The target's commit hooks are the secret guard in `.pre-commit-config.yaml`:
  - `forbid-machine-local-files`: no touched path matches.
  - `gitleaks`: no leaks. I ran `gitleaks detect --no-git` over `patch.diff` and
    `gitleaks stdin --ignore-gitleaks-allow` over each touched file. Local gitleaks is
    8.21.2; the hook pins v8.30.1.
- No formatter or linter is configured.
- No added line exceeds 100 columns.
- `patch.diff` reverse-applies cleanly on `fac9aa3` and equals the worktree diff.
- The template and rendered output stay in step: `pdca_harness` exists only under
  `template/src`, and `docs/04-do.md` has no template twin.

## Disclosures

- **A file outside my roots.** Early in this iteration (before a context compaction) I
  wrote one C4 log to `/tmp/claude-c4-1099.log` (43,904 bytes, test output only). That is
  outside the roots the harness gives me. I left it, since cleanup is not mine to do. All
  output since then was piped, not written.
- **Scratch dirs.** Three empty scratch directories from the `TMPDIR` runs remain in the
  worktree's git-ignored `template/tests/__pycache__/`: `tmp-é`, `tmp-a,b` and `tmp-%41`.
  They are not in the patch.
- **Network.** gemini-cli and yargs-parser sources were fetched from `raw.githubusercontent.com`
  at the pinned tags, to stdout only.
- No `NEEDS-HUMAN external dependency`: nothing outside the brief's "External dependencies:
  none" was needed. Every gated cell fakes the builder.

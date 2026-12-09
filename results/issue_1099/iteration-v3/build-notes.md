# Build notes — #1099 `builder-sandbox-gemini-include-directories-widening` (Do, iteration 3)

## Base, line numbers, STOP

- **Base:** the wave fold `pdca-integration/main-r6ac7959480bf` @ `fac9aa3`
  (`stack-base-tip` = `fac9aa34c95c9b164a40aa5fe4bab28ce774568c`). That is `main` @ `f475324`
  plus #1031 (`f2a472e`) plus #1098 (`faafa50`), as the brief requires (brief :42, "Do must
  not substitute `main`").
  - `$PDCA_WORKTREE` was clean and detached at that commit when this iteration started.
  - I re-applied iteration 2's `patch.diff` (it applied cleanly) and built on it.
  - `patch.diff` is against `fac9aa3`, and `git apply -R --check` confirms it equals the
    worktree diff.
- **Line numbers:** `+N` is a line with the patch applied; "base :N" is the line on `fac9aa3`.
  Test lines are in `template/tests/test_builder_sandbox_gemini_include_dirs.py` (533 lines).
  The bundle copy of the test is byte-identical.
- **STOP:** nothing was pushed, and no PR was opened, marked ready or merged.

## Iteration 3: what the carry-forward asked, and what changed

### C5: keep track of which words gave each grant (fixed)

- **The finding.** In the comma-path fixture, an operator argv that ends with `--` took the
  warning count from one to zero, although yargs still read the operator's grant. v2 removed
  a matching value whichever argv words had given it.
- **The cause, in v2's code.**
  - v2's `gemini_include_dirs(spawned, own=extra)` parsed the driver's `extra` words alone.
  - It then removed each `(said, value)` pair from the full parse, once. That matched by
    value, not by the words that gave it.
  - Behind an operator's `--`, gemini-cli never reads the driver's appended words as options.
    So the full parse held only the operator's `--include-directories <d>`, and v2 removed
    that.
  - In the comma fixture, gemini-cli splits that value into pieces outside `d`. The result is
    a false negative.
- **Reproduced before the fix.** I added the cell first and ran it on v2's code. It went red:
  `AssertionError: 0 != 1 : ['gemini', '-s', '--include-directories', '/tmp/…/in,stance%41/results/issue_GI1', '--']`.
- **The fix: a value's origin is where its words stand in the argv.**
  - `_gemini_parse` now records, for each value, `range(start, i)`: where the words that gave
    it stand among the words after `gemini` (`families.py:+528`, `+565`; tuple type `+511`,
    `+523`).
    - #1098's two unpackings take the new field (`+602-603`, base :600-601), and so does
      `gemini_cwd_moved` (`+684`).
    - `_gemini_parse` is used only in `families.py`; `grep` finds no other caller and no test
      that calls it.
  - `gemini_include_dirs(argv, own: range)` (`families.py:+644-675`):
    - A value is the driver's only when every word that gave it lies in `own` (`+670`).
    - A value that any other word gives is read, whatever directory it names.
    - The lone-`[""]` rule is still decided over every value gemini-cli is given (`+671`).
      After an operator's `--`, the driver's words give none, so an operator's lone
      `--include-directories=` is alone and is kept, as `coerceCommaSeparated` keeps it.
  - `leaves._spawn_head` (`leaves.py:+205-212`) is the head of the one composition: the
    leaf's argv, its role argv and the `model` / `effort` mapping.
    - It is extracted unchanged from `_spawn_argv` (base :214-215), which now calls it
      (`+224`).
    - `_gemini_launch` locates the driver's grants as
      `range(len(_spawn_head(...)), … + len(extra))` (`+5944-5946`).
  - `_gemini_widened` now takes `own: range` (`+5959`, docstring `+5963-5966`).
  - Quote stripping now uses the origin as well. A value given by one word came after its
    `=`, so one pair of quotes comes off (`+666-668`). This replaces v2's
    `said.partition("=")` test, with the same result: in `_gemini_parse`, a `list`-kind
    option gives a value from one word only after `=`. Without `=`, it takes the next word
    or is unread (`families.py:+553-559`).
- **Why the positions are the spawn's.** The driver's grants are exactly the words that
  `_spawn_argv` puts after the head (`leaves.py:+224-225`). `_invoke` spawns the same
  composition, from the same `builder`, `launch.profile`, `launch.extra` and
  `_BUILDER_STREAM` (`leaves.py:+6459-6469`, `+826`). Between `_builder_launch` and the spawn,
  nothing changes `builder.argv` or adds a `HOME` / `GEMINI_CLI_HOME` (`env` is built at
  `+6309-6316`).
- **Rejected alternatives, with their cost.**
  - **A: find the last run in `spawned` equal to `extra`.** About 4 lines, no `_spawn_head`.
    This still tells origin by value. A `[families.gemini] stream_argv` that repeats those
    words after the grants would be taken for the driver's.
  - **B: count back from the end, past the stream flags and the seed separator.** About 3
    lines. This re-implements `_spawn_argv`'s tail rules (`_stream_on`, `seed_separator`) in
    a second place: two compositions that can drift. #1098 promises one composition (docs
    `+1133-1134`).
  - **C: parse only the head, the operator's words** (`_spawn_head` alone, about 2 lines).
    This is v2's rejected option A again. `coerceCommaSeparated` runs over all the values.
    Beside the driver's two values, gemini-cli drops an operator's lone
    `--include-directories=`, but C would keep it and print a false line (OWN :312 pins no
    line).
  - The chosen fix costs 1 changed line in `_gemini_parse`'s loop, 1 in its append, 3
    unpackings, and 10 lines for `_spawn_head`, a pure extraction.
- **Tests added or changed for C5.**
  - **Regression:** `DriverGrantsWithCommaAndPercent.test_an_operators_bundle_before_a_double_dash_is_read`
    (:443-449). It is red on v2 (above), red on the base (C4 red leg), and green with the fix.
  - **Guard:** `test_the_drivers_own_grants_are_found_after_what_the_config_maps` (:426-435).
    - A mapped `-m gemini-x` stands between the builder's argv and the driver's grants.
    - It asserts the composed argv (`leaves._spawn_argv`, on the base) and that no line
      prints.
    - Refutation B below shows it binds where the driver looks for its grants.
  - **Reader cells** (:462-495) now pass positions, not words. The new cells:
    - an operator's value of the driver's own path is read (:476-477);
    - the same before an operator's `--` (:480-481);
    - a lone empty value before `--` is kept (:482-483);
    - a value after the driver's grants is read (:484-485).

### T3 runtime: the root cause of the red on this host (not this patch)

- **The one failing test in both suites** (rendered instance, then offline):
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`,
  subtest `(family='claude', interactive=True)`, `['PATH'] != []`
  (`template/tests/test_leaf_workspace_admission.py:1462-1464`).
- **Root cause.**
  - This host has a trusted leaf-sandbox `bwrap` copy, `/usr/local/lib/pdca-harness/sandbox-bin`.
    I checked it with `stat`: the directory and its `bwrap` are uid 0, mode 755, and the
    directory holds only `bwrap`. So `sandbox_bin_dir()` returns it (`leaves.py:+687-712`,
    base :678-703).
  - `_invoke` puts that directory first on a claude leaf's `PATH`: `_with_sandbox_bin`
    (`+839`, base :830) calls `sandbox_path` (base :706-722).
  - The publisher's git check looks `git` up on the leaf environment without that rule:
    `_publisher_gits`, `dirs = [os.path.join(cwd, entry) for entry in os.get_exec_path(env)]`
    (`+10162`, base :10149).
  - So the probe and the claude leaf see different `PATH` values.
- **Why it is green elsewhere.**
  - On a host with no trusted copy, `sandbox_bin_dir()` is `None`, the two `PATH` values
    match, and the test passes.
  - The round-2 reviewer's host is one: its copy is owned by UID 65534, so it is untrusted.
    That host fails `test_leaf_sandbox_install.py:1299`, the ownership check, instead.
  - Both failures depend on the host, and both are on the base.
- **Evidence that it is the base:** see *Verification*. With the production hunks reverted,
  that one test fails the same way.
- **Not fixed here.** It is outside this brief's scope; the rubric says "a real finding
  outside the PR's stated scope gets an issue reference, not an in-PR fix". I did not file
  an issue, since Do makes no tracker writes. A suggested follow-up is under *For the human*.

### Rubric self-review: Markdown section parsing in the docs cell (changed)

- **v2's docs cell** found the section with a line-prefix scan. That scan read a heading
  inside a fenced block or an HTML comment as structure, and matched any line that started
  with the heading text. The rubric names this class: "Hand-written Markdown parsing".
- **Now** the cell reuses the production reader `rubric._section`
  (`template/src/pdca_harness/rubric.py:50-102`). It:
  - skips HTML comments and fenced blocks, and closes a fence only on a fence that matches
    its opener;
  - matches the heading title exactly or by its documented prefix (the title is followed by
    `(issue #1098)`, `TITLE` comment, test :516);
  - ends the section at the next heading of the same level or above.
- The cell also asserts that the section starts with `### Where the gemini builder runs `,
  which pins the level (test :525).
- There is no new parser in the test.

### Docs, for the origin rule

`docs/04-do.md:+1234-1239`: the driver's grants are known by where they stand, right after
the words the builder's config gives, not by the directory they name. So:

- an operator's value is read even when it names the bundle as the driver's grant does;
- after an operator's `--`, gemini-cli takes the driver's grants for positional words, and
  the operator's values are all it gets.

## What the change does (whole patch)

After #1098, a gemini builder with `-s` in its argv and a clean environment read as
confined, whatever its argv granted with `--include-directories`. `_gemini_launch` returned
an empty reason (base `leaves.py:5931`).

The patch reads every `--include-directories` element of the one composed argv that #1098
reads (`spawned`, `leaves.py:+5940`):

- each as gemini-cli v0.73.0 reads it;
- leaving out the values the driver's own two grants give (by where they stand, `+5944-5946`);
- each resolved to the real path gemini-cli's workspace takes.

When an element is neither `d` nor `staging` and does not lie inside either, its reason goes
into #1098's existing `ran unconfined` line (`+5947`). The sandbox hold is unchanged
(`drop_env=_gemini_sandbox_env(env)`, `+5948`). The line says the sandbox is widened, not
that it is off.

## Changes (path:line)

**`template/src/pdca_harness/families.py`** (+91/-14)

- `+26-27`: `import ntpath`, `import posixpath`, for normalising paths by each platform's rules.
- `+510-565` `_gemini_parse`: each value now carries where its words stand (`range`); the
  docstring is re-wrapped around that (`+512-522`).
- `+602-603`: #1098's `gemini_argv_unconfined` unpacks the extra field.
- `+628-639`: a section comment that cites the gemini-cli and yargs sources.
- `+641`: `_GEMINI_USERPROFILE = "%userprofile%"`.
- `+644-675` `gemini_include_dirs(argv, own)`: the values, quote-stripped after `=`, with the
  driver's left out by position, then coerced as `coerceCommaSeparated` coerces them.
- `+678-684` `gemini_cwd_moved(argv)`: returns the `--worktree` / `-w` word, as given.
- `+687-700` `gemini_resolve_path(value, home, *, windows)`: a port of `resolvePath`.

**`template/src/pdca_harness/leaves.py`** (+107/-6)

- `+205-212` `_spawn_head`, and `+224`: `_spawn_argv` calls it. Behaviour is unchanged.
- `+5747-5748` (base :5738): the gemini bullet of the `_builder_launch` docstring names #1099.
- `+5934-5937` (base :5924): the `_gemini_launch` docstring.
- `+5944-5948` (base :5931): once #1098's `gemini_argv_unconfined` returns `""`, the reason
  is `_gemini_widened`'s, with the driver's grants located by position. The sandbox hold is
  unchanged.
- `+5951-5956` `_windows_like(effective)`: #1098's Windows-like test, moved into its own
  function so both readers share it.
- `+5959-6032` `_gemini_widened(d, spawned, own, staging, edit_root, env)`.
- `+6061` (base :5960): `_gemini_sandbox_env` calls `_windows_like`. The expression is the
  same, so behaviour does not change.

**`docs/04-do.md`** (+54/-3). Edits are only inside `### Where the gemini builder runs (issue #1098)` (`+1127`):

- `+1206-1239`: a new paragraph, **What its argv grants (issue #1099)**. It covers:
  - the spellings;
  - the split, trim and drop of elements;
  - the home directory and relative resolution;
  - the containment rule;
  - what prints;
  - what the driver cannot place;
  - how the driver's own grants are told apart (`+1234-1239`, new in iteration 3).
- `+1256-1276` (base :1223-1225): the **What it does not cover** bullets now cover:
  - the Windows reading has no run behind it (`+1258-1260`);
  - the bundle grant stays, and the temp roots are not taken out of the sandbox (`+1261-1262`);
  - directories granted other than by the argv: settings `context.includeDirectories` in
    `.gemini/settings.json`, and `GEMINI_CLI_IDE_WORKSPACE_PATH` (`+1263-1269`);
  - a `.env` that sets `GEMINI_CLI_HOME` (`+1270-1272`);
  - gemini-cli splitting the driver's own grants at `,` and URI-decoding their `%` (`+1273-1276`).

**`template/tests/test_builder_sandbox_gemini.py:242`** (#1098's test; one cell, as in v2)

- `["gemini", "-s", "--include-directories", "skills"]` became `["gemini", "-s", "--allowed-tools", "skills"]`.
- The cell checks that an option's value is not read as a subcommand.
- With #1099, `skills` is now correctly a relative include directory. It resolves to
  `<lane>/skills`, outside `d`/`staging`, and prints the line, so the old cell no longer
  isolates the subcommand reading.
- `--allowed-tools` is the same option kind (`"list"` in `_GEMINI_OPTIONS`, `families.py:+448`).
  The cell keeps its intent and stays green on the base and with the patch.

**`template/tests/test_builder_sandbox_gemini_include_dirs.py`** (new, 533 lines)

## The gemini-cli and yargs sources each cell rests on (quoted)

- **Where these come from.**
  - Items 1-11 come from iteration 2's reading at the pinned tags. Its notes record that
    gemini-cli was read at `raw.githubusercontent.com/google-gemini/gemini-cli/v0.73.0/…` and
    yargs-parser at tag `yargs-parser-v21.1.1`.
  - **This iteration** re-checked the bundled `sources/gemini-cli-v0.73.0/` copy of
    `config.ts`: `:124-134`, `:469-476` and `:717-720` read as quoted below, and
    `grep -c parserConfiguration` gives `0`.
  - Item 12 is new this iteration. I read yargs-parser `yargs-parser-v21.1.1` and yargs
    `v17.7.2` from `raw.githubusercontent.com`, printed to stdout only.
- **Pinned versions** (from iteration 2):
  - `packages/cli/package.json:71`: `"yargs": "17.7.2",`
  - `package-lock.json`: yargs `17.7.2`, yargs-parser `21.1.1`.

1. **The option.** `packages/cli/src/config/config.ts:469-476`:
   ```ts
           .option('include-directories', {
             type: 'array',
             string: true,
             nargs: 1,
             description:
               'Additional directories to include in the workspace (comma-separated or multiple --include-directories)',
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
   - JS `trim` strips the set that #1098's `_JS_TRIM` holds (`families.py:+476-477`). The
     patch uses `.strip(_JS_TRIM)` (`+674`).
3. **Camel case and `=`.**
   - `config.ts` sets no `parserConfiguration`: `grep -c` over the bundled copy gives `0`.
   - So yargs-parser's defaults hold: `lib/yargs-parser.ts:70`, `'camel-case-expansion': true,`.
   - An array option given with `=`: `:239`
     `m = arg.match(/^--?([^=]+)=([\s\S]*)$/)`, then `:243-244`
     `if (checkAllAliases(m[1], flags.arrays)) { i = eatArray(i, m[1], args, m[2])`.
   - #1098's `_GEMINI_NAMES` (`families.py:+458-461`) already maps the camel spelling.
4. **One pair of quotes comes off after `=` only.**
   - `eatArray :520-522`: `// value in --option=value is eaten as is` …
     `argsToSet.push(processValue(key, argAfterEqualSign, true))`.
   - A value after a space: `:530`, `argsToSet.push(processValue(key, next, inputIsString))`.
     `inputIsString` is false for gemini-cli's array argv.
   - `processValue :613-614`: `if (shouldStripQuotes) { val = stripQuotes(val) }`.
   - `stripQuotes :1120-1128` returns `val.substring(1, val.length - 1)` when the first and
     last characters are the same quote. A lone `"` stays.
5. **A `-`-leading value under `nargs: 1`.** `eatArray`:
   ```ts
         let next = argAfterEqualSign || args[i + 1]                       // :505
         …
         } else if (isUndefined(next) ||
             (isUndefined(argAfterEqualSign) && /^-/.test(next) && !negative.test(next) && !isUnknownOptionAsArg(next))) {
           // for keys without value ==> argsToSet remains an empty []    // :511-513
   ```
   Then `:537-539` raises `Not enough arguments following: %s`.
   - **After a space:** the value is not taken, gemini-cli does not start, and #1098 already
     prints.
   - **After `=`:** it is taken. The patch fails closed on any `-`-leading element
     (`leaves.py:+6000-6003`).
6. **A trailing bare flag:** `eatArray :511` gives no value, and `:537-539` errors. #1098's
   reader reports it.
7. **`--no-include-directories`:** `:252-256` sets `[false]` for an array key, and
   `coerceCommaSeparated` calls `split` on `false`. The patch fails closed (`+5997-5999`).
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
   - **`%userprofile%` is not gated to a platform** (`:15` has no `process.platform`; only
     `~\` at `:20` has). So on Linux it is a widening cell (:290-291) and an own-grant cell
     (:302-303), not a fail-closed one (brief :65).
   - `homedir` is gemini-cli-core's (`packages/core/src/utils/paths.ts:22-28`):
     `GEMINI_CLI_HOME` when set and not empty, else `os.homedir()`. That is `leaves.py:+5989-5990`;
     the test is :380-396.
9. **Relative values: the site that makes them absolute** (brief :66).
   - `resolvePath` only normalises.
   - The CLI's cwd becomes `targetDir` (cli `config.ts:670` `cwd = process.cwd(),`; `:1047`
     `targetDir: cwd,`).
   - Core then calls `this.targetDir = path.resolve(params.targetDir);` (core
     `config.ts:1033`) and adds each pending directory (`:1472-1475`).
   - `packages/core/src/utils/workspaceContext.ts:137-150`, `resolveAndValidateDir`:
     `const absolutePath = path.resolve(this.targetDir, directory);` … `return resolveToRealPath(absolutePath);`.
   - The patch does the same against the lane (`leaves.py:+6015`). The cwd moves only under
     `--worktree` / `-w` (`gemini.tsx:499-508`, `worktreeSetup.ts:69`), so a relative value
     there fails closed (`+6010-6014`).
10. **Real path and URI decoding.** `packages/core/src/utils/paths.ts:502-518`,
    `resolveToRealPath`: `resolvedPath = decodeURIComponent(resolvedPath);` before
    `robustRealpath(path.resolve(resolvedPath))`. So the patch fails closed on a `%` in the
    path (`+6019-6023`).
11. **Containment** (brief :11, :20): an element counts as this Do's when its real path
    equals or lies inside the real path of `d` or `staging` (`leaves.py:+5992`, `+6029`).
12. **New: words after an operator's `--` give no include directory.** This backs the
    regression cell (:443-449) and the reader cells (:480-483).
    - yargs-parser 21.1.1, `lib/yargs-parser.ts:394-396`:
      ```ts
            } else if (arg === '--') {
              notFlags = args.slice(i + 1)
              break
      ```
    - `:91-92`: `const notFlagsOption = configuration['populate--']`,
      `const notFlagsArgv: string = notFlagsOption ? '--' : '_'`.
    - `:425-428`: `if (notFlagsOption && notFlags.length) argv[notFlagsArgv] = []`,
      `notFlags.forEach(function (key) { argv[notFlagsArgv].push(key) })`.
    - So the words after `--` go to `argv['--']` or `argv._`, never to an option.
    - yargs 17.7.2 parses with `'populate--': true` (`lib/yargs-factory.ts:1982-1985`). It
      copies `argv['--']` into `argv._` only at post-process (`kCopyDoubleDash`, `:1464-1467`,
      called at `:1840-1841`), after the command's positionals were taken from `argv._`
      (`lib/command.ts:535-545`).
    - Its positional re-parse copies back only positional keys: `lib/command.ts:631-639`,
      `// only copy over positional keys (don't overwrite flag arguments that were already parsed)`.
    - `_gemini_parse` stops at `--` too (`families.py:+530-531`, #1098's).

## Brief cells mapped to tests (test file lines)

| Brief cell | Test |
|---|---|
| `<cfg.root>` → line | WIDENING :263 |
| another bundle via `~/…` / relative → line | :264-266 / :267-269 |
| `a,<cfg.root>` → line | :270-271, as `<d>,<root>`: the first element is contained, so only the root can print |
| the output base / a sibling output dir → line | :272 / :273-274; also `staging/..` at :326-330 |
| `~` alone / `/` → line | :275 / :276 |
| `/etc` → line | :277 |
| another lane's worktree / the operator checkout → line | :278-279 / :280 |
| own grants only (`d`, `staging`, a subdirectory) → **no** line | OWN :298-313 and :344-348, run by :339 |
| no `--include-directories` → **no** line | :350-353 (also asserts `extra`); comma-fixture :419-424 |
| a trailing bare flag → line | :368 |
| a `-`-leading value → line | :365 (`=`), :366 (a comma element), :367 (after a space) |
| `=` / camel case / comma / empty element / repeated / `~` / `%userprofile%` / relative | :284-285 / :286-287 / :270 / :292-293 / :288-289 / :264, :275 / :290-291 / :267-269, with OWN equivalents at :301-309 |
| `[families.gemini]` overrides | :332-337 (`effort_argv`) |
| docs cell | :515-530 |

- **Every widening cell asserts:**
  - exactly one `ran unconfined` + `gemini` line (`_assert_line`);
  - that the line names the reached real path (`_named`, :107);
  - that the sandbox is still held (`SANDBOX == ""`, :324).
- **Beyond the brief:**
  - `GEMINI_CLI_HOME` (:380-396);
  - a relative value under `-w` (:369-371);
  - a `%` path (:372-373);
  - `--no-include-directories` (:374-375);
  - a Windows-like host (:398-405);
  - the comma/`%` fixture (:408-449), including the C5 regression (:443-449) and the
    position guard (:426-435);
  - the reader's unit cells (:452-512).

## Design decisions and rejected alternatives (carried from v2, still valid)

1. **Fail closed rather than model, where the driver cannot see what gemini-cli sees:**

   | Case | Modelling would cost | Failing closed costs |
   |---|---|---|
   | `%` | A strict `decodeURIComponent` port, plus checking the decoded and the raw path: about 15 lines | 5 lines |
   | Cygwin/MSYS2 | 25 lines or more, plus `cygpath` | 4 lines |
   | `-w` | Not knowable from the argv | 5 lines |

2. **A `-`-leading value after `=`.** gemini-cli would resolve `=-x` as `<lane>/-x`, which
   would print anyway. The brief asks for failing closed (brief :39, :67). It keeps its own
   reason so the line says why.
3. **Quote stripping stays out of the shared `_gemini_parse`.** The `=` branch sends a nargs
   option that is not an array to `eatNargs`. That path does not strip quotes under an array
   argv, so a global strip would misread every other nargs option.
4. **Reason text.**
   - Paths are JSON-quoted, as codex's are (`leaves.py:+5909`).
   - argv words go through #1098's `gemini_shown`.
   - `dict.fromkeys(why)` keeps each distinct reason once.
   - #1098's `_Launch` path still prints exactly one line per Do.

## For the human: decisions that are not mine to make

1. **The lane is not counted as this Do's** (the brief's containment rule, brief :11).
   `--include-directories .`, or any path in the lane, prints the line, although the lane is
   already gemini-cli's workspace. This is kept per the brief. Counting the lane as
   contained would be a one-line change to `grants` (`leaves.py:+5992`).
2. **The brief's Falsifiability claim is off for two fail-closed cells.**
   - Brief :41 says that with C reverted "both fail-closed cells are red (no line)".
   - The trailing bare flag (:368) and `-x` after a space (:367) are green on the base too,
     because #1098's reader already prints for an option given no value.
   - The red fail-closed cells are `=-x` (:365), `<d>,-x` (:366), a relative value under
     `-w`, a `%` path and `--no-include-directories`.
   - All of them print the line, which is what the success criterion asks.
3. **A stale sentence outside the edited section.**
   - `docs/04-do.md:910-912` still reads: "and #1099 reads what an operator's
     `--include-directories` widens. Until that has landed, count a builder as confined only
     when its sandbox is on:".
   - The brief allows edits only inside the gemini section (brief :53), so it is unchanged.
     It goes stale when this merges.
   - Suggested wording: "… and #1099 reads what an operator's `--include-directories` widens
     (see there). Count a builder as confined only when its sandbox is on:".
4. **T3 on this host.** The one red test is a base defect that shows only where a trusted
   leaf-sandbox `bwrap` copy is installed (see above).
   - Suggested follow-up issue: "The publisher's git check (`_publisher_gits`) looks `git` up
     on the leaf PATH before `_with_sandbox_bin` puts the trusted sandbox-bin first for a
     claude leaf, so the check and the leaf can run different gits;
     `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails on any host
     with the copy installed."
   - The fix belongs there, not in this PR.
5. **An operator's `--` before the driver's grants.** gemini-cli then takes the driver's
   grants for positional words, so the builder is granted neither its bundle nor its output
   directory, and probably cannot write its outputs. That is a broken configuration, not a
   widening, so this patch prints nothing for it. It reads only what the operator's values
   grant (docs `+1237-1239`). Refusing such an argv outright would be a separate change.
6. **Residuals, documented and not read** (docs `+1261-1276`):
   - settings `context.includeDirectories`;
   - `GEMINI_CLI_IDE_WORKSPACE_PATH`;
   - a trusted workspace's `.env` setting `GEMINI_CLI_HOME`;
   - gemini-cli splitting or decoding the driver's own grants;
   - the temp roots in the tool sandbox.
7. **`deferred-findings.json`** holds the plan-review findings the driver deferred to the
   human. They are not build work, per the carry-forward.

## Refute your own test

**(a) Genuine red? Yes.**

- **C4** (`engine/scripts/run-verify.sh`, with `PDCA_BUNDLE` and `PDCA_WORKTREE` set) on the
  final bundle:

  | Leg | `test_builder_sandbox_gemini` | `test_builder_sandbox_gemini_include_dirs` |
  |---|---|---|
  | green (patch applied) | Ran 19, OK | Ran 16, OK |
  | red (production hunks reverted, docs included; tests kept) | Ran 19, OK | Ran 16, `FAILED (failures=33)` |

  The verdict line was `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **The 33 failures are assertion failures, not load errors.** The new symbols are reached
  through `getattr` (`_new`, test :457-460). They break down as:
  - 18 WIDENING subtests;
  - `staging/..`;
  - the families override;
  - 5 fail-closed cells: `=-x`, `<d>,-x`, `-w`, `%`, `--no-include-directories`;
  - `GEMINI_CLI_HOME`;
  - Windows-like;
  - the comma fixture's operator literal;
  - **the new `--` regression**;
  - 3 reader tests;
  - the docs cell.
- **Green both ways, by design:**
  - the own-grant guard (:339);
  - the no-flag guard (:350);
  - the comma-fixture driver-only guard (:419);
  - the new position guard (:426);
  - the two fail-closed cells #1098 already prints for (:367, :368).
- **Refutation A (the C5 regression binds).** The regression cell, with the same argv
  `[FLAG, <d>, "--"]`, went red on iteration 2's code (`0 != 1`, quoted above) before I
  changed anything.
- **Refutation B (the position guard binds).**
  - I temporarily set `at = len(builder.argv)` in `_gemini_launch`, which ignores the mapped
    `-m gemini-x`.
  - `test_the_drivers_own_grants_are_found_after_what_the_config_maps` went red: one
    `ran unconfined` line, because the `staging` grant was read and split at its `,`.
  - I restored the line, and `git apply -R --check` of `patch.diff` passed afterwards.

**(b) Production path? Yes.**

- Every launch cell runs the real `driver.advance` from PLANNED in a lane (`_Lane._launch`,
  :190-243). Only the model call is faked (`leaves._invoke_leaf_resilient`, :228), and
  `time.sleep` is patched.
- So these all run as production code:
  - `_builder_launch` → `_gemini_launch` → `_spawn_argv` / `_spawn_head`;
  - #1098's `gemini_argv_unconfined`;
  - `_gemini_widened`, `families.gemini_include_dirs` and `gemini_resolve_path`;
  - #1098's printing of the unconfined line.
- `leaves._new_output_dir` is wrapped, not replaced (:215-221), only to learn `staging`.
- The reader cells and the docs cell call production functions directly
  (`families.*`, `rubric._section`).

**(c) Fixture includes the fault? Yes.**

- The fixture builds the real targets on disk: the instance root, another bundle, the output
  base with a sibling output directory, a git origin and a non-worktree clone (the operator
  checkout), another lane, and `HOME` at a temp dir.
- The C5 fault is included by construction:
  - `INSTANCE = "in,stance%41"` (:416) puts a `,` and a `%` into the real `d` and `staging`,
    whatever `TMPDIR` is. The test asserts the `,` (:423-424), which is enough for the
    guards to bind: read as an operator's value, the split pieces lie outside this Do. The
    `%` follows from the instance name and is not asserted. A `%` path printing the line
    has its own fail-closed cell (:355-378).
  - The operator's real argv carries the real `--`, and the real driver appends its real
    grants after it.

## Verification (this host)

- **C4 run-verify** on the final bundle: PASS (above). It ran three times, the last on the
  final `patch.diff`. Each time the worktree was restored, and `git apply -R --check` of
  `patch.diff` passed.
- **C5 prod-path** (`PDCA_PROD_PACKAGE=pdca_harness ./engine/scripts/run-prod-path.py`):
  `PDCA-EVIDENCE: 1 added driver-suite test(s) import the production package 'pdca_harness'`.
- **T3** (`engine/scripts/run-suite.sh`, both suites). It ran on the patch before two
  wording-only edits: a test comment and one docs sentence re-flowed. It is red only for the
  host-environmental publisher test, as on the base:

  | Suite | Result | The one failure |
  |---|---|---|
  | Root | Ran 52, `FAILED (failures=1)` | `test_render_then_slice`. The rendered instance's own suite ran 3778 with `FAILED (failures=1, skipped=30)`, and its one failure is the publisher test |
  | Offline driver | Ran 3778, `FAILED (failures=1, skipped=4)` | `test_publisher_git_check_asks_with_the_environment_the_leaf_gets (family='claude', interactive=True)`: `['PATH'] != []` |

  - The verdict line was `PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)`,
    the same as rounds 1 and 2.
  - Iteration 2 ran 3776 tests; the 2 more are this iteration's new cells.
  - The `overloaded_error 529` lines in the log come from fake leaves in the suite's own
    tests, not from API calls.
- **Base check for that one test.**
  - I reverted the production hunks (`git apply -R --exclude='tests/*' --exclude='template/tests/*'`)
    and ran only `PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`.
  - Result: `FAIL … (family='claude', interactive=True)`, `Lists differ: ['PATH'] != []`,
    `Ran 1 test … FAILED (failures=1)`.
  - I restored the patch, and `git apply -R --check` passed.
- **Root-cause proof.**
  - On this host, `leaves.sandbox_bin_dir()` returns `/usr/local/lib/pdca-harness/sandbox-bin`.
  - I ran the same test with `mock.patch.object(leaves, 'sandbox_bin_dir', lambda: None)`,
    as a host with no trusted copy: `Ran 1 test … OK`.
  - So the red comes from the installed copy and the publisher check's `PATH`, not from this
    patch.
- **`TMPDIR` variants**, with scratch dirs in the worktree's git-ignored
  `template/tests/__pycache__/`:

  | `TMPDIR` | Result |
  |---|---|
  | `…/tmp-é` | Ran 16, OK |
  | `…/tmp-a,b` | OK (skipped=8). The literal-path `GeminiIncludeDirs` cells skip by design. The comma/`%` class (4 tests, the `--` regression included), the reader and the docs cell ran |
  | `…/tmp-%41` | OK (skipped=8), with the same split |
- **T2** (`engine/scripts/run-docs-check.sh`), re-run on the final tree: `lint_docs: OK`;
  `render_site: wrote 76 page(s)`, `link audit OK`;
  `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`.
- **The suites that read `docs/04-do.md`, re-run on the final tree with the venv's Python
  3.14:** `test_builder_sandbox_claude`, `test_builder_sandbox_gemini`,
  `test_builder_sandbox_gemini_include_dirs`, `test_builder_sandbox_codex` and
  `test_families`. Ran 180, `OK (skipped=2)`.
- **CI's relative-link checker** (`python3 -I .github/docs-check/docs_links.py`):
  `669 relative links in 82 Markdown files, 0 broken`.
- **Python 3.12** (CI's version, `render-check.yml:32`):
  - all four touched Python files compile, in memory, with no `.pyc` written;
  - `test_builder_sandbox_gemini_include_dirs`, `test_builder_sandbox_gemini`,
    `test_builder_sandbox_codex`, `test_builder_sandbox_claude` and `test_families` ran 180,
    `OK (skipped=2)`. Both skips are the opt-in live claude cells (`PDCA_TEST_LIVE_SANDBOX`),
    none in the new module.

## Commit-readiness

- The target's commit hooks are the secret guard in `.pre-commit-config.yaml`:
  - `forbid-machine-local-files`: no touched path matches its `files` pattern.
  - `gitleaks`: `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` reports no leaks
    over each of the five touched files and over `patch.diff`. Local gitleaks is 8.21.2; the
    hook pins v8.30.1.
- No formatter or linter is configured for Python.
- No added line in `patch.diff` exceeds 100 columns (an `awk` length scan of the `+` lines).
- `patch.diff` was generated with `git diff fac9aa3` (the new file marked intent-to-add, then
  unmarked, so the index is clean). It reverse-applies cleanly on the worktree.
- The template and rendered output stay in step:
  - `pdca_harness` exists only under `template/src`;
  - `docs/04-do.md` has no template twin (`git ls-files | grep 04-do` lists only
    `docs/04-do.md`);
  - no `pdca.toml` key changed.

## Disclosures

- **Network:** yargs-parser `yargs-parser-v21.1.1` and yargs `v17.7.2` sources were read from
  `raw.githubusercontent.com`, printed to stdout only.
- **Temporary files:**
  - The project's T2 runner renders into its own `mktemp -d` and removes it.
  - Three empty scratch directories from the `TMPDIR` runs remain in the worktree's
    git-ignored `template/tests/__pycache__/`: `tmp-é`, `tmp-a,b` and `tmp-%41`. They are not
    in the patch, and cleanup is the harness's.
  - I wrote no files outside the worktree and this bundle.
- No `NEEDS-HUMAN external dependency`: nothing outside the brief's "External dependencies:
  none" was needed.

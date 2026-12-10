# Build notes — #1099 `builder-sandbox-gemini-include-directories-widening` (Do, iteration 4)

## Base, line numbers, STOP

- **Base:** the wave fold `pdca-integration/main-r6ac7959480bf` @ `fac9aa3`
  (`stack-base-tip` = `fac9aa34c95c9b164a40aa5fe4bab28ce774568c`). That is `main` @ `f475324`
  plus #1031 (`f2a472e`) plus #1098 (`faafa50`), as the brief requires (brief :42, "Do must
  not substitute `main`").
  - `$PDCA_WORKTREE` was clean and detached at that commit when this iteration started.
  - I rebuilt from the base, taking iteration 3's patch as the starting text, and did not
    apply it whole: its Windows reading is gone (below).
  - `patch.diff` is `git diff fac9aa3` of the worktree. `git apply -R --check patch.diff`
    passes on the final worktree.
- **Line numbers:** `+N` is a line with the patch applied; "base :N" is a line on `fac9aa3`.
  Test lines are in `template/tests/test_builder_sandbox_gemini_include_dirs.py` (546 lines).
  The copy in the bundle is byte-identical.
- **STOP:** nothing was pushed, and no PR was opened, marked ready or merged.

## Iteration 4: what the carry-forward asked, and what changed

### C5 (round 3): a drive-less rooted Windows path, checked on the wrong drive — removed at the source

- **The finding.** v3 resolved Windows paths itself on a native Windows host. On Python
  3.11–3.12, `ntpath.isabs("\\x")` is true, so a rooted value with no drive skipped the
  join against the lane and reached `realpath` unqualified. `realpath` took it on the
  harness process's drive. gemini-cli takes it on its cwd's drive
  (`path.resolve(this.targetDir, directory)`, `workspaceContext.ts:138`). With the lane on
  another drive, a widening could go unreported.
- **What this iteration does instead.** On any Windows-like host, every operator value
  prints the line. That is the brief's fail-closed rule (brief :37, "A value Do cannot
  classify prints the line"), applied to a whole host class rather than to one path shape.
  - A Windows-like host is `os.name == "nt"`, or an environment that carries a `PATHEXT`:
    #1098's own test, now `_windows_like` (`leaves.py:+5951-5956`). It is shared with
    `_gemini_sandbox_env` (`+6056`, base :5960, the same expression).
  - The branch is `leaves.py:+6002-6005`. It runs before any path is resolved, so no
    Windows path rule is evaluated on such a host.
  - Removed against v3: `import ntpath`; `gemini_resolve_path`'s `windows=` parameter and
    its `~\` branch; the `USERPROFILE` home choice; and the drive-relative (`D:x`) check.
    `gemini_resolve_path` (`families.py:+683-698`) is now the POSIX `resolvePath` only.
- **Why not port win32 resolution correctly (cost, shown).** Each round found another
  Windows path shape: Cygwin/MSYS2 detection in round 1, a rooted drive-less path in round 3.
  - v3 had 15 production lines that carry Windows path logic (its `patch.diff` lines
    84, 208, 219, 221, 326-328, 344-348 and 356-358):
    - 4 in `families.py`: `import ntpath`, the `windows` keyword, the `~\` test, and the
      `ntpath`/`posixpath` switch;
    - 11 in `leaves.py`: `windows =`, `elsewhere =`, `profile_home =`, the 4-line
      `elsewhere` branch, the `windows=windows` call, and the 3-line drive-relative branch.
  - Closing round 3's finding in that design needs two more steps, about 6 lines:
    - qualify a rooted drive-less value with the cwd's drive:
      `drive, rest = ntpath.splitdrive(path)` and `if not drive and rest[:1] in "\\/": path = ntpath.splitdrive(cwd)[0] + rest`;
    - fold case on both sides of the containment test (`ntpath.normcase`), because Windows
      paths ignore case.
  - That is about 21 lines of Windows path logic, and none of them has ever run on Windows. Python
    changed `ntpath.isabs` for exactly this shape in 3.13, which is the version split the
    round-3 reviewer measured.
  - This iteration's one 4-line branch replaces all of them. The tests drive it on Linux
    through a `PATHEXT`.
  - The price is a false positive: a contained value on Windows prints the line too. It
    never reads a widened builder as confined, which is the invariant (brief :10).
  - `sizing.json` names this as the scope-tightening seam: "fail closed (print the line) on
    any Windows-flavoured host … Exact win32 resolution would go to a follow-up child".
- **Regression cell.** `test_a_windows_like_host_places_no_value` (:398-414) grants the
  bundle by its own absolute path. To Windows that is a rooted path with no drive, the
  round-3 shape. The cell asserts one line naming it and saying `Windows-like host`.
  - A `~\` subtest covers Windows' extra home prefix.
  - A guard subtest asserts that the driver's own grants alone print nothing on such a host.
  - Mutation 2 below shows the cell binds.

### Advisory code review P3s (round 3), taken

- **The driver's grants are located by construction.** v3 called `_spawn_head` a second
  time to learn where `extra` stands. The reviewer noted it would shift silently if a word
  were ever put between the head and `extra`.
  - `_spawn_argv_at` (`leaves.py:+217-237`) is now the one composition. It returns the argv
    and `range(len(head), len(head) + len(extra_argv))` (`+225`), computed in the same pass
    that builds the argv.
  - `_spawn_argv` (`+205-214`) returns its `[0]`. `_invoke` (`+827`) and `_codex_launch`
    still call `_spawn_argv` and get the same list as before: the body is moved unchanged
    (base :214-227).
  - `_gemini_launch` takes both values from one call (`+5941-5942`).
  - Mutation 1 below shows the position guard binds.
- **One parse for the include directories and `-w`.** v3's separate `gemini_cwd_moved` is
  folded into `gemini_include_dirs`, which returns `(elements, moved)`
  (`families.py:+643-680`, `moved` at `+675`). The new reader cell
  `test_the_word_that_moves_the_cwd` (:505-515) pins `moved`.

### T3 runtime (advisory): host-environmental, red on the base too

See *Verification*. The patch does not cause the one red test. It is not fixed here: the
rubric says "a real finding outside the PR's stated scope gets an issue reference, not an
in-PR fix", and Do makes no tracker writes. A suggested follow-up is under *For the human*.

## What the change does (whole patch)

- After #1098, a gemini builder whose argv has `-s` and whose environment is clean read as
  confined, whatever else its argv granted with `--include-directories`. `_gemini_launch`
  returned an empty reason (base `leaves.py:5931`).
- The patch reads every `--include-directories` element of the one composed argv that #1098
  reads (`spawned`, `+5941`):
  - each as gemini-cli v0.73.0 reads it;
  - leaving out the values only the driver's own two grants give, by where they stand;
  - each resolved to the real path gemini-cli's workspace takes.
- An element that is neither `d` nor `staging`, and does not lie inside either, adds its
  reason to #1098's existing `ran unconfined` line (`+5946-5948`). So does an element the
  driver cannot place.
- The sandbox hold is unchanged (`drop_env=_gemini_sandbox_env(env)`, `+5948`), so the line
  says the sandbox is widened, not that it is off.
- The `cwd_discovery` gemini branch is untouched, as the brief requires (brief :18; base
  `leaves.py:5776-5790` returns before `_gemini_launch`).

## Changes (path:line)

**`template/src/pdca_harness/families.py`** (+89/-14)

- `+26`: `import posixpath` (base :25 is `import json`).
- `+509-564` `_gemini_parse` (base :508-564). Each value now carries
  `range(start, i)`, where the words that gave it stand (`+527`, base :526; `+564`, base
  :563). The docstring is re-wrapped around that (`+511-521`), and the return type is
  `+510`. `_gemini_parse` has no caller outside `families.py`.
- `+601-602` (base :600-601): #1098's `gemini_argv_unconfined` unpacks the extra field.
- `+627-640`: a section comment citing the gemini-cli and yargs sources, and
  `_GEMINI_USERPROFILE`.
- `+643-680` `gemini_include_dirs(argv, own)`:
  - each value is quote-stripped after `=` only (`+670-672`);
  - the driver's own values are left out by position (`+673-674`);
  - the lone-empty rule (`+676-677`) and `coerceCommaSeparated`'s split, trim and drop
    (`+678-680`);
  - the `--worktree` / `-w` word (`+675`).
- `+683-698` `gemini_resolve_path(value, home)`: the POSIX `resolvePath`.

**`template/src/pdca_harness/leaves.py`** (+102/-6)

- `+205-214` `_spawn_argv` returns `_spawn_argv_at(...)[0]`. Its docstring is unchanged.
- `+217-237` `_spawn_argv_at`: base :214-227 moved unchanged, plus `at` (`+225`) and the
  tuple return (`+237`).
- `+5746-5749` (base :5736-5738): the gemini bullet of `_builder_launch`'s docstring names
  #1099.
- `+5919-5948` `_gemini_launch` (base :5908-5931):
  - the docstring tail (`+5935-5938`);
  - `spawned, own` from one composition (`+5941-5942`);
  - once #1098's reason is empty, the reason is `_gemini_widened`'s, and the sandbox hold
    is unchanged (`+5946-5948`).
- `+5951-5956` `_windows_like(effective)`: #1098's Windows-like test as a function.
- `+5959-6027` `_gemini_widened(d, spawned, own, staging, edit_root, env)`:
  - the Windows-like test `+5986`, home `+5987-5988`, the elements and `moved` `+5989`,
    the grants `+5990`, the cwd `+5991`;
  - fail-closed branches: no string `+5995-5997`, `-`-leading `+5998-6001`, Windows-like
    `+6002-6005`, relative under `-w` `+6008-6012`, `%` `+6014-6018`, an unreadable real
    path `+6019-6023`;
  - containment `+6024-6026`.
- `+6056` (base :5960): `_gemini_sandbox_env` calls `_windows_like`. The expression is the
  same, so its behaviour does not change.

**`docs/04-do.md`** (+51/-2). The only edits are inside `### Where the gemini builder runs
(issue #1098)` (`:1127`):

- `+1206-1239`: a new paragraph, **What its argv grants (issue #1099)**. It covers the
  spellings, the split, trim and drop, the home and relative resolution, the containment
  rule, what prints, what the driver cannot place (Windows-like hosts included), and how
  the driver's own grants are told apart.
- `+1259-1274`, replacing base :1224-1225, the brief's residuals (brief :48-51):
  - the bundle grant is kept (#230);
  - the temp roots, and no `TMPDIR`;
  - `context.includeDirectories` in a settings file: the system's, the user's, or a workspace
    `.gemini/settings.json`, a planted one included, where gemini-cli trusts the workspace.
    Untrusted workspace settings are dropped (`settings.ts:272`
    `const safeWorkspace = isTrusted ? workspace : ({} as Settings);`, `:1789-1798`);
  - `GEMINI_CLI_IDE_WORKSPACE_PATH` (`config.ts:725-741`);
  - a `.env` setting `GEMINI_CLI_HOME`;
  - gemini-cli splitting or decoding the driver's own grants.

**`template/tests/test_builder_sandbox_gemini.py:242`** (#1098's test, one cell, as in v2
and v3)

- In `VALUES`, `["gemini", "-s", "--include-directories", "skills"]` became
  `["gemini", "-s", "--allowed-tools", "skills"]`.
- The cell checks that an option's value is never read as a subcommand. With #1099,
  `skills` is a relative include directory, which resolves to `<lane>/skills`, outside
  `d`/`staging`. It now prints the line, so the old cell would no longer isolate the
  subcommand reading.
- `allowed-tools` is the same option kind (`"list"`, `families.py:+447`, base :446). The cell keeps its
  intent and is green on the base and with the patch (C4 red leg: `test_builder_sandbox_gemini`
  ran 19, OK).

**`template/tests/test_builder_sandbox_gemini_include_dirs.py`** (new, 546 lines).

## The gemini-cli and yargs sources each cell rests on (quoted)

**Provenance.**

- The bundle's `sources/gemini-cli-v0.73.0/` copy of `config.ts` was re-read this
  iteration. `grep -n parserConfiguration` over it finds nothing.
- These were read this iteration from `raw.githubusercontent.com`, at tag `v0.73.0` for
  gemini-cli and at tag `yargs-parser-v21.1.1` for yargs-parser, and printed to stdout only:
  - `resolvePath.ts`;
  - `workspaceContext.ts`;
  - core `paths.ts` and core `config.ts`;
  - `gemini.tsx` and `worktreeSetup.ts`;
  - `packages/cli/package.json` and `package-lock.json`;
  - yargs-parser's `lib/yargs-parser.ts`.

**Pinned versions.**

- `packages/cli/package.json:71`: `"yargs": "17.7.2",`.
- `package-lock.json:17982-17983` (`node_modules/yargs`, `"version": "17.7.2"`) and
  `:18000-18001` (`node_modules/yargs-parser`, `"version": "21.1.1"`).

1. **The option.** `packages/cli/src/config/config.ts:469-476` (bundled copy):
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
2. **Split, trim, drop; a lone empty value is kept.** `config.ts:124-134`:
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
   - It feeds `resolvePath` at `config.ts:717-720`: "//changes the includeDirectories to
     be absolute paths based on the cwd…"
     `const includeDirectories = (settings.context?.includeDirectories || []).map(resolvePath).concat((argv.includeDirectories || []).map(resolvePath));`
   - JS `trim` strips the set #1098's `_JS_TRIM` holds (`families.py:+475-476`, base
     :474-475).
   - Cells: the comma form (:270-271), a trimmed element after an empty one (:292-293), the
     OWN comma list (:308-309), the lone empty value beside the driver's grants (:312), and
     the reader cells (:481-503).
3. **Camel case and `=`** (brief :64).
   - `config.ts` sets no `parserConfiguration` (`grep` above). yargs-parser's defaults
     therefore hold: `lib/yargs-parser.ts:70`, `'camel-case-expansion': true,`.
   - An array option given with `=`: `:239` `m = arg.match(/^--?([^=]+)=([\s\S]*)$/)`, then
     `:243-244` `if (checkAllAliases(m[1], flags.arrays)) { i = eatArray(i, m[1], args, m[2])`.
   - #1098's `_GEMINI_NAMES` (base `families.py:456-459`) already maps the camel spelling.
   - Cells: :284-287, OWN :306 (`=`, quoted) and :307 (camel case).
4. **One pair of quotes comes off, after `=` only.**
   - `eatArray :520-522`: `// value in --option=value is eaten as is` …
     `argsToSet.push(processValue(key, argAfterEqualSign, true))`.
   - After a space: `:530` `argsToSet.push(processValue(key, next, inputIsString))`.
     `inputIsString` is false for the array argv gemini-cli hands it.
   - `processValue :613-614`: `if (shouldStripQuotes) { val = stripQuotes(val) }`.
   - `stripQuotes :1120-1128`: `(val[0] === "'" || val[0] === '"') && val[val.length - 1] === val[0]`
     then `val.substring(1, val.length - 1)`. A lone `"` stays: `substring(1, 0)` swaps its
     arguments.
   - Cells: :285, OWN :306, and the reader cell at :496-498.
5. **A `-`-leading value under `nargs: 1`** (brief :67). `eatArray`:
   ```ts
         let next = argAfterEqualSign || args[i + 1]                       // :505
         …
         } else if (isUndefined(next) ||
             (isUndefined(argAfterEqualSign) && /^-/.test(next) && !negative.test(next) && !isUnknownOptionAsArg(next))) {
           // for keys without value ==> argsToSet remains an empty []    // :511-513
   ```
   Then `:537-539` raises `Not enough arguments following: %s`.
   - **After a space** (`--include-directories -x`): yargs takes no value, and gemini-cli
     refuses to start. #1098's reader already reads it as unread and prints (:367).
   - **After `=`** (`--include-directories=-x`): the `else` branch takes it. The patch
     fails closed on any `-`-leading element (`+5998-6001`; cells :365-366).
   - A negative number is taken after a space too (`negative.test`), and the same
     `-`-leading branch catches it.
6. **A trailing bare flag:** `eatArray :511` gives no value, and `:537-539` errors. #1098's
   reader reports it (:368).
7. **`--no-include-directories`:** `:252-256` sets `[false]` for an array key, and
   `coerceCommaSeparated` then calls `split` on `false`. The patch fails closed
   (`+5995-5997`; cell :374-375).
8. **`~`, `~/` and `%userprofile%`** (brief :65). `packages/cli/src/utils/resolvePath.ts:10-26`:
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
   - **`%userprofile%` is not gated to a platform.** `:15` has no `process.platform`; only
     the `~\` test at `:20` has one. So on Linux it is a widening cell (:290-291) and an OWN
     cell (:302-303), not a fail-closed one.
   - `homedir` is gemini-cli-core's (`resolvePath.ts:8`,
     `import { homedir } from '@google/gemini-cli-core';`). `packages/core/src/utils/paths.ts:22-28`:
     `const envHome = process.env['GEMINI_CLI_HOME']; if (envHome) { return envHome; } return os.homedir();`.
     That is `leaves.py:+5987-5988`; the test is :380-396.
9. **Relative values: the site that makes them absolute** (brief :66).
   - `resolvePath` only normalises.
   - The CLI's cwd becomes `targetDir`: cli `config.ts:670` `cwd = process.cwd(),`, then
     `:1047` `targetDir: cwd,`.
   - Core `packages/core/src/config/config.ts:1033` `this.targetDir = path.resolve(params.targetDir);`
     and `:1036` `this.pendingIncludeDirectories = params.includeDirectories ?? [];`. Then
     `:1472-1475`:
     `// Add pending directories to workspace context` /
     `for (const dir of this.pendingIncludeDirectories) { this.workspaceContext.addDirectory(dir); }`.
   - `packages/core/src/utils/workspaceContext.ts:137-150`, `resolveAndValidateDir`:
     `const absolutePath = path.resolve(this.targetDir, directory);` … `return resolveToRealPath(absolutePath);`.
   - The patch does the same against the lane (`leaves.py:+6013`), after `normpath`.
     Node's `path.resolve` also normalises before the real path is taken.
   - gemini-cli's cwd is the spawn's cwd. `_invoke` spawns at `workdir`, which is
     `_Launch(edit_root, …)`. A memory bound wraps it in `systemd-run --user --scope`,
     which keeps the caller's cwd.
   - The cwd moves only under `--worktree` / `-w`:
     - `gemini.tsx:499-508`: "This must be awaited before any other async tasks that
       depend on CWD (like loadCliConfig) because setupWorktree calls process.chdir()";
     - `worktreeSetup.ts:69`: `process.chdir(worktreeInfo.path);`.
     So a relative value there fails closed (`+6008-6012`; cell :369-371).
   - gemini-cli finds `-w` with its own pre-parse, which knows only `worktree`
     (`config.ts:140-150`, `.option('worktree', { alias: 'w', type: 'string' })`). Neither
     parse takes a `-w` word as another option's value: yargs takes no `-`-leading value,
     and #1098's `_gemini_takes` refuses one too. Where the two could differ, the option
     before is left with no value, and #1098 already reads that as unread.
   - Cells: :267-269 (widening), :304-305 (OWN).
10. **Real path and URI decoding.** `packages/core/src/utils/paths.ts:502-518`,
    `resolveToRealPath`: `resolvedPath = decodeURIComponent(resolvedPath);` (`:511`), then
    `robustRealpath(path.resolve(resolvedPath))` (`:516`). So a `%` in the path fails
    closed (`+6014-6018`; cell :372-373).
11. **A non-existent value.** gemini-cli adds no directory that does not exist
    (`workspaceContext.ts:140-141`, `throw new Error(\`Directory does not exist: …\`)`, and
    core `config.ts:1474` re-throws through `addDirectory`). The patch does not test for
    existence: a missing directory outside `d`/`staging` prints the line. That errs toward
    printing, and the brief's containment rule (brief :11) asks for the line for every
    value not contained. The fixture creates each target it names (test :177-183).
12. **Words after an operator's `--` give no include directory.** yargs-parser
    `lib/yargs-parser.ts:394-396`:
    `} else if (arg === '--') { notFlags = args.slice(i + 1); break`.
    `_gemini_parse` stops at `--` too (`families.py:+529-530`, base :528-529, #1098's).
    Cells :451-456 and :488-491.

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
| no `--include-directories` → **no** line | :350-353 (also asserts `extra`); the comma fixture :427-432 |
| a trailing bare flag → line | :368 |
| a `-`-leading value → line | :365 (`=`), :366 (a comma element), :367 (after a space) |
| `=` / camel case / comma / empty element / repeated / `~` / `%userprofile%` / relative | :284-285 / :286-287 / :270 / :292-293 / :288-289 / :264, :275 / :290-291 / :267-269; OWN equivalents at :301-309 |
| `[families.gemini]` overrides | :332-337 (`effort_argv`) |
| docs cell | :528-541 |

- **Every widening cell asserts:**
  - exactly one `ran unconfined` + `gemini` line (`_assert_line`);
  - that the line names the reached real path, JSON-quoted as the line quotes it (`_named`,
    :107). That keeps an accented `TMPDIR` green; round 1's T5 finding;
  - that the sandbox is still held (`SANDBOX == ""`, :324).
- **Beyond the brief:**
  - `GEMINI_CLI_HOME` (:380-396);
  - a relative value under `-w` (:369-371);
  - a `%` path (:372-373);
  - `--no-include-directories` (:374-375);
  - a Windows-like host (:398-414);
  - the comma/`%` fixture (:416-456): the round-2 `--` regression (:451-456) and the
    position guard (:434-443);
  - the reader cells (:460-525).

## Design decisions and rejected alternatives

1. **Fail closed where the driver cannot see what gemini-cli sees.**

   | Case | Modelling would cost | Failing closed costs |
   |---|---|---|
   | Windows-like host | About 21 lines of win32 path rules with no native run (see above) | 4 lines |
   | `%` | A strict `decodeURIComponent` port, plus checking the decoded and the raw path: about 15 lines | 5 lines |
   | `-w` | Not knowable from the argv: the worktree path is made by gemini-cli | 5 lines |

2. **The driver's own grants, told apart by position, not by value** (round 2). Telling them
   apart by value removes an operator's value that names the same directory. With an
   operator's `--`, gemini-cli then grants only that value, split at the instance root's
   `,`, and the warning is lost. The test is the round-2 regression cell, :451-456.
3. **The position comes from the composition.** The alternative, "find the last run of
   `extra` in `spawned`" (about 4 lines), again tells them apart by value: a
   `[families.gemini] stream_argv` that repeats those words would be taken for the driver's.
4. **A `-`-leading value after `=`.** gemini-cli would resolve `=-x` as `<lane>/-x`, which
   would print anyway. The brief asks for failing closed (brief :39, :67), and it keeps its
   own reason, so the line says why.
5. **Quote stripping stays out of the shared `_gemini_parse`.** Its `=` branch sends a nargs
   option that is not an array to `eatNargs`, which does not strip quotes for an array argv.
   A global strip would misread every other nargs option.
6. **Reason text.** Paths are JSON-quoted, as codex's are (`leaves.py:5896` on the base);
   argv words go through #1098's `gemini_shown`. `dict.fromkeys(why)` keeps each distinct
   reason once, and #1098's `_Launch` path still prints exactly one line per Do.

## For the human: decisions that are not mine to make

1. **Windows-like hosts print the line for every operator value**, a contained one too.
   - If native Windows gemini builders are in scope and that false positive matters, exact
     win32 resolution can be a follow-up child with a native run (the `sizing.json` seam).
   - Its own defect would be: "a contained operator grant prints the line on Windows".
2. **The lane is not counted as this Do's** (the brief's containment rule, brief :11).
   - `--include-directories .`, or any path in the lane, prints the line, although the lane
     is gemini-cli's workspace already.
   - Counting it would be a one-line change to `grants` (`leaves.py:+5990`).
3. **The brief's Falsifiability claim is off for two fail-closed cells.**
   - Brief :41 says that with C reverted "both fail-closed cells are red (no line)".
   - The trailing bare flag (:368) and `-x` after a space (:367) are green on the base,
     because #1098's reader already prints for an option given no value.
   - The red fail-closed cells are `=-x`, `<d>,-x`, a relative value under `-w`, a `%`
     path, `--no-include-directories` and a Windows-like host.
4. **A stale sentence outside the edited section.**
   - `docs/04-do.md:910-912` (unchanged) reads: "and #1099 reads what an operator's
     `--include-directories` widens. Until that has landed, count a builder as confined only
     when its sandbox is on:".
   - The brief allows edits only inside the gemini section (brief :53), so I left it.
   - Suggested wording: "… and #1099 reads what an operator's `--include-directories` widens
     (see there). Count a builder as confined only when its sandbox is on:".
5. **T3 on this host.** The one red test is host-environmental and red on the base too (see
   *Verification*).
   - Suggested follow-up issue: "The publisher's git check (`_publisher_gits`) looks `git`
     up on the leaf PATH without the trusted sandbox-bin directory that `_invoke` puts first
     for a claude leaf (`_with_sandbox_bin`), so the check and the leaf can see different
     gits. `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails on any
     host with the copy installed."
6. **An operator's `--` before the driver's grants.** gemini-cli then takes the driver's
   grants for positional words, so the builder gets neither its bundle nor its output
   directory, and probably cannot write its outputs. That is a broken configuration, not a
   widening, so this patch prints nothing for it. It reads only what the operator's values
   grant. Refusing such an argv outright would be a separate change.
7. **Residuals, documented and not read** (docs `+1259-1274`):
   - settings `context.includeDirectories`;
   - `GEMINI_CLI_IDE_WORKSPACE_PATH`;
   - a trusted workspace's `.env` setting `GEMINI_CLI_HOME`;
   - gemini-cli splitting or decoding the driver's own grants;
   - the temp roots.
8. **`deferred-findings.json`** holds the plan-review findings and round 3's T5 Windows
   question that the driver deferred to the human. They are not build work, per the
   carry-forward. With Windows-like hosts failing closed, round 3's T5 question shrinks to
   one claim: on Windows, any operator value prints the line.

## Refute your own test

**(a) Genuine red? Yes.**

- **C4** (`engine/scripts/run-verify.sh`, with `PDCA_BUNDLE` and `PDCA_WORKTREE` set) on
  the final `patch.diff`:

  | Leg | `test_builder_sandbox_gemini` | `test_builder_sandbox_gemini_include_dirs` |
  |---|---|---|
  | green (patch applied) | Ran 19, OK | Ran 16, OK |
  | red (production hunks reverted, docs included; tests kept) | Ran 19, OK | Ran 16, `FAILED (failures=33)` |

  The verdict line was `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **The 33 failures are assertion failures, not load errors.** The new symbols are reached
  through `getattr` (`_new`, :465-468). They break down as:
  - 18 WIDENING subtests;
  - `staging/..`;
  - the families override;
  - 5 fail-closed cells: `=-x`, `<d>,-x`, `-w`, `%`, `--no-include-directories`;
  - `GEMINI_CLI_HOME`;
  - the Windows-like host;
  - the comma fixture's literal operator value;
  - the `--` regression;
  - 3 reader tests (coercion, `moved`, `resolvePath`);
  - the docs cell.
- **Green both ways, by design:**
  - the OWN guard (:339);
  - the no-flag guard (:350);
  - the comma-fixture driver-only guard (:427);
  - the position guard (:434);
  - the two fail-closed cells #1098 already prints for (:367, :368).
- **Mutations of the fix, each run through `run-verify.sh`.** Its green leg went red each
  time, with `PDCA-EVIDENCE: C4 FAIL — bundle test red WITH the fix applied`, on the cell
  named:

  | # | Mutation | Red cell |
  |---|---|---|
  | 1 | `_spawn_argv_at` places `extra` after `leaf.argv` only, ignoring the mapped argv | `test_the_drivers_own_grants_are_found_after_what_the_config_maps`, and the families-override cell |
  | 2 | the Windows-like branch disabled | `test_a_windows_like_host_places_no_value` (`0 != 1`) |
  | 3 | the `-w` branch disabled | `[a relative value under --worktree]` |
  | 4 | the `%` branch disabled | `[a path holding a \`%\`]` |

  After each run I restored the line, and `git apply -R --check patch.diff` passed on the
  restored worktree.

**(b) Production path? Yes.**

- Every launch cell runs the real `driver.advance` from PLANNED in a lane (`_Lane._launch`,
  :190-243). Only the model call is faked (`leaves._invoke_leaf_resilient`, :228), and
  `time.sleep` is patched.
- So these all run as production code:
  - `_builder_launch` → `_gemini_launch` → `_spawn_argv_at`;
  - #1098's `gemini_argv_unconfined`;
  - `_gemini_widened`, `families.gemini_include_dirs` and `gemini_resolve_path`;
  - #1098's printing of the unconfined line (`_after_builder`).
- `leaves._new_output_dir` is wrapped, not replaced (:215-221), only to learn `staging`.
- The reader cells and the docs cell call production functions directly
  (`families.*`, `rubric._section`).
- C5 prod-path: `PDCA-EVIDENCE: 1 added driver-suite test(s) import the production package 'pdca_harness'`.

**(c) Fixture includes the fault? Yes.**

- The fixture builds the real targets on disk:
  - the instance root and another bundle;
  - the output base, with a sibling output directory;
  - a git origin and a non-worktree clone (the operator's checkout);
  - another lane;
  - `HOME` at a temp dir.
- The round-1 and round-2 faults are included by construction.
  - `INSTANCE = "in,stance%41"` (:424) puts a `,` and a `%` into the real `d` and `staging`,
    whatever `TMPDIR` is. The cells assert the `,` (:431-432).
  - Round 1: the driver's own comma-bearing grants must print nothing (:427-432).
  - Round 2: the operator's real argv carries a real `--`, and the real driver appends its
    real grants after it (:451-456).
- The round-3 fault is included too: the Windows-like cell grants a rooted path with no
  drive (the bundle's POSIX path) on a host the driver reads as Windows-like.

## Verification (this host)

- **C4** on the final bundle: PASS (above).
- **C5 prod-path:** PASS (above).
- **T2** (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`;
  `render_site: wrote 76 page(s)`, `render_site: link audit OK`;
  `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`.
- **T3** (`engine/scripts/run-suite.sh`, both suites, on the final patch):
  `PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)`,
  the same verdict as rounds 1-3. It is red on one test only, which is host-environmental:

  | Suite | Result | The one failure |
  |---|---|---|
  | Root | Ran 52, `FAILED (failures=1)` | `test_render_then_slice`. The rendered instance's own suite ran 3778, `FAILED (failures=1, skipped=30)`, and its one failure is the publisher test below |
  | Offline driver | Ran 3778, `FAILED (failures=1, skipped=4)` | `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets (family='claude', interactive=True)`: `Lists differ: ['PATH'] != []` |

  - No `include_dirs` test and no other gemini, codex or claude builder test failed.
  - **Red on the base too.** I reverted the production hunks
    (`git apply -R --exclude='tests/*' --exclude='template/tests/*' patch.diff`) and ran
    only that test: `FAIL … (family='claude', interactive=True)`, `Lists differ: ['PATH'] != []`,
    `Ran 1 test … FAILED (failures=1)`. I then restored the patch, and
    `git apply -R --check patch.diff` passed.
  - **Why it is red on this host.** `leaves.sandbox_bin_dir()` returns
    `/usr/local/lib/pdca-harness/sandbox-bin` here: a trusted leaf-sandbox `bwrap` copy is
    installed.
    - `_invoke` puts that directory first on a claude leaf's `PATH` (`_with_sandbox_bin`,
      `+840`).
    - The publisher's git check (`_publisher_gits`, `+10138`, base :10042) looks `git` up
      without it, so the probe and the leaf see different `PATH`s.
    - The round-1 to round-3 reviewers' host has an untrusted copy (UID 65534), so it fails
      `test_leaf_sandbox_install.py:1299` instead.
    - Both failures depend on the host, and both are red on the base.

- **`TMPDIR` variants**, through `run-verify.sh` with `TMPDIR` set, using scratch dirs in
  the worktree's git-ignored `template/tests/__pycache__/`:

  | `TMPDIR` | Green leg (`…_include_dirs`) | Red leg | Verdict |
  |---|---|---|---|
  | `…/tmp-é` | Ran 16, OK | `FAILED (failures=33)` | C4 PASS |
  | `…/tmp-a,b` | Ran 16, `OK (skipped=8)` | `FAILED (failures=6, skipped=8)` | C4 PASS |
  | `…/tmp-%41` | Ran 16, `OK (skipped=8)` | `FAILED (failures=6, skipped=8)` | C4 PASS |

  - The 8 skips are the literal-path `GeminiIncludeDirs` cells, skipped by design (test
    :153-156).
  - These run in every case: the comma/`%` fixture class (round 1's comma-`TMPDIR`
    driver-only guard and the round-2 `--` regression among them), the reader cells and the
    docs cell.
  - The accented row is round 1's T5 finding (a JSON-escaped path), still green.
- **Python 3.12.15** (CI's version, `render-check.yml:32`), run bounded by `timeout`, with no
  bytecode written. These suites import or mock the changed code:
  - `test_builder_sandbox_gemini_include_dirs`, `test_builder_sandbox_gemini`,
    `test_builder_sandbox_codex`, `test_builder_sandbox_claude`, `test_families`,
    `test_seed_spill`, `test_leaf_workspace_admission`.
  - Ran 257, `FAILED (failures=1, skipped=2)`. The one failure is the host-environmental
    publisher test above. The skips are the opt-in live cells.
- **CI's relative-link checker** (`python3 -I .github/docs-check/docs_links.py`):
  `docs_links: 669 relative links in 82 Markdown files, 0 broken`.

## Commit-readiness

- **The target's commit hooks** are the secret guard in `.pre-commit-config.yaml`:
  - `forbid-machine-local-files`: no touched path matches its `files` pattern
    (`.claude/settings.local.json*`, `CLAUDE.local.md`, `.credentials.json`, `.env`).
  - `gitleaks` (both hook ids): `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow`
    reports no leaks over each of the five touched files and over `patch.diff`. The local
    gitleaks is 8.21.2; the hook pins v8.30.1.
- **No formatter or linter is configured** for Python. The repo has no ruff, flake8, black,
  pylint or mypy configuration, and CI runs none. `template/.gitignore.jinja` only ignores
  their caches.
- **Line length.** No added line in `patch.diff` exceeds 100 columns: an `awk` scan of the
  `+` lines prints nothing.
- **How `patch.diff` was made.** `git diff fac9aa3`, with the new test file marked
  intent-to-add and then unmarked, so the index is clean. It reverse-applies cleanly on the
  final worktree.
- **The template and rendered output stay in step.**
  - `pdca_harness` exists only under `template/src`.
  - `docs/04-do.md` has no template twin: `git ls-files | grep -i 04-do` lists only
    `docs/04-do.md`.
  - No `pdca.toml` key and no workflow changed.

## Disclosures

- **Network:** gemini-cli v0.73.0, yargs-parser 21.1.1 and the npm lock were read from
  `raw.githubusercontent.com` and printed to stdout only. I saved no download.
- **A file outside the roots, by mistake:** my first C4 run wrote its log to
  `/tmp/claude-c4-1099.log`, outside the worktree and the bundle. I did not remove it:
  cleanup is the harness's.
  - It holds only that run's test output.
  - Every later log went to the worktree's git-ignored `template/tests/__pycache__/`:
    `mut1.log`–`mut4.log` and `t3.log`.
  - None of these is in the patch.
- No `NEEDS-HUMAN external dependency`: nothing outside the brief's "External
  dependencies: none" was needed.

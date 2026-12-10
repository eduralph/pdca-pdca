# Build notes — #1099 builder-sandbox-gemini-include-directories-widening

## Base

Built on the wave fold `pdca-integration/main-r6ac7959480bf` @ `fac9aa3`
("pdca-integrate: issue_1098"), which is `main` + #1031 (PR #1096, merged as `f2a472e`) + #1098's
accepted diff (`faafa50`). This matches `stack-base-tip` in the bundle. I did **not** fall back to
bare `main`. All `path:line` citations below are on `fac9aa3` with the patch applied.

## What changed

1. **`template/src/pdca_harness/families.py`**
   - `:26-27` imports `ntpath` / `posixpath`.
   - `:629-693` adds a new section: `_GEMINI_USERPROFILE` (`:643`), `gemini_include_dirs` (`:646`), `gemini_cwd_moved` (`:673`) and `gemini_resolve_path` (`:680`).
   - `gemini_include_dirs` reuses #1098's `_gemini_parse` over `_GEMINI_OPTIONS`, which already knows `include-directories` as a `list` option and every spelling of it (`_GEMINI_NAMES`: kebab, `=` and camel case). It then:
     - strips one pair of quotes from an `=` value;
     - applies `coerceCommaSeparated` across all values: split on `,`, JS-trim, drop empty elements, and keep a lone `[""]`.
2. **`template/src/pdca_harness/leaves.py`**
   - `_gemini_launch` (`:5909`): when #1098's `gemini_argv_unconfined` returns `""`, it now calls `_gemini_widened` (`:5935`). It still holds the sandbox env on (`drop_env=_gemini_sandbox_env(env)`), because the sandbox runs, only widened.
   - `_gemini_widened` (`:5940`) checks each element:
     - `None` (a non-string value, e.g. `--no-include-directories`) → reason;
     - a `-`-leading element → reason;
     - otherwise `resolvePath` against the effective `HOME` (`USERPROFILE` on nt);
     - a relative element is joined to `realpath(edit_root)` and lexically normalised, as `path.resolve` does. Under `--worktree` / `-w` it becomes a reason instead;
     - finally it takes `realpath`. The element is harmless only if it equals, or lies inside, `realpath(d)` or `realpath(staging)`.
   - The `_builder_launch` docstring gemini bullet (`:5736-5739`) mentions #1099.
3. **`docs/04-do.md`**, inside #1098's `### Where the gemini builder runs`:
   - The last "What it does not cover" bullet is split into three residuals: the bundle grant, the temp roots / no `TMPDIR`, and the unread workspace `.gemini/settings.json` → `context.includeDirectories` (`:1224-1230`).
   - A new paragraph, "What an operator's `--include-directories` grants (issue #1099)" (`:1232-`), sets out the containment rule, the spellings and the fail-closed cases.
   - No new docs file.
4. **`template/tests/test_builder_sandbox_gemini.py:242`** (#1098's test): the `VALUES` cell `["gemini", "-s", "--include-directories", "skills"]` is now `["gemini", "-s", "--allowed-tools", "skills"]`.
   - The cell was there to show that an option *value* naming a subcommand (`skills`) is not a subcommand. It asserted no line.
   - Under C, `skills` is a relative include directory: `<lane>/skills`, which is outside `d`/`staging`. It now correctly prints the line, so keeping the cell would contradict this brief's invariant.
   - `--allowed-tools` is also a `list` option (`type: 'array'`), so the cell still tests the same parse property.
5. **New test:** `template/tests/test_builder_sandbox_gemini_include_dirs.py`.

## gemini-cli / yargs source, quoted (v0.73.0)

`resolvePath.ts`, `workspaceContext.ts` and `gemini.tsx` were not in `sources/`. I re-read them from the installed gemini-cli **0.73.0** (`gemini --version` → `0.73.0`; `~/.local/lib/node_modules/@google/gemini-cli/package.json:3` `"version": "0.73.0"`). That install is the esbuild bundle. Its entry `bundle/gemini.js:127` imports `./gemini-RCN4S65C.js`, and the core is in `bundle/chunk-ZNXJHYID.js`. Bundle line numbers are given next to the source-file names that the bundle's `// packages/...` banners carry.

- **`config.ts:469-476`** — the `--include-directories` option (bundle `gemini-RCN4S65C.js:8815-8821`):
  ```js
  }).option("include-directories", {
        type: "array",
        string: true,
        nargs: 1,
        description: "Additional directories to include in the workspace (comma-separated or multiple --include-directories)",
        coerce: coerceCommaSeparated
  ```
- **`config.ts:124-132`** — `coerceCommaSeparated` (bundle `:8568-8575`):
  ```js
  var coerceCommaSeparated = (values) => {
    if (values.length === 1 && values[0] === "") { return [""]; }
    return values.flatMap((v) => v.split(",").map((s) => s.trim()).filter(Boolean));
  };
  ```
  The lone-`[""]` case is modelled. Because the driver's own grants are always in the composed argv, it cannot arise in a gemini Do in practice.
- **`config.ts:717-720`** (bundle `:8961`):
  ```js
  const includeDirectories = (settings.context?.includeDirectories || []).map(resolvePath).concat((argv.includeDirectories || []).map(resolvePath));
  ```
  The settings half is a documented residual and is not read, per the brief's out-of-scope.
- **`resolvePath.ts:10-26`** (bundle `:8482-8494`):
  ```js
  function resolvePath(p) {
    if (!p) { return ""; }
    let expandedPath = p;
    if (p.toLowerCase().startsWith("%userprofile%")) {
      expandedPath = homedir() + p.substring("%userprofile%".length);
    } else if (p === "~" || p.startsWith("~/") || process.platform === "win32" && p.startsWith("~\\")) {
      expandedPath = homedir() + p.substring(1);
    }
    const pathModule = process.platform === "win32" ? path7.win32 : path7.posix;
    return pathModule.normalize(expandedPath);
  }
  ```
  **`%userprofile%` is NOT platform-gated.** It is case-insensitive and applies on Linux too, so the Linux `%userprofile%` cell is an expansion cell, not a fail-closed one. Only `~\` is win32-gated. `homedir()` is Node's `os.homedir()`, which reads `$HOME` on POSIX and `USERPROFILE` on Windows. The driver uses the builder's effective env (`{**os.environ, **env}`).
- **Relative resolution: the cited site.**
  - `packages/core/src/utils/workspaceContext.ts`, `WorkspaceContext.resolveAndValidateDir` (bundle `chunk-ZNXJHYID.js:370640-370650`):
    ```js
    resolveAndValidateDir(directory) {
      const absolutePath = path72.resolve(this.targetDir, directory);
      if (!fs61.existsSync(absolutePath)) { throw new Error(`Directory does not exist: ${absolutePath}`); }
      ...
      return resolveToRealPath(absolutePath);
    }
    ```
  - `targetDir` is the cwd:
    - `packages/cli/src/config/config.ts` `loadCliConfig`, `cwd = process3.cwd()` (bundle `gemini-RCN4S65C.js:8934`) → `targetDir: cwd` (`:9201`);
    - core `Config` constructor `this.targetDir = path93.resolve(params.targetDir)` and `this.pendingIncludeDirectories = params.includeDirectories` (`chunk-ZNXJHYID.js:400775-400778`).
  - `resolveToRealPath` → `robustRealpath(path.resolve(...))` → `fs.realpathSync` (`:262062-262083`). So the driver takes the real path of the element, and of `d` / `staging`.
  - **`--worktree` moves the cwd.** `setupWorktree` (bundle `gemini-RCN4S65C.js:14739-14748`) does `process.chdir(worktreeInfo.path);`, so a relative value under `-w` is unclassifiable and prints the line.
- **Camel case and `=`.**
  - `config.ts` sets no `parserConfiguration` on the main parser (the only `.parserConfiguration(` in the bundle's CLI code is the `mcp add` subcommand, `:5280`; the other hit is yargs' own method). yargs-parser's defaults therefore apply (bundle `:758-776`):
    ```js
    const configuration = Object.assign({
      "boolean-negation": true,
      "camel-case-expansion": true,
      ...
      "nargs-eats-options": false,
    ```
  - So `--includeDirectories` is the same key. `=` is standard: `eatArray(i, key, args, argAfterEqualSign)` (`:1088-1118`) pushes `processValue(key, argAfterEqualSign, true)`, and the `true` strips one pair of quotes (`stripQuotes`, `:1566-1568`). After a space it pushes `processValue(key, next, inputIsString)`, where `inputIsString` is false for an argv array, so no quotes are stripped. The driver models both.
  - **yargs version:** the bundle carries no version string for yargs / yargs-parser, so I can't cite the exact pinned version from the install. The quoted defaults and functions are the ones v0.73.0 actually ships and runs, which is what the cells depend on. The `package-lock.json` pin is not in the install.
- **A `-`-leading value under `nargs: 1`** (`eatArray`, `:1094` and `:1107`):
  ```js
  } else if (isUndefined(next) || isUndefined(argAfterEqualSign) && /^-/.test(next) && !negative.test(next) && !isUnknownOptionAsArg(next)) {
  ...
  if (typeof nargsCount === "number" && (nargsCount && argsToSet.length < nargsCount || ...)) {
    error = Error(__("Not enough arguments following: %s", key));
  ```
  - After a space, yargs does not consume `-x`, and gemini-cli refuses to start. #1098's reader already marks this "unread", so the line prints there and is green both ways.
  - After `=`, yargs takes `-x` as the value, and gemini-cli would resolve it as the relative path `<cwd>/-x`. C prints the line for it: it is red pre-fix.
  - A `-`-leading *comma element* (`<d>,-x`) is also red pre-fix.

## Invariant / design decisions

- **Containment, not a list of bad targets.** As the brief requires, a value is harmless only if its real path equals, or lies inside, `realpath(d)` or `realpath(staging)`. I used real paths, not `_inside`'s "any spelling" match (`leaves.py:4025`). gemini-cli takes the real path, so a lexically-inside symlink pointing out must count against confinement. `_inside`'s `any(...)` would accept it as harmless.
- **The lane (`edit_root`) is not counted as a grant.** The brief names only `d` and `staging`, so a relative `.` or `src` value prints the line even though gemini-cli's cwd is already its workspace. That fails safe in the noisy direction. A human may want to widen "harmless" to include `edit_root`, which would be a one-line change: add `edit_root` to `grants`.
- **The sandbox env is still held on** when a grant widens it (`leaves.py:5935-5937`). It still runs, and the line reports that it no longer keeps the builder to this Do. The rejected alternative was to return without `drop_env`, as #1098's unconfined branch does. That would have let an inherited `SANDBOX=1` switch the sandbox off on top of the widening, which is strictly worse. The cost of keeping the pin is zero lines.
- **The read runs only when #1098's read finds the argv confined.** If A already prints the line (no `-s`, a launcher, unread words), its argv may not even be gemini's. Reading include directories from it would be meaningless, and the line prints anyway (one line per Do).
- **Reuse.** The brief points at #1032's `iteration-v4/patch.diff`. I did not read it: the builder reads `brief.md` only, plus cited peer callsites. Instead I reused #1098's `_gemini_parse`, which already reads the option the way yargs does. That avoided a second argv parser: about 20 lines of reader in place of a duplicate parser.

## Test — red→green (refute-your-own-test)

Runner: the offline driver suite as `docs/INTEGRATION.md:72` names it (`cd template && PYTHONPATH=src python3 -m unittest …`, under `timeout`). It is the same invocation C4's `run-verify.sh:186` uses.

- **Post-fix:** `tests.test_builder_sandbox_gemini_include_dirs` plus `tests.test_builder_sandbox_gemini` give 26 tests, OK. Full offline suite: 3769 tests, 1 failure, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (PATH differs). That failure is **pre-existing**: it fails identically on `fac9aa3` with the patch removed. It is host-environment dependent and unrelated.
- **(a) Genuine red?** Yes. I reverted `families.py`, `leaves.py` and `docs/04-do.md` with `git checkout --` and kept the test. The result was `FAILED (failures=24)`:
  - every `WIDENING` subtest, 18 of them;
  - the output-base-via-`staging/..` cell;
  - the `[families.gemini]` override cell;
  - three fail-closed cells: `=-x`, `<d>,-x`, relative under `-w`;
  - the docs cell.

  Green both ways, as the brief expects: the `OWN` guards, the output-directory guards and the no-flag guard. Also green both ways are the trailing bare flag and `-x` after a space. #1098's reader already treats those as unread; this differs from the brief's expectation that both fail-closed cells go red, for the reason quoted above (`eatArray`). The `=`-form `-x` cell is the fail-closed cell that is genuinely red.
- **(b) Production path?** Yes. The test drives `driver.advance` from PLANNED through the real `_do_build_launch` → `_builder_launch` → `_gemini_launch` → `_gemini_widened` → `_after_builder`'s stderr line. Only the process spawn (`_invoke_leaf_resilient`) and `time.sleep` are faked. `_new_output_dir` is wrapped, never replaced: the real one runs, and the wrapper only records `staging` and appends argv words that use it. Without the wrapper the test could not name this Do's output directory in the builder argv. The new production symbols are never imported by the test.
- **(c) Fixture includes the fault?** Yes. Each widening target exists on disk: the instance root; another bundle `results/issue_OTHER`; the output base and a sibling Do directory in it; another lane dir `checkout.pdca-wt-lane2`; the operator checkout; `/`, `/etc` and the temp `HOME`. The argv carries `-s`, and the environment is clean (sandbox keys removed). The line must name the real path it reaches, which proves the comma, `~`, `%userprofile%`, relative and `=` spellings resolved to the *right* target, not just to "something relative".

## Commit-readiness

- The target's pre-commit config (`.pre-commit-config.yaml`) is a secret guard only: machine-local files and gitleaks. No formatter or linter is configured, and no workflow runs ruff or flake8.
- `docs/publishing/tools/lint_docs.py` → `lint_docs: OK`.
- None of the new lines exceeds 100 columns. The over-long lines in `leaves.py` (`:6581`, `:6608`, `:8027`, `:8717`) are pre-existing.
- No `pdca.toml` key was added, so `template/pdca.toml.jinja` is unaffected.
- Not pushed, and no PR opened.

## Not covered (stated, not hidden)

- Settings-file `context.includeDirectories` (user or workspace `.gemini/settings.json`) is documented as a residual and not read (out of scope).
- `os.name == "nt"` / `~\` / `USERPROFILE` has no native Windows run, as in #1098.
- Node `os.homedir()` with `HOME=""` falls back to passwd. The driver falls back to `os.path.expanduser("~")`, which is equivalent unless the overlay itself empties `HOME`. The driver never does that.

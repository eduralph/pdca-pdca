# Human rulings behind #1032 (copied in so the bundle is self-contained)

## #977 v5 sign-off, 2026-12-03 (`results/issue_977/iteration-v5/SUMMARY.md:235`), the gemini child

> gemini child: -s confinement. v5 hole: GEMINI_SANDBOX / SANDBOX env and a planted .env in
> the lane switching the sandbox off. Verify against gemini-cli source first.

The strict family chain (base → claude → codex → gemini; the three family children all edit
the builder launch in `leaves.py` and `families.py`) is in
`results/issue_977/split-proposal.md`, "Wave sketch".

## #1032 v4 sign-off, 2026-12-09 (`iteration-v4/SUMMARY.md` §9), Eduard Ralph

> Oversized: the human judges the full outcome at 150K+ of production logic, and the 4th
> build attempt (70K patch, 3 rounds spent) shows the wrong slicing rather than a rebuildable
> implementation. Each review round found new bugs in a different sub-surface (dotenv
> parsing, directory-path resolution, env pin), so another iterate-do won't converge.
> Re-plan as a split (pdca split 1032), along the seams in sizing.json:
> - A: read -s/--sandbox over the composed argv, plus the launch-env pin (GEMINI_SANDBOX
>   forced on, docker etc. kept, SANDBOX dropped via drop_env), asserted on _leaf_env's
>   effective env. Respect an explicit --no-sandbox. Handle case-insensitive env names on
>   Windows-like hosts in the pin and drop too.
> - B: .env detection over the fixed search set (lane, lane .gemini, ancestors, $HOME), with
>   its own parser-conformance cells (BOM/whitespace, key case only where the child really
>   ignores case).
> - C: operator --include-directories widening check, following the pinned gemini-cli/yargs
>   parsing (quoted equals-form, --includeDirectories camel case, Windows/home-relative
>   paths).
> Docs land with the first or last slice. Fix the stale brief items listed in section 6 in
> the child briefs: path:line citations, the dependency picture (#1030/#1054 vs the verify
> base, #1031 still PLANNED), the search-set contradiction, and copying the #977 ruling into
> sources/.

## Plan session, 2026-12-09 (this re-plan), Eduard Ralph

1. **Split with `--force`.** #1032 is at split depth 4. The human authorised
   `pdca-pdca split 1032 --accept --force` in so many words ("Force the split").
2. **The `gemini` family means gemini-cli** (`@google/gemini-cli`, installed 0.73.0 on the
   human's host). The Antigravity CLI (`agy`) is a different tool with different flags and a
   different sandbox. Its support is filed separately as **#1097** (research) and is out of
   scope here.
3. **Seam B is dropped as detection: "go with A, we don't want to parse the .env file."**
   The `.env` channel is closed by the launch environment instead: gemini-cli copies a
   `.env` key only when the process env lacks it (see below), so an environment that already
   holds the sandbox keys leaves every `.env` without effect on them. The split is
   **two children**: A (argv + an environment no `.env` can change), then C
   (`--include-directories` widening).

## gemini-cli source facts (checked 2026-12-09)

Pinned at **v0.73.0** (released 2026-12-08). `main` was `47337ee` that day; these lines are
identical there.

- `packages/cli/src/config/config.ts:337-341`: `--sandbox`, alias `-s`, `type: 'boolean'`
  (yargs, so `--no-sandbox` and `--sandbox=false` are its off-spellings).
- `config.ts:469-476`: `--include-directories`, `type: 'array'`, `nargs: 1`, comma-separated
  (`coerceCommaSeparated`, `:124`).
- `config.ts:680-682`: `if (argv.sandbox) { process.env['GEMINI_SANDBOX'] = 'true'; }`, run
  in `loadCliConfig`.
- `config.ts:717-720`: include directories are `settings.context.includeDirectories`
  concatenated with `argv.includeDirectories.map(resolvePath)`.
- `packages/cli/src/utils/resolvePath.ts:10-26`: expands `~`, `~/…` (and `~\…` on win32) and
  `%userprofile%`, then `normalize`s with `path.win32` / `path.posix` by platform.
- `packages/cli/src/gemini.tsx:618`: `loadCliConfig` runs, then `:706`
  `if (!process.env['SANDBOX'] && !argv.isCommand)`, then `:710` `loadSandboxConfig`. So
  with `-s`, `GEMINI_SANDBOX` is already `'true'` when the backend is chosen, and a
  non-empty `SANDBOX` skips the sandbox whatever argv says.
- `packages/cli/src/config/sandboxConfig.ts:47-49`: non-empty `SANDBOX` → no sandbox;
  `:51-57`: `GEMINI_SANDBOX` (lower-cased, trimmed) overrides argv / settings; `'0'`,
  `'false'` or empty → off.
- `packages/cli/src/config/settings.ts:618-656` (`findEnvFile`): the first of
  `<dir>/.gemini/.env` (trusted only), `<dir>/.env`, walking from the workspace up to `/`,
  then `$HOME/.gemini/.env` (trusted only) and `$HOME/.env`. ONE file is loaded.
- `settings.ts:720-799` (`loadEnvironment`): an untrusted workspace loads only the auth
  whitelist (`:93-99`, which holds neither sandbox key); and **`:789`
  `if (!Object.hasOwn(process.env, key))`**: a `.env` key is loaded only when the process env
  does not already have it.

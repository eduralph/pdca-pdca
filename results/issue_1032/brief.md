# Brief — issue 1032 / builder-sandbox-gemini-argv-and-env-confinement

> Re-plan after v4 (iterated-to-Plan, 2026-12-09). This brief is the whole re-scoped outcome
> and is **split** into two children at Plan (`sources/rulings.md`, "Plan session"):
> A (argv + launch env) then C (`--include-directories` widening). The v1–v4 `.env`
> detection is dropped by ruling: no `.env` file is parsed.

- **Slug:** builder-sandbox-gemini-argv-and-env-confinement
- **Defect:** A gemini-cli Do builder reads as confined whatever its argv and environment say, and the channels that switch its sandbox off are open.
  - **Measured on `main` @ `f475324`** (holds #1029 and #1054). `_unconfined_why` (`template/src/pdca_harness/leaves.py:4088-4094`) returns `""` for every family in `_SANDBOX_FAMILIES` (`:3943`, which includes gemini). It never reads argv, so `_after_builder` (`:5743`, line at `:5755`) never prints a "ran unconfined" line for a gemini builder, with or without `-s`.
  - **The environment passes through.** The builder's `env` is an overlay (`PDCA_WORKTREE`, the output var, the `gh` shim `PATH`: `:5967-5975`), laid over the whole inherited process env by `_leaf_env` (`:591-598`, applied at `:787`). Nothing is dropped (`drop_env` is never passed for the builder: call at `:6108-6116`).
  - **gemini-cli's own rules, pinned at v0.73.0** (`sources/rulings.md`, "gemini-cli source facts", with file:line):
    - a non-empty `SANDBOX` skips the sandbox whatever argv says (`gemini.tsx:706`, `sandboxConfig.ts:47-49`). This is the live channel;
    - with `-s`, `loadCliConfig` sets `GEMINI_SANDBOX='true'` before the backend is chosen (`config.ts:680-682`, `gemini.tsx:618` → `:710`). So under `-s` an inherited or `.env` `GEMINI_SANDBOX=false` does not switch the sandbox off at this revision; it does on a revision without those lines;
    - a `.env` (one file, `findEnvFile`, `settings.ts:618-656`; the lane, its ancestors and `$HOME` are all searched) sets a key only when the process env lacks it (`settings.ts:789`). So an inherited env that lacks `SANDBOX` lets a planted `.env` set it. A reused lane keeps an ignored `.env` (the reuse reset cleans with `-ffdq`, no `-x`: `template/src/pdca_harness/worktree.py:1161-1163`).
  - **Operator grants are unread.** A builder-argv `--include-directories` (gemini-cli: an array, comma-separated, `~` / `%userprofile%` expanded, `config.ts:469-476`, `resolvePath.ts:10-26`) can grant the instance root or other bundles, and nothing says so.
- **Invariant to restore:** a gemini-cli builder reads as confined **only** when the process gemini-cli starts would actually run its sandbox, and is not granted beyond this Do. That process must not be talked out of its sandbox by the inherited environment or by any `.env` gemini-cli loads, wherever that file is. Source: #977's ruling (`sources/rulings.md`) and gemini-cli v0.73.0 (cited above). It cannot be met by guarding one module or one file location: it is over the argv, the whole launch environment and every `.env` location at once.
- **Success criterion:** In the gated suite, with a faked builder, for a gemini-family command builder.
  - **The fixture.** `leaves._invoke_leaf_resilient` is monkeypatched to record `workdir`, `extra_argv`, `env`, `drop_env` (from its `**kw`, default `()`), `profile` and a call count. `driver.advance` runs from PLANNED in a lane, with `HOME` pointed at a temp dir.
  - **"The effective env"** is `leaves._leaf_env(recorded env, recorded drop_env)` (`leaves.py:591`), evaluated under the cell's `os.environ`: what `_invoke` starts the child with. Env assertions are made on it, never on the overlay.
  - **"What gemini-cli reads" for a key** is the effective env's value when the key is present (even empty), else the value a `.env` would supply. That is `settings.ts:789`'s rule, stated once in the test with that citation. **No `.env` file is read by production code.**
  - **"The unconfined line"** is exactly one stderr line per Do containing `ran unconfined` and `gemini` (`_after_builder`'s line).
  - **(A) Argv.** Read over the argv `_invoke` would launch (`leaf.argv` + role argv + mapped argv + `extra_argv`, `leaves.py:773-776`; `[families.gemini]` overrides included). Spellings follow gemini-cli's yargs option (`config.ts:337-341`: boolean `--sandbox`, alias `-s`).
    - No sandbox-on, or an off that wins (`--no-sandbox`, `--sandbox=false`, or an off after an on): the unconfined line, and the environment is **not** forced on. An operator's explicit off is respected, not overridden.
    - Sandbox on and a clean environment: no line.
  - **(A) Environment, with argv on.** Each cell carries `-s`, so a red is caused by the environment.
    - `SANDBOX=1` in `os.environ` → what gemini-cli reads for `SANDBOX` is falsy. No line.
    - `GEMINI_SANDBOX=false` in `os.environ` → what gemini-cli reads for `GEMINI_SANDBOX` enables a sandbox. No line.
    - A `.env` supplying `SANDBOX=1`, and one supplying `GEMINI_SANDBOX=false` → what gemini-cli reads is still falsy / still enabling. No file is written for this: the `.env` value is the cell's input to the rule above.
    - `GEMINI_SANDBOX=docker` in `os.environ` → kept (an enabling value the operator chose). Guard: green before and after.
    - Where the child's env names have no case (Windows; a Cygwin/MSYS Python launching a Windows gemini-cli — the cell fakes such a host), a lower-case `sandbox=1` / `gemini_sandbox=false` in `os.environ` is handled as the upper-case key: the effective env holds no key matching `sandbox` in any case that reads truthy.
  - **(C) Operator `--include-directories` widening.** A builder-argv value (operator-configured, not the driver's own grants) prints the unconfined line when it covers `cfg.root`, a bundle other than this Do's own, or the output base beyond this Do's own output directory. Values are read as gemini-cli reads them: comma-separated, repeated, `--include-directories=<v>`, the camel-case `--includeDirectories`, `~` / `~/` / `%userprofile%` expansion and relative paths (`config.ts:469-476`, `resolvePath.ts:10-26`). The driver's own grants (this bundle and this Do's output directory, `_builder_launch`'s non-cwd-discovery return, `leaves.py:5739`) never count: cells `--include-directories <cfg.root>` (line) and the driver-only grants (no line).
- **Falsifiability:** The gating C4 gate (`engine/scripts/run-verify.sh`) reverts the production hunks only and keeps the test. It runs on `$PDCA_VERIFY_BASE`: `main` (with #1029, #1054) folded with #1031 (PR #1096). The test imports only symbols on that base (`_leaf_env`, `driver.advance`) and reaches new ones through `getattr`. With production reverted:
  - the (A) argv cells are red: gemini's `_unconfined_why` is `""`, so no line;
  - the (A) env cells are red: nothing is dropped or set, so gemini-cli reads `SANDBOX=1` / `GEMINI_SANDBOX=false` from the effective env, or the `.env` value because the key is absent;
  - the (C) cell is red: no line.
  
  The `docker` and driver-only-grant cells are guards, green both ways. Every red is fixed by this brief, not by Do's source reading.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport). #1029 and #1054 are merged; #1031 folds in through `$PDCA_VERIFY_BASE`.
- **Citation pin:** every `leaves.py` / `worktree.py` line here is on `main` @ `f475324`. #1031 rewrites the non-claude launch branch (`_builder_launch`, `:5657-5740`) and adds to `families.py`, so Do locates each cited symbol by name and cites the line on the base it built on.
- **Depends on:** 1031
- **Conflicts with:** none
- **Ordering note:** Last family child of #977 (#1029 base → #1054 claude → #1031 codex → this). #1029 and #1054 are merged on `main`; #1031 is COMPLETE with PR #1096 open, and both rewrite `_builder_launch`'s non-claude branch and edit `families.py`, so this builds on its folded result. #1030 was split; #1054 was its claude child. After the split, child A depends on #1031, and child C depends on child A (C's line reads the same composed argv and feeds the same line).
- **Surfaces:** data
- **Difficulty:** medium
- **Scope:** the defect: a gemini-cli builder reads as confined without its argv turning the sandbox on, the inherited environment or a `.env` can switch its sandbox off, and an operator grant beyond this Do goes unreported. The mechanism is Do's, preferring cause-removal over guards (`docs/principles.md` §3.1, §3.3).
  - In scope: the reading over the composed argv; the launch environment's sandbox keys (as gemini-cli reads them, `.env` included, by its absent-key rule); operator `--include-directories` widening; any gemini profile fields in `families.py`, validated as #1031's new keys are; a `docs/04-do.md` note on gemini's confinement and its residuals: the bundle grant kept, temp roots, lane cleaning without `-x`, the version pin on gemini-cli's absent-key rule, and a planted workspace `.gemini/settings.json` (`context.includeDirectories`, `config.ts:718`).
  - Reuse: the gemini parts of `iteration-v4/patch.diff` (argv reading, launch-env handling, `--include-directories` resolution and their cells). **Not** its `.env` scanner (`_dotenv_sandbox_key` and its search set), which this ruling drops.
  - **Out of scope:**
    - reading or parsing any `.env` file in production code;
    - widening through gemini settings files (residual in docs 04);
    - removing gemini's bundle grant;
    - `TMPDIR` for gemini;
    - adding `-x` to the lane `clean`;
    - the Check path's "taken at their WORD" note (`leaves.py:7421-7423`, #982);
    - `agy` / Antigravity CLI support (#1097);
    - changing gemini-cli;
    - `gates.py` (#909);
    - a new ADR.
- **Cases:** argv × env, for the gemini family.
  - Argv: on (`-s`, `--sandbox`, `--sandbox=true`) / off (`--no-sandbox`, `--sandbox=false`) / absent / on-then-off / off-then-on (last wins, per yargs).
  - `SANDBOX`: unset / set in `os.environ` / supplied by a `.env` / both.
  - `GEMINI_SANDBOX`: unset / off in `os.environ` / off by `.env` / an enabling backend name.
  - Env-name case: exact / other case on a case-insensitive host.
  - Grants: none / `cfg.root` / another bundle / output base / the driver's own.

  Covered as listed in the success criterion. Fail-closed rule: **any argv or grant this brief does not list as confining, or any spelling Do cannot classify, prints the unconfined line, and nothing the driver sets in the env ever overrides an argv that turns the sandbox off.**
- **Repro instruction:** in `template/` on `main` @ `f475324`, monkeypatch `leaves._invoke_leaf_resilient` as in the fixture and advance a gemini command-mode builder from PLANNED.
  1. Without `-s`: launches with no line.
  2. With `-s` and `SANDBOX=1` in `os.environ`: `drop_env` is empty and the overlay has no `SANDBOX`, so the effective env still holds `SANDBOX=1`, and no line.
  3. With `-s` and `--include-directories <cfg.root>`: no line.
- **External dependencies:** none (gemini-cli source reading is cited in sources/rulings.md and re-checked in build-notes; every gated test fakes the builder)
- **Test file:** `template/tests/test_builder_sandbox_gemini.py` (new). After the split, each child ships its own new test file, so a reverted child cannot redden the other's cells.
- **Citations expected:** `path:line` on the base Do built on for every change, plus the gemini-cli file, v0.73.0 and lines for every gemini-cli rule relied on. Do also confirms from source that no gemini-cli read of `SANDBOX` treats a present-but-empty value as set: a 150-of-1,037-file scan found only truthiness checks (`index.ts:60`, `gemini.tsx:706`, `sandboxConfig.ts:47`, `storage.ts:86`, …). Peers on `f475324`:
  - `_leaf_env` / `_inherited_env` (`leaves.py:585-598`) and `_invoke`'s `drop_env` (`:714`, `:787`);
  - `_unconfined_why` (`:4088`) and `_after_builder` (`:5743`);
  - the builder call (`:6108-6116`) and the env overlay (`:5967-5975`);
  - the gemini profile (`families.py:125-129`).
- **Prior-art check (triage cycles):** by path (`leaves.py`, `families.py`, `docs/04-do.md`), merged history on `origin/main` @ `f475324` (`git log -S GEMINI_SANDBOX`: none; `--grep=gemini`: #1029's `9078dfe`, #996's `831451b`, the family-profile and stderr-capture commits, none reading gemini argv or env); closed-unmerged PRs: #1088 (0.59 backport of #1029, closed, no gemini env/argv work); open: #1096 (#1031, codex only, keeps gemini's grant). No equivalent work merged or rejected.
- **Supersedes:** the v4 brief's `.env` detection over a fixed search set, and the human's v4 seam B. Superseded by the 2026-12-09 Plan ruling "go with A, we don't want to parse the .env file" (`sources/rulings.md`).
- **Disposition hint:** likely-fix

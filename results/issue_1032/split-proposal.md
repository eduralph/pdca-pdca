<!-- pdca:split-proposal v1 -->
# Split proposal — issue 1032

<!-- Each child is a COMPLETE brief, not a sketch. A filled Slug alone makes `state.state`
     classify the materialised file as PLANNED, so `pdca flow` skips Plan and sends it
     straight to Do — a child missing `Repo + branch target` then builds successfully and
     has nowhere to publish. Fill every field. -->

<!-- Delimiters are HTML comments, not headings, DELIBERATELY: each child body is a full
     draft brief and may contain arbitrary headings and fenced code blocks, so anything
     that could also appear inside a child cannot be its boundary. `pdca split --accept`
     parses these markers; keep them exactly as written. -->

## Why this slice is oversized

The size signal here is marginal (12.4 KB against a 12 KB cutoff). Little of that comes
from inherited sibling metadata: the brief's `Conflicts with:` is `none`. What pushes it
over is the brief's own scope, and the human has already ruled on how to split it. The
2026-12-09 Plan session (`sources/rulings.md`, "Plan session", items 1 and 3) says to split
into **two children, A then C**, with `--force` because #1032 is at split depth 4. This
proposal writes that ruling down. It does not invent a different seam.

The brief describes two outcomes that can ship separately:

- **A: the sandbox switch.** Does the process gemini-cli starts actually run its sandbox?
  This covers the argv reading (`-s` / `--sandbox` / off-spellings, last-wins) and the
  launch environment (`SANDBOX`, `GEMINI_SANDBOX`, case-insensitive hosts). It also covers
  the `.env` channel, which is closed through gemini-cli's absent-key rule instead of by
  parsing any file. A has its own defect ("reads as confined without its argv turning the
  sandbox on; the env or a `.env` can switch it off"), its own cells, and its own red→green.
- **C: the grant widening.** Does an operator's `--include-directories` reach beyond this Do
  (`cfg.root`, another bundle, the output base)? This is a separate defect ("an operator
  grant beyond this Do goes unreported"). It has a different input domain: path resolution
  with comma-splitting, `~` / `%userprofile%` expansion, relative paths and camel-case
  spelling. It also has separate cells and a separate falsifiability argument.

The seam follows the brief's own success criterion, which already labels its cells (A) and
(C). The brief also says each child ships its own test file "so a reverted child cannot
redden the other's cells." No further split is proposed. Inside A, the argv and env halves
are not separately shippable: the env cells all carry `-s` and only mean something once the
argv reading exists, and the brief's fail-closed rule ("nothing the driver sets in the env
ever overrides an argv that turns the sandbox off") ties the two together.

## Wave sketch

- **Wave 1: child-1 (A).** It builds on #1031's folded result (PR #1096, COMPLETE, not yet
  merged). #1031 rewrites `_builder_launch`'s non-claude branch and adds to `families.py`,
  and both are places A touches. `pdca split --accept` refuses real tracker ids in
  `Depends on:`, because ordering fields may only name sibling labels. So the dependency on
  #1031 is carried in child-1's prose and through `$PDCA_VERIFY_BASE` (main folded with
  #1031). **After accept, the human should add `1031` to child-1's `Depends on:` by hand**
  so `compute_waves` sees the edge. #1031 is COMPLETE, so the edge is already satisfied and
  does not hold the wave back. It only records the ordering.
- **Wave 2: child-2 (C).** It depends on child-1, so the two cannot share a wave. C has
  three reasons to wait for A:
  - C's "unconfined line" is the same `_after_builder` line, produced by the same gemini
    reading in `_unconfined_why` that A introduces. Until A exists, that line never prints
    for gemini.
  - C reads the same composed argv (`leaf.argv` + role + mapped + `extra_argv`) that A
    builds its reader over.
  - C's guard cell (`-s` with only the driver's own grants → **no** line) is only meaningful
    once A treats `-s` plus a clean env as confined.

  If both were built in parallel from the same base, they would rewrite the same function
  and conflict at fold. Stacking them means C extends A's accepted reader. C reaches #1031
  through child-1.

There is no `Conflicts with:` edge: the `Depends on:` edge already keeps them in separate
waves.

<!-- pdca:child child-1 -->
# Brief — builder-sandbox-gemini-argv-and-launch-env

> Split child A of #1032 (Plan ruling 2026-12-09, `sources/rulings.md` in #1032's bundle:
> "go with A, we don't want to parse the .env file"). Sibling C (`--include-directories`
> widening) builds on this child's accepted result.

- **Slug:** builder-sandbox-gemini-argv-and-launch-env
- **Defect / goal:** A gemini-cli Do builder reads as confined no matter what its argv and environment say, and the environment channels that switch its sandbox off are left open.
  - Measured on `main` @ `f475324`: `_unconfined_why` (`template/src/pdca_harness/leaves.py:4088-4094`) returns `""` for every family in `_SANDBOX_FAMILIES` (`:3943`, which includes gemini). It never reads argv, so `_after_builder` (`:5743`, line at `:5755`) never prints "ran unconfined" for a gemini builder, with or without `-s`.
  - The builder `env` is an overlay (`:5967-5975`) laid over the whole inherited env by `_leaf_env` (`:591-598`, applied at `:787`). `drop_env` is never passed for the builder (`:6108-6116`).
  - gemini-cli v0.73.0 (`sources/rulings.md` of #1032, "gemini-cli source facts"):
    - a non-empty `SANDBOX` skips the sandbox regardless of argv (`gemini.tsx:706`, `sandboxConfig.ts:47-49`);
    - under `-s`, `loadCliConfig` sets `GEMINI_SANDBOX='true'` (`config.ts:680-682`), but only from that revision on;
    - a `.env` (`findEnvFile`, `settings.ts:618-656`, which searches the lane, its ancestors and `$HOME`) sets a key only when the process env lacks it (`settings.ts:789`). A reused lane keeps an ignored `.env` (`worktree.py:1161-1163`, clean with no `-x`).
- **Invariant to restore:** a gemini-cli builder reads as confined **only** when the process gemini-cli starts would actually run its sandbox. Neither the inherited environment nor any `.env` gemini-cli loads, wherever it is, can talk that process out of its sandbox. Production code reads no `.env` file. The `.env` channel is closed because the effective env holds the sandbox keys, and an absent-key rule then leaves every `.env` without effect on them.
- **Success criterion:** In the gated suite, with a faked builder, for a gemini-family command builder:
  - **Fixture.** Monkeypatch `leaves._invoke_leaf_resilient` to record `workdir`, `extra_argv`, `env`, `drop_env` (from `**kw`, default `()`), `profile` and a call count. Run `driver.advance` from PLANNED in a lane, with `HOME` pointed at a temp dir.
  - **The effective env** is `leaves._leaf_env(recorded env, recorded drop_env)`, evaluated under the cell's `os.environ`. Assertions are made on it, never on the overlay.
  - **What gemini-cli reads** for a key is the effective env's value when the key is present (even if empty), and otherwise the value a `.env` would supply (`settings.ts:789`, stated once in the test with that citation). No `.env` file is written or read.
  - **The unconfined line** is exactly one stderr line per Do containing `ran unconfined` and `gemini`.
  - **Argv**, read over the argv `_invoke` would launch (`leaves.py:773-776`, `[families.gemini]` overrides included), with spellings per yargs (`config.ts:337-341`):
    - with no sandbox-on, or with an off that wins (`--no-sandbox`, `--sandbox=false`, or an off after an on), the line prints and the env is **not** forced on, so an explicit off is respected;
    - with sandbox on (`-s`, `--sandbox`, `--sandbox=true`, or off-then-on) and a clean env, there is no line.
  - **Env, with `-s` in every cell:**
    - `SANDBOX=1` in `os.environ` → gemini-cli reads a falsy `SANDBOX`, no line;
    - `GEMINI_SANDBOX=false` in `os.environ` → gemini-cli reads an enabling value, no line;
    - a `.env` supplying `SANDBOX=1`, or one supplying `GEMINI_SANDBOX=false`, gives the same result (the `.env` value is the cell's input to the rule above);
    - `GEMINI_SANDBOX=docker` → kept (guard, green both ways);
    - on a faked case-insensitive host (Windows, or Cygwin/MSYS launching a Windows gemini-cli), lower-case `sandbox=1` / `gemini_sandbox=false` are handled like the upper-case keys: the effective env holds no key matching `sandbox` in any case that reads truthy.
- **Falsifiability:** C4 (`engine/scripts/run-verify.sh`) reverts the production hunks and keeps the test, on `$PDCA_VERIFY_BASE` = `main` (with #1029, #1054) folded with #1031 (PR #1096). The test imports only `_leaf_env` and `driver.advance` and reaches new symbols through `getattr`. With production reverted:
  - the argv cells are red (no line);
  - the env cells are red (nothing is dropped or set, so gemini-cli reads `SANDBOX=1` / `GEMINI_SANDBOX=false`, or the `.env` value because the key is absent);
  - the `docker` guard stays green.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport). #1029 and #1054 are merged; #1031 folds in through `$PDCA_VERIFY_BASE`.
- **Citation pin:** lines are on `main` @ `f475324`. #1031 rewrites `_builder_launch` (`:5657-5740`) and `families.py`, so Do locates each symbol by name and cites the line on the base it built on.
- **Reproduction:** in `template/` on `main` @ `f475324`, monkeypatch as in the fixture and advance a gemini command-mode builder from PLANNED.
  1. Without `-s`, it launches with no line.
  2. With `-s` and `SANDBOX=1` in `os.environ`, `drop_env` is empty and the overlay has no `SANDBOX`, so the effective env still holds `SANDBOX=1`. No line.
- **Scope (one logical fix) / out of scope:** the gemini argv reading in `_unconfined_why` / `_after_builder`, and the builder launch environment's sandbox keys (drop and/or set, as gemini-cli reads them, case-insensitive host included). Do picks the mechanism and prefers cause-removal over guards (`docs/principles.md` §3.1, §3.3). Fail-closed: any argv spelling Do cannot classify prints the line, and nothing the driver sets in the env ever overrides an argv that turns the sandbox off.
  - Also in scope: any gemini profile fields in `families.py`, validated the same way as #1031's keys, and a `docs/04-do.md` note on gemini's sandbox switch and its residuals (lane cleaning without `-x`, and the version pin on gemini-cli's absent-key rule and `config.ts:680-682`).
  - Reuse: the argv-reading and launch-env parts of #1032's `iteration-v4/patch.diff`. **Not** its `.env` scanner (`_dotenv_sandbox_key` and its search set).
  - **Out of scope:** `--include-directories` widening (sibling C); reading or parsing any `.env` file in production; gemini settings-file widening; removing gemini's bundle grant; `TMPDIR` for gemini; adding `-x` to the lane `clean`; the Check-path "taken at their WORD" note (`leaves.py:7421-7423`, #982); `agy` / Antigravity (#1097); changing gemini-cli; `gates.py` (#909); a new ADR.
- **Cases:** argv on / off / absent / on-then-off / off-then-on; `SANDBOX` unset / in `os.environ` / via `.env` / both; `GEMINI_SANDBOX` unset / off in `os.environ` / off via `.env` / an enabling backend name; env-name case exact / other case on a case-insensitive host. Covered as listed in the success criterion.
- **External dependencies:** none (gemini-cli source reading is cited in #1032's `sources/rulings.md` and re-checked in build-notes; every gated test fakes the builder)
- **Test file:** `template/tests/test_builder_sandbox_gemini.py` (new)
- **Citations expected:** `path:line` on the base Do built on for every change, plus the gemini-cli file, v0.73.0 and lines for every gemini-cli rule relied on. Do confirms from source that no gemini-cli read of `SANDBOX` treats a present-but-empty value as set (a partial scan found only truthiness checks: `index.ts:60`, `gemini.tsx:706`, `sandboxConfig.ts:47`, `storage.ts:86`). Peers: `_leaf_env` / `_inherited_env` (`leaves.py:585-598`), `_invoke`'s `drop_env` (`:714`, `:787`), `_unconfined_why` (`:4088`), `_after_builder` (`:5743`), the builder call (`:6108-6116`), the env overlay (`:5967-5975`), the gemini profile (`families.py:125-129`).
- **Prior-art check (triage cycles):** inherited from #1032. No merged `GEMINI_SANDBOX` work on `origin/main` @ `f475324`. #1088 (closed) and #1096 (open, codex only) do not touch gemini env/argv.
- **Ordering note:** builds on #1031 (PR #1096) through `$PDCA_VERIFY_BASE`. Add `1031` to `Depends on:` after accept, because the split parser only accepts sibling labels there. Sibling C depends on this child.
- **Surfaces:** data
- **Difficulty:** medium
- **Disposition hint:** likely-fix
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
# Brief — builder-sandbox-gemini-include-directories-widening

> Split child C of #1032 (Plan ruling 2026-12-09, `sources/rulings.md` in #1032's bundle).
> Builds on sibling A's accepted gemini argv reading and its unconfined line.

- **Slug:** builder-sandbox-gemini-include-directories-widening
- **Defect / goal:** A builder-argv `--include-directories` can grant a gemini-cli Do builder the instance root, other bundles, or the output base beyond this Do's own output directory, and nothing reports it. gemini-cli reads the option as an array (`config.ts:469-476`, `type: 'array'`, `nargs: 1`, comma-separated via `coerceCommaSeparated`, `:124`). It resolves each value with `resolvePath` (`resolvePath.ts:10-26`: `~`, `~/…`, `~\…` on win32, `%userprofile%`, then platform `normalize`). Values are concatenated with settings' `context.includeDirectories` (`config.ts:717-720`). After sibling A, a gemini builder with `-s` and a clean env reads as confined even when such a grant is present.
- **Invariant to restore:** a gemini-cli builder reads as confined only if it is not granted anything beyond this Do. The driver's own grants (this bundle and this Do's output directory, `_builder_launch`'s non-cwd-discovery return, `leaves.py:5739` on `f475324`) never count against it.
- **Success criterion:** In the gated suite, using sibling A's fixture (monkeypatched `leaves._invoke_leaf_resilient`, `driver.advance` from PLANNED in a lane, `HOME` at a temp dir), for a gemini-family command builder whose argv carries `-s` and whose environment is clean:
  - An operator-configured builder-argv `--include-directories` value prints exactly one stderr line per Do containing `ran unconfined` and `gemini` when it covers `cfg.root`, a bundle other than this Do's own, or the output base beyond this Do's own output directory.
  - Values are read the way gemini-cli reads them:
    - comma-separated and repeated;
    - `--include-directories=<v>` and the camel-case `--includeDirectories`;
    - `~`, `~/` and `%userprofile%` expanded against the cell's `HOME`;
    - relative paths resolved against the launch workdir.
  - Cells:
    - `--include-directories <cfg.root>` → line;
    - another bundle via `~/…` or a relative path → line;
    - `a,<cfg.root>` comma form → line;
    - the output base → line;
    - only the driver's own grants → **no** line (guard).
  - Any value Do cannot classify prints the line (fail-closed).
- **Falsifiability:** C4 (`engine/scripts/run-verify.sh`) reverts this child's production hunks and keeps the test, on `$PDCA_VERIFY_BASE` = `main` folded with #1031 and sibling A's accepted result. A's reading makes `-s` + clean env confined, so with C reverted every widening cell is red (no line) and the driver-only guard is green both ways. The test reaches new symbols through `getattr`.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport)
- **Citation pin:** lines cited are on `main` @ `f475324`. #1031 and sibling A both edit `_builder_launch` / `_unconfined_why`, so Do locates each symbol by name and cites the line on the base it built on.
- **Reproduction:** on the base with sibling A folded, monkeypatch as in the fixture and advance a gemini command-mode builder from PLANNED with `-s --include-directories <cfg.root>`. No line is printed.
- **Scope (one logical fix) / out of scope:** reading operator `--include-directories` values over the composed argv (`leaf.argv` + role + mapped + `extra_argv`, `[families.gemini]` overrides included), resolving them as gemini-cli does, and feeding A's unconfined line when a value covers `cfg.root`, another bundle or the output base. Add a `docs/04-do.md` note on gemini's grant residuals: the bundle grant is kept, temp roots, and a planted workspace `.gemini/settings.json` (`context.includeDirectories`, `config.ts:718`) that is not read.
  - Reuse: the `--include-directories` resolution and its cells from #1032's `iteration-v4/patch.diff`.
  - **Out of scope:** the sandbox argv/env reading (sibling A); widening through gemini settings files (documented as a residual only); removing gemini's bundle grant; `TMPDIR` for gemini; reading any `.env`; `agy` / Antigravity (#1097); changing gemini-cli; `gates.py` (#909); a new ADR.
- **Cases:** grants none / `cfg.root` / another bundle / output base / the driver's own, crossed with spellings: space-separated / `=` / camel-case / comma list / repeated / `~` / `%userprofile%` / relative. Covered as listed in the success criterion.
- **External dependencies:** none (gemini-cli source reading is cited in #1032's `sources/rulings.md`; every gated test fakes the builder)
- **Test file:** `template/tests/test_builder_sandbox_gemini_include_dirs.py` (new)
- **Citations expected:** `path:line` on the base Do built on for every change, plus the gemini-cli file, v0.73.0 and lines for `config.ts:124`, `:469-476`, `:717-720` and `resolvePath.ts:10-26`.
- **Prior-art check (triage cycles):** inherited from #1032. No merged gemini `--include-directories` reading on `origin/main` @ `f475324`. #1096 is codex only and keeps gemini's grant.
- **Ordering note:** last gemini child of #977's family chain (#1029 → #1054 → #1031 → sibling A → this).
- **Surfaces:** data
- **Difficulty:** medium
- **Disposition hint:** likely-fix
- **Depends on:** child-1
<!-- pdca:end child-2 -->

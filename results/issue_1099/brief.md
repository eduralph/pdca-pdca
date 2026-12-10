# Brief — builder-sandbox-gemini-include-directories-widening

> Split child C of #1032 (Plan ruling 2026-12-09). The ruling is copied into this bundle as
> `sources/rulings.md`, and the gemini-cli files it cites are in `sources/gemini-cli-v0.73.0/`.
> **Sibling A is #1098** (`builder-sandbox-gemini-argv-and-launch-env`). This child builds on
> #1098's accepted gemini argv reading and its unconfined line.

- **Slug:** builder-sandbox-gemini-include-directories-widening
- **Defect / goal:** A builder-argv `--include-directories` can grant a gemini-cli Do builder the instance root, other bundles, or the output base beyond this Do's own output directory, and nothing reports it. gemini-cli reads the option as an array (`config.ts:469-476`, `type: 'array'`, `nargs: 1`, comma-separated via `coerceCommaSeparated`, `:124`). It resolves each value with `resolvePath` (`resolvePath.ts:10-26`: `~`, `~/…`, `~\…` on win32, `%userprofile%`, then platform `normalize`). Values are concatenated with settings' `context.includeDirectories` (`config.ts:717-720`). After sibling A, a gemini builder with `-s` and a clean env reads as confined even when such a grant is present.
- **Invariant to restore:** a gemini-cli builder reads as confined only if it is not granted anything beyond this Do. The driver's own grants (this bundle `d` and this Do's output directory `staging`, `_builder_launch`'s non-cwd-discovery return, `leaves.py:5739` on `f475324`: `[flag, str(d), flag, str(staging)]`) never count against it.
  - **"Covers" is defined by containment in the driver's grants, not by a list of bad targets.** An operator `--include-directories` value, once resolved, is harmless only if it equals or lies inside `d` or `staging`. Every other value prints the line. That includes:
    - `cfg.root` and any ancestor of it (`/`, `~`);
    - another bundle;
    - the output base itself and anything in it beyond `staging`;
    - the operator's own checkout or another lane's worktree;
    - `$HOME` and `/etc`.
  - This makes the result independent of how the fixture's temp `HOME` is laid out.
  - **The `cwd_discovery` gemini branch is out of scope** (`leaves.py:5716-5730`). It already reads as unconfined unconditionally, so Do does not extend the reading to it.
- **Success criterion:** In the gated suite, using sibling A's fixture (monkeypatched `leaves._invoke_leaf_resilient`, `driver.advance` from PLANNED in a lane, `HOME` at a temp dir), for a gemini-family command builder whose argv carries `-s` and whose environment is clean:
  - An operator-configured builder-argv `--include-directories` value prints exactly one stderr line per Do containing `ran unconfined` and `gemini` whenever its resolved path neither equals nor lies inside `d` or `staging` (the invariant's containment rule).
  - Values are read the way gemini-cli reads them:
    - comma-separated and repeated;
    - `--include-directories=<v>` and the camel-case `--includeDirectories`;
    - `~`, `~/` and `%userprofile%` expanded against the cell's `HOME`;
    - relative paths resolved against the launch workdir, provided Do cites the gemini-cli site that resolves them. `resolvePath` only expands and normalises. If Do cannot cite the site, every relative value is unclassifiable and prints the line;
    - empty comma elements (`a,,b`, `a, b`) are dropped and trimmed, as `coerceCommaSeparated` does (`config.ts:124-132`, `.trim()` then `.filter(Boolean)`). They are not unclassifiable.
  - Cells:
    - `--include-directories <cfg.root>` → line;
    - another bundle via `~/…` or a relative path → line;
    - `a,<cfg.root>` comma form → line;
    - the output base itself, and a sibling Do's output directory under it → line;
    - `~` alone (an ancestor of everything under the temp `HOME`) and `/` → line;
    - an unrelated absolute path (`/etc`) → line;
    - another lane's worktree, and the operator's non-worktree checkout → line;
    - only the driver's own grants, meaning a value equal to `d` or `staging` or a subdirectory of either, → **no** line (guard);
    - no operator `--include-directories` at all → **no** line (guard).
  - **Fail-closed cells.** A value Do cannot classify prints the line. Two cells cover it:
    - a trailing bare `--include-directories` with no value → line;
    - a value that starts with `-` → line.
  - **Docs cell.** A doc-presence test asserts that #1098's `### Where the gemini builder runs` section in `docs/04-do.md` now names `--include-directories`, `context.includeDirectories` and `.gemini/settings.json`. It is modelled on `test_docs_04_says_where_it_runs_and_what_still_holds` (`template/tests/test_builder_sandbox_claude.py:1986` on `f475324`).
- **Falsifiability:** C4 (`engine/scripts/run-verify.sh`) reverts this child's production hunks and keeps the test, on `$PDCA_VERIFY_BASE` = `main` folded with #1031 and sibling A's accepted result. A's reading makes `-s` + clean env confined, so with C reverted every widening cell and both fail-closed cells are red (no line). The driver-only and no-flag guards are green both ways. The test reaches new symbols through `getattr`.
  - **The base exists only once #1098 is accepted.** That is expected: #1098 is in an earlier wave (`Depends on: 1098`), and the wave fold hands this child #1098's accepted diff as `$PDCA_VERIFY_BASE`. If #1098 is not accepted, this child does not build. Do must not substitute `main`. On bare `main`, gemini is in `_SANDBOX_FAMILIES` (`leaves.py:3943`) and `_unconfined_why` returns `""` (`:4088-4094`), so the widening cells would be red for the wrong reason.
  - **Docs cell.** It is red with C reverted only if C4 counts `docs/04-do.md` as a production hunk. Otherwise it is green-only. Either result is acceptable, since the cell gates the note's presence and is not the repro.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport)
- **Citation pin:** lines cited are on `main` @ `f475324`. #1031 and sibling A both edit `_builder_launch` / `_unconfined_why`, so Do locates each symbol by name and cites the line on the base it built on.
- **Reproduction:** on the base with sibling A folded, monkeypatch as in the fixture and advance a gemini command-mode builder from PLANNED with `-s --include-directories <cfg.root>`. No line is printed.
- **Scope (one logical fix) / out of scope:** reading operator `--include-directories` values over the composed argv (`leaf.argv` + role + mapped + `extra_argv`, `[families.gemini]` overrides included), resolving them as gemini-cli does, and feeding A's unconfined line when a value is not contained in the driver's grants (`d`, `staging`).
  - Extend #1098's `docs/04-do.md` section `### Where the gemini builder runs` with gemini's grant residuals:
    - the bundle grant is kept;
    - temp roots;
    - a planted workspace `.gemini/settings.json` (`context.includeDirectories`, `config.ts:718`) that is not read.
  - The ruling places docs with the first or last slice, and this is the last. The docs cell gates the extension.
  - Only that existing section is edited; no new docs file.
  - Reuse: the `--include-directories` resolution and its cells from #1032's `iteration-v4/patch.diff`.
  - **Out of scope:** the sandbox argv/env reading (sibling A); widening through gemini settings files (documented as a residual only); removing gemini's bundle grant; `TMPDIR` for gemini; reading any `.env`; `agy` / Antigravity (#1097); changing gemini-cli; `gates.py` (#909); a new ADR.
- **Cases:**
  - grants: none / `cfg.root` / an ancestor (`~`, `/`) / another bundle / output base / a sibling output dir / another worktree / the operator checkout / unrelated (`/etc`) / the driver's own (`d`, `staging`, a subdirectory of either);
  - spellings: space-separated / `=` / camel-case / comma list / empty comma element / repeated / `~` / `%userprofile%` / relative;
  - unclassifiable: a trailing bare flag / a `-`-leading value.
  - All are covered as listed in the success criterion.
- **External dependencies:** none (gemini-cli source reading is in this bundle's sources/; every gated test fakes the builder)
- **Test file:** `template/tests/test_builder_sandbox_gemini_include_dirs.py` (new)
- **Citations expected:** `path:line` on the base Do built on for every change, plus the gemini-cli file, v0.73.0 and lines for `config.ts:124`, `:469-476`, `:717-720` and `resolvePath.ts:10-26`. Each cell's parsing assumption must be backed by a quoted gemini-cli/yargs source line in build-notes before that cell ships:
  - **Camel-case and `=`.** `config.ts` sets no `parserConfiguration` (re-checked in `sources/gemini-cli-v0.73.0/`), so yargs' default `camel-case-expansion: true` applies to `--includeDirectories`, and `--opt=v` is standard yargs. Do cites the yargs version gemini-cli v0.73.0 pins.
  - **`%userprofile%` on Linux.** Quote `resolvePath.ts` to show whether the expansion is platform-gated. If it is gated to win32, the Linux `%userprofile%` cell is instead a fail-closed or literal-relative cell, and build-notes say so.
  - **Relative resolution.** Cite the site that turns a relative include directory absolute (`resolvePath` does not; the `config.ts:717` comment says it is "based on the cwd"). If no site can be cited, apply the fail-closed rule from the criterion.
  - **A `-`-leading value.** State what yargs does with it under `nargs: 1`. The cell prints the line either way.
- **Prior-art check (triage cycles):** inherited from #1032. No merged gemini `--include-directories` reading on `origin/main` @ `f475324`. #1096 is codex only and keeps gemini's grant.
- **Ordering note:** last gemini child of #977's family chain (#1029 → #1054 → #1031 → #1098 → this).
  - #1029 and #1054 are merged on `main`.
  - #1031 (PR #1096, COMPLETE, unmerged) is declared explicitly in `Depends on` even though #1098 already depends on it, so the fold is unambiguous.
  - Drift rule as in #1098: if #1096 or #1098 is revised before this child is accepted, this child goes back through Do on the new fold. If they merge unchanged, publish rebases only.
- **Surfaces:** data
- **Difficulty:** medium
- **Disposition hint:** likely-fix
- **Depends on:** 1098, 1031

Plan-review response (2026-12-09, revision pass): every finding in `plan-advisory-plan-reviewer.md` is addressed in the brief.
1. **Sources.** The ruling and the gemini-cli files are copied into `sources/`.
2. **Sibling A and the base.**
   - Sibling A is named as #1098, and #1031 is declared in `Depends on`.
   - Building against a not-yet-accepted #1098 is the wave fold working as designed. The brief now says so, and forbids falling back to `main`.
3. **"Covers".** The invariant/criterion gap is closed by defining it as "not contained in `d`/`staging`". Cells were added for an ancestor (`~`, `/`), an unrelated path, another worktree, the operator checkout and a sibling output dir.
4. **Fail-closed.** It now has cells: a trailing bare flag and a `-`-leading value. `a,,b` is not unclassifiable, because `coerceCommaSeparated` drops empty elements (`config.ts:124-132`).
5. **Ancestor and own-grant semantics.** Both are pinned by the containment rule, which removes the dependence on the fixture's `HOME` layout.
6. **`cwd_discovery`.** That branch is stated out of scope.
7. **Docs.** The note now extends #1098's section and is gated by a doc-presence cell.
8. **Parsing claims.** Camel-case, `%userprofile%`, relative resolution and `-`-leading values each require a quoted source line in build-notes, with fail-closed fallbacks where a claim cannot be cited.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep driver-only launches from reporting operator widening — under a comma-bearing `TMPDIR`, the shipped no-operator test passes on the base but prints one warning with the patch because it splits the driver’s own grant paths into outside fragments (`template/src/pdca_harness/leaves.py:5930`, `template/src/pdca_harness/families.py:668`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:314`).; T3 Runtime — Confirm runtime on a representative host — the frozen render and driver runs failed on the same Claude publisher `PATH` mismatch, which passed here on base and head. Both local reruns instead failed on the installed `bwrap` ownership check, also red on the base (UID 65534 rather than 0). The frozen update checks passed, but the local snapshot has no release tag to repeat them (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_sandbox_install.py:1299`, `template/src/pdca_harness/leaves.py:663`).; T5 Judgment — Make the path assertion reliable for non-ASCII directories — the families-override test failed under an accented `TMPDIR` despite the correct warning because stderr JSON-escapes the path and the assertion expects literal characters (`template/src/pdca_harness/leaves.py:5978`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:301`).; `template/src/pdca_harness/leaves.py:5953`: `_gemini_widened` detects Windows with `os.name == "nt"` only. Sibling #1098's `_gemini_sandbox_env` in the same file also treats a Cygwin or MSYS2 Python as Windows when the environment has a `PATHEXT` (`leaves.py:6000-6009`): "which calls itself POSIX but launches a Windows binary". On such a host the new reader uses POSIX rules for a native win32 gemini-cli in three ways:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve the origin of each parsed grant and add a regression case — in the comma-path fixture, ending option parsing before the driver’s appended flags changed the warning count from one to zero even though the pinned yargs parser retained the operator’s grant. The exemption discards a matching value regardless of which argv tokens supplied it (`template/src/pdca_harness/families.py:530`, `template/src/pdca_harness/families.py:675`, `template/src/pdca_harness/leaves.py:216`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:421`).; T3 Runtime — Confirm the full runtime suite on a representative host — both frozen suites hit a Claude publisher PATH mismatch that passed locally on base and head. The local offline suite’s only failure was the installed `bwrap` trust check, also red on the base (UID 65534 rather than 0). Frozen update cases passed, but the local snapshot has no release tag to repeat them (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Resolve drive-less rooted Windows paths against Gemini’s launch drive before checking containment. On supported Python 3.11–3.12, they can reach realpath unqualified and be checked on the harness drive instead, so a cross-drive launch can incorrectly go unreported (`template/src/pdca_harness/leaves.py:6008`, `template/src/pdca_harness/leaves.py:6025`, `template/pyproject.toml.jinja:10`).; T3 Runtime — Confirm the full runtime suite on a representative host — the frozen suites hit a Claude publisher PATH mismatch, both local full reruns instead hit the installed bwrap ownership check (also red on the base), and update compatibility passed only in the tagged frozen run (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

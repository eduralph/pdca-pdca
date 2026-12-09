- **Slug:** builder-sandbox-gemini-argv-and-env-confinement
- **Defect / goal:** Nothing reads the gemini builder's confinement from its argv (`-s` / `--sandbox`).
  - **Measured on `main` @ `0304352`, which already holds #1029.** Line numbers are pre-#920; see "Citation pin".
    - Do's only reading is #1029's `_unconfined_why` (`template/src/pdca_harness/leaves.py:3363-3369`). It returns `""` for every family in `_SANDBOX_FAMILIES` (`:3218`, which includes gemini) whatever its argv says, so `_after_builder` (`:4055`) never prints a "ran unconfined" line for gemini.
    - The Check path takes gemini "at their WORD, argv unread … gemini gets no harness confinement (#982)" (`leaves.py:5437-5438`).
  - **The environment can also switch the sandbox off silently**, in two ways:
    - `GEMINI_SANDBOX` / `SANDBOX` inherited into the launch env. The driver's `env` is only an overlay (`PDCA_WORKTREE`, the output var, the `gh` shim `PATH`: `:4105`, `:4130`, `:4134`). `_invoke` lays it over the inherited process env (`_leaf_env`, `:590-597`; applied at `:773`), so both variables pass through.
    - A `.env` file that gemini-cli loads. A `.env` can sit in the lane, left by an earlier builder: a reused lane is cleaned with `clean -ffdq` and no `-x` (`template/src/pdca_harness/worktree.py:410`), so an ignored `.env` survives into the next bundle's Do. It can also sit in an ancestor of the lane (the lane is a sibling of the primary checkout, `_wt_dir`, `worktree.py:134-142`) or in `$HOME`.
  - This is the v5 hole the human named at #977's split: "GEMINI_SANDBOX / SANDBOX env and a planted .env in the lane switching the sandbox off".
  - **Goal.** Gemini reads as confined only when its argv turns the sandbox on AND nothing in its environment or in any `.env` it loads can turn it off.
- **Success criterion:** In the gated suite, with a faked builder.
  - **The fixture is restated here** so the brief does not strand on another child's: `leaves._invoke_leaf_resilient` is monkeypatched to record `workdir`, `extra_argv`, `env`, `drop_env` (from its `**kw`, default `()`) and a call count. `driver.advance` runs from PLANNED in a lane, with `HOME` pointed at a temp dir.
  - **"The effective env"** is `leaves._leaf_env(recorded env, recorded drop_env)` (`leaves.py:590`, on `main`), evaluated under the cell's `os.environ`. It is exactly what `_invoke` would start the child with, before `_with_sandbox_bin` adjusts `PATH`. Env assertions are made on it, never on the overlay alone.
  - **"The unconfined line"** means exactly one stderr line per Do containing `ran unconfined` and `gemini`. That is `_after_builder`'s line; #1054's brief makes those two substrings a contract, and the test matches on them only.

  For a gemini-family command builder:
  - **Source check (evidence, not a branch point).** Before coding, Do reads gemini-cli's `sandboxConfig.ts` (`getSandboxCommand`) and its `loadEnvironment` / `findEnvFile`. Do records in build-notes the precedence of argv, process env and `.env`, the exact `.env` search order, and which values of `GEMINI_SANDBOX` enable a sandbox, citing the file, the repo revision and the lines.
    - The expected behaviour below does NOT depend on what the check finds: it is fail-closed under either precedence.
    - If the source shows a channel or a `.env` location this brief does not cover, Do records it in build-notes as a NEEDS-HUMAN item. Do neither changes the cells nor adds guard code for it.
  - **Argv.** Confinement is read from `-s` / `--sandbox` (and `--sandbox=<value>` if the source accepts it). It is read over the same composed argv as #1031: what `_invoke` would launch (`:757-761`, `:800-803`), `[families.gemini]` overrides included. An argv without it, or one that turns it off, prints the unconfined line. With `-s` and a clean environment, no line is printed.
  - **Environment: pinned, not trusted.** These cells all use an argv that carries `-s`, so a red is caused by the environment and not by the missing argv check.
    - The effective env has `GEMINI_SANDBOX=true`, unless the inherited value is already one the source shows enables a sandbox (e.g. `docker`, `podman`, `sandbox-exec`), which is kept. The effective env never has `SANDBOX`. An overlay can override a key but cannot remove one, so that takes `drop_env`.
    - `GEMINI_SANDBOX=false` in `os.environ` → the effective env has `GEMINI_SANDBOX=true`. No line.
    - `SANDBOX=1` in `os.environ` → the effective env has no `SANDBOX`. No line.
    - `GEMINI_SANDBOX=docker` in `os.environ` → the effective env keeps `docker`. No line. This is a guard.
  - **`.env` files: detected, always.** Any `.env` in the search set that names `GEMINI_SANDBOX` or `SANDBOX` prints the unconfined line, whether or not the pin would win. The pin is defence in depth, and the line is the guarantee.
    - The search set is fixed by this brief:
      - the lane's `.gemini/.env` and `.env`;
      - the same two names in every ancestor of the lane, up to `/`;
      - `$HOME/.gemini/.env` and `$HOME/.env`.
    - One cell each: a lane `.env`, a lane `.gemini/.env`, an ancestor `.env` (in the lane's parent directory), and a `$HOME/.env`, each holding `GEMINI_SANDBOX=false`.
    - A `.env` that names neither key prints no line.
  - **Operator argv widening.** A builder-argv `--include-directories` value (operator-configured, not the driver's own grants) prints the unconfined line when it covers any of:
    - `cfg.root`;
    - a bundle other than this Do's own;
    - the output base `<instance>.pdca-do` beyond this Do's own output directory.

    The driver's own grants are not counted: this bundle (the shared grant, `leaves.py:4129` on `0304352`, which #1031 makes skip codex) and this Do's output directory (`:4104`). Cells: `--include-directories <cfg.root>`, and the driver-only grants (no line).
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport. #1029 is merged on `main`; the other prerequisites fold in through `$PDCA_VERIFY_BASE`)
- **Citation pin:** every `leaves.py` / `worktree.py` line here is on `main` @ `0304352`, pre-#920. Do builds on the folded base (`main` + #920 + #1052 + #1053 + #1054 + #1031). #920, #1054 and #1031 all rewrite the launch block, #920 adds several hundred lines before it, and #1052 rewrites the lane reset in `worktree.py`. Do locates each cited symbol by name and cites the line on the base it actually built on.
- **Provenance (thread):** this bundle has no `notes.json`, and #977's tracker thread has no comments. The human's ruling at #977's v5 sign-off (`/home/eddie/development/pdca-harness/pdca-pdca/results/issue_977/iteration-v5/SUMMARY.md:235`, 2026-12-03) reads, for this child: "gemini child: -s confinement. v5 hole: GEMINI_SANDBOX / SANDBOX env and a planted .env in the lane switching the sandbox off. Verify against gemini-cli source first." The strict family chain is in `…/issue_977/split-proposal.md:57-71`. Re-checked at Plan on 2026-12-06.
- **Reproduction:** In `template/` on `main` @ `0304352`, monkeypatch `leaves._invoke_leaf_resilient` and advance a gemini command-mode builder from PLANNED.
  1. With `-s` in the builder argv and `GEMINI_SANDBOX=false` / `SANDBOX=1` in `os.environ`, the overlay carries neither key and `drop_env` is empty. So the effective env still holds `GEMINI_SANDBOX=false` / `SANDBOX=1`. That is the env half; the cell is red on the effective env, not on a missing line.
  2. With `-s` in the argv and a lane `.env` holding `GEMINI_SANDBOX=false`, it launches with no line.
  3. Without `-s`, it launches with no line. That is the argv half.
- **Scope (one logical fix) / out of scope:**
  - **In scope:**
    - gemini argv confinement, including operator `--include-directories` widening;
    - launch-env handling of `GEMINI_SANDBOX` / `SANDBOX` (overlay + `drop_env`);
    - the `.env` guard over the fixed search set above;
    - any gemini profile fields in `families.py`. Their validation follows the new-key rule #1031 ships (its brief: `ValueError` from `resolve`, `families: [families.<name>] <key> must be a list of strings, got <type>`). If #1031's accepted shape differs, Do follows what #1031 shipped and says so in build-notes;
    - a `docs/04-do.md` note on gemini's confinement and its residuals. The residuals are the bundle grant kept below; shared temp roots (gemini gets no `TMPDIR` change); lane-cleaning without `-x`; and any channel the source check records.
  - **Reuse:** the gemini parts of `/home/eddie/development/pdca-harness/pdca-pdca/results/issue_977/iteration-v5/patch.diff` (an absolute instance path, read-only reference, not in the target checkout). v5 read `-s`, but an inherited `GEMINI_SANDBOX` / `SANDBOX` or a planted `.env` could switch the sandbox off while it still read as confined. Close that hole with the pin and the `.env` guard above.
  - **Out of scope:**
    - #1029's base work;
    - claude (#1054) and codex (#1031);
    - **removing gemini's bundle grant** (`leaves.py:4129` on `0304352`). Gemini's container sandbox may see only its mounted dirs, so dropping the grant first needs another way to deliver the brief. That is a follow-up issue, and docs 04 names it as a residual;
    - **`TMPDIR` / temp roots for gemini.** They are not part of the human's gemini ruling. Residual in docs 04;
    - **adding `-x` to the lane `clean` at `worktree.py:410`.** The lane is a warm checkout cache by design (#296; `pdca.toml` `[driver]` comment, "the lane is a warm checkout cache"), and `-x` would wipe ignored build caches for every family. It would also not reach an ancestor or `$HOME` `.env`, which the guard covers. Detection replaces it;
    - guarding any `.env` location outside the fixed search set;
    - changing gemini-cli itself;
    - `gates.py` (#909);
    - #920;
    - a new ADR.
- **External dependencies:** none (the gemini-cli source check is a reading task cited in build-notes; every gated test fakes the builder)
- **Test file:** `template/tests/test_builder_sandbox_gemini.py` (new)
- **Difficulty:** medium
- **Falsifiability:** The gating C4 gate (`engine/scripts/run-verify.sh`) reverts only the production hunks and keeps the test. It runs on `$PDCA_VERIFY_BASE`, the folded result of the earlier waves: `main` (with #1029) + #920 + #1052 + #1053 + #1054 + #1031. The test imports only modules on `main` (`_leaf_env` included) and reaches new symbols through `getattr`. With the production change reverted, these cells are red with an AssertionError:
  - the argv cells: gemini's `_unconfined_why` is `""`, so no line;
  - the `GEMINI_SANDBOX=false` cell: the overlay does not set the key, so the effective env keeps `false`;
  - the `SANDBOX=1` cell: `drop_env` is empty, so the effective env keeps `SANDBOX=1`;
  - the `.env` cells (lane, `.gemini/`, ancestor, `$HOME`): no line;
  - the `--include-directories <cfg.root>` cell: no line.

  The `docker`-kept and driver-only-grant cells are green before and after; they are guards. Every red is decided by this brief, not by the source check's outcome.
- **Citations expected:** Do must cite `path:line` on the base it built on for every change (see "Citation pin"), plus the gemini-cli file, revision and lines checked for precedence and the `.env` search order. Peers, on `0304352`:
  - the gemini profile (`families.py:123-127`);
  - `_leaf_env` / `_inherited_env` (`leaves.py:584-597`) and `_invoke`'s `drop_env` (`:713`, `:773`), for the env pin;
  - `_unconfined_why` (`:3363`) and `_after_builder` (`:4055`), which the reading feeds;
  - the Check path's "taken at their WORD" note (`:5437-5438`), for contrast: the Check path is not changed here;
  - the shared bundle grant kept for gemini (`:4129`) and the output-dir grant (`:4104`).
- **Depends on:** 1029, 1031
- **Conflicts with:** 1054
- **Ordering note:** Wave 4 of the #977 split (child-1 = #1029 base, child-2 = #1030 claude, child-3 = #1031 codex, child-4 = this).
  - #1029 is merged on `main` (`0304352`). The edge is kept for the record.
  - It is ordered after #1031 because both rewrite the shared non-claude launch branch (`leaves.py:4118-4129` on `0304352`), where #1031 makes the bundle grant codex-only. They also both edit `families.py`, where #1031 adds the new-key validation this child reuses. That is the human-confirmed strict chain (`split-proposal.md:57-71`).
  - #1030 was split on 2026-12-06. Its claude child #1054 (which depends on #920, #1052 and #1053) precedes #1031, so it precedes this child transitively, and all of them are in the verify base. #1054 stays in `Conflicts with` (same launch block), explicitly, though `1031 → 1054` already implies the order.
  - No `Stacks on`: `Depends on` subsumes it.

Plan-review response (1st pass): (1) provenance now points at the parent bundle; (2) the `.env` guard now covers the lane's `.gemini/.env`, ancestors and `$HOME`, one cell each, and `-x` is declined with its reason (warm-cache design, and it would not cover ancestor/home); (3) the precedence question is settled now (pin the env and always flag `.env`), so every cell's expectation is fixed before Do, and the source check is evidence only; (4) `TMPDIR` and the bundle-grant removal are moved out of scope as residuals, and the `--include-directories` check is narrowed to operator argv with the driver's own grants excluded; (5) the dependency fields are de-duplicated, child-N is mapped to ids, and `Depends on` replaces `Stacks on`; (6) the Reuse path is now absolute and the v5 hole is described; (7) the repro and the env cells now carry `-s`, so the env reds are caused by the env.

Plan-review response (2nd pass): (1) and (2): the env cells now assert on the effective env, `_leaf_env(env, drop_env)` with `drop_env` recorded. So `SANDBOX=1` is red on revert (empty `drop_env`), and the `GEMINI_SANDBOX=false` red is restated by its real cause (the overlay does not set the key), with a `docker` guard; (3) every citation is re-pinned to `main` @ `0304352`, pre-#920, with symbol-based re-citing on the folded base; (4) the verify base is now the real chain (`main` + #920 + #1052 + #1053 + #1054 + #1031), with no #1030. The dependency on #1031's validation shape is resolved: follow what #1031 ships; (5) the search set is fixed, and a newly found location is record-only (NEEDS-HUMAN, no code), so no guard code goes without a cell; (6) the ruling is now quoted verbatim, with its location.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the warning honor valid dotenv syntax and add a regression case — the pinned dotenv parser recognized a BOM-prefixed assignment with a benign enabling value, but the harness scanner reported no key. The current location tests use plain UTF-8 only (`template/src/pdca_harness/leaves.py:5922`, `template/src/pdca_harness/leaves.py:6017`, `template/tests/test_builder_sandbox_gemini.py:265`). [Pinned dotenv parser](https://github.com/motdotla/dotenv/blob/v17.1.0/lib/main.js#L36-L49); T3 Runtime — Decide whether to require a clean broader rerun on a representative host — both frozen reds trace to an unchanged Claude publisher PATH mismatch, while the local rendered and offline suites each failed only on the host’s untrusted installed bwrap copy. Neither failure implicates the Gemini patch (`gate-logs/T3-suite.log:2107`, `gate-logs/T3-suite.log:5915`, `template/tests/test_leaf_sandbox_install.py:1299`).; `template/src/pdca_harness/leaves.py:5922`: an adversarial `.env` can get past the `.env` guard by changing the whitespace around the key. `_DOTENV_SANDBOX_KEY` allows only `[ \t]` before the key, after `export` and before `=`/`:`. dotenv's `LINE` regex uses JS `\s` in all three places, and JS `\s` also matches `\v`, `\f`, NBSP and a BOM (`﻿`). I checked this against node: `"﻿SANDBOX=1"`, `"\vSANDBOX=1"`, `"\fSANDBOX=1"` and `" SANDBOX=1"` all parse as key `SANDBOX` under dotenv's regex. The patch's regex matches none of them.. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Match Gemini's directory resolution before checking protected roots and add a conformance regression — a benign home-relative spelling resolved under home in the pinned CLI helper but stayed relative with Python's expansion, so an effective widening can go unreported (`template/src/pdca_harness/leaves.py:5982–5989`, `template/tests/test_builder_sandbox_gemini.py:418–428`).; T3 Runtime — Decide whether to require a clean broader rerun on a release-tagged host — both frozen reds are in the unchanged Claude publisher PATH check, while both local suites failed on the host's untrusted installed bwrap copy (`gate-logs/T3-suite.log:2105–2135`, `gate-logs/T3-suite.log:5914–5938`, `template/tests/test_leaf_sandbox_install.py:1299`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep the warning quiet when a valid dotenv file sets neither sandbox key. A lowercase variable produced a false `ran unconfined` warning in a Linux Do, where the variable is distinct from the sandbox setting, and the negative test misses it (`template/src/pdca_harness/leaves.py:5930`, `template/src/pdca_harness/leaves.py:6063`, `template/tests/test_builder_sandbox_gemini.py:417`).; T3 Runtime — Decide whether to require a clean broader rerun on a release-tagged host. Both frozen reds are in the unchanged Claude publisher PATH assertion, while the local rendered and offline runs fail on the host's installed bwrap copy, which also fails without this patch (`gate-logs/T3-suite.log:2105`, `gate-logs/T3-suite.log:5912`, `template/tests/test_leaf_sandbox_install.py:1299`).; `template/src/pdca_harness/leaves.py:5960-5962`: the env pin checks only `on` and ignores `_off`. So an argv that has `-s` and also turns the sandbox off still gets `GEMINI_SANDBOX=true` in its launch env. Examples: `-s --no-sandbox`, `-s --no-s`, `-s -s5`, or a `[families.gemini]` `effort_argv = ["--no-sandbox"]` over a `-s` argv. By the patch's own reading, gemini-cli lets `GEMINI_SANDBOX` override its argv (docs/04-do.md, "lets `GEMINI_SANDBOX` override what its argv says"), so the driver silently overrides the operator's explicit `--no-sandbox`. Two consequences:. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Oversized: the human judges the full outcome at 150K+ of production logic, and the 4th build attempt (70K patch, 3 rounds spent) shows the wrong slicing rather than a rebuildable implementation. Each review round found new bugs in a different sub-surface (dotenv parsing, directory-path resolution, env pin), so another iterate-do won't converge. Re-plan as a split (pdca split 1032), along the seams in sizing.json: - A: read -s/--sandbox over the composed argv, plus the launch-env pin (GEMINI_SANDBOX forced on, docker etc. kept, SANDBOX dropped via drop_env), asserted on _leaf_env's effective env. Respect an explicit --no-sandbox. Handle case-insensitive env names on Windows-like hosts in the pin and drop too. - B: .env detection over the fixed search set (lane, lane .gemini, ancestors, $HOME), with its own parser-conformance cells (BOM/whitespace, key case only where the child really ignores case). - C: operator --include-directories widening check, following the pinned gemini-cli/yargs parsing (quoted equals-form, --includeDirectories camel case, Windows/home-relative paths). Docs land with the first or last slice. Fix the stale brief items listed in section 6 in the child briefs: path:line citations, the dependency picture (#1030/#1054 vs the verify base, #1031 still PLANNED), the search-set contradiction, and copying the #977 ruling into sources/.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Oversized: the human judges the full outcome at 150K+ of production logic, and the 4th build attempt (70K patch, 3 rounds spent) shows the wrong slicing rather than a rebuildable implementation. Each review round found new bugs in a different sub-surface (dotenv parsing, directory-path resolution, env pin), so another iterate-do won't converge.
  Re-plan as a split (pdca split 1032), along the seams in sizing.json:
  - A: read -s/--sandbox over the composed argv, plus the launch-env pin (GEMINI_SANDBOX forced on, docker etc. kept, SANDBOX dropped via drop_env), asserted on _leaf_env's effective env. Respect an explicit --no-sandbox. Handle case-insensitive env names on Windows-like hosts in the pin and drop too.
  - B: .env detection over the fixed search set (lane, lane .gemini, ancestors, $HOME), with its own parser-conformance cells (BOM/whitespace, key case only where the child really ignores case).
  - C: operator --include-directories widening check, following the pinned gemini-cli/yargs parsing (quoted equals-form, --includeDirectories camel case, Windows/home-relative paths).
  Docs land with the first or last slice. Fix the stale brief items listed in section 6 in the child briefs: path:line citations, the dependency picture (#1030/#1054 vs the verify base, #1031 still PLANNED), the search-set contradiction, and copying the #977 ruling into sources/.
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

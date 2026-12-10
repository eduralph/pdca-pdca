# Brief — builder-sandbox-gemini-argv-and-launch-env

> Split child A of #1032 (Plan ruling 2026-12-09: "go with A, we don't want to parse the .env
> file"). The ruling is copied into this bundle as `sources/rulings.md`, and the gemini-cli
> files it cites are in `sources/gemini-cli-v0.73.0/` (see its README for what was re-checked).
> Sibling C (#1099, `--include-directories` widening) builds on this child's accepted result.

- **Slug:** builder-sandbox-gemini-argv-and-launch-env
- **Defect / goal:** A gemini-cli Do builder reads as confined no matter what its argv and environment say, and the environment channels that switch its sandbox off are left open.
  - Measured on `main` @ `f475324`: `_unconfined_why` (`template/src/pdca_harness/leaves.py:4088-4094`) returns `""` for every family in `_SANDBOX_FAMILIES` (`:3943`, which includes gemini). It never reads argv, so `_after_builder` (`:5743`, line at `:5755`) never prints "ran unconfined" for a gemini builder, with or without `-s`.
  - The builder `env` is an overlay (`:5967-5975`) laid over the whole inherited env by `_leaf_env` (`:591-598`, applied at `:787`). `drop_env` is never passed for the builder (`:6108-6116`).
  - gemini-cli v0.73.0 (`sources/rulings.md` of #1032, "gemini-cli source facts"):
    - a non-empty `SANDBOX` skips the sandbox regardless of argv (`gemini.tsx:706`, `sandboxConfig.ts:47-49`);
    - under `-s`, `loadCliConfig` sets `GEMINI_SANDBOX='true'` (`config.ts:680-682`), but only from that revision on;
    - a `.env` (`findEnvFile`, `settings.ts:618-656`, which searches the lane, its ancestors and `$HOME`) sets a key only when the process env lacks it. The test is a presence test, verbatim `if (!Object.hasOwn(process.env, key))` (`settings.ts:789`, re-checked in `sources/gemini-cli-v0.73.0/`). A present-but-empty key therefore blocks the `.env` value, and a dropped key lets the `.env` fill it. A reused lane keeps an ignored `.env` (`worktree.py:1161-1163`, clean with no `-x`).
- **Invariant to restore:** under gemini-cli v0.73.0's rules as cited in this brief, a gemini-cli builder reads as confined **only** when the process gemini-cli starts would actually run its sandbox. Under those rules, neither the inherited environment nor any `.env` gemini-cli loads, wherever it is, can talk that process out of its sandbox. Production code reads no `.env` file. The `.env` channel is closed because the effective env holds the sandbox keys, and the presence rule (`settings.ts:789`) then leaves every `.env` without effect on them. Behaviour of other gemini-cli versions is a documented residual and is not asserted.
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
    - on a faked case-insensitive host, lower-case `sandbox=1` / `gemini_sandbox=false` are handled like the upper-case keys: the effective env holds no key whose `casefold()` is `sandbox` with a non-empty value, and every key whose `casefold()` is `gemini_sandbox` reads as enabling.
      - **The seam is named, not invented.** A Windows-like host is detected the way `_publisher_gits` (`leaves.py:9782-9806` on `f475324`) detects one: the environment carries a `PATHEXT`, or `os.name == "nt"`. That covers a Cygwin/MSYS2 Python that calls itself POSIX but launches a Windows binary.
      - The test fakes the host the way that peer's tests do, by putting a Windows `PATHEXT` into the cell's `os.environ` on the POSIX CI host. It patches no `sys.platform` and no new predicate.
      - A control cell runs with the same lower-case keys and **no** `PATHEXT`, and the keys are left alone. This guard is green both ways and shows that the case-insensitive cell is decided by the seam.
- **Falsifiability:** C4 (`engine/scripts/run-verify.sh`) reverts the production hunks and keeps the test, on `$PDCA_VERIFY_BASE` = `main` (with #1029, #1054) folded with #1031 (PR #1096). The test imports only `_leaf_env` and `driver.advance` and reaches new symbols through `getattr`. With production reverted:
  - the argv **off/absent** cells are red (no line), and so is the explicit-off cell;
  - the argv **on** cells (`-s`, `--sandbox`, `--sandbox=true`, off-then-on, clean env, expecting no line) are **guards, green both ways**. A reverted `_unconfined_why` returns `""` for gemini and prints nothing. C4 reporting them green-only is expected and does not contradict this plan;
  - the env cells are red (nothing is dropped or set, so gemini-cli reads `SANDBOX=1` / `GEMINI_SANDBOX=false`, or the `.env` value because the key is absent). The `PATHEXT` case-insensitive cell is red the same way;
  - the `docker` guard and the no-`PATHEXT` lower-case control stay green.
  - A fix that only **drops** `SANDBOX` leaves the `.env SANDBOX=1` cell red. Under the presence rule the dropped key is filled from the `.env`. So the gate itself rejects a drop-only mechanism. The #1032 ruling says "SANDBOX dropped via drop_env", but `settings.ts:789` overrides that wording, so the key must be held present and falsy.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport). #1029 and #1054 are merged; #1031 folds in through `$PDCA_VERIFY_BASE`.
- **Citation pin:** lines are on `main` @ `f475324`. #1031 rewrites `_builder_launch` (`:5657-5740`) and `families.py`, so Do locates each symbol by name and cites the line on the base it built on.
  - **Drift rule.** If #1096 is revised (new commits) before this child is accepted, the fold changes, and this child goes back through Do (iterate-do) on the new `$PDCA_VERIFY_BASE`. If #1096 merges unchanged, publish rebases onto `main` and nothing else is needed. The citations then hold on the merged commit because it carries the same tree.
- **Reproduction:** in `template/` on `main` @ `f475324`, monkeypatch as in the fixture and advance a gemini command-mode builder from PLANNED.
  1. Without `-s`, it launches with no line.
  2. With `-s` and `SANDBOX=1` in `os.environ`, `drop_env` is empty and the overlay has no `SANDBOX`, so the effective env still holds `SANDBOX=1`. No line.
- **Scope (one logical fix) / out of scope:** the gemini argv reading in `_unconfined_why` / `_after_builder`, and the builder launch environment's sandbox keys (drop and/or set, as gemini-cli reads them, case-insensitive host included). Do picks the mechanism and prefers cause-removal over guards (`docs/principles.md` §3.1, §3.3). Fail-closed: any argv spelling Do cannot classify prints the line, and nothing the driver sets in the env ever overrides an argv that turns the sandbox off.
  - Also in scope:
    - `families.py`: add **no** new gemini profile field unless the argv reader cannot be written without one. If one is unavoidable, it goes through #1031's existing validator unchanged; Do adds no validation code.
    - A `docs/04-do.md` section, `### Where the gemini builder runs`, covering gemini's sandbox switch and its residuals:
      - lane cleaning without `-x`;
      - the version pin on gemini-cli's presence rule (`settings.ts:789`) and on `config.ts:680-682`;
      - an unverified Windows residual: whether a native Windows launch keeps an empty-valued `SANDBOX` (there is no native Windows run, the same as the `_publisher_gits` residual).
    - The ruling places docs "with the first or last slice". This is the first slice, and it carries the section.
    - The section is gated by a doc-presence test in the test file, modelled on `test_docs_04_says_where_it_runs_and_what_still_holds` (`template/tests/test_builder_sandbox_claude.py:1986` on `f475324`). It asserts the heading plus `ran unconfined`, `SANDBOX`, `GEMINI_SANDBOX`, `--no-sandbox` and `v0.73.0`.
  - Reuse: the argv-reading and launch-env parts of #1032's `iteration-v4/patch.diff`. **Not** its `.env` scanner (`_dotenv_sandbox_key` and its search set).
  - **Out of scope:** `--include-directories` widening (sibling C); reading or parsing any `.env` file in production; gemini settings-file widening; removing gemini's bundle grant; `TMPDIR` for gemini; adding `-x` to the lane `clean`; the Check-path "taken at their WORD" note (`leaves.py:7421-7423`, #982); `agy` / Antigravity (#1097); changing gemini-cli; `gates.py` (#909); a new ADR.
- **Cases:** argv on / off / absent / on-then-off / off-then-on; `SANDBOX` unset / in `os.environ` / via `.env` / both; `GEMINI_SANDBOX` unset / off in `os.environ` / off via `.env` / an enabling backend name; env-name case exact / other case on a case-insensitive host. Covered as listed in the success criterion.
- **External dependencies:** none (gemini-cli source reading is in this bundle's sources/ and re-checked in build-notes; every gated test fakes the builder)
  - The gated suite proves that the driver's env and argv agree with gemini-cli v0.73.0's cited rules. It does not prove what a real gemini-cli does.
  - A live check is optional and non-gated: with gemini-cli 0.73.0 installed, launch `gemini -s` from a lane that holds `.env SANDBOX=1` under the driver's effective env, and record in build-notes whether it entered the sandbox. If gemini-cli is absent, Do says so; it never substitutes a code-read for this check.
- **Test file:** `template/tests/test_builder_sandbox_gemini.py` (new)
- **Citations expected:** `path:line` on the base Do built on for every change, plus the gemini-cli file, v0.73.0 and lines for every gemini-cli rule relied on. Do confirms two things from source and records both in build-notes:
  - **The loader side.** Quote `settings.ts:789` verbatim and state that it is a presence test (`Object.hasOwn`), not a truthiness test. It is already re-checked in `sources/gemini-cli-v0.73.0/`, and Do re-quotes it from the tag.
  - **The reader side.** No gemini-cli read of `SANDBOX` treats a present-but-empty value as set. A partial scan found only truthiness checks: `index.ts:60`, `gemini.tsx:706`, `sandboxConfig.ts:47`, `storage.ts:86`.
  - **The sandboxed child.** The driver's `SANDBOX=""` does not reach the re-launched child, because gemini-cli sets the child's own value. Seatbelt prefixes `SANDBOX=sandbox-exec` (`packages/cli/src/utils/sandbox.ts:381`), and docker/podman pass `--env SANDBOX=${containerName}` (`:983`, `:1404`). Do cites these and states in build-notes that the child therefore sees a truthy `SANDBOX` and does not re-launch.
  - A forced `GEMINI_SANDBOX=true` reaching the child is harmless, because the child is skipped on its truthy `SANDBOX` first (`gemini.tsx:706`).
  - This is a non-gated reasoning check, and the gated suite does not model it. Peers: `_leaf_env` / `_inherited_env` (`leaves.py:585-598`), `_invoke`'s `drop_env` (`:714`, `:787`), `_unconfined_why` (`:4088`), `_after_builder` (`:5743`), the builder call (`:6108-6116`), the env overlay (`:5967-5975`), the gemini profile (`families.py:125-129`).
- **Prior-art check (triage cycles):** inherited from #1032. No merged `GEMINI_SANDBOX` work on `origin/main` @ `f475324`. #1088 (closed) and #1096 (open, codex only) do not touch gemini env/argv.
- **Depends on:** 1031
- **Ordering note:** builds on #1031 (PR #1096, COMPLETE, not yet merged) through `$PDCA_VERIFY_BASE`: both rewrite `_builder_launch`'s non-claude branch and edit `families.py`. `1031` was added to `Depends on` at Plan after the split was accepted, because the split parser accepts only sibling labels there. #1029 and #1054 are merged on `main`. Sibling #1099 (C) depends on this child.
- **Surfaces:** data
- **Difficulty:** medium
- **Disposition hint:** likely-fix

Plan-review response (2026-12-09, revision pass): every finding in `plan-advisory-plan-reviewer.md` is addressed in the brief.
1. **Sources.** The ruling and the three gemini-cli files are copied into `sources/`.
2. **The `.env` loader.** `settings.ts:789` was checked: it is `Object.hasOwn`, a presence test. The brief now states this, requires present-and-falsy `SANDBOX` rather than drop-only, and notes that the gate rejects a drop-only fix.
3. **Invariant.** The invariant is now scoped to v0.73.0's cited rules, and an optional live check was added.
4. **Argv on-cells.** These are listed as green-both-ways guards.
5. **Case-insensitive seam.** The seam is the `PATHEXT` detection that `_publisher_gits` already uses, with a no-`PATHEXT` control cell.
6. **`families.py` and docs.**
   - The `families.py` field is cut to "only if unavoidable, no new validation".
   - The docs section stays, because the ruling puts docs in the first slice, and a doc-presence test now gates it.
   - The case-insensitive handling stays in scope, because the ruling requires it, and it is narrowed to the existing seam.
7. **Drift rule.** Added for #1096: revised before accept means iterate-do; merged unchanged means rebase only.
8. **Sandboxed child's `SANDBOX`.** This is cited (`sandbox.ts:381/983/1404`), and Do is asked to confirm it.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the argv screen respect explicit off spellings accepted by the pinned CLI. Real v0.73.0 parsed `-s ---sandbox=false` as off, but the driver classified it as confined and its forced environment made the CLI select Docker (`template/src/pdca_harness/families.py:487`, `template/src/pdca_harness/leaves.py:5925`).; T3 Runtime — Confirm broad-suite parity on a clean runner. The frozen Claude publisher `PATH` mismatch did not recur before or after the fix, while both local suites failed on a host `bwrap` trust check that also failed on the base (`gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`).; `template/src/pdca_harness/families.py:466` / `:486-492`: `gemini_argv_unconfined` reads every word of the spawned argv as a gemini-cli option, starting at `argv[0]`. It does not find where gemini-cli's own arguments begin. A launcher or wrapper in `[leaves.builder] argv` with a short `-s` of its own therefore reads as "sandbox on". Two examples:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Distinguish option values from subcommands so valid sandbox-on launches still get both environment protections — the driver warned and left both keys unset for `-s --prompt models`, while Gemini v0.73.0 started Docker with that prompt under the intended environment (`template/src/pdca_harness/families.py:527`, `template/src/pdca_harness/leaves.py:5927`).; T3 Runtime — Require a clean render/update and offline CI run before calling broad parity verified — frozen runs failed on a Claude publisher `PATH` mismatch that passed here on both base and patch, while local suites hit the same host `bwrap` trust failure on both, and the snapshot has no release tag for update compatibility (`gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:248`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Check never ran on attempt 3: the builder's `clean-ci-runner` dependency is #1066 (the publisher git-check test fails on hosts with sandbox-bin installed, because SANDBOX_BIN_DIR is prepended for the claude leaf but not for the check). It is not a fault of this patch. Rebuild on the current base (#1096 is merged, so plain main) so the full Check (reviewer + gates) runs. If T3 still shows that single publisher-PATH failure, it is #1066 and host-dependent, not this patch. Do not re-declare it as a dependency. Keep attempt 3's approach: the gemini argv reader plus the SANDBOX='' / GEMINI_SANDBOX=true holds. The reviewer must examine iteration 3's new argv-reading rules (option values vs subcommands, the `help` rules, launcher/argv[0] handling), which no independent review has seen. Scope stays two keys (SANDBOX, GEMINI_SANDBOX), per sign-off 2026-12-09. GEMINI_SANDBOX_IMAGE, SANDBOX_FLAGS, SANDBOX_MOUNTS and SEATBELT_PROFILE remain documented residuals in docs/04-do.md, not build work.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Check never ran on attempt 3: the builder's `clean-ci-runner` dependency is #1066 (the publisher git-check test fails on hosts with sandbox-bin installed, because SANDBOX_BIN_DIR is prepended for the claude leaf but not for the check). It is not a fault of this patch. Rebuild on the current base (#1096 is merged, so plain main) so the full Check (reviewer + gates) runs. If T3 still shows that single publisher-PATH failure, it is #1066 and host-dependent, not this patch. Do not re-declare it as a dependency.
  Keep attempt 3's approach: the gemini argv reader plus the SANDBOX='' / GEMINI_SANDBOX=true holds. The reviewer must examine iteration 3's new argv-reading rules (option values vs subcommands, the `help` rules, launcher/argv[0] handling), which no independent review has seen.
  Scope stays two keys (SANDBOX, GEMINI_SANDBOX), per sign-off 2026-12-09. GEMINI_SANDBOX_IMAGE, SANDBOX_FLAGS, SANDBOX_MOUNTS and SEATBELT_PROFILE remain documented residuals in docs/04-do.md, not build work.
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

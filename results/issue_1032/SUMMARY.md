# Result — issue 1032 / builder-sandbox-gemini-argv-and-env-confinement

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A gemini-cli Do builder reads as confined whatever its argv and environment say, and the channels that switch its sandbox off are open.
  - **Measured on `main` @ `f475324`** (holds #1029 and #1054). `_unconfined_why` (`template/src/pdca_harness/leaves.py:4088-4094`) returns `""` for every family in `_SANDBOX_FAMILIES` (`:3943`, which includes gemini). It never reads argv, so `_after_builder` (`:5743`, line at `:5755`) never prints a "ran unconfined" line for a gemini builder, with or without `-s`.
  - **The environment passes through.** The builder's `env` is an overlay (`PDCA_WORKTREE`, the output var, the `gh` shim `PATH`: `:5967-5975`), laid over the whole inherited process env by `_leaf_env` (`:591-598`, applied at `:787`). Nothing is dropped (`drop_env` is never passed for the builder: call at `:6108-6116`).
  - **gemini-cli's own rules, pinned at v0.73.0** (`sources/rulings.md`, "gemini-cli source facts", with file:line):
    - a non-empty `SANDBOX` skips the sandbox whatever argv says (`gemini.tsx:706`, `sandboxConfig.ts:47-49`). This is the live channel;
    - with `-s`, `loadCliConfig` sets `GEMINI_SANDBOX='true'` before the backend is chosen (`config.ts:680-682`, `gemini.tsx:618` → `:710`). So under `-s` an inherited or `.env` `GEMINI_SANDBOX=false` does not switch the sandbox off at this revision; it does on a revision without those lines;
    - a `.env` (one file, `findEnvFile`, `settings.ts:618-656`; the lane, its ancestors and `$HOME` are all searched) sets a key only when the process env lacks it (`settings.ts:789`). So an inherited env that lacks `SANDBOX` lets a planted `.env` set it. A reused lane keeps an ignored `.env` (the reuse reset cleans with `-ffdq`, no `-x`: `template/src/pdca_harness/worktree.py:1161-1163`).
  - **Operator grants are unread.** A builder-argv `--include-directories` (gemini-cli: an array, comma-separated, `~` / `%userprofile%` expanded, `config.ts:469-476`, `resolvePath.ts:10-26`) can grant the instance root or other bundles, and nothing says so.
- Success criterion: In the gated suite, with a faked builder, for a gemini-family command builder.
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
- Repo + branch target: eduralph/pdca-harness @ main (main only; no backport). #1029 and #1054 are merged; #1031 folds in through `$PDCA_VERIFY_BASE`.
- Scope (one logical fix) / out of scope: the defect: a gemini-cli builder reads as confined without its argv turning the sandbox on, the inherited environment or a `.env` can switch its sandbox off, and an operator grant beyond this Do goes unreported. The mechanism is Do's, preferring cause-removal over guards (`docs/principles.md` §3.1, §3.3).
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

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — N/A — close disposition (no patch to verify)
- C3 Change: none — patch.diff
- C4 Verification (red→green): none — N/A — close disposition (no patch to verify)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — N/A — close disposition (no patch to verify)
- T2 Shape: none — N/A — close disposition (no patch to verify)
- T3 Runtime: none — N/A — close disposition (no patch to verify)
- T4 Contribution: none — N/A — close disposition (no patch to verify)
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — SKIPPED (close disposition)

The reviewer leaf was skipped: this bundle's Plan concluded a close / no-fix disposition (split), so there is no patch to review.

- NEEDS-HUMAN — Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.
- [x] T5 Judgment — Decide whether retaining a named backend at spawn is sufficient — the fixture proves the inherited value reaches Gemini, but the pinned CLI can normalize it to `true` after parsing argv and before choosing the backend (`template/tests/test_builder_sandbox_gemini.py:257`, `docs/04-do.md:1146`). [Pinned CLI normalization](https://github.com/google-gemini/gemini-cli/blob/47337ee168e88a99efc7a3f88fefcb539156d9e6/packages/cli/src/config/config.ts#L663-L682), [startup order](https://github.com/google-gemini/gemini-cli/blob/47337ee168e88a99efc7a3f88fefcb539156d9e6/packages/cli/src/gemini.tsx#L618-L710)
- [x] **The `SANDBOX=1` cell is not falsifiable as written: it is green on the reverted tree.** The Falsifiability bullet says that with the change reverted "the env passes through, so `GEMINI_SANDBOX=false` / `SANDBOX=1` are still in the recorded `env`". The code does not work that way. The `env` that Do hands to `_invoke_leaf_resilient` is an overlay holding only `PDCA_WORKTREE`, the output var and the `gh` shim `PATH` (`leaves.py:4105`, `:4130`, `:4134`; `guard.shim_env` builds it from `env or {}`, `guard.py:55`). The inherited environment is merged in later, inside `_invoke` (`_leaf_env`, `leaves.py:590-597`). So `SANDBOX=1` set in `os.environ` never appears in the recorded `env` on the reverted tree, and the assertion "the recorded `env` has no `SANDBOX`" passes before any fix. A key can only be removed through `_invoke`'s `drop_env` kwarg (`leaves.py:713`, `:751`, `:773`), and the brief's fixture does not record it: it records only "`workdir`, `extra_argv`, `env` and a call count". The fix: have the fixture record `drop_env` (or the effective `_leaf_env(env, drop_env)`), and assert on that.
- [x] **The `GEMINI_SANDBOX=false` cell can be satisfied by the wrong implementation.** It is red on revert, but only because the key is absent from the overlay, not because `false` "passes through". The overlay is laid over the inherited env (`{**_inherited_env(drop), **(env or {})}`, `leaves.py:597`), so writing `GEMINI_SANDBOX=true` into the overlay does override the inherited value. The asserted behaviour is still right. But the brief's stated reason for the red is false, and reviewers will check the reason. The brief should restate the cell against the effective child environment.
- [x] **Every `path:line` the brief cites in `leaves.py` and `worktree.py` is stale on the target, and two now point at unrelated code.** The brief cites the following against `cb3131b`:
- [x] **The dependency picture is inconsistent.** Falsifiability says the C4 base is "`$PDCA_VERIFY_BASE`: #1029, #1030, #1031". But `Depends on` lists only `1029, 1031`, `dependency-state.json` has no entry for #1030, and the Ordering note says #1030 was split on 2026-12-06 (its claude child is #1054, which appears only under `Conflicts with`). Either #1030 (or #1054) belongs in `Depends on`, or it should come out of the verify-base sentence. Also, #1031 is `PLANNED`, not `COMPLETE` (`dependency-state.json`). The brief's reuse of #1031's `families.py` new-key `ValueError` rule and its codex-only bundle-grant rewrite of `leaves.py:4118-4129` cannot be checked against the target yet. If #1031's shape changes at its own review, this brief's `families.py` validation cell and launch-block edits are stranded.
- [x] **The search set contradicts itself for locations the source check finds.** Success criterion → `.env` files puts "any further location the source check finds" in the guarded search set. But the Source-check bullet says that if the source shows a channel the brief does not cover, Do "records it … as a NEEDS-HUMAN item and does not change the cells". So a newly found `.env` location is in scope for production code but has no cell, which is guard code that no gate can falsify. The brief should pick one: either drop that phrase from the search set (record only), or require a cell for each location added.
- [x] **Provenance cannot be checked inside the bundle.** The only record of the human's ruling ("GEMINI_SANDBOX / SANDBOX env and a planted .env in the lane …") is in `/home/eddie/development/pdca-harness/pdca-pdca/results/issue_977/...` (`SUMMARY.md:235`, `split-proposal.md:57-71`). No `notes.json` or `sources/` exists here, so the quoted ruling and the "human-confirmed strict chain" could not be checked against the thread. The human should confirm the quote at sign-off, or the brief should copy the relevant excerpt into `sources/`.
- [x] T5 Judgment — Decide whether the documented provider settings and alternate home belong in a follow-up before relying on warning silence in those configurations — they can change what Gemini loads or what it can reach outside the brief's coverage (`docs/04-do.md:1177–1184`).
- [x] T5 Judgment — Confirm by affected file path that upstream has not already merged or rejected equivalent work. The local search yielded only the synthetic base commit and the frozen bundle contains no closed or rejected PR file-list evidence (`docs/05-check.md:1058`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)

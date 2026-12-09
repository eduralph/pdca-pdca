# Result — issue 1098 / builder-sandbox-gemini-argv-and-launch-env

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the gated suite, with a faked builder, for a gemini-family command builder:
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
- Repo + branch target: eduralph/pdca-harness @ main (main only; no backport). #1029 and #1054 are merged; #1031 folds in through `$PDCA_VERIFY_BASE`.
- Scope (one logical fix) / out of scope: 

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

# Advisory review — SKIPPED (builder-declared external dependency confirmed, #341)

The builder declared an unmet external dependency in build-notes.md and the claim was CONFIRMED deterministically (the named [[doctor.checks]] row's detect cmd exited non-zero), so the Check beat was not spent adjudicating a patch already stated to be unverifiable. Gates are recorded N/A; no reviewer or adversary ran. The bundle is resumable.

- NEEDS-HUMAN — External dependency `clean-ci-runner` confirmed absent (detect cmd `cd ../pdca-harness/template && PYTHONPATH=src timeout 300 python3 -m unittest tests.test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` exited 1). Install hint: this host fails the claude publisher PATH check on the target's own main, so T3 here can show parity but never a clean run; take T3 parity from CI (the draft PR's checks) or from a host where this test passes on base. Provide it and answer iterate-do to resume the full Do+Check band, or discontinue at sign-off.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] External dependency `clean-ci-runner` confirmed absent (detect cmd `cd ../pdca-harness/template && PYTHONPATH=src timeout 300 python3 -m unittest tests.test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` exited 1). Install hint: this host fails the claude publisher PATH check on the target's own main, so T3 here can show parity but never a clean run; take T3 parity from CI (the draft PR's checks) or from a host where this test passes on base. Provide it and answer iterate-do to resume the full Do+Check band, or discontinue at sign-off.
- [ ] external dependency: clean-ci-runner — iteration 2's T3 finding asks for a clean render/update-compat and offline-driver run on CI before broad parity is called verified. This host fails the claude publisher `PATH` test (`test_leaf_workspace_admission.py:1462`) on base `f2a472e` and on the patch alike, so local T3 shows only parity (identical failure set, §4.6), not a clean run. A CI run needs a push, which the Do beat may not make. Check the draft PR's CI (or a push of this patch to a scratch branch) before treating broad parity as verified.
- [ ] **The thread record is not in this bundle, so the gemini-cli facts can't be checked here.** The bundle has no `notes.json` and no `sources/`. Every gemini-cli rule the brief relies on (`gemini.tsx:706`, `sandboxConfig.ts:47-49`, `config.ts:680-682`, `settings.ts:618-656`, `settings.ts:789`) and the ruling quote ("go with A, we don't want to parse the .env file") both point to `sources/rulings.md` *in #1032's bundle*. I couldn't check whether the brief matches the ruling, or whether a prior attempt or maintainer constraint in that thread was left out. Either copy the ruling and the gemini-cli facts into this child's `sources/`, or have the human confirm them at sign-off.
- [ ] **The `.env` defence depends on an unchecked meaning of "lacks", and the brief asks Do to check the wrong side.** Production reads no `.env` (brief l.15, l.42). So the only way a `.env` `SANDBOX=1` can be beaten is for the effective env to hold `SANDBOX` with a falsy value, almost certainly the empty string. Dropping the key would let the `.env` fill it. That works only if gemini-cli's `.env` loader at `settings.ts:789` skips a key that is *present but empty* (a `hasOwn`/`in` test). If the loader uses a truthiness test (`if (!process.env[k])`), it overwrites `SANDBOX=""` with `1`, and the sandbox is off again. The "Citations expected" line (l.46) only asks Do to confirm that gemini-cli's *readers* of `SANDBOX` treat empty as unset (`index.ts:60`, `gemini.tsx:706`, …). It never asks about the *loader's* presence test. The test models that presence test from the brief's own wording ("present (even if empty)", l.19), so the gated suite can't catch it being wrong. Add an explicit Do obligation to quote `settings.ts:789` verbatim and show it is a presence test, not a truthiness test.
- [ ] **The success criterion grades the fix against a model of gemini-cli that the brief itself writes.** "What gemini-cli reads" (l.19) is computed inside the test from the brief's absent-key rule. The `.env` and env cells (l.25-29) therefore show only that the driver's env agrees with that model. They don't show that a real gemini-cli v0.73.0 stays sandboxed. That's acceptable for a gated suite that fakes the builder, but the invariant (l.15: "can[not] talk that process out of its sandbox") is stronger than anything the criterion checks. Either weaken the invariant to "under gemini-cli v0.73.0's rules as cited", or add a non-gated, reviewer-run check against a real gemini-cli to build-notes.
- [ ] **The falsifiability claim "the argv cells are red" (l.31) is only partly true.** With production reverted, `_unconfined_why` returns `""`, so there is no line. That makes the *off/absent* cells red. The *on* cells (`-s`, `--sandbox`, `--sandbox=true`, off-then-on, with a clean env, which expect "no line", l.23) stay **green** on revert. They are guards, like the `docker` cell, and C4 will report them that way. The brief should list them as green-both-ways so a C4 run doesn't look like it contradicts the plan.
- [ ] **The case-insensitive-host cell has no defined fake, so it could pass trivially.** In l.29 the effective env is "`_leaf_env(...)` evaluated under the cell's `os.environ`" (l.18). On the Linux CI host, `os.environ` and `_leaf_env`'s dict merge (`leaves.py:588`, `:598`) are case-sensitive. The brief doesn't say what the test patches to "fake" Windows/Cygwin/MSYS (`sys.platform`? `os.name`? a new production predicate reached by `getattr`?). It also doesn't say how the test checks that the *launched* env, which Windows folds case-insensitively, has no truthy `sandbox`. If Do invents the seam, the cell can pass without the production code handling case at all. Either name the seam, or move the Cygwin/MSYS branch, a separate platform-detection change, out of scope.
- [ ] **The scope goes past "one logical fix".** Besides the argv reading and the launch-env keys, l.40 adds (a) new gemini fields in `families.py`, "validated the same way as #1031's keys", which is validation code that only exists in unmerged #1031 (PR #1096). It also adds (b) a `docs/04-do.md` note, and l.29 adds (c) case-insensitive-host handling that covers Cygwin/MSYS launching a Windows binary. (a) ties this child's API to #1031's final shape. (c) is a platform-detection feature in its own right. Each one is review surface for Do. Consider dropping (a) unless the argv reader needs it, and splitting off (c) or stating it more narrowly.
- [ ] **The target and base can drift apart.** The target is "`main` (main only)" (l.34), but the code has to be built on `main` + #1031 through `$PDCA_VERIFY_BASE`. #1031 is COMPLETE but **not merged** (l.49). Both changes rewrite `_builder_launch`'s non-claude branch (`leaves.py:5711-5725` on this checkout) and `families.py:125-129`. If #1096 changes or merges after Do, this child's PR will conflict or need a rebase, and the citation pin on `f475324` (l.35) won't match any base the PR lands on. The brief should say what happens if #1096 is revised before this merges: re-run Do, or rebase only.
- [ ] **A side effect of the expected mechanism isn't covered.** Forcing `SANDBOX=""` and/or `GEMINI_SANDBOX=true` into the builder env also passes them to every process the builder starts, such as tests and tools that run inside the gemini sandbox. Those processes may read `SANDBOX` themselves; gemini-cli sets it to the container name when it is inside the sandbox. The brief says only that "nothing the driver sets ... overrides an argv that turns the sandbox off" (l.39). It has no cell or citation saying whether gemini-cli's sandboxed child sees the driver's `SANDBOX=""` or its own value. Ask Do to cite where gemini-cli sets `SANDBOX` for the re-launched child, and to confirm the driver's empty value doesn't make the child believe it is unsandboxed and re-launch.
- [ ] T5 Judgment — Decide whether to extend this slice beyond the two tested keys or narrow the confinement claim. With the patched env and `-s`, real v0.73.0 selected no container sandbox when the image override was empty, from either inheritance or a trusted `.env` (`docs/04-do.md:1157`, `template/src/pdca_harness/leaves.py:5976`).
- [ ] T5 Judgment — Decide whether to accept the two-key guarantee or reopen Plan for a reliable container-confinement claim — the documented container image override can still prevent a sandbox from starting without triggering this warning (`docs/04-do.md:1197`, `template/src/pdca_harness/leaves.py:5930`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Check never ran on attempt 3: the builder's `clean-ci-runner` dependency is #1066 (the publisher git-check test fails on hosts with sandbox-bin installed, because SANDBOX_BIN_DIR is prepended for the claude leaf but not for the check). It is not a fault of this patch. Rebuild on the current base (#1096 is merged, so plain main) so the full Check (reviewer + gates) runs. If T3 still shows that single publisher-PATH failure, it is #1066 and host-dependent, not this patch. Do not re-declare it as a dependency. Keep attempt 3's approach: the gemini argv reader plus the SANDBOX='' / GEMINI_SANDBOX=true holds. The reviewer must examine iteration 3's new argv-reading rules (option values vs subcommands, the `help` rules, launcher/argv[0] handling), which no independent review has seen. Scope stays two keys (SANDBOX, GEMINI_SANDBOX), per sign-off 2026-12-09. GEMINI_SANDBOX_IMAGE, SANDBOX_FLAGS, SANDBOX_MOUNTS and SEATBELT_PROFILE remain documented residuals in docs/04-do.md, not build work.
- By / date: Eduard Ralph / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Publisher git-check test is host-dependent: SANDBOX_BIN_DIR prepended for the claude leaf, not the check (#1066). It blocked Check here via `clean-ci-runner`.
- A confirmed builder dependency on an advisory runtime test skips all of Check (reviewer and gates); scope the skip to the gates that need the dependency.

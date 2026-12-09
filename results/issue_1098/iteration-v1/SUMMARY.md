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
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: fail — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #1098, which makes Gemini Do warn when sandboxing is off and protects sandbox-on launches from inherited and `.env` overrides.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The pinned CLI version, explicit-off contract, two-key fixture and native Windows residual give the change a falsifiable boundary (`brief.md:16`, `brief.md:22`, `brief.md:46`, `brief.md:52`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the real Do path launched without the expected warning and passed through a truthy `SANDBOX`. These were assertion failures, not collection failures (`template/tests/test_builder_sandbox_gemini.py:230`, `template/tests/test_builder_sandbox_gemini.py:274`). |
| C3 Change | PASS | The patch stays in the Gemini launch and documentation slice, with no production `.env` reader or change to the directory grants reserved for sibling work (`template/src/pdca_harness/leaves.py:5793`, `template/src/pdca_harness/leaves.py:5923`, `docs/04-do.md:1182`). |
| C4 Verification (red→green) | PASS | Stash and restore independently reproduced 21 failing assertions across 14 tests on the base, then 14 passing tests with the fix, matching the frozen gate. This verifies the specified fixture, not every CLI startup path (`template/tests/test_builder_sandbox_gemini.py:185`, `gate-logs/C4-verify.log:267`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the argv screen respect explicit off spellings accepted by the pinned CLI. Real v0.73.0 parsed `-s ---sandbox=false` as off, but the driver classified it as confined and its forced environment made the CLI select Docker (`template/src/pdca_harness/families.py:487`, `template/src/pdca_harness/leaves.py:5925`). |
| T1 Structure | PASS | The decision stays in deterministic launch code and uses the existing spawn composition, so family overrides are screened without changing approvals, gates or workflow wiring (`template/src/pdca_harness/leaves.py:205`, `template/src/pdca_harness/leaves.py:5924`). |
| T2 Shape | PASS | Re-ran Markdown lint, site rendering and the workflow’s link and ADR scanners. All passed, including the link to the new section (`.github/workflows/docs-check.yml:40`, `.github/workflows/docs-check.yml:53`, `docs/04-do.md:1126`). |
| T3 Runtime | NEEDS-HUMAN | Confirm broad-suite parity on a clean runner. The frozen Claude publisher `PATH` mismatch did not recur before or after the fix, while both local suites failed on a host `bwrap` trust check that also failed on the base (`gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The Check-time gate found `pr-description.md` absent by design. The contribution artifacts receive the substantive T4 audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to extend this slice beyond the two tested keys or narrow the confinement claim. With the patched env and `-s`, real v0.73.0 selected no container sandbox when the image override was empty, from either inheritance or a trusted `.env` (`docs/04-do.md:1157`, `template/src/pdca_harness/leaves.py:5976`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether real Linux sandbox selection is sufficient for sign-off or whether to require a full relaunch and native Windows evidence. The review stopped before container start, and the faked `PATHEXT` case cannot show whether Windows delivers an empty key to Gemini’s Node process (`template/tests/test_builder_sandbox_gemini.py:302`, `docs/04-do.md:1180`). |

Evidence and follow-through

- **Real CLI startup.** With Gemini CLI 0.73.0 and a trusted scratch lane containing `.env SANDBOX=1`, the base launch environment left a truthy `SANDBOX` and no sandbox selected. The patched launch environment kept `SANDBOX` empty and the real CLI selected Docker. I observed startup selection before any container or model request. This isolates the intended two-key fix. The image override case is distinct and can leave the same Docker-backed launch without a sandbox despite `-s`. The CLI also rewrites an enabling backend name to `true` under `-s` before selecting a backend, so the docs should distinguish preserving the inherited value at spawn from preserving the CLI’s eventual backend choice (`docs/04-do.md:1148`, `docs/04-do.md:1159`). [Gemini CLI startup](https://github.com/google-gemini/gemini-cli/blob/v0.73.0/packages/cli/src/gemini.tsx#L618), [argv-to-environment order](https://github.com/google-gemini/gemini-cli/blob/v0.73.0/packages/cli/src/config/config.ts#L680-L682), [environment loading](https://github.com/google-gemini/gemini-cli/blob/v0.73.0/packages/cli/src/config/settings.ts#L760-L791), [sandbox selection](https://github.com/google-gemini/gemini-cli/blob/v0.73.0/packages/cli/src/config/sandboxConfig.ts#L151-L167).
- **Production path and runtime.** The added test imports the production package and reaches `driver.advance`; the AST check and the independent red/green run both confirm that (`template/tests/test_builder_sandbox_gemini.py:43`, `template/tests/test_builder_sandbox_gemini.py:189`, `gate-logs/C5-prod-path.log:10`). The broad offline rerun executed 3,757 tests and the local root rerun 47. The only failure in each was the same pre-existing host `bwrap` trust assertion, before any nested-userns probe. Local update compatibility skipped because the disposable copy has no release tags. All five update-compat cases ran and passed in the frozen host log (`gate-logs/T3-suite.log:67`).
- **Prior art and target.** Checked merged `main` and the brief’s pinned base by each of the four affected paths, then checked matching closed PRs by changed file. No equivalent Gemini argv/env fix was found. #1088 was closed unmerged, and #1096 merged as `f2a472e`, the base named by the disposable target. The patch reverse-checks cleanly there, and #1096 changes Codex confinement rather than resolving this Gemini issue (`brief.md:68`, `patch.diff:1`). [Closed #1088](https://github.com/eduralph/pdca-harness/pull/1088/files), [merged #1096](https://github.com/eduralph/pdca-harness/pull/1096/files).
- **Native Windows probe.** Run the command below with native Windows Python and Node. `[true,""]` means the empty value survived the Python-to-Node spawn and can block `.env` replacement. `[false,null]` means it did not. This checks the documented environment boundary, not the sandbox itself (`docs/04-do.md:1180`).

```powershell
py -c "import os, subprocess; env = dict(os.environ, SANDBOX=''); subprocess.run(['node', '-p', 'JSON.stringify([process.env.SANDBOX !== undefined, process.env.SANDBOX])'], env=env, check=True)"
```

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue #1098 (gemini builder argv and launch env)

Lens: correctness bugs the patch introduces, plus reuse and simplification. Line numbers are from the patched target at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/families.py:466` / `:486-492`: `gemini_argv_unconfined` reads every word of the spawned argv as a gemini-cli option, starting at `argv[0]`. It does not find where gemini-cli's own arguments begin. A launcher or wrapper in `[leaves.builder] argv` with a short `-s` of its own therefore reads as "sandbox on". Two examples:
  - `["timeout", "-s", "KILL", "3600", "gemini"]` (`-s` is timeout's signal flag);
  - `["sudo", "-s", ..., "gemini"]`.

  In both, gemini-cli gets no `-s`, but there is no `ran unconfined` line, and `_gemini_sandbox_env` (`leaves.py:5928`) forces `SANDBOX=""` / `GEMINI_SANDBOX=true` on a process that never sees `-s`. Because `GEMINI_SANDBOX=true` overrides argv (`sandboxConfig.ts:51-57`), gemini may then sandbox after all. The problem is that confinement is decided by a word the driver did not attribute to gemini. The brief requires the opposite ("any argv spelling Do cannot classify prints the line"). The peer reader `codex_options` (`families.py:238-262`) at least knows its CLI's valued options. Possible fix: start reading after the first word whose basename is `gemini` (or that names `@google/gemini-cli`), and treat an argv with no such word as unread (print the line). Add a test cell such as `["timeout", "-s", "KILL", "60", "gemini"]` that expects the line.
- `template/src/pdca_harness/leaves.py:5977-5979`: this applies only on a case-insensitive host (`PATHEXT`), with two case variants of `GEMINI_SANDBOX` inherited, one enabling (e.g. `GEMINI_SANDBOX=docker`) and one disabling (`gemini_sandbox=false`). Then the `all(...)` test fails, and `only("GEMINI_SANDBOX", "true")` replaces the operator's `docker` with `true`, so the backend choice is lost. The sandbox stays on, so the result is still fail-closed. This is a P3 edge case, not a blocker. If addressed, keep the first enabling value instead of writing `true`.
- T3 (`gate-logs/T3-suite.log`, non-gating) failed twice, and neither failure traces to this diff:
  - `test_render_then_slice` failed on a leaf `overloaded_error 529` (transient infra, log lines 83-97).
  - `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`template/tests/test_leaf_workspace_admission.py:1462`, family `claude`, interactive) failed on a `PATH` mismatch. The diff touches neither the publisher path (`_publisher_gits`, `leaves.py:10042`) nor `_with_sandbox_bin`. It only adds `drop_env` to the Do builder call (`leaves.py:6368`), which is reached only for gemini.

  Re-run T3 before sign-off to confirm the failures are host or transient. No finding is filed against the patch.

## Clean on

- `drop_env` reaches `_invoke` through `_invoke_leaf_resilient(**kw)` on every retry. `_Launch.drop_env` defaults to `()`, so the claude, codex and generic launches are unchanged.
- `SANDBOX` is held present and empty, not dropped. The `.env` presence rule therefore cannot fill it, and the test checks that through `_leaf_env`, not on the overlay.
- The argv off path leaves `env` untouched (`leaves.py:5926-5927`), so an explicit `--no-sandbox` stands.
- Reuse is reasonable. `_gemini_launch` uses the shared `_spawn_argv` composition, as codex does. The test's own `gemini_enabling` copy of the value set is deliberate, because the brief requires that the test import only `main` symbols.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make the argv screen respect explicit off spellings accepted by the pinned CLI. Real v0.73.0 parsed `-s ---sandbox=false` as off, but the driver classified it as confined and its forced environment made the CLI select Docker (`template/src/pdca_harness/families.py:487`, `template/src/pdca_harness/leaves.py:5925`).
- [ ] T3 Runtime — Confirm broad-suite parity on a clean runner. The frozen Claude publisher `PATH` mismatch did not recur before or after the fix, while both local suites failed on a host `bwrap` trust check that also failed on the base (`gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [ ] T5 Judgment — Decide whether to extend this slice beyond the two tested keys or narrow the confinement claim. With the patched env and `-s`, real v0.73.0 selected no container sandbox when the image override was empty, from either inheritance or a trusted `.env` (`docs/04-do.md:1157`, `template/src/pdca_harness/leaves.py:5976`).
- [ ] Validation — fitness-to-purpose — Decide whether real Linux sandbox selection is sufficient for sign-off or whether to require a full relaunch and native Windows evidence. The review stopped before container start, and the faked `PATHEXT` case cannot show whether Windows delivers an empty key to Gemini’s Node process (`template/tests/test_builder_sandbox_gemini.py:302`, `docs/04-do.md:1180`).
- [ ] `template/src/pdca_harness/families.py:466` / `:486-492`: `gemini_argv_unconfined` reads every word of the spawned argv as a gemini-cli option, starting at `argv[0]`. It does not find where gemini-cli's own arguments begin. A launcher or wrapper in `[leaves.builder] argv` with a short `-s` of its own therefore reads as "sandbox on". Two examples:
- [ ] **The thread record is not in this bundle, so the gemini-cli facts can't be checked here.** The bundle has no `notes.json` and no `sources/`. Every gemini-cli rule the brief relies on (`gemini.tsx:706`, `sandboxConfig.ts:47-49`, `config.ts:680-682`, `settings.ts:618-656`, `settings.ts:789`) and the ruling quote ("go with A, we don't want to parse the .env file") both point to `sources/rulings.md` *in #1032's bundle*. I couldn't check whether the brief matches the ruling, or whether a prior attempt or maintainer constraint in that thread was left out. Either copy the ruling and the gemini-cli facts into this child's `sources/`, or have the human confirm them at sign-off.
- [ ] **The `.env` defence depends on an unchecked meaning of "lacks", and the brief asks Do to check the wrong side.** Production reads no `.env` (brief l.15, l.42). So the only way a `.env` `SANDBOX=1` can be beaten is for the effective env to hold `SANDBOX` with a falsy value, almost certainly the empty string. Dropping the key would let the `.env` fill it. That works only if gemini-cli's `.env` loader at `settings.ts:789` skips a key that is *present but empty* (a `hasOwn`/`in` test). If the loader uses a truthiness test (`if (!process.env[k])`), it overwrites `SANDBOX=""` with `1`, and the sandbox is off again. The "Citations expected" line (l.46) only asks Do to confirm that gemini-cli's *readers* of `SANDBOX` treat empty as unset (`index.ts:60`, `gemini.tsx:706`, …). It never asks about the *loader's* presence test. The test models that presence test from the brief's own wording ("present (even if empty)", l.19), so the gated suite can't catch it being wrong. Add an explicit Do obligation to quote `settings.ts:789` verbatim and show it is a presence test, not a truthiness test.
- [ ] **The success criterion grades the fix against a model of gemini-cli that the brief itself writes.** "What gemini-cli reads" (l.19) is computed inside the test from the brief's absent-key rule. The `.env` and env cells (l.25-29) therefore show only that the driver's env agrees with that model. They don't show that a real gemini-cli v0.73.0 stays sandboxed. That's acceptable for a gated suite that fakes the builder, but the invariant (l.15: "can[not] talk that process out of its sandbox") is stronger than anything the criterion checks. Either weaken the invariant to "under gemini-cli v0.73.0's rules as cited", or add a non-gated, reviewer-run check against a real gemini-cli to build-notes.
- [ ] **The falsifiability claim "the argv cells are red" (l.31) is only partly true.** With production reverted, `_unconfined_why` returns `""`, so there is no line. That makes the *off/absent* cells red. The *on* cells (`-s`, `--sandbox`, `--sandbox=true`, off-then-on, with a clean env, which expect "no line", l.23) stay **green** on revert. They are guards, like the `docker` cell, and C4 will report them that way. The brief should list them as green-both-ways so a C4 run doesn't look like it contradicts the plan.
- [ ] **The case-insensitive-host cell has no defined fake, so it could pass trivially.** In l.29 the effective env is "`_leaf_env(...)` evaluated under the cell's `os.environ`" (l.18). On the Linux CI host, `os.environ` and `_leaf_env`'s dict merge (`leaves.py:588`, `:598`) are case-sensitive. The brief doesn't say what the test patches to "fake" Windows/Cygwin/MSYS (`sys.platform`? `os.name`? a new production predicate reached by `getattr`?). It also doesn't say how the test checks that the *launched* env, which Windows folds case-insensitively, has no truthy `sandbox`. If Do invents the seam, the cell can pass without the production code handling case at all. Either name the seam, or move the Cygwin/MSYS branch, a separate platform-detection change, out of scope.
- [ ] **The scope goes past "one logical fix".** Besides the argv reading and the launch-env keys, l.40 adds (a) new gemini fields in `families.py`, "validated the same way as #1031's keys", which is validation code that only exists in unmerged #1031 (PR #1096). It also adds (b) a `docs/04-do.md` note, and l.29 adds (c) case-insensitive-host handling that covers Cygwin/MSYS launching a Windows binary. (a) ties this child's API to #1031's final shape. (c) is a platform-detection feature in its own right. Each one is review surface for Do. Consider dropping (a) unless the argv reader needs it, and splitting off (c) or stating it more narrowly.
- [ ] **The target and base can drift apart.** The target is "`main` (main only)" (l.34), but the code has to be built on `main` + #1031 through `$PDCA_VERIFY_BASE`. #1031 is COMPLETE but **not merged** (l.49). Both changes rewrite `_builder_launch`'s non-claude branch (`leaves.py:5711-5725` on this checkout) and `families.py:125-129`. If #1096 changes or merges after Do, this child's PR will conflict or need a rebase, and the citation pin on `f475324` (l.35) won't match any base the PR lands on. The brief should say what happens if #1096 is revised before this merges: re-run Do, or rebase only.
- [ ] **A side effect of the expected mechanism isn't covered.** Forcing `SANDBOX=""` and/or `GEMINI_SANDBOX=true` into the builder env also passes them to every process the builder starts, such as tests and tools that run inside the gemini sandbox. Those processes may read `SANDBOX` themselves; gemini-cli sets it to the container name when it is inside the sandbox. The brief says only that "nothing the driver sets ... overrides an argv that turns the sandbox off" (l.39). It has no cell or citation saying whether gemini-cli's sandboxed child sees the driver's `SANDBOX=""` or its own value. Ask Do to cite where gemini-cli sets `SANDBOX` for the re-launched child, and to confirm the driver's empty value doesn't make the child believe it is unsandboxed and re-launch.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the argv screen respect explicit off spellings accepted by the pinned CLI. Real v0.73.0 parsed `-s ---sandbox=false` as off, but the driver classified it as confined and its forced environment made the CLI select Docker (`template/src/pdca_harness/families.py:487`, `template/src/pdca_harness/leaves.py:5925`).; T3 Runtime — Confirm broad-suite parity on a clean runner. The frozen Claude publisher `PATH` mismatch did not recur before or after the fix, while both local suites failed on a host `bwrap` trust check that also failed on the base (`gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`).; `template/src/pdca_harness/families.py:466` / `:486-492`: `gemini_argv_unconfined` reads every word of the spawned argv as a gemini-cli option, starting at `argv[0]`. It does not find where gemini-cli's own arguments begin. A launcher or wrapper in `[leaves.builder] argv` with a short `-s` of its own therefore reads as "sandbox on". Two examples:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

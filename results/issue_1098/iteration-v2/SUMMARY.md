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

Review #1098 — detect when a Gemini Do builder runs unconfined and keep inherited and `.env` values for the two sandbox switches from defeating a sandbox-on launch.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The pinned CLI, sandbox-on and explicit-off cases, effective environment and Windows-like control make the two-switch fix testable (`template/tests/test_builder_sandbox_gemini.py:226`, `template/tests/test_builder_sandbox_gemini.py:328`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed and the new test retained, an off/absent argv failed to warn and inherited `SANDBOX=1` survived launch (`template/tests/test_builder_sandbox_gemini.py:265`, `template/tests/test_builder_sandbox_gemini.py:337`). |
| C3 Change | PASS | The launch-path changes stay within the argv and two-key environment scope, keep the bundle grant, and leave `.env` parsing and directory widening out of production (`template/src/pdca_harness/leaves.py:5924`, `docs/04-do.md:1174`, `docs/04-do.md:1208`). |
| C4 Verification (red→green) | PASS | The independent stash/pop run matched the frozen C4 log: 38 assertion failures across 19 tests on the base, then all 19 passed with the patch restored (`gate-logs/C4-verify.log:13`, `gate-logs/C4-verify.log:523`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Distinguish option values from subcommands so valid sandbox-on launches still get both environment protections — the driver warned and left both keys unset for `-s --prompt models`, while Gemini v0.73.0 started Docker with that prompt under the intended environment (`template/src/pdca_harness/families.py:527`, `template/src/pdca_harness/leaves.py:5927`). |
| T1 Structure | PASS | The deterministic spawn path shares argv composition and passes an empty drop list for other builders, with no new config key or change to STOP decisions (`template/src/pdca_harness/leaves.py:205`, `template/src/pdca_harness/leaves.py:4912`, `template/src/pdca_harness/leaves.py:6367`). |
| T2 Shape | PASS | Local docs lint, the 76-page render and internal-link audit, and all six docs-check tests passed, consistent with the frozen shape and pushed-tree logs (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | NEEDS-HUMAN | Require a clean render/update and offline CI run before calling broad parity verified — frozen runs failed on a Claude publisher `PATH` mismatch that passed here on both base and patch, while local suites hit the same host `bwrap` trust failure on both, and the snapshot has no release tag for update compatibility (`gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:248`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check, so the required substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to accept the two-key guarantee or reopen Plan for a reliable container-confinement claim — the documented container image override can still prevent a sandbox from starting without triggering this warning (`docs/04-do.md:1197`, `template/src/pdca_harness/leaves.py:5930`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the observed Linux Docker startup is sufficient for the intended rollout or to require a native Windows launch first — the `PATHEXT` fixture never proves Windows preserves an empty `SANDBOX` at process creation (`template/tests/test_builder_sandbox_gemini.py:366`, `docs/04-do.md:1205`). |

**Evidence and scope.** `git apply --reverse --check` matched the supplied patch against the restored target. The target's advertised base `f2a472e604` matched current `main` and merged #1096 on all four affected paths, including absence of the new test on the base. I checked merged history by each affected path and inspected the overlapping closed/merged PR file diffs, including rejected #1088 and merged #1039, #1065 and #1096. None supplies the same Gemini argv and environment fix. [Merged prerequisite #1096](https://github.com/eduralph/pdca-harness/pull/1096) · [Closed #1088](https://github.com/eduralph/pdca-harness/pull/1088/files)

The production-path scan confirmed the test imports the actual package and calls `_leaf_env` and `driver.advance` (`template/tests/test_builder_sandbox_gemini.py:120`, `template/tests/test_builder_sandbox_gemini.py:194`), consistent with `gate-logs/C5-prod-path.log:10`. The present-empty overlay removes the two-key cause directly and reads no `.env`, so the C5 finding is a missed argv case, not a capability-probe concern. The login-independent Linux smoke used a disposable lane and home, a real `.env` supplying both off values, the patch's effective environment, and pinned Gemini CLI 0.73.0. Docker recorded container `create` and `start`. The session timed out before any model result. A separate `--prompt models` run also started Docker, then stopped at in-container authentication. The driver-side fixture separately observed its incorrect warning for that argv. [Pinned CLI argument definitions](https://github.com/google-gemini/gemini-cli/blob/v0.73.0/packages/cli/src/config/config.ts#L298-L341) · [Pinned environment loader](https://github.com/google-gemini/gemini-cli/blob/v0.73.0/packages/cli/src/config/settings.ts#L788-L791) · [Pinned container configuration](https://github.com/google-gemini/gemini-cli/blob/v0.73.0/packages/cli/src/config/sandboxConfig.ts#L151-L167)

**Native Windows verification.** From the patched checkout in PowerShell, with native Python and Node, run the probe below. Expect `[true,"","true"]`. If accepting native Windows operation, follow it with a v0.73.0 Do run in a disposable lane with the intended runtime available and an ignored `.env` holding `SANDBOX=1` and `GEMINI_SANDBOX=false`. Observe that the driver gives no unconfined warning and that the configured sandbox actually starts. A launch through `gemini.cmd` is documented as unclassified (`docs/04-do.md:1205`).

```powershell
$env:PYTHONPATH = 'template/src'
@'
import os
import subprocess
from pdca_harness import leaves

os.environ['SANDBOX'] = '1'
os.environ['GEMINI_SANDBOX'] = 'false'
overlay = {}
drop = leaves._gemini_sandbox_env(overlay)
subprocess.run(
    ['node', '-p', "JSON.stringify([Object.hasOwn(process.env, 'SANDBOX'), process.env.SANDBOX, process.env.GEMINI_SANDBOX])"],
    env=leaves._leaf_env(overlay, drop), check=True,
)
'@ | python -
```

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1098 (gemini builder: argv + launch env)

Two lenses: correctness bugs the patch introduces, and reuse/simplification. Every line cited below is in the patched target tree at `$PDCA_TARGET`.

**Verdict: no correctness defect found.** Nothing here needs a human decision, so there are no NEEDS-HUMAN items. What remains are two P3 cleanups and one note on the gate evidence.

## Checked and clean

- **The screen reads the argv that is spawned.** `_gemini_launch` (`template/src/pdca_harness/leaves.py:5908`) builds its argv with `_spawn_argv` and hands the same `profile` back through `_Launch`. `_invoke` composes its argv from that same profile, so the screen and the spawn cannot diverge. The memory-cap wrapper is added after composition (`leaves.py:825-826`), so it never moves `argv[0]` away from `gemini`.
- **The env overlay is not shared.** `_gemini_sandbox_env` (`leaves.py:5933`) changes `env` in place. That dict is created per Do (`leaves.py:6207-6214`), passed to `_builder_launch` (`:6259`) and then only to the spawn (`:6366-6367`), so nothing else sees the change. `drop_env` is wired through (`:6367`).
- **No key falls through between drop and overlay.** `_leaf_env` drops keys first and then lays `env` over the result (`leaves.py:633-640`). So `SANDBOX=""` and the enabling `GEMINI_SANDBOX` always end up present, and a `.env` cannot fill them. This holds even on native `nt`: there a lower-case name in `drop` does not filter the upper-case inherited key, but the overlay replaces that key anyway.
- **Unparsed spellings fail closed.** I probed `families.gemini_argv_unconfined` (`template/src/pdca_harness/families.py:471`) with extra spellings beyond the test tables: `--sandbox=False`, `--no-sandbox=false`, `-p --`, `gemini.exe -s` and `--prompt models`. Each one yields a reason, so the line prints. None of the probes read as confined when it should not have.
- **No reason is lost.** The new gemini dispatch skips the generic `unconfined` value computed before it (`leaves.py:5793-5794`). That value was always `""` for gemini, because gemini is in `_SANDBOX_FAMILIES`.
- **The test can fail.** It asserts on the effective env (`_leaf_env` of the recorded overlay and drop), not on the overlay. C4 shows it red without the fix and green with it (`gate-logs/C4-verify.log`).

## Findings (advisory, P3)

- `template/src/pdca_harness/leaves.py:5959`: the Windows-like-host test (`os.name == "nt" or PATHEXT`) is written out again here. `_publisher_gits` already has the same test inline at `leaves.py:10061-10062`. A shared `_windows_like(env)` helper would keep the two sites from drifting, for example if one of them later adds `_CMD_PATHEXT`. This is a reuse nit, not a bug, and could be a follow-up issue.
- `template/src/pdca_harness/families.py:518-520`: `_gemini_name(w)` is computed twice for each long word that is not in `_GEMINI_SET` or `_GEMINI_TAKES`. Binding it once (`name = _gemini_name(w)`) would be simpler. This is cosmetic; argvs are short, so speed does not matter.

## Gate evidence note (not a finding against this diff)

- T3 fails in both suites on one test, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`. It is a `PATH` mismatch for the claude publisher (`gate-logs/T3-suite.log:2106`, `:5914`).
  - The root suite's `test_render_then_slice` failure is the same test failing inside the rendered instance (`gate-logs/T3-suite.log:83`, `:2106`).
  - The diff does not touch the publisher or `PATH` code, and no gemini test fails.
  - The iteration-1 carry-forward recorded this failure as also occurring on the base. Nothing in this diff causes it.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Distinguish option values from subcommands so valid sandbox-on launches still get both environment protections — the driver warned and left both keys unset for `-s --prompt models`, while Gemini v0.73.0 started Docker with that prompt under the intended environment (`template/src/pdca_harness/families.py:527`, `template/src/pdca_harness/leaves.py:5927`).
- [ ] T3 Runtime — Require a clean render/update and offline CI run before calling broad parity verified — frozen runs failed on a Claude publisher `PATH` mismatch that passed here on both base and patch, while local suites hit the same host `bwrap` trust failure on both, and the snapshot has no release tag for update compatibility (`gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:248`).
- [ ] T5 Judgment — Decide whether to accept the two-key guarantee or reopen Plan for a reliable container-confinement claim — the documented container image override can still prevent a sandbox from starting without triggering this warning (`docs/04-do.md:1197`, `template/src/pdca_harness/leaves.py:5930`).
- [ ] Validation — fitness-to-purpose — Decide whether the observed Linux Docker startup is sufficient for the intended rollout or to require a native Windows launch first — the `PATHEXT` fixture never proves Windows preserves an empty `SANDBOX` at process creation (`template/tests/test_builder_sandbox_gemini.py:366`, `docs/04-do.md:1205`).
- [ ] **The thread record is not in this bundle, so the gemini-cli facts can't be checked here.** The bundle has no `notes.json` and no `sources/`. Every gemini-cli rule the brief relies on (`gemini.tsx:706`, `sandboxConfig.ts:47-49`, `config.ts:680-682`, `settings.ts:618-656`, `settings.ts:789`) and the ruling quote ("go with A, we don't want to parse the .env file") both point to `sources/rulings.md` *in #1032's bundle*. I couldn't check whether the brief matches the ruling, or whether a prior attempt or maintainer constraint in that thread was left out. Either copy the ruling and the gemini-cli facts into this child's `sources/`, or have the human confirm them at sign-off.
- [ ] **The `.env` defence depends on an unchecked meaning of "lacks", and the brief asks Do to check the wrong side.** Production reads no `.env` (brief l.15, l.42). So the only way a `.env` `SANDBOX=1` can be beaten is for the effective env to hold `SANDBOX` with a falsy value, almost certainly the empty string. Dropping the key would let the `.env` fill it. That works only if gemini-cli's `.env` loader at `settings.ts:789` skips a key that is *present but empty* (a `hasOwn`/`in` test). If the loader uses a truthiness test (`if (!process.env[k])`), it overwrites `SANDBOX=""` with `1`, and the sandbox is off again. The "Citations expected" line (l.46) only asks Do to confirm that gemini-cli's *readers* of `SANDBOX` treat empty as unset (`index.ts:60`, `gemini.tsx:706`, …). It never asks about the *loader's* presence test. The test models that presence test from the brief's own wording ("present (even if empty)", l.19), so the gated suite can't catch it being wrong. Add an explicit Do obligation to quote `settings.ts:789` verbatim and show it is a presence test, not a truthiness test.
- [ ] **The success criterion grades the fix against a model of gemini-cli that the brief itself writes.** "What gemini-cli reads" (l.19) is computed inside the test from the brief's absent-key rule. The `.env` and env cells (l.25-29) therefore show only that the driver's env agrees with that model. They don't show that a real gemini-cli v0.73.0 stays sandboxed. That's acceptable for a gated suite that fakes the builder, but the invariant (l.15: "can[not] talk that process out of its sandbox") is stronger than anything the criterion checks. Either weaken the invariant to "under gemini-cli v0.73.0's rules as cited", or add a non-gated, reviewer-run check against a real gemini-cli to build-notes.
- [ ] **The falsifiability claim "the argv cells are red" (l.31) is only partly true.** With production reverted, `_unconfined_why` returns `""`, so there is no line. That makes the *off/absent* cells red. The *on* cells (`-s`, `--sandbox`, `--sandbox=true`, off-then-on, with a clean env, which expect "no line", l.23) stay **green** on revert. They are guards, like the `docker` cell, and C4 will report them that way. The brief should list them as green-both-ways so a C4 run doesn't look like it contradicts the plan.
- [ ] **The case-insensitive-host cell has no defined fake, so it could pass trivially.** In l.29 the effective env is "`_leaf_env(...)` evaluated under the cell's `os.environ`" (l.18). On the Linux CI host, `os.environ` and `_leaf_env`'s dict merge (`leaves.py:588`, `:598`) are case-sensitive. The brief doesn't say what the test patches to "fake" Windows/Cygwin/MSYS (`sys.platform`? `os.name`? a new production predicate reached by `getattr`?). It also doesn't say how the test checks that the *launched* env, which Windows folds case-insensitively, has no truthy `sandbox`. If Do invents the seam, the cell can pass without the production code handling case at all. Either name the seam, or move the Cygwin/MSYS branch, a separate platform-detection change, out of scope.
- [ ] **The scope goes past "one logical fix".** Besides the argv reading and the launch-env keys, l.40 adds (a) new gemini fields in `families.py`, "validated the same way as #1031's keys", which is validation code that only exists in unmerged #1031 (PR #1096). It also adds (b) a `docs/04-do.md` note, and l.29 adds (c) case-insensitive-host handling that covers Cygwin/MSYS launching a Windows binary. (a) ties this child's API to #1031's final shape. (c) is a platform-detection feature in its own right. Each one is review surface for Do. Consider dropping (a) unless the argv reader needs it, and splitting off (c) or stating it more narrowly.
- [ ] **The target and base can drift apart.** The target is "`main` (main only)" (l.34), but the code has to be built on `main` + #1031 through `$PDCA_VERIFY_BASE`. #1031 is COMPLETE but **not merged** (l.49). Both changes rewrite `_builder_launch`'s non-claude branch (`leaves.py:5711-5725` on this checkout) and `families.py:125-129`. If #1096 changes or merges after Do, this child's PR will conflict or need a rebase, and the citation pin on `f475324` (l.35) won't match any base the PR lands on. The brief should say what happens if #1096 is revised before this merges: re-run Do, or rebase only.
- [ ] **A side effect of the expected mechanism isn't covered.** Forcing `SANDBOX=""` and/or `GEMINI_SANDBOX=true` into the builder env also passes them to every process the builder starts, such as tests and tools that run inside the gemini sandbox. Those processes may read `SANDBOX` themselves; gemini-cli sets it to the container name when it is inside the sandbox. The brief says only that "nothing the driver sets ... overrides an argv that turns the sandbox off" (l.39). It has no cell or citation saying whether gemini-cli's sandboxed child sees the driver's `SANDBOX=""` or its own value. Ask Do to cite where gemini-cli sets `SANDBOX` for the re-launched child, and to confirm the driver's empty value doesn't make the child believe it is unsandboxed and re-launch.
- [ ] T5 Judgment — Decide whether to extend this slice beyond the two tested keys or narrow the confinement claim. With the patched env and `-s`, real v0.73.0 selected no container sandbox when the image override was empty, from either inheritance or a trusted `.env` (`docs/04-do.md:1157`, `template/src/pdca_harness/leaves.py:5976`).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Distinguish option values from subcommands so valid sandbox-on launches still get both environment protections — the driver warned and left both keys unset for `-s --prompt models`, while Gemini v0.73.0 started Docker with that prompt under the intended environment (`template/src/pdca_harness/families.py:527`, `template/src/pdca_harness/leaves.py:5927`).; T3 Runtime — Require a clean render/update and offline CI run before calling broad parity verified — frozen runs failed on a Claude publisher `PATH` mismatch that passed here on both base and patch, while local suites hit the same host `bwrap` trust failure on both, and the snapshot has no release tag for update compatibility (`gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:248`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

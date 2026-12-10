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

Review #1098, which makes the Do harness report Gemini CLI sandbox-off launches and protect the two sandbox-switch variables when the pinned CLI is asked to sandbox.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by affected file path before sign-off — the brief records an inherited keyword check, but querying all four changed paths in the one-commit snapshot returned only the synthetic base and there are no remotes or closed/rejected records to confirm coverage (`brief.md:68`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed and the new tests retained, cases failed on the missing warning and the unchanged effective sandbox variables, not on setup or imports (`template/tests/test_builder_sandbox_gemini.py:285`, `template/tests/test_builder_sandbox_gemini.py:369`, `gate-logs/C4-verify.log:537`). |
| C3 Change | PASS | The fix stays within argv diagnosis and the two environment switches, preserves the existing grants, and leaves directory widening and other sandbox inputs to their documented scope (`template/src/pdca_harness/leaves.py:5925`, `docs/04-do.md:1213`, `docs/04-do.md:1224`). |
| C4 Verification (red→green) | PASS | The same 19 tests independently produced 52 assertion failures with the patch stashed and passed with it restored, matching the frozen gate (`template/tests/test_builder_sandbox_gemini.py:193`, `gate-logs/C4-verify.log:13`, `gate-logs/C4-verify.log:683`). |
| C5 Causal adequacy | PASS | The scoped environment protection holds at process launch — real Gemini CLI 0.73.0 started Docker for both `-s` and `-s --prompt models` with both disabling values in the lane’s loaded `.env`, while an explicit-off smoke run started no container (`template/src/pdca_harness/families.py:587`, `template/src/pdca_harness/leaves.py:5927`, `template/src/pdca_harness/leaves.py:5975`). |
| T1 Structure | PASS | The warning stays advisory and uses the same deterministic argv composition as the spawn, so the change does not add a competing launch path or change acceptance control (`template/src/pdca_harness/leaves.py:205`, `template/src/pdca_harness/leaves.py:6367`). |
| T2 Shape | PASS | The patched docs passed local lint, site rendering and link audit, and the workflow’s relative-link and ADR checks also passed (`.github/workflows/docs-check.yml:40`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Confirm broad-suite parity on a clean runner — the frozen Claude publisher `PATH` failure passed locally on both trees, local rendered and offline suites instead hit the same installed `bwrap` trust failure confirmed on base, and release-tag update cases ran only in the frozen gate (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:5915`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are intentionally absent in Check, and publish reruns the substantive audit (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Limit assertion diagnostics to relevant key names and make the docs test recognize rendered headings — the expected C4 red leg logs the runner’s entire environment, which can contain secrets, and a section hidden entirely in an HTML comment passed the docs test (`template/tests/test_builder_sandbox_gemini.py:396`, `gate-logs/C4-verify.log:678`, `template/tests/test_builder_sandbox_gemini.py:430`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to accept the two-key Linux/Docker result with the documented boundaries — the Windows-like fixture does not establish that a native Windows launch keeps an empty `SANDBOX`, and other variables can still affect confinement (`template/tests/test_builder_sandbox_gemini.py:390`, `docs/04-do.md:1213`, `docs/04-do.md:1221`). |

For the native Windows residual, run this Python-to-Node check in PowerShell with both runtimes on PATH. The expected output is `[true,""]`, which is what the equivalent command returned on Linux.

```powershell
py -c "import os,subprocess; subprocess.run(['node','-p','JSON.stringify([Object.hasOwn(process.env, process.argv[1]),process.env[process.argv[1]]])','SANDBOX'],env={**os.environ,'SANDBOX':''},check=True)"
```

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — #1098 (gemini builder: argv sandbox switch + launch env)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency. Every citation is to the patched tree at `$PDCA_TARGET`.

**Verdict: I found no correctness or reuse defect in this diff that needs a human. Nothing here is NEEDS-HUMAN.**

## What I checked and found sound

- **Same argv for the screen and the spawn.**
  - `_gemini_launch` (`template/src/pdca_harness/leaves.py:5925-5930`) builds the argv it screens with `_spawn_argv`. It passes the same `extra`, `_BUILDER_STREAM` and `profile` that `_invoke` later uses (`leaves.py:6366-6368`). So the screen and the real spawn cannot read different argvs.
  - The memory-cap wrapper is added after `_spawn_argv` (`leaves.py:824-825`). It therefore never reaches the `argv[0] == gemini` test in `families.py:583`. A memory-bounded builder is not wrongly reported as unconfined.
  - `_invoke_leaf_resilient` retries the same leaf with the same `**kw` (`leaves.py:1059-1123`). The forced `SANDBOX` and `GEMINI_SANDBOX` values therefore never reach a different family.
- **The effective environment matches the launch.**
  - `_gemini_sandbox_env` (`leaves.py:5933-5979`) computes `{**os.environ, **env}`. That is what `_leaf_env` produces (`leaves.py:633-640`).
  - A key goes into `drop_env` only when it exists in `os.environ` under that exact spelling (`leaves.py:5970-5971`). That matches the exact-match filter in `_inherited_env` (`leaves.py:627-630`).
  - `SANDBOX` is kept present and empty rather than dropped. That closes the `.env` presence-rule hole described in the brief.
  - A mixed set of `GEMINI_SANDBOX` spellings on a case-insensitive host comes down to one upper-case key, and an enabling backend value is kept (`leaves.py:5975-5978`).
- **The argv reader fails closed.**
  - In both parses, any option spelling the reader does not know goes to `unread` (`families.py:543-546`). So does a value-taking option that gets no value (`families.py:555-557`).
  - Anything in `unread` produces the line (`families.py:595-599`). The `---sandbox=false` case from iteration 1 is covered: its body `-sandbox` is not a known name.
  - The option-value-vs-subcommand case from iteration 2 is handled. `-s` is read as an unknown string option in the first parse, so it swallows `models` (`families.py:549-554`). The subcommand check reads only the first parse's positionals (`families.py:612`).
- **An explicit off is respected.** When the argv says off, `_gemini_launch` returns before `_gemini_sandbox_env` runs (`leaves.py:5928-5929`). The environment is left alone, and `test_an_off_keeps_the_inherited_switch` covers this.
- **The tests can fail.** C4 (`gate-logs/C4-verify.log`) shows the suite red with the production change reverted and green with it applied. The tests assert on `_leaf_env(overlay, drop_env)`, not on the overlay, as the brief requires (`template/tests/test_builder_sandbox_gemini.py:121`).
- **The T3 failure is not from this patch.** The only failing test is `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`['PATH'] != []`, `gate-logs/T3-suite.log:2107`, `:5915`). That is host-dependent issue #1066, as the iteration 3 carry-forward says. The `test_render_then_slice` failure (`gate-logs/T3-suite.log:83`) is the rendered instance running that same suite. The patch does not touch the publisher PATH.

## Minor (P3, not NEEDS-HUMAN; fix if convenient)

- `template/src/pdca_harness/leaves.py:4908-4909`: the comment on `_Launch.profile` still reads "claude's built-in, or the one a codex argv was read on (#1031)". The patch now also sets this field for gemini (`leaves.py:5929-5930`). Adding "or gemini's (#1098)" would keep the comment accurate. This is a comment only and changes no behaviour.
- `template/tests/test_builder_sandbox_gemini.py:430-433`: the docs-presence test finds where the section ends by matching heading prefixes. It ignores code fences, which is the rubric's "hand-written Markdown parsing" class. Today the section has no fenced block, so the test is correct as written. I'm noting it only because the rubric names the class, and it does not need to be fixed in this PR.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm prior art by affected file path before sign-off — the brief records an inherited keyword check, but querying all four changed paths in the one-commit snapshot returned only the synthetic base and there are no remotes or closed/rejected records to confirm coverage (`brief.md:68`).
- [x] T3 Runtime — Confirm broad-suite parity on a clean runner — the frozen Claude publisher `PATH` failure passed locally on both trees, local rendered and offline suites instead hit the same installed `bwrap` trust failure confirmed on base, and release-tag update cases ran only in the frozen gate (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:5915`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [x] T5 Judgment — Limit assertion diagnostics to relevant key names and make the docs test recognize rendered headings — the expected C4 red leg logs the runner’s entire environment, which can contain secrets, and a section hidden entirely in an HTML comment passed the docs test (`template/tests/test_builder_sandbox_gemini.py:396`, `gate-logs/C4-verify.log:678`, `template/tests/test_builder_sandbox_gemini.py:430`).
- [x] Validation — fitness-to-purpose — Decide whether to accept the two-key Linux/Docker result with the documented boundaries — the Windows-like fixture does not establish that a native Windows launch keeps an empty `SANDBOX`, and other variables can still affect confinement (`template/tests/test_builder_sandbox_gemini.py:390`, `docs/04-do.md:1213`, `docs/04-do.md:1221`).
- [x] **The thread record is not in this bundle, so the gemini-cli facts can't be checked here.** The bundle has no `notes.json` and no `sources/`. Every gemini-cli rule the brief relies on (`gemini.tsx:706`, `sandboxConfig.ts:47-49`, `config.ts:680-682`, `settings.ts:618-656`, `settings.ts:789`) and the ruling quote ("go with A, we don't want to parse the .env file") both point to `sources/rulings.md` *in #1032's bundle*. I couldn't check whether the brief matches the ruling, or whether a prior attempt or maintainer constraint in that thread was left out. Either copy the ruling and the gemini-cli facts into this child's `sources/`, or have the human confirm them at sign-off.
- [x] **The `.env` defence depends on an unchecked meaning of "lacks", and the brief asks Do to check the wrong side.** Production reads no `.env` (brief l.15, l.42). So the only way a `.env` `SANDBOX=1` can be beaten is for the effective env to hold `SANDBOX` with a falsy value, almost certainly the empty string. Dropping the key would let the `.env` fill it. That works only if gemini-cli's `.env` loader at `settings.ts:789` skips a key that is *present but empty* (a `hasOwn`/`in` test). If the loader uses a truthiness test (`if (!process.env[k])`), it overwrites `SANDBOX=""` with `1`, and the sandbox is off again. The "Citations expected" line (l.46) only asks Do to confirm that gemini-cli's *readers* of `SANDBOX` treat empty as unset (`index.ts:60`, `gemini.tsx:706`, …). It never asks about the *loader's* presence test. The test models that presence test from the brief's own wording ("present (even if empty)", l.19), so the gated suite can't catch it being wrong. Add an explicit Do obligation to quote `settings.ts:789` verbatim and show it is a presence test, not a truthiness test.
- [x] **The success criterion grades the fix against a model of gemini-cli that the brief itself writes.** "What gemini-cli reads" (l.19) is computed inside the test from the brief's absent-key rule. The `.env` and env cells (l.25-29) therefore show only that the driver's env agrees with that model. They don't show that a real gemini-cli v0.73.0 stays sandboxed. That's acceptable for a gated suite that fakes the builder, but the invariant (l.15: "can[not] talk that process out of its sandbox") is stronger than anything the criterion checks. Either weaken the invariant to "under gemini-cli v0.73.0's rules as cited", or add a non-gated, reviewer-run check against a real gemini-cli to build-notes.
- [x] **The falsifiability claim "the argv cells are red" (l.31) is only partly true.** With production reverted, `_unconfined_why` returns `""`, so there is no line. That makes the *off/absent* cells red. The *on* cells (`-s`, `--sandbox`, `--sandbox=true`, off-then-on, with a clean env, which expect "no line", l.23) stay **green** on revert. They are guards, like the `docker` cell, and C4 will report them that way. The brief should list them as green-both-ways so a C4 run doesn't look like it contradicts the plan.
- [x] **The case-insensitive-host cell has no defined fake, so it could pass trivially.** In l.29 the effective env is "`_leaf_env(...)` evaluated under the cell's `os.environ`" (l.18). On the Linux CI host, `os.environ` and `_leaf_env`'s dict merge (`leaves.py:588`, `:598`) are case-sensitive. The brief doesn't say what the test patches to "fake" Windows/Cygwin/MSYS (`sys.platform`? `os.name`? a new production predicate reached by `getattr`?). It also doesn't say how the test checks that the *launched* env, which Windows folds case-insensitively, has no truthy `sandbox`. If Do invents the seam, the cell can pass without the production code handling case at all. Either name the seam, or move the Cygwin/MSYS branch, a separate platform-detection change, out of scope.
- [x] **The scope goes past "one logical fix".** Besides the argv reading and the launch-env keys, l.40 adds (a) new gemini fields in `families.py`, "validated the same way as #1031's keys", which is validation code that only exists in unmerged #1031 (PR #1096). It also adds (b) a `docs/04-do.md` note, and l.29 adds (c) case-insensitive-host handling that covers Cygwin/MSYS launching a Windows binary. (a) ties this child's API to #1031's final shape. (c) is a platform-detection feature in its own right. Each one is review surface for Do. Consider dropping (a) unless the argv reader needs it, and splitting off (c) or stating it more narrowly.
- [x] **The target and base can drift apart.** The target is "`main` (main only)" (l.34), but the code has to be built on `main` + #1031 through `$PDCA_VERIFY_BASE`. #1031 is COMPLETE but **not merged** (l.49). Both changes rewrite `_builder_launch`'s non-claude branch (`leaves.py:5711-5725` on this checkout) and `families.py:125-129`. If #1096 changes or merges after Do, this child's PR will conflict or need a rebase, and the citation pin on `f475324` (l.35) won't match any base the PR lands on. The brief should say what happens if #1096 is revised before this merges: re-run Do, or rebase only.
- [x] **A side effect of the expected mechanism isn't covered.** Forcing `SANDBOX=""` and/or `GEMINI_SANDBOX=true` into the builder env also passes them to every process the builder starts, such as tests and tools that run inside the gemini sandbox. Those processes may read `SANDBOX` themselves; gemini-cli sets it to the container name when it is inside the sandbox. The brief says only that "nothing the driver sets ... overrides an argv that turns the sandbox off" (l.39). It has no cell or citation saying whether gemini-cli's sandboxed child sees the driver's `SANDBOX=""` or its own value. Ask Do to cite where gemini-cli sets `SANDBOX` for the re-launched child, and to confirm the driver's empty value doesn't make the child believe it is unsandboxed and re-launch.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Decide whether to extend this slice beyond the two tested keys or narrow the confinement claim. With the patched env and `-s`, real v0.73.0 selected no container sandbox when the image override was empty, from either inheritance or a trusted `.env` (`docs/04-do.md:1157`, `template/src/pdca_harness/leaves.py:5976`).
- [x] T5 Judgment — Decide whether to accept the two-key guarantee or reopen Plan for a reliable container-confinement claim — the documented container image override can still prevent a sandbox from starting without triggering this warning (`docs/04-do.md:1197`, `template/src/pdca_harness/leaves.py:5930`).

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
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (#1098 sign-off): gemini sandbox test should print only the relevant env key names on failure (not the whole runner env, which lands in gate logs), and the docs-presence test should ignore HTML-commented sections.

# Result — issue 1032 / builder-sandbox-gemini-argv-and-env-confinement

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the gated suite, with a faked builder.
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
- Repo + branch target: eduralph/pdca-harness @ main (main only; no backport. #1029 is merged on `main`; the other prerequisites fold in through `$PDCA_VERIFY_BASE`)
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: Fixed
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

Review #1032, which makes Gemini Do warn when confinement cannot be established from its launch arguments or dotenv files, and pins the sandbox settings it passes to the child.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable outcomes for the warning, effective environment, dotenv search set, and operator grants, while leaving additional Gemini confinement channels out of scope (`brief.md:14`, `brief.md:20`, `brief.md:26`, `brief.md:33`, `brief.md:60`). |
| C2 Reproduction (red pre-fix) | PASS | Stashing only production changes left 25 tests runnable and yielded 51 assertion failures, including the inherited-environment failures even with sandbox argv present (`template/tests/test_builder_sandbox_gemini.py:319`, `gate-logs/C4-verify.log:445`, `gate-logs/C4-verify.log:705`). |
| C3 Change | PASS | The change is confined to the Gemini Do launch and its documentation and tests. It reuses the actual spawn argv and retains the existing bundle and output grants without changing gate, STOP, or config policy (`template/src/pdca_harness/leaves.py:5795`, `template/src/pdca_harness/leaves.py:5957`, `docs/04-do.md:1182`). |
| C4 Verification (red→green) | PASS | Restoring the patch made all 25 supplied cases pass, matching both frozen legs. This verifies the harness behaviors covered by those cases, not a live Gemini sandbox (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:705`, `template/tests/test_builder_sandbox_gemini.py:348`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep the warning quiet when a valid dotenv file sets neither sandbox key. A lowercase variable produced a false `ran unconfined` warning in a Linux Do, where the variable is distinct from the sandbox setting, and the negative test misses it (`template/src/pdca_harness/leaves.py:5930`, `template/src/pdca_harness/leaves.py:6063`, `template/tests/test_builder_sandbox_gemini.py:417`). |
| T1 Structure | PASS | Both the offline and rendered suites discover the regression module. It imports the shipped driver, creates real Git lane state, and uses the real spawn path for the child-environment assertion (`tests/test_render_and_run.py:78`, `template/tests/test_builder_sandbox_gemini.py:57`, `template/tests/test_builder_sandbox_gemini.py:188`, `template/tests/test_builder_sandbox_gemini.py:370`). |
| T2 Shape | PASS | The patched docs passed lint, site rendering and link audit, and the local rerun also passed the host's checker tests and base-copy relative-link and ADR checks (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`, `.github/workflows/docs-check.yml:34`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to require a clean broader rerun on a release-tagged host. Both frozen reds are in the unchanged Claude publisher PATH assertion, while the local rendered and offline runs fail on the host's installed bwrap copy, which also fails without this patch (`gate-logs/T3-suite.log:2105`, `gate-logs/T3-suite.log:5912`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The frozen gate deferred its substantive audit to the required publish rerun (`check-gates.json:96`, `gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm by affected file path that upstream has not already merged or rejected equivalent work. The local search yielded only the synthetic base commit and the frozen bundle contains no closed or rejected PR file-list evidence (`docs/05-check.md:1058`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the warning-only behavior and documented gaps are acceptable on the supported Gemini release and backend. The local environment had no Gemini executable on PATH and the regression uses a stand-in, so the results do not demonstrate actual backend startup or isolation (`template/tests/test_builder_sandbox_gemini.py:348`, `docs/04-do.md:1177`, `docs/04-do.md:1180`). |

The production-path scan confirmed the imports against the checkout, as did the frozen oracle (`gate-logs/C5-prod-path.log:10`). In an extra run through the shipped lane fixture, a home dotenv file containing `sandbox=demo` emitted one warning. A separate benign multiline value containing a line that looked like a sandbox assignment also emitted one. An ordinary unrelated variable emitted none. The scanner deliberately overmatches quoted content as documented, but for the POSIX case it should at least distinguish actual key names and test that the warning stays quiet (`docs/04-do.md:1169`, `template/src/pdca_harness/leaves.py:5930`).

The real Copier interpreter rendered the local template. Its generated suite and the direct offline suite each had one failure, the bwrap test. A focused baseline rerun reproduced that failure and passed the Claude PATH case both before and after the patch. Local release-update coverage was skipped because the disposable checkout had no release tags. The frozen run did execute and pass the five release-update tests (`tests/test_update_compat.py:243`, `gate-logs/T3-suite.log:67`).

The affected-path history search covered `docs/04-do.md`, `template/src/pdca_harness/families.py`, `template/src/pdca_harness/leaves.py`, and `template/tests/test_builder_sandbox_gemini.py`. The only ref was the synthetic pre-fix snapshot, so this search establishes neither merged nor rejected prior art.

If a live smoke test is required, record `gemini --version` in a disposable rendered instance with the intended backend. Set `[leaves.builder]` to command mode with family `gemini` and `argv = ["gemini", "-s"]`, then run `pdca run <issue-id>` on a harmless PLANNED bundle in a clean lane and home. Look for actual startup of the selected backend and no `ran unconfined` line. The absence of that line alone is not proof of confinement (`template/pdca.toml.jinja:516`, `docs/08-command-reference.md:106`, `docs/04-do.md:1177`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1032 (gemini builder: argv + env + `.env` confinement)

Lenses: correctness bugs the patch introduces, and reuse/simplification. Every citation is on `$PDCA_TARGET` (patched head).

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5960-5962`: the env pin checks only `on` and ignores `_off`. So an argv that has `-s` and also turns the sandbox off still gets `GEMINI_SANDBOX=true` in its launch env. Examples: `-s --no-sandbox`, `-s --no-s`, `-s -s5`, or a `[families.gemini]` `effort_argv = ["--no-sandbox"]` over a `-s` argv. By the patch's own reading, gemini-cli lets `GEMINI_SANDBOX` override its argv (docs/04-do.md, "lets `GEMINI_SANDBOX` override what its argv says"), so the driver silently overrides the operator's explicit `--no-sandbox`. Two consequences:
  1. The "ran unconfined" line says the argv "carries `--no-sandbox`, which switches the sandbox off" (`families.py` `gemini_argv_unconfined`), but the builder actually runs sandboxed. The one warning line misreports what happened.
  2. An operator who added `--no-sandbox` because no container backend exists on the host (the override in `tests/test_builder_sandbox_gemini.py:315`) now gets a gemini that tries to start a sandbox, which may fail to launch, instead of the warned-unconfined run they configured.

  The brief's pin cells all use a clean `-s` argv, so it does not decide this case. Suggested fix: pin only when `on and not off`, which matches the reported reason. Then add a cell asserting that the effective env for `["gemini", "-s", "--no-sandbox"]` does not get pinned to `true`. Today `tests/test_builder_sandbox_gemini.py:296` asserts only the line, not the env. Low severity, because it fails toward *more* confinement, but the line and the behaviour disagree.

- `template/src/pdca_harness/leaves.py:5964`: `_leaf_env(env, drop) or {}`. `drop` is the non-empty `("SANDBOX",)`, so `_leaf_env` never returns `None` here (`leaves.py:633-640`) and the `or {}` is dead. Trivial simplification, P3, no action required.

## Checked and clean

- **Retry `.env` re-scan** (`leaves.py:6443-6449`). `nonlocal unconfined` is updated before the final `_after_builder(d, unconfined, …)` (`:6488`), so a `.env` planted between attempts reaches the single line. The `found not in unconfined` check stops launch-time findings from repeating. The retry cell does exercise it: the lane is fresh and the plant happens between `prompt(1)` and `prompt(2)`.
- **`_dotenv_sandbox_key`** (`leaves.py`, `_dotenv_sandbox_key`). Opening with `O_NONBLOCK` means a FIFO never blocks. The read is capped, `fd` is always closed in `finally`, and any error other than a missing file counts as a finding (fail closed, as the brief asks). The regex has no nested quantifiers, so scanning stays linear.
- **`_gemini_unconfined`**. A NUL from `%00` raises `ValueError` inside `_plain`/`realpath`; it is caught and counted. A driver grant is excluded only when *every* spelling stays inside `d`/`staging`, so a symlink escaping the bundle is caught (and has a test cell). It deliberately does not reuse `_codex_unconfined` (`leaves.py:5878`): the fenced set differs (gemini keeps the bundle grant) and so does path resolution (`resolvePath` / `decodeURIComponent`), so no shared helper is being missed.
- **Gates.** C4 is red without the fix and green with it (`gate-logs/C4-verify.log`, 51 failures before the fix). T3's reds are the claude publisher PATH check (`test_leaf_workspace_admission`, family=`claude`, at `gate-logs/T3-suite.log:2106` and `:5913`), the same one rounds 1 and 2 traced to unchanged code. The root suite's `test_render_then_slice` (`:83`) fails because a rendered run it starts exits non-zero. I did not trace which test in that run failed, but the frozen log names no gemini test. The gemini code paths do not touch either test, and the log never mentions gemini.

Apart from the one `[impl]` item above, the diff is clean on both lenses.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Keep the warning quiet when a valid dotenv file sets neither sandbox key. A lowercase variable produced a false `ran unconfined` warning in a Linux Do, where the variable is distinct from the sandbox setting, and the negative test misses it (`template/src/pdca_harness/leaves.py:5930`, `template/src/pdca_harness/leaves.py:6063`, `template/tests/test_builder_sandbox_gemini.py:417`).
- [ ] T3 Runtime — Decide whether to require a clean broader rerun on a release-tagged host. Both frozen reds are in the unchanged Claude publisher PATH assertion, while the local rendered and offline runs fail on the host's installed bwrap copy, which also fails without this patch (`gate-logs/T3-suite.log:2105`, `gate-logs/T3-suite.log:5912`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [ ] T5 Judgment — Confirm by affected file path that upstream has not already merged or rejected equivalent work. The local search yielded only the synthetic base commit and the frozen bundle contains no closed or rejected PR file-list evidence (`docs/05-check.md:1058`).
- [ ] Validation — fitness-to-purpose — Decide whether the warning-only behavior and documented gaps are acceptable on the supported Gemini release and backend. The local environment had no Gemini executable on PATH and the regression uses a stand-in, so the results do not demonstrate actual backend startup or isolation (`template/tests/test_builder_sandbox_gemini.py:348`, `docs/04-do.md:1177`, `docs/04-do.md:1180`).
- [ ] `template/src/pdca_harness/leaves.py:5960-5962`: the env pin checks only `on` and ignores `_off`. So an argv that has `-s` and also turns the sandbox off still gets `GEMINI_SANDBOX=true` in its launch env. Examples: `-s --no-sandbox`, `-s --no-s`, `-s -s5`, or a `[families.gemini]` `effort_argv = ["--no-sandbox"]` over a `-s` argv. By the patch's own reading, gemini-cli lets `GEMINI_SANDBOX` override its argv (docs/04-do.md, "lets `GEMINI_SANDBOX` override what its argv says"), so the driver silently overrides the operator's explicit `--no-sandbox`. Two consequences:
- [ ] **The `SANDBOX=1` cell is not falsifiable as written: it is green on the reverted tree.** The Falsifiability bullet says that with the change reverted "the env passes through, so `GEMINI_SANDBOX=false` / `SANDBOX=1` are still in the recorded `env`". The code does not work that way. The `env` that Do hands to `_invoke_leaf_resilient` is an overlay holding only `PDCA_WORKTREE`, the output var and the `gh` shim `PATH` (`leaves.py:4105`, `:4130`, `:4134`; `guard.shim_env` builds it from `env or {}`, `guard.py:55`). The inherited environment is merged in later, inside `_invoke` (`_leaf_env`, `leaves.py:590-597`). So `SANDBOX=1` set in `os.environ` never appears in the recorded `env` on the reverted tree, and the assertion "the recorded `env` has no `SANDBOX`" passes before any fix. A key can only be removed through `_invoke`'s `drop_env` kwarg (`leaves.py:713`, `:751`, `:773`), and the brief's fixture does not record it: it records only "`workdir`, `extra_argv`, `env` and a call count". The fix: have the fixture record `drop_env` (or the effective `_leaf_env(env, drop_env)`), and assert on that.
- [ ] **The `GEMINI_SANDBOX=false` cell can be satisfied by the wrong implementation.** It is red on revert, but only because the key is absent from the overlay, not because `false` "passes through". The overlay is laid over the inherited env (`{**_inherited_env(drop), **(env or {})}`, `leaves.py:597`), so writing `GEMINI_SANDBOX=true` into the overlay does override the inherited value. The asserted behaviour is still right. But the brief's stated reason for the red is false, and reviewers will check the reason. The brief should restate the cell against the effective child environment.
- [ ] **Every `path:line` the brief cites in `leaves.py` and `worktree.py` is stale on the target, and two now point at unrelated code.** The brief cites the following against `cb3131b`:
- [ ] **The dependency picture is inconsistent.** Falsifiability says the C4 base is "`$PDCA_VERIFY_BASE`: #1029, #1030, #1031". But `Depends on` lists only `1029, 1031`, `dependency-state.json` has no entry for #1030, and the Ordering note says #1030 was split on 2026-12-06 (its claude child is #1054, which appears only under `Conflicts with`). Either #1030 (or #1054) belongs in `Depends on`, or it should come out of the verify-base sentence. Also, #1031 is `PLANNED`, not `COMPLETE` (`dependency-state.json`). The brief's reuse of #1031's `families.py` new-key `ValueError` rule and its codex-only bundle-grant rewrite of `leaves.py:4118-4129` cannot be checked against the target yet. If #1031's shape changes at its own review, this brief's `families.py` validation cell and launch-block edits are stranded.
- [ ] **The search set contradicts itself for locations the source check finds.** Success criterion → `.env` files puts "any further location the source check finds" in the guarded search set. But the Source-check bullet says that if the source shows a channel the brief does not cover, Do "records it … as a NEEDS-HUMAN item and does not change the cells". So a newly found `.env` location is in scope for production code but has no cell, which is guard code that no gate can falsify. The brief should pick one: either drop that phrase from the search set (record only), or require a cell for each location added.
- [ ] **Provenance cannot be checked inside the bundle.** The only record of the human's ruling ("GEMINI_SANDBOX / SANDBOX env and a planted .env in the lane …") is in `/home/eddie/development/pdca-harness/pdca-pdca/results/issue_977/...` (`SUMMARY.md:235`, `split-proposal.md:57-71`). No `notes.json` or `sources/` exists here, so the quoted ruling and the "human-confirmed strict chain" could not be checked against the thread. The human should confirm the quote at sign-off, or the brief should copy the relevant excerpt into `sources/`.
- [ ] T5 Judgment — Decide whether retaining a named backend at spawn is sufficient — the fixture proves the inherited value reaches Gemini, but the pinned CLI can normalize it to `true` after parsing argv and before choosing the backend (`template/tests/test_builder_sandbox_gemini.py:257`, `docs/04-do.md:1146`). [Pinned CLI normalization](https://github.com/google-gemini/gemini-cli/blob/47337ee168e88a99efc7a3f88fefcb539156d9e6/packages/cli/src/config/config.ts#L663-L682), [startup order](https://github.com/google-gemini/gemini-cli/blob/47337ee168e88a99efc7a3f88fefcb539156d9e6/packages/cli/src/gemini.tsx#L618-L710)
- [ ] T5 Judgment — Decide whether the documented provider settings and alternate home belong in a follow-up before relying on warning silence in those configurations — they can change what Gemini loads or what it can reach outside the brief's coverage (`docs/04-do.md:1177–1184`).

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep the warning quiet when a valid dotenv file sets neither sandbox key. A lowercase variable produced a false `ran unconfined` warning in a Linux Do, where the variable is distinct from the sandbox setting, and the negative test misses it (`template/src/pdca_harness/leaves.py:5930`, `template/src/pdca_harness/leaves.py:6063`, `template/tests/test_builder_sandbox_gemini.py:417`).; T3 Runtime — Decide whether to require a clean broader rerun on a release-tagged host. Both frozen reds are in the unchanged Claude publisher PATH assertion, while the local rendered and offline runs fail on the host's installed bwrap copy, which also fails without this patch (`gate-logs/T3-suite.log:2105`, `gate-logs/T3-suite.log:5912`, `template/tests/test_leaf_sandbox_install.py:1299`).; `template/src/pdca_harness/leaves.py:5960-5962`: the env pin checks only `on` and ignores `_off`. So an argv that has `-s` and also turns the sandbox off still gets `GEMINI_SANDBOX=true` in its launch env. Examples: `-s --no-sandbox`, `-s --no-s`, `-s -s5`, or a `[families.gemini]` `effort_argv = ["--no-sandbox"]` over a `-s` argv. By the patch's own reading, gemini-cli lets `GEMINI_SANDBOX` override its argv (docs/04-do.md, "lets `GEMINI_SANDBOX` override what its argv says"), so the driver silently overrides the operator's explicit `--no-sandbox`. Two consequences:. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

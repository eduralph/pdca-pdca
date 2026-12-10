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

Review issue #1032, which makes Gemini Do check the launch argv and directory grants, pin the child’s sandbox environment, and warn when dotenv files undermine the confinement claim.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an observable warning contract, a fixed dotenv search set, and exact effective-environment assertions that distinguish operator grants from the driver’s own grants (`brief.md:20`, `brief.md:26`, `brief.md:33`). |
| C2 Reproduction (red pre-fix) | PASS | With the production hunks stashed and the test retained, 14 tests ran with 18 assertion failures and no errors. Missing warnings, the inherited false value, and the retained `SANDBOX` each failed independently (`reviewer-red.log:169`, `reviewer-red.log:181`, `reviewer-red.log:242`). |
| C3 Change | PASS | The change stays in Gemini command-mode Do and preserves the bundle grant and lane behavior. It adds no new configuration key, changes no other family’s launch decision, and leaves the warning advisory (`template/src/pdca_harness/leaves.py:5794`, `docs/04-do.md:1160`, `docs/04-do.md:1163`). |
| C4 Verification (red→green) | PASS | After the stash was popped, all 14 focused tests passed without skips, matching both frozen gate legs. This verifies the fake-builder contract, not live Gemini confinement (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:257`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the warning honor valid dotenv syntax and add a regression case — the pinned dotenv parser recognized a BOM-prefixed assignment with a benign enabling value, but the harness scanner reported no key. The current location tests use plain UTF-8 only (`template/src/pdca_harness/leaves.py:5922`, `template/src/pdca_harness/leaves.py:6017`, `template/tests/test_builder_sandbox_gemini.py:265`). [Pinned dotenv parser](https://github.com/motdotla/dotenv/blob/v17.1.0/lib/main.js#L36-L49) |
| T1 Structure | PASS | Classification uses the same argv composer as spawn, and retry scanning follows the existing lane and bundle checks without adding a bypass or changing their outcomes (`template/src/pdca_harness/leaves.py:817`, `template/src/pdca_harness/leaves.py:5945`, `template/src/pdca_harness/leaves.py:6379`, `template/src/pdca_harness/leaves.py:6400`). |
| T2 Shape | PASS | Docs lint, the 76-page render and internal-link audit, and all six docs CI tests passed locally. Both frozen docs gates agree (`docs/04-do.md:1127`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to require a clean broader rerun on a representative host — both frozen reds trace to an unchanged Claude publisher PATH mismatch, while the local rendered and offline suites each failed only on the host’s untrusted installed bwrap copy. Neither failure implicates the Gemini patch (`gate-logs/T3-suite.log:2107`, `gate-logs/T3-suite.log:5915`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check. The required `contribcheck` reruns at publish and owns the substantive verdict (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether retaining a named backend at spawn is sufficient — the fixture proves the inherited value reaches Gemini, but the pinned CLI can normalize it to `true` after parsing argv and before choosing the backend (`template/tests/test_builder_sandbox_gemini.py:257`, `docs/04-do.md:1146`). [Pinned CLI normalization](https://github.com/google-gemini/gemini-cli/blob/47337ee168e88a99efc7a3f88fefcb539156d9e6/packages/cli/src/config/config.ts#L663-L682), [startup order](https://github.com/google-gemini/gemini-cli/blob/47337ee168e88a99efc7a3f88fefcb539156d9e6/packages/cli/src/gemini.tsx#L618-L710) |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether warning-only screening with the documented residual grants is enough, or require a live smoke run — Gemini CLI was not installed here and all focused tests replace its launch, so no deployed sandbox or backend was observed (`brief.md:65`, `template/tests/test_builder_sandbox_gemini.py:186`, `docs/04-do.md:1160`). |

**Runtime evidence.** The frozen root failure is the rendered copy of the same publisher test that failed in the offline driver suite. It passed on both local trees. Simulating the pre-existing trusted bwrap PATH insertion reproduced the frozen `['PATH']` mismatch in the Claude subcase. The base and patched publisher and spawn functions are unchanged. The local offline rerun ran 3,757 tests and the Copier-backed root rerun ran 47 tests, including the rendered-suite check. Both failed on the copy’s ownership check in this sandbox, where the installed copy is presented as `nobody:nogroup` (`template/src/pdca_harness/leaves.py:692`, `template/src/pdca_harness/leaves.py:830`, `template/src/pdca_harness/leaves.py:10226`, `reviewer-driver.log:3778`, `reviewer-root-copier.log:2028`).

**Prior art.** Checked `main` history by all four affected paths and compared those paths against changed-file lists for all 12 unmerged PRs among 388 closed PRs. Five unmerged PRs touched an affected path. Their relevant hunks showed no competing Gemini argv or dotenv fix. The nearest was #1088, a backport of the earlier Do worktree and Git-state guard, not this change. [Main history for leaves.py](https://github.com/eduralph/pdca-harness/commits/main/template/src/pdca_harness/leaves.py), [closed backport](https://github.com/eduralph/pdca-harness/pull/1088)

**Optional live smoke test for sign-off.** In a disposable rendered instance with the deployed Gemini CLI and sandbox backend, configure the working Gemini builder command with `-s`. Run `pdca flow <first-id> --no-publish --no-act` on a fresh PLANNED bundle with a harmless task and clean dotenv search set. Check the actual backend in the vendor or container logs and confirm there is no Gemini `ran unconfined` line. Add a plain, benign `GEMINI_SANDBOX=true` assignment to the lane’s ignored `.env`, then run the same command with a second fresh PLANNED bundle for that target. Confirm exactly one Gemini warning naming the file and independently observe the backend again (`docs/04-do.md:1151`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue #1032 (gemini builder argv, env and `.env` confinement)

Two lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Every line number below is in the patched target at `$PDCA_TARGET`.

## Correctness

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5922`: an adversarial `.env` can get past the `.env` guard by changing the whitespace around the key. `_DOTENV_SANDBOX_KEY` allows only `[ \t]` before the key, after `export` and before `=`/`:`. dotenv's `LINE` regex uses JS `\s` in all three places, and JS `\s` also matches `\v`, `\f`, NBSP and a BOM (`﻿`). I checked this against node: `"﻿SANDBOX=1"`, `"\vSANDBOX=1"`, `"\fSANDBOX=1"` and `" SANDBOX=1"` all parse as key `SANDBOX` under dotenv's regex. The patch's regex matches none of them.
  - Why it matters: `SANDBOX` is the key the env pin cannot defend. It is dropped (`drop_env`, `:5953`), so the environment lacks it, so the `.env` value takes effect. A builder attempt that writes `\vSANDBOX=1` into its lane `.env` switches off gemini-cli's sandbox for the retry and for every later Do in that lane. No "ran unconfined" line appears, and the brief makes that line the guarantee.
  - Fix: match the JS whitespace set, e.g. `[\s﻿]*` in place of `[ \t]*` (Python's `\s` in str mode already covers `\v`, `\f` and NBSP), and `[\s﻿]+` after `export`.
  - Add a cell for this: a lane `.env` whose key is preceded by `\v` or a BOM.
- `template/src/pdca_harness/families.py` (`gemini_dirs`, added at patch line 157; locate it by name): it takes exactly one word after a bare `--include-directories`. If gemini-cli declares this option `type: 'array'` and yargs parses arrays greedily, then `--include-directories /ok /instance/root` grants both directories and the widening check sees only `/ok`. The build cites `config.ts:469-476` for "one directory or a comma-separated list per use". Please confirm that the option is not greedy at 47337ee. If it is, read every following non-option word. This argv is set by the operator, so it is low severity.
- `docs/04-do.md:1148-1149`: the text says "An argv without `-s` is launched with its environment as it was". But `_gemini_launch` drops `SANDBOX` unconditionally (`leaves.py:5953`), and the sentence just before says so. The code is safe; only the doc wording is inconsistent. Say "with its `GEMINI_SANDBOX` as it was" or similar. This is a P3 docs nit.
- `template/tests/test_builder_sandbox_gemini.py` (`_Lane.setUp`, patch lines 544-551): the host-`.env` skip ignores an ancestor `.env` it cannot read (`except OSError: pass`). Production flags that same file ("could not be read", `leaves.py:_dotenv_sandbox_key`). On such a host every no-line cell would fail spuriously instead of skipping. Skip on `PermissionError` too. This is a P3 test robustness issue.

## Reuse and simplification

- `families.py` `gemini_sandbox_signals` and `gemini_dirs` (patch lines 111-177): each has its own copy of the same argv walk (stop at `--`, split on `=`, take the next word as the value). `codex_options` (`families.py:238`) already does this for codex. One shared tokenizer for gemini (or a generalized `codex_options`) would remove the duplicate loop and keep the two readers consistent on `--` and `=` handling. This is a P3 and not blocking.

## Gate evidence

- T3 (`gate-logs/T3-suite.log`, not gating) fails in `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`. The failing subtest is `family='claude'`, and the `PATH` value differs between the git probe and the leaf env. The root suite's `test_render_then_slice` also fails, apparently on that same driver-suite run, with 529 retries in its output. The patch does not touch the publisher path or `_with_sandbox_bin`, and this host has `/usr/local/lib/pdca-harness/sandbox-bin`. That points to a host or environment cause, not this diff. I did not file it as a finding, but the human should confirm it also fails on the base before treating T3 as unrelated.

Apart from the above, the diff is clean on both lenses. Specifically:

- The retry re-scan correctly joins `unconfined` before `_after_builder`'s `finally` (`leaves.py:6400-6405`).
- The FIFO, directory and size-cap handling in `_dotenv_sandbox_key` is sound.
- The driver's own grants are correctly excluded from the widening check.
- `drop_env` is threaded through to `_invoke` (`leaves.py:6432`).
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make the warning honor valid dotenv syntax and add a regression case — the pinned dotenv parser recognized a BOM-prefixed assignment with a benign enabling value, but the harness scanner reported no key. The current location tests use plain UTF-8 only (`template/src/pdca_harness/leaves.py:5922`, `template/src/pdca_harness/leaves.py:6017`, `template/tests/test_builder_sandbox_gemini.py:265`). [Pinned dotenv parser](https://github.com/motdotla/dotenv/blob/v17.1.0/lib/main.js#L36-L49)
- [ ] T3 Runtime — Decide whether to require a clean broader rerun on a representative host — both frozen reds trace to an unchanged Claude publisher PATH mismatch, while the local rendered and offline suites each failed only on the host’s untrusted installed bwrap copy. Neither failure implicates the Gemini patch (`gate-logs/T3-suite.log:2107`, `gate-logs/T3-suite.log:5915`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [ ] T5 Judgment — Decide whether retaining a named backend at spawn is sufficient — the fixture proves the inherited value reaches Gemini, but the pinned CLI can normalize it to `true` after parsing argv and before choosing the backend (`template/tests/test_builder_sandbox_gemini.py:257`, `docs/04-do.md:1146`). [Pinned CLI normalization](https://github.com/google-gemini/gemini-cli/blob/47337ee168e88a99efc7a3f88fefcb539156d9e6/packages/cli/src/config/config.ts#L663-L682), [startup order](https://github.com/google-gemini/gemini-cli/blob/47337ee168e88a99efc7a3f88fefcb539156d9e6/packages/cli/src/gemini.tsx#L618-L710)
- [ ] Validation — fitness-to-purpose — Decide whether warning-only screening with the documented residual grants is enough, or require a live smoke run — Gemini CLI was not installed here and all focused tests replace its launch, so no deployed sandbox or backend was observed (`brief.md:65`, `template/tests/test_builder_sandbox_gemini.py:186`, `docs/04-do.md:1160`).
- [ ] `template/src/pdca_harness/leaves.py:5922`: an adversarial `.env` can get past the `.env` guard by changing the whitespace around the key. `_DOTENV_SANDBOX_KEY` allows only `[ \t]` before the key, after `export` and before `=`/`:`. dotenv's `LINE` regex uses JS `\s` in all three places, and JS `\s` also matches `\v`, `\f`, NBSP and a BOM (`﻿`). I checked this against node: `"﻿SANDBOX=1"`, `"\vSANDBOX=1"`, `"\fSANDBOX=1"` and `" SANDBOX=1"` all parse as key `SANDBOX` under dotenv's regex. The patch's regex matches none of them.
- [ ] **The `SANDBOX=1` cell is not falsifiable as written: it is green on the reverted tree.** The Falsifiability bullet says that with the change reverted "the env passes through, so `GEMINI_SANDBOX=false` / `SANDBOX=1` are still in the recorded `env`". The code does not work that way. The `env` that Do hands to `_invoke_leaf_resilient` is an overlay holding only `PDCA_WORKTREE`, the output var and the `gh` shim `PATH` (`leaves.py:4105`, `:4130`, `:4134`; `guard.shim_env` builds it from `env or {}`, `guard.py:55`). The inherited environment is merged in later, inside `_invoke` (`_leaf_env`, `leaves.py:590-597`). So `SANDBOX=1` set in `os.environ` never appears in the recorded `env` on the reverted tree, and the assertion "the recorded `env` has no `SANDBOX`" passes before any fix. A key can only be removed through `_invoke`'s `drop_env` kwarg (`leaves.py:713`, `:751`, `:773`), and the brief's fixture does not record it: it records only "`workdir`, `extra_argv`, `env` and a call count". The fix: have the fixture record `drop_env` (or the effective `_leaf_env(env, drop_env)`), and assert on that.
- [ ] **The `GEMINI_SANDBOX=false` cell can be satisfied by the wrong implementation.** It is red on revert, but only because the key is absent from the overlay, not because `false` "passes through". The overlay is laid over the inherited env (`{**_inherited_env(drop), **(env or {})}`, `leaves.py:597`), so writing `GEMINI_SANDBOX=true` into the overlay does override the inherited value. The asserted behaviour is still right. But the brief's stated reason for the red is false, and reviewers will check the reason. The brief should restate the cell against the effective child environment.
- [ ] **Every `path:line` the brief cites in `leaves.py` and `worktree.py` is stale on the target, and two now point at unrelated code.** The brief cites the following against `cb3131b`:
- [ ] **The dependency picture is inconsistent.** Falsifiability says the C4 base is "`$PDCA_VERIFY_BASE`: #1029, #1030, #1031". But `Depends on` lists only `1029, 1031`, `dependency-state.json` has no entry for #1030, and the Ordering note says #1030 was split on 2026-12-06 (its claude child is #1054, which appears only under `Conflicts with`). Either #1030 (or #1054) belongs in `Depends on`, or it should come out of the verify-base sentence. Also, #1031 is `PLANNED`, not `COMPLETE` (`dependency-state.json`). The brief's reuse of #1031's `families.py` new-key `ValueError` rule and its codex-only bundle-grant rewrite of `leaves.py:4118-4129` cannot be checked against the target yet. If #1031's shape changes at its own review, this brief's `families.py` validation cell and launch-block edits are stranded.
- [ ] **The search set contradicts itself for locations the source check finds.** Success criterion → `.env` files puts "any further location the source check finds" in the guarded search set. But the Source-check bullet says that if the source shows a channel the brief does not cover, Do "records it … as a NEEDS-HUMAN item and does not change the cells". So a newly found `.env` location is in scope for production code but has no cell, which is guard code that no gate can falsify. The brief should pick one: either drop that phrase from the search set (record only), or require a cell for each location added.
- [ ] **Provenance cannot be checked inside the bundle.** The only record of the human's ruling ("GEMINI_SANDBOX / SANDBOX env and a planted .env in the lane …") is in `/home/eddie/development/pdca-harness/pdca-pdca/results/issue_977/...` (`SUMMARY.md:235`, `split-proposal.md:57-71`). No `notes.json` or `sources/` exists here, so the quoted ruling and the "human-confirmed strict chain" could not be checked against the thread. The human should confirm the quote at sign-off, or the brief should copy the relevant excerpt into `sources/`.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the warning honor valid dotenv syntax and add a regression case — the pinned dotenv parser recognized a BOM-prefixed assignment with a benign enabling value, but the harness scanner reported no key. The current location tests use plain UTF-8 only (`template/src/pdca_harness/leaves.py:5922`, `template/src/pdca_harness/leaves.py:6017`, `template/tests/test_builder_sandbox_gemini.py:265`). [Pinned dotenv parser](https://github.com/motdotla/dotenv/blob/v17.1.0/lib/main.js#L36-L49); T3 Runtime — Decide whether to require a clean broader rerun on a representative host — both frozen reds trace to an unchanged Claude publisher PATH mismatch, while the local rendered and offline suites each failed only on the host’s untrusted installed bwrap copy. Neither failure implicates the Gemini patch (`gate-logs/T3-suite.log:2107`, `gate-logs/T3-suite.log:5915`, `template/tests/test_leaf_sandbox_install.py:1299`).; `template/src/pdca_harness/leaves.py:5922`: an adversarial `.env` can get past the `.env` guard by changing the whitespace around the key. `_DOTENV_SANDBOX_KEY` allows only `[ \t]` before the key, after `export` and before `=`/`:`. dotenv's `LINE` regex uses JS `\s` in all three places, and JS `\s` also matches `\v`, `\f`, NBSP and a BOM (`﻿`). I checked this against node: `"﻿SANDBOX=1"`, `"\vSANDBOX=1"`, `"\fSANDBOX=1"` and `" SANDBOX=1"` all parse as key `SANDBOX` under dotenv's regex. The patch's regex matches none of them.. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

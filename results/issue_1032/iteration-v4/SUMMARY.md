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

Review of #1032, which makes Gemini Do report when its launch arguments, environment, dotenv files, or directory grants do not support claiming confinement.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The promised behavior is testable separately for argv, the effective child environment, the fixed dotenv search set, and operator grants. The two driver grants have a separate quiet control (`brief.md:16–38`, `template/tests/test_builder_sandbox_gemini.py:499`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed and the added test retained, the base missed the warnings and left the inherited environment unchanged. The assertions exercised for this failure read the actual launch decision and effective environment (`template/tests/test_builder_sandbox_gemini.py:305`, `:335–343`, `:418–437`). |
| C3 Change | PASS | The four changed paths stay within Gemini Do, its tests, and its documentation. The Check path and existing driver grants are unchanged (`template/src/pdca_harness/leaves.py:5794–5807`, `:5968–5980`). |
| C4 Verification (red→green) | PASS | Independent run reproduced 57 failing assertions or subtests in a 28-test run without the fix, then 28 passes with no skips after restoration. The frozen gate independently reports the same transition (`gate-logs/C4-verify.log:10–16`, `:763–766`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the grant warning follow the pinned CLI's parsing and path rules — the independent comparison showed quoted equals-form values and Windows paths resolve differently, so a widened grant can go unreported (`template/src/pdca_harness/families.py:522–529`, `:533–543`, `:571–577`). |
| T1 Structure | PASS | The Gemini decision is deterministic and uses the same argv composition as the spawn. The branch does not add a model-controlled transition or change STOP (`template/src/pdca_harness/leaves.py:205–227`, `:5968–5980`, `:6495–6516`). |
| T2 Shape | PASS | Local lint, 76-page render and link audit, six checker tests, and the base's relative-link and ADR checks passed. Both frozen docs checks agree (`.github/workflows/docs-check.yml:25–62`, `gate-logs/T2-docs.log:10–16`, `gate-logs/host-ci-docs.log:10–15`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to require a clean broader rerun on a representative host — both frozen suites failed the unchanged Claude publisher PATH assertion, and the local full suites hit the host's untrusted installed bwrap copy (`gate-logs/T3-suite.log:2107–2136`, `:5914–5938`, `template/tests/test_leaf_sandbox_install.py:1293–1303`). |
| T4 Contribution | N/A | The publish artifacts are absent by design at Check. The contribution gate deferred its substantive audit to the mandatory publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to leave alternate Gemini home and other upstream inputs as follow-ups — they remain outside the approved search set, so a quiet Do cannot be read as a general confinement guarantee (`docs/04-do.md:1186–1207`, `brief.md:54–65`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide if an advisory warning plus launch-env pin is sufficient for the supported rollout — the harness red→green is real, but Gemini CLI was not installed here and the spawned stand-in never starts a real sandbox (`template/tests/test_builder_sandbox_gemini.py:381–412`). |

Evidence behind the judgments

- **CLI agreement.** With the pinned yargs-parser 21.1.1 and Gemini's option shape, a benign quoted equals-form directory produced an unquoted absolute path. `gemini_dirs` kept the quotes, so the subsequent check treated that absolute path as a relative one. In a separate pure path comparison, Node's Windows rules resolved a benign home-relative path under the Windows home while the harness joined it to the lane as POSIX text. The conformance table contains only POSIX paths and its argv test exercises neither case. Add regressions before relying on a quiet warning for these inputs (`template/src/pdca_harness/families.py:510–529`, `:557–577`, `template/tests/test_builder_sandbox_gemini.py:569–598`). [Pinned Gemini option](https://github.com/google-gemini/gemini-cli/blob/47337ee/packages/cli/src/config/config.ts#L469-L476) · [Pinned parser](https://github.com/yargs/yargs-parser/blob/v21.1.1/lib/yargs-parser.ts) · [Pinned Windows path handling](https://github.com/google-gemini/gemini-cli/blob/47337ee/packages/cli/src/utils/resolvePath.ts#L10-L26).
- **Dotenv case detection.** With `PATHEXT` set on Linux, Node still distinguished the two cases of a benign environment key, while `_env_names_any_case` returned true. That can reintroduce the previous round's false warning for a lowercase dotenv name. The existing `PATHEXT` fixture asserts the heuristic without modeling the actual child's case behavior (`template/src/pdca_harness/leaves.py:6039–6047`, `template/tests/test_builder_sandbox_gemini.py:458–488`).
- **Production path.** An independent AST check found the test imports the real `pdca_harness` package. The tests drive `driver.advance`, including a real spawn of a stand-in that sees the pinned and dropped variables. This corroborates the frozen scanner, which establishes the import, not parser conformance (`template/tests/test_builder_sandbox_gemini.py:61–62`, `:247–254`, `:403–412`, `gate-logs/C5-prod-path.log:10`).
- **Prior art by affected path.** The disposable checkout held only the folded base, so I also checked GitHub's full main history per path and the file lists for all 12 closed, unmerged PRs. I inspected the overlapping closed diffs and checked current main for the Gemini-specific implementation. The older builder isolation is related, but I found no equivalent Gemini launch-env, dotenv, and argv fix on main or in the rejected changes. [Merged builder baseline](https://github.com/eduralph/pdca-harness/commit/9078dfee) · [Overlapping unmerged PR #1088](https://github.com/eduralph/pdca-harness/pull/1088).
- **Runtime attribution.** The Copier-enabled root run reported one failure in its rendered slice, and the 3,771-test offline run reported the same sole failure. This host exposes uid 65534 for the installed bwrap and its directory, while the trust check requires uid 0. I reproduced that failure with the patch stashed. The Claude publisher assertion passed locally with and without the patch. Neither result points to the Gemini change (`template/src/pdca_harness/leaves.py:655–663`, `template/tests/test_leaf_sandbox_install.py:1293–1303`, `template/tests/test_leaf_workspace_admission.py:1462`).
- **Live validation if required.** In a disposable instance with the supported Gemini CLI and its actual sandbox backend installed, configure the Gemini builder with `-s` and run `pdca run <issue_id>` on a harmless planned bundle. Confirm that the backend starts and that the clean Do has no `ran unconfined` line. The quiet log alone is not evidence that the backend ran (`docs/08-command-reference.md:106–116`, `docs/04-do.md:1186–1207`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: correctness and reuse (issue #1032, iteration 4)

I checked these against the patched target. Points that hold up:
- the retry `.env` re-scan (`nonlocal unconfined`) does feed `_after_builder`'s one line;
- `drop_env` reaches `_invoke` through `**kw`;
- `_dotenv_sandbox_key` never raises and never blocks on a FIFO;
- the NUL / `ValueError` path is handled;
- the pin stays off when the argv has an off signal.

Nothing was found on the reuse lens beyond the note below. The findings:

- NEEDS-HUMAN [impl] — The patch handles a Windows environment, where a variable's name has no case, in only one of its three places. The `.env` scan reads keys in any case on Windows (`template/src/pdca_harness/leaves.py:6039-6047`, `_env_names_any_case`). The launch env does not:
  - the pin reads only the exact key `GEMINI_SANDBOX` (`template/src/pdca_harness/leaves.py:5972`);
  - the drop removes only the exact key `SANDBOX` (`template/src/pdca_harness/leaves.py:5975`), and `_inherited_env` compares names exactly.

  Take a Cygwin or MSYS2 Python, which the docs added in this patch say the driver supports. There `os.environ` can hold `sandbox=1` or `gemini_sandbox=false` as written. Neither key is dropped or overridden, and no line is printed. A Windows child would then see `SANDBOX` set (so no sandbox), or two spellings of `GEMINI_SANDBOX`. This is the same hole the `.env` change closed, left open for inherited env. Fix: when `_env_names_any_case()`, match the drop and the inherited read without regard to case. Add a cell alongside `test_a_dotenv_key_in_another_case_prints_the_line_where_case_does_not` that sets `PATHEXT` and a lower-case `sandbox=1` in `os.environ`, then asserts the effective env holds no key that matches `sandbox` in any case. This only matters on Windows-like hosts, so it is low severity (P3).
- `template/src/pdca_harness/families.py:429` — `--includeDirectories`, the camel-case spelling, is read in production. No test exercises it: every widening cell uses `--include-directories`. Adding one subTest row to `test_an_operator_grant_of_the_instance_root_prints_the_line` would let that spelling's handling fail if it broke. Not tagged NEEDS-HUMAN, because it is a small test gap only.
- The frozen T3 reds (`gate-logs/T3-suite.log:83`, `:2107`, `:5914`) are `test_render_then_slice` and the claude publisher-PATH check. Neither touches gemini, and both match the earlier rounds' unrelated reds, so this patch has no finding there.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make the grant warning follow the pinned CLI's parsing and path rules — the independent comparison showed quoted equals-form values and Windows paths resolve differently, so a widened grant can go unreported (`template/src/pdca_harness/families.py:522–529`, `:533–543`, `:571–577`).
- [ ] T3 Runtime — Decide whether to require a clean broader rerun on a representative host — both frozen suites failed the unchanged Claude publisher PATH assertion, and the local full suites hit the host's untrusted installed bwrap copy (`gate-logs/T3-suite.log:2107–2136`, `:5914–5938`, `template/tests/test_leaf_sandbox_install.py:1293–1303`).
- [ ] T5 Judgment — Decide whether to leave alternate Gemini home and other upstream inputs as follow-ups — they remain outside the approved search set, so a quiet Do cannot be read as a general confinement guarantee (`docs/04-do.md:1186–1207`, `brief.md:54–65`).
- [ ] Validation — fitness-to-purpose — Decide if an advisory warning plus launch-env pin is sufficient for the supported rollout — the harness red→green is real, but Gemini CLI was not installed here and the spawned stand-in never starts a real sandbox (`template/tests/test_builder_sandbox_gemini.py:381–412`).
- [ ] The patch handles a Windows environment, where a variable's name has no case, in only one of its three places. The `.env` scan reads keys in any case on Windows (`template/src/pdca_harness/leaves.py:6039-6047`, `_env_names_any_case`). The launch env does not:
- [ ] **The `SANDBOX=1` cell is not falsifiable as written: it is green on the reverted tree.** The Falsifiability bullet says that with the change reverted "the env passes through, so `GEMINI_SANDBOX=false` / `SANDBOX=1` are still in the recorded `env`". The code does not work that way. The `env` that Do hands to `_invoke_leaf_resilient` is an overlay holding only `PDCA_WORKTREE`, the output var and the `gh` shim `PATH` (`leaves.py:4105`, `:4130`, `:4134`; `guard.shim_env` builds it from `env or {}`, `guard.py:55`). The inherited environment is merged in later, inside `_invoke` (`_leaf_env`, `leaves.py:590-597`). So `SANDBOX=1` set in `os.environ` never appears in the recorded `env` on the reverted tree, and the assertion "the recorded `env` has no `SANDBOX`" passes before any fix. A key can only be removed through `_invoke`'s `drop_env` kwarg (`leaves.py:713`, `:751`, `:773`), and the brief's fixture does not record it: it records only "`workdir`, `extra_argv`, `env` and a call count". The fix: have the fixture record `drop_env` (or the effective `_leaf_env(env, drop_env)`), and assert on that.
- [ ] **The `GEMINI_SANDBOX=false` cell can be satisfied by the wrong implementation.** It is red on revert, but only because the key is absent from the overlay, not because `false` "passes through". The overlay is laid over the inherited env (`{**_inherited_env(drop), **(env or {})}`, `leaves.py:597`), so writing `GEMINI_SANDBOX=true` into the overlay does override the inherited value. The asserted behaviour is still right. But the brief's stated reason for the red is false, and reviewers will check the reason. The brief should restate the cell against the effective child environment.
- [ ] **Every `path:line` the brief cites in `leaves.py` and `worktree.py` is stale on the target, and two now point at unrelated code.** The brief cites the following against `cb3131b`:
- [ ] **The dependency picture is inconsistent.** Falsifiability says the C4 base is "`$PDCA_VERIFY_BASE`: #1029, #1030, #1031". But `Depends on` lists only `1029, 1031`, `dependency-state.json` has no entry for #1030, and the Ordering note says #1030 was split on 2026-12-06 (its claude child is #1054, which appears only under `Conflicts with`). Either #1030 (or #1054) belongs in `Depends on`, or it should come out of the verify-base sentence. Also, #1031 is `PLANNED`, not `COMPLETE` (`dependency-state.json`). The brief's reuse of #1031's `families.py` new-key `ValueError` rule and its codex-only bundle-grant rewrite of `leaves.py:4118-4129` cannot be checked against the target yet. If #1031's shape changes at its own review, this brief's `families.py` validation cell and launch-block edits are stranded.
- [ ] **The search set contradicts itself for locations the source check finds.** Success criterion → `.env` files puts "any further location the source check finds" in the guarded search set. But the Source-check bullet says that if the source shows a channel the brief does not cover, Do "records it … as a NEEDS-HUMAN item and does not change the cells". So a newly found `.env` location is in scope for production code but has no cell, which is guard code that no gate can falsify. The brief should pick one: either drop that phrase from the search set (record only), or require a cell for each location added.
- [ ] **Provenance cannot be checked inside the bundle.** The only record of the human's ruling ("GEMINI_SANDBOX / SANDBOX env and a planted .env in the lane …") is in `/home/eddie/development/pdca-harness/pdca-pdca/results/issue_977/...` (`SUMMARY.md:235`, `split-proposal.md:57-71`). No `notes.json` or `sources/` exists here, so the quoted ruling and the "human-confirmed strict chain" could not be checked against the thread. The human should confirm the quote at sign-off, or the brief should copy the relevant excerpt into `sources/`.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Decide whether retaining a named backend at spawn is sufficient — the fixture proves the inherited value reaches Gemini, but the pinned CLI can normalize it to `true` after parsing argv and before choosing the backend (`template/tests/test_builder_sandbox_gemini.py:257`, `docs/04-do.md:1146`). [Pinned CLI normalization](https://github.com/google-gemini/gemini-cli/blob/47337ee168e88a99efc7a3f88fefcb539156d9e6/packages/cli/src/config/config.ts#L663-L682), [startup order](https://github.com/google-gemini/gemini-cli/blob/47337ee168e88a99efc7a3f88fefcb539156d9e6/packages/cli/src/gemini.tsx#L618-L710)
- [ ] T5 Judgment — Decide whether the documented provider settings and alternate home belong in a follow-up before relying on warning silence in those configurations — they can change what Gemini loads or what it can reach outside the brief's coverage (`docs/04-do.md:1177–1184`).
- [ ] T5 Judgment — Confirm by affected file path that upstream has not already merged or rejected equivalent work. The local search yielded only the synthetic base commit and the frozen bundle contains no closed or rejected PR file-list evidence (`docs/05-check.md:1058`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): Oversized: the human judges the full outcome at 150K+ of production logic, and the 4th build attempt (70K patch, 3 rounds spent) shows the wrong slicing rather than a rebuildable implementation. Each review round found new bugs in a different sub-surface (dotenv parsing, directory-path resolution, env pin), so another iterate-do won't converge. Re-plan as a split (pdca split 1032), along the seams in sizing.json: - A: read -s/--sandbox over the composed argv, plus the launch-env pin (GEMINI_SANDBOX forced on, docker etc. kept, SANDBOX dropped via drop_env), asserted on _leaf_env's effective env. Respect an explicit --no-sandbox. Handle case-insensitive env names on Windows-like hosts in the pin and drop too. - B: .env detection over the fixed search set (lane, lane .gemini, ancestors, $HOME), with its own parser-conformance cells (BOM/whitespace, key case only where the child really ignores case). - C: operator --include-directories widening check, following the pinned gemini-cli/yargs parsing (quoted equals-form, --includeDirectories camel case, Windows/home-relative paths). Docs land with the first or last slice. Fix the stale brief items listed in section 6 in the child briefs: path:line citations, the dependency picture (#1030/#1054 vs the verify base, #1031 still PLANNED), the search-set contradiction, and copying the #977 ruling into sources/.
- By / date: Eduard Ralph / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

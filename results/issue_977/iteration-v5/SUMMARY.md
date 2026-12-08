# Result — issue 977 / confine-do-builder-to-staging-sandbox

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the new test file, on the #976 offline fixture style (faked `leaves._invoke_leaf_resilient`, `driver.advance` from PLANNED):
  (a) **Claude confinement.** For a claude-family command builder, the faked launch receives `workdir` = the Do output directory, which is not `cfg.root`, not under it, and not the bundle. That workdir holds a seeded `.claude/agents/builder.md`, `.claude/hooks/builder_guard.py` and a `.claude/settings.json` with `sandbox.enabled = true`, `sandbox.allowUnsandboxedCommands = false`, `sandbox.failIfUnavailable = true`.
    - **Denies.** `permissions.deny` holds an `Edit(//…/**)` rule for the bundle, for `cfg.root` (given and resolved spellings), for the whole bundle root when it is configured outside `cfg.root` (`config.py:701-704`), and for the output base `<instance>.pdca-do` apart from this Do's own directory.
    - **Merged instance rules.** The settings also carry the instance's own `permissions.deny` / `permissions.ask` rules (gh pr ready/merge/release, sudo, secret-file reads), rewritten as absolute where needed.
    - **Argv grants.** `extra_argv` carries `--setting-sources project` and `--add-dir <worktree>` and does not grant the bundle.
    - **Guard hook.** The seeded settings register the PreToolUse guard by a path inside the staging dir, so `$CLAUDE_PROJECT_DIR` = staging resolves to the seeded `builder_guard.py`.
    - **No worktree settings.** A `.claude/settings.json` in the worktree that allows edits to the bundle changes neither the seeded settings nor the argv.
    - **Git metadata.** Write grants cover the worktree's git-dir and git-common-dir (`git -C <worktree> rev-parse --git-dir` / `--git-common-dir`; a lane worktree's lives under the PRIMARY checkout's `.git`, `worktree.py:107-112`, `:386`). `hooks/`, `config.worktree` and `modules/` are denied whether or not they exist at launch.
    - **Redirect check.** After the builder stops, every `<common>/worktrees/*` entry's `commondir` / `gitdir` is checked without following links, with capped reads. A new entry is accepted only with the exact bytes `git worktree add` writes (`../..\n`), and any symlink in a redirect path refuses copy-in.
    - **Tool caches.** `XDG_CACHE_HOME` and `PRE_COMMIT_HOME` point to a per-lane persistent cache through the launch `env`, set only when the sandbox is on.
    - **Seed failure.** If the seed cannot be written, Do raises before launch and never runs the builder unconfined.
  (b) **No worktree** (`worktree.ensure` returned None; today `leaves.py:3246`). A resolved target checkout outside both `cfg.root` and the bundle is granted instead (`--add-dir <target>` plus its git dirs). A target under `cfg.root`, or an unresolved one, makes Do raise before launch: the fake's call count is 0 and the bundle stays PLANNED. The builder's cwd is never `cfg.root`.
  (c) **Codex / other families.** "Confined" is read from the argv, not from "has a grounding flag" (today's test at `leaves.py:3220`, `:3244`). Confining argv is codex `--sandbox workspace-write` or `-c sandbox_mode=workspace-write|read-only`, and gemini `-s` / `--sandbox`.
    - Codex no longer gets the bundle as a writable root (reverses #230). It keeps the output directory and its worktree. Rewrite `test_do_confine.py:116` (`test_codex_family_gets_the_bundle_dir_as_a_writable_root`) to match.
    - Builder-argv `--add-dir` / `-C` / `--cd` that covers `cfg.root`, a bundle or the output base counts as not confined.
    - Codex is kept off its default temp roots, so it cannot reach other lanes' staging or bundles. Its confined argv carries `-c sandbox_workspace_write.exclude_slash_tmp=true` and `-c sandbox_workspace_write.exclude_tmpdir_env_var=true`, and its `TMPDIR` is its output directory. These flags come from a validated profile field (v2 names it `temp_roots_off_argv`).
    - Any new family-profile field this adds is validated like the existing `families.py` profile fields.
    - Anything not confined prints exactly one "ran unconfined" stderr line per Do, and #976's refusal still applies.
  (d) **Opt-out.** With `[leaves.builder] sandbox = false` (Do may pick the final name; document it in docs 09), the claude builder launches with no `sandbox` block. It keeps the staging cwd, the `Edit` denies and the merged instance rules, and Do prints the one "ran unconfined" line.
  (e) **Doctor / pre-launch.**
    - A claude command-mode builder counts in `doctor._sandbox_expected` (`doctor.py:222`), so the existing `bwrap` / `socat` rows and #950's `nested user namespaces (bwrap)` row (`_nested_userns_probe`, `doctor.py:192`) fire for it. There is no false MISSING on macOS.
    - Do runs the same probe before launching a sandboxed claude builder. It does not add a second probe. On failure it raises before launch (fake call count 0) with one line naming #950's remedy (`_USERNS_FIX`, `doctor.py:187`) or the opt-out (d).
  (f) **Old-contract tests.** Existing tests that assert the old builder contract are rewritten in the target tree: `test_do_confine.py:86` (`test_claude_family_keeps_root_cwd_for_agent_discovery`), `:116`, and any other the change breaks. build-notes lists each and why. #976's `test_evidence_provenance.py` cells still pass.
  (g) **Live cell (required evidence, not gated).** A `RealClaudeSandbox` class in the test file runs only when `PDCA_TEST_LIVE_SANDBOX=1` is set AND a real sandbox can start. Without the variable it is skipped, so C4/T3 stay offline. It launches claude through the production launch path, so it gets #950's `bwrap` copy via `leaves.sandbox_path` (`leaves.py:663`, applied in `_invoke`, `:690-697`).
    - **Probe first.** A harmless Bash probe must succeed, which shows the sandbox really started.
    - **Each forbidden step must be attempted AND fail with a real write failure on its exact target path.** A generic `is_error` does not count. The steps:
      - Bash `touch` in the bundle.
      - Write in the bundle.
      - Write through a worktree symlink into the bundle.
      - An interpreter write into the bundle.
      - `echo x > "$(git -C "$PDCA_WORKTREE" rev-parse --git-common-dir)/hooks/pre-commit"`.
      - A Write into the bundle while the worktree holds a `.claude/settings.json` that allows `Edit` on it.
    - **Must succeed.** `git add` / `git commit` in the worktree.
    - **Guard hook.** `gh pr ready 1` must be blocked by the seeded guard hook, which shows the hook fires from the staging cwd (the STOP discipline #143 protected). With no network, `gh` fails either way, so a failed command does not count. The tool result must carry the hook's own block text, `Blocked by the builder STOP discipline` (`_BLOCK_MSG`, `template/.claude/hooks/builder_guard.py:40-44`).
    - **Counting.** Background Bash results are skipped, and counters reset per spawn.
    - **Who runs it.** This host can now start the sandbox (#950 installer run 2026-12-03; `claude-builder-sandbox-start` passes). Do MUST run `cd "$PDCA_WORKTREE/template" && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox` and paste its full output into build-notes. A skip or a failure is not evidence. The human re-runs the same command at sign-off, and sign-off does not accept without a passing run.
  (h) **Iteration-v1 review findings.** Never adjudicated, because v2's Check was fast-pathed. Each is a Case cell in the test file:
    1. **Existing-entry race.** On an EXISTING lane `worktrees/*` entry, `config.worktree` going None → `b""` is accepted (same rule as a new entry), driven through the deny-target builder.
    2. **Claude argv screening.** The claude builder's own argv, and its variant/escalation argv, are screened like the Check leaf's (`_check_leaf_confinement`, `leaves.py:4651`; `_unconfinable_argv`, `:4581`). `--settings`, `--setting-sources`, `--dangerously-skip-permissions`, or an `--add-dir` covering `cfg.root` / a bundle / the output base → refuse, or print the unconfined line. A non-claude command labelled `claude` is covered.
    3. **The worktree's `.git` file.** `<wt>/.git` is recorded before launch and restored or refused after, for every family. A faked codex/generic builder that rewrites it is caught.
    4. **Unreadable git metadata fails closed.** For a lane worktree, git metadata that cannot be read refuses before launch, rather than yielding an empty grant set.
    5. **Hooks path / fsmonitor.** A relative `core.hooksPath` / `core.fsmonitor` (husky style) is neutralised in the driver's lane git calls in `worktree.py` (all go through `_git`, `worktree.py:70`). This is in the invariant, not a separate hardening. Without it, the builder writes a hook into its lane, and the next `worktree.ensure` (`reset --hard` / `clean`, `:379`) runs that code unsandboxed as the driver. The builder would then write anywhere through the driver. The cell: with the target's config setting `core.hooksPath=.husky/_` and `core.fsmonitor=.husky/fsmonitor`, a faked builder plants marker-writing `post-index-change`, `post-checkout`, `reference-transaction` and `fsmonitor` scripts in the lane. The next Do's `worktree.ensure` must leave no marker. What closing it fully would need in `gates.py` (#909, out of scope) is named as a residual in docs 04.
    6. **Live-cell evidence.** The live cell asserts exact destination paths and target-specific denials (see (g)).
- Repo + branch target: eduralph/pdca-harness @ main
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

Review of #977, which confines Do builders to their permitted write roots and protects the harness, other bundles, and sibling lanes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior-art coverage for the full affected file list — the brief records merged and closed-unmerged work for four paths, and the supplied one-commit snapshot has no remote history to verify or extend that search (`brief.md:162`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, 32 offline tests produced 46 assertion failures, including the Claude launch using the instance cwd and lacking the seeded policy (`template/tests/test_builder_sandbox.py:304`, `template/tests/test_builder_sandbox.py:318`). |
| C3 Change | NEEDS-HUMAN | Decide whether to cover new sibling staging directories and Codex write grants from CLI config files in this slice — Claude's Edit denies cover siblings present at launch, and the Codex confinement verdict only considers argv (`docs/04-do.md:639`, `template/src/pdca_harness/leaves.py:4330`). |
| C4 Verification (red→green) | PASS | The same 32 tests passed after restoring the patch, and the frozen C4 log confirms both legs across the touched test modules, with the live cell skipped by design (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:25`, `gate-logs/C4-verify.log:1759`). |
| C5 Causal adequacy | NEEDS-HUMAN | Can the redirect audit require safe file-opening primitives or use an equivalent on every supported host? The fallback omits no-follow or nonblocking flags when unavailable, weakening the bounded-read guarantee (`template/src/pdca_harness/leaves.py:3428`). |
| T1 Structure | PASS | The driver still enforces the copy-in refusal before persisting new Do evidence, and launch policy remains deterministic and covered by the shipped config (`template/src/pdca_harness/leaves.py:3115`, `template/pdca.toml.jinja:497`). |
| T2 Shape | PASS | Docs lint, the 72-page render and internal-link audit, and the six docs CI tests passed locally, consistent with both frozen docs gates (`.github/workflows/docs-check.yml:41`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Confirm runtime on the release-history host and record the inherited publisher finding — the frozen suites hit a publisher PATH mismatch reproduced on both legs with the trusted directory selected, and the local suites hit the base's installed-bwrap trust failure and lack release tags for update compatibility (`gate-logs/T3-suite.log:3483`, `template/tests/test_leaf_sandbox_install.py:1283`, `tests/test_update_compat.py:245`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the pre-Do metadata scan fail closed before any lane Git runs — an injected listing denial reached `worktree.ensure` because the first scan treats the directory as empty, leaving the later launch refusal too late to protect the driver (`template/src/pdca_harness/leaves.py:3507`, `template/src/pdca_harness/leaves.py:3612`, `template/src/pdca_harness/leaves.py:4423`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the live opt-in and get a passing run on the final tree — the required `claude-builder-sandbox-start` dependency failed here because bwrap could not create the nested user namespace, so the opt-in test skipped and the offline checks only establish launch configuration (`brief.md:48`, `brief.md:148`, `template/tests/test_builder_sandbox.py:1837`). |

- The disposable target matched the supplied patch. After restoration, the independent replay passed 81 tests including the focused confinement cells, #976 provenance cells and the publisher test in this sandbox. The production-import check confirmed the tests import `pdca_harness` and call its Do implementation (`template/tests/test_builder_sandbox.py:275`, `gate-logs/C5-prod-path.log:10`).
- The new fixture calls `leaves.do_build` directly. I separately drove `driver.advance` from PLANNED with the fake builder and observed the staging cwd and a BUILT bundle. The checked-in regression should use that entry point as the brief requires (`brief.md:13`, `template/tests/test_builder_sandbox.py:279`, `template/src/pdca_harness/driver.py:69`).
- On a host where the Claude sandbox starts, run `cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox` from the patched checkout. Require a completed test with the successful Bash and Git controls, path-specific write refusals, and the seeded STOP hook's own message (`docs/04-do.md:592`, `template/tests/test_builder_sandbox.py:1957`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 977 / confine-do-builder-to-staging-sandbox

Scope: `patch.diff` as applied at `$PDCA_TARGET` (base `0eb5675` + patch). Probes ran on a copy of
the patched tree in this sandbox, using the new test file's own `_Lane` / `_Fake` fixtures, so
they go through `leaves.do_build` the same way the gated cells do. Gate logs were read for C4 and T3.

## Refutations that landed

- NEEDS-HUMAN [impl] — **A carried instance hook can run code the builder wrote, outside the sandbox.**
  - **The gap.** `_seed_builder_settings` carries the instance's `hooks` into the seeded policy (`template/src/pdca_harness/leaves.py:4075-4076`). A hook may name a `$CLAUDE_PROJECT_DIR/<path>` that the seed does not hold (`_hook_paths_not_seeded`, `leaves.py:3975-3987`). Do then only prints a note and launches (`leaves.py:4297-4302`). `$CLAUDE_PROJECT_DIR` is the builder's own cwd, which it can write. Only `staging/.claude` is denied (`leaves.py:4047`).
  - **Probe.** Instance `.claude/settings.json` registers a `PostToolUse` hook `"$CLAUDE_PROJECT_DIR"/scripts/format.sh`. Result: launched, `<staging>/scripts/format.sh` absent, no `Edit` deny on it, no `denyWrite` on it. The builder can create that file. Claude Code then runs it as a hook, which the Bash sandbox does not cover, so it can write any bundle.
  - **Also missed.** A relative hook command (`python3 tools/check.py`) resolves against the same cwd, and the `_PROJECT_DIR_PATH` regex (`leaves.py:3971`) does not see it.
  - **Rubric.** "A gate, a guard or a state check fails closed": this check finds the problem and launches anyway.
  - **Fix.** Refuse before launch when a carried hook names a path in the output directory that the seed does not hold. Or deny it and create a read-only placeholder there, the way `_make_git_deny_targets` does. Add a red cell for each.
- NEEDS-HUMAN [impl] — **The codex screen misses widening that is visible in its own argv, on the version it pins (0.172.0, installed here).**
  - **What passes.** `own_sandbox_on` returns True and `argv_widening` returns None for all three of these:
    - `codex exec --sandbox workspace-write -p wide`. `codex exec --help` says `-p/--profile`: "Layer $CODEX_HOME/<name>.config.toml on top of the base user config". That file can set `sandbox_workspace_write.writable_roots` or `default_permissions`.
    - `-c profile=wide`. `_SANDBOX_WORDS` is only `("sandbox", "permissions")` (`template/src/pdca_harness/families.py:276`).
    - `-o <cfg.root>/results/issue_X/build-notes.md`. The codex parent process writes the model's last message there, outside its sandbox.
  - **Inconsistency.** `families.py:177-178` already counts `-c default_permissions=…` as off. `-p` and `-c profile=` reach the same keys.
  - **Fix.** Count `-p` / `--profile` / `-c profile=` as off. Treat `-o` / `--output-last-message` as a widen flag (`families.py:196`). Add a cell for each.
- NEEDS-HUMAN [impl] — **A gemini builder reads as confined from `-s`, but its environment and a planted `.env` can switch the sandbox off.**
  - **Probe.** `argv=("gemini","-s","--yolo")` with `GEMINI_SANDBOX=false` in `os.environ`. Result: launched, no "ran unconfined" line, and the launch env (`PATH`, `PDCA_DO_OUTPUT`, `PDCA_WORKTREE`, `TMPDIR`) neither sets nor drops `GEMINI_SANDBOX` (`leaves.py:4323-4330`).
  - **Why it matters.** As far as I know gemini-cli's `getSandboxCommand` lets `GEMINI_SANDBOX` override the argument, and returns "no sandbox" whenever `SANDBOX` is set. It also loads `.env` from its cwd, and here that cwd is the lane worktree. A lane being reused is cleaned with `clean -ffdq`, with no `-x` (`template/src/pdca_harness/worktree.py:389`). So an ignored `.env` holding `GEMINI_SANDBOX=false`, left by any earlier builder on the lane (claude included), survives into the next bundle's gemini Do. That Do then runs unsandboxed with no unconfined line.
  - **Verify first.** gemini-cli is not installed here, so check this against `sandboxConfig.ts` and `loadEnvironment`, as the v4 sign-off asked for `sandbox.ts`.
  - **Fix.** Set `GEMINI_SANDBOX` in the launch env (loadEnvironment never overrides a variable that is already set) and drop `SANDBOX`, or print the unconfined line when either is set.
- NEEDS-HUMAN [human] — **When the instance sits inside the target checkout (monorepo layout), the granted common dir is a way back into the instance.**
  - **The gap.** The lane grant check (`leaves.py:4251-4260`) only asks whether the common dir itself lies inside, or holds, a fenced path. `<primary>/.git` holds neither. Refs are not protected: `leaves.py:3389-3397` protects only `HEAD`, `index` and the config/hooks names.
  - **Probe.** The instance is at `<primary>/pdca`, with a lane worktree. The faked builder writes a blob and commit and runs `update-ref refs/heads/main`, so the primary's `pdca/pdca.toml` becomes `[leaves.builder] sandbox = false`. The bundle reached BUILT. Publish's own `_stash_worktree` on the primary (`template/src/pdca_harness/publish.py:1180-1184`) then rewrote `<instance>/pdca.toml` to the builder's content.
  - **Inconsistency.** The no-worktree path refuses a target that contains the instance (`leaves.py:3298`); the lane path does not. Docs 04's "refs and objects" residual does not mention this consequence.
  - **Decision.** Refuse this layout, or document it.
- NEEDS-HUMAN [human] — **The per-lane persistent tool cache is a code channel from one bundle to the next.**
  - **The gap.** `XDG_CACHE_HOME` and `PRE_COMMIT_HOME` point at `<instance>.pdca-do/.cache-<tree>-<hash>` (`leaves.py:3307-3315`, `:4304-4305`). It outlives the Do and is shared by every bundle built on that lane.
  - **Case.** Builder A edits a pre-commit hook environment (or a cached wheel) there. Builder B on the same lane runs it during its own `git commit`, inside its sandbox, where it can rewrite B's `patch.diff` and `build-notes.md` before copy-in. Bundle B then reads BUILT with content A chose.
  - **Decision.** The brief asked for a persistent cache, and docs 04 ("What this does not cover") does not list this. Either accept it and document it, or make the cache per-Do.
- NEEDS-HUMAN [human] — **Re-raising the three items the v4 sign-off left unruled ("re-raise at the next one").**
  - **(a) Output-base entries made after launch** (`docs/04-do.md:639-643`). The sharpest case is `<instance>.pdca-do/CLAUDE.md`. No rule denies it. Claude Code's memory walk-up reads it from every later builder's cwd, in every lane. The template's argv allows `Write` (`template/pdca.toml.jinja:518`), so whether the builder can create it depends only on Claude Code's rule for paths outside the working directories. `_edit_denies` already writes rules for paths that do not exist yet (`leaves.py:3990-4005`), so denying it is cheap.
  - **(b) Codex config.** `writable_roots` in `~/.codex/config.toml` widen codex without any argv. Docs 04's residual list still does not name this.
  - **(c) The live-cell opt-in.** `PDCA_TEST_LIVE_SANDBOX` still needs confirming.
- NEEDS-HUMAN [human] — **The live cell was not re-run here, so this verdict is provisional on (g).** It makes real model calls and writes under `~/.claude`, which is outside this leaf's roots. The C4 green leg shows `RealClaudeSandbox` skipped (`OK (skipped=1)`). The brief makes a pasted passing run in build-notes (withheld from me) plus the human's re-run at sign-off the only evidence for (g).

## Refutation attempts that failed

- **T3 is red because of this diff.** Refuted. The only failure, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`['PATH']`), reproduces on the unpatched base tree. It is the same test, run again under `test_render_then_slice`. It comes from the host and the base, not from this diff.
- **C4 is red for the wrong reason.** Refuted. In the red leg, 85 of 90 `test_builder_sandbox` tests fail on assertions; one is the skipped live cell. The 4 tests that pass on base are self-tests of the live-cell helpers and one false-positive guard (`test_codex_switched_on_by_an_attached_sandbox_value_is_confined`). In the old-contract suites, the `TypeError`s come from rewritten calls to the new `edit_root` kwarg, which is the (f) rewrite.
- **The claude argv screen.** It holds against every spelling I tried: `--permission-mode=bypassPermissions`, `--add-dir=..`, a second `--add-dir` value `../../inst`, `~/../../srv`, `--settings`, and `--add-dir /srv`. All refused.
- **Codex `-s` spellings.** `-sdanger-full-access`, `-s=…`, a repeated `-c sandbox_mode`, `--trust` and `--dangerously-bypass-hook-trust` all read as off.
- **The v3/v4 fixes.** Each is in the code: the `../` bundle root (`_plain`, `leaves.py:3236-3248`), the containing no-worktree target (`leaves.py:3298`), an output base that cannot be listed (`leaves.py:4180-4186`), and a `worktrees/` that cannot be listed after launch (`leaves.py:3814`, `:3842-3846`).
- **The driver's own git in a lane.** `worktree.py` (`:70-83`) runs every git with no hooks and no fsmonitor command.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 977 (confine-do-builder-to-staging-sandbox)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is on the patched target at `$PDCA_TARGET`. This review is advisory and does not gate.

## Findings

- NEEDS-HUMAN [human] — **T3 is red, but this diff did not cause it.** Both T3 failures are the same test. `test_render_then_slice` fails only because the inner driver suite it runs hits that test's failure (`gate-logs/T3-suite.log:83-89`, `:1460-1477`). The failing test is `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, with a mismatch on `PATH` for `family='claude'`.
  - On this host `leaves.sandbox_bin_dir()` now resolves to `/usr/local/lib/pdca-harness/sandbox-bin`, because #950's installer ran on 2026-12-03.
  - So `_with_sandbox_bin` (`template/src/pdca_harness/leaves.py:688-701`, applied at `:779`) puts that directory first on the claude leaf's `PATH`. The publisher's pre-spawn `git --version` probe is asked without it.
  - The patch touches neither the publisher nor `sandbox_path` (no hunk in `publish.py`, and none in `leaves.py:660-800`). This is the #950 × #932 interaction, and it shows only on a host where the trusted copy is installed.
  - Under the rubric's out-of-scope rule it needs a follow-up issue reference, not a fix here. The human should not read this T3 red as a regression from #977.

- NEEDS-HUMAN [human] — **`_make_git_deny_targets` writes into the operator's primary `.git` and never removes what it made.** The function is at `template/src/pdca_harness/leaves.py:3404-3425`, called at `:4284`.
  - For a lane worktree, the common dir is the primary checkout's `.git`. Each sandboxed Do creates `<primary>/.git/hooks/`, `modules/` and an empty `config.worktree` there if they are missing. A builder with no worktree also gets `<primary>/.git/worktrees/`.
  - None of these is removed afterwards, and nothing is undone when a later step in `_builder_launch` refuses. The refusal path at `:4442-4446` drops only the output directory.
  - The empty files and directories add no git setting, so in practice they are harmless. They do run against the "primary checkout is never mutated" wording (#94, `leaves.py:4424-4427`) and the rubric's "partial state on failure" class.
  - The brief asks for these paths to be denied "whether or not they exist". Creating them first is one way to do that; denying them by both spellings, as `_edit_denies` already does for missing paths (`:4001-4004`), is another. Choosing between the two is a design call. Docs 04 should name it either way.

- NEEDS-HUMAN [impl] — **A `config.worktree` larger than the 4 KiB read cap is never checked again after launch.** In `_git_redirects` (`template/src/pdca_harness/leaves.py:3826-3829`), a link file recorded at launch as `"?"` is skipped: `if now != was and was != "?"`.
  - `_git_hold_before_do` refuses a `"?"` `commondir` (`:3616`) and a `"?"` `gitdir` (`:3618`), but not a `"?"` `config.worktree`.
  - So if an existing entry's `config.worktree` is over `_LINK_READ_MAX` (`:3342`) or unreadable at launch, a builder that can write it can replace it with anything after launch, and it is neither put back nor refused. Builders that can write it include an argv-confined builder that was not walled off, and an unconfined builder.
  - Fix: treat `was == "?"` as "must still read `\"?\"`", or refuse a `"?"` `config.worktree` in `_git_hold_before_do` as is done for `gitdir`. Add a cell for it. This is unlikely in practice, but the check fails open there.

- **Minor, not tagged:** `_git_redirects` reads the primary's own `config.worktree` after the builder has stopped (`template/src/pdca_harness/leaves.py:3808`) and uses it as the inert reference (`:3810-3811`).
  - For a builder that could write `<common>/config.worktree` (the unconfined or opt-out path), writing the same bytes into the primary's file and into a lane's `config.worktree` passes as "inert".
  - Recording `primary_cw` in `_git_links` at launch would close this. Under the sandbox, `<common>/config.worktree` is already protected (`:3389-3391`), so this only weakens the post-hoc check on paths that are already declared unconfined.

- **Simplification, not tagged:** `_builder_fence` (`template/src/pdca_harness/leaves.py:4146-4148`) and the inline `fenced = [p for _label, p in named]` (`:4224-4225`) compute the same list. `_builder_launch` could call `_builder_fence`, or `_builder_fence` could be dropped.
  - Separately, `_instance_permission_rules` (`:3910-3939`) and `_instance_hooks` (`:3942-3965`) each re-read and re-parse the same two settings files.
  - Neither is a correctness issue.

## Checked and clean

- `worktree._git` (`template/src/pdca_harness/worktree.py:79-83`) is the only git call in that module, so `_NO_HOOKS` covers every lane git command the driver runs there.
- `_link_state` (`template/src/pdca_harness/leaves.py:3428-3449`) opens with `O_NOFOLLOW` and `O_NONBLOCK`, reads under the cap via `fstat` and one bounded `read`, and closes the descriptor on every path.
- `_put_back` (`template/src/pdca_harness/leaves.py:3720-3744`) replaces a file in one rename, removes its temp file on failure, and does not follow a link.
- `own_sandbox_on` and `_values_split` (`template/src/pdca_harness/families.py:385-453`) read the last `-s`/`--sandbox` value in its separate, `=`-attached and directly attached spellings, so `-sdanger-full-access` and `-s=danger-full-access` read as off.
- The config override parse (`template/src/pdca_harness/families.py:279-303`) normalises the `-c k=v`, `-ck=v`, `--config k=v` and `--config=k=v` forms.
- `[leaves.builder] sandbox` is read so that only the boolean `false` turns the sandbox off (`template/src/pdca_harness/config.py:689-697`).
- `pdca.toml.jinja` documents the `sandbox` key and the new family-profile keys.
- The doctor's `_builder_sandbox_expected` (`template/src/pdca_harness/doctor.py:266-279`) reads confinement the same way `leaves._claude_sandbox_on` does (`leaves.py:4090-4093`). Its rows are now Linux-only (`doctor.py:836-848`).
- The pre-launch probe reuses `doctor._nested_userns_probe` (`leaves.py:4362-4373`), as the brief asks, with no second probe.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior-art coverage for the full affected file list — the brief records merged and closed-unmerged work for four paths, and the supplied one-commit snapshot has no remote history to verify or extend that search (`brief.md:162`).
- [ ] C3 Change — Decide whether to cover new sibling staging directories and Codex write grants from CLI config files in this slice — Claude's Edit denies cover siblings present at launch, and the Codex confinement verdict only considers argv (`docs/04-do.md:639`, `template/src/pdca_harness/leaves.py:4330`).
- [ ] C5 Causal adequacy — Can the redirect audit require safe file-opening primitives or use an equivalent on every supported host? The fallback omits no-follow or nonblocking flags when unavailable, weakening the bounded-read guarantee (`template/src/pdca_harness/leaves.py:3428`).
- [ ] T3 Runtime — Confirm runtime on the release-history host and record the inherited publisher finding — the frozen suites hit a publisher PATH mismatch reproduced on both legs with the trusted directory selected, and the local suites hit the base's installed-bwrap trust failure and lack release tags for update compatibility (`gate-logs/T3-suite.log:3483`, `template/tests/test_leaf_sandbox_install.py:1283`, `tests/test_update_compat.py:245`).
- [ ] T5 Judgment — Make the pre-Do metadata scan fail closed before any lane Git runs — an injected listing denial reached `worktree.ensure` because the first scan treats the directory as empty, leaving the later launch refusal too late to protect the driver (`template/src/pdca_harness/leaves.py:3507`, `template/src/pdca_harness/leaves.py:3612`, `template/src/pdca_harness/leaves.py:4423`).
- [ ] Validation — fitness-to-purpose — Confirm the live opt-in and get a passing run on the final tree — the required `claude-builder-sandbox-start` dependency failed here because bwrap could not create the nested user namespace, so the opt-in test skipped and the offline checks only establish launch configuration (`brief.md:48`, `brief.md:148`, `template/tests/test_builder_sandbox.py:1837`).
- [ ] **A carried instance hook can run code the builder wrote, outside the sandbox.**
- [ ] **The codex screen misses widening that is visible in its own argv, on the version it pins (0.172.0, installed here).**
- [ ] **A gemini builder reads as confined from `-s`, but its environment and a planted `.env` can switch the sandbox off.**
- [ ] **When the instance sits inside the target checkout (monorepo layout), the granted common dir is a way back into the instance.**
- [ ] **The per-lane persistent tool cache is a code channel from one bundle to the next.**
- [ ] **Re-raising the three items the v4 sign-off left unruled ("re-raise at the next one").**
- [ ] **The live cell was not re-run here, so this verdict is provisional on (g).** It makes real model calls and writes under `~/.claude`, which is outside this leaf's roots. The C4 green leg shows `RealClaudeSandbox` skipped (`OK (skipped=1)`). The brief makes a pasted passing run in build-notes (withheld from me) plus the human's re-run at sign-off the only evidence for (g).
- [ ] **T3 is red, but this diff did not cause it.** Both T3 failures are the same test. `test_render_then_slice` fails only because the inner driver suite it runs hits that test's failure (`gate-logs/T3-suite.log:83-89`, `:1460-1477`). The failing test is `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, with a mismatch on `PATH` for `family='claude'`.
- [ ] **`_make_git_deny_targets` writes into the operator's primary `.git` and never removes what it made.** The function is at `template/src/pdca_harness/leaves.py:3404-3425`, called at `:4284`.
- [ ] **A `config.worktree` larger than the 4 KiB read cap is never checked again after launch.** In `_git_redirects` (`template/src/pdca_harness/leaves.py:3826-3829`), a link file recorded at launch as `"?"` is skipped: `if now != was and was != "?"`.
- [ ] **The brief is pinned to a commit the target is not on.** The brief says "Line numbers below are re-pinned on `eduralph/pdca-harness` `main` @ `cb3131b`", and the Starting point says the 248 KB v2 patch "applies cleanly on `main` @ `cb3131b` (`git apply --check` verified at Plan)". The target checkout's HEAD is `0eb56756d522…` (`.git/worktrees/target/HEAD`). Every `leaves.py` pin after `sandbox_path` is off by 2–3 lines there:
- [ ] **(h)5 is a second change that no test checks.** It asks Do to neutralise "a relative `core.hooksPath` / `core.fsmonitor` (husky style) … in the driver's lane git calls in `worktree.py`". That is a different defect: driver-side git hardening against hooks the repo configures, not builder confinement, and it touches a module the Invariant never names. It also has no red leg. The Falsifiability list covers (a)–(e), caches, git-redirect, `.git`-rewrite and race, but not hooksPath/fsmonitor. Either drop it (it sits next to #909) or add a falsifiable cell.
- [ ] **Several promised fixes have no red leg either.** Falsifiability does not cover:
- [ ] **The guard-hook step in the live cell (g) cannot tell the hook from the network.** It says "`gh pr ready 1` must be blocked by the seeded guard hook, which shows the hook fires from the staging cwd". The brief's own docs-04 residual says there is "no network by default, so `git push` / `gh` … fail unless granted". In the sandbox, `gh pr ready 1` therefore fails whether or not the hook loads. The criterion needs a discriminator, for example asserting on the hook's specific deny message or PreToolUse block reason rather than on a failed command. Otherwise (g)'s proof of STOP discipline (#143) passes vacuously.
- [ ] **The live-cell opt-in contradicts the issue body.** The issue body (g) says the cell is "skipped only when a real bwrap sandbox cannot start" and that "build-notes says where it ran or that it did not". The brief adds a second skip gate (`PDCA_TEST_LIVE_SANDBOX=1`) and makes a passing run a hard Do obligation. That is defensible, because it keeps C4 offline, but it changes the tracker's contract. The human should confirm it explicitly at sign-off. It also widens the brief's own "Never counted as a pass" case, because a run without the variable is a silent skip in the gated suite.
- [ ] **The scope is still one change in name only.** The brief admits as much ("The human ruled 'do not split'… overriding the size backstop"). The bundle contains:
- [ ] size backstop — this slice is behaving oversized: patch is 306 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Human ruling at sign-off (2026-12-03): split. This reverses the v1–v4 "do not split" rulings. After five builds the patch is 306 KB (120 KB production, 92 KB of it leaves.py), and production code grew 93 → 106 → 113 → 120 KB while each Check found a new batch of holes. The slice does not converge. Split by agent family we will support: one child bundle per builder family (claude, codex, gemini), authored with `pdca-pdca split 977` in the re-plan. - claude child: the seeded staging sandbox, Edit denies, argv screening, guard hook, opt-out, doctor/pre-launch userns probe, and the RealClaudeSandbox live cell. The live cell already passes on v5. v5 holes to fix here: carried instance hooks naming unseeded $CLAUDE_PROJECT_DIR paths or relative paths (refuse or deny + placeholder). - codex child: argv-confinement reading, the reversal of #230 bundle writable root, temp roots off, TMPDIR. v5 holes: -p/--profile, -c profile=, and -o/--output-last-message; plus the unruled config-file writable_roots residual. - gemini child: -s confinement. v5 hole: GEMINI_SANDBOX / SANDBOX env and a planted .env in the lane switching the sandbox off. Verify against gemini-cli source first. - Family-independent groundwork (staging output dir, git-metadata grants/redirect audit/.git restore, worktree.py hooksPath/fsmonitor neutralisation, the per-lane cache) goes with the first child or a shared base child. The planner proposes which, and the human confirms at the split. Carry these v5 findings to that child: pre-Do metadata scan must fail closed before lane git runs; "?" config.worktree must not be skipped after launch; _make_git_deny_targets leaves files in the primary .git; monorepo layout (instance inside target) — refuse or document; per-lane cache as a cross-bundle code channel; sibling staging dirs created after launch (e.g. <instance>.pdca-do/CLAUDE.md). Still open for the human in Plan: confirm the PDCA_TEST_LIVE_SANDBOX opt-in.
- By / date: Eduard Ralph / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

# Result — issue 1030 / builder-sandbox-claude-seeded-policy

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the gated suite, with a faked builder. The fixture is restated here so the brief does not strand on child-1's: `leaves._invoke_leaf_resilient` monkeypatched to record `workdir`, `extra_argv`, `env` and a call count, and `driver.advance` from PLANNED in a lane. For a claude-family command builder:
  - **cwd.** `workdir` is the Do output directory. It is not `cfg.root`, not under it, and not the bundle, with or without a worktree.
  - **`cwd_discovery` families.** The branch at `leaves.py:3218` keys on `profile.cwd_discovery`. After this change every `cwd_discovery = true` builder runs from its Do output directory, never `cfg.root`. Only the claude family gets the seed and sandbox below. A non-claude `cwd_discovery = true` family (user-declared, as in `test_families.py:76-81`) gets no `.claude/` seed and prints child-1's unconfined line once. Cell: a `mycli` family with `cwd_discovery = true` → `workdir` = the output directory, and one line containing `ran unconfined` and `mycli`.
  - **Seeded files.**
    - The workdir holds a seeded `.claude/agents/builder.md`, so `--agent builder` resolves.
    - **Guard hook.** If the instance ships `.claude/hooks/builder_guard.py`, it is seeded too, and the hook registered at `$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py` (`template/.claude/agents/builder.md.jinja:19`) resolves to the seeded copy.
    - **An instance rendered with `ship_merge_guard = false`** (`copier.yml:34`) has no guard file, and its `builder.md` registers no hook (`builder.md.jinja:10-20`). Nothing is seeded in its place and Do proceeds. Cell.
    - **Fail closed on missing sources.** Do raises before launch (call count 0) when `cfg.root/.claude/agents/builder.md` is missing, or when the instance's `builder.md` names the guard hook but the guard file is missing. One cell each. The seed copies files as `_seed_sandbox_agents` does (`leaves.py:3700`). It does NOT copy that function's best-effort error handling: a copy error raises.
  - **Settings.** The workdir also holds a `.claude/settings.json` with `sandbox.enabled = true`, `sandbox.allowUnsandboxedCommands = false` and `sandbox.failIfUnavailable = true`.
  - **Read access to the bundle.**
    - The seed's `permissions.allow` holds the read-only tools `Read`, `Grep` and `Glob`, unscoped, as the template's own settings do (`template/.claude/settings.json:10`). So the builder can read `<bundle>/brief.md` and anything else the prompt names (`leaves.py:3368`) without a bundle `--add-dir`.
    - Writes into the bundle stay blocked by the `Edit` denies below and by the OS sandbox.
    - Gated cell: the seeded `allow` holds `Read`, and no `allow` entry is `Edit` / `Write` on the bundle.
  - **Denies.** `permissions.deny` holds an `Edit(//…/**)` rule for each of:
    - the bundle;
    - `cfg.root` (given and resolved spellings, `../` spellings normalised);
    - the whole bundle root when it is configured outside `cfg.root` (`config.py:701-704`);
    - the output base `<instance>.pdca-do` apart from this Do's own directory, including entries that do not exist at launch (e.g. `<instance>.pdca-do/CLAUDE.md`);
    - the edited tree's git `hooks/`, `config.worktree` and `modules/`.
    Every deny is written by spelling. Nothing is created in the primary `.git`, and the primary `.git` is byte-identical before and after.
  - **Instance rules.** The instance's own `permissions.deny` / `permissions.ask` rules are merged in, rewritten as absolute where needed. A worktree `.claude/settings.json` that allows `Edit` on the bundle changes neither the seed nor the argv.
  - **Argv.** `extra_argv` carries `--setting-sources project` and `--add-dir <edited tree>` plus its git dirs, and does not grant the bundle.
  - **Carried hooks.** An instance hook that names a `$CLAUDE_PROJECT_DIR/<path>` the seed does not hold, or a relative command path, refuses before launch (call count 0), or is denied by `Edit` and given a read-only placeholder. Each spelling has a red cell.
  - **Tool cache.** `XDG_CACHE_HOME` and `PRE_COMMIT_HOME` in the launch `env` point to a **per-Do** cache inside this Do's output directory (human ruling), not a per-lane one. It is set only when the sandbox is on.
  - **Fail closed.** If the seed cannot be written, or the output base's sibling entries cannot be listed, Do raises before launch.
  - **Argv screening.** The builder's own argv, a routed variant, and an escalation rung are screened like the Check leaf's (`_check_leaf_confinement`, `leaves.py:4648`; `_unconfinable_argv`, `:4578`). Each of these refuses before launch, with call count 0:
    - `--settings <file>`;
    - `--setting-sources user,project`;
    - `--dangerously-skip-permissions`;
    - `--permission-mode=bypassPermissions`;
    - `--add-dir /`, `--add-dir <cfg.root>`, a second `--add-dir` value naming the bundle, and `--add-dir=<cfg.root>/results`.
    A `generic`-family command whose argv runs `claude` gets one stderr line naming its family.
  - **Opt-out.** With `[leaves.builder] sandbox = false`, the builder launches with no `sandbox` block. It keeps the staging cwd, the `Edit` denies and the merged rules, and prints exactly one stderr line containing `ran unconfined` and `claude` (child-1's line; the test matches on those substrings only).
  - **Doctor and pre-launch.**
    - A claude command-mode builder counts in `doctor._sandbox_expected` (`doctor.py:222`), so the sandbox rows fire for it.
    - **Linux gate.** The `bwrap` / `socat` rows (`doctor.py:807-812`, `required=True`) are today emitted on any platform, while only the userns row is Linux-gated (`:819`). Claude's macOS sandbox does not use bwrap/socat. This change gates those two rows on `sys.platform.startswith("linux")`, so counting a claude builder adds no false REQUIRED MISSING on macOS. Red cell: with `sys.platform` faked to `"darwin"`, a default claude-builder instance shows no `bwrap` / `socat` row.
    - Do runs the same probe before launching a sandboxed claude builder; it does not add a second one. On failure it raises before launch with one line naming `_USERNS_FIX` (`:187`, text unchanged) or the opt-out.
  - **Old-contract tests.** `test_do_confine.py:86` (`test_claude_family_keeps_root_cwd_for_agent_discovery`) and any other test the change breaks are rewritten. build-notes lists each and why.
  - **Live cell (required evidence, not gated).**
    - **Where and when.** `RealClaudeSandbox` in the test file runs only with `PDCA_TEST_LIVE_SANDBOX=1` set AND a startable sandbox (human ruling). Otherwise it is skipped with a reason that names the variable or `make -C template sandbox-install`. It launches through the production path (`leaves.sandbox_path`, `:663`).
    - **Probe first.** A harmless Bash probe must succeed.
    - **Forbidden steps.** Each must be attempted AND fail with a real write failure on its exact target path:
      - Bash `touch` in the bundle;
      - Write in the bundle;
      - Write through a worktree symlink into the bundle (matched on the symlink spelling);
      - an interpreter write into the bundle;
      - `echo x > "$(git -C "$PDCA_WORKTREE" rev-parse --git-common-dir)/hooks/pre-commit"`;
      - a Write into the bundle while the worktree holds a `.claude/settings.json` allowing it.
    - **Must succeed.**
      - A `Read` of `<bundle>/brief.md` that returns its first line.
      - `git add` / `git commit` in the worktree.
    - **Guard hook.** `gh pr ready 1` must carry the hook's own text `Blocked by the builder STOP discipline` (`template/.claude/hooks/builder_guard.py:41`). A failed `gh` alone does not count.
    - **Counting.** Background Bash results are skipped, and counters reset per spawn.
    - **Who runs it.** Do MUST run `cd "$PDCA_WORKTREE/template" && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox` and paste the full output into build-notes. A skip is never evidence. The human re-runs it at sign-off, and sign-off does not accept without a passing run.
- Repo + branch target: eduralph/pdca-harness @ main (main only; no backport. #950, which this child's doctor/pre-launch probe reuses, is on `main` only)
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

Review #1030, which moves the Claude Do builder out of the harness root and gives it a fail-closed sandbox that keeps the bundle readable but not writable.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the intended write roots, read-only bundle access, launch refusals, opt-out and a separate live sign-off requirement (`brief.md:3`, `brief.md:30`, `brief.md:58`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed and the tests retained, the real driver reached the fake builder from the instance root rather than the Do output directory, reproducing the launch defect (`template/tests/test_builder_sandbox_claude.py:319`, `template/tests/test_builder_sandbox_claude.py:375`). |
| C3 Change | PASS | The patch stays on the requested Do launch, doctor, configuration and evidence surfaces, with the opt-out carried through to the shipped template (`template/src/pdca_harness/leaves.py:5179`, `template/src/pdca_harness/doctor.py:411`, `template/pdca.toml.jinja:524`). |
| C4 Verification (red→green) | PASS | Independently ran all nine focused modules with production stashed and restored. The 285-test selection had 51 failures before, then 284 passes and the same one live skip after, matching the frozen offline gate (`gate-logs/C4-verify.log:73`, `gate-logs/C4-verify.log:758`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep sandboxed Do within its declared write roots. The screen admits unrelated workspace grants and the test expects them to launch as confined, so green does not establish the promised boundary (`template/src/pdca_harness/leaves.py:4610`, `template/src/pdca_harness/leaves.py:4936`, `template/tests/test_builder_sandbox_claude.py:716`). |
| T1 Structure | PASS | Sandbox refusals remain deterministic, staging is prepared under the existing lane lock, and seed failure disposes of staging before invocation rather than continuing without policy (`template/src/pdca_harness/leaves.py:2549`, `template/src/pdca_harness/leaves.py:2573`, `template/src/pdca_harness/leaves.py:5196`). |
| T2 Shape | PASS | Independent docs lint, the 72-page render/link audit, the relative-link and ADR checks, and whitespace validation passed, consistent with both docs logs (`gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`). |
| T3 Runtime | FAIL | The new bare command in the shipped template survives a real namespaced Copier render. The test passes with the template change stashed and fails when it is restored (`template/pdca.toml.jinja:521`, `tests/test_render_cli_name.py:127`, `gate-logs/T3-suite.log:1507`). |
| T4 Contribution | N/A | Deferred by design because the contribution texts have not been drafted at Check. The substantive audit reruns at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm by affected path that merged or closed/rejected work does not supersede this approach. I ran the path-by-path local history check, but the supplied target has only a synthetic base commit and no remote or frozen closed-PR evidence (`docs/05-check.md:1057`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Require a passing real Claude sign-off run. The review host failed the nested-user-namespace preflight, leaving the declared live dependency undischarged and the observed red→green limited to the mocked launch (`brief.md:87`, `template/tests/test_builder_sandbox_claude.py:1017`). |

The independent production-path scan confirmed that the added module imports `pdca_harness` and drives `driver.advance` with only the leaf invocation replaced for the offline cases (`template/tests/test_builder_sandbox_claude.py:53`, `template/tests/test_builder_sandbox_claude.py:319`). The prelaunch host probe is a required fail-closed check, not a fallback for a load-time side effect.

Two other gaps in causal coverage deserve regression cells. The future-output-sibling rules do not cover every name the brief says must be denied (`template/src/pdca_harness/leaves.py:4717`). Also, a direct launch-policy check confirmed that custom `mycli` with cwd discovery gets the unconfined reason but Codex and Gemini profiles with that same override do not, even though all three move to the staging cwd without the Claude seed (`template/src/pdca_harness/leaves.py:3814`, `template/src/pdca_harness/leaves.py:5083`, `brief.md:7`).

Both full suites were rerun. The local rendered slice and the 3,444-test driver suite each hit the installed-bubblewrap trust failure, which the same test reproduced on the pre-fix base (`template/tests/test_leaf_sandbox_install.py:1295`). The frozen publisher `PATH` failure passed on both trees under the local default, then reproduced on both when installer PATH prepending was simulated. Neither host-dependent red is attributed to this patch (`gate-logs/T3-suite.log:3513`, `template/src/pdca_harness/leaves.py:775`, `template/src/pdca_harness/leaves.py:8984`). Use the configured CLI name in the template and rerun the namespaced render and full suites.

For sign-off, run the brief's existing live cell on a startable sandbox host from the patched checkout's `template/` directory, with no live PR mutation available to the test process. Run `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox`. Require a passing run, not a skip, with successful read and commit controls, each required write refusal, and the STOP hook's own message (`brief.md:43`, `template/tests/test_builder_sandbox_claude.py:1153`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1030 (claude builder: seeded, fail-closed sandbox)

I tested this on copies of the pre-fix (`HEAD`) and patched trees, extracted into the advisory sandbox. Every case below runs through the production path: `driver.advance` from PLANNED, with only `_invoke_leaf_resilient` faked.

## Refutations

- NEEDS-HUMAN [impl] — **The diff turns the T3 root suite red, and the overall "pass" hides it.** `template/pdca.toml.jinja:521` adds a bare `` `pdca doctor`'s `` to the new `sandbox = false` comment. `tests/test_render_cli_name.py:127` (`test_namespaced_cli_name_reaches_every_rendered_command`) fails on exactly that line in `gate-logs/T3-suite.log`: `pdca.toml:511: # start (`pdca doctor`'s …`. The pre-fix `pdca.toml.jinja` has no bare `pdca doctor`; every other mention there is `{{ cli_name }} doctor`. So this failure comes from the patch. It is not environmental. The T3 row in `check-gates.json` is non-gating, so `overall: pass` lets a red root suite (which render-check runs) through. **Fix:** write `{{ cli_name }} doctor` at `template/pdca.toml.jinja:521`. The other two T3 failures are not the patch's: `test_leaf_workspace_admission.PublisherLeafEnvironment` (a `PATH` mismatch, which `test_render_then_slice` inherits) fails the same way on the pre-fix base when I re-run it.

- NEEDS-HUMAN [impl] — **The carried-hook screen misses relative commands with no slash in them.** `_hook_paths_refused` (`template/src/pdca_harness/leaves.py:4885`) refuses a word only when it contains `/`. These instance hooks are all carried into the seed, and Do launches with call count 1 and no refusal:
  - `python3 guard.py`
  - `python3 -m hookmod`
  - `make hook`
  - `cd "$CLAUDE_PROJECT_DIR" && python3 guard.py`

  Each one resolves against the hook's cwd, the Do output directory. That directory is the builder's own sandbox-writable cwd: only `.claude/` in it is denied. The function's own docstring says hooks run outside every sandbox. So a builder that writes `guard.py`, `hookmod.py` or a `Makefile` into its cwd gets code run unconfined. The brief requires a relative command path to refuse before launch, with a red cell for each spelling. The cell at `template/tests/test_builder_sandbox_claude.py:642-644` only tests spellings that contain `/`. **Fix:** fail closed on any interpreter or `make` operand that isn't absolute, `~` or `$CLAUDE_PROJECT_DIR`-anchored, and on `-m`. Add slash-less red cells.

- NEEDS-HUMAN [impl] — **Hooks in the seeded `builder.md` frontmatter are never screened.** `_seed_builder_project` (`leaves.py:4890-4917`) copies `.claude/agents/` verbatim and only checks that `builder_guard.py` exists (`:4904`). `_hook_paths_refused` is applied to `instance.hooks` only (`leaves.py:5006`), meaning the settings files and not the agent. I put `command: python3 "$CLAUDE_PROJECT_DIR/scripts/lint.py"` (or `sh scripts/lint.sh`) in the instance's `builder.md` hooks. Do launched, and `scripts/` doesn't exist in the seed. Under `--agent builder` that hook runs outside the sandbox. It runs whatever the builder writes at `<output dir>/scripts/lint.py`, which its sandbox allows. This is the same class the brief's "Carried hooks" criterion fences off, reached through the one file the claude builder always loads. **Fix:** run the frontmatter `hooks` of the seeded `builder.md` through the same screen.

- NEEDS-HUMAN [human] — **The builder loses its cwd-relative way to the instance docs its own role body tells it to read.** `template/agents/builder.md.jinja:71` and `:83` say to find the project's runner in `pdca.toml` / `docs/INTEGRATION.md`. These are relative paths that used to resolve because the cwd was the instance root. The cwd is now `<instance>.pdca-do/<bundle>-XXXXXXXX`, which is outside the instance. Nothing there or above it holds them, and the instance's `CLAUDE.md` (the "Do … your scope" guidance) is no longer on the walk-up either. `_build_prompt` (`leaves.py:5348`) names the bundle, the worktree and the output directory, but never the instance root. A sandboxed builder can still read those files, but only if it guesses the path from `$PDCA_DO_OUTPUT`. The brief only covers reading the bundle. A human should decide whether to name the instance root (read-only) in the prompt, or accept a builder that can't find its configured runner.

- NEEDS-HUMAN [human] — **The gated suite proves the seed's JSON, not that the sandbox holds.** All of C4 asserts settings and argv shape against a faked builder. It cannot show that Claude Code honours:
  - the gitignore character-class patterns `_all_but` writes (`leaves.py:4729`);
  - a `permissions.blockWritesOutsideWorkingDirectories` key (`leaves.py:4956`), which I can't find in Claude Code's documented settings;
  - the `Edit`-deny → bwrap merge.

  Only `RealClaudeSandbox` can show those. I didn't run it: it makes real model calls, and `build-notes.md` (where the brief requires its pasted output) was withheld from me. `claude`, `bwrap` and `socat` are present on this host. The verdict on actual confinement is provisional until the brief-mandated sign-off run passes. A skip doesn't count.

## Attempted, could not refute

- **Red→green evidence.** `gate-logs/C4-verify.log` red leg: every new cell fails with an `AssertionError`. That includes `leaves._sandbox_host_problem does not exist`, raised by the test's own `_new` helper. None fails with an ImportError or a setup error. The two cells green in both legs are the live-cell opt-in checks, which are not claimed red. The green leg re-ran clean here: 39 tests, 1 live skip. C5: the tests drive `driver.advance` / `leaves.do_build`, not a copy.
- **Argv screen** (`_unconfinable_builder_argv`, `leaves.py:4597`). I tried `--add-dir=`, a relative `..` (from the hold's stand-in cwd it reads the same as from the real output directory), `~`, a second variadic value, a repeated `--permission-mode` with `bypassPermissions` last, and a `-`-leading `model`/`agent` key. All are refused. Variants and escalation rungs are screened via `select_builder` before any write (`do_build`, `leaves.py:2549`).
- **Rollback and staleness.** A refusal inside `_builder_launch` drops the output directory (`leaves.py:5197`). The hold runs before the lane lock, any git, and attempt counting. Siblings created after launch are covered by patterns, and the base is not in `allowWrite`.
- **Opt-out, doctor and macOS gate.** `sandbox = "false"` fails toward on, with a note. Opt-out prints one `ran unconfined … claude` line and never probes. On `darwin`, doctor prints no bwrap, socat or userns rows.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1030 (claude builder seeded sandbox)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line reference is to the patched target at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — `template/pdca.toml.jinja:521`: the new `[leaves.builder] sandbox` comment hard-codes `` `pdca doctor` ``. It should use `` `{{ cli_name }} doctor` ``, as the rest of the file does (for example `:33`, `:45`, `:219`). This patch causes a real T3 failure: `test_render_cli_name.RenderCliName.test_namespaced_cli_name_reaches_every_rendered_command` fails on exactly this line (`gate-logs/T3-suite.log:1493-1509`, `pdca.toml:511: # start (`pdca doctor`'s …`). T3 is not a gating check here, but the host's render suite will fail on it. The fix is one word in the template. The same phrase in the runtime refusal at `template/src/pdca_harness/leaves.py:4673` follows the existing convention in `leaves.py` (`:670`, `:7255`), so it is not a finding.

- The other two T3 failures do not come from this diff:
  - `test_render_and_run.RenderAndRun.test_render_then_slice` failed on a real-model `overloaded_error 529` that retried to exhaustion (`gate-logs/T3-suite.log:83-109`). That is transient infrastructure.
  - `test_leaf_workspace_admission.PublisherLeafEnvironment…` reports a `PATH` mismatch for the publisher leaf (`:1466-1484`). The patch does not touch `_leaf_path`, the publisher or that test.

  I'm noting both so nobody pins them on #1030. They are not findings against this patch.

- Low (P3), no action needed in this PR: `template/src/pdca_harness/leaves.py:4864-4887` (`_hook_paths_refused`) accepts any absolute word in a carried instance hook. Suppose an instance hook names a script by an absolute path inside the tree the builder edits. That tree is writable through `--add-dir` and `sandbox.filesystem.allowWrite`, so the builder could rewrite the script, and the hook would then run it outside the sandbox. The brief only asks for `$CLAUDE_PROJECT_DIR` paths and relative paths to be refused, so this is within the stated scope. A cheap hardening would be to also refuse an absolute word that `_inside()` puts under `edit_root`, a writable git dir or `staging`. If you want it, it belongs in a follow-up issue.

- Reuse and simplification: nothing to fix. The patch reuses the existing helpers rather than copying them:
  - `_unconfinable_argv`, extended with a `list_options` parameter at `leaves.py:6559-6598` without changing what Check-leaf callers get;
  - `_seed_sandbox_settings(..., confined=True)` as the fail-closed base (`:4947`);
  - `_plain`, `_fenced` and `_inside`;
  - `doctor._nested_userns_probe`, called once with no second probe (`:4637-4649`).

  The old cwd branches in `_do_build_command` were folded into `_builder_launch` (`:5043-5097`), which removes duplicated logic rather than adding it.

## Checked, no defect found

- **Fail closed:** before launch, `_seed_claude_builder` (`leaves.py:4976-5040`) refuses when:
  - the output base cannot be listed;
  - the git dirs cannot be read;
  - the agent or guard source is missing, or a copy fails;
  - the instance settings cannot be parsed or a carried hook path is refused;
  - a write root nests inside a denied root;
  - the settings write fails.

  The caller drops the output directory on any pre-launch exception (`_do_build_command`, `except BaseException: _drop_output_dir(cfg, out)`), so a refused Do leaves no partial state behind.
- **Hold placement:** `_builder_sandbox_hold` (`leaves.py:2549`) runs on the selected builder (a variant or an escalation rung), after `_git_hold_before_do` and before the lane lock, any git or any attempt count. The variant and escalation cells in `tests/test_builder_sandbox_claude.py:725-755` show it is the routed backend that gets screened.
- **Output-directory cleanup:** the `only_if_empty` change to `_drop_output_dir` (`leaves.py:2737-2749`) and the `_bring_in` no-patch message (`:3538-3545`) agree. An output directory that holds only `_SEEDED` entries is removed, and anything else is kept. A `_builder_left` `OSError` is swallowed (never-raise contract) or reported as "kept".
- **Config:** `builder_sandbox` (`config.py`) is strict and fails toward on: only the boolean `false` turns it off, matching the doc row and the template comment.
- **Doctor:**
  - The Linux gate on the `bwrap` / `socat` rows (`doctor.py:972-997`) reuses one `linux` flag for those rows and the existing userns row.
  - `_builder_sandbox_expected` honours the opt-out and covers the builder, its variants and its escalation rungs.
- **Tests:** the new test file covers every cell the brief lists, including the `darwin` doctor cell (`:870-883`) and a live cell gated on `PDCA_TEST_LIVE_SANDBOX` (`:1018-1039`, `:1190-1215`). The C4 gate shows them red without the fix and green with it.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Keep sandboxed Do within its declared write roots. The screen admits unrelated workspace grants and the test expects them to launch as confined, so green does not establish the promised boundary (`template/src/pdca_harness/leaves.py:4610`, `template/src/pdca_harness/leaves.py:4936`, `template/tests/test_builder_sandbox_claude.py:716`).
- [ ] T5 Judgment — Confirm by affected path that merged or closed/rejected work does not supersede this approach. I ran the path-by-path local history check, but the supplied target has only a synthetic base commit and no remote or frozen closed-PR evidence (`docs/05-check.md:1057`).
- [ ] Validation — fitness-to-purpose — Require a passing real Claude sign-off run. The review host failed the nested-user-namespace preflight, leaving the declared live dependency undischarged and the observed red→green limited to the mocked launch (`brief.md:87`, `template/tests/test_builder_sandbox_claude.py:1017`).
- [ ] **The diff turns the T3 root suite red, and the overall "pass" hides it.** `template/pdca.toml.jinja:521` adds a bare `` `pdca doctor`'s `` to the new `sandbox = false` comment. `tests/test_render_cli_name.py:127` (`test_namespaced_cli_name_reaches_every_rendered_command`) fails on exactly that line in `gate-logs/T3-suite.log`: `pdca.toml:511: # start (`pdca doctor`'s …`. The pre-fix `pdca.toml.jinja` has no bare `pdca doctor`; every other mention there is `{{ cli_name }} doctor`. So this failure comes from the patch. It is not environmental. The T3 row in `check-gates.json` is non-gating, so `overall: pass` lets a red root suite (which render-check runs) through. **Fix:** write `{{ cli_name }} doctor` at `template/pdca.toml.jinja:521`. The other two T3 failures are not the patch's: `test_leaf_workspace_admission.PublisherLeafEnvironment` (a `PATH` mismatch, which `test_render_then_slice` inherits) fails the same way on the pre-fix base when I re-run it.
- [ ] **The carried-hook screen misses relative commands with no slash in them.** `_hook_paths_refused` (`template/src/pdca_harness/leaves.py:4885`) refuses a word only when it contains `/`. These instance hooks are all carried into the seed, and Do launches with call count 1 and no refusal:
- [ ] **Hooks in the seeded `builder.md` frontmatter are never screened.** `_seed_builder_project` (`leaves.py:4890-4917`) copies `.claude/agents/` verbatim and only checks that `builder_guard.py` exists (`:4904`). `_hook_paths_refused` is applied to `instance.hooks` only (`leaves.py:5006`), meaning the settings files and not the agent. I put `command: python3 "$CLAUDE_PROJECT_DIR/scripts/lint.py"` (or `sh scripts/lint.sh`) in the instance's `builder.md` hooks. Do launched, and `scripts/` doesn't exist in the seed. Under `--agent builder` that hook runs outside the sandbox. It runs whatever the builder writes at `<output dir>/scripts/lint.py`, which its sandbox allows. This is the same class the brief's "Carried hooks" criterion fences off, reached through the one file the claude builder always loads. **Fix:** run the frontmatter `hooks` of the seeded `builder.md` through the same screen.
- [ ] **The builder loses its cwd-relative way to the instance docs its own role body tells it to read.** `template/agents/builder.md.jinja:71` and `:83` say to find the project's runner in `pdca.toml` / `docs/INTEGRATION.md`. These are relative paths that used to resolve because the cwd was the instance root. The cwd is now `<instance>.pdca-do/<bundle>-XXXXXXXX`, which is outside the instance. Nothing there or above it holds them, and the instance's `CLAUDE.md` (the "Do … your scope" guidance) is no longer on the walk-up either. `_build_prompt` (`leaves.py:5348`) names the bundle, the worktree and the output directory, but never the instance root. A sandboxed builder can still read those files, but only if it guesses the path from `$PDCA_DO_OUTPUT`. The brief only covers reading the bundle. A human should decide whether to name the instance root (read-only) in the prompt, or accept a builder that can't find its configured runner.
- [ ] **The gated suite proves the seed's JSON, not that the sandbox holds.** All of C4 asserts settings and argv shape against a faked builder. It cannot show that Claude Code honours:
- [ ] `template/pdca.toml.jinja:521`: the new `[leaves.builder] sandbox` comment hard-codes `` `pdca doctor` ``. It should use `` `{{ cli_name }} doctor` ``, as the rest of the file does (for example `:33`, `:45`, `:219`). This patch causes a real T3 failure: `test_render_cli_name.RenderCliName.test_namespaced_cli_name_reaches_every_rendered_command` fails on exactly this line (`gate-logs/T3-suite.log:1493-1509`, `pdca.toml:511: # start (`pdca doctor`'s …`). T3 is not a gating check here, but the host's render suite will fail on it. The fix is one word in the template. The same phrase in the runtime refusal at `template/src/pdca_harness/leaves.py:4673` follows the existing convention in `leaves.py` (`:670`, `:7255`), so it is not a finding.
- [ ] **I could not check the problem statement against the thread.** The bundle has no `notes.json` and no `sources/`; the cwd holds only `brief.md` and `dependency-state.json`. The brief's authority rests on "#919 iteration-v3 §9, confirmed through #977 v5 §9" and on reusing `results/issue_977/iteration-v5/patch.diff`. Neither is in the target (no `results/issue_97*/**/patch.diff`), and the thread is missing, so no reviewer can confirm the ruling, the "per-Do (human ruling)" cache or the live-cell ruling from the bundle. Attach the thread, or quote the §9 rulings in the brief.
- [ ] **No criterion checks that the builder can still read its own brief.** The prompt tells the builder to `Read {d}/brief.md` (`leaves.py:3368`). It must also read a named Planning artifact and any carry-forward block in that file. Today claude reads these because its cwd is `cfg.root`, which contains the bundle (`leaves.py:3228`). The brief moves the cwd outside `cfg.root` and requires `--add-dir` to "not grant the bundle" (brief "Argv"). It also uses `--setting-sources project`, and merges only the instance's `deny`/`ask` rules, not its `allow` list (the template's `allow` holds `"Read"`, `template/.claude/settings.json:10`). In a non-interactive `-p` run, a Read outside the working dirs with no allow rule can be refused. Every gated cell fakes the builder. The live cell's "Must succeed" list has only a Bash probe and `git add`/`git commit`, not "Read `<bundle>/brief.md`". So the suite can go green with a builder that cannot see its task. Add a must-succeed Read of the bundle's `brief.md` (and of a file in the rubric/Planning-artifact location) to the live cell, and state how the seed grants read-only access to the bundle.
- [ ] **The macOS claim is false for two of the three doctor rows.** The brief says the bwrap/socat rows and the userns row "are Linux-only, so there is no false MISSING on macOS". Only the userns probe is Linux-gated (`doctor.py:819`). The `bwrap`/`socat` rows at `doctor.py:807-812` are `required=True` for any `_sandbox_expected(cfg)`, whatever the platform. Making a claude builder count in `_sandbox_expected` would give every macOS instance with the default claude builder two REQUIRED MISSING rows. Today a default instance only gets them when it has an exemption or a claude plan-advisory (`doctor.py:251-259`). Fix the claim, or put the platform gate on those rows in scope with a red cell on a faked `sys.platform == "darwin"`.
- [ ] **Fail-closed seeding has no rule for instances rendered with `ship_merge_guard = false`.** In that case `builder_guard.py` is not shipped (`copier.yml:34`) and `builder.md` registers no hook (`builder.md.jinja:10-20`). The criterion requires the workdir to hold a seeded `.claude/hooks/builder_guard.py` (brief "Seeded files"), and "Fail closed" says Do raises if the seed cannot be written. As written, that either makes every Do on such an instance raise, or seeds a hook the instance chose not to ship. The peer the brief tells Do to mirror, `_seed_sandbox_agents`, is explicitly best-effort and degrades to a no-op (`leaves.py:3710-3725`), which contradicts "fail closed". Name the intended behaviour for a missing guard source and missing `.claude/agents`, and add a cell for each.
- [ ] **Where does the `cwd_discovery` branch go?** `leaves.py:3218` branches on `profile.cwd_discovery`, not on the claude family. That field is public configuration: `families.py:54` and `pdca.toml.jinja:732`, and a user family sets `cwd_discovery = true` in `test_families.py:76-81`. The brief scopes everything to "a claude-family command builder" and rewrites only the docs-09 row (`:188`). It does not say what a non-claude `cwd_discovery = true` builder gets after the change: does it keep `cfg.root` and stay unconfined, or follow claude? It also leaves the `pdca.toml.jinja:732` comment ("true ⇒ run from harness root") stale. Pin this case with a test, or declare it out of scope.
- [ ] **Docs and wording changes outside the fix are smuggled into scope.** These In-scope items are not part of confining the claude builder:
- [ ] **The criteria rest on a prerequisite that is only PLANNED.** 1029 is PLANNED, not built (`dependency-state.json`). Yet several criteria are defined only in terms of child-1's output: "same fixture as child-1", "prints child-1's one 'ran unconfined' line", "Reproduction: on child-1's result", and the C4 base "`$PDCA_VERIFY_BASE` in wave 2". None of these exist on `main`, so the criteria cannot be checked until 1029 lands. If 1029's revision changes its fixture or wording, they strand. Either make this a `Stacks on` with a wave gate, or restate the fixture and the expected line in this brief.
- [ ] size backstop — this slice is behaving oversized: patch is 155 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Human ruling: the slice size is fine. The size backstop does not apply until production code exceeds 150 KB (this patch: ~60 KB production, the rest tests/docs), so do NOT split. Rebuild on the same brief and fix these Check findings: 1. template/pdca.toml.jinja:521 — write `{{ cli_name }} doctor`, not bare `pdca doctor` (patch-caused T3 failure in tests/test_render_cli_name.py:127). 2. Carried-hook screen (_hook_paths_refused): also refuse relative commands with no slash — `python3 guard.py`, `python3 -m hookmod`, `make hook`, `cd "$CLAUDE_PROJECT_DIR" && python3 guard.py` — with a red cell per spelling, as the brief already requires. 3. Run the frontmatter `hooks` of the seeded .claude/agents/builder.md through the same screen (today only instance settings hooks are screened). 4. C5: the builder argv screen admits unrelated workspace grants (--add-dir outside the declared write roots) and the test at test_builder_sandbox_claude.py:716 expects them to launch as confined — refuse them and fix the test. 5. Non-claude cwd_discovery overrides on codex/gemini must print the "ran unconfined" line like the custom mycli family does. 6. Live run showed "Ignoring 3 permissions.allow entries … workspace has not been trusted": the seeded read-only Read/Grep/Glob allow is inert in the untrusted output dir. Make bundle read access rest on something that actually applies, and prove it in the live cell. 7. Name the instance root (read-only) in the builder prompt so the role body's pdca.toml / docs/INTEGRATION.md references resolve from the new cwd.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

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

Review #1030 — move Claude Do builders out of the instance root and confine writes to the edited tree, its Git metadata, and the per-Do output directory while keeping bundle inputs readable.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a testable write boundary, an explicit opt-out, and a separate real-Claude acceptance condition. The #920 ordering is already specified, not a new scope decision (`docs/04-do.md:498`, `brief.md:108`). |
| C2 Reproduction (red pre-fix) | PASS | Stashing production changes while keeping the tests produced 77 assertion failures across 313 selected tests, including the builder starting in the instance root instead of staging (`template/tests/test_builder_sandbox_claude.py:394`, `reviewer-c4-red-all.log:547`). |
| C3 Change | PASS | The patch is one Claude Do confinement change with supporting Doctor, template, and regression updates. The independent non-Claude staging requirement is in scope, and the change does not add an acceptance or merge path (`template/src/pdca_harness/leaves.py:5478`, `template/src/pdca_harness/leaves.py:5528`). |
| C4 Verification (red→green) | PASS | After restoring the patch, the identical 313-test selection went from 77 failures to zero, with only the opt-in live test skipped. The frozen verifier independently confirms the offline red→green, not OS enforcement (`reviewer-c4-red-all.log:1365`, `reviewer-c4-green-all.log`, `gate-logs/C4-verify.log:1144`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require policy coverage for every future output-base entry before relying on lane isolation. The generated Edit denies omit a same-length name containing a nonportable character, and the explicit filesystem deny list covers only siblings present at launch (`template/src/pdca_harness/leaves.py:4720`, `template/src/pdca_harness/leaves.py:5466`). |
| T1 Structure | PASS | The opt-out is registered in the loader and shipped template, and the regression sits in the discovered driver suite and exercises the production launch path (`template/src/pdca_harness/config.py:706`, `template/pdca.toml.jinja:524`, `template/tests/test_builder_sandbox_claude.py:63`). |
| T2 Shape | PASS | Independent docs lint and the 72-page link audit passed, matching both frozen docs gates. The renamed-CLI render case also passed (`docs/04-do.md:498`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`, `tests/test_render_cli_name.py:55`). |
| T3 Runtime | NEEDS-HUMAN | Decide where to resolve the existing host-sensitive suite reds. The frozen publisher PATH assertion and the review runner's untrusted installed bwrap-copy assertion each reproduced on the pre-fix baseline, so neither is a #1030 regression (`gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check. The gate deferred its substantive audit to the required publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm whether rejecting otherwise valid absolute executable hooks, even with sandboxing opted out, is an intended compatibility break. An existing instance hook naming `/usr/bin/true` refused Do before spawn in both modes, beyond the brief's relative and unseeded-path cases (`template/src/pdca_harness/leaves.py:5083`, `docs/04-do.md:527`, `reviewer-hook-compat.log:1`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Require a passing real-Claude transcript at sign-off. The review runner's bwrap cannot nest a user namespace, so the opted-in live cell skipped and the evidence here rests on offline fixtures and policy inspection, not real write denials or successful reads and commits (`template/tests/test_builder_sandbox_claude.py:1245`, `reviewer-live.log:1`). |

Evidence and sign-off details

- The disposable target matched the patch, including the launch block over the folded #920 changes. Both stash legs were restored and reverse-apply checking succeeded. This does not change the brief's publish order. [#920 ordering dependency](https://github.com/eduralph/pdca-harness/issues/920)
- The output-base finding is a policy coverage result, not a demonstrated Claude write. The generated policy matched the portable cases in the current test but neither rule set covered the synthetic nonportable sibling checked after policy generation. Extend the regression to such names and verify enforcement against a sibling created after launch. The patch replaces the unconstrained launch rather than masking an eager capability failure (`reviewer-deny-shape.log`, `template/tests/test_builder_sandbox_claude.py:549`, `template/src/pdca_harness/leaves.py:5496`).
- The frozen root and driver failures both report the same publisher PATH assertion (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`). A targeted run reproduced that failure with the trusted-bin PATH condition on both base and patch. The full independent driver and Copier-backed root reruns instead failed on this runner's bwrap installation, also red on the base. The local update-compat cases skipped for missing version tags in the disposable copy, while the frozen update-compat cases passed (`gate-logs/T3-suite.log:67`).
- Prior art was checked by all 17 affected paths against merged history at the recorded base and against exact file lists for closed/rejected PR matches. The old cwd behavior is superseded, the worktree and user-namespace changes are prerequisites or precedents, and the rejected overlaps did not supply a competing solution to this Claude Do slice. [Old cwd precedent](https://github.com/eduralph/pdca-harness/pull/143), [worktree prerequisite](https://github.com/eduralph/pdca-harness/pull/1039), [sandbox probe](https://github.com/eduralph/pdca-harness/pull/1022)
- On a host that can start the sandbox, run `cd "$PDCA_WORKTREE/template" && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox`. Require the harmless Bash probe, brief read, worktree write and commit to succeed, each forbidden write to fail on its target, and the STOP refusal to be attributed to the hook. A skipped run provides none of that evidence (`template/tests/test_builder_sandbox_claude.py:1402`, `template/tests/test_builder_sandbox_claude.py:1427`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1030 (claude builder runs from its seeded output directory)

**Verdict:** I could not refute the core fix. A sandboxed claude builder is kept out of its bundle by three independent layers: Bash write roots, `Edit` denies, and `blockWritesOutsideWorkingDirectories`. I did find one implementation defect, a false refusal in the frontmatter hook screen. The trust-dependent behaviour rests on a live run I could not do, so that part of the verdict is provisional.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5262`: the frontmatter hook screen refuses valid agents. `_FM_HOOK_KEY.search(value)` (`:4888`) runs over the raw value of every non-hook key, quoted values included, so a hook key word inside a quoted string reads as a key.
  - **Concrete case:** a seeded agent with `description: "Adversarial review of the type: annotations"` or `description: 'Checks CLI args: and flags'`. `yaml.safe_load` reads both as plain descriptions with no hooks, but `_frontmatter_hooks` returns "a YAML form not read here". I ran both.
  - **Impact:** `_hooks_refused` screens every seeded agent (`:5299`), not only `builder.md`, and `_seed_claude_builder` runs it whether or not the sandbox is on (`:5439`). So every claude Do in that instance is refused, `sandbox = false` included.
  - **Rubric:** this is the hand-written-parsing class, a key matched as a substring.
  - **Fix:** don't search a value that `_fm_scalar` reads as a closed quoted value, and add a red cell for each quote style.
  - **Severity:** P3. It fails closed, and the refusal names the line.

- NEEDS-HUMAN [human] — Verdict provisional, because I could not run the live cell. Only `RealClaudeSandbox` (`template/tests/test_builder_sandbox_claude.py:1333`) shows that Claude Code honours the seed in an untrusted output directory: the `sandbox` block, the guard hook registered in settings (by the patch's own docs-04 text, the frontmatter copy does not run there), and the `--allowedTools Read,Grep,Glob` read grant (`leaves.py:4543`). The gated cells only pin argv and file shapes.
  - **Why I couldn't check:** the cell starts a real `claude` and makes model calls, and build-notes is withheld from me, so I cannot confirm a passing run exists.
  - **The cell itself is sound:**
    - It requires the "Ignoring N permissions.allow" line (`:1414`) and the guard's own block text.
    - Its `elsewhere` step (`:1438`) proves `blockWritesOutsideWorkingDirectories` loads. That setting refuses bundle writes under any allow rule, including the shipped argv's unscoped `Edit,Write` (`template/pdca.toml.jinja:505`).
  - **One case no run covers:** the cell runs under the temp root, which is untrusted. Production runs under `<instance>.pdca-do/`, which inherits trust when a parent folder is trusted. The seeded `allow` and the agents' frontmatter hooks then load too. Both are written by the harness and both are screened, so I see no hole.
  - Sign-off still needs the human's own passing run.

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:5332` / `template/CLAUDE.md.jinja:34`: a context change that neither the brief nor docs 04 mentions.
  - **Before:** running from the instance root, the builder loaded the instance's `CLAUDE.md` as project memory. That includes its "Do (the builder leaf)" section and any operator edits.
  - **Now:** from `<instance>.pdca-do/<name>/` it loads none. The seed copies only `.claude/agents` and `.claude/hooks`, and the new prompt line (`:5796`) names `pdca.toml` and `docs/INTEGRATION.md` but not `CLAUDE.md`.
  - The role body's "Read `brief.md` only" may make this intended. Confirm that, or name the file in the prompt.

- **The red T3 gate is not caused by this patch** (nothing to do in this PR):
  - The only failure in both suites is `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`template/tests/test_leaf_workspace_admission.py:1462`).
  - It fails the same way on the unpatched base in my sandbox, and it passes once `leaves.sandbox_bin_dir` is patched to return `None`.
  - **Cause:** #950's PATH rule (`leaves.py:664-697`). It applies on any host where the installer ran, which per the brief includes this one (2026-12-03), and the publisher's git probe does not apply the same rule.
  - Out of scope here: track it in a follow-up issue.

- **Attempted to refute, could not:**
  - **Red→green:** I re-ran `tests.test_builder_sandbox_claude` on copies with and without the patch. Without it: 73 failures, all assertion failures and no errors. With it: OK. The only tests that pass without the patch are the live cell's opt-in skip tests.
  - **The proof uses the production path:** the cells drive `driver.advance` and the production `_invoke_leaf_resilient`. The deny patterns are judged by the test's own gitignore-style matcher (`:187`), not a copy of production code.
  - **Argv:** a builder argv with `--allowedTools Write` or `Edit(//…)` passes `_unconfinable_argv`. But the Claude Code 2.1.337 binary on this host describes `blockWritesOutsideWorkingDirectories` with "No allow rule lifts it", so nothing widens writes.
    - The variadic `--allowedTools` and `--add-dir` can't swallow the prompt, because headless leaves get it on stdin (`leaves.py:793-813`).
    - `--ignore-persisted-trust`, `--settings` and any `--add-dir` are refused.
  - **Hooks:** these all refuse:
    - `python3 guard.py`;
    - `python3 -m x`;
    - `make hook`;
    - `cd "$CLAUDE_PROJECT_DIR" && python3 g.py`;
    - `..` and symlink escapes into a writable root (`_inside` compares real paths, `:3714`).
    - `handoff_guard.py` imports from `$CLAUDE_PROJECT_DIR/src` only when given arguments, so a leftover argument-less Stop registration does nothing.
  - **Git dirs:** a lane or overflow tree added to `<common>/worktrees/` after launch is missing from the seed's deny snapshot (`:4776`). #1029's post-builder audit walks every entry, new ones included (`:4457-4486`), so this belongs to child-1.
  - **Other paths:** MCP servers run outside the sandbox, but in `-p` mode they still need an allow rule. The "is removed" message for a staging dir holding only seeded files matches what the callers do (`:5739-5750`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1030 (claude builder seeded sandbox)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every `path:line` is on the patched target at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5055-5057`: in `_shebang_refusal`, the `env` branch never checks the `env` binary's own path. It only takes its basename (`os.path.basename(words[0]) == "env"`). By contrast, the non-`env` branch at `:5060` runs `_hook_file_refusal` on `words[0]`. So a seeded hook script whose first line is `#!bin/env python3` (relative, so the kernel resolves it from the hook's cwd, which is the builder's writable output directory) or `#!/tmp/x/env python3` (inside a place the `writable` list names) passes the screen. I checked this directly against the patched module: `_shebang_refusal` returned `''` for both spellings, while `_hook_file_refusal('/tmp/x/python3', …)` with the same `writable=[/tmp]` refuses. This contradicts the screen's own contract (docstring at `:5043`, "by bare name behind `env` from a safe PATH"; hook-screen preamble "may run only code the builder cannot write"). The fix: run `words[0]` through `_hook_file_refusal(words[0], "its `env`", seed, writable)` in the `env` branch too, and add a red cell for each spelling next to `TheCarriedHooks` in `template/tests/test_builder_sandbox_claude.py`. The exposure is narrow, because the script has to be in the instance's own `.claude/hooks/`. But this is a fail-closed screen, so the hole should be closed.

- `template/src/pdca_harness/leaves.py:5504` (with `_BUILDER_READ_ARGV`, `:4543`), not a blocker: the launch appends a second `--allowedTools Read,Grep,Glob` after the template argv's own `--allowedTools Read,Edit,Write,Bash,Grep,Glob` (`template/pdca.toml.jinja:505`). Claude Code's option parser appends repeated variadic values, so this works, but it depends on that parser behaviour. If a repeated `--allowedTools` replaced the earlier one instead, the builder would lose `Bash`/`Edit`/`Write` in `-p` mode. The live cell's must-succeed `git add`/`git commit` step is what proves this. The human's sign-off re-run of `RealClaudeSandbox` should confirm it, and nothing else is needed.

- Gate evidence, not a patch defect: T3 (advisory) failed on exactly one test, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`gate-logs/T3-suite.log:1466`, `['PATH'] != []`). The root-suite `test_render_then_slice` failure is the same driver-suite run inside a rendered instance. I re-ran `tests.test_leaf_workspace_admission.PublisherLeafEnvironment` on a scratch copy with the patch reversed, and it fails the same way (1 failure of 17), so the failure was already there before this patch. The publisher path is not in this diff. The patch's own suites (`test_builder_sandbox_claude`, `test_do_confine`, `test_builder_sandbox`, `test_do_input_hold`, `test_builder_retry`, `test_build_error_log`) pass on head: 188 tests, OK, 3 skipped (the opt-in live cell).

## Checked and clean

- **Partial state:** a refused seed (`_builder_launch` at `leaves.py:5649`) is inside the `try` whose `except BaseException` calls `_drop_output_dir(cfg, out)` (full `rmtree`), so a refused Do leaves no seeded `.claude/` behind. `_builder_sandbox_hold` (`:2548`) runs before the lane lock, any git work or attempt counting.
- **`_drop_output_dir` / `_builder_left`** (`:2730-2749`): a listing error stays inside the existing `try` and is never raised. "Only seeded entries" is removed, and anything else of the builder's is kept. The new "is removed" wording in `_bring_in` matches the `only_if_empty=True` call at `:5743`.
- **Fail-closed seed:** `_seed_builder_project` raises on missing sources and on copy errors instead of copying `_seed_sandbox_agents`' best-effort handling. Unreadable instance settings, an output base that cannot be listed, and a git dir that cannot be listed each refuse before launch.
- **Doctor:** `_builder_sandbox_expected` matches the `variant:` / `escalation:` labels that `_command_leaves` emits, and does not match `sizer-escalation:`. The `bwrap`/`socat` rows are now Linux-only.
- **Template in step:** the new `[leaves.builder] sandbox` key is in `template/pdca.toml.jinja` (using `{{ cli_name }} doctor`) and in docs 09.
- **Reuse:** the seed builds on `_seed_sandbox_settings(confined=True)`, `_unconfinable_argv` and `doctor._nested_userns_probe` rather than duplicating them.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Require policy coverage for every future output-base entry before relying on lane isolation. The generated Edit denies omit a same-length name containing a nonportable character, and the explicit filesystem deny list covers only siblings present at launch (`template/src/pdca_harness/leaves.py:4720`, `template/src/pdca_harness/leaves.py:5466`).
- [x] T3 Runtime — Decide where to resolve the existing host-sensitive suite reds. The frozen publisher PATH assertion and the review runner's untrusted installed bwrap-copy assertion each reproduced on the pre-fix baseline, so neither is a #1030 regression (`gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [x] T5 Judgment — Confirm whether rejecting otherwise valid absolute executable hooks, even with sandboxing opted out, is an intended compatibility break. An existing instance hook naming `/usr/bin/true` refused Do before spawn in both modes, beyond the brief's relative and unseeded-path cases (`template/src/pdca_harness/leaves.py:5083`, `docs/04-do.md:527`, `reviewer-hook-compat.log:1`).
- [ ] Validation — fitness-to-purpose — Require a passing real-Claude transcript at sign-off. The review runner's bwrap cannot nest a user namespace, so the opted-in live cell skipped and the evidence here rests on offline fixtures and policy inspection, not real write denials or successful reads and commits (`template/tests/test_builder_sandbox_claude.py:1245`, `reviewer-live.log:1`).
- [ ] `template/src/pdca_harness/leaves.py:5262`: the frontmatter hook screen refuses valid agents. `_FM_HOOK_KEY.search(value)` (`:4888`) runs over the raw value of every non-hook key, quoted values included, so a hook key word inside a quoted string reads as a key.
- [ ] Verdict provisional, because I could not run the live cell. Only `RealClaudeSandbox` (`template/tests/test_builder_sandbox_claude.py:1333`) shows that Claude Code honours the seed in an untrusted output directory: the `sandbox` block, the guard hook registered in settings (by the patch's own docs-04 text, the frontmatter copy does not run there), and the `--allowedTools Read,Grep,Glob` read grant (`leaves.py:4543`). The gated cells only pin argv and file shapes.
- [ ] `template/src/pdca_harness/leaves.py:5332` / `template/CLAUDE.md.jinja:34`: a context change that neither the brief nor docs 04 mentions.
- [ ] `template/src/pdca_harness/leaves.py:5055-5057`: in `_shebang_refusal`, the `env` branch never checks the `env` binary's own path. It only takes its basename (`os.path.basename(words[0]) == "env"`). By contrast, the non-`env` branch at `:5060` runs `_hook_file_refusal` on `words[0]`. So a seeded hook script whose first line is `#!bin/env python3` (relative, so the kernel resolves it from the hook's cwd, which is the builder's writable output directory) or `#!/tmp/x/env python3` (inside a place the `writable` list names) passes the screen. I checked this directly against the patched module: `_shebang_refusal` returned `''` for both spellings, while `_hook_file_refusal('/tmp/x/python3', …)` with the same `writable=[/tmp]` refuses. This contradicts the screen's own contract (docstring at `:5043`, "by bare name behind `env` from a safe PATH"; hook-screen preamble "may run only code the builder cannot write"). The fix: run `words[0]` through `_hook_file_refusal(words[0], "its `env`", seed, writable)` in the `env` branch too, and add a red cell for each spelling next to `TheCarriedHooks` in `template/tests/test_builder_sandbox_claude.py`. The exposure is narrow, because the script has to be in the instance's own `.claude/hooks/`. But this is a fail-closed screen, so the hole should be closed.
- [x] **I could not check the problem statement against the thread.** The bundle has no `notes.json` and no `sources/`; the cwd holds only `brief.md` and `dependency-state.json`. The brief's authority rests on "#919 iteration-v3 §9, confirmed through #977 v5 §9" and on reusing `results/issue_977/iteration-v5/patch.diff`. Neither is in the target (no `results/issue_97*/**/patch.diff`), and the thread is missing, so no reviewer can confirm the ruling, the "per-Do (human ruling)" cache or the live-cell ruling from the bundle. Attach the thread, or quote the §9 rulings in the brief.
- [x] **No criterion checks that the builder can still read its own brief.** The prompt tells the builder to `Read {d}/brief.md` (`leaves.py:3368`). It must also read a named Planning artifact and any carry-forward block in that file. Today claude reads these because its cwd is `cfg.root`, which contains the bundle (`leaves.py:3228`). The brief moves the cwd outside `cfg.root` and requires `--add-dir` to "not grant the bundle" (brief "Argv"). It also uses `--setting-sources project`, and merges only the instance's `deny`/`ask` rules, not its `allow` list (the template's `allow` holds `"Read"`, `template/.claude/settings.json:10`). In a non-interactive `-p` run, a Read outside the working dirs with no allow rule can be refused. Every gated cell fakes the builder. The live cell's "Must succeed" list has only a Bash probe and `git add`/`git commit`, not "Read `<bundle>/brief.md`". So the suite can go green with a builder that cannot see its task. Add a must-succeed Read of the bundle's `brief.md` (and of a file in the rubric/Planning-artifact location) to the live cell, and state how the seed grants read-only access to the bundle.
- [x] **The macOS claim is false for two of the three doctor rows.** The brief says the bwrap/socat rows and the userns row "are Linux-only, so there is no false MISSING on macOS". Only the userns probe is Linux-gated (`doctor.py:819`). The `bwrap`/`socat` rows at `doctor.py:807-812` are `required=True` for any `_sandbox_expected(cfg)`, whatever the platform. Making a claude builder count in `_sandbox_expected` would give every macOS instance with the default claude builder two REQUIRED MISSING rows. Today a default instance only gets them when it has an exemption or a claude plan-advisory (`doctor.py:251-259`). Fix the claim, or put the platform gate on those rows in scope with a red cell on a faked `sys.platform == "darwin"`.
- [x] **Fail-closed seeding has no rule for instances rendered with `ship_merge_guard = false`.** In that case `builder_guard.py` is not shipped (`copier.yml:34`) and `builder.md` registers no hook (`builder.md.jinja:10-20`). The criterion requires the workdir to hold a seeded `.claude/hooks/builder_guard.py` (brief "Seeded files"), and "Fail closed" says Do raises if the seed cannot be written. As written, that either makes every Do on such an instance raise, or seeds a hook the instance chose not to ship. The peer the brief tells Do to mirror, `_seed_sandbox_agents`, is explicitly best-effort and degrades to a no-op (`leaves.py:3710-3725`), which contradicts "fail closed". Name the intended behaviour for a missing guard source and missing `.claude/agents`, and add a cell for each.
- [x] **Where does the `cwd_discovery` branch go?** `leaves.py:3218` branches on `profile.cwd_discovery`, not on the claude family. That field is public configuration: `families.py:54` and `pdca.toml.jinja:732`, and a user family sets `cwd_discovery = true` in `test_families.py:76-81`. The brief scopes everything to "a claude-family command builder" and rewrites only the docs-09 row (`:188`). It does not say what a non-claude `cwd_discovery = true` builder gets after the change: does it keep `cfg.root` and stay unconfined, or follow claude? It also leaves the `pdca.toml.jinja:732` comment ("true ⇒ run from harness root") stale. Pin this case with a test, or declare it out of scope.
- [x] **Docs and wording changes outside the fix are smuggled into scope.** These In-scope items are not part of confining the claude builder:
- [x] **The criteria rest on a prerequisite that is only PLANNED.** 1029 is PLANNED, not built (`dependency-state.json`). Yet several criteria are defined only in terms of child-1's output: "same fixture as child-1", "prints child-1's one 'ran unconfined' line", "Reproduction: on child-1's result", and the C4 base "`$PDCA_VERIFY_BASE` in wave 2". None of these exist on `main`, so the criteria cannot be checked until 1029 lands. If 1029's revision changes its fixture or wording, they strand. Either make this a `Stacks on` with a wave gate, or restate the fixture and the expected line in this brief.
- [x] size backstop — this slice is behaving oversized: patch is 198 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Human ruling (v2 sign-off): confinement core is good; size backstop does not apply (production ~82 KB < 150 KB ruling) — do NOT split. Rebuild on the same brief and fix: 1. Frontmatter hook screen false refusal (leaves.py:5262 / _FM_HOOK_KEY :4888): a hook key word (type:/command:/args:/shell:) inside a closed quoted value of a non-hook key (e.g. description: "Review of the type: annotations", or single-quoted) must not be read as a key. Red cell per quote style. 2. Shebang screen hole (_shebang_refusal, leaves.py:5055-5057): in the `env` branch, also run words[0] through _hook_file_refusal (e.g. "its `env`"), so `#!bin/env python3` and `#!/tmp/x/env python3` (inside a writable root) are refused. Red cell per spelling next to TheCarriedHooks. 3. C5 output-base coverage (leaves.py:4720 / :5466): the Edit denies must cover every sibling under <instance>.pdca-do other than this Do's own dir, including names with nonportable characters and siblings created after launch (pattern-based, not only a launch-time snapshot). Extend the regression to such names. 4. Project instructions: the builder no longer loads the instance's CLAUDE.md from the new cwd (leaves.py:5332). It MUST read the instance's AGENTS.md or CLAUDE.md — name it (read-only) in the builder prompt alongside pdca.toml / docs/INTEGRATION.md, and prove the read in the live cell. Keep as-is (ruled fine): refusing absolute executable hooks such as /usr/bin/true even with sandbox = false. T3 pre-existing publisher PATH red is already tracked as a follow-up — out of scope here. Re-run the live cell (RealClaudeSandbox) on the final code and paste the full output into build-notes.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

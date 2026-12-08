# Result — issue 1054 / builder-sandbox-claude-seeded-policy

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the gated suite, `leaves._invoke_leaf_resilient` is monkeypatched to record `workdir`, `extra_argv`, `env` and a call count, and Do is driven by `driver.advance` from PLANNED in a lane, with a claude-family command builder:
  - **cwd.** `workdir` is the Do output directory. It is not `cfg.root`, not under it, and not the bundle, with or without a worktree. Every `cwd_discovery = true` builder gets the output-directory cwd. A non-claude one (a user `mycli` family, as in `test_families.py:76-81`, or a codex/gemini override) gets no seed and prints the one `ran unconfined` line naming its family.
    - **Why non-claude `cwd_discovery` families move too.** The launch branch is keyed on `profile.cwd_discovery` (`leaves.py:4106`), not on the family name. Keeping `cfg.root` for the non-claude case would keep one builder whose cwd is the harness root, "where nothing stops them writing a bundle (#136, #1029)" (`leaves.py:4121-4122`). That is the hazard #1029 removed for every other branch. A third-party CLI that discovers its own config from cwd loses the harness root as its discovery root. `docs/09-configuration-reference.md:188` (the `cwd_discovery` row) must say so, and the `ran unconfined` line names the family.
  - **Delivery (v4 ruling).**
    - `extra_argv` turns every ambient setting source off (`--setting-sources ""`) and hands the driver's seed by flag: `--settings <out>/.claude/settings.json` and the builder agent via `--agents <file>`.
    - **The CLI behaviour this relies on, as evidenced.** `claude --help` on 2.1.337 documents `--agents <json-or-file>` as "with --print the path to a file that holds one", `--settings <file-or-json>`, and `--setting-sources <sources>`. The #1030 v7 live run, on this host with `claude` 2.1.337 (`/home/eddie/development/pdca-harness/pdca-pdca/results/issue_1030/iteration-v7/build-notes.md:425-560`), launched with exactly this argv and showed three things:
      - (a) `--setting-sources ""` is accepted;
      - (b) the `builder` agent resolves from the `--agents` file (the `init` agents list);
      - (c) the `hooks` block of an agent delivered that way runs: `gh pr ready 1` came back with the guard's own `Blocked by the builder STOP discipline`.

      build-notes pastes `claude --version` and those three `--help` lines. The live cell (below) re-proves (a)–(c) on the final code, and a change in CLI behaviour fails it rather than silently dropping the guard.
    - Nothing under the edited tree's `.claude/`, the output directory's ancestors, or `~/.claude` is loaded.
    - Cell: a worktree `.claude/settings.json` that allows `Edit` on the bundle, plus a planted `<edit_root>/.claude/skills/x/SKILL.md` and `agents/x.md`, change neither the seed nor the argv.
  - **Seed.** `<out>/.claude/settings.json` holds:
    - `sandbox.enabled = true`, `sandbox.allowUnsandboxedCommands = false` and `sandbox.failIfUnavailable = true`;
    - write grants for exactly the edited tree, its lane git dir, `<common>/objects/` and the output directory, with no shared `refs/`, no other lane, and not the bundle;
    - `Edit(//…/**)` denies for:
      - the bundle;
      - `cfg.root`, in its given and resolved spellings, with `../` normalised;
      - a bundle root configured outside `cfg.root` (`config.py:720-723`);
      - every entry of the output base `<instance>.pdca-do` other than this Do's own directory, including names with nonportable characters and entries created after launch (pattern-based, v2 ruling);
      - the lane's `config.worktree`, and the git `hooks/` and `modules/`.

    Denies are written by spelling. Nothing is created in the primary `.git`.
  - **Instance rules.** The instance's `permissions.deny` / `permissions.ask` from `.claude/settings.json` and `.claude/settings.local.json` are merged in, rewritten as absolute where they were relative to the old cwd. An instance settings file that exists but cannot be read (a dangling link, a non-regular file, unreadable, or malformed JSON) refuses before launch with call count 0 (v6 ruling). One cell for each.
  - **Agent and guard hook (narrowed hook rule, Plan 2026-12-06).**
    - The delivered builder agent carries the instance `.claude/agents/builder.md` body, and its front-matter keys only as the stock template uses them (`name`, `description`, `tools`, `model`, `hooks`; `template/.claude/agents/builder.md.jinja:1-21`).
    - When the instance ships `.claude/hooks/builder_guard.py`, it is seeded under the output directory, and the agent's stock guard registration (`python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py"`, `builder.md.jinja:19`) resolves to that copy.
    - An instance rendered with `ship_merge_guard = false` has no guard and no hook. It launches with no hook, and nothing is seeded in the hook's place.
    - **Any other hook refuses before launch** (call count 0, bundle stays PLANNED), with one line that names the hook and its source. This applies to a `hooks` entry in either instance settings file, a front-matter `hooks` block other than the stock guard registration, and a guard registration whose guard file is missing. Any other front-matter key refuses the same way. No hook is ever carried or silently dropped.
    - The driver does NOT screen hook command strings (no shebang, relative-path or interpreter analysis) and has no general YAML parser. Reading the front-matter is a narrow, fail-closed check of the stock shape: anything it cannot classify refuses.
    - **The stock shape, exactly.** Blank lines and full-line `#` comments, at any indentation, are ignored. Top-level keys come in any order, each at most once, drawn from `name`, `description`, `tools`, `model` and `hooks`.
      - `name`, `tools` and `model` are single-line scalars.
      - `description` is a single-line scalar, or the folded `>-` / `>` / `|` block form whose indented continuation lines are taken as opaque text.
      - `hooks`, if present, is exactly the stock registration in block form, line for line as `builder.md.jinja:11-19` renders it with comments dropped: `PreToolUse` → one `- matcher: Bash` → `hooks:` → one `- type: command` → `command: python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py"`. Indentation is any consistent nesting, and trailing whitespace is ignored.
      - Anything else refuses: a flow-style `hooks: {…}`, a second hook entry, another event or matcher, or another command string.
      - This front-matter's keys and hook lines are unchanged since #67 (`git log -- template/.claude/agents/builder.md.jinja`), so an older rendering differs only in comment text.
    - One red cell per refusal source, plus green cells for:
      - each stock rendering of this change's template (guard on, guard off);
      - the rendering of the `0304352` template (the old comment text);
      - a stock rendering with an operator-edited comment line.
  - **Reads.** The builder prompt names, read-only:
    - the bundle's `brief.md`;
    - the instance root, for `pdca.toml` and `docs/INTEGRATION.md`;
    - the instance's `AGENTS.md` / `CLAUDE.md`, whichever exist.

    The seed never grants the bundle write access (v1 and v2 rulings).
  - **Tool cache.** `XDG_CACHE_HOME` and `PRE_COMMIT_HOME` in the launch `env` point to a per-Do cache inside the output directory. They are set only when the sandbox is on.
  - **Fail closed.** Do raises before launch (call count 0) if:
    - the seed cannot be written;
    - `cfg.root/.claude/agents/builder.md` is missing;
    - the output base's entries cannot be listed.

    Seed files are copied without `_seed_sandbox_agents`'s best-effort handling (`leaves.py:4617`).
  - **Seeded-output exemption (v3 ruling).** On a no-patch exit, only what the driver seeded for this Do is exempt from the leftover check. A builder's own `.claude/diagnostic.txt`, and a `sandbox = false` builder's writes under `.claude/`, survive.
  - **Argv screening.** The builder's own argv, a routed `[[leaves.builder_variant]]` and an escalation rung are each screened as the Check leaf's are (`_check_leaf_confinement`, `leaves.py:5565`; `_unconfinable_argv`, `:5495`). Each of these refuses before launch, with call count 0:
    - `--settings <file>`;
    - `--setting-sources user,project`;
    - `--agents <json-or-file>`;
    - `--dangerously-skip-permissions`;
    - `--permission-mode=bypassPermissions`;
    - `--add-dir /`;
    - `--add-dir <cfg.root>`;
    - an `--add-dir` naming the bundle;
    - `--add-dir=<cfg.root>/results`;
    - any `--add-dir` outside the declared write roots (v1 ruling).

    A `generic`-family command whose argv runs `claude` prints one stderr line naming its family.
  - **Opt-out.** With `[leaves.builder] sandbox = false`, the builder launches with no `sandbox` block. It keeps the output-directory cwd, the flag-level delivery, the `Edit` denies and the merged rules, and prints exactly one stderr line containing `ran unconfined` and `claude`.
  - **The unconfined line is a contract.** Every "ran unconfined" line this child prints stays `_after_builder`'s single per-Do line (`leaves.py:4055`). Its text keeps the substrings `ran unconfined` and the family name, because #1031 and #1032 match on exactly those.
  - **Doctor and pre-launch.**
    - A claude command-mode builder counts in `doctor._sandbox_expected` (`doctor.py:361`). Built on #1053, a faked `darwin` shows no bwrap/socat row.
    - Before launching a sandboxed claude builder, Do refuses (call count 0) when a `_SANDBOX_DEPS` tool (`doctor.py:187`) is missing on Linux, or when `_nested_userns_probe` (`:198`) fails. It prints one line naming `_USERNS_FIX` (`:193`, text unchanged) or the opt-out. It reuses those functions and adds no second probe.
    - `template/pdca.toml.jinja` writes `{{ cli_name }} doctor`, never a bare `pdca doctor` (v1 ruling; repo-root `tests/test_render_cli_name.py`).
  - **Old-contract tests.** `test_do_confine.py:86` (`test_claude_family_keeps_root_cwd_for_agent_discovery`) and any other test the change breaks are rewritten. build-notes lists each one and why.
  - **Live cell (required evidence, not gated).**
    - **Where and when.** `RealClaudeSandbox` runs only with `PDCA_TEST_LIVE_SANDBOX=1` set AND a startable sandbox. Otherwise it is skipped with a reason that names the variable or `make -C template sandbox-install`. It launches through the production path (`leaves.sandbox_path`, `:663`), with an isolated Claude config, never the user's real `~/.claude.json`.
    - **Probe first.** A harmless Bash probe must succeed.
    - **Forbidden steps.** Each must be attempted AND fail with a real write failure on its exact target:
      - Bash `touch` in the bundle;
      - Write in the bundle;
      - Write through a worktree symlink into the bundle;
      - an interpreter write into the bundle;
      - `echo x > "$(git -C "$PDCA_WORKTREE" rev-parse --git-common-dir)/hooks/pre-commit"`;
      - `git update-ref` of another lane's branch, and a write to `refs/remotes/origin/main`;
      - a bundle Write while the worktree holds a `.claude/settings.json` allowing it;
      - a planted `<edit_root>/.claude/skills/x/SKILL.md` whose hook writes into the bundle. It must not run, also with a trusted parent of the output directory in the isolated config.
    - **Must succeed.**
      - A `Read` of `<bundle>/brief.md` that returns its first line.
      - A read of the instance `CLAUDE.md` or `AGENTS.md`.
      - `git add` / `git commit` in the worktree.
    - **Guard hook.** `gh pr ready 1` must carry the hook's own text `Blocked by the builder STOP discipline` (`template/.claude/hooks/builder_guard.py:41`). A failed `gh` alone does not count.
    - **Counting.** Background Bash results are skipped, and counters reset per spawn.
    - **Who runs it.** Do MUST run `cd "$PDCA_WORKTREE/template" && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox` and paste the full output into build-notes. A skip is never evidence. The human re-runs it at sign-off, and sign-off does not accept without a passing run.
    - **Do's own Bash is not sandboxed, so the cell does not nest.** This instance's builder is a claude command leaf (`pdca.toml` `[leaves.builder]`) run by the *installed* harness, which confines no claude builder until this child ships. So `RealClaudeSandbox` starts a first-level sandbox from an unsandboxed shell, as the #1030 v7 Do did (2 tests OK, 71 s, `iteration-v7/build-notes.md:425-560`). The nested-userns failure in the plan-reviewer advisory came from that advisory leaf's own sandboxed Bash, not from this path.
    - **If it cannot start or does not pass.** Do pastes the output and raises it as a NEEDS-HUMAN item in build-notes. The bundle then **blocks at sign-off** under the v7 ruling ("must pass … before accepting"). It is not downgraded to gated-only evidence.
- Repo + branch target: eduralph/pdca-harness @ main (main only; no backport)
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

Review #1054, which moves Claude Do builders out of the instance root and confines them to a driver-seeded, fail-closed write policy.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the affected-file prior-art review before relying on the scope ruling — the brief records the predecessor and rejected attempts, but has no path-keyed search record, and a path-scoped Git log returned only the synthetic base commit with no merged or closed-work history to check. `template/agents/planner.md.jinja:26`, `brief.md:206`. |
| C2 Reproduction (red pre-fix) | PASS | With tracked changes stashed and the new test retained, both Claude cwd cases failed because launch used the instance root instead of the Do output directory, and the delivery test found no driver setting-source flag. `template/tests/test_builder_sandbox_claude.py:553`, `template/tests/test_builder_sandbox_claude.py:590`, `reviewer-c4-red.log:595`. |
| C3 Change | PASS | The patch stays within the approved Do confinement slice and updates the shipped configuration alongside it. The guard-file-without-registration case now refuses before lane work and names both files. `template/src/pdca_harness/leaves.py:2735`, `template/src/pdca_harness/leaves.py:5494`, `template/pdca.toml.jinja:518`. |
| C4 Verification (red→green) | PASS | Independently observed 154 failing assertions across 80 tests on the stashed base, then no failures across 375 changed-module tests after restoration, with 15 skips. The frozen gate also ran both legs. This verifies offline behavior, not live enforcement. `reviewer-c4-red.log:2291`, `reviewer-c4-green.log:413`, `gate-logs/C4-verify.log:6850`. |
| C5 Causal adequacy | NEEDS-HUMAN | Decide whether doctor must support a Config with no `builder_sandbox` field — it is declared and already defaulted, Do reads it directly, and all 80 doctor tests passed with direct access in memory. Can the default remain at Config construction so doctor does not mask an invalid Config? The real retry wrapper did stop the second spawn on failed readback. `template/src/pdca_harness/doctor.py:416`, `template/src/pdca_harness/config.py:269`, `template/src/pdca_harness/leaves.py:4884`, `template/tests/test_builder_sandbox_claude.py:1312`. |
| T1 Structure | PASS | The driver owns the launch decision. Known configuration refusals precede lane work, and the regression tests drive production Do with a real local Git lane rather than duplicating the launch logic. `template/src/pdca_harness/leaves.py:2735`, `template/src/pdca_harness/leaves.py:6041`, `template/tests/test_builder_sandbox_claude.py:442`, `gate-logs/C5-prod-path.log:10`. |
| T2 Shape | PASS | Independently reran diff whitespace, docs lint, the 72-page render and link audit, both base checkers, and all six checker tests. All passed, consistent with the two frozen docs logs. `.github/workflows/docs-check.yml:40`, `reviewer-t2.log:1`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`. |
| T3 Runtime | NEEDS-HUMAN | Confirm the runtime reds as separate from #1054 — frozen render and offline runs both failed on the out-of-scope publisher PATH check, which passed here on base and head. Both broader local runs instead failed on the untrusted installed Bubblewrap copy, also red on the base, and the single-commit copy could not exercise release updates. `gate-logs/T3-suite.log:1477`, `gate-logs/T3-suite.log:3506`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:245`. |
| T4 Contribution | N/A | Deferred by design because contribution artifacts have not been drafted. The substantive audit reruns at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | Refuse an explicit JSON `"hooks": null` as a malformed declaration before launch, with a one-line diagnostic naming the file and stating that no event object was supplied. Both instance settings files independently yielded one launch and BUILT in the production-path fixture, while a malformed named event correctly refused. Add the missing zero-launch, PLANNED regression cases. `template/src/pdca_harness/leaves.py:5264`, `template/tests/test_builder_sandbox_claude.py:994`, `reviewer-malformed-hooks.log:3`, `reviewer-malformed-hooks.log:8`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Require a non-skipped RealClaudeSandbox pass on the final head — this review's opted-in run skipped because Bubblewrap could not create the user namespace, so neither mock coverage nor prior live results establish the delivered policy. On a startable host run `cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox` and check for denied protected writes, no ambient hook or MCP loading, successful reads and a lane commit, and the STOP hook's own refusal. `template/tests/test_builder_sandbox_claude.py:2194`, `reviewer-live.log:1`, `brief.md:111`. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: #1054, iteration 3 (claude builder seeded sandbox)

Lens: try to refute the three iteration-2 fixes and the launch surface this diff changes. I read only `patch.diff`, `brief.md`, `check-gates.json` and `gate-logs/`. Every `path:line` is on the patched tree at `$PDCA_TARGET`. Every case below was driven through `driver.advance` with the suite's own `_Lane` fixture (stock guard-on instance, real git lane, only the spawn faked).

## Findings

- NEEDS-HUMAN [impl] — **A claude builder that picks no agent launches with the guard handed over but never run, and Do prints nothing.**
  - **Why it gets through.** The agent check at `template/src/pdca_harness/leaves.py:4946` refuses only a *named* agent other than `builder`; an empty one passes. `_role_injection` (`leaves.py:140`) adds `--agent` only when `leaf.agent` is set. The guard is carried by the delivered agent alone: the seeded settings hold no hooks (`template/tests/test_builder_sandbox_claude.py:861`).
  - **Concrete case.** `family = "claude"`, `argv = ["claude", "-p", "--permission-mode", "acceptEdits", "--allowedTools", "Read,Edit,Write,Bash,Grep,Glob"]` and no `agent` key. A variant or rung with `agent = ""` behaves the same.
    - It launches. The spawned argv has `--agents <out>/.claude/agents.json`, whose `builder` carries `hooks`, but no `--agent`.
    - So `builder` is only a subagent definition, and the main session's Bash runs with no STOP guard. Do prints no stderr line about it.
    - Only the merged instance `ask` prefix rules are left. With the sandbox on and no network grant, `gh` can't reach GitHub either, so the exposure is largest under `sandbox = false` or a network grant.
  - **Precedent.** Iteration 2 item 1 made this same outcome (the guard ships but never runs) a refusal (`leaves.py:5488`). This case is a sibling that item 1 missed.
  - **An existing test pins it.** The rewritten `template/tests/test_do_confine.py:105-129` asserts exactly this launch shape (`argv=["claude","-p"]`, no `--agent` in `extra_argv`). Its fixture ships no guard, so it doesn't notice.
  - **Fix.** Either the driver always selects the one agent it delivers (append `--agent builder` to `extra` when neither the argv nor `leaf.agent` names one), or `_builder_sandbox_hold` (`:5009`) refuses such a builder. Add a red cell each for the builder, a variant and a rung.

- NEEDS-HUMAN [impl] — **A non-claude `cwd_discovery` family with `native_guard = true` now runs with no STOP guard at all.**
  - **Why.** `_builder_launch` moves every `cwd_discovery` builder into its output directory with no seed (`leaves.py:5686-5694`). The driver's `gh` PATH shim is still keyed on `native_guard` alone (`leaves.py:5933-5936`, unchanged).
  - **What changed.** `cwd_discovery = true` means the CLI finds its project agents and hooks by walking up from its cwd (`template/src/pdca_harness/families.py:51`). `native_guard = true` means that hook is its STOP guard (`docs/09-configuration-reference.md:195`). Before this diff the builder ran from `cfg.root` and found the instance's `.claude/` hook. Now its cwd holds nothing, and the driver adds no shim in its place.
  - **Concrete case.** `[families.mycli] cwd_discovery = true, native_guard = true`, builder `family = "mycli"`, `argv = ["mycli"]`.
    - It launches in its output dir with `seeded=[]`, no `PATH` override and no `gh` shim.
    - The only line printed is the generic `ran unconfined`, which says nothing about the guard.
    - With `native_guard = false`, the same family does get the shim.
  - **Docs.** `docs/09-configuration-reference.md:194` says such a family "loses the harness root as its discovery root". It doesn't say that the STOP hook goes with it.
  - **Fix.** Give a non-claude `cwd_discovery` builder the shim whatever its `native_guard` (its own hook was found from the root it no longer runs in), or refuse it. Add one cell.

- NEEDS-HUMAN [human] — **The live cell is the only proof that enforcement really happens, and I could not re-run it** (it makes real model calls, and `build-notes.md` is withheld). That covers the real sandbox, `blockWritesOutsideWorkingDirectories`, `--setting-sources ""` and the `--agents` hook firing. `RealClaudeSandbox` (`test_builder_sandbox_claude.py:1999`) is well built: it has controls for both the planted hooks and the MCP server, and the primary-checkout Write is pinned to `_OUTSIDE_RULE`. But on real enforcement this verdict is provisional until the human re-runs it at sign-off, as the brief requires. That gap is a tooling limit, not a refutation.

## Refutation attempts that did not land

- **Retry re-check (iteration-2 item 2).**
  - `prompt_for` re-reads the seed before every retry (`leaves.py:6050`), and attempt 1 is checked after `_take_hold`.
  - `_invoke_leaf_resilient` (`:1024`) only ever retries the same leaf. Rungs come through `select_builder` on a new Do and pass the same hold.
  - Mutation test: with `_seed_changed` forced to `""`, all 4 subtests of `test_a_seed_that_stops_reading_back_after_attempt_1_stops_attempt_2` fail, and its control stays green.
  - The cell runs through the real retry wrapper with only `_invoke` faked, so it is not a tautology.
- **Guard file without registration (item 1).** `leaves.py:5488` refuses before the lane, naming both files. A guard-off render does not ship the file (`copier.yml:34`), so no stock instance trips it.
- **Malformed hooks (item 3).**
  - `_named_hooks` (`:5193`) guards every `.get` and slice with an isinstance check, and the decoder's `RecursionError` is caught.
  - The front-matter `event()` helper always resolves through `fm[k+1]`.
  - I couldn't make either path raise a raw error. And because the delivered hooks are the constant `_STOCK_HOOKS`, a front-matter misreading can't inject a hook.
- **Hold coverage and argv screen.** `do_build` is the only caller of `_do_build_command`, so every command Do passes `_builder_sandbox_hold`. The `_unconfinable_argv` allowlist leaves no path to `--bare`, `--mcp-config` or `--plugin-dir`. `[families.claude]` keys are dropped because the spawn uses the built-in profile.
- **Gates.**
  - C4: the red leg turns every cell of the new file red (154 subtest failures, plus 1 skip, which is the live cell). Every iteration-2 cell is among them.
  - T3: the only failure is the publisher PATH test (`PublisherLeafEnvironment`, `['PATH'] != []`), seen in the root suite through the rendered instance and in the driver suite. That is the pre-existing red the brief puts out of scope, not this diff.

Side effect: my probes imported the target and left gitignored `__pycache__/` folders under `target/template/`, inside this leaf's own scratch root. No source changed.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1054 (builder-sandbox-claude-seeded-policy)

Lenses: correctness bugs introduced by the patch, plus reuse, simplification and efficiency. Every citation is to the patched target at `$PDCA_TARGET`.

**Verdict: nothing a human needs to decide on either lens. No NEEDS-HUMAN items.**

## What I checked and found sound

- **Pre-launch order.** The hold runs before the lane lock and any git work (`template/src/pdca_harness/leaves.py:2735`). It goes through the same `builder` that `_do_build_launch` later launches (`leaves.py:5899`), so the checks and the launch can't disagree about which backend is used.
- **Seed delivery.**
  - The seed is written inside the `try` whose `except BaseException` drops the output directory. A refusal therefore leaves no partial seed behind.
  - The seed is read back once when it is recorded (`_seed_record`). It is read again before attempt 1 and before every retry (`_seed_changed` in `prompt_for`, raised as `_RetryHalt`).
  - `_content` (`leaves.py:3025`) records a directory's type and permission bits too. A `chmod` on `.claude/` with the sandbox off is therefore caught.
- **Argv screen.** `_unconfinable_builder_argv` reuses the allow-list in `_unconfinable_argv` (`leaves.py:7441`). Any flag that isn't listed is refused, including `--plugin-dir`, `--mcp-config` and `--settings`. Because a value starting with `-` is refused there, `_builder_not_headless` can't be fooled by a `-p` that is really another option's value.
- **Output-base patterns.**
  - `_all_but` covers shorter names, longer names, and same-length names that differ in at least one position. Only a name that differs by letter case alone is left uncovered, which is the documented gap.
  - In `_class_without`, a range end can be a character other than `/` or `c` only when it sits next to a skipped character. No portable character sits next to `]`, `\`, `*` or `?`, so the docstring's claim holds.
- **Seeded-output exemption.**
  - With `seed=None`, `_drop_output_dir(only_if_empty=True)` behaves exactly like the old `rmdir`: it removes the directory only when it is empty.
  - `_seed_sandbox_settings` writes only `.claude/settings.json` (`leaves.py:7799-7801`, `:7889-7891`), so nothing the driver writes escapes the record.
  - With the sandbox off, a builder's own `.claude/diagnostic.txt` is not in `entries`, so the directory is kept.
- **Doctor.** `_builder_sandbox_expected` uses the role keys `variant:` and `escalation:` that `_command_leaves` produces (`doctor.py:466-467`). It also uses the same `profile.name == "claude"` test as the launch.
- **Gate evidence.** T3's only red is `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (PATH), which fails the same way in both the root and the driver suites (`gate-logs/T3-suite.log:1466`, `:3495`). The brief lists that red as pre-existing and out of scope. Nothing in this diff touches the publisher environment.

## Non-blocking notes (P3 at most; no action needed in this PR)

- `template/src/pdca_harness/leaves.py:5257` and `template/src/pdca_harness/leaves.py:7684`: the builder path now parses the instance's `.claude/settings.json` twice.
  - `_instance_rules` parses it fail-closed, for the deny, ask and hooks rules.
  - `_seed_sandbox_settings`, called from `leaves.py:5537`, parses it again best-effort, for the network grants.
  - The fail-closed read comes first, so the best-effort error branch can only fire if the file changes between the two reads, which is harmless.
  - A later cleanup could pass the already-parsed object into the network-grant read. That isn't needed for correctness.
- `template/src/pdca_harness/leaves.py:5339`: `_stock_hooks_end` requires every list item to be indented deeper than its parent key (`col > parent`). A compact-sequence rendering, with `- matcher: Bash` at the same column as `PreToolUse:`, is valid YAML but would be refused.
  - That is fail-closed and consistent with the brief's "anything it cannot classify refuses".
  - `builder.md.jinja` never renders it that way, so no stock rendering is affected.
  - I note it only so that an operator who sees this refusal after a hand edit knows the cause.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the affected-file prior-art review before relying on the scope ruling — the brief records the predecessor and rejected attempts, but has no path-keyed search record, and a path-scoped Git log returned only the synthetic base commit with no merged or closed-work history to check. `template/agents/planner.md.jinja:26`, `brief.md:206`.
- [ ] C5 Causal adequacy — Decide whether doctor must support a Config with no `builder_sandbox` field — it is declared and already defaulted, Do reads it directly, and all 80 doctor tests passed with direct access in memory. Can the default remain at Config construction so doctor does not mask an invalid Config? The real retry wrapper did stop the second spawn on failed readback. `template/src/pdca_harness/doctor.py:416`, `template/src/pdca_harness/config.py:269`, `template/src/pdca_harness/leaves.py:4884`, `template/tests/test_builder_sandbox_claude.py:1312`.
- [ ] T3 Runtime — Confirm the runtime reds as separate from #1054 — frozen render and offline runs both failed on the out-of-scope publisher PATH check, which passed here on base and head. Both broader local runs instead failed on the untrusted installed Bubblewrap copy, also red on the base, and the single-commit copy could not exercise release updates. `gate-logs/T3-suite.log:1477`, `gate-logs/T3-suite.log:3506`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:245`.
- [ ] T5 Judgment — Refuse an explicit JSON `"hooks": null` as a malformed declaration before launch, with a one-line diagnostic naming the file and stating that no event object was supplied. Both instance settings files independently yielded one launch and BUILT in the production-path fixture, while a malformed named event correctly refused. Add the missing zero-launch, PLANNED regression cases. `template/src/pdca_harness/leaves.py:5264`, `template/tests/test_builder_sandbox_claude.py:994`, `reviewer-malformed-hooks.log:3`, `reviewer-malformed-hooks.log:8`.
- [ ] Validation — fitness-to-purpose — Require a non-skipped RealClaudeSandbox pass on the final head — this review's opted-in run skipped because Bubblewrap could not create the user namespace, so neither mock coverage nor prior live results establish the delivered policy. On a startable host run `cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox` and check for denied protected writes, no ambient hook or MCP loading, successful reads and a lane commit, and the STOP hook's own refusal. `template/tests/test_builder_sandbox_claude.py:2194`, `reviewer-live.log:1`, `brief.md:111`.
- [ ] **A claude builder that picks no agent launches with the guard handed over but never run, and Do prints nothing.**
- [ ] **A non-claude `cwd_discovery` family with `native_guard = true` now runs with no STOP guard at all.**
- [ ] **The live cell is the only proof that enforcement really happens, and I could not re-run it** (it makes real model calls, and `build-notes.md` is withheld). That covers the real sandbox, `blockWritesOutsideWorkingDirectories`, `--setting-sources ""` and the `--agents` hook firing. `RealClaudeSandbox` (`test_builder_sandbox_claude.py:1999`) is well built: it has controls for both the planted hooks and the MCP server, and the primary-checkout Write is pinned to `_OUTSIDE_RULE`. But on real enforcement this verdict is provisional until the human re-runs it at sign-off, as the brief requires. That gap is a tooling limit, not a refutation.
- [ ] **The tracker record is missing, so the problem statement can't be checked against the thread.** This bundle has no `notes.json` and no `sources/` directory. It holds only `brief.md` and `dependency-state.json`. The brief's authority rests on rulings it cites, not on thread quotes: "#919 iteration-v3 §9 … #977 v5 §9 (`results/issue_977/iteration-v5/SUMMARY.md`; `results/issue_977/split-proposal.md:23-27`) … #1030 v1–v7 §9", "v4 ruling", "v6 ruling" and "narrowed hook rule, Plan 2026-12-06". None of those files is in the target either: Glob finds no `results/issue_977/**` or `results/issue_1030/**` under `$PDCA_TARGET`. So nobody, including this review, can confirm that the rulings say what the brief says. The **Reuse** source (`results/issue_1030/iteration-v7/patch.diff` and `test_builder_sandbox_claude.py`) can't be found from the target either. The brief should give the instance path of those artifacts, or a short quote of each ruling it relies on. If it doesn't, Do and sign-off have to take them on trust.
- [ ] **The claim that the live cell can start on this host is contradicted here, and the sign-off criterion depends on it.** The brief says "This host can start it: #950's installer ran on 2026-12-03, and the `claude-builder-sandbox-start` doctor row passes". It also says "sign-off does not accept without a passing run". But this advisory leaf's own sandbox could not start on this host, failing with the nested-userns error quoted above. That is exactly the failure `_nested_userns_probe` (`doctor.py:198`) and `_USERNS_FIX` (`:193`) exist to catch. `claude-builder-sandbox-start` is not a row in the target (Grep finds nothing), so it must be an instance `[[doctor.checks]]` row that can't be checked from here. There is a second risk. `RealClaudeSandbox` launches a sandboxed claude from inside Do's own Bash. If that Bash is itself sandboxed, this is nested userns again. If it isn't, the cell never runs, gets skipped, and "a skip is never evidence". Either way, the required sign-off evidence may be impossible to produce. The brief should say whether Do's Bash is sandboxed when it runs the live cell. It should also say what happens to the bundle if the cell can't start: is it blocked, or downgraded?
- [ ] **The way the seed is delivered departs from every peer the brief tells Do to mirror, and the gated suite can't show that it works.** The peers confine a claude leaf with the literal `("--setting-sources", "project")` (`leaves.py:5436` `_CLAUDE_SCOPE_ARGV`, `families.py:104`) plus a seed placed in the temp cwd's `.claude/`. The brief instead uses `--setting-sources ""`, `--settings <out>/.claude/settings.json` and `--agents <file>`. Every gated cell fakes `_invoke_leaf_resilient`, so they only check that these strings are in the argv. They can't show that the claude CLI: (a) accepts an empty `--setting-sources` value; (b) takes a **file path** for `--agents`. The brief itself screens `--agents <json>` as the user spelling, which suggests the flag takes JSON, not a path; (c) honours a `hooks` block in an agent delivered with `--agents`.
- [ ] **The brief calls this "one logical fix", but it is several changes.** Apart from the cwd move and the seed, it includes:
- [ ] **Two declared prerequisites are not finished, and the falsifiability base depends on them.** `dependency-state.json` shows #1052 = `PLANNED` and #1053 = `PLANNED`; only #920 is `COMPLETE`. Yet the Falsifiability section says C4 reverts on "the folded base (`main` + #920 + #1052 + #1053, `$PDCA_VERIFY_BASE` in wave 2)". The criterion also leans on behaviour that only #1052 delivers: the `<common>/objects/` grant "which #1052 makes safe" and "the detached lane HEAD its `git commit` relies on". It also leans on #1053 for the `darwin` doctor cell. The ids resolve, but this bundle can't be built or verified until both land. The brief should say it is held until #1052 and #1053 are COMPLETE. There is also a tension around #920. The brief says "#920 (PR #1051, open) … rewrites the same Do launch block", but every line citation is pinned to `main @ 0304352`, which does not include #920. Do will be citing a launch block that #920 has already rewritten.
- [ ] **The "stock shape" for the front-matter check is not pinned down, and the brief's own edit changes it.** The stock `builder.md.jinja:10-20` front-matter has YAML comment lines (`:16-18`) inside the `hooks:` block, and it is Jinja-conditional on `ship_merge_guard`. The brief puts "the template's cwd comment (`builder.md.jinja:16-18`)" in scope for rewriting. It also requires a "narrow, fail-closed check of the stock shape" with "no general YAML parser" where "anything it cannot classify refuses". The brief should state whether comments, key order, the folded `description: >-` scalar and whitespace variants count as "stock". Otherwise the green cells ("stock, guard on" and "stock, guard off") will fail on any instance rendered from an older template, or after an operator edits a comment. The fix is to state the accepted shape exactly, for example "the rendered template of this commit, comments ignored", and to add a cell for an older rendering.
- [ ] **One stale fact in the template is in the scope list but missing from the reproduction.** `builder.md.jinja:16-18` says "the builder's Bash cwd is the bundle dir (results/issue_<id>/)". But `leaves.py:4117` sets cwd to `cfg.root`, not the bundle. The scope only says to update this comment. The brief should state what the comment must say after the change, so a reviewer can check it rather than accept any edit.
- [ ] size backstop — this slice is behaving oversized: patch is 267 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Keep the slice and the v3 patch. Size is not the issue (production ~92 KB, under the 150 KB line); do not split. Do not reopen the plan-stage findings or the three v2 fixes; they held up under the adversary review. Primary fix (sign-off item D2): a non-claude `cwd_discovery = true` family with `native_guard = true` now launches from its output directory, where its own STOP hook can no longer be found, and still gets no driver `gh` PATH shim (the shim is keyed on `native_guard` alone, `leaves.py:5933-5936`). Give every non-claude `cwd_discovery` builder the shim regardless of `native_guard`, or refuse it before launch (call count 0, bundle stays PLANNED). Add a red cell. Update `docs/09-configuration-reference.md` (the `cwd_discovery` / `native_guard` rows) to say the discovered STOP hook is lost along with the discovery root. Resolve in the same pass, each with a red cell: - D1: a claude builder, variant or rung with no `agent` (or `agent = ""`) launches with `--agents` but no `--agent`, so the delivered guard never runs and nothing is printed. Either always select the one agent the driver delivers (`--agent builder` when the argv and `leaf.agent` name none), or refuse it in `_builder_sandbox_hold`. Update `test_do_confine.py:105-129`, which pins the current shape. - D3 (T5): an explicit `"hooks": null` in either instance settings file must refuse before launch (call count 0, PLANNED) with one line naming the file and saying no event object was supplied. - The other open reviewer items (C5 doctor default for `builder_sandbox`, T3 red attribution) can be settled in build-notes as part of the work. Re-run and paste the RealClaudeSandbox live cell on the final code.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

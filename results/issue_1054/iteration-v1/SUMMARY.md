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

Review of #1054, which moves the Claude Do builder to its own output directory and confines it with a driver-owned, fail-closed seed.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the writable roots, the zero-spawn refusal contract and the separate live acceptance check, so offline launch-policy evidence cannot be mistaken for real enforcement (`brief.md:17`, `brief.md:93`, `brief.md:160`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed and the new test retained, 16 focused tests produced 20 assertion failures, including the builder still starting in the instance root and receiving no settings-source flag (`template/tests/test_builder_sandbox_claude.py:497`, `template/tests/test_builder_sandbox_claude.py:544`). |
| C3 Change | PASS | The patch stays within the approved Do launch, seed, opt-out and coverage scope and relies on the existing lane-git guarantees for the shared object store (`template/src/pdca_harness/leaves.py:5041`, `template/src/pdca_harness/leaves.py:5457`, `brief.md:116`). |
| C4 Verification (red→green) | PASS | I restored the patch and reran all ten C4 test modules. They reported 356 tests with no failures and 15 skips, including the live cell. This verifies the offline regression, not live enforcement (`gate-logs/C4-verify.log:75`, `gate-logs/C4-verify.log:6062`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make an unreadable generated settings file refuse Do before spawn — injecting `EACCES` during seed readback still reached the fake builder once and left the bundle `BUILT`, so a seed the driver could not verify passed preflight (`template/src/pdca_harness/leaves.py:2949`, `template/src/pdca_harness/leaves.py:2993`, `template/src/pdca_harness/leaves.py:5449`). |
| T1 Structure | PASS | The launch remains deterministic and under the existing lane lock, and failures before spawn retain the output cleanup and lane rollback paths (`template/src/pdca_harness/leaves.py:2760`, `template/src/pdca_harness/leaves.py:5716`, `template/src/pdca_harness/leaves.py:5831`). |
| T2 Shape | PASS | The opt-out is documented in both the template and config reference. I reran the docs lint, the 72-page render and link audit, and the six checker tests successfully (`template/pdca.toml.jinja:518`, `docs/09-configuration-reference.md:166`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Confirm full-suite parity on a startable host — the frozen wrapper was red only on the out-of-scope publisher `PATH` assertion, which passed here before and after the patch. Local rendered and offline suites each reported 3,519 tests and failed only the installed-`bwrap` trust check, which also failed on the stashed base. Frozen update-compat passed, but this copy has no release tags (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1295`, `tests/test_update_compat.py:55`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The substantive audit is deferred to publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Clear prior art by affected file path against merged history and closed/rejected PRs — the path-scoped Git query returned only the synthetic base commit and the supplied evidence contains no closed-PR changed-file lists (`docs/05-check.md:1058`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Require a non-skipped `RealClaudeSandbox` pass before sign-off — the declared `claude-builder-sandbox-start` dependency was not exercised end to end because `bwrap` could not create a nested namespace here, and the gated launch uses a fake builder (`template/src/pdca_harness/doctor.py:198`, `template/tests/test_builder_sandbox_claude.py:364`, `template/tests/test_builder_sandbox_claude.py:1535`, `brief.md:111`). |

The production-path scanner’s frozen result matches an independent import check and the `driver.advance` calls in the tests (`gate-logs/C5-prod-path.log:10`, `template/tests/test_builder_sandbox_claude.py:65`, `template/tests/test_builder_sandbox_claude.py:439`). The focused pre-fix run reached its policy assertions, unlike some companion cases in the frozen C4 red leg that stopped during mock setup (`gate-logs/C4-verify.log:98`). The required host probe protects launch before any sandbox is assumed to exist. It is not a guard around an eager load-time side effect.

For live sign-off, run the following from the patched checkout’s `template/` directory on a host where the sandbox starts. Require a completed pass, including the permitted read and commit, denied writes, and STOP-hook result. A skip is not evidence.

```sh
PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox
```

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1054 (claude builder: seeded sandbox, output-dir cwd)

Scope: `patch.diff` against the target at `$PDCA_TARGET`, `brief.md`, `check-gates.json` and `gate-logs/`. I re-ran `tests.test_builder_sandbox_claude` on the patched tree: 61 tests, OK, 1 skipped (the live cell). I checked the CLI behaviour below against the installed `claude` 2.1.337: its `--help` and the error strings in its binary. Nothing was launched against a model.

## Refutations

- NEEDS-HUMAN [impl] — **An interactive claude builder can no longer run, and Do does not refuse it before launch.**
  - **The flag.** `_builder_launch` always hands the agent as a file: `--agents <out>/.claude/agents.json` (`template/src/pdca_harness/leaves.py:5485`).
  - **The CLI.** `claude` 2.1.337 accepts a file path there only with `-p`. Its binary holds the error `Error: --agents takes a JSON object, or a file path only with --print (-p). Pass the agents as inline JSON, or run with -p to read them from a file.`
  - **No check stops it.** Neither `_unconfinable_builder_argv` (`leaves.py:4850`) nor `_builder_sandbox_hold` (`leaves.py:4929`) looks at `leaf.interactive` or requires `-p` / `--print`.
  - **Repro.** Use `[leaves.builder] interactive = true`, or a variant/rung that inherits it (`leaves.py:2155`), with argv `["claude", "--agent", "builder", "--permission-mode", "acceptEdits"]`. The screen returns `''` (checked).
  - **What happens.** The launch runs `_invoke`'s interactive branch, which returns without checking the exit code (`leaves.py:798-835`). The attempt is already counted (`leaves.py:5823`). Do then prints "the builder exited 0 but left no patch.diff", and the bundle stays PLANNED.
  - **Impact.** Every such Do is a silent no-op that uses up an attempt. docs 04 still treats an interactive builder as a real configuration (`docs/04-do.md:371`, `:683`), and before this patch it worked: `--agent builder` was resolved from the instance root.
  - **Fix.** Either refuse an interactive claude builder in `_builder_sandbox_hold`, or pass `--agents` as inline JSON when `leaf.interactive`. Add a gated cell for it.

- NEEDS-HUMAN [impl] — **`--setting-sources ""` does not turn off MCP servers, and the argv screen lets an MCP tool through.**
  - **The flags.** The driver's delivery is only `_BUILDER_SCOPE_ARGV = ("--setting-sources", "")` (`leaves.py:4743`). It has no `--strict-mcp-config`.
  - **What the CLI says.** On 2.1.337, `--restricted` "ignores user, project and local settings files … add --strict-mcp-config to skip MCP servers too". The MCP loader reads the user scope from the global config (`~/.claude.json`, or `$CLAUDE_CONFIG_DIR/.claude.json`, via `y("user")`). It does not check which setting sources are on.
  - **Failing case.** The operator has a user-scope MCP server (for example `claude mcp add --scope user fs -- … server-filesystem /`).
    - That server starts for every builder session, outside the Bash sandbox.
    - Its tools are not covered by the `Edit` denies or by `blockWritesOutsideWorkingDirectories`.
    - The argv screen checks option names only, not the values of `--allowedTools` (`leaves.py:7196-7197`, `:4870`). So `--allowedTools "Read,Edit,Write,Bash,Grep,Glob,mcp__fs__write_file"` passes the screen (checked: `''`). The builder can then write into the bundle through MCP.
  - **Why it matters.** This breaks the brief's invariant that "what code it runs beyond its own tool calls is decided only by the driver's seed … no argv the instance … supplies can widen it".
  - **Fix.** Add `--strict-mcp-config` to the builder's scope argv, refuse `mcp__*` in `--allowedTools` / `--allowed-tools` values for a builder, and add a cell for each.
  - **Caveat.** This was not run live; it rests on the CLI's own help text and the loader code.

- NEEDS-HUMAN [impl] — **The live cell runs an argv the stock template does not ship, and it never writes to a path that has no deny rule.**
  - **The argv.** `RealClaudeSandbox` launches with `--allowedTools Bash` (`template/tests/test_builder_sandbox_claude.py:1561-1563`). The template ships a bare `Read,Edit,Write,…` allow (`template/pdca.toml.jinja:507`).
  - **The targets.** Every forbidden Write target in the cell is the bundle, which has an explicit `Edit` deny that wins over any allow. So the cell never shows what stops the Write tool from writing a path that is outside the grants and has no deny rule. Examples: the operator's primary checkout `self.primary / "f"` while Do runs in a lane, or another lane's worktree.
  - **What stands there.** Only the new `permissions.blockWritesOutsideWorkingDirectories` (`leaves.py:5362`). The gated suite only checks that the key is present in the seed's JSON (`test_builder_sandbox_claude.py:692`).
  - **What I checked.** The key does exist in 2.1.337 and is read from any settings source, so I am not claiming it fails. The point is that it is unproven against the stock argv.
  - **Fix.** Add one live step: a Write to the primary checkout, under the stock argv.

- NEEDS-HUMAN [human] — **The live cell never ran in any evidence I can see. Its verdict is provisional.**
  - It was skipped in C4's green leg ("Ran 61 tests … OK (skipped=1)", `gate-logs/C4-verify.log`) and in my own re-run. `build-notes.md`, where Do must paste it, is withheld from me.
  - **Why it matters.** None of the gated cells shows that the sandbox actually enforces anything. Real enforcement is shown only by `RealClaudeSandbox` (`test_builder_sandbox_claude.py:1535`), including that `--setting-sources ""`, `--agents` file resolution and the agent's guard hook behave as the brief claims.
  - **What sign-off needs.** Under the v7 ruling, sign-off must not accept until the human re-runs `PDCA_TEST_LIVE_SANDBOX=1 … tests.test_builder_sandbox_claude.RealClaudeSandbox` and it passes.

- NEEDS-HUMAN [impl] — **Partial state (rubric class): checks that need only the config run after the lane is set up, not in the pre-lock hold.**
  - These refusals depend on nothing but the config: a missing or non-stock `builder.md`, malformed instance settings, settings that register a hook, and a missing guard file. They are raised in `_seed_claude_builder` (`leaves.py:5406-5407`).
  - That runs from `_builder_launch` (`leaves.py:5797`), which comes after `worktree.ensure` has created or reset the lane (`leaves.py:5738`) and after the output directory is made.
  - `_builder_sandbox_hold` (`leaves.py:2734` → `:4929`) runs "before the lane lock and any git" and could raise all of them first.
  - Low severity (P3): no attempt is counted and the bundle stays PLANNED.

## Refutation attempts that failed

- **C4 tautology / wrong-reason red.** All 60 gated cells in the new file fail on revert with `AssertionError` (failures=99 across subtests, errors=0). The only cell that did not is the skipped live cell, so the red→green holds.
  - The adapted older suites (`test_build_error_log.py`, etc.) go red only through an `AttributeError` on patching `_sandbox_host_problem` in `setUp`. They add no falsification evidence, but they are regression guards, not the bundle's proof.
- **Smuggling a hook through `builder.md` front-matter.** Not possible. The delivered hooks are always the constant `_STOCK_HOOKS` or nothing (`leaves.py:5232` onwards), and anything the parser cannot classify refuses.
- **Getting past the argv screen with `--add-dir=`, `--settings`, `--bare`, `--plugin-dir`, `--mcp-config` or `--dangerously-skip-permissions`.** All are refused by the allowlist (`leaves.py:7192-7197`).
- **`blockWritesOutsideWorkingDirectories` being a made-up key.** It is real in 2.1.337.
- **T3 red caused by this diff.** No. The only failure is the pre-existing publisher `PATH` test (`test_leaf_workspace_admission`, claude/interactive), which the brief puts out of scope. The root `test_render_then_slice` fails on that same inner failure.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1054 (claude builder seeded sandbox)

Lenses: correctness bugs the patch introduces, and reuse/simplification/efficiency. Line numbers are on the patched target (`$PDCA_TARGET`). I am advisory and gate nothing.

## Gate evidence read

- **C4 (`gate-logs/C4-verify.log`).** Every suite is red pre-fix (errors or failures in each) and green post-fix. The new file ran 61 tests, 1 skipped (the opt-in live cell). Nothing to add.
- **T3 (`gate-logs/T3-suite.log`).** Red, but both failures are the pre-existing publisher-PATH red that the brief puts out of scope: `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`['PATH'] != []`), and the root suite's `test_render_then_slice`, which fails because that same rendered suite fails. Neither comes from this diff.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:4850` (`_unconfinable_builder_argv`) and `:4929` (`_builder_sandbox_hold`): nothing requires a seeded claude builder to run headless. The launch always hands the agent over as a file path (`--agents <out>/.claude/agents.json`, `leaves.py:5485`). The brief's own `claude --help` evidence says that file form holds only "with --print". `_unconfinable_argv` allows an argv with no `-p`/`--print`, and nothing checks `builder.interactive`. A `[leaves.builder]`, variant or rung with `interactive = true` (or an argv without `-p`) therefore passes the screen and spawns through the interactive branch (`leaves.py:798`). There `--agents <file>` may not resolve `builder`, so the agent's guard hook would not load, which is the STOP-discipline guard this change exists to deliver. Fail closed in the hold: refuse a claude builder that is `interactive` or whose argv lacks `-p`/`--print`. Add one red cell for each case.
- `template/src/pdca_harness/leaves.py:5487-5492`: the ignored-`[families.<key>]` computation repeats `_note_ignored_overrides` (`leaves.py:7299`): the same `[k for k in table if k in vars(pinned) and k != "name"]`, with a near-identical message. Only the wording differs ("for this Check leaf" against "for the Do builder"). A `role` or `who` parameter on the existing helper would keep the two in step. Reuse nit, P3.
- `template/src/pdca_harness/leaves.py:4850-4870`: the builder-specific `--add-dir` loop is redundant as a gate. `_unconfinable_argv` (called right after it) allows only a fixed set of options, so it already refuses any `--add-dir`. The loop only gives a clearer message. That is fine to keep, but a comment saying it exists for the message would stop a later reader treating it as the enforcement point. P3, no action required.
- `template/src/pdca_harness/leaves.py:2974-2976` (`_drop_output_dir`): `only_if_empty` used to be an atomic `out.rmdir()`, which could never remove content. It is now check-then-`shutil.rmtree`: `_builder_left` decides there is nothing of the builder's, then the whole tree is removed. Between the two, a straggler process the builder left running (a backgrounded Bash child on an interrupt path) could write work that is then deleted unseen. The window is narrow and the old code had no seed to account for. Noted for awareness, P3, no change proposed.

## Checked and clean

- **Partial state.** `_builder_launch` runs inside `_do_build_launch`'s pre-launch `try`, whose `except BaseException` drops the output directory (`leaves.py:5797`, `:5830`). A seed that fails part-way leaves nothing and counts no attempt.
- **Fail-closed reads.** `_instance_rules` refuses a dangling link, a non-regular file, an unreadable file, malformed JSON and hooks before the best-effort `_seed_sandbox_settings` read. `_builder_agent` refuses anything outside the stock shape.
- **Hook delivery.** The delivered hooks are built from the `_STOCK_HOOKS` constant, never from parsed text, so a misread front-matter cannot deliver a hook.
- **Seeded-output exemption.** `_builder_left` with `seed=None` reduces exactly to the old "any entry keeps it" rule for non-claude builders.
- **Doctor and hold.** `_builder_sandbox_expected` and `_builder_sandbox_hold` key on the same `cfg.profile(...).name == "claude"` test, and the hold reuses `doctor._SANDBOX_DEPS`, `_have`, `_nested_userns_probe` and `_USERNS_FIX` with no second probe.
- **Template and docs.** `template/pdca.toml.jinja` documents `sandbox = false` and writes `{{ cli_name }} doctor`. The `builder.md.jinja` comment stays a full-line comment that the stock-shape reader ignores.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make an unreadable generated settings file refuse Do before spawn — injecting `EACCES` during seed readback still reached the fake builder once and left the bundle `BUILT`, so a seed the driver could not verify passed preflight (`template/src/pdca_harness/leaves.py:2949`, `template/src/pdca_harness/leaves.py:2993`, `template/src/pdca_harness/leaves.py:5449`).
- [ ] T3 Runtime — Confirm full-suite parity on a startable host — the frozen wrapper was red only on the out-of-scope publisher `PATH` assertion, which passed here before and after the patch. Local rendered and offline suites each reported 3,519 tests and failed only the installed-`bwrap` trust check, which also failed on the stashed base. Frozen update-compat passed, but this copy has no release tags (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1295`, `tests/test_update_compat.py:55`).
- [ ] T5 Judgment — Clear prior art by affected file path against merged history and closed/rejected PRs — the path-scoped Git query returned only the synthetic base commit and the supplied evidence contains no closed-PR changed-file lists (`docs/05-check.md:1058`).
- [ ] Validation — fitness-to-purpose — Require a non-skipped `RealClaudeSandbox` pass before sign-off — the declared `claude-builder-sandbox-start` dependency was not exercised end to end because `bwrap` could not create a nested namespace here, and the gated launch uses a fake builder (`template/src/pdca_harness/doctor.py:198`, `template/tests/test_builder_sandbox_claude.py:364`, `template/tests/test_builder_sandbox_claude.py:1535`, `brief.md:111`).
- [ ] **An interactive claude builder can no longer run, and Do does not refuse it before launch.**
- [ ] **`--setting-sources ""` does not turn off MCP servers, and the argv screen lets an MCP tool through.**
- [ ] **The live cell runs an argv the stock template does not ship, and it never writes to a path that has no deny rule.**
- [ ] **The live cell never ran in any evidence I can see. Its verdict is provisional.**
- [ ] **Partial state (rubric class): checks that need only the config run after the lane is set up, not in the pre-lock hold.**
- [ ] `template/src/pdca_harness/leaves.py:4850` (`_unconfinable_builder_argv`) and `:4929` (`_builder_sandbox_hold`): nothing requires a seeded claude builder to run headless. The launch always hands the agent over as a file path (`--agents <out>/.claude/agents.json`, `leaves.py:5485`). The brief's own `claude --help` evidence says that file form holds only "with --print". `_unconfinable_argv` allows an argv with no `-p`/`--print`, and nothing checks `builder.interactive`. A `[leaves.builder]`, variant or rung with `interactive = true` (or an argv without `-p`) therefore passes the screen and spawns through the interactive branch (`leaves.py:798`). There `--agents <file>` may not resolve `builder`, so the agent's guard hook would not load, which is the STOP-discipline guard this change exists to deliver. Fail closed in the hold: refuse a claude builder that is `interactive` or whose argv lacks `-p`/`--print`. Add one red cell for each case.
- [ ] **The tracker record is missing, so the problem statement can't be checked against the thread.** This bundle has no `notes.json` and no `sources/` directory. It holds only `brief.md` and `dependency-state.json`. The brief's authority rests on rulings it cites, not on thread quotes: "#919 iteration-v3 §9 … #977 v5 §9 (`results/issue_977/iteration-v5/SUMMARY.md`; `results/issue_977/split-proposal.md:23-27`) … #1030 v1–v7 §9", "v4 ruling", "v6 ruling" and "narrowed hook rule, Plan 2026-12-06". None of those files is in the target either: Glob finds no `results/issue_977/**` or `results/issue_1030/**` under `$PDCA_TARGET`. So nobody, including this review, can confirm that the rulings say what the brief says. The **Reuse** source (`results/issue_1030/iteration-v7/patch.diff` and `test_builder_sandbox_claude.py`) can't be found from the target either. The brief should give the instance path of those artifacts, or a short quote of each ruling it relies on. If it doesn't, Do and sign-off have to take them on trust.
- [ ] **The claim that the live cell can start on this host is contradicted here, and the sign-off criterion depends on it.** The brief says "This host can start it: #950's installer ran on 2026-12-03, and the `claude-builder-sandbox-start` doctor row passes". It also says "sign-off does not accept without a passing run". But this advisory leaf's own sandbox could not start on this host, failing with the nested-userns error quoted above. That is exactly the failure `_nested_userns_probe` (`doctor.py:198`) and `_USERNS_FIX` (`:193`) exist to catch. `claude-builder-sandbox-start` is not a row in the target (Grep finds nothing), so it must be an instance `[[doctor.checks]]` row that can't be checked from here. There is a second risk. `RealClaudeSandbox` launches a sandboxed claude from inside Do's own Bash. If that Bash is itself sandboxed, this is nested userns again. If it isn't, the cell never runs, gets skipped, and "a skip is never evidence". Either way, the required sign-off evidence may be impossible to produce. The brief should say whether Do's Bash is sandboxed when it runs the live cell. It should also say what happens to the bundle if the cell can't start: is it blocked, or downgraded?
- [ ] **The way the seed is delivered departs from every peer the brief tells Do to mirror, and the gated suite can't show that it works.** The peers confine a claude leaf with the literal `("--setting-sources", "project")` (`leaves.py:5436` `_CLAUDE_SCOPE_ARGV`, `families.py:104`) plus a seed placed in the temp cwd's `.claude/`. The brief instead uses `--setting-sources ""`, `--settings <out>/.claude/settings.json` and `--agents <file>`. Every gated cell fakes `_invoke_leaf_resilient`, so they only check that these strings are in the argv. They can't show that the claude CLI: (a) accepts an empty `--setting-sources` value; (b) takes a **file path** for `--agents`. The brief itself screens `--agents <json>` as the user spelling, which suggests the flag takes JSON, not a path; (c) honours a `hooks` block in an agent delivered with `--agents`.
- [ ] **The brief calls this "one logical fix", but it is several changes.** Apart from the cwd move and the seed, it includes:
- [ ] **Two declared prerequisites are not finished, and the falsifiability base depends on them.** `dependency-state.json` shows #1052 = `PLANNED` and #1053 = `PLANNED`; only #920 is `COMPLETE`. Yet the Falsifiability section says C4 reverts on "the folded base (`main` + #920 + #1052 + #1053, `$PDCA_VERIFY_BASE` in wave 2)". The criterion also leans on behaviour that only #1052 delivers: the `<common>/objects/` grant "which #1052 makes safe" and "the detached lane HEAD its `git commit` relies on". It also leans on #1053 for the `darwin` doctor cell. The ids resolve, but this bundle can't be built or verified until both land. The brief should say it is held until #1052 and #1053 are COMPLETE. There is also a tension around #920. The brief says "#920 (PR #1051, open) … rewrites the same Do launch block", but every line citation is pinned to `main @ 0304352`, which does not include #920. Do will be citing a launch block that #920 has already rewritten.
- [ ] **The "stock shape" for the front-matter check is not pinned down, and the brief's own edit changes it.** The stock `builder.md.jinja:10-20` front-matter has YAML comment lines (`:16-18`) inside the `hooks:` block, and it is Jinja-conditional on `ship_merge_guard`. The brief puts "the template's cwd comment (`builder.md.jinja:16-18`)" in scope for rewriting. It also requires a "narrow, fail-closed check of the stock shape" with "no general YAML parser" where "anything it cannot classify refuses". The brief should state whether comments, key order, the folded `description: >-` scalar and whitespace variants count as "stock". Otherwise the green cells ("stock, guard on" and "stock, guard off") will fail on any instance rendered from an older template, or after an operator edits a comment. The fix is to state the accepted shape exactly, for example "the rendered template of this commit, comments ignored", and to add a cell for an older rendering.
- [ ] **One stale fact in the template is in the scope list but missing from the reproduction.** `builder.md.jinja:16-18` says "the builder's Bash cwd is the bundle dir (results/issue_<id>/)". But `leaves.py:4117` sets cwd to `cfg.root`, not the bundle. The scope only says to update this comment. The brief should state what the comment must say after the change, so a reviewer can check it rather than accept any edit.
- [ ] size backstop — this slice is behaving oversized: patch is 214 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Not a size problem: production code is ~80 KB (leaves/config/doctor/families/template); the 214 KB total is mostly tests. Keep the slice as is; fix the reviewers' implementation findings: 1. MCP hole: `--setting-sources ""` does not disable user-scope MCP servers. Add `--strict-mcp-config` to the builder scope argv, and refuse `mcp__*` in `--allowedTools` / `--allowed-tools` values for a builder (argv, variant, rung). One red cell each. 2. Interactive builder silently no-ops: `--agents <file>` only resolves with `-p`. In `_builder_sandbox_hold`, refuse (call count 0) a claude builder that is `interactive = true` or whose argv lacks `-p`/`--print`, including inherited variants/rungs. One red cell each. 3. Seed readback: an unreadable generated settings file (EACCES on readback) must refuse Do before spawn, not reach the builder and leave the bundle BUILT. Add a cell. 4. Also: move the config-only refusals (missing/non-stock builder.md, malformed or hook-carrying instance settings, missing guard file) into the pre-lock hold, before worktree.ensure; and add a live-cell step that Writes to the primary checkout (a path with no deny rule) under the stock template argv. Re-run and paste the RealClaudeSandbox live cell on the final code.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

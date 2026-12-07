- **Slug:** builder-sandbox-claude-seeded-policy
- **Defect / goal:** The claude Do builder runs with cwd = `cfg.root`, `--permission-mode acceptEdits` and unrestricted `Bash` (`template/pdca.toml.jinja:505`; `template/src/pdca_harness/leaves.py:4106-4120` on `main` @ `0304352`). Nothing confines its writes, so it can rewrite any bundle under `results/`. It also loads every ambient Claude Code setting source: user, project, the `.claude/` of any `--add-dir` tree, and their hooks, skills and agents.
  - **Goal.** The claude builder runs from its #976 Do output directory under a driver-owned, fail-closed sandbox policy. It can write only:
    - its edited tree;
    - its own lane git dir;
    - `<common>/objects/`, which #1052 makes safe;
    - its output directory.

    It can still READ its bundle, the instance root and the instance's project instructions.
  - **Supersedes** #143's "claude keeps cwd = the harness root" (comment at `leaves.py:4107-4113`, `docs/09-configuration-reference.md:188`, `template/pdca.toml.jinja:732`, `template/tests/test_do_confine.py:86`). Ruling: #919 iteration-v3 §9, confirmed through #977 v5 §9, and carried through #1030 v1–v7 §9 (paths under Provenance).
- **Provenance (thread):** this bundle has no `notes.json`. The rulings it relies on are the human's sign-off records in the instance, under `/home/eddie/development/pdca-harness/pdca-pdca/results/` (read-only, not in the target checkout):
  - **Scope.** #1030 v7 §9 (`issue_1030/iteration-v7/SUMMARY.md:189` onwards), item (a): "Claude builder confinement: cwd moves to the Do output dir, seeded .claude (agent, guard hook when shipped, sandbox settings, read-only allow, Edit denies, merged instance rules, carried-hook screen), per-Do cache, argv screening, the opt-out, the pre-launch probe, and the live RealClaudeSandbox cell". Also: "The live cell must pass, re-run by the human, before accepting any confinement child."
  - **v4 ruling, delivery.** `issue_1030/iteration-v4/SUMMARY.md` §9 `:214`: "pass the seeded settings with a driver-owned `--settings <seed file>` and the builder agent via `--agents` …, with the setting sources set so `projectSettings` is off. The user-argv screen still refuses `--settings` / `--setting-sources` from the builder's own argv, a variant and a rung".
  - **v6 ruling, unreadable settings.** `issue_1030/iteration-v6/SUMMARY.md` §9 `:214`, item 4: "A dangling or unreadable `settings.local.json` … must refuse before launch (call count 0)".
  - **v1–v3 rulings** (cli_name, the bundle write ban, the exemption, the pattern-based output-base denies): `issue_1030/iteration-v1…v3/SUMMARY.md` §9 (`:223`, `:214`, `:237`).
  - **Narrowed hook rule and the split.** The narrowed hook rule and the three-way split were confirmed at the Plan of 2026-12-06 (`issue_1030/split-proposal.md`, child-3). The #977 family split is at `issue_977/iteration-v5/SUMMARY.md:235`.
- **Invariant to restore:** What a Do builder session can write, and what code it runs beyond its own tool calls, is decided only by the driver's seed. No ambient settings source, no tree it edits, and no argv the instance or a routing rung supplies can widen it. If the driver cannot write or verify its seed, the builder does not launch. Source: `docs/04-do.md`'s builder write boundary (#976 / #1029), and CLAUDE.md STOP discipline, enforced by `builder_guard.py`. The self-test fails by design: the property spans the launch argv, the seed, the doctor and the pre-launch hold.
- **Success criterion:** In the gated suite, `leaves._invoke_leaf_resilient` is monkeypatched to record `workdir`, `extra_argv`, `env` and a call count, and Do is driven by `driver.advance` from PLANNED in a lane, with a claude-family command builder:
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
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport)
- **Reproduction:** In `template/` on `main` @ `0304352`, monkeypatch `leaves._invoke_leaf_resilient` and advance a claude command-mode builder from PLANNED in a lane. `workdir` is `cfg.root`, no settings are seeded, `extra_argv` has no `--setting-sources` / `--settings`, and the argv is not screened. A real builder's Bash can therefore write into `results/`.
- **Scope (one logical fix) / out of scope:**
  - **In scope:**
    - the cwd move (all `cwd_discovery` families);
    - flag-level delivery;
    - the seed, grants, denies and merged rules;
    - the narrowed agent/hook rule;
    - the prompt's read-only names;
    - the per-Do cache;
    - the seeded-output exemption;
    - argv/variant/rung screening;
    - the opt-out key;
    - the `_sandbox_expected` count and the pre-launch hold;
    - the live cell;
    - the template's cwd comment (`template/.claude/agents/builder.md.jinja:16-18`). It is stale today: it says the cwd is "the bundle dir", but `leaves.py:4117` sets `cfg.root`. After the change it must say three things: the builder's cwd is its Do output directory (`$PDCA_DO_OUTPUT`), never the instance root or the bundle; the driver seeds this guard under that directory; and so `$CLAUDE_PROJECT_DIR` resolves to the seeded copy. It stays a full-line YAML comment, so the stock-shape check ignores it;
    - `template/pdca.toml.jinja:505`/`:732`;
    - `docs/09-configuration-reference.md:188` and the opt-out key;
    - in `docs/04-do.md`, this confinement's residuals: `[leaves.sandbox] unsandboxed_commands`, no network by default (so `git push`, `gh` and dependency installs fail unless granted), and hosts that need the opt-out or #950's installer.
  - **Reuse:** start from the confinement parts of `/home/eddie/development/pdca-harness/pdca-pdca/results/issue_1030/iteration-v7/patch.diff` and `test_builder_sandbox_claude.py` in the same directory (an absolute instance path, read-only reference, not in the target checkout): the seed and settings, `_edit_rules`, `_output_base_denies`, `_git_denies`, `_instance_rules`, `_unconfinable_builder_argv`, `_sandbox_host_problem`, `_builder_sandbox_hold`, `_seed_claude_builder`, `_builder_launch`, `_builder_sandbox_expected` and `RealClaudeSandbox`.
    - **Drop** the hook-command screens: `_hook_*`, `_shebang_refusal` and the YAML front-matter parser (`_frontmatter`, `_fm_typed` and its helpers). The narrowed rule replaces them.
    - **Drop** every lane-git piece: that is #1052's, which this child builds on.
  - **Out of scope:**
    - lane-git integrity, lane HEAD detach and stale-file removal (#1052);
    - the doctor Linux gate itself (#1053);
    - codex/gemini confinement (#1031/#1032);
    - #950's installer and probe internals, including `_USERNS_FIX` text;
    - the reviewer sandbox (#855);
    - `gates.py` (#909);
    - T3's pre-existing publisher PATH red;
    - a new ADR.
- **Cases:** The rows are the instance render, the instance's hooks, and the host. Each row has its expected result. Every cell not listed refuses before launch (call count 0), with one line naming what it could not classify. Nothing launches on a seed the driver did not fully write.

  | Instance render | Instance hooks | Host | Expected |
  |---|---|---|---|
  | stock, guard on | stock guard only | sandbox startable | launch, seeded and guarded |
  | stock, guard off | none | sandbox startable | launch, no hook |
  | any | guard registered but guard file missing | any | refuse |
  | any | any other hook in a settings file or front-matter | any | refuse, naming it |
  | any | front-matter key outside the stock set | any | refuse |
  | any | settings file unreadable or malformed | any | refuse |
  | `builder.md` missing | (n/a) | any | refuse |
  | any | (n/a) | missing `bwrap`/`socat`, or userns probe fails | refuse naming `_USERNS_FIX` or the opt-out |
  | `sandbox = false` | stock | any | launch unconfined, with one `ran unconfined` line |
  | argv, variant or rung with a screened spelling | (n/a) | any | refuse |
  | non-claude `cwd_discovery` | (n/a) | any | output-dir cwd, no seed, one `ran unconfined` line |
- **External dependencies:** `claude-builder-sandbox-start` (the live cell only; every gated cell fakes the builder)
- **Test file:** `template/tests/test_builder_sandbox_claude.py` (new)
- **Difficulty:** high
- **Falsifiability:** The C4 gate reverts the production change and keeps the test, on the folded base (`main` + #920 + #1052 + #1053, `$PDCA_VERIFY_BASE` in wave 2). The test imports only modules on `main` and reaches new symbols through `getattr`, so every cell fails with an AssertionError. With the change reverted, these cells are red:
  - cwd (= `cfg.root`);
  - delivery (no `--setting-sources` / `--settings` / `--agents`);
  - seed, deny, read, cache, exemption, argv, hook-refusal and opt-out (nothing is seeded, screened or refused);
  - pre-launch hold (no probe);
  - `_sandbox_expected` (claude builders are not counted).

  Real enforcement is shown only by the live cell, which is not gated. This host can start it. #950's installer ran on 2026-12-03, and the instance's `claude-builder-sandbox-start` `[[doctor.checks]]` row (`pdca.toml`) exits 0 when re-run at Plan on 2026-12-06. That row is an instance row, not a target one. The #1030 v7 live cell passed here on 2026-12-06.

  **Held until the prerequisites land.** #1052 and #1053 are PLANNED. `Depends on` puts this bundle in a later wave, so it builds only on their accepted, folded results. If either ends DISCONTINUED, or changes the `objects/` or lane-git-dir guarantee or the `doctor.py` gate this brief relies on, this brief goes back to Plan and is not built on a guess.
- **Citations expected:** Do cites `path:line` on the target branch for every change. Peers to mirror:
  - `_seed_plan_sandbox_settings` (`leaves.py:5894`), a fail-closed seed with `Edit` denies;
  - `_seed_sandbox_settings` (`:5665`);
  - `_confine_and_seed` (`:5954`);
  - `_check_leaf_confinement` (`:5565`);
  - `_unconfinable_argv` (`:5495`);
  - `_seed_sandbox_agents` (`:4617`), for its copy only;
  - the launch block (`:4106-4120`) in `_do_build_command` (`:4067`);
  - `_after_builder` (`:4055`);
  - `sandbox_path` (`:663`);
  - `doctor._sandbox_expected` (`doctor.py:361`), `_nested_userns_probe` (`:198`), `_USERNS_FIX` (`:193`), `_SANDBOX_DEPS` (`:187`).

  Every line above is on `main` @ `0304352`, **pre-#920**. #920's patch rewrites this launch block, and #1052 rewrites the Do-lane handling around it. So on `$PDCA_VERIFY_BASE` (`main` + #920 + #1052 + #1053) these lines will have moved. Do locates each by its symbol name and cites the line on the base it actually built on.
- **Depends on:** 1052, 1053, 920
- **Conflicts with:** 1031, 1032
- **Ordering note:** wave 2 of #1030's split. Depends on #1052 for lane-git integrity under its `objects/` and lane-git-dir grants, and for the detached lane HEAD its `git commit` relies on. Depends on #1053 for the doctor platform gate (shared `doctor.py`). Depends on #920 (bundle COMPLETE; PR #1051 open, not merged), which rewrites the same Do launch block. Conflicts with #1031 / #1032, which rewrite that block for codex / gemini. #1031 depends on this.

Plan-review response (2nd pass): (1) provenance now quotes each ruling with its #1030 / #977 §9 location by absolute instance path, and the Reuse path is absolute; (2) the live cell can start on this host: the doctor row was re-run at Plan with exit 0, and the v7 live cell passed here. Do's Bash is unsandboxed (the installed harness does not confine the builder), so there is no nesting. The reviewer's userns failure was its own advisory sandbox. A cell that cannot pass now blocks at sign-off, as stated; (3) the delivery flags are grounded in `claude --help` (`--agents <json-or-file>`, a file with `-p`) and the v7 live transcript, which showed the empty `--setting-sources`, `--agents` file resolution and the agent hook firing; build-notes pastes the help lines, and the live cell re-proves them; (4) the scope stands: it is the human's v7 item (a) list verbatim, confirmed at the 2026-12-06 Plan split, and this bundle is at split depth 5 (a further split needs the human's `--force`). The non-claude `cwd_discovery` move is now justified (the branch is keyed on `cwd_discovery`; keeping `cfg.root` would keep the #136/#1029 root-cwd hazard) and its docs 09 note is required; (5) the hold on #1052 / #1053 is stated, and the citations are pinned to `0304352` pre-#920, with symbol-based re-citing; (6) the stock front-matter shape is now defined exactly, with green cells for the `0304352` rendering and an edited comment; (7) the template comment's required content is stated. Also added: the `ran unconfined` line is a contract that #1031 / #1032 match on.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Not a size problem: production code is ~80 KB (leaves/config/doctor/families/template); the 214 KB total is mostly tests. Keep the slice as is; fix the reviewers' implementation findings: 1. MCP hole: `--setting-sources ""` does not disable user-scope MCP servers. Add `--strict-mcp-config` to the builder scope argv, and refuse `mcp__*` in `--allowedTools` / `--allowed-tools` values for a builder (argv, variant, rung). One red cell each. 2. Interactive builder silently no-ops: `--agents <file>` only resolves with `-p`. In `_builder_sandbox_hold`, refuse (call count 0) a claude builder that is `interactive = true` or whose argv lacks `-p`/`--print`, including inherited variants/rungs. One red cell each. 3. Seed readback: an unreadable generated settings file (EACCES on readback) must refuse Do before spawn, not reach the builder and leave the bundle BUILT. Add a cell. 4. Also: move the config-only refusals (missing/non-stock builder.md, malformed or hook-carrying instance settings, missing guard file) into the pre-lock hold, before worktree.ensure; and add a live-cell step that Writes to the primary checkout (a path with no deny rule) under the stock template argv. Re-run and paste the RealClaudeSandbox live cell on the final code.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Not a size problem: production code is ~80 KB (leaves/config/doctor/families/template); the 214 KB total is mostly tests. Keep the slice as is; fix the reviewers' implementation findings:
  1. MCP hole: `--setting-sources ""` does not disable user-scope MCP servers. Add `--strict-mcp-config` to the builder scope argv, and refuse `mcp__*` in `--allowedTools` / `--allowed-tools` values for a builder (argv, variant, rung). One red cell each.
  2. Interactive builder silently no-ops: `--agents <file>` only resolves with `-p`. In `_builder_sandbox_hold`, refuse (call count 0) a claude builder that is `interactive = true` or whose argv lacks `-p`/`--print`, including inherited variants/rungs. One red cell each.
  3. Seed readback: an unreadable generated settings file (EACCES on readback) must refuse Do before spawn, not reach the builder and leave the bundle BUILT. Add a cell.
  4. Also: move the config-only refusals (missing/non-stock builder.md, malformed or hook-carrying instance settings, missing guard file) into the pre-lock hold, before worktree.ensure; and add a live-cell step that Writes to the primary checkout (a path with no deny rule) under the stock template argv.
  Re-run and paste the RealClaudeSandbox live cell on the final code.
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Keep the slice and the v2 patch as they are. Size is not an issue: production is ~88 KB, under the 150 KB production-code line. Fix only these three implementation gaps and add a red cell for each: 1. Guard file without registration (adversary): when `.claude/hooks/builder_guard.py` exists but `builder.md` has no stock `hooks:` registration, `_builder_inputs` lets the builder launch with no STOP guard and no gh shim, and says nothing. It must refuse before launch (call count 0, bundle stays PLANNED) with one line naming both files. Put the cell next to `test_the_guard_off_rendering_launches_with_no_hook_and_seeds_none`. 2. Retry re-check (C5): every attempt, including retries and escalation rungs reached through `_invoke_leaf_resilient`, must re-verify the seed (settings + agents file readback) before it spawns. An injected read failure after attempt 1 must stop attempt 2 before spawn. 3. Actionable refusal for malformed hook declarations (T5): a malformed `hooks` entry in an instance settings file or in the front-matter must refuse with one line naming the file and the hook event, not a raw TypeError. The refusal still happens before launch with call count 0. Do not reopen anything else. The tool-cache cleanup, the no runtime load-check decision, and the plan-stage findings are settled. Re-run and paste the RealClaudeSandbox live cell on the final code.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Keep the slice and the v2 patch as they are. Size is not an issue: production is ~88 KB, under the 150 KB production-code line. Fix only these three implementation gaps and add a red cell for each:
  1. Guard file without registration (adversary): when `.claude/hooks/builder_guard.py` exists but `builder.md` has no stock `hooks:` registration, `_builder_inputs` lets the builder launch with no STOP guard and no gh shim, and says nothing. It must refuse before launch (call count 0, bundle stays PLANNED) with one line naming both files. Put the cell next to `test_the_guard_off_rendering_launches_with_no_hook_and_seeds_none`.
  2. Retry re-check (C5): every attempt, including retries and escalation rungs reached through `_invoke_leaf_resilient`, must re-verify the seed (settings + agents file readback) before it spawns. An injected read failure after attempt 1 must stop attempt 2 before spawn.
  3. Actionable refusal for malformed hook declarations (T5): a malformed `hooks` entry in an instance settings file or in the front-matter must refuse with one line naming the file and the hook event, not a raw TypeError. The refusal still happens before launch with call count 0.
  Do not reopen anything else. The tool-cache cleanup, the no runtime load-check decision, and the plan-stage findings are settled. Re-run and paste the RealClaudeSandbox live cell on the final code.
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Keep the slice and the v3 patch. Size is not the issue (production ~92 KB, under the 150 KB line); do not split. Do not reopen the plan-stage findings or the three v2 fixes; they held up under the adversary review. Primary fix (sign-off item D2): a non-claude `cwd_discovery = true` family with `native_guard = true` now launches from its output directory, where its own STOP hook can no longer be found, and still gets no driver `gh` PATH shim (the shim is keyed on `native_guard` alone, `leaves.py:5933-5936`). Give every non-claude `cwd_discovery` builder the shim regardless of `native_guard`, or refuse it before launch (call count 0, bundle stays PLANNED). Add a red cell. Update `docs/09-configuration-reference.md` (the `cwd_discovery` / `native_guard` rows) to say the discovered STOP hook is lost along with the discovery root. Resolve in the same pass, each with a red cell: - D1: a claude builder, variant or rung with no `agent` (or `agent = ""`) launches with `--agents` but no `--agent`, so the delivered guard never runs and nothing is printed. Either always select the one agent the driver delivers (`--agent builder` when the argv and `leaf.agent` name none), or refuse it in `_builder_sandbox_hold`. Update `test_do_confine.py:105-129`, which pins the current shape. - D3 (T5): an explicit `"hooks": null` in either instance settings file must refuse before launch (call count 0, PLANNED) with one line naming the file and saying no event object was supplied. - The other open reviewer items (C5 doctor default for `builder_sandbox`, T3 red attribution) can be settled in build-notes as part of the work. Re-run and paste the RealClaudeSandbox live cell on the final code.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Keep the slice and the v3 patch. Size is not the issue (production ~92 KB, under the 150 KB line); do not split. Do not reopen the plan-stage findings or the three v2 fixes; they held up under the adversary review.
  Primary fix (sign-off item D2): a non-claude `cwd_discovery = true` family with `native_guard = true` now launches from its output directory, where its own STOP hook can no longer be found, and still gets no driver `gh` PATH shim (the shim is keyed on `native_guard` alone, `leaves.py:5933-5936`). Give every non-claude `cwd_discovery` builder the shim regardless of `native_guard`, or refuse it before launch (call count 0, bundle stays PLANNED). Add a red cell. Update `docs/09-configuration-reference.md` (the `cwd_discovery` / `native_guard` rows) to say the discovered STOP hook is lost along with the discovery root.
  Resolve in the same pass, each with a red cell:
  - D1: a claude builder, variant or rung with no `agent` (or `agent = ""`) launches with `--agents` but no `--agent`, so the delivered guard never runs and nothing is printed. Either always select the one agent the driver delivers (`--agent builder` when the argv and `leaf.agent` name none), or refuse it in `_builder_sandbox_hold`. Update `test_do_confine.py:105-129`, which pins the current shape.
  - D3 (T5): an explicit `"hooks": null` in either instance settings file must refuse before launch (call count 0, PLANNED) with one line naming the file and saying no event object was supplied.
  - The other open reviewer items (C5 doctor default for `builder_sandbox`, T3 red attribution) can be settled in build-notes as part of the work.
  Re-run and paste the RealClaudeSandbox live cell on the final code.
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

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

Review #1054 — move Claude Do builders out of the instance root and confine each launch with a driver-owned policy while preserving read access and worktree commits.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the writable roots, retained reads, fail-closed refusal conditions, and separate offline and live acceptance evidence (`brief.md:3`, `brief.md:145`, `brief.md:160`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the new suite reached production Do and failed on the old instance-root cwd and missing seed, not on imports (`template/tests/test_builder_sandbox_claude.py:539`, `gate-logs/C4-verify.log:2050`). |
| C3 Change | NEEDS-HUMAN | Decide whether files created under the tool cache may be discarded after a no-patch exit. The brief exempts only driver-seeded entries, but the passing test explicitly expects a file created after launch to be deleted (`brief.md:72`, `template/src/pdca_harness/leaves.py:2975`, `template/tests/test_builder_sandbox_claude.py:1193`). |
| C4 Verification (red→green) | PASS | The new suite was red with the fix stashed, and the ten affected modules ran 369 tests after restore with no failures and 15 skips. This verifies the driver contract, not live enforcement (`template/tests/test_builder_sandbox_claude.py:372`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:6420`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require fresh policy evidence for retries — an injected read failure after attempt one still let attempt two reach spawn without a seed check, so retries do not have the first launch's fail-closed guarantee (`template/src/pdca_harness/leaves.py:5564`, `template/src/pdca_harness/leaves.py:5957`). |
| T1 Structure | PASS | Configuration and host admission are deterministic before lane locking, and the checked policy is handed to the command leaf before any model starts. No gate or acceptance authority moves into a model leaf (`template/src/pdca_harness/leaves.py:2735`, `template/src/pdca_harness/leaves.py:5909`). |
| T2 Shape | PASS | The builder opt-out is present in the shipped template and reference. Local docs lint, the 72-page render, link and ADR checks, and the diff whitespace check passed (`template/pdca.toml.jinja:530`, `docs/09-configuration-reference.md:166`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`). |
| T3 Runtime | NEEDS-HUMAN | Confirm broad runtime on the sign-off host — both frozen legs fail on the known publisher PATH comparison, and both local legs fail only on a host bwrap trust check that also fails before the patch (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1295`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The substantive T4 audit is required at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Require an actionable refusal for malformed hook declarations — the fixture stayed PLANNED with zero launches or lane operations, but a raw TypeError left the operator without the settings path or event to correct (`template/src/pdca_harness/leaves.py:5180`, `template/src/pdca_harness/leaves.py:5422`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Require a non-skipped live run on the final folded stack before sign-off — the review host cannot create the needed user namespace, so the passing offline cells do not establish that real Claude honors the write boundary, loads the STOP hook, and still permits worktree commits (`brief.md:111`, `brief.md:160`, `template/tests/test_builder_sandbox_claude.py:1723`). |

The retry finding is not a symptom-guard finding. Moving cwd and delivering policy directly removes the load-time cause on initial launch. The weakness is that the same policy paths are reused on a fresh process without verifying their current contents. The injected I/O test recorded one seed read before the first mocked spawn and still only one before the second. The production-import scanner also passed locally, consistent with `gate-logs/C5-prod-path.log:10`.

The independent T3 rerun used Copier's own interpreter to exercise a real render. That rendered slice and the direct 3,532-test suite both hit the same bwrap trust assertion. The publisher assertion passed locally with and without the fix. Update compatibility passed in the frozen log, and the disposable copy has no release tags to rerun that coverage (`gate-logs/T3-suite.log:67`).

Prior art was checked by all 18 affected paths against merged main history and the file lists of all 11 closed unmerged PRs. The closest merged work is the Do worktree boundary and Claude Check seeding. Seven closed unmerged PRs overlapped by path but addressed other work. [Do boundary #1039](https://github.com/eduralph/pdca-harness/pull/1039), [Check confinement #996](https://github.com/eduralph/pdca-harness/pull/996).

The disposable target held the folded verification base `8a7a80d`, and the restored patch reverse-checked cleanly. Public main was six commits behind that base. Do not treat the folded verification as proof that the prerequisites are already on main. Confirm the ordering at sign-off (`brief.md:186`). [Base comparison](https://github.com/eduralph/pdca-harness/compare/8a7a80d36cd423ec3ae0a0b4e17a5c9075981b6e...main), [Prerequisite PR #1051](https://github.com/eduralph/pdca-harness/pull/1051).

On a host where the sandbox preflight passes, run the prescribed live cell from the final patched worktree with `cd "$PDCA_WORKTREE/template" && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox`. Require the harmless probe, expected reads and lane commit, exact-target write refusals, and the STOP hook's own refusal message. This runner's preflight returned `bwrap: No permissions to create a new namespace` before any real Claude launch.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1054 (claude builder confinement)

Here is what I tried to break and how each attempt came out. Line numbers point at the patched target at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — **A guard file that ships without its registration launches with no guard and no shim.** The unregistered guard file is still seeded, which does nothing. `template/src/pdca_harness/leaves.py:5427` refuses only one mixed state: a registration with no guard file (`hooked and not guard.is_file()`). The opposite state gets through. When `.claude/hooks/builder_guard.py` exists but `builder.md` has no `hooks:` block, `:5433` does not return early and the guard bytes are seeded. The agent goes out with no `hooks` key. Claude is `native_guard=True` (`families.py:101`), so `leaves.py:5866` adds no `gh` PATH shim either. The builder then runs with no STOP enforcement at all, and no line says so.
  - **Reproduced:** I called `_builder_inputs` on an instance with that file and a `builder.md` with no hooks. It returned `hooked=False`, `agent.hooks=None`, `guard seeded=True`.
  - **How it happens:** an operator edits `builder.md`, a `copier update` merge drops the hooks block, or a re-render with `ship_merge_guard` switched off leaves the old guard file behind.
  - **Why it should refuse:** the brief's case table has no row for this state. The brief says "Every cell not listed refuses before launch", "No hook is ever carried or silently dropped", and, for guard-off, "nothing is seeded in the hook's place".
  - **Scope of the gap:** network is off under the sandbox by default. But an instance that grants `api.github.com` (#277's `allowedDomains`, which the seed carries over), or runs with `sandbox = false`, could then run `gh pr ready` with nothing to stop it.
  - **Fix:** in `_builder_inputs`, refuse when the guard file is there and `hooked` is false, naming both files. Add one red cell next to `test_the_guard_off_rendering_launches_with_no_hook_and_seeds_none` (`tests/test_builder_sandbox_claude.py:919`).

- NEEDS-HUMAN [human] — **Real enforcement is unproven in my inputs; this verdict is provisional.** Every gated cell fakes `_invoke_leaf_resilient`. So C4 shows the driver writes the right argv and seed, not that Claude Code enforces them. Four things rest only on `RealClaudeSandbox`, whose output is in the withheld build-notes:
  - `blockWritesOutsideWorkingDirectories` is the only thing between a bare `Write` allow and the primary checkout;
  - `--strict-mcp-config` keeps out claude.ai connectors;
  - the `--agents` hook fires;
  - the `_all_but` bracket classes, which hold raw code units from U+0001 to U+FFFF, parse in Claude Code's rule matcher. No live step writes into a sibling Do output directory, so nothing exercises these patterns at all.

  I did not run the live cell: it makes real model calls on the operator's account. Per the brief, the human's passing re-run at sign-off settles this.

- NEEDS-HUMAN [human] — **The driver checks the seed's bytes, not that Claude Code loaded them.** The comment at `leaves.py:5560-5562` admits that under `-p` Claude Code "ignores, without a word, a settings file it cannot load". The readback at `:5564` proves the bytes on disk. It cannot prove the CLI accepted the schema, the raw-code-unit rules, or a key that might be new to that CLI version. Claude Code auto-updates, so a later release that rejects a key or changes how `--agents <file>` is read could quietly drop the sandbox, the denies or the guard. The template argv allows `Edit,Write,Bash`, so the builder would then run fully unconfined, and Do would print no `ran unconfined` line. The live cell catches this only when someone re-runs it.
  - **Option:** a cheap per-Do check of the stream's `init` event (`agents` contains `builder`; `mcp_servers == []`) would catch part of this.
  - **Decision needed:** whether to add a runtime check, or accept "live cell at sign-off" as the only guard. That is a scope call.

- P3, not blocking; a follow-up issue settles it per the rubric. **A gemini (or other workspace-restricted) builder with a `cwd_discovery = true` override can no longer reach its brief through its file tools.** `leaves.py:5627` grants such a builder only `edit_root` and runs it from the output directory. Before, it ran from `cfg.root`, which holds the bundle. Gemini's file tools read only inside workspace directories (`--include-directories`), so `{d}/brief.md`, which the prompt tells it to read, is outside every one of them. Granting the bundle would make it writable (#230's trade-off), so fixing this is a design question.

## Attempts that did not refute the fix

- **C4 red→green.** The red leg (`gate-logs/C4-verify.log:1730-3397`) fails all 73 non-live cells of the new file with `AssertionError`s, for the right reasons: launched `1 != 0`, no settings handed over, `_sandbox_expected` False. The other edited suites error on the missing `_sandbox_host_problem`, but they are not the falsifiability evidence. The green leg passes, with only the live cell skipped.
- **Host-dependent tests.** I re-ran the whole driver suite (3532 tests) with `doctor._have` answering False for `bwrap` and `socat`, as a CI runner without them would. No new or edited cell relied on the real host. The only failures were #950's own install tests (an artifact of my global patch) and the pre-existing publisher PATH red.
- **T3.** Both failures (`gate-logs/T3-suite.log:1466`, `:3495`) are the pre-existing `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` PATH red, which the brief puts out of scope.
- **Argv screen.** It is an allowlist (`_unconfinable_argv`, `leaves.py:7356`), so `--plugin-dir`, `--mcp-config`, `--input-format`, `--` and `--settings` given as an option's value all refuse. Upper-case `MCP__X`, `--permission-mode=auto` and an unknown `--agent` also refuse. The built-in profile adds no second `--setting-sources`: `_invoke` adds no `settings_scope_argv` for a builder.
- **Hold placement.** It runs for every command builder, on the variant or rung `select_builder` chose (`leaves.py:2735`), before the lane lock. The attempt is counted only after `_builder_launch` (`:5938`).
- **Front-matter reader.**
  - A `hooks:` text nested in a `description: >-` block turns into description text, and no hook is delivered.
  - A flow `model: [a]`, `description: a: b`, a YAML anchor, a BOM and a `permissionMode` key all refuse.
  - A second hook entry, or a continuation line on the command, falls inside the block and refuses.
  - Whatever the reader misparses, the hooks delivered are only the `_STOCK_HOOKS` constant.
- **Lane git.** A planted `.git/commondir` in no-lane mode is not denied by spelling (`_GIT_DENIED_IF_THERE`), but #1029's post-builder redirect check owns that. `config.worktree`, `hooks/` and `modules/` are denied, and the common dir's `refs/` and `packed-refs` are never granted.
- **Seeded-output exemption.** `_content` gives a directory's type and mode bits only, with no mtime. So the builder adding and then deleting a file under `.claude/` does not count as a leftover, while any new or changed entry does.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1054 (claude builder seeded sandbox), iteration 2

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line is cited on the patched target at `$PDCA_TARGET`.

**Verdict: I found no correctness defect in this diff. The only findings are small reuse nits, none of them NEEDS-HUMAN.**

What I checked and found sound:
- **Single entry point.** The hold `_builder_sandbox_hold` runs before the lane lock and `worktree.ensure` (`template/src/pdca_harness/leaves.py:2735`). `_do_build_command` has a single caller (`leaves.py:2762`), so no other path reaches the launch without the argv screen, the headless check or the instance-config check.
- **No later flag re-enables settings.** The built-in claude profile's `settings_scope_argv` (`--setting-sources project`) is appended only at explicit call sites (for example `leaves.py:8844`), never by `_invoke`. So nothing appended later overrides the builder's `--setting-sources ""` (`leaves.py:4769`).
- **The base seed fails closed.** `_seed_sandbox_settings(confined=True)` raises `_LeafNotSpawned` on failure rather than returning `False` (`leaves.py:7720-7727`). `_seed_claude_builder` maps that to a refusal before launch, and `_seed_record` reads every seeded file back.
- **Output-directory cleanup is unchanged for other families.** `_drop_output_dir(only_if_empty=True)` changed from `rmdir` to `_builder_left` followed by `rmtree`. With no seed (non-claude families), `_builder_left` treats every entry as the builder's, so the old behaviour holds. A symlink the builder planted reads as `("?",)` through `O_NOFOLLOW` (`leaves.py:3013-3015`) and is kept.
- **The deny patterns are well-formed.** For every `_PORTABLE` character, `_class_without` never puts `] \ * ?` at the end of a range. The JSON output is ASCII-escaped, so no lone surrogate reaches the file.
- **Copy-in ignores the seed.** `_bring_in` copies only Do-owned names, so the seeded `.claude/` and `.pdca-tool-cache/` never reach the bundle.
- **Iteration-1 carry-forward items have cells:**
  - MCP tools in argv, variant and rung;
  - `interactive` builders and argv without `-p`, including inherited variants and rungs;
  - the EACCES read-back cell (`template/tests/test_builder_sandbox_claude.py:1100`);
  - lane-lock and `ensure` counters for the pre-lock hold;
  - a live-cell step that writes to the primary checkout.
- **T3 gate.** Both reds in `gate-logs/T3-suite.log` are the same `test_leaf_workspace_admission.PublisherLeafEnvironment` PATH failure (`['PATH'] != []`). That is the pre-existing publisher PATH red, which the brief puts out of scope. The rendered-instance `test_render_then_slice` failure is the same test running inside the instance. Nothing in that log traces to this diff.

Findings (advisory, non-blocking):

- **Reuse:** `template/src/pdca_harness/leaves.py:5601-5606` re-implements `_note_ignored_overrides` (`leaves.py:7414`). It runs the same `k in vars(pinned) and k != "name"` filter and prints the same kind of one-line note, with only the subject changed ("for the Do builder" instead of "for this Check leaf"). Passing the subject (or a whole suffix) as a parameter would keep one owner for that note, so its wording cannot drift between the two sites.
- **Reuse:** `template/src/pdca_harness/leaves.py:4922-4925` repeats the `_LEAF_VALUE_KEYS` "opens with `-`" check from `_check_leaf_confinement` (`leaves.py:7454-7457`), with the same message. A small shared helper would serve both. The loop that walks `--opt V…` values in `_option_values` (`leaves.py:4867`) also overlaps the value walk in `_unconfinable_argv`. That is acceptable, since it only runs after `_unconfinable_argv` has accepted the argv.
- **Nit (prompt wording):** `template/src/pdca_harness/leaves.py:6133-6137` adds the instance-root sentence ("READ-ONLY to you, as is the bundle directory … your working directory does not load them") to every builder's prompt, not only the claude one. For a non-cwd-discovery family the sentence is true as an instruction. However, the launch still grants the bundle as an extra writable root (`_builder_launch`'s last branch, #230), and "your working directory does not load them" describes claude's project memory. It is harmless, but the sentence could be limited to `cwd_discovery` builders if precise wording matters.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C3 Change — Decide whether files created under the tool cache may be discarded after a no-patch exit. The brief exempts only driver-seeded entries, but the passing test explicitly expects a file created after launch to be deleted (`brief.md:72`, `template/src/pdca_harness/leaves.py:2975`, `template/tests/test_builder_sandbox_claude.py:1193`).
- [ ] C5 Causal adequacy — Require fresh policy evidence for retries — an injected read failure after attempt one still let attempt two reach spawn without a seed check, so retries do not have the first launch's fail-closed guarantee (`template/src/pdca_harness/leaves.py:5564`, `template/src/pdca_harness/leaves.py:5957`).
- [x] T3 Runtime — Confirm broad runtime on the sign-off host — both frozen legs fail on the known publisher PATH comparison, and both local legs fail only on a host bwrap trust check that also fails before the patch (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1295`).
- [ ] T5 Judgment — Require an actionable refusal for malformed hook declarations — the fixture stayed PLANNED with zero launches or lane operations, but a raw TypeError left the operator without the settings path or event to correct (`template/src/pdca_harness/leaves.py:5180`, `template/src/pdca_harness/leaves.py:5422`).
- [x] Validation — fitness-to-purpose — Require a non-skipped live run on the final folded stack before sign-off — the review host cannot create the needed user namespace, so the passing offline cells do not establish that real Claude honors the write boundary, loads the STOP hook, and still permits worktree commits (`brief.md:111`, `brief.md:160`, `template/tests/test_builder_sandbox_claude.py:1723`).
- [ ] **A guard file that ships without its registration launches with no guard and no shim.** The unregistered guard file is still seeded, which does nothing. `template/src/pdca_harness/leaves.py:5427` refuses only one mixed state: a registration with no guard file (`hooked and not guard.is_file()`). The opposite state gets through. When `.claude/hooks/builder_guard.py` exists but `builder.md` has no `hooks:` block, `:5433` does not return early and the guard bytes are seeded. The agent goes out with no `hooks` key. Claude is `native_guard=True` (`families.py:101`), so `leaves.py:5866` adds no `gh` PATH shim either. The builder then runs with no STOP enforcement at all, and no line says so.
- [x] **Real enforcement is unproven in my inputs; this verdict is provisional.** Every gated cell fakes `_invoke_leaf_resilient`. So C4 shows the driver writes the right argv and seed, not that Claude Code enforces them. Four things rest only on `RealClaudeSandbox`, whose output is in the withheld build-notes:
- [x] **The driver checks the seed's bytes, not that Claude Code loaded them.** The comment at `leaves.py:5560-5562` admits that under `-p` Claude Code "ignores, without a word, a settings file it cannot load". The readback at `:5564` proves the bytes on disk. It cannot prove the CLI accepted the schema, the raw-code-unit rules, or a key that might be new to that CLI version. Claude Code auto-updates, so a later release that rejects a key or changes how `--agents <file>` is read could quietly drop the sandbox, the denies or the guard. The template argv allows `Edit,Write,Bash`, so the builder would then run fully unconfined, and Do would print no `ran unconfined` line. The live cell catches this only when someone re-runs it.
- [x] **The tracker record is missing, so the problem statement can't be checked against the thread.** This bundle has no `notes.json` and no `sources/` directory. It holds only `brief.md` and `dependency-state.json`. The brief's authority rests on rulings it cites, not on thread quotes: "#919 iteration-v3 §9 … #977 v5 §9 (`results/issue_977/iteration-v5/SUMMARY.md`; `results/issue_977/split-proposal.md:23-27`) … #1030 v1–v7 §9", "v4 ruling", "v6 ruling" and "narrowed hook rule, Plan 2026-12-06". None of those files is in the target either: Glob finds no `results/issue_977/**` or `results/issue_1030/**` under `$PDCA_TARGET`. So nobody, including this review, can confirm that the rulings say what the brief says. The **Reuse** source (`results/issue_1030/iteration-v7/patch.diff` and `test_builder_sandbox_claude.py`) can't be found from the target either. The brief should give the instance path of those artifacts, or a short quote of each ruling it relies on. If it doesn't, Do and sign-off have to take them on trust.
- [x] **The claim that the live cell can start on this host is contradicted here, and the sign-off criterion depends on it.** The brief says "This host can start it: #950's installer ran on 2026-12-03, and the `claude-builder-sandbox-start` doctor row passes". It also says "sign-off does not accept without a passing run". But this advisory leaf's own sandbox could not start on this host, failing with the nested-userns error quoted above. That is exactly the failure `_nested_userns_probe` (`doctor.py:198`) and `_USERNS_FIX` (`:193`) exist to catch. `claude-builder-sandbox-start` is not a row in the target (Grep finds nothing), so it must be an instance `[[doctor.checks]]` row that can't be checked from here. There is a second risk. `RealClaudeSandbox` launches a sandboxed claude from inside Do's own Bash. If that Bash is itself sandboxed, this is nested userns again. If it isn't, the cell never runs, gets skipped, and "a skip is never evidence". Either way, the required sign-off evidence may be impossible to produce. The brief should say whether Do's Bash is sandboxed when it runs the live cell. It should also say what happens to the bundle if the cell can't start: is it blocked, or downgraded?
- [x] **The way the seed is delivered departs from every peer the brief tells Do to mirror, and the gated suite can't show that it works.** The peers confine a claude leaf with the literal `("--setting-sources", "project")` (`leaves.py:5436` `_CLAUDE_SCOPE_ARGV`, `families.py:104`) plus a seed placed in the temp cwd's `.claude/`. The brief instead uses `--setting-sources ""`, `--settings <out>/.claude/settings.json` and `--agents <file>`. Every gated cell fakes `_invoke_leaf_resilient`, so they only check that these strings are in the argv. They can't show that the claude CLI: (a) accepts an empty `--setting-sources` value; (b) takes a **file path** for `--agents`. The brief itself screens `--agents <json>` as the user spelling, which suggests the flag takes JSON, not a path; (c) honours a `hooks` block in an agent delivered with `--agents`.
- [x] **The brief calls this "one logical fix", but it is several changes.** Apart from the cwd move and the seed, it includes:
- [x] **Two declared prerequisites are not finished, and the falsifiability base depends on them.** `dependency-state.json` shows #1052 = `PLANNED` and #1053 = `PLANNED`; only #920 is `COMPLETE`. Yet the Falsifiability section says C4 reverts on "the folded base (`main` + #920 + #1052 + #1053, `$PDCA_VERIFY_BASE` in wave 2)". The criterion also leans on behaviour that only #1052 delivers: the `<common>/objects/` grant "which #1052 makes safe" and "the detached lane HEAD its `git commit` relies on". It also leans on #1053 for the `darwin` doctor cell. The ids resolve, but this bundle can't be built or verified until both land. The brief should say it is held until #1052 and #1053 are COMPLETE. There is also a tension around #920. The brief says "#920 (PR #1051, open) … rewrites the same Do launch block", but every line citation is pinned to `main @ 0304352`, which does not include #920. Do will be citing a launch block that #920 has already rewritten.
- [x] **The "stock shape" for the front-matter check is not pinned down, and the brief's own edit changes it.** The stock `builder.md.jinja:10-20` front-matter has YAML comment lines (`:16-18`) inside the `hooks:` block, and it is Jinja-conditional on `ship_merge_guard`. The brief puts "the template's cwd comment (`builder.md.jinja:16-18`)" in scope for rewriting. It also requires a "narrow, fail-closed check of the stock shape" with "no general YAML parser" where "anything it cannot classify refuses". The brief should state whether comments, key order, the folded `description: >-` scalar and whitespace variants count as "stock". Otherwise the green cells ("stock, guard on" and "stock, guard off") will fail on any instance rendered from an older template, or after an operator edits a comment. The fix is to state the accepted shape exactly, for example "the rendered template of this commit, comments ignored", and to add a cell for an older rendering.
- [x] **One stale fact in the template is in the scope list but missing from the reproduction.** `builder.md.jinja:16-18` says "the builder's Bash cwd is the bundle dir (results/issue_<id>/)". But `leaves.py:4117` sets cwd to `cfg.root`, not the bundle. The scope only says to update this comment. The brief should state what the comment must say after the change, so a reviewer can check it rather than accept any edit.
- [x] size backstop — this slice is behaving oversized: patch is 241 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Keep the slice and the v2 patch as they are. Size is not an issue: production is ~88 KB, under the 150 KB production-code line. Fix only these three implementation gaps and add a red cell for each: 1. Guard file without registration (adversary): when `.claude/hooks/builder_guard.py` exists but `builder.md` has no stock `hooks:` registration, `_builder_inputs` lets the builder launch with no STOP guard and no gh shim, and says nothing. It must refuse before launch (call count 0, bundle stays PLANNED) with one line naming both files. Put the cell next to `test_the_guard_off_rendering_launches_with_no_hook_and_seeds_none`. 2. Retry re-check (C5): every attempt, including retries and escalation rungs reached through `_invoke_leaf_resilient`, must re-verify the seed (settings + agents file readback) before it spawns. An injected read failure after attempt 1 must stop attempt 2 before spawn. 3. Actionable refusal for malformed hook declarations (T5): a malformed `hooks` entry in an instance settings file or in the front-matter must refuse with one line naming the file and the hook event, not a raw TypeError. The refusal still happens before launch with call count 0. Do not reopen anything else. The tool-cache cleanup, the no runtime load-check decision, and the plan-stage findings are settled. Re-run and paste the RealClaudeSandbox live cell on the final code.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

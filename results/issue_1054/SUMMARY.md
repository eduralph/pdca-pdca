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

Review of #1054 — confine Claude Do builders to a driver-seeded, fail-closed sandbox while preserving the STOP guard and required reads.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief separates what the driver must refuse before launch from what must be shown on a real host, so fake launches cannot satisfy live acceptance (`brief.md:145`, `brief.md:160`, `template/tests/test_builder_sandbox_claude.py:2109`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, three retained regression cases failed at their behavioral assertions (five failures) — no replacement STOP shim, no agent delivery, and launch on a null hook declaration (`template/tests/test_builder_sandbox_claude.py:627`, `template/tests/test_builder_sandbox_claude.py:766`, `template/tests/test_builder_sandbox_claude.py:1184`). |
| C3 Change | PASS | The approved follow-ups cover STOP protection after the cwd move, agent selection and malformed hooks without changing gate or publish decisions (`template/src/pdca_harness/leaves.py:5969`, `template/src/pdca_harness/leaves.py:5695`, `template/src/pdca_harness/leaves.py:5275`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all ten C4 modules exited successfully (382 tests, 16 skips including both live cells), corroborating the frozen red→green for offline driver behavior only (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:6981`, `template/tests/test_builder_sandbox_claude.py:774`). |
| C5 Causal adequacy | PASS | The tests reach production Do, where an invalid policy prevents launch and changed or unreadable seed data prevents retry. This addresses the unsafe launch itself. The host probe checks a startup dependency, not an optional capability on an already-running path (`template/tests/test_builder_sandbox_claude.py:471`, `template/tests/test_builder_sandbox_claude.py:1509`, `template/src/pdca_harness/leaves.py:5054`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The configuration hold precedes lane mutation, and late pre-spawn failures use the lane restore path, so a refused seed does not launch or carry the lane forward (`template/src/pdca_harness/leaves.py:2735`, `template/src/pdca_harness/leaves.py:5935`). |
| T2 Shape | PASS | The operator docs and template agree on the opt-out. The namespaced render, docs lint, site render, link checks and ADR index passed locally, consistent with the frozen docs gates (`template/pdca.toml.jinja:528`, `docs/09-configuration-reference.md:166`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Confirm the publisher `PATH` mismatch on the gate host against the folded base — it is the only assertion failure in both frozen suites and passed locally before and after the patch. The full local driver suite ran 3,545 tests and failed only on the host's untrusted Bubblewrap copy, which also failed on the base (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The mandatory substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the prior-art search upstream by affected path — local history for all 18 paths contains only the synthetic base or no entry, with no remote, merged history, or closed/rejected PR records in the bundle to settle whether this duplicates or revives earlier work (`template/src/pdca_harness/leaves.py:5019`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Require both live cells to pass before accepting the confinement claim — `claude-builder-sandbox-start` was not exercised end to end because the reviewer kernel refused Bubblewrap's nested namespace, so C4 proves driver behavior, not Claude enforcement. From the final checkout on a host that can start the sandbox, run `cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox`. Require both tests to pass without skips, showing allowed reads and commits work while out-of-scope writes and STOP actions are denied (`template/tests/test_builder_sandbox_claude.py:2109`, `template/tests/test_builder_sandbox_claude.py:2365`, `template/tests/test_builder_sandbox_claude.py:2499`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1054 (v4: D1 / D2 / D3)

**Bottom line:** I could not find a flaw in the v4 fixes. Each fix's tests turn red when that one fix is taken out, and no path skips the pre-lock hold. Real enforcement is proved only by the live cell. I could not run it, so that one item goes to the human.

All line numbers are in the patched target at `$PDCA_TARGET`. "Mutation" means removing one fix in a scratch copy of the patched tree and re-running the offline suite there.

- NEEDS-HUMAN [human] — **The live cell is not verified; my verdict is provisional.** The live cell is `RealClaudeSandbox`, at `template/tests/test_builder_sandbox_claude.py:2168`. Every gated cell fakes the builder. Only the live run shows that Claude Code 2.1.337 does each of these on the final code:
  - accepts the flag delivery: `--setting-sources ""`, `--strict-mcp-config`, and `--agents <file>` plus `--agent`;
  - enforces `permissions.blockWritesOutsideWorkingDirectories` (the primary-checkout Write step);
  - runs the guard hook.

  The v4 D1 live sub-test (`:2499`) is new. It is the only proof that the driver-added `--agent builder` makes the agent's PreToolUse hook fire for the session's own Bash. I could not re-run the live cells: they need a real `claude` and real model calls on the operator's account, and `build-notes.md` (with the pasted run) is withheld from me. This does not refute the fix. As brief.md:111/113 requires, sign-off must not accept without a passing run by the human: `cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox`, both tests OK, and no skip.

- **D1 (driver selects the agent), `template/src/pdca_harness/leaves.py:5697`. Could not refute.**
  - Mutation (drop the `--agent builder` append): 3 cells go red, at `test_builder_sandbox_claude.py:774/778/787`. The no-duplicate control at `:795` stays green.
  - Inputs I tried:
    - `agent = false` / `0` / `""`: the driver adds `--agent builder`.
    - `agent = " "` or `"Builder"`: refused by the screen (`:4956`).
    - `--agent=builder`: found by `_option_values`.
    - A variant with `agent = ""` that inherits `[leaves.builder]`'s argv (which carries `--agent builder`): `builder` is named once.
  - None of these launches without `--agent builder`.

- **D2 (`gh` shim for non-claude `cwd_discovery` + `native_guard`), `leaves.py:5969` and `_guard_left_behind` at `:4887`. Could not refute.**
  - Mutation (revert to `if not profile.native_guard:`): both `native_guard=True` subtests of `:589` go red.
  - That cell runs a real shell builder that calls `gh pr ready`. It asserts:
    - exit 2;
    - the fake `gh` never saw the call;
    - `gh pr create --draft` still went through;
    - exactly one `ran unconfined` line, naming the family and the shim.
  - The `native_guard=False` control stays green. It cannot pass if Do refuses early, because the probe file would be missing.

- **D3 (`"hooks": null`), `leaves.py:5275`. Could not refute.**
  - Mutation (remove the null branch): both subtests of `:1171` go red, on the message.
  - Other `hooks` values I traced all refuse via `:5282`'s `!= {}`: `[]`, `false`, `""` and `{"PreToolUse": null}`.
  - In the front-matter, `hooks: ~` and `hooks: null` refuse as not block form.
  - A continuation line after the stock `command:` refuses as more than the stock registration. So a folded plain scalar cannot hide a second command.

- **Earlier fixes still have live red cells (attempted, could not refute).** Each mutation below turns its cells red:
  - the retry seed re-check, `leaves.py:6088`: 4 subtests of `:1476`;
  - the headless check, `:4978`: 3 cells;
  - the MCP `--allowedTools` screen, `:4942`: 6 cells;
  - `--strict-mcp-config` in `_BUILDER_SCOPE_ARGV`, `:4789`: 2 cells.

- **Bypassing the hold (attempted, could not refute).** Do launches a builder by only one route:
  - `do_build` picks the leaf (`leaves.py:2718`), then the hold runs (`:2735`), then `_do_build_command` (`:2762` → `:5935`), then `_builder_launch` (`:6017`).
  - The retry wrapper (`:1084-1127`) never switches leaf.
  - So every argv, variant or rung that is spawned was screened before the lane lock.

- **C4 evidence (checked; no finding).**
  - The red leg for the new file is 164 assertion failures and 0 errors (`gate-logs/C4-verify.log:3956-3958`). That matches brief.md:163.
  - The other re-fixtured files in the C4 list go red on a setUp `AttributeError`: they mock `leaves._sandbox_host_problem`, which does not exist on the base. That red shows only that the new function is missing, not any behaviour. It is not claimed as the proof, so it is not a defect.

- **T3 red (checked; not this patch's).** `test_leaf_workspace_admission.py:1431` (PATH differs) fails identically on the unpatched base: I extracted HEAD with `git archive HEAD` and ran `PublisherLeafEnvironment`, with 1 failure in both trees. The root-suite `test_render_then_slice` red is that same failure inside the rendered instance (`gate-logs/T3-suite.log:1466-1495`). It is pre-existing and out of scope (brief.md:143).

- **Where the reviewer may have over-trusted.** `check-gates.json` says `overall: pass` on C4 and host-ci-docs alone. Neither shows that Claude Code honours the seed. That claim rests only on the live cell (first bullet). Apart from that, I found no unwarranted claim.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1054 (builder-sandbox-claude-seeded-policy)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. The line numbers are from the patched target at `$PDCA_TARGET`. This review is advisory and does not gate the bundle.

I traced the claude launch path end to end (`_builder_sandbox_hold`, then `_seed_claude_builder`, `_seed_record`, the attempt-1 and per-retry `_seed_changed` checks, `_invoke_leaf_resilient(profile=launch.profile)`, and `_drop_output_dir(seed=…)` / `_bring_in(seed=…)`). I found no defect on that path:

- `env` is the same object from the time `_builder_launch` mutates it to the spawn.
- `_seed_sandbox_settings` writes only `.claude/settings.json`, so `_seed_record` covers everything the driver seeds.
- Seed failures before launch drop the output dir.
- The `between` / `unseeded` / default reason chain at `leaves.py:~6125` binds correctly.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5730`: a non-claude `cwd_discovery = true` builder now runs from its output dir and is granted only the edited tree (`[flag, edit_root]`). It does not get the bundle `d`. Under the old cfg.root cwd it could read the bundle, and the non-cwd-discovery branch (`:5739`) still grants it. For a family whose grounding flag also bounds what its file tools can read (gemini's `--include-directories`, a case the brief names: "a codex/gemini override"), the prompt's `Read {d}/brief.md` now points outside every workspace dir. The builder can lose its brief. Grant `d` read-only where the family allows it, or add it beside `edit_root` as the other branch does. `test_every_cwd_discovery_family_runs_there_unseeded_and_says_so` (`tests/test_builder_sandbox_claude.py:570`) checks cwd and the unconfined line but not the grants, so it would not catch this. Add one assertion for the gemini subtest.
- Reuse — `template/src/pdca_harness/leaves.py:5698-5703` rebuilds `_note_ignored_overrides` (`leaves.py:7537`) inline: same filter `k in vars(pinned) and k != "name"`, same one-line stderr shape. Only the wording differs ("for this Check leaf" / "for the Do builder"). Give the helper a role/reason parameter so the two lines cannot drift. This is not NEEDS-HUMAN.
- Minor correctness, not NEEDS-HUMAN — `template/src/pdca_harness/leaves.py:5408` drops full-line `#` comments and blank lines before the structure pass. The `description: |` / `>` block reader (`:5441`) then rebuilds the text from what is left. So a block-scalar line that begins with `#`, or a paragraph break in a `|` block, quietly disappears from the delivered `description`. This is safe because no hook or key can come in that way, and the brief treats the text as opaque. Still, the text delivered is not what the file says. One option is to collect raw lines for a block value, not filtered `fm` entries.

## Gate evidence (for context, not a finding)

- T3 `fail` (`gate-logs/T3-suite.log:1466`, `:3495`) is `test_leaf_workspace_admission.PublisherLeafEnvironment…` (`['PATH'] != []`). The root-suite red at `:83` (`test_render_then_slice`) is the same publisher test failing inside the rendered instance. The brief lists this as "T3's pre-existing publisher PATH red", out of scope. This diff does not cause it.
- C4 and host-ci-docs pass. C5 passes: the added suite imports `pdca_harness`.

Otherwise the diff is clean on both lenses.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T3 Runtime — Confirm the publisher `PATH` mismatch on the gate host against the folded base — it is the only assertion failure in both frozen suites and passed locally before and after the patch. The full local driver suite ran 3,545 tests and failed only on the host's untrusted Bubblewrap copy, which also failed on the base (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [x] T5 Judgment — Confirm the prior-art search upstream by affected path — local history for all 18 paths contains only the synthetic base or no entry, with no remote, merged history, or closed/rejected PR records in the bundle to settle whether this duplicates or revives earlier work (`template/src/pdca_harness/leaves.py:5019`).
- [x] Validation — fitness-to-purpose — Require both live cells to pass before accepting the confinement claim — `claude-builder-sandbox-start` was not exercised end to end because the reviewer kernel refused Bubblewrap's nested namespace, so C4 proves driver behavior, not Claude enforcement. From the final checkout on a host that can start the sandbox, run `cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox`. Require both tests to pass without skips, showing allowed reads and commits work while out-of-scope writes and STOP actions are denied (`template/tests/test_builder_sandbox_claude.py:2109`, `template/tests/test_builder_sandbox_claude.py:2365`, `template/tests/test_builder_sandbox_claude.py:2499`).
- [x] **The live cell is not verified; my verdict is provisional.** The live cell is `RealClaudeSandbox`, at `template/tests/test_builder_sandbox_claude.py:2168`. Every gated cell fakes the builder. Only the live run shows that Claude Code 2.1.337 does each of these on the final code:
- [x] `template/src/pdca_harness/leaves.py:5730`: a non-claude `cwd_discovery = true` builder now runs from its output dir and is granted only the edited tree (`[flag, edit_root]`). It does not get the bundle `d`. Under the old cfg.root cwd it could read the bundle, and the non-cwd-discovery branch (`:5739`) still grants it. For a family whose grounding flag also bounds what its file tools can read (gemini's `--include-directories`, a case the brief names: "a codex/gemini override"), the prompt's `Read {d}/brief.md` now points outside every workspace dir. The builder can lose its brief. Grant `d` read-only where the family allows it, or add it beside `edit_root` as the other branch does. `test_every_cwd_discovery_family_runs_there_unseeded_and_says_so` (`tests/test_builder_sandbox_claude.py:570`) checks cwd and the unconfined line but not the grants, so it would not catch this. Add one assertion for the gemini subtest.
- [x] **The tracker record is missing, so the problem statement can't be checked against the thread.** This bundle has no `notes.json` and no `sources/` directory. It holds only `brief.md` and `dependency-state.json`. The brief's authority rests on rulings it cites, not on thread quotes: "#919 iteration-v3 §9 … #977 v5 §9 (`results/issue_977/iteration-v5/SUMMARY.md`; `results/issue_977/split-proposal.md:23-27`) … #1030 v1–v7 §9", "v4 ruling", "v6 ruling" and "narrowed hook rule, Plan 2026-12-06". None of those files is in the target either: Glob finds no `results/issue_977/**` or `results/issue_1030/**` under `$PDCA_TARGET`. So nobody, including this review, can confirm that the rulings say what the brief says. The **Reuse** source (`results/issue_1030/iteration-v7/patch.diff` and `test_builder_sandbox_claude.py`) can't be found from the target either. The brief should give the instance path of those artifacts, or a short quote of each ruling it relies on. If it doesn't, Do and sign-off have to take them on trust.
- [x] **The claim that the live cell can start on this host is contradicted here, and the sign-off criterion depends on it.** The brief says "This host can start it: #950's installer ran on 2026-12-03, and the `claude-builder-sandbox-start` doctor row passes". It also says "sign-off does not accept without a passing run". But this advisory leaf's own sandbox could not start on this host, failing with the nested-userns error quoted above. That is exactly the failure `_nested_userns_probe` (`doctor.py:198`) and `_USERNS_FIX` (`:193`) exist to catch. `claude-builder-sandbox-start` is not a row in the target (Grep finds nothing), so it must be an instance `[[doctor.checks]]` row that can't be checked from here. There is a second risk. `RealClaudeSandbox` launches a sandboxed claude from inside Do's own Bash. If that Bash is itself sandboxed, this is nested userns again. If it isn't, the cell never runs, gets skipped, and "a skip is never evidence". Either way, the required sign-off evidence may be impossible to produce. The brief should say whether Do's Bash is sandboxed when it runs the live cell. It should also say what happens to the bundle if the cell can't start: is it blocked, or downgraded?
- [x] **The way the seed is delivered departs from every peer the brief tells Do to mirror, and the gated suite can't show that it works.** The peers confine a claude leaf with the literal `("--setting-sources", "project")` (`leaves.py:5436` `_CLAUDE_SCOPE_ARGV`, `families.py:104`) plus a seed placed in the temp cwd's `.claude/`. The brief instead uses `--setting-sources ""`, `--settings <out>/.claude/settings.json` and `--agents <file>`. Every gated cell fakes `_invoke_leaf_resilient`, so they only check that these strings are in the argv. They can't show that the claude CLI: (a) accepts an empty `--setting-sources` value; (b) takes a **file path** for `--agents`. The brief itself screens `--agents <json>` as the user spelling, which suggests the flag takes JSON, not a path; (c) honours a `hooks` block in an agent delivered with `--agents`.
- [x] **The brief calls this "one logical fix", but it is several changes.** Apart from the cwd move and the seed, it includes:
- [x] **Two declared prerequisites are not finished, and the falsifiability base depends on them.** `dependency-state.json` shows #1052 = `PLANNED` and #1053 = `PLANNED`; only #920 is `COMPLETE`. Yet the Falsifiability section says C4 reverts on "the folded base (`main` + #920 + #1052 + #1053, `$PDCA_VERIFY_BASE` in wave 2)". The criterion also leans on behaviour that only #1052 delivers: the `<common>/objects/` grant "which #1052 makes safe" and "the detached lane HEAD its `git commit` relies on". It also leans on #1053 for the `darwin` doctor cell. The ids resolve, but this bundle can't be built or verified until both land. The brief should say it is held until #1052 and #1053 are COMPLETE. There is also a tension around #920. The brief says "#920 (PR #1051, open) … rewrites the same Do launch block", but every line citation is pinned to `main @ 0304352`, which does not include #920. Do will be citing a launch block that #920 has already rewritten.
- [x] **The "stock shape" for the front-matter check is not pinned down, and the brief's own edit changes it.** The stock `builder.md.jinja:10-20` front-matter has YAML comment lines (`:16-18`) inside the `hooks:` block, and it is Jinja-conditional on `ship_merge_guard`. The brief puts "the template's cwd comment (`builder.md.jinja:16-18`)" in scope for rewriting. It also requires a "narrow, fail-closed check of the stock shape" with "no general YAML parser" where "anything it cannot classify refuses". The brief should state whether comments, key order, the folded `description: >-` scalar and whitespace variants count as "stock". Otherwise the green cells ("stock, guard on" and "stock, guard off") will fail on any instance rendered from an older template, or after an operator edits a comment. The fix is to state the accepted shape exactly, for example "the rendered template of this commit, comments ignored", and to add a cell for an older rendering.
- [x] **One stale fact in the template is in the scope list but missing from the reproduction.** `builder.md.jinja:16-18` says "the builder's Bash cwd is the bundle dir (results/issue_<id>/)". But `leaves.py:4117` sets cwd to `cfg.root`, not the bundle. The scope only says to update this comment. The brief should state what the comment must say after the change, so a reviewer can check it rather than accept any edit.
- [x] size backstop — this slice is behaving oversized: patch is 286 KB (threshold 125 KB); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up issue to file: a non-claude `cwd_discovery = true` builder (e.g. a gemini override) is granted only the edited tree, not the bundle, so its prompt's `Read <bundle>/brief.md` may fall outside its workspace (`leaves.py:5730`). Grant the bundle read-only, and assert the grants in `test_builder_sandbox_claude.py:570` (gemini subtest).

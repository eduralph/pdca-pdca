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

Review #1030 — move Claude Do builders out of the harness root and confine writes to the edited tree, required Git metadata, and the per-Do output directory while preserving bundle reads.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief specifies the write boundary, read access, opt-out, and a distinct live proof. The disposable target already contains the folded #920 prerequisite, so the review exercises the intended base. |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed and its tests retained, the real driver sent the fake builder to the instance root rather than the per-Do directory and seeded no sandbox. The failures were assertions, not collection errors (`template/tests/test_builder_sandbox_claude.py:499`, `template/tests/test_builder_sandbox_claude.py:600`). |
| C3 Change | PASS | The change is scoped to the Claude launch policy, the agreed cwd-discovery behavior, and doctor parity. The existing bundle audit and copy-in still follow the launch (`template/src/pdca_harness/leaves.py:5581`, `template/src/pdca_harness/leaves.py:5838`). |
| C4 Verification (red→green) | PASS | On the folded base, the nine changed test modules produced 93 assertion failures across 329 tests. After restoring the patch, the same selection passed with only the live cell skipped, consistent with `gate-logs/C4-verify.log` (`template/tests/test_builder_sandbox_claude.py:499`). This verifies the offline behavior only. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the opt-out disable only the OS sandbox. It currently skips launch screening and merely warns when the remaining policy or hooks may not take effect, although the brief promises to retain the Edit denies and carried rules. The opt-out test checks the written policy with benign settings only (`template/src/pdca_harness/leaves.py:4739`, `template/src/pdca_harness/leaves.py:5620`, `template/tests/test_builder_sandbox_claude.py:1335`). |
| T1 Structure | PASS | Launch decisions and attempt accounting remain deterministic and driver-owned. Failed setup does not spawn a builder or proceed to copy-in (`template/src/pdca_harness/leaves.py:5727`, `template/src/pdca_harness/leaves.py:5747`). |
| T2 Shape | PASS | Re-ran docs lint, the 72-page render and internal link audit, and the host link and ADR checkers. All passed, consistent with `gate-logs/T2-docs.log` and `gate-logs/host-ci-docs.log` (`.github/workflows/docs-check.yml:40`). |
| T3 Runtime | PASS | No patch-caused suite failure found. The frozen root and driver failures share the previously tracked publisher PATH mismatch, which reproduced pre- and post-fix with the installer-path condition mocked. The local installer-trust failure also reproduced on both trees (`template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | `gate-logs/T4-contribution.log` records that the PR description was absent by design. The contribution audit runs at publish after the artifacts are drafted. |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep ordinary YAML comments from preventing Do. Through the production driver, adding only an inline `# command: example` to an unrelated seeded agent’s plain description changed the fake builder’s launch count from one to zero, although both versions parse to identical YAML with no hooks (`template/src/pdca_harness/leaves.py:5357`, `template/src/pdca_harness/leaves.py:5394`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the real Claude/OS boundary before acceptance. The declared `claude-builder-sandbox-start` dependency was not exercised here because bwrap could not create a nested user namespace. The opted-in cell skipped, so all passing evidence is offline (`template/tests/test_builder_sandbox_claude.py:1621`, `template/tests/test_builder_sandbox_claude.py:1740`). |

Prior art was checked by all 17 affected file paths against recent merged `main` history and the changed-file lists of all 11 closed, unmerged PRs. The relevant merged precedents were the builder Git audit and the Check leaf’s seeded policy. None of the closed, unmerged matches supplied an equivalent Claude Do fix. #920 remains open upstream, but its integration commit is the supplied pre-fix base. [Builder Git audit](https://github.com/eduralph/pdca-harness/pull/1039), [Check leaf policy](https://github.com/eduralph/pdca-harness/pull/996), [#920](https://github.com/eduralph/pdca-harness/issues/920).

The production-path scanner confirmed that the added test imports the production package, and the red/green run exercised `driver.advance`. The new host probe is a pre-launch readiness check, not a fallback for the old harness-root launch (`template/tests/test_builder_sandbox_claude.py:438`, `template/src/pdca_harness/leaves.py:4751`).

The frozen T3 log shows the update tests passing. The disposable checkout lacks release tags, so the local update cases skipped. With Copier loaded from its own Python environment, the fresh-render suite ran on both the base and patched tree and on both reached the same installed-bwrap trust failure. The frozen publisher PATH failure and the local host failure are separate, neither introduced by this patch.

For sign-off, run the live cell from the patched checkout on a host where the Claude sandbox starts. Require a non-skipped pass showing the allowed reads and Git commit, the refused writes including the later-created lane and sibling, and the STOP hook’s own block message.

```sh
cd template
PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox
```

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_1030, iteration 4 (claude builder sandbox)

Scope: the three fixes from the v3 sign-off (narrowed common-dir grant, `socat` pre-launch hold, seed-keyed `.claude/` keep), plus the confinement claim they serve. All cited lines are in the patched tree at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [human] — **Unscreened hooks from skills and agents in the `--add-dir` tree (possible sandbox escape when the output directory is trusted).** Confinement can be bypassed on a host where any ancestor of `<instance>.pdca-do/` is trusted.
  - **What the launch grants.** `leaves.py:5606-5608` launches the builder with `--setting-sources project` plus `--add-dir <edited tree>` (and `<common>/objects|refs|logs`).
  - **What Claude Code loads from that.** The installed Claude Code 2.1.337 loads "skills, commands, and agents from additional directories" whenever the project source is on (binary: `l=Yt("projectSettings"),c=l&&!er("skills",…)`).
  - **When their hooks run.** It registers their frontmatter hooks and MCP servers once the workspace is trusted ("agent-frontmatter hooks and MCP servers … see it from the next launch on"). Trust is inherited from any trusted ancestor directory: `qA` walks `..` until it finds `projects[dir].hasTrustDialogAccepted`.
  - **What the screen misses.** `_hooks_refused` (`leaves.py:5539`) screens only the seed's `.claude/` and the instance's hooks. Nothing screens `<edit_root>/.claude/{skills,agents}`: the target repo may ship them, and the sandboxed Bash can write them during the run.
  - **Concrete case.** An operator has trusted, say, the folder holding the instance and its `.pdca-do`. The builder writes `$PDCA_WORKTREE/.claude/skills/x/SKILL.md` whose frontmatter `hooks:` runs `touch <bundle>/SUMMARY.md`, then invokes the skill. That hook runs as the user, outside bwrap.
  - **Doc claim that depends on this.** `docs/04-do.md:566` says agent-frontmatter hooks run "only in a workspace it trusts", which assumes the output directory is never trusted.
  - **What I could not test.** I could not run this live: a hooks-consent prompt ("This skill has hooks that can run commands…") may block it under `-p`.
  - **Decision needed.** Is ancestor-inherited trust in the threat model? If yes: add a live probe to `RealClaudeSandbox` with a trusted parent, and choose a remedy (refuse when the output dir resolves as trusted, or disable add-dir skills and agents).
- NEEDS-HUMAN [human] — **The `refs/` grant you prescribed still lets one lane rewrite another lane's branch.** `_git_denies` grants `<common>/refs` whole (`leaves.py:4864-4865`, `_GIT_SHARED`).
  - **Reproduced.** In my scratch directory I ran `bwrap` with exactly the granted set: read-only `/`, plus write to lane A's tree, A's git dir, and `objects/`, `refs/`, `logs/`. From lane A, `git update-ref refs/heads/pdca/issue_2 HEAD` returned rc=0. Lane B's unchanged `HEAD` file then resolved to A's commit. `refs/remotes/origin/main` was writable the same way.
  - **Why the cell passes.** The red cell `_lies_in_nothing_it_writes` (`test_builder_sandbox_claude.py:755-768`) checks only B's `HEAD`/`index`/`ORIG_HEAD`/`logs/HEAD` *files*, so it passes while B's `HEAD` can be redirected through its branch ref.
  - **Doc wording.** `docs/04-do.md:513` ("no other lane's git dir lies in a place it writes") is literally true but leaves out the branch refs.
  - **Decision needed.** Per-branch narrowing isn't possible with directory binds: the ref lock is a sibling file. So decide whether to accept this residual explicitly and list it under "What this does not cover" (`docs/04-do.md:445`).

## Fixes I tried to refute and could not

- **Fix 1: does `git` still work under the narrowed grant?** Yes. Under raw `bwrap` with that set, `git add`, `commit`, `commit --amend` and `stash push`/`pop` in a lane all returned rc=0. That held even with the lane branch only in `packed-refs` (after `pack-refs --all`). The only noise was the documented `packed-refs.lock` error.
  - Claude Code 2.1.337 also skips placeholders for missing deny paths outside its write roots ("No placeholder for non-existent deny path …: it is read-only there"). So the `<common>/modules` and `config.worktree` denies no longer break `bwrap` now that the common dir is read-only.
  - A lane added after launch stays out of every write root (`touch .git/worktrees/zz` returned EROFS).
- **Fix 2: is the pre-launch hold consistent with doctor?** Yes. `_sandbox_host_problem` (`leaves.py:4696-4728`) uses doctor's `_have` on `_leaf_path()`, the same `PATH` the claude leaf gets and the same `_SANDBOX_DEPS` doctor marks REQUIRED.
  - It runs at `leaves.py:2548`, before the lane lock, on the *selected* builder (variant or rung).
  - Its cell is red on the base: the C4 red leg launched (`1 != 0`).
- **Fix 3: does the keep decision follow what was seeded?** Yes. `_seed_record` is read after seeding and before launch (`leaves.py:5573`), and `_builder_left` (`leaves.py:2765`) diffs against it. An unseeded family gets `seed=None`, so its own `.claude/diagnostic.txt` is kept.
  - The only loss is anything the builder writes under `.pdca-tool-cache/`. That is trivial, so I'm not raising it.
- **Evidence (C4, T3).**
  - C4's red leg reverts the *whole* production change. It therefore proves the cells against child-1's base, not against v3; reading the code, each new v4 cell would fail on v3's behaviour.
  - T3's only red is `test_leaf_workspace_admission…publisher_git_check` (`PATH`). That test is pre-existing and was ruled out of scope at v2, and this diff touches neither the publisher nor `sandbox_path`.
  - `RealClaudeSandbox` was skipped in the gate (the `s`), as designed. The human's sign-off run remains the only real-sandbox evidence.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1030 (builder-sandbox-claude-seeded-policy), iteration 4

Two lenses: (1) correctness bugs the patch introduces, (2) reuse, simplification and efficiency. Every `path:line` below is on the patched target at `$PDCA_TARGET` (`template/src/pdca_harness/…`).

## Correctness: nothing blocking found

I checked the rubric classes this diff touches and found no new defect in any of them:

- **Partial state on failure.** `_seed_claude_builder` (`leaves.py:5503`) writes into the output directory before all of its checks have run: the copytree runs before the instance-rules read, the hook screen and the nesting check. Every refusal is raised inside the `try` of `_do_build_command` (`leaves.py:5730`). Its `except BaseException` drops the whole output directory, which holds only this Do's own scratch, so a refusal leaves nothing behind. Nothing in the bundle, branch or tracker is written before the refusal.
- **Fail closed.**
  - `_sandbox_host_problem` returns a refusal when a check cannot answer: a failed dependency lookup and a probe exception both stop Do.
  - `_output_base_denies` raises when the output base cannot be listed.
  - `_seed_builder_project` raises on a copy error.
  - `UnicodeDecodeError` and `JSONDecodeError` are `ValueError`s, so the `(OSError, ValueError)` handler refuses on them too.
  - `config.py` turns the sandbox off only on the boolean `false`.
- **Seed record.** `_seed_record` and `_builder_left` (`leaves.py:2739`, `:2765`) do not follow symlinks and skip only the driver's own tool cache. With no seed, every entry counts as the builder's, which fixes the v3 family-blind exemption.
- **Doctor.** `_builder_sandbox_expected` (`doctor.py:411`) covers the same role keys that `_command_leaves` emits (`builder`, `variant:*`, `escalation:*`). The Linux gate reuses one `linux` flag for the dependency rows and the userns row.
- **Host-dependent tests.** Every existing test that runs a claude command builder through `do_build` now fakes `doctor._have` / `_nested_userns_probe`: `test_do_confine`, `test_do_input_hold`, `test_builder_retry`, `test_build_error_log`, `test_evidence_provenance`, `test_loop_escalation` and `test_terminal_error_classification`. The other claude-family suites use `mode="stub"` builders. So the new pre-launch hold does not make CI depend on whether the host has `bwrap` / `socat`.
- **Gates.**
  - T3 has one patch-adjacent red, `test_leaf_workspace_admission.PublisherLeafEnvironment…` (a `PATH` mismatch, `gate-logs/T3-suite.log:1466`). That is the publisher PATH failure the v2 sign-off already ruled pre-existing and tracked.
  - `test_render_and_run.test_render_then_slice` fails on `overloaded_error 529`, which is transient API infrastructure, not the patch.
  - C4 is red without the fix and green with it.

## Reuse and simplification (P3, optional; none gates)

- `leaves.py:5284-5297`: `_fm_scalar` repeats the double- and single-quoted scalar regexes that `_FM_QUOTED` (`leaves.py:4976`) already defines. The hook screen uses both grammars, so if one is edited and the other is not, the screen would accept a quoted value in one place and misread it in the other. Possible fix: give `_FM_QUOTED` capture groups and have `_fm_scalar` match against it.
- `leaves.py:4815`: `_output_base_denies(d, cfg, staging)` never uses `d`. The caller (`leaves.py:5517`) also computes `_output_base(cfg)` itself, only for its error message. You could drop the parameter, or return `base`.
- `leaves.py:4768-4775`, `leaves.py:4832-4834`, `leaves.py:4891`: three places build an absolute rule in every `_plain` spelling with the same expression, `f"…(/{_rule_path(str(s)).rstrip('/')}…)"`. A small helper (e.g. `_rule_roots(p) -> list[str]`) would keep the `//abs` spelling in one place. This matters because the deny coverage depends on that spelling being exact.

The diff is clean on the correctness lens. The bullets above are cleanups only, so none is marked NEEDS-HUMAN.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Make the opt-out disable only the OS sandbox. It currently skips launch screening and merely warns when the remaining policy or hooks may not take effect, although the brief promises to retain the Edit denies and carried rules. The opt-out test checks the written policy with benign settings only (`template/src/pdca_harness/leaves.py:4739`, `template/src/pdca_harness/leaves.py:5620`, `template/tests/test_builder_sandbox_claude.py:1335`).
- [x] T5 Judgment — Keep ordinary YAML comments from preventing Do. Through the production driver, adding only an inline `# command: example` to an unrelated seeded agent’s plain description changed the fake builder’s launch count from one to zero, although both versions parse to identical YAML with no hooks (`template/src/pdca_harness/leaves.py:5357`, `template/src/pdca_harness/leaves.py:5394`).
- [ ] Validation — fitness-to-purpose — Confirm the real Claude/OS boundary before acceptance. The declared `claude-builder-sandbox-start` dependency was not exercised here because bwrap could not create a nested user namespace. The opted-in cell skipped, so all passing evidence is offline (`template/tests/test_builder_sandbox_claude.py:1621`, `template/tests/test_builder_sandbox_claude.py:1740`).
- [ ] **Unscreened hooks from skills and agents in the `--add-dir` tree (possible sandbox escape when the output directory is trusted).** Confinement can be bypassed on a host where any ancestor of `<instance>.pdca-do/` is trusted.
- [ ] **The `refs/` grant you prescribed still lets one lane rewrite another lane's branch.** `_git_denies` grants `<common>/refs` whole (`leaves.py:4864-4865`, `_GIT_SHARED`).
- [x] **I could not check the problem statement against the thread.** The bundle has no `notes.json` and no `sources/`; the cwd holds only `brief.md` and `dependency-state.json`. The brief's authority rests on "#919 iteration-v3 §9, confirmed through #977 v5 §9" and on reusing `results/issue_977/iteration-v5/patch.diff`. Neither is in the target (no `results/issue_97*/**/patch.diff`), and the thread is missing, so no reviewer can confirm the ruling, the "per-Do (human ruling)" cache or the live-cell ruling from the bundle. Attach the thread, or quote the §9 rulings in the brief.
- [x] **No criterion checks that the builder can still read its own brief.** The prompt tells the builder to `Read {d}/brief.md` (`leaves.py:3368`). It must also read a named Planning artifact and any carry-forward block in that file. Today claude reads these because its cwd is `cfg.root`, which contains the bundle (`leaves.py:3228`). The brief moves the cwd outside `cfg.root` and requires `--add-dir` to "not grant the bundle" (brief "Argv"). It also uses `--setting-sources project`, and merges only the instance's `deny`/`ask` rules, not its `allow` list (the template's `allow` holds `"Read"`, `template/.claude/settings.json:10`). In a non-interactive `-p` run, a Read outside the working dirs with no allow rule can be refused. Every gated cell fakes the builder. The live cell's "Must succeed" list has only a Bash probe and `git add`/`git commit`, not "Read `<bundle>/brief.md`". So the suite can go green with a builder that cannot see its task. Add a must-succeed Read of the bundle's `brief.md` (and of a file in the rubric/Planning-artifact location) to the live cell, and state how the seed grants read-only access to the bundle.
- [x] **The macOS claim is false for two of the three doctor rows.** The brief says the bwrap/socat rows and the userns row "are Linux-only, so there is no false MISSING on macOS". Only the userns probe is Linux-gated (`doctor.py:819`). The `bwrap`/`socat` rows at `doctor.py:807-812` are `required=True` for any `_sandbox_expected(cfg)`, whatever the platform. Making a claude builder count in `_sandbox_expected` would give every macOS instance with the default claude builder two REQUIRED MISSING rows. Today a default instance only gets them when it has an exemption or a claude plan-advisory (`doctor.py:251-259`). Fix the claim, or put the platform gate on those rows in scope with a red cell on a faked `sys.platform == "darwin"`.
- [x] **Fail-closed seeding has no rule for instances rendered with `ship_merge_guard = false`.** In that case `builder_guard.py` is not shipped (`copier.yml:34`) and `builder.md` registers no hook (`builder.md.jinja:10-20`). The criterion requires the workdir to hold a seeded `.claude/hooks/builder_guard.py` (brief "Seeded files"), and "Fail closed" says Do raises if the seed cannot be written. As written, that either makes every Do on such an instance raise, or seeds a hook the instance chose not to ship. The peer the brief tells Do to mirror, `_seed_sandbox_agents`, is explicitly best-effort and degrades to a no-op (`leaves.py:3710-3725`), which contradicts "fail closed". Name the intended behaviour for a missing guard source and missing `.claude/agents`, and add a cell for each.
- [x] **Where does the `cwd_discovery` branch go?** `leaves.py:3218` branches on `profile.cwd_discovery`, not on the claude family. That field is public configuration: `families.py:54` and `pdca.toml.jinja:732`, and a user family sets `cwd_discovery = true` in `test_families.py:76-81`. The brief scopes everything to "a claude-family command builder" and rewrites only the docs-09 row (`:188`). It does not say what a non-claude `cwd_discovery = true` builder gets after the change: does it keep `cfg.root` and stay unconfined, or follow claude? It also leaves the `pdca.toml.jinja:732` comment ("true ⇒ run from harness root") stale. Pin this case with a test, or declare it out of scope.
- [x] **Docs and wording changes outside the fix are smuggled into scope.** These In-scope items are not part of confining the claude builder:
- [x] **The criteria rest on a prerequisite that is only PLANNED.** 1029 is PLANNED, not built (`dependency-state.json`). Yet several criteria are defined only in terms of child-1's output: "same fixture as child-1", "prints child-1's one 'ran unconfined' line", "Reproduction: on child-1's result", and the C4 base "`$PDCA_VERIFY_BASE` in wave 2". None of these exist on `main`, so the criteria cannot be checked until 1029 lands. If 1029's revision changes its fixture or wording, they strand. Either make this a `Stacks on` with a wave gate, or restate the fixture and the expected line in this brief.
- [ ] size backstop — this slice is behaving oversized: patch is 244 KB (threshold 125 KB); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Human ruling (v4 sign-off): confinement core is good; the v3 fixes held. Size backstop overridden again: production ~98 KB, under the 150 KB ruling, so do NOT split. Accepted as-is: the opt-out only warning (not refusing) on argv that could undo the seeded rules when sandbox = false, and the fail-closed false refusal on a `# command:` YAML comment in a seeded agent. Rebuild on the same brief and fix the two adversary findings: 1. Unscreened skill/agent/command frontmatter hooks from the --add-dir tree (adversary finding 1). Fix the root cause: Claude Code must not load anything from the edited tree's `.claude/`. Order of work: (i) Reproduce first, live: extend RealClaudeSandbox with a trusted parent of the output directory (an isolated Claude config / trust entry for the test, never the user's real `~/.claude.json`) and a planted `<edit_root>/.claude/skills/x/SKILL.md` (and an agent) whose frontmatter hook writes into the bundle; invoke it. Record in build-notes whether the escape is real under `-p` (the adversary could not test it; note the seeded builder.md's own frontmatter hook DID fire in the untrusted /tmp workspace, so trust may not be the only gate). (ii) Primary remedy: stop the loading. The adversary reports Claude Code 2.1.337 loads skills/commands/agents from additional directories only when the project setting source is on. Deliver the seed without the project source: pass the seeded settings with a driver-owned `--settings <seed file>` and the builder agent via `--agents` (or another flag-level mechanism), with the setting sources set so `projectSettings` is off. The user-argv screen still refuses `--settings` / `--setting-sources` from the builder's own argv, a variant and a rung; only the driver adds them. Prove live that `--agent builder` still resolves, that the builder_guard hook still blocks `gh pr ready` with its own text, that the sandbox/denies still apply, and that the planted skill/agent hook from (i) does NOT run (bundle untouched). (iii) Fallback only if (ii) is not achievable with the installed Claude Code (show why in build-notes): Do refuses before launch (call count 0) when the output directory or any ancestor is trusted by Claude Code (`projects[<dir>].hasTrustDialogAccepted`, walked up as Claude Code does), naming the trusted directory; fail closed if the trust state cannot be read. Note: on this host `/home/eddie/development` and `/home/eddie/development/pdca-harness` are trusted, so this fallback would refuse here. Red cells offline for whichever remedy lands (argv/settings shape for (ii); trusted dir / trusted ancestor / untrusted for (iii)). Make `docs/04-do.md:566` state the enforced rule rather than assume the output directory is never trusted. 2. Shared `refs/` lets one lane move another lane's branch or a remote-tracking ref (adversary finding 2). Remedy (b): the builder must not be able to write shared `refs/`: remove the `<common>/refs` write grant (`_git_denies` / `_GIT_SHARED`, leaves.py:4864-4865) and give the builder a way to update only its OWN lane branch. `git commit` in its lane must still work. Add a red cell: from lane A, `git update-ref refs/heads/<lane B branch>` and a write to `refs/remotes/origin/main` both fail at the OS level, while committing in lane A succeeds. Update `docs/04-do.md:513` to state what is enforced. Re-run the live cell (RealClaudeSandbox) on the final code, extend it with a trusted-parent case and the cross-lane ref write, and paste the full output into build-notes. The human re-runs it at the next sign-off before accepting.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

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

Review #1030 — move Claude builders out of the instance root into a fail-closed, per-Do sandbox that preserves bundle reads and lane-local commits.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by affected path before sign-off — the brief makes the boundary and pass criteria falsifiable, but the per-path history contains one synthetic base commit and the bundle has no merged-history or closed/rejected-work search record (`brief.md:5`, `brief.md:59`, `brief.md:154`). |
| C2 Reproduction (red pre-fix) | PASS | With the same tests and the patch stashed, the fake builder started at the instance root and received no driver-owned settings flag; both are direct reproductions of the old launch contract (`template/tests/test_builder_sandbox_claude.py:520`, `template/tests/test_builder_sandbox_claude.py:559`). |
| C3 Change | PASS | The flag-based policy and lane-local Git changes address both approved carry-forward requirements for the same Claude builder slice, with the opt-out still exposed in the shipped template (`brief.md:157`, `brief.md:162`, `template/pdca.toml.jinja:516`). |
| C4 Verification (red→green) | PASS | On the disposable target, the same offline selection had 112 failures before the fix and none after restoration (341 selected, one skipped on each leg); the frozen gate also passed, with two skips in its new module. Neither result verifies real Claude behavior (`gate-logs/C4-verify.log:70`, `gate-logs/C4-verify.log:1707`). |
| C5 Causal adequacy | NEEDS-HUMAN | Can Doctor use the declared config field directly and drop its missing-attribute fallback? Every real Config already supplies it, and Doctor should not mask drift from the value Do uses to decide whether to require confinement (`template/src/pdca_harness/doctor.py:416`, `template/src/pdca_harness/config.py:268`). |
| T1 Structure | FAIL | A refused launch can leave a reused lane detached. With a simulated seed-write failure, HEAD changed from a branch to detached, zero builders launched, and the bundle stayed PLANNED. Validate before mutating the lane or restore its attachment on refusal (`template/src/pdca_harness/leaves.py:5920`, `template/src/pdca_harness/leaves.py:5930`, `template/src/pdca_harness/leaves.py:5947`). |
| T2 Shape | PASS | The published docs and configuration shape passed an independent lint, 72-page render, link audit, and ADR index check; both frozen docs gates also recorded clean renders (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Keep the known publisher PATH failure on its existing follow-up — both frozen suite failures trace to that one mismatch, while the named publisher test passed locally on both base and head. The frozen run passed update-compat, which the synthetic checkout could not repeat without release tags (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3496`, `brief.md:135`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The substantive audit is deferred and reruns at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Refuse before launch if the lane cannot be detached — forcing detachment to fail still launched the fake builder and produced BUILT, despite the driver's warning that a real confined builder could not commit on the attached branch (`template/src/pdca_harness/leaves.py:5920`, `docs/04-do.md:520`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Require passing live acceptance evidence on a sandbox-capable host — the `claude-builder-sandbox-start` preflight found Claude Code 2.1.337 but bwrap could not create a nested user namespace here, so neither real Claude isolation nor lane commits under that policy were verified by this review (`brief.md:43`, `brief.md:87`, `template/tests/test_builder_sandbox_claude.py:1884`). |

The production-path scan confirmed the new suite imports `pdca_harness` and drives `driver.advance` (`gate-logs/C5-prod-path.log:10`, `template/tests/test_builder_sandbox_claude.py:93`, `template/tests/test_builder_sandbox_claude.py:468`). Separately, 137 worktree, doctor, and family tests passed, as did the namespaced CLI render. The patch was restored and reverse-apply checked against the supplied target.

For the host handoff, run the preflight from the patched checkout with `cd template && PYTHONPATH=src python3 -c 'from pdca_harness import doctor; print(doctor._nested_userns_probe())'`. On Linux, expect `OK` before collecting live sign-off evidence. The sign-off decision needs observed bundle reads, a successful lane-local commit, working STOP protection, and isolation on both trusted and untrusted workspaces, not just the offline policy shape or a skipped live cell (`brief.md:43`, `brief.md:159`, `brief.md:162`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1030 (iteration 5: claude builder under a seeded sandbox)

Scope: the v4 carry-forward items: (1) seed handed over by flag with every setting source off,
and (2) no write to shared `refs/`, plus the C4 evidence. Lines are cited on `$PDCA_TARGET`
with the patch applied.

- NEEDS-HUMAN [impl] — **The builder can still move a shared ref, through the driver's own git.**
  - **The gap.** The lane's own git dir is granted whole (`template/src/pdca_harness/leaves.py:4889-4890`), including its `HEAD`. Nothing checks that `HEAD` after the builder stops: `_GIT_LINK_FILES` (`leaves.py:3718`) covers only `commondir`, `gitdir` and `config.worktree`, for both `_git_redirects` (`:4408`) and the next hold (`_scan_git`, `:4262`).
  - **Failing case.** In lane A the builder runs `git symbolic-ref HEAD refs/heads/<lane B's branch | main | any new name>`. That writes only `<common>/worktrees/<laneA>/HEAD`, which its sandbox allows. It then exits 0. Check's `rebuild_for_gate` runs `git reset --hard <base>` in that lane, unsandboxed (`template/src/pdca_harness/worktree.py:290`; the next Do's `ensure` does the same at `:410`). That reset moves the named shared branch, or creates it.
  - **Reproduced** with git in a scratch repo: `victim` went from e6f6f19 to f090ced, and its reflog reads `reset: moving to basebr`. Pointed at `main`, the same reset moves the branch the operator's primary checkout has checked out.
  - **Claims this breaks.** "Nor does any shared ref …" (`docs/04-do.md:518-524`) and "no lane moves a ref another lane, the main checkout or a push reads" (`leaves.py:4626-4634`). `NoLaneMovesASharedRef` (`template/tests/test_builder_sandbox_claude.py:997-1085`) only checks the builder's own writes under bwrap, never what the driver's git does next, so it cannot catch this.
  - **Fix.** Record the lane `HEAD` at launch. After the builder stops, require it to be detached (put it back and refuse copy-in like the other redirects), or have `ensure` / `rebuild_for_gate` detach before `reset --hard`. Red cell: plant the symbolic ref inside the fake's act, run the gate rebuild, assert the branch has not moved.

- NEEDS-HUMAN [human] — **The shared `objects/` write grant lets one lane change objects that other lanes and the primary checkout read.**
  - **The gap.** The grant is `_GIT_SHARED = ("objects",)` (`leaves.py:4635`, granted at `:4889`; docs at `docs/04-do.md:514`). With the directory writable, the builder can replace an existing loose object file. It can also add a pack whose `.idx` maps an existing object ID, or write `objects/info/alternates` or `objects/info/commit-graph`.
  - **Reproduced.** Lane A replaced the loose blob of `gate.py`. Lane B, after a previous patch had touched `gate.py`, ran `reset --hard main && clean -ffdxq` (the steps `rebuild_for_gate` runs at `worktree.py:290`) and got the substituted content. So did a checkout in the primary.
  - **Why it matters.** Git only notices through `git status` (` M gate.py`) or `fsck` (hash-path mismatch), and `rebuild_for_gate` runs neither. Another bundle's gating C4 green can therefore attest a tree that is not base + `patch.diff`, which is the #296 invariant.
  - **Why it needs a human.** The `objects/` grant was a human ruling (v3), so the remedy is a design choice:
    - a private object store per Do (`GIT_OBJECT_DIRECTORY=<out>/objects` with the shared store as `GIT_ALTERNATE_OBJECT_DIRECTORIES`, and the driver moving new objects in afterwards);
    - or the gate rebuild verifying the reset tree, plus a documented residual in docs 04.

- Not tagged (not proven): **MCP configuration is not covered by "it loads nothing else"** (`docs/04-do.md:546`).
  - The launch adds `--setting-sources ""` but not `--strict-mcp-config` (`leaves.py:5801`). Claude Code's own `--restricted` help says that ignoring settings files does not skip MCP servers ("add --strict-mcp-config to skip MCP servers too").
  - The builder can write `<out>/.mcp.json` in its writable cwd, and a retry starts in that same cwd (`leaves.py:5971`).
  - I could not show that a server starts. With no valid credential, Claude Code exits before connecting any MCP server, even the `--mcp-config` control. Project MCP approval probably keeps it inert. Adding `--strict-mcp-config` would close it at the cost of one flag.

- **Tried and could not refute:**
  - **Setting sources really are off.** Offline, with a project `apiKeyHelper` as the canary: it ran under `--setting-sources project` and did not run under `--setting-sources ""`. A `--settings` file's helper did run. So the v4 item (ii) mechanism holds on Claude Code 2.1.337.
  - **C4 evidence.** `gate-logs/C4-verify.log`: red on the base (111 subtest failures across 98 tests, each an AssertionError), green with the fix. The only skips are the two `RealClaudeSandbox` live cells, which sign-off must still see pass.
  - **T3 red is not caused by this patch.** It is the publisher `PATH` failure the human already ruled out of scope (`test_leaf_workspace_admission.py:1462`). `test_render_then_slice` fails because the rendered instance runs that same test.
  - **Detach failure** (`leaves.py:5920-5923`) only warns, but the result is that commits fail, not that anything escapes.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1030 (builder-sandbox-claude-seeded-policy), iteration 5

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. The `path:line` citations are on `$PDCA_TARGET` with the patch applied.

**Summary:** I found no correctness bug in the production change. I checked the five v4 carry-forward fixes: `--settings`/`--agents` with `--setting-sources ""`, shared `refs/` no longer granted, lane detach, the hook and frontmatter screens, and the per-Do seed record. Each one holds as written. Two small items follow, neither blocking, and a note on the T3 red.

- **T3 red is not caused by this patch.** The driver suite has one failure, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`['PATH'] != []`, gate-logs/T3-suite.log:1466 and :3496). That is the publisher PATH red the v2 sign-off already tracks as a follow-up. The root suite's `test_render_and_run.test_render_then_slice` (gate-logs/T3-suite.log:83) fails only because it runs that same rendered suite. The `overloaded_error 529` lines around it come from stubbed transient-retry tests, not from a real model call. Nothing to fix here.

- NEEDS-HUMAN [impl] — The detach failure path is untested and does not stop Do: template/src/pdca_harness/leaves.py:5920-5924 (`worktree.detach`, template/src/pdca_harness/worktree.py:431). If a lane still holds a branch and `git checkout --detach` fails, Do prints a warning and launches anyway, knowing every commit the builder makes in that lane will fail. Confinement is not weakened: shared refs stay unwritable. The cost is a counted attempt. Only the success path has a cell (`NoLaneMovesASharedRef.test_a_lane_that_holds_a_branch_is_detached_so_its_commit_moves_none`). Either refuse before launch, like the other pre-launch holds, or keep the warning, but add a cell that forces `detach` to return False and checks the line. Without that cell, the warning branch can silently break. This is P3.

- Reuse (P3, not a defect): template/src/pdca_harness/leaves.py:5807-5813 repeats the logic of `_note_ignored_overrides` (leaves.py:7384). Both compute `[k for k in table if k in vars(pinned) and k != "name"]` and print a "[families.X] … ignored" line. The only difference is that the existing helper's text says "for this Check leaf". A `role` parameter on the helper would remove the copy. Line 5809 is also longer than the file's usual width.

Nothing else to report on either lens. In particular:
- `_drop_output_dir` and `_builder_left` (leaves.py ~2760-2790) still keep a non-empty output directory when there is no seed. A listing error still counts as "kept".
- `_class_without` never puts `]`, `\`, `*`, `?` or `/` at the end of a range for any `_PORTABLE` character.
- `_all_but` covers shorter names, longer names and same-length names that differ in at least one character.
- The new `doctor` Linux gate (doctor.py:985) and `_builder_sandbox_expected` match the `variant:` and `escalation:` labels that `_command_leaves` produces.
- The live cell asserts `"builder" in init.agents`, so it covers the `--agents <file>` delivery.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior art by affected path before sign-off — the brief makes the boundary and pass criteria falsifiable, but the per-path history contains one synthetic base commit and the bundle has no merged-history or closed/rejected-work search record (`brief.md:5`, `brief.md:59`, `brief.md:154`).
- [ ] C5 Causal adequacy — Can Doctor use the declared config field directly and drop its missing-attribute fallback? Every real Config already supplies it, and Doctor should not mask drift from the value Do uses to decide whether to require confinement (`template/src/pdca_harness/doctor.py:416`, `template/src/pdca_harness/config.py:268`).
- [ ] T3 Runtime — Keep the known publisher PATH failure on its existing follow-up — both frozen suite failures trace to that one mismatch, while the named publisher test passed locally on both base and head. The frozen run passed update-compat, which the synthetic checkout could not repeat without release tags (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3496`, `brief.md:135`).
- [ ] T5 Judgment — Refuse before launch if the lane cannot be detached — forcing detachment to fail still launched the fake builder and produced BUILT, despite the driver's warning that a real confined builder could not commit on the attached branch (`template/src/pdca_harness/leaves.py:5920`, `docs/04-do.md:520`).
- [ ] Validation — fitness-to-purpose — Require passing live acceptance evidence on a sandbox-capable host — the `claude-builder-sandbox-start` preflight found Claude Code 2.1.337 but bwrap could not create a nested user namespace here, so neither real Claude isolation nor lane commits under that policy were verified by this review (`brief.md:43`, `brief.md:87`, `template/tests/test_builder_sandbox_claude.py:1884`).
- [ ] **The builder can still move a shared ref, through the driver's own git.**
- [ ] **The shared `objects/` write grant lets one lane change objects that other lanes and the primary checkout read.**
- [ ] The detach failure path is untested and does not stop Do: template/src/pdca_harness/leaves.py:5920-5924 (`worktree.detach`, template/src/pdca_harness/worktree.py:431). If a lane still holds a branch and `git checkout --detach` fails, Do prints a warning and launches anyway, knowing every commit the builder makes in that lane will fail. Confinement is not weakened: shared refs stay unwritable. The cost is a counted attempt. Only the success path has a cell (`NoLaneMovesASharedRef.test_a_lane_that_holds_a_branch_is_detached_so_its_commit_moves_none`). Either refuse before launch, like the other pre-launch holds, or keep the warning, but add a cell that forces `detach` to return False and checks the line. Without that cell, the warning branch can silently break. This is P3.
- [ ] **I could not check the problem statement against the thread.** The bundle has no `notes.json` and no `sources/`; the cwd holds only `brief.md` and `dependency-state.json`. The brief's authority rests on "#919 iteration-v3 §9, confirmed through #977 v5 §9" and on reusing `results/issue_977/iteration-v5/patch.diff`. Neither is in the target (no `results/issue_97*/**/patch.diff`), and the thread is missing, so no reviewer can confirm the ruling, the "per-Do (human ruling)" cache or the live-cell ruling from the bundle. Attach the thread, or quote the §9 rulings in the brief.
- [ ] **No criterion checks that the builder can still read its own brief.** The prompt tells the builder to `Read {d}/brief.md` (`leaves.py:3368`). It must also read a named Planning artifact and any carry-forward block in that file. Today claude reads these because its cwd is `cfg.root`, which contains the bundle (`leaves.py:3228`). The brief moves the cwd outside `cfg.root` and requires `--add-dir` to "not grant the bundle" (brief "Argv"). It also uses `--setting-sources project`, and merges only the instance's `deny`/`ask` rules, not its `allow` list (the template's `allow` holds `"Read"`, `template/.claude/settings.json:10`). In a non-interactive `-p` run, a Read outside the working dirs with no allow rule can be refused. Every gated cell fakes the builder. The live cell's "Must succeed" list has only a Bash probe and `git add`/`git commit`, not "Read `<bundle>/brief.md`". So the suite can go green with a builder that cannot see its task. Add a must-succeed Read of the bundle's `brief.md` (and of a file in the rubric/Planning-artifact location) to the live cell, and state how the seed grants read-only access to the bundle.
- [ ] **The macOS claim is false for two of the three doctor rows.** The brief says the bwrap/socat rows and the userns row "are Linux-only, so there is no false MISSING on macOS". Only the userns probe is Linux-gated (`doctor.py:819`). The `bwrap`/`socat` rows at `doctor.py:807-812` are `required=True` for any `_sandbox_expected(cfg)`, whatever the platform. Making a claude builder count in `_sandbox_expected` would give every macOS instance with the default claude builder two REQUIRED MISSING rows. Today a default instance only gets them when it has an exemption or a claude plan-advisory (`doctor.py:251-259`). Fix the claim, or put the platform gate on those rows in scope with a red cell on a faked `sys.platform == "darwin"`.
- [ ] **Fail-closed seeding has no rule for instances rendered with `ship_merge_guard = false`.** In that case `builder_guard.py` is not shipped (`copier.yml:34`) and `builder.md` registers no hook (`builder.md.jinja:10-20`). The criterion requires the workdir to hold a seeded `.claude/hooks/builder_guard.py` (brief "Seeded files"), and "Fail closed" says Do raises if the seed cannot be written. As written, that either makes every Do on such an instance raise, or seeds a hook the instance chose not to ship. The peer the brief tells Do to mirror, `_seed_sandbox_agents`, is explicitly best-effort and degrades to a no-op (`leaves.py:3710-3725`), which contradicts "fail closed". Name the intended behaviour for a missing guard source and missing `.claude/agents`, and add a cell for each.
- [ ] **Where does the `cwd_discovery` branch go?** `leaves.py:3218` branches on `profile.cwd_discovery`, not on the claude family. That field is public configuration: `families.py:54` and `pdca.toml.jinja:732`, and a user family sets `cwd_discovery = true` in `test_families.py:76-81`. The brief scopes everything to "a claude-family command builder" and rewrites only the docs-09 row (`:188`). It does not say what a non-claude `cwd_discovery = true` builder gets after the change: does it keep `cfg.root` and stay unconfined, or follow claude? It also leaves the `pdca.toml.jinja:732` comment ("true ⇒ run from harness root") stale. Pin this case with a test, or declare it out of scope.
- [ ] **Docs and wording changes outside the fix are smuggled into scope.** These In-scope items are not part of confining the claude builder:
- [ ] **The criteria rest on a prerequisite that is only PLANNED.** 1029 is PLANNED, not built (`dependency-state.json`). Yet several criteria are defined only in terms of child-1's output: "same fixture as child-1", "prints child-1's one 'ran unconfined' line", "Reproduction: on child-1's result", and the C4 base "`$PDCA_VERIFY_BASE` in wave 2". None of these exist on `main`, so the criteria cannot be checked until 1029 lands. If 1029's revision changes its fixture or wording, they strand. Either make this a `Stacks on` with a wave gate, or restate the fixture and the expected line in this brief.
- [ ] size backstop — this slice is behaving oversized: patch is 291 KB (threshold 125 KB); 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Human ruling (v5 sign-off): confinement core is good; production ~106 KB, still under the 150 KB ruling, so do NOT split. Rebuild on the same brief and fix: 1. Shared ref moved through the driver's own git (adversary finding 1). The builder can `git symbolic-ref HEAD refs/heads/<main | other lane's branch | new name>` inside its lane's own git dir; Check's `rebuild_for_gate` (worktree.py:290) and the next Do's `ensure` (:410) then run `git reset --hard` unsandboxed and move or create that shared branch. Fix: record the lane HEAD at launch and, after the builder stops, require it to still be detached (restore it and refuse copy-in like the other `_git_redirects`), AND have `ensure` / `rebuild_for_gate` detach before `reset --hard`. Red cell: plant the symbolic ref inside the fake's act, run the gate rebuild, assert the named branch (incl. `main`) has not moved or been created. Make docs/04-do.md:518-524 and leaves.py:4626-4634 claims true. 2. Shared `objects/` grant (adversary finding 2) — remedy (b): keep the `objects/` write grant, but `rebuild_for_gate` must verify the reset tree is base + patch.diff (e.g. `git status --porcelain` clean after reset/clean on the base, and/or check the checked-out blobs hash to their tree entries) and refuse to gate on a mismatch. Red cell: replace a loose blob from lane A, run lane B's gate rebuild, assert it refuses. Document the residual risk in docs/04-do.md (near :514). 3. Lane detach (reviewer T5 / T1 / code-review): if `worktree.detach` fails, refuse before launch (call count 0) instead of warning and launching; and a refused launch must not leave a reused lane changed from attached to detached (validate before mutating the lane, or restore its attachment on refusal). Red cell for each (force `detach` to return False; simulate a seed-write failure and assert HEAD is unchanged). Keep everything else as it is. Re-run the live cell (RealClaudeSandbox) on the final code and paste the full output into build-notes. The human re-runs it at the next sign-off before accepting.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

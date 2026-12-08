# Brief — issue 977 / confine-do-builder-to-staging-sandbox

> The Plan artifact (docs 02 §PLAN). **Re-plan after iteration v5 → split.** Human ruling at v5
> §9 (Eduard Ralph, 2026-12-03): split by builder family, reversing the v1–v4 "do not split"
> rulings. After five builds the patch is 306 KB, and its production part grew
> 93 → 106 → 113 → 120 KB while every Check found a new batch of holes. The slice does not
> converge. This brief is the PARENT. It states the whole invariant and the confirmed
> four-way split. Each child carries its own criterion. Line pins are on
> `eduralph/pdca-harness` `main` @ `cb3131b` (they are 3 lower than the v5 brief, which was
> pinned on the `0eb5675` integration fold).

- **Slug:** confine-do-builder-to-staging-sandbox
- **Defect / goal:** #976 (PR #997, merged) copies only Do-owned names from the builder's output directory (`_output_base`, `template/src/pdca_harness/leaves.py:2653`) into the bundle, but the builder itself can still write anywhere.
  - **Claude** runs with cwd = the harness root (`cfg.root`), `--permission-mode acceptEdits` and unrestricted `Bash` (`template/pdca.toml.jinja:505`; `leaves.py:3218-3228` in `_do_build_command`, `:3190`).
  - **Codex** is given the bundle as an extra writable root (#230, `leaves.py:3229-3241`).
  - **With no worktree**, every family runs in place at `cfg.root` (`leaves.py:3243`).
  - So a builder can rewrite any bundle under `results/`, including another bundle that then reads COMPLETE (`docs/04-do.md:404-412`, the residual #976 left for this issue).
  - Goal: the Do builder cannot write into any bundle or anywhere under `cfg.root`, for every family it supports.
- **Success criterion:** Met when all four children below are COMPLETE. Each child has its own criterion, test file and red leg, and together they establish these four things:
  - **(1) Base.** The builder runs from its #976 output directory, never from `cfg.root`. With no worktree, a target under `cfg.root`, an unresolved target, or a target that contains the instance refuses before launch.
    - The worktree's git metadata is granted and audited, and the audit fails closed: no redirect, no rewritten `<wt>/.git`, no planted hooks/fsmonitor that the driver's next lane git would run.
    - A family with no sandbox mechanism prints exactly one "ran unconfined" stderr line per Do.
  - **(2) Claude.** The claude builder runs under a seeded fail-closed sandbox. Its live cell (`RealClaudeSandbox`) passes on the final tree.
  - **(3) Codex.** Codex's confinement is read from its argv and it no longer gets the bundle as a writable root.
  - **(4) Gemini.** Gemini's confinement is read from its argv AND its environment.
- **Falsifiability:** Per child, on the gating C4 gate (`engine/scripts/run-verify.sh`), which reverts the production change and keeps the briefed test. Each child names its own red cells. On `main` @ `cb3131b`:
  - every claude case is red because workdir = `cfg.root` and nothing is seeded;
  - every codex case is red because the bundle is granted and confinement is read from the grounding flag;
  - every no-worktree case is red because workdir = `cfg.root`.
  - The live claude cell is not gated (it needs `PDCA_TEST_LIVE_SANDBOX=1` and a host that can start bwrap; this host can, since #950's installer ran on 2026-12-03).
- **Invariant to restore:** The Do builder writes nowhere in the harness instance. It may write its worktree, that worktree's git metadata, and its own output directory, and nothing else: no bundle, nothing under `cfg.root`, and no path that a later Do or the driver will execute (docs 02/03 state-is-files, ADR-0003; ADR-0006 evidence provenance). This cannot be satisfied by guarding one module: it must hold for every builder family, the no-worktree path, and every path under `cfg.root`.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only: although `priority:P1`, its prerequisites #976 and #950 are on `main` alone and not on `release/0.59`, so there is no backport)
- **Depends on:** 976, 950
- **Ordering note:** Both prerequisites are merged on `main` (#976 PR #997; #950 PR #1022 @ `cb3131b`).
  - **Split, confirmed by the human at this Plan (2026-12-03): four children.**
    - **base:** wave 1.
    - **claude:** depends on base.
    - **codex:** depends on base and claude.
    - **gemini:** depends on base and codex.
  - The three family children all edit `_do_build_command` / the builder launch in `leaves.py` and `families.py`, so they conflict pairwise and run one per wave. They are stacked in this order so that each rebuilds on the previous one's accepted result, not blind on the same base.
  - Claude goes first because it is the default builder and its live cell already passes on v5.
  - The parent is closed by cleanup once the children are done.
  - #920 (restoring rewritten pre-existing files) should be re-checked once the base child lands.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** One invariant, delivered as four children. Do builds the children, not this parent.
  - **Base (family-independent).**
    - Builder cwd = the #976 output directory for every family; the no-worktree rule.
    - Git-metadata grants (`git rev-parse --git-dir` / `--git-common-dir` on the lane; a lane's git metadata lives under the PRIMARY `.git`, `worktree.py:107-112`, `:386`), with `hooks/`, `config.worktree` and `modules/` denied whether or not they exist.
    - The post-build redirect audit (`worktrees/*` `commondir` / `gitdir`, capped reads, no link following, `../..\n` only) and restoring `<wt>/.git`.
    - Neutralising `core.hooksPath` / `core.fsmonitor` in `worktree._git` (`worktree.py:70`).
    - The shared "ran unconfined" line.
    - Its v5 findings, with the human's rulings:
      - the pre-Do metadata scan fails closed before any lane git runs;
      - a `"?"` `config.worktree` is not skipped after launch;
      - `_make_git_deny_targets` leaves nothing in the primary `.git` (deny by spelling instead of creating);
      - **monorepo layout (instance inside the target) → REFUSE**, as the no-worktree path does;
      - **tool cache → per-Do, not per-lane** (a per-lane cache is a code channel from one bundle to the next);
      - output-base entries made after launch (e.g. `<instance>.pdca-do/CLAUDE.md`) are denied, or checked after the build.
    - Docs 04 §Isolated in a worktree (`docs/04-do.md:293`), plus a rewrite of the "Until #977" paragraph (`:404-412`).
  - **Claude.**
    - The seeded staging policy: `sandbox.enabled`, `allowUnsandboxedCommands = false`, `failIfUnavailable`, `Edit` denies, the merged instance deny/ask rules, `--setting-sources project`.
    - The guard hook registered from staging.
    - Argv screening of the claude builder's own argv, variants and escalation rungs (mirror `_check_leaf_confinement`, `leaves.py:4648`; `_unconfinable_argv`, `:4578`).
    - The opt-out `[leaves.builder] sandbox = false`.
    - Doctor + pre-launch reuse of #950's `_nested_userns_probe` (`doctor.py:192`, `_sandbox_expected` `:222`).
    - The `RealClaudeSandbox` live cell.
    - The v5 hole: carried instance hooks that name an unseeded `$CLAUDE_PROJECT_DIR` path, or a relative path, must refuse (or be denied with a placeholder).
    - Rewriting `test_do_confine.py:86`, the `builder.md.jinja:16-19` cwd comment, and docs 09 (the `cwd_discovery` row at `docs/09-configuration-reference.md:188`, plus the opt-out key).
  - **Codex.**
    - Confinement read from the argv (`--sandbox`, `-s` in every spelling, `-c sandbox_mode=`); off-spellings including `--trust`, `--dangerously-bypass-hook-trust`, `-p` / `--profile` and `-c profile=`.
    - `-o` / `--output-last-message` treated as widening.
    - Reversing the #230 bundle grant (rewrite `test_do_confine.py:116`).
    - Temp roots off and `TMPDIR` = the output directory.
    - New profile fields validated like the existing ones in `families.py`.
    - **`writable_roots` in `~/.codex/config.toml` → documented as a residual in docs 04, not pinned** (human ruling).
  - **Gemini.**
    - `-s` / `--sandbox` confinement.
    - `GEMINI_SANDBOX` / `SANDBOX` in the environment and a planted lane `.env` must not switch the sandbox off silently: set `GEMINI_SANDBOX` in the launch env and drop `SANDBOX`, or print the unconfined line. Verify this against the gemini-cli source (`sandboxConfig.ts`, `loadEnvironment`) first, and cite what was checked.
    - `TMPDIR` = the output directory.
  - **Out of scope (all children):**
    - the owner table, copy-in and refusal (#976);
    - the installer and the nested-userns probe (#950; reuse, do not re-implement);
    - the reviewer sandbox (#855);
    - #710 items 1–2;
    - `gates.py` (#909);
    - restoring rewritten pre-existing files (#920);
    - quarantine, hold markers, chmod;
    - a new ADR.
- **Cases:** Each child lists its own. Across all four, one rule is fail-closed: a builder launch whose confinement cannot be established (unknown family shape, unreadable git metadata, unresolved target, unlistable output base) refuses before launch, or prints the one "ran unconfined" line for a family with no sandbox mechanism. It never silently runs at `cfg.root`.
- **Repro instruction:** In `template/` on `main`: monkeypatch `leaves._invoke_leaf_resilient` to record `workdir`, `extra_argv` and `env`, then `driver.advance(d, cfg)` from PLANNED with a claude command-mode builder. `workdir` is `cfg.root` and no settings file is seeded. With codex, `extra_argv` grants the bundle.
- **External dependencies:** `claude-builder-sandbox-start` (claude child's live cell only; every gated test is offline and fakes the builder)
- **Test file:** `template/tests/test_builder_sandbox.py` (new; each child adds its own cells, or a sibling file the child names)
- **Citations expected:** Do must cite path:line on the target branch for every change. Peers to mirror:
  - `_seed_plan_sandbox_settings` (`leaves.py:4977`), a fail-closed seed with `Edit` denies;
  - `_seed_sandbox_settings` (`:4748`);
  - `_check_leaf_confinement` (`:4648`), `_confine_and_seed` (`:5037`), `_unconfinable_argv` (`:4578`);
  - `_seed_sandbox_agents` (`:3700`);
  - `sandbox_path` (`:663`);
  - doctor `_sandbox_expected` (`doctor.py:222`), `_nested_userns_probe` (`:192`), `_USERNS_FIX` (`:187`).

  Earlier attempts to reuse, not restart from: `results/issue_977/iteration-v5/patch.diff` and its `test_builder_sandbox.py` hold a near-complete version of every child. Each child takes its own part and fixes the v5 holes named for it.
- **Prior-art check (triage cycles):** Merged history by path (`leaves.py`, `doctor.py`, `families.py`, `worktree.py`, `test_do_confine.py`, `builder.md.jinja`):
  - `5f11cf1` (#950 installer)
  - `39caa33` / `fe3775c` (#976 staging + refusal)
  - `831451b` (#936 claude Check leaf under a seeded policy)
  - #143 (claude kept at the harness root)
  - #230 (codex bundle grant)
  - #162/#288/#289/#290/#291/#310 (the Check/plan-leaf sandbox reused here)

  None of them confines the builder. Closed-unmerged PRs on these paths (#598–#600) are unrelated. Earlier attempts: `results/issue_919/iteration-v4..v10`, `results/issue_977/iteration-v1..v5`.
- **Supersedes:** the recorded decision that the claude builder keeps cwd = the harness root (`leaves.py:3218-3228` comment, `docs/09-configuration-reference.md:188`, `test_do_confine.py:86`, PR #143), and #230's bundle-as-writable-root grant for codex (`leaves.py:3229-3241`, `test_do_confine.py:116`). Ruling: #919 iteration-v3 §9 (Eduard Ralph, 2026-11-09), confirmed at #919 v10 and #977 v1–v5 §9.
- **Human rulings at this Plan (2026-12-03):**
  - Split into base / claude / codex / gemini.
  - Per-Do cache.
  - Refuse the monorepo layout.
  - Document codex `writable_roots` as a residual.
  - Keep the `PDCA_TEST_LIVE_SANDBOX=1` opt-in for the live cell: gated suites stay offline, a skip is never evidence, Do pastes a passing run into build-notes, and the human re-runs it at sign-off.
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

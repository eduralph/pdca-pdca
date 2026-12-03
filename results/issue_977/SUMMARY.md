# Result — issue 977 / confine-do-builder-to-staging-sandbox

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: the Do builder cannot write into any bundle or anywhere under `cfg.root`, for every family it supports.
- Success criterion: Met when all four children below are COMPLETE. Each child has its own criterion, test file and red leg, and together they establish these four things:
  - **(1) Base.** The builder runs from its #976 output directory, never from `cfg.root`. With no worktree, a target under `cfg.root`, an unresolved target, or a target that contains the instance refuses before launch.
    - The worktree's git metadata is granted and audited, and the audit fails closed: no redirect, no rewritten `<wt>/.git`, no planted hooks/fsmonitor that the driver's next lane git would run.
    - A family with no sandbox mechanism prints exactly one "ran unconfined" stderr line per Do.
  - **(2) Claude.** The claude builder runs under a seeded fail-closed sandbox. Its live cell (`RealClaudeSandbox`) passes on the final tree.
  - **(3) Codex.** Codex's confinement is read from its argv and it no longer gets the bundle as a writable root.
  - **(4) Gemini.** Gemini's confinement is read from its argv AND its environment.
- Repo + branch target: eduralph/pdca-harness @ main (main only: although `priority:P1`, its prerequisites #976 and #950 are on `main` alone and not on `release/0.59`, so there is no backport)
- Scope (one logical fix) / out of scope: One invariant, delivered as four children. Do builds the children, not this parent.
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

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — N/A — close disposition (no patch to verify)
- C3 Change: none — patch.diff
- C4 Verification (red→green): none — N/A — close disposition (no patch to verify)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — N/A — close disposition (no patch to verify)
- T2 Shape: none — N/A — close disposition (no patch to verify)
- T3 Runtime: none — N/A — close disposition (no patch to verify)
- T4 Contribution: none — N/A — close disposition (no patch to verify)
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — SKIPPED (close disposition)

The reviewer leaf was skipped: this bundle's Plan concluded a close / no-fix disposition (split), so there is no patch to review.

- NEEDS-HUMAN — Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.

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
- By / date: Eduard Ralph / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)

# Adversarial review — issue 977 / confine-do-builder-to-staging-sandbox

Scope: `patch.diff` as applied at `$PDCA_TARGET` (base `0eb5675` + patch). Probes ran on a copy of
the patched tree in this sandbox, using the new test file's own `_Lane` / `_Fake` fixtures, so
they go through `leaves.do_build` the same way the gated cells do. Gate logs were read for C4 and T3.

## Refutations that landed

- NEEDS-HUMAN [impl] — **A carried instance hook can run code the builder wrote, outside the sandbox.**
  - **The gap.** `_seed_builder_settings` carries the instance's `hooks` into the seeded policy (`template/src/pdca_harness/leaves.py:4075-4076`). A hook may name a `$CLAUDE_PROJECT_DIR/<path>` that the seed does not hold (`_hook_paths_not_seeded`, `leaves.py:3975-3987`). Do then only prints a note and launches (`leaves.py:4297-4302`). `$CLAUDE_PROJECT_DIR` is the builder's own cwd, which it can write. Only `staging/.claude` is denied (`leaves.py:4047`).
  - **Probe.** Instance `.claude/settings.json` registers a `PostToolUse` hook `"$CLAUDE_PROJECT_DIR"/scripts/format.sh`. Result: launched, `<staging>/scripts/format.sh` absent, no `Edit` deny on it, no `denyWrite` on it. The builder can create that file. Claude Code then runs it as a hook, which the Bash sandbox does not cover, so it can write any bundle.
  - **Also missed.** A relative hook command (`python3 tools/check.py`) resolves against the same cwd, and the `_PROJECT_DIR_PATH` regex (`leaves.py:3971`) does not see it.
  - **Rubric.** "A gate, a guard or a state check fails closed": this check finds the problem and launches anyway.
  - **Fix.** Refuse before launch when a carried hook names a path in the output directory that the seed does not hold. Or deny it and create a read-only placeholder there, the way `_make_git_deny_targets` does. Add a red cell for each.
- NEEDS-HUMAN [impl] — **The codex screen misses widening that is visible in its own argv, on the version it pins (0.172.0, installed here).**
  - **What passes.** `own_sandbox_on` returns True and `argv_widening` returns None for all three of these:
    - `codex exec --sandbox workspace-write -p wide`. `codex exec --help` says `-p/--profile`: "Layer $CODEX_HOME/<name>.config.toml on top of the base user config". That file can set `sandbox_workspace_write.writable_roots` or `default_permissions`.
    - `-c profile=wide`. `_SANDBOX_WORDS` is only `("sandbox", "permissions")` (`template/src/pdca_harness/families.py:276`).
    - `-o <cfg.root>/results/issue_X/build-notes.md`. The codex parent process writes the model's last message there, outside its sandbox.
  - **Inconsistency.** `families.py:177-178` already counts `-c default_permissions=…` as off. `-p` and `-c profile=` reach the same keys.
  - **Fix.** Count `-p` / `--profile` / `-c profile=` as off. Treat `-o` / `--output-last-message` as a widen flag (`families.py:196`). Add a cell for each.
- NEEDS-HUMAN [impl] — **A gemini builder reads as confined from `-s`, but its environment and a planted `.env` can switch the sandbox off.**
  - **Probe.** `argv=("gemini","-s","--yolo")` with `GEMINI_SANDBOX=false` in `os.environ`. Result: launched, no "ran unconfined" line, and the launch env (`PATH`, `PDCA_DO_OUTPUT`, `PDCA_WORKTREE`, `TMPDIR`) neither sets nor drops `GEMINI_SANDBOX` (`leaves.py:4323-4330`).
  - **Why it matters.** As far as I know gemini-cli's `getSandboxCommand` lets `GEMINI_SANDBOX` override the argument, and returns "no sandbox" whenever `SANDBOX` is set. It also loads `.env` from its cwd, and here that cwd is the lane worktree. A lane being reused is cleaned with `clean -ffdq`, with no `-x` (`template/src/pdca_harness/worktree.py:389`). So an ignored `.env` holding `GEMINI_SANDBOX=false`, left by any earlier builder on the lane (claude included), survives into the next bundle's gemini Do. That Do then runs unsandboxed with no unconfined line.
  - **Verify first.** gemini-cli is not installed here, so check this against `sandboxConfig.ts` and `loadEnvironment`, as the v4 sign-off asked for `sandbox.ts`.
  - **Fix.** Set `GEMINI_SANDBOX` in the launch env (loadEnvironment never overrides a variable that is already set) and drop `SANDBOX`, or print the unconfined line when either is set.
- NEEDS-HUMAN [human] — **When the instance sits inside the target checkout (monorepo layout), the granted common dir is a way back into the instance.**
  - **The gap.** The lane grant check (`leaves.py:4251-4260`) only asks whether the common dir itself lies inside, or holds, a fenced path. `<primary>/.git` holds neither. Refs are not protected: `leaves.py:3389-3397` protects only `HEAD`, `index` and the config/hooks names.
  - **Probe.** The instance is at `<primary>/pdca`, with a lane worktree. The faked builder writes a blob and commit and runs `update-ref refs/heads/main`, so the primary's `pdca/pdca.toml` becomes `[leaves.builder] sandbox = false`. The bundle reached BUILT. Publish's own `_stash_worktree` on the primary (`template/src/pdca_harness/publish.py:1180-1184`) then rewrote `<instance>/pdca.toml` to the builder's content.
  - **Inconsistency.** The no-worktree path refuses a target that contains the instance (`leaves.py:3298`); the lane path does not. Docs 04's "refs and objects" residual does not mention this consequence.
  - **Decision.** Refuse this layout, or document it.
- NEEDS-HUMAN [human] — **The per-lane persistent tool cache is a code channel from one bundle to the next.**
  - **The gap.** `XDG_CACHE_HOME` and `PRE_COMMIT_HOME` point at `<instance>.pdca-do/.cache-<tree>-<hash>` (`leaves.py:3307-3315`, `:4304-4305`). It outlives the Do and is shared by every bundle built on that lane.
  - **Case.** Builder A edits a pre-commit hook environment (or a cached wheel) there. Builder B on the same lane runs it during its own `git commit`, inside its sandbox, where it can rewrite B's `patch.diff` and `build-notes.md` before copy-in. Bundle B then reads BUILT with content A chose.
  - **Decision.** The brief asked for a persistent cache, and docs 04 ("What this does not cover") does not list this. Either accept it and document it, or make the cache per-Do.
- NEEDS-HUMAN [human] — **Re-raising the three items the v4 sign-off left unruled ("re-raise at the next one").**
  - **(a) Output-base entries made after launch** (`docs/04-do.md:639-643`). The sharpest case is `<instance>.pdca-do/CLAUDE.md`. No rule denies it. Claude Code's memory walk-up reads it from every later builder's cwd, in every lane. The template's argv allows `Write` (`template/pdca.toml.jinja:518`), so whether the builder can create it depends only on Claude Code's rule for paths outside the working directories. `_edit_denies` already writes rules for paths that do not exist yet (`leaves.py:3990-4005`), so denying it is cheap.
  - **(b) Codex config.** `writable_roots` in `~/.codex/config.toml` widen codex without any argv. Docs 04's residual list still does not name this.
  - **(c) The live-cell opt-in.** `PDCA_TEST_LIVE_SANDBOX` still needs confirming.
- NEEDS-HUMAN [human] — **The live cell was not re-run here, so this verdict is provisional on (g).** It makes real model calls and writes under `~/.claude`, which is outside this leaf's roots. The C4 green leg shows `RealClaudeSandbox` skipped (`OK (skipped=1)`). The brief makes a pasted passing run in build-notes (withheld from me) plus the human's re-run at sign-off the only evidence for (g).

## Refutation attempts that failed

- **T3 is red because of this diff.** Refuted. The only failure, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`['PATH']`), reproduces on the unpatched base tree. It is the same test, run again under `test_render_then_slice`. It comes from the host and the base, not from this diff.
- **C4 is red for the wrong reason.** Refuted. In the red leg, 85 of 90 `test_builder_sandbox` tests fail on assertions; one is the skipped live cell. The 4 tests that pass on base are self-tests of the live-cell helpers and one false-positive guard (`test_codex_switched_on_by_an_attached_sandbox_value_is_confined`). In the old-contract suites, the `TypeError`s come from rewritten calls to the new `edit_root` kwarg, which is the (f) rewrite.
- **The claude argv screen.** It holds against every spelling I tried: `--permission-mode=bypassPermissions`, `--add-dir=..`, a second `--add-dir` value `../../inst`, `~/../../srv`, `--settings`, and `--add-dir /srv`. All refused.
- **Codex `-s` spellings.** `-sdanger-full-access`, `-s=…`, a repeated `-c sandbox_mode`, `--trust` and `--dangerously-bypass-hook-trust` all read as off.
- **The v3/v4 fixes.** Each is in the code: the `../` bundle root (`_plain`, `leaves.py:3236-3248`), the containing no-worktree target (`leaves.py:3298`), an output base that cannot be listed (`leaves.py:4180-4186`), and a `worktrees/` that cannot be listed after launch (`leaves.py:3814`, `:3842-3846`).
- **The driver's own git in a lane.** `worktree.py` (`:70-83`) runs every git with no hooks and no fsmonitor command.

<!-- pdca:leaf-complete -->

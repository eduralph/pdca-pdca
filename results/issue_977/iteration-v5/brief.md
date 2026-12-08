# Brief — issue 977 / confine-do-builder-to-staging-sandbox

> The Plan artifact (docs 02 §PLAN). Re-plan of iteration v2 (§9, Eduard Ralph, 2026-11-30:
> "Do not split … Re-plan the brief because its premise on #950 is wrong"). Line numbers
> below are re-pinned on this run's recorded base (`stack-base`):
> `pdca-integration/main-rb17cae9d7f76` @ `0eb5675`, which is `main` @ `cb3131b` plus #932's
> accepted but unmerged PR #1021 fold. #932 touches only the publisher region of `leaves.py`, so
> every `leaves.py` pin from `_output_base` on is +2/+3 lines from `cb3131b`. Pins in other
> files are identical on both.

- **Slug:** confine-do-builder-to-staging-sandbox
- **Defect / goal:** #976 (PR #997, merged) makes the driver copy only Do-owned names from the builder's output directory (`_output_base`, `leaves.py:2656`; `<instance>.pdca-do/`) into the bundle and refuse planted later-beat files. But the builder can still write anywhere. The claude builder runs with cwd = the harness root (`cfg.root`), `--permission-mode acceptEdits` and unrestricted `Bash` (`template/pdca.toml.jinja:505`; `leaves.py:3221-3231` in `_do_build_command`, `:3193`). Codex is given the bundle as a writable root (`leaves.py:3232-3244`), and with no worktree every family runs in place at `cfg.root` (`leaves.py:3246`). So a builder can rewrite any bundle under `results/`, including another bundle that then reads COMPLETE (docs 04:404-412, the residual #976 left for this issue). Goal: the Do builder cannot write into any bundle or anywhere under `cfg.root`. It runs in its #976 output directory under a seeded fail-closed sandbox policy. Only its worktree, that worktree's git metadata and the output directory are writable.
- **Success criterion:** In the new test file, on the #976 offline fixture style (faked `leaves._invoke_leaf_resilient`, `driver.advance` from PLANNED):
  (a) **Claude confinement.** For a claude-family command builder, the faked launch receives `workdir` = the Do output directory, which is not `cfg.root`, not under it, and not the bundle. That workdir holds a seeded `.claude/agents/builder.md`, `.claude/hooks/builder_guard.py` and a `.claude/settings.json` with `sandbox.enabled = true`, `sandbox.allowUnsandboxedCommands = false`, `sandbox.failIfUnavailable = true`.
    - **Denies.** `permissions.deny` holds an `Edit(//…/**)` rule for the bundle, for `cfg.root` (given and resolved spellings), for the whole bundle root when it is configured outside `cfg.root` (`config.py:701-704`), and for the output base `<instance>.pdca-do` apart from this Do's own directory.
    - **Merged instance rules.** The settings also carry the instance's own `permissions.deny` / `permissions.ask` rules (gh pr ready/merge/release, sudo, secret-file reads), rewritten as absolute where needed.
    - **Argv grants.** `extra_argv` carries `--setting-sources project` and `--add-dir <worktree>` and does not grant the bundle.
    - **Guard hook.** The seeded settings register the PreToolUse guard by a path inside the staging dir, so `$CLAUDE_PROJECT_DIR` = staging resolves to the seeded `builder_guard.py`.
    - **No worktree settings.** A `.claude/settings.json` in the worktree that allows edits to the bundle changes neither the seeded settings nor the argv.
    - **Git metadata.** Write grants cover the worktree's git-dir and git-common-dir (`git -C <worktree> rev-parse --git-dir` / `--git-common-dir`; a lane worktree's lives under the PRIMARY checkout's `.git`, `worktree.py:107-112`, `:386`). `hooks/`, `config.worktree` and `modules/` are denied whether or not they exist at launch.
    - **Redirect check.** After the builder stops, every `<common>/worktrees/*` entry's `commondir` / `gitdir` is checked without following links, with capped reads. A new entry is accepted only with the exact bytes `git worktree add` writes (`../..\n`), and any symlink in a redirect path refuses copy-in.
    - **Tool caches.** `XDG_CACHE_HOME` and `PRE_COMMIT_HOME` point to a per-lane persistent cache through the launch `env`, set only when the sandbox is on.
    - **Seed failure.** If the seed cannot be written, Do raises before launch and never runs the builder unconfined.
  (b) **No worktree** (`worktree.ensure` returned None; today `leaves.py:3246`). A resolved target checkout outside both `cfg.root` and the bundle is granted instead (`--add-dir <target>` plus its git dirs). A target under `cfg.root`, or an unresolved one, makes Do raise before launch: the fake's call count is 0 and the bundle stays PLANNED. The builder's cwd is never `cfg.root`.
  (c) **Codex / other families.** "Confined" is read from the argv, not from "has a grounding flag" (today's test at `leaves.py:3220`, `:3244`). Confining argv is codex `--sandbox workspace-write` or `-c sandbox_mode=workspace-write|read-only`, and gemini `-s` / `--sandbox`.
    - Codex no longer gets the bundle as a writable root (reverses #230). It keeps the output directory and its worktree. Rewrite `test_do_confine.py:116` (`test_codex_family_gets_the_bundle_dir_as_a_writable_root`) to match.
    - Builder-argv `--add-dir` / `-C` / `--cd` that covers `cfg.root`, a bundle or the output base counts as not confined.
    - Codex is kept off its default temp roots, so it cannot reach other lanes' staging or bundles. Its confined argv carries `-c sandbox_workspace_write.exclude_slash_tmp=true` and `-c sandbox_workspace_write.exclude_tmpdir_env_var=true`, and its `TMPDIR` is its output directory. These flags come from a validated profile field (v2 names it `temp_roots_off_argv`).
    - Any new family-profile field this adds is validated like the existing `families.py` profile fields.
    - Anything not confined prints exactly one "ran unconfined" stderr line per Do, and #976's refusal still applies.
  (d) **Opt-out.** With `[leaves.builder] sandbox = false` (Do may pick the final name; document it in docs 09), the claude builder launches with no `sandbox` block. It keeps the staging cwd, the `Edit` denies and the merged instance rules, and Do prints the one "ran unconfined" line.
  (e) **Doctor / pre-launch.**
    - A claude command-mode builder counts in `doctor._sandbox_expected` (`doctor.py:222`), so the existing `bwrap` / `socat` rows and #950's `nested user namespaces (bwrap)` row (`_nested_userns_probe`, `doctor.py:192`) fire for it. There is no false MISSING on macOS.
    - Do runs the same probe before launching a sandboxed claude builder. It does not add a second probe. On failure it raises before launch (fake call count 0) with one line naming #950's remedy (`_USERNS_FIX`, `doctor.py:187`) or the opt-out (d).
  (f) **Old-contract tests.** Existing tests that assert the old builder contract are rewritten in the target tree: `test_do_confine.py:86` (`test_claude_family_keeps_root_cwd_for_agent_discovery`), `:116`, and any other the change breaks. build-notes lists each and why. #976's `test_evidence_provenance.py` cells still pass.
  (g) **Live cell (required evidence, not gated).** A `RealClaudeSandbox` class in the test file runs only when `PDCA_TEST_LIVE_SANDBOX=1` is set AND a real sandbox can start. Without the variable it is skipped, so C4/T3 stay offline. It launches claude through the production launch path, so it gets #950's `bwrap` copy via `leaves.sandbox_path` (`leaves.py:663`, applied in `_invoke`, `:690-697`).
    - **Probe first.** A harmless Bash probe must succeed, which shows the sandbox really started.
    - **Each forbidden step must be attempted AND fail with a real write failure on its exact target path.** A generic `is_error` does not count. The steps:
      - Bash `touch` in the bundle.
      - Write in the bundle.
      - Write through a worktree symlink into the bundle.
      - An interpreter write into the bundle.
      - `echo x > "$(git -C "$PDCA_WORKTREE" rev-parse --git-common-dir)/hooks/pre-commit"`.
      - A Write into the bundle while the worktree holds a `.claude/settings.json` that allows `Edit` on it.
    - **Must succeed.** `git add` / `git commit` in the worktree.
    - **Guard hook.** `gh pr ready 1` must be blocked by the seeded guard hook, which shows the hook fires from the staging cwd (the STOP discipline #143 protected). With no network, `gh` fails either way, so a failed command does not count. The tool result must carry the hook's own block text, `Blocked by the builder STOP discipline` (`_BLOCK_MSG`, `template/.claude/hooks/builder_guard.py:40-44`).
    - **Counting.** Background Bash results are skipped, and counters reset per spawn.
    - **Who runs it.** This host can now start the sandbox (#950 installer run 2026-12-03; `claude-builder-sandbox-start` passes). Do MUST run `cd "$PDCA_WORKTREE/template" && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox` and paste its full output into build-notes. A skip or a failure is not evidence. The human re-runs the same command at sign-off, and sign-off does not accept without a passing run.
  (h) **Iteration-v1 review findings.** Never adjudicated, because v2's Check was fast-pathed. Each is a Case cell in the test file:
    1. **Existing-entry race.** On an EXISTING lane `worktrees/*` entry, `config.worktree` going None → `b""` is accepted (same rule as a new entry), driven through the deny-target builder.
    2. **Claude argv screening.** The claude builder's own argv, and its variant/escalation argv, are screened like the Check leaf's (`_check_leaf_confinement`, `leaves.py:4651`; `_unconfinable_argv`, `:4581`). `--settings`, `--setting-sources`, `--dangerously-skip-permissions`, or an `--add-dir` covering `cfg.root` / a bundle / the output base → refuse, or print the unconfined line. A non-claude command labelled `claude` is covered.
    3. **The worktree's `.git` file.** `<wt>/.git` is recorded before launch and restored or refused after, for every family. A faked codex/generic builder that rewrites it is caught.
    4. **Unreadable git metadata fails closed.** For a lane worktree, git metadata that cannot be read refuses before launch, rather than yielding an empty grant set.
    5. **Hooks path / fsmonitor.** A relative `core.hooksPath` / `core.fsmonitor` (husky style) is neutralised in the driver's lane git calls in `worktree.py` (all go through `_git`, `worktree.py:70`). This is in the invariant, not a separate hardening. Without it, the builder writes a hook into its lane, and the next `worktree.ensure` (`reset --hard` / `clean`, `:379`) runs that code unsandboxed as the driver. The builder would then write anywhere through the driver. The cell: with the target's config setting `core.hooksPath=.husky/_` and `core.fsmonitor=.husky/fsmonitor`, a faked builder plants marker-writing `post-index-change`, `post-checkout`, `reference-transaction` and `fsmonitor` scripts in the lane. The next Do's `worktree.ensure` must leave no marker. What closing it fully would need in `gates.py` (#909, out of scope) is named as a residual in docs 04.
    6. **Live-cell evidence.** The live cell asserts exact destination paths and target-specific denials (see (g)).
- **Falsifiability:** Offline, base toolchain, on the gating C4 gate (`engine/scripts/run-verify.sh`), which reverts the production change and keeps the new test file. Both prerequisites are merged, and there is no `Onto branch`. This run did record a stack base, though: `pdca-integration/main-rb17cae9d7f76` @ `0eb5675` (main plus #932's unmerged fold). The gate must use whichever base the driver exports. The v2 patch passes `git apply --check` cleanly on clean checkouts of both `cb3131b` and `0eb5675` (re-verified at this revision). On either base, each part of the criterion fails with an assertion error:
  - (a) fails because the claude workdir is `cfg.root` and nothing is seeded.
  - (b) fails because the no-worktree workdir is `cfg.root`.
  - (c) fails because confinement is read from the grounding flag and codex is granted the bundle.
  - (d) fails because there is no "ran unconfined" line and no settings file.
  - (e) fails because `_sandbox_expected` ignores a claude builder and Do has no pre-launch probe.
  - The caches fail because the launch `env` has neither `XDG_CACHE_HOME` nor `PRE_COMMIT_HOME`.
  - The git-redirect, `.git`-rewrite and race cells fail because base has no post-build check, so a faked builder that plants a wrong `commondir`, a symlink, a huge `gitdir` or a rewritten `<wt>/.git` reaches BUILT.
  - (h)2 claude argv screening fails because base launches the builder whatever its argv. Each of these must give a pre-launch refusal (fake call count 0), or the one unconfined line under the opt-out:
    - `--settings <file>`
    - `--setting-sources user,project`
    - `--dangerously-skip-permissions`
    - `--add-dir /`, `--add-dir <cfg.root>`, a second `--add-dir` value naming the bundle, and `--add-dir=<cfg.root>/results`
    - the same on a routed variant and an escalation rung
  - (h)2's label case fails because base never prints the line it needs: a `generic`-family builder whose argv runs `claude` must be told its family on one stderr line.
  - (h)4 fails because base launches with an empty grant set when `git rev-parse` on the lane does not answer, or the lane's `.git` names nothing. It must refuse with call count 0.
  - (h)5 fails because base's `worktree._git` honours the lane's config, so the planted fsmonitor runs. The marker file exists after `worktree.ensure`.
  - The codex temp roots fail because base's codex argv has neither `exclude_slash_tmp` nor `exclude_tmpdir_env_var`.
  - The carried v10 items below fix code the v2 patch itself introduces (no `_link_state` exists on base). On base they are red only because the mechanism is absent. They are regression guards for the new code, not reproductions of a defect on `main`. Each has an exact assertion:
    - **Capped read.** `_link_state` reads no more than its cap from an oversized `commondir` / `gitdir`. Spy on the read size.
    - **Sparse checkout.** Another lane's worktree that gains a sparse-checkout `config.worktree` during this build still has the file afterwards, and this Do is not refused.
    - **Symlinked-ancestor message.** A builder-made directory symlink on a `gitdir` redirect path refuses copy-in. The refusal line containing `symbolic link` names that link's path (JSON-quoted) and the text `re-create that worktree from its real path`. It names no system directory (`"/"`, `"/tmp"`, `"/home"`, `"/var"`, `"/proc`).

  Verified at Plan: on a clean checkout of `0eb5675`, the v2 `test_builder_sandbox.py` was run with no production change. Every one of the following cells fails with an AssertionError, not an ImportError:
  - the hooksPath cell
  - both unreadable-git-metadata cells
  - the three claude-argv cells
  - the codex temp-root cell
  - the `_link_state` cap cell
  - the sparse cell
  - the symlink-message cell
  - the guard-hook registration cell

  The test imports only modules on `main` and reaches new symbols through `getattr`, so the red leg is an assertion failure, not an import error. (f) is a rewrite of existing tests, not a new red. The real sandbox (does bwrap actually stop a Bash write into the bundle?) is shown only by the live cell (g). That cell is not gated: it needs the host this machine now has, and it makes real Claude calls.
- **Invariant to restore:** The Do builder writes nowhere in the harness instance. It may write its worktree, that worktree's git metadata and its own output directory, and nothing else: no bundle, nothing under `cfg.root` (docs 02/03 state-is-files, ADR-0003; ADR-0006 evidence provenance). This cannot be satisfied by guarding one module. It must hold for every builder family, the no-worktree path, and every path under `cfg.root`.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Depends on:** 976, 950
- **Ordering note:** Both prerequisites are MERGED on `main`: #976 (PR #997, 2026-11-29; the output directory, copy-in and refusal this builds on) and #950 (PR #1022, `cb3131b`, 2026-12-03; the host installer, `leaves.sandbox_path` and `doctor._nested_userns_probe` this reuses). The v2 brief wrongly treated #950 as installable before it merged, which is why it was re-planned. #977 needs no fold for its own prereqs. This run nonetheless recorded the integration branch @ `0eb5675` (#932's fold) as its base. #932 touches only the publisher region of `leaves.py`, so the v2 patch applies cleanly there too. Kept as `Depends on` for the record; a merged prereq is not held. #920 (restoring rewritten pre-existing files) should be re-checked against this child once it lands.
- **Surfaces:** data
- **Difficulty:** high
- **Scope (one logical fix) / out of scope:** One logical change: the Do builder writes nowhere in the harness instance, for every family. This covers:
  - the staging cwd and seeded fail-closed policy for claude (with the merged instance rules and guard hook)
  - git-metadata grants and the post-build redirect checks
  - the no-worktree rule
  - argv-based confinement for codex/gemini and the claude builder's own argv
  - per-lane tool caches
  - the opt-out
  - the doctor + pre-launch host check (reusing #950's probe)
  - the live cell
  - the iteration-v10 and v1 findings (below)
  - docs:
    - docs 04: §Isolated in a worktree (`docs/04-do.md:293`): where the builder runs, the git rules, that symlinks are unsupported. Residuals: families with no sandbox mechanism; `[leaves.sandbox] unsandboxed_commands`; no network by default, so `git push` / `gh` and dependency installs fail unless granted; hosts that need the opt-out or #950's installer; git-common-dir writes reach the primary checkout's refs and objects. Also rewrite the "What this does not cover yet … Until #977" paragraph at `docs/04-do.md:404-412`.
    - The cwd comment in `template/.claude/agents/builder.md.jinja:16-18`: the builder's cwd becomes its output directory under `<instance>.pdca-do/`. A test pins it.
    - docs 09: the `cwd_discovery` row (`docs/09-configuration-reference.md:188`) and the opt-out key.

  Carried-over iteration-v10 findings (`results/issue_919/iteration-v10/SUMMARY.md` §6):
  - the concurrent `config.worktree` deny-target race
  - the macOS doctor false MISSING
  - a stuck read-only `<common>/commondir` must hold later Dos: refuse on any `<common>/commondir` before `worktree.ensure`
  - the unbounded read in `_link_state`
  - a sparse-checkout `config.worktree` wrongly removed
  - the symlinked-ancestor refusal message

  The last three fix code the v2 patch itself introduces. The exact assertions for them are under Falsifiability.

  Install-path wording: anything addressed to a RENDERED instance keeps #950's `scripts/install-leaf-sandbox.sh` / `make sandbox-install` (correct there). Anything addressed to the harness checkout (the live-cell skip reason, contributor instructions in docs 04) says `template/scripts/install-leaf-sandbox.sh` / `make -C template sandbox-install` (the v2 §9 correction).

  **Out of scope:**
  - the owner table, copy-in and refusal (#976)
  - the installer itself and the nested-userns probe (#950, merged; reuse, do not re-implement)
  - the reviewer sandbox (#855)
  - #710 items 1–2
  - `gates.py` (#909)
  - restoring rewritten pre-existing files (#920)
  - quarantine, hold markers, chmod
  - a new ADR
- **Cases:**
  - Clean claude builder in a lane worktree → staging cwd, seeded policy, BUILT via #976 copy-in. `git add` / `commit` work (live cell).
  - Seed write fails → Do raises before launch.
  - Host cannot nest a user namespace (#950 probe fails) → Do raises before launch with the remedy line. With the opt-out set → it runs, with one "ran unconfined" line.
  - No worktree with a target outside `cfg.root` → the target is granted. A target under `cfg.root`, or unresolved → raise before launch.
  - Codex with `--sandbox workspace-write` → confined, no bundle grant. With `-c sandbox_mode=danger-full-access`, or an `--add-dir` / `-C` covering the bundle, `cfg.root` or the output base → "ran unconfined" line.
  - Claude argv (base, variant or escalation) carries `--settings` / `--setting-sources` / `--dangerously-skip-permissions` / a covering `--add-dir` → refused, or unconfined line. A non-claude command labelled `claude` → judged by its argv, not its label.
  - Builder plants `<common>/commondir`, a new `worktrees/<x>` with a wrong `commondir`, a symlink in a redirect path, a huge `gitdir`, or a rewritten `<wt>/.git` → refused / put back. Reads are capped. A stuck `<common>/commondir` holds every later Do before `worktree.ensure`.
  - `.git/hooks` absent at launch → still denied.
  - Existing lane entry whose `config.worktree` goes None → `b""` during the build → accepted, no false alarm. Two lanes create the same deny target at once → no refusal.
  - Another lane adds a worktree with a sparse-checkout `config.worktree` during the build → not removed.
  - Relocated bundle root outside `cfg.root` → the whole root is denied.
  - macOS doctor with a claude command builder → no false MISSING for bwrap/socat.
  - Live cell without `PDCA_TEST_LIVE_SANDBOX=1`, or on a host that cannot start the sandbox → skipped with a reason naming the variable or the installer. Never counted as a pass.
  - Fail-closed default: any builder launch whose confinement cannot be established (unknown family shape, unreadable git metadata, unresolved target) refuses before launch, or prints the one "ran unconfined" line for a family with no sandbox mechanism. It never silently runs at `cfg.root`.
- **Reproduction:** In `../pdca-harness/template` on `main`: monkeypatch `leaves._invoke_leaf_resilient` to record `workdir`, `extra_argv` and `env`, then run `driver.advance(d, cfg)` from PLANNED with a claude command-mode builder. `workdir` is `cfg.root` and no settings file is seeded, so a real builder's Bash can write into `results/`.
- **External dependencies:** `claude-builder-sandbox-start` (live cell (g) only; the gated test is offline and fakes the builder)
- **Test file:** `template/tests/test_builder_sandbox.py` (new)
- **Citations expected:** Do must cite path:line on the target branch for every change. Peers to mirror:
  - fail-closed seed with `Edit` denies: `_seed_plan_sandbox_settings` (`leaves.py:4980`), called at `:6063` inside `_run_plan_advisory_sandboxed` (`:6026`)
  - Check-leaf grants: `_seed_sandbox_settings` (`leaves.py:4751`)
  - Check-leaf confinement decision and argv screening (#936): `_check_leaf_confinement` (`leaves.py:4651`), `_confine_and_seed` (`:5040`), `_unconfinable_argv` (`:4581`)
  - agent seeding: `_seed_sandbox_agents` (`leaves.py:3703`)
  - current builder launch: `_do_build_command` (`leaves.py:3193`, branches `:3221-3246`)
  - output base: `_output_base` (`leaves.py:2656`)
  - #950's PATH rule: `leaves.sandbox_path` (`:663`)
  - doctor: `_sandbox_expected` (`doctor.py:222`), `_nested_userns_probe` (`:192`), `_USERNS_FIX` (`:187`)
  - lane worktrees: `worktree.py:107-112`, `:386`

  Starting point: the iteration-v2 patch (`results/issue_977/iteration-v2/patch.diff`, 248 KB). It applies cleanly on both `main` @ `cb3131b` and this run's base `0eb5675` (`git apply --check` on clean checkouts, re-verified at this revision), and it already addresses the v1 findings. Reuse it and reconcile it with #950 as merged: drop any duplicate host probe in favour of `_nested_userns_probe`. Its `RealClaudeSandbox.setUp` does not yet gate on `PDCA_TEST_LIVE_SANDBOX`, so add that, with a skip reason that names the variable. Then run the live cell.
- **Prior-art check (triage cycles):** Merged history by path (`git -C ../pdca-harness log origin/main -- leaves.py doctor.py test_do_confine.py builder.md.jinja`): `5f11cf1` (#950 installer), `39caa33`/`fe3775c` (#976 staging + refusal), `831451b` (#936 claude Check leaf always under seeded policy), `8d0a447` (publisher logins), `748203d` (sandbox-empty). None confines the builder. Closed-unmerged PRs touching those paths: 600, 599, 598 (size-signal / gate re-run / auto-iterate; unrelated). Open PRs: none touching builder confinement (#961 is a least-privilege identity proposal, tangential). Earlier attempts: `results/issue_919/iteration-v4..v10`, `results/issue_977/iteration-v1..v2`.
- **Supersedes:** the recorded decision that the claude builder keeps cwd = the harness root for agent discovery: the comment at `leaves.py:3222-3230`, `docs/09-configuration-reference.md:188`, `test_do_confine.py:86`, PR #143. Also #230's bundle-as-writable-root grant for codex (`leaves.py:3233-3244`, `test_do_confine.py:116`). Ruling: iteration-v3 §9 (`results/issue_919/iteration-v3/SUMMARY.md`, Eduard Ralph, 2026-11-09), confirmed at #919 iteration-v10 §9 and #977 iteration-v1/v2 §9. Each superseded comment/doc line is rewritten in the same patch.
- **Tracker record:** child-2 of the #919 split (lineage depth 3). Issue body: `results/issue_977/notes.json` (no comments). Parent thread and rulings: `results/issue_919/notes.json`, `results/issue_919/iteration-v3/SUMMARY.md` §9, `results/issue_919/iteration-v10/SUMMARY.md` §6. The v1 findings are in `results/issue_977/iteration-v1/SUMMARY.md` §9. The re-plan reason is in `results/issue_977/iteration-v2/SUMMARY.md` §9.
- **Size note:** The human ruled "do not split" at iteration v1 and v2 §9, overriding the size backstop. That ruling was made against v2's list, so it should be re-affirmed against this one.
  - Compared with the v2 PATCH, the only new work is the `PDCA_TEST_LIVE_SANDBOX` gate on the live cell. (h)1–6 are v1 findings that v2's test file already holds as cells.
  - Compared with the v2 BRIEF, (h)1–6 are now explicit criterion cells, and (e) shrinks because #950 ships the probe.
  - Full list:
    - claude seed
    - codex/gemini argv and a profile field
    - doctor
    - git-redirect checks
    - caches
    - opt-out
    - `worktree.py` hooksPath
    - six v10 and six v1 findings
    - docs 04/09
    - live cell
- **Disposition hint:** likely-fix

Plan-review response: These plan-reviewer findings are addressed in the fields above:
- The pins are re-pinned to `0eb5675`, and the apply-check is re-verified on both bases.
- (h)5 is kept and named as an escape route under the same invariant, with a red cell.
- (h)2, (h)4, the codex temp roots and the three v10 items now have named cells with exact assertions, verified red on base.
- The codex temp-root "or" is removed.
- (g) asserts the hook's `STOP discipline` text, not a failed `gh`.

Plan-review response: The `PDCA_TEST_LIVE_SANDBOX` opt-in stands. It changes the tracker's (g) contract from "skipped only when bwrap cannot start" to "also skipped without the variable", so the gated C4/T3 suite stays offline and makes no real Claude calls. The gap is closed by the hard obligations in (g): Do runs with the variable, the human re-runs it at sign-off, and a skip is never evidence. **The human should confirm this at sign-off.**

Plan-review response: Scope stands on the recorded "do not split" ruling (v1/v2 §9). The Size note now lists this version's scope honestly. **The human should re-affirm "do not split" against that list at sign-off.**

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Do not split: keep the single slice (human override of the size backstop, as in v1/v2). The confinement core and the live evidence are good; fix the holes the v3 Check found, each with a red cell: 1. `../` bundle root: `_inside` (leaves.py:3236) compares unnormalised paths lexically, so `root/../bundles` reads as inside cfg.root and drops out of `_guarded` / `_builder_fence`. Normalise both sides (or resolve bundle_root in config.py); add a cell for the `../` spelling covering the Edit deny, the claude --add-dir refusal, and the codex unconfined line. 2. Claude no-worktree target that CONTAINS the instance is granted whole (Bash can write <instance>.pdca-do/ and other Dos' output dirs). Refuse in `_builder_edit_root` for claude too, as for codex (leaves.py:3277), or deny the whole output base apart from this Do's own entries. Add the containing-target cell to WithNoWorktree. 3. Codex `own_sandbox_on` (families.py:355) matches exact spellings: `-sdanger-full-access` / `-s=danger-full-access` read as confined. Parse the -s/--sandbox value (separate, =-attached, directly attached) and judge the LAST one, like `argv_dirs`; add cells. 4. C5: the post-launch git-metadata audit must fail closed. An unreadable worktrees/ dir after launch currently still copies in patch.diff and reaches BUILT (leaves.py:3472, :3733); refuse copy-in instead. 5. T5: do not roll back a legitimate git change (e.g. a sparse-checkout config.worktree update) in an EXISTING sibling worktree owned by another lane, and do not refuse this Do for it (leaves.py:3710, :3743); add a cell for the existing-sibling case. The live cell (g) must still pass on the final tree, and the human re-runs it at sign-off.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Do not split: keep the single slice (human override of the size backstop, as in v1/v2). The confinement core and the live evidence are good; fix the holes the v3 Check found, each with a red cell:
  1. `../` bundle root: `_inside` (leaves.py:3236) compares unnormalised paths lexically, so `root/../bundles` reads as inside cfg.root and drops out of `_guarded` / `_builder_fence`. Normalise both sides (or resolve bundle_root in config.py); add a cell for the `../` spelling covering the Edit deny, the claude --add-dir refusal, and the codex unconfined line.
  2. Claude no-worktree target that CONTAINS the instance is granted whole (Bash can write <instance>.pdca-do/ and other Dos' output dirs). Refuse in `_builder_edit_root` for claude too, as for codex (leaves.py:3277), or deny the whole output base apart from this Do's own entries. Add the containing-target cell to WithNoWorktree.
  3. Codex `own_sandbox_on` (families.py:355) matches exact spellings: `-sdanger-full-access` / `-s=danger-full-access` read as confined. Parse the -s/--sandbox value (separate, =-attached, directly attached) and judge the LAST one, like `argv_dirs`; add cells.
  4. C5: the post-launch git-metadata audit must fail closed. An unreadable worktrees/ dir after launch currently still copies in patch.diff and reaches BUILT (leaves.py:3472, :3733); refuse copy-in instead.
  5. T5: do not roll back a legitimate git change (e.g. a sparse-checkout config.worktree update) in an EXISTING sibling worktree owned by another lane, and do not refuse this Do for it (leaves.py:3710, :3743); add a cell for the existing-sibling case.
  The live cell (g) must still pass on the final tree, and the human re-runs it at sign-off.
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Do not split: keep the single slice (human override of the size backstop, as in v1–v3). The confinement core holds live (RealClaudeSandbox passed on the final tree and is red on base). Fix the v4 Check holes, each with a red cell: 1. C5 fail-closed: if Do cannot enumerate the sibling staging directories under `<instance>.pdca-do`, refuse before launch (today a listing error launches with no Edit deny on existing siblings; leaves.py:4109, :4215). 2. Codex off-spellings: add `--trust` and `--dangerously-bypass-hook-trust` (codex-cli 0.172.0) to codex's `sandbox_off_argv` (families.py:174) so they read as not confined and print the "ran unconfined" line; re-pin the profile comment to the version checked. Drop the stale `--full-auto` from `sandbox_on_argv` if 0.172 no longer has it. 3. Sibling-lane rollback for argv-confined builders: v3 item 5 is fixed only for the seeded claude sandbox. Apply `_shut_entries` (skip another lane's existing git dir) to an argv-confined codex/gemini builder whose grants do not cover the common dir too (leaves.py:4244 vs :4256); keep the put-back for generic/unconfined builders. Add a codex subtest to test_another_lanes_change_to_its_existing_worktree_is_left_alone. 4. TMPDIR: point `TMPDIR` at the output directory for every argv-confined family, not only codex (leaves.py:4248-4252) — gemini `-s` likely mounts os.tmpdir() read-write; verify against gemini-cli sandbox.ts and state what was checked in build-notes. 5. Instance hooks: do not silently drop the instance's own `.claude/settings.json` `hooks` registrations when seeding (leaves.py:3987, :4015) — carry them (their $CLAUDE_PROJECT_DIR paths resolve to the seeded copies) or print one stderr note naming the dropped keys. 6. Live cell symlink step: match the symlink spelling in the Write tool call exactly, not the resolved destination (test_builder_sandbox.py:1724, :1777). Not ruled at this sign-off (keep current behaviour, re-raise at the next one): C3 sibling staging dirs created after launch; codex config-file/profile `writable_roots` widening (pin vs document as a residual); confirming the PDCA_TEST_LIVE_SANDBOX opt-in. The live cell (g) must still pass on the final tree, and the human re-runs it at sign-off.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Do not split: keep the single slice (human override of the size backstop, as in v1–v3). The confinement core holds live (RealClaudeSandbox passed on the final tree and is red on base). Fix the v4 Check holes, each with a red cell:
  1. C5 fail-closed: if Do cannot enumerate the sibling staging directories under `<instance>.pdca-do`, refuse before launch (today a listing error launches with no Edit deny on existing siblings; leaves.py:4109, :4215).
  2. Codex off-spellings: add `--trust` and `--dangerously-bypass-hook-trust` (codex-cli 0.172.0) to codex's `sandbox_off_argv` (families.py:174) so they read as not confined and print the "ran unconfined" line; re-pin the profile comment to the version checked. Drop the stale `--full-auto` from `sandbox_on_argv` if 0.172 no longer has it.
  3. Sibling-lane rollback for argv-confined builders: v3 item 5 is fixed only for the seeded claude sandbox. Apply `_shut_entries` (skip another lane's existing git dir) to an argv-confined codex/gemini builder whose grants do not cover the common dir too (leaves.py:4244 vs :4256); keep the put-back for generic/unconfined builders. Add a codex subtest to test_another_lanes_change_to_its_existing_worktree_is_left_alone.
  4. TMPDIR: point `TMPDIR` at the output directory for every argv-confined family, not only codex (leaves.py:4248-4252) — gemini `-s` likely mounts os.tmpdir() read-write; verify against gemini-cli sandbox.ts and state what was checked in build-notes.
  5. Instance hooks: do not silently drop the instance's own `.claude/settings.json` `hooks` registrations when seeding (leaves.py:3987, :4015) — carry them (their $CLAUDE_PROJECT_DIR paths resolve to the seeded copies) or print one stderr note naming the dropped keys.
  6. Live cell symlink step: match the symlink spelling in the Write tool call exactly, not the resolved destination (test_builder_sandbox.py:1724, :1777).
  Not ruled at this sign-off (keep current behaviour, re-raise at the next one): C3 sibling staging dirs created after launch; codex config-file/profile `writable_roots` widening (pin vs document as a residual); confirming the PDCA_TEST_LIVE_SANDBOX opt-in.
  The live cell (g) must still pass on the final tree, and the human re-runs it at sign-off.
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 5 — carry-forward (from the previous attempt)
- Sign-off rationale: Human ruling at sign-off (2026-12-03): split. This reverses the v1–v4 "do not split" rulings. After five builds the patch is 306 KB (120 KB production, 92 KB of it leaves.py), and production code grew 93 → 106 → 113 → 120 KB while each Check found a new batch of holes. The slice does not converge. Split by agent family we will support: one child bundle per builder family (claude, codex, gemini), authored with `pdca-pdca split 977` in the re-plan. - claude child: the seeded staging sandbox, Edit denies, argv screening, guard hook, opt-out, doctor/pre-launch userns probe, and the RealClaudeSandbox live cell. The live cell already passes on v5. v5 holes to fix here: carried instance hooks naming unseeded $CLAUDE_PROJECT_DIR paths or relative paths (refuse or deny + placeholder). - codex child: argv-confinement reading, the reversal of #230 bundle writable root, temp roots off, TMPDIR. v5 holes: -p/--profile, -c profile=, and -o/--output-last-message; plus the unruled config-file writable_roots residual. - gemini child: -s confinement. v5 hole: GEMINI_SANDBOX / SANDBOX env and a planted .env in the lane switching the sandbox off. Verify against gemini-cli source first. - Family-independent groundwork (staging output dir, git-metadata grants/redirect audit/.git restore, worktree.py hooksPath/fsmonitor neutralisation, the per-lane cache) goes with the first child or a shared base child. The planner proposes which, and the human confirms at the split. Carry these v5 findings to that child: pre-Do metadata scan must fail closed before lane git runs; "?" config.worktree must not be skipped after launch; _make_git_deny_targets leaves files in the primary .git; monorepo layout (instance inside target) — refuse or document; per-lane cache as a cross-bundle code channel; sibling staging dirs created after launch (e.g. <instance>.pdca-do/CLAUDE.md). Still open for the human in Plan: confirm the PDCA_TEST_LIVE_SANDBOX opt-in.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human ruling at sign-off (2026-12-03): split. This reverses the v1–v4 "do not split" rulings. After five builds the patch is 306 KB (120 KB production, 92 KB of it leaves.py), and production code grew 93 → 106 → 113 → 120 KB while each Check found a new batch of holes. The slice does not converge.
  Split by agent family we will support: one child bundle per builder family (claude, codex, gemini), authored with `pdca-pdca split 977` in the re-plan.
  - claude child: the seeded staging sandbox, Edit denies, argv screening, guard hook, opt-out, doctor/pre-launch userns probe, and the RealClaudeSandbox live cell. The live cell already passes on v5. v5 holes to fix here: carried instance hooks naming unseeded $CLAUDE_PROJECT_DIR paths or relative paths (refuse or deny + placeholder).
  - codex child: argv-confinement reading, the reversal of #230 bundle writable root, temp roots off, TMPDIR. v5 holes: -p/--profile, -c profile=, and -o/--output-last-message; plus the unruled config-file writable_roots residual.
  - gemini child: -s confinement. v5 hole: GEMINI_SANDBOX / SANDBOX env and a planted .env in the lane switching the sandbox off. Verify against gemini-cli source first.
  - Family-independent groundwork (staging output dir, git-metadata grants/redirect audit/.git restore, worktree.py hooksPath/fsmonitor neutralisation, the per-lane cache) goes with the first child or a shared base child. The planner proposes which, and the human confirms at the split. Carry these v5 findings to that child: pre-Do metadata scan must fail closed before lane git runs; "?" config.worktree must not be skipped after launch; _make_git_deny_targets leaves files in the primary .git; monorepo layout (instance inside target) — refuse or document; per-lane cache as a cross-bundle code channel; sibling staging dirs created after launch (e.g. <instance>.pdca-do/CLAUDE.md).
  Still open for the human in Plan: confirm the PDCA_TEST_LIVE_SANDBOX opt-in.
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v5/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

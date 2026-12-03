<!-- pdca:split-proposal v1 -->
# Split proposal — issue 977

<!-- Each child is a COMPLETE brief, not a sketch. A filled Slug alone makes `state.state`
     classify the materialised file as PLANNED, so `pdca flow` skips Plan and sends it
     straight to Do — a child missing `Repo + branch target` then builds successfully and
     has nowhere to publish. Fill every field. -->

<!-- Delimiters are HTML comments, not headings, DELIBERATELY: each child body is a full
     draft brief and may contain arbitrary headings and fenced code blocks, so anything
     that could also appear inside a child cannot be its boundary. `pdca split --accept`
     parses these markers; keep them exactly as written. -->

## Why this slice is oversized

This split is not driven by inherited size. #977 is a child of #919, but the decision rests
on #977's own record. At the v5 sign-off (Eduard Ralph, 2026-12-03) the human ruled to split
by builder family, reversing the "do not split" rulings of v1–v4:

- After five builds the patch is 306 KB.
- Its production part grew 93 → 106 → 113 → 120 KB.
- Each Check found a new batch of holes in a different family's confinement.

At this Plan (2026-12-03) the human confirmed four children: base / claude / codex / gemini.
They also ruled on four points: the tool cache is per-Do, the monorepo layout is refused,
codex `writable_roots` is documented as a residual, and the `PDCA_TEST_LIVE_SANDBOX=1`
opt-in is kept.

Each child has one mechanism, its own spellings to screen and its own red cells:

1. **Base (family-independent).**
   - The no-worktree rule for every family: never run at `cfg.root`.
   - The lane git-metadata audit, which fails closed before and after the builder.
   - The driver's own lane git is made hook-proof.
   - The shared "ran unconfined" line.

   Base does NOT move claude's cwd. In v5 only claude ran from the output directory, and
   moving it there without the seed would lose `--agent builder`, the STOP guard hook and
   the instance deny rules (the reason #143 kept it at the root). That move is child-2's.
   Non-claude families run in the edited tree, as #136 already has them.
2. **Claude.** The cwd moves to the seeded output directory under a fail-closed sandbox
   policy. Also: argv screening, the claude-only git deny targets and tool cache, the
   opt-out, the doctor reuse and the `RealClaudeSandbox` live cell.
3. **Codex.** Confinement is read from argv in every spelling, and the #230 bundle grant is
   reversed.
4. **Gemini.** Confinement is read from argv **and** the environment, verified against the
   gemini-cli source first.

Seams considered and rejected:

- **Merging codex + gemini.** Gemini's open question is the env / `.env` channel, which
  needs a source check. Codex's is its off-spellings plus the #230 reversal. Together they
  would bring back the cross-family churn.
- **Merging base into claude** (three children). That leaves claude as the ~100 KB bulk that
  did not converge.

## Wave sketch

Four waves, strictly stacked, one child each:

- **Wave 1: child-1 (base).** The external prerequisites #976 (PR #997) and #950 (PR #1022 @
  `cb3131b`) are both merged on `main`.
- **Wave 2: child-2 (claude)** depends on child-1. It goes first among the families because
  it is the default builder and its live cell already passes on v5.
- **Wave 3: child-3 (codex)** depends on child-1 and child-2.
- **Wave 4: child-4 (gemini)** depends on child-1 and child-3.

The three family children all edit the builder launch in `leaves.py` (`_do_build_command`,
`:3190`) and `families.py`. Built in parallel, they would be built blind on one base and
collide at the fold. So the `Depends on:` chain fixes their order, and the pairwise
`Conflicts with:` keeps them apart even if a dependency is relaxed later.

Each child ships its own test file. A reverted production change in one child then cannot
turn another child's cells red at its own C4 gate.

After all four children are COMPLETE, cleanup closes #977. Re-check #920 once child-1 lands.

<!-- pdca:child child-1 -->
- **Slug:** builder-sandbox-base-no-root-and-git-audit
- **Defect / goal:** #976 (PR #997) narrowed what is *copied* from the builder's output directory (`_output_base`, `template/src/pdca_harness/leaves.py:2653`), not where the builder runs or what it can reach.
  - **No worktree.** With no worktree, every family runs in place at `cfg.root` (`leaves.py:3243`), so a builder can rewrite any bundle under `results/` (`docs/04-do.md:404-412`).
  - **Lane git metadata.** A lane's git metadata lives under the PRIMARY `.git` (`template/src/pdca_harness/worktree.py:107-112`, `:386`). Nothing audits it, so a builder can plant a `worktrees/*` redirect, rewrite `<wt>/.git`, or set a relative `core.hooksPath` / `core.fsmonitor` that the driver's next lane git (`worktree._git`, `worktree.py:70`; `reset --hard` / `clean` at `:379`) then runs unsandboxed as the driver.
  - **Goal.** No builder of any family ever runs at `cfg.root`. A lane's git metadata cannot be turned into a redirect or a code path the driver executes.
- **Success criterion:** In the gated suite, with a faked builder (`leaves._invoke_leaf_resilient` monkeypatched to record `workdir`, `extra_argv`, `env`) and `driver.advance` from PLANNED:
  - **No worktree** (`worktree.ensure` → None).
    - A target checkout that resolves outside both `cfg.root` and the bundle, and does not CONTAIN the instance, becomes the edited tree. For a non-claude family it is the `workdir`, and it is granted via the family's grounding flag.
    - A target under `cfg.root`, an unresolved target, or a target that contains the instance (monorepo layout; human ruling: REFUSE) makes Do raise before launch. The fake's call count is 0, the bundle stays PLANNED, and the refusal line names the fix.
    - In this child, claude keeps its current cwd when the target is accepted. Child-2 moves it.
  - **Monorepo with a lane.** When the instance lies inside the lane's primary checkout, Do refuses before launch for every family (the v5 probe: `update-ref` on the primary rewrote the instance's `pdca.toml` via publish's `_stash_worktree`).
  - **Pre-Do hold.** Before `worktree.ensure` and before any lane git runs, Do refuses (call count 0) on any of these:
    - a `<common>/commondir`;
    - an existing `worktrees/*` entry whose `commondir` / `gitdir` is wrong, unreadable, or over the read cap;
    - a symlink in a redirect path;
    - a `worktrees/` directory that cannot be listed (fail closed: an injected listing error must NOT read as empty).
  - **Post-build audit.** After the builder stops and before copy-in, Do checks every `worktrees/*` entry's `commondir` / `gitdir` / `config.worktree`, without following links and with capped reads.
    - A new entry is accepted only with the exact bytes `git worktree add` writes (`../..\n`).
    - A wrong, symlinked or oversized redirect refuses copy-in. The symlink refusal names the link's path (JSON-quoted) and `re-create that worktree from its real path`.
    - A `config.worktree` recorded as unreadable or oversized (`"?"`) at launch must still read `"?"` afterwards; it is not skipped.
    - An existing entry whose `config.worktree` goes None → `b""` is accepted.
    - Another lane's legitimate change to its own existing entry (sparse-checkout `config.worktree`) is neither rolled back nor a refusal.
    - A `worktrees/` that cannot be listed after launch refuses copy-in.
  - **`<wt>/.git` restore.** It is recorded before launch and restored, or copy-in is refused, after the build, for every family. A faked builder that rewrites it is caught.
  - **Hooks / fsmonitor.** The target's config sets `core.hooksPath=.husky/_` and `core.fsmonitor=.husky/fsmonitor`. A faked builder plants marker-writing `post-index-change`, `post-checkout`, `reference-transaction` and `fsmonitor` scripts in the lane. The next Do's `worktree.ensure` leaves no marker, because every `worktree._git` call runs with hooks and fsmonitor neutralised.
  - **Unconfined line.** A `generic`-family builder (no sandbox mechanism) prints exactly one "ran unconfined" stderr line per Do, naming its family. Child-2/3/4 reuse this line.
  - **Old tests.** #976's `test_evidence_provenance.py` and the existing `test_do_confine.py` cells still pass.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only: although `priority:P1`, prerequisites #976 and #950 are on `main` alone, so there is no `release/0.59` backport)
- **Reproduction:** In `template/` on `main` @ `cb3131b`:
  1. Monkeypatch `leaves._invoke_leaf_resilient` to record `workdir`.
  2. Make `worktree.ensure` return None and advance a codex command-mode builder from PLANNED. `workdir == cfg.root`.
  3. With a lane, plant `<common>/worktrees/<lane>/commondir` pointing elsewhere, or a `core.fsmonitor` script. The bundle reaches BUILT, and the next `worktree.ensure` runs the script.
- **Scope (one logical fix) / out of scope:**
  - **In scope:**
    - the edited-tree rule (`_builder_edit_root` in v5): the worktree, or with none the target checkout outside `cfg.root`; refuse otherwise, monorepo included;
    - the pre-Do hold and the post-build git-metadata audit, plus the `<wt>/.git` restore;
    - neutralising hooks and fsmonitor in `worktree._git`;
    - the shared "ran unconfined" line;
    - docs: `docs/04-do.md` §Isolated in a worktree (`:293`) covers the edited-tree rule, the git audit, that symlinks are unsupported, the monorepo refusal, and the residual that git-common-dir writes reach the primary checkout's refs and objects. Also rewrite the "Until #977" paragraph (`:404-412`) for what this child closes and what child-2/3/4 still close.
  - **Reuse:** start from the matching parts of `results/issue_977/iteration-v5/patch.diff` (`_builder_edit_root`, `_git_metadata`, `_link_state`, `_git_hold_before_do`, `_git_links`, `_git_redirects`, `_put_back`, `_lane_gitfile_astray`, the `worktree._git` change). Fix the v5 holes named in the criterion.
  - **Out of scope:**
    - moving claude's cwd, the claude seed, `Edit` denies, git deny targets and the tool cache (child-2);
    - codex/gemini argv reading and the #230 reversal (child-3/4);
    - the #976 owner table, copy-in and refusal;
    - the #950 installer and probe;
    - the reviewer sandbox (#855);
    - #710 items 1–2;
    - `gates.py` (#909);
    - restoring rewritten pre-existing files (#920);
    - quarantine, hold markers, chmod;
    - a new ADR.
- **External dependencies:** none
- **Test file:** `template/tests/test_builder_sandbox.py` (new)
- **Difficulty:** high
- **Falsifiability:** The gating C4 gate (`engine/scripts/run-verify.sh`) reverts the production change and keeps the test. Every cell below fails with an AssertionError, not an ImportError: the test imports only modules on `main` and reaches new symbols through `getattr`. On `main` @ `cb3131b` these cells are red:
  - the no-worktree cells, because workdir = `cfg.root` and nothing refuses;
  - the monorepo cell, because nothing refuses;
  - the pre-Do hold, post-build audit and `.git` restore cells, because nothing checks and a planted redirect reaches BUILT;
  - the hooksPath/fsmonitor cell, because `worktree._git` honours the lane config and the marker exists;
  - the generic unconfined-line cell, because no line is printed.
- **Citations expected:** Do must cite `path:line` on the target branch for every change. Peers:
  - no-worktree branch: `leaves.py:3243`;
  - `_output_base`: `leaves.py:2653`;
  - `worktree._git`: `worktree.py:70`;
  - lane metadata: `worktree.py:107-112`, `:386`;
  - the reset/clean path: `worktree.py:379`.
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
- **Slug:** builder-sandbox-claude-seeded-policy
- **Defect / goal:** The claude builder runs with cwd = `cfg.root`, `--permission-mode acceptEdits` and unrestricted `Bash` (`template/pdca.toml.jinja:505`; `leaves.py:3218-3228`). Nothing confines its writes, so it can rewrite any bundle under `results/`.
  - **Goal.** The claude builder runs from its #976 output directory under a seeded, fail-closed sandbox policy. It can write only its edited tree (child-1), that tree's git metadata, and its output directory.
  - **Supersedes** #143's "claude keeps cwd = the harness root" (comment at `leaves.py:3218-3228`, `docs/09-configuration-reference.md:188`, `test_do_confine.py:86`). Ruling: #919 iteration-v3 §9, confirmed through #977 v5 §9.
- **Success criterion:** In the gated suite, with a faked builder (same fixture as child-1). For a claude-family command builder:
  - **cwd.** `workdir` is the Do output directory. It is not `cfg.root`, not under it, and not the bundle, with or without a worktree.
  - **Seeded files.** The workdir holds a seeded `.claude/agents/builder.md` and `.claude/hooks/builder_guard.py`, so `--agent builder` resolves and the guard hook registered at `$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py` (`template/.claude/agents/builder.md.jinja:19`) resolves to the seeded copy.
  - **Settings.** The workdir also holds a `.claude/settings.json` with `sandbox.enabled = true`, `sandbox.allowUnsandboxedCommands = false` and `sandbox.failIfUnavailable = true`.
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
  - **Opt-out.** With `[leaves.builder] sandbox = false`, the builder launches with no `sandbox` block. It keeps the staging cwd, the `Edit` denies and the merged rules, and prints child-1's one "ran unconfined" line.
  - **Doctor and pre-launch.**
    - A claude command-mode builder counts in `doctor._sandbox_expected` (`doctor.py:222`), so the `bwrap` / `socat` rows and #950's nested-userns row (`_nested_userns_probe`, `:192`) fire for it. They are Linux-only, so there is no false MISSING on macOS.
    - Do runs the same probe before launching a sandboxed claude builder; it does not add a second one. On failure it raises before launch with one line naming `_USERNS_FIX` (`:187`) or the opt-out.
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
    - **Must succeed.** `git add` / `git commit` in the worktree.
    - **Guard hook.** `gh pr ready 1` must carry the hook's own text `Blocked by the builder STOP discipline` (`template/.claude/hooks/builder_guard.py:41`). A failed `gh` alone does not count.
    - **Counting.** Background Bash results are skipped, and counters reset per spawn.
    - **Who runs it.** Do MUST run `cd "$PDCA_WORKTREE/template" && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox` and paste the full output into build-notes. A skip is never evidence. The human re-runs it at sign-off, and sign-off does not accept without a passing run.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport)
- **Reproduction:** In `template/` on child-1's result, monkeypatch `leaves._invoke_leaf_resilient` and advance a claude command-mode builder from PLANNED in a lane. `workdir` is `cfg.root`, no `.claude/settings.json` is seeded, and the argv is not screened, so a real builder's Bash can write into `results/`.
- **Scope (one logical fix) / out of scope:**
  - **In scope:**
    - claude's cwd move to the output directory;
    - the seed (agents, guard hook, settings with sandbox and denies, merged instance rules, carried-hook handling);
    - git deny rules by spelling;
    - the per-Do tool cache;
    - claude argv screening (own argv, variants, escalation);
    - the opt-out key;
    - the doctor and pre-launch reuse of #950's probe;
    - the live cell;
    - rewriting `test_do_confine.py:86`;
    - the cwd comment in `template/.claude/agents/builder.md.jinja:16-18` (the cwd becomes the output directory under `<instance>.pdca-do/`; a test pins it);
    - docs 09 (the `cwd_discovery` row, `docs/09-configuration-reference.md:188`, and the opt-out key);
    - the docs 04 residuals: `[leaves.sandbox] unsandboxed_commands`, no network by default (so `git push` / `gh` / dependency installs fail unless granted), and hosts that need the opt-out or #950's installer.
    - Install-path wording: anything addressed to the harness checkout says `make -C template sandbox-install`. A rendered instance keeps `make sandbox-install`.
  - **Reuse:** the claude parts of `results/issue_977/iteration-v5/patch.diff` (`_seed_builder_project`, `_seed_builder_settings`, `_edit_denies`, `_instance_permission_rules`, `_instance_hooks`, `_unconfinable_builder_argv`, `_builder_argv_hold`, `_output_siblings`, `_sandbox_host_problem`, `_builder_sandbox_expected`) and its `RealClaudeSandbox`. Replace `_make_git_deny_targets` with spelling-only denies, and replace `_tool_cache` with a per-Do cache.
  - **Out of scope:**
    - child-1's edited-tree rule and git audit;
    - codex/gemini (child-3/4);
    - #950's installer and probe internals;
    - the reviewer sandbox (#855);
    - `gates.py` (#909);
    - #920;
    - a new ADR.
- **External dependencies:** `claude-builder-sandbox-start` (live cell only; every gated test is offline and fakes the builder)
- **Test file:** `template/tests/test_builder_sandbox_claude.py` (new)
- **Difficulty:** high
- **Falsifiability:** The gating C4 gate reverts the production change and keeps the test. It applies on child-1's folded result (`$PDCA_VERIFY_BASE` in wave 2). Every claude cell is red there with an AssertionError: `workdir` is `cfg.root`, nothing is seeded, the env has no cache variables, the argv is not screened, the doctor ignores a claude builder, and there is no pre-launch probe. The real sandbox is shown only by the live cell, which is not gated. This host can start it: #950's installer ran on 2026-12-03, and the `claude-builder-sandbox-start` doctor row passes.
- **Citations expected:** Do must cite `path:line` on the target branch for every change. Peers to mirror:
  - `_seed_plan_sandbox_settings` (`leaves.py:4977`), a fail-closed seed with `Edit` denies;
  - `_seed_sandbox_settings` (`:4748`);
  - `_confine_and_seed` (`:5037`);
  - `_check_leaf_confinement` (`:4648`);
  - `_unconfinable_argv` (`:4578`);
  - `_seed_sandbox_agents` (`:3700`);
  - doctor `_sandbox_expected` (`doctor.py:222`), `_nested_userns_probe` (`:192`), `_USERNS_FIX` (`:187`).
- **Depends on:** child-1
- **Conflicts with:** child-3, child-4
<!-- pdca:end child-2 -->

<!-- pdca:child child-3 -->
- **Slug:** builder-sandbox-codex-argv-confinement
- **Defect / goal:** #230 gives the codex builder the bundle as an extra writable root (`leaves.py:3229-3241`). Its confinement is inferred from having a grounding flag, not read from its argv. So a codex builder can write its own bundle, and an argv that switches its sandbox off or widens it goes unnoticed.
  - **Goal.** Read codex confinement from its argv in every spelling, stop granting the bundle, and keep it off shared temp roots.
  - **Supersedes** #230 (`test_do_confine.py:116`).
- **Success criterion:** In the gated suite, with a faked builder (same fixture as child-1). For a codex-family command builder:
  - **Grants.** `extra_argv` grants no bundle path. The builder keeps its edited tree as cwd (child-1), its output directory, and the tree's git dirs.
  - **Confined.** It reads as confined only from `--sandbox workspace-write|read-only` or from `-s` with that value in every spelling (separate, `=`-attached, directly attached; the LAST value wins), or from `-c sandbox_mode=workspace-write|read-only` (`-c k=v`, `-ck=v`, `--config k=v`, `--config=k=v`).
  - **Off or widened.** Each of these prints exactly one "ran unconfined" stderr line (child-1's line; #976's refusal still applies):
    - `-s danger-full-access` in any spelling;
    - `-c sandbox_mode=danger-full-access`;
    - `-c default_permissions=…`;
    - `--dangerously-bypass-approvals-and-sandbox`;
    - `--trust`;
    - `--dangerously-bypass-hook-trust`;
    - `-p` / `--profile`;
    - `-c profile=…`;
    - `-o` / `--output-last-message`;
    - a builder-argv `--add-dir` / `-C` / `--cd` that covers `cfg.root`, a bundle or the output base.
  - **Temp roots.** A confined argv carries `-c sandbox_workspace_write.exclude_slash_tmp=true` and `-c sandbox_workspace_write.exclude_tmpdir_env_var=true`, and the launch env's `TMPDIR` is the output directory.
  - **Profile fields.** These flags come from new family-profile fields, validated like the existing `families.py` fields. A malformed override is rejected with the same message shape.
  - **Residual.** `writable_roots` in `~/.codex/config.toml` widens codex without any argv. It is documented as a residual in `docs/04-do.md`, not pinned (human ruling).
  - **Version.** build-notes names the codex-cli version the spellings were checked against (0.172.0 or later). The profile comment is re-pinned to it, and `--full-auto` is dropped if that version no longer has it.
  - **Old-contract tests.** `test_do_confine.py:116` is rewritten to the new contract.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport)
- **Reproduction:** In `template/` on `main` @ `cb3131b`, monkeypatch `leaves._invoke_leaf_resilient` and advance a codex command-mode builder from PLANNED in a lane. `extra_argv` grants the bundle as a writable root, and `-s danger-full-access` or `-p wide` in the builder argv launches with no line.
- **Scope (one logical fix) / out of scope:**
  - **In scope:**
    - codex argv confinement reading, plus the off-spellings and widening;
    - reversing #230 (rewrite `test_do_confine.py:116`);
    - temp roots and `TMPDIR`;
    - the new `families.py` profile fields and their validation;
    - the docs 04 residual note;
    - the `pdca.toml.jinja` comments for the new keys.
  - **Reuse:** the codex parts of `results/issue_977/iteration-v5/patch.diff` (`families.own_sandbox_on`, `_values_split`, `_overrides_normalized`, `argv_dirs`, `argv_widening`, `widening`, `_spelling_list`). Fix the v5 holes (`-p`, `-c profile=`, `-o`).
  - **Out of scope:**
    - child-1's base work;
    - claude (child-2) and gemini (child-4);
    - pinning `~/.codex/config.toml` `writable_roots`;
    - `gates.py` (#909);
    - #920;
    - a new ADR.
- **External dependencies:** none
- **Test file:** `template/tests/test_builder_sandbox_codex.py` (new)
- **Difficulty:** medium
- **Falsifiability:** The gating C4 gate applies on child-2's folded result (`$PDCA_VERIFY_BASE` in wave 3). With the production change reverted, every codex cell is red with an AssertionError:
  - the bundle is granted;
  - confinement is read from the grounding flag, so no off-spelling prints a line;
  - the argv has no temp-root flags, and `TMPDIR` is unset.
- **Citations expected:** Do must cite `path:line` on the target branch for every change: the #230 grant (`leaves.py:3229-3241`), the codex profile (`families.py:110-122`), the existing profile-field validation in `families.py`, and `_unconfinable_argv` (`leaves.py:4578`) as the parsing peer.
- **Depends on:** child-1, child-2
- **Conflicts with:** child-2, child-4
<!-- pdca:end child-3 -->

<!-- pdca:child child-4 -->
- **Slug:** builder-sandbox-gemini-argv-and-env-confinement
- **Defect / goal:** Nothing reads the gemini builder's confinement from its argv (`-s` / `--sandbox`). Its environment can also switch the sandbox off silently: `GEMINI_SANDBOX` / `SANDBOX` inherited into the launch env, or a `.env` left in the lane by an earlier builder. A reused lane is cleaned with `clean -ffdq` and no `-x` (`worktree.py:379`), so an ignored `.env` survives into the next bundle's Do.
  - **Goal.** Gemini reads as confined only when its argv turns the sandbox on AND nothing in its environment can turn it off.
- **Success criterion:** In the gated suite, with a faked builder (same fixture as child-1). For a gemini-family command builder:
  - **Source check first.** Before coding, Do reads gemini-cli's `sandboxConfig.ts` (`getSandboxCommand`) and its `loadEnvironment`, and records the precedence of argv, process env and `.env`. build-notes cites the file, the repo revision and the lines.
  - **Argv.** Confinement is read from `-s` / `--sandbox` (and `--sandbox=<value>` if the source accepts it). An argv without it, or one that turns it off, prints exactly one "ran unconfined" stderr line (child-1's line).
  - **Environment.** The launch env pins `GEMINI_SANDBOX` to the confined value and drops `SANDBOX`. If the source shows that pinning cannot win over `.env`, Do prints the unconfined line instead whenever `GEMINI_SANDBOX` / `SANDBOX` is set or a lane `.env` names either. The cells cover:
    - `GEMINI_SANDBOX=false` in `os.environ`;
    - `SANDBOX=1` in `os.environ`;
    - a lane `.env` holding `GEMINI_SANDBOX=false`.
    None of them may launch as confined without the line.
  - **Temp.** `TMPDIR` is the output directory.
  - **No bundle grant.** The builder gets no bundle grant. `--include-directories` never covers `cfg.root`, a bundle or the output base; if it does, the unconfined line is printed.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport)
- **Reproduction:** In `template/` on `main` @ `cb3131b`, monkeypatch `leaves._invoke_leaf_resilient` and advance a gemini command-mode builder from PLANNED with `GEMINI_SANDBOX=false` in the environment. It launches with the variable passed through, and no line is printed.
- **Scope (one logical fix) / out of scope:**
  - **In scope:**
    - gemini argv confinement;
    - launch-env handling of `GEMINI_SANDBOX` / `SANDBOX`;
    - the `.env` guard;
    - `TMPDIR`;
    - any gemini profile fields in `families.py`, validated like the existing ones;
    - a docs 04 note on gemini's confinement and its residuals.
  - **Reuse:** the gemini parts of `results/issue_977/iteration-v5/patch.diff`. Fix the v5 env / `.env` hole.
  - **Out of scope:**
    - child-1's base work;
    - claude (child-2) and codex (child-3);
    - changing gemini-cli itself;
    - `gates.py` (#909);
    - #920;
    - a new ADR.
- **External dependencies:** none (the gemini-cli source check is a reading task cited in build-notes; every gated test fakes the builder)
- **Test file:** `template/tests/test_builder_sandbox_gemini.py` (new)
- **Difficulty:** medium
- **Falsifiability:** The gating C4 gate applies on child-3's folded result (`$PDCA_VERIFY_BASE` in wave 4). With the production change reverted, the argv, env and `.env` cells are red with an AssertionError: no argv check exists, the env passes through unchanged, and no line is printed.
- **Citations expected:** Do must cite `path:line` on the target branch for every change, plus the gemini-cli file, revision and lines checked for precedence. Peer: the gemini profile (`families.py:123-127`).
- **Depends on:** child-1, child-3
- **Conflicts with:** child-2, child-3
<!-- pdca:end child-4 -->

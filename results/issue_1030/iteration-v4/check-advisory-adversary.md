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

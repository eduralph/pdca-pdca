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

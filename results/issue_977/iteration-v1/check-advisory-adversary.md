# Adversarial review — issue_977 (confine the Do builder to its staging sandbox)

Scope: `patch.diff` against the patched tree at `$PDCA_TARGET`. I re-ran two probes offline from this leaf's scratch directory (`scratch/race_probe.py`, `scratch/argv_probe.py`). Both reuse the bundle's own `_Lane` / `_Fake` fixture and call production `pdca_harness`. I also ran one plain-git check.

## Refutations

- NEEDS-HUMAN [impl] — **A false refusal when another lane's first sandboxed Do starts during this build, and it removes that lane's deny target.** The bug, step by step:
  - `template/src/pdca_harness/leaves.py:3585` records, for every lane git dir under `worktrees/` that exists at launch, its `config.worktree` as `None` when it is absent.
  - `leaves.py:3673-3675` then treats any change from `None` as a redirect: it calls `fix(f, None)`, which deletes the file and refuses copy-in.
  - That other lane's own pre-launch step, `_make_git_deny_targets(git.protected)` at `leaves.py:3953`, creates exactly that file empty (`config.worktree` is in `_GIT_DENIED_ABSENT`, `leaves.py:3306`).

  **Concrete case:** lane B's worktree already exists but has no `config.worktree`. This is true of every lane worktree the pre-change harness made, since worktrees are reset and reused (`worktree.py:12-13`). It is also true of any lane whose last Do was codex or `sandbox = false`; neither makes deny targets. Lane B's Do launches while lane A's builder runs.

  **Reproduced:** `scratch/race_probe.py` runs B's step with the production functions. A's stderr then reads `".../worktrees/other-lane/config.worktree" … was changed while the builder ran; removed.`, then `Do refused`, and the bundle stays PLANNED. B's deny target is gone, so B's own after-check sees its recorded `b""` missing and refuses B as well.

  **Test gap:** `template/tests/test_builder_sandbox.py:878-889` (`test_another_lanes_empty_deny_target_is_no_false_alarm`) covers only a NEW entry with a hand-written empty file, so it never reaches the `f in before` branch. This is the carried-over "concurrent `config.worktree` deny-target race" finding, still open for existing lanes.

  **Fix:** in the `f in before` branch, accept `config.worktree` going from `None` to `b""`, the same rule the new-entry branch already applies. Add a test that drives the existing-entry path through `_make_git_deny_targets`.

- NEEDS-HUMAN [human] — **A worktree-relative `core.hooksPath` (husky's `.husky/_`) lets a sandboxed builder run code as the driver.** The new invariant says otherwise:
  - The comment at `leaves.py:3293-3297` and docs `docs/04-do.md:474-478` say that what git runs stays read-only to the builder, because "the driver runs git on the lane outside any sandbox".
  - But a relative `core.hooksPath` in the primary's `config`, which the builder cannot change, resolves against the root of whichever worktree git runs in. The lane worktree is writable by design.
  - Checked with git 2.53: `core.hooksPath=.husky/_` in the primary, an untracked `.husky/_/post-index-change` planted in a linked worktree, then `git reset -q --hard main` ran the hook.
  - The driver runs that same `reset --hard` in the lane before `clean`, outside any sandbox: at `template/src/pdca_harness/worktree.py:260` and `:330` (gate reads) and `:379` (the next Do's `ensure`).

  So on any husky-managed target a "confined" claude builder can get code run with the driver's rights, and that code can write any bundle. The "What this does not cover" list (`docs/04-do.md:519-529`) does not mention it. It is a scope call because the fix reaches the driver's git calls in `worktree.py` and the gates (`gates.py` is out of scope, #909). Options: run lane git with `-c core.hooksPath=<empty dir>` and `core.fsmonitor=false`; refuse when `core.hooksPath` resolves into the edited tree; or document it as a residual.

- NEEDS-HUMAN [impl] — **The claude builder's own argv is never read, so an argv that undoes the seeded policy still counts as sandboxed.**
  - **Where:** in `_builder_launch`, the cwd-discovery branch (`leaves.py:3923-3978`) never looks at `builder.argv`. Only the codex/gemini branch does (`leaves.py:3995-3996`).
  - **Reproduced:** `scratch/argv_probe.py` uses builder argv `claude -p --settings '{"sandbox":{"enabled":false}}' --add-dir /`. Do launches it as sandboxed: the seed says `enabled: true`, `extra_argv` adds only `--add-dir <wt> --setting-sources project`, and no "ran unconfined" line is printed.
  - **Contrast:** the #936 Check-leaf screen `_unconfinable_argv` (`leaves.py:5441`) rejects the same argv at `argv[2] "--settings"`.
  - **Effect (not run live here):** in Claude Code, command-line `--settings` outranks project settings, and `--setting-sources` does not govern it, so the seeded `sandbox.enabled` scalar would be overridden. An `--add-dir` over `<instance>.pdca-do/` would also widen Bash writes into other lanes' output directories, which copy-in reads from. That base is in codex's `protected` list (`leaves.py:3994`) but not in claude's `denyWrite`.
  - **Brief:** (c) says a builder argv that widens over the instance "counts as not confined", and the invariant must hold "for every builder family".
  - **Fix:** apply the Check-leaf screen, or at least `--settings`, `--add-dir` covering a guarded path or the output base, `--setting-sources` and `--dangerously-skip-permissions`, to every claude builder, variant and escalation argv. Then set `unconfined` or refuse.

- NEEDS-HUMAN [human] — **No live evidence was gathered; the sandbox claim is unproven on this host (toolchain or host limit, so this verdict is provisional).**
  - The C4 green leg shows `test_builder_sandbox` as `Ran 49 tests … OK (skipped=1)` (`gate-logs/C4-verify.log:25-27`). The skip is `RealClaudeSandbox`, through `template/tests/test_builder_sandbox.py:1015-1023`.
  - Every gated cell asserts only the seeded JSON and argv against a faked `_invoke_leaf_resilient`. None shows that bwrap actually refuses a Bash, Write or interpreter write into the bundle.
  - Likewise unproven: that `--setting-sources project` really ignores a worktree `.claude/settings.json` (or an `--add-dir` dir's), that `builder_guard` fires from the staging cwd, and that `doctor._NESTED_SANDBOX_PROBE` reproduces what `apply-seccomp` does. The probe is the author's re-implementation, checked only against its own mocks (`test_the_probe_runs_the_whole_start_and_names_what_failed`).
  - `check-gates.json` shows `"overall": "pass"`, but per brief (g) sign-off must stay at AWAITING_SIGNOFF until a passing run of this cell is recorded on a host with #950 installed.

## Attempted and could not refute

- **Red→green is real and runs production code.** The red leg fails on assertions reached through `getattr` (`gate-logs/C4-verify.log:116-526`; for example `GitRedirects`, `OtherFamilies`, `Doctor`), not on import errors. C5 confirms the test imports `pdca_harness`. These cells are not tautologies: each drives `leaves.do_build` end to end.
- **Codex confinement reading holds.** `-c sandbox_mode="danger-full-access"` beside `--full-auto` gives off, as does `--yolo`. A relative `--add-dir ../instance` is resolved against cwd and every `-C` base. `-sdanger-full-access` and similar unlisted spellings fail toward off.
- **Git redirect cases hold.** A huge sparse `gitdir`, a symlink on a redirect path, a planted common `commondir`, and a `commondir` held read-only are each refused or held before `worktree.ensure`.
- **Opt-out, doctor and seed failures hold.** The opt-out is strict (only the unquoted boolean `false` turns it off). macOS skips the bwrap and socat rows. A seed write failure refuses before launch and drops the output directory.
<!-- pdca:leaf-complete -->

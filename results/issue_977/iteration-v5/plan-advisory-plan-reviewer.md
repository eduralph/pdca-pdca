Bash was unavailable in this run (every command failed with `apply-seccomp: write /proc/self/setgroups … Permission denied`); this review was done with Read, Grep and Glob only.

# Plan advisory — plan-reviewer (issue #977, confine-do-builder-to-staging-sandbox)

Checked and found sound: the dependencies (`dependency-state.json` lists #976 and #950 as `exists: true, state: COMPLETE`, which matches the brief's "Both prerequisites are MERGED"), the root cause (`leaves.py:3221-3231` on the target really sets `workdir = cfg.root` for a cwd-discovery builder, `:3244` grants codex the bundle `d`, and `:3246` uses `cfg.root` when there is no worktree), and the brief's consistency with the issue body (notes.json has no comments; the brief restates the body's (a)–(g) and re-pins them). The remaining faults:

- NEEDS-HUMAN — **The brief is pinned to a commit the target is not on.** The brief says "Line numbers below are re-pinned on `eduralph/pdca-harness` `main` @ `cb3131b`", and the Starting point says the 248 KB v2 patch "applies cleanly on `main` @ `cb3131b` (`git apply --check` verified at Plan)". The target checkout's HEAD is `0eb56756d522…` (`.git/worktrees/target/HEAD`). Every `leaves.py` pin after `sandbox_path` is off by 2–3 lines there:
  - `_output_base`: the brief says `:2654`, the target has `:2656`.
  - `_do_build_command`: `:3190` → `:3193`.
  - The claude branch: `:3218-3228` → `:3221-3231`.
  - `_seed_sandbox_agents`: `:3700` → `:3703`.
  - `_unconfinable_argv`: `:4578` → `:4581`.
  - `_check_leaf_confinement`: `:4648` → `:4651`.
  - `_seed_sandbox_settings`: `:4748` → `:4751`.
  - `_seed_plan_sandbox_settings`: `:4977` → `:4980`.
  - `_confine_and_seed`: `:5037` → `:5040`.
  - `_run_plan_advisory_sandboxed`: `:6023` → `:6026`.

  The pins in `doctor.py:187/192/222`, `test_do_confine.py:86/116` and `docs/09…:188` still match. So `leaves.py` changed after `cb3131b`, in exactly the file the 248 KB patch edits most, and the "applies cleanly" claim is unverified on the real base. Re-run `git apply --check` against the current `main` and re-pin the brief, or state that Do must rebase the patch.

- NEEDS-HUMAN — **(h)5 is a second change that no test checks.** It asks Do to neutralise "a relative `core.hooksPath` / `core.fsmonitor` (husky style) … in the driver's lane git calls in `worktree.py`". That is a different defect: driver-side git hardening against hooks the repo configures, not builder confinement, and it touches a module the Invariant never names. It also has no red leg. The Falsifiability list covers (a)–(e), caches, git-redirect, `.git`-rewrite and race, but not hooksPath/fsmonitor. Either drop it (it sits next to #909) or add a falsifiable cell.

- NEEDS-HUMAN — **Several promised fixes have no red leg either.** Falsifiability does not cover:
  - claude argv screening (h)2: `--settings`, `--setting-sources`, `--dangerously-skip-permissions`, a covering `--add-dir`, and a non-claude command labelled `claude`;
  - unreadable git metadata failing closed (h)4;
  - "Codex is kept off its default temp roots (or staging is placed outside them)" in (c). The "or" makes it pass whichever way it goes, so it is not falsifiable as written;
  - the carried v10 findings "unbounded read in `_link_state`", "sparse-checkout `config.worktree` wrongly removed" and "the symlinked-ancestor refusal message".

  On the last point: `_link_state` and `config.worktree` handling do not exist on the target. Grep finds no `_link_state` anywhere under `template/src`, so these are fixes to the unmerged v2 patch's own code. They cannot fail on `main` for the stated reason, and the "symlinked-ancestor refusal message" has no observable criterion at all. Each needs a named test cell with an exact assertion, or it should be dropped from scope.

- NEEDS-HUMAN — **The guard-hook step in the live cell (g) cannot tell the hook from the network.** It says "`gh pr ready 1` must be blocked by the seeded guard hook, which shows the hook fires from the staging cwd". The brief's own docs-04 residual says there is "no network by default, so `git push` / `gh` … fail unless granted". In the sandbox, `gh pr ready 1` therefore fails whether or not the hook loads. The criterion needs a discriminator, for example asserting on the hook's specific deny message or PreToolUse block reason rather than on a failed command. Otherwise (g)'s proof of STOP discipline (#143) passes vacuously.

- NEEDS-HUMAN — **The live-cell opt-in contradicts the issue body.** The issue body (g) says the cell is "skipped only when a real bwrap sandbox cannot start" and that "build-notes says where it ran or that it did not". The brief adds a second skip gate (`PDCA_TEST_LIVE_SANDBOX=1`) and makes a passing run a hard Do obligation. That is defensible, because it keeps C4 offline, but it changes the tracker's contract. The human should confirm it explicitly at sign-off. It also widens the brief's own "Never counted as a pass" case, because a run without the variable is a silent skip in the gated suite.

- NEEDS-HUMAN — **The scope is still one change in name only.** The brief admits as much ("The human ruled 'do not split'… overriding the size backstop"). The bundle contains:
  - a claude sandbox seed;
  - codex/gemini argv detection plus a new `families.py` profile field;
  - doctor changes;
  - git-redirect forensics;
  - per-lane caches;
  - an opt-out config key;
  - hooksPath hardening in `worktree.py`;
  - six carried v10 fixes and six v1 findings;
  - docs 04 and 09;
  - a live cell.

  The ruling is recorded, so this is not a planner fault. The finding is that the brief says "adds no new scope beyond v2" and then adds (h)1–6 as new Case cells and the `PDCA_TEST_LIVE_SANDBOX` opt-in. The human should re-affirm "do not split" against this version of the list, not v2's.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->

Bash was unavailable in this run (every command failed with `apply-seccomp: … Permission denied`); this review was done with Read/Grep/Glob only.

# Plan review — builder-sandbox-base-no-root-and-git-audit

Citations checked on the target and correct: `leaves.py:2653` (`_output_base`), `leaves.py:3243` (no-worktree branch, `workdir = cfg.root`), `worktree.py:70` (`_git`), `:379` (reset/clean), `:386` (`worktree add`). `test_do_confine.py` and `test_evidence_provenance.py` both exist. The root cause (the builder runs at `cfg.root` when there is no worktree, and lane git honours lane-writable config) is confirmed by `leaves.py:3243` and `worktree.py:70-73`. The findings below are about what the brief leaves out.

- NEEDS-HUMAN — **"No worktree" covers two different cases, and the brief's accept rule turns one of them into a never-mutate violation.** `worktree.ensure` returns None in two kinds of case:
  - legitimate ones: `cfg.worktree` off (`worktree.py:356`), or an unresolved / non-git target (`:359-360`, `:91`);
  - isolation failures on a real git checkout with the worktree enabled: a reset failure (`:380-382` "running in place"), an add failure (`:387-389`), or any exception (`:394-397`).

  The criterion says "A target checkout that resolves outside both `cfg.root` and the bundle … becomes the edited tree". In the failure cases that target is the operator's **primary checkout**. Today those cases at least edit `cfg.root`. Under the new rule the builder would be pointed straight at the primary, which is exactly what #235 / `ensure`'s docstring forbids ("running Do/Check in the operator's primary checkout would violate never-mutate", `worktree.py:351-354`). The brief must say whether "worktree enabled + ensure→None on a git target" refuses (it should, fail closed) or is accepted. It also needs a red→green cell for it, e.g. `cfg.worktree=True`, a `.git` target, and `ensure` returning None → call count 0.

- NEEDS-HUMAN — **"Unresolved target → refuse" is undefined against the code's own notion of "resolved".** `publish._checkout_path` (`publish.py:642-650`) always returns a path, defaulting to the sibling `<root>/../<name>`. `worktree._target` returns None for a *non-git* directory (`worktree.py:91`), which the docs call a supported fallback ("a target that isn't a worktree-capable git checkout falls back to editing in place", `docs/04-do.md:300-301`). The brief does not say whether a non-git target outside `cfg.root` is "resolved/accepted" or "unresolved/refused". It also does not say whether a bundle whose brief has no `Repo + branch target` (no `repo_spec`, `:88-89`) now hard-fails Do. That would regress every target-less instance. Pin both cases in the criterion with one cell each, and update the `docs/04-do.md:300-301` sentence, which the docs bullet does not list.

- NEEDS-HUMAN — **The hooks/fsmonitor goal claims more than the fix covers.** The goal says a lane's metadata cannot become "a code path the driver executes". The fix and its cell only cover `worktree._git` during the next `worktree.ensure`. Other driver git calls run against the same checkouts through raw `subprocess`, not `worktree._git`, and would still run a planted `core.fsmonitor` / hook:
  - `publish._stash_worktree` runs `git status --porcelain`, which invokes fsmonitor (`publish.py:1180-1184`);
  - `_restore_worktree` runs `checkout`, which fires the post-checkout hook (`publish.py:1191`);
  - the sandbox seeding at `leaves.py:3635`;
  - `leaves.py:3588`.

  Either narrow the goal to "`worktree._git` callers" and list the rest as residual in the docs and out-of-scope, or widen scope. Widening adds a second change across publish/integrate/merge (`integrate.py` alone has 37 git call sites). The brief should choose one explicitly.

- NEEDS-HUMAN — **Hidden second change: the hooks/fsmonitor fix also changes the shared `worktree._git` for its non-lane callers.** `worktree._git` is also used for the primary checkout's `fetch` / `worktree add` (`worktree.py:364-366,386`) and for the pinned/overflow worktrees in `leaves.py:5791-5842`. Neutralising hooks and fsmonitor for all of them is a behaviour change for operators whose primary repo relies on hooks such as `post-checkout` LFS (`git lfs install` sets hooks that `worktree add` triggers). The "Old tests" bullet does not cover this. Add a cell or a stated decision that primary-checkout hooks being skipped is intended (e.g. LFS smudge still works via filters, not hooks).

- NEEDS-HUMAN — **The Reuse source cannot be found from where Do runs.** The Reuse bullet points Do at `results/issue_977/iteration-v5/patch.diff`. No `results/issue_977/` exists in the target checkout (a Glob for `results/*977*` and `results/issue_977/**` finds nothing). If that file lives only in the harness instance, it sits outside the edited tree that this very change confines the builder to. The brief should give an absolute instance path, or quote the needed symbols. Otherwise the builder must re-derive them, or reach outside its sandbox to read them.

- NEEDS-HUMAN — **The success criterion needs too many cells to pass one review.** The brief claims "one logical fix" but covers six things:
  - the edited-tree rule;
  - the monorepo refusal;
  - the pre-Do hold (4 sub-cases);
  - the post-build audit (7 sub-cases);
  - `<wt>/.git` restore;
  - hooks/fsmonitor neutralisation;

  plus a cross-family stderr line and two doc rewrites. The pre-Do/post-build git-metadata audit and the edited-tree rule are independently shippable, and each has its own red→green. Its "Difficulty: high" and its rewrite of v5 holes point the same way. Consider splitting into child-1a (edited-tree + monorepo + unconfined line) and child-1b (git-metadata hold/audit/restore + `_git` hardening), each with its own gate, so a Check failure in one does not strand the other.

- NEEDS-HUMAN — **No thread record to check the brief against.** `notes.json` and `sources/` are absent from this bundle, and there is no `dependency-state.json`. So the "human ruling: REFUSE" for monorepo, the "v5 probe" evidence, and the claim that #976/#950 are on `main` only (which drives "no `release/0.59` backport") cannot be checked here. A human should confirm the monorepo ruling and the no-backport call at sign-off.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->

# Adversarial review: issue_1029 (builder-sandbox-base-no-root-and-git-audit)

I could not refute the core fix. The red→green evidence holds, and every hold, audit and hook cell I attacked held up against real git 2.53. Two narrow implementation findings follow; neither blocks the gates.

## Findings

- NEEDS-HUMAN [impl] — **With a lane, a target checkout inside the instance root is accepted, but docs 04 says it is refused.**
  - **Why.** `_target_checkout` runs the "lies inside" check (`_in_place_target`) only when no lane is expected (`template/src/pdca_harness/leaves.py:3332-3333`). `_builder_edit_root` checks one direction only: that the instance is not inside the worktree. It never checks that the worktree is not inside the instance (`template/src/pdca_harness/leaves.py:3347-3352`).
  - **Failing case** (run on the patched tree with the suite's own `_Case` fixture):
    - Set `repo_checkouts = {"org/repo": "vendor/repo"}`. The path is relative, so `publish._checkout_path` resolves it under `cfg.root` (`template/src/pdca_harness/publish.py:646-649`). Put a git clone there and keep `worktree = true`.
    - Result: Do launches the generic builder with `workdir = <root>/vendor/repo.pdca-wt`, which is inside the instance root, and the bundle reaches BUILT.
  - **The docs say otherwise.** `docs/04-do.md:321-326` lists "a target checkout … that lies inside the instance (clone it outside)" under "Refused before launch, for every family", with no worktree qualifier. The next bullet does say "with a worktree or without".
  - **Same gap elsewhere.** The one-way check also lets a mapping under `cfg.bundle_root`, or under a bundle, put the lane (and so a codex cwd) inside it.
  - **Fix.** Either have `_builder_edit_root` also refuse `_inside(wt, protected)` and add a cell for it, or scope the doc bullet to "with no worktree".
  - **Severity.** The brief's criterion only demands the no-worktree case, so P2 or P3 is the human's call. The mismatch between docs and code is real either way.

- NEEDS-HUMAN [impl] — (P3) **A link file that git is in the middle of writing reads as tampering, though a missing one reads as git's own state.**
  - **Why it happens.** Git's `write_file` opens with `O_TRUNC`, then writes. So another lane's `git worktree add`, `move` or `repair` leaves `gitdir`, `commondir` or `<wt>/.git` empty (`b""`) for an instant.
  - **What the production helpers return** (probed on a real worktree):

    | Call | Empty file (`b""`) | Missing file (`None`) |
    |---|---|---|
    | `_backlink(entry, …)` | `"astray"` | `"gone"` |
    | `_commondir_ok(…, missing_ok=True)` | `False` | `True` |
    | `_gitdir_change(new entry, …, None, mine=False)` | `"name"` | `"keep"` |

    The cited lines are `template/src/pdca_harness/leaves.py:3538` (with `_walk` returning None for an empty path at `:3456`), `:3680` and `:3909`.
  - **Effects inside that window:**
    - The pre-Do hold refuses Do (`template/src/pdca_harness/leaves.py:3720-3723`).
    - Copy-in is refused, and `../..` is written into the other lane's half-made git dir (`template/src/pdca_harness/leaves.py:3992`, `:4021`).
    - For another worktree's *recorded* `gitdir` caught mid-`git worktree move`, `_gitdir_change` says "put back". `_put_back`'s rename then replaces git's file with the old path, while git's new path goes to the unlinked inode. That is iteration 1's "the audit undoes a `worktree move` and the sweep orphans it", now possible only inside the race window.
  - **Fix.** In an entry that is not this Do's own, treat an empty link file like a missing one.
  - **Severity.** P3: the window is microseconds wide.

## Attempted, could not refute

- **The red→green evidence.**
  - On the reverted tree, `test_builder_sandbox` fails 59 times (56 tests plus subtests), every one an `AssertionError` and none an `ImportError` (`gate-logs/C4-verify.log:157-971`).
  - I re-ran the module on the patched tree: 56 OK.
  - The cells run `driver.advance` against real git fixtures, with only `_invoke_leaf_resilient` faked (`template/tests/test_builder_sandbox.py:133-158`, `:177-189`). So they exercise production, not a copy.
  - The 3 red-leg errors in edited existing tests (the `edit_root=` TypeError in `test_builder_retry`, the probe file `test_guard_shim` could not find) come from fixtures adapted to the new target rule. No assertion was weakened.
- **An `[include] path=` in `<common>/config.worktree`** pointing at a file that sets `core.worktree` does get past `_moves_work_tree` (`template/src/pdca_harness/leaves.py:3662`). But git 2.53 does not use an included `core.worktree` to find the work tree: `rev-parse --show-toplevel` stays on the checkout, while a literal one moves it. No hole.
- **Relative-path worktrees** (`git worktree add --relative-paths`, `extensions.relativeWorktrees`): `_backlink` returns "back", `_lane_git` finds the lane's own entry, and `_scan_git` passes. No false hold.
- **Hooks that `core.hooksPath=/dev/null` would miss.**
  - Git 2.53 has no config-defined hooks (`git hook` offers only `run`). So `_NO_HOOKS` (`template/src/pdca_harness/worktree.py:87`) covers hooks and fsmonitor.
  - `-c` reaches `worktree add`'s child processes through `GIT_CONFIG_PARAMETERS`, and the primary `post-checkout` cell goes red→green.
- **A late audit across retries.** `_invoke_leaf_resilient` runs no git between attempts (`template/src/pdca_harness/leaves.py:837-950`). Running the audit once, after the last attempt, is therefore not too late.
- **`--work-tree os.path.abspath(repo)`** (`template/src/pdca_harness/worktree.py:101`). Every `_git` caller passes the top of a checkout: `_target` requires `<primary>/.git`, and the lanes are worktree tops. So the primary's `fetch`, `worktree add` and `prune` name the tree they already run in. Using `abspath` also keeps a relative `repo` from being re-read after `-C`.
- **T3 is red.** Its only underlying failure is the publisher `PATH` mismatch in `test_leaf_workspace_admission` (claude, interactive). It also shows up inside `test_render_then_slice` (`gate-logs/T3-suite.log:1466`, `:3495`). The human ruled it a host problem at iteration 2, and this diff does not touch it.

## Not raised (already ruled, or a documented residual)

- **Commands set in `<common>/config` or `config.worktree`** (`filter.*.smudge`, `core.sshCommand`). `docs/04-do.md:439-454` lists them as residuals.
- **A flagged setting left in place.** The audit names a setting in the main checkout's `config.worktree` that is not `core.worktree`, leaves it there, and does not hold the next Do on it. `<common>/config` is not checked at all, so holding on this one file alone would add no protection.

<!-- pdca:leaf-complete -->

# Adversarial review: issue_1029 (builder sandbox base: no root, git audit)

I re-ran everything here (git 2.53.0, Python 3.14). `tests.test_builder_sandbox` is green on the patched target (46 tests). I wrote extra attack cells in my sandbox that reuse the patch's own `_Case` fixture and drive `driver.advance`. Four of them land; three are small.

## Refutations that land

- NEEDS-HUMAN [impl] — **A two-file write gets past the post-build `config.worktree` audit, and the gate read then deletes files in any directory the builder names.** `template/src/pdca_harness/leaves.py:3868` reads the primary's `<common>/config.worktree` *after* the builder stopped. `inert()` at `:3870-3872` then accepts any entry whose `config.worktree` equals it (`kept` at `:3901`). The builder controls both files.
  - Concrete case (verified): the target has `extensions.worktreeConfig=true`, as sparse-checkout users do; the patch's own control cell at `template/tests/test_builder_sandbox.py:638` sets it. A faked builder writes `[core]\n\tworktree = <victim>` into both `<common>/config.worktree` and `<common>/worktrees/<lane>/config.worktree`.
  - Result: no refusal, and the bundle reaches **BUILT**. Check's `worktree.rebuild_for_gate` then runs `reset --hard` and `clean -ffdxq` (`template/src/pdca_harness/worktree.py:281`) in the victim directory. In my run the victim's `precious.txt` was deleted and the base's `f` was checked out there. The victim could be the instance root or `$HOME`.
  - The pre-Do hold never reads `config.worktree` (`_read_entries`, `leaves.py:3604-3607`), so the next Do's `ensure` (`worktree.py:401`) runs on the victim too.
  - The cell at `test_builder_sandbox.py:617-635` only tests a write to one file, so it could not catch this.
  - Fix: record `<common>/config.worktree` in `_git_links`, compare against that launch value, and treat a change to the primary's own file as a change.
- NEEDS-HUMAN [human] — **The documented residual is more destructive than the docs say.** `docs/04-do.md:418-422` presents the unchecked common `config` as a channel for running *commands* (`filter.*`, `core.sshCommand`).
  - I verified with git 2.53 that `extensions.worktreeConfig=true` plus `core.worktree=<dir>` in `<common>/config` alone redirects the lane's work tree (`git -C <lane> rev-parse --show-toplevel` prints `<dir>`). With `worktreeConfig` off it does not, but the builder can turn it on in that same file.
  - So with no hook and no command, the driver's own `worktree._git` `reset --hard` / `clean -ffdxq` wipes untracked and ignored files wherever the builder points. That contradicts the brief's goal that "a lane's git metadata cannot be turned into a redirect" for anything that only reads shared config.
  - A cheap close: have `worktree._git` pass `--work-tree <repo>` for lane calls, which overrides `core.worktree`.
  - Either way the docs should name it. Whether to close it in this child or in the follow-up is a scope call.
- NEEDS-HUMAN [impl] — **The pre-Do hold refuses a `commondir` that names the same repository, and the remedy it prints does not fix it.**
  - `leaves.py:3604` flags any `commondir` that is not byte-for-byte `../..\n`. In my test, a `commondir` holding the absolute path of the same common dir works in git (`git status` rc 0) but refuses every Do on the target. As far as I know, libgit2-based tools write it this way; I could not check that offline.
  - The fix the refusal names, `git worktree repair` (`:3626`), leaves the file unchanged (verified: repair rc 0, same bytes).
  - Fix: also accept a `commondir` that `_walk`s to the same directory as `common` with no links on the way (`_same`).
- NEEDS-HUMAN [impl] — **The pre-lock hold refuses a lane state that the lock holder is about to complete (P3).** `do_build` runs `_git_hold_before_do` at `leaves.py:2542`, before `lane_lock` at `:2566`, and it checks the lane's own entry (`:3660-3661`, flagged at `:3604`).
  - Verified case: while another holder has the lane locked mid-`git worktree add` (the lane entry has no `commondir` yet), Do refuses at once instead of waiting.
  - Control (verified): with only the pre-lock call skipped, the same Do waits, the in-lock hold passes, and the bundle reaches BUILT.
  - So the pre-lock call adds only false refusals for lane-specific states. Fix: drop its lane checks, or rely on the in-lock hold for them.
- NEEDS-HUMAN [impl] — **Deleting the lane's whole git dir does not refuse copy-in (P3).** `_git_redirects` only looks at entries that are still in the listing (`leaves.py:3874-3880`). If the builder runs `rm -rf <common>/worktrees/<lane>`, the Do reaches BUILT (verified), and afterwards git reports "not a git repository" in the lane.
  - `docs/04-do.md:369` says the lane's own `commondir` and `gitdir` "must read as recorded".
  - The damage stays fail-closed: the gate read and the next hold both refuse.
  - Fix: count a recorded `lane` that has vanished as changed.
- NEEDS-HUMAN [impl] — **The docs overstate what this child closes (nit).** `docs/04-do.md:530` says "with no worktree no builder edits the instance root any more". In this child a claude builder still runs with cwd `cfg.root` (`:539`, and the brief's "Claude still runs at `cfg.root`"). Reword it to "no codex, gemini or generic builder".

## Attacks that failed

- **The red→green evidence holds.** `gate-logs/C4-verify.log` shows every brief cell red on the reverted tree, each on an assertion rather than an import error (49 failures). The controls are green both ways.
  - The new file reaches the production path through `driver.advance`, with only `_invoke_leaf_resilient` faked, so it is not a copy.
  - `test_builder_retry` fails with a TypeError in the red leg. That comes from the rebased old test calling the new `_build_prompt(edit_root=)` keyword, not from a new cell.
  - `test_do_confine` and `test_evidence_provenance` pass on the patched tree.
- **T3 red is not caused by this patch.** `PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails the same way on the pre-fix `HEAD`, exported with `git archive`. Its PATH mismatch matches this host's duplicate `PATH` entries, so I don't count it as a refutation.
- **Layouts that could have caused false refusals work.**
  - With `worktree.useRelativePaths=true` (relative `.git` and `gitdir`), two Dos in a row reach BUILT.
  - With the target as a linked worktree of a bare repo (`proj/.bare` + `proj/main`), two Dos reach BUILT.
- **Swapping the lane directory for a symlink is caught.** The post-build walk of the lane entry's `gitdir` (`_git_symlinks` → `_walk`) finds the link and refuses copy-in. The next hold refuses too.
- **The `-c core.fsmonitor=` override works as intended.** Git reads an empty value as boolean false, so fsmonitor is disabled, not run as a command named `false`. The test also shows the hooks red without the patch.
- **No `worktree._git` caller needs a hook.** `integrate.py` and `drift.py` have their own unhardened `_git` helpers, but they are out of scope, and `drift`'s worktree is a temp tree, not the lane.
<!-- pdca:leaf-complete -->

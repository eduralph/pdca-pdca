## Summary
**User impact:** A builder could reach past the code it was asked to change. When no
separate worktree was in use, it ran from the harness instance itself, so it could
rewrite the saved results of any other issue. When worktree setup failed, Do quietly
ran in the operator's own checkout instead. A builder could also leave files in the
target repository's git folder that made the harness's next git command delete another
directory, or run a script the builder wrote, with the operator's rights and outside
any sandbox. Nothing told the user that any of this had happened.

This PR fixes three things. Do now edits exactly one tree, chosen before the builder
starts, and refuses with a clear fix-it line when there is no safe choice. Before and
after each build, the harness checks the target's git metadata and puts back or
reports anything the builder changed. The harness's own git commands no longer run
hooks or follow redirects. A builder with no sandbox now says so. This is the first of
four parts. #1030, #1031 and #1032 confine the claude, codex and gemini builders.

Reported in [#1029](https://github.com/eduralph/pdca-harness/issues/1029).

## What to look at
- **Where the builder runs.** With a worktree, the builder edits the worktree. With
  none by design (`worktree = false`, or a target that isn't a git checkout), it edits
  the target checkout in place, never the instance. Do refuses before launch, and names
  the fix, in these cases:
  - the brief has no `Repo + branch target`;
  - the target is missing, or lies inside the instance;
  - the instance lies inside the target repository (monorepo layout);
  - worktree setup failed.

  **Behaviour change:** a bundle with no target used to edit the instance root. It now
  refuses until the field is added.
- **The git-metadata checks**, before Do, at launch and after the builder stops. Normal
  git activity in other lanes (`worktree add` / `move` / `remove`, `sparse-checkout`) is
  deliberately left alone. Many of the new tests are "no false refusal" controls for
  that.
- **Hooks are off for the harness's own worktree git, including in the primary
  checkout.** This is intended: a lane shares the primary's git config. Git LFS content
  still arrives. Only LFS's read-only bit on lockable files is lost in a harness-made
  worktree.
- **The prose:** `docs/04-do.md` (sections "The tree the builder edits", "The target's
  git metadata" and "What this does not cover").

To try it: in `template/`, run
`python -m unittest tests.test_builder_sandbox`. Each case drives a real Do from a
planned bundle against a real git clone. Only the builder process is faked, for
example one that plants an fsmonitor script in the lane, or rewrites the lane's
`.git`.

## Root cause
#976 narrowed what Do *copies back* from the builder's output, not where the builder
runs or what it can reach. With no worktree, every family ran at `cfg.root`. A lane's
git metadata sits under the primary's `.git`, where nothing checked it, and
`worktree._git` honoured a planted `core.hooksPath`, `core.fsmonitor` or
`core.worktree`.

## Fix
- **Edited-tree rule** (`template/src/pdca_harness/leaves.py`: `_target_checkout`,
  `_builder_edit_root`). It returns the lane, or with no worktree by design, the
  accepted target checkout. Otherwise it raises before launch. A `worktree.ensure`
  that returns `None` for a worktree-capable git target is treated as an isolation
  failure and refused, which mirrors #235's fail-closed rule for an unresolved base.
  Non-claude builders get that tree as their cwd, plus their grounding flag. Claude is
  granted it with `--add-dir` and keeps its cwd until #1030.
- **Pre-Do hold** (`_git_hold_before_do`). It runs once before the lane lock with lane
  checks off, so it does not refuse a lane that the lock holder is still building. It
  runs again under the lock, with lane checks on, right before `worktree.ensure`. It
  refuses on:
  - a `<common>/commondir`;
  - a `worktrees/*` entry whose `commondir` leads elsewhere, or whose `gitdir` is
    unreadable, oversized or doesn't lead back;
  - a main-checkout `config.worktree` that moves the work tree;
  - any symlink on those paths;
  - a `worktrees/` that cannot be listed;
  - a scan that cannot finish.
- **Launch record and post-build audit** (`_git_links`, `_git_redirects`,
  `_after_builder`). Reads are capped and never follow links. Each file is judged
  against its own reading at launch:
  - a new entry's `commondir` must be exactly `../..`;
  - a `gitdir` may change only the way git changes it;
  - a `config.worktree` may change only to settings git itself writes (sparse-checkout,
    or git's filtered copy on `worktree add`);
  - a vanished lane git dir counts as changed.

  The lane's own changes are put back. Changes in the main checkout's or another
  worktree's file are named and left in place. Either way, copy-in is refused. The
  lane's `.git` is restored for every family.
- **`worktree._git`** (`template/src/pdca_harness/worktree.py`) adds
  `-c core.hooksPath=/dev/null -c core.fsmonitor=` and `--work-tree <repo>` to every
  call. `sweep._git` now goes through it.
- **"ran unconfined" line.** A family with no sandbox mechanism prints this line once
  per Do, with the family name.
- **Tests:** `template/tests/test_builder_sandbox.py` is new, with 56 cases. Six
  existing test modules are adapted to the new edited-tree rule. No assertion was
  weakened.

## Verification
Line numbers are for this branch with the change applied. The branch is built on top of
#1021 and #1034, which are still open.

- **Claim:** with no worktree, no codex, gemini or generic builder runs at the instance
  root, and an isolation failure never falls back to the operator's checkout.
  - **Checked:** `template/src/pdca_harness/leaves.py:3283-3352` (target acceptance
    and `_builder_edit_root`). The pre-lock check is at `leaves.py:2542-2543`. The
    refusal comes before the attempt is recorded (`:4161`).
  - **Test:** `test_a_git_target_with_worktrees_off_is_edited_in_place`,
    `test_a_target_that_is_no_git_checkout_is_edited_in_place`,
    `test_a_target_under_the_instance_root_is_refused`,
    `test_a_brief_with_no_target_is_refused`,
    `test_a_target_that_holds_the_instance_is_refused`,
    `test_an_isolation_failure_refuses_and_never_edits_the_primary`,
    `test_an_instance_inside_the_lanes_primary_checkout_is_refused`.
- **Claim:** a planted redirect in the target's git metadata holds Do before any lane
  git runs.
  - **Checked:** `leaves.py:3680-3689` (`_commondir_ok`), `:3662-3678`
    (`_moves_work_tree`), `:3720-3726` (entry reads), `:3832-3844`
    (`_git_hold_before_do`). The in-lock call is at `:4086`.
  - **Test:** `test_a_commondir_in_the_common_dir_holds_do`,
    `test_an_existing_entry_whose_commondir_is_wrong_holds_do`,
    `test_a_symlink_in_a_redirect_path_holds_do`,
    `test_a_worktrees_dir_that_cannot_be_listed_holds_do`,
    `test_a_redirect_planted_while_do_waited_for_the_lane_lock_holds_do`. Controls:
    `test_a_lane_the_lock_holder_is_still_making_does_not_refuse_do_before_the_lock`,
    `test_a_commondir_naming_the_same_repository_another_way_does_not_hold_do`.
- **Claim:** whatever the builder changed in that metadata is put back or named, and
  copy-in is refused. Other lanes' legitimate git is left alone.
  - **Checked:** `leaves.py:3809-3823` (launch record and scan), `:3971-4048` (the
    audit), `:4196` (the audit runs in a `finally` around the builder).
  - **Test:**
    `test_a_work_tree_written_into_both_config_worktree_files_refuses_copy_in`,
    `test_a_deleted_lane_git_dir_refuses_copy_in`,
    `test_a_symlinked_redirect_refuses_copy_in_and_is_named`,
    `test_a_rewritten_lane_dotgit_is_put_back_and_refuses_copy_in` (claude, codex and
    generic). Controls: `test_a_new_entry_git_worktree_add_made_is_accepted` (three
    subtests), `test_another_lanes_sparse_checkout_change_is_left_alone`.
- **Claim:** the harness's own worktree git runs no planted hook or fsmonitor, and is
  not moved by a `core.worktree`.
  - **Checked:** `template/src/pdca_harness/worktree.py:87` (`_NO_HOOKS`) and
    `:90-103` (`_git`). `template/src/pdca_harness/sweep.py:48-54` goes through it.
  - **Test:**
    `test_what_a_builder_planted_under_a_relative_hooks_path_does_not_run`,
    `test_a_post_checkout_hook_in_the_primary_does_not_run_on_worktree_add`,
    `test_the_sweep_runs_nothing_the_builder_planted_in_the_lane`,
    `test_a_work_tree_set_in_the_common_config_does_not_move_the_drivers_git`. Each
    test first proves that the plant runs, or the redirect works, under plain git.
- **Claim:** a builder with no sandbox says so once per Do.
  - **Checked:** `leaves.py:4061`.
  - **Test:** `test_a_generic_builder_says_so_once_per_do_naming_its_family`,
    `test_once_across_a_retried_attempt`,
    `test_a_family_with_a_sandbox_mechanism_prints_no_such_line`.
- **Red → green:** with the production hunks reverted and the tests kept,
  `test_builder_sandbox` shows 59 assertion failures (43 of 56 cases, subtests
  counted), with no import errors. The 13 cases that also pass without the fix are all
  "no false refusal" controls. With the patch, all 56 cases pass. The existing
  `test_evidence_provenance` and `test_do_confine` suites still pass. The docs lint and
  site link audit are clean.
- **Offline suite:** 3367 tests ran with one failure.
  `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  is a host `PATH` mismatch. It fails the same way without this patch, and this change
  doesn't touch it.

**Known limits** (also listed in `docs/04-do.md`):
- Not covered:
  - the driver's raw-`subprocess` git calls: publish's stash and restore, other calls
    in `leaves.py`, and `integrate.py`;
  - commands set in the common dir's own `config`;
  - a builder in another lane that plants files between the last check and the
    driver's git.

  A follow-up will route all of these through one hardened helper.
- A claude builder, or a custom family with `cwd_discovery = true`, still starts from
  the instance root. #1030 moves claude.
- Follow-ups from review, not fixed here:
  - a target that is itself a linked worktree, with a valid main-checkout
    `core.worktree`, is wrongly refused;
  - with a lane, a target checkout under the instance root is accepted, although the
    docs say it is refused;
  - a link file read in the microseconds while git is writing it reads as tampering.
- `main` only. A `release/0.59` backport would need all four parts, because #1030
  depends on #950, which is on `main` only.

Fixes #1029

# Build notes — #1029 (builder-sandbox-base-no-root-and-git-audit), iteration 3

Target: `eduralph/pdca-harness @ main`, base `71eeff3` (the worktree HEAD). `patch.diff` is
`git diff 71eeff3` of the worktree plus the new test file. It applies cleanly to an extracted
`git archive 71eeff3` and reproduces all 12 worktree files byte for byte (checked with `cmp`).
It also reverses cleanly on the worktree (`git apply -R --check`).

Same slice as v2, not re-split, per the human ruling. The v2 code is the starting point. This
iteration fixes the eight carry-forward items and two gaps found while fixing them (see
"Beyond the eight").

Line numbers below are in the **patched** tree (base + `patch.diff`) unless marked
`base:`, which means `71eeff3`.

## The eight carry-forward items

| # | Finding | What changed | Cells (`template/tests/test_builder_sandbox.py`) | Red on v2? |
|---|---|---|---|---|
| 1 | Two-file `config.worktree` bypass | Launch now records `<common>/config.worktree` (`leaves.py:3809-3812`). Every `config.worktree` is judged against **its own launch reading**, never against a reading taken after the builder ran (`settings_kept`, `leaves.py:3971-3978`). That includes the main checkout's own file (`:4000-4002`): a change there is named, left alone and refuses copy-in. Git's-copy acceptance is restricted to *other* worktrees' entries (`copied=not mine`, `:4028`; `copied=False` for the main file, `:4000`), because git never copies into the main file or into this Do's lane. **Hold:** the main checkout's `config.worktree` holds Do (both holds) when its `core.worktree` leads anywhere but the target checkout, or when the file cannot be read plainly (`_moves_work_tree`, `:3662-3678`, applied at `:3813`). The lane's own file holds Do (in-lock) unless its `core.worktree` leads to the lane (`:3724-3726`). | `test_a_work_tree_written_into_both_config_worktree_files_refuses_copy_in` (two-file write → lane file removed, main file named and left, copy-in refused; the next Do **holds** until the setting is unset; then Do runs and the victim dir survives); `test_a_main_checkout_config_worktree_that_moves_its_work_tree_holds_do` (+ control `worktree = ..`); `test_a_lane_config_worktree_that_sets_a_work_tree_holds_do` | yes (3 cells, 4 failures) |
| 2 | Common-config `core.worktree` redirect | `worktree._git` passes `--work-tree <abspath(repo)>`, which overrides any `core.worktree` (`worktree.py:90-103`; base: `worktree.py:70-73`). The sweep goes through it (`sweep.py:48-54`; base: `sweep.py:48-51`). docs/04-do.md now states the redirect channel and what is still exposed (`docs/04-do.md:422-437`, `:455-461`). | `test_a_work_tree_set_in_the_common_config_does_not_move_the_drivers_git`. Fixture proof: `git rev-parse --show-toplevel` in the lane prints the victim. The next Do's `ensure`, `rebuild_for_gate` (patches the lane, not the victim) and `sweep.sweep(mode="clean")` all leave the victim intact. | yes |
| 3 | False refusal on a concurrent `git worktree add` with inherited worktree config | `_settings(git_copy=True)` (`leaves.py:3625-3645`) models git's `copy_filtered_worktree_config`: it drops `core.worktree` and a true `core.bare`, and an emptied `[core]` header (empty headers are ignored on both sides). `_inert` (`:3648-3659`) accepts git's copy of **any** worktree's `config.worktree` as read at launch (`copies`, `:3953-3956`), because `git worktree add` copies from whichever worktree it runs in. | `test_a_new_entry_git_worktree_add_made_is_accepted`, three subtests: plain; the main checkout's settings (`core.bare=false`, `core.worktree=<primary>`, `user.name=Prim`; the fixture asserts git's copy has `name = Prim` and no `worktree =`); another worktree's settings (`git -C other worktree add`) | yes (2 subtests) |
| 4 | Hold refuses a same-repository `commondir` spelling; wrong remedy | `_commondir_ok` (`leaves.py:3680-3689`) accepts `../..` or a link-free walk to the same directory (`_walk`, `_same`). The hold uses it for every entry (`_read_entries`, `:3720-3721`). The audit agrees for other worktrees' recorded entries (`commondir_kept`, `:3980-3992`); a new entry's must still be exactly `../..`. The remedy is now given per kind (`_not_git_line`, `:3737-3752`): a bad `commondir` gets `write ../..`, not `git worktree repair`. | `test_a_commondir_naming_the_same_repository_another_way_does_not_hold_do` (control); `test_another_worktrees_commondir_is_judged_as_the_hold_judges_it` (a same-repository spelling written during the build is kept; another repository's is put back to the launch reading); `test_an_existing_entry_whose_commondir_is_wrong_holds_do` gained an "another repository, absolute" subtest (a real repo: the origin) | yes (2 cells) |
| 5 | Pre-lock hold refuses lane states the lock holder is about to finish | `do_build` holds with `lane=False` (`leaves.py:2543`), which leaves the lane's `.git`, its missing `commondir` and its `config.worktree` unchecked (`_git_hold_before_do`, `:3832-3844`). The in-lock call holds with `lane=True` right before `worktree.ensure` (`:4086`). | `test_a_lane_the_lock_holder_is_still_making_does_not_refuse_do_before_the_lock` (the lane's `commondir` is missing before the lock; the patched `lane_lock` restores it, as the holder finishing, then takes the real lock); `test_a_redirect_planted_while_do_waited_for_the_lane_lock_holds_do` (the in-lock half) | yes |
| 6 | Deleting the lane's whole git dir does not refuse copy-in | A recorded lane git dir that has vanished counts as changed and gets its own line (`leaves.py:4037-4043`). Nothing can rebuild it (HEAD, index and logs are gone). The next Do's in-lock hold refuses, because the lane's `.git` now leads nowhere (`_lane_git` reads astray). | `test_a_deleted_lane_git_dir_refuses_copy_in` (copy-in refused and the git dir named; the next Do holds and names `<lane>/.git`) | yes |
| 7 | POSIX-only `os.geteuid`; partial symlink scan | `_plantable` (`leaves.py:3421-3434`) uses `getattr(os, "geteuid", None)`. With no POSIX owner (Windows), or when the parent cannot be read, every link counts as plantable: reported, never followed. `_worktree_entries` (`:3466-3477`) raises when `worktrees/` cannot be listed. `_git_symlinks` (`:3480-3501`) no longer swallows errors. `_scan_git` turns any exception into a "could not all be checked" refusal (`:3819-3823`). The audit names the common dir as changed (`:4044-4048`). | `test_a_link_is_still_found_on_a_host_with_no_geteuid` (`os.geteuid` deleted, a `worktrees/evil` link still refuses and is named); `test_a_link_check_that_cannot_finish_holds_do` (an injected error mid-scan refuses) | yes (2 cells) |
| 8 | docs/04-do.md overstated the change | Now reads "no codex, gemini or generic builder runs at the instance root any more … a claude builder is granted that checkout but still runs from the root until #1030" (`docs/04-do.md:570-582`), plus a bullet "A claude builder still runs from the instance root (#1030 moves it)". | — (docs) | — |

The T3 publisher `PATH` mismatch is not touched, per the ruling (see Gates).

## Beyond the eight (found while fixing them)

- **Item 1's hold, made complete.** The ruling asked the pre-Do hold to check `config.worktree` too. The v3 draft checked only the lane's file. The main checkout's file, which the audit names and leaves, would not have held the next Do. That is inconsistent with `_git_hold_before_do`'s contract that what the audit could not fix holds later Dos. It now does (`:3813`), and the two-file cell asserts it.
- **Item 3, generalised.** Git copies the `config.worktree` of the worktree `git worktree add` runs in. Accepting only the main checkout's copy would still false-refuse a person's `git worktree add` run from another linked worktree. Covered by the "another worktree's settings" subtest.
- **Item 4, consistent across hold and audit.** The hold accepting an absolute same-repository `commondir` while the audit put it back would have been a new inconsistency, of the same class as the v1 finding "hold and launch record disagree". `commondir_kept` closes it.

## Success criterion (brief :6-30) → cells

- No worktree by design, accepted (:7-10): `test_a_git_target_with_worktrees_off_is_edited_in_place`, `test_a_target_that_is_no_git_checkout_is_edited_in_place`.
- No worktree by design, refused (:9): `test_a_target_under_the_instance_root_is_refused`, `…_that_does_not_exist_…`, `test_a_brief_with_no_target_is_refused`, `test_a_target_that_holds_the_instance_is_refused`.
- No worktree by failure (:11): `test_an_isolation_failure_refuses_and_never_edits_the_primary`.
- Monorepo with a lane (:12): `test_an_instance_inside_the_lanes_primary_checkout_is_refused`.
- Pre-Do hold (:13-17): `test_a_commondir_in_the_common_dir_holds_do`, `test_an_existing_entry_whose_commondir_is_wrong_holds_do`, `…_gitdir_is_over_the_cap_…`, `…_gitdir_is_unreadable_…`, `test_another_worktrees_gitdir_that_does_not_lead_back_holds_do`, `test_a_symlink_in_a_redirect_path_holds_do`, `test_a_worktrees_dir_that_cannot_be_listed_holds_do` (injected listing error ≠ empty), plus the v3 hold cells above.
- Post-build audit (:18-24): new entry exact bytes (`test_a_new_entry_with_a_wrong_commondir_is_put_back`, `test_a_new_entry_git_worktree_add_made_is_accepted`); wrong, symlinked or oversized redirect refuses copy-in, and the symlink line names the JSON-quoted path and `re-create that worktree from its real path` (`test_a_symlinked_redirect_refuses_copy_in_and_is_named`, `test_a_linked_commondir_is_replaced_not_followed`, `test_an_oversized_gitdir_is_removed_without_reading_it_whole`); `"?"` stays checked (`test_a_config_worktree_read_as_unreadable_at_launch_is_not_skipped`); None → `b""` accepted (`test_an_existing_entrys_config_worktree_going_from_none_to_empty_is_accepted`); another lane's sparse-checkout left alone (`test_another_lanes_sparse_checkout_change_is_left_alone`); unlistable after launch refuses (`test_a_worktrees_dir_that_cannot_be_listed_afterwards_refuses_copy_in`).
- `<wt>/.git` restore, every family (:25): `test_a_rewritten_lane_dotgit_is_put_back_and_refuses_copy_in` (subtests claude / codex / generic).
- Hooks / fsmonitor (:26-28): `test_what_a_builder_planted_under_a_relative_hooks_path_does_not_run`, `test_a_post_checkout_hook_in_the_primary_does_not_run_on_worktree_add`, `test_the_sweep_runs_nothing_the_builder_planted_in_the_lane`. The LFS note is in docs/04-do.md:422-437.
- Unconfined line (:29): `test_a_generic_builder_says_so_once_per_do_naming_its_family`, `test_once_across_a_retried_attempt`, `test_a_family_with_a_sandbox_mechanism_prints_no_such_line`.
- Old tests (:30): `test_evidence_provenance` and `test_do_confine` pass (targeted run of 16 modules / 364 tests, plus T3).

## Refute your own test

**(a) Genuine red? — yes.**
- C4 through the project's runner (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE`/`PDCA_WORKTREE` set) reported `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - Green leg: all 8 test modules in the patch OK; `test_builder_sandbox` ran 56, OK.
  - Red leg (production hunks reverted): `test_builder_sandbox` ran 56 with `FAILED (failures=59)` (subtests counted), and no `_FailedTest`, so the module loaded. 43 of 56 cells are red on base.
  - The 13 green on base are all controls: no false refusal, launch unchanged. They are `test_a_lane_launch_is_unchanged`, `…same_repository_another_way…`, `…lock_holder_is_still_making…`, `test_a_deleted_worktree_does_not_hold_do`, `test_a_worktree_git_is_still_adding_does_not_hold_do`, `test_a_new_entry_git_worktree_add_made_is_accepted`, `…still_unreadable_afterwards…`, `…none_to_empty…`, `…sparse_checkout_change…`, `…git_worktree_move_is_kept`, `…worktree_add_under_way…`, `…worktree_remove_under_way…`, `test_a_family_with_a_sandbox_mechanism_prints_no_such_line`. Base refuses nothing, so a no-false-refusal cell cannot be red there.
  - Also on the red leg: `test_builder_retry` (2 errors: `_build_prompt` has no `edit_root` on base) and `test_guard_shim` (1 error: on base a generic builder runs at the instance root, not the target). Both are the v2 adaptations, which pin the new edited-tree rule.
- **The rejected approach, too.** I swapped v2's production hunks onto base (`git apply --include='template/src/*' iteration-v2/patch.diff`) and ran this test: `FAILED (failures=13)`. The 11 failing cells are exactly the carry-forward cells in the table above, items 1-7, controls included. Items 3, 4 and 5 are false refusals, so their controls bind only against v2. The v3 production files were then restored and checked by sha256 (`leaves.py` b3c80fcb…, `worktree.py` 0e1d6779…, `sweep.py` 78eaccff…). `git apply -R --check patch.diff` passed again afterwards.

**(b) Production path? — yes.**
- Every Do cell runs `driver.advance` from PLANNED, through the real `do_build` → `_git_hold_before_do` → `worktree.lane_lock` → `_do_build_command` → real `worktree.ensure` (real `git fetch` / `worktree add` / `reset --hard` / `clean` on a real clone of a bare origin) → `_git_links` → `_after_builder` / `_git_redirects` → `_bring_in`.
- Only `leaves._invoke_leaf_resilient` (the builder process) is faked, as the criterion prescribes. `time.sleep` is patched so retries are instant.
- The faults are injected on that real path, never in place of it:
  - `worktree.lane_lock` is wrapped (the real lock is still taken inside) to stand for the holder finishing, or for another run planting;
  - `os.scandir` raises for one path (unlistable);
  - `os.path.islink` raises for one path (a check that cannot finish);
  - `os.geteuid` is deleted (the Windows shape).
- The sweep cells call the real `sweep.sweep`, and the rebuild cell the real `worktree.rebuild_for_gate`.

**(c) Fixture includes the fault? — yes.**
- Every redirect is written the way git or a builder writes it: real `git config --file <common>/config` (`extensions.worktreeConfig`, `core.worktree`), real `git config --worktree`, real `git worktree add` / `move` / `sparse-checkout` run *during* the faked build.
- Where a cell claims the fault is live, it says so first:
  - the common-config cell asserts plain git in the lane reports the victim as its top level;
  - the main-`config.worktree` cell asserts the primary's top level moved to the victim;
  - `_the_plant_runs` proves the planted fsmonitor runs under plain git;
  - the primary `post-checkout` cell proves a plain `git worktree add` runs the hook;
  - the inherited-add cell asserts git's copy really holds `name = Prim` and no `worktree =`.
- The half-added entry (`_half_added`) mirrors git's write order (`locked`, `gitdir`, no `commondir` yet). The killed lane is a real `shutil.rmtree` of the lane's git dir.

## Gates and checks run (all through the project's own runners)

- **C4** `run-verify.sh`: **PASS** (above).
- **T2** `run-docs-check.sh`: `docs lint clean, site render + link audit clean` (72 pages).
- **T3** `run-suite.sh` (advisory). Run 2, on the final tree:
  - Root suite: 52 ran, 1 failure, `test_render_then_slice`. It fails only because its rendered project's suite hits `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude, interactive; `['PATH'] != []`). `test_update_compat` passes (see Disclosures for run 1).
  - Offline driver suite (`template/tests`): 3367 ran, `FAILED (failures=1, skipped=2)`. The single failure is that same test; no errors. Verdict line: `PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)`, both from that one test.
  - That test fails the same way on an extracted, unpatched 71eeff3 tree (`.scratch-1029/base`, `tests.test_leaf_workspace_admission`: 62 ran, the same 1 failure). It is the host `PATH` problem the ruling puts out of this slice.
- **Commit hooks** (`.pre-commit-config.yaml`):
  - `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` over `patch.diff` and every changed file: clean. Host gitleaks is 8.21.2; the hook pins v8.30.1.
  - `forbid-machine-local-files`: no path in the patch matches its pattern.
  - Every added line is ≤100 characters.

## Alternatives ruled out (with costs)

1. **`--work-tree` only for lane calls.**
   - What it would take: a `tree=` keyword on `worktree._git`, set at the 12 lane and overflow call sites (`worktree.py:290`×2, `:310`, `:360`×2, `:366`, `:410`×2, `:557`, `:608`; `sweep.py:367-368`×2). That is 12 edits plus the keyword. It also leaves two rules to keep in sync, and leaves the primary's own `fetch` / `worktree add` (`worktree.py:279-282`, `:349-352`, `:395-417`, `leaves.py:6708-6759`) honouring a `core.worktree`.
   - Chosen instead: always on. Two changed lines (`worktree.py:101-102`); every caller already hands in the top of its tree (checked at each call site listed).
2. **Hold on *any* setting in the main checkout's `config.worktree`.** One line shorter than `_moves_work_tree`. But every Do of an instance whose operator ran `git config --worktree <anything>` in the primary would be refused until they moved the setting. Only what moves the work tree is judged, and anything unreadable holds (fail closed).
3. **Hold on every entry's `config.worktree` `core.worktree`.** `copy_filtered_worktree_config` writes the source file byte for byte *before* it unsets `core.worktree`. Another lane's `git worktree add` would therefore refuse Do transiently: the item-5 class of false refusal, for every entry rather than one. The driver runs git only in its own lane and in the primary, and both are checked.
4. **Reading config with `git config --file … --get-all core.worktree`.** About 5 lines against ~15 for `_moves_work_tree` + `_CONFIG_PLAIN`, so cheaper. Rejected on the invariant, not on cost: the hold and the audit run no git, because git follows exactly what is being checked (`_scan_git` docstring). `git config --file` also follows `include.path`.
5. **A full git value unquoter for `core.worktree`.** About 25-30 lines (quote state, `\\ \" \n \t \b` escapes, inline comments) of hand-written parsing. Chosen instead: a one-line exact-match regex (`_CONFIG_PLAIN`). Only a plain value is evaluated; any quoted, escaped or commented one holds (rubric: exact matches, fail closed).
6. **Accepting git's copy in the main checkout's file and the lane's entry too** (v3 draft). Git never copies into those. Accepting it would let a builder move another worktree's launch settings into the main checkout's file, which publish and a person's git there then honour. The restriction costs one keyword at two call sites.
7. **Re-creating a deleted lane git dir.** Its HEAD, index, logs and refs were never recorded, so it cannot be rebuilt faithfully. Counting it as changed costs 7 lines, and the next Do's in-lock hold already refuses the dangling lane `.git`.

## Known limits / residuals (also in docs/04-do.md "What this does not cover")

- `<common>/config` (plus `info/attributes` and included files) is not checked. `worktree._git` is no longer moved by a `core.worktree` there, but a gate's own git, publish's stash and a person's git still are. A command set there (a `filter.*.smudge`, `core.sshCommand`) still runs; only hooks and fsmonitor are neutralised. Raw-`subprocess` git (publish's stash/restore, other `leaves.py` calls, `integrate.py`, which keeps its own `_git` at `integrate.py:214`) is the documented follow-up.
- A concurrent builder in another lane can still plant between this Do's last check and `ensure`'s git (documented).
- Fail-closed false refusals, all rare:
  - a target that is itself a linked worktree, whose main checkout's `config.worktree` sets `core.worktree` to the main worktree (the hold compares against the target);
  - a source `config.worktree` with `bare = yes` / `on` / `1`, or with two `core.worktree` lines: git's own unset (value pattern `true`, single-value) leaves those in the copy, while the model drops them;
  - a copy source that is changed during the build and then copied by a `git worktree add` (judged against the launch reading);
  - a `commondir` / `gitdir` read in the microseconds between git's `open(O_TRUNC)` and its `write` (an empty file).
  Each prints the file and its fix; re-running clears the transient ones.

## Disclosures

- **Scratch dir.** `.scratch-1029/` is an untracked directory in the worktree, not in `patch.diff`. It holds:
  - experiment repos from iteration 3's earlier probing, whose nested `.git` entries were renamed to `dot-git-inert` (see T3 run 1 below);
  - the v3 production copies and checksums used for the v2 swap;
  - an extracted base tree used to confirm the pre-existing T3 failure;
  - the clean-base apply check, and the C4 / T3 logs.

  Nothing was removed (no `rm`, by rule); the harness reclaims the worktree.
- **T3 run 1.** It showed an extra root-suite ERROR, `test_update_compat` setUpClass: `fatal: No url found for submodule path '.scratch-1029/exp1/checkout'`. That test copies the working tree *with* `.git` dirs and `git add -A`s it, so my experiment repos became gitlinks. The scratch repos were made inert and T3 re-run (run 2, above). It is not a patch defect, but the driver's own T3 at Check runs in this worktree too.
- No push, no PR, no `gh` call.
- `deferred-findings.json` (the human-judgment items) is untouched: not build work.

# Advisory code review — issue_1029 (builder-sandbox-base-no-root-and-git-audit)

Lenses: correctness bugs the patch introduces, and reuse/simplification. Every line cited is in the patched tree at `$PDCA_TARGET`. This review is advisory and does not gate.

## Findings

- NEEDS-HUMAN [impl] — **The pre-Do hold and the launch record disagree on a missing `commondir`, and the post-build audit refuses copy-in when another lane is part-way through `git worktree add`.**
  - `_bad_entries` (`template/src/pdca_harness/leaves.py:3543`) flags a `worktrees/*` entry whose `commondir` is absent (`None != _COMMONDIR`). `_git_links` (`leaves.py:3660`) deliberately accepts `None` as "another lane's `git worktree add` under way".
  - So when lane B's `ensure` or a pinned/overflow `worktree add` is part-way through writing its entry, lane A's hold (`leaves.py:2541`, which runs before the lane lock at `:2565`) refuses Do with a "not git's" line.
  - After the build, the same window makes `_git_redirects` write `../..` into the other lane's entry and add it to `changed` (`leaves.py:3784`). This lane's copy-in is then refused, although the builder did nothing.
  - A recorded `gitdir` that another lane's `git worktree remove` is deleting has the same problem: `leaves.py:3787-3789` writes it back into an entry git is part-way through removing.
  - The refusals fail closed and do not open a hole, but they are false refusals under concurrent lanes.
  - Fix: share one entry check between `_bad_entries` and `_git_links` and give `_bad_entries` the same `None` tolerance. That also removes the duplicated commondir/gitdir checks. Consider not counting a missing file in an entry that existed at launch as builder-caused.
- NEEDS-HUMAN [impl] — **An isolation-failure refusal still records an attempt.** `_do_build_command` calls `_record_loop_attempt` (`leaves.py:3844`) and `worktree.ensure` before `_builder_edit_root` refuses (`leaves.py:3856`).
  - A Do refused for an isolation failure therefore appends to `loop-telemetry.json` and inflates `iterations_to_pass`, though no builder ran.
  - This differs from the stated contract at `leaves.py:2534-2535` ("a refused Do … counts no attempt"). The no-worktree refusal tests check that contract (`template/tests/test_builder_sandbox.py:274-277`), but the isolation-failure cell (`test_builder_sandbox.py:321-330`) does not.
  - Moving `_record_loop_attempt` below `_builder_edit_root` closes it, and costs nothing for the launched path. This is the same "partial state on failure" class the rubric names. The #235 `WorktreeError` path has the same order already, so that part is pre-existing.
- NEEDS-HUMAN [human] — **The documented residual "the common dir's own `config` is not checked" (`docs/04-do.md:384-386`) leaves `worktree._git` able to run a builder's command.**
  - The audit treats `<common>/` as reachable by the builder. With that same reach, a builder can set `core.sshCommand` (used by `fetch` at `worktree.py`'s `ensure`) or a `filter.<x>.smudge` driver plus `info/attributes` (run by `reset --hard`) in `<common>/config`.
  - The driver's next `_git` call would run it, and `_NO_HOOKS` (`template/src/pdca_harness/worktree.py:84`) does not cover it.
  - That partly contradicts the brief's goal that "`worktree._git` cannot be turned into a code path the driver executes". The success criterion, however, only asks for hooks and fsmonitor.
  - The decision for a human: is the residual accepted for this child with a follow-up issue reference (per the rubric's out-of-scope rule), or do the brief's goal and docs need narrowing to say so explicitly?
- NEEDS-HUMAN [impl] — **T3 (non-gating) is red.** One driver-suite failure shows up twice: in the root suite's rendered run and in the template run (`gate-logs/T3-suite.log:1466`, `:3495`). It is `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude, interactive), with a `PATH` value mismatch.
  - The diff touches neither publish nor that test, and `_NO_HOOKS` changes argv, not env. So the failure looks pre-existing or environmental.
  - Confirm that by running the suite on base `38a145c`, and record the result before sign-off, so the red is not waved through as unrelated.
- **Minor simplification (P3, no tag needed):** with no worktree, `_in_place_target` runs twice per Do, from `_target_checkout` (`leaves.py:2540`) and again from `_builder_edit_root`. The second run re-checks under the lane lock, which is defensible. The fallback `_target_checkout` call inside `_do_build_command` is reachable only when no caller passes `target`, and a one-line comment there would make that clear.

## No issues found

- The `_NO_HOOKS` change: `core.fsmonitor=` being empty, and `/dev/null` as `hooksPath`.
- `_link_state`: it does not follow links (`O_NOFOLLOW`) and its reads are capped.
- `_put_back`: it swaps the file in with an atomic rename.
- The `finally` placement of `_after_builder`: one unconfined line per Do, and it also runs when the builder raises.
- The `refuse_with` ordering in `_bring_in`: what the builder planted is taken out before the refusal.
- The test-fixture migrations in the seven touched suites.

<!-- pdca:leaf-complete -->

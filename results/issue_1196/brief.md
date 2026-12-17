- **Slug:** leaves-leaf-confine-module
- **Defect:** the sandbox policy for the review, advisory and plan-advisory leaves lives
  inside the 11.8k-line `leaves.py` (`leaves.py:8066-9435` on `origin/main`): credential
  read-denies, operator deny carry-over, Claude CLI argv/env confinement and settings
  seeding. A change to a credential deny lands in the same file as a prompt change and
  can't be reviewed or tested as a unit.
- **Success criterion:** `pdca_harness.leaf_confine` exists and DEFINES
  `_seed_sandbox_agents`, `_seed_sandbox_gate_logs`, `_deny_credentials`,
  `_operator_denies`, `_carry_operator_denies`, `_check_leaf_confinement`,
  `_unconfinable_argv`, `_unconfinable_env`, `_sandbox_argv`, `_seed_sandbox_settings`,
  `_seed_plan_sandbox_settings`, `_entries` and `_operator_denies`. In general it defines
  every top-level name in `leaves.py:8066-9402`: 68 names on `origin/main`, which is all 69
  in 8066-9435 except `_confine_and_seed`. `leaves.py`'s AST has no top-level definition of any
  of them, and `_confine_and_seed` (9403-9432) is still DEFINED in `leaves`. A fresh interpreter importing `pdca_harness.leaf_confine` does
  not load `pdca_harness.leaves`, and the module source names `leaves` in no import.
  Every `leaves.<name>` the existing tests read still resolves. Both target suites pass.
  The only change allowed in an existing test file is retargeting a `mock.patch` whose
  symbol moved together with ALL its callers. That set is exactly
  `test_driver_slice.py:1842` and `:2143` (`_entries`), `:2145` (`_operator_denies`) and
  `test_plan_advisory.py:427` (`_entries`). Every caller of `_entries` (8532, 8543, 8562)
  and of `_operator_denies` (`_carry_operator_denies` 8865) moves, so a patch left on
  `leaves` would intercept nothing.
  - Retargets use the string form `mock.patch("pdca_harness.leaf_confine.<name>", …)` and
    never a module-top import of the new module.
  - They DROP `create=True`, so a typo in the new path raises instead of creating a dead
    attribute. The flag existed only for a red leg that predates the deny builder.
  - Assertions and inputs stay unchanged.
  - Each retarget must be shown to be load-bearing: build-notes lists every retargeted
    line together with that test's result when the patch is pointed back at `leaves`, and
    that result must be a failure (the injected fault no longer reaches the code).
  - `test_plan_advisory.py:142` (`mock.patch.object(leaves, "_seed_sandbox_settings")`) is
    NOT retargeted. Both callers of `_seed_sandbox_settings` (`_seed_builder_settings` 6206,
    `_confine_and_seed` 9414) stay in `leaves` and call it through `leaves`' namespace, so
    the patch keeps intercepting every call it intercepted before.
- **Falsifiability:** red on `origin/main`: the module is absent and `leaves.py` defines
  the symbols. The new test loads the module via `importlib` inside the test, so the red
  leg fails an assertion, not an import. The string-form retargets also fail at runtime
  (not at load) on the red leg, so they don't turn C4 into 77. The environment is C4
  `run-verify.sh` (production reverted, tests kept) plus T3 `run-suite.sh`.
- **Invariant to restore:** the leaf confinement policy is a module of its own that
  `leaves` depends on and that never depends on `leaves`. A patch on a moved symbol
  intercepts the call it intercepted before. Source: #505 §1; AGENTS.md § Review rubric
  (reviewable as one unit).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** 1195, 1197
- **Ordering note:** shares `leaves.py` (import block) with child-1 and child-3. The builder
  launch block (`leaves.py:5528-6729`) calls into this cluster (`_seed_sandbox_settings`
  from `_seed_builder_settings` 6206, `_unconfinable_argv`) and stays in `leaves`.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** move the review/advisory/plan-advisory confinement cluster
  (`leaves.py:8066-9402`) into `template/src/pdca_harness/leaf_confine.py`. `leaves` imports
  back what it still uses. No helper moves INTO the new module from elsewhere in `leaves`:
  the cluster's only external references are `_FAIL_STARTUP`, `_memory_log_for` and
  `_replace_record`, and all three are used only by `_confine_and_seed` (9422, 9427,
  9432). So `_confine_and_seed` (9403-9432), the runner-side glue that files a startup
  failure, STAYS in `leaves` with them. `merge.py` (`leaves._replace_record` at 723 and
  869) is untouched. No behaviour or message change / out of scope:
  - `_confine_and_seed` (9403) and the helpers it uses (`_FAIL_STARTUP` 9529,
    `_memory_log_for` 438, `_replace_record` 1554);
  - `run_review`, `_run_review_sandboxed` (9436), `_run_advisory_sandboxed` and
    `_run_plan_advisory_sandboxed` (leaf runners; tests patch them on `leaves`, so they stay);
  - the builder launch block (5528-6729);
  - `sandbox_bin_dir`/`sandbox_path` (693-757, invocation core, #711/#1079);
  - any change to what is denied.
- **Cases:** none: one path (a move with no behaviour change; the patch-seam rule is in the
  criterion).
- **Repro instruction:**
  `git -C ../pdca-harness grep -n "^def _seed_sandbox_settings\|^def _deny_credentials" origin/main -- template/src/pdca_harness/leaves.py`
  matches. `template/src/pdca_harness/leaf_confine.py` does not exist.
- **External dependencies:** none
- **Test file:** template/tests/test_leaf_confine_boundary.py (new, owned by this child
  alone. 1195 and 1197 each create their own file, so the three never share one and there
  is no add/add conflict in whatever wave order they land).
- **Citations expected:** Do must cite path:line on the target branch for every change.
- **Prior-art check (triage cycles):** merged: the cluster grew through confinement fixes in
  `leaves.py` history (`433bbf3` "deny credential reads and env in seeded leaf policies",
  `3ffaae4` "confine an exempted leaf to the harness's own settings"), and no commit
  extracts it. Closed-unmerged PRs
  touching `leaves.py`: 1088, 983, 975, 967, 600, 599, 598, none of them an extraction. Open
  PRs: none. #1079 (open) touches `sandbox_bin_dir`, outside this cut.
- **Supersedes:** none
- **Disposition hint:** likely-fix

Plan-review response (plan-advisory-plan-reviewer.md):
- Helper carve-out: option (a). `_confine_and_seed` stays in `leaves` as glue, so nothing
  moves in from the rest of `leaves`, and `merge.py` is untouched. An AST pass confirms
  those three helpers are the cluster's only external references, all from
  `_confine_and_seed`.
- `test_plan_advisory.py:142`: under (a) both callers of `_seed_sandbox_settings` stay in
  `leaves`, so that patch is left as-is and still intercepts. The retarget set is now
  exact.
- `create=True`: retargets drop it, and each retarget must be shown load-bearing in
  build-notes.
- Test-file collision: each child now owns its own test file.
- Thread: the planner checked #505 §1 on this pass. It asks to "break the ~20 import
  cycles … extract the shared low-level pieces" and to split `leaves.py`; the cut follows
  #1059's split-proposal.
- NEEDS-HUMAN at sign-off: #505's own constraint is that the instance tests stay "green
  unmodified". #1059's brief relaxed that to "change only where a `mock.patch` target
  follows a moved symbol", and this brief relies on that relaxation (4 lines). Confirm it
  stands.

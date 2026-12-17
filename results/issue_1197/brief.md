- **Slug:** leaves-do-input-safety-module
- **Defect:** the Do-side input safety lives inside the 11.8k-line `leaves.py`
  (`leaves.py:3379-5413` on `origin/main`). That is the bundle input hold, copy-in of the
  builder's output, the bundle audit and planted-file scrub, and the git-link safety around
  the builder's checkout (`_scan_git`, `_git_redirects`, `_put_back`). It is the check that
  a builder could not redirect git or plant files, and it can't be reviewed or tested apart
  from the leaf logic.
- **Success criterion:** `pdca_harness.do_safety` exists and DEFINES `_take_hold`,
  `_copy_in`, `_bring_in`, `_audit_bundle`, `_scrub_planted`, `_bundle_listing`,
  `_new_output_dir`, `_scan_git`, `_git_links`, `_git_redirects` and `_put_back`. More
  exactly, it defines every name in the Move list under Scope (106 names on `origin/main`),
  and `leaves.py`'s AST has no top-level definition of any of them. The Stay list's 7 names
  are still DEFINED in `leaves`. The test asserts both lists by name. A fresh interpreter importing `pdca_harness.do_safety` does not load
  `pdca_harness.leaves`, and the module source names `leaves` in no import. Every
  `leaves.<name>` the existing tests read still resolves, `DoRefused` included as the same
  class object. Both target suites pass. The only change allowed in an existing test file
  is retargeting a `mock.patch` whose seam moved, using the string form
  `mock.patch("pdca_harness.do_safety.<name>", …)`: `test_evidence_provenance.py:480`
  (`_copy_in`, called from `_bring_in`) is the known one. Assertions and inputs stay
  unchanged, and every retarget is listed in build-notes. Patches whose caller stays in
  `leaves` (`_take_hold`, `_new_output_dir`, `_git_links`, `_bundle_listing`, called from
  `_do_build_launch` 7363 and `_sizer_hold` 2634) keep working unmodified.
- **Falsifiability:** red on `origin/main`: the module is absent and `leaves.py` defines
  the symbols. The new test loads the module via `importlib` inside the test, so the red
  leg fails an assertion, not an import. The environment is C4 `run-verify.sh` plus T3
  `run-suite.sh`.
- **Invariant to restore:** the Do input-safety code is a module of its own that `leaves`
  depends on and that never depends on `leaves`. A patch on a moved symbol intercepts the
  call it intercepted before. Source: #505 §1; AGENTS.md § Review rubric.
  `test_evidence_provenance.py:480` drops `create=True` in its string-form retarget, so a
  wrong path raises instead of creating a dead attribute. build-notes shows that test
  FAILING with the patch pointed back at `leaves`, which proves the retarget is
  load-bearing.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** 1195, 1196
- **Ordering note:** shares `leaves.py` (import block) with child-1 and child-2. The
  builder-sandbox section (5414-6729, its constants `_BUILDER_*`, `_GIT_DENIED*`,
  `_GIT_SHARED` etc. at 5431-5525 included) and the sibling put-back (6730-7319) stay in
  `leaves`. They import from this module what they call: `_put_back`, `_name_moved`,
  `_git_redirects`, `_GitLinks`, `_lstat_id`, `_dir_id`, `_steps`, `_same`, `_inside`,
  `_plain`, `_output_base` and others.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** move the Do input hold / copy-in / audit block (`leaves.py:3379-4518`) and the
  git-link safety block (`leaves.py:4519-5413`; it ENDS before the 5414 "Where a
  cwd-discovery builder runs…" banner) into `template/src/pdca_harness/do_safety.py`.
  `leaves` imports back everything it still uses. No behaviour or message change.
  - **Move list:** every top-level name defined in `leaves.py:3379-5413` except the Stay
    list (93 names), plus these 13 from earlier in `leaves`, which the cluster needs and
    which would otherwise force an import of `leaves`:
    - `DO_OUTPUT_ENV`, `DO_OUTPUT_SUFFIX`, `_COPY_IN_PREFIX`, `_REMOVING_PREFIX`,
      `_PUT_BACK_PREFIX`, `_HOLD_FILE_MAX`, `_HOLD_TOTAL_MAX`, `_WRAPPER_WRITES`,
      `_PAST_PLAN`, `DoRefused`, `_refuse` (3310-3361);
    - `BUILD_ERROR_LOG` and `BUILD_MEMORY_LOG` (89, 95), because `_WRAPPER_WRITES` is
      built from them.

    An AST pass on `origin/main` confirms this set is closed: no moved name references a
    `leaves` name outside it.
  - **Stay list (leaf / launch logic, stays in `leaves`):** `_seed_record` (3464),
    `_seed_changed` (3506), `_drop_output_dir` (3525), `_report_failed_do` (4407),
    `_target_checkout` (4567), `_builder_edit_root` (4600) and `_unconfined_why` (4626).
    Their only callers are `do_build`, `_do_build_launch`, `_builder_launch` and
    `_seed_claude_builder`, which stay. `_Seed`, `_output_entries` and `_builder_left`
    MOVE, because `_bring_in` uses them.
  - Also stay: `_RetryHalt` (3339) and `_hold_before_do` (3363). The cluster does not
    reference them.
  - Keep reachable through `leaves`: `worktree.py:244-245` reads `leaves._settings` and
    `leaves._CONFIG_READ_MAX` (lazy import at 243). Both move, so `leaves` must import
    them back. Repointing `worktree.py` is out of scope.

  / out of scope:
  - `do_build`, `_do_build_launch`, `_sizer_hold` (leaf logic, they stay);
  - the builder-sandbox section and launch block (5414-6729);
  - the sibling put-back (6730-7319);
  - any change to what is held, refused or put back.
- **Cases:** none: one path (a move with no behaviour change; the patch-seam rule is in the
  criterion).
- **Repro instruction:**
  `git -C ../pdca-harness grep -n "^def _scan_git\|^def _bring_in" origin/main -- template/src/pdca_harness/leaves.py`
  matches. `template/src/pdca_harness/do_safety.py` does not exist.
- **External dependencies:** none
- **Test file:** template/tests/test_do_safety_boundary.py (new, owned by this child alone.
  1195 and 1196 each create their own file, so there is no add/add conflict in any wave
  order).
- **Citations expected:** Do must cite path:line on the target branch for every change.
- **Prior-art check (triage cycles):** merged: the cluster grew through the Do hardening
  fixes (`12a5280` "Do puts back bundle inputs the builder changed or removed", `6d0a4fe`,
  `9078dfe`), and no commit extracts it. Closed-unmerged PRs touching `leaves.py`: 1088
  ("keep builders out of the harness root and guard lane git", a behaviour fix), 983, 975,
  967, 600, 599, 598. Open PRs: none.
- **Supersedes:** none
- **Disposition hint:** likely-fix

Plan-review response (plan-advisory-plan-reviewer.md):
- The cut ends at 5413: the builder-sandbox constants (5414-5527) stay, and the Ordering
  note no longer claims them.
- "The rest of the cluster" is replaced by an explicit Move list (106 names) and Stay list
  (7 named), checked closed by an AST pass.
- `BUILD_ERROR_LOG`/`BUILD_MEMORY_LOG` are named as moving. `_RetryHalt`/`_hold_before_do`
  are named as staying, since nothing in the cluster references them.
- The `_copy_in` retarget drops `create=True` and must be shown load-bearing.
- Thread: the planner checked #505 §1 on this pass, and the sibling ids come from
  #1059's `split-lineage.json`.
- NEEDS-HUMAN at sign-off: #505's "tests green unmodified" constraint is relaxed here by
  #1059's ruling (one retarget). Confirm it stands.

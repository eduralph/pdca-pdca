<!-- pdca:split-proposal v1 -->
# Split proposal — issue 1059

## Why this slice is oversized

`leaves.py` is 11,797 lines on `origin/main` (`3192c44`). The issue asks for its safety and
confinement code to move into modules that can be reviewed and tested on their own. The
test suite is bound tightly to that file: 51 test files reference `leaves._*` 398 times,
and there are 276 `mock.patch` sites on `leaves`. So every moved cluster is its own careful,
reviewable step, not one diff.

An AST dependency pass over the top-level definitions (on `origin/main`) finds three
clusters that can each leave alone:

1. **Publisher copy and env scrubbing**, `leaves.py:11125-11621`: `PUBLISH_COPY_INFIX` and
   `PUBLISH_COPY_MARKER` (11188-11189), `_publisher_drop_keys` (11192),
   `_publisher_scrub_env` (11207), `_writable`/`_unlink_writable`/`_rmtree_writable`
   (11254-11284), `_remove_publisher_copy` (11301), `_discard_publisher_copy` (11329),
   `_publisher_copy` (11339), `_publisher_gits` (11533), `_publisher_git_refusal` (11574).
   It needs exactly one symbol from the rest of `leaves`, `_primary_checkout` (1627). It
   uses `publish` only through a function-level import (`publish.cut_base`). No test
   patches one of its symbols.
2. **Review / advisory / plan-advisory leaf confinement**, `leaves.py:8066-9435`:
   - `_seed_sandbox_agents` (8066) and `_seed_sandbox_gate_logs` (8094);
   - the read-rule builders (8316-8649);
   - `_deny_credentials` (8649), `_operator_denies` (8783), `_carry_operator_denies` (8865);
   - `_check_leaf_confinement` (9014), `_unconfinable_argv`/`_unconfinable_env`
     (8944/8986), `_sandbox_argv` (9053);
   - `_seed_sandbox_settings` (9114), `_seed_plan_sandbox_settings` (9343),
     `_confine_and_seed` (9403).

   It needs only `_FAIL_STARTUP`, `_memory_log_for` and `_replace_record` from the rest of
   `leaves`. Tests patch three of its symbols from outside:
   - `test_driver_slice.py:1842,2143` and `test_plan_advisory.py:427` patch `_entries`;
   - `test_driver_slice.py:2145` patches `_operator_denies`;
   - `test_plan_advisory.py:142` patches `_seed_sandbox_settings`.
3. **Do input safety**, `leaves.py:3379-5527`. It has two blocks:
   - input hold / copy-in / bundle audit, 3379-4518: `_mine` … `_audit_bundle` (3617),
     `_scrub_planted` (3665), `_put_back_*`, `_Hold`/`_take_hold` (3873/3987), `_copy_in`
     (4211), `_bring_in` (4290), `_report_failed_do` (4407);
   - git-link safety, 4519-5527: `_plain` … `_scan_git` (5039), `_git_links` (5134),
     `_put_back` (5171), `_git_redirects` (5228).

   The two blocks reference each other's constants (`_COPY_IN_PREFIX`, `_REMOVING_PREFIX`,
   `_GIT_*`), so they move together. From the rest of `leaves` they need `DoRefused`,
   `_refuse`, `_output_base`, the `DO_OUTPUT_*` constants and the hold limits. Tests patch
   `_copy_in` (`test_evidence_provenance.py:480`); `_bring_in` (in the cluster) calls it.

The invocation core (`leaves.py:347-1627`) stays in `leaves` for #711. So do the builder
launch block (5528-6729, which reads both cluster 2 and cluster 3), the sibling put-back
(6730-7319) and the prompts (#716). Three children: fewer would make one Do move ~3.5k
lines, and more would cut through clusters that only move as a whole.

## Wave sketch

None of the three builds on another's result. Each one's code reaches only into the part
of `leaves` that stays. But all three edit `leaves.py`: its import block (`leaves.py:60-75`)
and their own cut regions. Folded from one base, they would collide on the import lines. So
each pair declares `Conflicts with`, and they land in three separate waves, in any order.
#1076 (same batch) declares `Depends on` child-1, so child-1 is the one worth landing first.

<!-- pdca:child child-1 -->
- **Slug:** leaves-publisher-confine-module
- **Defect:** the publisher leaf's copy and env-scrubbing code (`leaves.py:11125-11621` on
  `origin/main`) lives inside the 11.8k-line `leaves.py`. It is the trust boundary of
  publish (#931/#932): no forge or git credential and no checkout with an `origin`. Yet it
  can't be reviewed or imported without the whole leaf module. `sweep.py:45` imports all of
  `leaves` only to read `PUBLISH_COPY_INFIX`/`PUBLISH_COPY_MARKER` and call
  `_remove_publisher_copy` (`sweep.py:120,133,334`).
- **Success criterion:** `pdca_harness.publisher_confine` exists and DEFINES
  `PUBLISH_COPY_INFIX`, `PUBLISH_COPY_MARKER`, `_publisher_drop_keys`,
  `_publisher_scrub_env`, `_remove_publisher_copy`, `_discard_publisher_copy`,
  `_publisher_copy`, `_publisher_gits` and `_publisher_git_refusal`. `leaves.py`'s AST has
  no top-level `def`/assignment of any of them; `leaves` only imports them. A fresh
  interpreter that imports `pdca_harness.publisher_confine` has neither
  `pdca_harness.leaves` nor `pdca_harness.publish` in `sys.modules`, and the module source
  names `leaves` in no import. Every `leaves.<name>` the existing tests and `sweep.py` use
  still resolves. Both target suites pass with no existing test file modified.
- **Falsifiability:** red on `origin/main`: the module is absent and `leaves.py` defines
  the symbols, so the new test's assertions fail. It must load the module inside the test
  via `importlib`, never at module top, so the red leg fails an assertion instead of an
  import, which C4 would score 77. The environment is C4 `engine/scripts/run-verify.sh`,
  which reverts the production hunks (new module + `leaves.py` cut) and keeps the test,
  and the T3 `run-suite.sh` for the no-regression half.
- **Invariant to restore:** the publisher's confinement code is a module of its own that
  `leaves` depends on and that depends on neither `leaves` nor `publish` at load. Source:
  #505 §1 (extract the shared low-level pieces the cyclic pairs reach for); ADR-0008
  (stdlib-only, no new dependency).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** child-2, child-3
- **Ordering note:** shares `leaves.py` (import block) with child-2 and child-3. #1076
  depends on this child.
- **Surfaces:** data
- **Difficulty:** medium
- **Scope:** move the publisher copy / env-scrub / git-refusal cluster
  (`leaves.py:11125-11621`, the `PUBLISH_COPY_*` comment block included) into
  `template/src/pdca_harness/publisher_confine.py`, with no behaviour or message change /
  out of scope: `run_publish`, `_publish_prompt` and `_stub_publish` (leaf logic, they
  stay); `sweep.py` (#1076 repoints it); `integrate.py`; any change to what the publisher
  is denied.
- **Cases:** none: one path (a move with no behaviour change).
- **Repro instruction:**
  `git -C ../pdca-harness grep -n "^def _publisher_copy\|^PUBLISH_COPY_INFIX" origin/main -- template/src/pdca_harness/leaves.py`
  matches. `git -C ../pdca-harness ls-tree origin/main template/src/pdca_harness/publisher_confine.py`
  prints nothing.
- **External dependencies:** none
- **Test file:** template/tests/test_leaves_module_boundaries.py (new; one TestCase for
  this module: definitions, `leaves` AST, and a subprocess import check run with
  `sys.executable` and the `pdca_harness` package's parent on `PYTHONPATH`, so it works
  under both `cd template && PYTHONPATH=src` and the root runner).
- **Citations expected:** Do must cite path:line on the target branch for every change.
  `_publisher_copy` needs `_primary_checkout` (`leaves.py:1627`), which `leaves` also uses
  elsewhere. Mirror its existing function-level `from . import publish` (`leaves.py:1644`)
  rather than importing `leaves` back.
- **Prior-art check (triage cycles):** merged: the cluster came in with `303f653` (#932,
  "give the publisher leaf a no-remote copy of the target"), and nothing since moved it.
  Closed-unmerged PRs touching `leaves.py`/`sweep.py` (INTEGRATION §5): 1088, 983, 975, 967,
  600, 599, 598, all behaviour fixes and none a module extraction. Open PRs: none.
- **Supersedes:** none
- **Disposition hint:** likely-fix
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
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
  `_seed_plan_sandbox_settings` and `_confine_and_seed`. `leaves.py`'s AST has no top-level
  definition of any of them. A fresh interpreter importing `pdca_harness.leaf_confine` does
  not load `pdca_harness.leaves`, and the module source names `leaves` in no import.
  Every `leaves.<name>` the existing tests read still resolves. Both target suites pass.
  The only change allowed in an existing test file is retargeting a `mock.patch` whose
  symbol moved to its new home:
  - `test_driver_slice.py:1842,2143,2145` and `test_plan_advisory.py:427`;
  - `test_plan_advisory.py:142` if that seam moves.

  Retargets use the string form `mock.patch("pdca_harness.leaf_confine.<name>", …)` and
  never a module-top import of the new module. Assertions and inputs stay unchanged, and
  every retargeted line is listed in build-notes.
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
- **Conflicts with:** child-1, child-3
- **Ordering note:** shares `leaves.py` (import block) with child-1 and child-3. The builder
  launch block (`leaves.py:5528-6729`) calls into this cluster (`_seed_sandbox_settings`
  from `_seed_builder_settings` 6206, `_unconfinable_argv`) and stays in `leaves`.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** move the review/advisory/plan-advisory confinement cluster
  (`leaves.py:8066-9435`) into `template/src/pdca_harness/leaf_confine.py`, together with
  whatever small helpers it needs that would otherwise force an import of `leaves`
  (`_FAIL_STARTUP`, `_memory_log_for`, `_replace_record`; `leaves` keeps them reachable).
  No behaviour or message change / out of scope:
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
- **Test file:** template/tests/test_leaves_module_boundaries.py (append one TestCase for
  `leaf_confine`; create the file if child-1 has not landed in this base).
- **Citations expected:** Do must cite path:line on the target branch for every change.
- **Prior-art check (triage cycles):** merged: the cluster grew through confinement fixes in
  `leaves.py` history (`433bbf3` "deny credential reads and env in seeded leaf policies",
  `3ffaae4` "confine an exempted leaf to the harness's own settings"), and no commit
  extracts it. Closed-unmerged PRs
  touching `leaves.py`: 1088, 983, 975, 967, 600, 599, 598, none of them an extraction. Open
  PRs: none. #1079 (open) touches `sandbox_bin_dir`, outside this cut.
- **Supersedes:** none
- **Disposition hint:** likely-fix
<!-- pdca:end child-2 -->

<!-- pdca:child child-3 -->
- **Slug:** leaves-do-input-safety-module
- **Defect:** the Do-side input safety lives inside the 11.8k-line `leaves.py`
  (`leaves.py:3379-5527` on `origin/main`). That is the bundle input hold, copy-in of the
  builder's output, the bundle audit and planted-file scrub, and the git-link safety around
  the builder's checkout (`_scan_git`, `_git_redirects`, `_put_back`). It is the check that
  a builder could not redirect git or plant files, and it can't be reviewed or tested apart
  from the leaf logic.
- **Success criterion:** `pdca_harness.do_safety` exists and DEFINES `_take_hold`,
  `_copy_in`, `_bring_in`, `_audit_bundle`, `_scrub_planted`, `_bundle_listing`,
  `_new_output_dir`, `_scan_git`, `_git_links`, `_git_redirects` and `_put_back`, with the
  rest of the 3379-5527 cluster they need. `leaves.py`'s AST has no top-level definition of
  any of them. A fresh interpreter importing `pdca_harness.do_safety` does not load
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
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** child-1, child-2
- **Ordering note:** shares `leaves.py` (import block) with child-1 and child-2. The
  builder launch block (5528-6729) and the sibling put-back (6730-7319) read this
  cluster's `_GIT_*` constants and `_put_back`, `_git_redirects`. They stay in `leaves` and
  import them.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** move the Do input hold / copy-in / audit block (`leaves.py:3379-4518`) and the
  git-link safety block (`leaves.py:4519-5527`) into
  `template/src/pdca_harness/do_safety.py`, together with the small pieces they need that
  would otherwise force an import of `leaves` (`DoRefused`, `_refuse`, `_output_base`,
  `DO_OUTPUT_*`, the hold limits; `leaves` keeps them reachable). No behaviour or message
  change / out of scope:
  - `do_build`, `_do_build_launch`, `_sizer_hold` (leaf logic, they stay);
  - the builder launch block (5528-6729);
  - the sibling put-back (6730-7319);
  - any change to what is held, refused or put back.
- **Cases:** none: one path (a move with no behaviour change; the patch-seam rule is in the
  criterion).
- **Repro instruction:**
  `git -C ../pdca-harness grep -n "^def _scan_git\|^def _bring_in" origin/main -- template/src/pdca_harness/leaves.py`
  matches. `template/src/pdca_harness/do_safety.py` does not exist.
- **External dependencies:** none
- **Test file:** template/tests/test_leaves_module_boundaries.py (append one TestCase for
  `do_safety`; create the file if no earlier child has landed in this base).
- **Citations expected:** Do must cite path:line on the target branch for every change.
- **Prior-art check (triage cycles):** merged: the cluster grew through the Do hardening
  fixes (`12a5280` "Do puts back bundle inputs the builder changed or removed", `6d0a4fe`,
  `9078dfe`), and no commit extracts it. Closed-unmerged PRs touching `leaves.py`: 1088
  ("keep builders out of the harness root and guard lane git", a behaviour fix), 983, 975,
  967, 600, 599, 598. Open PRs: none.
- **Supersedes:** none
- **Disposition hint:** likely-fix
<!-- pdca:end child-3 -->

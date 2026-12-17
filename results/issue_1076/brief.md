# Brief — issue 1076 / sweep-import-light

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.

- **Slug:** sweep-import-light
- **Defect:** `doctor` imports `sweep` lazily "so doctor stays import-light"
  (`doctor.py:94`, `:117`, `:1083`). But importing `pdca_harness.sweep` loads the whole leaf
  machinery: in a fresh interpreter on `origin/main` (`3192c44`) it pulls in 29
  `pdca_harness` modules, `leaves` (11.8k lines) and `publish` among them. It does so on
  three paths, two at import and one at call time:
  - **direct:** `sweep.py:45` `from . import hold, integrate, leaves, worktree`. `leaves` is
    used only for `PUBLISH_COPY_INFIX` (`sweep.py:120`), `PUBLISH_COPY_MARKER`
    (`sweep.py:133`) and `_remove_publisher_copy` (`sweep.py:334`).
  - **transitive, and reached first:** `sweep → integrate` (`integrate.py:91` imports
    `publish` eagerly) `→ publish` (`publish.py:34` imports `leaves` eagerly). `sweep` needs
    only `integrate.INTEG_INFIX` (`sweep.py:100`) and `integrate.integ_lock`
    (`sweep.py:355`). `doctor._footprint_counts` itself imports `integrate`
    (`doctor.py:94`) for `INTEG_INFIX`.
  - **call time, on every target lookup:** `sweep.target_checkouts` starts with
    `from . import publish` (`sweep.py:67`), before any loop. It uses only
    `publish._checkout_path` (`sweep.py:77`, `:84`; defined `publish.py:759-767`, which
    needs only `Config`/`Path`) and `publish._resolve_target` (`sweep.py:80`; defined
    `publish.py:728-741`, which needs only `brief.repo_target`, `brief.field` and
    `_slugify` at `:744`). Both doctor probes call `target_checkouts` (`doctor.py:96`,
    `:120`), so they load `publish → leaves` even with zero targets.

  So moving the two constants, as the issue's title suggests, changes nothing that
  anyone can observe. Reported as a P3 follow-up in #932's Check (SUMMARY §10, draft PR
  #1021).
- **Success criterion:** in a fresh interpreter (subprocess, `sys.executable`), importing
  `pdca_harness.sweep` leaves `pdca_harness.leaves` and `pdca_harness.publish` out of
  `sys.modules`. Three calls don't load them either, on a minimal `Config` whose
  `bundle_root` holds ONE `issue_*` bundle whose `brief.md` names a
  `Repo + branch target` (the checkout need not exist, so `_resolve_target` and
  `_checkout_path` both run):
  - `sweep.target_checkouts(cfg)`;
  - `doctor._footprint_counts(cfg)`;
  - `doctor._space_roots(cfg)`. `sweep`'s behaviour
  is unchanged: `template/tests/test_sweep.py` passes unmodified (publisher-copy
  recognition/removal, integration-tree locking), and so do both target suites.
- **Falsifiability:** red on the base this bundle builds on: `origin/main`, or the wave's
  folded line carrying #1195. There `sweep` still imports `leaves` and reaches `publish`
  through `integrate`, so the subprocess reports both modules loaded and the assertion
  fails. The test runs the import in a child interpreter and asserts on its reported
  `sys.modules`, so the red leg is an assertion failure, not an import error. The
  environment is C4 `engine/scripts/run-verify.sh` (production hunks reverted, new test
  kept), which resets to `$PDCA_VERIFY_BASE` when #1195 is folded in an earlier wave.
- **Invariant to restore:** importing `sweep`, resolving the sweep's targets
  (`target_checkouts`), and doctor's footprint probes (`_footprint_counts`, `_space_roots`)
  depend only on the light target/worktree/lock/marker layer, never on the leaf or publish
  machinery. That is exactly what the test asserts. A full `sweep.sweep()` run over real
  lanes is NOT claimed: it can still reach `leaves` lazily through
  `worktree.py:243` (`_lane_settings_ok`), which this bundle leaves alone. Today the
  invariant holds for none of the modules on the path: `sweep`, `integrate`'s import
  surface and `doctor._footprint_counts` all reach `leaves`. Source: the module's own
  contract `doctor.py:94` "lazy: doctor stays import-light"; #505 §1 (break the
  `leaves ↔ publish` / `worktree ↔ publish` import cycles by extracting the shared
  low-level pieces).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Depends on:** 1195
- **Ordering note:** depends on 1195 (#1059 child-1), which moves the publisher-copy
  constants and `_remove_publisher_copy` into `pdca_harness.publisher_confine`, a module
  that loads neither `leaves` nor `publish`. This bundle repoints `sweep` at it rather than
  re-extracting the same code.
  - Files this bundle edits: `sweep.py`, `doctor.py` (94, the `integrate` import),
    `integrate.py`, `publish.py`, and the new light module(s).
  - 1195/1196/1197 edit `leaves.py` plus their own new modules, and none of them edits
    these files; 1118 is docs only. So there is no file overlap.
  - 1195's moved `_primary_checkout` keeps calling `publish._resolve_target`/
    `_checkout_path` through `publish`, which this bundle keeps bound.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** remove the leaf and publish machinery from the import closure of `sweep`, of
  `target_checkouts` and of `doctor`'s footprint probes, on all three paths. Prefer
  removing the dependency over deferring it (principles §3.1). The expected shape:
  - **direct:** `sweep` takes `PUBLISH_COPY_INFIX`, `PUBLISH_COPY_MARKER` and
    `_remove_publisher_copy` from 1195's `publisher_confine` and drops `leaves` from
    `sweep.py:45`. It also updates the stale `leaves._publisher_copy` /
    `leaves._remove_publisher_copy` docstring references (`sweep.py:105`, `:110`).
  - **transitive:** move `INTEG_INFIX` and `integ_lock` out of `integrate` into a module
    that loads neither `leaves` nor `publish`, and keep `integ_lock`'s own lazy `worktree`
    import. `integrate` re-binds both names at module level, so
    `mock.patch.object(integrate, "integ_lock", …)` (`test_integrate.py:247`, `:279`,
    `:309`; `test_integrate_stack_bases.py:1339`) still intercepts `fold`, and so does
    `gates.py:512` (`integrate.integ_lock`). `sweep` and `doctor._footprint_counts` import
    them from the light module. `integrate`'s eager `publish` import stays.
  - **call time:** move `_checkout_path`, `_resolve_target` and the `_slugify` they need out
    of `publish` into a light module, and have `target_checkouts` import from there.
    `publish` re-binds all three names, so its ~50 in-package callers and
    `mock.patch("pdca_harness.publish._resolve_target")` (`test_rubric.py:280`) are
    unchanged.

  Do names the new module(s). One module for both groups is fine. The test asserts that
  each one loads neither `leaves` nor `publish`.
  / out of scope:
  - `doctor`'s explicit leaf probes that import `leaves` on purpose (`doctor.py:82`,
    `:248`, `:267`, `:348`, `:544`);
  - `cli.py`'s eager imports (the CLI loads `leaves` for its commands by design);
  - the #932 follow-up about a still-running publisher's copy after a SIGKILLed driver;
  - any change to what `sweep` removes or keeps;
  - the remaining import cycles of #505 §1;
  - `worktree._target` (`worktree.py:762-769`). It has the same lazy `publish` import, but
    it also needs `publish._stack_base_branch` and is not on the tested path, so it stays;
  - repointing other callers of `publish._checkout_path`/`_resolve_target`;
  - `worktree.py:243`'s lazy `leaves` import.
- **Cases:** none: one path (import structure; sweep's decisions are unchanged and pinned
  by `test_sweep.py`).
- **Repro instruction:** on the target, `cd template && PYTHONPATH=src python3 -c "import sys, pdca_harness.sweep; print('pdca_harness.leaves' in sys.modules, 'pdca_harness.publish' in sys.modules)"`
  prints `True True`.
- **Precondition (Do, before editing):** on the base Do builds on, run
  `cd template && PYTHONPATH=src python3 -c "import sys, pdca_harness.publisher_confine as m; print(hasattr(m, '_remove_publisher_copy'), 'pdca_harness.leaves' in sys.modules, 'pdca_harness.publish' in sys.modules)"`.
  It must print `True False False`. If the module is missing, lacks the three names, or
  loads either module, STOP and report it in build-notes: 1195 did not land as planned.
  Do NOT re-extract the publisher code here.
- **External dependencies:** none
- **Test file:** template/tests/test_sweep_import_light.py
- **Citations expected:** Do must cite path:line on the target branch for every change.
  Peer to mirror: `integrate.py:353` already imports `worktree` lazily "to keep integrate
  importable without the lock helpers". Any surviving deferred import must carry the same
  one-line reason. #1195's `pdca_harness.publisher_confine` is the home of
  `PUBLISH_COPY_INFIX`, `PUBLISH_COPY_MARKER` and `_remove_publisher_copy`.
- **Prior-art check (triage cycles):**
  - Merged, `git -C ../pdca-harness log --oneline origin/main -- template/src/pdca_harness/sweep.py`:
    `303f653` (#932) added the `leaves` import, and nothing later removes it. Recent
    `integrate.py` commits (`4f7c2ab`, `86d5f07`, `9cf278e`, `bbf13e3`) are behaviour
    changes.
  - Closed-unmerged PRs touching `sweep.py`/`integrate.py`/`doctor.py` (INTEGRATION §5):
    1088, 983, 975, 967, 648, 639, none about import structure.
  - Open PRs: none.
- **Supersedes:** the issue's own suggested fix ("move `PUBLISH_COPY_*` to a light shared
  module, or import lazily in `sweep`") is narrowed, not reversed. Measurement shows it
  alone leaves `sweep` loading `leaves` through `integrate → publish`, and through
  `target_checkouts → publish` (`sweep.py:67`). Ruling: human at Plan, 2026-12-15 ("brief
  1076 with a widened goal"). Recorded on #1076, describing all three paths:
  https://github.com/eduralph/pdca-harness/issues/1076#issuecomment-7718689796 (2026-12-15).
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

Plan-review response (plan-advisory-plan-reviewer.md):
- Third path: `sweep.py:67` is now named in Defect and Scope, with the target helpers'
  new home specified. `worktree._target` is ruled out of scope with the reason.
- Criterion and invariant: the invariant is narrowed to exactly what the test asserts. A
  `target_checkouts` leg with a real brief now exercises `_resolve_target` and
  `_checkout_path`, and full `sweep()` runtime is explicitly not claimed.
- `integrate`: the expected shape is named (move `INTEG_INFIX`/`integ_lock`, re-bind them
  for the patch seams), and the edited files are listed against the siblings.
- 1195 design: a Do precondition with a STOP is added.
- Difficulty is raised to high for the wider reach.
- Labels, resolved by the human 2026-12-15: `sev:trivial`/`priority:P3` are kept (no
  user-visible impact). `area:cli` is replaced by `area:orchestration` + `area:publish`,
  and the issue is retitled to the widened scope.

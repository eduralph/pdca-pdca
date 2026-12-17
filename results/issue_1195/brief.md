- **Slug:** leaves-publisher-confine-module
- **Defect:** the publisher leaf's copy and env-scrubbing code (`leaves.py:11125-11621` on
  `origin/main`) lives inside the 11.8k-line `leaves.py`. It is the trust boundary of
  publish (#931/#932): no forge or git credential and no checkout with an `origin`. Yet it
  can't be reviewed or imported without the whole leaf module. `sweep.py:45` imports all of
  `leaves` only to read `PUBLISH_COPY_INFIX`/`PUBLISH_COPY_MARKER` and call
  `_remove_publisher_copy` (`sweep.py:120,133,334`).
- **Success criterion:** `pdca_harness.publisher_confine` exists and DEFINES every
  top-level name of the cluster, which is all 17 defined at `leaves.py:11147-11621`:
  - `_PUBLISHER_DROP_NAMES`, `_PUBLISHER_DROP_PREFIXES`, `_PUBLISHER_MIN_GIT`,
    `_GIT_VERSION_LINE`, `_CMD_PATHEXT`, `PUBLISH_COPY_INFIX`, `PUBLISH_COPY_MARKER`;
  - `_publisher_drop_keys`, `_publisher_scrub_env`, `_writable`, `_unlink_writable`,
    `_rmtree_writable`, `_remove_publisher_copy`, `_discard_publisher_copy`,
    `_publisher_copy`, `_publisher_gits`, `_publisher_git_refusal`;
  - plus `_primary_checkout`, moved from `leaves.py:1627` (see Scope).

  `leaves.py`'s AST has no top-level `def`/assignment of ANY of these 18 names; `leaves`
  only imports them. The test asserts the full list, so no second copy can survive. A fresh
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
- **Conflicts with:** 1196, 1197
- **Ordering note:** shares `leaves.py` (import block) with child-2 and child-3. #1076
  depends on this child.
- **Surfaces:** data
- **Difficulty:** medium
- **Scope:** move the publisher copy / env-scrub / git-refusal cluster
  (`leaves.py:11140-11621`, the `PUBLISH_COPY_*` comment block included) into
  `template/src/pdca_harness/publisher_confine.py`, with no behaviour or message change.
  - **Banner (`leaves.py:11120-11139`) is split, not duplicated.** The separator and the
    "Leaf 5 — Publish … the deterministic `publish` module does the git/draft-PR" header
    (11120-11123) stay in `leaves`, above `run_publish`. The #931/#932 trust-boundary
    rationale (11125-11139) moves verbatim to the head of `publisher_confine.py`. `leaves`
    keeps a one-line pointer to it in its place.
  - **`_primary_checkout` moves with the cluster.** It is the cluster's only dependency
    on the rest of `leaves`: `_publisher_copy` calls it at 11398. Move it from
    `leaves.py:1627-1650` into `publisher_confine.py` as-is, keeping its function-level
    `from . import publish  # lazy: …` (1644). `leaves` imports it back, so its other
    callers (`_bundle_targets` 1660, 1687) are unchanged. The target-resolution rule then
    keeps ONE copy. Do NOT copy its body into the new module. The section comment above
    it (`leaves.py:1592-1626`, which documents `_plan_grant` and its siblings) stays in `leaves`.

  / out of scope: `run_publish`, `_publish_prompt` and `_stub_publish` (leaf logic, they
  stay); `sweep.py` (#1076 repoints it); `integrate.py`; any change to what the publisher
  is denied.
- **Cases:** none: one path (a move with no behaviour change).
- **Repro instruction:**
  `git -C ../pdca-harness grep -n "^def _publisher_copy\|^PUBLISH_COPY_INFIX" origin/main -- template/src/pdca_harness/leaves.py`
  matches. `git -C ../pdca-harness ls-tree origin/main template/src/pdca_harness/publisher_confine.py`
  prints nothing.
- **External dependencies:** none
- **Test file:** template/tests/test_publisher_confine_boundary.py (new, owned by this child
  alone; 1196/1197 each create their own file, so no sibling can hit an add/add conflict.
  It covers definitions, the `leaves` AST, and a subprocess import check run with
  `sys.executable` and the `pdca_harness` package's parent on `PYTHONPATH`, so it works
  under both `cd template && PYTHONPATH=src` and the root runner).
- **Citations expected:** Do must cite path:line on the target branch for every change.
  `_primary_checkout` (`leaves.py:1627`) moves into the new module with its own lazy
  `from . import publish` (`leaves.py:1644`), as Scope says. The new module never imports
  `leaves` back, not even lazily. No test patches any cluster name or `_primary_checkout`
  on `leaves` (grep of `template/tests` for `mock.patch`/`setattr` on these names finds
  none), so no existing test file changes.
- **Prior-art check (triage cycles):** merged: the cluster came in with `303f653` (#932,
  "give the publisher leaf a no-remote copy of the target"), and nothing since moved it.
  Closed-unmerged PRs touching `leaves.py`/`sweep.py` (INTEGRATION §5): 1088, 983, 975, 967,
  600, 599, 598, all behaviour fixes and none a module extraction. Open PRs: none.
- **Supersedes:** none
- **Disposition hint:** likely-fix

Plan-review response (plan-advisory-plan-reviewer.md), all four findings addressed:
- `_primary_checkout`: option (b). It moves into `publisher_confine` with its lazy `publish`
  import, is added to the criterion list, and is named in Scope. That leaves one copy of
  the target-resolution rule.
- Banner: split, and the bounds are given.
- AST check: extended to all 17 cluster names plus `_primary_checkout`.
- Tracker record: checked by the planner on this pass. #505 §1 (open) asks to "break the
  ~20 import cycles … extract the shared low-level pieces" and to split `leaves.py`. The
  sibling ids come from #1059's `split-lineage.json` (children 1195/1196/1197). This
  bundle's prior-art list was taken over unchanged from #1059's verified brief.

The test file is renamed so each child owns its own (see 1196 review).

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the regression test reject a lazy `from pdca_harness import leaves` — an in-memory insertion passed the source audit because it recorded only the package name, and a fresh import cannot observe an uncalled function. `template/tests/test_publisher_confine_boundary.py:74`, `template/tests/test_publisher_confine_boundary.py:120`.. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep the compatibility test focused on the 18 `leaves` exports so #1076 can switch `sweep.py` to direct imports. Repointing its three references in memory produced three `AttributeError`s because the test requires `sweep.leaves` (`template/tests/test_publisher_confine_boundary.py:212`, `template/src/pdca_harness/sweep.py:45`, `brief.md:55`).. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

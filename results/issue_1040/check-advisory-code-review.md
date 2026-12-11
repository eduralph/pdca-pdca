# Advisory code review — issue 1040 (settled-round gate rows)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All line numbers are on the patched target at `$PDCA_TARGET`. Scope is this diff only.

## Summary

I found no P1 or P2 correctness defect. I traced these paths and they hold:

- **Pass A deferral and pin.** `gates.py:_run_checks`, `_snapshot_patch` and `_attests` behave as designed. `worktree.rebuild_for_gate` and `_overflow_create` record `base` on both the create branch and the reuse branch, and on the overflow branch too. So a lane tree is never recorded with `lane_base = null`, which would make Pass B run in the primary checkout.
- **Pass B.** `gates.run_settled` either resolves every pending id or discards the results and keeps the rows `pending`. The splice is one `_finalize` write, and `_finalize` now replaces each file atomically. The lane rebuild reads only the recorded commit and the verified snapshot.
- **Hand-over.** In the wave's settle step (`flow.py:4206-4232`), a settle that raises returns `None` from `_isolate`, so the bundle goes into `settle_failed`. The `awaiting_signoff` filter then keeps any unsettled bundle away from sign-off.
- **Accept guard.** `flow.accept_blockers` cannot be waived by a §6 tick. `pending_item` is the exact text `_needs_human_block` renders, so `ensure_needs_human_item` adds no duplicate row. The dedup in the returned list also matches.
- **Runtime flag.** `cfg.defer_settled_rows` is scoped with try/finally around `_build_all` only. No `dataclasses.replace` or copy of `Config` would silently drop it (checked by grep).
- **Rubric classes I checked:**
  - Partial state: the marker is written before Pass B and removed only after the re-assembly.
  - Persistence order: Pass B writes all its results once.
  - Locks: Pass B goes through `for_gate` with `hold`, so the lane lock is held for the whole row run.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/gates.py:246-252`: any non-deferring `run_gates` over a pinned record stamps each settled row `settled: True`, not only a `pdca gates` re-run after SUMMARY was assembled.
  - **How it triggers:** `pdca gates <id>` on a bundle at CHECKED. That state is reachable: the pinned `check-gates.json` is written, then the run is interrupted before the review (`state.py:531-534`).
  - **Effect:** the stamp makes `assemble._settled_review_note` (`assemble.py:782-792`) print in §5 that the review "predates" a non-green settled row. In this case the review runs after it, so the §5 line is false.
  - **Fix:** gate the stamp on the same `state.state(d) == AWAITING_SIGNOFF` test that line 239 uses for the marker.
  - **Same branch, lines 247-250:** it carries the old `lane_base` and `verify_base` forward, though this run rebuilt the tree from the current refs with no pin. Nothing reads them while no row is `pending`, so this is harmless today. It is a stale record if a later change reads them.
  - Severity: P3.
- `template/src/pdca_harness/cli.py:590`: simplification. `_settle_backstop` reads `check-gates.json` twice (`gates.unsettled` then `gates.snapshot_mismatch`). `gates.settle_due` (`gates.py:402`) exists to give both from one read, and `driver.settle` already uses it. Using it here gives the backstop one consistent view of the record and drops a parse. Not a defect: `driver.settle` re-checks both under the claim.
- `template/src/pdca_harness/cli.py:592-597`: wording. The refusal message always says "its `pending` gate rows were not settled". The backstop also runs when nothing is pending and only the marker from a `pdca gates` re-run is present (`gates.unsettled`, `gates.py:388`). In that case the message names rows that do not exist. This is cosmetic, but it is the text the operator acts on.

No other findings. The test file exercises the production entry points (`flow._drive_wave`, `cli._run`, `flow.accept_blockers`, `gates._finalize`), and leg (h) uses a real git origin and real commits. The gate logs show it red pre-fix and green post-fix (C4 pass, T3 pass).

<!-- pdca:leaf-complete -->

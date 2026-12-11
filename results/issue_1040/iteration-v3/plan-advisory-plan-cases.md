# Plan advisory — plan cases (coverage), issue 1040 / settled-round-gate-rows

Grounded on `$PDCA_TARGET` @ `ff0cedb` (`S` = `template/src/pdca_harness`).

**Dimensions I went through:**
- entry path (flow single / wave / `pdca run` / `pdca gates` / revalidate / publish and integration re-gate / close)
- row declaration (`rounds` absent / valid / invalid; `id` present / empty / duplicate)
- gating × kind (`scope`, `target`, `host_ci`, publish-deferrable)
- Pass A decision
- Pass B row outcome (pass / fail / unverifiable / timeout / deferred / no row produced)
- interruption point
- what the human does during and after the hand-over (tick, sign-off)
- readers of a persisted `pending` (assemble, `overall`, size_signal, revalidate, promotion)

The brief is unusually thorough. It states a fail-closed default rule ("a row whose scheduling cannot be read runs … any `pending` row or unfinished-Pass-B marker present at AWAITING_SIGNOFF is a §6 no-verdict NEEDS-HUMAN item that blocks accept, and `driver.run_issue` settles it"). Most cells are covered. These are the cells the brief leaves unsaid:

- NEEDS-HUMAN — **Pass B cannot produce a fresh row for a pending id, and the splice rule is unsaid.** Design §4 says "run **only** the pending rule ids … splice the fresh rows over the `pending` rows", keyed by rule id. Three real states break that key:
  - **The tree cannot be reconstructed, or the lane is busy.** `_run_checks` then returns a matrix holding ONLY the synthetic gating `worktree-mismatch` fail row and runs no row at all (`S/gates.py:380-391`). The brief does not say whether that row is spliced in (becoming a gating IMPL fail), or whether the pending rows simply stay.
  - **`id` is empty or duplicated.** `[[gates.checks]]` `id` is neither required nor uniquified (`S/config.py:607` keeps raw dicts; rows take `rule_id=chk.get("id", "")`, `S/gates.py:432,526,612`). Two settled rows with `id = ""`, or sharing an id, make "the pending rule ids" ambiguous.
  - **The config changed between Pass A and a later resume** (the row was removed or renamed, `rounds` was flipped back to `"every"`, or `target` changed). The pending id then matches no configured row.

  In every one of these the default rule keeps accept blocked, which is safe. But it also says `run_issue` "settles it", and here it cannot. Each `pdca run` would re-enter Pass B and leave the same `pending`. Decide one rule: either an unresolvable pending id is recorded as `unverifiable` with a reason, or it stays `pending` and Pass B is not re-entered. Also say whether the mismatch row is spliced.
- NEEDS-HUMAN — **Interruption *during* the Pass B row run is unsaid.** Cases → Interruption covers only "between Pass A and Pass B" and "inside Pass B, **after its rows ran** but before re-review/assembly finished". The third state is a death while the settled rows are still running, which is the likeliest one, since those rows are the 2 h ones. The marker is present and `check-gates.json` still holds `pending`, or a partial splice if the splice is per row. The stated resume ("skips the paid gates, re-reviews only if `check-review.md` predates `check-gates.json`") would skip rows that never ran. Say that resume re-runs any row still `pending` under the marker, and whether the splice is all-or-nothing.
- NEEDS-HUMAN — **What the human does during the hand-over window is unsaid.**
  - **A tick waives the invariant.** The leaked-pending protection is a §6 item, and C6 honours every human tick (`S/flow.py:257-280`, `accept_blockers` → `signoff.open_needs_human`; "A row the human has already ticked is their clearance"). A human who ticks the "NEVER RAN" item can accept a bundle whose settled row never ran on that patch. That contradicts the Goal's "No bundle reaches the human … unless every row … has run on that exact patch". The brief must say whether a ticked pending item is an allowed waiver, or whether accept is refused on `pending` in `check-gates.json` regardless of ticks.
  - **The frozen record then carries `pending`.** `revalidate` compares per-row results (`S/revalidate.py:45-63`) and would report `pending → pass` as a change. `promotion_candidates` reads it as not-run (`S/gates.py:150-157`). Neither reader is mentioned.
  - **Pass B's re-assembly overwrites SUMMARY.** The bundle is at AWAITING_SIGNOFF from Pass A's SUMMARY onward, so it is visible to `pdca signoff` and to hand-editing of §6 ticks and §9 for the whole Pass B (hours). Pass B checks AWAITING_SIGNOFF once, before it starts (Design §4). `assemble_summary` then rewrites `SUMMARY.md` unconditionally (`S/assemble.py:662`, the `write_text` in `assemble_summary` at `:570`), so a tick or a recorded sign-off made during Pass B is silently lost. Say whether Pass B re-checks state and sign-off before re-assembling, and holds if either changed.
- NEEDS-HUMAN — **Pass B row semantics that Pass A has but the brief does not carry over:**
  - **Confirm-once.** The Check matrix runs with `confirm=True` (`S/gates.py:203`, #371 re-runs a failed gating row once). The brief's Pass B ("run only the pending rule ids") does not say whether a gating settled `fail` gets the confirm re-run. Without it, the same row would be judged more harshly on the settled round than an `every` row.
  - **A `deferred` result.** A settled row that is also publish-deferrable (`S/gates.py:840 _deferrable`: a bundle-scoped T4 or `at_publish = true`) can return `deferred` in Pass B. Cases → Pass B outcome lists only `pass` versus "not `pass` (`fail`, `unverifiable`, timeout)". So `deferred` would fall into "not pass" and trigger a reviewer re-run, which may or may not be intended. Name it, or forbid combining `rounds = "settled"` with deferrability.

Not findings (checked, covered): the CHECKED trap-door (#369) after a Pass A death lands at AWAITING_SIGNOFF with `pending`, and is caught by the §6 rule plus the `run_issue` backstop. Wave-path isolation is covered by `_isolate`. The auto-iterate budget being spent before Pass A is covered ("does not rebuild … Pass B runs"). `host_ci` and `target`-skipped rows, `overall` roll-up, and the invalid `rounds` fallback are explicit.

<!-- pdca:leaf-complete -->

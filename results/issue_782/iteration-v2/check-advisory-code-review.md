# Advisory code review — issue #782 (same-wave conflict refused at accept)

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. Line numbers are on the patched target at `$PDCA_TARGET`.

**Overall:** no blocking correctness bug found. I traced the main risks and they hold:

- **Re-offer loop (leg h).** After a refusal, the refused bundle's own open §6 row makes C6 (the existing accept guard that refuses while §6 has unticked rows) block every later accept before the same-wave check runs. So the "offered" count is not reset by a repeat refusal, and the bundle is parked after one more session as intended (`flow.py:203-213`, `flow.py:376-402`).
- **Shared worktree reuse.** `same_wave_clash` resets the local integration branch with `checkout -B` (`integrate.py:818`). The fold does the same before it builds (`integrate.py:618`), so the check leaves nothing behind that the fold reads.
- **`publish._checkout_base` refactor** (`publish.py:765-774`). It is equivalent to the old inline `wave_stacked and bool(wave_tip)` logic. `test_cut_base_is_what_publish_cuts_from` pins it against the real `publish.publish` for all four bundle shapes.
- **`_trial` cleanup change** (`integrate.py:2412-2431`). The only behaviour change is better error reporting: the first error is chained with `raise … from`, and a ^C (Ctrl-C) is no longer replaced by the reset error.
- **Tests.** The new tests go through the real `_drive_wave` and `flow_ids`, as the brief requires. The cut-base test closes the gap the iteration-1 carry-forward flagged.

Findings, all minor:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:548-555`: `_unpark` deletes the park marker *before* `driver.run_issue` re-opens the bundle, and runs it under `_isolate`. If `run_issue` raises, the error is swallowed. The bundle is then left `ITERATE_PLAN` with no marker, so this same run's `_build_all` re-plans and rebuilds it inside a wave whose layout came from the old brief. That is the outcome the park exists to prevent. Fix: delete the marker only after the bundle reaches `UNPLANNED`, or put it back on failure, and add a test that injects a `run_issue` failure.
- `template/src/pdca_harness/flow.py:363-373` (reuse): `_row_state` re-implements signoff's row matching (whitespace-collapsed, casefolded, sliced past the `- [ ]` prefix) on top of `open_needs_human` / `cleared_needs_human`. The same matching already lives in `signoff.ensure_needs_human_item` and in the new `signoff.reopen_needs_human_item` (`signoff.py:218-251`). A small `signoff` helper returning open / ticked / absent would keep the three matchers from drifting apart. If they drift, a ticked override row stops being recognised, and the bundle is refused forever.
- `template/src/pdca_harness/integrate.py:815-831` (efficiency): every accept that has at least one sibling fetches every remote (with `--prune`), rebuilds the would-be commit of *every* accepted sibling, and replays the siblings-only merge sequence (`alone`) from scratch. Across a wave of N bundles on one target that is O(N²) commit builds and merges plus N network fetches, all during the sign-off loop. That is fine at today's wave sizes (the #395 batch had four in wave 0). If waves grow, the siblings' would-be commits and their `alone` holds could be cached for the wave, since they only change when a sibling is added.
- `template/src/pdca_harness/integrate.py:836`: `len(held) <= len(alone)` compares counts, not sets. If adding `d` released one held sibling and held another, the result is `None`, yet the fold would now hold a different bundle. This is the literal 2026-10-23 ruling ("hold more bundles"), so it is noted here, not filed. The partner list built below it would be wrong in that case anyway, which is moot because nothing is returned.

<!-- pdca:leaf-complete -->

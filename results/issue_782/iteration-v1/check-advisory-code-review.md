# Advisory code review — issue_782 (same-wave conflict refused at accept)

Lens: correctness bugs the patch adds, plus reuse / simplification / efficiency. Advisory only.

I found no correctness bug that needs a human or a Do iteration. I traced the main paths against the target source. Each one below holds:

- `template/src/pdca_harness/flow.py:3807-3810` (the `_SameWave` gate in `_drive_and_act`): the gate is right. It has no separate dry-run check, but a dry run is `cfg.publisher.mode == "stub"` (flow.py:3869), and the gate already excludes that.
- `template/src/pdca_harness/flow.py:205-216` (C6 check before `_same_wave_refused`): a refused bundle cannot spin. After a refusal its §6 row is open, so the next pre-apply and the post-session apply stop at C6 and never reach `_refuse_conflict`. That means the `"offered": 0` rewrite does not reset the one-more-session count, and `_parked` holds.
- `template/src/pdca_harness/publish.py:765-773` (`_checkout_base`): the new rule matches the old inline one (`wave_stacked and bool(wave_tip)` ⇔ `wave_mode != "merge" and wave_base and wave_tip`). Publish behaviour does not change.
- `template/src/pdca_harness/integrate.py:756-842` (`same_wave_clash` / `_wave_holds`): it uses `_merge` (which resets on failure, integrate.py:1970-1988) and `_held_by` (whose trials never move the line). The lock, the fetch and the `checkout -B` match the fold's own setup, and on every exit inside the `try` the tree is put back by `_back_on`. `checkout -B` failing at integrate.py:816 is outside that `try`, but `_reset_tree` has just run, so the tree is still clean.

Non-blocking notes (no tag; nothing needs a decision):

- `template/src/pdca_harness/integrate.py:813` and `:825-829`. Efficiency: every accept that has an accepted sibling on its target runs a full `_fetch` of every remote involved. It also rebuilds the would-be commit (the commit publish would push) of every sibling, and re-runs the siblings-only `alone` merge pass. For n accepts on one target in one wave, that is n fetches and O(n²) commit builds and merges. That is fine at the #395 batch size (13). If waves get large, the would-be commits and `alone` could be cached per wave on the `_SameWave` object, which already has the `k` and `folded_tips` it would need as a key.
- `template/src/pdca_harness/flow.py:540-557` with `:3217`. A parked iterate-plan is applied inside `_drive_wave`, which runs after `flow_ids` has fixed the waves. So a `Conflicts with` added during that re-plan cannot move the bundle to a later wave in the same run. This matches the brief (leg i: re-planned via `_build_all`). The row and the stderr step tell the operator to start that run only after the partner's PR has merged, which covers it. I mention it only so nobody expects the new edge to sequence the bundle within that run.
- `template/tests/test_flow_slice.py:1368` and `template/tests/test_flow_same_wave_accept_trial.py:507`, `:736`. `mock.patch.object(..., create=True)` on `integrate.same_wave_clash` is not needed on the patched tree. I take it as deliberate: it lets the test import and fail on assertions on the pre-fix side (brief: red on assertions, not import errors). No change needed.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->

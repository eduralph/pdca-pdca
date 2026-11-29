# Advisory code review — issue 843 (`wave_mode = "none"`)

Both lenses found no blocking defect. The four implementation findings carried over from
round 1 are fixed in this patch:

- The (f) lookup now matches on `baseRefName` (`template/src/pdca_harness/publish.py:615-616`, `:659-663`).
- `gh`'s stderr is printed first (`publish.py:436`).
- The `same_wave` argument is recorded and asserted to be `None` (`template/tests/test_flow_wave_mode_none.py:210`, `:327`).
- New tests cover the `Onto branch` record digest (`test_flow_wave_mode_none.py:430`, `:612`) and the legacy no-digest record (`:452`).

The gates pass (T3: driver suite 3051 tests OK). The remaining items are small.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:2729-2735` together with `flow.py:4268`. In-run, the no-PR check reads only `publish.json`, so it ignores what this run already knows. Take a COMPLETE bundle whose old record has a `pr_url` but no `patch_digest` (written before #865). If it is rebuilt and its publish fails this run before the push (texts not ready at `flow.py:4152`, or a failed apply), it is not in `pushed`. `_no_pr_why` still trusts the stale record ("counts as published"), and the run exits 0 while the accepted rebuild is on no PR. The brief rules that a digest-less record is trusted. That ruling fits a re-run, but inside the run the drive knows this bundle's publish failed. The fix is cheap: treat "in `to_publish` but not in `pushed`" as a no-PR hold before reading the record. Only long-lived, pre-#865 bundles can hit this, so the risk is low.
- `template/src/pdca_harness/flow.py:2719` with `:2736-2738`. `merged.has_patch` returns `None` for a `patch.diff` it cannot read (`merged.py:253-263`). That case falls through to the digest compare, and `patch_hash` returns `None` there too. The hold is the safe outcome, but the message says "its PR … holds another attempt", which is wrong: the real cause is that the patch cannot be read. A separate message for `now is None` would point the operator at the right fix. This is a wording issue, not a correctness bug.
- `template/src/pdca_harness/publish.py:477-481` with `:479-489`. When the (f) lookup finds the open PR, publish goes on to print "Draft PR prepared on … STOP: review CI, then mark it ready". The PR it found may no longer be a draft, because a human may have marked it ready since. The wording overstates what the code knows, and it is cosmetic only. No change is needed unless the human wants the message to say "PR recorded".
- Reuse note: `waves.none_mode_edges` re-reads the three brief fields itself (`template/src/pdca_harness/waves.py:675-695`), while `declared_deps` (`waves.py:49-57`) already returns their union. The per-field split is there so the message can name each edge (`Depends on: A`), so the duplication is justified. No action needed.
- Correctness of the core changes looks right:
  - The mode gates switch from `!= "merge"` to `== "stack"` (`flow.py:3949`, `:3967`, `:3972`, `:4113`, `:4180`).
  - `_wave_marker` gates the marker at every reader that has a `cfg` (`publish.py:244`, `:827`, `:869`; `gates.py:570`). The `Stacks on` fallback is kept.
  - `_open_pr_holding` swallows exceptions, so the record write still happens when `gh` is missing (`publish.py:548-554`).
  - The terminal-path hold replaces the `rm -rf` hint (`flow.py:4584-4591`).
  - `_point_at_integration` clears a leftover marker under `"none"`, because `integ` stays empty there (`flow.py:1642-1648`, `:4098`).
<!-- pdca:leaf-complete -->

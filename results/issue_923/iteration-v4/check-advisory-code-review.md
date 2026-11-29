# Advisory code review — issue_923 (merge-mode remark round: reply, resolve, merge)

Lens: correctness bugs the patch adds, plus reuse / simplification / efficiency. Grounded on
the patched tree at `$PDCA_TARGET`. Every gate passed (C4 red→green, T3 suite green); these
are advisory only.

The reply step (`merge._round_replies` / `_thread_state`), the end-of-round proof
(`_round_end` / `_merged_holds`), the per-round patch hash (`publish._publish_round`,
`merged.marked_for_merge`) and the reader split on `remark_round.ended` match brief §A–E. I
found no record written before its mutation, no mutation before the person-comment or
unreadable-page stop, and no path that ends a round on `gh pr merge`'s exit code alone. The
findings below are edge cases and small cleanups.

## Findings

- NEEDS-HUMAN [human] — `template/src/pdca_harness/flow.py:3659`: the pre-wave step's
  `_RoundRun.left` is `_pass_pool(allowance, wave_list)`, the same pool the waves use, and
  `spent += prewave.spent` charges it to them. This has two effects. (1) In a run where every
  named id is finished (leg r's shape), `wave_list` is empty, so the pool is 0: a pending
  pick-up blocked by a new bot thread can never open a round there. It gets `open_round`'s
  no-pass refusal instead, even with `remark_rounds` budget left. (2) When there are waves, a
  pre-wave round that spends a full `allowance` makes wave 0 hit `spent >= budget`
  (`flow.py:3716`) and be abandoned, so a retry round for P can starve the Q it was merged
  for. Brief G says "`passes_left` is what is left of the run's pool", so this follows the
  letter of the design. Someone should still decide whether a pre-wave round gets its own
  allowance.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/merge.py:1839` → `:1394-1401`: after a
  `gh pr merge` that exits 0, `_round_end` gets `cfg.merge_wait_secs - waited`. Under
  `merge_requires = "all"` the rollup wait can use up the whole budget, which leaves 0. The
  loop then reads the PR exactly once, right after the merge call. If the host has not yet
  shown MERGED at that moment (a delay between the merge and the read), the run records
  `merge_requested`, prints the "queued" line, exits non-zero and holds dependents until a
  re-run. That is safe (it fails closed), but it is a false stop on an ordinary direct merge.
  Give the post-merge check at least one `poll_interval` re-read whatever budget is left.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:4315-4318`: `picks_up` checks
  `merge_pending` on every id in `skipped`, DISCONTINUED ones included. An all-finished batch
  whose only pending id is DISCONTINUED therefore still enters `_drive_and_act`: the pre-wave
  claims plus a `gh pr view` per finished id, all for nothing, since brief F says a
  DISCONTINUED id is never picked up. The exit code is not changed. Filter on
  `state.COMPLETE`, as `_finished_named` does.
- `template/src/pdca_harness/flow.py:4305-4312, 4330`: `round_holds()` runs after
  `_drive_and_act` and sets `holds[iid] = "round"` for a terminal id whose round has not
  ended. That overwrites the `"pending"` hold `_drive_and_act` set (`flow.py:3980`) for the
  same id when its pick-up failed. Both give exit 3, so only the label is wrong. A
  `setdefault` would keep the more specific "pending".
- NEEDS-HUMAN [human] — `template/src/pdca_harness/flow.py:1984-1991`: the pick-up claims
  every finished named id before it reads `publish.json`, as brief F asks. So a finished id
  with **no** pending mark, held by another live run, now goes into `pending` /
  `unjudged`. The run then ends held on it (exit 3), with a line saying it "may carry a
  pending merge". Before this change such a re-run exited 0. This follows the design, but it
  changes the exit code for ordinary concurrent re-runs, which the human should confirm.
- `template/src/pdca_harness/merge.py:175` (`PENDING` comment) / `:1612-1614`: a bundle with
  no round keeps `merge_pending` after its `gh pr merge` exits 0, and the mark is cleared only
  when a later read sees the PR merged. This is documented and fails closed. The side effect:
  the next re-run of an all-finished batch always enters `_drive_and_act` (`picks_up`), just
  to read the PR and clear the mark. That costs one extra `gh` read per merged member per
  re-run. No fix needed; recorded so nobody mistakes it for a resume bug.
- Reuse — `template/src/pdca_harness/merge.py:1042-1052`: `_thread_state` copies
  `_graphql`'s error checks inline (rc None / non-zero / not JSON / `errors`). It does this
  only because `_gone` needs the raw answer first. A small helper that returns
  `(answer, why)` would let both share one check and keep their failure messages from
  drifting apart.
- Reuse — `template/src/pdca_harness/merge.py:221`: the patch adds `_write_publish_record`,
  but `_merge_one`'s marker write (`merge.py:1628`) still makes the same
  `leaves._replace_record(...)` call inline. That line was already there; switching it to
  the helper is a one-line cleanup.

## Tests

`template/tests/test_merge_remark_round_resolve.py` covers every brief leg (criterion, a–y),
and each resume leg checks that `merge_pending` is on disk before the re-run, as the
falsifiability section asks. No leg covers the post-merge read with the wait budget already
used up (the `[impl]` item at `merge.py:1839`). No leg covers a pre-wave round that spends
wave 0's allowance (the `[human]` item at `flow.py:3659`).

<!-- pdca:leaf-complete -->

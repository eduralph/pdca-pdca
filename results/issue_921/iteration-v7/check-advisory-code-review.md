# Advisory code review — issue #921 (iteration 7)

Lens: bugs the patch adds, plus reuse / simplification / efficiency. I read the diff
against the patched target and focused on the two iteration-6 fixes (the `stops_rebuilds`
path for a failed PR-head check, and the in-place refusals in `for_gate` /
`rebuild_for_gate`). I also re-checked the earlier carry-forward fixes the diff touches:
the empty-delta merge hold, the rollback, path parsing, and the hold rule. I found no
correctness bug that blocks accept. All gating rows pass (C4, host-ci-docs); T4 is
deferred to publish by design.

## Findings

- `template/src/pdca_harness/gates.py:377-384` (existing code, now reached by the round
  refusals the patch adds at `worktree.py:677`, `:681`, `:294`): a live round that
  `for_gate` refuses (worktree turned off, or the target cannot be resolved) becomes the
  generic `worktree-mismatch` row with `element="C4"` and no `stops_rebuilds`. So
  `assemble._failed_gating_items` (`assemble.py:812`) tags it IMPL, and auto-iterate would
  rebuild for it. That is the same class iteration 6 fixed for the head check. In practice
  it rarely matters: `worktree.ensure` makes the same refusal at Do first
  (`worktree.py:410`, `:414`), so the loop dies at the rebuild's Do. It only shows when the
  condition first appears between Do and Check, or on a standalone re-check. Low
  severity, so not tagged NEEDS-HUMAN. If wanted, the fix is small: when
  `remark_round.live(bundle)`, add `stops_rebuilds=True` to that row.

- `template/src/pdca_harness/gates.py:569-590`: on every base-verifying row of a round
  bundle, the head check runs a network `git fetch` (`remark_round.py:234`). With the
  usual single C4 verifier row this costs one fetch per Check, which is fine. An instance
  with several `verifies_base` rows would fetch once per row. Efficiency note only; no
  change needed now.

- `template/src/pdca_harness/gates.py:569`: `from . import remark_round` runs on every
  `_run_one` call, before the `if`. It is cheap after the first import, so this is style
  only, and it matches the lazy `publish` import below it.

- `template/src/pdca_harness/remark_round.py:826-862`: `record_reply_plan` runs
  `git apply --numstat` twice and rewrites `remark-round.json` on every
  `assemble_summary`, including for threads whose verdict did not change. It is correct
  (atomic write through `_write`, `:170-180`), and SUMMARY assembly is not a hot path. No
  change needed.

Checked and found sound, nothing to file:
- `stops_rebuilds` flows from the gate row (`gates.py:580`) through
  `_failed_gating_items` (`assemble.py:810-815`) to `autoiterate.eligible`
  (`autoiterate.py:230-232`) and the stop line (`flow.py:361`). No other
  `NeedsHumanItem` constructor or `_replace` drops it. Tests at
  `test_merge_remark_round_open.py:702-723` cover moved, deleted, and moved-plus-IMPL heads.
- The new `_refuse_round_in_place` calls in `for_gate` / `rebuild_for_gate`
  (`worktree.py:294`, `:681`) are tested for both readers, plus the ordinary-bundle
  fallback (`test_merge_remark_round_open.py:1618-1654`).
- The live-round check comes before the empty-patch return in `merge._merge_one`
  (`merge.py:791`), `merged.is_merged` (`merged.py:69`), and `merged.merged_into`
  (`merged.py:113`).
- The reopen's snapshot and rollback cover `brief.md` and the record, and catch
  `BaseException` (`remark_round.py:435-487`). The brief is cut back with `os.truncate`,
  so the restore needs no free space.
- Changed paths are read with `git apply --numstat -z` under a ceiling directory, and
  only rename sources (not copy sources) count from the reverse pass
  (`remark_round.py:741-808`).
- The `path:line` hold rule is exact, and whole-file threads are held only by id
  (`remark_round.py:811-823`).

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->

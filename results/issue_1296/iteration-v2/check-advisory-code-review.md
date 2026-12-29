# Advisory code review: issue #1296 (unfinished sign-off holds the bundle)

Two lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Line numbers are those of the patched tree at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — **A bundle the batch leaves out keeps the wave running until the pass budget is spent, and the run then gives the wrong reason (P3).** `template/src/pdca_harness/flow.py:4548` and `:4570` add the bundle to `unsettled`. `:4459`, `:4470` and the `pending` filter then skip it. But the wave's exit test, `all(state.state(d) in _TERMINAL or _settled(d) …)`, only looks at `_settled` (`flow.py:841`), and `_settled` knows nothing of `unsettled`. The bundle stays `AWAITING_SIGNOFF`, so the loop runs idle passes up to `max_passes`. Then `_warn_abandoned` (`flow.py:4580`) names the bundle under "pass budget exhausted … raise [driver].max_passes", which is the wrong reason and the wrong fix. The record line already said why the bundle was left out. Gate-run bundles that #1294 left unsettled already behaved this way; this patch extends it to every sign-off whose record cannot be written or removed. `test_a_batch_goes_on_without_one_that_cannot_be_recorded` passes `--max-passes 3` and never checks stderr for that line, so the test hides the problem. Fix: treat `d.name in unsettled` as settled in the exit test and in the `_warn_abandoned` filter, and assert in that test that the budget line is absent.
- NEEDS-HUMAN [impl] — **A bundle and a link to it, when the shared record is judged clean but cannot be removed (unverified edge).** The link's window takes no record of its own (`unfinished.py:828`). Its `close()` falls back to `found(self.d)` (`unfinished.py:704-706`), and its `stuck` stays empty. Two outcomes are possible:
  - `found` returns `None` for a judged record where nothing differs. Then `_close_signoff` (`flow.py:222-233`) returns `PUT_BACK` for the link name, and `_drive_wave` hands it to `_apply_decision`. That breaks the brief's Case "judged clean but the record cannot be removed → nothing of the session is applied", unless the later `settle` refuses the write.
  - `found` returns a note. Then the link name goes to `_unrestored` with the wrong cause, "§9 cannot be shown to read as it did", while the real name reads `UNSETTLED`.

  `test_both_names_stay_held_where_section_9_could_not_be_put_back` covers `UNRESTORED` for the pair, but no test covers the pair with a stuck record. Fix: let a window that holds no records of its own copy the `stuck` and `_said` of the window it defers to (`beside`), and add a test for the pair with a record that cannot be removed.

## Checked and clean

- **Batch with no bundles left:** `leaves.run_signoff_batch` returns at once for an empty list (`leaves.py:8095`), so no session opens.
- **`_isolate` result:** in the batch it returns `None` for a held bundle, and `applied == UNSETTLED` handles that correctly.
- **`_unrestored` never raises:** `unfinished.found` catches everything (`unfinished.py:613-631`), so `_put_back_all` still never raises.
- **Unreadable `SUMMARY.md`:** a `UnicodeDecodeError` from `_section_9` is caught by `found` and counts as held. That is fail-closed, as the rubric asks.
- **`signoff_digest`:** `json.dumps` escapes non-ASCII by default, so `.encode("ascii")` is safe. `_around` returns only lists and ints, which `json.dumps` can serialise.
- **Undo on interrupt:** `_open_signoff` undoes the windows it already opened on a `BaseException` before re-raising. That meets the partial-state rule.
- **Reuse:** moving the `O_NONBLOCK` opener into one helper, `_at_once`, used by `_live` and `_section_9`, is a good dedup. I found no other duplicated logic.

## Gate evidence (no finding against this diff)

T3 reads `fail`, but neither failure points at this patch:

- `test_render_and_run.test_render_then_slice` failed after `overloaded_error 529` and spent retries, which is a transient API error.
- `test_flow_forged_sibling_publish…test_m1_a_beat_queued_behind_a_on_its_slot_never_starts` failed in the root suite's run of the rendered copy: the worktree could not be created. The same test passed in the offline driver suite on the same tree (`Ran 4638 tests … OK`).

Rerun T3 before sign-off to confirm.

<!-- pdca:leaf-complete -->

# Advisory code review — issue 1287 / unfinished-beat-holds-the-bundle

Lens: correctness bugs this diff introduces, and reuse, simplification and efficiency. I checked the shared core (`unfinished.py`) and its callers against the five carry-forward items from iteration 1, and found each one addressed:

1. `settle` now judges the record again under the lock, just before the unlink (`unfinished.py:387-396`, through `_judge(locked=True)`). The recursion is gone; `_judge` loops at most `_READ_AGAIN` times and fails closed (`unfinished.py:363-374`).
2. Commands now ask `stop_line` / `stopped` at intake and call `settle` only just before they write: `publish.py:189` comes before the not-COMPLETE guard, and `cli.py:564`, `:1466` and `:1644` are in that order too.
3. Records are keyed by the bundle's path under the bundle root (`unfinished.py:192-201`), and `leads_to` is keyed the same way (`:225-237`).
4. Tests cover the settle race (`test_a_window_that_closes_while_a_command_settles_it_still_holds`), the row that outlives the driver, the link swap, `_keep`, merge and cleanup.
5. `close(judged=True)` is now used after copy-in (`do_safety.py:1048`, `:1066-1068`).

I could not re-run any gate. Every gate row in `check-gates.json` reads pass, except T4, which is deferred to publish.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/revert.py:95`: `_record` calls `unfinished.may_write(d, "revert")`, ignores the result and writes `revert.json` anyway. That part is deliberate, because the host step is already done. But when `may_write` refuses, it has already printed `_line`'s text, `"… None of it is evidence, so the command goes no further with the bundle. …"` (`unfinished.py:705-709`). The command then writes to that bundle and returns 0, so the operator is told something false. `publish._write_record` (`publish.py:709-716`) has the same "write anyway" shape but prints its own follow-up ("The push is done all the same, and `publish.json` is this run's own record of it…") and returns False. Fix: do the same in `revert._record`, using `settle` and printing a matching follow-up line. Better still, move that shared shape into one helper that both modules call.
- `template/src/pdca_harness/hold.py:548` → `unfinished.found` (`unfinished.py:408-421`, `_records`/`_place` at `:192-222`): every `state.state(d)` call now does up to three `os.path.realpath` walks plus a failed open, not the "one failed lookup" the brief's Design promises. `state.state` has about 100 callers, and `hold.unheld` now asks `held` once per path on each root scan. This should be cheap, but a short-circuit is easy: when `<root>/.unfinished-beats` does not exist, return None before resolving anything. `under()` already uses this trick (`unfinished.py:429-431`). Efficiency only, not a correctness issue.
- `template/src/pdca_harness/unfinished.py:208` / `:250-252`: `_stem` truncates the bundle name to 100 characters, but `whose` hashes the truncated name back. So for a bundle path longer than 100 characters, `whose` returns None, and the #1038 sibling report (`leaves.py:5308-5309`) names the record under `.unfinished-beats` instead of under its bundle. It still fails closed (the change is still reported), and `issue_<id>` names seldom get that long, so this is P3. Hashing the untruncated `key` cannot be undone from the file name, so the simplest fix is to try the stored record's `bundle` field, or to leave the name untruncated.

Nothing else found. I looked for more correctness defects and found none in: the window lifecycle (`_take`/`undo`/`_release`), the `_mark`/`_bare` digest shape against `do_safety._fingerprint` and `_content`, the gate-watch `close`/`refused`/`abort` paths (`gates.py:1286-1325`), and the Do put-back ordering, where `judged()` runs before `_planted_line` reads the state.

<!-- pdca:leaf-complete -->

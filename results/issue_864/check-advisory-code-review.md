# Advisory code review — issue 864 / merge-wave-holds-unpushed-republish

Both lenses come back clean: I found no correctness bug the patch introduces, and no
NEEDS-HUMAN item. The notes below are minor and for information only.

## Correctness

- `template/src/pdca_harness/flow.py:3513` — the hold test uses `merged.has_patch(d) is False`
  instead of the brief's suggested `integrate._has_patch(d)` (`integrate.py:194`). This is the
  better choice. `merged.has_patch` (`merged.py:228`) never raises and returns `None` for a
  `patch.diff` it cannot read, so such a member is held (fail closed). `integrate._has_patch`
  would have raised inside the wave loop on a bad decode. A close/no-fix member (`False`) still
  reaches `merge_wave`, which skips it as before (`merge.py:771-773`). This matches the Cases.
- `flow.py:3509-3522` — the `pushed` set (`flow.py:3213`) and `published` (`flow.py:3211`) both
  start empty each run, and the real publish path has no "already up to date" early return.
  So a COMPLETE bundle from an earlier run that is listed again is re-published, and if the
  push works it lands in `pushed`. That means the new hold does not wrongly catch healthy
  re-listed bundles. Only a no-target or failed publish ends up held, which is what the brief asks for.
- `flow.py:1663-1680` (`_unpushed_way_out`) — it runs outside `_isolate`, but every call it makes
  is safe here. `publish._resolve_target` → `brief.repo_target` → `brief.field` returns `""`
  for a missing field, and `publish._publish_record` (`publish.py:651-659`) catches
  `ValueError`/`OSError`. The branch order (no target → no PR on record → earlier attempt's PR)
  matches `_merge_way_out` and the brief's wording.
- `flow.py:3516` — the `if d.name not in held_unpushed` guard only stops the line printing twice.
  A member already in the set is still left out of `attempt`, so it can never be readied.
  This is correct.

## Tests

- `template/tests/test_merge_resume_stranded_prereq.py:2223-2229` — in `_boundary_held`, the
  `self.pr["P"]["draft"]` and `_on_main("P")` checks only run when that state exists
  (`if "P" in self.pr`, `if self.fx._has("fix/P")`). In the no-record and no-target tests, those
  two checks are skipped. The proof that nothing was readied or merged then rests on the
  `gh_calls` scan (`:2223-2225`, whose `call[2]`/`call[3]` shape matches the `_gh` stub at `:163-168`)
  and the `events` checks. Those are enough, so this is not a gap, just a note.
- Gate logs agree: C4 shows the bundle test file red with the fix reverted (10 failures) and
  green with it, and T3 passes.

## Reuse / simplification

- `flow.py:3509-3522` and the stack branch at `flow.py:3536-3540` both add a name to
  `held_unpushed` and print one line for it. The two branches use different predicates and
  different wording, so a shared helper would save little. Leaving them as they are is fine.
- `flow.py:3515-3522` — the new stderr line always says "bundles that depend on it or are its
  `Conflicts with` partners are held this run", even when no bundle depends on P. The stack-mode
  line at `flow.py:3540-3542` says the same thing, so the two modes match. Not a defect.

<!-- pdca:leaf-complete -->

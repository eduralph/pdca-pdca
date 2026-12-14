# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lenses: correctness bugs the patch introduces, and reuse/simplification/efficiency. Every
`path:line` is on the patched target at `$PDCA_TARGET`.

**Method.** I read every production hunk against the target. Then I reverted the new
production hunks one at a time in a scratch copy and ran
`tests.test_flow_forged_sibling_publish` after each revert. There were 40 single-hunk
reverts: each `live()` / `holding.live()` filter in `_drive_wave` and `_drive_and_act`,
the `_held_now` checks in the beat sweeps and pooled round, `has_named`,
`_tell_run` before a retry, `rests_on`, `covers` in adoption and in the stranded walk,
the Act guard, `reported`, the late-rewrite `held`, the queue `only=` filter, and the
re-levelled `learn`. **39 of the 40 make the module fail.** This closes round 5's
"`live()` hunks with no test that can fail" finding, except for the one in the first
bullet below.

I found no new correctness bug in these places:
- the lock and `RLock` use across lane threads;
- the `finally` placement of `_tell_run` (`_after_builder` is documented "Never raises");
- `Config.do_named`: it is `init=False`, but nothing in the package `dataclasses.replace`s
  or copies a `Config`, so no lane loses the callback;
- the prefix matching in `_Holding._naming` (it needs a `/` boundary, so `issue_1` never
  covers `issue_10`);
- the `takers[name]` lookups in `_report_late_rewrites`.

The gate evidence agrees. C4 shows 43 of 46 cells red on the reverted tree and 46 of 46
green with the fix.

## Findings

- NEEDS-HUMAN [impl] — **One `_drive_wave` hunk still has no test that can fail.**
  At `template/src/pdca_harness/flow.py:4684` the line reads
  `if all(state.state(d) in _TERMINAL or _settled(d) for d in live()):`. If it is changed
  back to `for d in wave`, the module stays 46/46 green.
  - Why: every cell names the bundles `A, B, C, D, E = "10", "20", "30", "40", "50"`
    (`template/tests/test_flow_forged_sibling_publish.py:76`), so the naming Do A always
    sorts before the bundle it named, B.
  - A's Do was refused, so A is never terminal or settled. `all()` therefore stops on A
    before it would read `state.state(B)`. The test's read spy (`:327-328`) never sees
    that read.
  - On a real run where the named bundle sorts first (for example `issue_05` named by
    `issue_10`), the reverted line would read the held bundle's state to decide whether
    the wave ends. That breaks "takes no decision from B's files".
  - The rubric says "a test must be able to fail". Fix: add a cell where the named bundle
    sorts before the naming Do, or where every other bundle of the wave is terminal, and
    assert that no `state` read of B follows the mark.

- **`_Holding.rests_on` fails open when it hits an error.** At
  `template/src/pdca_harness/flow.py:4457-4469`, any exception returns `None`, which means
  "rests on no held bundle". The child is then adopted and levelled.
  - The class's other queries (`holds_name`, `has_named`, `covers`) fail closed, and the
    brief's fail-closed rule says "When it is unclear … treat it as named".
  - The likely cause, an unreadable child brief, is caught later by levelling, so this is
    low severity (P3).
  - Fix: return a sentinel that refuses adoption, or call `holds_name` (which fails
    closed) inside a loop over each dependency.

- **Simplification (nit):** at `template/src/pdca_harness/flow.py:4620-4621`, `pending`
  now calls `queue.awaiting_signoff(cfg, only=names)` and then filters again with
  `if e.bundle.name in names`. With `only=` the second test is always true and can be
  dropped.

- **Simplification (nit):** the caller at `template/src/pdca_harness/flow.py:5520`
  already builds `held` from `integrate._bundle_name(n)`, and calls `_bundle_name` twice
  for each `n`. `_report_late_rewrites` then normalises the same values again at
  `:5594`. Normalise them in one place.

- **Efficiency (no action needed):** every `_Holding.holds()` call goes through
  `_held_name`, which calls `_now()`. `_now()` recomputes `_held()`, a fixpoint over the
  whole edge map, and may print. `_drive_wave.live()` runs this for every bundle about
  eight times a pass (`flow.py:4555-4698`). It only runs after a Do has named something,
  and the sets are small, so it does not matter in practice. If it ever shows up in a
  profile, cache `_held()` by `len(self._named)` and the number of edges.

<!-- pdca:leaf-complete -->

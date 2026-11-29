# Advisory code review — issue #926 (no-pr hold)

Overall: no correctness bug found on the main paths. The end-of-run check, the
terminal-filter re-check, the `_adoptable` child check, the `_publish_stacked`
digest and the `_pr_base` / `pr_target` split all match what `publish.publish`
actually records (`publish.py:236-238`, `:440-443`, `:816-847`). Gates C4 and T3
pass. Three small items below. Only the first is worth sending back.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:3964` seeds the drive's
  `no_pr` map only from the `"no-pr"` entries in `holds`. Ids that `flow_ids`
  already checked and found clean (`flow.py:4616`, `:4631`) are dropped. So a
  bundle checked clean there is checked again if the drive reaches it a second
  way: for example, a COMPLETE split child named next to its split parent
  (`pdca flow SP K1`), which `_adoptable` re-checks at `flow.py:3209`. When that
  child has a record with no digest, the `flow: note` line (`flow.py:2758`)
  prints twice. That breaks the "exactly one note line" rule from leg (c) and the
  "once per run" promise in `_check_no_pr`'s docstring. Simpler fix: pass
  `flow_ids`' whole `no_pr` dict into `_drive_and_act` (one more keyword) instead
  of rebuilding it from `holds`. That makes both readers share one map, so each
  bundle is read once, and the `NO_PR_HOLD` filter goes away. No test covers the
  named-child-plus-parent case.
- `template/src/pdca_harness/flow.py:4300-4302` skips `held_unpushed` but not
  `held_conflict`. A bundle that a fold held `"conflict"` and whose
  `gh pr create` also failed gets both a no-PR hold line and the conflict line.
  Then `"conflict"` overwrites `"no-pr"` in `holds` (`flow.py:4323`). The exit
  code is still 3, so nothing is reported wrongly. It is just the same kind of
  double report that leg (g) rules out for `"unpushed"`. Optional: skip
  `held_conflict` here too, or accept that both causes are real and should both
  be named.
- `template/src/pdca_harness/flow.py:2735`: R1's reason, "published nothing
  for it", is also given when `_publish_bundle` returned False because publish
  raised partway, after a push (`flow.py:1092-1097` counts a raised call as not
  pushed). The bundle is still held, which is correct (fail-closed). The text may
  just undersell a branch that is in fact on origin. Wording only, no action
  needed.

Reuse / simplification: putting `_pr_base` in one place and using it from both
`publish.publish` and `pr_target` is a good dedupe. `on_pr_target` reuses
`merged.counts_into` rather than copying it. `_no_pr` reuses `merged.has_patch`,
`merged.patch_hash` and `publish._publish_record`. Apart from the first bullet,
I found no duplicated logic or wasted work. The check reads files only and runs
once per accepted bundle.

Tests: `template/tests/test_flow_no_pr_hold.py` runs the real `publish.publish`
against a bare origin with `gh` stubbed. Each leg asserts the exit code, the
exact `holds` map, a single hold line, and that `rm -rf` is absent. So the tests
exercise the fix, not a copy of it. The fixture edits in
`test_flow_dependency_scoped_bases.py:159-166` and
`test_merge_resume_stranded_prereq.py:264-276` give those suites on-target,
digest-carrying records. They do not weaken any assertion.
<!-- pdca:leaf-complete -->

# Advisory code review — issue_926 (no-pr-hold), round 5

Scope: the three round-5 items (no-PR finished id goes into `held_finished`, a record with
no `repo` reads as the target's repo, and the docs 07 wording), plus a pass over the rest
of the diff for bugs it introduces. All gates passed (C4 red→green, T3 suites green, host
CI docs green; T4 is deferred to publish).

No correctness bug found that needs a human or another build round. Two low-severity notes
follow. Neither changes an exit code, and both fail safe: the bundle stays held.

- `template/src/pdca_harness/flow.py:2494` and `:2496` — once the carry marks a no-PR
  finished id as not clean (`flow.py:2476-2478`), a later `_hold_all` call (if
  `carry_view` raises, or the line is untrusted) replaces that id's reason with the
  generic one. `_hold_all` (`flow.py:2054`) keeps only squash/rebase hints, not `"no_pr"`.
  The id is still held and its dependents still wait, which is correct. But its carry line
  then gives the `"open"` advice ("get its PR open … `pdca publish`") or the `"line"`
  advice ("delete <line> on origin") instead of pointing at its no-PR hold line. A plausible
  way to hit the `"line"` case: the same `pdca flow A B` command re-run after an earlier run
  of that batch folded A's old attempt onto the batch's line. A is now left out of `heads`,
  so `foreign_commit` treats the line as untrusted and holds every finished id on that
  target, clean siblings included. This is the same thing that already happens for any
  other not-clean id, so it is not new behaviour. Small fix if wanted: add `"no_pr"` to the
  hints `_hold_all` keeps. I did not run this; it comes from reading the code.
- `template/src/pdca_harness/publish.py:785` — `on_pr_target` uses the target's repo only
  when the `repo` key is missing. A record with `"repo": null` or `""` is still read as off
  target. This matches `_batch_branch_producer` (`publish.py:962`), which the sign-off asked
  it to match, so I'm only noting it, not asking for a change.

Reuse / simplification: no duplication added this round. The carry reuses the
`_carry_finished` / `held_finished` path that `"unpushed"` already uses, as the sign-off
asked. The missing-`repo` default copies `_batch_branch_producer`'s rule. The new tests
cover both round-5 items, including the indirect case through C at
`template/tests/test_flow_no_pr_hold.py` (patch hunks at `patch.diff:1416-1468`,
`:1531-1556`).

<!-- pdca:leaf-complete -->

# Advisory code review — issue #922 (remark round publish)

Gates: all gating rows pass (C4, host-ci-docs). T4 is deferred to publish time. The core
publish path (`publish._publish_round`, the tip check, the order of the record writes, the
retry after a failed record write) reads correctly against the brief. The findings below
are about edges and cleanup.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:1689-1696`: once a round is
  `pushed`, `_merge_way_out` returns before the ordinary checks below it (`counts_into`,
  PR CLOSED at `:1719-1721`, the bundle's own target at `:1726`, unreadable patch). So a
  dependent held on a pushed round whose PR was closed, or whose record targets another
  base, is told "reply to / resolve the addressed threads, then re-run". Following that
  loops forever, which breaks leg (l). The hand-written "not marked for this patch"
  sentence also repeats the logic at `:1724-1735` in other words. Simpler and correct:
  for a pushed round, put `remark_round.line(p)` in front as context and fall through to
  the existing checks, instead of returning early.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publish.py:687-697` (`_round_where`,
  "moved" with a round left) tells the user "`pdca publish <id>` opens round N+1 on the
  new head". But `remark_round.reopen_on_moved_head` refuses when `[driver].worktree` is
  off (`remark_round.py`, the `if not cfg.worktree` check). With worktrees off, that line
  names a command that does not do what it promises. The fix is to check
  `cfg.worktree` there too, and give `NEEDS_WORKTREE` as the way out.
- `template/src/pdca_harness/flow.py:862` → `publish.round_way_out` (`publish.py:701`)
  calls the host (`gh pr view` plus `git fetch`) once for each dependent held on the same
  unpushed round, every time `_runnable` runs. That is correct but repeats work. Caching
  the answer per round bundle for the length of the `_runnable` call would remove the
  repeated network calls. Low priority.
- `template/tests/test_merge_remark_round_open.py` (`test_b_rounds_already_used_open_none_and_say_exhausted`,
  around line 800 of the patched file): the test now calls `blocked()` and
  `remark_round.open_round` directly instead of running `flow_ids`. That no longer checks
  that a real run prints the "remark rounds exhausted" line on stderr. The reason the patch
  gives (a run now stops after it publishes a round) is fair, but the end-to-end check of
  that line is gone. This is worth one assertion somewhere else if a run can still reach it.
- `template/tests/test_merge_remark_round_publish.py` (leg b, `test_b_a_push_rejected_as_non_fast_forward…`):
  covers only the case with no round left. The case where a non-fast-forward push happens
  with a round left (`publish.py:843` → `_round_moved` → `reopen_on_moved_head`) is not
  tested after a rejected push. That case is reached only through the re-read, which leg
  (a) covers by another route. Minor.
- `template/src/pdca_harness/remark_round.py:249-266` (`archive_old_texts`): for a round
  opened before #922 (no `archive` key), any `commit-msg.txt` / `pr-description.md` at the
  top level is moved into the archive and re-drafted. That includes texts a human wrote
  by hand for the round after #921's "apply by hand" line. It only affects rounds that are
  already live when this ships, and the brief asks for exactly this move. Noting it so the
  release notes can mention it. No change needed.

No resource leaks found. The scratch index in `_round_head` uses a `TemporaryDirectory`.
The stash and restore wrap every exit after the checkout. The intent record is written
before the push and dropped by `reopen_on_moved_head`.

<!-- pdca:leaf-complete -->

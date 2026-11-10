# Advisory code review — issue_840 (merge-mode remark round)

Lens: bugs the patch introduces, plus reuse and simplification. Line numbers are on the
patched target at `$PDCA_TARGET`. All gates in check-gates.json pass; C4 is red before the
fix (15 of 21 tests fail) and green after it. The test file covers legs (1)–(6) and (a)–(i)
with real git commits and recorded `gh` calls, including the iteration-1 carry-forward
cases: a path-only §6 citation, diff text that only looks like a file header, and a push
that lands but is never recorded. I found no blocking defect. Four findings:

- NEEDS-HUMAN [impl] — **A reopen that fails part-way can leave the bundle unable to merge.**
  `_open_remark_round` writes the live `remark-round.json` (rounds = n, no `round_commit`)
  at `template/src/pdca_harness/flow.py:3730`, before `driver._archive_iteration` at
  `flow.py:3733`. If the archive raises (`_isolate` catches it, `flow.py:54`), the bundle is
  still COMPLETE, but it now has a live round record and its `patch.diff` is still the
  *full* patch, not a delta. On every later run, `_merge_one` → `_answer_threads` refuses:
  "accepted but no commit … publish it" (`template/src/pdca_harness/merge.py:1065`). The
  advised `pdca publish` goes to `_publish_round`, which runs `git apply --check` with the
  full patch against `pinned_head`. That head already contains the patch, so the check
  fails (`template/src/pdca_harness/publish.py:631`). The round is also counted. The code
  comment says writing the record first is the safe order, but it only avoids a rebuild on
  the wrong base: it swaps "stops as 838 leaves it" for "stuck until a human deletes
  remark-round.json". This is the AGENTS.md "Partial state on failure" class. One possible
  fix: if the archive fails, remove or roll back the record, or write the record only
  after the archive and have the PLANNED-with-no-record case fail closed in `_target`.

- NEEDS-HUMAN [impl] — **A branch that moves during host CI gets a generic failure, not
  "head moved".** The tip check at `template/src/pdca_harness/publish.py:671` runs before
  `_host_ci_passes` (`publish.py:679`), which can take minutes. If someone pushes to the
  PR branch in that time, the plain push at `publish.py:708` is rejected as
  non-fast-forward and returns 1, not `ROUND_HEAD_MOVED`. So `flow._merge_wave_rounds`
  stops (`flow.py:3605`) instead of opening the next round on the new head, which is what
  the docs promise for leg (g). The later run cannot open a round either. Nothing is lost,
  because the plain push keeps the branch safe. A cheap fix is to re-read the tip after a
  failed push and return `ROUND_HEAD_MOVED` if it moved.

- NEEDS-HUMAN [human] — **After a round, `drift` cannot report drift for that PR any more.**
  `drift._resolve_base` returns `pinned_head` for any bundle with a live round
  (`template/src/pdca_harness/drift.py:68`). The record is never retired, so `pdca drift`
  checks the round's delta against the fixed commit it was built on. That check is clean
  by construction, forever, even when the PR's real base (`main`) has moved and the PR no
  longer applies. The brief asked for this ("`drift` bases on it the same way"), so it is
  not a builder mistake. But it does remove the drift signal for every PR that had a round.
  Decide whether that is acceptable, or whether drift should check
  base + `iteration-v*/patch.diff` + `patch.diff` against the target base instead.

- **Minor: outdated threads lose their line number in the carry-forward.** The record
  stores only `line` (`template/src/pdca_harness/flow.py:3726`), and
  `merge.thread_where` prints `path` with no line when `line` is null
  (`template/src/pdca_harness/merge.py:744`). GitHub sets `line` to null on outdated
  threads, and 838's record has `originalLine` for exactly this case. Falling back to
  `originalLine` in `thread_where` would give the builder and the §6 matcher a position.
  Not a gating issue.

- **Simplification nit:** `template/src/pdca_harness/gates.py:568` sets
  `onto = None if rnd is not None else …` and then tests `rnd` and `onto` again in an
  if/elif. A plain `if rnd: … else: onto = …; if onto: … else: …` reads more directly and
  does the same thing. In the same spirit, `worktree._on_origin` reads `remark-round.json`
  again right after `_target` already read it. That is cheap and only cosmetic.

No other correctness, reuse or efficiency issues found in the diff. The reply/resolve
persistence order (`merge._answer_threads`), the `pushing`-before-push intent record
(`publish._publish_round`) and the header-only path read (`waves.diff_files`) look right,
and each has a test that exercises it.

<!-- pdca:leaf-complete -->

## Summary
**User impact:** When the harness keeps rebuilding a fix on its own, every check
runs again on every attempt, including very slow ones whose result makes no
difference to an attempt that is about to be thrown away. On one project a single
slow check took about 7–10 minutes per attempt, and once ran for two hours without
reaching a verdict.

This PR lets a project mark a check as "settled": it is skipped while attempts are
still being rebuilt, and runs once on the attempt that is handed to a person to
approve. Nothing changes unless a check opts in.

Reported in [#1040](https://github.com/eduralph/pdca-harness/issues/1040).

## What to look at
To opt a check in, add one line to its `[[gates.checks]]` entry:

```toml
rounds = "settled"   # default: "every"
```

In a `pdca flow` run with auto-iterate on, that check shows as `pending` on the
attempts that get rebuilt, then runs once before you are asked to sign off. You
cannot accept a result while it has not run, or if the patch has changed since the
checks ran on it. If a run is interrupted, `pdca run <id>` finishes it.

Trade-offs to weigh:

- The automated review happens before the settled checks run and is not repeated.
  The summary says so when one of them is not green.
- Without worktree isolation, only the patch is frozen between the two passes, not
  the rest of the source tree.
- A verify script that picks the remote or branch name out of `PDCA_BASE`,
  `PDCA_VERIFY_BASE` or `PDCA_BRIEF_BASE` needs updating before opting in: in a
  round that postpones a check, these hold a commit id.

Known limitation: `pdca gates` does not take the bundle's drive claim. If it runs
at the same time as the settled run on the same bundle (for example through
`pdca run`), the summary can be left showing the older results while accept is
allowed. This was reproduced and is not fixed here, so don't overlap the two. The
new documentation's statement that a later `pdca gates` run cannot clear a refusal
holds only when the runs do not overlap.

Two smaller issues are also left: `pdca gates` on a bundle that has not been
reviewed yet can make the summary wrongly say the review predates a settled
result, and the `pdca run` message for a held claim mentions `pending` rows even
when none remain.

## Root cause
Gate rows had no notion of scheduling: every configured row ran on every Check
round. The auto-iterate loop therefore paid the full cost of slow rows on rounds
it was going to rebuild anyway.

## Fix
All paths are under `template/src/pdca_harness/` unless noted.

- **Two passes.** While a wave auto-iterates, the first pass records settled rows
  as `pending` (a gating `pending` row rolls up as `unverifiable`, never `pass`).
  The wave decides whether to rebuild; for a round that stops, it runs the pending
  rows, re-assembles `SUMMARY.md`, and decides once more, so a settled gating
  failure can still trigger a rebuild. `pdca run`, `pdca gates`, publish
  re-gates and waves without auto-iterate never postpone a row.
- **One pinned tree.** The first pass copies `patch.diff` to `check-settle.patch`
  and records the base commit of the worktree and of the verifier rows. The second
  pass rebuilds from those instead of reading refs again, and discards its results
  if the patch or the snapshot is written while rows run.
- **Accept guard.** `accept_blockers` refuses while a row is `pending`, while
  `check-settle.inprogress` exists, or when `patch.diff` differs from what the rows
  ran on. Ticking `SUMMARY.md` items does not clear it.
- **Recovery.** `pdca run <id>` settles what an interrupted run left behind, under
  the drive claim. A wave never offers an unsettled bundle for sign-off.
- **Bad values fail safe.** An unknown `rounds` value, or a settled row with an
  empty or shared `id`, runs every round with a warning.
- Docs, the `pdca.toml` template comments and the verify script's header describe
  the new key and the new `pending` result.

## Verification
- **Claim:** across two rebuilds, a settled row runs exactly once, on the round
  handed to the human; the rebuilt rounds archive it as `pending`.
  - **Checked:** `flow.py:4187-4232`; `gates.py:214` (`run_gates`), `:283`
    (`run_settled`).
  - **Test:** `template/tests/test_settled_rounds.py:271`, `:309`, `:318`.
- **Claim:** a settled gating failure is acted on before any sign-off session.
  - **Test:** same file, `:280`.
- **Claim:** the settled row sees the same base commit and patched contents as the
  rest of the round, even after the base branch moves (real git repository).
  - **Checked:** `gates.py:600` (`_run_checks`), `worktree.py:943`
    (`rebuild_for_gate`).
  - **Test:** `:734`, `:811`.
- **Claim:** accept is refused while anything is unsettled or the patch changed,
  including after a later (non-overlapping) `pdca gates` run.
  - **Checked:** `flow.py:257-293`; `gates.py:433` (`settle_blockers`).
  - **Test:** `:327`–`:541`.
- **Claim:** interrupted runs resume, a held drive claim blocks settling, and a
  settled run that raises never reaches sign-off.
  - **Checked:** `cli.py:575-604`; `driver.py:219` (`settle`).
  - **Test:** `:595`–`:670`.
- **Claim:** `pdca run`, the single-bundle loop and waves without auto-iterate
  behave as before, and a mistyped value runs every round.
  - **Test:** `:294`, `:543`, `:559`, `:580`.
- **Red → green:** the 27 tests in `test_settled_rounds.py` pass with the change.
  With the production code reverted they fail (for example, the settled row runs
  three times instead of once); the tests for unchanged behaviour pass both ways.
- **Suites:** root and driver suites passed (52 and 3937 tests); docs lint, site
  render and link audit are clean.

Fixes #1040

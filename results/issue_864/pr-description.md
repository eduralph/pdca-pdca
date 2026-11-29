## Summary
**User impact:** In merge mode, if a run rebuilds a bundle but then fails to push the new
version, the run can still merge that bundle's *old* pull request (from an earlier,
rejected attempt) when it reaches the end of a wave. The work that lands on `main` is then
not the work that was accepted, and every later wave builds on top of it. Nothing warns
you; only a failing CI check on the old PR stops it.

This PR makes the end-of-wave merge skip any bundle whose branch the run did not push. That
bundle is held: its PR is left alone, one message names it and says how to fix it, the
bundles that depend on it wait, and the rest of the run carries on.

Reported in [#864](https://github.com/eduralph/pdca-harness/issues/864).

## What to look at
- The change is a single filter in the flow's merge-mode wave boundary, plus a small helper
  that writes the "how to fix it" text. `merge_wave` itself is unchanged except for its
  docstring.
- Behaviour change to be aware of: three cases that used to **stop the whole run** (an old
  PR with failing CI, publish texts that failed their check, a first publish that failed
  before any PR existed) and one that failed with "no usable target" are now **held**
  instead. The held bundle and its dependents are skipped, the run goes on, and the exit
  code is 3 (or 1 if a dependent was left unbuilt), so the run still does not report
  success.
- To try it: from `template/`, run
  `PYTHONPATH=src python3 -m unittest tests.test_merge_resume_stranded_prereq -k 864`.
  The first case (`test_864_a_green_old_pr_of_an_unpushed_re_publish_is_held_not_merged`)
  is the reported bug.

## Root cause
At a non-final wave boundary the flow hands every COMPLETE member to `merge.merge_wave`.
`merge_wave` uses `pushed` (the set of bundles this run pushed) only to decide whether to
mark a PR for later runs, and still calls `_merge_one`, which reads the stale
`publish.json`, readies the earlier attempt's PR and merges it if the rollup is green.

## Fix
- `template/src/pdca_harness/flow.py` (wave boundary, base `:3472-3476`): outside a dry
  run, a member that is not in `pushed` and has a patch is added to `held_unpushed` — the
  same set stack mode fills for this case — and gets one stderr line. Only the remaining
  members go to `merge_wave`. The patch check uses `merged.has_patch`, which never raises
  and counts an unreadable patch as patched, so the boundary fails closed. A close/no-fix
  member still goes through as before and holds nobody.
- New `flow._unpushed_way_out`: the fix-it text, worded like the existing `_merge_way_out`
  for the same three records (no usable target / no PR on record / an earlier attempt's
  PR). For an earlier PR it says to close it before re-publishing, because `gh pr create`
  fails while that PR is still open.
- `flow._runnable`: the `Conflicts with` partner message gets merge-mode wording ("no PR of
  this run carries that work … let a merge-mode run merge them, or merge by hand"); the
  stack-mode wording is unchanged.
- Docstrings (`_runnable`, the `holds` description, `cli._results_rc`, `merge_wave`) and
  one paragraph in `docs/07-crosscutting.md` under the `"merge"` wave mode describe the
  hold. "Fails closed if a PR turns out non-mergeable" still holds for every PR the
  boundary does attempt.
- Not changed: the pre-wave prerequisite walk from
  cb632fc49a574add7b62901f7d8d057eeeebe6df (#839), which already guards this case with a
  patch hash; stack mode; `merge_wave` callers that pass `pushed=None`; the dry run.

## Verification
- **Claim:** at a merge-mode, non-final wave boundary, a patched member whose branch this
  run did not push is never readied or merged, even with a green rollup; it is held, named
  with a way out, its dependents wait, and the run goes on.
- **Checked:** `template/src/pdca_harness/flow.py:3472-3476` on `main` — the boundary passes
  every COMPLETE member to `merge_wave`. `template/src/pdca_harness/merge.py:161-176` —
  `pushed` only sets `mark`; `_merge_one` is still called. `merge.py:874-875` — the
  `gh pr ready` call that readies the old PR.
- **Checked:** `flow.py:3484-3493` — the stack-mode hold this mirrors (same
  `held_unpushed` set, `if not dry` guard, one line). `flow.py:3323-3327` — `_runnable`
  reads that set through `held=` / `unpushed=`, so a dependent takes the existing
  `unmet` path at `flow.py:877-882` and prints `skipped — prerequisite(s) not ready (P)`.
- **Checked:** `template/src/pdca_harness/merged.py:228-238` — `has_patch` returns
  `True` / `False` / `None` and never raises; only `False` lets a member through
  unpushed. `merge.py:771-773` — a close/no-fix member still merges nothing.
- **Test:** `template/tests/test_merge_resume_stranded_prereq.py` — nine new
  `test_864_*` cases on the offline fixture (real local git, stubbed `gh`): green old PR
  (the bug), red old PR (no stop), texts failed, first publish failed with no record, no
  target, dry run holds nothing, exit code 3 for `P Q F`, exit code 1 for `P E`, and the
  merge-mode partner message. Each also checks that a sibling Q was merged and that F,
  which depends on Q, was built after the boundary, so the run did carry on. The existing
  `_rebuilt_and_its_publish_failed` helper and its two callers now assert the hold instead
  of the old stop; their marker checks are unchanged.
- **Red/green:** with the production changes reverted and the tests kept, 10 of 137 fail
  (the 8 new non-dry-run cases and the 2 re-pointed callers; e.g. `ready issue_P` /
  `merge issue_P` appear and P's old head lands on `main`). With the fix, all 137 pass. The
  dry-run case passes both ways, as it should. The full offline suite and the docs check
  pass.

Fixes #864

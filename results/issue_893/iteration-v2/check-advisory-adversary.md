# Adversarial review — issue_893 (refresh a continued stack line onto the current base)

I tried to break the evidence, the mechanism, and the gate claims. I found one small, reproducible flaw (a duplicate stderr line under a flaky `gh`, which the docs say cannot happen) and one minor deviation from the brief. The fix itself held up against every attack below.

## Findings

- NEEDS-HUMAN [impl] — The discarded attempt's output still leaks to stderr. `template/src/pdca_harness/merged.py:159` prints `merged: could not read PR state for …` directly to stderr, not through `integrate._say`. `merged.merged_head` is called inside the bundle passes, through `_gone_branch` (`template/src/pdca_harness/integrate.py:1608`) and `_owned` (`integrate.py:2026`), so it prints once in each attempt. **Concrete failing case (reproduced, probe in `probe/probe_dup.py`):**
  - Setup: batch `[W, G, D]`. W is on the line. G's PR merged with a merge commit and its branch was deleted. main then moved (`m.txt`).
  - `gh pr view …/G` succeeds for the carry's own check (`_finished_head`) and fails after that, as during a rate limit or a network blip.
  - Result: G is left off in both attempts, both attempts run, and attempt B stands. Stderr has the `merged: could not read PR state for G (…); treating as not merged` line **twice**, one copy from the discarded attempt.
  - This contradicts two claims:
    - The docs: "only what it said about them on the line it pushes is printed" (`docs/07-crosscutting.md:981-982`).
    - The fold docstring: "whose stderr lines alone are printed" (`integrate.py:585`).
  - It is also the part of the round-1 finding ("any other print on the merge path does the same") that is still open.
  - Low priority: it needs `gh` to fail partway through the run. The cheapest fix is to narrow both claims to "what the fold itself says". The fuller fix is to hold back `merged_head`'s message in the same per-attempt buffer.
- Minor deviation from the brief, not tagged because it does no harm: the brief says "a failed `checkout -B` raises as :701-702 does". In the refreshed attempt, though, a failed `checkout -B` (`integrate.py:791-792`, a #672 restart) is caught by the `except IntegrationError` at `integrate.py:824` and treated as a dropped refresh. Nothing is lost: attempt A then resets the tree and checks out again (`integrate.py:832-834`), and raises if that fails. The behaviour differs from the brief's wording, but it is no less safe.

## Attempts to refute that failed

- **Red→green evidence.** `gate-logs/C4-verify.log`, red leg:
  - 16 of the 19 new tests fail on assertions, not on import errors. The new test file imports only modules (`test_flow_continued_line_refresh.py:40`).
  - The 3 that pass without the fix are (vi), (x) and the "is not known to have" hold case. The brief says these are green today.
  - The mock-hit asserts — (ix) `broken.called` at :653, plus the `hit`/`calls` asserts at :437/:484/:492/:503 — show the failure branches are actually reached.
  - I re-ran the green leg at `$PDCA_TARGET`: `test_flow_continued_line_refresh` + `test_flow_merged_prereq_on_line`, 29 tests, OK.
  - The tests drive `flow._drive_and_act` on the real-git `StackFoldGit` fixture, so they run production code, not a copy. C5 only checks the import, but reading the test confirms the claim.
- **Refresh off means no change** (wave folds, `refreshed=None`):
  - `conflicting` is now recorded without the `clashes` guard (`integrate.py:766`), but it is only read under that guard (`:881`).
  - `_say` prints at once outside `_said_into` (`integrate.py:390-396`).
  - The `_undone_paths`→`_owned` split passes the same paths (`:2011`).
  - `has`/`note` stay inert when `behind` is False and `note` is empty (`:856`, `:861`).
  - I found no behaviour change.
- **HEAD left in the wrong place by a drop path.** `passes()` never checks out `begin` first, so this was the riskiest spot. Every way `_refresh_line` can drop the refresh puts the line back at `start_ref`:
  - a failed `_merge` is reset at `:2089`;
  - `_undone_paths` reporting removed work, or raising, calls `_reset_line` at `:1784`/`:1787` (`_reset_line` checks HEAD after the reset, `:2053`);
  - when `_in_line` raises at `:807`, nothing has been touched.
- **Choosing between the two attempts.**
  - `lost = on.off − run.off` (`:838`) matches the brief's rule (B stands when it leaves off nothing A takes).
  - Attempt B's skips and holds go into fresh dicts. Only the standing attempt's results reach the caller (`:846-848`). Only `read` is shared (#633).
  - A gone branch that is skipped on the line as found but already present on the refreshed line makes B strictly better, so B stands.
  - I could not build a case where B stands and loses a bundle A would have taken.
- **Can a refreshed line be carried again on the next re-run?** `foreign_commit` (`integrate.py:292-293`) skips merge commits and anything reachable from `base_ref`, so the refresh's own commits never trip the `line` hold. (A later force-push of the base does trip it; the brief lists that as a known limit.)
- **No force, and the #591 check.** The continue-tip check (`:680-689`) and the unforced push for a non-fresh line (`:904`) are unchanged. Test (i) checks every push to the line has no `--force`.
- **Red re-gate key.** `refreshed.add((repo_spec, base))` (`integrate.py:917`) matches the `tgt` that `flow.py:1961` tests. It is only added after a successful push, so a target where every bundle was skipped (`:897-898`) never claims a base merge.
- **Gates and reviewer.** I have no reviewer verdict in my inputs. Every `check-gates.json` row I could check against `gate-logs/` (C4, C5, T2, T3) matches its log. T3 ran 2966 tests, OK (2 skipped). I found no gate claim that the evidence does not support.

<!-- pdca:leaf-complete -->

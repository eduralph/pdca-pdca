# Adversarial review — issue_893 (round 5: the three round-4 fixes)

The round-4 sign-off kept the design and asked for three fixes. I tried to break each one and to break the evidence. Two fixes hold. The third (the new removal wording) gives false advice in one case I could reproduce.

## Evidence: re-run, holds

- `template/tests/test_flow_continued_line_refresh.py` passes on the patched tree: 34/34 locally. T3 (`gate-logs/T3-suite.log:2061-2063`) shows 2981 tests passing. In the C4 red leg (`gate-logs/C4-verify.log:177-895`), 31/34 of the new tests fail. The 3 that pass are the brief's expected greens: (vi), (x) and the `is not known to have` text.
- C4 reverts the whole production change, so it cannot show that each round-4 test guards its own fix. I checked that directly by undoing one fix at a time in scratch copies:
  - Moving `kept.said = []` back above the checkout (`template/src/pdca_harness/integrate.py:908-911`) makes `test_a_fold_that_stops_leaving_the_refreshed_line_says_what_it_heard` fail.
  - Printing the warning before the push (`integrate.py:986-1001`) makes `test_a_refused_push_after_a_dropped_refresh_says_the_fold_stops` fail.
  - Removing the `not whose and not unread` branch (`integrate.py:1879`) makes `test_a_file_the_base_added_then_deleted_is_said_to_come_from_the_base` fail.

  Each test goes red for its own fix, and the tests drive `flow._drive_and_act` against real git, not a copy.

## Fix 1 (keep the buffer until the checkout succeeds): could not refute

- `integrate.py:908-922`. Every exit before `kept.said = []` still has the earlier lines in `kept.said`: a failed `_reset_tree`, a failed tip read (`:903-907`) and a failed checkout (`:909-910`). The second checkout back to `on_tip` (`:918-922`) sets `kept.said = on_said` before it can raise. `kept.stopped` is pushed on the per-target `scope` (`:880`), not on the caller's `locks` stack (`:737`), so it runs as soon as that target's fold raises.

## Fix 2 (warn only after the push): could not refute

- `integrate.py:986-1001`. `kept.lines()` runs before the push (`:926`) and the warning runs after it. A refused push raises at `:993`, and `stopped` then prints the "stops on an error and pushes nothing" warning. I found no path where a push succeeds and the warning is skipped. I also found none where the warning says "continues" and nothing was pushed: the `idle` case prints "pushes nothing" at `:979`. Raises from `_built_on_skipped` or the clash judgement also reach `stopped`.

## Fix 3 (removal wording when no bundle is named): refuted for one reachable case

- NEEDS-HUMAN [human] — `template/src/pdca_harness/integrate.py:1879-1885` (and `docs/07-crosscutting.md:996-1000`): the warning says "deleting {line} on origin loses no bundle's work" when the removed file is an out-of-batch prerequisite's work, and following that advice silently builds the next dependent without that work.

  **Repro** (`work/probe/probe_prereq_revert.py`, built on the patch's own fixture):
  1. Batch `[W, D, E]`. D has `Depends on (merged): P`; P is out of the batch.
  2. P merges into main with a merge commit after the line was cut. The re-run keeps the refresh, so `p.txt` reaches the line and D is built.
  3. Main reverts P's merge. The next re-run (E, same edges) drops the refresh with: "merging it would remove p.txt …: it came onto the line from origin/main, not from a bundle … deleting … on origin loses no bundle's work and is the way out".
  4. Following that advice (delete the line, re-run with F, same edges), F is built COMPLETE on a tip without `p.txt`. No hold fires, because main still has P's merge commit, which is all the #655 check looks for.

  **Cause.** `whose` is empty only because `owners` is the batch (`integrate.py:772-775`) and P is not in it. P's commit `p1` sits on the merge's second parent, so it is not in `skip`, but no owner claims it.

  **Before fix 3.** The round-4 wording, which I confirmed by running the same probe with that branch removed, gave the safe advice here: "a revert on origin/main? … drop the bundle whose work it is … deleting … would build on origin/main without that work".

  **Test gap.** The new test (`test_flow_continued_line_refresh.py:382,391`) pushes `tmp.txt` straight onto main's first-parent chain, so it cannot tell "the base's own change" apart from "a merged PR's work that came in through the base".

  **Why [human].** The human dictated this wording and condition in the round-4 carry-forward. Fixing it means choosing between:
  - counting the batch's `Depends on (merged)` targets as owners for naming;
  - narrowing the sentence to "no carried bundle's work" and warning that a reverted merged PR's work goes too;
  - accepting it under the documented "reverted prerequisite" limit (`docs/07-crosscutting.md:1017`), whose current text covers a different case (a prerequisite never on the line).

## Other attacks: could not refute

- Owners with no publish record are skipped without being added to `unread` (`integrate.py:2123-2124`). That could have made the new wording fire wrongly. But the fold refuses a bundle with no publish ref (`unpublished`, `:263-273`), so such a bundle cannot have put work on the line.
- I tried a bundle branch rewritten after the carry, and a squash-merged bundle that a later refresh duplicated. Neither leaves `whose` empty while the work is a carried bundle's: the merge-base does not move, or the bundle's own commit is still reached through the fold's merge.
- With the refresh off, the code path is unchanged. The one difference is that `conflicting` is now filled even when `clashes` is None (`:835`), and it is still read only under `clashes is not None` (`:940`). There are no extra git reads when `kept is None` (`:961-976`).

<!-- pdca:leaf-complete -->

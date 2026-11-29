# Advisory code review — issue_782 (round 5)

Scope: the two sign-off defects this round was rebuilt for (the `--cached` check and the
missing "left out" legs), plus a pass over the rest of the diff for bugs the patch adds.
All gates pass (C4 red→green, T3 suite OK). I found no correctness bug that would make the
feature accept a bundle it should refuse, and nothing that needs a human decision. The
points below are small.

## Correctness

- The `--cached` fix does what the sign-off asked: an ignored leftover can no longer make
  a sibling look unbuildable and get dropped. `integrate.py:935` reads only the ref's index
  and the patch. The real `git apply` that follows, at `integrate.py:938`, still fails on
  the leftover and refuses the accept with a plain `IntegrationError`, so the check fails
  closed. The new leg (`test_flow_same_wave_accept_trial.py:1085-1150`) covers both halves:
  the sibling stays a partner, and once the file is gone the check runs and finds the
  conflict.
- The three new legs each catch the mutation the sign-off named. A sibling with a deleted
  `Onto branch` (`test_flow_same_wave_accept_trial.py:1154`), a sibling with no cut
  (`:1197`) and a candidate with no cut (`:1218`) each assert the stderr "left out" line,
  or the "could not complete" refusal, and tie the result to what real publish does
  (`real_publish`). With these legs, the mutations at `integrate.py:837` and
  `integrate.py:920-922` (refuse instead of leave out), and the candidate branch at
  `:834-836`, would now fail.
- NEEDS-HUMAN [impl] — The failure an ignored leftover now causes cannot be fixed by
  retrying, and the message does not name the file. `_reset_tree` never removes ignored
  files (`integrate.py:2589-2602`, no `-x`). So once an ignored file sits where a sibling's
  patch adds one, every later check that has that sibling as a partner fails at
  `integrate.py:938`, and each tick-and-retry is refused again. `_git` throws away git's
  stderr (`integrate.py:213-216`), so the cause reads only "`git apply` failed onto <ref>,
  though `git apply --check` passed (in <wt>)". It does not say "ten.log already exists in
  working directory". The suggested fix is cheap: pass git's stderr for that one step into
  the `failed(...)` cause at `integrate.py:921`. The cause only reaches stderr, never the
  row key, so the e4 one-row rule still holds. The fix does not change what gets refused.
  Also, `_reset_tree`'s docstring (`integrate.py:2594`) says "an ignored file never makes a
  checkout or merge refuse". This patch adds a `git apply` in that same tree where an
  ignored file does block, so that sentence is now incomplete.
- Minor (stderr wording only): for a sibling with no cut, `_left_out` prints at
  `integrate.py:837` before the lock and the fetch, and says "<d> is checked against the
  rest of its wave". If the lock, the fetch or `d`'s own build then fails, the same run's
  stderr also says the check could not complete. The two lines read as contradicting each
  other, though the outcome (refused) is correct. Printing those `_left_out` lines after
  `_prepare_worktree` succeeds, or saying "will be checked", would remove the clash. No
  action needed for sign-off.

## Reuse / simplification / efficiency

- The fetch retry follows the sign-off's non-blocking suggestion and reuses the existing
  `_fetch(..., attempts=)` knob (#695). It does this through a new keyword on
  `_prepare_worktree` (`integrate.py:849`, `:2643-2649`), not a second retry loop. The new
  leg at `test_flow_same_wave_accept_trial.py:1245` pins it. This is the simplest way to do
  it.
- `remotes=[r for r, _ref in cuts.values()]` (`integrate.py:849`) can repeat a remote and
  can include `base_remote`. `_fetch` already removes repeats (`dict.fromkeys`,
  `integrate.py:2629`) and fetches the base remote last, so there is no extra work and the
  order is unchanged. The only side effect is that `base_remote` is now fetched with
  `--prune` when a bundle's cut is on it. That is harmless, and it is needed when an
  `Onto branch` lives on the base remote.
- The O(n²) cost (every accept rebuilds every sibling's would-be commit and merges twice)
  is still there. The brief puts it out of scope (`brief.md:480-481`), so it is not a
  finding.

Nothing else: the rest of the diff (`flow.py` refusal, park and re-offer; `publish.cut_base`
/ `_checkout_base`; `signoff.reopen_needs_human_item`; `state.py`) is unchanged in shape
from the round-3/4 design that was reviewed clean. I found no new bug in it.

<!-- pdca:leaf-complete -->

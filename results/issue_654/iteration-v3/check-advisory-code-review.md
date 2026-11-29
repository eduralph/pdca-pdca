# Advisory code review — issue 654

One correctness finding and two small cleanups. All are grounded on the patched source at `$PDCA_TARGET`. The gate logs show C4 and T3 passing, and nothing here disputes them.

## Correctness

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:806`: the patch finds that the base would remove a bundle's work, then throws that warning away when a carried branch brings the base in, and that same branch removes the work with no message. The check skips the warning for any drop reason once the base is an ancestor of the new tip. That is right for a conflict, because updating the branch from the base is the documented fix. It is wrong for a "would remove work" drop.
  **Reproduced** with a throwaway test on the `StackFoldGit` fixture, using batch `W, Q, E`: `_d_cut_from_the_line` (W on the line, D cut from it and merged into main, then main reverts that merge), then Q finished, cut from main after the revert, and E with `Depends on: W, Q` and `Stacks on: W`.
  **Result:** the run prints `flow: carried issue_W, issue_Q`, `_warnings()` is empty, and E's tip has no `issue_W.txt`. The same batch with D also on the line prints the "would remove issue_W's work" drop warning, so the check itself does see this revert.
  **Scope:** the pre-patch code loses the file silently in the same run, so the loss itself is not new. What is new is that the patch has the answer and hides it. The brief (`brief.md:10`) promises one warning on a would-be revert, and `docs/07-crosscutting.md:840` lists this drop among those the exception covers.
  **Suggested fix:** skip the warning only for a conflict drop, and keep it for a "would remove" or "keep off" drop. Add this case as a test. Holding Q as well would be a larger change, and the warning alone is enough to tell the operator.

## Reuse and simplification (minor, no action needed to accept)

- `template/src/pdca_harness/integrate.py:664`: this repeats the "checked tip, else read the branch" expression from `integrate.py:692`. A small local helper would keep the "read once" rule (#633) in one place.
- `template/src/pdca_harness/integrate.py:2128`: this runs the same `rev-list --full-history --no-merges` for a path that `integrate.py:2142` then runs again for that path. Keeping the result from the first run avoids one git call per path. The cost is small because this only runs when a path looks undone.

<!-- pdca:leaf-complete -->

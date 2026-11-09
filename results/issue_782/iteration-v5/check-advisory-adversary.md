# Adversarial review — issue_782, iteration 5

I could not break the evidence: the red→green proof holds, and the new legs catch every mutation I tried. I did find one input that breaks the fix. A check that ran cleanly can leave behind a file that makes every later check of the same sibling fail. It fails closed, so it never accepts anything without a check, but it refuses bundles that conflict with nothing.

## Finding

- NEEDS-HUMAN [impl] — **The check leaves a file in the integration worktree that breaks the next check of the same sibling.** `template/src/pdca_harness/integrate.py:938` runs a real `git apply` of the sibling's patch in the shared integration worktree. When the patch adds a file the base's `.gitignore` covers, `git add --all` skips it (so it is in no commit), and both resets that follow leave it on disk: `_back_on` (`integrate.py:980`) and the reset at the top of `_would_be` (`integrate.py:929`) both call `_reset_tree`, which runs `clean -ffd` without `-x` (`integrate.py:2597`). The next check that builds that sibling passes `git apply --check --cached` (`:935`), then fails at the real `git apply` with "already exists in working directory". That raises a plain `IntegrationError`, and `flow.py:311` refuses the candidate as "could not complete".
  **Concrete failing case.** I ran this through the real `flow.flow_ids` → `_drive_wave` path on the leg's own fixture, in my scratch copy, with no leftover planted. The base has `shared.txt` plus `.gitignore: *.log`. Wave 0: 10 edits line 2 of `shared.txt` and adds `ten.log`; 11 adds `eleven.txt`; 12 adds `twelve.txt`. Wave 1: 20, `Depends on: 12`. All three wave-0 bundles accept, in name order.
  - 11 is accepted: its check builds 10 and 11, which creates `ten.log` in the worktree.
  - 12 is refused: `flow: issue_12 — cannot accept: the same-wave conflict check could not complete (issue_10's would-be commit could not be built: `git apply` failed onto origin/main, though `git apply --check` passed …)`.
  - The end state: 12 is AWAITING_SIGNOFF with an open "could not complete" row, and 20 is never built (`prerequisite(s) not ready (12)`). The run exits 1.

  12 shares no file with 10 or 11. A tick on the row does not help on its own: the human has to find and delete `ten.log` in `<repo>.pdca-integ-<base>` by hand, and the next check that builds 10 creates it again. So every later accept on that target needs another manual delete.

  **Why the tests miss it.** The sign-off's ignored-leftover leg (`template/tests/test_flow_same_wave_accept_trial.py:1085-1150`) plants the file and blames "a re-gate's build output" (`:1087-1088`). In fact the check itself creates it. The leg then deletes the file and runs only one more check that builds 10, so it never sees the file come back.

  **Builder's fix.** After a would-be commit is built, remove only the paths its patch adds, ignored ones included: for example `git clean -ffdx -- <new paths>`, taken from the patch's `+++ b/` / `new file` entries. This keeps the re-gate's build caches. Then add a leg like the case above (three siblings, the first adding an ignored file) asserting that 12 is accepted and published.

## Refutation attempts that failed

- **Red→green.** I re-ran both legs in my scratch copy. With the fix, `tests.test_flow_same_wave_accept_trial` passes all 34 tests. With `flow`/`integrate`/`publish`/`signoff`/`state.py` and `test_flow_slice.py` restored from base `HEAD`, 32 of 34 fail, all on assertions and none on import errors. This matches `gate-logs/C4-verify.log:1495-1497`. The tests drive `flow.flow_ids` and the real `_drive_wave`/`_apply_decision`; only `_build_all`, publish, `gh` and the sign-off leaf are stubbed, as the brief requires (`test_flow_same_wave_accept_trial.py:362-399`).
- **Mutations.** Each mutation below turns at least one leg red:
  - the five the sign-off named:
    - drop `--cached` (`integrate.py:935`)
    - a sibling with no cut refuses instead of being left out
    - an unresolvable cut ref refuses instead of being left out
    - a candidate with no cut is left out instead of refused
    - a candidate's own `_Unbuildable` is left out instead of raised
  - four more:
    - an `--check` rejection refuses instead of leaving the sibling out
    - `attempts=1` on the fetch
    - ignore `tip` (always use `origin/main`)
    - also check the last wave

  So the "all 29 legs stay green" gap from the iteration-4 sign-off is closed.
- **Fail-open through `--check --cached`.** I looked for a sibling that `--check --cached` rejects but publish's real `git apply` (`publish.py:301`, and the `Onto branch` path at `publish.py:497-498`) would accept. On a clean checkout of the same ref the two read the same preimage. Line-ending conversion is applied when the worktree file is read, an `index.lock` does not affect `--check`, and publish cuts from the same refs: `cut_base` and `publish` share `_checkout_base` (`publish.py:1201-1210`), which is equivalent to the old inline rule. I found no concrete input.
- **The cut rule versus what publish really pushes.** `cut_base` reads the same `stack-base`, tip and `Onto branch` inputs as `publish.publish` (`publish.py:236-238`). `Stacks on` creates a dependency between waves (`waves.py:53`), so a same-wave `Stacks on` parent that publishes before its child cannot happen. A deleted `Onto branch` is pruned in the shared ref store before publish reads it.
- **Fold condition.** The `_SameWave` condition (`flow.py:3886-3889`) matches the fold's non-dry `held_out` condition (`flow.py:3947-3985`). The split-during-last-wave case is a ruled follow-up.

## Note (no action needed)

- A sibling whose patch adds only ignored files builds no commit (`git commit` has nothing to commit, `integrate.py:938-945`). Publish cannot push it either. Under the brief's three-test rule, it refuses every candidate on its target as "could not complete" instead of being left out. That is fail-closed and what the brief says, so I'm recording it, not tagging it.

<!-- pdca:leaf-complete -->

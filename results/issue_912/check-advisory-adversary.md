# Adversarial review — issue #912 (round 4)

**Result:** I could not find an input that breaks the production fix. I did find two lines
of the shared record that no shipped test protects. Removing either one leaves all 135 tests
green, and I have a concrete leg for each that catches it. Line numbers below are on the
patched tree at `$PDCA_TARGET`.

- **The red→green evidence holds.** I re-ran `tests.test_stack_squash_merge` on the patched
  tree: 135 tests, OK. The C4 red log (`gate-logs/C4-verify.log:321-618`) shows 15 new legs
  failing on "built on … which lacks <merge>", with no import ERROR (the round-3 `Rerun`
  import problem is gone). Leg (f) is green on both sides, as the brief says it should be. The
  legs run the real code: they drive `flow._drive_and_act` with only `_drive_wave`,
  `_publish_bundle`, `draft_texts` and `gh` stubbed, and `_merged_once` wraps the real
  `flow._fold_lines` (`template/tests/test_stack_squash_merge.py:2029-2055`). I also ran the
  whole template suite on a copy of the tree: 3043 of 3045 pass. The 2 failures are in
  `test_settings_permissions`, because my copy has no repo-root `.claude/settings.json`; they
  have nothing to do with this patch.

- NEEDS-HUMAN [impl] — **No test covers the edge drop a gone-branch stop records, or the
  drop the carry copies from its fold's stop.** The lines are
  `template/src/pdca_harness/integrate.py:1842` (`rerun.drop_on(target, [d.name])` in
  `_gone_branch`) and `integrate.py:1974-1976` (the `other.drops` loop in `Rerun.take`).
  Replacing the first with `pass`, or deleting the loop, still passes all 135 tests. This is
  the same gap round 3 found at `flow.py:1382`, at the other two places a drop gets recorded.
  Both probes below use the `ReissueCarry` fixture. Each one passes on the patch and fails
  both on the pre-fix base and with the line removed, every time with "D built on
  <older line> … which lacks <merge>":
  - **P1 (base-hold stop).** Batch `A, C, D, B, E`. A and C are planned with no edges.
    D has `Depends on: A, C`, B has `Depends on: C`, and E has `Depends on: B`, so wave 1 is
    not the last wave and gets folded. In an `after_publish` hook for C, an earlier run folds
    C onto the line of `C, D, E`. Wrap the run in `_merged_once("A", _onto_record("A"),
    folded=True)` and `_merged_once("B", {}, folded=False)`. Wave 1 builds D's own base, which
    stops on A: the record never counts, so it asks for A's drop. Then wave 1's fold stops on
    B: the record counts, so it asks for no drop. Only A's recorded drop makes B's stop say
    "leaving issue_B out gives the re-run another line, <line of C, D, E> … delete it". Without
    `:1842`, `_every_step` gives `[C, D, E]`, and D is built on the older line without A's
    merge.
  - **P2 (carry stop kept by `take`).** R is finished, with an older line of `R, D, B`. X is
    finished. A has `Depends on: R`, D has `Depends on: R, X`, and B has `Depends on: A`.
    Batch `X, A, R, D, B`. Use `_merged_once("X", _onto_record("X"), folded=False)`, and have
    A squash-merged at publish with a record that counts. The carry's fold stops on X and
    keeps that stop. Wave 0's fold then stops on A and asks for no drop. Without the drop copy
    in `take` (or without `:1842`), A's stop names no line, and D is built on the older line
    of `R, D, B` without X's merge.
  Fix: add these two legs or equivalent ones. No production change is needed.

- **Other lines the tests don't catch, but which don't matter.** I mutated 23 of the new
  lines. Besides the two above, five more survive. I could not build a case where any of them
  changes the outcome:
  - `judged` inside `now` (`flow.py:1393`)
  - `x != mine` (`flow.py:1396`)
  - the `Stacks on` / `Onto branch` early return in `_rerun_puts_on_line` (`flow.py:1781-1782`)
  - `name not in rerun.said` (`flow.py:2644`)
  - the in-run fold getting a copy of the record instead of the record itself (`flow.py:4281`)

  Two examples of why: a bundle that declares `Onto branch` is always a seam (a bundle the
  run keeps on its line), so `now` is already true before the forecast runs. And an in-run
  fold stop ends the run, so nothing reads the record after it. These lines are redundant,
  not gaps. No action needed.

- **What I tried against the production fix, and failed to break:**
  - **The iteration-4 rule at every site.** An in-run fold's gone error always reaches the
    "did not integrate" line (`flow.py:4282-4289`). Every base-build failure gets printed,
    including on the stopping path (`flow.py:4152-4163`). The carry takes a stop only if its
    message survives (`flow.py:2643-2646`).
  - **Every site that prints "re-issue without" or "name … in the same".** The only ones are
    `_gone_branch`, the carry hints, `_BUILT_ON_SQUASHED` (its cause always has a squash
    hint, so step 2 records it) and the `_runnable` naming hold.
  - **Whether every change to the record names lines.** Each change names the re-run's lines
    on every base where an edge was dropped (`integrate.lines_unchecked`). Each hold that adds
    a drop names its own base's lines.
  - **The forecast.** I compared `_rerun_puts_on_line` with `_closure_members` and
    `_base_plans`, including the bare-finished and seam-member paths.
  - **Everything else.** Two targets, the print order across waves, `issue_` prefixes mixed
    into the line hash, and merge mode (the naming branch is never reached there, and
    `_uncounted_squash` returns "" outside stack mode).

- **Don't treat the C5 "pass" as evidence.** It asserted nothing: `gate-logs/C5-prod-path.log`
  says "patch adds no new test file". The new legs do test the real code (I checked by hand,
  see the first bullet), so this is not a defect. But the reviewer should not count C5 as
  proof of it.

- **Docs wording (minor).** `docs/07-crosscutting.md:1031-1033` says a dependent gets the
  delete step for a "`Depends on` or `Conflicts with` edge, declared by either of the two".
  The code reads only the dependent's own `Depends on` (`flow.py:1786`), and reads
  `Conflicts with` from both sides. The code is right: a bundle that depends on D does not put
  D on a line. Only the sentence over-claims. Worth fixing if the builder is already
  rebuilding for the test gap.

- **Housekeeping.** Before I switched to copies, I ran the bundle test once inside
  `$PDCA_TARGET/template`. That left only gitignored `__pycache__` files; no tracked file
  changed. All probes and mutation runs used copies in this leaf's cwd.

<!-- pdca:leaf-complete -->

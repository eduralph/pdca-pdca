# Adversarial review — issue #912 (squash-recovery-names-the-rerun-line)

Bottom line: I could not break the fix on the cases the brief names. I found one real test gap the builder can close, one multi-repo case for a human to scope, and two low-risk notes.

## The evidence

- **Red→green holds up.** I reran `tests.test_stack_squash_merge` from `template/` with `PYTHONPATH=src` on my own copies of `$PDCA_TARGET`. Pre-fix (production hunks reverted): 10 failures, the same 10 as `gate-logs/C4-verify.log:320-526`. Every one fails end to end ("D built on … which lacks …"), not inside the `_every_step` helper. Patched: 130/130 OK. Leg (f) (`template/tests/test_stack_squash_merge.py:2215`) passes on both sides, as the brief says it should.
- **C5's pass is empty, but the tests do hit production.** `check-gates.json` C5 says "patch adds no new test file — nothing to assert", so that gate checked nothing. I checked by hand instead. The tests call `flow._drive_and_act` (`template/tests/test_stack_squash_merge.py:599-616`) and stub only `_drive_wave`, `_publish_bundle`, `subprocess.run` (the `gh` stub) and `publish.draft_texts`. `_merged_once` (`:2026`) wraps the real `flow._fold_lines` and calls it. Not a refutation, but the reviewer should not count C5 as evidence.
- NEEDS-HUMAN [impl] — **Nothing tests the path where the carry keeps a fold stop's id in the shared record** (`template/src/pdca_harness/flow.py:2638-2640`, `rerun.take(stops, name)`). I replaced that call with `pass` in a scratch copy. All 130 tests in `test_stack_squash_merge.py` still pass. Leg (f) only covers the opposite case, where the stop's message is lost. **A case that catches it** (probe P3, ReissueCarry fixture):
  - Setup: `release` branched from `main`. R and P are finished on `main`. X is finished on `release`, its PR open when the carry reads it, then squash-merged into `release` (`_onto_record`) with its branch deleted before the carry's `release` fold fetches. P is out of the batch, squash-merged into `main`, and its record never counts. D on `main` has `Depends on: R, P`. E on `release` has `Depends on: X`. Batch is `X, R, D, E`. An older line of `R, D, E` on `main` holds R without P's merge.
  - With the fix: D's hold names `pdca-integration/main-rde057d6c46f4` ("the line of a re-run leaving out issue_X"). After every printed step, D is built with P's merge.
  - With `take` disabled: D is told only "drop issue_P from issue_D's brief, then re-run". After every printed step, D is built on `pdca-integration/main-rde057d6c46f4`, which lacks P's merge.
  - The fix is correct here. The gap is that nothing guards it. Add this as a leg; a later edit to the `why…[0] == said` match or to `Rerun.take` would otherwise bring the defect back unseen.

## The fix

- NEEDS-HUMAN [human] — **Two repos that share a base name (multi-repo).** `lines_unchecked` drops every recorded target whose *base name* equals `but` (`template/src/pdca_harness/integrate.py:2011`, `b != but`). But the record keys drops by `(repo, base)` (`integrate.py:1918`, `:1838`; `flow.py:1382`), and several repos per run are supported (`config.py:838`, `[publisher.checkouts]`). The message says "delete it on origin" and never names the repo (`integrate.py:2023`).
  - Failing case (worked out from the code, not run; the fixture has one origin): repos `org/a` and `org/b`, both `@ main`. P on `org/b` is held by the carry (squash-merged, never counts), so a drop is recorded on `(org/b, main)`. Then an in-run fold of `org/a` stops on a gone, never-counting A. `but="main"` also removes `(org/b, main)`, so that stop names no `org/b` line. Its DROP_PREREQ names `pdca-integration/main-r<batch−P,A>`, but inside a message about `org/a`'s fold. P's carry line named only the line of `batch−P`. An operator who deletes the named line on `org/a`'s origin leaves `org/b`'s older line of `batch−P,A`, and D (`org/b`, `Depends on: P`) continues it without P's merge.
  - A human should decide whether multi-repo batches with a shared base name are in scope. If they are, the message needs to say which origin, which the brief froze as "forms unchanged".
- **Low-risk note, not reproduced: a lost stop can leak into a surviving stop's text.** One copy of the record is shared by every stop of a target's carry fold (`flow.py:2602`), and each stop's text is fixed when it raises (`integrate.py:1849`). After the fold, `_built_on_skipped` (`integrate.py:732-735`, `:2784`) can replace an *earlier* failed id's message.
  - Case: C, X, Y are all clean when read, all squash-merged in the gap between read and fetch, and X is built on C. Y's text then says "for this batch without …, issue_C, issue_X, issue_Y". X's message is replaced, so X is not kept in the record. `_every_step` reads Y's text as "re-issue without X". A later `_runnable` hold on another base reads the record, which lacks X, and names the line of the batch that still has X.
  - It needs three squash merges inside that gap, so it is unlikely. I'm noting it as the inverse of the iteration-4 rule; I'm not asking for a rebuild.
- **Claim wording.** The `_carry_finished` docstring (`flow.py:2523-2531`, "only then prints any line") and `docs/07-crosscutting.md:895` ("The carry's lines know every prerequisite the carry asks to re-issue without, on every target") overstate it. A carry fold stop's text is fixed at raise time, so a stop on the first target (in sorted order) does not know a later target's stop id. Taking the union of all lines covers this (the later stop names the earlier target's lines whenever that target has a drop), and my two-target probe P2 passed. So it is wording only.

## The verdict

- **What I tried and could not break:**
  - Legs (b), (b2), (c), (f) and the iteration-1 follow-ups, rerun as shipped.
  - Probe P1: the carry keeps a fold stop's id, one target. Passes.
  - Probe P2: two targets, with a counting carry stop on `release`. Passes.
  - The `_rerun_puts_on_line` forecast (`flow.py:1768`) against `_closure_members` (`flow.py:1705`). That walk only finds a seam past an edge from `d` to a bundle of the re-run's batch, so the forecast holds whenever own bases are on.
  - The iteration-4 rule outside the carry. The in-run fold raises straight out and prints the stop (`flow.py:4275`). Every held own-base build is printed (`flow.py:4151`).
  - The union in general: each later change to the record names its lines on every base that has a dropped edge (`integrate.lines_unchecked`).
- I found no claim in `check-gates.json` that is wrong on substance. The only weak row is C5's empty pass, covered above.

<!-- pdca:leaf-complete -->

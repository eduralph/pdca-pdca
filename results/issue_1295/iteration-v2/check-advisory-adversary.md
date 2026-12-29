# Adversarial review: issue_1295 (advisory)

**Result:** I could not refute the core fix. A killed or refused Do or sizer pass does hold its bundle. I refute one part of the round-2 repair: it is right only while `results/.unfinished-beats/` does not exist yet, and the extended test covers only that case.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5369-5370`, `:5382`, `:5434`; `template/tests/test_unfinished_do.py:419`, `:434`. **The rejected scenario (`chmod 500 results/.unfinished-beats`) still gets untrue lines once that directory exists.**
  - **When it happens:** in any instance that has recorded a beat before, or in the same Do when a sizer pass ran first. The directory's mode then differs from launch, so line 5370 no longer exempts it.
  - **What the operator is told:** `Do refused: [".../.unfinished-beats"] — the record of a beat on another bundle — changed … the state of the bundle it is of must not be trusted`. I got this with bundle 7 as the only bundle and its own record as the only record. Brief case (e) says a Do's own record is not reported.
  - **What `pdca flow 7 8` does:** the path names no bundle, so `hold.py:305` counts the whole root as named. Bundle 8 is held for the run with "could not check the bundle root", which is untrue, as the root was checked. The `next:` line then gives the #1127 flow advice.
  - **Why the tests miss it:** `_afresh()` (`template/tests/test_unfinished_gate_run.py:523`) empties the bundle root before each subtest, so the directory is never there at launch. I ran the same test method unchanged, with only an empty `.unfinished-beats/` made first. Both "builds normally" subtests fail (`AssertionError: False != True` at `:444`), as nothing is copied in.
  - **To fix:** refusing the Do may be right, as it fails closed. But say that the records' directory itself changed, not another bundle's record, and do not say that the root could not be checked. Add subtests with the directory already there, and one with a sizer pass before the builder.

## Smaller points, no action needed for this round

- `docs/04-do.md:1161` says without exception that a bundle whose driver was killed "reads `HELD`, not `BUILT` or `COMPLETE`". If the builder also removes its own record before the kill, the bundle reads `COMPLETE` (reproduced). `docs/05-check.md:691` states this limit for gate rows only. One sentence in 04 would cover it.
- `template/src/pdca_harness/flow.py:3627` is not in this diff, but a refused Do now reaches it with `HELD`. It ends the run with `issue_7 [HELD] — resume with pdca flow 7 once this run has ended (it still holds this bundle)`. The record outlives the run, so that command only exits 1. This is follow-up issue material.
- `template/tests/test_unfinished_gate_run.py:1184` changes an existing assertion (`[]` to `[self._record()]`) that the brief does not list. The change follows from success criterion (b). The brief wants it named in build-notes, which I cannot see.

## Attempted and not refuted

- **Red to green:** reproduced. The new test file on the pre-fix tree gives 72 failures, all `AssertionError`, with no load errors. On the patched tree all 45 tests pass, and so do the 243 tests of the five touched suites. The tests run the real CLI in a child process and really SIGKILL it.
- **SIGKILL with something planted or changed:** the bundle reads `HELD` for a full forged set, the close marker alone, a forged `notes.json` or `sizing.json`, a removed brief, a lower-case `summary.md`, a FIFO, an empty `gate-logs/`, and a removed lock file.
- **SIGKILL with nothing that counts:** an unowned file or a mode-only change reads `PLANNED`, as the brief asks.
- **Refused Do:** the hold also stands after the builder wipes the records' directory, replaces it with a link, shuts it beside an entry over the caps, or makes the bundle unlistable.
- **Judged clean, record stuck, no directory there before:** the lines are right for a normal build and a failed builder. Making the directory writable again lets the next run go on, and a later brief edit is named without saying that the driver died.
- **Resuming:** a `pdca flow` killed in an iterated bundle's Do completes on the next run and leaves no record. `status` and `size` in another shell do not get a live unconfined Do refused.

<!-- pdca:leaf-complete -->

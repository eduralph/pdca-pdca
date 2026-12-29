# Advisory code review: issue 1287 (unfinished-beat-holds-the-bundle)

Two lenses: bugs this diff introduces, and reuse or simplification. I grounded every finding on the patched tree at `$PDCA_TARGET`. The gate evidence agrees with what I read: C4 is red before the fix and green after it, and T3 ran 4470 tests OK.

I checked these and found them sound:
- The lock is the same everywhere. `unfinished._lock_shared` uses `flock(LOCK_SH)`, and `worktree._lock_file` uses `flock(LOCK_EX)`, so the two kinds of lock really exclude each other.
- The record is written atomically (`_save` uses mkstemp, fsync, then replace).
- `open_window` rolls back what it wrote when it fails part-way (`unfinished.py:371-375`).
- The batch sign-off filters out bundles it could not record before `_put_back_all` indexes `windows[...]` (`flow.py:4521-4524`).
- `unfinished_named` reads every id before it removes any record (`flow.py:3917-3919`), so a held id leaves the others untouched.
- The Do window stays open across builder retries: `before_retry` does not close it. Every exit path of `_do_build_launch` reaches `hold.judged()`.

Findings:

- NEEDS-HUMAN [human] — `template/src/pdca_harness/unfinished.py:106-124` (`_mark` / `_bare`) drops permission bits, and `Window.close` uses that comparison (`unfinished.py:297`, through `_compare` at `:139`) to decide whether the record goes after a refused or cleaned-up window. The live comparisons count the bits on purpose (`do_safety._content`, `do_safety.py:217-218`, #920: a `chmod` alone changes what a reader gets). Take a row or builder whose only change is a mode the put-back could not restore (`hold.lost`). The refusing run says it "could NOT be put back", yet the record is removed and every later process reads the bundle as its files say. That works against brief Success (d), "seen but not put back → a later process reads HELD". The brief's Case "Compared by content and kind" seems to choose this, so a human has to say which rule wins. One option is to keep the bits in the record and leave them out only for `found()` after a crash.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/do_safety.py:1057-1061`, `gates.py:1285-1288` and `gates.py:1305` throw away the bool that `Window.close()` returns and call `unfinished.settle(d)` to find out whether the record went. `flow._put_back_all` (`flow.py:200`) uses the return value. When only the unlink failed, `settle` → `stop_line` judges the record from scratch. Two things go wrong:
  - On the copy-in path (`close(judged=True)`), the driver's own copied-in `patch.diff` and the rest are reported as "appeared".
  - The text says "the driver died before it could check what that left", which is false: the driver is alive and judged the files.
  
  The bundle still ends up held, so this fails closed. But the operator is told the wrong cause, and the copy-in case names legitimate output as planted. Use `close()`'s result and give the true line ("judged clean, but the record could not be removed: delete it"). That would also make the three windows consistent with the sign-off one.
- `template/src/pdca_harness/unfinished.py:459-460`: when the record changed while it was read (`again`), `settle` calls itself with no limit. If a record keeps being rewritten (for example by an orphaned process), the result is a `RecursionError` out of the first-write guard of every command. `_judge` caps the same race at `_READ_AGAIN`. Use a loop with the same cap, then return the "could not be removed" line. Low likelihood; [impl] if it is picked up.
- `template/src/pdca_harness/leaves.py:5340-5347`: other bundles' records are left in `_siblings_changed`, as the comment says. So when another lane or shell opens or settles any window during an unconfined Do, that Do is now refused, and the line names `.unfinished-beats` as if it were a changed bundle. The design accepts this class of false positive for concurrent writers (`leaves.py:4953-4954`, `_SIBLINGS_SERIAL`). The only new problem is the wording: the line could say "a record of another bundle's beat" instead of grouping it as a bundle. Cosmetic, so I am not raising it as NEEDS-HUMAN.
- Simplification: several call sites call `stop_line(d)` and then `settle(d)`, but `settle` calls `stop_line` itself first (`unfinished.py:437`). Two examples are `split.accept` (`split.py:896` then `:915`) and `run_gates` (`gates.py:243`) followed by `open_window`'s own `settle` (`unfinished.py:343`). Each extra call costs one more record lookup, and a full compare when a record is present. That is harmless, but where the earlier check adds no ordering guarantee, it could be dropped. Not a defect.

Everything else in the code (cli, merge, revert, record, waves, driver, cleanup, publish, and the state and hold readers) looks clean on both lenses.

<!-- pdca:leaf-complete -->

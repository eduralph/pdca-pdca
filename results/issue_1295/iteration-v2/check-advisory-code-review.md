# Advisory code review: issue_1295 (unfinished Do/sizer window)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is on `$PDCA_TARGET` (the patched tree). I checked the gate evidence: C4 is red on the unfixed tree (72 assertion failures in `test_unfinished_do.py`) and green with the fix. T3 passes 4599 tests.

## Findings

- NEEDS-HUMAN [impl] — The sizer window is not closed on every exit path. The builder's version is. `template/src/pdca_harness/do_safety.py:1121-1126` (`_after_builder_line`) wraps the audit, scrub and `hold.settle` in `try/finally: hold.judged()`, so its window closes however the clean-up ends. `leaves._after_sizer` does not: `launch.window.close()` runs only at `template/src/pdca_harness/leaves.py:3012`. That is after `_sizer_audit`, `_scrub_planted` and `hold.settle` (`leaves.py:3003-3005`). If any of those raises, the `Window` stays open in memory with its exclusive lock held. The call at `leaves.py:2690` has no handler. The `stopped=True` path at `leaves.py:2686-2688` swallows the error. The record stays on disk, so the bundle fails closed once the process exits. Inside a long `pdca flow` process, though, `found()` treats the bundle as a live window and therefore not held, until the `Window` is garbage-collected. In that time, what the sizer left can read as evidence to later beats of the same run. This breaks the rubric's "a gate, a guard or a state check fails closed". It is also out of step with the builder's own symmetry. Suggested fix: close the window in a `finally` around that block, as `_after_builder_line` does, and add a test that makes `_sizer_audit` raise.

- `template/src/pdca_harness/do_safety.py:605-611` / `template/src/pdca_harness/unfinished.py:625-646`: a latent trap, not a bug today. `Window.close` caches its answer ("a second call answers as the first did"), so `_Hold.judged(copied)` silently ignores `copied` if anything called `judged()` before it. Today the only call that passes `copied` (`do_safety.py:1084`) is reached only when no earlier `judged()` ran on that path, so the behaviour is correct. A later edit that adds a `judged()` earlier in `_bring_in` (or calls `_planted_line` before copy-in) would make the record keep `patch.diff` and `build-notes.md` in the comparison. That would bring back the carry-forward defect, where Do's copied-in files were named as findings. An assertion or a docstring note on `judged` would make this explicit. Advisory only, not a request for this round.

- `template/src/pdca_harness/unfinished.py:592-610` (`_put`): the fallback writes the record in place through the handle the run kept open, instead of replacing the file in one step. A kill partway through leaves an unreadable record, which holds the bundle. The docstring says so, and it fails closed, so this is not a defect. `with r.own or open(...)` closes `r.own`, and `_release` (`unfinished.py:733-740`) closes it again. That is harmless because `close()` is idempotent, and `_put` runs at most once per record because `close()` clears `self._open`. Noted so it is not raised again.

## Checked and clean

- **Every exit of the builder window is closed:** each refusal in `_bring_in` (`do_safety.py:1037-1093`), `_RetryHalt` (`leaves.py:5928-5934`), the builder `OSError` and `BaseException` paths, and a `_bring_in` that raises something other than a refusal. That last case goes through `_clean_after_builder` and then the `finally` in `_after_builder_line`.
- **Retries:** a retry stays in the first attempt's window, because the check before a retry (`hold.before_retry`) does not close it.
- **Copy-in backups:** files moved aside by copy-in are named `.pdca-copy-in-*`, which `_audited`/`_covers` never compare, so judging before they are deleted (`do_safety.py:1084-1088`) does not hold the bundle by mistake.
- **#1038 handling in `hold.Run.name` / `_siblings_changed` / `_siblings_said`:** a record whose name does not say which bundle it belongs to falls back to naming the whole root (fail-closed). Exempting the Do's own record matches the brief's case (e).
- **No duplicated helper:** `ways_out` is the former `_ways_out` made public and reused, and `_words` covers each window's wording in one place rather than copies per window.

No other correctness, reuse or efficiency findings in this diff.

<!-- pdca:leaf-complete -->

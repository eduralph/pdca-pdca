# Advisory code review: issue_1295 (unfinished Do / sizer windows)

Lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Every line cited is from the patched tree at `$PDCA_TARGET`.

**Verdict: the patch is clean on both lenses. I found no correctness defect that needs fixing.** All the gates passed (C4 red then green, T3 4591 tests OK, host-CI docs). The bullets below are small notes. None of them is NEEDS-HUMAN.

## What I checked and found sound

- **The builder window is closed on every exit after it opens.** It opens last, inside the launch `try` (`template/src/pdca_harness/leaves.py:5796-5799`). Every later exit reaches `_Hold.judged` (`template/src/pdca_harness/do_safety.py:605-612`):
  - `_bring_in`'s refusals (`do_safety.py:1036`, `do_safety.py:1039`, `do_safety.py:1049`, `do_safety.py:1059`, `do_safety.py:1074`) and its success path (`do_safety.py:1083`).
  - `_after_builder_line`'s `finally` (`do_safety.py:1119-1125`), which covers `_clean_after_builder` on raise, interrupt or failure.
  - The `_RetryHalt` fallback (`leaves.py:5918`).

  `Window.close` caches its answer (`template/src/pdca_harness/unfinished.py:597-619`), so the repeated `judged()` calls (for example in `_planted_line`, `do_safety.py:769`, after the `finally`) stay consistent.
- **The sizer window is closed before its verdict can be read.** `_after_sizer` closes it on both the clean path and the finding path (`leaves.py:3012`). On the clean path, a record that stays refuses the builder (`leaves.py:3016-3019`), and `stays` is bound on every path that reaches `leaves.py:3106`.
- **Copy-in is left out correctly.** `judged(copied)` → `Window.close(left_out=…)` → `_without` (`unfinished.py:547-552`, `unfinished.py:610`) adds only names the driver itself renamed in and read back. A record that stays is rewritten with them left out (`_keep`, `unfinished.py:634-650`), as the docstring says.
- **Record ownership is read correctly.** `unfinished.whose` (`unfinished.py:360-368`) agrees with `_stem` and `own_entries` (`unfinished.py:352-357`). A name that does not say which bundle it belongs to (a basename cut short at 100 characters) gives `None`. `hold.Run.name` then names the root, which fails closed (`template/src/pdca_harness/hold.py:302-312`).
- **`_words` cannot raise.** `_small_file` never raises, and every `_load` failure is a `ValueError` (`unfinished.py:920-928`).

## Notes (advisory, not NEEDS-HUMAN)

- `template/src/pdca_harness/hold.py:166`, `hold.py:309-311`, `hold.py:415`, `hold.py:438`: `_recorded` is one set per bundle key for the whole run, not per Do that named it.
  - **Example:** unconfined Do A names only bundle K's record, then Do B names K itself. `discard` takes K out of `_recorded`, so A's stop line (`_stop_line`, `hold.py:531`) says "named K as changed", and K's hold line drops the record wording.
  - **Effect:** the wording is wrong in that case, but the hold or stop is still correct. It only happens with two unconfined Dos in parallel lanes, which `_SIBLINGS_SERIAL` already advises against.
  - **Severity:** P3, a wording nit.
- `template/src/pdca_harness/leaves.py:5410`: in `unfinished.RECORD_DIR in (p.name, p.parent.name)`, the `p.name` arm can never match. `_siblings_changed` drops the directory entry itself and only returns record files (`leaves.py:5401-5404`). Testing `p.parent.name == unfinished.RECORD_DIR` alone is enough. This is a simplification only.
- `template/src/pdca_harness/driver.py:48`: one `advance` judges the record twice: once in `state.state` → `hold.held` → `found`, then again in `stop_line` → `found`. Each judgement digests the covered entries. That is negligible once per beat, so this is an observation, not a request.
- `template/tests/test_unfinished_gate_run.py:1183-1184`: an existing assertion changes from `[]` to `[self._record()]`, because a killed sizer now leaves its own clean record. The change is correct for the new behaviour. But this file is not in the brief's *Existing tests this changes* list, so criterion (g) needs it listed in `build-notes.md` with its Case. I can't see `build-notes.md`, so the reviewer leaf should confirm it is there.

<!-- pdca:leaf-complete -->

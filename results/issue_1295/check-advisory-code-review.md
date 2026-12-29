# Advisory code review: issue_1295 (iteration 3)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every path:line below is on the patched target at `$PDCA_TARGET`. I found no P1 or P2 defects. The three iteration-2 carry-forward items look fixed:

- **The records directory alone changing is no longer called another bundle's record.** `leaves._records_changed` handles it, and `hold.Run.name` adds the bare directory to the stop line only, holding no other bundle.
- **The blind walk does not trip over that directory.** In `_sibling_walk`, `names` starts empty, so a closed `blind` directory cannot leave it unbound.
- **The sizer window closes in a `finally`.** In `_after_sizer` it closes inside `_opened_to_owner`, around the audit, scrub and settle.

I also checked the close order: `_Hold.judged` / `Window.close` give the same answer on every later call. So the `_planted_line`, `_after_builder_line` and retry-halt paths each settle the record once, and `hold.judged(copied)` (`template/src/pdca_harness/do_safety.py:1084`) is reached only on the path where nothing judged it earlier. I found nothing to fix there.

Findings (all low severity / P3, advisory):

- P3 — `template/src/pdca_harness/hold.py:311-316`: some files look like a beat's but name no bundle. Examples: a leftover `.writing-*` from a `_save` killed part-way, or a builder-made `x-<12 hex>.json`. `unfinished.whose` returns `None` for these, so they arrive as a root naming (`_everyone` / `_ROOT`). A `pdca flow` run then holds every bundle with the `NOT_CHECKED` text, and the stop line says the Do "could not check the bundle root". That is the same misstatement iteration 2 was rejected for in the directory-only case, now on a rarer path. The behaviour fails closed, so this is a wording issue only: `_stop_line` / `_hold_line` could say "a record there names no bundle". `leaves._records_changed` (`template/src/pdca_harness/leaves.py:5430-5432`) classes these files as beats on purpose: a `.writing-` name maps to `.unfinished-beats/.json` and gets in only through `how == "made"`. Worth a follow-up issue rather than another round.
- P3 (reuse) — `template/src/pdca_harness/driver.py:48`, `template/src/pdca_harness/do_safety.py:792`, `template/src/pdca_harness/leaves.py:3582`: the patch calls the private `state._state(d)` from three other modules to get the state the files alone give, without the hold. A small public accessor in `state.py` would make that dependency explicit. `driver.advance` also judges the record twice on the `HELD` path: once in `state.state` (through `hold.held`), then again in `unfinished.stop_line`. That only costs anything for a held bundle, so it is not worth changing for speed alone.
- P3 (robustness note) — `template/src/pdca_harness/unfinished.py:616`: `with r.own or open(...)` closes the handle `_take` stored in `_Record.own`. A second `_put` on the same record would raise `ValueError` (I/O on a closed file), not `OSError`. That would get past the `except OSError` in `_drop` / `_keep` and break `close()`'s "Raises no Exception" promise. It cannot happen today, because `close()` runs once and `_release` empties `_open`. Using `contextlib.nullcontext(r.own)` for the stored handle, and leaving the closing to `_release`, would rule it out for good.

Apart from these three P3 notes, the diff is clean on both lenses. I did not find an IMPLEMENTATION defect that needs another Do round, and nothing here needs a human decision.

<!-- pdca:leaf-complete -->

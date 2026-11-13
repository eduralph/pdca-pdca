# Advisory code review — issue_893 (round 4)

Lens: bugs this patch introduces, plus reuse / simplification / efficiency. All `path:line` refs are on the patched tree at `$PDCA_TARGET`.

## Correctness

I found no new correctness bug. What I checked:

- Both attempts start clean. On a conflict, `_merge` resets the tree itself (`template/src/pdca_harness/integrate.py:2159-2178`). The removal path and the failed-check path call `_reset_line` (`integrate.py:1839-1889`). So the found-line passes always start at `start_ref`.
- Moving from the refreshed attempt to the found-line attempt (`integrate.py:902-922`) reads the refreshed tip before the reset and checks it out again only when the refreshed attempt stands. `on.off` and `run.off` are compared as the brief says (the found line wins only when the refreshed line leaves off a bundle the found line takes).
- Only the attempt that stands writes to the caller's `skipped`/`holds`. The thrown-away attempt records into its own dicts (`integrate.py:897`, `:913`, `:923-925`).
- `_Kept.stopped` is pushed on the per-target `ExitStack` (`integrate.py:736`, `:880`). So it only covers that target's fold, and it never swallows the exception.
- Every `print` reachable from the bundle passes in `integrate.py` now goes through `_say`. In `merged.py`, `merged_head` is the only reporter reached from the passes (`integrate.py:1695`, `:2113`). `is_merged`/`merged_into` (`merged.py:77`, `:118`, `:125`) still print directly, but nothing under `fold` calls them, so the round-3 duplicate-line finding is closed.
- `refreshed` is keyed `(repo_spec, base)` (`integrate.py:1004`), the same key as `folded`/`tgt` in `_carry_finished` (`template/src/pdca_harness/flow.py:1892`, `:1961`).
- Gates: C4 is red before the fix and green after. T3 ran 2977 tests and passed.

## Reuse / simplification / efficiency (minor, no action required)

- `template/src/pdca_harness/integrate.py:390-412` with `template/src/pdca_harness/merged.py:146`: there are two context variables (`_SAID` and `merged.SAY`) that do the same job: hold stderr lines back while an attempt runs. `_said_into` always sets both together. `_say` could read `merged.SAY` (or `merged` could expose one shared helper), which would drop one context variable and the pairing logic. This is cosmetic.
- `integrate.py:1855-1874` (`_refresh_line`) repeats the merge → `_undone_paths` → `_reset_line` sequence from `_take_in_base` (`integrate.py:1805-1831`). Only the messages differ. `_last_changed` (`integrate.py:1927-1930`) also repeats the cut-point and first-parent `skip` setup from `_undone_paths` (`integrate.py:2083-2091`). One small helper returning `(since, skip)` would keep the #623 cut-point logic in one place, so a later change (child-2 touches exactly this guard) can't update one copy and miss the other. Not a bug today.
- `integrate.py:835`: the pass now fills `conflicting` even when `clashes is None` (the old `clashes is not None` guard was dropped). This has no effect, because `conflicting` is only read under `clashes is not None` (`integrate.py:939-940`). It does a little unneeded bookkeeping for callers without `clashes`.
- `integrate.py:902-913`: when a bundle is left off on both lines (case iv-b), the fold still re-runs every bundle pass on the found line just to compare. That doubles the merge work on each re-run while such a bundle stays skipped. The brief accepts this cost (two attempts, one push), so this is a note, not a request.

No NEEDS-HUMAN items: the diff is clean on the correctness lens, and the cleanups above are optional.

<!-- pdca:leaf-complete -->

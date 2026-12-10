# Advisory code review — issue #893 (round 5)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency.
Advisory only; nothing here gates.

## The three round-4 fixes: checked, no defect found

- `template/src/pdca_harness/integrate.py:909-911` — `kept.said = []` now runs only after the found-line `checkout -B <line> <start_ref>` succeeds. If that checkout fails, the `IntegrationError` leaves `kept.said` holding the refreshed attempt's lines, and `_Kept.stopped` (`integrate.py:449-455`, pushed on `scope` at :880) prints them. `test_a_fold_that_stops_leaving_the_refreshed_line_says_what_it_heard` covers this: it injects the checkout failure and asserts the host-failure line prints exactly once.
- `template/src/pdca_harness/integrate.py:996-1001` — the "refresh dropped" warning now prints only after a successful push. A refused push (:987-995) raises before it, so `stopped` prints the warning with "stops on an error and pushes nothing". `kept.lines()` already ran at :926, so `heard` stops the lines from printing twice. The idle path (:977-980) warns before its `continue` and never reaches the push, which is correct. `test_a_refused_push_after_a_dropped_refresh_says_the_fold_stops` pins this on the (ii) conflict fixture, and also checks that origin's tip stays at `old`.
- `template/src/pdca_harness/integrate.py:1879-1885` — when `whose` is empty and every owner's commits were read (`unread` is empty), the warning says the path came from `origin/main` and that deleting the line loses no bundle's work. When an owner could not be read, the warning keeps the revert steps. The docs paragraph (`docs/07-crosscutting.md`, "Known limits of the refresh") now covers delete/rename/revert and says every later refresh is dropped until #894 moves the cut point. Both branches are tested: `test_a_file_the_base_added_then_deleted_is_said_to_come_from_the_base` and `test_a_path_whose_bundle_the_host_cannot_name_keeps_the_revert_steps`.

## Correctness lens

I found no new correctness bug in this round's diff. Things I traced and found sound:

- The `_Passes` split (`integrate.py:779-862`) keeps the old loop's behaviour for non-refresh callers. `passes(start_ref, skipped, holds)` writes straight into the caller's dicts, as the old inline loop did.
- `conflicting` is now recorded even when `clashes is None` (:835-836). It is only read under `clashes is not None` (:939-940) or by `_left_off`, so nothing changes for the wave folds.
- `_merge` resets the tree on any failure (`integrate.py:2190`), and `_reset_tree` raises `IntegrationTreeError` if that reset fails (:2672-2677). So the conflict and no-path branches of `_refresh_line` leave HEAD at `start_ref` before the passes run, without needing their own `_reset_line`.
- `refreshed` is keyed `(repo_spec, base)` (:1005), the same key as `folded_this_run`, so `tgt in refreshed` at `flow.py:1966` matches.
- The dry-run plan line (`integrate.py:719-721` in the patch) is guarded by `refreshed is not None and start != "fresh"`. Only the carry passes `refreshed=set()` (`flow.py:1898`), so wave dry-runs print nothing new.

## Reuse / simplification lens (minor, no action needed this round)

- `template/src/pdca_harness/integrate.py:1936-1940` — `_last_changed` repeats the cut-point and `skip` setup that `_undone_paths` does at `integrate.py:2094-2103` (`_cut_point`, `since`, then the base's first-parent `rev-list` joined with `chain`). A small helper that returns `(cut, since, skip)` would let both share it. Optional: it is about six lines, and the sign-off asked to keep the patch small.
- `template/src/pdca_harness/integrate.py:875-926` — the two-attempt block is dense: about 50 lines, with `on`, `on_said`, `on_tip`, `kept.said` swaps and three `checkout -B` sites. The sign-off asked to keep the design, so I am not proposing a restructure. It is the part a later change is most likely to break. The tests that pin each branch (`test_a_fold_that_stops_*`, `test_a_gone_branch_is_reported_once_*`, (iv)/(iv-b)/(iv-c)) are what protect it.

No NEEDS-HUMAN items from this lens. The diff is clean on both lenses, apart from the two optional notes above.

<!-- pdca:leaf-complete -->

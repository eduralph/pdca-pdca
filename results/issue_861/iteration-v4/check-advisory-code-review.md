# Advisory code review — issue 861 (squash-recovery-names-every-line), iteration 4

Lens: correctness bugs the patch adds, plus reuse / simplification / efficiency. Line numbers are on the patched target (`$PDCA_TARGET`).

**Result: I found no correctness bug in this diff.** None of the items below need a human. All are optional cleanups or notes.

What I checked and found sound:
- The shared `Reissue` record is created once per run (`template/src/pdca_harness/flow.py:3398`) and reaches all three message sites: the carry (`flow.py:1975`), `_runnable` (`flow.py:793`) and `_gone_branch` (`template/src/pdca_harness/integrate.py:1475`). So the round-1 split between `asked` and `run_batch` is gone for the drive path.
- The carry now records every target's left-out ids before it prints its first line. It does this with a judge pass and then a fold/print pass (`flow.py:2015-2023`). No variable from the first loop leaks into the second: `base_ref` and `partners` are reset per target.
- `_gone_branch` records its ids before it raises (`integrate.py:1475-1483`). Every caller I traced prints that message: the carry fold's `skipped` feeds `why`, then the print at `flow.py:2083`; the in-run fold's stop prints at `flow.py:3645`; base holds print through `_announce_base_holds` (`flow.py:3524`, `:3533`). So the record never claims advice that was not printed.
- `_on_a_line_next` (`flow.py:1226`) errs toward yes, never no. Any edge from D to a bundle of the re-run counts. That covers the transitive seams `_closure_members` finds through in-batch bundles, and the reverse `Conflicts with` from round 1. A missing or unreadable brief returns True, which fixes the round-2 docstring/code mismatch.
- The round-2 "wait" case is covered. `reissue_batches` (`integrate.py:1556`) yields both the name-none and name-all batches. The test `test_a_wait_offered_before_the_drop_is_a_re_run_whose_line_is_named_too` follows the wait choice.
- The round-3 coverage gap is closed. `test_a_base_hold_after_the_carry_names_the_line_without_both` and `test_a_base_hold_that_asks_for_no_drop_names_the_line_it_changes` exercise the `reissue=` passed into `build_bundle_base`. `test_the_carrys_own_fold_names_the_line_without_every_id_too` exercises the carry's own fold.
- Leg (c) (`test_an_id_to_name_past_a_drop_the_carry_asks_for_names_that_line`) asserts COMPLETE as well as "not built without the merge". So it cannot pass just because D stayed held.

Advisory notes (optional, no action needed to accept):

- `template/src/pdca_harness/flow.py:930` and `:945`: `_runnable` builds the one-vs-many wording ("another line" / "other lines", "it is" / "they are", joined with " and ") twice inline. `Reissue.delete_step` builds it a third time (`template/src/pdca_harness/integrate.py:1719`). A small shared helper that formats "delete X [and Y] on origin if it is/they are there" would shorten the ~70-line block `_runnable` grew (`flow.py:898-967`) and keep the three sites' wording from drifting apart. Simplification only, no behaviour change.
- `template/src/pdca_harness/flow.py:1254`: `_on_a_line_next` re-reads every other bundle's brief on each call. It is called once per re-run line per held bundle. With batch sizes in the tens this costs nothing, so leave it. A per-run cache of `brief.conflicts_with` would only matter if batches grow large.
- `template/src/pdca_harness/integrate.py:1475-1483`: `_gone_branch` now has a side effect (it writes to the run's shared `Reissue`) before it raises. That is correct today because every caller prints the error (see above). The function's docstring says so, but none of its callers do. A future caller that catches `IntegrationError` from `fold` / `build_bundle_base` and drops it silently would make later lines name a re-run no printed line asked for. A one-line comment at the `except` sites, or a test that pins "every caught stop is printed", would guard against that. Not a bug in this diff.
- `template/tests/test_stack_squash_merge.py` (`_every_step`, patch hunk at `:1845+`): the helper reads the advice back from stderr with regexes. If a later wording change breaks the `delete …` or `drop … from …'s brief` patterns, the helper quietly does fewer steps. The outcome tests mostly use `_assert_built_with`, which requires COMPLETE plus the merge, so they would then fail loudly rather than pass by accident. That is good enough. No change needed.

<!-- pdca:leaf-complete -->

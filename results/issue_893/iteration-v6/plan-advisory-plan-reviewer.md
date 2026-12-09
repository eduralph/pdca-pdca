Bash was unavailable in this run (`apply-seccomp: write /proc/self/setgroups ... Permission denied`). This review used Read, Grep and Glob only, so no test was executed. Every "fails" below comes from reading the code.

- NEEDS-HUMAN — **The brief's test blast radius is wrong: at least eight more tests in another file pin the behaviour it changes.** The criterion says "**Two existing tests change**", and Do and the C4 gate will trust that. `template/tests/test_stack_squash_merge.py` drives the same shape: an earlier run's line, then a squash-merge moves `main`, then a re-run carries onto the line, and a clean refresh puts the merge on the line.
  - **Explicit negative pins:** `test_the_drop_alone_leaves_d_on_the_older_line` asserts `seen["issue_D"] == (line, tip)` and `assertFalse(_ancestor(oid, tip))` (:1318-1331). `test_the_drop_alone_past_that_line_leaves_d_on_it` asserts `assertFalse(_ancestor(oid, seen["issue_D"][1]))` (:1586). Both are commented "Pinned so that the docs' sentence on it stays true".
  - **Delete-step and tip-text pins:** `_assert_older_line_is_named` (:1272-1284, used by 3 tests at :1286-1293) expects `{line} at {tip[:12]}, does not have the merge of issue_P`, and :1295-1301, :1303-1309 and :1589-1606 expect the delete step for `line`. That text comes from `stale` (`flow.py:907-914`, filled at :871), which is empty once the refreshed tip has the merge, so the delete step for that line goes away.
  - **Revision needed:** list these tests in the criterion and decide what each becomes. An enumeration from an actual run on a patched tree would be better than this reading.

- NEEDS-HUMAN — **Hidden second behaviour change: the #626 squash-merge hold and its docs change too, and the brief does not scope them.** The brief treats the refresh as a #655 fix and rewrites only the hold at `flow.py:933-942` and the docs at `docs/07-crosscutting.md:806-813` and :949-958. The same refresh also changes the "drop the edge" path:
  - `flow.py:904-914` says "A re-run that finds the line on origin may continue it and build {d.name} without that merge".
  - `integrate.py:1491-1499` (`DROP_PREREQ`) says "with the edge gone nothing checks that line for the merge".
  - `docs/07-crosscutting.md:837-839` and :930-936 say "a re-run that still finds it builds the dependent there without the merge".
  - After a kept refresh, those outcomes hold only when the refresh is dropped or no carry runs. The `flow.py:767-772` docstring and the header of `test_flow_merged_prereq_on_line.py:11-14` go stale as well.
  - **Revision needed:** either put these in scope, or say explicitly that they stay and why they remain true. An `Out of scope` list that doesn't mention #626 leaves Do to decide this alone.

- NEEDS-HUMAN — **A kept refresh can make a green carry red with no way back, and the hold gives the wrong step.** Cases (6) and leg (v) keep the refreshed line after a red re-gate, because `_fold_lines` re-gates after the push (`flow.py:1369-1381`). This conflicts with the brief's own promise that "nothing the carry does today for a case the refresh does not touch changes".
  - **New failure:** if `main` is red, or the merge breaks semantically, every carried id and its dependents are held, including E-style dependents that build today.
  - **Misleading advice:** the hold uses hint `open` (`flow.py:1936`), which renders as "get {name}'s PR open with its branch on origin ... then re-issue" (`flow.py:1451-1452`). The PR is already open, and nothing names the base merge as a possible cause.
  - **Re-issue doesn't help:** the line is append-only, so re-issuing finds the base already in (vi) and goes red again until the base is fixed or the line is deleted.
  - **Revision needed:** make this an explicit decision with a falsifiable message, for example requiring (v) to name the refresh and give a step that works. Otherwise list it under Known limits.

- NEEDS-HUMAN — **The "drop on any skip" rule blames the refresh for skips it didn't cause.** Scope and case (4) drop the refresh if "any bundle of `clean` was skipped on the refreshed line", with a warning that it is "the bundle left off". The fold also skips for reasons unrelated to the base: a gone branch whose PR isn't merged (`integrate.py:1440-1444`), or a branch that conflicts with the line as found.
  - **Consequence:** with `clean = [W, X]` and X failing on both lines, every re-run drops the refresh and warns falsely. D, which depends only on W and P, stays held by #655. The hold's advice, "update the conflicting PR's branch from {base}", may not apply, and that leaves line deletion, the hand step this brief set out to remove.
  - **Coverage gap:** leg (iv) covers only a bundle that merges as found, so nothing tests this case.
  - **Revision needed:** decide whether a bundle that also skips on the found line should cost the refresh, and add a leg either way. Word the warning so it doesn't claim the refresh caused the skip.

- NEEDS-HUMAN — **"Redo the bundle merges" under-specifies a fold that keeps per-attempt state, and only part of that state is tested.** `integrate.fold` fills the caller's `skipped`, `holds`, `clashes` and `carried` in place (:678, :669-696, :727, :748). It also keeps `dropped`, `failed`, `work` and `conflicting` locally (:626-630), and its #672 restart goes back to `start_ref` (:701).
  - **Wrong without a reset:** a redo that doesn't clear this state reports phantom holds from the abandoned attempt, or never retries a dropped bundle.
  - **Silent loss:** with `start_ref` left as the found line, a #672 restart inside the refreshed attempt loses the base merge without the one warning the brief requires.
  - **Must be preserved:** `read` has to survive the redo, because #633 requires each tip to be read once.
  - **Coverage gap:** leg (iv) has one skipped bundle and no #672 hold.
  - **Revision needed:** state what resets and what survives, and add a leg where a skip on the refreshed line also triggers a #672 hold, asserting it matches the found-line result.

- NEEDS-HUMAN — **Several line citations don't match the target source, although the brief requires Do to mirror them.** In `template/src/pdca_harness/integrate.py`:

  | What | Brief cites | Actual |
  |---|---|---|
  | Continue check | :592-601 | :598-607 |
  | Fresh start | :602-603 | :608-609 |
  | Checkout | :602-608 | :608-616 |
  | `owners` | :613-618 | :621-624 |
  | `_in_line` call | :1551 | :1550 |
  | `_merge` call | :1553-1554 | :1554-1555 |

  - Lines :592-597 are the lock error and the worktree preparation, and `owners` sits *after* the checkout. The refresh's call to `_undone_paths` needs `owners`, so the ordering matters: the new step must come after :624, not directly after the checkout as "Order inside the fold" reads.
  - The other citations I checked do match (`integrate.py:737-746`, `flow.py:933-942`, `flow.py:1913-1916`, `test_integrate_stack_bases.py:126` and :463).
  - **Revision needed:** re-pin these against the branch tip.

- NEEDS-HUMAN — **The tracker record and the dependency declarations could not be checked, so the human must judge the thread.** This sandbox holds only `brief.md`: there is no `notes.json`, `sources/` or `dependency-state.json`. As a result:
  - The problem statement is unchecked against the thread for #654, #655 and #646, and I cannot say whether a load-bearing comment was ignored.
  - "Prior-art check ... see the parent brief" points at a document I can't see.
  - `Conflicts with: 782, 843, 844, 740`, sibling 894, and the claim that PR #648's Known limits are superseded are all unverified.
  - `eduralph/pdca-harness @ main` is also unconfirmed: the target's `.git` points to a worktree outside the allowed roots, and `README.md` doesn't contain that slug.
  - The brief also says to "ignore the stale round-3 copy" of the test file in the bundle root. That file isn't in the target (no `template/tests/test_flow_continued_line_refresh*`) or in this sandbox, so someone should confirm it can't be picked up by Do or the gate.

**What held up when attacked:**
- **Root cause:** the code confirms it. The carry continues from the line as found (`integrate.py:598-616`), and only the bundles are merged onto it.
- **Later runs:** `foreign_commit` tolerates a refresh merge, because `--no-merges ... --not base_ref` excludes both the merge and the base's commits (`integrate.py:286-287`).
- **Criterion:** legs (i)-(viii) are concrete and can be checked by a gate, apart from the coverage gaps above.
- **Leg (iii):** it matches how `_undone_paths` judges a revert.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->

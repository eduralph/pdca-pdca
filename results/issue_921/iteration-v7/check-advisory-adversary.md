# Adversarial review: issue #921, iteration 7

Scope: the two fixes the iteration-6 sign-off asked for. (1) A failed round PR-head check becomes a HUMAN row and stops auto-iterate. (2) The gate reads (`for_gate`, `rebuild_for_gate`) refuse a live round whose target cannot be resolved. All `path:line` cites are against `$PDCA_TARGET`.

## The evidence

- Could not refute it. The C4 red leg reverts the whole production change (`gate-logs/C4-verify.log:16-17`, almost every test red), so on its own it says nothing about the iteration-7 fixes. I re-ran each fix in a scratch copy. I undid only the `stops_rebuilds` hunks (`template/src/pdca_harness/assemble.py:812-814` and the `eligible` change in `autoiterate.py`) and the two new `_refuse_round_in_place(d, _NO_TARGET)` calls (`template/src/pdca_harness/worktree.py:294`, `:681`). The four new tests then go red for the right reasons:
  - The moved-head and deleted-head tests get 3 round builds instead of 1 (`template/tests/test_merge_remark_round_open.py:702-723`).
  - Both gate reads fail with `WorktreeError not raised` (`template/tests/test_merge_remark_round_open.py:1638-1644`).
  - With the patch, all of them pass.

  The tests drive production code (`flow.flow_ids`, `gates.run_gates_dry`, `worktree.for_gate`, `assemble.collect_needs_human`), not a copy. Their negative asserts match the real text: `"size backstop"` is the prefix of `size_signal.SIZE_ITEM_PREFIX` (`template/src/pdca_harness/size_signal.py:520`).

## The fix

- NEEDS-HUMAN [impl] — Fix (2) brings back the defect fix (1) closed, for the "PR head unreadable" family of failures.
  - **The path.** `_refuse_round_in_place` (`template/src/pdca_harness/worktree.py:681`, `:294`) raises `WorktreeError`. `gates.run` turns that into one synthetic row, `C4 Verification (worktree mismatch)`, with `element="C4"` and no `stops_rebuilds` (`template/src/pdca_harness/gates.py:378-384`). `assemble.py:812` tags that row IMPL, so `autoiterate.eligible` (`template/src/pdca_harness/flow.py:350`) rebuilds. No rebuild can fix it: `worktree.ensure` refuses the same round at `template/src/pdca_harness/worktree.py:414`, so Do fails closed on every pass.
  - **Probe.** Scratch copy, the test file's own fixture, `auto_iterate` on, `max_auto_iters = 3`. After the round's Do, `repo_checkouts["org/repo"]` is pointed at a missing path. Result:
    - `flow: issue_50 — auto-iterate 1/3: rebuilding for 1 implementation-level finding(s)`
    - the round's build is archived to `iteration-v2/` and `auto-iterate.json` is written
    - P is left PLANNED with no `patch.diff`, followed by `build/check failed (WorktreeError: …)` on each later pass

    The human never gets the round's SUMMARY, so they never get the "discontinue it" way out.
  - **Second trigger, same result.** A record with an unusable `pinned_head` makes `_target` return `<no usable pinned_head in remark-round.json>` (`template/src/pdca_harness/worktree.py:138`). `rebuild_for_gate`'s reset then fails (`:310`), and the same IMPL row fires auto-iterate. The HUMAN "names no usable pinned_head" branch of `head_check` (`template/src/pdca_harness/remark_round.py:645-647`) can no longer be reached from `gates.run`, because `for_gate` raises first.
  - **Fix.** When `remark_round.live(bundle)`, mark the synthetic row at `gates.py:378-384` `stops_rebuilds` (or give the round refusals their own HUMAN row). Add a test with auto-iterate on where the target goes missing after the round's Do.
  - **Severity: low.** The checkout has to disappear, or the record go bad, between the round's Do and its Check.
- Note, not tagged: the head-check row takes the C4 row's own `gating` (`template/src/pdca_harness/gates.py:576-579`). If an instance sets its C4 row to `gating = false`, a moved PR head becomes a non-gating fail. `_failed_gating_items` skips it (`template/src/pdca_harness/assemble.py:817`), so it never reaches §6 and never stops auto-iterate. The shipped template keeps C4 gating (`template/pdca.toml.jinja:1051-1053`), so this is an instance choice, not a defect in this diff.

## The verdict

- The `check-gates.json` C4 claim ("red without the fix, green with it") is true but coarse, because it reverts the whole feature. My per-fix re-run backs it up for both iteration-7 items, so I don't count it as unwarranted.
- Things I tried that did not break the fix:
  - **Truncation.** `path_line` is cut at 400 characters (`gates.py:578`). The moved-head line is about 240 characters with SHA-256 commits, so the way out still shows.
  - **Flaky re-run.** The confirm re-run cannot turn a failed head check into a flaky pass, because the head check returns before the confirm step at `gates.py:619`.
  - **Deferral.** The moved-head row cannot be deferred to the ledger while the loop goes on: `flow.py:350-365` stops before `write_decision`.
  - **Ordinary bundles.** They keep their in-place fallback. `_refuse_round_in_place` raises only when `remark_round.live`, and the "ordinary" subtest (`test_merge_remark_round_open.py:1635-1637`) checks this.
  - **Docs.** They no longer say only the size backstop stops the loop (`docs/07-crosscutting.md:519` now says three things do).
<!-- pdca:leaf-complete -->

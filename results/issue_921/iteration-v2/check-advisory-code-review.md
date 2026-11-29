# Advisory code review — issue #921 (remark round, stage 1)

Scope: correctness bugs this diff adds, and reuse / simplification. Line numbers are on the patched target at `$PDCA_TARGET`.

I found no blocking correctness bug. The four defects the last attempt was sent back for are fixed in this diff:

- The empty-delta release: `_merge_one` now refuses a live round before the no-fix return (`template/src/pdca_harness/merge.py:791-796`). `merged.is_merged` and `merged.merged_into` no longer treat an empty delta on a live round as a no-fix close (`merged.py:708-709`, `:736`). Test `test_e_a_round_that_changed_nothing_keeps_p_unmerged_and_q_unbuilt` covers it.
- Quoted non-ASCII paths: `_changed_files` now uses `waves.diff_files`, which undoes Git's C-quoting (`remark_round.py:524-535`).
- The rollback: it now snapshots `brief.md` and the record (`remark_round.py:291-293`), runs the pre-archive steps inside the `try` (`:299-305`), catches `BaseException`, puts files back, then re-raises an interrupt (`:327-337`). An append that fails part-way is cut back with `truncate` (`:371-373`).
- T4 on an empty delta: reply checks run before the no-fix return (`cli.py:1273-1280`).

Remaining findings, all minor:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:2637` (`_round_notice`) tells the builder to read "the brief's last '## Remark round N — carry-forward' block". On a round signed `iterated-to-Plan`, the ordinary iterate-plan archives `brief.md` along with that block (brief: "the brief, with the carry-forward, is archived"). The round record stays live, but the re-planned brief no longer lists the threads, and the record has no thread bodies. The rebuilt round can then miss which threads to answer and how many `remark-responses.json` entries it needs, so every thread is declined and T4 fails on empty replies. Fix: build the notice's thread list from `remark-round.json` (`_this_round`) instead of pointing at the brief, or re-append the block after an iterate-plan. No test covers a round signed `iterated-to-Plan`.
- `template/src/pdca_harness/remark_round.py:524-535` — the `addressed` verdict now depends on `waves.diff_files`. Its own docstring (`waves.py:485-488`) calls it a "best-effort heuristic … advisory, never a hard gate". It parses a plain header with the greedy `^diff --git a/(.+) b/(.+)$` (`waves.py:405`). I ran it on a file named `x b/y.py`: it returned `{'y.py', 'x b/y.py b/x'}`. That file can never be `addressed`, and a thread on `y.py` could be wrongly marked addressed. This is rare and only advisory today, but #923 will post these verdicts. A more exact reader would use the `+++ b/` / `--- a/` lines, or `git apply --numstat -z` against the delta.
- `template/src/pdca_harness/flow.py:3553-3554` — the round's re-drive takes `min(allowance, budget - spent)` passes. If the pool is spent, the result is 0 or negative and `_drive_wave` runs no pass. The round is then open (record written, P PLANNED) but never built, and the stop line says round N "is PLANNED". The path fails safe (held, exit non-zero), but the line doesn't say the pass pool ran out. I don't think a non-final wave can reach this unless split adoption has used up the pool. Not tested.
- Reuse: `remark_round._git` (`remark_round.py:184`) is the same helper as `drift._git` (`drift.py:26`). `remark_round._checkout` (`:207-214`) repeats the target resolution in `worktree._target`. A lazy import would avoid the cycle. Cosmetic.
- Efficiency: `gates._run_one` calls `remark_round.head_check` once per base-verifying row (`gates.py:536-537`), and each call runs a `git fetch`. In practice there is one such row (C4), so the cost is small.

Gate evidence: the C4 log shows the new suite red before the fix (25 failures, 5 errors of 33) and green after. The T3 log shows the root and driver suites green. T4 is deferred to publish, as designed.

<!-- pdca:leaf-complete -->

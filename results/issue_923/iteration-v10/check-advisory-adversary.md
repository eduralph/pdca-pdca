# Adversarial review — issue 923, iteration 10

I tried to break this round's three fixes and the gate evidence behind them. I could not break the fixes. I found one design gap that the brief's own wording allows, and a few guards that no test pins.

## What I tried and could not break

- **The red→green evidence.** `gate-logs/C4-verify.log` shows all 63 tests in `test_merge_remark_round_resolve.py` failing with the production hunks reverted (89 subtest failures). They fail on assertions, not import errors. All 63 pass with the fix. I re-ran the file on a copy of the patched tree: 63/63 OK. T3 (`gate-logs/T3-suite.log`): 3142 tests OK, 2 skipped. C5, T2 and host-ci logs match their rows. T4 is deferred, not passed, so the row claims nothing. I found no claim in `check-gates.json` that its log does not back.
- **This round's fixes, one planted bug at a time** (on a copy, run against the three remark-round suites):
  - `remark_round.py:196`: made `end_of` ignore the base → `test_q_a_merge_into_another_base_does_not_end_the_round [a whole entry for another base]` goes red.
  - `merged.py:125`: dropped the dependent-base check → `test_q_an_ended_round_counts_only_for_a_dependent_on_its_base` goes red.
  - `merge.py:1342`: put back the truthiness test `where.get("on")` → `test_u_a_thread_the_host_shows_on_a_pr_with_an_empty_url_is_never_answered` goes red.
  - `publish.py:738`: dropped the no-change hash write → both `test_n_*` legs go red. The queued no-change retry now runs on the hash the publisher writes, not a hash the test seeds.
  - `publish.py:915`: dropped the push-path hash write → 10 failures.
- **Other guards, also caught by a test:**
  - any `resolved:` status counted as done (`merge.py:1186`);
  - a CLOSED PR let through the reply step (`merge.py:1281`);
  - the pre-wave `pushed` forced to False (`flow.py:1916`);
  - an empty `patch.diff` taken as a no-fix close for a round bundle (`merge.py:1774`);
  - `takes()` needing OPEN only (`flow.py:2013-2014`);
  - `counts_into` skipped in `_round_end` (`merge.py:1582`).
- **Loops and exit codes.** The `again` loops in `_merge_rounds` (`flow.py:1874-1924`) are bounded by `open_round`'s cap and pass checks. `NOT_ENDED`/`REPLY_STOPPED` (2/3) clash with no other `_merge_one` return; `_refuse` and every other refusal return 1. The run's `"round"` hold is filtered by `ended()` at `flow.py:3950` and in `round_holds()` (`flow.py:4273-4279`).

## Findings

- NEEDS-HUMAN [human] — **A person's comment in a declined thread, or in one already recorded `resolved:<sha>`, never holds the merge.** The comment read and the person's-comment hold run only for threads the step will act on (`merge.py:1329-1358`). A `declined` thread gets no read (`merge.py:1363-1369`), and neither does a `resolved:<sha>` one (`merge.py:1186-1188`). I ran a probe on the real fixture: leg (g), but with alice's comment ("please do NOT merge this yet", a `User`) placed in T2, which the round declines, under the criterion's `"bot-review"` host rule. Result: rc 0, T1 `resolved:<sha>`, T2 `declined`, P merged once after the round, Q built, and "alice" appears nowhere in the run's output. #922's round trigger looks only at a thread's first comment (`remark_round.py:532`, `_bot_thread`), so her comment is not seen there either. Before this patch a human merged the PR and would have seen it. Now the harness merges with no one reading it. The build follows the brief's wording (C's "Reading the thread" covers only addressed and `replied:` threads). But it goes against C's own principle, "A person's word in a bot thread is the human's". A human should decide whether the reply step should also read declined and already-resolved threads for a person's comment before it merges. That costs one paged read per such thread.
- NEEDS-HUMAN [impl] — **Three guards no test pins.** The production code is right in all three. A planted bug in each left all 141 tests in the three remark-round suites green:
  - `merged.py:320-321` (`marked_for_merge`). Planted bug: an unreadable `patch.diff` (EACCES, or a directory) read as empty. Effect: a no-change round bundle with an unreadable `patch.diff` would count as marked, and the pre-wave walk would take it and merge it (`takes()` skips `has_patch` for a round bundle, `flow.py:2008`). That breaks E's fail-closed rule.
  - `merged.py:129` (`merged_into`). Planted bug: `not in_round and` dropped. Effect: an ended no-change round of P on `org/a @ main` would release a dependent that targets `org/b @ main`, with no PR read and no `counts_into` repo check.
  - `merge.py:1267-1268`. Planted bug: a default host instead of the "names no host" refusal. This is a row of the brief's Cases table ("a URL with no host → refused, nothing posted") with no test.

  Each needs one small test. No production change.
- Minor, no action needed: the `cat-file` check after the `refs/pull/<n>/head` fetch (`merge.py:1454-1457`) is not pinned either. Removing it changes only the message. `_contains` (`merge.py:453-455`) still fails closed on a missing object, so the round is not ended either way.

Verdict: I could not refute the fix against the brief as written. The one finding with real weight is the design gap above, which is the human's to rule on.

<!-- pdca:leaf-complete -->

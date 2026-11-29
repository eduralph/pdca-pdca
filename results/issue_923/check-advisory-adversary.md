# Adversarial review — issue 923, iteration 11

**Result:** I tried to refute this round's two production fixes and the three new guard tests, and could not. When I undo each one by itself in a scratch copy of `$PDCA_TARGET`, its own test goes red, for the right reason. One leftover case of the same kind as iterations 8–10 is listed below for the human, plus a note on the size limit.

The tools were there (Python 3.14.4, git 2.53.0), so every result below comes from a real run. None of it is a guess.

## The evidence

- The C4 red leg is real: all 66 test methods in `template/tests/test_merge_remark_round_resolve.py` fail before the fix (`gate-logs/C4-verify.log`). But that red comes from reverting the whole feature (the "not available yet" stop line), so by itself it says nothing about this round's fixes. I filled that gap with the targeted mutations below. The tests drive `flow.flow_ids` / `merge._merge_one` from the production package, not a copy (C5 holds).

## Refutation attempts (none succeeded)

- `template/src/pdca_harness/remark_round.py:202-206` (`end_of` now ties an `ended` entry to the PR both records name). I changed it to accept any pair of PRs. `test_u_records_that_name_two_prs_post_nothing_and_merge_nothing` (test file `:2016-2041`) then fails at `:2031`, with Q built. So the test pins the fix through the real flow.
- `template/src/pdca_harness/merge.py:1295` (`str()` around the status on the queued path). With `str()` removed, `test_l_re_runs_wait_for_a_queued_merge_and_end_the_round_once_it_lands` fails with `TypeError: cannot use 'list' as a set element`. So it is pinned. I also checked every other reader of a thread's status for the same crash. `_judge` (`merge.py:1172-1192`) uses `==` and tuple membership, `exhausted` (`remark_round.py:484-485`) wraps the status in `str()`, and `declined_open` (`remark_round.py:515-516`) checks `isinstance` first. None of them crashes on a list or dict status.
- `template/src/pdca_harness/merged.py:320-321`: when I read an unreadable `patch.diff` as an empty file, both subtests of `test_e_a_patch_diff_that_cannot_be_read_is_no_empty_no_change_delta` fail.
- `template/src/pdca_harness/merged.py:129`: when I drop `not in_round`, `test_q_an_ended_no_change_round_counts_only_in_its_own_repo` fails.
- `template/src/pdca_harness/merge.py:1267-1268`: when I drop the no-host refusal, `test_b_a_pr_url_with_no_host_is_refused_with_nothing_posted` fails.
- I also tried three checks no carry-forward item named: the end write-back check (`merge.py:1601`), the date check (`remark_round.py:241-244`) and the empty-reply check (`merge.py:1175`). Breaking any one of them turns a test red.
- I looked for a normal path (no hand edit) where the new PR check in `end_of` would block a real end forever, and found none. publish, revert and cleanup all refuse a round bundle. The only `publish.json` writes in `_merge_one` (`merge.py:1835-1839`, `:1893-1895`) never touch `pr_url`.

## Findings

- NEEDS-HUMAN [human] — Readers trust the head named in a persisted `ended` entry (`template/src/pdca_harness/merged.py:121-150` and `:75-94`, through `remark_round.py:182-216`). **Concrete case, run in scratch:** P's round 1 is published with round commit C. I then add by hand a complete `ended` entry `{"round": 1, "head": <pinned_head>, "base": "main", "date": today}`. Both records name PR 50, and the host shows PR 50 MERGED into `main` at `pinned_head`, which does not hold C. `flow.flow_ids([Q])` builds Q and exits 0 with no holds. The result is the same if the entry names C but the host's merged head is `pinned_head`. No reader compares `end["head"]` with the host's `headRefOid`, or checks again that it holds the round commit. This needs a hand edit: D writes the head from the host only after the proof (`merge.py:1592-1608`), and a merged PR's head cannot move. Iterations 8, 9 and 10 fixed the same kind of case (an incomplete entry, the wrong base, two PRs), each one a hand-built `ended` entry a reader trusted. So this is the one field left. The human should rule either way. One option: rule that a whole `ended` entry on the right base and the right PR is trusted for its head, which ends this series of findings. The other: have `merged_into` / `is_merged` compare `end["head"]` with the host's `headRefOid` (`merged.merged_head`, `merged.py:171`). This is a scope decision, and the size limit below may decide it.
- NEEDS-HUMAN [human] — Size: by my count, the production hunks of `patch.diff` (`template/src/`, diff bytes including context lines) come to 149,555 bytes. That is up from 148,945 at iteration 10, against the 150 KB stop rule. My counting method may differ from yours. If it matches, any further production fix (including the one above) crosses the limit, so the next step is a sign-off decision, not another iterate-do.

## The reviewer's claims

- `check-gates.json` C4 "red without the fix, green with it" is true. On its own it is weak evidence for this round's changes, because the red leg reverts the whole feature. The targeted mutations above back it up. C5 "1 added driver-suite test(s) import the production package" is true. T3 ran 3145 tests, OK (2 skipped).
- I found no claim the evidence does not support.
<!-- pdca:leaf-complete -->

# Adversarial review — issue 923, iteration 9

**Verdict: I could not refute the fix.** The red→green proof holds, and the iteration-8 fixes are real and covered by tests. I found one gap in the scope the human set for iteration-8 item 2, one small crash on unlikely input, and one item for the live-trial checklist.

## What I tried and could not break

- **The red→green proof.** `gate-logs/C4-verify.log`: green is 61/61 OK. With the production change reverted, all 61 tests in `test_merge_remark_round_resolve.py` fail (I compared the test list against the FAIL names in the red leg: every one appears). No test passes for free. I re-ran the file on a scratch copy of `$PDCA_TARGET`: 61 tests, OK.
- **Planted bugs (mutation tests).** I disabled one guard at a time in a scratch copy. All 12 turned at least one test red:
  - thread-to-PR binding `merge.py:1055`;
  - `ended` date check `remark_round.py:201-215`;
  - exact suffix `merge.py:1064` (`endswith` changed to `in`);
  - `merge_requested` kept beside `ended` `merge.py:1606`;
  - thread-id sort `remark_round.py:256`;
  - end read-back check `merge.py:1600`;
  - the pin under `"required"` `merge.py:2036`;
  - the `pr_url` agreement check `merge.py:1122`;
  - the base equals target check `merge.py:1577`;
  - the account-kind match `merge.py:1065-1066`;
  - the per-round hash `merged.py:318`;
  - head must be a sha `merge.py:1091`.
- **Production path.** The stub answers the per-thread read with the PR that really owns the thread (`test_merge_remark_round_resolve.py:387-389`), so leg (u) for a thread on another PR runs the real `_thread_state`, not a copy of it. The pre-wave step does not run under the stub publisher (`flow.py:3611`), so a dry run cannot reach the live reply step that way. Only `flow.py` calls `merge_wave` / `_merge_one`, so return codes 2 and 3 are not misread anywhere else.

## Findings

- NEEDS-HUMAN [human] — `remark_round.py:182-189` (`end_entry`), `merged.py:121-139` (`merged_into`): the fix for iteration-8 item 2 checks only the **shape** of the `ended` entry. A whole hand-written entry that lies about the base still releases Q. No reader compares the entry's `base` with the bundle's target (`publish._resolve_target`) or with the host's `baseRefName`: `merged_into` reads only `state` = MERGED and the publish record's base.
  - Concrete case (run on a scratch copy): the test's own entry at `test_merge_remark_round_resolve.py:1418-1419`, `{"round": 1, "head": <merged head>, "base": "main", "date": TODAY}`, with no field removed, written after P merged into `release`. Then `flow_ids([Q])` returns rc 0 with Q built and `holds == {}`. That is the iteration-8 outcome (Q built from `main` while P's round merged into `release`), with only the missing date added.
  - The sign-off scoped the fix to "not complete and readable", and the merge step itself never writes a wrong base, so only a hand edit gets here. Whether readers should also check `end["base"]` against the target is a scope call. That check is cheap, and the brief's invariant says the run "never infers … from its own record alone".
- NEEDS-HUMAN [impl] — `merge.py:1342` with `:1370-1371`: the binding check tests `where.get("on")` for truth, not for presence. If the host returns `pullRequest.url` as `""`, `_thread_state` returns `{"on": ""}` (`:1052-1056`, `""` is a `str` and differs from `pr_url`). The check at `:1342` passes, and the loop then raises `KeyError: 'resolved'` at `:1371`.
  - I confirmed this by wrapping `merge._ask` to blank that field. `_merge_wave(P)` raised `KeyError 'resolved'`.
  - At a wave boundary `merge_wave` is not run through `_isolate`, so this is a traceback, not a fail-closed stop with a line. If an earlier addressed thread sorts first, it has already been replied to and resolved before the crash.
  - The input is unlikely. The fix is one line: `if "on" in where:`.
- NEEDS-HUMAN [human] — `merge.py:872` (`_THREAD_COMMENTS_QUERY` reads `body author { __typename login }` only): add this to the decision-8 live-trial checklist, next to the existing "reply while the `gh` account has a pending review" item. If `addPullRequestReviewThreadReply` lands in the viewer's pending review, the de-dup read, which runs as the viewer, would also count that unpublished reply as ours. A re-run would then never post it publicly, and the thread would be resolved and P merged. Reading the comment's `state` and counting only a SUBMITTED reply would close this, if the trial shows pending replies happen. This can't be checked offline, so I'm not counting it as a refutation.
- Note (no action needed): `merge.py:1041-1043` checks "gone" before the binding check at `:1055`. A record thread id that is on another PR and that the host answers NOT_FOUND for is recorded `resolved-elsewhere` once P's own thread list does not list it. Nothing is posted, so the iteration-8 rule (host proof before any mutation) holds. It only matters for a hand-corrupted record.

## Where the reviewer might have rationalized

- `check-gates.json` C4 "red without the fix, green with it": confirmed (61/61 red), not overstated.
- C5 "added test exercises production": confirmed. The stub models the host, and every guard I disabled was caught.
- I have no reviewer verdict text to check beyond the gate rows. The one claim I would push back on is any reading of iteration-8 item 2 as "an `ended` entry can no longer release Q wrongly". It can, if the entry is well-formed (first finding above).
<!-- pdca:leaf-complete -->

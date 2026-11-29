# Build notes — issue 923 (iteration 6): reply on, resolve and merge a published remark round

Base: `pdca-integration/main-r779a4b382b38` @ `3abc3af` (the wave fold of #921 + #922), in the
worktree `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness.pdca-wt`). "Base" citations are
`path:line` on `3abc3af`; "now" citations are `path:line` in the patched tree. Paths are under
`template/src/pdca_harness/` unless shown.

## What I read and started from

- `brief.md`, including its iteration-5 carry-forward. The carry-forward says the design held
  and lists four local fail-open bugs and a set of missing tests, with line numbers in the
  previous attempt's patched tree. So I applied `iteration-v5/patch.diff` (it applies cleanly
  to `3abc3af`) and changed it, rather than rebuilding. To find the lines the carry-forward
  cites I read v5's `build-notes.md` and its three check files (`check-review.md`,
  `check-advisory-adversary.md`, `check-advisory-code-review.md`).
- Nothing of v4's pick-up is in the patch (v5 had already dropped it): no `merge_pending`, no
  `picks_up`, no `_picked_up`, no `"pending"` hold.
- Not done this round, as the sign-off says: keeping round 1's `pushed` / `patch_sha256`
  entries when round 2 opens (T5). `publish.json`'s `round_commits` stays the audit trail.

## The four production fixes

### 1. Thread data that cannot be read holds the merge

- `remark_round.reply_threads` (now `remark_round.py:204-231`) returns `(threads, "")` or
  `(None, why)`. It is None when: `rounds` is not a round number; `threads` is not a JSON
  object; an entry is not an object, or names no round from 1 to `rounds`; or no thread is of
  the current round. A round only opens for at least one new thread (`open_round`'s `new`
  check, now `remark_round.py:699-703`), so an empty current round is a broken record, not
  "nothing to do". v5 returned `[]` in every one of these cases, which is the bug the reviewer
  reproduced (P merged, the round ended, Q built, exit 0).
- `merge._round_replies` refuses on it (now `merge.py:1220-1225`) with nothing posted, as a
  plain stop through `_next` (no ready-mark yet). Where it sits:
  - after the MERGED branch (now `merge.py:1188-1192`): whether the PR merged with the round's
    work does not depend on the thread records, and B sends a MERGED PR to D's proof only;
  - after the `merge_requested` branch (now `merge.py:1201-1219`): that path only waits and
    posts nothing; its line now also says when the threads cannot be read;
  - before the head check and before any thread is judged, so no `gh` mutation can follow.
- The dry-run plan says it would refuse (now `merge.py:1558-1562`).
- Test: `test_threads_the_record_cannot_say_hold_p_and_q_with_nothing_posted`
  (`template/tests/test_merge_remark_round_resolve.py:1506`). The reviewer's case (`threads`
  turned into a list) runs through `flow.flow_ids`: no mutation, no `gh pr merge` for P, no
  `ended`, Q not built, exit non-zero, and the refusal names the problem. Five more record
  shapes run through `merge.merge_wave`.

### 2. An accepted merge request is recorded before the read after it

- `merge._round_end` (now `merge.py:1391-1533`). For a fresh request (`requested` and not
  `again`) it writes `merge_requested` = `{round, head, date}` first, before any read
  (`put`, now `:1425-1435`, called at `:1438`). `head` is the head the merge was pinned to,
  or under `merge_requires = "required"` the head the reply step read (`at`, now
  `merge.py:1954`; `pin` is set where the pin is added, `:1923`).
- A read that fails after a request now says the entry is recorded and that a re-run only
  waits, with no second `gh pr merge` (now `merge.py:1471-1482`). If the write itself failed,
  that line and the queued line carry the manual step (`manual`, `:1439-1442`), as leg (aa)
  asks.
- On a proven end in the same run, the `ended` write drops this run's own entry (now
  `merge.py:1525-1530`). Leg (r) asks for "no `merge_requested` entry" there. An entry an
  earlier run wrote stays beside `ended`, as D's re-run bullet says. `test_l_re_runs_…` and
  `test_n_the_rerun_…` still check that both stay after a wait across runs.
- `put` refuses to write into a record it could not read (`remark_round.read` gave `{}`).
  v5's queued branch would have replaced such a record with `{"merge_requested": …}`.
- Rejected alternative: write the entry in each not-ended branch after the reads (unreadable,
  still OPEN, merged without proof). It costs the same number of writes on the queue path,
  but it leaves the request unrecorded while the run waits (up to `merge_wait_secs`, 300 s
  by default). A run killed in that wait would leave no entry, and its re-run would take the
  ordinary path: `gh pr ready`, a second `gh pr merge`, and `_undo_ready` when that fails,
  which pulls the PR out of the queue. Writing first closes that window; the price is one
  `pop` on the same-run end.
- `remark_round.line` for a record with the entry (now `remark_round.py:317-320`) no longer
  says "has not read MERGED yet": the entry can now also sit beside a failed read or a merge
  without proof. It says the merge was requested, the round is not shown ended, and a
  merge-mode run only waits and ends the round once the host shows the merge.
- Test: `test_l_a_failed_read_after_the_merge_request_still_records_it` (`:1063`). The queue
  takes the merge and the next `gh pr view` of P fails. Then: the entry is there, no `ended`,
  no `gh pr ready --undo`, exit non-zero, Q not built. The re-run, with reads working and the
  PR still queued, makes no `gh pr merge` and no `gh pr ready` call at all (so no `--undo`).
  Once the stub lands it, the next run ends the round and builds Q.

### 3. No "remark rounds exhausted" after the reply step stops a merge

- `merge.REPLY_STOPPED = 3` (now `merge.py:174-179`) is what `_merge_one` returns when the
  reply step stops (now `merge.py:1748-1750`). `merge_wave` passes the code through unchanged
  (base `merge.py:177-183`). Only `flow` calls `merge_wave` / `_merge_one` (checked by grep),
  and nothing turns the code into a process exit code.
- `flow._merge_rounds` (now `flow.py:1827`, `:1839-1843`, `:1866-1870`) does not call
  `_round_step` / `open_round` for it. It prints one line (`_reply_stopped`, now
  `flow.py:1790-1797`): `flow: <name> — its merge was stopped by the reply step of its
  remark round N (see the merge: line above), not by review remarks, so no remark round
  opens on this stop.` and returns `("reply", "")`. At the wave boundary the run then prints
  the generic `wave k did not merge; STOPPING` (decision 4). Before wave 0 the dependents'
  note says the reply step stopped the merge (now `flow.py:2041-2043`).
- `remark_round.open_round`'s no-remarks branch (now `remark_round.py:670-678`) now gives the
  cap line only for a round whose publish is not done. Reason: the same misleading line also
  came after a merge gate stopped a published round, for example a failing check after the
  reply step: `remark rounds exhausted … threads open in its remark-round.json: none`. The
  adversary's suggested rule was to skip the cap line "when the merge stopped before reading
  remarks in a round whose publish is done"; the sign-off names the reply-step case. This
  covers both, for two lines of code. #922's case, a round whose publish is not done and is
  refused before its remarks are read, keeps its cap line
  (`test_merge_remark_round_publish.test_g`'s subTest still asserts it).
- Existing test changed: `test_merge_remark_round_publish.test_g`'s first part
  (`template/tests/test_merge_remark_round_publish.py:743-754`). It asserted the cap line
  after a reply-step stop, which the sign-off now rules out. It now asserts no cap line and
  one reply-step line.
- Tests: `test_g_a_persons_comment_inside_a_bot_thread_holds_the_pr` (`:889`), extended: no
  `remark rounds exhausted`, no line listing threads as open (`threads open in its`,
  `still open on`), one reply-step line, `STOPPING`; its re-run (the pre-wave step) does the
  same and Q's held line names the reply step.
  `test_a_merge_gate_that_stops_a_published_round_gives_no_cap_line` (`:1545`) covers the
  gate case.

### 4. A thread counts as gone only when that is shown

- `merge._still_listed` (now `merge.py:961-980`). A thread read that found nothing
  (`_gone`) is taken at its word only when `gh` exited 0 with no GraphQL error at all.
  Otherwise the PR's whole thread list is read to the end, resolved threads included
  (`_review_threads(pr_url, every=True)`, now `merge.py:647`, `:682`), and the thread is gone
  only when that list lacks its id. A list that cannot be read, or that still lists the
  thread, stops the step with nothing posted.
- `gh api` exits non-zero on any answer with GraphQL errors, so a real NOT_FOUND always takes
  the list path. That is stricter than the sign-off's minimum ("only when `gh` exited 0, or a
  re-read confirms"): an exit 0 that still carries a NOT_FOUND error is also checked against
  the list.
- `_thread_state` now takes `pr_url` (now `merge.py:996`, called at `:1264`) and checks each
  answer through `_answered` (now `merge.py:924-940`), the checks `_graphql` already made.
  This is the code review's cleanup note: the failure wording now lives in one place.
- Test: `test_i_a_thread_the_host_no_longer_has_gets_no_call_and_a_hidden_one_holds`
  (`:942`). Gone (the list no longer has T1): exit 0, no mutation, `resolved-elsewhere`, the
  round ends. NOT_FOUND while the PR still lists T1: refused, nothing posted. NOT_FOUND with
  the thread list unreadable: refused.

## The tests the sign-off asked for, each checked against its mutation

I applied each mutation to the patched tree one at a time, ran only the matching test, and
put the file back. Every test below failed under its mutation and passes without it.

| Check | Mutation | Test | Under mutation |
|---|---|---|---|
| account kind in "our reply" (`merge.py:1046-1047`) | `and kind == my_kind` → `and True` | `test_v_…` third case: viewer Bot `svc[bot]`, a User `svc` posts our suffix (`:1297`) | FAILED |
| E's per-round hash (`merged.py:318`) | `round_patch(rr) == now` → `True` | `test_e_a_round_bundle_is_marked_only_…` (`:801`): changed `patch.diff`, and no hash recorded | FAILED (both) |
| thread gone (`_gone`) | never gone | `test_i_a_thread_the_host_no_longer_has_…` (`:942`) | FAILED |
| NOT_FOUND trusted on a non-zero exit (fix 4) | `_still_listed` always "" | same test, two other cases | FAILED |
| pin-time check (now `merge.py:1915-1921`) | `if False:` | `test_a_head_rewritten_after_the_reply_step_is_never_merged` (`:1565`) | FAILED |
| `exhausted` lists `replied:<sha>` (`remark_round.py:427-428`) | drop the `replied:` clause | `test_c_the_cap_line_lists_a_replied_thread_as_still_open` (`:769`) | FAILED |
| declined-threads-still-open line (`flow.py:1785`) | `still = ""` | `test_f_rounds_left_and_no_new_thread_names_the_declined_ones_still_open` (`:868`) | FAILED |
| `_merge_way_out`'s unreadable-state line (`flow.py:1699-1700`) | `if False:` | `test_y_q_is_told_when_the_state_of_ps_pr_cannot_be_read` (`:1402`) | FAILED |
| `end_entry`'s current-round check (`remark_round.py:188`) | drop `n != _rounds(rec)` | `test_x_an_ended_entry_for_another_round_does_not_end_this_one` (`:1361`) | FAILED |
| `counts_into` in D (now `merge.py:1510-1518`) | `if False:` | `test_q_merged_into_the_target_on_a_record_that_does_not_count_there` (`:1233`) | FAILED |
| fix 1 | `reply_threads` gives `[]` for a non-object `threads` | `test_threads_the_record_cannot_say_…` (`:1506`) | FAILED |
| fix 2 | no write before the read | `test_l_a_failed_read_after_the_merge_request_still_records_it` (`:1063`) | FAILED |
| fix 3 | `REPLY_STOPPED` not handled in `_merge_rounds` | `test_g_…` (`:889`) | FAILED |
| fix 3, pre-wave note | `elif kind == "reply"` off | `test_g_…` (`:889`) | FAILED |
| fix 3, gate case | cap line for every round with no remarks | `test_a_merge_gate_that_stops_a_published_round_gives_no_cap_line` (`:1545`) | FAILED |
| round-specific not-marked line (below) | generic line | `test_e_a_round_bundle_is_marked_only_…` (`:801`) | FAILED |

How the cases are built:

- Pin-time check. The stub host now refuses a `--match-head-commit` that is not the head it
  reports, as a real host does (it applies none on gh's already-merged path). Every existing
  test still passes with that, so every pinned merge in the suite pinned the head the host
  reported. The test force-pushes P's branch back to the pre-round head at its next
  `gh pr ready`, after the reply step has posted and resolved. With the check removed the run
  asks for `gh pr merge --match-head-commit <pre-round head>`, which this stub then merges,
  and the test fails on that call. I moved the real branch instead of only the head the stub
  reports, so the stub's merge lands what a real host would land.
- `counts_into`. The host reports the PR merged into `main`, the target, with the round
  commit, but `publish.json` names `release`: no dependent would count that merge
  (`merged.merged_into`), so the round must not end. `_round_end`'s message for this case is
  now its own (now `merge.py:1510-1518`), since "merged into `main`, but its target base is
  `main`" made no sense.
- `exhausted` is called directly (`remark_round.exhausted`, a function on the base too). No
  flow path reaches it with a `replied:<sha>` thread any more: a reply-step stop no longer
  asks `open_round`, and a completed reply step leaves no `replied:` thread. The brief (C)
  still binds what it lists, so the unit test pins that.

## Other changes in this round

- `flow._merge_way_out` (now `flow.py:1713-1718`): for a round bundle that is not marked per E,
  a line naming the round's `patch_sha256` hash. The generic line says "close it, re-publish
  (`pdca publish <id>`) and merge the new PR by hand", but `pdca publish` of a live round never
  opens a new PR (`publish._publish_round`), so that advice was wrong for a round.
- `flow._merge_rounds`' pre-wave branch: dropped the `seen` set (code review: its only caller,
  `_merge_prereqs`, passes one bundle per call after its own `order` dedupe). The docstring
  says the caller passes each bundle once.
- Stub host knobs in the new test file: `view_faults` (the next N `gh pr view` reads of a PR
  fail), `not_found` (a thread read answers NOT_FOUND while the PR still lists it),
  `list_fails`, `on_ready` (a step at a PR's next `gh pr ready`), and the pin refusal above.
- `docs/07-crosscutting.md` (now `:1214-1219`, `:1227-1232`, `:1237-1242`, `:1266-1273`): the
  thread-record check, "gone" only when the PR's list lacks it, the cap line only for a round
  whose publish is not done, and `merge_requested` written as soon as `gh pr merge` exits 0.

## Refuting my own test

- **(a) Genuine red? Yes.** I ran the project's C4 gate:
  `PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh` from the instance root, under
  `timeout`. It reverts every non-test hunk with
  `git apply -R --exclude=tests/* --exclude=template/tests/*` and reruns the three test
  modules the patch touches.
  - Green leg: 61 + 17 + 46 tests OK.
  - Red leg: `test_merge_remark_round_resolve` FAILED (failures=58, errors=0; subtests count
    one by one). I compared the FAIL lines with the module's methods: all 46 methods fail, and
    every failure is an assertion, not an error. For the new tests the first failed assertion
    is the one the fix is about: statuses still `open` (no reply step), the cap line without
    T1, Q's held line without the new text, no `merge_requested`, no refusal line.
  - Verdict line: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - The re-run tests (a, l, n, o, aa, ab, y, x and the new ones built on `_published()`)
    start from the same first run before and after the fix: its reply step stops at the
    viewer read, so nothing is posted, and before the fix it stops at #922's line. Their red
    is therefore on the run under test, as the brief's Falsifiability section asks.
- **(b) Production path? Yes.** Every test drives the production code: `flow.flow_ids` with the
  real driver, worktrees, `publish.publish` and `merge._merge_one`; or `merge.merge_wave` for
  the reply-step legs, which the brief allows; or, for the cap line, the production function
  `remark_round.exhausted` itself. Git is real (a bare `origin`, a primary checkout, a `human`
  clone). Only `gh` (through `subprocess.run`) and the model leaves are stubbed.
- **(c) Fixture includes the fault? Yes.** Each case puts its fault into the stub host or the
  record: a malformed `threads` (and five other record shapes); a `gh pr view` that fails
  right after a queued merge; a person's comment, then a failing check, after the round is
  published; a thread that is gone, one the account cannot see while the PR lists it, and a
  thread list that cannot be read; a User `svc` against a Bot viewer `svc[bot]`; a changed
  `patch.diff` and a missing hash; a branch force-pushed after the reply step, with a host
  that refuses a stale pin; an `ended` entry for another round; a `publish.json` that names
  another base.

## Other runs

- Whole offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`, under `timeout`): `Ran 3125 tests … OK (skipped=2)`. That includes the 46 tests of
  the new module and every suite brief item (t) names. I ran it twice: once mid-way, and
  once on the final tree after the C4 gate; both green.
- Root template suite (`python3 -m unittest discover -s tests` at the repo root, the instance
  venv): `Ran 52 tests … OK`.
- T2 docs gate (`engine/scripts/run-docs-check.sh`): docs lint clean, 70 pages rendered,
  link audit clean.
- Commit-readiness: the target has no formatter or pre-commit config and no active git hook
  (`CONTRIBUTING.md` asks for DCO sign-off and green suites). No unused imports in the touched
  files (AST check). Lines I added stay within each file's existing maximum, except
  `merge.py`, where two lines kept from v5 are 98 characters against 97 on the base.
- `patch.diff` applies forward onto `3abc3af` (`git apply --cached --check` against the
  untouched index) and matches the worktree exactly (`git apply -R --check`).

## Notes for sign-off

- Size: `patch.diff` is about 234 KB. Added lines: about 85 KB of production code (v5: 75 KB),
  85 KB of tests (v5: 68 KB), 5 KB of docs. The size backstop will raise its §6 item again;
  decision (2) and the iteration-5 size override are the rulings on that.
- Decision 8 still stands: a live merge-queue trial is a manual step before merge mode with
  rounds is switched on for real. The offline fixture is the criterion.
- A stray file outside the worktree: `/tmp/pdca923-suite.log`, the output of one driver-suite
  run that I redirected there by mistake. It holds only test output. I did not remove it
  (cleanup is the harness's); it can be deleted.

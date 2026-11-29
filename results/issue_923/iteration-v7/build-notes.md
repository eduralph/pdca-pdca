# Build notes — issue 923 (iteration 7): reply on, resolve and merge a published remark round

Base: `pdca-integration/main-r779a4b382b38` @ `3abc3af` (the wave fold of #921 + #922), in the
worktree `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness.pdca-wt`). "Base" citations are
`path:line` on `3abc3af`; "now" citations are `path:line` in the patched tree. Paths are under
`template/src/pdca_harness/` unless shown.

## What I read and started from

- `brief.md`, with both carry-forward blocks (iterations 5 and 6). The iteration-6 sign-off
  says the design held and lists four production fixes, tests for them, and two optional
  cleanups, with line numbers in the previous attempt's patched tree. So I applied
  `iteration-v6/patch.diff` (it applies cleanly to `3abc3af`) and changed it, rather than
  rebuilding. To find the cited lines I read v6's `build-notes.md` and its three check files
  (`check-review.md`, `check-advisory-adversary.md`, `check-advisory-code-review.md`).
- Nothing of v4's pick-up is in the patch (v5 had already dropped it): no `merge_pending`, no
  `picks_up`, no `_picked_up`, no `"pending"` hold.
- Not done, as the iteration-5 sign-off said: keeping round 1's `pushed` / `patch_sha256`
  entries when round 2 opens (T5).

## The four production fixes

### 1. A thread counts as gone only on a whole, well-formed thread list (reviewer C5)

The reviewer made T1's read answer NOT_FOUND while T1 was still open, then fed three exit-0
thread lists: one with GraphQL `errors` that left T1 out, one with no `hasNextPage` that left
T1 out, one listing T1 with no id. Each was taken as "gone", so T1 was recorded
`resolved-elsewhere`, P merged, the round ended and Q built.

- `merge._review_threads(pr_url, every=True)` (now `merge.py:648`, strict check at
  `:687-692`) reads every page strictly: an answer with any GraphQL `errors` (even on exit 0),
  `nodes` that is not a list, a page whose `hasNextPage` is not a bool, or a thread with no
  string id gives None, never a list that leaves a thread out. The checks apply only with
  `every`, which only the gone check uses (`_still_listed`, now `merge.py:982`). The default
  read that #838's `_remarks_block` and #921/#922 use (base `merge.py:617-683`) is unchanged:
  making it strict would change those slices' behaviour, which this brief does not cover.
- `merge._still_listed` (now `merge.py:972-989`) no longer takes a node read that exited 0
  with no error at its word. Every NOT_FOUND / null node is checked against the whole list.
  As far as I know GitHub pairs a null node with a NOT_FOUND error (and `gh` then exits 1), so
  this should change no real path; it removes the one way "gone" could be decided without the
  list. I did not check this against a live host.
- Test: `test_i_a_thread_list_that_is_not_whole_never_shows_a_thread_gone`
  (`template/tests/test_merge_remark_round_resolve.py:1112`), the reviewer's three cases run
  through `flow.flow_ids([Q])` (P is met by the pre-wave step). Each: no mutation, no
  `gh pr merge` for P, T1 and T2 still `open`, T1 still unresolved on the host, a refusal
  naming T1 and "could not be read to the end", no `ended`, Q not built, exit non-zero. The
  stub host's new `list_shape` knob (`:177`, used at `:399-418`) gives the three answers.

### 2. A dependent's hold line for a round bundle names a step that works (adversary)

The adversary showed a dead end: Q's line said "put that patch.diff back, or merge the PR by
hand". A merge by hand never ends the round: the pre-wave walk (`flow._merge_prereqs`'
`takes`) still needs the marker, and `flow._runnable` holds Q while the round is live and not
ended. So following the advice changed nothing.

- `flow._merge_way_out` (base `flow.py:1637-1700`, now `flow.py:1648-1761`). For a round
  bundle whose publish is done and whose round has not ended (`in_round`), no line says
  "merge by hand" any more. Each says that only a merge-mode run that takes the bundle ends
  the round (`taken`, now `:1683-1684`) and names the step that lets a run take it, plus the
  dropped edge (`land`) where that also works:
  - not COMPLETE (`:1686-1689`): finish the round's cycle;
  - no `pr_url` in publish.json (`:1698-1701`): put back the URL the round record names;
  - PR closed (`:1717-1720`): reopen it, then re-run;
  - not marked (`:1725-1728`): set `merge_eligible` to true (accepting the round allowed its
    merge, decision 10);
  - brief targets another base, or no brief (`:1732-1736`): set the target back / restore it;
  - `patch.diff` unreadable (`:1742-1745`): make it readable again, naming the round's
    `patch_sha256["<n>"]` entry (`hashed`, `:1739-1740`);
  - not marked per E (`:1749-1754`): put back the `patch.diff` the round published, or, if the
    PR holds the file there now, set that entry to its sha256 by hand (the sign-off's two
    steps).
  Lines for bundles with no round are unchanged.
- Tests:
  - `test_e_a_round_bundle_is_marked_only_for_the_patch_its_round_published` (`:813`), as the
    sign-off asked, now asserts the advice text, then plays the adversary's case: P merged by
    hand at the host (`_land`), re-run → still held, same step named, no `ended`. Then it takes
    the named step (put the patch.diff back; set the hash) and re-runs: the walk takes P at
    MERGED, D proves the merge, the round ends, Q builds, exit 0.
  - `test_e_each_hold_line_of_a_round_bundle_names_a_step_that_clears_it` (`:865`): not marked,
    brief retargeted to `release`, `patch.diff` not UTF-8. Each line names its step and no
    merge by hand; taking the step lets the next run merge P, end the round and build Q.

### 3. A person's comment no longer holds P forever (adversary)

`_round_replies` stopped on a person's comment before looking at whether the thread was
resolved, so after the human answered and resolved T1 at the PR the re-run stopped the same
way, and the stop line ("resolve that, then re-run") named no step that worked.

- Now `merge.py:1309`: a person's comment stops the step only while the host shows the thread
  unresolved. A resolved thread goes on to the existing rule: no reply of ours →
  `resolved-elsewhere` (the human's resolve is the answer, as the sign-off rules); our reply
  there → `resolved:<sha>` (we, or someone, resolved it; nothing left to do). Gone threads
  have no person field.
- I treat "resolved, our reply there, a person's comment too" the same way (no call,
  `resolved:<sha>`). Holding it would be another dead end: the thread is already resolved, so
  the human has nothing left to do at the PR. It is also what a normal run does: once a thread
  is recorded `resolved:<sha>` the step never reads it again, so a comment posted after that is
  never seen either.
- The stop line (now `merge.py:1312-1318`) says the host shows the thread unresolved and
  names the step: "Answer it and resolve the thread at the PR: a re-run then records it
  resolved-elsewhere, with no call, and goes on".
- Tests:
  - `test_g_once_the_human_resolves_the_thread_at_the_pr_a_rerun_goes_on` (`:1011`): the
    sign-off's case. Alice comments in T1; the run holds P. The operator answers in T1 and
    resolves it at the host; the re-run (pre-wave) makes no mutation, records T1
    `resolved-elsewhere` and T2 `declined`, merges P once, ends the round, builds Q, exit 0.
  - `test_v_our_suffix_from_anyone_else_is_a_persons_comment` (`:1521`), "cover leg (v) the
    same way": each of its three authors (a User, a listed bot, a User `svc` against a Bot
    viewer `svc[bot]`) now also gets the resolve-at-the-host re-run: no mutation,
    `resolved-elsewhere`, P merged, round ended.
  - `test_g_a_persons_comment_beside_our_reply_holds_only_an_unresolved_thread` (`:1038`): our
    reply and alice's comment on T1. Unresolved → held, no resolve sent, T1 stays
    `replied:<sha>`. Resolved at the host → no call, `resolved:<sha>`, P merges.
  - `test_g_a_persons_comment_inside_a_bot_thread_holds_the_pr` (`:975`) now also asserts the
    step text.

### 4. The dry run judges the record as the live step does (code review)

`_round_plan` had its own copy of the thread rules and skipped the round-commit check, so a
dry run planned replies the live step would refuse.

- `merge._judge` (new, now `merge.py:1125-1166`): the one classifier both use. One entry per
  thread of the current round: `act` (an `open` addressed thread in a round that pushed a
  commit, or `replied:<sha>`), `decline` (any other `open` thread whose verdict is addressed,
  held or declined), `done` (`resolved:<sha>`, `resolved-elsewhere`, `declined`); or the first
  thread it stops on: an unknown verdict or status, or a thread it would reply on with an empty
  reply. The empty-reply check moved here from the mutation loop, so it now stops before
  anything is posted on the PR (v6 checked it only when it reached that thread's reply, after
  earlier threads may have been posted).
- `merge._round_commit(rec, pub)` (now `merge.py:1093`) takes the publish record instead of
  reading it, so `_round_replies` reads `publish.json` once (now `merge.py:1228`) and passes it
  to `_round_commit` and `_round_on_head` (the code review's second cleanup).
- `_round_replies` calls `_judge` (now `merge.py:1290-1292`).
- `_round_plan` (now `merge.py:1580-1641`) follows the live step's order from the record alone:
  `_round_commit` (leg u's disagreement), the host in the URL, the `gh pr view` line,
  `merge_requested`, `reply_threads`, `_judge`. It returns `"stop"` after one line
  `would refuse — remark round N[, thread T]: <the live step's reason> (no `gh pr merge` would
  be asked for)`; `"wait"` for a merge request (the live step only waits); `"go"` otherwise.
- `_merge_one`'s dry-run branch (base `merge.py:923-926`, now `merge.py:1774-1784`): `"stop"`
  returns `REPLY_STOPPED` with no merge line, as the live step stops (the wave's dry plan then
  stops there too, as the live wave does); `"wait"` returns 0 with no merge line, since the live
  step asks for no second merge; `"go"` prints the merge line as before. A bundle with no round
  still gets exactly today's line. I went past the brief's "returns there as today" for the
  refusal case: printing "would refuse" and then a `gh pr merge` line would contradict itself,
  and the brief already has the dry run refuse a round whose publish is not done.
- Tests:
  - `test_s_a_dry_run_refuses_where_the_live_step_refuses` (`:1443`): the sign-off's unknown
    status (`replied:<other sha>`) and disagreeing round-commit records, plus an unknown verdict
    and an empty reply. Each: non-zero, one `would refuse` line holding the reason, no `would
    post` line, no merge line, no `gh` call, no file changed, S not planned. Then the live step
    refuses with the same words and posts nothing.
  - `test_s_a_dry_run_of_a_requested_merge_plans_no_second_merge` (`:1490`): `merge_requested`
    in the record → the wait line, no merge line, no `gh` call. v6 printed the merge line here
    although the live step makes no second merge.

## A bug I made on the way, and its test

`_judge` returns `done` entries, which v6's plan list never held. The mutation loop looked
every non-decline entry up in the dict of threads it had read on the host, so a re-run that met
a `resolved:<sha>` thread raised `KeyError` (caught by `_isolate`: "merge before wave 0 failed
(KeyError: 'T1')"). None of the 46 existing tests re-ran the step over such a thread. Fixed by
skipping `done` entries (now `merge.py:1322-1323`). Test: the re-run at the end of
`test_a_merge_gate_that_stops_a_published_round_gives_no_cap_line` (`:1778`): the failing check
turns green, the re-run makes no mutation, T1 stays `resolved:<sha>`, P merges, the round ends,
Q builds, exit 0. Without the two lines that test fails with the `KeyError` line above.

## Optional cleanups

- Reuse the publish record in `_round_replies`: done (fix 4 above).
- Share the fetch-then-contains proof of `_round_on_head` and `_merged_holds`: not done. The
  part they share is the equal-sha check and the four-line `_contains` tail (now
  `merge.py:1087-1090` and `:1429-1432`). Everything else differs: where the head comes from,
  the fetch (`_fetch` + `_have` on the published ref, against `git fetch <remote>
  refs/pull/<n>/head` plus two `cat-file` checks), and the messages three tests assert on
  (`test_d`, `test_m`, `test_w`). My sketch: a helper taking a fetch callback is about 20
  lines with its docstring; it replaces about 24 lines in the two functions (equal-sha check,
  "no repo" check, checkout path, fetch result, `_contains` tail, in each) but needs about 8
  lines of call sites and a nested fetch function in `_merged_holds`. That is about 5 lines
  more, not fewer, and one "no repo" message would change. It restores no invariant, so I
  left it for the human.

## Tests checked against their mutations

Each row: I changed the patched tree as shown, ran only the named tests with the project's
runner, and put the file back. Every listed test failed under the mutation and passes without
it.

| Fix | Mutation | Tests | Result under mutation |
|---|---|---|---|
| 1 | strict list check off (`if every and (...)` → `if False and (...)`) | `test_i_a_thread_list_that_is_not_whole_…` | FAILED (3 of 3 subtests) |
| 2 | every in-round branch of `_merge_way_out` off (the generic by-hand lines come back) | both `test_e_…` hold-line tests | FAILED (5 subtests) |
| 3 | person check ignores `resolved` (v6's rule) | `test_g_once_…`, `test_g_a_persons_comment_beside_…`, `test_v_…` | FAILED (all three) |
| 3 | the stop line without the working step | `test_g_a_persons_comment_inside_…`, `test_v_…` | FAILED |
| 4 | dry-run branch ignores the plan's stop / wait (v6's behaviour) | both new `test_s_…` | FAILED |
| 4 | `_round_plan` ignores `_round_commit` and `_judge` refusals | `test_s_a_dry_run_refuses_…` | FAILED (4 of 4 subtests) |
| bug | no `done` skip in the mutation loop | `test_a_merge_gate_…` | FAILED (`KeyError: 'T1'`) |

## Refuting my own test

- **(a) Genuine red? Yes.** The project's C4 gate, run from the instance root as the driver
  runs it (`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh`, under `timeout`),
  reverts every non-test hunk (`git apply -R --exclude=tests/* --exclude=template/tests/*`)
  and reruns the three test modules the patch touches.
  - Green leg: 61 + 17 + 52 tests OK.
  - Red leg: `test_merge_remark_round_resolve` FAILED (failures=71, errors=0). All 52 methods
    are among the FAIL lines (I compared the two name sets: equal), and every failure is an
    `AssertionError` (78 across the three modules), none an import or runtime error. The test
    file uses no symbol the patch adds (checked by grep), so it loads on the red leg.
  - `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - The mutation table above shows each fix of this round has its own red, so the module's red
    is not only the old #922 stop line.
- **(b) Production path? Yes.** The tests drive `flow.flow_ids` with the real driver,
  worktrees, `publish.publish` and `merge._merge_one`, or `merge.merge_wave` (dry and live) for
  the reply-step legs, which the brief allows. Git is real (a bare `origin`, a primary
  checkout, a `human` clone). Only `gh` (through `subprocess.run`) and the model leaves are
  stubbed. The C5 production-path check passes (`PDCA-EVIDENCE: 1 added driver-suite test(s)
  import the production package 'pdca_harness'`).
- **(c) Fixture includes the fault? Yes.** Each case puts its fault in the stub host or the
  record: T1 NOT_FOUND while still unresolved on the host, with each of the three malformed
  list answers; a changed, unhashed or non-UTF-8 `patch.diff`, an unmarked publish.json, a
  brief retargeted to another base, and a PR merged by hand at the host; alice's comment in
  T1, then the operator's answer and resolve at the host; our reply plus alice's comment; a
  suffix posted by three kinds of other accounts; an unknown status, an unknown verdict, an
  empty reply and disagreeing `round_commits` in front of a dry run; `merge_requested` in front
  of a dry run; a failing check, then a green one over a thread already `resolved:<sha>`.

## Other runs

- T2 docs gate (`engine/scripts/run-docs-check.sh`): docs lint OK, 70 pages rendered, link
  audit OK.
- T3 (`engine/scripts/run-suite.sh`, under `timeout`): root suite `Ran 52 tests … OK`,
  offline driver suite `Ran 3131 tests … OK (skipped=2)`, `PDCA-EVIDENCE: root suite OK,
  driver suite OK`. That includes every suite brief item (t) names. One docstring-only
  wording change to `_judge` went in while the root suite was running; the driver suite
  started after it, so it ran the final code.
- C4 was run twice: once mid-way and once on the final `patch.diff` (the numbers above are
  from the final run; both runs gave the same counts).
- The three touched modules together: `Ran 130 tests … OK`.
- Commit-readiness: the target has no formatter, linter or pre-commit config and no active
  git hook (no `.pre-commit-config.yaml`, no ruff/flake8/black in `.github/workflows` or
  `CONTRIBUTING.md`, which asks for DCO sign-off and green suites). Every line I added is
  within its file's existing maximum length (merge.py 97, flow.py 97 of 102, remark_round.py
  96 of 100; the new test file at most 99, as `test_merge_remark_round_publish.py`). All
  changed files compile, with no unused imports (AST check).
- `patch.diff` applies forward onto `3abc3af` (`git apply --cached --check` against the
  untouched index) and matches the worktree (`git apply -R --check`).

## Notes for sign-off

- Size: `patch.diff` is about 264 KB: production hunks about 141 KB (v6: 132 KB), test hunks
  111 KB, docs 12 KB. That is under the 150 KB production limit the iteration-6 sign-off set,
  but close to it.
- Decision 8 still stands: a live merge-queue trial is a manual step before merge mode with
  rounds is switched on for real. The offline fixture is the criterion.
- The dry run now returns non-zero (and stops the dry wave plan) where the live step would
  refuse on the record alone (fix 4). That goes past the brief's "returns there as today" for
  that case only; see fix 4 for why.
- Working files I left in the worktree root, untracked and not in the patch: `.merge.py.keep`
  (a copy of merge.py used while checking a mutation), `.c4-verify.log`, `.t3-suite.log`,
  `.red-fails.txt`, `.all-tests.txt`. Cleanup is the harness's; they can be deleted.

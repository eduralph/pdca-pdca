# Build notes — issue 923 (iteration 9): reply on, resolve and merge a published remark round

Base: `pdca-integration/main-r779a4b382b38` @ `3abc3af` (the wave fold of #921 + #922), in the
worktree `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness.pdca-wt`). "Base" citations are
`path:line` on `3abc3af`; "now" citations are `path:line` in the patched tree. Paths are under
`template/src/pdca_harness/` unless shown. Test lines are in
`template/tests/test_merge_remark_round_resolve.py`.

## What I read and started from

- `brief.md`, with its four carry-forward blocks (iterations 5 to 8). The iteration-8 sign-off
  says the design held, asks for two production fixes and three groups of tests, lists three
  optional cleanups, and gives line numbers in the previous attempt's patched tree. So, as in
  rounds 6 to 8, I applied `iteration-v8/patch.diff` (it applies cleanly to `3abc3af`) and
  changed it rather than rebuilding. To find the cited lines I read v8's `build-notes.md` and
  its three check files (`check-review.md`, `check-advisory-adversary.md`,
  `check-advisory-code-review.md`).
- Baseline before any change: the v8 test module, 57 tests, OK in this environment.
- Nothing of v4's pick-up is in the patch: no `merge_pending`, no `picks_up`, no
  `_picked_up`, no `"pending"` hold.
- Not done, as the iteration-5 sign-off allowed: keeping round 1's `pushed` / `patch_sha256`
  entries when round 2 opens (T5).

## The two production fixes

### 1. Each addressed thread must be on the round's PR, shown by the host (reviewer C5)

v8 read each thread by its node id and never asked which PR it is on. With both records
naming P, a record whose addressed thread id was S's T4 got T4 replied on and resolved,
P merged, P's round ended and Q built, while P's own T1 stayed open.

- The per-thread query now asks for the thread's PR: `pullRequest { url }`
  (now `merge.py:869`, in `_THREAD_COMMENTS_QUERY`).
- `_thread_state` reads it on every page (now `merge.py:1048`), counts an answer without it
  as one of the wrong shape (now `merge.py:1052-1054`, the existing "could not be read"
  refusal), and returns `{"on": url}` without reading further when the URL is not the
  round's `pr_url` (now `merge.py:1055-1056`).
- `_round_replies` stops on it in its read loop (now `merge.py:1342-1347`), which runs over
  every thread that would get a call before the first mutation. So a thread of another PR
  stops the step with nothing posted on any thread, through `_next` (no ready-mark yet), and
  `_merge_one` returns `REPLY_STOPPED`. The line names the thread, the PR the host shows it
  on and the round's PR (the stop prefix), and says to check the record's `threads` and both
  records' `pr_url`.
- Threads that get no call (`declined`, `done`) are not read on the host, so they are not
  checked; nothing is sent for them either way.
- The compare is exact string equality, the same rule `_round_commit` uses for the two
  records' `pr_url` (now `merge.py:1122`). Both sides are the host's own form: `gh pr
  create` prints the URL the API returns, and GraphQL `pullRequest.url` is that same URL.
  Ruled out: comparing node ids (`resource(url: $pr_url) { ... on PullRequest { id } }` beside
  the thread's `pullRequest { id }`). It needs a second query per round, or a change to
  `_VIEWER_QUERY`, which brief C fixes as `viewer { login __typename }`; about 10 more lines
  for no gain while the host reports one URL form. A renamed repo (old URL in the records)
  fails closed with both URLs named. That is listed for the live trial below.
- The dry run reads nothing from the host, so it cannot check this; its plan line for each
  thread now says it must be on the PR (now `merge.py:1665-1667`).
- Test: `test_u_a_thread_the_host_shows_on_another_pr_is_never_answered` (`:2060`). From
  `_published()`, the host gets S's thread T4, and P's record has T1's entry renamed T4.
  `flow.flow_ids([Q])` meets P before wave 0. Asserted: no mutation, no `gh pr merge` for P
  or S, T4 unchanged on the host (one comment, unresolved), one stop line naming T4, S's
  URL and P's URL, "nothing was posted", the thread statuses unchanged, P OPEN, no `ended`,
  `holds[P] == "round"`, Q not built, non-zero.
- The stub host's node read now answers `pullRequest { url }` with the PR whose thread list
  holds the thread (`:387-389`).

### 2. A persisted `ended` entry counts only when it is whole (reviewer T5)

v8's `end_entry` took any entry with `round`, a sha `head` and a `base`, with no date. One
put in the record by hand that way ended the round for every reader, and Q was built from
`main` while P's round had merged into `release`.

- `remark_round._round_entry` (now `remark_round.py:201-218`) now requires every field the
  merge step writes except `base`: `round` equal to the record's `rounds`, a commit-sha
  `head`, and a `date` that is `YYYY-MM-DD` in ASCII digits (`_DATE`, now `:147`, was `\d`,
  which also takes non-ASCII digits) and a real calendar date (`datetime.date.fromisoformat`,
  `:214-217`). `end_entry` (now `:182-189`) adds a non-empty `base`, as before.
- `requested_entry` (now `:192-198`) is now `_round_entry` alone: v8 had the date check there
  only. Its behaviour is the same, plus the calendar check.
- Every reader of the `ended` entry goes through `end_entry`: `ended()` (now `:171-179`),
  `line()` (now `:328`), and the read-back in `merge._round_end` before the write (now
  `merge.py:1596-1604`). Through `ended()`: `merged.py:76`, `:122`; `merge.py:1766`;
  `flow.py:837`, `:1676`, `:1893`, `:2002`, `:3775`, `:4238`. A search for the `ended` key
  found no other reader.
- So an incomplete entry leaves the round live: the pre-wave step takes P (MERGED, round
  not ended), D reads the host again and finds the merge into `release`, and Q stays held.
  The entry is left as it was, since D proved nothing; a later proven end overwrites it.
- Test: `test_q_a_merge_into_another_base_does_not_end_the_round` (`:1387`) keeps its first
  part and gets five subtests (`:1402-1429`): no date, a date that is no calendar date
  (`2026-13-45`), no base, a head that is a branch name, no round. Each builds its own world
  (a first run whose merge lands in `release`), writes the entry by hand, runs
  `flow.flow_ids([Q])`, and asserts: the entry unchanged, no `gh pr merge` for P, one "is
  not ended" line naming `release`, `holds[P] == "round"`, Q not built, non-zero. My first
  version shared one world across the subtests; under a planted bug the first subtest built
  Q and the rest then ran on a finished Q, so I gave each its own world.
- Ruled out: also comparing a whole entry's `base` with the dependent's target in
  `merged.merged_into` (about 3 lines). Only D writes a whole entry, after it proved the
  host's base is the target and `counts_into` holds, and `merged_into` already requires
  `counts_into(publish record, repo, base)`. So for any entry D wrote the extra check never
  changes the answer; it would only catch a whole entry forged by hand. The sign-off asked
  for "complete and readable", and that is what this does.

## The tests the adversary asked for

- **Exact suffix** (`merge.py:1064`, `signed = body.endswith(suffix)`):
  `test_v_our_suffix_inside_the_viewers_own_comment_is_a_persons_comment` (`:2084`). The
  viewer itself comments in T1 with the suffix mid-text. Asserted through `flow.flow_ids([Q])`:
  no mutation, no merge, T1 unresolved, the person-hold line with the viewer's login, records
  unchanged, no `ended`, Q not built, non-zero. My first version wrapped the suffix in
  backticks, as the adversary's example did. Then the body never held the exact text
  ` (addressed in <sha>)` (space, parenthesis), and the planted bug `suffix in body` left the
  test green. The body now holds it, and the test asserts that it does and that the body does
  not end with it.
- While doing that I changed the person-hold line (now `merge.py:1351-1357`). v8 said "a
  comment on it is by X, who is neither a listed review bot nor <viewer> posting our reply",
  which reads as a contradiction when X is the viewer. It now says "a comment on it is by X
  and is neither a listed review bot's nor our reply (by <viewer>, ending in " (addressed in
  <sha>)")". `test_v_our_suffix_from_anyone_else_is_a_persons_comment` checks the new words
  (`:1579`). The docs sentence that implied the `gh` account's comments never hold
  (`docs/07-crosscutting.md`, now `:1221-1230`) now says what the code does, including the
  case where that account is itself a listed review bot (its comment that only quotes the
  suffix is then skipped as a bot's, `merge.py:1068`). The `ended` sentence is at
  `docs/07-crosscutting.md:1284-1286`.
- **`merge_requested` kept beside `ended` after a wait across runs** (`merge.py:1605`):
  `test_l_a_rerun_that_sees_the_queue_land_keeps_merge_requested_beside_ended` (`:2107`).
  The record has a whole `merge_requested`, T1 `resolved:<sha>`, T2 `declined`; the PR is
  OPEN; `merge._sleep` lands the PR on its first call. Asserted: one sleep, `ended` at the
  round commit, `merge_requested` unchanged beside it, no `gh pr merge`, no ready-undo, no
  mutation, Q built, `holds == {}`, exit 0.
- **`resolved:<other sha>` goes to the default rule**: a fifth case in
  `test_s_a_dry_run_refuses_where_the_live_step_refuses` (`:1495`), so it covers the dry run
  and the live step with the same words.
- **Thread-id order** (`remark_round.py:256`): `test_c_the_threads_are_walked_in_thread_id_order`
  (`:2140`). P has T3, T1 (both addressed, on `a.py`) and T2; the record lists them T3, T2, T1;
  the first resolve fails. Asserted: the one reply and the one resolve are T1's, T1 reads
  `replied:<sha>`, T2 and T3 stay `open`, no merge.
- `_published()` now asserts every one of P's host threads reads `open` (`:545`) instead of
  exactly T1 and T2, so it works for the three-thread world.

## Optional cleanups

- Done: one helper for "does this head hold the round's commit", `_holds` (now
  `merge.py:1081-1106`). The reply step calls it with `_fetch` + `_have` (now
  `merge.py:1314-1316`, replacing v8's `_round_on_head`), and `_merged_holds` (now
  `merge.py:1431-1460`) calls it with the `refs/pull/<n>/head` fetch. `_merged_holds` now
  takes the publish record `_round_end` already read (now `merge.py:1591`), so both of D's
  checks look at the same record. Message changes: the reply step's empty head now reads "the
  host names no head" (was "its head could not be read (`gh pr view`)"), the no-repo message
  names the head and the commit in both places, and the pull-ref fetch failure uses
  `_git_failed`'s form, still ending "the object missing is refs/pull/<n>/head". In
  `_merged_holds` the publish record's `repo` is now checked before the `/pull/<n>` parse;
  both refuse. Net: about 15 lines fewer.
- Not done: one shared preflight for `_round_replies` / `_round_plan`. Only their first two
  steps are the same (`_round_commit`, the host parse, about 8 lines each). After that the
  live step reads the host (state, MERGED, CLOSED, queued, the head) and the dry run prints
  lines. Sharing those two steps would save about 300-400 bytes but would either change the
  dry run's "nothing would be posted" to "was posted" or need a wording parameter. I left it.
  Both already share `_round_commit` and `_judge`, which hold the rules.

## Each test checked against a planted bug

`.v9-mutate.py` in the worktree root (not in the patch) changes one snippet of a production
file, runs the named test through the runner's own command (`cd template && PYTHONPATH=src
python3 -m unittest …`) under `timeout 900`, and puts the file back, checked byte for byte
against a copy. Run on the final code; every row fails on an assertion (no errors):

| Item | Planted bug | Test | Fails on |
|---|---|---|---|
| 1 | no `on != pr_url` check | `test_u_a_thread_the_host_shows_…` | a reply was posted on T4 |
| 2 | `_round_entry` with no date check (v8's rule) | `test_q_…` | 2 subtests: Q built |
| 2 | no calendar check | `test_q_…` | the `2026-13-45` subtest: Q built |
| 3 | `suffix in body` | `test_v_our_suffix_inside_…` | a resolve was sent |
| 4 | always drop `merge_requested` at the end | `test_l_a_rerun_that_sees_…` | the entry is gone |
| 5 | `resolved:<any sha>` taken as done | `test_s_a_dry_run_refuses_…` | the dry run returned 0 |
| 5 | threads walked in record order | `test_c_the_threads_…` | T3 replied first |
| 5 | threads walked in reverse id order | `test_c_the_threads_…` | T3 replied first |

## Refuting my own test

- **(a) Genuine red? Yes.** The project's C4 gate, run from the instance root as the driver
  runs it (`PDCA_BUNDLE=… PDCA_WORKTREE=… timeout 2400 ./engine/scripts/run-verify.sh`),
  reverts every non-test hunk and reruns the three touched test modules.
  - Green leg: 61 (open) + 17 (publish) + 61 (resolve) tests OK.
  - Red leg: `test_merge_remark_round_resolve` FAILED (failures=87, no errors), plus 4 and 3
    failures in the open and publish modules (their updated assertions). All 61 methods of
    the new module are among the red FAIL lines (I compared the two name sets: equal, 0
    ERROR lines). `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - The planted-bug table shows each change of this round has its own red, so the module's
    red is not only #922's old stop line.
- **(b) Production path? Yes.** The tests drive `flow.flow_ids` with the real driver,
  worktrees, `publish.publish` and `merge._merge_one`, or `merge.merge_wave` (live and dry)
  for the reply-step legs, as the brief allows. Git is real (a bare `origin`, a primary
  checkout, a `human` clone). Only `gh` (through `subprocess.run`), the model leaves and
  `merge._sleep` (the module's own seam for waits) are stubbed. The test file imports
  modules only and calls no symbol the change adds.
- **(c) Fixture includes the fault? Yes.** Each case puts its fault in the stub host or the
  record: a real thread of another PR (S's T4) named in P's record; five kinds of incomplete
  `ended` entry over a PR the host reports merged into another base; the viewer's own comment
  holding the exact suffix mid-text; a queue that lands during the re-run's own wait; a
  `resolved:` status for another commit; a record whose thread order is not id order, with a
  resolve that fails.

## Other runs

- T2 docs gate (`engine/scripts/run-docs-check.sh`), run again after the last docs edit:
  docs lint OK, 70 pages rendered, link audit OK.
- T3 (`engine/scripts/run-suite.sh`, under `timeout 3600`, on the final code; only a docs
  sentence changed after it started): root suite `Ran 52 tests … OK`, offline driver suite
  `Ran 3140 tests … OK (skipped=2)`, `PDCA-EVIDENCE: root suite OK, driver suite OK`. My
  planted-bug runs edited files for a few seconds each during T3's root-suite phase, after
  its render test had copied the tree and before the driver suite started; a planted bug can
  only turn a test red, and nothing was red.
- Item (t) on its own: the 37 `tests.test_merge*`, `tests.test_flow*` and
  `tests.test_publish*` modules (`test_merge.py`, `test_merge_review_remarks.py`,
  `test_merge_resume_stranded_prereq.py`, the three `test_merge_remark_round_*` files, and
  the flow and publish suites among them): `Ran 941 tests … OK`.
- The touched module alone: `Ran 61 tests … OK` (28 s).
- Commit-readiness: the target has no formatter, linter or pre-commit config and no active
  git hook (`core.hooksPath` unset, only `.sample` hooks). Its CI runs a DCO check
  (`.github/workflows/dco.yml`), which applies to the publish commit's `Signed-off-by:`, not
  to this patch. Every line is within its file's existing longest line, counted in
  characters: `merge.py` 97 (base 97), `remark_round.py` 100 (base 100), the test file 99 (as
  `test_merge_remark_round_publish.py`). All changed Python files compile, with no unused
  imports (AST check).
- `patch.diff` applies forward onto `3abc3af` (`git apply --cached --check` against a
  temporary index read from `3abc3af`) and is byte-identical to the worktree's diff.

## Notes for sign-off

- Size: `patch.diff` is 290,580 bytes. Production hunks (`git diff -- template/src`):
  146,969 bytes (v8 by the same count: 146,069), so +0.9 KB. The two fixes added about
  1.35 KB; the shared `_holds` took back about 0.45 KB. Under the 150 KB production limit.
- Decision 8 stands: a live merge-queue trial is a manual step before merge mode with rounds
  is turned on for real. Its checklist, with this round's additions:
  1. A reply while the `gh` account has a pending (unsubmitted) review on the PR
     (iteration 7). `addPullRequestReviewThreadReply` (`merge.py:886`) sends no
     `pullRequestReviewId`; if GitHub puts the reply into that pending review, nobody else
     sees it, yet the run records it and its own read (as the same account) finds it.
  2. A run with a GitHub App installation token, such as Actions' `GITHUB_TOKEN`
     (iteration 8): does `viewer { login __typename }` answer? If not, every published round
     stops in the reply step with nothing posted. Safe, but the feature would not work with
     that kind of token.
  3. New this round: the host's `pullRequest.url` for each addressed thread must equal the
     recorded `pr_url` string. Check on the trial host (and on a GitHub Enterprise host, if
     one is in use) that the URL `gh pr create` prints and the one GraphQL reports are the
     same form. If they differ, every round stops at its first thread, with nothing posted.
- Left as they were (code-review nits, not asked for): in a dry run, `flow._reply_stopped`
  says the reply step "stopped" the merge though nothing ran; three copies of the URL-host
  parse.
- Working files in the worktree root, untracked and not in the patch: `.v9-mutate.py`,
  `.v9-*.keep`, `.v9-index`, `.v9-index2` (temporary git indexes), `.v9-delta.diff` (v8 to
  v9 diff), `.v9-C4.log`, `.v9-T2.log`, `.v9-T3.log`, `.v9-t.log`, `.v9-t-list.txt`. Cleanup
  is the harness's; all can be deleted.

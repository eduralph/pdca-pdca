# Build notes — issue 923 (iteration 11): reply on, resolve and merge a published remark round

Target: eduralph/pdca-harness, the wave fold `pdca-integration/main-r779a4b382b38` @ `3abc3af`
(the brief's base). Every `path:line` below is in the patched tree (`3abc3af` + `patch.diff`),
under `template/src/pdca_harness/` unless a path says otherwise.

## What I read and started from

- `brief.md`, all of it, with the carry-forward blocks of iterations 5 to 10.
- `iteration-v10/patch.diff`, the previous attempt the brief names. It applied cleanly onto
  `3abc3af` in the worktree, and its test module ran green there (`Ran 63 tests … OK`, 29 s).
  The iteration-10 sign-off says the design held and asks for one fail-open fix, one crash fix
  and three tests for guards that are already right. So I changed only those places and their
  tests; everything else is v10, byte for byte.
- `iteration-v10/build-notes.md`, for how the production size was counted
  (`git diff -- template/src`) and for the live-trial checklist. I also looked at
  `iteration-v10/check-gates.md` and `size-signal.json` (the gate table and the patch size). I
  did not open v10's review, adversary or code-review files; the carry-forward text was enough.

## Fix 1 — a recorded end counts only for the PR publish.json names (reviewer C5)

The bug: `remark_round.end_of` took a whole, current-round `ended` entry on the right base as
the round's end without asking which PR it was for. With the round record's `pr_url` at PR 50
and publish.json's at PR 51 (host: 50 OPEN, 51 MERGED), `ended(P)` read true, so the pre-wave
walk did not take P, and `flow._runnable` asked `merged.merged_into`, which read publish.json's
PR 51 as MERGED and released Q. Q was built and the run exited 0 while P's round PR stayed open.

The change, one place: `end_of` (`remark_round.py:182-206`). After the base check it reads
publish.json (`publish._publish_record`, the reader the merge step uses) and returns the entry
only when the round record's `pr_url` is a non-empty string and publish.json names the same
one (`remark_round.py:202-205`). That is the same test the reply step has made since attempt 7
(`merge._round_commit`, `merge.py:1122`) and that the round's publish makes (`publish.py:699`).
Otherwise it returns `(None, why)`, and `why` names both URLs (`remark_round.py:206`). The
docstrings of `end_of` and `ended` (`remark_round.py:171-189`) say so, and so does
`remark_round.line`'s (`remark_round.py:350-352`), which prints that `why`.

Why `end_of`: it is the one reading of a round's end. `ended()` is `end_of(d)[0] is not None`
(`remark_round.py:179`), and every reader that treats a round as over goes through one or the
other: `_merge_one` (`merge.py:1767`), `merged.is_merged` (`merged.py:76`),
`merged.merged_into` (`merged.py:122`), `flow._runnable` (`flow.py:837`), `_merge_way_out`
(`flow.py:1677`, `:1683`), the pre-wave round hold (`flow.py:1897`) and `takes`
(`flow.py:2006`), the wave loop's round hold (`flow.py:3779`), the run's `"round"` hold for the
exit code (`flow.py:3950`), the terminal-skip holds (`flow.py:4242`, `:4278`), `open_round`
(`remark_round.py:719`) and `remark_round.line` (`remark_round.py:356`). So each of them now
reads a PR mismatch as "not ended", with no edit of its own. The writer is unchanged: the merge
step writes `ended` only after `_round_commit` passed in the same call (`merge.py:1258`), so an
end it writes always reads back.

What the reported world does now (the test below drives it): `ended(P)` is false, so `takes`
takes P because its PR (publish.json's, 51) reads MERGED (`flow.py:2006-2014`); `_merge_one`
goes to the reply step, and `_round_commit` refuses before any `gh` call that changes anything,
with the merge step's line naming both URLs. Nothing is posted or merged, the `ended` entry
stays as it was, P stays in the round hold, Q is held, the run exits non-zero, and
`remark_round.line(P)` says "is not ended" and names both URLs.

Rejected:

1. A check in `merged.merged_into` only (`merged.py:122`). About the same 4 lines, and it
   would stop the reported path, but `ended()` would still say yes to every other reader:
   `_merge_one` (`merge.py:1767`) would skip the reply step and `merged.is_merged`
   (`merged.py:76`, which then reads publish.json's PR) would see PR 51 MERGED and return
   "already merged" (`merge.py:1824`), and the run's `"round"` hold (`flow.py:3950`) would drop
   P. One reader of thirteen would be fixed.
2. Asking the host, inside `end_of`, whether the round's own PR merged. That is a `gh pr view`
   on every `ended()` call (a run makes dozens) inside a predicate that today reads only files.
   The host already proved the merge before the entry was written, for the PR both records
   named then; what can change later is the records, so the records are what `end_of`
   compares.

## Fix 2 — a malformed thread status on a queued retry is "not done", never a crash

The bug (reviewer T5): on the queued path of the reply step, the list of threads that are not
done tested `e.get("status") not in done`, `done` being a set. A status of `[]` raised
`TypeError: unhashable type: 'list'` before the first poll; the flow caught it as "merge before
wave 0 failed", and Q stayed held even though P would land on that poll.

The change: `merge.py:1294-1295` reads the status as `str(e.get("status"))`, with a one-line
comment. Any status that is not a string is "not done": the line names the thread, nothing is
posted on it, and the retry goes on to its wait. `str()` is how `remark_round.exhausted`
already reads a status (`remark_round.py:484`); no JSON value that is not a string turns into
`declined`, `resolved-elsewhere` or `resolved:<sha>` under `str()`.

Rejected: making `done` a tuple, which tests membership by `==` and never hashes. Same effect,
0 bytes, but nothing at the line says why, and an edit back to a set brings the crash back.

I checked the other readers of a thread's status for the same crash. All compare with `==` or
`!=`, test membership in a tuple, or use `str()`: `_judge` (`merge.py:1152-1193`), the step's
own loop (`merge.py:1361-1428`), `exhausted` (`remark_round.py:483-484`), `declined_open`
(`remark_round.py:502`) and `_this_round` (`remark_round.py:1065`). `_round_end` reads no
status.

## The docs

`docs/07-crosscutting.md:1286-1290`: an `ended` entry is not an end while `remark-round.json`
and `publish.json` name two PRs, and that line names both.

## The tests added or changed this round

All in `template/tests/test_merge_remark_round_resolve.py`:

- `test_u_records_that_name_two_prs_post_nothing_and_merge_nothing` (`:1980`), extended at
  `:2016` as the sign-off asks: after the existing first run and dry run, a whole round-1
  `ended` entry on `main` is written into P's record, and the stub host reports PR 51 MERGED at
  the round commit while PR 50 stays OPEN. A run of `[Q]` must post nothing, merge neither PR,
  leave the entry as it was, print the merge step's "disagree" line naming both URLs, keep P in
  the round hold, exit non-zero and not build Q. `remark_round.line(P)` must say "is not ended"
  and name both URLs.
- `test_l_re_runs_wait_for_a_queued_merge_and_end_the_round_once_it_lands` (`:1232`), its last
  step changed at `:1255` as the sign-off asks: T1's status is set to `[]`, the PR is still
  OPEN (queued), and the queue lands P at the retry's first poll (`merge._sleep` patched, as
  `test_l_a_rerun_that_sees_the_queue_land_keeps_merge_requested_beside_ended` does). It must
  poll once, end the round with `merge_requested` kept beside `ended`, keep T1's `[]`, name T1
  as not done on the queued line, make no `gh pr merge`, no `gh pr ready --undo` and no
  mutation, build Q, hold nothing and exit 0.
- `test_e_a_patch_diff_that_cannot_be_read_is_no_empty_no_change_delta` (new, `:2310`), the
  guard at `merged.py:320-321`. Two subtests, a directory and a file with mode 0 (that one is
  skipped when the suite runs as root, which can read it). A no-change round
  (`_no_change`, `:568`, the publisher's own `no-change` entry and hash of the empty
  patch.diff), the bot's review lifted so nothing else holds P, patch.diff made unreadable: a
  run of `[Q]` makes no merge, no ready-mark and no mutation, holds Q with one line, leaves the
  round not ended and exits non-zero. With the empty file back, the next run merges P once,
  ends the round at `pinned_head` and builds Q (so the unreadable file was the only hold).
- `test_q_an_ended_no_change_round_counts_only_in_its_own_repo` (new, `:2350`), the guard at
  `merged.py:129`. The no-change round ends on org/repo @ main through the flow and Q builds.
  Then R (65), `Depends on: 50`, targets org/b @ main, with a checkout to build in. A run of
  `[R]` must leave the entry as it was, make no merge, print the `merged:` line naming org/repo
  and org/b, hold R with one line, not build R and exit non-zero.
- `test_b_a_pr_url_with_no_host_is_refused_with_nothing_posted` (new, `:2381`), the guard at
  `merge.py:1267-1268` (the brief's Cases row "a URL with no host → refused, nothing posted").
  Both records name P's PR as `example.test/pull/50` (no scheme, so `urlsplit` finds no host),
  and the stub answers for that URL, the threads' reads included. A run of `[Q]` must make no
  `gh api graphql` call at all and no `gh pr merge`, print one refusal naming the missing host
  and "nothing was posted", keep both statuses `open`, leave the round not ended, keep P in the
  round hold, exit non-zero and not build Q.
- A `_no_change` helper (`:568`) and `import os` (`:57`, for the root check).

## Each test checked against a planted bug

On top of the full patch, one production edit at a time (a script replacing one exact string),
each undone by copying the saved file back; after each, the worktree's diff was compared with
the saved full diff (byte-identical every time):

| Run | Planted bug | Test run | Result |
|---|---|---|---|
| A | `end_of` skips the PR check (`remark_round.py:204` → `if True:`) | the two-PR test | FAILS at the new part: the run built Q (`issue_60: Do — builder writing patch.diff`), the reported bug |
| B | the set membership back (`merge.py:1295`, no `str()`) | the queued-retry test | FAILS at the new step: no poll, `merge before wave 0 failed (TypeError: cannot use 'list' as a set element (unhashable type: 'list'))`, the reported crash |
| C | every unreadable patch.diff read as an empty one (`merged.py:320-321`) | the unreadable-patch test | FAILS in both subtests: `gh pr merge` for P, and Q built |
| D | an ended round's empty patch.diff read as a close/no-fix (`merged.py:129`, `not in_round and` dropped) | the other-repo test | FAILS: R was built on org/b |
| E | no host check in the reply step (`merge.py:1267`) | the no-host test | FAILS: `gh api graphql --hostname None …` calls were made, and Q was built |

## Refuting my own test

- **(a) Genuine red? Yes.** The project's C4 gate (`engine/scripts/run-verify.sh`), run from
  the instance root with `PDCA_BUNDLE` and `PDCA_WORKTREE` set, on the final `patch.diff`:
  green leg `Ran 61 … OK`, `Ran 17 … OK`, `Ran 66 … OK` (the three changed test modules); red
  leg with the production hunks reverted `FAILED (failures=4)`, `FAILED (failures=3)`,
  `FAILED (failures=93)`, no errors; `PDCA-EVIDENCE: C4 PASS — red without the fix, green with
  it`. Each of the five new or changed tests is among the red leg's failures (six with the
  subtests). A first C4 run had 3 errors (a `KeyError` in `_no_change` on the base, which
  writes no `patch_sha256`); I changed that read to `.get()`, so the red is an assertion
  failure, as the brief asks. The last C4 run was on the final `patch.diff` (after the
  `line()` docstring edit), with the same counts. The worktree came back byte-identical to
  `patch.diff` after every run. Runs A to E show each new case goes red without its own fix
  or guard, not only without the whole patch.
- **(b) Production path? Yes.** Every new case runs `flow.flow_ids` with the real driver,
  worktrees, publish (the first one and the round's), the pre-wave step, `_merge_one`, the
  reply step, `_round_end`, `merged.marked_for_merge` / `merged_into`, `remark_round.end_of`
  and `flow._runnable`. Only the leaves (builder, reviewer, sign-off, publisher texts),
  `merge._sleep` and the `gh` host are stubbed; git is real. No test calls a symbol the patch
  adds: they read the records, the stub's calls, stderr and `remark_round.line`, which exists on
  the base.
- **(c) Fixture includes the fault? Yes.** Each fault is in the world the production code
  reads: a whole `ended` entry with publish.json naming PR 51 and the host reporting 51 MERGED;
  a `[]` status in `remark-round.json` while the host reports the PR OPEN until the poll; a
  patch.diff that is a directory or mode 0; a dependent whose brief targets org/b with a
  checkout it could build in; and a PR URL with no host that the stub host answers for.

## Other runs

- T2 docs gate (`engine/scripts/run-docs-check.sh`) on the final tree: `lint_docs: OK`, 70
  pages rendered, link audit OK.
- T3 (`engine/scripts/run-suite.sh`, under `timeout 3000`) on the final tree: root suite
  `Ran 52 tests … OK`, offline driver suite `Ran 3145 tests … OK (skipped=2)` (v10: 3142),
  `PDCA-EVIDENCE: root suite OK, driver suite OK`. That covers brief item (t): the merge, flow
  and publish suites and the three `test_merge_remark_round_*` modules. Nothing was edited
  while it ran. An earlier T3 run, before the one-line `line()` docstring edit, was green with
  the same counts.
- The three remark-round modules together: `Ran 144 tests … OK` (58 s).
- Commit-readiness: the target has no formatter, linter, pre-commit config or installed git
  hook; its CI runs the docs checks (green above) and a DCO check on the publish commit's
  `Signed-off-by:`, which this patch does not touch. `git diff --check` is clean. Every changed
  file stays within its own longest line on the v10 tree (`remark_round.py` 100, `merge.py` 97,
  the test module 99). All changed Python files parse, with no unused imports (an AST check).
- `patch.diff` applies onto `3abc3af` (`git apply --cached --check` against a scratch index
  read from `3abc3af`) and is byte-identical to the worktree's diff. The worktree holds the
  patch uncommitted on `3abc3af` (the new test file intent-to-add).

## Notes for sign-off

- Size: production hunks (`git diff -- template/src`) are 149,555 bytes, v10 148,945, so +610
  bytes: the PR check in `end_of`, the docstrings of `end_of`, `ended` and `line`, and Fix 2's
  line and comment. That is 445 bytes under the 150 KB production limit. `patch.diff` is
  307,795 bytes in all; tests 144,601 bytes of diff (the new 131,336-byte module and the two
  existing test files), docs 12,354, and v10's `template/pdca.toml.jinja` hunk (1,285,
  unchanged here, not counted as production, as v10 counted).
- Leg (l)'s test changed its last step. It used to land the PR before the re-run, so the
  pre-wave step took P at MERGED. Now the queue lands P during the retry's first poll, with
  T1's status `[]`, which is the reviewer's case. The "land, then re-run" path is still pinned
  by `test_l_a_failed_read_after_the_merge_request_still_records_it` (`:1280-1318`), and by
  both leg (n) tests.
- `_merge_way_out` for a bundle in a round whose records name two PRs: the walk takes a marked
  P (its PR reads OPEN or MERGED), and the reply step's line names both URLs. A P that is not
  marked is not taken; its dependent then gets the first of `_merge_way_out`'s own checks that
  applies (D's order, `flow.py:1679-1764`), for example the not-marked line, and the round's
  line naming both URLs only when none applies. I did not add a PR-mismatch check to
  `_merge_way_out`: the brief's D fixes that order, and the size budget is tight. If you want
  the mismatch named first, that is one more `if` after the `no PR on record` check
  (`flow.py:1701-1705`), about 300 bytes.
- The new ruling of attempt 10 (later comments in a declined or resolved thread are ignored):
  current behaviour, as the ruling says; I added no reads for those threads.
- Decision 8 stands: a live merge-queue trial is a manual step before merge mode with rounds is
  turned on for real. Its checklist, as the sign-offs have built it:
  1. A merge queue: a queued merge, the `merge_requested` wait, and the round ending once the
     queue lands the PR.
  2. A reply while the `gh` account has a pending (unsubmitted) review on the PR.
     `addPullRequestReviewThreadReply` sends no `pullRequestReviewId`; if GitHub puts the reply
     into that pending review, nobody else sees it. Also check whether the de-dup read
     (`_thread_state`) then counts that unsubmitted reply as ours; if it does, it should count
     only SUBMITTED comments.
  3. A run with a GitHub App installation token, such as Actions' `GITHUB_TOKEN`: does
     `viewer { login __typename }` answer? If not, every published round stops in the reply
     step with nothing posted. Safe, but the feature would not work with that kind of token.
  4. The host's `pullRequest.url` for each addressed thread must equal the recorded `pr_url`
     string. Check on the trial host (and on a GitHub Enterprise host, if one is in use) that
     the URL `gh pr create` prints and the one GraphQL reports have the same form. If they
     differ, every round stops at its first thread, with nothing posted.
- Working files: logs, the planting script, file backups and a scratch git index in the
  worktree's `.cache/pdca-923/`, which the target's `.gitignore` covers (`/.cache/`); nothing
  else outside the patch. Cleanup is the harness's.

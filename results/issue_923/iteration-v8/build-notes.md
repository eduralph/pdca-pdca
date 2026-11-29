# Build notes — issue 923 (iteration 8): reply on, resolve and merge a published remark round

Base: `pdca-integration/main-r779a4b382b38` @ `3abc3af` (the wave fold of #921 + #922), in the
worktree `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness.pdca-wt`). "Base" citations are
`path:line` on `3abc3af`; "now" citations are `path:line` in the patched tree. Paths are under
`template/src/pdca_harness/` unless shown.

## What I read and started from

- `brief.md`, with its three carry-forward blocks (iterations 5, 6, 7). The iteration-7 sign-off
  says the design held, asks for four small production fixes and two groups of tests, and gives
  line numbers in the previous attempt's patched tree. So, as in rounds 6 and 7, I applied
  `iteration-v7/patch.diff` (it applies cleanly to `3abc3af`) and changed it rather than
  rebuilding. To find the cited lines I read v7's `build-notes.md` and its three check files
  (`check-review.md`, `check-advisory-adversary.md`, `check-advisory-code-review.md`).
- Nothing of v4's pick-up is in the patch: no `merge_pending`, no `picks_up`, no `_picked_up`,
  no `"pending"` hold.
- Not done, as the iteration-5 sign-off allowed: keeping round 1's `pushed` / `patch_sha256`
  entries when round 2 opens (T5).

## The four production fixes

### 1. Both records must name the same PR before any host call (reviewer C5)

v7's reply step compared only the commit records. With `publish.json`'s `pr_url` pointing at
another PR at the same head, the run replied on the round's PR (its thread ids), merged the
other PR, wrote `ended` and built Q while the round's PR stayed OPEN.

- `merge._round_commit` (now `merge.py:1099-1117`) first requires `publish.json`'s `pr_url` to
  equal the round record's `pr_url`, the same rule `publish._publish_round` applies before a
  round push (base `publish.py:699-700`). Otherwise it returns a refusal naming both URLs. It
  is the first check in `_round_replies` (now `merge.py:1246-1249`), before the PR is read, so
  it holds on the MERGED path too: no `ended`. `_round_plan` (the dry run) calls the same
  function, so the dry run refuses the same way.
- Test: `test_u_records_that_name_two_prs_post_nothing_and_merge_nothing`
  (`template/tests/test_merge_remark_round_resolve.py:1873`). It plays the reviewer's case:
  `publish.json` names `/pull/51`, whose head is the round commit and whose merge the stub
  answers as already merged at it. `flow.flow_ids([Q])` reaches P before wave 0. Asserted: no
  mutation, no `gh pr merge` for either PR, one stop line naming both URLs, T1/T2 still
  `open`, no `ended`, `holds[P] == "round"`, Q not built, non-zero. Then the dry run: one
  `would refuse` line naming both URLs and no `gh` call.

### 2. Malformed merge proof never writes `ended` (reviewer T5)

v7 wrote `ended` with whatever `headRefOid` the host sent. A ref name there (the reviewer used
a branch name) resolves in the target checkout, so `_merged_holds` passed, and the entry was
written that `end_entry` cannot read: `_round_end` returned 0, so the wave went on to S, while
P's dependents stayed held for a round that would never read as ended.

- `merge._merged_holds` (now `merge.py:1424-1425`) refuses a merged head that is not a commit
  sha, before anything is fetched. The stop line names the value (`'origin/fix/50'`).
- `merge._round_end` (now `merge.py:1592-1600`) builds the `ended` entry and writes it only if
  it reads back through `remark_round.end_entry`, the reader `ended()` uses. This also covers a
  case the head check does not: on the already-MERGED path the reply step returns before it
  reads the threads, so a `rounds` that is no round number (`"1"`, which `pushed_entry` still
  finds, since it keys by `str(rounds)`, base `remark_round.py:184`, now `:298`) would go into
  an unreadable
  `ended` the same way.
- `merge._round_on_head` (now `merge.py:1083-1084`) refuses a PR head that is not a commit sha
  at the reply step, before anything is posted. This is the same bug one step earlier: git would
  read a ref name as the checkout's own ref, so the "head holds the round commit" check could
  pass for the wrong object, and the replies would name a commit the PR head is not shown to
  hold. It also keeps fix 4's pin a real sha.
- Test: `test_m_a_head_the_host_names_by_no_commit_sha_never_ends_the_round` (`:1909`). Main
  case, through `flow.flow_ids([P, S, Q])`: the stub's second `gh pr merge` for P exits 0 with
  P MERGED at `origin/fix/50`. Asserted: no `ended`, one line naming the ref and "not a commit
  sha", `wave 0 did not merge; STOPPING`, no `gh pr merge` for S, `holds[P] == "round"`, Q not
  built, non-zero. Subtests: the reply step's head is that ref (refused, nothing posted, no
  merge); and P already MERGED with `rounds = "1"` (no `ended` written, the "would not read
  back" line, no merge of S).

### 3. An incomplete `merge_requested` entry gets the stale-entry hint (reviewer T5)

v7 judged the entry by its `round` alone, so `{"round": 1}` suppressed the hint.

- `remark_round.requested_entry` (new, now `remark_round.py:190-199`) reads the entry whole:
  `round` equal to the record's `rounds`, a commit-sha `head`, a `YYYY-MM-DD` `date` (`_DATE`,
  `:146`), the shape `_round_end` writes. It shares `_round_entry` (`:202-211`) with
  `end_entry` (`:181-187`, behaviour unchanged).
- `merge._round_replies`' queued branch (now `merge.py:1276-1290`) prints the hint for any entry
  that does not read whole. Presence alone still means wait, whatever the entry holds.
- Test: `test_aa_a_merge_requested_entry_that_cannot_be_read_still_means_wait` (`:1699`), now
  six subtests: not an object, only its `round`, a head that is no sha, no date, another round,
  and a whole entry as the control. Each re-run: no `gh pr merge`, no `gh pr ready --undo`, no
  mutation, the entry kept, no `ended`, Q not built, non-zero; the hint printed for the first
  five and not for the whole one.

### 4. The head is pinned under `merge_requires = "required"` too (code review)

The human chose the cheap approach. `_merge_one` (now `merge.py:2024-2031`, beside the "all"
pin of base `merge.py:1101`) adds `--match-head-commit <head the reply step read>` for a round
bundle under "required". The reply step had found that head holding the round commit, and (fix
2) it is a sha. A branch rewritten after the replies is refused by the host, not merged. D's
proof after the merge stays. `merge_requested` now always names the pinned head (`:2062`).
Module docstring (`merge.py:91-93`, `:134-149`) and `docs/07-crosscutting.md:1269-1272` say so.

- Test: `test_a_head_rewritten_after_the_reply_step_is_never_merged` (`:1833`) now runs under
  both values. The branch is force-pushed back to the pre-round head at `gh pr ready`. Under
  "all": no `gh pr merge` (v7's pin-time check). Under "required": one `gh pr merge`, pinned to
  the round commit, which the stub host refuses as a real host does; P stays OPEN, the
  ready-mark is undone once, no `ended`.

## The tests the adversary asked for

### 5. The "not MERGED" guard in `_round_end` (now `merge.py:1566-1567`)

- `test_l_a_pr_closed_after_its_merge_was_accepted_never_ends_the_round` (`:1952`): the stub's
  second `gh pr merge` for P closes the PR and exits 0 (queued). Asserted: no `ended`,
  `merge_requested` kept, one line with "reads CLOSED", the wave stops before S, no ready-undo,
  `holds[P] == "round"`, Q not built, non-zero.
- `test_l_a_pr_closed_while_a_rerun_waits_for_its_merge_never_ends_the_round` (`:1977`): a
  re-run of `flow.flow_ids([Q])` meets P with `merge_requested`, and the PR is closed during the
  wait (`merge._sleep` patched to close it; the loop at now `merge.py:1517-1521` then exits on
  CLOSED). Asserted: no `gh pr merge`, no undo, no mutation, no `ended`, the entry kept, the
  CLOSED line, `holds[P] == "round"`, Q not built, non-zero.

### 6. Pool and hold bookkeeping

- `test_f_a_round_driven_at_a_wave_boundary_spends_the_waves_pool` (`:2009`): `max_passes = 1`,
  so the pool is 2 passes for the two waves (`flow._pass_pool`, base `flow.py:2881`). Wave 0
  spends one and P's round the other (`spent += run.spent`, now `flow.py:3838`), so wave 1 does
  not open: the "the run's pass budget is spent (2 pass(es) over 1 wave(s))" line, Q not built,
  non-zero, while P's round ends and P and S merge. Leg (o) already pins the other direction.
- `holds[P] == "round"` is now asserted after a refused round (`:711`, `:1774`, `:1897`), a
  queued one (`:1194`, `:1208`, `:1217`, `:2005`), an unproven one (`:1284`, `:1925`, `:1973`)
  and one not accepted (`:1627`); and `holds == {}` once the round ends (`:723`, `:1227`).
- What I found while doing this, and changed:
  - `run.rounds.update(...)` at the top of the wave-boundary loop of `_merge_rounds` (v7
    `flow.py:1867`) can never be the only thing that holds a bundle. `_merge_rounds(held=None)`
    has one caller, the wave loop (now `flow.py:3837`), and it passes `complete`, a subset of
    `runnable`. The wave loop already put every live, not-ended round bundle of `runnable`
    into `held_round` (now `flow.py:3773-3777`, in place before this slice). So no test can
    kill that line's deletion. I removed it (2 lines, a comment in their place, now
    `flow.py:1867-1868`) and said in `_RoundRun`'s and `_merge_rounds`' docstrings that at a
    wave boundary only an opened round is added. Behaviour is unchanged: the full suite is
    green (below).
  - The pre-wave `run.rounds.add` (now `flow.py:1894`) first survived its mutation as well. A
    re-run that names P holds P anyway: `flow_ids` holds every named terminal id whose round is
    live and not ended (`flow.py:4238-4239`, `:4269-4275`). So the two new re-run tests name Q
    alone (`self._run((Q,))`), and P is met only by the pre-wave step. With that, deleting the
    line fails both.

## Tests checked against their mutations

`.v8-mutate.py` in the worktree root (not in the patch) changes one snippet of a production
file, runs the named tests through the runner's own command (`cd template && PYTHONPATH=src
python3 -m unittest …`) under `timeout`, and puts the file back (checked with `cmp` against a
copy afterwards). Every row: every named test fails under the mutation, on the assertion meant.

| Fix | Mutation | Tests | Fails on |
|---|---|---|---|
| 1 | no `pr_url` agreement | `test_u_records_that_name_two_prs_…` | a reply was posted |
| 2 | no merged-head sha check | `test_m_a_head_the_host_names_…` | no "not a commit sha" line* |
| 2 | no reply-step head sha check | same (subtest) | the wave returned 0 (merged) |
| 2 | no `ended` read-back | same (subtest) | the wave returned 0 (`ended` written) |
| 3 | v7's `merge_requested` rule | `test_aa_a_merge_requested_entry_…` | 3 subtests: no hint |
| 4 | no pin under "required" | `test_a_head_rewritten_…` | the merge carried no pin |
| 5 | no "not MERGED" guard | both new `test_l_a_pr_closed_…` | `ended` written |
| 6 | no `spent += run.spent` | `test_f_a_round_driven_…` | no budget line (Q built) |
| 6 | no `run.rounds.add` in `_round_step` | 6 first-run tests | `holds[P]` is None |
| 6 | no pre-wave `run.rounds.add` | the two `flow_ids([Q])` re-run tests | `holds[P]` is None |

\* With the merged-head check gone, the read-back check still refuses to write `ended` (a ref
name is no sha in `end_entry`), so the round still does not end: two layers, and this test
pins the first by its message.

## Refuting my own test

- **(a) Genuine red? Yes.** The project's C4 gate, run from the instance root as the driver runs
  it (`PDCA_BUNDLE=… PDCA_WORKTREE=… timeout 2400 ./engine/scripts/run-verify.sh`), reverts every
  non-test hunk and reruns the three touched test modules.
  - Green leg: 61 + 17 + 57 tests OK.
  - Red leg: `test_merge_remark_round_resolve` FAILED (failures=82, errors=0), plus the 4 and 3
    updated assertions of the open and publish modules. All 57 methods are among the red FAIL
    lines (I compared the two name sets: equal). Every failure is an `AssertionError`.
  - The first C4 run had 2 errors: two of my new tests indexed `state_of[P]` / `merged_at[P]`,
    which the base never sets (`KeyError`). I changed both to `.get(P)` and re-ran: 0 errors.
  - `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - The mutation table shows each fix of this round has its own red, so the module's red is
    not only #922's old stop line.
- **(b) Production path? Yes.** The tests drive `flow.flow_ids` with the real driver,
  worktrees, `publish.publish` and `merge._merge_one`, or `merge.merge_wave` (live and dry) for
  the reply-step legs, as the brief allows. Git is real (a bare `origin`, a primary checkout, a
  `human` clone). Only `gh` (through `subprocess.run`) and the model leaves are stubbed, and
  `merge._sleep` (the module's own seam for waits). The test file imports modules only.
- **(c) Fixture includes the fault? Yes.** Each case puts its fault in the stub host or the
  record: a `publish.json` naming another PR whose host answer would "prove" the merge; a
  merged head and a PR head the host names by a ref that resolves in the checkout; a `rounds`
  of `"1"` on an already-merged PR; five kinds of incomplete `merge_requested`; a branch
  force-pushed back after the replies under "required"; a PR closed right after its merge was
  accepted, and one closed during a re-run's wait; a one-pass-per-wave pool.

## Other runs

- T2 docs gate (`engine/scripts/run-docs-check.sh`): docs lint OK, 70 pages rendered, link audit
  OK.
- T3 (`engine/scripts/run-suite.sh`, under `timeout`, on the final code): root suite `Ran 52
  tests … OK`, offline driver suite `Ran 3136 tests … OK (skipped=2)`, `PDCA-EVIDENCE: root
  suite OK, driver suite OK`. That includes every suite brief item (t) names.
- Item (t) on its own, before T3 finished: the 37 `tests.test_merge*`, `tests.test_flow*` and
  `tests.test_publish*` modules (`test_merge.py`, `test_merge_review_remarks.py`,
  `test_merge_resume_stranded_prereq.py`, the three `test_merge_remark_round_*` files, and the
  flow and publish suites among them): `Ran 937 tests … OK`.
- The touched module alone: `Ran 57 tests … OK` (26 s).
- Commit-readiness: the target has no formatter, linter or pre-commit config and no active git
  hook (`core.hooksPath` unset, only `.sample` hooks). Every line is within its file's existing
  longest line, counted in characters: `merge.py` 97 (base 97), `flow.py` 102 (base 102),
  `remark_round.py` 100 (base 100), the test file 99 (as `test_merge_remark_round_publish.py`).
  All changed Python files compile, with no unused imports (AST check).
- `patch.diff` applies forward onto `3abc3af` (`git apply --cached --check` against a temporary
  index read from `3abc3af`) and matches the worktree (`git apply -R --check`).

## Notes for sign-off

- Size: `patch.diff` is about 274 KB: production hunks 142.6 KB (v7: 137.7 KB by the same
  count), tests 119.1 KB, docs and config 12.5 KB. Under the 150 KB production limit.
- Decision 8 stands: a live merge-queue trial is a manual step before merge mode with rounds is
  turned on for real. The iteration-7 sign-off adds a case to it: post a reply while the `gh`
  account has a pending (unsubmitted) review on the PR. `addPullRequestReviewThreadReply`
  (`merge.py:884`) sends no `pullRequestReviewId`; if GitHub puts the reply into that pending
  review, nobody else sees it, yet the run records it and its own de-dup read (as the same
  account) finds it. Not testable offline.
- Left as they were (code-review nits, not asked for): in a dry run, `flow._reply_stopped`
  says the reply step "stopped" the merge though nothing ran; the `_merged_holds` fetch message
  builds its own stderr tail instead of `_git_failed`; three copies of the URL-host parse.
- Files I left outside the harness's roots, by mistake: `/tmp/claude-v8-baseline.log` (the
  baseline run's log, before I moved logs into the worktree). Working files in the worktree root,
  untracked and not in the patch: `.v8-mutate.py`, `.v8-*.log`, `.v8-merge.py.keep`,
  `.v8-flow.py.keep`, `.v8-index` (a temporary git index for the apply check),
  `.v8-all-tests.txt`, `.v8-red-fails.txt`, `.v8-t-list.txt`. Cleanup is the harness's; all
  can be deleted.

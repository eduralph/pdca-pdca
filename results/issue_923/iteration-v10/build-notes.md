# Build notes — issue 923 (iteration 10): reply on, resolve and merge a published remark round

Target: eduralph/pdca-harness, the wave fold `pdca-integration/main-r779a4b382b38` @ `3abc3af`
(the brief's base). Every `path:line` below is in the patched tree (`3abc3af` + `patch.diff`),
under `template/src/pdca_harness/` unless a path says otherwise.

## What I read and started from

- `brief.md`, all of it, with the carry-forward blocks of iterations 5 to 9.
- `iteration-v9/patch.diff`, the previous attempt the brief names. It applied cleanly onto
  `3abc3af` in the worktree, and its test module ran green there (`Ran 61 tests … OK`, 29 s).
  The iteration-9 sign-off says the design held and asks for one fail-open fix, one crash fix
  and one missing test. So I changed only those places and their tests; the rest is v9.
- Two other files, each for one fact: `iteration-v9/check-review.md:14`, to see which mutation
  the reviewer ran for item 3 (it suppressed the no-change hash write, `publish.py:738`), and
  the sign-off section of `iteration-v9/build-notes.md`, to carry the live-trial checklist on.

## Fix 1 — an `ended` entry counts only on the right base (reviewer C5 + adversary)

The bug: `remark_round.end_entry` checked only the entry's shape. A whole entry naming
`release`, with P's brief and publish.json naming `main`, made `ended(P)` true. A retry of Q
then went `flow._runnable` → `merged.merged_into(P, org/repo, main)`, which read the PR as
MERGED and `counts_into(publish.json @ main)` as true, so Q was built from `main` without P's
work, exit 0.

The change, in three places:

1. `remark_round.end_of(d)` (new, `remark_round.py:181-199`) is the one reading of a round's
   end. It takes `end_entry(rec)` (shape, current round) and then requires
   `entry["base"] == publish._resolve_target(d)[1]`, the bundle's own target base: the same
   parse the merge step uses when it proves the merge and writes the entry (`merge.py:1573`).
   A different base, or a brief that cannot be read, gives `(None, why)`, and `why` names both
   bases. `ended(d)` (`remark_round.py:171-178`) is now `end_of(d)[0] is not None`.
   Because the check sits inside `ended()`, every reader of it gets it with no edit of its
   own: `_merge_one` (`merge.py:1766`), `merged.is_merged` (`merged.py:76`), `flow._runnable`
   (`flow.py:837`), `_merge_way_out` (`flow.py:1677`), the pre-wave step's round hold
   (`flow.py:1897`) and `takes` (`flow.py:2006`), the wave loop's round hold (`flow.py:3779`),
   the run's `"round"` hold for the exit code (`flow.py:3950`), the terminal-skip holds
   (`flow.py:4242`, `:4278`) and `open_round` (`remark_round.py:712`). For each of them an
   entry on another base reads as "not ended", so P stays in the round hold, its dependents
   stay held, and the run exits non-zero.
2. `remark_round.line(d)` (`remark_round.py:349-356`) reads the end through `end_of` too.
   Before, it used `end_entry` directly, so it would have said "ended: its PR merged into
   release" for an entry `ended()` now rejects. It now says the round "is not ended", naming
   both bases, and that it is the human's to check at the PR.
3. The dependent's side. `merged.merged_into` (`merged.py:122-128`) counts an ended round only
   when the entry's base is the dependent's own base (when the dependent has a target; with
   none, any merge counts, as the function already says). Otherwise it prints one stderr line
   naming both bases and returns False. `flow._merge_way_out` (`flow.py:1683-1685`) gives the
   held dependent a way out that names both bases and the step that clears the hold (get the
   work onto the base, or drop the edge), not "merge the PR by hand", which cannot help.

Why both checks: they catch different cases. (1) is P against its own target, and it is the
only check for the readers with no dependent base in hand (`is_merged`, the holds, the exit
code). (3) is P against the dependent: when P's brief and its entry agree on `release` while
publish.json says `main`, (1) passes and `counts_into` passes too, so only (3) stops Q. The
planted-bug runs below show it: with (3) removed, Q was built in that world.

Rejected: adding a `counts_into(publish.json, P's target)` read inside `ended()` so that (3)
follows from (1). It costs about the same (4-5 lines plus a lazy `merged` import, against the
6 lines in `merged_into`), but it puts a third record read in every `ended()` call, and its
line could not name the dependent's base. The carry-forward asks to compare the entry with
"the base the dependent counts into"; (3) does that directly.

## Fix 2 — a thread PR URL of "" fails closed (adversary)

`merge.py:1342`: `if "on" in where:` in place of `if where.get("on"):`. `_thread_state`
returns `{"on": <url>}` for any URL that is not the round's `pr_url`, "" included
(`merge.py:1055-1056`), so the test is now presence, as asked. The stop line says "a PR with
an empty URL" for "". Before, `{"on": ""}` passed the truth test and reached the loop's
`where["resolved"]`, and the flow caught `KeyError: 'resolved'` as "merge before wave 0
failed" (seen again in planted-bug run C below). Now it stops before any mutation with the
other-PR line.

## Fix 3 — leg (n) runs on the publisher's own hash (reviewer T5)

Tests only; the production write was already there (`publish.py:738`). Both leg (n) tests now
get round 2's hash from the publisher and seed none:

- `test_n_two_no_change_rounds_then_a_queued_merge` (`test_merge_remark_round_resolve.py:1305`)
  keeps its first run (two no-change rounds in one flow run, the merge queued) and goes on:
  the stub lands the PR, and a re-run of `flow.flow_ids([P, S, Q])` must take P before
  wave 0, end the round with no second `gh pr merge` and no ready-undo, build Q and exit 0.
  Every record here is the flow's own.
- `test_n_the_rerun_takes_a_no_change_round_by_its_hash_and_ends_it` (`:1335`) still sets
  round 2 up by hand (as the brief's Falsifiability asks, so the red lands on the re-run), but
  no longer writes `pushed["2"]` or the hash. It clears both and calls `publish.publish` for
  P, the call the flow makes, which writes `pushed["2"] = "no-change"` and the hash. Then it
  seeds `merge_requested`, lands the PR and re-runs. A new `_publish` helper (`:526`) runs the
  publisher under the same stubs as a flow run.

The push path's hash write (`publish.py:915`) was already pinned: with it removed (run F
below) five tests go red, among them leg (a)'s re-run, which takes P by that hash.

## The tests added or changed this round

All in `template/tests/test_merge_remark_round_resolve.py`:

- `test_q_a_merge_into_another_base_does_not_end_the_round` (`:1418`): a sixth subtest, "a
  whole entry for another base" (`:1445`; the entry and the host say `release`, the brief and
  publish.json `main`). The re-run of `[Q]` must leave the entry as it was, merge nothing,
  print the merge step's "is not ended" line naming `release` and `main`, keep P in the round
  hold, exit non-zero and not build Q. It also checks that `remark_round.line(P)` says "is not
  ended" with both bases. Every subtest now also asserts "its target base is `main`" on the
  stop line.
- `test_q_an_ended_round_counts_only_for_a_dependent_on_its_base` (new, `:2202`): P's brief
  and a whole `ended` entry say `release`, publish.json says `main`, the PR reads MERGED. A
  run of `[Q]` must not merge or post anything, must print the `merged:` line and Q's hold
  line, both naming `release` and `main`, must exit non-zero and must not build Q.
- `test_u_a_thread_the_host_shows_on_a_pr_with_an_empty_url_is_never_answered` (new,
  `:2228`): the stub names T1's PR as "". Nothing posted, no merge, the other-PR stop line,
  statuses kept, round not ended, P in the round hold, non-zero, Q not built. A new stub knob
  (`self.thread_pr`, `:175`, read at `:393`) drives it.
- The two leg (n) tests above, and the module docstring (what the stub can do; how leg (n)
  gets its hash).

## Each test checked against a planted bug

On top of the full patch, one production edit at a time, each undone with `git checkout`
after the run (the tests as they are):

| Run | Planted bug | Tests run | Result |
|---|---|---|---|
| A | `end_of` skips the base compare (`remark_round.py:196`) | both `test_q_…base…` tests | the new subtest FAILS: no "is not ended" stop line, since the round reads ended and P is not taken. The dependent-base test passes, as expected (its entry matches P's brief). Q stayed held here only through check (3). |
| B | `merged_into` skips the dependent's base (`merged.py:125`) | same two | the dependent-base test FAILS, and its log shows `issue_60: Do — builder writing patch.diff`: Q was built, the reported bug. |
| C | back to `if where.get("on"):` (`merge.py:1342`) | both `test_u_…` thread-binding tests | the empty-URL test FAILS: `merge before wave 0 failed (KeyError: 'resolved')`, the reported crash. |
| D | the no-change hash write removed (`publish.py:738`) | both leg (n) tests | both FAIL on the re-run (`_ended()`: no `ended` entry, P not taken). Their first-run asserts passed, so the red is the re-run's. Under v9's tests both stayed green with this bug. |
| E | every production file and the docs back to `3abc3af` (what the C4 gate does) | the five new or changed tests | all five FAIL on assertions, none on import. `test_n_the_rerun…` fails on its re-run (`_publish` worked on the base, through #922's no-change path). |
| F | the push-path hash write removed (`publish.py:915`) | the whole module | 5 tests FAIL (10 with subtests), leg (a)'s re-run among them. |

## Refuting my own test

- **(a) Genuine red? Yes.** The project's C4 gate (`engine/scripts/run-verify.sh`), run from
  the instance root with `PDCA_BUNDLE` and `PDCA_WORKTREE` set, on the final `patch.diff`:
  green leg `Ran 61 … OK`, `Ran 17 … OK`, `Ran 63 … OK` (the three changed test modules); red
  leg with the production hunks reverted `FAILED (failures=4)`, `FAILED (failures=3)`,
  `FAILED (failures=89)`; `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The
  worktree came back byte-identical to `patch.diff`. Runs A to F show each new case goes red
  without its own fix, not only without the whole patch.
- **(b) Production path? Yes.** The new cases drive `flow.flow_ids` with the real driver,
  worktrees, publish (the first one and the round's), the pre-wave step, `_merge_one`, the
  reply step, `merged.merged_into` and `flow._merge_way_out`. `_publish` calls the production
  `publish.publish`. Only the leaves (builder, reviewer, sign-off, publisher texts), `_sleep`
  and the `gh` host are stubbed; git is real.
- **(c) Fixture includes the fault? Yes.** Each fault is in the world the production code
  reads: a whole `ended` entry naming another base in `remark-round.json`, with the stub host
  reporting that base; P's own brief retargeted in the dependent-base case; a `""` PR URL in
  the host's thread read; and, for leg (n), no hash anywhere except what the publisher wrote.

## Other runs

- T2 docs gate (`engine/scripts/run-docs-check.sh`) on the final tree: docs lint OK, 70
  pages rendered, link audit OK.
- T3 (`engine/scripts/run-suite.sh`, under `timeout 3000`) on the final tree: root suite
  `Ran 52 tests … OK`, offline driver suite `Ran 3142 tests … OK (skipped=2)`,
  `PDCA-EVIDENCE: root suite OK, driver suite OK`. That covers brief item (t): the merge,
  flow and publish suites and the three `test_merge_remark_round_*` modules. Nothing was
  edited while it ran. (An earlier T3 run, before four docstring and docs wording edits, was
  green too.)
- The touched module alone: `Ran 63 tests … OK` (29 s).
- Commit-readiness: the target has no formatter, linter or pre-commit config, and its CI adds
  a DCO check that applies to the publish commit's `Signed-off-by:`, not to this patch. Every
  changed file stays within its own longest line on `3abc3af`, counted in characters
  (`merge.py` 97, `merged.py` 97, `remark_round.py` 100, `flow.py` 102, `publish.py` 102; the
  new test file 99, as `test_merge_remark_round_publish.py`). All changed Python files parse
  and compile, with no unused imports (an AST check).
- `patch.diff` applies onto `3abc3af` (`git apply --cached --check` against a scratch index
  read from `3abc3af`) and is byte-identical to the worktree's diff. The worktree holds the
  patch uncommitted on `3abc3af`; the temporary commits I used to plant bugs are gone.

## Notes for sign-off

- Size: `patch.diff` is 298,122 bytes. Production hunks (`git diff -- template/src`): 148,945
  bytes, v9 146,969, so +1,976 bytes, under the 150 KB production limit with about 1 KB left.
  Tests: 10,608 bytes of diff in the two existing test files plus the new 122,524-byte module.
  Docs: 12,262 bytes.
- Not done, as optional and not required: the code-review cleanups (one shared preflight for
  `_round_replies` / `_round_plan`; a `_host(pr_url)` helper; `_judge`'s "done" rule on the
  queued path; "or the repo was renamed" in the other-PR line; dry-run wording in
  `_reply_stopped`). None changes behaviour. The `_host` helper would not save bytes: the two
  copies the patch adds (`merge.py:1263-1266`, `:1639-1642`) are 4 lines each, and a helper
  is a 5-line function plus 2 one-line calls. The shared preflight would merge the record,
  commit, host and thread reads that both functions make (`merge.py:1257-1290` in
  `_round_replies`, `:1636-1655` in `_round_plan`). It might save a few hundred bytes, but it
  rewrites the reply step's first checks, where iterations 5 to 9 kept finding fail-open
  bugs, for no change in behaviour, so I left it out of a round meant to stay tight.
- Decision 8 stands: a live merge-queue trial is a manual step before merge mode with rounds
  is turned on for real. Its checklist, as the sign-offs have built it:
  1. A merge queue: a queued merge, the `merge_requested` wait, and the round ending once the
     queue lands the PR.
  2. A reply while the `gh` account has a pending (unsubmitted) review on the PR.
     `addPullRequestReviewThreadReply` (`merge.py:886`) sends no `pullRequestReviewId`; if
     GitHub puts the reply into that pending review, nobody else sees it. Also check whether
     the de-dup read (`_thread_state`) then counts that unsubmitted reply as ours; if it does,
     it should count only SUBMITTED comments.
  3. A run with a GitHub App installation token, such as Actions' `GITHUB_TOKEN`: does
     `viewer { login __typename }` answer? If not, every published round stops in the reply
     step with nothing posted. Safe, but the feature would not work with that kind of token.
  4. The host's `pullRequest.url` for each addressed thread must equal the recorded `pr_url`
     string. Check on the trial host (and on a GitHub Enterprise host, if one is in use) that
     the URL `gh pr create` prints and the one GraphQL reports have the same form. If they
     differ, every round stops at its first thread, with nothing posted.
- Working files: logs and a scratch git index in the worktree's `.cache/pdca-923/`, which the
  target's `.gitignore` covers (`/.cache/`); nothing else outside the patch. Cleanup is the
  harness's.

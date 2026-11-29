# Build notes — issue #923, iteration 2 (merge mode: answer a remark round's threads, then merge)

Target: eduralph/pdca-harness @ main, built on the integration tip `3abc3af` (main + #921 +
#922, the wave fold `Depends on: 921, 922` gives this bundle). "Base" line numbers are on
`3abc3af`; "new" line numbers are on the patched tree.

This iteration starts from iteration 1's patch (`iteration-v1/patch.diff`, whose structure
Check passed: C3, T1) and reworks the parts Check sent back. What changed, finding by finding:

## 1. C5 — the pinned merge head must contain the round commit

Iteration 1 checked the round commit only in the reply step. `_merge_one` then read the head
again (`_base_read`, base `merge.py:1028`) and pinned the merge to that read (base `:1101`),
so a branch rewritten between the two merged without the round commit, and Q built on it.

- `_round_replies` (new `merge.py:992`) now returns the commit the head must hold,
  `round_commits[-1]` from `publish.json` (`return "go", last`, new `:1150`), and refuses
  before any call when a pushed round's own commit is not that last entry (the two records
  disagree about what the PR holds, new `:1047-1058`).
- `_merge_one` checks that commit against every head it acts on (`_lacks`, new `merge.py:969`):
  right after the first `_base_read`, before any `gh pr update-branch` (new `:1447`), and on the
  head it pins, after the update and the rollup (new `:1522`). Both refuse through `_refuse`
  (the ready-mark is undone).
- `merge_requires = "required"` keeps no pin, as the brief says (base `merge.py:1010`). But
  ending the round is what releases Q, so there the round ends only once the head the host
  says it merged (`merged.pr_state`) is shown to contain the round commit (`_merged_round`,
  new `merge.py:1153`, called at new `:1553`); otherwise `_merge_one` returns 1 with a line,
  and the round keeps holding its dependents. Under `"all"` the pin already guarantees it.
- A PR the reply step finds MERGED (by hand, or a merge whose end mark was lost) counts as
  merged only when its head contains the round commit (new `merge.py:1071-1083`): the same
  rule, so a hand merge of a rewritten branch does not release Q either. On failure the line
  says how to end the round by hand.

Tests: `test_d2_a_branch_rewritten_after_the_resolve_is_not_merged` (the stub force-pushes
P's branch back to the pre-round head the moment T1's resolve lands: no `gh pr merge` for P,
refusal names the round commit, Q not built) and
`test_o_required_ends_the_round_only_on_a_merged_head_holding_its_commit` (both cells under
`"required"`).

## 2. T5 — exit code, the sibling boundary, the resume path

- **Exit 3 with everything complete.** `held_round` got P when its round opened (base
  `flow.py:3595`) and every member became a "round" hold at the end (base `:3713`), merged or
  not. Now only a round that still blocks is a hold (new `flow.py:3819`). `flow_ids` also
  recorded a "round" hold for a finished id skipped as terminal (base `flow.py:4004`); it now
  asks `blocking` there, and drops the hold after the run when the run's merge before wave 0
  ended that round (new `flow.py:4095`, `:4111-4113`, `:4154-4156`). Every test that reaches
  the end asserts exit 0 and an empty holds map (`_done`).
- **A blocked sibling opened its own round.** Iteration 1 sent any re-run stop on remarks back
  to `open_round`. Now, after a round, only a stop on the round bundle's own remarks goes back
  to the trigger; a sibling stopped on its remarks gets one line ("no remark round opens for it
  in this run") and the generic STOPPING (new `flow.py:3632-3657`, `had_round`). This is the
  brief's "a second PR in the wave with its own round waits for the next run" (brief line 14).
  Test: `test_f2_a_sibling_blocked_by_its_own_remarks_opens_no_round_in_this_run`.
- **An already-merged prerequisite was skipped on resume; a `no-change` round too.** The
  pre-wave walk took a bundle only with a non-empty patch, a marker hash for the current
  `patch.diff` and an OPEN PR (base `flow.py:1765-1776`). A round bundle now is taken by
  round rules: its marker judged by `merged.marked_for_this_round` (new `merged.py:290`: a
  round that pushed a commit moved the hash to `patch.diff`, base `publish.py:910-912`; a
  `no-change` round left it on the last archive the round lists), and its PR OPEN or MERGED
  (new `flow.py:1814-1826`). A MERGED one goes into `ends`: nothing under it is visited, no
  blocker check (it merged already), and the line says "ending … remark round" (new
  `:1843`, `:1860`, `:1874-1881`). `_merge_one` then runs the reply step, which finds it
  MERGED and ends the round. Tests: `test_m_a_resumed_run_ends_a_round_whose_pr_merged_before_it_was_marked`
  (the end-mark write fails after a real merge; the re-run ends it, posts nothing, merges
  nothing, builds Q, exit 0) and `test_n_a_resumed_run_merges_a_round_that_changed_nothing`.

## 3. The host decides whether our reply exists (`merge.py:1018` in iteration 1)

Iteration 1 skipped the reply when the record said `replied:<sha>`, whatever the host showed.
`_thread_reply_state` (new `merge.py:915`) now answers from the host only: `gone`,
`resolved`, `replied` (a comment holds the full sha) or `absent` (every comment read, none
holds it). On `absent` the reply is posted, again if the record claimed it (the status is set
back to `open`, written, then the reply posted — new `merge.py:1120-1128`). Test:
`test_b2_the_host_decides_a_reply_the_record_claims_but_the_host_lacks_is_posted` (the reply
is deleted on the stub host after a failed resolve; the re-run posts it again, then resolves).

## 4. The other offline observations of iteration 1's review

- A page with no `hasNextPage` was read as the last one. Now `isResolved` and `hasNextPage`
  must be booleans, `nodes` a list, and every comment an object with a text body, or the read
  is unknown and nothing is posted (new `merge.py:950-960`). Test: leg (c), `no-has-next`.
- A reply answered with a null payload was taken as posted. Each mutation now asks for what
  shows it took effect: the new comment's `id`, the thread's `isResolved`; an answer without it
  counts as a failed call (new `merge.py:1132-1146`). Test: leg (h), `null`.
- A thread the host no longer finds: GitHub answers `node(id:)` with `data.node: null` and a
  `NOT_FOUND` error, and `gh api` then exits 1 (it prints the body and fails on any GraphQL
  error). Iteration 1 read that as a failed read and refused, so "no longer finds" could never
  be reached against a real host. `_ask` now reads stdout whatever the exit code, and `_gone`
  (new `merge.py:903`) accepts only a null node with no error or only NOT_FOUND ones. The test
  stub answers exactly that (exit 1, the body on stdout, `gh: …` on stderr). Test: leg (i),
  `gone`.
- A thread found resolved is now always `resolved-elsewhere` (the brief's wording, line 12);
  iteration 1 recorded `resolved:<sha>` when our reply was on it, a claim the driver cannot
  make (it did not see its own resolve succeed).
- The advisory notes: `_still_open` (new `flow.py:1640`) now prints nothing while a review-bot
  thread new to the record is open (that is a round's trigger, and `open_round` already says
  why none opened), so an eligible bot thread is never called "ignored". `_end_round`'s failure
  line now says the next merge-mode run that waits for the bundle marks it.

## Unchanged from iteration 1 (passed Check)

The reply step's place (after `is_merged` base `merge.py:928` and the marker base `:939`,
before `gh pr ready` base `:988`), plain stops through `_next` (base `:525`), the statuses
(`remark_round.py` new `:104-111`), `ended` / `blocking` (new `:151-163`), `reply_threads`
(new `:172`), `_this_round` covering every status (new `:920`), round 2's head check against
`round_commits[-1]` (`_not_only_pushed_here`, new `:442-462`), keeping earlier `pushed`
entries (new `:679`), the dry-run plan (`_round_plan`, new `merge.py:1186`), and the in-wave
re-run of `merge_wave` replacing #922's stop line (base `flow.py:3616-3620`).

Also changed: `docs/07-crosscutting.md` (the paragraph after the #838 remarks text, now
describing the pin rule, the host-decides rule, the resume path and the sibling rule), and
the remark-rounds comment in `template/pdca.toml.jinja` (base `:219-222`), which said
"replying to and resolving the threads and merging the PR are still yours" — false after
this change. `test_merge_remark_round_open.py`'s `NO_CHANGE` constant follows the reworded
`line()` ("the merge step of a merge-mode run").

## Ruled out

- **Ending the round from the host instead of a record key** (have `merged.merged_into` ask
  whether a pushed round's PR merged with the round commit on it). Cost: `merged.py` asks
  `gh` only; the head check needs `merge._fetch`/`_have`/`_contains` (merge imports merged, so
  ~25 lines copied or a cycle), and `_runnable` (base `flow.py:832`) and `_merge_way_out`
  (base `:1657`) would fetch for every round bundle on every wave. The key costs `ended` (4
  lines), `blocking` (3) and `_end_round` (17), written only by code that checked the head.
- **A pin under `"required"`.** The brief keeps that mode unpinned (line 15). The
  post-merge check (`_merged_round`, 12 lines + 14 in `_merge_one`) protects the dependents
  without changing what is merged.
- **Refusing (instead of re-posting) when the record says replied and the host shows none.**
  The brief's rule posts once absence is proven (line 11); refusing would hold the round until
  a human edits the record.
- **Not reading `isResolved` before the comments.** A resolved thread gets no call whatever
  its comments say, so the read stops at the first page.

## Not done (said so, for the human)

- `flow_ids([P])` alone, P finished with a pushed round whose PR merged without the end mark:
  no bundle of the drive set waits for P, so no merge before wave 0 runs and the round stays
  open (exit 3). A run that names a dependent ends it. The brief routes the resume through
  `_merge_prereqs` only.
- Deferred by Check to the human (`deferred-findings.json`, C1): #922 landed the push as a
  round-level `pushed` entry, not a per-thread `pushed:<sha>` status. A thread waiting for its
  reply reads `open`, so legs (b) and (h)'s "`pushed:<sha>`" is `open` here.
- `ignored: non-collaborator` does not exist after #922 (a person's thread holds the PR for the
  human). Leg (g) is a person's thread added after the round opened: never replied to or
  resolved; the reply step only walks the record's threads.
- `pdca cleanup` / `revert` still treat a round that ended as a round bundle (they ask
  `live()`), as in iteration 1.
- `_review_threads` and `change_requests` still ignore GraphQL `errors` (pre-existing,
  base `merge.py:617`, `:703`); the advisory review suggested moving them onto `_graphql`.

## Tests and runs

`template/tests/test_merge_remark_round_resolve.py`: 18 cases — the criterion (now asserting
exit 0 and no holds), legs (a)–(k), and the new cases above (b2, d2, f2, m, n, o). Real git
(`StackFoldGit`); the real flow, driver, worktrees, publish and merge step; builder, reviewer,
sign-off and publisher leaves stubbed; publisher in `command` mode; `gh` stubbed as a host with
per-PR threads, NOT_FOUND for a thread it no longer has, both mutations recorded, and a `gh pr
merge` that really merges the branch into origin's `main`, checking `--match-head-commit`
against the branch tip. Imports only modules.

Runner: the offline runner `docs/INTEGRATION.md` §3 names (`cd template && PYTHONPATH=src
python3 -m unittest …`), under `timeout`, and the instance's own C4 script
(`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh`, the `C4-verify` gate row).

- C4 script on the final `patch.diff`: green leg — `test_merge_remark_round_open` 61 OK,
  `test_merge_remark_round_publish` 17 OK, `test_merge_remark_round_resolve` 18 OK; red leg
  (production hunks reverted, tests kept) — the 18 new cases fail on their assertions (22
  failures with subtests; no import failure); `PDCA-EVIDENCE: C4 PASS — red without the fix,
  green with it`. The script's trap re-applied the patch; the worktree diff was compared byte
  for byte with `patch.diff` afterwards.
- Offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`): `Ran 3097 tests … OK (skipped=2)` — `test_merge`, `test_merge_review_remarks`, the
  flow and publish suites and #921's / #922's files included (leg (l)). Run before two late
  edits (a stop-line wording in `merge.py`, the `pdca.toml.jinja` comment); every module that
  reads `pdca.toml.jinja` plus the three round modules were re-run after them: 371 OK.
- Root suite with the instance venv (copier importable): `Ran 52 tests … OK` (render +
  update-compat over the working tree, so the `pdca.toml.jinja` edit is covered).
- Docs: `engine/scripts/run-docs-check.sh` (the target's `lint_docs.py` + `render_site.py
  --check`, as its docs-check.yml): lint clean, 70 pages, link audit clean.
- Commit-readiness: the target has no Python formatter, linter or pre-commit config (CI is
  DCO, docs-check, docs-immutability, render-check; `docs/07-crosscutting.md` has no
  frontmatter, so docs-immutability does not apply). `git diff --check` is clean, and no added
  line is over 100 columns, as in the surrounding code. DCO is publish's `commit -s`.

## Self-refutation

- **(a) Genuine red? Yes.** The C4 script reverted only the production hunks (tests kept) and
  ran the test: all 18 cases failed on assertions, none on import (the test imports only
  modules). A stronger check, because three of the findings are about iteration 1's code, not
  the base: I swapped the production hunks for iteration 1's (`git apply -R` mine, `git apply`
  `iteration-v1/patch.diff` without its tests), ran the new module, then swapped back (diff
  compared with `patch.diff`, identical). 16 of the 18 cases failed there (18 failures with
  subtests); `d` and `e` passed, as iteration 1 already refused a head without the round
  commit and declined a held thread. The failures are the defects Check named: `d2` — `gh pr
  merge` for P ok with a pin lacking the round commit; the criterion and most legs — holds
  `{'50': 'round'}` (exit 3); `f2` — S got a
  `remark-round.json`; `m` / `n` — the re-run printed "already terminal" and held Q (no
  pre-wave merge of P); `b2` — no second reply; `c` (no-has-next) and `h` (null) — a reply,
  resp. a resolve, was sent; `i` (gone) — `'open' != 'resolved-elsewhere'`; `o` (rewritten) —
  `ended` written though the merged head lacks the round commit. (`a` failed there first on
  the dry-run line's wording, which this iteration changed, before its holds check.)
- **(b) Production path? Yes.** The test drives `flow.flow_ids` and, for the dry-run check,
  `merge.merge_wave`; `_merge_prereqs`, `_merge_one`, the reply step, `open_round`,
  `_publish_round` and every git operation are the real ones. Replaced: `subprocess.run` for
  `gh` only (git runs for real), the four model leaves (`do_build`, `run_review`,
  `run_signoff_batch`, `run_publish`), `merge._sleep`, and, in legs (k) and (m), a wrapper
  around `remark_round._write` that fails one write. `publish.publish` is wrapped only to run
  a hook after the real publish returns.
- **(c) Fixture includes the fault? Yes.** Each fault is injected on the host the production
  code talks to, at the moment it matters: the branch force-pushed back to the pre-round head
  inside the stub's resolve handler (d2, o), the reply deleted from the stub thread between
  runs (b2), a sibling PR with its own blocking bot thread (f2), the end-mark write failing
  after a real merge into origin's `main` (m), the PR state read failing once right after a
  `no-change` round's push (n), a page with no `hasNextPage` and one with a next page but no
  cursor (c), a reply answered with `errors` and one with a null payload (h), a thread the host
  no longer has, answered as GitHub does (exit 1, NOT_FOUND body), and one resolved on the host
  (i), the PR CLOSED / merged by hand (j), a failing resolve (a), a §6 row naming `a.py:12`
  (e), a second blocking thread and a new bot thread on the round commit (f), and a person's
  thread added after the round opened (g).

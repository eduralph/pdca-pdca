# Build notes — #840 merge-mode remark round (iteration 3)

Builder rationale for the human at sign-off. Withheld from the reviewer. Line numbers are on
the target base `99cab81` (`pdca-integrate: issue_782`) plus this `patch.diff`.

## Base and start point

- Built in `$PDCA_WORKTREE` = `/home/eddie/pdca/pdca-harness.pdca-wt-l0`, detached at
  `99cab81`, the same base as iterations 1 and 2. 838's work is in it (`25c73cd`, an
  ancestor of `99cab81`: `merge._remarks_block` at `template/src/pdca_harness/merge.py:639`
  on the base, `:658` with this patch; `state.MERGE_REMARKS` at
  `template/src/pdca_harness/state.py:56`). Its record shape still
  matches the brief; nothing to re-resolve.
- Start point: iteration 2's `patch.diff` (`iteration-v2/patch.diff`), which applied cleanly
  and passed its 21 tests here. The carry-forward rejected five specific defects (the C5
  row, two adversary `[impl]` findings, two code-review `[impl]` findings), not the design,
  so this iteration fixes those inside the design. The `[human]` findings are deferred to
  you (`deferred-findings.json`) and are not touched; see the end of these notes.

## The five findings, and what changed

### 1. C5 — a reply the host took could be posted twice

Iteration 2 posted the reply, then wrote `replied:<sha>`. If that write failed (or the run
died, or the host's answer was lost), the re-run saw `open` and replied again.

- Persistence order, as AGENTS.md asks: the commit the reply names is written to the
  thread's record as `replying` BEFORE the call (`merge.py:927-930`; no record, no call).
  On success, `replied:<sha>` is written and `replying` dropped in one write
  (`merge.py:941-947`).
- Reconcile on the host: a thread found `replying` is replied to only after its comments,
  read from the host, show no comment containing `Addressed in <sha>.`
  (`merge._replied_on`, `merge.py:834`; the query `_COMMENTS_QUERY`, `merge.py:746`; used
  at `merge.py:920-925`). If the comments cannot be read, nothing is posted and the merge
  waits (fail closed).
- `merge._graphql` now returns `(data, why)` instead of `why` (`merge.py:813`), so the read
  can use the answer; the two mutation calls take `_data, why = …`.
- A thread `replying` is never declined (`merge.py:906-908`): it was judged addressed when
  the intent was written, and its reply may already be on the host.
- Resolve is left as it was: a repeated `resolveReviewThread` on a resolved thread changes
  nothing, so it needs no intent record.
- Ruled out "read the thread before every reply" (no intent record): one extra GraphQL call
  per addressed thread on every merge, and a read failure would then block every first
  reply too. The intent record costs one more write per reply (`merge.py:927-930`, 4 lines)
  and a read only after an uncertain outcome.
- Ruled out "stop retrying an uncertain reply and hand it to the human": it turns a lost
  HTTP answer into a manual step every time; the host can answer the question.

### 2. Adversary — the reopen dropped the human's §6 ticks

Iteration 2 archived without the two steps iterate-do runs first
(`driver.py:135-136`), so a plan-advisory or deferred finding cleared at the accept came
back unticked in the round's §6 and, if it named the thread's file, held the thread.

- `flow._open_remark_round` now calls `driver._retire_cleared_deferrals(d, cfg)` and
  `driver._carry_plan_advisory_ticks(d)` before the reopen moves `SUMMARY.md`
  (`flow.py:3773-3774`), after every check that can refuse the round. Both only record ticks
  the human made on the SUMMARY that stays if the reopen is later rolled back, and both are
  idempotent, so they are not undone on a rollback (docstring, `flow.py:3676-3680`).
- Assembly drops a cleared plan-advisory finding (`assemble.py:461-462`) and a retired
  ledger entry, so neither is a §6 row of the round, ticked or not, and neither can hold a
  thread (`merge._thread_verdicts`, `merge.py:786`).

### 3. Adversary — a round signed off in a later run, after the branch moved, got stuck

The fresh-round path ran only when the round's own publish (inside `_merge_wave_rounds`)
returned `ROUND_HEAD_MOVED`. A round signed off in a later run is published by the run's
publish loop instead, which printed "run `pdca publish`" (which can never succeed there),
and the merge then refused with the same advice.

- The publish loop routes it: `_publish_bundle` takes `moved` (`flow.py:1065`) and, on
  `ROUND_HEAD_MOVED`, adds the bundle and prints what happens next instead of the
  `pdca publish` advice (`flow.py:1090-1097`). It is passed only when that wave's merge step
  will run (`flow.py:4265-4272`); otherwise the line says a human decides.
- `_merge_wave_rounds` takes `moved` (`flow.py:3576`, called at `flow.py:4292`) and sends
  each such bundle of the wave to a round on the new head before the wave is merged
  (`flow.py:3595-3600`). The round loop is now one function, `_remark_rounds`
  (`flow.py:3615`), used by both paths, so a round signed off in a later run and one signed
  off in the same run go through the same open → drive → publish → (moved: next round) loop.
- `_open_remark_round`'s docstring now says rounds open in a run that merges the bundle's
  wave: the one that stopped on the block, or the one that publishes a round whose branch
  moved (`flow.py:3688-3692`). Docs: `docs/07-crosscutting.md:1134-1136`.
- With no rounds left, the run stops with "remark rounds exhausted … a human decides"
  (unchanged text), and no line names `pdca publish`.

### 4. Code review — a reopen that failed part-way left the bundle unmergeable

Iteration 2 wrote the record, then archived; an exception in the archive left a COMPLETE
bundle with a live record and its full patch, which no later run could merge or publish.

- AGENTS.md "Partial state on failure": everything is now checked before the first write
  (the archive `iteration-v<k>/` must be new, `flow.py:3769-3772`), and the writes are one
  all-or-nothing step, `flow._reopen` (`flow.py:3785`): the record, the carry-forward
  appended to `brief.md`, then the archive and the publish texts. On any exception
  (`except BaseException`, `flow.py:3806`, so a ^C is rolled back too) `flow._undo_reopen`
  (`flow.py:3811`) moves every archived file back (a test file the brief names goes back to
  its own nested path, as `_archive_iteration` flattens it), cuts `brief.md` back to its
  byte length, and restores the record's old bytes or removes it; then the exception is
  raised again, `_isolate` names it, and the run stops as #838 leaves it.
- Order kept: record first. The archive moves `patch.diff` first (`state.py`
  `DOWNSTREAM_OF_BRIEF[0]`), which is what turns the bundle PLANNED, so the bundle is never
  PLANNED without its record. The reverse order (archive, then record) would, if the record
  write failed or the run died between them, leave a PLANNED bundle with no record: it
  would rebuild on the target base and publish through the normal path, whose
  `--force-with-lease` push would overwrite the PR branch. That is the dangerous direction.
- `_remark_carry_forward` now returns the section (`flow.py:3851`) instead of appending it,
  so the append happens inside `_reopen` and is undone with it.
- Residual (not closed): a run KILLED (no exception handler runs) between the record write
  and the archive's first rename leaves the iteration-2 state: COMPLETE, a live record, the
  full patch. It fails closed — nothing is pushed or merged; the merge refuses — but the
  refusal advises `pdca publish`, which cannot apply the full patch on the pinned head. A
  human removes `remark-round.json` (and the brief's last `## Remark round` section, if
  present). Closing it needs an intent record holding the previous record plus a recovery
  pass in the flow (my estimate: ~25 lines in `flow.py` and a call in `_merge_prereqs`); the
  window is one atomic write and one append wide, so I did not add that machinery.

### 5. Code review — a push refused because the branch moved during host CI was generic

The tip check runs before `_host_ci_passes`, which can take minutes; a push someone made in
between made the plain push fail with rc 1 ("step failed"), so no next round opened.

- After a failed push, `_publish_round` reads the branch again (`publish.py:714`): a tip that
  is neither the pinned head nor the round's commit is a moved head, reported with both
  shas and returned as `ROUND_HEAD_MOVED` (`publish.py:715-720`), so the flow opens the next
  round on it (budget permitting). A tip equal to the round's commit means the push landed
  and only its answer was lost; it falls through and is recorded. Anything else stays rc 1.
- Docstring `publish.py:611-614`; docs `docs/07-crosscutting.md:1112-1116`.

### Also changed (small)

- `gates.py:567-571`: the code-review simplification nit (`onto` computed once, then an
  `if rnd / elif onto / else`), same behaviour.
- Not changed: the code-review "outdated threads lose their line" note. 838's
  `_review_threads` already stores `originalLine` in `line` for an outdated thread
  (`merge.py:640`), so the carry-forward and the record already have a line.

## Test

`template/tests/test_merge_remark_round.py`, 31 cases (iteration 2's 21, 10 new; a copy is
at the same path in the bundle). The stub host now keeps each thread's comments, can lose a
reply's answer (`lost_reply`) or refuse it (`fail_reply`), can fail comment reads, and can
let someone push just before the harness's round push (`before_round_push`); the sign-off
stub can decide nothing for a round session (`withhold_round`). New cases:

| Finding | Case(s) |
|---|---|
| 1 | `test_f_a_reply_whose_record_failed_is_not_posted_again` (`:872`; three runs: reply then failed write, unreadable comments, readable), `test_f_a_reply_whose_answer_was_lost_is_found_on_the_host` (`:909`), `test_f_a_reply_the_host_never_took_is_sent_by_the_rerun` (`:925`, the guard that the check does not block a needed resend) |
| 2 | `test_d_a_plan_advisory_finding_cleared_at_the_accept_holds_no_thread` (`:793`), `test_d_a_deferred_finding_cleared_at_the_accept_holds_no_thread` (`:802`) |
| 3 | `test_g_a_round_signed_off_in_a_later_run_after_the_branch_moved_opens_the_next` (`:1128`), `test_g_a_round_signed_off_later_with_no_rounds_left_never_advises_publish` (`:1148`), plus `test_g_a_round_signed_off_in_a_later_run_is_appended_answered_and_merged` (`:1116`, no move) |
| 4 | `test_a_reopen_that_fails_puts_the_bundle_back_as_the_stop_left_it` (`:631`; the archive moves everything, a nested test file included, then raises; then a re-run merges P) |
| 5 | `test_g_a_push_refused_as_the_branch_moved_during_host_ci_opens_the_next_round` (`:1062`) |

Also: a `_round_commit()` helper asserts `round_commits` exists before reading it, so the
red leg fails on assertions (25 failures, 0 errors) rather than on a `KeyError`.

## Evidence (all through the project's runners, each under `timeout`)

- **Against iteration 2's code** (production files set to `99cab81` + iteration 2's patch,
  this test kept; then my diff restored, sha256 checked equal): 8 of the 9 finding cases
  fail, each on its defect — the two reply cases with `2 != 1` (a second reply posted), the
  two tick cases with the cleared row back as `- [ ]`, the reopen case with the bundle left
  `PLANNED`, the CI-window case with no "push was refused" line (it printed "step failed"),
  the later-run case with `rounds` still 1, the no-budget case with no "exhausted" line. The
  ninth (`…never_took_is_sent_by_the_rerun`) passes there by design: it guards that the new
  host check does not block a reply that never landed.

The gate runs below are all on the final `patch.diff` (sha256 `c4225276…c67f45ad8`), with
`PDCA_BUNDLE=results/issue_840` and `PDCA_WORKTREE=/home/eddie/pdca/pdca-harness.pdca-wt-l0`:

- **C4** — `engine/scripts/run-verify.sh`: green `Ran 31 tests … OK`; red (production hunks
  reverted) `Ran 31 tests … FAILED (failures=25)`, no errors, no load failure;
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The 6 cases green on both
  legs are the "no round must open" guards: (a) off, (h) ×2, (i) ×3. The worktree diff is
  byte-identical to `patch.diff` afterwards.
- **T3** — `engine/scripts/run-suite.sh`: root suite `Ran 52 tests in 179.4s — OK` (copier
  importable, nothing skipped); offline driver suite `Ran 3032 tests in 188.0s — OK
  (skipped=2)` (iteration 2's 3022 + 10 new); `PDCA-EVIDENCE: root suite OK, driver suite
  OK`. Covers `test_merge.py`, 838's `test_merge_review_remarks.py`, the flow, publish,
  driver-iterate and cycle-evidence suites (leg j).
- **T2** — `engine/scripts/run-docs-check.sh`: `PDCA-EVIDENCE: docs lint clean, site render
  + link audit clean`.
- **C5** — `engine/scripts/run-prod-path.py`: `1 added driver-suite test(s) import the
  production package 'pdca_harness'`.

## Refuting my own test (forced)

- **(a) Genuine red? Yes.** `run-verify.sh` reverted every production hunk and re-ran the
  module: 25 assertion failures, 0 errors. Separately, against iteration 2's code, each new
  finding case fails on the exact defect it pins (above).
- **(b) Production path? Yes.** `flow.flow_ids` drives the real `_drive_and_act`,
  `_publish_bundle`, `_merge_wave_rounds`, `_remark_rounds`, `_open_remark_round`,
  `_reopen` / `_undo_reopen`, `driver.advance`, `driver._retire_cleared_deferrals`,
  `driver._carry_plan_advisory_ticks`, `assemble`, `gates.run_gates`, `publish.publish` /
  `_publish_round`, `merge.merge_wave` / `_merge_one` / `_answer_threads` / `_replied_on`,
  on real git (bare origin, primary checkout, scratch clone). Stubbed: `gh` and the model
  leaves. Two injected faults stand in for real failures and otherwise call the real code:
  `_fail_once` wraps the real `leaves._replace_record`; the archive fault calls the real
  `driver._archive_iteration` and then raises.
- **(c) Fixture includes the fault? Yes.** The reply really lands on the stub host's thread
  before its record write fails (or its answer is dropped), and the re-run reads that
  thread. The cleared findings are real plan-advisory / ledger rows the real assembly puts
  in §6 and the human ticks. The archive really moves every file (a nested test file
  included) before it raises. The CI-window push really is rejected by the bare origin as
  non-fast-forward, because the scratch clone pushed first. The later-run case really
  pushes to the PR branch between the two runs.

## Things to weigh at sign-off

- The `[human]` findings from iteration 2 are deferred and untouched: the hold rule's
  sensitivity to how the reviewer words §6 rows (the standing Validation row can name a
  thread's file), the reply text reaching the host without being shown at sign-off,
  `drift` on a round bundle, thread text reaching the builder verbatim, and leg (g) with no
  rounds left needing a human (deferred finding 0). Iteration 3 does not change any of
  them; finding 3's fix narrows the last one (the later-run path no longer advises a
  `pdca publish` that fails) but a no-budget moved head still needs you.
- Residuals I know of. Two fail closed: the kill window in the reopen (finding 4 above),
  and a thread deleted on the host while its reply was uncertain (the comment read returns
  no node, so the merge waits). One does not: if more than 100 comments land on a thread
  after the harness's uncertain reply, the read (last 100) misses it and the reply is sent
  a second time.
- The default stays off (`config.py:403`, `pdca.toml.jinja:222`); the GraphQL reply,
  resolve and comment read have only run against the stub host.
- A slip: I wrote one C4 log to `/tmp/claude-c4-840-iter3.log`, outside the worktree, before
  moving the logs into the worktree (`.c4-iter3.log`, `.t2-iter3.log`, `.t3-iter3.log`). I
  also left scratch files there (`.iter3-prod.diff`, `.round_section_old.txt`); none is in
  `patch.diff`. Not deleted, per the harness's rules.

## Commit-readiness

The target has no formatter, linter config, CI lint step or commit hook (no
`.pre-commit-config.yaml`, `pyproject.toml`, `setup.cfg`, ruff/flake8 config,
`core.hooksPath`, or non-sample hook). Checked: `git diff --check` clean; no added line over
100 columns; an `ast` pass finds no unused import in the changed modules or the test; the
docs paragraph is reflowed to 80 columns like its neighbours. DCO is added at publish
(`commit -s`).

## Size

12 files, +2203 / −20 (production and docs +999 / −20, test +1204). Iteration 2 was
+811 / +893. The sizer's seam ("round + append" vs "reply/resolve/merge") still holds:
findings 2, 3, 4 and 5 sit in the first half (`flow.py`, `publish.py`), finding 1 in the
second (`merge.py`).

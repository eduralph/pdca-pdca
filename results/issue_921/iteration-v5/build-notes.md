# Build notes — #921 merge-mode remark round: open and build (stage 1 of #840), iteration 5

Target: eduralph/pdca-harness @ main, built in the worktree off the stacked base
`pdca-integration/main-r779a4b382b38` (HEAD `8268424`, "pdca-integrate: issue_893", the
bundle's `stack-base-tip`). "new `file:line`" is a line in the patched tree; "v4 `file:line`"
is a line in iteration 4's tree (the lines the sign-off cites); "base `file:line`" is a line
on `8268424`. Paths are under `template/src/pdca_harness/` unless shown.

This iteration starts from iteration 4's patch (`iteration-v4/patch.diff`, applied as is; it
applied cleanly to `8268424`) and fixes the seven items the human listed at sign-off, in
place, each with a test that is red against iteration 4's code. Nothing else in the design
changed; a summary of the design is at the end so these notes stand alone.

## What changed (one entry per sign-off item)

1. **A live round's Do fell back to running in place.** `worktree.ensure` now asks
   `_refuse_round_in_place(d, why)` (new `worktree.py:90-102`) at each of its fallbacks to
   the primary checkout: the target that cannot be resolved (new `:402-405`), the reset
   that fails (new `:425`, v4 `:406`), the `git worktree add` that fails (new `:433`, v4
   `:413`) and the `except Exception` path (new `:442`, v4 `:421`). For a bundle with a live
   round it raises `WorktreeError` ("issue_50: could not create … A remark round is built
   only on its PR's head in a worktree, never in place; failing closed (the round stays
   live). Fix the worktree, then re-run."); an ordinary bundle prints today's line and gets
   `None`, as before. The worktree-off path (v4 `:382`) already raised since iteration 4.
   `leaves.do_build` lets a `WorktreeError` from `ensure` out before `_invoke` runs (base
   `leaves.py:2411-2435`, `:2492`), so the builder is never launched; the flow names the
   error and leaves the bundle as it was (iteration 4's worktree-off test shows that path).
2. **`pdca signoff --accept --no-publish` on a live round exited 0 in silence.**
   `cli._signoff` now checks for a live round right after the transition, whatever
   publishing is set to (new `cli.py:1572-1579`): an accepted round prints "signoff:
   issue_50 — <round line>; nothing was pushed." and returns 1. With publishing on, the
   same line and rc 1 now come from here instead of from `publish.publish`'s own refusal,
   so it is said once and publish is not called; iteration 4's special case in the publish
   failure branch (v4 `cli.py:1579-1584`) is gone again, back to the base lines.
3. **A copy's source counted as changed.** `_changed_files` still reads names with `git
   apply --numstat -z`, forward and reversed, but keeps a name from the reversed pass only
   when the patch's own header marks it as a rename's source (new `remark_round.py:730`,
   `:750`). `_rename_sources` (new `:685-705`) reads `rename from` / `rename old` lines in
   the header after each `diff --git` line, as `git apply` does (apply.c's header table:
   new `:96-101`), undoing git's C quoting with `_unquote_c` (new `:661-682`, git's
   `unquote_c_style`). `copy from` lines are never taken. Checked by hand first: for a
   delta that copies `a.py` and renames `"old caf\303\251.py"`, the reversed pass names
   `old café.py` and `a.py`; the new code keeps only the first. A deleted file is named by
   the forward pass already (checked: `git apply --numstat -z` prints `a.py` for a
   deletion), so the filter loses nothing there.
4. **A discontinued round was not named on a later run.** `flow._terminal_hint` returns
   `remark_round.line(d)` for any live round, before the RESOLVED and COMPLETE hints (new
   `flow.py:2171-2175`; v4 `:2181` covered COMPLETE only), and `flow_ids` holds any skipped
   bundle with a live round as `"round"` (new `flow.py:3973-3974`, v4 `:3968-3969`). For a
   discontinued round the line is the one `remark_round.line` already had: "remark round 1
   for … discontinued; the PR is still open and is the human's to close".
5. **A round could open with no pass left to drive it.** The trigger passes what is left of
   the run's pool (`passes_left=budget - spent`, new `flow.py:3568-3569`) to `open_round`,
   which refuses before anything is fetched or moved when it is 0: "remark round not opened
   for <PR>: pass budget spent — no pass of this run's pool is left to drive the round in"
   (new `remark_round.py:361-363`). Then the run stops as #838 leaves it ("wave 0 did not
   merge; STOPPING"). It sits with the other preconditions, after "rounds left" / "pushed" /
   worktree, so a stop that would not open a round anyway prints nothing new.
6. **The exit trap.** `remark_round.ENDS` (new `remark_round.py:84-90`) is appended to an
   accepted round's line (new `:159`): "… apply patch.diff to fix/50 by hand. The round ends
   only when remark-round.json is deleted, and only after the PR has merged: deleted before
   that, the next publish of this bundle would force-push patch.diff, this delta alone, over
   the PR". Every place that prints the accepted round's line carries it (the run's stop
   line, the hold lines, the merge / publish / signoff refusals, cleanup's row, revert's
   refusal, the terminal hint). It does not say `pdca publish`, because the brief's default
   rule forbids any line suggesting it and the tests check that. `docs/07-crosscutting.md`
   (new `:1151-1157`) says the same and does name `pdca publish`.
7. **A PR head with commits the run did not push.** After the fetch that reads
   `pinned_head` and before anything is archived, `open_round` asks
   `_not_only_pushed_here` (new `remark_round.py:242-284`, called at `:377-379`). The commit
   the run pushed is the local `<branch>` that publish cut, committed and pushed in the
   primary checkout (base `publish.py:300-321`; nothing deletes it afterwards). The PR head
   may be that commit, or that commit with its base merged in by the merge step's own
   `gh pr update-branch` (base `merge.py:917-933`): checked as "the pushed commit is an
   ancestor of the head" plus `git rev-list --no-merges <head> ^<pushed> ^<base_remote>/<base>`
   being empty. Anything else is refused, naming the PR, the commit the run pushed and the
   head found: "remark round not opened for <PR>: the PR head holds commits this run did not
   push — this run pushed <sha> to fix/50, and the PR head is <sha>, with 1 commit(s) on it
   that are neither this run's nor origin/main's (a reviewer's committed suggestion, say); a
   round records only the work this run pushed". A head that no longer contains the pushed
   commit is refused the same way ("the branch was rewritten"), and a git failure is a
   refusal too. Nothing about the extra commits is recorded. "PR head moved" after the round
   opens is unchanged.

Docs: `docs/07-crosscutting.md` (new `:1111-1157`): the two new preconditions, `pdca
signoff`'s non-zero exit, the discontinued round's open PR, Do failing closed when its
worktree cannot be made, and the exit trap. `remark_round.py`'s module docstring (new
`:10-12`, `:26-31`) and `open_round`'s docstring say the same.

## Calls I made (for the human to check)

- **Item 1 covers the unresolved target too.** The sign-off lists four lines; `ensure` has
  a fifth `return None`, when `_target` cannot resolve the checkout (v4 `:386-387`). "Never
  return None" covers it, and it is the same in-place build in the instance root. Not
  changed: the gate side. `rebuild_for_gate` already fails closed when it cannot create or
  reset the lane (base `worktree.py:252-265`); `for_gate` with no resolvable target still
  returns `(None, None)`, but a round's C4 row fails closed there through `head_check`
  ("PR head unreadable": the checkout has no `.git` or cannot be resolved). Advisory rows
  would run in place in that one case; I left it, as the sign-off named Do only.
- **Item 2 covers discontinue too.** `pdca signoff --discontinue` on a live round now also
  prints the round's line (the PR is still open and is the human's to close) and returns 1,
  matching item 4 and the brief's default rule. Iterate-do / iterate-plan on a round still
  return 0 when the rebuild ran: the round then waits at AWAITING_SIGNOFF again, which is
  that command's normal end.
- **Item 4 puts the round line before the RESOLVED hint.** A live round reads RESOLVED only
  in a corner (an iterate-to-Plan archived its brief and the tracker issue is closed); there
  the round line ("… is RESOLVED; round publish not available yet") replaces the
  reopen-in-the-tracker hint, since the open PR is the thing to act on.
- **Item 5 cannot be reached with settings an operator can type.** At a non-final wave's
  merge step the pool still holds at least one allowance: `budget` is `allowance ×
  len(waves)` (base `flow.py:2840-2861`), each wave spends at most `allowance`, so after
  wave k `spent ≤ allowance × (k+1)` while `budget ≥ allowance × (k+2)`; and `allowance ≥ 1`
  (config and CLI clamp `max_passes`). The check guards against a later change to the pool,
  as the code review asked. Its test reaches it by shrinking the pool (`flow._pass_pool`
  patched to one wave's allowance). Against iteration 4's code that test shows exactly the
  reported defect: "remark round 1 opened …", then "pass budget exhausted after 0
  pass(es)", P left PLANNED with a live record.
- **Item 7 lets the base be merged in.** Refusing every head that is not exactly the pushed
  commit would refuse a round for any bundle the merge step brought up to date first. With
  the default `merge_requires = "all"` that is every bundle of a wave after one that merged
  (`merge_wave` merges in name order, and each merge moves the base). That merge commit is
  the run's own request and brings only the base's work, which `drift` already applies (it
  checks against the current base). Known gap: a merge commit with hand edits in it ("evil
  merge") is not detected, since `--no-merges` skips it. A stale local base ref can only
  cause a refusal, never a false pass. The fixture's host stub now performs `gh pr
  update-branch` the way GitHub does (`self.fx._update_branch`, test `:245-246`); no earlier
  case reaches it (none moves the base before P's merge), and all of them still pass.
- **Size.** 208,142 bytes of patch (iteration 4: 180,866). Production code this iteration:
  +201 / −37 lines in four files (`remark_round.py`, `worktree.py`, `flow.py`, `cli.py`);
  tests: 42 → 52 cases, 1390 → 1637 lines. §6 will carry the size row again.
- **Unchanged and still the human's** (deferred, not build work): C4 in a real round, a PR
  head that moves after the round opens (still the dead-end "PR head moved" gate, as the
  sign-off asked), how often a round can open, recording external commits and re-pinning
  (#922/#923 Plan), and the auto-iterate finding held in `deferred-findings.json`.

## Rejected alternatives, with their cost

- **Item 1: wrap `ensure` and raise when its result is `None` for a round.** About 6 lines
  instead of 5 calls, but stderr would first say "running in place" and then fail, which is
  false, and the error would not say which step failed.
- **Item 2: add the round check only inside the `--no-publish` case.** One line shorter,
  but the publishing path would keep two sources for one stop (publish's refusal line, then
  a bare `return rc`), and discontinue would stay silent.
- **Item 3: parse `git apply --summary` for `rename` lines.** Its output is not quoted or
  NUL-terminated and folds the shared prefix (`rename a/{b => c}/d.py`), so names with
  spaces or ` => ` cannot be read back reliably. Pairing the forward and reversed numstat
  entries by position fails too: `git apply -R` lists patches in reverse order (apply.c
  prepends each patch in reverse mode), and a pair cannot tell a rename from a copy anyway.
  The header parse is about 45 lines (two regexes, `_unquote_c`, `_rename_sources`), and
  its result is only ever intersected with names git itself printed, so a parse slip can
  drop a rename source (that thread declined) but never add a file.
- **Item 5: check the budget in `flow` before calling `open_round`.** Same size, but then
  every stop with a remarks file (rounds off, `threads: []`) would get a "pass budget spent"
  line, breaking legs (a) and (f) ("stops exactly as #838 leaves it").
- **Item 7: compare trees (merge-base tree + contribution patches vs the head's tree).**
  Catches a hand-edited merge too, but needs a temporary index and `git apply --cached` per
  archive, and context patches can fail where git's 3-way merge succeeded, a new
  false-refusal mode on every head the merge step updated: about 30 lines. Strict equality
  (head == pushed commit): 4 lines, but it refuses every updated head (above).
- **Item 7: record the pushed head in `publish.json`.** A cleaner record, but it changes the
  publish record's format and its writer (base `publish.py:437-451`) for every bundle, and
  the sign-off said not to widen scope; the local branch already holds that commit.

## Tests

Ten new cases in `template/tests/test_merge_remark_round_open.py` (52 now), three helpers,
three exact-line checks updated for item 6, and three fixture changes (`gh pr
update-branch` performed by the host stub, test `:245-246`; the publish stub records the
commit it pushed, `:338`; the builder stub can copy files and pick its diff flags, `:273-281`).

| Item | Case | Red against iteration 4's code because |
|---|---|---|
| 1 | `test_q_a_live_round_whose_worktree_cannot_be_made_never_builds_in_place` (`:1482`) — the round built and waiting; then the real `leaves.do_build` with a command builder, only `leaves._invoke` (the model launch) stubbed, under four real breakages: checkout path with no `.git`, an `OSError` from `worktree._git` on fetch, an `index.lock` left in the lane's git dir (reset fails), a non-empty directory at the lane path (create fails). For each: an ordinary bundle S still launches in place in the instance root; the round raises `WorktreeError`, launches nothing, and its state and record are unchanged. | all four subtests: `_invoke` launched with workdir = the instance root and no `PDCA_WORKTREE` |
| 2 | `test_m_signoff_accept_no_publish_on_a_live_round_says_so_and_fails` (`:1228`) — real `cli._signoff`, `--accept --no-publish`: rc 1, the round line, nothing pushed / checked out / created / merged | rc 0, no line |
| 2 | `test_m_signoff_accept_on_a_live_round_says_so_once_and_fails` (`:1238`) — with publishing: one line, rc 1, publish never reached | the line came from publish, without item 6's text (a wording red, not a behaviour one) |
| 2 | `test_m_signoff_discontinue_on_a_live_round_names_the_open_pr_and_fails` (`:1248`) | rc 0, no line |
| 3 | `test_e_a_copy_in_the_delta_leaves_its_source_untouched` (`:815`), beside the spaced/renamed-path test — the builder copies `a.py` to `a copy.py` and edits the copy, renames `old café.py`, writes `git diff -M -C --find-copies-harder`; asserts the patch really has `copy from a.py` and the quoted `rename from`; T1 (a.py, addressed: true) declined, T3 (the rename's source) addressed | T1 `addressed` |
| 4 | `test_m_a_discontinued_round_is_named_and_held_on_a_later_run` (`:1256`) — the round signed discontinue; a later `flow_ids([P])`: the skip line is followed by the round's discontinued line, `holds[P] == "round"`, rc ≠ 0 | no hint, `holds == {}` |
| 5 | `test_r_no_pass_left_in_the_run_opens_no_round` (`:1564`) — pool shrunk to one pass, which P's first cycle spends: no round, one "pass budget spent" line, #838's stop, no fetch of `fix/50` | round opened, never driven |
| 6 | `test_m_an_accepted_rounds_line_says_the_round_ends_only_after_its_pr_merged` (`:1271`) — the run's stop line and a later run's hold line for Q carry the exit text, without `pdca publish` | no exit text |
| 7 | `test_r_a_pr_head_with_a_commit_this_run_did_not_push_opens_no_round` (`:1574`) — after P's publish a reviewer's commit lands on `fix/50` (pushed from a second clone to the bare origin); the merge is tried on it; no round; the line names the PR, the pushed commit and the head found | round opened on the reviewer's head |
| 7 | `test_r_a_head_the_merge_step_brought_up_to_date_still_opens_a_round` (`:1590`) — main moves after P's publish, the merge step's update-branch merges it into `fix/50`; the round opens on that merge commit (parents: the pushed commit and main's tip) | passes there too (iteration 4 never refused); it guards item 7 against refusing too much |

## Runs

Quick runs used the test file's own documented command under `timeout` (`cd template &&
PYTHONPATH=src timeout 900 python3 -m unittest tests.test_merge_remark_round_open`); the
gates were the project's own scripts, from the instance root, each under `timeout`, with
`PDCA_BUNDLE` = this bundle and `PDCA_WORKTREE` = the worktree.

- **Green:** `Ran 52 tests … OK` (about 10 s).
- **Red against iteration 4's code** (`.cache/it5-v4tree/`: `8268424` + `iteration-v4/patch.diff`
  + this test file): `Ran 52 tests … FAILED (failures=14)`, 0 errors, each on its item as
  in the table (item 1 counts four subtests). Log: `.cache/it5-v4-red.log`.
- **C4** (`engine/scripts/run-verify.sh`): green leg `Ran 52 tests … OK`; red leg
  (production hunks reverted to the base) `Ran 52 tests … FAILED (failures=43, errors=6)`;
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. 45 of 52 cases are red
  without the fix; the 7 that stay green are the "no round opens" cases (f ×2, j ×3, p ×2),
  which the base also satisfies since it never opens a round (the same 7 as in iteration
  4). The worktree was byte-equal to `patch.diff` afterwards (sha256 `85fb74da41d0647a…`).
- **T3** (`engine/scripts/run-suite.sh`): root suite (render + `copier update`) `Ran 52
  tests … OK`; driver suite `Ran 3033 tests … OK (skipped=2)` (3023 in iteration 4, plus
  the 10 new cases). That covers `test_merge.py`, `test_merge_review_remarks.py`, the flow,
  worktree, cleanup, revert and signoff suites. It ran before my last wording edit to
  `docs/07-crosscutting.md`; no suite reads that page (checked by grep), and T2 ran after it.
- **T2** (`engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit
  clean`.
- **C5** (`engine/scripts/run-prod-path.py`): `1 added driver-suite test(s) import the
  production package 'pdca_harness'`.
- **Formatter / hooks:** the target configures none (no pre-commit config, no
  `core.hooksPath`, only `.sample` hooks, no Python linter config or CI lint job; DCO
  sign-off is added at publish; `docs-immutability` only guards ADRs/proposals/specs with a
  frozen status, which `docs/07-crosscutting.md` is not). Over the whole patch: no added
  Python line over 100 characters, no trailing whitespace, no tabs; the changed modules
  compile; an AST check finds no unused import in the five Python files I touched.
- **Patch:** `git diff 8268424` in the worktree, byte-equal to `patch.diff`; `git apply
  --check` passes on a clean export of `8268424`.

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 red leg (every production hunk reverted) has 45 of 52
  cases red. Against iteration 4's code, the rejected approach, every case for items 1–7
  is red on its own defect (14 failures, listed above; the item-5 case prints exactly the
  code review's symptom). The one new case that passes there (`…merge_step_brought_up_to_
  date…`) is a guard against over-refusal, not a regression test, and says so.
- **(b) Production path? Yes.** Item 1 runs the real `leaves.do_build` →
  `_do_build_command` → `worktree.ensure`, with only `leaves._invoke` (the model process)
  stubbed. Item 2 runs the real `cli._signoff` → `driver.run_issue`. Items 4, 5, 6 and 7
  run `flow.flow_ids` → the real `_drive_and_act`, `merge.merge_wave` / `_merge_one`,
  `remark_round.open_round`, real git against a bare origin. Item 3 runs the real reply plan
  (`assemble` → `record_reply_plan` → `_changed_files` → real `git apply --numstat`).
  Stubbed, as before: the model leaves, `flow._publish_bundle` (cuts and pushes to the real
  bare origin), `publish.draft_texts`, `gh`; and, for item 5 only, `flow._pass_pool`.
- **(c) Fixture includes the fault? Yes.** Item 1's lane really cannot be reset (a real
  `index.lock`) or created (a real non-empty directory at its path), the checkout path
  really has no `.git`; only the "error on the way" case injects an `OSError`. Item 3's
  patch really holds `copy from a.py` (asserted) from a real `git diff -C
  --find-copies-harder`. Item 4's round was really discontinued by a sign-off. Item 7's
  reviewer commit is really on the PR branch on origin, and the merge was really tried on
  it (asserted: the head at the refused merge is that commit); the update-branch case has a
  real merge commit whose parents are asserted. Item 5 is the one simulated input: the pool
  is shrunk, because no operator setting reaches an empty pool at that point (see Calls).

## Housekeeping

- Read beyond the brief, as the carry-forward points there: `iteration-v4/patch.diff`
  (applied as the starting point), `iteration-v4/build-notes.md`, `SUMMARY.md` §10,
  `session-carry-forward`, and the three `check-*` reviews, for the findings behind the
  sign-off items. The `review-evidence/` probes they cite are not on disk; the new cases do
  what they describe.
- A temporary local commit of iteration 4's patch separated this iteration's changes while
  I worked; HEAD is back at `8268424` with every change uncommitted (`git reset --mixed`;
  the two new files are intent-to-add so `git diff` shows them). Nothing was pushed or
  opened.
- Scratch work is in the worktree's git-ignored `.cache/`: `it5-probe/` (the hand checks of
  `git apply --numstat`), `it5-v4tree/` (iteration 4's code + this test), `it5-fresh/` (a
  clean export of the base for `git apply --check`), and the logs `it5-t3-run.log`,
  `it5-c4-run.log`, `it5-t2-run.log`, `it5-c5-run.log`, `it5-v4-red.log`. Nothing was
  deleted; no remove command was run.
- The bundle's `test_merge_remark_round_open.py` is replaced with this iteration's copy,
  byte-equal to the one in the patch.

## The design (iterations 1–4, with this iteration's changes)

A module, `remark_round.py`, holds the round logic. It imports only `state` and `config` at
load, because `worktree`, `gates`, `merge`, `merged`, `cleanup` and `revert` read it.

- **Trigger** — `flow._drive_and_act`'s merge branch: `merge.merge_wave` gains a `stopped`
  collector so the caller learns the one bundle this call stopped on; only that bundle goes
  to `remark_round.open_round`, with whether this run pushed it and (this iteration) the
  passes left in the run's pool. Dry runs never reach it.
- **Eligibility** — the thread query reads `authorAssociation` (recorded as `association`);
  exactly OWNER / MEMBER / COLLABORATOR count.
- **open_round** checks, in order, before anything moves: rounds on; P's
  `merge-remarks.json` names the `pr_url` of its `publish.json`; non-empty `threads`; a
  collaborator thread; rounds left ("remark rounds exhausted …"); a collaborator id new to
  the record; P pushed this run; `[driver].worktree` on; a pass left (this iteration);
  `origin/<branch>` fetches (`pinned_head`); that head holds only what this run pushed,
  with at most the base merged in (this iteration). The reopen snapshots the deferred
  ledger, the plan-advisory record, the round record and `brief.md`, runs iterate-do's
  pre-archive steps and `_archive_iteration`, then writes the record and the carry-forward;
  any failure or interrupt puts every file back. `_carry_forward_into_brief` is never called.
- **Build base** — first rung of `worktree._target`: a live round returns `pinned_head`;
  with worktrees off, `ensure` and `for_gate` fail closed, and (this iteration) every other
  in-place fallback of `ensure` does too.
- **Builder prompt** — `builder_notice`, from the record.
- **Verifier base** — rung 0 in `gates._run_one`: fetch `origin/<branch>`, fail the row with
  "PR head moved: <pinned> -> <now>" or "PR head unreadable: …", else
  `PDCA_BASE=origin/<branch>`.
- **drift** — target base + each `contribution` archive in order + `patch.diff`; never
  fetches the PR branch.
- **Reply plan** — `assemble.assemble_summary` passes this Check's own §6 rows to
  `record_reply_plan`, which records `verdict` + `reply` per thread and shows them before §9;
  changed files come from `git apply --numstat -z`, a reversed-pass name only for a rename's
  source (this iteration).
- **T4** — `cli.contribution_problems` adds `remark_round.reply_problems`; `_contribcheck`
  checks replies before its no-fix return.
- **Holds** — `publish.publish` refuses first; the wave loop names and holds every
  live-round bundle it drove, publishing or not; `_merge_one` refuses before its no-fix
  return; `merged.is_merged` / `merged_into` read a live round as not merged; `_runnable`
  holds its dependents, publishing or not; `cleanup` reports it and `revert` refuses it;
  `pdca signoff` exits non-zero on an accepted or discontinued round (this iteration);
  `_merge_way_out` and `_terminal_hint` give the round line, any terminal state (this
  iteration); a skipped terminal round bundle is held as `"round"` in `flow_ids`. An
  accepted round's line says how the round ends (this iteration).
- **Size backstop** — an archive whose §9 is an accept is not a spent round.
- **Config / state / docs** — `[driver].remark_rounds` (warn and fall back to 0, like
  `merge_wait_secs`); `REMARK_ROUND` in `CYCLE_EVIDENCE_ONLY`, `REMARK_RESPONSES` in
  `DOWNSTREAM_OF_BRIEF`; `docs/07-crosscutting.md`, `template/pdca.toml.jinja`,
  `docs/09-configuration-reference.md`.

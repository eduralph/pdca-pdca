# Build notes — #921 merge-mode remark round: open and build (stage 1 of #840), iteration 4

Target: eduralph/pdca-harness @ main, built in the worktree off the stacked base
`pdca-integration/main-r779a4b382b38` (HEAD `8268424`, "pdca-integrate: issue_893", the
bundle's `stack-base-tip`). "new `file:line`" is a line in the patched tree; "v3 `file:line`"
is a line in iteration 3's tree (the lines the sign-off cites); "base `file:line`" is a line
on `8268424`. Paths are under `template/src/pdca_harness/` unless shown.

This iteration starts from iteration 3's patch (`iteration-v3/patch.diff`, applied as is; it
applied cleanly to `8268424`) and fixes the four bugs the human listed at sign-off, in place,
each with a test that is red before the fix. Nothing else in the design changed; a summary
is at the end so these notes stand alone.

## What changed (one entry per sign-off item)

1. **A `--no-publish` run built Q on a base without P's round.** `flow._runnable` now holds
   a dependent whose prerequisite has a live round, read from the prerequisite's own
   `remark-round.json` (`remark_round.live(p)`), before any other test of that edge: in this
   batch or not, publishing or not, whatever the prerequisite's state (new `flow.py:823`,
   `:827-832`). The dependent is named on one line carrying the round's own line (new
   `:900-904`) and is not runnable (new `:1011-1013`). Docstring new `:702-706`; the
   `held_round` comment says who holds the dependents now (new `:3377-3378`).
   Why the record and not `held_round` (the sign-off's pointer, v3 `flow.py:3375`, `:3488`):
   `held_round` is per run. On a later run `flow_ids` skips the accepted P as COMPLETE and
   `_drive_and_act` starts with an empty set, so passing it to `_runnable` would fix the run
   that accepts the round but not the later re-runs the human named. And `hold_unmerged`
   (v3 `:3335`) stays as it is: it is about the pre-wave merge and the #647 hold, both of
   which need publishing; the round hold does not.
   Side effect on publishing runs: there the dependent used to be held through
   `merged.merged_into` → `_merge_way_out` (whose round branch, new `flow.py:1652`, is still
   used by `_merge_prereqs` for a prerequisite's own prerequisite). Now the new line comes
   first. It carries the same round line, and the three earlier tests that read Q's hold
   line in a publishing run (`test_a_re_run_…`, `test_a_pr_merged_by_hand_…`,
   `test_e_a_round_that_changed_nothing_…`) pass unchanged.
2. **`pdca cleanup --apply` closed the tracker issue of a live round; `pdca revert` undid the
   wrong thing.** `cleanup._plan_bundle` returns a report-only row first for a live round —
   "live remark round — <round line>; no action while it is live" — before any tracker or PR
   read (new `cleanup.py:320-327`; import `:60`; matrix in the module docstring `:12-14`).
   Before, an accepted round with an empty delta went to "close as not planned" (base
   `cleanup.py:425-432`) with the PR open, and to "close as completed (fix merged)" (base
   `:410-415`) with the PR merged by hand. `revert.revert` refuses a live round first, in a
   dry run too, before the PR is read, with the round line and "close or revert that PR by
   hand" (new `revert.py:41-50`; import `:31`; docstring `:12-14`). Before, an open PR was
   withdrawn — `gh pr close --delete-branch` on the PR the round answers (base `revert.py:60`)
   — an empty delta read as "close/no-fix had nothing to land" (base `:96-100`), and a
   non-empty one was reverse-applied onto the base (base `:111`).
3. **Two tests that could not fail.**
   - Leg (p) (`test_p_a_stale_remarks_file_on_a_sibling_opens_no_round`, test `:1255`) now
     runs `[P, S, Q]`. S is P's wave-0 sibling; this run builds, accepts and pushes it; its
     `publish.json` names the PR its stale remarks file names, with a collaborator thread.
     The wave stops on P (a failing check) before S is attempted. The test asserts no round
     on S or P, no "remark round" line, and that S really was a candidate (published this
     run, branch on origin, matching `pr_url`, file still there).
   - `test_j_a_dry_run_opens_no_round` (test `:996`) now reaches the dry-run check (new
     `flow.py:3564`, `p = stopped[0] if stopped and not dry else None`) with a P that has
     everything a round needs except a real run: PR branch on origin, a publish record
     naming the PR, and a remarks file for it with collaborator threads. The merge step is
     stubbed to stop on P (as legs (b) and (p, another PR) already stub it): a real dry-run
     merge stops on a published bundle only for a live round or an `Onto branch` record
     (new `merge.py:810-833`, then `:836-838` returns 0 in a dry run), so no real path
     reaches the check with such a P. The test asserts the stub was called as a dry run, no
     round, the remarks file untouched, and that the run stops exactly as #838 leaves it:
     "did not merge; STOPPING", no "remark round" line, no fetch of `fix/50`.
     What the guard decides: without it, `open_round` still opens no round in a dry run,
     because a dry-run publish never pushes (`flow._publish_bundle` returns False, new
     `flow.py:669`) and `open_round` refuses an unpushed bundle (new `remark_round.py:280`).
     So the guard's one visible effect is the extra "remark round not opened … pushed no
     branch" line, and that is what the test pins (the brief's default rule: before the
     record is written, the run stops exactly as #838 leaves it).
4. **Worktrees turned off while a round is live.** `worktree.ensure` (Do) and
   `worktree.for_gate` (the gates) now call `_refuse_round_without_worktree` when
   `[driver].worktree` is off (new `worktree.py:383`, `:645`; helper `:76-87`), which raises
   `WorktreeError` for a bundle with a live round: "issue_50: a remark round needs
   [driver].worktree = true — it builds on the PR's own head in a worktree, and with
   worktrees off Do would build on the target base. Failing closed; turn [driver].worktree
   back on, then re-run (the round stays live)." The text after the bundle name is the line
   a round that cannot open gives, now one constant, `remark_round.NEEDS_WORKTREE` (new
   `remark_round.py:73-77`, used by `open_round` at `:285`). Do's error is caught where every
   `WorktreeError` from `ensure` is: `leaves.do_build` records it in `build.error.log`,
   `flow._isolate` names it and leaves the bundle PLANNED, and single-id `pdca run`/`flow`
   print it (base `cli.py:464-468`). The gate's is caught by `gates.run_gates` (base
   `gates.py:375-384`) as one gating red row, no gate run.

Docs: `docs/07-crosscutting.md` (new `:1134-1140`): dependents wait with or without
publishing; `pdca cleanup` only reports a live round and `pdca revert` refuses it; with
worktrees turned off during a round its Do and gates fail. `remark_round.py`'s module
docstring says the same (new `:37-42`).

## Calls I made (for the human to check)

- **Item 4 covers the gates too, not only Do.** The sign-off names `ensure`. I put the same
  check in `for_gate` because the same switch makes Check gate the primary checkout: a round
  built with worktrees on and checked after they were turned off would run its C4 verifier
  with `PDCA_BASE=origin/<branch>` but no `PDCA_WORKTREE`, against whatever the primary
  checkout holds (shown red against iteration 3's code: the C4 row passes there). Cost: one
  line in `for_gate` plus two docstring lines. Not taken further: `ensure`'s other in-place
  fallbacks (a failed `git worktree add` or reset, "running in place", base
  `worktree.py:380-395`) and `pdca try`'s `stage` (returns "nothing to try" with worktrees
  off, which builds nothing). Those were not in the sign-off's list, and a round built in
  place after a failed `worktree add` meets `rebuild_for_gate` at Check, which fails closed
  when the pinned commit cannot be checked out.
- **The round hold in `_runnable` comes before the COMPLETE test.** So a prerequisite whose
  round is still AWAITING_SIGNOFF (or PLANNED after an iterate) gives its dependent the
  round's line ("remark round 1 for … is AWAITING_SIGNOFF; …") instead of the plain "skipped
  — prerequisite(s) not ready". Same outcome (not built), more useful line.
- **Cleanup shows a live round on every sweep.** It is a `note:` row (no action, rc 0), even
  when the tracker issue is closed and the round is mid-flight, where cleanup would before
  have recorded a §9 discontinue. The sign-off asked for "a report-only row" first, and a
  live round is waiting on the human either way.
- **Revert refuses in a dry run too**, before any `gh` call, since its plan would describe
  undoing the delta, not the PR.
- **Size.** The patch is 180,866 bytes (177 KiB; iteration 3: 158,167). Production code
  under `template/src` grew 5,118 bytes this iteration; the test file grew from 1208 to 1390
  lines (three new cases, two rewritten, three extended, three helpers). §6 will carry the
  size row again.
- **Unchanged from iteration 3, still open for the human** (not build work per the
  sign-off): C4 in a real round (the PR head already holds the accepted test), a moved PR
  head with no way to re-pin, how often a round can open; leg (b)'s "remark rounds
  exhausted" line is reached only through a stubbed `merge_wave`; the T4 reply rules.

## Rejected alternatives, with their cost

- **Pass `held_round` to `_runnable` (item 1)** — the sign-off's pointer. About 3 lines
  (`held=… | held_round` at new `flow.py:3394`), but it fixes only the run that accepts the
  round: on a later run P is skipped as COMPLETE and the set starts empty, so Q is built
  (the case `test_m_a_later_no_publish_run_still_holds_q_while_the_round_is_live` covers,
  red against iteration 3). Reading the record costs one `exists()` per dependency edge per
  wave and covers both.
- **Turn `hold_unmerged` on for `--no-publish` runs (item 1).** One line, but it would also
  turn on the pre-wave merge (`_merge_prereqs`, which merges PRs) and the #647 hold for every
  unpublished prerequisite in a run that promised to publish nothing. Wider and wrong.
- **Cleanup: skip only the two close rows for a round (item 2).** About the same size
  (two `and not remark_round.live(d)` conditions), but it leaves the AWAITING_SIGNOFF +
  closed-issue path recording a §9 discontinue on a live round, and the "PR merged but bundle
  is …" hint, which suggests `pdca signoff --accept` for a round. One check first covers all.
- **Fix only Do for item 4.** Saves one line; leaves Check gating the primary checkout (see
  above).

## Tests

Three new cases and five changed ones in `template/tests/test_merge_remark_round_open.py`
(42 cases now), plus three helpers and a tracker answer in the host stub (`gh issue view`
reads every issue OPEN, test `:204-209`):

| Item | Case |
|---|---|
| 1 | `test_m_a_no_publish_run_that_accepts_a_round_still_stops_on_the_round_line` (`:1120`), extended: in the `--no-publish` run that accepts the round, Q (next wave) is not built and is held on one line with the round line; a second `--no-publish` run of `[P, Q]` holds it again. The old "exactly one line with the accept text" check now leaves Q's hold line out, since that line carries the same text. |
| 1 | `test_m_a_later_no_publish_run_still_holds_q_while_the_round_is_live` (`:1146`), new: round accepted in a publishing run, then `pdca flow 60 --no-publish` (Q alone): Q not built, held on the round line. |
| 2 | `test_m_cleanup_and_revert_leave_a_round_with_an_empty_delta_alone` (`:1154`), new: the round declines both threads and changes nothing, and is accepted. With the PR open, then merged by hand (a real merge commit on `main`, host reports MERGED): `cleanup.run(…, apply=True)` writes nothing to the tracker and prints one `note:` row with the round line; `revert.revert` returns 1 with the round line, makes no `gh`/`git` call at all, writes no `revert.json`. Each command is its own subtest. |
| 2 | `test_a_pr_merged_by_hand_during_a_live_round_still_holds_q` (`:553`), extended: the same two checks on a round with a non-empty delta and the PR merged by hand (the `git apply --reverse` case). |
| 3 | `test_p_a_stale_remarks_file_on_a_sibling_opens_no_round` (`:1255`), rewritten as above. |
| 3 | `test_j_a_dry_run_opens_no_round` (`:996`), rewritten as above. |
| 4 | `test_q_worktrees_turned_off_while_a_round_is_live_fail_it_closed` (`:1310`), new: round built and left AWAITING_SIGNOFF; worktrees turned off; `gates.run_gates_dry` gives exactly one failing gating row naming `[driver].worktree = true`, and the verifier never ran (subtest "Check"). Then the round is signed iterate-do and re-run: no build at all, no `patch.diff`, P PLANNED, the record's `rounds` / `pinned_head` / `contribution` unchanged, every refusal line names issue_50 and `WorktreeError`, nothing pushed or merged, Q not built, rc ≠ 0 (subtest "Do"). |

Runs (the project's scripts from the instance root, each under `timeout`; quick runs with
the target's own command, `cd template && PYTHONPATH=src python3 -m unittest …`, under
`timeout`):

- **C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` = this bundle, `PDCA_WORKTREE` = the
  worktree): green leg `Ran 42 tests … OK`; red leg (production hunks reverted) `Ran 42 tests
  … FAILED (failures=34, errors=5)`; `PDCA-EVIDENCE: C4 PASS — red without the fix, green
  with it`. 35 of 42 cases are red without the fix. The 7 that stay green are the "no round
  opens" legs (f ×2, j ×3, p ×2), which the base also satisfies since it never opens a
  round. The worktree was byte-equal to `patch.diff` afterwards.
- **Red against iteration 3's code** (`.cache/v3tree/`: `8268424` + `iteration-v3/patch.diff`
  + this test file): the five item-1/2/4 cases give `FAILED (failures=10)`, each on its
  defect: Q `COMPLETE` (built) in both item-1 cases; `gh issue close 50 …` recorded by
  cleanup (open PR, merged PR, merged PR with non-empty delta); revert rc 0 after `gh pr close
  --delete-branch` (open PR), "has no patch.diff to reverse (close/no-fix had nothing to
  land)" (empty delta, merged PR), "step failed: git … apply --reverse …" (non-empty delta,
  merged PR); the C4 row passing with worktrees off (Check); a round build recorded with
  worktrees off (Do). The two item-3 cases pass there, as they should: iteration 3's flow
  already used `stopped[0]` and the dry-run check.
- **Mutations for item 3** (copies of the patched tree): `.cache/mut-sibling/` — the flow
  picks any wave bundle with a remarks file instead of `stopped[0]` — gives "flow: issue_55
  — remark round 1 opened for https://example.test/pr/55 …" and leg (p) fails on S's
  record. `.cache/mut-nodry/` — `and not dry` removed — gives "remark round not opened for
  … this run pushed no branch …" and `test_j_a_dry_run_opens_no_round` fails on it.
- **T3** (`engine/scripts/run-suite.sh`): root suite (render + `copier update`) `Ran 52
  tests … OK`; driver suite `Ran 3023 tests … OK (skipped=2)` (3020 in iteration 3, plus
  the 3 new cases). That covers `test_merge.py`, `test_merge_review_remarks.py`, the flow
  suites leg (l) names, and the cleanup, revert and worktree suites this iteration touches.
- **T2** (`engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit
  clean`.
- **C5** (`engine/scripts/run-prod-path.py`): `1 added driver-suite test(s) import the
  production package 'pdca_harness'`.
- **Formatter / hooks**: the target configures none (no pre-commit config, no
  `core.hooksPath`, only `.sample` files in the common `hooks/`, no Python linter in
  `.github/workflows/`; DCO sign-off is added at publish). Every added Python line is ≤ 100
  characters, with no trailing whitespace or tabs (checked over the whole patch), all changed
  modules compile, and an AST check finds no unused import in the six files I changed.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverted every production hunk: 35 of 42 cases
  red (34 failures and 5 errors; the errors are the test reading a `remark-round.json` the
  base never writes — the module loaded and ran, which the verifier checks). Against
  iteration 3's code — the rejected approach — every item-1, -2 and -4 case is red on its
  own defect (10 subtest failures, listed above). The two item-3 cases are red under the
  mutations that break exactly what they guard.
- **(b) Production path? Yes.** The item-1 and -4 cases run `flow.flow_ids` → the real
  `_drive_and_act`, `_runnable`, `driver.advance`, `worktree.ensure`; the Check half of item
  4 runs `gates.run_gates_dry` → `_run_checks` → the real `worktree.for_gate` (the same
  `_run_checks` `run_gates` uses at Check). Item 2 calls `cleanup.run(…, apply=True)` and
  `revert.revert` themselves. Item 3 runs the real flow guard (new `flow.py:3564`) and the real
  `open_round`. Stubbed, as before: the model leaves (the builder stub calls the real
  `worktree.ensure` and edits the real worktree), `flow._publish_bundle` (cuts and pushes to
  the real bare origin), `publish.draft_texts`, `gh`, `shutil.which("gh")` for cleanup's
  preflight, and `merge.merge_wave` in the dry-run case only.
- **(c) Fixture includes the fault? Yes.** The `--no-publish` cases have Q really in the
  next wave (and named alone), with P's round really accepted. The hand merge is a real
  merge commit on the fixture's `main`. The empty delta is a real empty `patch.diff` from
  the builder stub's real `git diff`. S really is in P's wave, pushed this run, with a
  matching record (asserted), and the mutation shows a round opens on it once the guard is
  gone. The dry-run P really has its PR branch on origin, a matching record and
  collaborator remarks (the mutation shows `open_round` gets as far as its push check). The
  worktree-off case turns the real config switch after a real round opened and was built.

## Housekeeping

- Read beyond the brief: `iteration-v3/patch.diff` (applied as the starting point, as the
  carry-forward points at it) and `iteration-v3/build-notes.md`. I did not read the
  `check-*` files this time; the sign-off text was enough. The probe it names
  (`review-no-publish-probe.py`) is not on disk; the item-1 cases do what it describes.
- Scratch work is in the worktree's git-ignored `.cache/`: `v3tree/` (iteration 3's code +
  this test), `mut-sibling/`, `mut-nodry/`, and the logs (`it4-run*.log`, `v3-red.log`,
  `mut-*.log`, `c4-run.log`, `t3-run.log`, `t2-run.log`, `c5-run.log`, `it4-prod.diff`).
  Nothing was deleted; no remove command was run. The project's scripts made and removed
  their own temp folders.
- `git add -N` keeps the two new files intent-to-add, so `git diff` includes them;
  `patch.diff` is byte-equal to `git diff` (sha256 `fdf417c735c700b1…`). HEAD is still
  `8268424`. Nothing was committed, pushed or opened.
- The bundle's `test_merge_remark_round_open.py` is replaced with this iteration's copy,
  byte-equal to the one in the patch.

## The design (iterations 1–3, with this iteration's changes)

A module, `remark_round.py`, holds the round logic. It imports only `state` and `config` at
load, because `worktree`, `gates`, `merge`, `merged`, `cleanup` and `revert` read it.

- **Trigger** — `flow._drive_and_act`'s merge branch: `merge.merge_wave` gains a `stopped`
  collector so the caller learns the one bundle this call stopped on; only that bundle goes
  to `remark_round.open_round`, with whether this run pushed it. Dry runs never reach it.
- **Eligibility** — the thread query reads `authorAssociation` (recorded as `association`);
  exactly OWNER / MEMBER / COLLABORATOR count.
- **open_round** checks, in order, before anything moves: rounds on; P's
  `merge-remarks.json` names the `pr_url` of its `publish.json`; non-empty `threads`; a
  collaborator thread; rounds left ("remark rounds exhausted …"); a collaborator id new to
  the record; P pushed this run; `[driver].worktree` on; `origin/<branch>` fetches
  (`pinned_head`). The reopen snapshots the deferred ledger, the plan-advisory record, the
  round record and `brief.md`, runs iterate-do's pre-archive steps and `_archive_iteration`,
  then writes the record and the carry-forward; any failure or interrupt puts every file
  back. `_carry_forward_into_brief` is never called.
- **Build base** — first rung of `worktree._target`: a live round returns `pinned_head`;
  with worktrees off, `ensure` and `for_gate` fail closed (this iteration).
- **Builder prompt** — `builder_notice`, from the record.
- **Verifier base** — rung 0 in `gates._run_one`: fetch `origin/<branch>`, fail the row with
  "PR head moved: <pinned> -> <now>" or "PR head unreadable: …", else
  `PDCA_BASE=origin/<branch>`.
- **drift** — target base + each `contribution` archive in order + `patch.diff`; never
  fetches the PR branch.
- **Reply plan** — `assemble.assemble_summary` passes this Check's own §6 rows to
  `record_reply_plan`, which records `verdict` + `reply` per thread and shows them before §9;
  changed files come from `git apply --numstat -z`.
- **T4** — `cli.contribution_problems` adds `remark_round.reply_problems`; `_contribcheck`
  checks replies before its no-fix return.
- **Holds** — `publish.publish` refuses first; the wave loop names and holds every
  live-round bundle it drove, publishing or not; `_merge_one` refuses before its no-fix
  return; `merged.is_merged` / `merged_into` read a live round as not merged; `_runnable`
  holds its dependents, publishing or not (this iteration); `cleanup` reports it and
  `revert` refuses it (this iteration); `_merge_way_out` and `_terminal_hint` give the round
  line; a skipped COMPLETE round bundle is held as `"round"` in `flow_ids`.
- **Size backstop** — an archive whose §9 is an accept is not a spent round.
- **Config / state / docs** — `[driver].remark_rounds` (warn and fall back to 0, like
  `merge_wait_secs`); `REMARK_ROUND` in `CYCLE_EVIDENCE_ONLY`, `REMARK_RESPONSES` in
  `DOWNSTREAM_OF_BRIEF`; `docs/07-crosscutting.md`, `template/pdca.toml.jinja`,
  `docs/09-configuration-reference.md`.

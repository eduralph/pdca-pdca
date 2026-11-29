# Build notes — #921 merge-mode remark round: open and build (stage 1 of #840), iteration 3

Target: eduralph/pdca-harness @ main, built in the worktree off the stacked base
`pdca-integration/main-r779a4b382b38` (HEAD `8268424`, "pdca-integrate: issue_893", the
bundle's `stack-base-tip`). "base `file:line`" is a line on `8268424`; "new `file:line`" is a
line in the patched tree (all paths under `template/src/pdca_harness/` unless shown).

This iteration starts from iteration 2's patch (`iteration-v2/patch.diff`, applied as is) and
fixes the six bugs the human listed at sign-off, in place, with a regression test for each.
The design is otherwise unchanged; a summary is at the end so these notes stand alone.

## What changed (one entry per sign-off item)

1. **A PR merged by hand released dependents during a live round.** `merged.is_merged` and
   `merged.merged_into` now return False for a bundle with a live round before anything else
   is asked (new `merged.py:69-70`, `:113-114`), whatever the PR reads. Iteration 2's
   narrower special case (only the empty-patch shortcut skipped a live round) is gone, so
   both functions are back to base text plus the one early return. Every caller wants that
   answer: `flow._runnable` (base `flow.py:840`) and `flow._merge_prereqs` (base `:1789`)
   hold the dependent; `cli._blocked_by` (base `cli.py:1142`) shows it as unmerged; and
   `merge._merge_one`'s own `is_merged` call (base `merge.py:840`) is never reached for a live
   round, since `_merge_one` refuses one first. The hold line for the dependent is the
   round line already (`flow._merge_way_out`), and `_uncounted_squash` only acts in stack
   mode, so the MERGED case gets the same line as the OPEN one.
2. **Paths with spaces were misread.** `remark_round._changed_files` (new
   `remark_round.py:573-612`) now reads the files with `git apply --numstat -z`, as the human
   asked, plus a second run with `-R`, because forward numstat names only the NEW side of a
   rename (probe: `0 0 new name.py`; with `-R`: `0 0 old name.py`). Names come out raw
   (`-z`), so a space, `café.py` and a hunk line that looks like a header all read right.
   The two problems iteration 2 found with `git apply` are handled:
   - Run below the top of a repository, `git apply` silently drops every path outside that
     folder (probe from inside the worktree's `.cache/`: no output, exit 0). The bundle
     folder sits inside the instance's repo, so this matters in production. The call runs in
     the bundle folder with `GIT_CEILING_DIRECTORIES` set to its parent (new `:594-595`), so
     git finds no repository and drops nothing; `GIT_DIR` / `GIT_WORK_TREE` are taken out of
     its environment so they cannot point it back into one.
   - An empty patch makes `git apply` exit 128 ("No valid patches in input"), so an empty
     `patch.diff` (a round that changed nothing) returns no files before git runs (`:587`).
   A patch git cannot read gives no files and a reason, which the reply plan prints ("…, so
   no thread counts as addressed", new `:673-674`) instead of declining silently.
3. **A round opened for a bundle this run never pushed.** `open_round` takes a required
   `pushed` keyword (new `remark_round.py:221`) and refuses with a "remark round not opened
   … this run pushed no branch for issue_N, so its PR does not hold the patch accepted here"
   line (new `:271-274`); the flow passes `pushed=p.name in pushed` (new `flow.py:3546`). The
   check sits after the remarks checks (rounds off, no remarks for this PR, no threads, no
   collaborator thread, rounds exhausted, nothing new) and before the worktree and fetch
   preconditions, so with rounds off the run still stops exactly as #838 leaves it, with no
   extra line (leg a). No line suggests `pdca publish`.
4. **The size backstop counted the archived accepted attempt as a spent round.**
   `size_signal.iteration_rounds` now skips an archive whose own SUMMARY.md §9 is an accept
   (new `size_signal.py:156`, `_accepted` at `:160-167`, read with `signoff.outcome_token` and
   `state._OUTCOME_TO_STATE`, as `state.state` reads a live bundle). A missing or unreadable
   §9 is no accept, so it still counts — the module's fail-safe direction.
5. **A `--no-publish` run that accepted a live round exited 0 with no round line.** The
   round hold moved out of `if do_publish:` (base `flow.py:3460`) to just before it (new
   `flow.py:3478-3488`): every live-round bundle the wave drove is named once with
   `remark_round.line` (which names the PR and the state it is in; "; NOT published this
   run" is added when it is COMPLETE), and held as `"round"`, publishing or not, whatever its
   sign-off. The publish loop skips it because it is added to `published`.
6. **A round signed iterate-to-Plan lost its thread list.** The builder's round notice is
   now built from `remark-round.json` (`remark_round.builder_notice`, new
   `remark_round.py:466-491`; `leaves._round_notice` just calls it, new `leaves.py:2637-2644`).
   It lists the current round's collaborator threads — id, `path:line`, author, url and the
   thread's text — and says how to write `remark-responses.json`. For the text to survive
   a re-plan, the reopen now keeps `body` in the record for collaborator threads only (new
   `remark_round.py:333-337`; a non-collaborator's text is still never stored or shown).
   The brief's block and the notice share one formatter, `_thread_lines` (new `:454-463`).

Docs: `docs/07-crosscutting.md` (round paragraph, new `:1111-1139`) now says a round needs
the bundle's branch pushed this run, dependents wait while the round is live even if the PR
is merged by hand, `--no-publish` also stops non-zero, the builder gets the threads from the
record, changed files are read as `git apply --numstat` reads them, and the archived
accepted attempt is not a spent round.

## Calls I made (for the human to check)

- **Item 5 covers every state, not just an accept.** I moved the hold for any live-round
  bundle the wave drove, not only a COMPLETE one, because the brief's default rule says a
  live round makes the run exit non-zero "with one line naming P, the PR and the state it
  met". One visible effect: a single-id run (`pdca flow 50`) that leaves a round at
  AWAITING_SIGNOFF now exits 3 (held) where it exited 0 (`cli._results_rc` lets a single-id
  run end at AWAITING_SIGNOFF). The minimal alternative — only the COMPLETE case — is the
  same loop with `if state.state(d) == state.COMPLETE` added; I did not take it because it
  leaves those runs exiting 0 on a live round.
- **In a `--no-publish` run, a dependent Q is still built** after P's round is accepted, on
  the base without P (the reviewer noted this is the existing `--no-publish` behaviour:
  `hold_unmerged` is off without publishing). Not changed here; nothing is pushed or merged
  in such a run.
- **Item 4: one rule, not two.** The human wrote "exclude archives listed in
  `contribution` / archives whose §9 is an accept". I used the §9 rule alone: every
  `contribution` archive is the accepted attempt the reopen archived, so its §9 is an accept,
  and the §9 rule keeps working after #922/#923 end a round and remove the record. Adding
  the `contribution` rule too would be about 6 lines plus a `remark_round` import in
  `size_signal`, and it changes no answer in this child.
- **Thread text in the record (item 6).** The brief's record schema lists
  `{path, line, author, outdated, status}`; iteration 1 added `url` and `round`, and this adds
  `body` for collaborator threads. Without it a re-planned round's builder gets ids and
  places but not what was asked.
- **Size.** The patch is 158,167 bytes (154 KiB; iteration 2: 140,789). Production code grew
  about 7 KB (78,772 → 85,855 bytes under `template/src`), the test file about 10 KB
  (1051 → 1208 lines, the six new cases). The instance's size backstop threshold is 125 KB,
  so §6 will carry the size row again.
- **`git apply` edge cases (item 2).** A builder whose git writes no `a/` `b/` prefixes
  (`diff.noprefix`) gets names with the first folder stripped by `-p1`, so threads are
  declined — the safe direction, now with the reply plan still listing them. Mnemonic
  prefixes (`i/`, `w/`) are fine now (`-p1` strips any first part), which iteration 2's
  header reader could not do. A file name that is not UTF-8 never matches a thread path
  (GitHub sends UTF-8), so such a thread is declined.
- **Unchanged from iteration 2, still open for the human:** leg (b)'s "remark rounds
  exhausted" line is reached only through a stubbed `merge_wave` (unreachable through the
  real `_merge_one` in this child, as the adversary noted); the T4 reply rules; a missing
  responses file declining every thread even if a §6 row names it; the C4 verifier in a real
  round (the PR head already holds the accepted test) and a moved PR head with no way to
  re-pin (both raised by the plan reviewers, not part of this iteration's six items).

## Rejected alternatives, with their cost

- **Forward `--numstat` only (item 2).** One git call instead of two, but a thread on the
  old name of a renamed file reads as untouched. Mutation run: dropping `-R` turns T3 (on
  `old name.py`) from addressed to declined. The second call costs one more short git
  process per Check of a round.
- **Running `git apply` in a temporary folder.** Would also need `GIT_CEILING_DIRECTORIES`:
  `TMPDIR` can itself be inside a repository (the iteration-2 reviewer ran with
  `TMPDIR="$PWD/review-tmp"`, inside the instance repo). Same protection, plus a folder to
  create and remove, so I used the bundle folder.
- **Running `git apply` at the top of the target checkout.** Also drops nothing, but
  `record_reply_plan` would need `cfg` to find the checkout, and it would fail whenever that
  checkout is missing at assembly. Not taken.
- **Checking `pushed` in `flow` before `open_round` (item 3).** About the same size, but the
  line would then print even with rounds off or no remarks, breaking leg (a) ("stops exactly
  as #838 leaves it"). Inside `open_round`, after the remarks checks, it does not.
- **Re-appending the round block to the re-planned brief (item 6).** Would need a hook in the
  re-plan path (`flow._plan_if_unplanned` / `leaves.do_plan`) and would write into a brief
  the human just re-authored. The notice from the record needs neither.

## Tests

Six new cases in `template/tests/test_merge_remark_round_open.py` (39 cases now), each the
regression test for one item, plus one assertion added to leg (o):

| Item | Case |
|---|---|
| 1 | `test_a_pr_merged_by_hand_during_a_live_round_still_holds_q` (`:497`) — round accepted, a human merges P's PR into `main` (real `git merge` in the fixture's clone; `main` then has `a line 12 - first fix`, not the round's change), the host reports MERGED; a re-run of `[P, Q]` builds no Q, pushes nothing, merges nothing, holds Q on the round line; `merged_into` and `is_merged` read False. |
| 2 | `test_e_changed_files_with_spaces_and_renames_are_read_as_git_applies_them` (`:698`) — the round changes `a b/c.py` and `my file.py` and renames `old name.py`; threads on `c.py` (untouched), `a b/c.py` and `old name.py`, all `addressed: true` → declined / addressed / addressed. The bundles' `results/` folder is made a git repository first, as the instance repo is in production. |
| 3 | `test_a_bundle_whose_branch_this_run_did_not_push_opens_no_round` (`:519`) — rounds off, P published and blocked; the human re-signs P iterate-do (`signoff.record`); the rebuild is accepted but its publish texts fail, so nothing is pushed; with rounds on, no round opens, one "remark round not opened … pushed no branch for issue_50" line, and the run stops as #838 does. |
| 4 | `test_n_the_accepted_attempt_a_round_archives_is_no_round_spent` (`:1046`) — leg (n)'s setup: `size-signal.json` reads `rounds: 1`, and the round's SUMMARY has no size-backstop row. Leg (o) (`:1080`) now also checks the rebuilt round's SUMMARY has none. |
| 5 | `test_m_a_no_publish_run_that_accepts_a_round_still_stops_on_the_round_line` (`:1028`) — round left at AWAITING_SIGNOFF, accepted in a `do_publish=False` re-run: exactly one line, the accept line, hold `"round"`, rc ≠ 0, no `pdca publish`, no push or merge. |
| 6 | `test_o_a_round_iterated_to_plan_still_tells_the_builder_its_threads` (`:1098`) — the round is signed iterate-plan, the stubbed planner writes a brief without the round block; the rebuild is on the same `pinned_head`, the record keeps `rounds`/`pinned_head`/`contribution`, the builder prompt lists T1 and T2 with their text and `remark-responses.json` (no T9, no T9 text), and the rebuilt round's reply plan is T1 addressed, T2 declined. |

Stub changes in the same file: the builder stub records `leaves._build_prompt(d)` (`:237`),
can rename files in a round (`:246-247`), and writes `git diff -M HEAD` (`:253`; the same
bytes as plain `git diff` when nothing is staged); the host can report a PR MERGED
(`:207`); publish texts can be made to fail per id (`:321`). The unused `gates` import is
dropped.

Runs (each through the project's own scripts, under `timeout`):

- **C4** (`engine/scripts/run-verify.sh` from the instance root, `PDCA_BUNDLE` = this bundle,
  `PDCA_WORKTREE` = the worktree): green leg `Ran 39 tests … OK`; red leg (production hunks
  reverted) `Ran 39 tests … FAILED (failures=31, errors=5)`; `PDCA-EVIDENCE: C4 PASS — red
  without the fix, green with it`. 32 of 39 cases are red without the fix; the 7 that stay
  green are the "no round opens" legs (f ×2, j ×3, p ×2), which the base also satisfies. The
  worktree was byte-equal to `patch.diff` afterwards.
- **Red against iteration 2's code** (the rejected approach): a copy of the base tree with
  only iteration 2's production hunks applied, plus this test file
  (`.cache/v2tree/`): `FAILED (failures=7)` — the six new cases and leg (o), each on its own
  defect: Q built (item 1); `{'T1': 'addressed', 'T2': 'declined', …}` (item 2, the
  reviewer's exact misreading); a round record written (item 3); no accept line in the
  `--no-publish` run (item 5); `rounds: 2` (item 4); a size-backstop row in leg (o) (item 4);
  `` `T1` — a.py:12 by alice `` missing from the prompt (item 6).
- **Mutations of the new reader** (copies under `.cache/mut-*`): without `-R`, T3 (renamed
  file) → declined; without the repo-search stop, every thread → declined. Both red.
- **T3** (`engine/scripts/run-suite.sh`): root suite (render + `copier update`)
  `Ran 52 tests … OK`; driver suite `Ran 3020 tests … OK (skipped=2)` (3014 in iteration 2,
  plus the 6 new cases). That covers `test_merge.py`, `test_merge_review_remarks.py` and the
  flow suites leg (l) names.
- **T2** (`engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit
  clean`.
- **C5** (`engine/scripts/run-prod-path.py`): `1 added driver-suite test(s) import the
  production package 'pdca_harness'`.
- **Formatter / hooks**: the target configures none (no pre-commit config, no
  `core.hooksPath`, no hook installed in `.git/hooks`, no Python linter in CI; CONTRIBUTING
  asks for DCO sign-off, which publish adds). Every added Python line is ≤ 100 characters,
  no trailing whitespace or tabs; the one longer added line is the Markdown table row in
  `docs/09-configuration-reference.md`, like its neighbours. All changed modules compile, and
  an AST check finds no unused import in the files I changed.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverted every production hunk and 32 of 39
  cases went red (31 failures and 5 errors; the errors are the test reading a
  `remark-round.json` the base never writes — the module loaded and ran, which the
  verifier checks). Separately, each of the six new cases goes red against iteration 2's
  code on the defect it names (see "Runs"), and the two mutations show the `-R` pass and the
  repo-search stop are each needed.
- **(b) Production path? Yes.** Every case runs `flow.flow_ids` → the real
  `_drive_and_act`, `merge.merge_wave` / `_merge_one`, `merged.merged_into`,
  `flow._runnable` / `_merge_prereqs` / `_merge_way_out`, `driver.advance` /
  `_archive_iteration`, `remark_round.open_round`, `size_signal.record` (through the driver's
  `_size_backstop`), `assemble` → `record_reply_plan` → `_changed_files` (real `git apply`),
  and `leaves._build_prompt` → `builder_notice`. Stubbed: the model leaves (the builder stub
  edits the real worktree and writes its real `git diff`), `flow._publish_bundle` (cuts,
  commits and pushes to the real bare origin), `publish.draft_texts`, `gh`, and in the
  iterate-plan case `leaves.do_plan` (it writes a new brief, as a planner would).
- **(c) Fixture includes the fault? Yes.** The hand merge is a real merge commit on the
  fixture's `main` holding the accepted attempt, and the host stub reports that PR MERGED.
  The spaced and renamed files are real files, the `diff --git a/a b/c.py b/a b/c.py`
  header and `rename from old name.py` come from real `git diff`, and the bundles sit inside
  a real git repository. The unpushed case really fails the drafts, so `fix/50` stays at the
  first attempt's commit (asserted). The `--no-publish` case is a real `do_publish=False`
  run. The iterate-plan case really archives the brief with the round block (asserted in
  `iteration-v2/brief.md`) before the rebuild.

## Housekeeping

- Read beyond the brief: `iteration-v2/patch.diff` and `build-notes.md` (the carry-forward
  points at them; I applied that patch as the starting point), and in `iteration-v2/`
  `check-review.md`, `check-advisory-adversary.md`, `check-advisory-code-review.md` and
  SUMMARY §6/§9, for the exact repro behind each item. The repro scripts they cite
  (`review-evidence/…`) are not on disk.
- Scratch work is in the worktree's git-ignored `.cache/`: `numstat-probe/` (the
  `git apply` probe), `v2tree/` (iteration-2 code + this test), `mut-noR/`,
  `mut-noceiling/`, `notice-probe/`, and the run logs (`c4-run.log`, `t3-run.log`,
  `t2-run.log`, `c5-run.log`, `quick-run-*.log`, `v2-red*.log`, `mut-*.log`). Nothing is
  deleted. One slip: the first probe command began with `rm -rf repo 2>/dev/null` inside
  `.cache/numstat-probe/`, before that folder had anything in it — it removed nothing. No
  other remove command was run. The project's scripts made and removed their own temp
  folders.
- `git add -N` keeps the two new files intent-to-add, so `git diff` includes them;
  `patch.diff` is byte-equal to `git diff` (sha256 `3100e026…`). HEAD is still `8268424`.
  Nothing was committed, pushed or opened.
- The bundle's `test_merge_remark_round_open.py` is replaced with this iteration's copy,
  byte-equal to the one in the patch.

## The design (from iterations 1–2, with this iteration's changes)

A module, `remark_round.py`, holds the round logic. It imports only `state` and `config` at
load, because `worktree`, `gates`, `merge` and `merged` read it.

- **Trigger** — `flow._drive_and_act`'s merge branch (base `flow.py:3505-3511`; new
  `flow.py:3535-3567`). `merge.merge_wave` gains a `stopped` collector so the caller learns
  the one bundle this call stopped on; only that bundle goes to `remark_round.open_round`,
  with whether this run pushed it. Dry runs never reach it.
- **Eligibility** — the thread query reads `authorAssociation` (recorded as `association`);
  `_eligible` accepts exactly OWNER / MEMBER / COLLABORATOR.
- **open_round** checks, in order, before anything moves: rounds on; P's
  `merge-remarks.json` names the `pr_url` of its `publish.json`; non-empty `threads`; at
  least one collaborator thread; rounds left ("remark rounds exhausted …"); a collaborator
  id new to the record; P pushed this run (new); `[driver].worktree` on;
  `git fetch origin +refs/heads/<branch>:…` succeeds (`pinned_head`). The reopen snapshots
  the deferred ledger, the plan-advisory record, the round record and `brief.md`, runs
  iterate-do's pre-archive steps, `_archive_iteration` (which reports each move just before
  it is made), then writes the record and the carry-forward; on any failure or interrupt
  every moved or written file is put back. `_carry_forward_into_brief` is never called.
- **Build base** — first rung of `worktree._target`: a live round returns `pinned_head`.
- **Builder prompt** — `builder_notice`, from the record (new this iteration).
- **Verifier base** — rung 0 in `gates._run_one`: fetch `origin/<branch>`, fail the row
  with "PR head moved: <pinned> -> <now>" or "PR head unreadable: …", else
  `PDCA_BASE=origin/<branch>`.
- **drift** — target base + each `contribution` archive in order + `patch.diff` (none for an
  empty delta); never fetches the PR branch.
- **Reply plan** — `assemble.assemble_summary` passes this Check's own §6 rows to
  `record_reply_plan`, which records `verdict` + `reply` per thread and shows them before §9;
  changed files come from `git apply --numstat -z` (new this iteration).
- **T4** — `cli.contribution_problems` adds `remark_round.reply_problems`; `_contribcheck`
  checks replies before its no-fix return.
- **Holds** — `publish.publish` refuses first; the wave loop names and holds every
  live-round bundle it drove, publishing or not (moved this iteration); `_merge_one`
  refuses before its no-fix return; `merged.is_merged` / `merged_into` read a live round as
  not merged (this iteration); `flow._merge_way_out` and `_terminal_hint` give the round
  line; a skipped COMPLETE round bundle is held as `"round"` in `flow_ids`.
- **Size backstop** — an archive whose §9 is an accept is not a spent round (this
  iteration).
- **Config / state / docs** — `[driver].remark_rounds` (warn and fall back to 0, like
  `merge_wait_secs`); `REMARK_ROUND` in `CYCLE_EVIDENCE_ONLY`, `REMARK_RESPONSES` in
  `DOWNSTREAM_OF_BRIEF`; `docs/07-crosscutting.md`, `template/pdca.toml.jinja`,
  `docs/09-configuration-reference.md`.
